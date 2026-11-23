"""Typed durable command envelopes for independently executable stages."""

from datetime import datetime
from enum import Enum
from typing import Annotated

from pydantic import Field, model_validator

from app.engine_contracts import (
    CompositionInput,
    CompositionOutput,
    EngineErrorPayload,
    ExportInput,
    ExportOutput,
    PlanningInput,
    PlanningOutput,
    ScriptInput,
    ScriptOutput,
    Stage,
    SubtitleInput,
    SubtitleOutput,
    VisualInput,
    VisualOutput,
    VoiceInput,
    VoiceOutput,
)
from app.engine_contracts.models import ContractModel, Identifier


StageInput = (
    PlanningInput
    | ScriptInput
    | VoiceInput
    | SubtitleInput
    | VisualInput
    | CompositionInput
    | ExportInput
)
StageOutput = (
    PlanningOutput
    | ScriptOutput
    | VoiceOutput
    | SubtitleOutput
    | VisualOutput
    | CompositionOutput
    | ExportOutput
)


INPUT_TYPES = {
    Stage.PLANNING: PlanningInput,
    Stage.SCRIPT: ScriptInput,
    Stage.VOICE: VoiceInput,
    Stage.SUBTITLES: SubtitleInput,
    Stage.VISUALS: VisualInput,
    Stage.COMPOSITION: CompositionInput,
    Stage.EXPORT: ExportInput,
}
OUTPUT_TYPES = {
    Stage.PLANNING: PlanningOutput,
    Stage.SCRIPT: ScriptOutput,
    Stage.VOICE: VoiceOutput,
    Stage.SUBTITLES: SubtitleOutput,
    Stage.VISUALS: VisualOutput,
    Stage.COMPOSITION: CompositionOutput,
    Stage.EXPORT: ExportOutput,
}


class CommandStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


class StageCommand(ContractModel):
    command_id: Identifier
    job_id: Identifier
    stage: Stage
    input: StageInput
    max_attempts: int = Field(default=3, ge=1, le=10)

    @model_validator(mode="after")
    def input_matches_stage(self):
        if not isinstance(self.input, INPUT_TYPES[self.stage]):
            raise ValueError(f"input does not match {self.stage.value} stage")
        if self.input.context.job_id != self.job_id:
            raise ValueError("command and input job IDs must match")
        return self


class StageCommandRecord(ContractModel):
    command: StageCommand
    status: CommandStatus
    attempts: int = Field(ge=0)
    output: StageOutput | None = None
    error: EngineErrorPayload | None = None
    created_at: Annotated[datetime, Field()]
    updated_at: Annotated[datetime, Field()]

    @model_validator(mode="after")
    def terminal_payload_matches_status(self):
        if self.output is not None and not isinstance(
            self.output, OUTPUT_TYPES[self.command.stage]
        ):
            raise ValueError("output does not match command stage")
        if self.status == CommandStatus.SUCCEEDED and self.output is None:
            raise ValueError("succeeded command requires output")
        if self.status == CommandStatus.FAILED and self.error is None:
            raise ValueError("failed command requires error")
        if self.output is not None and self.error is not None:
            raise ValueError("command cannot contain both output and error")
        return self

