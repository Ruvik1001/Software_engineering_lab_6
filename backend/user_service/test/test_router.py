"""Integration tests for user service HTTP API."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_create_and_get_user(client: TestClient) -> None:
    """Create user and fetch by login."""
    created = client.post(
        "/api/v1/users",
        json={"login": "john@example.com", "first_name": "John", "last_name": "Doe"},
    )
    assert created.status_code == 200

    fetched = client.get("/api/v1/users/by-login/john@example.com")
    assert fetched.status_code == 200
    assert fetched.json()["first_name"] == "John"


def test_user_not_found(client: TestClient) -> None:
    """Fetching unknown user returns 404."""
    response = client.get("/api/v1/users/by-login/unknown@example.com")
    assert response.status_code == 404


def test_create_duplicate_user(client: TestClient) -> None:
    """Creating duplicate login returns 400."""
    client.post(
        "/api/v1/users",
        json={"login": "dup_user@example.com", "first_name": "A", "last_name": "B"},
    )
    duplicate = client.post(
        "/api/v1/users",
        json={"login": "dup_user@example.com", "first_name": "A", "last_name": "B"},
    )
    assert duplicate.status_code == 400


def test_create_user_invalid_email(client: TestClient) -> None:
    """Invalid email yields 422."""
    created = client.post(
        "/api/v1/users",
        json={"login": "not-an-email", "first_name": "A", "last_name": "B"},
    )
    assert created.status_code == 422


def test_search_users_by_mask(client: TestClient) -> None:
    """Search by mask returns created user."""
    login = "mask_user@example.com"
    client.post("/api/v1/users", json={"login": login, "first_name": "Alice", "last_name": "Wonder"})
    response = client.get("/api/v1/users/search", params={"mask": "alice"})
    assert response.status_code == 200
    payload = response.json()
    assert any(u["login"] == login for u in payload)


def test_search_users_by_mask_validation_error(client: TestClient) -> None:
    """Empty mask yields 422."""
    response = client.get("/api/v1/users/search", params={"mask": ""})
    assert response.status_code == 422
