"""Proxy user routes."""

from fastapi import APIRouter, Depends, Query

from use_case.user_proxy import UserProxyUseCase
from util.auth import get_token_value, require_user
from util.cache import cache_get_json, cache_set_json
from util.dependencies import get_user_proxy_use_case
from util.redis_client import get_redis
from schema.users import UserResponse

user_proxy_router = APIRouter(prefix="/users", tags=["proxy-users"])


@user_proxy_router.get(
    "/by-login/{login}",
    summary="Proxy: get user by login",
    description="Authorized route. Fetches one user profile.",
    response_model=UserResponse,
)
async def user_by_login(
    login: str,
    token: str = Depends(get_token_value),
    use_case: UserProxyUseCase = Depends(get_user_proxy_use_case),
) -> UserResponse:
    """Authorize and fetch user by login via user service."""
    await require_user(token)
    redis = get_redis()
    cache_key = f"users:by_login:{login}"
    cached = await cache_get_json(redis, cache_key)
    if cached is not None:
        return cached

    user = await use_case.by_login(token=token, login=login)
    await cache_set_json(redis, cache_key, user, ttl_seconds=60)
    return user


@user_proxy_router.get(
    "/search",
    summary="Proxy: search users",
    description="Authorized route. Finds users by name mask.",
    response_model=list[UserResponse],
)
async def user_search(
    mask: str = Query(min_length=1),
    token: str = Depends(get_token_value),
    use_case: UserProxyUseCase = Depends(get_user_proxy_use_case),
) -> list[UserResponse]:
    """Authorize and search users via user service."""
    await require_user(token)
    redis = get_redis()
    norm_mask = mask.strip().lower()
    cache_key = f"users:search_mask:{norm_mask}"
    cached = await cache_get_json(redis, cache_key)
    if cached is not None:
        return cached

    users = await use_case.search(token=token, mask=mask)
    await cache_set_json(redis, cache_key, users, ttl_seconds=10)
    return users
