"""Provider capability metadata and deterministic routing filters."""

from enum import Enum

from pydantic import Field

from .models import ContractModel, Identifier, Stage


class PriceUnit(str, Enum):
    FREE = "free"
    REQUEST = "request"
    CHARACTER = "character"
    SECOND = "second"
    IMAGE = "image"
    TOKEN = "token"


class CancellationMode(str, Enum):
    UNSUPPORTED = "unsupported"
    COOPERATIVE = "cooperative"
    PROVIDER = "provider"


class CredentialRequirement(ContractModel):
    name: Identifier
    secret: bool = True
    required: bool = True


class ProviderCapability(ContractModel):
    provider: Identifier
    stages: tuple[Stage, ...] = Field(min_length=1)
    output_media_types: tuple[str, ...] = Field(min_length=1)
    aspect_ratios: tuple[str, ...] = ()
    maximum_duration_seconds: float | None = Field(default=None, gt=0)
    price_unit: PriceUnit
    timeout_seconds: int = Field(ge=1, le=86400)
    cancellation: CancellationMode
    credentials: tuple[CredentialRequirement, ...] = ()


class CapabilityRequirement(ContractModel):
    stage: Stage
    output_media_type: str = Field(min_length=1, max_length=128)
    aspect_ratio: str | None = Field(default=None, max_length=16)
    duration_seconds: float | None = Field(default=None, gt=0)
    require_cancellation: bool = False


class CapabilityRegistry:
    """Immutable registry used by routing code without UI-specific branches."""

    def __init__(self, capabilities: tuple[ProviderCapability, ...]):
        providers = [capability.provider for capability in capabilities]
        if len(providers) != len(set(providers)):
            raise ValueError("provider capability IDs must be unique")
        self._capabilities = capabilities

    @property
    def capabilities(self) -> tuple[ProviderCapability, ...]:
        return self._capabilities

    def matching(self, requirement: CapabilityRequirement) -> tuple[ProviderCapability, ...]:
        matches = []
        for capability in self._capabilities:
            if requirement.stage not in capability.stages:
                continue
            if requirement.output_media_type not in capability.output_media_types:
                continue
            if requirement.aspect_ratio and requirement.aspect_ratio not in capability.aspect_ratios:
                continue
            if (
                requirement.duration_seconds is not None
                and capability.maximum_duration_seconds is not None
                and requirement.duration_seconds > capability.maximum_duration_seconds
            ):
                continue
            if requirement.require_cancellation and capability.cancellation == CancellationMode.UNSUPPORTED:
                continue
            matches.append(capability)
        return tuple(matches)

