from __future__ import annotations

import statistics
import time

import httpx
from redis import Redis


BASE_URL = "http://127.0.0.1:8000"
REDIS_URL = "redis://127.0.0.1:6379/0"


def p50_ms(values: list[float]) -> float:
    return statistics.median(values) * 1000


def p95_ms(values: list[float]) -> float:
    values_sorted = sorted(values)
    idx = int(round(0.95 * (len(values_sorted) - 1)))
    return values_sorted[idx] * 1000


def measure_get(client: httpx.Client, url: str, headers: dict[str, str], runs: int) -> list[float]:
    timings: list[float] = []
    for _ in range(runs):
        start = time.perf_counter()
        resp = client.get(url, headers=headers)
        elapsed = time.perf_counter() - start
        if resp.status_code >= 400:
            raise RuntimeError(f"GET {url} failed: {resp.status_code} {resp.text}")
        timings.append(elapsed)
    return timings


def main() -> None:
    r = Redis.from_url(REDIS_URL, decode_responses=True)

    with httpx.Client(timeout=10) as client:
        ts = int(time.time())
        login = f"bench_hitmiss_{ts}@example.com"
        password = "qwerty"

        reg = client.post(
            f"{BASE_URL}/api/v1/auth/register",
            json={"login": login, "password": password, "first_name": "Bench", "last_name": "HitMiss"},
        )
        if reg.status_code >= 400:
            raise RuntimeError(f"register failed: {reg.status_code} {reg.text}")

        token_resp = client.post(f"{BASE_URL}/api/v1/auth/login", json={"login": login, "password": password})
        if token_resp.status_code >= 400:
            raise RuntimeError(f"login failed: {token_resp.status_code} {token_resp.text}")
        access = token_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {access}"}

        # Create goal + tasks
        goal_resp = client.post(f"{BASE_URL}/api/v1/goals", headers=headers, json={"title": "Bench goal hit/miss"})
        goal = goal_resp.json()
        goal_id = int(goal["id"])
        user_id = int(goal["owner_id"])

        for i in range(10):
            t = client.post(
                f"{BASE_URL}/api/v1/tasks",
                headers=headers,
                json={"goal_id": goal_id, "title": f"Task {i}", "status": "new"},
            )
            if t.status_code >= 400:
                raise RuntimeError(f"create task failed: {t.status_code} {t.text}")

        goals_key = f"goals:user:{user_id}"
        tasks_key = f"tasks:user:{user_id}:goal:{goal_id}"

        # MISS measurements: delete key before each call
        goals_miss: list[float] = []
        tasks_miss: list[float] = []
        for _ in range(25):
            r.delete(goals_key)
            goals_miss.extend(measure_get(client, f"{BASE_URL}/api/v1/goals", headers, runs=1))
        for _ in range(25):
            r.delete(tasks_key)
            tasks_miss.extend(measure_get(client, f"{BASE_URL}/api/v1/tasks/by-goal/{goal_id}", headers, runs=1))

        # HIT measurements: warm once, then measure
        client.get(f"{BASE_URL}/api/v1/goals", headers=headers)
        client.get(f"{BASE_URL}/api/v1/tasks/by-goal/{goal_id}", headers=headers)
        goals_hit = measure_get(client, f"{BASE_URL}/api/v1/goals", headers, runs=40)
        tasks_hit = measure_get(client, f"{BASE_URL}/api/v1/tasks/by-goal/{goal_id}", headers, runs=40)

        def improvement(miss: list[float], hit: list[float]) -> tuple[float, float]:
            miss_p50 = p50_ms(miss)
            hit_p50 = p50_ms(hit)
            abs_ms = miss_p50 - hit_p50
            pct = (abs_ms / miss_p50 * 100.0) if miss_p50 else 0.0
            return abs_ms, pct

        goals_abs, goals_pct = improvement(goals_miss, goals_hit)
        tasks_abs, tasks_pct = improvement(tasks_miss, tasks_hit)

        print("BENCH RESULTS (hit vs miss)")
        print(
            f"GET /goals: MISS p50={p50_ms(goals_miss):.1f}ms p95={p95_ms(goals_miss):.1f}ms (n={len(goals_miss)})"
        )
        print(
            f"           HIT  p50={p50_ms(goals_hit):.1f}ms p95={p95_ms(goals_hit):.1f}ms (n={len(goals_hit)})"
        )
        print(f"           improvement p50: {goals_abs:.1f}ms ({goals_pct:.1f}%)")
        print(
            f"GET /tasks/by-goal/{{id}}: MISS p50={p50_ms(tasks_miss):.1f}ms p95={p95_ms(tasks_miss):.1f}ms (n={len(tasks_miss)})"
        )
        print(
            f"                      HIT  p50={p50_ms(tasks_hit):.1f}ms p95={p95_ms(tasks_hit):.1f}ms (n={len(tasks_hit)})"
        )
        print(f"                      improvement p50: {tasks_abs:.1f}ms ({tasks_pct:.1f}%)")


if __name__ == "__main__":
    main()

