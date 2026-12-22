"""Repository for the seeded `notifications` collection (v0: read-only)."""

from __future__ import annotations

from typing import Any

from bson import ObjectId


class NotificationsRepository:
    """Read the notifications of one recipient."""

    def __init__(self, notifications_collection: Any) -> None:
        self.notifications_collection = notifications_collection

    async def find_for_recipient(
        self,
        *,
        recipient_id: str,
        cursor_after: tuple[str, str] | None,
        limit: int,
    ) -> list[dict[str, Any]]:
        """Return notifications newest first, those without a date last.

        `occurredAt` is stored as an ISO-8601 string, so a missing date sorts
        as the empty string. The cursor is `(sort key, _id)`.
        """
        pipeline: list[dict[str, Any]] = [
            {"$match": {"recipientId": {"$in": self._id_variants(recipient_id)}}},
            {"$addFields": {"occurredSort": {"$ifNull": ["$occurredAt", ""]}}},
        ]

        if cursor_after is not None:
            sort_key, item_id = cursor_after
            pipeline.append(
                {
                    "$match": {
                        "$or": [
                            {"occurredSort": {"$lt": sort_key}},
                            {"occurredSort": sort_key, "_id": {"$lt": item_id}},
                        ]
                    }
                }
            )

        pipeline.extend(
            [
                {"$sort": {"occurredSort": -1, "_id": -1}},
                {"$limit": limit},
            ]
        )
        cursor = await self.notifications_collection.aggregate(pipeline)

        return [document async for document in cursor]

    @staticmethod
    def _id_variants(value: str) -> list[Any]:
        """Return string and ObjectId variants for id lookups."""
        variants: list[Any] = [value]

        if ObjectId.is_valid(value):
            variants.append(ObjectId(value))

        return variants
