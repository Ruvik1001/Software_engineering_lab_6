"""PostgreSQL-backed user profile repository."""

import secrets

import bcrypt
import psycopg2

from model.user import User


class PostgresUserRepository:
    """User profiles stored in app.users (same table as auth; passwords isolated by GRANT)."""

    def __init__(self, pool_getter: object) -> None:
        """Create repository using pool from ``get_pool`` callable."""
        self._get_pool = pool_getter

    def create(self, login: str, first_name: str, last_name: str) -> User:
        """Create profile row with random unusable password hash (direct POST /users without auth)."""
        rnd = secrets.token_bytes(32)
        password_hash = bcrypt.hashpw(rnd, bcrypt.gensalt()).decode("utf-8")
        pool = self._get_pool()
        conn = pool.getconn()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO app.users (login, password_hash, first_name, last_name)
                    VALUES (%s, %s, %s, %s)
                    RETURNING id, login, first_name, last_name
                    """,
                    (login, password_hash, first_name, last_name),
                )
                row = cur.fetchone()
            conn.commit()
        except psycopg2.IntegrityError as exc:
            conn.rollback()
            raise ValueError("login already exists") from exc
        finally:
            pool.putconn(conn)
        assert row
        return User(id=row[0], login=row[1], first_name=row[2], last_name=row[3])

    def by_login(self, login: str) -> User | None:
        """Return user by login."""
        pool = self._get_pool()
        conn = pool.getconn()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, login, first_name, last_name
                    FROM app.users
                    WHERE login = %s
                    """,
                    (login,),
                )
                row = cur.fetchone()
        finally:
            pool.putconn(conn)
        if not row:
            return None
        return User(id=row[0], login=row[1], first_name=row[2], last_name=row[3])

    def by_mask(self, mask: str) -> list[User]:
        """Search users by substring in first/last name (case-insensitive)."""
        pool = self._get_pool()
        conn = pool.getconn()
        needle = f"%{mask.lower()}%"
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, login, first_name, last_name
                    FROM app.users
                    WHERE lower(first_name || ' ' || last_name) LIKE %s
                    ORDER BY id
                    """,
                    (needle,),
                )
                rows = cur.fetchall()
        finally:
            pool.putconn(conn)
        return [User(id=r[0], login=r[1], first_name=r[2], last_name=r[3]) for r in rows]
