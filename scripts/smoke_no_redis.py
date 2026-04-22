from __future__ import annotations

import time

import httpx


BASE = "http://127.0.0.1:8000"


def main() -> None:
    ts = int(time.time())
    login = f"smoke_noredis_{ts}@example.com"
    password = "qwerty"

    with httpx.Client(timeout=10) as c:
        r = c.post(
            f"{BASE}/api/v1/auth/register",
            json={"login": login, "password": password, "first_name": "Smoke", "last_name": "NoRedis"},
        )
        r.raise_for_status()

        r = c.post(f"{BASE}/api/v1/auth/login", json={"login": login, "password": password})
        r.raise_for_status()
        token = r.json()["access_token"]
        h = {"Authorization": f"Bearer {token}"}

        r = c.post(f"{BASE}/api/v1/goals", headers=h, json={"title": "No redis goal"})
        r.raise_for_status()
        goal = r.json()
        goal_id = goal["id"]

        r = c.post(f"{BASE}/api/v1/tasks", headers=h, json={"goal_id": goal_id, "title": "t1", "status": "new"})
        r.raise_for_status()
        task_id = r.json()["id"]

        c.get(f"{BASE}/api/v1/goals", headers=h).raise_for_status()
        c.get(f"{BASE}/api/v1/tasks/by-goal/{goal_id}", headers=h).raise_for_status()
        c.patch(f"{BASE}/api/v1/tasks/{task_id}/status", headers=h, json={"status": "done"}).raise_for_status()

        # When Redis is down, rate limiting should not block traffic.
        for _ in range(12):
            rr = c.post(f"{BASE}/api/v1/auth/login", json={"login": login, "password": password})
            rr.raise_for_status()

    print("OK")


if __name__ == "__main__":
    main()

