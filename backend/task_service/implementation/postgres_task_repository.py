"""PostgreSQL-backed task repository."""

from model.task import Task

ALLOWED_STATUSES = {"new", "in_progress", "done"}


class PostgresTaskRepository:
    """Tasks stored in app.tasks."""

    def __init__(self, pool_getter: object) -> None:
        """Create repository using pool from ``get_pool`` callable."""
        self._get_pool = pool_getter

    def create(self, goal_id: int, title: str, owner_id: int, status: str = "new") -> Task:
        """Insert task after validating goal ownership."""
        if status not in ALLOWED_STATUSES:
            raise ValueError("invalid status")
        pool = self._get_pool()
        conn = pool.getconn()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT owner_id FROM app.goals WHERE id = %s
                    """,
                    (goal_id,),
                )
                goal_row = cur.fetchone()
                if not goal_row or goal_row[0] != owner_id:
                    raise ValueError("goal not found")
                cur.execute(
                    """
                    INSERT INTO app.tasks (goal_id, owner_id, title, status)
                    VALUES (%s, %s, %s, %s)
                    RETURNING id, goal_id, title, owner_id, status
                    """,
                    (goal_id, owner_id, title, status),
                )
                row = cur.fetchone()
            conn.commit()
        finally:
            pool.putconn(conn)
        assert row
        return Task(id=row[0], goal_id=row[1], title=row[2], owner_id=row[3], status=row[4])

    def by_goal(self, goal_id: int, owner_id: int) -> list[Task]:
        """List tasks for goal and owner."""
        pool = self._get_pool()
        conn = pool.getconn()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, goal_id, title, owner_id, status
                    FROM app.tasks
                    WHERE goal_id = %s AND owner_id = %s
                    ORDER BY id
                    """,
                    (goal_id, owner_id),
                )
                rows = cur.fetchall()
        finally:
            pool.putconn(conn)
        return [Task(id=r[0], goal_id=r[1], title=r[2], owner_id=r[3], status=r[4]) for r in rows]

    def set_status(self, task_id: int, owner_id: int, status: str) -> Task | None:
        """Update status for owned task."""
        if status not in ALLOWED_STATUSES:
            raise ValueError("invalid status")
        pool = self._get_pool()
        conn = pool.getconn()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE app.tasks
                    SET status = %s
                    WHERE id = %s AND owner_id = %s
                    RETURNING id, goal_id, title, owner_id, status
                    """,
                    (status, task_id, owner_id),
                )
                row = cur.fetchone()
            conn.commit()
        finally:
            pool.putconn(conn)
        if not row:
            return None
        return Task(id=row[0], goal_id=row[1], title=row[2], owner_id=row[3], status=row[4])
