"""Forum detail, discovery and search for authenticated users."""

from __future__ import annotations

from typing import Any

from fastapi import HTTPException, status

from app.mappers.forum_mapper import build_forum_response
from app.models.post import ForumListResponse, ForumResponse
from app.repositories.post_repository import PostRepository
from app.repositories.subscriptions_repository import SubscriptionsRepository


class ForumService:
    """Read public forums together with the requester's membership state.

    Every forum is public: any authenticated user can open, discover or search
    it. Membership only changes `isMember` and what the Home feed shows.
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
        """Return one forum by backend id or route slug."""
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

        return build_forum_response(document, is_member=is_member)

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

        return self._build_page(documents, joined_ids=set())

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

        return self._build_page(documents, joined_ids=set(joined_ids))

    @staticmethod
    def _build_page(
        documents: list[dict[str, Any]],
        *,
        joined_ids: set[str],
    ) -> ForumListResponse:
        items = [
            build_forum_response(
                document,
                is_member=str(document["_id"]) in joined_ids,
            )
            for document in documents
        ]

        return ForumListResponse(items=items, count=len(items))
