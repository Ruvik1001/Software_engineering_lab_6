"""MongoDB-backed user profile repository."""

from __future__ import annotations

import secrets

import bcrypt
from pymongo.errors import DuplicateKeyError

from model.user import User


class MongoUserRepository:
    """User profiles stored in MongoDB users collection."""

    def __init__(self, db_getter: object) -> None:
        self._get_db = db_getter

    def create(self, login: str, first_name: str, last_name: str) -> User:
        db = self._get_db()
        # Keep semantic parity with LAB_3: profile-only create writes unusable password hash.
        rnd = secrets.token_bytes(32)
        password_hash = bcrypt.hashpw(rnd, bcrypt.gensalt()).decode("utf-8")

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
            raise ValueError("login already exists") from exc
        return User(id=user_id, login=login, first_name=first_name, last_name=last_name)

    def by_login(self, login: str) -> User | None:
        db = self._get_db()
        doc = db["users"].find_one({"login": login}, projection={"_id": 0, "password_hash": 0})
        if not doc:
            return None
        return User(
            id=int(doc["id"]),
            login=str(doc["login"]),
            first_name=str(doc["first_name"]),
            last_name=str(doc["last_name"]),
        )

    def by_mask(self, mask: str) -> list[User]:
        db = self._get_db()
        # Equivalent to SQL lower(first_name || ' ' || last_name) LIKE %needle%
        needle = mask.lower()
        regex = {"$regex": needle, "$options": "i"}
        cursor = db["users"].find(
            {"$or": [{"first_name": regex}, {"last_name": regex}]},
            projection={"_id": 0, "password_hash": 0},
        ).sort("id", 1)
        return [
            User(
                id=int(d["id"]),
                login=str(d["login"]),
                first_name=str(d["first_name"]),
                last_name=str(d["last_name"]),
            )
            for d in cursor
        ]

