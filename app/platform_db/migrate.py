"""Small checksum-verified PostgreSQL migration runner."""

from __future__ import annotations

import argparse
import hashlib
import os
from pathlib import Path

import psycopg


DEFAULT_MIGRATIONS = Path(__file__).with_name("migrations")


def _checksum(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def apply_migrations(database_url: str, migrations_dir: Path = DEFAULT_MIGRATIONS) -> tuple[str, ...]:
    migrations = sorted(migrations_dir.glob("*.sql"))
    if not migrations:
        raise ValueError(f"no migrations found in {migrations_dir}")
    applied: list[str] = []
    with psycopg.connect(database_url) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    version text PRIMARY KEY,
                    checksum char(64) NOT NULL,
                    applied_at timestamptz NOT NULL DEFAULT now()
                )
                """
            )
            cursor.execute("LOCK TABLE schema_migrations IN EXCLUSIVE MODE")
            for migration in migrations:
                content = migration.read_bytes()
                checksum = _checksum(content)
                row = cursor.execute(
                    "SELECT checksum FROM schema_migrations WHERE version = %s",
                    (migration.name,),
                ).fetchone()
                if row:
                    if row[0].strip() != checksum:
                        raise RuntimeError(
                            f"applied migration checksum changed: {migration.name}"
                        )
                    continue
                cursor.execute(content.decode("utf-8"))
                cursor.execute(
                    "INSERT INTO schema_migrations(version, checksum) VALUES (%s, %s)",
                    (migration.name, checksum),
                )
                applied.append(migration.name)
    return tuple(applied)


def main() -> int:
    parser = argparse.ArgumentParser(description="Apply MARQIVO PostgreSQL migrations")
    parser.add_argument(
        "--migrations",
        type=Path,
        default=DEFAULT_MIGRATIONS,
        help="Directory containing ordered .sql migrations",
    )
    args = parser.parse_args()
    database_url = os.environ.get("MARQIVO_DATABASE_URL", "").strip()
    if not database_url:
        parser.error("MARQIVO_DATABASE_URL is required")
    for version in apply_migrations(database_url, args.migrations):
        print(f"applied {version}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

