"""Event builders for lab 6 (Event-Driven)."""

from __future__ import annotations

import datetime as dt
import uuid


def build_event(*, event_type: str, producer: str, payload: dict, actor: dict | None = None) -> dict:
    now = dt.datetime.now(dt.timezone.utc)
    return {
        "event_id": str(uuid.uuid4()),
        "event_type": event_type,
        "occurred_at": now.isoformat(),
        "producer": producer,
        "actor": actor or {},
        "payload": payload,
    }

