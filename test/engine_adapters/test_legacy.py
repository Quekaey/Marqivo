import asyncio
from pathlib import Path

import pytest

from app.engine_adapters import (
    LegacyEdgeVoiceAdapter,
    LegacyLocalVisualAdapter,
    LegacyScriptAdapter,
)
from app.engine_adapters.legacy import sha256_file
from app.engine_contracts import (
    ArtifactKind,
    ArtifactRef,
    ApprovedAsset,
    ConfigurationOption,
    ContentConcept,
    EngineConfigurationSnapshot,
    EngineError,
    EngineErrorCategory,
    EngineErrorCode,
    JobContext,
    ProviderRoute,
    ScriptInput,
    ScriptOutput,
    ScriptScene,
    Stage,
    SubtitleStyleSnapshot,
    VoiceInput,
    VisualInput,
    VisualSceneRequest,
)


def _style() -> SubtitleStyleSnapshot:
    return SubtitleStyleSnapshot(
        font_family="Inter",
        font_size=64,
        foreground_color="#FFFFFF",
        stroke_color="#000000",
        stroke_width=2,
    )


def _configuration(stage: Stage, provider: str, **options) -> EngineConfigurationSnapshot:
    return EngineConfigurationSnapshot(
        snapshot_id=f"{stage.value}-configuration",
        routes=(
            ProviderRoute(
                stage=stage,
                provider=provider,
                options=tuple(
                    ConfigurationOption(key=key, value=value)
                    for key, value in options.items()
                ),
            ),
        ),
        subtitle_style=_style(),
    )


def _context(configuration: EngineConfigurationSnapshot) -> JobContext:
    return JobContext(
        job_id="job-1",
        workspace_id="workspace-1",
        brand_id="brand-1",
        correlation_id="request-1",
        configuration_sha256=configuration.sha256(),
    )


def test_script_adapter_passes_snapshot_options_not_global_configuration():
    configuration = _configuration(Stage.SCRIPT, "openai", llm_model_name="model-a")
    captured = {}

    def generator(**kwargs):
        captured.update(kwargs)
        return "A useful campaign script."

    request = ScriptInput(
        context=_context(configuration),
        concept=ContentConcept(
            concept_id="concept-1",
            title="A better launch",
            angle="Show the customer transformation",
            call_to_action="Book a consultation",
        ),
        duration_seconds=30,
        brand_rules=("Use a confident tone.",),
    )

    result = asyncio.run(LegacyScriptAdapter(generator=generator).execute(request, configuration))

    assert result.full_narration == "A useful campaign script."
    assert captured["app_config"] == {
        "llm_provider": "openai",
        "llm_model_name": "model-a",
    }
    assert "Book a consultation" in captured["video_script_prompt"]


def test_script_adapter_rejects_a_mismatched_configuration_digest():
    configuration = _configuration(Stage.SCRIPT, "openai")
    request = ScriptInput(
        context=_context(configuration).model_copy(
            update={"configuration_sha256": "b" * 64}
        ),
        concept=ContentConcept(
            concept_id="concept-1",
            title="Title",
            angle="Angle",
            call_to_action="Act now",
        ),
        duration_seconds=30,
    )

    with pytest.raises(EngineError) as captured:
        asyncio.run(LegacyScriptAdapter(generator=lambda **_: "unused").execute(request, configuration))

    assert captured.value.payload.code == EngineErrorCode.INVALID_INPUT
    assert captured.value.payload.retryable is False


class _Artifacts:
    def put_file(self, *, workspace_id, source, kind, media_type):
        assert workspace_id == "workspace-1"
        assert kind == ArtifactKind.AUDIO
        return ArtifactRef(
            artifact_id="audio-1",
            workspace_id=workspace_id,
            kind=kind,
            storage_key="workspaces/workspace-1/artifacts/audio-1/v1.mp3",
            media_type=media_type,
            sha256=sha256_file(source),
        )


class _Usage:
    def record(self, **kwargs):
        assert kwargs["provider"] == "edge"
        assert kwargs["quantity"] > 0
        return "usage-1"


def _script() -> ScriptOutput:
    return ScriptOutput(
        title="Campaign",
        scenes=(
            ScriptScene(
                scene_id="scene-1",
                order=1,
                narration="A useful campaign script.",
                visual_direction="Show the transformation",
                duration_seconds=10,
            ),
        ),
        full_narration="A useful campaign script.",
    )


def test_edge_voice_adapter_persists_audio_and_records_usage():
    configuration = _configuration(Stage.VOICE, "edge")

    def synthesize(**kwargs):
        Path(kwargs["voice_file"]).write_bytes(b"synthetic mp3 bytes")
        return object()

    request = VoiceInput(
        context=_context(configuration),
        script=_script(),
        voice_id="en-NG-EzinneNeural",
    )
    adapter = LegacyEdgeVoiceAdapter(
        artifacts=_Artifacts(),
        usage=_Usage(),
        synthesizer=synthesize,
        duration_probe=lambda _: 9.5,
    )

    result = asyncio.run(adapter.execute(request, configuration))

    assert result.audio.artifact_id == "audio-1"
    assert result.duration_seconds == 9.5
    assert result.provider_usage_id == "usage-1"


def test_edge_voice_adapter_normalizes_empty_provider_output():
    configuration = _configuration(Stage.VOICE, "edge")
    request = VoiceInput(
        context=_context(configuration),
        script=_script(),
        voice_id="en-NG-EzinneNeural",
    )
    adapter = LegacyEdgeVoiceAdapter(
        artifacts=_Artifacts(),
        usage=_Usage(),
        synthesizer=lambda **_: None,
        duration_probe=lambda _: 0,
    )

    with pytest.raises(EngineError) as captured:
        asyncio.run(adapter.execute(request, configuration))

    assert captured.value.payload.code == EngineErrorCode.PROVIDER_UNAVAILABLE
    assert captured.value.payload.retryable is True


def test_unexpected_legacy_errors_do_not_leak_provider_details():
    configuration = _configuration(Stage.SCRIPT, "openai")

    def generator(**_):
        raise RuntimeError("secret-token=do-not-return provider body")

    request = ScriptInput(
        context=_context(configuration),
        concept=ContentConcept(
            concept_id="concept-1",
            title="Title",
            angle="Angle",
            call_to_action="Act now",
        ),
        duration_seconds=30,
    )

    with pytest.raises(EngineError) as captured:
        asyncio.run(LegacyScriptAdapter(generator=generator).execute(request, configuration))

    assert "secret-token" not in captured.value.payload.message
    assert captured.value.payload.code == EngineErrorCode.PROVIDER_UNAVAILABLE
    assert captured.value.payload.category == EngineErrorCategory.TRANSIENT


class _Cancelled:
    def is_cancelled(self):
        return True


def test_script_adapter_stops_before_provider_call_when_cancelled():
    configuration = _configuration(Stage.SCRIPT, "openai")
    called = False

    def generator(**_):
        nonlocal called
        called = True
        return "unused"

    request = ScriptInput(
        context=_context(configuration),
        concept=ContentConcept(
            concept_id="concept-1",
            title="Title",
            angle="Angle",
            call_to_action="Act now",
        ),
        duration_seconds=30,
    )

    with pytest.raises(EngineError) as captured:
        asyncio.run(
            LegacyScriptAdapter(generator=generator).execute(
                request, configuration, _Cancelled()
            )
        )

    assert called is False
    assert captured.value.payload.code == EngineErrorCode.CANCELLED
    assert captured.value.payload.category == EngineErrorCategory.CANCELLATION


def _visual_artifact(workspace_id: str = "workspace-1") -> ArtifactRef:
    return ArtifactRef(
        artifact_id="visual-1",
        workspace_id=workspace_id,
        kind=ArtifactKind.VIDEO,
        storage_key=f"workspaces/{workspace_id}/artifacts/visual-1/v1.mp4",
        media_type="video/mp4",
        sha256="c" * 64,
    )


def test_local_visual_adapter_requires_workspace_owned_rights_cleared_assets():
    configuration = _configuration(Stage.VISUALS, "local_upload")
    request = VisualInput(
        context=_context(configuration),
        scenes=(
            VisualSceneRequest(
                scene_id="scene-1",
                direction="Show the finished service",
                duration_seconds=5,
                source_preference="upload",
                approved_assets=(
                    ApprovedAsset(
                        artifact=_visual_artifact(),
                        rights_record_id="rights-1",
                    ),
                ),
            ),
        ),
    )

    result = asyncio.run(LegacyLocalVisualAdapter().execute(request, configuration))

    assert result.scenes[0].artifact.artifact_id == "visual-1"
    assert result.scenes[0].rights_record_id == "rights-1"
    assert result.scenes[0].source_type == "upload"


def test_local_visual_adapter_rejects_cross_workspace_assets():
    configuration = _configuration(Stage.VISUALS, "local_upload")
    request = VisualInput(
        context=_context(configuration),
        scenes=(
            VisualSceneRequest(
                scene_id="scene-1",
                direction="Show the finished service",
                duration_seconds=5,
                approved_assets=(
                    ApprovedAsset(
                        artifact=_visual_artifact("another-workspace"),
                        rights_record_id="rights-1",
                    ),
                ),
            ),
        ),
    )

    with pytest.raises(EngineError) as captured:
        asyncio.run(LegacyLocalVisualAdapter().execute(request, configuration))

    assert captured.value.payload.code == EngineErrorCode.ASSET_UNAVAILABLE
    assert captured.value.payload.retryable is False

