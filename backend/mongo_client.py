"""Shared MongoDB client for backend services.

This module mirrors the role of ``postgres_pool.py`` from LAB_3: it provides a
process-wide singleton client that repositories can use via DI.
"""

from __future__ import annotations

import os

from pymongo import MongoClient
from pymongo.database import Database

_client: MongoClient | None = None


def get_client() -> MongoClient:
    """Return singleton MongoClient configured via env."""
    global _client
    if _client is None:
        uri = os.environ.get("MONGODB_URI")
        if not uri:
            msg = "MONGODB_URI is not set. See service .env_example and README.md."
            raise RuntimeError(msg)
        # Keep settings conservative: PyMongo pools connections internally.
        _client = MongoClient(uri, serverSelectionTimeoutMS=3000)
    return _client


def get_db() -> Database:
    """Return configured database (``MONGODB_DB``)."""
    name = os.environ.get("MONGODB_DB", "planner")
    return get_client()[name]


def close_client() -> None:
    """Close client if it was created (for tests and shutdown)."""
    global _client
    if _client is not None:
        _client.close()
        _client = None


def reset_client_for_tests() -> None:
    """Close client so next get_client() picks up new MONGODB_URI."""
    close_client()
