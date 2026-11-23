"""Adapters that place inherited engine services behind MARQIVO contracts."""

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
    "LegacyEdgeVoiceAdapter",
    "LegacyLocalVisualAdapter",
    "LegacyScriptAdapter",
    "UsageRecorder",
    "normalize_legacy_error",
]

