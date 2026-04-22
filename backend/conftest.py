"""Shared pytest hooks for backend integration tests (MongoDB)."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from pymongo import MongoClient

_REPO_ROOT = Path(__file__).resolve().parents[1]


def _load_test_env_file() -> None:
    path = _REPO_ROOT / "config" / "test.env_example"
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        name = key.strip()
        val = value.strip().strip('"').strip("'")
        if name:
            os.environ.setdefault(name, val)


def pytest_configure(config: object) -> None:
    """Load integration defaults before service tests import application modules."""
    _ = config
    _load_test_env_file()


_DEMO_HASH = "$2b$10$4jk2GNhoLiB6EDMUaEP4kuear4sjujx8ZgZ/HLBfDl9R93TthQdWG"  # demo123


def _mongo() -> tuple[MongoClient, object]:
    uri = os.environ.get("TEST_MONGODB_URI") or os.environ.get("MONGODB_URI") or "mongodb://127.0.0.1:27018"
    db_name = os.environ.get("MONGODB_DB", "planner")
    client = MongoClient(uri, serverSelectionTimeoutMS=3000)
    return client, client[db_name]


def _reset_planner_collections(db: object) -> None:
    for name in ("users", "goals", "tasks", "counters"):
        db[name].delete_many({})


def _ensure_indexes(db: object) -> None:
    db["users"].create_index("login", unique=True)
    db["users"].create_index("id", unique=True)
    db["goals"].create_index("id", unique=True)
    db["goals"].create_index([("owner_id", 1), ("id", 1)])
    db["tasks"].create_index("id", unique=True)
    db["tasks"].create_index([("goal_id", 1), ("owner_id", 1), ("id", 1)])


def _seed_goal_service_data(db: object) -> None:
    db["counters"].insert_many(
        [
            {"_id": "users", "seq": 2},
            {"_id": "goals", "seq": 0},
            {"_id": "tasks", "seq": 0},
        ]
    )
    db["users"].insert_many(
        [
            {"id": 1, "login": "seed1@test.local", "password_hash": _DEMO_HASH, "first_name": "Seed", "last_name": "One"},
            {"id": 2, "login": "seed2@test.local", "password_hash": _DEMO_HASH, "first_name": "Seed", "last_name": "Two"},
        ]
    )


def _seed_task_service_data(db: object) -> None:
    _seed_goal_service_data(db)
    db["counters"].update_one({"_id": "goals"}, {"$set": {"seq": 1}}, upsert=True)
    db["goals"].insert_one({"id": 1, "owner_id": 1, "title": "Seed goal for tasks"})


@pytest.fixture(autouse=True)
def _truncate_app_tables(request: pytest.FixtureRequest) -> None:
    """Reset Mongo collections between tests for services that use MongoDB."""
    path_str = str(request.fspath)
    if "proxy_service" in path_str or "notification_service" in path_str or "calendar_service" in path_str:
        yield
        return
    if "/test/" not in path_str.replace("\\", "/"):
        yield
        return
    client, db = _mongo()
    try:
        _reset_planner_collections(db)
        _ensure_indexes(db)
        if "goal_service" in path_str:
            _seed_goal_service_data(db)
        if "task_service" in path_str:
            _seed_task_service_data(db)
    finally:
        client.close()
    yield
