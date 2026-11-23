"""Stable error taxonomy exposed by engine stage adapters."""

from enum import Enum
from typing import Mapping

from pydantic import BaseModel, ConfigDict, Field, model_validator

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
    BILLING_REQUIRED = "billing_required"
    PERMISSION_DENIED = "permission_denied"
    PERMANENT_PROVIDER_ERROR = "permanent_provider_error"
    CANCELLED = "cancelled"
    RENDER_FAILED = "render_failed"
    INTERNAL = "internal"


class EngineErrorCategory(str, Enum):
    VALIDATION = "validation"
    TRANSIENT = "transient"
    PERMANENT = "permanent"
    BILLING = "billing"
    CANCELLATION = "cancellation"
    INTERNAL = "internal"


_ERROR_CATEGORIES = {
    EngineErrorCode.INVALID_INPUT: EngineErrorCategory.VALIDATION,
    EngineErrorCode.CONFIGURATION_MISSING: EngineErrorCategory.VALIDATION,
    EngineErrorCode.UNSUPPORTED_MEDIA: EngineErrorCategory.VALIDATION,
    EngineErrorCode.RATE_LIMITED: EngineErrorCategory.TRANSIENT,
    EngineErrorCode.PROVIDER_UNAVAILABLE: EngineErrorCategory.TRANSIENT,
    EngineErrorCode.PROVIDER_TIMEOUT: EngineErrorCategory.TRANSIENT,
    EngineErrorCode.ASSET_UNAVAILABLE: EngineErrorCategory.PERMANENT,
    EngineErrorCode.AUTHENTICATION_FAILED: EngineErrorCategory.PERMANENT,
    EngineErrorCode.PERMISSION_DENIED: EngineErrorCategory.PERMANENT,
    EngineErrorCode.POLICY_REJECTED: EngineErrorCategory.PERMANENT,
    EngineErrorCode.PERMANENT_PROVIDER_ERROR: EngineErrorCategory.PERMANENT,
    EngineErrorCode.RENDER_FAILED: EngineErrorCategory.PERMANENT,
    EngineErrorCode.QUOTA_EXCEEDED: EngineErrorCategory.BILLING,
    EngineErrorCode.BILLING_REQUIRED: EngineErrorCategory.BILLING,
    EngineErrorCode.CANCELLED: EngineErrorCategory.CANCELLATION,
    EngineErrorCode.INTERNAL: EngineErrorCategory.INTERNAL,
}


class EngineErrorPayload(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    code: EngineErrorCode
    stage: Stage
    message: str = Field(min_length=1, max_length=500)
    retryable: bool
    provider: str | None = Field(default=None, max_length=100)
    retry_after_seconds: int | None = Field(default=None, ge=1, le=86400)
    safe_context: Mapping[str, str] = Field(default_factory=dict)

    @property
    def category(self) -> EngineErrorCategory:
        return _ERROR_CATEGORIES[self.code]

    @model_validator(mode="after")
    def retry_matches_category(self):
        if self.retryable and self.category not in {
            EngineErrorCategory.TRANSIENT,
            EngineErrorCategory.INTERNAL,
        }:
            raise ValueError(f"{self.category.value} errors cannot be retryable")
        return self


class EngineError(RuntimeError):
    """Adapter exception containing only customer-safe structured details."""

    def __init__(self, payload: EngineErrorPayload):
        super().__init__(payload.message)
        self.payload = payload

