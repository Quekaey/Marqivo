"""Adapters that place inherited engine services behind MARQIVO contracts."""

from .generated_visual import (
    GeneratedAssetRightsRecorder,
    GeneratedImageGateway,
    GeneratedImageVisualAdapter,
)
from .legacy import (
    ArtifactRepository,
    LegacyEdgeVoiceAdapter,
    LegacyLocalVisualAdapter,
    LegacyScriptAdapter,
    UsageRecorder,
    normalize_legacy_error,
)

__all__ = [
    "ArtifactRepository",
    "GeneratedAssetRightsRecorder",
    "GeneratedImageGateway",
    "GeneratedImageVisualAdapter",
    "LegacyEdgeVoiceAdapter",
    "LegacyLocalVisualAdapter",
    "LegacyScriptAdapter",
    "UsageRecorder",
    "normalize_legacy_error",
]

