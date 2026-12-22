"""Repository for the per-user view history."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from bson import ObjectId
from pymongo.errors import DuplicateKeyError


class HistoryRepository:
    """Store one entry per `(userId, postId)` and read them newest first."""

    def __init__(self, history_collection: Any) -> None:
        self.history_collection = history_collection

    async def upsert_view(
        self,
        *,
        user_id: str,
        post_id: str,
        viewed_at: datetime,
    ) -> None:
        """Create the entry or move its `viewedAt` forward."""
        query = {"userId": user_id, "postId": post_id}
        update = {"$set": {"viewedAt": viewed_at}}

        try:
            await self.history_collection.update_one(query, update, upsert=True)
        except DuplicateKeyError:
            # A concurrent request created the entry first; update it instead.
            await self.history_collection.update_one(query, update)

    async def find_page(
        self,
        *,
        user_id: str,
        cursor_after: tuple[datetime, ObjectId] | None,
        limit: int,
    ) -> list[dict[str, Any]]:
        """Return entries ordered by `viewedAt` desc, then `_id` desc."""
        query: dict[str, Any] = {"userId": user_id}

        if cursor_after is not None:
            viewed_at, entry_id = cursor_after
            query["$or"] = [
                {"viewedAt": {"$lt": viewed_at}},
                {"viewedAt": viewed_at, "_id": {"$lt": entry_id}},
            ]

        cursor = (
            self.history_collection.find(query)
            .sort([("viewedAt", -1), ("_id", -1)])
            .limit(limit)
        )

        return [document async for document in cursor]

    async def delete_entry(self, *, user_id: str, post_id: str) -> None:
        """Delete one entry; deleting a missing entry is not an error."""
        await self.history_collection.delete_one({"userId": user_id, "postId": post_id})

    async def delete_all(self, *, user_id: str) -> None:
        """Delete every entry of the user."""
        await self.history_collection.delete_many({"userId": user_id})
