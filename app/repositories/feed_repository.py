"""Data access for unified feed documents and route owner lookups."""

from __future__ import annotations

from typing import Any

from bson import ObjectId

from app.models.feed import FeedContainerType, FeedEntityType, FeedRouteScope


FEED_SORT = [
    ("publishedAt", -1),
    ("_id", -1),
]


class FeedRepository:
    """Read and write unified feed documents without exposing MongoDB details."""

    def __init__(
        self,
        *,
        feeds_collection: Any,
        users_collection: Any,
        forums_collection: Any,
    ) -> None:
        self.feeds_collection = feeds_collection
        self.users_collection = users_collection
        self.forums_collection = forums_collection

    async def insert_feed(self, document: dict[str, Any]) -> dict[str, Any]:
        """Insert a new feed document and return the stored document."""
        await self.feeds_collection.insert_one(document)

        return document

    async def find_feeds(
        self,
        *,
        query: dict[str, Any],
        limit: int,
    ) -> list[dict[str, Any]]:
        """Find feed documents ordered by publication time."""
        cursor = self.feeds_collection.find(query).sort(FEED_SORT).limit(limit)

        return [document async for document in cursor]

    async def find_entity_by_id(
        self,
        *,
        entity_type: FeedEntityType,
        post_id: str,
    ) -> dict[str, Any] | None:
        """Find a published feed document by internal id and type."""
        return await self.feeds_collection.find_one(
            {
                "$and": [
                    {"$or": self._build_id_filters(post_id)},
                    {"type": entity_type},
                    {"status": "published"},
                ]
            }
        )

    async def find_feeds_by_ids(
        self,
        feed_ids: list[str],
    ) -> dict[str, dict[str, Any]]:
        """Batch-load published feed documents preserving lookup by string id."""
        if not feed_ids:
            return {}

        filters: list[dict[str, Any]] = []

        for feed_id in dict.fromkeys(feed_ids):
            filters.extend(self._build_id_filters(feed_id))

        cursor = self.feeds_collection.find(
            {
                "$and": [
                    {"$or": filters},
                    {"status": "published"},
                ]
            }
        )
        documents_by_id: dict[str, dict[str, Any]] = {}

        async for document in cursor:
            documents_by_id[str(document["_id"])] = document

        return documents_by_id

    async def find_by_public_route(
        self,
        *,
        container_type: FeedContainerType,
        container_id: str,
        feed_type: FeedEntityType,
        public_id: str,
    ) -> dict[str, Any] | None:
        """Find a published feed by the public URL route identity."""
        return await self.feeds_collection.find_one(
            {
                "container.type": container_type,
                "container.id": {"$in": self._id_variants(container_id)},
                "type": feed_type,
                "publicId": public_id,
                "status": "published",
            }
        )

    async def find_user_by_handle(self, handle_normalized: str) -> dict[str, Any] | None:
        """Find an active user by normalized handle."""
        return await self.users_collection.find_one(
            {
                "handleNormalized": handle_normalized,
                "isActive": {"$ne": False},
            }
        )

    async def find_user_by_id(self, user_id: str) -> dict[str, Any] | None:
        """Find an active user by string or ObjectId identifier."""
        return await self.users_collection.find_one(
            {
                "$and": [
                    {"$or": self._build_id_filters(user_id)},
                    {"isActive": {"$ne": False}},
                ]
            }
        )

    async def find_forum_by_route_slug(self, route_slug: str) -> dict[str, Any] | None:
        """Find a forum by route slug."""
        return await self.forums_collection.find_one({"routeSlug": route_slug})

    async def find_forum_by_id(self, forum_id: str) -> dict[str, Any] | None:
        """Find a forum by string or ObjectId identifier."""
        return await self.forums_collection.find_one(
            {"$or": self._build_id_filters(forum_id)}
        )

    async def find_users_by_ids(
        self,
        user_ids: set[str],
    ) -> dict[str, dict[str, Any]]:
        """Load public author summaries for feed items."""
        if not user_ids:
            return {}

        filters: list[Any] = []

        for user_id in user_ids:
            filters.extend(self._id_variants(user_id))

        cursor = self.users_collection.find(
            {
                "_id": {"$in": filters},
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

        filters: list[Any] = []

        for forum_id in forum_ids:
            filters.extend(self._id_variants(forum_id))

        cursor = self.forums_collection.find({"_id": {"$in": filters}})
        forums_by_id: dict[str, dict[str, Any]] = {}

        async for document in cursor:
            forums_by_id[str(document["_id"])] = document

        return forums_by_id

    async def apply_vote_delta(
        self,
        *,
        entity_type: FeedEntityType,
        post_id: str,
        previous_value: int | None,
        new_value: int | None,
    ) -> None:
        """Apply the counter difference caused by a new, changed, or removed vote."""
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

        await self.feeds_collection.update_one(
            {
                "$and": [
                    {"$or": self._build_id_filters(post_id)},
                    {"type": entity_type},
                ]
            },
            {"$inc": delta},
        )

    async def increment_reposts(
        self,
        *,
        entity_type: FeedEntityType,
        post_id: str,
    ) -> None:
        """Increment the public repost counter for a feed entity."""
        await self.feeds_collection.update_one(
            {
                "$and": [
                    {"$or": self._build_id_filters(post_id)},
                    {"type": entity_type},
                ]
            },
            {"$inc": {"stats.reposts": 1}},
        )

    async def public_route_exists(
        self,
        *,
        container_type: FeedContainerType,
        container_id: str,
        feed_type: FeedEntityType,
        public_id: str,
    ) -> bool:
        """Return whether a public route identity is already used."""
        document = await self.feeds_collection.find_one(
            {
                "container.type": container_type,
                "container.id": {"$in": self._id_variants(container_id)},
                "type": feed_type,
                "publicId": public_id,
            },
            {"_id": 1},
        )

        return document is not None

    @staticmethod
    def owner_type_from_scope(scope: FeedRouteScope) -> FeedContainerType:
        """Map a public route scope to its container type."""
        return "user" if scope == "u" else "forum"

    @classmethod
    def id_variants(cls, value: str) -> list[Any]:
        """Return string and ObjectId variants for external query builders."""
        return cls._id_variants(value)

    @classmethod
    def _build_id_filters(cls, value: str) -> list[dict[str, Any]]:
        """Support collections where _id may be stored as string or ObjectId."""
        return [{"_id": id_value} for id_value in cls._id_variants(value)]

    @staticmethod
    def _id_variants(value: str) -> list[Any]:
        """Return string and ObjectId variants for MongoDB lookups."""
        variants: list[Any] = [value]

        if ObjectId.is_valid(value):
            variants.append(ObjectId(value))

        return variants
