"""Auth service business logic."""

import bcrypt

from interface.repository import AuthRepository
from util.security import decode_token, encode_token


class AuthService:
    """Use-case layer for auth operations."""

    def __init__(self, repo: AuthRepository) -> None:
        """Create service with provided repository."""
        self._repo = repo

    def register(self, data: dict) -> dict:
        """Register a new user using provided payload dict."""
        created = self._repo.create_user(
            login=data["login"],
            password=data["password"],
            first_name=data["first_name"],
            last_name=data["last_name"],
        )
        return {
            "user_id": created.id,
            "login": created.login,
            "first_name": created.first_name,
            "last_name": created.last_name,
        }

    def login(self, login_value: str, password: str) -> dict:
        """Validate credentials and return token pair."""
        user = self._repo.get_user(login_value)
        if not user:
            raise ValueError("invalid credentials")
        if not bcrypt.checkpw(password.encode("utf-8"), user.password_hash.encode("utf-8")):
            raise ValueError("invalid credentials")
        access_token = encode_token({"sub": str(user.id), "login": user.login}, expires_minutes=30)
        refresh_token = encode_token(
            {"sub": str(user.id), "kind": "refresh", "login": user.login},
            expires_minutes=60 * 24,
        )
        return {"access_token": access_token, "refresh_token": refresh_token, "token_type": "bearer"}

    def refresh(self, token: str) -> dict:
        """Issue new access token from refresh token."""
        payload = decode_token(token)
        if payload.get("kind") != "refresh":
            raise ValueError("invalid refresh token")
        login_value = payload.get("login")
        if not login_value:
            raise ValueError("invalid refresh token")
        access_token = encode_token({"sub": str(payload["sub"]), "login": str(login_value)}, expires_minutes=30)
        return {"access_token": access_token, "token_type": "bearer"}

    def validate(self, token: str) -> dict:
        """Validate access token and return user id."""
        payload = decode_token(token)
        login_value = payload.get("login")
        if not login_value:
            raise ValueError("invalid token")
        return {"user_id": int(payload.get("sub")), "login": str(login_value)}
