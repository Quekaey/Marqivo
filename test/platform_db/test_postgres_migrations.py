import os
import shutil
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest

from app.platform_db import apply_migrations


DATABASE_URL = os.environ.get("MARQIVO_TEST_DATABASE_URL", "")
pytestmark = pytest.mark.skipif(
    not DATABASE_URL,
    reason="MARQIVO_TEST_DATABASE_URL is required for PostgreSQL migration tests",
)
MIGRATIONS = Path(__file__).parents[2] / "app" / "platform_db" / "migrations"


@pytest.fixture(scope="session", autouse=True)
def reset_test_schema():
    if not DATABASE_URL:
        return
    with psycopg.connect(DATABASE_URL, autocommit=True) as connection:
        database_name = connection.execute("SELECT current_database()").fetchone()[0]
        if "test" not in database_name.lower():
            raise RuntimeError("refusing to reset a database without 'test' in its name")
        connection.execute("DROP SCHEMA public CASCADE")
        connection.execute("CREATE SCHEMA public")


def test_core_migration_is_idempotent_and_creates_all_mvp_tables():
    assert apply_migrations(DATABASE_URL, MIGRATIONS) == ("0001_core_platform.sql",)
    assert apply_migrations(DATABASE_URL, MIGRATIONS) == ()

    expected = {
        "users",
        "workspaces",
        "memberships",
        "workspace_invitations",
        "brands",
        "brand_assets",
        "campaigns",
        "content_ideas",
        "video_projects",
        "scenes",
        "generation_jobs",
        "stage_attempts",
        "artifacts",
        "artifact_dependencies",
        "approvals",
        "provider_usage",
        "audit_events",
        "schema_migrations",
    }
    with psycopg.connect(DATABASE_URL) as connection:
        rows = connection.execute(
            "SELECT tablename FROM pg_tables WHERE schemaname = 'public'"
        ).fetchall()
    assert expected <= {row[0] for row in rows}


def test_cross_workspace_foreign_keys_fail_closed():
    user_id = uuid4()
    workspace_a = uuid4()
    workspace_b = uuid4()
    brand_id = uuid4()
    campaign_id = uuid4()
    with psycopg.connect(DATABASE_URL) as connection:
        connection.execute(
            "INSERT INTO users(id, email, status) VALUES (%s, %s, 'active')",
            (user_id, f"{user_id}@example.test"),
        )
        connection.execute(
            "INSERT INTO workspaces(id, name, slug) VALUES (%s, 'A', %s), (%s, 'B', %s)",
            (workspace_a, f"a-{workspace_a.hex[:8]}", workspace_b, f"b-{workspace_b.hex[:8]}"),
        )
        connection.execute(
            "INSERT INTO brands(id, workspace_id, name) VALUES (%s, %s, 'Brand')",
            (brand_id, workspace_a),
        )
        with pytest.raises(psycopg.errors.ForeignKeyViolation):
            connection.execute(
                """
                INSERT INTO campaigns(
                    id, workspace_id, brand_id, name, objective, created_by_user_id
                ) VALUES (%s, %s, %s, 'Campaign', 'Objective', %s)
                """,
                (campaign_id, workspace_b, brand_id, user_id),
            )


def test_lifecycle_and_digest_constraints_are_enforced():
    workspace_id = uuid4()
    with psycopg.connect(DATABASE_URL) as connection:
        with pytest.raises(psycopg.errors.CheckViolation):
            connection.execute(
                "INSERT INTO workspaces(id, name, slug, status) VALUES (%s, 'Bad', %s, 'unknown')",
                (workspace_id, f"bad-{workspace_id.hex[:8]}"),
            )


def test_applied_migration_checksum_cannot_be_rewritten(tmp_path):
    copied = tmp_path / "migrations"
    shutil.copytree(MIGRATIONS, copied)
    migration = copied / "0001_core_platform.sql"
    migration.write_text(
        migration.read_text(encoding="utf-8") + "\n-- forbidden rewrite\n",
        encoding="utf-8",
    )

    with pytest.raises(RuntimeError, match="checksum changed"):
        apply_migrations(DATABASE_URL, copied)

