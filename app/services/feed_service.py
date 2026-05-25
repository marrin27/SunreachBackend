from __future__ import annotations

from typing import Any

from fastapi import HTTPException, status

from app.mappers.feed_mapper import build_feed_item
from app.models.feed import FeedEntityType, FeedSource, FeedResponse
from app.repositories.feed_interactions_repository import FeedInteractionsRepository
from app.repositories.feed_repository import FeedRepository
from app.repositories.subscriptions_repository import SubscriptionsRepository
from app.utils.feed_cursor import (
    InvalidFeedCursorError,
    decode_feed_cursor,
    encode_feed_cursor,
)


DEFAULT_TYPES: list[FeedEntityType] = ["news", "opinion"]

VISIBLE_OPINION_STATUSES = ["published", "active", "open"]


class FeedService:
    """Build personalized feed responses from subscriptions and reposts."""

    def __init__(
        self,
        *,
        feed_repository: FeedRepository,
        subscriptions_repository: SubscriptionsRepository,
        feed_interactions_repository: FeedInteractionsRepository,
    ) -> None:
        self.feed_repository = feed_repository
        self.subscriptions_repository = subscriptions_repository
        self.feed_interactions_repository = feed_interactions_repository

    async def get_feed(
        self,
        *,
        current_user: dict[str, Any],
        source: FeedSource,
        types: list[FeedEntityType] | None,
        limit: int,
        cursor: str | None,
    ) -> FeedResponse:
        """Return a feed page for followed users or joined forums."""
        user_id = str(current_user["_id"])
        selected_types = self._normalize_types(types)

        cursor_payload = self._decode_cursor(cursor)

        joined_forum_ids: list[str] = []

        if source == "users":
            # User feeds include direct posts from followed users plus reposts
            # made by the viewer or by followed users.
            followed_user_ids = await self.subscriptions_repository.find_followed_user_ids(
                user_id
            )
            source_ids = followed_user_ids
            repost_source_ids = list(dict.fromkeys([user_id, *followed_user_ids]))
            joined_forum_ids = await self.subscriptions_repository.find_joined_forum_ids(
                user_id
            )
        else:
            # Forum feeds are based on forum membership only. Reposts do not
            # expand forum visibility.
            source_ids = await self.subscriptions_repository.find_joined_forum_ids(
                user_id
            )
            repost_source_ids = []

        if not source_ids and not repost_source_ids:
            return FeedResponse(
                items=[],
                nextCursor=None,
                hasMore=False,
                limit=limit,
                source=source,
                types=selected_types,
            )

        raw_items: list[dict[str, Any]] = []
        query_limit = limit + 1

        if source_ids and "news" in selected_types:
            news_query = self._build_feed_query(
                source=source,
                source_ids=source_ids,
                entity_type="news",
                cursor_payload=cursor_payload,
            )

            news_documents = await self.feed_repository.find_news(
                query=news_query,
                limit=query_limit,
            )

            raw_items.extend(
                {
                    "entityType": "news",
                    "document": document,
                    "sortAt": str(document.get("newsedAt") or ""),
                }
                for document in news_documents
            )

        if source_ids and "opinion" in selected_types:
            opinion_query = self._build_feed_query(
                source=source,
                source_ids=source_ids,
                entity_type="opinion",
                cursor_payload=cursor_payload,
            )

            opinion_documents = await self.feed_repository.find_opinions(
                query=opinion_query,
                limit=query_limit,
            )

            raw_items.extend(
                {
                    "entityType": "opinion",
                    "document": document,
                    "sortAt": str(document.get("newsedAt") or ""),
                }
                for document in opinion_documents
            )

        if source == "users" and repost_source_ids:
            # Reposts are feed events ordered by repost time, but they render
            # the original feed entity so clients keep one rendering contract.
            repost_items = await self._find_reposted_items(
                repost_source_ids=repost_source_ids,
                joined_forum_ids=joined_forum_ids,
                selected_types=selected_types,
                limit=query_limit,
                cursor_payload=cursor_payload,
            )
            raw_items.extend(repost_items)

        raw_items = self._deduplicate_items(raw_items)
        raw_items.sort(
            key=lambda item: (
                str(item.get("sortAt") or item["document"].get("newsedAt") or ""),
                str(item["document"].get("_id") or ""),
            ),
            reverse=True,
        )

        has_more = len(raw_items) > limit
        page_items = raw_items[:limit]

        author_ids = self._collect_author_ids(page_items)
        forum_ids = self._collect_forum_ids(page_items)

        authors_by_id = await self.feed_repository.find_users_by_ids(author_ids)
        forums_by_id = await self.feed_repository.find_forums_by_ids(forum_ids)

        response_items = []

        for item in page_items:
            document = item["document"]
            entity_type = item["entityType"]

            author_id = str(document.get("author") or "")
            forum_id = self._extract_forum_id(document)

            response_items.append(
                build_feed_item(
                    entity_type=entity_type,
                    document=document,
                    author_doc=authors_by_id.get(author_id),
                    forum_doc=forums_by_id.get(forum_id) if forum_id else None,
                )
            )

        next_cursor = None

        if has_more and page_items:
            last_item = page_items[-1]

            next_cursor = encode_feed_cursor(
                newsed_at=str(
                    last_item.get("sortAt")
                    or last_item["document"].get("newsedAt")
                    or ""
                ),
                entity_id=str(last_item["document"].get("_id") or ""),
                entity_type=last_item["entityType"],
            )

        return FeedResponse(
            items=response_items,
            nextCursor=next_cursor,
            hasMore=has_more,
            limit=limit,
            source=source,
            types=selected_types,
        )

    def _normalize_types(
        self,
        types: list[FeedEntityType] | None,
    ) -> list[FeedEntityType]:
        """Normalize repeated query parameters while preserving order."""
        if not types:
            return DEFAULT_TYPES

        normalized: list[FeedEntityType] = []

        for feed_type in types:
            if feed_type not in normalized:
                normalized.append(feed_type)

        return normalized or DEFAULT_TYPES

    def _decode_cursor(
        self,
        cursor: str | None,
    ) -> dict[str, Any] | None:
        """Decode and validate an opaque feed pagination cursor."""
        if cursor is None:
            return None

        try:
            return decode_feed_cursor(cursor)
        except InvalidFeedCursorError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid cursor.",
            )

    def _build_feed_query(
        self,
        *,
        source: FeedSource,
        source_ids: list[str],
        entity_type: FeedEntityType,
        cursor_payload: dict[str, Any] | None,
    ) -> dict[str, Any]:
        """Build the MongoDB visibility query for direct feed entities."""
        if source == "users":
            base_query: dict[str, Any] = {
                "author": {"$in": source_ids},
                "forumOnly": {"$ne": True},
                "scope.forumOnly": {"$ne": True},
            }
        else:
            base_query = {
                "scope.forum": {"$in": source_ids},
            }

        filters: list[dict[str, Any]] = [base_query]

        if entity_type == "opinion":
            filters.append(
                {
                    "status": {"$in": VISIBLE_OPINION_STATUSES},
                }
            )

        if cursor_payload is not None:
            newsed_at = cursor_payload["newsedAt"]
            entity_id = cursor_payload["_id"]

            filters.append(
                {
                    "$or": [
                        {
                            "newsedAt": {"$lt": newsed_at},
                        },
                        {
                            "newsedAt": newsed_at,
                            "_id": {"$lt": entity_id},
                        },
                    ]
                }
            )

        if len(filters) == 1:
            return filters[0]

        return {
            "$and": filters,
        }

    async def _find_reposted_items(
        self,
        *,
        repost_source_ids: list[str],
        joined_forum_ids: list[str],
        selected_types: list[FeedEntityType],
        limit: int,
        cursor_payload: dict[str, Any] | None,
    ) -> list[dict[str, Any]]:
        """Load reposted entities and enforce visibility on the original post."""
        reposts = await self.feed_interactions_repository.find_active_reposts_by_user_ids(
            repost_source_ids,
            limit=limit,
            cursor_payload=cursor_payload,
        )
        reposts = [
            repost
            for repost in reposts
            if repost.get("entityType") in selected_types
        ]
        news_ids = [
            str(repost["postId"])
            for repost in reposts
            if repost.get("entityType") == "news"
        ]
        opinion_ids = [
            str(repost["postId"])
            for repost in reposts
            if repost.get("entityType") == "opinion"
        ]
        news_by_id = await self.feed_repository.find_news_by_ids(news_ids)
        opinions_by_id = await self.feed_repository.find_opinions_by_ids(opinion_ids)
        items: list[dict[str, Any]] = []

        for repost in reposts:
            entity_type = repost.get("entityType")
            post_id = str(repost.get("postId") or "")
            document = (
                news_by_id.get(post_id)
                if entity_type == "news"
                else opinions_by_id.get(post_id)
            )

            if document is None:
                continue

            if (
                entity_type == "opinion"
                and document.get("status") not in VISIBLE_OPINION_STATUSES
            ):
                continue

            if not self._is_visible_via_repost(
                document=document,
                joined_forum_ids=joined_forum_ids,
            ):
                continue

            items.append(
                {
                    "entityType": entity_type,
                    "document": document,
                    "sortAt": str(repost.get("createdAt") or ""),
                }
            )

        return items

    def _deduplicate_items(
        self,
        items: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """Keep only the newest event for each entity in one feed page."""
        deduplicated: dict[tuple[str, str], dict[str, Any]] = {}

        for item in items:
            key = (
                str(item["entityType"]),
                str(item["document"].get("_id") or ""),
            )
            existing = deduplicated.get(key)

            if existing is None or str(item.get("sortAt") or "") > str(
                existing.get("sortAt") or ""
            ):
                deduplicated[key] = item

        return list(deduplicated.values())

    def _is_visible_via_repost(
        self,
        *,
        document: dict[str, Any],
        joined_forum_ids: list[str],
    ) -> bool:
        """Prevent reposts from leaking forum-only content outside the forum."""
        is_forum_only = bool(document.get("forumOnly"))
        scope = document.get("scope")
        forum_id = None

        if isinstance(scope, dict):
            is_forum_only = is_forum_only or bool(scope.get("forumOnly"))
            forum = scope.get("forum")

            if isinstance(forum, str) and forum:
                forum_id = forum

        if not is_forum_only:
            return True

        return forum_id in set(joined_forum_ids)

    def _collect_author_ids(
        self,
        items: list[dict[str, Any]],
    ) -> set[str]:
        """Collect author ids needed to hydrate feed item summaries."""
        author_ids: set[str] = set()

        for item in items:
            author = item["document"].get("author")

            if isinstance(author, str) and author:
                author_ids.add(author)

        return author_ids

    def _collect_forum_ids(
        self,
        items: list[dict[str, Any]],
    ) -> set[str]:
        """Collect forum ids needed to hydrate feed item summaries."""
        forum_ids: set[str] = set()

        for item in items:
            forum_id = self._extract_forum_id(item["document"])

            if forum_id:
                forum_ids.add(forum_id)

        return forum_ids

    def _extract_forum_id(
        self,
        document: dict[str, Any],
    ) -> str | None:
        """Extract a forum id from the document scope if one exists."""
        scope = document.get("scope")

        if not isinstance(scope, dict):
            return None

        forum = scope.get("forum")

        if not isinstance(forum, str) or not forum:
            return None

        return forum
