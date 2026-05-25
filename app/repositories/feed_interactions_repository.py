from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal

from app.models.feed import FeedEntityType


InteractionKind = Literal["vote", "repost"]


class FeedInteractionsRepository:
    def __init__(self, feed_interactions_collection: Any) -> None:
        self.feed_interactions_collection = feed_interactions_collection

    async def upsert_vote(
        self,
        *,
        post_id: str,
        user_id: str,
        entity_type: FeedEntityType,
        value: int,
    ) -> tuple[dict[str, Any], int | None]:
        existing = await self.find_interaction(
            post_id=post_id,
            user_id=user_id,
            kind="vote",
        )
        now = datetime.now(timezone.utc)

        if existing is None:
            document = {
                "postId": post_id,
                "userId": user_id,
                "entityType": entity_type,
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
                "postId": post_id,
                "userId": user_id,
                "kind": "vote",
            },
            {
                "$set": {
                    "entityType": entity_type,
                    "value": value,
                    "updatedAt": now,
                }
            },
        )

        existing["entityType"] = entity_type
        existing["value"] = value
        existing["updatedAt"] = now

        return existing, previous_value if previous_value in {-1, 1} else None

    async def upsert_repost(
        self,
        *,
        post_id: str,
        user_id: str,
        entity_type: FeedEntityType,
    ) -> tuple[dict[str, Any], bool]:
        existing = await self.find_interaction(
            post_id=post_id,
            user_id=user_id,
            kind="repost",
        )
        now = datetime.now(timezone.utc)

        if existing is None:
            document = {
                "postId": post_id,
                "userId": user_id,
                "entityType": entity_type,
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
                "postId": post_id,
                "userId": user_id,
                "kind": "repost",
            },
            {
                "$set": {
                    "entityType": entity_type,
                    "value": 1,
                    "updatedAt": now,
                }
            },
        )

        existing["entityType"] = entity_type
        existing["value"] = 1
        existing["updatedAt"] = now

        return existing, not was_active

    async def find_interaction(
        self,
        *,
        post_id: str,
        user_id: str,
        kind: InteractionKind,
    ) -> dict[str, Any] | None:
        return await self.feed_interactions_collection.find_one(
            {
                "postId": post_id,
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
        if not user_ids:
            return []

        query: dict[str, Any] = {
            "userId": {"$in": list(dict.fromkeys(user_ids))},
            "kind": "repost",
            "value": 1,
        }

        if cursor_payload is not None:
            created_at = self._parse_cursor_datetime(cursor_payload["newsedAt"])
            post_id = cursor_payload["_id"]

            if created_at is not None:
                query["$or"] = [
                    {
                        "createdAt": {"$lt": created_at},
                    },
                    {
                        "createdAt": created_at,
                        "postId": {"$lt": post_id},
                    },
                ]

        cursor = (
            self.feed_interactions_collection.find(query)
            .sort([("createdAt", -1), ("postId", -1)])
            .limit(limit)
        )

        return [document async for document in cursor]

    @staticmethod
    def _parse_cursor_datetime(value: str) -> datetime | None:
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
