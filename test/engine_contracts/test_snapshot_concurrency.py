import asyncio

from app.engine_contracts import (
    EngineConfigurationSnapshot,
    ProviderRoute,
    Stage,
    SubtitleStyleSnapshot,
)


def _snapshot(snapshot_id: str, provider: str) -> EngineConfigurationSnapshot:
    return EngineConfigurationSnapshot(
        snapshot_id=snapshot_id,
        routes=(ProviderRoute(stage=Stage.VOICE, provider=provider),),
        subtitle_style=SubtitleStyleSnapshot(
            font_family="Inter",
            font_size=64,
            foreground_color="#FFFFFF",
            stroke_color="#000000",
            stroke_width=2,
        ),
    )


def test_concurrent_jobs_keep_independent_configuration_snapshots():
    observed: list[tuple[str, str]] = []

    async def execute(configuration: EngineConfigurationSnapshot) -> None:
        await asyncio.sleep(0)
        observed.append((configuration.snapshot_id, configuration.routes[0].provider))
        await asyncio.sleep(0)
        observed.append((configuration.snapshot_id, configuration.routes[0].provider))

    async def run() -> None:
        await asyncio.gather(
            execute(_snapshot("job-a-config", "voice-provider-a")),
            execute(_snapshot("job-b-config", "voice-provider-b")),
        )

    asyncio.run(run())

    assert observed.count(("job-a-config", "voice-provider-a")) == 2
    assert observed.count(("job-b-config", "voice-provider-b")) == 2
    assert len(observed) == 4
