import pytest
from pydantic import ValidationError

from app.engine_contracts import (
    ArtifactKind,
    ArtifactRef,
    EngineError,
    EngineErrorCode,
    EngineErrorPayload,
    EngineConfigurationSnapshot,
    JobContext,
    PlanningInput,
    ProviderRoute,
    Stage,
    SubtitleStyleSnapshot,
)


def _context() -> JobContext:
    return JobContext(
        job_id="job-1",
        workspace_id="workspace-1",
        brand_id="brand-1",
        correlation_id="request-1",
        configuration_sha256="a" * 64,
    )


def test_job_context_is_immutable_and_serializable():
    context = _context()

    assert context.model_dump(mode="json")["contract_version"] == "1"
    with pytest.raises(ValidationError):
        context.attempt = 2


def test_contracts_reject_unknown_fields():
    with pytest.raises(ValidationError):
        PlanningInput(
            context=_context(),
            objective="Launch the offer",
            audience="Local business owners",
            offer="A campaign package",
            channels=("instagram",),
            provider_api_key="must-not-cross-the-boundary",
        )


def test_artifact_reference_requires_a_digest_and_durable_storage_key():
    artifact = ArtifactRef(
        artifact_id="artifact-1",
        workspace_id="workspace-1",
        kind=ArtifactKind.VIDEO,
        storage_key="workspaces/workspace-1/artifacts/artifact-1/v1.mp4",
        media_type="video/mp4",
        sha256="a" * 64,
    )

    assert artifact.storage_key.startswith("workspaces/workspace-1/")
    with pytest.raises(ValidationError):
        artifact.model_copy(update={"sha256": "not-a-digest"}).__class__(
            **{**artifact.model_dump(), "sha256": "not-a-digest"}
        )


def test_engine_error_has_stable_customer_safe_payload():
    payload = EngineErrorPayload(
        code=EngineErrorCode.PROVIDER_TIMEOUT,
        stage=Stage.VOICE,
        message="Voice generation timed out",
        retryable=True,
        provider="example-voice",
        retry_after_seconds=30,
        safe_context={"attempt": "2"},
    )

    error = EngineError(payload)

    assert str(error) == "Voice generation timed out"
    assert error.payload.model_dump(mode="json")["code"] == "provider_timeout"


def test_configuration_snapshot_is_deeply_immutable_and_digest_addressed():
    snapshot = EngineConfigurationSnapshot(
        snapshot_id="config-1",
        routes=(ProviderRoute(stage=Stage.VOICE, provider="edge"),),
        subtitle_style=SubtitleStyleSnapshot(
            font_family="Inter",
            font_size=64,
            foreground_color="#FFFFFF",
            stroke_color="#000000",
            stroke_width=2,
        ),
    )

    assert len(snapshot.sha256()) == 64
    with pytest.raises(ValidationError):
        snapshot.routes = ()
    with pytest.raises(TypeError):
        snapshot.routes[0] = ProviderRoute(stage=Stage.VOICE, provider="other")

