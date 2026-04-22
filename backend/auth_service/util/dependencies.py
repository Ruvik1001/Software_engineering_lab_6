"""FastAPI dependency providers for auth service."""

from collections.abc import Generator

from fastapi import Depends

from implementation.mongo_auth_repository import MongoAuthRepository
from interface.repository import AuthRepository
from use_case.service import AuthService
from util.db import get_db


def get_auth_repository() -> Generator[AuthRepository, None, None]:
    """Provide auth repository instance."""
    yield MongoAuthRepository(get_db)


def get_auth_service(repo: AuthRepository = Depends(get_auth_repository)) -> AuthService:
    """Provide auth service instance."""
    return AuthService(repo=repo)
