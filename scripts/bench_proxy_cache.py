from __future__ import annotations

import statistics
import time

import httpx


BASE_URL = "http://127.0.0.1:8000"


def p50_ms(values: list[float]) -> float:
    return statistics.median(values) * 1000


def p95_ms(values: list[float]) -> float:
    values_sorted = sorted(values)
    if not values_sorted:
        return 0.0
    idx = int(round(0.95 * (len(values_sorted) - 1)))
    return values_sorted[idx] * 1000


def measure(client: httpx.Client, method: str, url: str, headers: dict[str, str], json: dict | None = None, runs: int = 30) -> list[float]:
    timings: list[float] = []
    for _ in range(runs):
        start = time.perf_counter()
        resp = client.request(method, url, headers=headers, json=json)
        elapsed = time.perf_counter() - start
        if resp.status_code >= 400:
            raise RuntimeError(f"{method} {url} failed: {resp.status_code} {resp.text}")
        timings.append(elapsed)
    return timings


def main() -> None:
    with httpx.Client(timeout=10) as client:
        # Register unique user
        ts = int(time.time())
        login = f"bench_{ts}@example.com"
        password = "qwerty"

        reg = client.post(
            f"{BASE_URL}/api/v1/auth/register",
            json={"login": login, "password": password, "first_name": "Bench", "last_name": "User"},
        )
        if reg.status_code >= 400:
            raise RuntimeError(f"register failed: {reg.status_code} {reg.text}")

        token_resp = client.post(f"{BASE_URL}/api/v1/auth/login", json={"login": login, "password": password})
        if token_resp.status_code >= 400:
            raise RuntimeError(f"login failed: {token_resp.status_code} {token_resp.text}")
        access = token_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {access}"}

        # Create goal
        goal_resp = client.post(f"{BASE_URL}/api/v1/goals", headers=headers, json={"title": "Bench goal"})
        goal_id = goal_resp.json()["id"]

        # Create tasks
        for i in range(10):
            t = client.post(
                f"{BASE_URL}/api/v1/tasks",
                headers=headers,
                json={"goal_id": goal_id, "title": f"Task {i}", "status": "new"},
            )
            if t.status_code >= 400:
                raise RuntimeError(f"create task failed: {t.status_code} {t.text}")

        # Warm-up once (fill caches)
        client.get(f"{BASE_URL}/api/v1/goals", headers=headers)
        client.get(f"{BASE_URL}/api/v1/tasks/by-goal/{goal_id}", headers=headers)

        # Measure cached reads
        goals_timings = measure(client, "GET", f"{BASE_URL}/api/v1/goals", headers=headers, runs=40)
        tasks_timings = measure(client, "GET", f"{BASE_URL}/api/v1/tasks/by-goal/{goal_id}", headers=headers, runs=40)

        print("BENCH RESULTS (cached reads)")
        print(f"GET /goals: p50={p50_ms(goals_timings):.1f}ms p95={p95_ms(goals_timings):.1f}ms (n={len(goals_timings)})")
        print(
            f"GET /tasks/by-goal/{{id}}: p50={p50_ms(tasks_timings):.1f}ms p95={p95_ms(tasks_timings):.1f}ms (n={len(tasks_timings)})"
        )


if __name__ == "__main__":
    main()

