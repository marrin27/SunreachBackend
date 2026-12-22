"""Repository for the seeded `trends` collection (v0: read-only)."""

from __future__ import annotations

from typing import Any

from bson import ObjectId


class TrendsRepository:
    """Read trending topics."""

    def __init__(self, trends_collection: Any) -> None:
        self.trends_collection = trends_collection

    async def find_trends(
        self,
        *,
        tab_id: str | None,
        limit: int,
    ) -> list[dict[str, Any]]:
        """Return trends ordered by tab and position, optionally for one tab."""
        query: dict[str, Any] = {"tabId": tab_id} if tab_id else {}
        cursor = (
            self.trends_collection.find(query)
            .sort([("tabId", 1), ("order", 1), ("_id", 1)])
            .limit(limit)
        )

        return [document async for document in cursor]

    async def find_top_trends(
        self,
        *,
        tab_id: str,
        limit: int,
    ) -> list[dict[str, Any]]:
        """Return the tab's trends by `mentionsCount` desc (nulls last), then position."""
        pipeline: list[dict[str, Any]] = [
            {"$match": {"tabId": tab_id}},
            {"$addFields": {"mentionsSort": {"$ifNull": ["$mentionsCount", -1]}}},
            {"$sort": {"mentionsSort": -1, "order": 1, "_id": 1}},
            {"$limit": limit},
            {"$project": {"mentionsSort": 0}},
        ]
        cursor = await self.trends_collection.aggregate(pipeline)

        return [document async for document in cursor]

    async def find_trend_by_id(self, trend_id: str) -> dict[str, Any] | None:
        """Find one trend by id (stored as string or ObjectId)."""
        variants: list[Any] = [trend_id]

        if ObjectId.is_valid(trend_id):
            variants.append(ObjectId(trend_id))

        return await self.trends_collection.find_one({"_id": {"$in": variants}})
