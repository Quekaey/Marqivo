import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from uuid import UUID, uuid4

import psycopg
import pytest

from app.engine_contracts import EngineErrorCode, EngineErrorPayload, Stage
from app.platform_jobs import PostgreSQLJobRepository


DATABASE_URL = os.environ.get("MARQIVO_TEST_DATABASE_URL", "")
pytestmark = pytest.mark.skipif(
    not DATABASE_URL,
    reason="MARQIVO_TEST_DATABASE_URL is required for PostgreSQL job tests",
)


@pytest.fixture
def product_context():
    user_id = uuid4()
    workspace_id = uuid4()
    brand_id = uuid4()
    campaign_id = uuid4()
    project_id = uuid4()
    with psycopg.connect(DATABASE_URL) as connection:
        connection.execute(
            "INSERT INTO users(id, email, status) VALUES (%s, %s, 'active')",
            (user_id, f"{user_id}@example.test"),
        )
        connection.execute(
            "INSERT INTO workspaces(id, name, slug) VALUES (%s, 'Runtime', %s)",
            (workspace_id, f"runtime-{workspace_id.hex[:12]}"),
        )
        connection.execute(
            "INSERT INTO brands(id, workspace_id, name) VALUES (%s, %s, 'Brand')",
            (brand_id, workspace_id),
        )
        connection.execute(
            """
            INSERT INTO campaigns(
                id, workspace_id, brand_id, name, objective, created_by_user_id
            ) VALUES (%s, %s, %s, 'Campaign', 'Conversion', %s)
            """,
            (campaign_id, workspace_id, brand_id, user_id),
        )
        connection.execute(
            """
            INSERT INTO video_projects(
                id, workspace_id, campaign_id, title, created_by_user_id
            ) VALUES (%s, %s, %s, 'Project', %s)
            """,
            (project_id, workspace_id, campaign_id, user_id),
        )
    return user_id, workspace_id, project_id


@pytest.fixture
def repository():
    with psycopg.connect(DATABASE_URL) as connection:
        connection.execute("DELETE FROM generation_jobs")
    return PostgreSQLJobRepository(DATABASE_URL)


def create_job(repository, product_context, *, attempts=3):
    user_id, workspace_id, project_id = product_context
    job_id = uuid4()
    repository.create_job(
        job_id=job_id,
        workspace_id=workspace_id,
        project_id=project_id,
        configuration={"topic": "launch"},
        configuration_sha256="a" * 64,
        requested_by_user_id=user_id,
        max_stage_attempts=attempts,
    )
    return job_id, workspace_id


def job_status(job_id):
    with psycopg.connect(DATABASE_URL) as connection:
        return connection.execute(
            "SELECT status, current_stage FROM generation_jobs WHERE id = %s",
            (job_id,),
        ).fetchone()


def transient_error(stage):
    return EngineErrorPayload(
        code=EngineErrorCode.PROVIDER_TIMEOUT,
        stage=stage,
        message="Provider timed out",
        retryable=True,
    )


def test_claim_is_atomic_and_progress_is_ordered(repository, product_context):
    job_id, workspace_id = create_job(repository, product_context)
    with ThreadPoolExecutor(max_workers=2) as pool:
        leases = list(pool.map(lambda worker: repository.claim_next(worker), ["a", "b"]))
    claimed = [lease for lease in leases if lease is not None]
    assert len(claimed) == 1
    lease = claimed[0]
    repository.append_progress(lease=lease, progress=0.4, message="Brief analyzed")
    events = repository.list_progress(workspace_id, job_id)
    assert [event.sequence for event in events] == [1, 2, 3]
    assert [event.event_type for event in events] == ["queued", "started", "progress"]


def test_stage_completion_requeues_next_stage(repository, product_context):
    job_id, workspace_id = create_job(repository, product_context)
    lease = repository.claim_next("planner")
    repository.complete_stage(lease=lease, next_stage=Stage.SCRIPT)
    assert job_status(job_id) == ("pending", "script")
    script_lease = repository.claim_next("writer")
    assert script_lease.stage is Stage.SCRIPT
    assert script_lease.attempt == 1
    repository.complete_stage(lease=script_lease, next_stage=None)
    assert job_status(job_id) == ("succeeded", "script")
    assert repository.list_progress(workspace_id, job_id)[-1].event_type == "completed"


def test_retry_exhaustion_moves_job_to_dead_letter(repository, product_context):
    job_id, _ = create_job(repository, product_context, attempts=2)
    first = repository.claim_next("worker")
    assert repository.fail_stage(lease=first, error=transient_error(first.stage)) == "pending"
    second = repository.claim_next("worker")
    assert second.attempt == 2
    assert repository.fail_stage(lease=second, error=transient_error(second.stage)) == "dead_letter"
    assert job_status(job_id)[0] == "dead_letter"


def test_permanent_failure_does_not_retry(repository, product_context):
    job_id, _ = create_job(repository, product_context)
    lease = repository.claim_next("worker")
    error = EngineErrorPayload(
        code=EngineErrorCode.PERMANENT_PROVIDER_ERROR,
        stage=lease.stage,
        message="Provider rejected request",
        retryable=False,
    )
    assert repository.fail_stage(lease=lease, error=error) == "failed"
    assert job_status(job_id)[0] == "failed"


def test_pending_and_running_cancellation_are_cooperative(repository, product_context):
    pending_id, workspace_id = create_job(repository, product_context)
    assert repository.request_cancellation(workspace_id, pending_id)
    assert job_status(pending_id)[0] == "cancelled"

    running_id, workspace_id = create_job(repository, product_context)
    lease = repository.claim_next("worker")
    assert repository.request_cancellation(workspace_id, running_id)
    assert not repository.heartbeat(
        workspace_id=workspace_id,
        job_id=running_id,
        worker_id="worker",
    )
    repository.acknowledge_cancellation(lease)
    assert job_status(running_id)[0] == "cancelled"


def test_expired_lease_is_recovered_and_stale_worker_is_rejected(
    repository, product_context
):
    job_id, workspace_id = create_job(repository, product_context)
    lease = repository.claim_next("lost-worker")
    with psycopg.connect(DATABASE_URL) as connection:
        connection.execute(
            "UPDATE generation_jobs SET lease_expires_at = %s WHERE id = %s",
            (datetime(2000, 1, 1, tzinfo=timezone.utc), job_id),
        )
    result = repository.recover_expired_leases()
    assert result.requeued == 1
    assert result.dead_lettered == 0
    with pytest.raises(ValueError, match="lease"):
        repository.append_progress(lease=lease, progress=0.5, message="Too late")
    recovered = repository.claim_next("replacement")
    assert recovered.attempt == 2
    assert UUID(recovered.workspace_id) == workspace_id


def test_expired_final_attempt_is_dead_lettered(repository, product_context):
    job_id, _ = create_job(repository, product_context, attempts=1)
    repository.claim_next("lost-worker")
    with psycopg.connect(DATABASE_URL) as connection:
        connection.execute(
            "UPDATE generation_jobs SET lease_expires_at = '2000-01-01' WHERE id = %s",
            (job_id,),
        )
    result = repository.recover_expired_leases()
    assert result.dead_lettered == 1
    assert job_status(job_id)[0] == "dead_letter"
