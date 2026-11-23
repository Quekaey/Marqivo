"""Immutable request and result models at the MARQIVO engine boundary."""

import hashlib
from enum import Enum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field


Identifier = Annotated[str, Field(min_length=1, max_length=128)]


class ContractModel(BaseModel):
    """Strict value object that is safe to persist as a job snapshot."""

    model_config = ConfigDict(extra="forbid", frozen=True)


class Stage(str, Enum):
    PLANNING = "planning"
    SCRIPT = "script"
    VOICE = "voice"
    SUBTITLES = "subtitles"
    VISUALS = "visuals"
    COMPOSITION = "composition"
    EXPORT = "export"


class ArtifactKind(str, Enum):
    AUDIO = "audio"
    IMAGE = "image"
    VIDEO = "video"
    SUBTITLES = "subtitles"
    DOCUMENT = "document"
    MANIFEST = "manifest"


class JobContext(ContractModel):
    job_id: Identifier
    workspace_id: Identifier
    brand_id: Identifier
    correlation_id: Identifier
    configuration_sha256: Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]
    attempt: int = Field(default=1, ge=1)
    contract_version: Literal["1"] = "1"


class ArtifactRef(ContractModel):
    """Durable storage reference; never a public or signed download URL."""

    artifact_id: Identifier
    workspace_id: Identifier
    kind: ArtifactKind
    storage_key: Annotated[str, Field(min_length=1, max_length=1024)]
    media_type: Annotated[str, Field(min_length=1, max_length=128)]
    sha256: Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]
    version: int = Field(default=1, ge=1)


class ConfigurationOption(ContractModel):
    key: str = Field(min_length=1, max_length=100)
    value: str | int | float | bool


class ProviderRoute(ContractModel):
    stage: Stage
    provider: str = Field(min_length=1, max_length=100)
    model: str | None = Field(default=None, max_length=200)
    credential_ref: str | None = Field(default=None, min_length=1, max_length=300)
    options: tuple[ConfigurationOption, ...] = ()


class SubtitleStyleSnapshot(ContractModel):
    font_family: str = Field(min_length=1, max_length=200)
    font_size: int = Field(ge=8, le=240)
    foreground_color: str = Field(pattern=r"^#[0-9A-Fa-f]{6}$")
    stroke_color: str = Field(pattern=r"^#[0-9A-Fa-f]{6}$")
    stroke_width: float = Field(ge=0, le=20)
    position: Literal["top", "center", "bottom", "custom"] = "bottom"
    custom_position_percent: float | None = Field(default=None, ge=0, le=100)


class EngineConfigurationSnapshot(ContractModel):
    """Complete non-secret execution settings captured when a job is accepted."""

    snapshot_id: Identifier
    routes: tuple[ProviderRoute, ...] = Field(min_length=1)
    subtitle_style: SubtitleStyleSnapshot
    aspect_ratio: Literal["9:16", "1:1", "16:9"] = "9:16"
    export_quality: Literal["preview", "standard", "high"] = "standard"
    max_clip_duration_seconds: int = Field(default=5, ge=1, le=30)
    render_threads: int = Field(default=2, ge=1, le=16)

    def sha256(self) -> str:
        canonical = self.model_dump_json(exclude_none=False)
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class ContentPillar(ContractModel):
    name: str = Field(min_length=1, max_length=120)
    purpose: str = Field(min_length=1, max_length=500)


class ContentConcept(ContractModel):
    concept_id: Identifier
    title: str = Field(min_length=1, max_length=160)
    angle: str = Field(min_length=1, max_length=1000)
    call_to_action: str = Field(min_length=1, max_length=500)


class PlanningInput(ContractModel):
    context: JobContext
    objective: str = Field(min_length=1, max_length=2000)
    audience: str = Field(min_length=1, max_length=2000)
    offer: str = Field(min_length=1, max_length=2000)
    channels: tuple[str, ...] = Field(min_length=1, max_length=10)
    brand_rules: tuple[str, ...] = ()


class PlanningOutput(ContractModel):
    pillars: tuple[ContentPillar, ...] = Field(min_length=1)
    concepts: tuple[ContentConcept, ...] = Field(min_length=1)
    assumptions: tuple[str, ...] = ()


class ScriptInput(ContractModel):
    context: JobContext
    concept: ContentConcept
    duration_seconds: int = Field(ge=5, le=300)
    language: str = Field(default="en", min_length=2, max_length=32)
    brand_rules: tuple[str, ...] = ()


class ScriptScene(ContractModel):
    scene_id: Identifier
    order: int = Field(ge=1)
    narration: str = Field(min_length=1, max_length=4000)
    visual_direction: str = Field(min_length=1, max_length=2000)
    duration_seconds: float = Field(gt=0, le=120)


class ScriptOutput(ContractModel):
    title: str = Field(min_length=1, max_length=160)
    scenes: tuple[ScriptScene, ...] = Field(min_length=1)
    full_narration: str = Field(min_length=1, max_length=20000)


class VoiceInput(ContractModel):
    context: JobContext
    script: ScriptOutput
    voice_id: Identifier
    language: str = Field(default="en", min_length=2, max_length=32)
    rate: float = Field(default=1.0, ge=0.5, le=2.0)
    volume: float = Field(default=1.0, ge=0.0, le=2.0)


class VoiceOutput(ContractModel):
    audio: ArtifactRef
    duration_seconds: float = Field(gt=0)
    provider_usage_id: Identifier


class SubtitleCue(ContractModel):
    start_seconds: float = Field(ge=0)
    end_seconds: float = Field(gt=0)
    text: str = Field(min_length=1, max_length=1000)


class SubtitleInput(ContractModel):
    context: JobContext
    script: ScriptOutput
    audio: ArtifactRef
    display_mode: Literal["sentence", "word_by_word"] = "sentence"


class SubtitleOutput(ContractModel):
    subtitles: ArtifactRef
    cues: tuple[SubtitleCue, ...] = Field(min_length=1)


class VisualSceneRequest(ContractModel):
    scene_id: Identifier
    direction: str = Field(min_length=1, max_length=2000)
    duration_seconds: float = Field(gt=0, le=120)
    source_preference: Literal["stock", "upload", "generated", "auto"] = "auto"
    approved_assets: tuple["ApprovedAsset", ...] = ()


class ApprovedAsset(ContractModel):
    artifact: ArtifactRef
    rights_record_id: Identifier


class VisualInput(ContractModel):
    context: JobContext
    scenes: tuple[VisualSceneRequest, ...] = Field(min_length=1)
    aspect_ratio: Literal["9:16", "1:1", "16:9"] = "9:16"


class SceneVisual(ContractModel):
    scene_id: Identifier
    artifact: ArtifactRef
    source_type: Literal["stock", "upload", "generated"]
    duration_seconds: float = Field(gt=0)
    rights_record_id: Identifier


class VisualOutput(ContractModel):
    scenes: tuple[SceneVisual, ...] = Field(min_length=1)
    provider_usage_ids: tuple[Identifier, ...] = ()


class CompositionInput(ContractModel):
    context: JobContext
    audio: ArtifactRef
    subtitles: ArtifactRef | None = None
    visuals: VisualOutput
    aspect_ratio: Literal["9:16", "1:1", "16:9"] = "9:16"
    subtitle_preset_id: Identifier | None = None


class CompositionOutput(ContractModel):
    preview: ArtifactRef
    duration_seconds: float = Field(gt=0)
    width: int = Field(gt=0)
    height: int = Field(gt=0)


class ExportInput(ContractModel):
    context: JobContext
    composition: CompositionOutput
    format: Literal["mp4"] = "mp4"
    quality: Literal["preview", "standard", "high"] = "standard"


class ExportOutput(ContractModel):
    export: ArtifactRef
    duration_seconds: float = Field(gt=0)
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    bytes: int = Field(gt=0)

