"""Redis client provider for proxy_service (async)."""

from __future__ import annotations

from redis.asyncio import Redis

from util.config import REDIS_URL

_client: Redis | None = None


def get_redis() -> Redis:
    """Return singleton async Redis client."""
    global _client  # pylint: disable=global-statement
    if _client is None:
        _client = Redis.from_url(REDIS_URL, encoding="utf-8", decode_responses=True)
    return _client

