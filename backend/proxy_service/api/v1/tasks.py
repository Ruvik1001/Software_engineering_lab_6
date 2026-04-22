"""Proxy task routes."""

import asyncio

from fastapi import APIRouter, Depends

from use_case.task_proxy import TaskProxyUseCase
from util.auth import get_token_value, require_user_context
from util.cache import cache_delete, cache_get_json, cache_set_json
from util.dependencies import get_task_proxy_use_case
from util.redis_client import get_redis
from schema.tasks import TaskCreateRequest, TaskResponse, TaskUpdateStatusRequest
from util.events import build_event
from util.rabbitmq import publish_event_best_effort

task_proxy_router = APIRouter(prefix="/tasks", tags=["proxy-tasks"])


@task_proxy_router.post(
    "",
    summary="Proxy: create task",
    description="Authorized route. Creates task in task service.",
    response_model=TaskResponse,
)
async def create_task(
    body: TaskCreateRequest,
    token: str = Depends(get_token_value),
    use_case: TaskProxyUseCase = Depends(get_task_proxy_use_case),
) -> TaskResponse:
    """Authorize and create task via task service."""
    user_ctx = await require_user_context(token)
    user_id = int(user_ctx["user_id"])
    created = await use_case.create_task(token=token, user_id=user_id, payload=body.model_dump())

    redis = get_redis()
    goal_id = body.goal_id
    await cache_delete(redis, f"tasks:user:{user_id}:goal:{goal_id}")
    await cache_delete(redis, f"goals:user:{user_id}")

    event = build_event(
        event_type="task.created",
        producer="proxy_service",
        actor={"user_id": user_id, "user_email": str(user_ctx.get("login") or "")},
        payload={
            "user_id": user_id,
            "user_email": str(user_ctx.get("login") or ""),
            "task": created,
        },
    )
    asyncio.create_task(publish_event_best_effort(event, routing_key="task.created"))
    return created


@task_proxy_router.get(
    "/by-goal/{goal_id}",
    summary="Proxy: list goal tasks",
    description="Authorized route. Returns tasks for selected goal.",
    response_model=list[TaskResponse],
)
async def tasks_by_goal(
    goal_id: int,
    token: str = Depends(get_token_value),
    use_case: TaskProxyUseCase = Depends(get_task_proxy_use_case),
) -> list[TaskResponse]:
    """Authorize and list tasks for goal via task service."""
    user_id = int((await require_user_context(token))["user_id"])

    redis = get_redis()
    cache_key = f"tasks:user:{user_id}:goal:{goal_id}"
    cached = await cache_get_json(redis, cache_key)
    if cached is not None:
        return cached

    tasks = await use_case.by_goal(token=token, user_id=user_id, goal_id=goal_id)
    await cache_set_json(redis, cache_key, tasks, ttl_seconds=10)
    return tasks


@task_proxy_router.patch(
    "/{task_id}/status",
    summary="Proxy: update task status",
    description="Authorized route. Updates task status in task service.",
    response_model=TaskResponse,
)
async def task_status(
    task_id: int,
    body: TaskUpdateStatusRequest,
    token: str = Depends(get_token_value),
    use_case: TaskProxyUseCase = Depends(get_task_proxy_use_case),
) -> TaskResponse:
    """Authorize and update task status via task service."""
    user_ctx = await require_user_context(token)
    user_id = int(user_ctx["user_id"])
    updated = await use_case.update_status(token=token, user_id=user_id, task_id=task_id, payload=body.model_dump())

    redis = get_redis()
    goal_id = int(updated.get("goal_id")) if isinstance(updated, dict) and "goal_id" in updated else None
    if goal_id is not None:
        await cache_delete(redis, f"tasks:user:{user_id}:goal:{goal_id}")

    event = build_event(
        event_type="task.status_changed",
        producer="proxy_service",
        actor={"user_id": user_id, "user_email": str(user_ctx.get("login") or "")},
        payload={
            "user_id": user_id,
            "user_email": str(user_ctx.get("login") or ""),
            "task": updated,
        },
    )
    asyncio.create_task(publish_event_best_effort(event, routing_key="task.status_changed"))
    return updated
