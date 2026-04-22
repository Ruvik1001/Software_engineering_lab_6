"""Expose shared MongoDB client with import path resolution (repo vs Docker image)."""

from __future__ import annotations

import sys
from pathlib import Path

_util_dir = Path(__file__).resolve().parent
_service_root = _util_dir.parent
_backend_root = _service_root.parent
for _root in (_service_root, _backend_root):
    if (_root / "mongo_client.py").exists():
        _path = str(_root)
        if _path not in sys.path:
            sys.path.insert(0, _path)
        break
else:
    msg = "mongo_client.py not found next to the service directory or under backend/."
    raise RuntimeError(msg)

import mongo_client as _mongo_client  # pylint: disable=wrong-import-position

get_db = _mongo_client.get_db
close_client = _mongo_client.close_client
