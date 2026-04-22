"""Cache helpers (lazy cache-aside) for proxy_service."""

from __future__ import annotations

import json
from typing import Any

from redis.asyncio import Redis


async def cache_get_json(redis: Redis, key: str) -> Any | None:
    """Get JSON value by key, return parsed object or None."""
    try:
        value = await redis.get(key)
        if value is None:
            return None
        return json.loads(value)
    except Exception:  # pylint: disable=broad-except
        return None


async def cache_set_json(redis: Redis, key: str, value: Any, ttl_seconds: int) -> None:
    """Set JSON value with TTL."""
    try:
        payload = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
        await redis.set(key, payload, ex=ttl_seconds)
    except Exception:  # pylint: disable=broad-except
        return


async def cache_delete(redis: Redis, key: str) -> None:
    """Delete key (ignore if absent)."""
    try:
        await redis.delete(key)
    except Exception:  # pylint: disable=broad-except
        return

