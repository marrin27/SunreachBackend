from __future__ import annotations

from typing import Any

from fastapi import HTTPException, status

from app.mappers.feed_mapper import build_feed_item
from app.models.feed import FeedEntityType, FeedSource, FeedResponse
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
    def __init__(
        self,
        *,
        feed_repository: FeedRepository,
        subscriptions_repository: SubscriptionsRepository,
    ) -> None:
        self.feed_repository = feed_repository
        self.subscriptions_repository = subscriptions_repository

    async def get_feed(
        self,
        *,
        current_user: dict[str, Any],
        source: FeedSource,
        types: list[FeedEntityType] | None,
        limit: int,
        cursor: str | None,
    ) -> FeedResponse:
        user_id = str(current_user["_id"])
        selected_types = self._normalize_types(types)

        cursor_payload = self._decode_cursor(cursor)

        if source == "users":
            source_ids = await self.subscriptions_repository.find_followed_user_ids(
                user_id
            )
        else:
            source_ids = await self.subscriptions_repository.find_joined_forum_ids(
                user_id
            )

        if not source_ids:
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

        if "news" in selected_types:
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
                }
                for document in news_documents
            )

        if "opinion" in selected_types:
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
                }
                for document in opinion_documents
            )

        raw_items.sort(
            key=lambda item: (
                str(item["document"].get("newsedAt") or ""),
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

        if has_more and response_items:
            last_item = response_items[-1]

            next_cursor = encode_feed_cursor(
                newsed_at=last_item.newsedAt,
                entity_id=last_item.entityId,
                entity_type=last_item.entityType,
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
        if cursor is None:
            return None

        try:
            return decode_feed_cursor(cursor)
        except InvalidFeedCursorError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cursor inválido.",
            )

    def _build_feed_query(
        self,
        *,
        source: FeedSource,
        source_ids: list[str],
        entity_type: FeedEntityType,
        cursor_payload: dict[str, Any] | None,
    ) -> dict[str, Any]:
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

    def _collect_author_ids(
        self,
        items: list[dict[str, Any]],
    ) -> set[str]:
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
        scope = document.get("scope")

        if not isinstance(scope, dict):
            return None

        forum = scope.get("forum")

        if not isinstance(forum, str) or not forum:
            return None

        return forum