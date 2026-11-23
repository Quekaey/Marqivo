import pytest

from app.engine_contracts import Stage
from app.engine_dependencies import (
    ArtifactDependency,
    EditComponent,
    SQLiteDependencyRepository,
)


def _node(artifact_id, stage, *, scene_id=None, depends_on=()):
    return ArtifactDependency(
        artifact_id=artifact_id,
        workspace_id="workspace-1",
        job_id="job-1",
        stage=stage,
        scene_id=scene_id,
        depends_on=depends_on,
    )


def _graph(repository):
    nodes = (
        _node("s1-script", Stage.SCRIPT, scene_id="scene-1"),
        _node("s1-voice", Stage.VOICE, scene_id="scene-1", depends_on=("s1-script",)),
        _node("s1-visual", Stage.VISUALS, scene_id="scene-1"),
        _node(
            "s1-subtitles",
            Stage.SUBTITLES,
            scene_id="scene-1",
            depends_on=("s1-script", "s1-voice"),
        ),
        _node("s2-script", Stage.SCRIPT, scene_id="scene-2"),
        _node("s2-voice", Stage.VOICE, scene_id="scene-2", depends_on=("s2-script",)),
        _node("s2-visual", Stage.VISUALS, scene_id="scene-2"),
        _node(
            "s2-subtitles",
            Stage.SUBTITLES,
            scene_id="scene-2",
            depends_on=("s2-script", "s2-voice"),
        ),
        _node(
            "composition",
            Stage.COMPOSITION,
            depends_on=(
                "s1-voice",
                "s1-visual",
                "s1-subtitles",
                "s2-voice",
                "s2-visual",
                "s2-subtitles",
            ),
        ),
        _node("export", Stage.EXPORT, depends_on=("composition",)),
    )
    for node in nodes:
        repository.register(node)


def test_narration_edit_invalidates_one_scene_and_shared_outputs(tmp_path):
    repository = SQLiteDependencyRepository(tmp_path / "dependencies.sqlite3")
    _graph(repository)

    plan = repository.plan_scene_edit(
        workspace_id="workspace-1",
        job_id="job-1",
        scene_id="scene-1",
        component=EditComponent.NARRATION,
    )

    assert set(plan.invalidated_artifact_ids) == {
        "s1-script",
        "s1-voice",
        "s1-subtitles",
        "composition",
        "export",
    }
    assert set(plan.preserved_artifact_ids) == {
        "s2-script",
        "s2-voice",
        "s2-visual",
        "s2-subtitles",
        "s1-visual",
    }


def test_visual_edit_preserves_voice_and_subtitles(tmp_path):
    repository = SQLiteDependencyRepository(tmp_path / "dependencies.sqlite3")
    _graph(repository)

    plan = repository.plan_scene_edit(
        workspace_id="workspace-1",
        job_id="job-1",
        scene_id="scene-1",
        component=EditComponent.VISUAL_DIRECTION,
    )

    assert set(plan.invalidated_artifact_ids) == {
        "s1-visual",
        "composition",
        "export",
    }
    assert "s1-voice" in plan.preserved_artifact_ids
    assert "s1-subtitles" in plan.preserved_artifact_ids


def test_subtitle_style_edit_only_rebuilds_composition_and_export(tmp_path):
    repository = SQLiteDependencyRepository(tmp_path / "dependencies.sqlite3")
    _graph(repository)

    plan = repository.plan_scene_edit(
        workspace_id="workspace-1",
        job_id="job-1",
        scene_id="scene-1",
        component=EditComponent.SUBTITLE_STYLE,
    )

    assert set(plan.invalidated_artifact_ids) == {"composition", "export"}


def test_applied_plan_marks_only_selected_artifacts_inactive(tmp_path):
    database = tmp_path / "dependencies.sqlite3"
    repository = SQLiteDependencyRepository(database)
    _graph(repository)
    plan = repository.plan_scene_edit(
        workspace_id="workspace-1",
        job_id="job-1",
        scene_id="scene-1",
        component=EditComponent.VISUAL_DIRECTION,
    )

    assert repository.apply(plan) == 3

    reopened = SQLiteDependencyRepository(database)
    assert not reopened.is_active("s1-visual")
    assert not reopened.is_active("composition")
    assert not reopened.is_active("export")
    assert reopened.is_active("s1-voice")
    assert reopened.is_active("s2-visual")


def test_dependencies_cannot_cross_workspace_or_job(tmp_path):
    repository = SQLiteDependencyRepository(tmp_path / "dependencies.sqlite3")
    repository.register(_node("source", Stage.SCRIPT, scene_id="scene-1"))
    foreign = ArtifactDependency(
        artifact_id="foreign",
        workspace_id="workspace-2",
        job_id="job-2",
        stage=Stage.VOICE,
        scene_id="scene-1",
        depends_on=("source",),
    )

    with pytest.raises(ValueError, match="cross-workspace"):
        repository.register(foreign)


def test_registration_rejects_missing_parent(tmp_path):
    repository = SQLiteDependencyRepository(tmp_path / "dependencies.sqlite3")

    with pytest.raises(ValueError, match="not registered"):
        repository.register(
            _node("voice", Stage.VOICE, scene_id="scene-1", depends_on=("missing",))
        )

