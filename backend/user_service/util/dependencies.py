"""FastAPI dependency providers for user service."""

from collections.abc import Generator

from fastapi import Depends

from implementation.mongo_user_repository import MongoUserRepository
from interface.repository import UserRepository
from use_case.service import UserService
from util.db import get_db


def get_user_repository() -> Generator[UserRepository, None, None]:
    """Provide user repository instance."""
    yield MongoUserRepository(get_db)


def get_user_service(repo: UserRepository = Depends(get_user_repository)) -> UserService:
    """Provide user service instance."""
    return UserService(repo=repo)
