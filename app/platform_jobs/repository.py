"""Atomic PostgreSQL job claiming, retries, progress, and lease recovery."""

from __future__ import annotations

import json
from hashlib import sha256
from typing import Any
from uuid import UUID, uuid4

import psycopg
from psycopg.rows import dict_row

from app.engine_contracts import EngineErrorPayload, Stage

from .models import JobCreationResult, JobLease, JobProgressEvent, RecoveryResult


class IdempotencyConflictError(ValueError):
    """An idempotency key was reused for a different logical request."""


class PostgreSQLJobRepository:
    def __init__(self, database_url: str):
        self._database_url = database_url

    def _connect(self):
        return psycopg.connect(self._database_url, row_factory=dict_row)

    def create_job(
        self,
        *,
        idempotency_key: str,
        workspace_id: UUID,
        project_id: UUID,
        configuration: dict[str, Any],
        requested_by_user_id: UUID | None,
        max_stage_attempts: int = 3,
        priority: int = 0,
    ) -> JobCreationResult:
        key = idempotency_key.strip()
        if len(key) < 16 or len(key) > 255:
            raise ValueError("idempotency key must be between 16 and 255 characters")
        configuration_json = json.dumps(
            configuration, sort_keys=True, separators=(",", ":")
        )
        configuration_sha256 = sha256(configuration_json.encode("utf-8")).hexdigest()
        request_json = json.dumps(
            {
                "configuration_sha256": configuration_sha256,
                "max_stage_attempts": max_stage_attempts,
                "priority": priority,
                "project_id": str(project_id),
                "requested_by_user_id": (
                    str(requested_by_user_id) if requested_by_user_id else None
                ),
            },
            sort_keys=True,
            separators=(",", ":"),
        )
        request_sha256 = sha256(request_json.encode("utf-8")).hexdigest()
        key_sha256 = sha256(key.encode("utf-8")).hexdigest()
        operation = "generation.create"
        with self._connect() as connection:
            reserved = connection.execute(
                """
                INSERT INTO idempotency_keys(
                    workspace_id, operation, key_sha256, request_sha256
                ) VALUES (%s, %s, %s, %s)
                ON CONFLICT (workspace_id, operation, key_sha256) DO NOTHING
                RETURNING id
                """,
                (workspace_id, operation, key_sha256, request_sha256),
            ).fetchone()
            if reserved is None:
                existing = connection.execute(
                    """
                    SELECT request_sha256, resource_id, completed_at
                    FROM idempotency_keys
                    WHERE workspace_id = %s AND operation = %s AND key_sha256 = %s
                    FOR UPDATE
                    """,
                    (workspace_id, operation, key_sha256),
                ).fetchone()
                if existing["request_sha256"].strip() != request_sha256:
                    raise IdempotencyConflictError(
                        "idempotency key was already used with a different request"
                    )
                if existing["resource_id"] is None or existing["completed_at"] is None:
                    raise RuntimeError("idempotent operation is incomplete")
                return JobCreationResult(
                    job_id=str(existing["resource_id"]), created=False
                )

            job_id = uuid4()
            connection.execute(
                """
                INSERT INTO generation_jobs(
                    id, workspace_id, project_id, configuration,
                    configuration_sha256, requested_by_user_id,
                    max_stage_attempts, priority
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    job_id,
                    workspace_id,
                    project_id,
                    configuration_json,
                    configuration_sha256,
                    requested_by_user_id,
                    max_stage_attempts,
                    priority,
                ),
            )
            self._append_event(
                connection,
                workspace_id=workspace_id,
                job_id=job_id,
                stage=Stage.PLANNING,
                event_type="queued",
                message="Generation job queued",
            )
            connection.execute(
                """
                UPDATE idempotency_keys
                SET resource_type = 'generation_job', resource_id = %s,
                    response = %s, completed_at = now()
                WHERE id = %s
                """,
                (
                    job_id,
                    json.dumps({"job_id": str(job_id)}),
                    reserved["id"],
                ),
            )
            return JobCreationResult(job_id=str(job_id), created=True)

    def claim_next(self, worker_id: str, lease_seconds: int = 60) -> JobLease | None:
        if not worker_id.strip():
            raise ValueError("worker ID is required")
        if lease_seconds < 5 or lease_seconds > 3600:
            raise ValueError("lease duration must be between 5 and 3600 seconds")
        with self._connect() as connection:
            row = connection.execute(
                """
                WITH candidate AS (
                    SELECT id FROM generation_jobs
                    WHERE status = 'pending'
                      AND available_at <= now()
                      AND cancellation_requested_at IS NULL
                    ORDER BY priority DESC, available_at, created_at
                    FOR UPDATE SKIP LOCKED
                    LIMIT 1
                )
                UPDATE generation_jobs AS job
                SET status = 'running',
                    lease_owner = %s,
                    lease_expires_at = now() + (%s * interval '1 second'),
                    started_at = COALESCE(started_at, now()),
                    updated_at = now()
                FROM candidate
                WHERE job.id = candidate.id
                RETURNING job.*
                """,
                (worker_id, lease_seconds),
            ).fetchone()
            if row is None:
                return None
            attempt = connection.execute(
                """
                SELECT COALESCE(MAX(attempt), 0) + 1 AS next_attempt
                FROM stage_attempts
                WHERE workspace_id = %s AND job_id = %s
                  AND stage = %s AND scene_id IS NULL
                """,
                (row["workspace_id"], row["id"], row["current_stage"]),
            ).fetchone()["next_attempt"]
            attempt_id = uuid4()
            connection.execute(
                """
                INSERT INTO stage_attempts(
                    id, workspace_id, job_id, stage, attempt,
                    status, started_at
                ) VALUES (%s, %s, %s, %s, %s, 'running', now())
                """,
                (
                    attempt_id,
                    row["workspace_id"],
                    row["id"],
                    row["current_stage"],
                    attempt,
                ),
            )
            self._append_event(
                connection,
                workspace_id=row["workspace_id"],
                job_id=row["id"],
                stage=Stage(row["current_stage"]),
                event_type="started",
                message=f"Stage attempt {attempt} started",
                stage_attempt_id=attempt_id,
            )
            return self._lease(row, attempt_id, attempt, worker_id)

    def heartbeat(
        self,
        *,
        workspace_id: UUID,
        job_id: UUID,
        worker_id: str,
        lease_seconds: int = 60,
    ) -> bool:
        if lease_seconds < 5 or lease_seconds > 3600:
            raise ValueError("lease duration must be between 5 and 3600 seconds")
        with self._connect() as connection:
            changed = connection.execute(
                """
                UPDATE generation_jobs
                SET lease_expires_at = now() + (%s * interval '1 second'),
                    updated_at = now()
                WHERE id = %s AND workspace_id = %s
                  AND status = 'running' AND lease_owner = %s
                  AND lease_expires_at > now()
                  AND cancellation_requested_at IS NULL
                """,
                (lease_seconds, job_id, workspace_id, worker_id),
            ).rowcount
        return changed == 1

    def complete_stage(
        self,
        *,
        lease: JobLease,
        next_stage: Stage | None,
    ) -> None:
        with self._connect() as connection:
            job = self._lock_owned_job(connection, lease)
            if job["cancellation_requested_at"] is not None:
                self._cancel_running(connection, lease)
                return
            changed = connection.execute(
                """
                UPDATE stage_attempts
                SET status = 'succeeded', completed_at = now()
                WHERE id = %s AND workspace_id = %s AND status = 'running'
                """,
                (lease.stage_attempt_id, lease.workspace_id),
            ).rowcount
            if changed != 1:
                raise ValueError("stage attempt is not running")
            if next_stage is None:
                connection.execute(
                    """
                    UPDATE generation_jobs
                    SET status = 'succeeded', completed_at = now(),
                        lease_owner = NULL, lease_expires_at = NULL,
                        updated_at = now()
                    WHERE id = %s AND workspace_id = %s
                    """,
                    (lease.job_id, lease.workspace_id),
                )
                event_type = "completed"
                message = "Generation job completed"
            else:
                connection.execute(
                    """
                    UPDATE generation_jobs
                    SET status = 'pending', current_stage = %s,
                        available_at = now(), lease_owner = NULL,
                        lease_expires_at = NULL, updated_at = now()
                    WHERE id = %s AND workspace_id = %s
                    """,
                    (next_stage.value, lease.job_id, lease.workspace_id),
                )
                event_type = "queued"
                message = f"{next_stage.value.capitalize()} stage queued"
            self._append_event(
                connection,
                workspace_id=UUID(lease.workspace_id),
                job_id=UUID(lease.job_id),
                stage=lease.stage if next_stage is None else next_stage,
                event_type=event_type,
                message=message,
                stage_attempt_id=(
                    UUID(lease.stage_attempt_id) if next_stage is None else None
                ),
            )

    def fail_stage(
        self,
        *,
        lease: JobLease,
        error: EngineErrorPayload,
        retry_delay_seconds: int = 0,
    ) -> str:
        if error.stage != lease.stage:
            raise ValueError("error stage does not match lease")
        with self._connect() as connection:
            job = self._lock_owned_job(connection, lease)
            changed = connection.execute(
                """
                UPDATE stage_attempts
                SET status = 'failed', error_code = %s,
                    error_category = %s, error_message = %s,
                    retryable = %s, completed_at = now()
                WHERE id = %s AND workspace_id = %s AND status = 'running'
                """,
                (
                    error.code.value,
                    error.category.value,
                    error.message,
                    error.retryable,
                    lease.stage_attempt_id,
                    lease.workspace_id,
                ),
            ).rowcount
            if changed != 1:
                raise ValueError("stage attempt is not running")
            should_retry = error.retryable and lease.attempt < job["max_stage_attempts"]
            if should_retry:
                status = "pending"
                event_type = "retrying"
                connection.execute(
                    """
                    UPDATE generation_jobs
                    SET status = 'pending',
                        available_at = now() + (%s * interval '1 second'),
                        lease_owner = NULL, lease_expires_at = NULL,
                        updated_at = now()
                    WHERE id = %s AND workspace_id = %s
                    """,
                    (retry_delay_seconds, lease.job_id, lease.workspace_id),
                )
            else:
                status = "dead_letter" if error.retryable else "failed"
                event_type = "dead_letter" if error.retryable else "failed"
                connection.execute(
                    """
                    UPDATE generation_jobs
                    SET status = %s, completed_at = now(),
                        lease_owner = NULL, lease_expires_at = NULL,
                        updated_at = now()
                    WHERE id = %s AND workspace_id = %s
                    """,
                    (status, lease.job_id, lease.workspace_id),
                )
            self._append_event(
                connection,
                workspace_id=UUID(lease.workspace_id),
                job_id=UUID(lease.job_id),
                stage=lease.stage,
                event_type=event_type,
                message=error.message,
                stage_attempt_id=UUID(lease.stage_attempt_id),
                payload={"error_code": error.code.value},
            )
        return status

    def append_progress(
        self,
        *,
        lease: JobLease,
        progress: float,
        message: str,
        payload: dict[str, Any] | None = None,
    ) -> JobProgressEvent:
        with self._connect() as connection:
            self._lock_owned_job(connection, lease)
            return self._append_event(
                connection,
                workspace_id=UUID(lease.workspace_id),
                job_id=UUID(lease.job_id),
                stage=lease.stage,
                event_type="progress",
                message=message,
                stage_attempt_id=UUID(lease.stage_attempt_id),
                progress=progress,
                payload=payload,
            )

    def list_progress(
        self, workspace_id: UUID, job_id: UUID, after_sequence: int = 0
    ) -> tuple[JobProgressEvent, ...]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT sequence, stage, event_type, progress, message,
                       payload, created_at
                FROM job_progress_events
                WHERE workspace_id = %s AND job_id = %s AND sequence > %s
                ORDER BY sequence
                """,
                (workspace_id, job_id, after_sequence),
            ).fetchall()
        return tuple(self._event(row) for row in rows)

    def request_cancellation(self, workspace_id: UUID, job_id: UUID) -> bool:
        with self._connect() as connection:
            row = connection.execute(
                """
                UPDATE generation_jobs
                SET cancellation_requested_at = COALESCE(cancellation_requested_at, now()),
                    status = CASE WHEN status = 'pending' THEN 'cancelled' ELSE status END,
                    started_at = CASE WHEN status = 'pending' THEN now() ELSE started_at END,
                    completed_at = CASE WHEN status = 'pending' THEN now() ELSE completed_at END,
                    updated_at = now()
                WHERE id = %s AND workspace_id = %s
                  AND status IN ('pending', 'running')
                RETURNING current_stage, status
                """,
                (job_id, workspace_id),
            ).fetchone()
            if row is None:
                return False
            if row["status"] == "cancelled":
                self._append_event(
                    connection,
                    workspace_id=workspace_id,
                    job_id=job_id,
                    stage=Stage(row["current_stage"]),
                    event_type="cancelled",
                    message="Generation job cancelled before execution",
                )
        return True

    def acknowledge_cancellation(self, lease: JobLease) -> None:
        with self._connect() as connection:
            self._lock_owned_job(connection, lease)
            self._cancel_running(connection, lease)

    def recover_expired_leases(self, limit: int = 100) -> RecoveryResult:
        requeued = 0
        dead_lettered = 0
        with self._connect() as connection:
            jobs = connection.execute(
                """
                SELECT * FROM generation_jobs
                WHERE status = 'running' AND lease_expires_at <= now()
                ORDER BY lease_expires_at
                FOR UPDATE SKIP LOCKED
                LIMIT %s
                """,
                (limit,),
            ).fetchall()
            for job in jobs:
                attempt = connection.execute(
                    """
                    SELECT * FROM stage_attempts
                    WHERE workspace_id = %s AND job_id = %s
                      AND stage = %s AND status = 'running'
                    ORDER BY attempt DESC LIMIT 1
                    FOR UPDATE
                    """,
                    (job["workspace_id"], job["id"], job["current_stage"]),
                ).fetchone()
                if attempt is None:
                    continue
                if job["cancellation_requested_at"] is not None:
                    connection.execute(
                        """
                        UPDATE stage_attempts
                        SET status = 'cancelled', completed_at = now()
                        WHERE id = %s
                        """,
                        (attempt["id"],),
                    )
                    connection.execute(
                        """
                        UPDATE generation_jobs
                        SET status = 'cancelled', completed_at = now(),
                            lease_owner = NULL, lease_expires_at = NULL,
                            updated_at = now()
                        WHERE id = %s
                        """,
                        (job["id"],),
                    )
                    self._append_event(
                        connection,
                        workspace_id=job["workspace_id"],
                        job_id=job["id"],
                        stage=Stage(job["current_stage"]),
                        event_type="cancelled",
                        message="Generation job cancelled after worker lease expired",
                        stage_attempt_id=attempt["id"],
                    )
                    continue
                connection.execute(
                    """
                    UPDATE stage_attempts
                    SET status = 'failed', error_code = 'lease_expired',
                        error_category = 'transient',
                        error_message = 'Worker lease expired', retryable = true,
                        completed_at = now()
                    WHERE id = %s
                    """,
                    (attempt["id"],),
                )
                exhausted = attempt["attempt"] >= job["max_stage_attempts"]
                status = "dead_letter" if exhausted else "pending"
                connection.execute(
                    """
                    UPDATE generation_jobs
                    SET status = %s, available_at = now(),
                        completed_at = CASE WHEN %s THEN now() ELSE NULL END,
                        lease_owner = NULL, lease_expires_at = NULL,
                        updated_at = now()
                    WHERE id = %s
                    """,
                    (status, exhausted, job["id"]),
                )
                self._append_event(
                    connection,
                    workspace_id=job["workspace_id"],
                    job_id=job["id"],
                    stage=Stage(job["current_stage"]),
                    event_type="dead_letter" if exhausted else "retrying",
                    message="Worker lease expired",
                    stage_attempt_id=attempt["id"],
                )
                if exhausted:
                    dead_lettered += 1
                else:
                    requeued += 1
        return RecoveryResult(requeued=requeued, dead_lettered=dead_lettered)

    @staticmethod
    def _lease(row, attempt_id: UUID, attempt: int, worker_id: str) -> JobLease:
        return JobLease(
            job_id=str(row["id"]),
            workspace_id=str(row["workspace_id"]),
            project_id=str(row["project_id"]),
            stage_attempt_id=str(attempt_id),
            stage=Stage(row["current_stage"]),
            attempt=attempt,
            configuration=row["configuration"],
            configuration_sha256=row["configuration_sha256"].strip(),
            lease_owner=worker_id,
            lease_expires_at=row["lease_expires_at"],
            cancellation_requested=row["cancellation_requested_at"] is not None,
        )

    @staticmethod
    def _event(row) -> JobProgressEvent:
        return JobProgressEvent(
            sequence=row["sequence"],
            stage=Stage(row["stage"]),
            event_type=row["event_type"],
            progress=float(row["progress"]) if row["progress"] is not None else None,
            message=row["message"],
            payload=row["payload"],
            created_at=row["created_at"],
        )

    @staticmethod
    def _lock_owned_job(connection, lease: JobLease):
        row = connection.execute(
            """
            SELECT * FROM generation_jobs
            WHERE id = %s AND workspace_id = %s AND status = 'running'
              AND lease_owner = %s AND lease_expires_at > now()
            FOR UPDATE
            """,
            (lease.job_id, lease.workspace_id, lease.lease_owner),
        ).fetchone()
        if row is None:
            raise ValueError("job lease is missing, expired, or owned by another worker")
        return row

    def _cancel_running(self, connection, lease: JobLease) -> None:
        connection.execute(
            """
            UPDATE stage_attempts SET status = 'cancelled', completed_at = now()
            WHERE id = %s AND workspace_id = %s AND status = 'running'
            """,
            (lease.stage_attempt_id, lease.workspace_id),
        )
        connection.execute(
            """
            UPDATE generation_jobs
            SET status = 'cancelled', completed_at = now(),
                lease_owner = NULL, lease_expires_at = NULL, updated_at = now()
            WHERE id = %s AND workspace_id = %s
            """,
            (lease.job_id, lease.workspace_id),
        )
        self._append_event(
            connection,
            workspace_id=UUID(lease.workspace_id),
            job_id=UUID(lease.job_id),
            stage=lease.stage,
            event_type="cancelled",
            message="Generation job cancelled",
            stage_attempt_id=UUID(lease.stage_attempt_id),
        )

    @staticmethod
    def _append_event(
        connection,
        *,
        workspace_id: UUID,
        job_id: UUID,
        stage: Stage,
        event_type: str,
        message: str,
        stage_attempt_id: UUID | None = None,
        progress: float | None = None,
        payload: dict[str, Any] | None = None,
    ) -> JobProgressEvent:
        job = connection.execute(
            "SELECT id FROM generation_jobs WHERE id = %s AND workspace_id = %s FOR UPDATE",
            (job_id, workspace_id),
        ).fetchone()
        if job is None:
            raise ValueError("generation job does not exist in workspace")
        sequence = connection.execute(
            """
            SELECT COALESCE(MAX(sequence), 0) + 1 AS next_sequence
            FROM job_progress_events
            WHERE workspace_id = %s AND job_id = %s
            """,
            (workspace_id, job_id),
        ).fetchone()["next_sequence"]
        row = connection.execute(
            """
            INSERT INTO job_progress_events(
                workspace_id, job_id, stage_attempt_id, sequence, stage,
                event_type, progress, message, payload
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING sequence, stage, event_type, progress, message,
                      payload, created_at
            """,
            (
                workspace_id,
                job_id,
                stage_attempt_id,
                sequence,
                stage.value,
                event_type,
                progress,
                message,
                json.dumps(payload or {}),
            ),
        ).fetchone()
        return PostgreSQLJobRepository._event(row)
