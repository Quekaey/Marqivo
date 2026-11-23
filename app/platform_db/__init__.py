"""PostgreSQL migration support for the MARQIVO product platform."""

from .migrate import apply_migrations

__all__ = ["apply_migrations"]

