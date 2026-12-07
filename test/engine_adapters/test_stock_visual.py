import asyncio
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.engine_adapters import StockAssetResult, StockVisualAdapter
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
        snapshot_id="stock-visuals",
        routes=(
            ProviderRoute(
                stage=Stage.VISUALS,
                provider="selected-stock-provider",
                credential_ref="credentials/stock-provider",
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


def request(config, *, source="stock", scenes=2) -> VisualInput:
    return VisualInput(
        context=JobContext(
            job_id="job-1",
            workspace_id="workspace-1",
            brand_id="brand-1",
            correlation_id="request-1",
            configuration_sha256=config.sha256(),
        ),
        scenes=tuple(
            VisualSceneRequest(
                scene_id=f"scene-{index}",
                direction=f"Show local business scene {index}",
                duration_seconds=5,
                source_preference=source,
            )
            for index in range(1, scenes + 1)
        ),
    )


class Gateway:
    def __init__(self, directory: Path):
        self.directory = directory
        self.calls = []

    def acquire(self, **kwargs):
        self.calls.append(kwargs)
        path = self.directory / f"stock-{len(self.calls)}.mp4"
        path.write_bytes(b"stock video")
        return StockAssetResult(
            path=path,
            kind=ArtifactKind.VIDEO,
            media_type="video/mp4",
            provider_asset_id=f"provider-{len(self.calls)}",
            source_url=f"https://stock.example/assets/{len(self.calls)}",
            license_code="provider-standard-license",
            creator_name="Example Creator",
            duration_seconds=8,
        )


class Artifacts:
    def __init__(self):
        self.calls = []

    def put_file(self, *, workspace_id, source, kind, media_type):
        self.calls.append((workspace_id, source, kind, media_type))
        return ArtifactRef(
            artifact_id=f"artifact-{len(self.calls)}",
            workspace_id=workspace_id,
            kind=kind,
            storage_key=f"workspaces/{workspace_id}/stock/{source.name}",
            media_type=media_type,
            sha256=sha256_file(source),
        )


class Rights:
    def __init__(self):
        self.calls = []

    def record_stock(self, **kwargs):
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
        StockVisualAdapter(
            artifacts=artifacts,
            usage=usage,
            rights=rights,
            gateway=gateway,
            supported_providers=frozenset({"selected-stock-provider"}),
        ),
        gateway,
        artifacts,
        rights,
        usage,
    )


def test_stock_assets_preserve_license_and_source_provenance(tmp_path):
    config = configuration()
    subject, gateway, artifacts, rights, usage = adapter(tmp_path)

    result = asyncio.run(subject.execute(request(config), config))

    assert len(result.scenes) == 2
    assert result.provider_usage_ids == ("usage-1", "usage-2")
    assert all(scene.source_type == "stock" for scene in result.scenes)
    assert [call["idempotency_key"] for call in gateway.calls] == [
        "job-1:scene-1",
        "job-1:scene-2",
    ]
    assert rights.calls[0]["provider_asset_id"] == "provider-1"
    assert rights.calls[0]["license_code"] == "provider-standard-license"
    assert rights.calls[0]["source_url"].startswith("https://stock.example/")
    assert all(call[0] == "workspace-1" for call in artifacts.calls)
    assert all(call["unit"] == "request" for call in usage.calls)


def test_stock_result_requires_license_and_supported_media(tmp_path):
    with pytest.raises(ValidationError):
        StockAssetResult(
            path=tmp_path / "asset.mp4",
            kind=ArtifactKind.AUDIO,
            media_type="audio/mpeg",
            provider_asset_id="asset-1",
            source_url="https://stock.example/asset-1",
            license_code="",
            duration_seconds=5,
        )


def test_non_stock_scene_is_rejected_before_gateway_call(tmp_path):
    config = configuration()
    subject, gateway, artifacts, rights, usage = adapter(tmp_path)

    with pytest.raises(EngineError) as captured:
        asyncio.run(subject.execute(request(config, source="generated"), config))

    assert captured.value.payload.code is EngineErrorCode.INVALID_INPUT
    assert gateway.calls == []
    assert artifacts.calls == []
    assert rights.calls == []
    assert usage.calls == []


def test_asset_shorter_than_scene_is_rejected_before_persistence(tmp_path):
    config = configuration()
    subject, gateway, artifacts, rights, usage = adapter(tmp_path)
    original_acquire = gateway.acquire

    def acquire_short(**kwargs):
        return original_acquire(**kwargs).model_copy(update={"duration_seconds": 2})

    gateway.acquire = acquire_short
    with pytest.raises(EngineError) as captured:
        asyncio.run(subject.execute(request(config, scenes=1), config))

    assert captured.value.payload.code is EngineErrorCode.UNSUPPORTED_MEDIA
    assert artifacts.calls == []
    assert rights.calls == []
    assert usage.calls == []


class CancelAfterFirst:
    def __init__(self, gateway):
        self.gateway = gateway

    def is_cancelled(self):
        return len(self.gateway.calls) == 1


def test_cancellation_stops_before_persisting_or_requesting_another_asset(tmp_path):
    config = configuration()
    subject, gateway, artifacts, rights, usage = adapter(tmp_path)

    with pytest.raises(EngineError) as captured:
        asyncio.run(subject.execute(request(config), config, CancelAfterFirst(gateway)))

    assert captured.value.payload.code is EngineErrorCode.CANCELLED
    assert len(gateway.calls) == 1
    assert artifacts.calls == []
    assert rights.calls == []
    assert usage.calls == []
