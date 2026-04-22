"""Integration tests for task service HTTP API."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_task_lifecycle(client: TestClient) -> None:
    """Create task, list by goal, update status, and enforce ownership."""
    created = client.post(
        "/api/v1/tasks",
        json={"goal_id": 1, "title": "Task 1"},
        headers={"X-User-Id": "1"},
    )
    assert created.status_code == 200
    task_id = created.json()["id"]

    listed = client.get("/api/v1/tasks/by-goal/1", headers={"X-User-Id": "1"})
    assert listed.status_code == 200
    assert len(listed.json()) >= 1

    updated = client.patch(
        f"/api/v1/tasks/{task_id}/status",
        json={"status": "done"},
        headers={"X-User-Id": "1"},
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "done"

    other_listed = client.get("/api/v1/tasks/by-goal/1", headers={"X-User-Id": "2"})
    assert other_listed.status_code == 200
    assert len(other_listed.json()) == 0

    other_update = client.patch(
        f"/api/v1/tasks/{task_id}/status",
        json={"status": "done"},
        headers={"X-User-Id": "2"},
    )
    assert other_update.status_code == 404


def test_invalid_status_on_create(client: TestClient) -> None:
    """Creating a task with invalid status returns 400."""
    response = client.post(
        "/api/v1/tasks",
        json={"goal_id": 1, "title": "T", "status": "bad"},
        headers={"X-User-Id": "1"},
    )
    assert response.status_code == 400


def test_update_missing_task(client: TestClient) -> None:
    """Updating a non-existing task returns 404."""
    response = client.patch(
        "/api/v1/tasks/9999/status",
        json={"status": "done"},
        headers={"X-User-Id": "1"},
    )
    assert response.status_code == 404


def test_missing_x_user_id(client: TestClient) -> None:
    """Missing X-User-Id header returns 401."""
    response_post = client.post("/api/v1/tasks", json={"goal_id": 1, "title": "T"})
    assert response_post.status_code == 401

    response_patch = client.patch("/api/v1/tasks/1/status", json={"status": "done"})
    assert response_patch.status_code == 401


def test_tasks_by_goal_missing_x_user_id(client: TestClient) -> None:
    """Missing X-User-Id header returns 401 for list endpoint."""
    response = client.get("/api/v1/tasks/by-goal/1")
    assert response.status_code == 401
