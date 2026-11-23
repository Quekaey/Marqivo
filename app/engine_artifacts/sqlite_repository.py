"""SQLite persistence for MARQIVO artifact manifests."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from .models import ArtifactManifest


class SQLiteArtifactManifestRepository:
    def __init__(self, database: str | Path):
        self._database = str(database)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self._database, timeout=30)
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
                CREATE TABLE IF NOT EXISTS artifact_manifests (
                    artifact_id TEXT PRIMARY KEY,
                    workspace_id TEXT NOT NULL,
                    job_id TEXT NOT NULL,
                    command_id TEXT NOT NULL,
                    stage TEXT NOT NULL,
                    sha256 TEXT NOT NULL,
                    manifest_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS artifact_manifests_job "
                "ON artifact_manifests(workspace_id, job_id, created_at)"
            )

    def register(self, manifest: ArtifactManifest) -> ArtifactManifest:
        payload = manifest.model_dump_json()
        with self._connect() as connection:
            existing = connection.execute(
                "SELECT manifest_json FROM artifact_manifests WHERE artifact_id = ?",
                (manifest.artifact.artifact_id,),
            ).fetchone()
            if existing:
                if existing["manifest_json"] != payload:
                    raise ValueError("artifact ID already has a different manifest")
                return ArtifactManifest.model_validate_json(existing["manifest_json"])
            connection.execute(
                """
                INSERT INTO artifact_manifests (
                    artifact_id, workspace_id, job_id, command_id, stage,
                    sha256, manifest_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    manifest.artifact.artifact_id,
                    manifest.artifact.workspace_id,
                    manifest.job_id,
                    manifest.command_id,
                    manifest.stage.value,
                    manifest.artifact.sha256,
                    payload,
                    manifest.created_at.isoformat(),
                ),
            )
        return manifest

    def get(self, artifact_id: str) -> ArtifactManifest | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT manifest_json FROM artifact_manifests WHERE artifact_id = ?",
                (artifact_id,),
            ).fetchone()
        return ArtifactManifest.model_validate_json(row["manifest_json"]) if row else None

    def list_for_job(self, workspace_id: str, job_id: str) -> tuple[ArtifactManifest, ...]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT manifest_json FROM artifact_manifests
                WHERE workspace_id = ? AND job_id = ?
                ORDER BY created_at, artifact_id
                """,
                (workspace_id, job_id),
            ).fetchall()
        return tuple(
            ArtifactManifest.model_validate_json(row["manifest_json"]) for row in rows
        )

    def lineage(self, artifact_id: str) -> tuple[ArtifactManifest, ...]:
        """Return the artifact and its registered ancestors, closest first."""

        root = self.get(artifact_id)
        if root is None:
            return ()
        found: list[ArtifactManifest] = []
        visited: set[str] = set()
        queue = [root]
        while queue:
            manifest = queue.pop(0)
            current_id = manifest.artifact.artifact_id
            if current_id in visited:
                continue
            visited.add(current_id)
            found.append(manifest)
            for source_id in manifest.source_artifact_ids:
                source = self.get(source_id)
                if source is not None:
                    queue.append(source)
        return tuple(found)

