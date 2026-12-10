"""Persistence operations for post comments."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from bson import ObjectId

from app.core.tuning import MAX_THREAD_BRANCHES

COMMENT_SORT = [
    ("createdAt", -1),
    ("_id", -1),
]


class PostCommentsRepository:
    """Read comment trees without exposing MongoDB details to services."""

    def __init__(self, post_comments_collection: Any) -> None:
        self.post_comments_collection = post_comments_collection

    async def find_parent_comments(
        self,
        *,
        post_id: str,
        limit: int,
        cursor_payload: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Return the first parent comments for a post ordered by creation time."""
        return await self.find_comments(
            post_id=post_id,
            parent_comment=None,
            limit=limit,
            cursor_payload=cursor_payload,
        )

    async def find_replies(
        self,
        *,
        post_id: str,
        parent_comment: str,
        limit: int,
        cursor_payload: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Return every reply of a thread, newest first.

        Comments can be nested one level deeper than the thread root (a reply
        to a reply). The API models a thread as the root comment plus a flat
        list of replies, so replies to replies are returned here too, each
        keeping its direct `parentComment`.
        """
        direct = await self.find_comments(
            post_id=post_id,
            parent_comment=parent_comment,
            limit=MAX_THREAD_BRANCHES,
        )
        parents = [parent_comment, *(str(item["_id"]) for item in direct)]
        variants: list[Any] = []
        for parent_id in parents:
            variants.extend(self._id_variants(parent_id))

        query: dict[str, Any] = {
            "postId": post_id,
            "parentComment": {"$in": variants},
        }
        self._apply_cursor_filter(query=query, cursor_payload=cursor_payload)

        cursor = self.post_comments_collection.find(query).sort(COMMENT_SORT).limit(limit)

        return [document async for document in cursor]

    async def find_comments(
        self,
        *,
        post_id: str,
        parent_comment: str | None,
        limit: int,
        cursor_payload: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Return one comment page for a post and parent-comment scope."""
        query: dict[str, Any] = {
            "postId": post_id,
            "parentComment": (
                None
                if parent_comment is None
                else {"$in": self._id_variants(parent_comment)}
            ),
        }
        self._apply_cursor_filter(query=query, cursor_payload=cursor_payload)

        cursor = self.post_comments_collection.find(query).sort(COMMENT_SORT).limit(limit)

        return [document async for document in cursor]

    async def find_comments_by_ids(
        self,
        comment_ids: list[str],
    ) -> dict[str, dict[str, Any]]:
        """Return comments keyed by their string id."""
        if not comment_ids:
            return {}

        filters: list[Any] = []

        for comment_id in comment_ids:
            filters.extend(self._id_variants(comment_id))

        cursor = self.post_comments_collection.find({"_id": {"$in": filters}})

        return {str(document["_id"]): document async for document in cursor}

    async def find_comment_by_id(
        self,
        *,
        post_id: str,
        comment_id: str,
    ) -> dict[str, Any] | None:
        """Find one comment by id within a post."""
        return await self.post_comments_collection.find_one(
            {
                "postId": post_id,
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

        # Keep the cursor alternatives conjunctive with the post and parent scope.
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