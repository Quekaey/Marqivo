"""Worker-facing product job models."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.engine_contracts import Stage


class RuntimeModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class JobLease(RuntimeModel):
    job_id: str
    workspace_id: str
    project_id: str
    stage_attempt_id: str
    stage: Stage
    attempt: int = Field(ge=1)
    configuration: dict
    configuration_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    lease_owner: str
    lease_expires_at: datetime
    cancellation_requested: bool


class JobProgressEvent(RuntimeModel):
    sequence: int = Field(ge=1)
    stage: Stage
    event_type: str
    progress: float | None = Field(default=None, ge=0, le=1)
    message: str
    payload: dict
    created_at: datetime


class RecoveryResult(RuntimeModel):
    requeued: int = Field(ge=0)
    dead_lettered: int = Field(ge=0)


class JobCreationResult(RuntimeModel):
    job_id: str
    created: bool
