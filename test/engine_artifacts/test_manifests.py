from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from app.engine_artifacts import (
    ArtifactManifest,
    ArtifactSource,
    RetentionPolicy,
    SQLiteArtifactManifestRepository,
)
from app.engine_contracts import ArtifactKind, ArtifactRef, Stage


NOW = datetime(2026, 11, 23, tzinfo=timezone.utc)


def _artifact(artifact_id: str, *, kind=ArtifactKind.VIDEO) -> ArtifactRef:
    extension = "mp4" if kind == ArtifactKind.VIDEO else "mp3"
    media_type = "video/mp4" if kind == ArtifactKind.VIDEO else "audio/mpeg"
    return ArtifactRef(
        artifact_id=artifact_id,
        workspace_id="workspace-1",
        kind=kind,
        storage_key=f"workspaces/workspace-1/artifacts/{artifact_id}/v1.{extension}",
        media_type=media_type,
        sha256=("a" if artifact_id == "upload-1" else "b") * 64,
    )


def _retention() -> RetentionPolicy:
    return RetentionPolicy(
        policy_id="standard-90-days",
        retain_until=NOW + timedelta(days=90),
        delete_source_when_expired=True,
    )


def _upload_manifest() -> ArtifactManifest:
    return ArtifactManifest(
        artifact=_artifact("upload-1"),
        job_id="job-1",
        command_id="upload-command",
        brand_id="brand-1",
        stage=Stage.VISUALS,
        source=ArtifactSource.UPLOAD,
        rights_record_id="rights-1",
        retention=_retention(),
        created_at=NOW,
    )


def _derived_manifest() -> ArtifactManifest:
    return ArtifactManifest(
        artifact=_artifact("export-1"),
        job_id="job-1",
        command_id="export-command",
        brand_id="brand-1",
        stage=Stage.EXPORT,
        source=ArtifactSource.DERIVED,
        source_artifact_ids=("upload-1",),
        retention=_retention(),
        created_at=NOW + timedelta(minutes=1),
    )


def test_manifest_requires_rights_for_uploaded_assets():
    with pytest.raises(ValidationError, match="rights record"):
        _upload_manifest().model_copy(update={"rights_record_id": None}).__class__(
            **{
                **_upload_manifest().model_dump(),
                "rights_record_id": None,
            }
        )


def test_manifest_registry_survives_restart_and_traces_lineage(tmp_path):
    database = tmp_path / "artifacts.sqlite3"
    repository = SQLiteArtifactManifestRepository(database)
    repository.register(_upload_manifest())
    repository.register(_derived_manifest())

    reopened = SQLiteArtifactManifestRepository(database)
    lineage = reopened.lineage("export-1")

    assert tuple(item.artifact.artifact_id for item in lineage) == (
        "export-1",
        "upload-1",
    )
    assert reopened.get("upload-1").rights_record_id == "rights-1"


def test_registration_is_idempotent_but_rejects_manifest_rewrites(tmp_path):
    repository = SQLiteArtifactManifestRepository(tmp_path / "artifacts.sqlite3")
    manifest = _upload_manifest()

    assert repository.register(manifest) == manifest
    assert repository.register(manifest) == manifest

    changed = manifest.model_copy(update={"command_id": "different-command"})
    with pytest.raises(ValueError, match="different manifest"):
        repository.register(changed)


def test_job_listing_is_scoped_by_workspace_and_job(tmp_path):
    repository = SQLiteArtifactManifestRepository(tmp_path / "artifacts.sqlite3")
    repository.register(_upload_manifest())
    repository.register(_derived_manifest())

    assert len(repository.list_for_job("workspace-1", "job-1")) == 2
    assert repository.list_for_job("another-workspace", "job-1") == ()


def test_legal_hold_cannot_request_source_deletion():
    with pytest.raises(ValidationError, match="legal hold"):
        RetentionPolicy(
            policy_id="legal-hold",
            legal_hold=True,
            delete_source_when_expired=True,
        )

