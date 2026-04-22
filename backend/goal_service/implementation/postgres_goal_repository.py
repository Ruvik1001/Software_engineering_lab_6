"""PostgreSQL-backed goal repository."""

from model.goal import Goal


class PostgresGoalRepository:
    """Goals stored in app.goals."""

    def __init__(self, pool_getter: object) -> None:
        """Create repository using pool from ``get_pool`` callable."""
        self._get_pool = pool_getter

    def create(self, title: str, owner_id: int) -> Goal:
        """Insert goal for owner."""
        pool = self._get_pool()
        conn = pool.getconn()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO app.goals (owner_id, title)
                    VALUES (%s, %s)
                    RETURNING id, title, owner_id
                    """,
                    (owner_id, title),
                )
                row = cur.fetchone()
            conn.commit()
        finally:
            pool.putconn(conn)
        assert row
        return Goal(id=row[0], title=row[1], owner_id=row[2])

    def list_all(self, owner_id: int) -> list[Goal]:
        """List goals for owner."""
        pool = self._get_pool()
        conn = pool.getconn()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, title, owner_id
                    FROM app.goals
                    WHERE owner_id = %s
                    ORDER BY id
                    """,
                    (owner_id,),
                )
                rows = cur.fetchall()
        finally:
            pool.putconn(conn)
        return [Goal(id=r[0], title=r[1], owner_id=r[2]) for r in rows]
