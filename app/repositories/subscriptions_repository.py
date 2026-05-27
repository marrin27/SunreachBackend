"""Repository helpers for follow and forum membership lookups."""

from __future__ import annotations

from typing import Any


ACTIVE_FOLLOW_STATUSES = ["active", "accepted", "following"]
ACTIVE_MEMBERSHIP_STATUSES = ["active", "accepted", "member", "joined"]


class SubscriptionsRepository:
    """Read the relationships that define what a user can see."""

    def __init__(
        self,
        *,
        follows_collection: Any,
        forum_memberships_collection: Any,
    ) -> None:
        self.follows_collection = follows_collection
        self.forum_memberships_collection = forum_memberships_collection

    async def find_followed_user_ids(self, user_id: str) -> list[str]:
        """Return active user IDs followed by the given user."""
        cursor = self.follows_collection.find(
            {
                "follower": user_id,
                "status": {"$in": ACTIVE_FOLLOW_STATUSES},
            },
            {
                "_id": 0,
                "following": 1,
            },
        )

        followed_user_ids: list[str] = []

        async for document in cursor:
            following = document.get("following")

            if isinstance(following, str) and following:
                followed_user_ids.append(following)

        return followed_user_ids

    async def find_joined_forum_ids(self, user_id: str) -> list[str]:
        """Return active forum IDs joined by the given user."""
        cursor = self.forum_memberships_collection.find(
            {
                "profile": user_id,
                "status": {"$in": ACTIVE_MEMBERSHIP_STATUSES},
            },
            {
                "_id": 0,
                "forum": 1,
            },
        )

        forum_ids: list[str] = []

        async for document in cursor:
            forum = document.get("forum")

            if isinstance(forum, str) and forum:
                forum_ids.append(forum)

        return forum_ids

    async def is_following(
        self,
        *,
        follower_id: str,
        following_id: str,
    ) -> bool:
        """Return whether one user actively follows another user."""
        document = await self.follows_collection.find_one(
            {
                "follower": follower_id,
                "following": following_id,
                "status": {"$in": ACTIVE_FOLLOW_STATUSES},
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
                "profile": user_id,
                "forum": forum_id,
                "status": {"$in": ACTIVE_MEMBERSHIP_STATUSES},
            },
            {"_id": 1},
        )

        return document is not None
