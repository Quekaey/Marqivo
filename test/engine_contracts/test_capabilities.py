import pytest

from app.engine_contracts import (
    CancellationMode,
    CapabilityRegistry,
    CapabilityRequirement,
    CredentialRequirement,
    PriceUnit,
    ProviderCapability,
    Stage,
)


def _voice_capability(provider: str, *, maximum_duration: float = 60) -> ProviderCapability:
    return ProviderCapability(
        provider=provider,
        stages=(Stage.VOICE,),
        output_media_types=("audio/mpeg",),
        maximum_duration_seconds=maximum_duration,
        price_unit=PriceUnit.CHARACTER,
        timeout_seconds=120,
        cancellation=CancellationMode.COOPERATIVE,
        credentials=(CredentialRequirement(name="api_key"),),
    )


def test_registry_filters_without_provider_specific_branches():
    registry = CapabilityRegistry(
        (
            _voice_capability("short-voice", maximum_duration=30),
            _voice_capability("long-voice", maximum_duration=180),
            ProviderCapability(
                provider="image-provider",
                stages=(Stage.VISUALS,),
                output_media_types=("image/png",),
                aspect_ratios=("9:16", "1:1"),
                maximum_duration_seconds=10,
                price_unit=PriceUnit.IMAGE,
                timeout_seconds=180,
                cancellation=CancellationMode.UNSUPPORTED,
            ),
        )
    )

    matches = registry.matching(
        CapabilityRequirement(
            stage=Stage.VOICE,
            output_media_type="audio/mpeg",
            duration_seconds=90,
            require_cancellation=True,
        )
    )

    assert tuple(item.provider for item in matches) == ("long-voice",)


def test_registry_filters_aspect_and_cancellation_support():
    registry = CapabilityRegistry(
        (
            ProviderCapability(
                provider="generated-images",
                stages=(Stage.VISUALS,),
                output_media_types=("image/png",),
                aspect_ratios=("9:16",),
                price_unit=PriceUnit.IMAGE,
                timeout_seconds=180,
                cancellation=CancellationMode.UNSUPPORTED,
            ),
        )
    )

    assert not registry.matching(
        CapabilityRequirement(
            stage=Stage.VISUALS,
            output_media_type="image/png",
            aspect_ratio="16:9",
        )
    )
    assert not registry.matching(
        CapabilityRequirement(
            stage=Stage.VISUALS,
            output_media_type="image/png",
            aspect_ratio="9:16",
            require_cancellation=True,
        )
    )


def test_registry_rejects_duplicate_provider_ids():
    capability = _voice_capability("duplicate")

    with pytest.raises(ValueError, match="must be unique"):
        CapabilityRegistry((capability, capability))

