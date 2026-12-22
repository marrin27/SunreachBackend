"""Forum detail, discovery and search for authenticated users."""

from __future__ import annotations

from typing import Any

from fastapi import HTTPException, status

from app.core.tuning import (
    FORUM_DETAIL_MEMBER_LIMIT,
    FORUM_MEMBER_PREVIEW_LIMIT,
)
from app.mappers.forum_mapper import build_forum_response
from app.mappers.user_mapper import build_followed_user_summary
from app.models.post import ForumListResponse, ForumResponse
from app.repositories.post_repository import PostRepository
from app.repositories.subscriptions_repository import SubscriptionsRepository

_ROLE_ORDER = {"admin": 0, "moderator": 1, "member": 2}


class ForumService:
    """Read public forums together with the requester's membership state.

    Every forum is public: any authenticated user can open, discover or search
    it. Membership only changes `isMember` and what the Home feed shows. Every
    response carries the forum's full public data (rules, tabs, creator,
    counters) and its members, so list items and the detail view render from
    the same shape.
    """

    def __init__(
        self,
        *,
        post_repository: PostRepository,
        subscriptions_repository: SubscriptionsRepository,
    ) -> None:
        self.post_repository = post_repository
        self.subscriptions_repository = subscriptions_repository

    async def get_forum(
        self,
        *,
        identifier: str,
        current_user: dict[str, Any],
    ) -> ForumResponse:
        """Return one forum by backend id or route slug, with its member roster."""
        document = await self.post_repository.find_forum_by_id(identifier)

        if document is None:
            document = await self.post_repository.find_forum_by_forum_id(identifier)

        if document is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Forum not found",
            )

        is_member = await self.subscriptions_repository.is_forum_member(
            user_id=str(current_user["_id"]),
            forum_id=str(document["_id"]),
        )

        forums = await self._build_forums(
            [document],
            joined_ids={str(document["_id"])} if is_member else set(),
            member_limit=FORUM_DETAIL_MEMBER_LIMIT,
            viewer_id=str(current_user["_id"]),
        )

        return forums[0]

    async def list_joined_forums(
        self,
        *,
        current_user: dict[str, Any],
    ) -> ForumListResponse:
        """Return the forums the requester belongs to."""
        forum_ids = await self.subscriptions_repository.find_joined_forum_ids(
            str(current_user["_id"])
        )
        forums_by_id = await self.post_repository.find_forums_by_ids(set(forum_ids))
        documents = [
            forums_by_id[forum_id]
            for forum_id in dict.fromkeys(forum_ids)
            if forum_id in forums_by_id
        ]

        return await self._build_page(
            documents,
            joined_ids=set(forum_ids),
            viewer_id=str(current_user["_id"]),
        )

    async def discover_forums(
        self,
        *,
        current_user: dict[str, Any],
        limit: int,
    ) -> ForumListResponse:
        """Return recommended forums the requester has not joined."""
        joined_ids = await self.subscriptions_repository.find_joined_forum_ids(
            str(current_user["_id"])
        )
        documents = await self.post_repository.find_discover_forums(
            exclude_forum_ids=joined_ids,
            limit=limit,
        )

        return await self._build_page(
            documents,
            joined_ids=set(),
            viewer_id=str(current_user["_id"]),
        )

    async def search_forums(
        self,
        *,
        current_user: dict[str, Any],
        query: str,
        limit: int,
    ) -> ForumListResponse:
        """Search every forum by title, route slug or description."""
        joined_ids = await self.subscriptions_repository.find_joined_forum_ids(
            str(current_user["_id"])
        )
        documents = await self.post_repository.search_forums(
            query=query,
            limit=limit,
        )

        return await self._build_page(
            documents,
            joined_ids=set(joined_ids),
            viewer_id=str(current_user["_id"]),
        )

    async def _build_page(
        self,
        documents: list[dict[str, Any]],
        *,
        joined_ids: set[str],
        viewer_id: str,
    ) -> ForumListResponse:
        items = await self._build_forums(
            documents,
            joined_ids=joined_ids,
            member_limit=FORUM_MEMBER_PREVIEW_LIMIT,
            viewer_id=viewer_id,
        )

        return ForumListResponse(items=items, count=len(items))

    async def _build_forums(
        self,
        documents: list[dict[str, Any]],
        *,
        joined_ids: set[str],
        member_limit: int,
        viewer_id: str,
    ) -> list[ForumResponse]:
        """Resolve creators and members for a batch of forums and map them."""
        if not documents:
            return []

        forum_ids = [str(document["_id"]) for document in documents]
        memberships = await self.subscriptions_repository.find_forum_memberships(
            forum_ids
        )

        members_by_forum: dict[str, list[dict[str, Any]]] = {}

        for membership in memberships:
            members_by_forum.setdefault(str(membership.get("forumId")), []).append(
                membership
            )

        for forum_memberships in members_by_forum.values():
            forum_memberships.sort(
                key=lambda membership: (
                    _ROLE_ORDER.get(str(membership.get("role")), len(_ROLE_ORDER)),
                    str(membership.get("memberSince") or ""),
                )
            )

        # The viewer's own role is resolved from the full roster, because the
        # members returned per forum are capped and may not include them.
        viewer_roles = {
            forum_id: self._normalize_role(membership.get("role"))
            for forum_id, forum_memberships in members_by_forum.items()
            for membership in forum_memberships
            if str(membership.get("userId")) == viewer_id
        }

        selected_by_forum = {
            forum_id: forum_memberships[:member_limit]
            for forum_id, forum_memberships in members_by_forum.items()
        }

        user_ids = {
            str(document["createdByUserId"])
            for document in documents
            if document.get("createdByUserId")
        }

        for forum_memberships in selected_by_forum.values():
            user_ids.update(
                str(membership["userId"])
                for membership in forum_memberships
                if membership.get("userId")
            )

        users_by_id = await self.post_repository.find_users_by_ids(user_ids)

        forums: list[ForumResponse] = []

        for document in documents:
            forum_id = str(document["_id"])
            creator = self._summarize_user(users_by_id.get(str(document.get("createdByUserId"))))
            members = [
                member
                for membership in selected_by_forum.get(forum_id, [])
                if (member := self._build_member(membership, users_by_id)) is not None
            ]

            forums.append(
                build_forum_response(
                    document,
                    is_member=forum_id in joined_ids,
                    created_by=creator,
                    members=members,
                    my_role=viewer_roles.get(forum_id),
                )
            )

        return forums

    @staticmethod
    def _summarize_user(user_document: dict[str, Any] | None) -> dict[str, Any] | None:
        """Return the compact public summary of a user, or None when unavailable."""
        if user_document is None:
            return None

        summary = build_followed_user_summary(user_document)

        return summary.model_dump() if summary is not None else None

    @classmethod
    def _build_member(
        cls,
        membership: dict[str, Any],
        users_by_id: dict[str, dict[str, Any]],
    ) -> dict[str, Any] | None:
        """Join one membership with its user's public summary."""
        summary = cls._summarize_user(users_by_id.get(str(membership.get("userId"))))

        if summary is None:
            return None

        return {
            **summary,
            "role": cls._normalize_role(membership.get("role")),
            "memberSince": membership.get("memberSince"),
        }

    @staticmethod
    def _normalize_role(role: Any) -> str:
        """Return a known forum role, defaulting unknown values to member."""
        value = str(role or "member")

        return value if value in _ROLE_ORDER else "member"
