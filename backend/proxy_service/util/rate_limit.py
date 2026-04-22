"""Rate limiting helpers for proxy_service."""

from __future__ import annotations

import time

from redis.asyncio import Redis


async def fixed_window_limit(
    redis: Redis,
    key_prefix: str,
    limit: int,
    window_seconds: int,
) -> tuple[bool, int, int, int]:
    """
    Fixed window counter rate limit.

    Returns (allowed, limit, remaining, reset_unix).
    """
    now = int(time.time())
    window_start = now - (now % window_seconds)
    reset_unix = window_start + window_seconds
    key = f"{key_prefix}:{window_start}"

    try:
        # Atomic enough for lab: INCR + EXPIRE guarded by "first hit".
        current = await redis.incr(key)
        if current == 1:
            await redis.expire(key, window_seconds)
    except Exception:  # pylint: disable=broad-except
        # If Redis is unavailable, do not block user traffic.
        return True, limit, limit, reset_unix

    remaining = max(0, limit - int(current))
    allowed = int(current) <= limit
    return allowed, limit, remaining, reset_unix

