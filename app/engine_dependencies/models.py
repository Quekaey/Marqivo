"""Models for selective artifact invalidation."""

from enum import Enum

from pydantic import Field, model_validator

from app.engine_contracts import Stage
from app.engine_contracts.models import ContractModel, Identifier


class EditComponent(str, Enum):
    NARRATION = "narration"
    VISUAL_DIRECTION = "visual_direction"
    VOICE_SELECTION = "voice_selection"
    TIMING = "timing"
    SUBTITLE_STYLE = "subtitle_style"


class ArtifactDependency(ContractModel):
    artifact_id: Identifier
    workspace_id: Identifier
    job_id: Identifier
    stage: Stage
    scene_id: Identifier | None = None
    depends_on: tuple[Identifier, ...] = ()

    @model_validator(mode="after")
    def cannot_depend_on_itself(self):
        if self.artifact_id in self.depends_on:
            raise ValueError("artifact cannot depend on itself")
        if len(self.depends_on) != len(set(self.depends_on)):
            raise ValueError("artifact dependencies must be unique")
        return self


class InvalidationPlan(ContractModel):
    workspace_id: Identifier
    job_id: Identifier
    component: EditComponent | None = None
    scene_id: Identifier | None = None
    root_artifact_ids: tuple[Identifier, ...]
    invalidated_artifact_ids: tuple[Identifier, ...]
    preserved_artifact_ids: tuple[Identifier, ...]
    reason: str = Field(min_length=1, max_length=500)

