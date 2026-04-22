"""Proxy auth routes."""

from __future__ import annotations

import hashlib
import asyncio

import httpx
from fastapi import APIRouter, Depends
from fastapi import HTTPException, Request
import json

from use_case.auth_proxy import AuthProxyUseCase
from util.dependencies import get_auth_proxy_use_case
from util.rate_limit import fixed_window_limit
from util.redis_client import get_redis
from schema.auth import (
    AuthLoginRequest,
    AuthRegisterRequest,
    AuthRegisterResponse,
    AuthRefreshRequest,
    AuthTokenResponse,
)
from util.config import AUTH_URL
from util.events import build_event
from util.rabbitmq import publish_event_best_effort

auth_proxy_router = APIRouter(prefix="/auth", tags=["proxy-auth"])


@auth_proxy_router.post(
    "/register",
    summary="Proxy: register",
    description="Passes registration request to auth service.",
    response_model=AuthRegisterResponse,
)
async def register(
    body: AuthRegisterRequest,
    use_case: AuthProxyUseCase = Depends(get_auth_proxy_use_case),
) -> AuthRegisterResponse:
    """Forward registration request to auth service."""
    created = await use_case.register(body.model_dump())

    event = build_event(
        event_type="user.registered",
        producer="proxy_service",
        actor={"user_email": body.login},
        payload={
            "user_id": int(created.get("user_id")) if isinstance(created, dict) and "user_id" in created else None,
            "user_email": str(body.login),
            "user": created,
        },
    )
    asyncio.create_task(publish_event_best_effort(event, routing_key="user.registered"))
    return created


@auth_proxy_router.post(
    "/login",
    summary="Proxy: login",
    description="Passes login request to auth service.",
    response_model=AuthTokenResponse,
)
async def login(
    body: AuthLoginRequest,
    request: Request,
    use_case: AuthProxyUseCase = Depends(get_auth_proxy_use_case),
) -> AuthTokenResponse:
    """Forward login request to auth service."""
    redis = get_redis()

    ip = request.client.host if request.client else "unknown"
    key_prefix = f"rl:auth_login:ip:{ip}:login:{body.login}"
    allowed, limit, remaining, reset_unix = await fixed_window_limit(
        redis=redis,
        key_prefix=key_prefix,
        limit=10,
        window_seconds=60,
    )
    if not allowed:
        raise HTTPException(
            status_code=429,
            detail="too many requests",
            headers={
                "X-RateLimit-Limit": str(limit),
                "X-RateLimit-Remaining": str(remaining),
                "X-RateLimit-Reset": str(reset_unix),
            },
        )

    tokens = await use_case.login(body.model_dump())

    # Cache access token -> user_id for 60s (refresh token is not cached).
    access_token = tokens.get("access_token") if isinstance(tokens, dict) else None
    if access_token:
        token_hash = hashlib.sha256(access_token.encode("utf-8")).hexdigest()
        cache_key = f"access_token:user_id:{token_hash}"
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                resp = await client.post(f"{AUTH_URL}/api/v1/auth/validate", json={"token": access_token})
            if resp.status_code == 200:
                data = resp.json()
                user_id = int(data["user_id"])
                login_value = str(data.get("login") or "")
                try:
                    value = json.dumps({"user_id": user_id, "login": login_value}, ensure_ascii=False)
                    await redis.set(cache_key, value, ex=60)
                except Exception:  # pylint: disable=broad-except
                    pass

                event = build_event(
                    event_type="user.logged_in",
                    producer="proxy_service",
                    actor={"user_id": user_id, "user_email": login_value},
                    payload={"user_id": user_id, "user_email": login_value},
                )
                asyncio.create_task(publish_event_best_effort(event, routing_key="user.logged_in"))
        except httpx.RequestError:
            # Best-effort cache warmup: do not fail login if auth validate is temporarily unavailable.
            pass

    return tokens


@auth_proxy_router.post(
    "/refresh",
    summary="Proxy: refresh token",
    description="Passes refresh request to auth service.",
    response_model=AuthTokenResponse,
)
async def refresh(
    body: AuthRefreshRequest,
    use_case: AuthProxyUseCase = Depends(get_auth_proxy_use_case),
) -> AuthTokenResponse:
    """Forward refresh request to auth service."""
    return await use_case.refresh(body.model_dump())
