from concurrent.futures import ThreadPoolExecutor

import pytest

from app.engine_contracts import (
    ContentConcept,
    EngineErrorCode,
    EngineErrorPayload,
    JobContext,
    ScriptInput,
    ScriptOutput,
    ScriptScene,
    Stage,
)
from app.engine_jobs import (
    CommandCancellationSignal,
    CommandStatus,
    SQLiteStageCommandRepository,
    StageCommand,
)


def _command(command_id: str = "command-1", max_attempts: int = 2) -> StageCommand:
    return StageCommand(
        command_id=command_id,
        job_id="job-1",
        stage=Stage.SCRIPT,
        input=ScriptInput(
            context=JobContext(
                job_id="job-1",
                workspace_id="workspace-1",
                brand_id="brand-1",
                correlation_id="request-1",
                configuration_sha256="a" * 64,
            ),
            concept=ContentConcept(
                concept_id="concept-1",
                title="Campaign",
                angle="Show the transformation",
                call_to_action="Book now",
            ),
            duration_seconds=30,
        ),
        max_attempts=max_attempts,
    )


def _output() -> ScriptOutput:
    return ScriptOutput(
        title="Campaign",
        scenes=(
            ScriptScene(
                scene_id="scene-1",
                order=1,
                narration="A complete script.",
                visual_direction="Show the transformation",
                duration_seconds=30,
            ),
        ),
        full_narration="A complete script.",
    )


def _error(*, retryable: bool) -> EngineErrorPayload:
    return EngineErrorPayload(
        code=EngineErrorCode.PROVIDER_TIMEOUT,
        stage=Stage.SCRIPT,
        message="Script provider timed out",
        retryable=retryable,
    )


def test_command_survives_repository_restart(tmp_path):
    database = tmp_path / "commands.sqlite3"
    repository = SQLiteStageCommandRepository(database)
    repository.enqueue(_command())

    reopened = SQLiteStageCommandRepository(database)
    record = reopened.get("command-1")

    assert record is not None
    assert record.status == CommandStatus.PENDING
    assert record.command.input.concept.title == "Campaign"


def test_command_can_complete_independently(tmp_path):
    repository = SQLiteStageCommandRepository(tmp_path / "commands.sqlite3")
    repository.enqueue(_command())

    claimed = repository.claim_next()
    assert claimed is not None
    assert claimed.status == CommandStatus.RUNNING
    assert claimed.attempts == 1

    completed = repository.complete(claimed.command.command_id, _output())

    assert completed.status == CommandStatus.SUCCEEDED
    assert completed.output.full_narration == "A complete script."


def test_transient_failure_requeues_until_attempt_limit(tmp_path):
    repository = SQLiteStageCommandRepository(tmp_path / "commands.sqlite3")
    repository.enqueue(_command(max_attempts=2))

    first = repository.claim_next()
    assert first is not None
    retried = repository.fail(first.command.command_id, _error(retryable=True))
    assert retried.status == CommandStatus.PENDING

    second = repository.claim_next()
    assert second is not None
    exhausted = repository.fail(second.command.command_id, _error(retryable=True))
    assert exhausted.status == CommandStatus.FAILED
    assert exhausted.attempts == 2


def test_permanent_failure_does_not_retry(tmp_path):
    repository = SQLiteStageCommandRepository(tmp_path / "commands.sqlite3")
    repository.enqueue(_command(max_attempts=3))
    claimed = repository.claim_next()
    assert claimed is not None

    failed = repository.fail(claimed.command.command_id, _error(retryable=False))

    assert failed.status == CommandStatus.FAILED
    assert repository.claim_next() is None


def test_only_one_worker_can_claim_a_command(tmp_path):
    repository = SQLiteStageCommandRepository(tmp_path / "commands.sqlite3")
    repository.enqueue(_command())

    with ThreadPoolExecutor(max_workers=2) as pool:
        claims = list(pool.map(lambda _: repository.claim_next(), range(2)))

    assert sum(claim is not None for claim in claims) == 1


def test_idempotent_enqueue_rejects_changed_payload(tmp_path):
    repository = SQLiteStageCommandRepository(tmp_path / "commands.sqlite3")
    repository.enqueue(_command())
    assert repository.enqueue(_command()).status == CommandStatus.PENDING

    with pytest.raises(ValueError, match="different payload"):
        repository.enqueue(_command(max_attempts=3))


def test_durable_cancellation_signal_tracks_command_state(tmp_path):
    repository = SQLiteStageCommandRepository(tmp_path / "commands.sqlite3")
    repository.enqueue(_command())
    signal = CommandCancellationSignal(repository, "command-1")

    assert signal.is_cancelled() is False
    repository.cancel("command-1")
    assert signal.is_cancelled() is True

