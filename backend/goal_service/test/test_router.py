"""Integration tests for goal service HTTP API."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_create_and_list_goals(client: TestClient) -> None:
    """Create goal and verify it appears in owner's list."""
    created = client.post(
        "/api/v1/goals",
        json={"title": "Learn FastAPI"},
        headers={"X-User-Id": "1"},
    )
    assert created.status_code == 200

    listed = client.get("/api/v1/goals", headers={"X-User-Id": "1"})
    assert listed.status_code == 200
    assert any(goal["title"] == "Learn FastAPI" for goal in listed.json())

    other_listed = client.get("/api/v1/goals", headers={"X-User-Id": "2"})
    assert other_listed.status_code == 200
    assert not any(goal["title"] == "Learn FastAPI" for goal in other_listed.json())


def test_create_goal_validation_error(client: TestClient) -> None:
    """Empty title triggers validation error (422)."""
    response = client.post("/api/v1/goals", json={"title": ""}, headers={"X-User-Id": "1"})
    assert response.status_code == 422


def test_missing_x_user_id(client: TestClient) -> None:
    """Missing X-User-Id header returns 401."""
    response_post = client.post("/api/v1/goals", json={"title": "T"})
    assert response_post.status_code == 401

    response_get = client.get("/api/v1/goals")
    assert response_get.status_code == 401
