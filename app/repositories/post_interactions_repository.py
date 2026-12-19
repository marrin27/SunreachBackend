"""Persistence operations for post votes and reposts."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Literal

from bson import ObjectId

InteractionKind = Literal["vote", "repost"]


class PostInteractionsRepository:
    """Store one vote and one repost per user/post pair in post_interactions."""

    def __init__(self, post_interactions_collection: Any) -> None:
        self.post_interactions_collection = post_interactions_collection

    async def upsert_vote(
        self,
        *,
        post_id: str,
        user_id: str,
        value: int,
    ) -> tuple[dict[str, Any], int | None]:
        """Create or replace a user's vote and return the previous value."""
        existing = await self.find_interaction(
            post_id=post_id,
            user_id=user_id,
            kind="vote",
        )
        now = datetime.now(UTC)

        if existing is None:
            document = {
                "postId": post_id,
                "userId": user_id,
                "kind": "vote",
                "value": value,
                "createdAt": now,
                "updatedAt": now,
            }

            await self.post_interactions_collection.insert_one(document)

            return document, None

        previous_value = existing.get("value")

        await self.post_interactions_collection.update_one(
            {
                "postId": post_id,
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
        post_id: str,
        user_id: str,
    ) -> int | None:
        """Delete a user's vote and return the removed value, if any."""
        existing = await self.find_interaction(
            post_id=post_id,
            user_id=user_id,
            kind="vote",
        )

        if existing is None:
            return None

        await self.post_interactions_collection.delete_one(
            {
                "postId": post_id,
                "userId": user_id,
                "kind": "vote",
            }
        )

        value = existing.get("value")

        return value if value in {-1, 1} else None

    async def upsert_repost(
        self,
        *,
        post_id: str,
        user_id: str,
    ) -> tuple[dict[str, Any], bool]:
        """Create or reactivate a repost."""
        existing = await self.find_interaction(
            post_id=post_id,
            user_id=user_id,
            kind="repost",
        )
        now = datetime.now(UTC)

        if existing is None:
            document = {
                "postId": post_id,
                "userId": user_id,
                "kind": "repost",
                "value": 1,
                "createdAt": now,
                "updatedAt": now,
            }

            await self.post_interactions_collection.insert_one(document)

            return document, True

        was_active = existing.get("value") == 1

        await self.post_interactions_collection.update_one(
            {
                "postId": post_id,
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

    async def delete_repost(
        self,
        *,
        post_id: str,
        user_id: str,
    ) -> bool:
        """Delete a user's repost and return whether one existed."""
        existing = await self.find_interaction(
            post_id=post_id,
            user_id=user_id,
            kind="repost",
        )

        if existing is None:
            return False

        await self.post_interactions_collection.delete_one(
            {
                "postId": post_id,
                "userId": user_id,
                "kind": "repost",
            }
        )

        return True

    async def find_interaction(
        self,
        *,
        post_id: str,
        user_id: str,
        kind: InteractionKind,
    ) -> dict[str, Any] | None:
        """Find one interaction for a user/post/kind tuple."""
        return await self.post_interactions_collection.find_one(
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
        """Find active reposts made by users relevant to a post request."""
        if not user_ids:
            return []

        query: dict[str, Any] = {
            "userId": {"$in": list(dict.fromkeys(user_ids))},
            "kind": "repost",
            "value": 1,
        }

        if cursor_payload is not None:
            raw_created_at = cursor_payload["publishedAt"]
            created_at = self._parse_cursor_datetime(raw_created_at)
            post_id = cursor_payload["_id"]

            if created_at is not None:
                # Match the cursor as a date and as the stored string: MongoDB
                # does not compare values of different BSON types, so documents
                # imported from JSON would otherwise return an empty next page.
                post_id_variants: list[Any] = [post_id]
                if ObjectId.is_valid(post_id):
                    post_id_variants.append(ObjectId(post_id))

                alternatives: list[dict[str, Any]] = []
                for created_at_value in (created_at, raw_created_at):
                    alternatives.append({"createdAt": {"$lt": created_at_value}})
                    alternatives.extend(
                        {"createdAt": created_at_value, "postId": {"$lt": post_id_value}}
                        for post_id_value in post_id_variants
                    )

                query["$or"] = alternatives

        cursor = (
            self.post_interactions_collection.find(query)
            .sort([("createdAt", -1), ("postId", -1)])
            .limit(limit)
        )

        return [document async for document in cursor]

    @staticmethod
    def _parse_cursor_datetime(value: str) -> datetime | None:
        """Parse post cursors that may contain ISO datetimes from reposts."""
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None