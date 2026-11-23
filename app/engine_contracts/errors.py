"""Stable error taxonomy exposed by engine stage adapters."""

from enum import Enum
from typing import Mapping

from pydantic import BaseModel, ConfigDict, Field

from .models import Stage


class EngineErrorCode(str, Enum):
    INVALID_INPUT = "invalid_input"
    CONFIGURATION_MISSING = "configuration_missing"
    AUTHENTICATION_FAILED = "authentication_failed"
    POLICY_REJECTED = "policy_rejected"
    RATE_LIMITED = "rate_limited"
    PROVIDER_UNAVAILABLE = "provider_unavailable"
    PROVIDER_TIMEOUT = "provider_timeout"
    ASSET_UNAVAILABLE = "asset_unavailable"
    UNSUPPORTED_MEDIA = "unsupported_media"
    QUOTA_EXCEEDED = "quota_exceeded"
    CANCELLED = "cancelled"
    RENDER_FAILED = "render_failed"
    INTERNAL = "internal"


class EngineErrorPayload(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    code: EngineErrorCode
    stage: Stage
    message: str = Field(min_length=1, max_length=500)
    retryable: bool
    provider: str | None = Field(default=None, max_length=100)
    retry_after_seconds: int | None = Field(default=None, ge=1, le=86400)
    safe_context: Mapping[str, str] = Field(default_factory=dict)


class EngineError(RuntimeError):
    """Adapter exception containing only customer-safe structured details."""

    def __init__(self, payload: EngineErrorPayload):
        super().__init__(payload.message)
        self.payload = payload

