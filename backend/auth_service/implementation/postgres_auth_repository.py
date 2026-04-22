"""PostgreSQL-backed auth repository."""

import bcrypt
import psycopg2

from model.user import AuthUser


class PostgresAuthRepository:
    """Persists auth users in PostgreSQL (schema app.users)."""

    def __init__(self, pool_getter: object) -> None:
        """Create repository using pool from ``get_pool`` callable."""
        self._get_pool = pool_getter

    def create_user(self, login: str, password: str, first_name: str, last_name: str) -> AuthUser:
        """Insert user with bcrypt password hash."""
        password_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
        pool = self._get_pool()
        conn = pool.getconn()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO app.users (login, password_hash, first_name, last_name)
                    VALUES (%s, %s, %s, %s)
                    RETURNING id, login, password_hash, first_name, last_name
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
        return AuthUser(
            id=row[0],
            login=row[1],
            password_hash=row[2],
            first_name=row[3],
            last_name=row[4],
        )

    def get_user(self, login: str) -> AuthUser | None:
        """Return user by login including password hash."""
        pool = self._get_pool()
        conn = pool.getconn()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, login, password_hash, first_name, last_name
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
        return AuthUser(
            id=row[0],
            login=row[1],
            password_hash=row[2],
            first_name=row[3],
            last_name=row[4],
        )
