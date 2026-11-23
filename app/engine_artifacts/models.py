"""Ownership, provenance, and retention records for engine artifacts."""

from datetime import datetime
from enum import Enum

from pydantic import Field, model_validator

from app.engine_contracts import ArtifactRef, Stage
from app.engine_contracts.models import ContractModel, Identifier


class ArtifactSource(str, Enum):
    UPLOAD = "upload"
    STOCK = "stock"
    GENERATED = "generated"
    DERIVED = "derived"


class RetentionPolicy(ContractModel):
    policy_id: Identifier
    retain_until: datetime | None = None
    legal_hold: bool = False
    delete_source_when_expired: bool = False

    @model_validator(mode="after")
    def legal_hold_prevents_source_deletion(self):
        if self.legal_hold and self.delete_source_when_expired:
            raise ValueError("legal hold cannot delete the source artifact")
        return self


class ArtifactManifest(ContractModel):
    artifact: ArtifactRef
    job_id: Identifier
    command_id: Identifier
    brand_id: Identifier
    stage: Stage
    source: ArtifactSource
    source_provider: str | None = Field(default=None, max_length=100)
    source_artifact_ids: tuple[Identifier, ...] = ()
    rights_record_id: Identifier | None = None
    retention: RetentionPolicy
    created_at: datetime

    @model_validator(mode="after")
    def validate_provenance(self):
        if self.source in {ArtifactSource.UPLOAD, ArtifactSource.STOCK}:
            if self.rights_record_id is None:
                raise ValueError("uploaded and stock artifacts require a rights record")
        if self.source == ArtifactSource.DERIVED and not self.source_artifact_ids:
            raise ValueError("derived artifacts require source artifact IDs")
        if self.source == ArtifactSource.GENERATED and not self.source_provider:
            raise ValueError("generated artifacts require a source provider")
        return self

