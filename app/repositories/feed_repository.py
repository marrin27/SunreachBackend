from __future__ import annotations

from typing import Any

from bson import ObjectId

from app.models.feed import FeedEntityType


FEED_SORT = [
    ("newsedAt", -1),
    ("_id", -1),
]


class FeedRepository:
    """Data access for feed entities and their public presentation lookups."""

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

    async def find_entity_by_id(
        self,
        *,
        entity_type: FeedEntityType,
        post_id: str,
    ) -> dict[str, Any] | None:
        """Find a news or opinion document by its public id."""
        collection = self._get_entity_collection(entity_type)

        return await collection.find_one({"$or": self._build_id_filters(post_id)})

    async def find_news_by_ids(
        self,
        post_ids: list[str],
    ) -> dict[str, dict[str, Any]]:
        return await self._find_entities_by_ids(
            collection=self.news_collection,
            post_ids=post_ids,
        )

    async def find_opinions_by_ids(
        self,
        post_ids: list[str],
    ) -> dict[str, dict[str, Any]]:
        return await self._find_entities_by_ids(
            collection=self.opinions_collection,
            post_ids=post_ids,
        )

    async def apply_vote_delta(
        self,
        *,
        entity_type: FeedEntityType,
        post_id: str,
        previous_value: int | None,
        new_value: int,
    ) -> None:
        """Apply the counter difference caused by a new or changed vote."""
        delta: dict[str, int] = {}

        if previous_value == 1:
            delta["stats.likes"] = delta.get("stats.likes", 0) - 1
        elif previous_value == -1:
            delta["stats.dislikes"] = delta.get("stats.dislikes", 0) - 1

        if new_value == 1:
            delta["stats.likes"] = delta.get("stats.likes", 0) + 1
        elif new_value == -1:
            delta["stats.dislikes"] = delta.get("stats.dislikes", 0) + 1

        if not delta:
            return

        await self._get_entity_collection(entity_type).update_one(
            {"$or": self._build_id_filters(post_id)},
            {"$inc": delta},
        )

    async def increment_reposts(
        self,
        *,
        entity_type: FeedEntityType,
        post_id: str,
    ) -> None:
        """Increment the public repost counter for a feed entity."""
        await self._get_entity_collection(entity_type).update_one(
            {"$or": self._build_id_filters(post_id)},
            {"$inc": {"stats.retweets": 1}},
        )

    async def find_users_by_ids(
        self,
        user_ids: set[str],
    ) -> dict[str, dict[str, Any]]:
        """Load public author summaries for feed items.

        Feed documents store only author ids. This lookup hydrates responses
        with display data while explicitly excluding private account fields.
        """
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
        """Load forum summaries for feed items scoped to forums."""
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

    def _get_entity_collection(self, entity_type: FeedEntityType) -> Any:
        if entity_type == "news":
            return self.news_collection

        return self.opinions_collection

    async def _find_entities_by_ids(
        self,
        *,
        collection: Any,
        post_ids: list[str],
    ) -> dict[str, dict[str, Any]]:
        """Batch-load feed entities preserving lookup by string id."""
        if not post_ids:
            return {}

        filters: list[dict[str, Any]] = []

        for post_id in dict.fromkeys(post_ids):
            filters.extend(self._build_id_filters(post_id))

        cursor = collection.find({"$or": filters})
        documents_by_id: dict[str, dict[str, Any]] = {}

        async for document in cursor:
            documents_by_id[str(document["_id"])] = document

        return documents_by_id

    @staticmethod
    def _build_id_filters(post_id: str) -> list[dict[str, Any]]:
        """Support collections where _id may be stored as string or ObjectId."""
        filters: list[dict[str, Any]] = [{"_id": post_id}]

        if ObjectId.is_valid(post_id):
            filters.append({"_id": ObjectId(post_id)})

        return filters
