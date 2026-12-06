"""Provider-neutral generated-image adapter with paid-call safety boundaries."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any, Protocol

from app.engine_contracts import (
    ArtifactKind,
    CancellationSignal,
    EngineConfigurationSnapshot,
    EngineErrorCode,
    NEVER_CANCELLED,
    SceneVisual,
    Stage,
    VisualInput,
    VisualOutput,
    raise_if_cancelled,
)

from .legacy import (
    ArtifactRepository,
    UsageRecorder,
    _error,
    _route_options,
    _verified_route,
    normalize_legacy_error,
)


class GeneratedImageGateway(Protocol):
    """Credential-resolving gateway implemented by a selected image provider."""

    def generate(
        self,
        *,
        prompt: str,
        aspect_ratio: str,
        model: str | None,
        credential_ref: str | None,
        options: dict[str, Any],
        idempotency_key: str,
    ) -> Path: ...


class GeneratedAssetRightsRecorder(Protocol):
    def record_generated(
        self,
        *,
        workspace_id: str,
        job_id: str,
        scene_id: str,
        provider: str,
        model: str | None,
        prompt: str,
        artifact_id: str,
    ) -> str: ...


class GeneratedImageVisualAdapter:
    """Generate one traceable image per scene through a provider gateway."""

    def __init__(
        self,
        *,
        artifacts: ArtifactRepository,
        usage: UsageRecorder,
        rights: GeneratedAssetRightsRecorder,
        gateway: GeneratedImageGateway,
        supported_providers: frozenset[str],
    ):
        if not supported_providers:
            raise ValueError("at least one generated-image provider is required")
        self._artifacts = artifacts
        self._usage = usage
        self._rights = rights
        self._gateway = gateway
        self._supported_providers = supported_providers

    async def execute(
        self,
        request: VisualInput,
        configuration: EngineConfigurationSnapshot,
        cancellation: CancellationSignal = NEVER_CANCELLED,
    ) -> VisualOutput:
        raise_if_cancelled(cancellation, Stage.VISUALS)
        route = _verified_route(
            request.context.configuration_sha256,
            configuration,
            Stage.VISUALS,
            self._supported_providers,
        )
        options = _route_options(route)
        visuals: list[SceneVisual] = []
        usage_ids: list[str] = []
        for scene in request.scenes:
            raise_if_cancelled(cancellation, Stage.VISUALS)
            if scene.source_preference not in {"generated", "auto"}:
                raise _error(
                    code=EngineErrorCode.INVALID_INPUT,
                    stage=Stage.VISUALS,
                    message="Generated visual adapter accepts generated scenes only",
                    retryable=False,
                    provider=route.provider,
                )
            request_key = f"{request.context.job_id}:{scene.scene_id}"
            try:
                image_path = await asyncio.to_thread(
                    self._gateway.generate,
                    prompt=scene.direction,
                    aspect_ratio=request.aspect_ratio,
                    model=route.model,
                    credential_ref=route.credential_ref,
                    options=options,
                    idempotency_key=request_key,
                )
                if not image_path.is_file() or image_path.stat().st_size == 0:
                    raise _error(
                        code=EngineErrorCode.PROVIDER_UNAVAILABLE,
                        stage=Stage.VISUALS,
                        message="Image provider returned no usable image",
                        retryable=True,
                        provider=route.provider,
                    )
                raise_if_cancelled(cancellation, Stage.VISUALS)
                artifact = await asyncio.to_thread(
                    self._artifacts.put_file,
                    workspace_id=request.context.workspace_id,
                    source=image_path,
                    kind=ArtifactKind.IMAGE,
                    media_type="image/png",
                )
                rights_record_id = await asyncio.to_thread(
                    self._rights.record_generated,
                    workspace_id=request.context.workspace_id,
                    job_id=request.context.job_id,
                    scene_id=scene.scene_id,
                    provider=route.provider,
                    model=route.model,
                    prompt=scene.direction,
                    artifact_id=artifact.artifact_id,
                )
                usage_id = await asyncio.to_thread(
                    self._usage.record,
                    job_id=request.context.job_id,
                    stage=Stage.VISUALS,
                    provider=route.provider,
                    unit="image",
                    quantity=1.0,
                )
            except Exception as exc:
                raise normalize_legacy_error(Stage.VISUALS, route.provider, exc) from exc
            visuals.append(
                SceneVisual(
                    scene_id=scene.scene_id,
                    artifact=artifact,
                    source_type="generated",
                    duration_seconds=scene.duration_seconds,
                    rights_record_id=rights_record_id,
                )
            )
            usage_ids.append(usage_id)
        return VisualOutput(scenes=tuple(visuals), provider_usage_ids=tuple(usage_ids))
