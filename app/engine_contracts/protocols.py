"""Async interfaces implemented by provider-neutral stage adapters."""

from typing import Protocol

from .models import (
    CompositionInput,
    CompositionOutput,
    ExportInput,
    ExportOutput,
    PlanningInput,
    PlanningOutput,
    ScriptInput,
    ScriptOutput,
    SubtitleInput,
    SubtitleOutput,
    VisualInput,
    VisualOutput,
    VoiceInput,
    VoiceOutput,
)


class PlanningStage(Protocol):
    async def execute(self, request: PlanningInput) -> PlanningOutput: ...


class ScriptStage(Protocol):
    async def execute(self, request: ScriptInput) -> ScriptOutput: ...


class VoiceStage(Protocol):
    async def execute(self, request: VoiceInput) -> VoiceOutput: ...


class SubtitleStage(Protocol):
    async def execute(self, request: SubtitleInput) -> SubtitleOutput: ...


class VisualStage(Protocol):
    async def execute(self, request: VisualInput) -> VisualOutput: ...


class CompositionStage(Protocol):
    async def execute(self, request: CompositionInput) -> CompositionOutput: ...


class ExportStage(Protocol):
    async def execute(self, request: ExportInput) -> ExportOutput: ...

