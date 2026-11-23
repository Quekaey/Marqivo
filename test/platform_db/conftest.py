import os
from pathlib import Path

import psycopg
import pytest

from app.platform_db import apply_migrations


DATABASE_URL = os.environ.get("MARQIVO_TEST_DATABASE_URL", "")
MIGRATIONS = Path(__file__).parents[2] / "app" / "platform_db" / "migrations"


@pytest.fixture(scope="session", autouse=True)
def migrated_database():
    if not DATABASE_URL:
        yield ()
        return
    with psycopg.connect(DATABASE_URL, autocommit=True) as connection:
        database_name = connection.execute("SELECT current_database()").fetchone()[0]
        if "test" not in database_name.lower():
            raise RuntimeError("refusing to reset a database without 'test' in its name")
        connection.execute("DROP SCHEMA public CASCADE")
        connection.execute("CREATE SCHEMA public")
    applied = apply_migrations(DATABASE_URL, MIGRATIONS)
    yield applied
