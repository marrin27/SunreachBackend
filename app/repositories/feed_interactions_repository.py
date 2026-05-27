"""Persistence operations for feed votes and reposts."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal


InteractionKind = Literal["vote", "repost"]


class FeedInteractionsRepository:
    """Store one vote and one repost per user/feed pair in feed_interactions."""

    def __init__(self, feed_interactions_collection: Any) -> None:
        self.feed_interactions_collection = feed_interactions_collection

    async def upsert_vote(
        self,
        *,
        feed_id: str,
        user_id: str,
        value: int,
    ) -> tuple[dict[str, Any], int | None]:
        """Create or replace a user's vote and return the previous value."""
        existing = await self.find_interaction(
            feed_id=feed_id,
            user_id=user_id,
            kind="vote",
        )
        now = datetime.now(timezone.utc)

        if existing is None:
            document = {
                "feedId": feed_id,
                "userId": user_id,
                "kind": "vote",
                "value": value,
                "createdAt": now,
                "updatedAt": now,
            }

            await self.feed_interactions_collection.insert_one(document)

            return document, None

        previous_value = existing.get("value")

        await self.feed_interactions_collection.update_one(
            {
                "feedId": feed_id,
                "userId": user_id,
                "kind": "vote",
            },
            {
                "$set": {
                    "value": value,
                    "updatedAt": now,
                }
            },
        )

        existing["value"] = value
        existing["updatedAt"] = now

        return existing, previous_value if previous_value in {-1, 1} else None

    async def delete_vote(
        self,
        *,
        feed_id: str,
        user_id: str,
    ) -> int | None:
        """Delete a user's vote and return the removed value, if any."""
        existing = await self.find_interaction(
            feed_id=feed_id,
            user_id=user_id,
            kind="vote",
        )

        if existing is None:
            return None

        await self.feed_interactions_collection.delete_one(
            {
                "feedId": feed_id,
                "userId": user_id,
                "kind": "vote",
            }
        )

        value = existing.get("value")

        return value if value in {-1, 1} else None

    async def upsert_repost(
        self,
        *,
        feed_id: str,
        user_id: str,
    ) -> tuple[dict[str, Any], bool]:
        """Create or reactivate a repost."""
        existing = await self.find_interaction(
            feed_id=feed_id,
            user_id=user_id,
            kind="repost",
        )
        now = datetime.now(timezone.utc)

        if existing is None:
            document = {
                "feedId": feed_id,
                "userId": user_id,
                "kind": "repost",
                "value": 1,
                "createdAt": now,
                "updatedAt": now,
            }

            await self.feed_interactions_collection.insert_one(document)

            return document, True

        was_active = existing.get("value") == 1

        await self.feed_interactions_collection.update_one(
            {
                "feedId": feed_id,
                "userId": user_id,
                "kind": "repost",
            },
            {
                "$set": {
                    "value": 1,
                    "updatedAt": now,
                }
            },
        )

        existing["value"] = 1
        existing["updatedAt"] = now

        return existing, not was_active

    async def find_interaction(
        self,
        *,
        feed_id: str,
        user_id: str,
        kind: InteractionKind,
    ) -> dict[str, Any] | None:
        """Find one interaction for a user/feed/kind tuple."""
        return await self.feed_interactions_collection.find_one(
            {
                "feedId": feed_id,
                "userId": user_id,
                "kind": kind,
            }
        )

    async def find_active_reposts_by_user_ids(
        self,
        user_ids: list[str],
        *,
        limit: int,
        cursor_payload: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Find active reposts made by users relevant to a feed request."""
        if not user_ids:
            return []

        query: dict[str, Any] = {
            "userId": {"$in": list(dict.fromkeys(user_ids))},
            "kind": "repost",
            "value": 1,
        }

        if cursor_payload is not None:
            created_at = self._parse_cursor_datetime(cursor_payload["publishedAt"])
            feed_id = cursor_payload["_id"]

            if created_at is not None:
                query["$or"] = [
                    {
                        "createdAt": {"$lt": created_at},
                    },
                    {
                        "createdAt": created_at,
                        "feedId": {"$lt": feed_id},
                    },
                ]

        cursor = (
            self.feed_interactions_collection.find(query)
            .sort([("createdAt", -1), ("feedId", -1)])
            .limit(limit)
        )

        return [document async for document in cursor]

    @staticmethod
    def _parse_cursor_datetime(value: str) -> datetime | None:
        """Parse feed cursors that may contain ISO datetimes from reposts."""
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
