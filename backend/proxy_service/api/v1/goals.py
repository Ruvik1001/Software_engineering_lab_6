"""Proxy goal routes."""

import asyncio

from fastapi import APIRouter, Depends

from use_case.goal_proxy import GoalProxyUseCase
from util.auth import get_token_value, require_user_context
from util.cache import cache_delete, cache_get_json, cache_set_json
from util.dependencies import get_goal_proxy_use_case
from util.redis_client import get_redis
from schema.goals import GoalCreateRequest, GoalResponse
from util.events import build_event
from util.rabbitmq import publish_event_best_effort

goal_proxy_router = APIRouter(prefix="/goals", tags=["proxy-goals"])


@goal_proxy_router.post(
    "",
    summary="Proxy: create goal",
    description="Authorized route. Creates goal in goal service.",
    response_model=GoalResponse,
)
async def create_goal(
    body: GoalCreateRequest,
    token: str = Depends(get_token_value),
    use_case: GoalProxyUseCase = Depends(get_goal_proxy_use_case),
) -> GoalResponse:
    """Authorize and create goal via goal service."""
    user_ctx = await require_user_context(token)
    user_id = int(user_ctx["user_id"])
    created = await use_case.create_goal(token=token, user_id=user_id, payload=body.model_dump())

    redis = get_redis()
    await cache_delete(redis, f"goals:user:{user_id}")

    event = build_event(
        event_type="goal.created",
        producer="proxy_service",
        actor={"user_id": user_id, "user_email": str(user_ctx.get("login") or "")},
        payload={
            "user_id": user_id,
            "user_email": str(user_ctx.get("login") or ""),
            "goal": created,
        },
    )
    asyncio.create_task(publish_event_best_effort(event, routing_key="goal.created"))
    return created


@goal_proxy_router.get(
    "",
    summary="Proxy: list goals",
    description="Authorized route. Returns goals from goal service.",
    response_model=list[GoalResponse],
)
async def list_goals(
    token: str = Depends(get_token_value),
    use_case: GoalProxyUseCase = Depends(get_goal_proxy_use_case),
) -> list[GoalResponse]:
    """Authorize and list goals via goal service."""
    user_id = int((await require_user_context(token))["user_id"])

    redis = get_redis()
    cache_key = f"goals:user:{user_id}"
    cached = await cache_get_json(redis, cache_key)
    if cached is not None:
        return cached

    goals = await use_case.list_goals(token=token, user_id=user_id)
    await cache_set_json(redis, cache_key, goals, ttl_seconds=30)
    return goals
