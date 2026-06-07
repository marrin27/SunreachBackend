"""Persistence operations for feed comments."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from bson import ObjectId


COMMENT_SORT = [
    ("createdAt", -1),
    ("_id", -1),
]


class FeedCommentsRepository:
    """Read comment trees without exposing MongoDB details to services."""

    def __init__(self, feed_comments_collection: Any) -> None:
        self.feed_comments_collection = feed_comments_collection

    async def find_parent_comments(
        self,
        *,
        feed_id: str,
        limit: int,
        cursor_payload: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Return the first parent comments for a feed ordered by creation time."""
        return await self.find_comments(
            feed_id=feed_id,
            parent_comment=None,
            limit=limit,
            cursor_payload=cursor_payload,
        )

    async def find_replies(
        self,
        *,
        feed_id: str,
        parent_comment: str,
        limit: int,
        cursor_payload: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Return replies for a parent comment ordered by creation time."""
        return await self.find_comments(
            feed_id=feed_id,
            parent_comment=parent_comment,
            limit=limit,
            cursor_payload=cursor_payload,
        )

    async def find_comments(
        self,
        *,
        feed_id: str,
        parent_comment: str | None,
        limit: int,
        cursor_payload: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Return one comment page for a feed and parent-comment scope."""
        query: dict[str, Any] = {
            "feedId": feed_id,
            "parentComment": (
                None
                if parent_comment is None
                else {"$in": self._id_variants(parent_comment)}
            ),
        }
        self._apply_cursor_filter(query=query, cursor_payload=cursor_payload)

        cursor = self.feed_comments_collection.find(query).sort(COMMENT_SORT).limit(limit)

        return [document async for document in cursor]

    async def find_comment_by_id(
        self,
        *,
        feed_id: str,
        comment_id: str,
    ) -> dict[str, Any] | None:
        """Find one comment by id within a feed."""
        return await self.feed_comments_collection.find_one(
            {
                "feedId": feed_id,
                "_id": {"$in": self._id_variants(comment_id)},
            }
        )

    @classmethod
    def _apply_cursor_filter(
        cls,
        *,
        query: dict[str, Any],
        cursor_payload: dict[str, Any] | None,
    ) -> None:
        if cursor_payload is None:
            return

        created_at = cls._parse_cursor_datetime(cursor_payload["createdAt"])
        comment_id = cursor_payload["_id"]

        if created_at is None:
            return

        query["$and"] = [
            *query.get("$and", []),
            {
                "$or": [
                    {"createdAt": {"$lt": created_at}},
                    {
                        "createdAt": created_at,
                        "_id": {"$lt": cls._id_for_sort_comparison(comment_id)},
                    },
                ]
            },
        ]

    @staticmethod
    def _parse_cursor_datetime(value: str) -> datetime | None:
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None

    @classmethod
    def _id_variants(cls, value: str) -> list[Any]:
        variants: list[Any] = [value]

        if ObjectId.is_valid(value):
            variants.append(ObjectId(value))

        return variants

    @staticmethod
    def _id_for_sort_comparison(value: str) -> Any:
        if ObjectId.is_valid(value):
            return ObjectId(value)

        return value
