from __future__ import annotations

from typing import Any


FEED_SORT = [
    ("newsedAt", -1),
    ("_id", -1),
]


class FeedRepository:
    def __init__(
        self,
        *,
        news_collection: Any,
        opinions_collection: Any,
        users_collection: Any,
        forums_collection: Any,
    ) -> None:
        self.news_collection = news_collection
        self.opinions_collection = opinions_collection
        self.users_collection = users_collection
        self.forums_collection = forums_collection

    async def find_news(
        self,
        *,
        query: dict[str, Any],
        limit: int,
    ) -> list[dict[str, Any]]:
        cursor = (
            self.news_collection
            .find(query)
            .sort(FEED_SORT)
            .limit(limit)
        )

        return [document async for document in cursor]

    async def find_opinions(
        self,
        *,
        query: dict[str, Any],
        limit: int,
    ) -> list[dict[str, Any]]:
        cursor = (
            self.opinions_collection
            .find(query)
            .sort(FEED_SORT)
            .limit(limit)
        )

        return [document async for document in cursor]

    async def find_users_by_ids(
        self,
        user_ids: set[str],
    ) -> dict[str, dict[str, Any]]:
        if not user_ids:
            return {}

        cursor = self.users_collection.find(
            {
                "_id": {"$in": list(user_ids)},
            },
            {
                "passwordHash": 0,
                "email": 0,
                "emailNormalized": 0,
                "handleNormalized": 0,
                "isActive": 0,
            },
        )

        users_by_id: dict[str, dict[str, Any]] = {}

        async for document in cursor:
            users_by_id[str(document["_id"])] = document

        return users_by_id

    async def find_forums_by_ids(
        self,
        forum_ids: set[str],
    ) -> dict[str, dict[str, Any]]:
        if not forum_ids:
            return {}

        cursor = self.forums_collection.find(
            {
                "_id": {"$in": list(forum_ids)},
            }
        )

        forums_by_id: dict[str, dict[str, Any]] = {}

        async for document in cursor:
            forums_by_id[str(document["_id"])] = document

        return forums_by_id