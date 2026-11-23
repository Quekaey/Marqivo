"""SQLite dependency graph and selective invalidation planner."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from app.engine_contracts import Stage

from .models import ArtifactDependency, EditComponent, InvalidationPlan


_ROOT_STAGES = {
    EditComponent.NARRATION: frozenset({Stage.SCRIPT}),
    EditComponent.VISUAL_DIRECTION: frozenset({Stage.VISUALS}),
    EditComponent.VOICE_SELECTION: frozenset({Stage.VOICE}),
    EditComponent.TIMING: frozenset({Stage.SCRIPT, Stage.VOICE, Stage.VISUALS}),
    EditComponent.SUBTITLE_STYLE: frozenset({Stage.COMPOSITION}),
}


class SQLiteDependencyRepository:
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
                CREATE TABLE IF NOT EXISTS artifact_dependencies (
                    artifact_id TEXT PRIMARY KEY,
                    workspace_id TEXT NOT NULL,
                    job_id TEXT NOT NULL,
                    stage TEXT NOT NULL,
                    scene_id TEXT,
                    dependency_json TEXT NOT NULL,
                    invalidated_at TEXT,
                    invalidation_reason TEXT
                )
                """
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS artifact_dependencies_job "
                "ON artifact_dependencies(workspace_id, job_id, scene_id, stage)"
            )

    def register(self, dependency: ArtifactDependency) -> ArtifactDependency:
        payload = dependency.model_dump_json()
        with self._connect() as connection:
            existing = connection.execute(
                "SELECT dependency_json FROM artifact_dependencies WHERE artifact_id = ?",
                (dependency.artifact_id,),
            ).fetchone()
            if existing:
                if existing["dependency_json"] != payload:
                    raise ValueError("artifact dependency already exists with different content")
                return ArtifactDependency.model_validate_json(existing["dependency_json"])
            for parent_id in dependency.depends_on:
                parent = connection.execute(
                    """
                    SELECT workspace_id, job_id FROM artifact_dependencies
                    WHERE artifact_id = ?
                    """,
                    (parent_id,),
                ).fetchone()
                if parent is None:
                    raise ValueError(f"dependency is not registered: {parent_id}")
                if (
                    parent["workspace_id"] != dependency.workspace_id
                    or parent["job_id"] != dependency.job_id
                ):
                    raise ValueError("cross-workspace or cross-job dependencies are forbidden")
            connection.execute(
                """
                INSERT INTO artifact_dependencies (
                    artifact_id, workspace_id, job_id, stage, scene_id,
                    dependency_json
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    dependency.artifact_id,
                    dependency.workspace_id,
                    dependency.job_id,
                    dependency.stage.value,
                    dependency.scene_id,
                    payload,
                ),
            )
        return dependency

    def plan_scene_edit(
        self,
        *,
        workspace_id: str,
        job_id: str,
        scene_id: str,
        component: EditComponent,
    ) -> InvalidationPlan:
        nodes = self._active_nodes(workspace_id, job_id)
        root_stages = _ROOT_STAGES[component]
        if component == EditComponent.SUBTITLE_STYLE:
            roots = {
                node.artifact_id for node in nodes if node.stage in root_stages
            }
        else:
            roots = {
                node.artifact_id
                for node in nodes
                if node.scene_id == scene_id and node.stage in root_stages
            }
        if not roots:
            raise ValueError("no active artifacts match the requested edit")
        return self._plan(
            workspace_id=workspace_id,
            job_id=job_id,
            nodes=nodes,
            roots=roots,
            component=component,
            scene_id=scene_id,
            reason=f"{component.value} changed for scene {scene_id}",
        )

    def plan_artifact_change(
        self,
        *,
        workspace_id: str,
        job_id: str,
        artifact_ids: tuple[str, ...],
        reason: str,
    ) -> InvalidationPlan:
        nodes = self._active_nodes(workspace_id, job_id)
        available = {node.artifact_id for node in nodes}
        roots = set(artifact_ids)
        if not roots or not roots <= available:
            raise ValueError("changed artifacts must be active in the workspace job")
        return self._plan(
            workspace_id=workspace_id,
            job_id=job_id,
            nodes=nodes,
            roots=roots,
            component=None,
            scene_id=None,
            reason=reason,
        )

    def apply(self, plan: InvalidationPlan) -> int:
        if not plan.invalidated_artifact_ids:
            return 0
        placeholders = ",".join("?" for _ in plan.invalidated_artifact_ids)
        parameters = (
            datetime.now(timezone.utc).isoformat(),
            plan.reason,
            plan.workspace_id,
            plan.job_id,
            *plan.invalidated_artifact_ids,
        )
        with self._connect() as connection:
            changed = connection.execute(
                f"""
                UPDATE artifact_dependencies
                SET invalidated_at = ?, invalidation_reason = ?
                WHERE workspace_id = ? AND job_id = ?
                  AND invalidated_at IS NULL
                  AND artifact_id IN ({placeholders})
                """,
                parameters,
            ).rowcount
        return changed

    def is_active(self, artifact_id: str) -> bool:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT invalidated_at FROM artifact_dependencies WHERE artifact_id = ?",
                (artifact_id,),
            ).fetchone()
        return row is not None and row["invalidated_at"] is None

    def _active_nodes(
        self, workspace_id: str, job_id: str
    ) -> tuple[ArtifactDependency, ...]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT dependency_json FROM artifact_dependencies
                WHERE workspace_id = ? AND job_id = ? AND invalidated_at IS NULL
                ORDER BY artifact_id
                """,
                (workspace_id, job_id),
            ).fetchall()
        return tuple(
            ArtifactDependency.model_validate_json(row["dependency_json"])
            for row in rows
        )

    @staticmethod
    def _plan(
        *,
        workspace_id: str,
        job_id: str,
        nodes: tuple[ArtifactDependency, ...],
        roots: set[str],
        component: EditComponent | None,
        scene_id: str | None,
        reason: str,
    ) -> InvalidationPlan:
        invalidated = set(roots)
        changed = True
        while changed:
            changed = False
            for node in nodes:
                if node.artifact_id in invalidated:
                    continue
                if invalidated.intersection(node.depends_on):
                    invalidated.add(node.artifact_id)
                    changed = True
        all_ids = {node.artifact_id for node in nodes}
        return InvalidationPlan(
            workspace_id=workspace_id,
            job_id=job_id,
            component=component,
            scene_id=scene_id,
            root_artifact_ids=tuple(sorted(roots)),
            invalidated_artifact_ids=tuple(sorted(invalidated)),
            preserved_artifact_ids=tuple(sorted(all_ids - invalidated)),
            reason=reason,
        )

