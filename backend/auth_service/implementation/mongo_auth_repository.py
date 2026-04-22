"""MongoDB-backed auth repository."""

from __future__ import annotations

import bcrypt
from pymongo.errors import DuplicateKeyError

from model.user import AuthUser


class MongoAuthRepository:
    """Persists auth users in MongoDB (collection users)."""

    def __init__(self, db_getter: object) -> None:
        self._get_db = db_getter

    def create_user(self, login: str, password: str, first_name: str, last_name: str) -> AuthUser:
        db = self._get_db()
        password_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

        # Generate integer id in a single DB transaction-like atomic op.
        from mongo_ids import next_int_id  # pylint: disable=import-outside-toplevel

        user_id = next_int_id(db, "users")
        doc = {
            "id": user_id,
            "login": login,
            "password_hash": password_hash,
            "first_name": first_name,
            "last_name": last_name,
        }
        try:
            db["users"].insert_one(doc)
        except DuplicateKeyError as exc:
            # Map expected conflict into the same domain error as Postgres repo.
            # This keeps API behavior stable for tests.
            raise ValueError("login already exists") from exc
        return AuthUser(
            id=user_id,
            login=login,
            password_hash=password_hash,
            first_name=first_name,
            last_name=last_name,
        )

    def get_user(self, login: str) -> AuthUser | None:
        db = self._get_db()
        doc = db["users"].find_one({"login": login}, projection={"_id": 0})
        if not doc:
            return None
        return AuthUser(
            id=int(doc["id"]),
            login=str(doc["login"]),
            password_hash=str(doc["password_hash"]),
            first_name=str(doc["first_name"]),
            last_name=str(doc["last_name"]),
        )

