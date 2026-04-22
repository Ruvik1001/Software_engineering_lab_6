"""Proxy auth helpers (bearer token + validation via auth_service)."""

from __future__ import annotations

import asyncio
import hashlib
import json

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import httpx

from util.config import AUTH_URL
from util.redis_client import get_redis

bearer_scheme = HTTPBearer(auto_error=False)


def get_token_value(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> str:
    """Extract bearer token string from Authorization header."""
    # NOTE: HTTPBearer injects credentials; auto_error=False keeps it None on missing/bad scheme.
    if credentials is None or not credentials.scheme.lower().startswith("bearer"):
        raise HTTPException(status_code=401, detail="missing bearer token")
    return credentials.credentials


async def require_user(token: str) -> int:
    """Validate token via auth service and return user_id."""
    ctx = await require_user_context(token)
    return ctx["user_id"]


async def require_user_context(token: str) -> dict[str, object]:
    """Validate token via auth service and return user context (id + login)."""
    redis = get_redis()
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    cache_key = f"access_token:user_id:{token_hash}"

    try:
        cached = await redis.get(cache_key)
        if cached is not None:
            # Refresh TTL asynchronously (lazy keep-alive on access token checks).
            asyncio.create_task(redis.expire(cache_key, 60))
            cached_str = cached.decode("utf-8") if isinstance(cached, (bytes, bytearray)) else str(cached)
            try:
                cached_json = json.loads(cached_str)
                user_id = int(cached_json["user_id"])
                login = str(cached_json.get("login") or "")
                if login:
                    return {"user_id": user_id, "login": login}
            except Exception:  # pylint: disable=broad-except
                return {"user_id": int(cached_str), "login": ""}
    except Exception:  # pylint: disable=broad-except
        cached = None

    async with httpx.AsyncClient(timeout=5) as client:
        resp = await client.post(
            f"{AUTH_URL}/api/v1/auth/validate",
            json={"token": token},
        )
    if resp.status_code != 200:
        raise HTTPException(status_code=401, detail="invalid token")

    data = resp.json()
    user_id = int(data["user_id"])
    login = str(data.get("login") or "")

    # Cache mapping for access tokens (refresh not cached).
    try:
        value = json.dumps({"user_id": user_id, "login": login}, ensure_ascii=False)
        asyncio.create_task(redis.set(cache_key, value, ex=60))
    except Exception:  # pylint: disable=broad-except
        pass
    return {"user_id": user_id, "login": login}
