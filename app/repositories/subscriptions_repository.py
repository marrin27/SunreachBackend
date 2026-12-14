"""Repository helpers for follow and forum membership lookups."""

from __future__ import annotations

from typing import Any

from bson import ObjectId

# Forum membership statuses that count as an active relationship.
ACTIVE_MEMBERSHIP_STATUSES = ["active", "accepted", "member", "joined"]


class SubscriptionsRepository:
    """Read the relationships that define what a user can see.

    `follows` documents carry no `status` field: every stored relationship
    counts as active. `forum_memberships` documents may carry a `status`
    field (see seed values: active, pending, left, banned); only documents
    whose status is in `ACTIVE_MEMBERSHIP_STATUSES` are treated as active.
    """

    def __init__(
        self,
        *,
        follows_collection: Any,
        forum_memberships_collection: Any,
    ) -> None:
        self.follows_collection = follows_collection
        self.forum_memberships_collection = forum_memberships_collection

    async def find_followed_user_ids(self, user_id: str) -> list[str]:
        """Return user IDs followed by the given user."""
        cursor = self.follows_collection.find(
            {
                "followerId": {"$in": self._id_variants(user_id)},
            },
            {
                "_id": 0,
                "followedId": 1,
            },
        )

        followed_user_ids: list[str] = []

        async for document in cursor:
            followed = document.get("followedId")

            if followed:
                followed_user_ids.append(str(followed))

        return followed_user_ids

    async def find_joined_forum_ids(self, user_id: str) -> list[str]:
        """Return active forum IDs joined by the given user."""
        cursor = self.forum_memberships_collection.find(
            {
                "userId": {"$in": self._id_variants(user_id)},
                "status": {"$in": ACTIVE_MEMBERSHIP_STATUSES},
            },
            {
                "_id": 0,
                "forumId": 1,
            },
        )

        forum_ids: list[str] = []

        async for document in cursor:
            forum = document.get("forumId")

            if forum:
                forum_ids.append(str(forum))

        return forum_ids

    async def find_forum_memberships(
        self,
        forum_ids: list[str],
    ) -> list[dict[str, Any]]:
        """Return the active memberships of the given forums."""
        if not forum_ids:
            return []

        filters: list[Any] = []

        for forum_id in forum_ids:
            filters.extend(self._id_variants(forum_id))

        cursor = self.forum_memberships_collection.find(
            {
                "forumId": {"$in": filters},
                "status": {"$in": ACTIVE_MEMBERSHIP_STATUSES},
            },
            {
                "_id": 0,
                "forumId": 1,
                "userId": 1,
                "role": 1,
                "memberSince": 1,
            },
        )

        return [document async for document in cursor]

    async def is_following(
        self,
        *,
        follower_id: str,
        following_id: str,
    ) -> bool:
        """Return whether one user follows another user."""
        document = await self.follows_collection.find_one(
            {
                "followerId": {"$in": self._id_variants(follower_id)},
                "followedId": {"$in": self._id_variants(following_id)},
            },
            {"_id": 1},
        )

        return document is not None

    async def is_forum_member(
        self,
        *,
        user_id: str,
        forum_id: str,
    ) -> bool:
        """Return whether a user is an active member of a forum."""
        document = await self.forum_memberships_collection.find_one(
            {
                "userId": {"$in": self._id_variants(user_id)},
                "forumId": {"$in": self._id_variants(forum_id)},
                "status": {"$in": ACTIVE_MEMBERSHIP_STATUSES},
            },
            {"_id": 1},
        )

        return document is not None

    @staticmethod
    def _id_variants(value: str) -> list[Any]:
        """Return string and ObjectId variants for relationship lookups."""
        variants: list[Any] = [value]

        if ObjectId.is_valid(value):
            variants.append(ObjectId(value))

        return variants
