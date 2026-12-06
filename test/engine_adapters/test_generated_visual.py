import asyncio
from pathlib import Path

import pytest

from app.engine_adapters import GeneratedImageVisualAdapter
from app.engine_adapters.legacy import sha256_file
from app.engine_contracts import (
    ArtifactKind,
    ArtifactRef,
    EngineConfigurationSnapshot,
    EngineError,
    EngineErrorCode,
    JobContext,
    ProviderRoute,
    Stage,
    SubtitleStyleSnapshot,
    VisualInput,
    VisualSceneRequest,
)


def configuration() -> EngineConfigurationSnapshot:
    return EngineConfigurationSnapshot(
        snapshot_id="generated-images",
        routes=(
            ProviderRoute(
                stage=Stage.VISUALS,
                provider="selected-image-provider",
                model="image-model-v1",
                credential_ref="credentials/image-provider",
            ),
        ),
        subtitle_style=SubtitleStyleSnapshot(
            font_family="Inter",
            font_size=64,
            foreground_color="#FFFFFF",
            stroke_color="#000000",
            stroke_width=2,
        ),
    )


def request(config, scenes=2) -> VisualInput:
    return VisualInput(
        context=JobContext(
            job_id="job-1",
            workspace_id="workspace-1",
            brand_id="brand-1",
            correlation_id="request-1",
            configuration_sha256=config.sha256(),
            attempt=2,
        ),
        scenes=tuple(
            VisualSceneRequest(
                scene_id=f"scene-{index}",
                direction=f"Show campaign moment {index}",
                duration_seconds=5,
                source_preference="generated",
            )
            for index in range(1, scenes + 1)
        ),
    )


class Gateway:
    def __init__(self, directory: Path):
        self.directory = directory
        self.calls = []

    def generate(self, **kwargs):
        self.calls.append(kwargs)
        path = self.directory / f"image-{len(self.calls)}.png"
        path.write_bytes(b"generated image")
        return path


class Artifacts:
    def __init__(self):
        self.calls = []

    def put_file(self, *, workspace_id, source, kind, media_type):
        self.calls.append((workspace_id, source, kind, media_type))
        return ArtifactRef(
            artifact_id=f"artifact-{len(self.calls)}",
            workspace_id=workspace_id,
            kind=kind,
            storage_key=f"workspaces/{workspace_id}/generated/{source.name}",
            media_type=media_type,
            sha256=sha256_file(source),
        )


class Rights:
    def __init__(self):
        self.calls = []

    def record_generated(self, **kwargs):
        self.calls.append(kwargs)
        return f"rights-{len(self.calls)}"


class Usage:
    def __init__(self):
        self.calls = []

    def record(self, **kwargs):
        self.calls.append(kwargs)
        return f"usage-{len(self.calls)}"


def adapter(tmp_path):
    gateway = Gateway(tmp_path)
    artifacts = Artifacts()
    rights = Rights()
    usage = Usage()
    return (
        GeneratedImageVisualAdapter(
            artifacts=artifacts,
            usage=usage,
            rights=rights,
            gateway=gateway,
            supported_providers=frozenset({"selected-image-provider"}),
        ),
        gateway,
        artifacts,
        rights,
        usage,
    )


def test_generated_visuals_are_traceable_and_workspace_owned(tmp_path):
    config = configuration()
    subject, gateway, artifacts, rights, usage = adapter(tmp_path)

    result = asyncio.run(subject.execute(request(config), config))

    assert len(result.scenes) == 2
    assert result.provider_usage_ids == ("usage-1", "usage-2")
    assert all(scene.source_type == "generated" for scene in result.scenes)
    assert all(scene.artifact.workspace_id == "workspace-1" for scene in result.scenes)
    assert [call["idempotency_key"] for call in gateway.calls] == [
        "job-1:scene-1",
        "job-1:scene-2",
    ]
    assert all(call[2] is ArtifactKind.IMAGE for call in artifacts.calls)
    assert [call["artifact_id"] for call in rights.calls] == [
        "artifact-1",
        "artifact-2",
    ]
    assert all(call["quantity"] == 1.0 for call in usage.calls)


class CancelAfterFirst:
    def __init__(self, gateway):
        self.gateway = gateway

    def is_cancelled(self):
        return len(self.gateway.calls) == 1


def test_cancellation_stops_before_another_paid_generation(tmp_path):
    config = configuration()
    subject, gateway, artifacts, rights, usage = adapter(tmp_path)

    with pytest.raises(EngineError) as captured:
        asyncio.run(
            subject.execute(request(config), config, CancelAfterFirst(gateway))
        )

    assert captured.value.payload.code is EngineErrorCode.CANCELLED
    assert len(gateway.calls) == 1
    assert artifacts.calls == []
    assert rights.calls == []
    assert usage.calls == []


def test_empty_provider_result_is_retryable_and_not_recorded(tmp_path):
    config = configuration()
    subject, gateway, artifacts, rights, usage = adapter(tmp_path)
    gateway.generate = lambda **_: tmp_path / "missing.png"

    with pytest.raises(EngineError) as captured:
        asyncio.run(subject.execute(request(config, scenes=1), config))

    assert captured.value.payload.code is EngineErrorCode.PROVIDER_UNAVAILABLE
    assert captured.value.payload.retryable
    assert artifacts.calls == []
    assert rights.calls == []
    assert usage.calls == []
