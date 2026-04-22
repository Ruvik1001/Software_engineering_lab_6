"""Goal service test client (MongoDB)."""

from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

_SERVICE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import mongo_client  # pylint: disable=wrong-import-position


def _purge_service_modules() -> None:
    for k in list(sys.modules.keys()):
        if k in {"main"} or k.startswith("main."):
            del sys.modules[k]
        elif k.startswith(
            ("api.", "schema.", "use_case.", "util.", "model.", "interface.", "implementation.")
        ):
            del sys.modules[k]
        elif k in {"api", "schema", "use_case", "util", "model", "interface", "implementation"}:
            del sys.modules[k]


@pytest.fixture(scope="module")
def client() -> TestClient:
    """Load FastAPI app."""
    if "TEST_MONGODB_URI" in os.environ:
        os.environ["MONGODB_URI"] = os.environ["TEST_MONGODB_URI"]
    mongo_client.reset_client_for_tests()
    _purge_service_modules()

    sys.path.insert(0, str(_SERVICE_DIR))
    main_path = _SERVICE_DIR / "main.py"
    spec = importlib.util.spec_from_file_location("goal_service_main", main_path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return TestClient(module.app)
