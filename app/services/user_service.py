from __future__ import annotations

from typing import Any

from fastapi import HTTPException, status

from app.core.tuning import RECENT_NEWS_LIMIT
from app.mappers.post_mapper import build_post_item
from app.mappers.user_mapper import (
    build_followed_user_summary,
    build_listed_featured_source,
    build_public_user_profile,
)
from app.models.user import (
    FeaturedSource,
    FeaturedSourcePage,
    FollowedUserSummaryList,
    UserDetailResponse,
    UserListResponse,
)
from app.repositories.post_repository import PostRepository
from app.repositories.subscriptions_repository import SubscriptionsRepository
from app.repositories.users_repository import UsersRepository
from app.utils.user_cursor import (
    InvalidUserCursorError,
    decode_user_cursor,
    encode_user_cursor,
)


class UserService:
    def __init__(
        self,
        *,
        users_repository: UsersRepository,
        post_repository: PostRepository,
        subscriptions_repository: SubscriptionsRepository,
    ) -> None:
        self.users_repository = users_repository
        self.post_repository = post_repository
        self.subscriptions_repository = subscriptions_repository

    async def list_followed_users(
        self,
        *,
        current_user: dict[str, Any],
    ) -> UserListResponse:
        followed_user_ids = await self.subscriptions_repository.find_followed_user_ids(
            str(current_user["_id"])
        )
        user_docs = await self.users_repository.find_by_ids(followed_user_ids)
        public_users = [
            build_public_user_profile(user_doc)
            for user_doc in user_docs
        ]

        return UserListResponse(
            items=public_users,
            count=len(public_users),
        )

    async def list_followed_user_summaries(
        self,
        *,
        current_user: dict[str, Any],
    ) -> FollowedUserSummaryList:
        """Return the followed users with only id, handle, name and avatar."""
        followed_user_ids = await self.subscriptions_repository.find_followed_user_ids(
            str(current_user["_id"])
        )
        user_docs = await self.users_repository.find_by_ids(followed_user_ids)
        summaries = [
            summary
            for summary in (build_followed_user_summary(user_doc) for user_doc in user_docs)
            if summary is not None
        ]

        return FollowedUserSummaryList(items=summaries, count=len(summaries))

    async def list_featured_sources(self) -> list[FeaturedSource]:
        user_docs = await self.users_repository.find_featured_users(limit=3)
        featured_sources: list[FeaturedSource] = []

        for user_doc in user_docs:
            handle_normalized = user_doc.get("handleNormalized")
            user_id = user_doc.get("_id")
            if (
                not isinstance(handle_normalized, str)
                or not handle_normalized.strip()
                or user_id is None
            ):
                continue

            profile = build_public_user_profile(user_doc)
            featured_sources.append(
                FeaturedSource(
                    id=str(user_id),
                    handle=handle_normalized.strip().lstrip("@"),
                    displayName=profile.displayName,
                    initials=profile.initials,
                    avatarUrl=profile.avatarUrl,
                    bio=profile.bio or "",
                )
            )

        return featured_sources

    async def discover_users(
        self,
        *,
        current_user: dict[str, Any],
        limit: int,
        cursor: str | None,
    ) -> FeaturedSourcePage:
        """Return active users the requester neither is nor already follows."""
        cursor_after = self._decode_user_cursor(cursor)
        current_user_id = str(current_user["_id"])
        followed_user_ids = await self.subscriptions_repository.find_followed_user_ids(
            current_user_id
        )
        user_docs = await self.users_repository.find_discover_users(
            exclude_user_ids=[current_user_id, *followed_user_ids],
            cursor_after=cursor_after,
            limit=limit + 1,
        )

        return self._build_featured_source_page(user_docs, limit=limit)

    async def search_people(
        self,
        *,
        query: str,
        limit: int,
        cursor: str | None,
    ) -> FeaturedSourcePage:
        """Search active users by handle or display name."""
        cursor_after = self._decode_user_cursor(cursor)
        user_docs = await self.users_repository.search_users(
            query=query,
            cursor_after=cursor_after,
            limit=limit + 1,
        )

        return self._build_featured_source_page(user_docs, limit=limit)

    @staticmethod
    def _decode_user_cursor(cursor: str | None) -> tuple[int | float, str] | None:
        if cursor is None:
            return None

        try:
            return decode_user_cursor(cursor)
        except InvalidUserCursorError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid cursor.",
            ) from exc

    @staticmethod
    def _build_featured_source_page(
        user_docs: list[dict[str, Any]],
        *,
        limit: int,
    ) -> FeaturedSourcePage:
        """Build a page of compact profiles from `limit + 1` fetched documents.

        The handle is returned as stored (no leading `@`, original casing).
        """
        has_more = len(user_docs) > limit
        page_docs = user_docs[:limit]
        items: list[FeaturedSource] = []

        for user_doc in page_docs:
            featured_source = build_listed_featured_source(user_doc)

            if featured_source is not None:
                items.append(featured_source)

        next_cursor = None

        if has_more and page_docs:
            last_doc = page_docs[-1]
            next_cursor = encode_user_cursor(
                reputation=last_doc.get("reputationSort", 0),
                handle_normalized=str(last_doc.get("handleNormalized") or ""),
            )

        return FeaturedSourcePage(
            items=items,
            nextCursor=next_cursor,
            hasMore=has_more,
            limit=limit,
        )

    async def get_user(self, *, identifier: str) -> UserDetailResponse:
        user_doc = await self.users_repository.find_by_id_or_handle(identifier.strip())

        if user_doc is None or not user_doc.get("isActive", True):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found.",
            )

        user_document_id = str(user_doc["_id"])
        recent_news = await self.post_repository.find_posts(
            query=self._build_public_news_query(user_document_id),
            limit=RECENT_NEWS_LIMIT + 1,
        )
        has_more_news = len(recent_news) > RECENT_NEWS_LIMIT
        page_news = recent_news[:RECENT_NEWS_LIMIT]

        forum_ids = self._collect_forum_ids(page_news)
        forums_by_id = await self.post_repository.find_forums_by_ids(forum_ids)

        response_news = []

        for news_doc in page_news:
            forum_id = self._extract_forum_id(news_doc)

            response_news.append(
                build_post_item(
                    entity_type="news",
                    document=news_doc,
                    author_doc=user_doc,
                    forum_doc=forums_by_id.get(forum_id) if forum_id else None,
                )
            )

        return UserDetailResponse(
            user=build_public_user_profile(user_doc),
            recentNews=response_news,
            hasMoreNews=has_more_news,
            recentNewsLimit=RECENT_NEWS_LIMIT,
        )

    @staticmethod
    def _build_public_news_query(user_id: str) -> dict[str, Any]:
        return {
            "authorId": user_id,
            # Forum posts belong to their forum and never to the public profile.
            "container.type": "user",
            "type": "news",
            "visibility.scope": "global",
            "status": "published",
        }

    def _collect_forum_ids(self, news_documents: list[dict[str, Any]]) -> set[str]:
        forum_ids: set[str] = set()

        for document in news_documents:
            forum_id = self._extract_forum_id(document)

            if forum_id:
                forum_ids.add(forum_id)

        return forum_ids

    @staticmethod
    def _extract_forum_id(document: dict[str, Any]) -> str | None:
        container = document.get("container")

        if not isinstance(container, dict) or container.get("type") != "forum":
            return None

        forum = container.get("id")

        if not isinstance(forum, str) or not forum:
            return None

        return forum