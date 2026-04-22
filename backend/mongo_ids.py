"""Helpers for generating sequential integer ids in MongoDB.

We keep public ids as integers to preserve the existing REST contract and tests
from LAB_2/3. Internally MongoDB still has its own ObjectId ``_id``.
"""

from __future__ import annotations

from pymongo import ReturnDocument
from pymongo.database import Database


def next_int_id(db: Database, sequence_name: str) -> int:
    """Atomically increment and return next integer id for sequence_name."""
    doc = db["counters"].find_one_and_update(
        {"_id": sequence_name},
        {"$inc": {"seq": 1}},
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )
    assert doc and isinstance(doc.get("seq"), int)
    return int(doc["seq"])
