"""MongoDB-backed task repository."""

from __future__ import annotations

from datetime import UTC, datetime

from pymongo import ReturnDocument

from model.task import Task

ALLOWED_STATUSES = {"new", "in_progress", "done"}


class MongoTaskRepository:
    """Tasks stored in MongoDB tasks collection."""

    def __init__(self, db_getter: object) -> None:
        self._get_db = db_getter

    def create(self, goal_id: int, title: str, owner_id: int, status: str = "new") -> Task:
        if status not in ALLOWED_STATUSES:
            raise ValueError("invalid status")
        db = self._get_db()
        goal_doc = db["goals"].find_one({"id": int(goal_id), "owner_id": int(owner_id)}, projection={"_id": 0})
        if not goal_doc:
            raise ValueError("goal not found")

        from mongo_ids import next_int_id  # pylint: disable=import-outside-toplevel

        task_id = next_int_id(db, "tasks")
        doc = {
            "id": task_id,
            "goal_id": int(goal_id),
            "title": title,
            "owner_id": int(owner_id),
            "status": status,
            "created_at": datetime.now(tz=UTC),
        }
        db["tasks"].insert_one(doc)
        return Task(
            id=task_id,
            goal_id=int(goal_id),
            title=title,
            owner_id=int(owner_id),
            status=status,
        )

    def by_goal(self, goal_id: int, owner_id: int) -> list[Task]:
        db = self._get_db()
        cursor = (
            db["tasks"]
            .find({"goal_id": int(goal_id), "owner_id": int(owner_id)}, projection={"_id": 0})
            .sort("id", 1)
        )
        return [
            Task(
                id=int(d["id"]),
                goal_id=int(d["goal_id"]),
                title=str(d["title"]),
                owner_id=int(d["owner_id"]),
                status=str(d["status"]),
            )
            for d in cursor
        ]

    def set_status(self, task_id: int, owner_id: int, status: str) -> Task | None:
        if status not in ALLOWED_STATUSES:
            raise ValueError("invalid status")
        db = self._get_db()
        updated = db["tasks"].find_one_and_update(
            {"id": int(task_id), "owner_id": int(owner_id)},
            {"$set": {"status": status}},
            projection={"_id": 0},
            return_document=ReturnDocument.AFTER,
        )
        if not updated:
            return None
        return Task(
            id=int(updated["id"]),
            goal_id=int(updated["goal_id"]),
            title=str(updated["title"]),
            owner_id=int(updated["owner_id"]),
            status=str(updated["status"]),
        )

