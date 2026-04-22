"""MongoDB-backed goal repository."""

from __future__ import annotations

from model.goal import Goal


class MongoGoalRepository:
    """Goals stored in MongoDB goals collection."""

    def __init__(self, db_getter: object) -> None:
        self._get_db = db_getter

    def create(self, title: str, owner_id: int) -> Goal:
        db = self._get_db()
        from mongo_ids import next_int_id  # pylint: disable=import-outside-toplevel

        goal_id = next_int_id(db, "goals")
        doc = {"id": goal_id, "title": title, "owner_id": int(owner_id)}
        db["goals"].insert_one(doc)
        return Goal(id=goal_id, title=title, owner_id=int(owner_id))

    def list_all(self, owner_id: int) -> list[Goal]:
        db = self._get_db()
        cursor = db["goals"].find({"owner_id": int(owner_id)}, projection={"_id": 0}).sort("id", 1)
        return [Goal(id=int(d["id"]), title=str(d["title"]), owner_id=int(d["owner_id"])) for d in cursor]

