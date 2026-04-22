"""Integration tests for auth service HTTP API."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_register_and_login_success(client: TestClient) -> None:
    """Register user and login returns access token."""
    register = client.post(
        "/api/v1/auth/register",
        json={
            "login": "owner@example.com",
            "password": "pass123",
            "first_name": "Own",
            "last_name": "Er",
        },
    )
    assert register.status_code == 200

    login = client.post(
        "/api/v1/auth/login",
        json={"login": "owner@example.com", "password": "pass123"},
    )
    assert login.status_code == 200
    assert "access_token" in login.json()


def test_register_duplicate_login(client: TestClient) -> None:
    """Registering same login twice returns 400."""
    client.post(
        "/api/v1/auth/register",
        json={"login": "dup@example.com", "password": "pass", "first_name": "A", "last_name": "B"},
    )
    duplicate = client.post(
        "/api/v1/auth/register",
        json={"login": "dup@example.com", "password": "pass", "first_name": "A", "last_name": "B"},
    )
    assert duplicate.status_code == 400


def test_refresh_with_access_token_fails(client: TestClient) -> None:
    """Refreshing with access token must fail."""
    client.post(
        "/api/v1/auth/register",
        json={"login": "r1_refresh@example.com", "password": "pass", "first_name": "A", "last_name": "B"},
    )
    login = client.post("/api/v1/auth/login", json={"login": "r1_refresh@example.com", "password": "pass"})
    assert login.status_code == 200
    bad = client.post("/api/v1/auth/refresh", json={"refresh_token": login.json()["access_token"]})
    assert bad.status_code == 401


def test_register_invalid_email(client: TestClient) -> None:
    """Invalid email in login field yields 422."""
    response = client.post(
        "/api/v1/auth/register",
        json={"login": "not-an-email", "password": "pass123", "first_name": "A", "last_name": "B"},
    )
    assert response.status_code == 422


def test_validate_invalid_token(client: TestClient) -> None:
    """Validating a bad token yields 401."""
    response = client.post("/api/v1/auth/validate", json={"token": "bad-token"})
    assert response.status_code == 401


def test_validate_success(client: TestClient) -> None:
    """Valid token validates and returns integer user_id."""
    client.post(
        "/api/v1/auth/register",
        json={"login": "val_success@example.com", "password": "pass123", "first_name": "A", "last_name": "B"},
    )
    login = client.post(
        "/api/v1/auth/login",
        json={"login": "val_success@example.com", "password": "pass123"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    response = client.post("/api/v1/auth/validate", json={"token": token})
    assert response.status_code == 200
    assert isinstance(response.json()["user_id"], int)
    assert isinstance(response.json()["login"], str)


def test_refresh_invalid_token(client: TestClient) -> None:
    """Refreshing with invalid refresh token yields 401."""
    response = client.post("/api/v1/auth/refresh", json={"refresh_token": "bad-refresh-token"})
    assert response.status_code == 401
