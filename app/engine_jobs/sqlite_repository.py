"""SQLite implementation of the durable MARQIVO stage-command repository."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from pydantic import TypeAdapter

from app.engine_contracts import EngineErrorPayload

from .models import (
    OUTPUT_TYPES,
    CommandStatus,
    StageCommand,
    StageCommandRecord,
    StageOutput,
)


_OUTPUT_ADAPTER = TypeAdapter(StageOutput)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class SQLiteStageCommandRepository:
    """Small durable baseline; production can implement the same API in Postgres."""

    def __init__(self, database: str | Path):
        self._database = str(database)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self._database, timeout=30, isolation_level=None)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA busy_timeout = 30000")
        connection.execute("PRAGMA journal_mode = WAL")
        return connection

    def _initialize(self) -> None:
        database_path = Path(self._database)
        if self._database != ":memory:":
            database_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS stage_commands (
                    command_id TEXT PRIMARY KEY,
                    job_id TEXT NOT NULL,
                    stage TEXT NOT NULL,
                    status TEXT NOT NULL,
                    command_json TEXT NOT NULL,
                    attempts INTEGER NOT NULL DEFAULT 0,
                    output_json TEXT,
                    error_json TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS stage_commands_claim "
                "ON stage_commands(status, created_at)"
            )

    def enqueue(self, command: StageCommand) -> StageCommandRecord:
        payload = command.model_dump_json()
        now = _utc_now()
        with self._connect() as connection:
            existing = connection.execute(
                "SELECT command_json FROM stage_commands WHERE command_id = ?",
                (command.command_id,),
            ).fetchone()
            if existing:
                if existing["command_json"] != payload:
                    raise ValueError("command ID already exists with different payload")
                record = self.get(command.command_id)
                assert record is not None
                return record
            connection.execute(
                """
                INSERT INTO stage_commands (
                    command_id, job_id, stage, status, command_json,
                    attempts, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    command.command_id,
                    command.job_id,
                    command.stage.value,
                    CommandStatus.PENDING.value,
                    payload,
                    now,
                    now,
                ),
            )
        record = self.get(command.command_id)
        assert record is not None
        return record

    def claim_next(self) -> StageCommandRecord | None:
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                """
                SELECT command_id FROM stage_commands
                WHERE status = ? ORDER BY created_at, command_id LIMIT 1
                """,
                (CommandStatus.PENDING.value,),
            ).fetchone()
            if row is None:
                connection.execute("COMMIT")
                return None
            now = _utc_now()
            changed = connection.execute(
                """
                UPDATE stage_commands
                SET status = ?, attempts = attempts + 1,
                    error_json = NULL, updated_at = ?
                WHERE command_id = ? AND status = ?
                """,
                (
                    CommandStatus.RUNNING.value,
                    now,
                    row["command_id"],
                    CommandStatus.PENDING.value,
                ),
            ).rowcount
            connection.execute("COMMIT")
            if changed != 1:
                return None
        return self.get(row["command_id"])

    def complete(self, command_id: str, output: StageOutput) -> StageCommandRecord:
        current = self._require(command_id)
        if current.status != CommandStatus.RUNNING:
            raise ValueError("only running commands can complete")
        if not isinstance(output, OUTPUT_TYPES[current.command.stage]):
            raise ValueError("output does not match command stage")
        with self._connect() as connection:
            connection.execute(
                """
                UPDATE stage_commands SET status = ?, output_json = ?,
                    error_json = NULL, updated_at = ?
                WHERE command_id = ? AND status = ?
                """,
                (
                    CommandStatus.SUCCEEDED.value,
                    _OUTPUT_ADAPTER.dump_json(output).decode("utf-8"),
                    _utc_now(),
                    command_id,
                    CommandStatus.RUNNING.value,
                ),
            )
        return self._require(command_id)

    def fail(self, command_id: str, error: EngineErrorPayload) -> StageCommandRecord:
        current = self._require(command_id)
        if current.status != CommandStatus.RUNNING:
            raise ValueError("only running commands can fail")
        if error.stage != current.command.stage:
            raise ValueError("error does not match command stage")
        retry = error.retryable and current.attempts < current.command.max_attempts
        next_status = CommandStatus.PENDING if retry else CommandStatus.FAILED
        with self._connect() as connection:
            connection.execute(
                """
                UPDATE stage_commands SET status = ?, output_json = NULL,
                    error_json = ?, updated_at = ?
                WHERE command_id = ? AND status = ?
                """,
                (
                    next_status.value,
                    error.model_dump_json(),
                    _utc_now(),
                    command_id,
                    CommandStatus.RUNNING.value,
                ),
            )
        return self._require(command_id)

    def cancel(self, command_id: str) -> StageCommandRecord:
        current = self._require(command_id)
        if current.status not in {CommandStatus.PENDING, CommandStatus.RUNNING}:
            raise ValueError("only pending or running commands can be cancelled")
        with self._connect() as connection:
            connection.execute(
                "UPDATE stage_commands SET status = ?, updated_at = ? "
                "WHERE command_id = ? AND status IN (?, ?)",
                (
                    CommandStatus.CANCELLED.value,
                    _utc_now(),
                    command_id,
                    CommandStatus.PENDING.value,
                    CommandStatus.RUNNING.value,
                ),
            )
        return self._require(command_id)

    def get(self, command_id: str) -> StageCommandRecord | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM stage_commands WHERE command_id = ?", (command_id,)
            ).fetchone()
        return self._record(row) if row else None

    def _require(self, command_id: str) -> StageCommandRecord:
        record = self.get(command_id)
        if record is None:
            raise KeyError(command_id)
        return record

    @staticmethod
    def _record(row: sqlite3.Row) -> StageCommandRecord:
        command = StageCommand.model_validate_json(row["command_json"])
        output = (
            _OUTPUT_ADAPTER.validate_json(row["output_json"])
            if row["output_json"]
            else None
        )
        error = (
            EngineErrorPayload.model_validate_json(row["error_json"])
            if row["error_json"]
            else None
        )
        return StageCommandRecord(
            command=command,
            status=CommandStatus(row["status"]),
            attempts=row["attempts"],
            output=output,
            error=error,
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
        )

