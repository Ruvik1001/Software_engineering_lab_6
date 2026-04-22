"""Shared PostgreSQL connection pool for backend services."""

from __future__ import annotations

import os
from psycopg2 import pool

_pool: pool.SimpleConnectionPool | None = None


def get_pool() -> pool.SimpleConnectionPool:
    """Return singleton connection pool for DATABASE_URL."""
    global _pool
    if _pool is None:
        url = os.environ.get("DATABASE_URL")
        if not url:
            msg = "DATABASE_URL is not set. See service .env_example and config/postgres/.env_example."
            raise RuntimeError(msg)
        _pool = pool.SimpleConnectionPool(1, 20, url)
    return _pool


def close_pool() -> None:
    """Close pool if it was created (for tests and shutdown)."""
    global _pool
    if _pool is not None:
        _pool.closeall()
        _pool = None


def reset_pool_for_tests() -> None:
    """Close pool so next get_pool() picks up new DATABASE_URL."""
    close_pool()
