"""Initial adapters for the inherited script and Edge voice services."""

from __future__ import annotations

import asyncio
import hashlib
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Protocol

from app.engine_contracts import (
    ArtifactKind,
    ArtifactRef,
    EngineConfigurationSnapshot,
    EngineError,
    EngineErrorCode,
    EngineErrorPayload,
    ProviderRoute,
    SceneVisual,
    ScriptInput,
    ScriptOutput,
    ScriptScene,
    Stage,
    VisualInput,
    VisualOutput,
    VoiceInput,
    VoiceOutput,
    CancellationSignal,
    NEVER_CANCELLED,
    raise_if_cancelled,
)
from app.services import llm, voice


class ArtifactRepository(Protocol):
    def put_file(
        self,
        *,
        workspace_id: str,
        source: Path,
        kind: ArtifactKind,
        media_type: str,
    ) -> ArtifactRef: ...


class UsageRecorder(Protocol):
    def record(
        self,
        *,
        job_id: str,
        stage: Stage,
        provider: str,
        unit: str,
        quantity: float,
    ) -> str: ...


def _error(
    *,
    code: EngineErrorCode,
    stage: Stage,
    message: str,
    retryable: bool,
    provider: str | None = None,
) -> EngineError:
    return EngineError(
        EngineErrorPayload(
            code=code,
            stage=stage,
            message=message,
            retryable=retryable,
            provider=provider,
        )
    )


def normalize_legacy_error(stage: Stage, provider: str, exc: Exception) -> EngineError:
    """Map inherited exceptions without exposing raw provider responses."""

    if isinstance(exc, EngineError):
        return exc
    if isinstance(exc, (TimeoutError, asyncio.TimeoutError)):
        return _error(
            code=EngineErrorCode.PROVIDER_TIMEOUT,
            stage=stage,
            message=f"{stage.value.capitalize()} provider timed out",
            retryable=True,
            provider=provider,
        )
    if isinstance(exc, (ValueError, TypeError)):
        return _error(
            code=EngineErrorCode.INVALID_INPUT,
            stage=stage,
            message=f"Invalid {stage.value} request",
            retryable=False,
            provider=provider,
        )
    return _error(
        code=EngineErrorCode.PROVIDER_UNAVAILABLE,
        stage=stage,
        message=f"{stage.value.capitalize()} provider is unavailable",
        retryable=True,
        provider=provider,
    )


def _verified_route(
    request_digest: str,
    configuration: EngineConfigurationSnapshot,
    stage: Stage,
    supported_providers: frozenset[str],
) -> ProviderRoute:
    if request_digest != configuration.sha256():
        raise _error(
            code=EngineErrorCode.INVALID_INPUT,
            stage=stage,
            message="Job configuration digest does not match its snapshot",
            retryable=False,
        )
    routes = tuple(route for route in configuration.routes if route.stage == stage)
    if len(routes) != 1:
        raise _error(
            code=EngineErrorCode.CONFIGURATION_MISSING,
            stage=stage,
            message=f"Exactly one {stage.value} provider route is required",
            retryable=False,
        )
    route = routes[0]
    if route.provider not in supported_providers:
        raise _error(
            code=EngineErrorCode.CONFIGURATION_MISSING,
            stage=stage,
            message=f"Configured {stage.value} provider is not supported by this adapter",
            retryable=False,
            provider=route.provider,
        )
    return route


def _route_options(route: ProviderRoute) -> dict[str, str | int | float | bool]:
    options: dict[str, str | int | float | bool] = {}
    for option in route.options:
        if option.key in options:
            raise ValueError(f"duplicate provider option: {option.key}")
        options[option.key] = option.value
    return options


class LegacyScriptAdapter:
    """Wrap `llm.generate_script` using only the supplied job snapshot."""

    def __init__(
        self,
        generator: Callable[..., str] = llm.generate_script,
        supported_providers: frozenset[str] | None = None,
    ):
        self._generator = generator
        self._supported_providers = supported_providers or frozenset(
            {"openai", "azure", "gemini", "ollama", "deepseek", "moonshot"}
        )

    async def execute(
        self,
        request: ScriptInput,
        configuration: EngineConfigurationSnapshot,
        cancellation: CancellationSignal = NEVER_CANCELLED,
    ) -> ScriptOutput:
        raise_if_cancelled(cancellation, Stage.SCRIPT)
        route = _verified_route(
            request.context.configuration_sha256,
            configuration,
            Stage.SCRIPT,
            self._supported_providers,
        )
        app_config = {"llm_provider": route.provider, **_route_options(route)}
        prompt = "\n".join(
            (
                f"Campaign angle: {request.concept.angle}",
                f"Call to action: {request.concept.call_to_action}",
                *request.brand_rules,
            )
        )
        try:
            narration = await asyncio.to_thread(
                self._generator,
                video_subject=request.concept.title,
                language=request.language,
                paragraph_number=1,
                video_script_prompt=prompt,
                custom_system_prompt="",
                app_config=app_config,
            )
        except Exception as exc:
            raise normalize_legacy_error(Stage.SCRIPT, route.provider, exc) from exc
        raise_if_cancelled(cancellation, Stage.SCRIPT)
        narration = str(narration or "").strip()
        if not narration:
            raise _error(
                code=EngineErrorCode.PROVIDER_UNAVAILABLE,
                stage=Stage.SCRIPT,
                message="Script provider returned no usable narration",
                retryable=True,
                provider=route.provider,
            )
        scene = ScriptScene(
            scene_id=f"{request.concept.concept_id}-scene-1",
            order=1,
            narration=narration,
            visual_direction=request.concept.angle,
            duration_seconds=float(request.duration_seconds),
        )
        return ScriptOutput(
            title=request.concept.title,
            scenes=(scene,),
            full_narration=narration,
        )


class LegacyEdgeVoiceAdapter:
    """Wrap inherited Edge TTS and persist its output through an artifact port."""

    def __init__(
        self,
        artifacts: ArtifactRepository,
        usage: UsageRecorder,
        synthesizer: Callable[..., object | None] = voice.tts,
        duration_probe: Callable[[str], float] = voice.get_audio_duration,
    ):
        self._artifacts = artifacts
        self._usage = usage
        self._synthesizer = synthesizer
        self._duration_probe = duration_probe

    async def execute(
        self,
        request: VoiceInput,
        configuration: EngineConfigurationSnapshot,
        cancellation: CancellationSignal = NEVER_CANCELLED,
    ) -> VoiceOutput:
        raise_if_cancelled(cancellation, Stage.VOICE)
        route = _verified_route(
            request.context.configuration_sha256,
            configuration,
            Stage.VOICE,
            frozenset({"edge"}),
        )
        with tempfile.TemporaryDirectory(prefix="marqivo-voice-") as directory:
            audio_path = Path(directory) / "voice.mp3"
            try:
                timeline = await asyncio.to_thread(
                    self._synthesizer,
                    text=request.script.full_narration,
                    voice_name=request.voice_id,
                    voice_rate=request.rate,
                    voice_file=str(audio_path),
                )
                if timeline is None or not audio_path.is_file() or audio_path.stat().st_size == 0:
                    raise _error(
                        code=EngineErrorCode.PROVIDER_UNAVAILABLE,
                        stage=Stage.VOICE,
                        message="Voice provider returned no usable audio",
                        retryable=True,
                        provider=route.provider,
                    )
                duration = await asyncio.to_thread(self._duration_probe, str(audio_path))
                if duration <= 0:
                    raise _error(
                        code=EngineErrorCode.UNSUPPORTED_MEDIA,
                        stage=Stage.VOICE,
                        message="Generated voice audio has no measurable duration",
                        retryable=False,
                        provider=route.provider,
                    )
                raise_if_cancelled(cancellation, Stage.VOICE)
                artifact = await asyncio.to_thread(
                    self._artifacts.put_file,
                    workspace_id=request.context.workspace_id,
                    source=audio_path,
                    kind=ArtifactKind.AUDIO,
                    media_type="audio/mpeg",
                )
                usage_id = await asyncio.to_thread(
                    self._usage.record,
                    job_id=request.context.job_id,
                    stage=Stage.VOICE,
                    provider=route.provider,
                    unit="character",
                    quantity=float(len(request.script.full_narration)),
                )
            except Exception as exc:
                raise normalize_legacy_error(Stage.VOICE, route.provider, exc) from exc
        return VoiceOutput(
            audio=artifact,
            duration_seconds=duration,
            provider_usage_id=usage_id,
        )


class LegacyLocalVisualAdapter:
    """Select workspace-owned, rights-cleared uploads for each requested scene."""

    async def execute(
        self,
        request: VisualInput,
        configuration: EngineConfigurationSnapshot,
        cancellation: CancellationSignal = NEVER_CANCELLED,
    ) -> VisualOutput:
        raise_if_cancelled(cancellation, Stage.VISUALS)
        _verified_route(
            request.context.configuration_sha256,
            configuration,
            Stage.VISUALS,
            frozenset({"local_upload"}),
        )
        selected: list[SceneVisual] = []
        for scene in request.scenes:
            raise_if_cancelled(cancellation, Stage.VISUALS)
            if scene.source_preference not in {"upload", "auto"}:
                raise _error(
                    code=EngineErrorCode.INVALID_INPUT,
                    stage=Stage.VISUALS,
                    message="Local visual adapter accepts uploaded assets only",
                    retryable=False,
                    provider="local_upload",
                )
            compatible = tuple(
                asset
                for asset in scene.approved_assets
                if asset.artifact.kind in {ArtifactKind.IMAGE, ArtifactKind.VIDEO}
                and asset.artifact.workspace_id == request.context.workspace_id
            )
            if not compatible:
                raise _error(
                    code=EngineErrorCode.ASSET_UNAVAILABLE,
                    stage=Stage.VISUALS,
                    message="Scene has no rights-cleared workspace visual asset",
                    retryable=False,
                    provider="local_upload",
                )
            approved = compatible[0]
            selected.append(
                SceneVisual(
                    scene_id=scene.scene_id,
                    artifact=approved.artifact,
                    source_type="upload",
                    duration_seconds=scene.duration_seconds,
                    rights_record_id=approved.rights_record_id,
                )
            )
        return VisualOutput(scenes=tuple(selected))


def sha256_file(path: Path) -> str:
    """Small helper for artifact repository implementations."""

    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

