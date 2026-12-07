"""Rights-aware stock visual adapter for provider gateways."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any, Protocol

from pydantic import Field, model_validator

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
from app.engine_contracts.models import ContractModel

from .legacy import (
    ArtifactRepository,
    UsageRecorder,
    _error,
    _route_options,
    _verified_route,
    normalize_legacy_error,
)


class StockAssetResult(ContractModel):
    path: Path
    kind: ArtifactKind
    media_type: str = Field(min_length=1, max_length=128)
    provider_asset_id: str = Field(min_length=1, max_length=300)
    source_url: str = Field(min_length=1, max_length=2000)
    license_code: str = Field(min_length=1, max_length=300)
    creator_name: str | None = Field(default=None, max_length=300)
    duration_seconds: float = Field(gt=0)

    @model_validator(mode="after")
    def supported_kind(self):
        if self.kind not in {ArtifactKind.IMAGE, ArtifactKind.VIDEO}:
            raise ValueError("stock result must be an image or video")
        return self


class StockVisualGateway(Protocol):
    """Search and download one licensed stock asset for a scene."""

    def acquire(
        self,
        *,
        query: str,
        aspect_ratio: str,
        minimum_duration_seconds: float,
        credential_ref: str | None,
        options: dict[str, Any],
        idempotency_key: str,
    ) -> StockAssetResult: ...


class StockAssetRightsRecorder(Protocol):
    def record_stock(
        self,
        *,
        workspace_id: str,
        job_id: str,
        scene_id: str,
        provider: str,
        provider_asset_id: str,
        source_url: str,
        license_code: str,
        creator_name: str | None,
        artifact_id: str,
    ) -> str: ...


class StockVisualAdapter:
    """Acquire licensed stock assets and preserve their source provenance."""

    def __init__(
        self,
        *,
        artifacts: ArtifactRepository,
        usage: UsageRecorder,
        rights: StockAssetRightsRecorder,
        gateway: StockVisualGateway,
        supported_providers: frozenset[str],
    ):
        if not supported_providers:
            raise ValueError("at least one stock provider is required")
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
            if scene.source_preference not in {"stock", "auto"}:
                raise _error(
                    code=EngineErrorCode.INVALID_INPUT,
                    stage=Stage.VISUALS,
                    message="Stock visual adapter accepts stock scenes only",
                    retryable=False,
                    provider=route.provider,
                )
            try:
                result = await asyncio.to_thread(
                    self._gateway.acquire,
                    query=scene.direction,
                    aspect_ratio=request.aspect_ratio,
                    minimum_duration_seconds=scene.duration_seconds,
                    credential_ref=route.credential_ref,
                    options=options,
                    idempotency_key=f"{request.context.job_id}:{scene.scene_id}",
                )
                if not result.path.is_file() or result.path.stat().st_size == 0:
                    raise _error(
                        code=EngineErrorCode.ASSET_UNAVAILABLE,
                        stage=Stage.VISUALS,
                        message="Stock provider returned no usable asset",
                        retryable=True,
                        provider=route.provider,
                    )
                if result.duration_seconds < scene.duration_seconds:
                    raise _error(
                        code=EngineErrorCode.UNSUPPORTED_MEDIA,
                        stage=Stage.VISUALS,
                        message="Stock asset is shorter than the requested scene",
                        retryable=False,
                        provider=route.provider,
                    )
                raise_if_cancelled(cancellation, Stage.VISUALS)
                artifact = await asyncio.to_thread(
                    self._artifacts.put_file,
                    workspace_id=request.context.workspace_id,
                    source=result.path,
                    kind=result.kind,
                    media_type=result.media_type,
                )
                rights_record_id = await asyncio.to_thread(
                    self._rights.record_stock,
                    workspace_id=request.context.workspace_id,
                    job_id=request.context.job_id,
                    scene_id=scene.scene_id,
                    provider=route.provider,
                    provider_asset_id=result.provider_asset_id,
                    source_url=result.source_url,
                    license_code=result.license_code,
                    creator_name=result.creator_name,
                    artifact_id=artifact.artifact_id,
                )
                usage_id = await asyncio.to_thread(
                    self._usage.record,
                    job_id=request.context.job_id,
                    stage=Stage.VISUALS,
                    provider=route.provider,
                    unit="request",
                    quantity=1.0,
                )
            except Exception as exc:
                raise normalize_legacy_error(Stage.VISUALS, route.provider, exc) from exc
            visuals.append(
                SceneVisual(
                    scene_id=scene.scene_id,
                    artifact=artifact,
                    source_type="stock",
                    duration_seconds=scene.duration_seconds,
                    rights_record_id=rights_record_id,
                )
            )
            usage_ids.append(usage_id)
        return VisualOutput(scenes=tuple(visuals), provider_usage_ids=tuple(usage_ids))
