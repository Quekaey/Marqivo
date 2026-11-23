"""Async interfaces implemented by provider-neutral stage adapters."""

from typing import Protocol

from .cancellation import CancellationSignal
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
        self,
        request: PlanningInput,
        configuration: EngineConfigurationSnapshot,
        cancellation: CancellationSignal,
    ) -> PlanningOutput: ...


class ScriptStage(Protocol):
    async def execute(
        self,
        request: ScriptInput,
        configuration: EngineConfigurationSnapshot,
        cancellation: CancellationSignal,
    ) -> ScriptOutput: ...


class VoiceStage(Protocol):
    async def execute(
        self,
        request: VoiceInput,
        configuration: EngineConfigurationSnapshot,
        cancellation: CancellationSignal,
    ) -> VoiceOutput: ...


class SubtitleStage(Protocol):
    async def execute(
        self,
        request: SubtitleInput,
        configuration: EngineConfigurationSnapshot,
        cancellation: CancellationSignal,
    ) -> SubtitleOutput: ...


class VisualStage(Protocol):
    async def execute(
        self,
        request: VisualInput,
        configuration: EngineConfigurationSnapshot,
        cancellation: CancellationSignal,
    ) -> VisualOutput: ...


class CompositionStage(Protocol):
    async def execute(
        self,
        request: CompositionInput,
        configuration: EngineConfigurationSnapshot,
        cancellation: CancellationSignal,
    ) -> CompositionOutput: ...


class ExportStage(Protocol):
    async def execute(
        self,
        request: ExportInput,
        configuration: EngineConfigurationSnapshot,
        cancellation: CancellationSignal,
    ) -> ExportOutput: ...

