"""Persistence operations for feed comments."""

from __future__ import annotations

from typing import Any


class FeedCommentsRepository:
    """Read comment trees without exposing MongoDB details to services."""

    def __init__(self, feed_comments_collection: Any) -> None:
        self.feed_comments_collection = feed_comments_collection

    async def find_parent_comments(
        self,
        *,
        feed_id: str,
        limit: int,
    ) -> list[dict[str, Any]]:
        """Return the first parent comments for a feed ordered by creation time."""
        cursor = (
            self.feed_comments_collection.find(
                {
                    "feedId": feed_id,
                    "parentComment": None,
                }
            )
            .sort([("createdAt", -1), ("_id", -1)])
            .limit(limit)
        )

        return [document async for document in cursor]
