"""Async interfaces implemented by provider-neutral stage adapters."""

from typing import Protocol

from .models import (
    CompositionInput,
    CompositionOutput,
    EngineConfigurationSnapshot,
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
    async def execute(
        self, request: PlanningInput, configuration: EngineConfigurationSnapshot
    ) -> PlanningOutput: ...


class ScriptStage(Protocol):
    async def execute(
        self, request: ScriptInput, configuration: EngineConfigurationSnapshot
    ) -> ScriptOutput: ...


class VoiceStage(Protocol):
    async def execute(
        self, request: VoiceInput, configuration: EngineConfigurationSnapshot
    ) -> VoiceOutput: ...


class SubtitleStage(Protocol):
    async def execute(
        self, request: SubtitleInput, configuration: EngineConfigurationSnapshot
    ) -> SubtitleOutput: ...


class VisualStage(Protocol):
    async def execute(
        self, request: VisualInput, configuration: EngineConfigurationSnapshot
    ) -> VisualOutput: ...


class CompositionStage(Protocol):
    async def execute(
        self, request: CompositionInput, configuration: EngineConfigurationSnapshot
    ) -> CompositionOutput: ...


class ExportStage(Protocol):
    async def execute(
        self, request: ExportInput, configuration: EngineConfigurationSnapshot
    ) -> ExportOutput: ...

