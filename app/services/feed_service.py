"""Business rules for unified feed creation, lookup, and listing."""

from __future__ import annotations

import secrets
import string
from datetime import UTC, date, datetime
from typing import Any

from bson import ObjectId
from fastapi import HTTPException, status
from pymongo.errors import DuplicateKeyError

from app.mappers.feed_mapper import build_feed_item
from app.models.feed import (
    FeedComment,
    FeedCommentsPageResponse,
    FeedCreateRequest,
    FeedDetailResponse,
    FeedEntityType,
    FeedItem,
    FeedResponse,
    FeedRouteScope,
    FeedSource,
)
from app.repositories.feed_comments_repository import FeedCommentsRepository
from app.repositories.feed_interactions_repository import FeedInteractionsRepository
from app.repositories.feed_repository import FeedRepository
from app.repositories.subscriptions_repository import SubscriptionsRepository
from app.utils.feed_cursor import (
    InvalidFeedCursorError,
    decode_comment_cursor,
    decode_feed_cursor,
    encode_comment_cursor,
    encode_feed_cursor,
)
from app.utils.normalization import normalize_handle

feed_id_ALPHABET = string.ascii_letters + string.digits
feed_id_LENGTH = 8
MAX_feed_id_ATTEMPTS = 8
PARENT_COMMENTS_PREVIEW_LIMIT = 10


class FeedService:
    """Coordinate feed validation, authorization, and response hydration."""

    def __init__(
        self,
        *,
        feed_repository: FeedRepository,
        feed_comments_repository: FeedCommentsRepository,
        subscriptions_repository: SubscriptionsRepository,
        feed_interactions_repository: FeedInteractionsRepository,
    ) -> None:
        self.feed_repository = feed_repository
        self.feed_comments_repository = feed_comments_repository
        self.subscriptions_repository = subscriptions_repository
        self.feed_interactions_repository = feed_interactions_repository

    async def create_feed(
        self,
        *,
        current_user: dict[str, Any],
        payload: FeedCreateRequest,
    ) -> FeedDetailResponse:
        """Create a published feed document after enforcing model invariants."""
        now = datetime.now(UTC)
        author_id = str(current_user["_id"])
        container_id = str(payload.container.id)

        await self._ensure_container_exists(
            container_type=payload.container.type,
            container_id=container_id,
        )
        self._validate_create_payload(payload=payload, author_id=author_id)

        base_document = {
            "attachments": payload.attachments,
            "authorId": author_id,
            "container": {
                "type": payload.container.type,
                "id": container_id,
            },
            "createdAt": now,
            "newsData": payload.newsData,
            "opinionData": payload.opinionData,
            "publishedAt": payload.publishedAt or now,
            "reputation": {"status": "pending", "score": None} if payload.type == "news" else None,
            "stats": {
                "comments": 0,
                "dislikes": 0,
                "likes": 0,
                "reposts": 0,
                "views": 0,
            },
            "status": payload.status,
            "text": payload.text,
            "type": payload.type,
            "updatedAt": now,
            "visibility": {
                "scope": payload.visibility.scope,
            },
        }

        for _ in range(MAX_feed_id_ATTEMPTS):
            document = {
                **base_document,
                "publicId": self._generate_feed_id(),
            }

            try:
                stored_document = await self.feed_repository.insert_feed(document)
            except DuplicateKeyError:
                continue

            return FeedDetailResponse(
                item=await self._build_feed_item(
                    stored_document,
                    include_all_pages=True,
                )
            )

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Could not generate a unique public feed id.",
        )

    async def get_feed(
        self,
        *,
        current_user: dict[str, Any],
        source: FeedSource,
        types: list[FeedEntityType] | None,
        limit: int,
        cursor: str | None,
    ) -> FeedResponse:
        """Return a home feed page with global news and permitted opinions."""
        selected_types = types or ["news", "opinion"]
        cursor_payload = self._decode_cursor(cursor)
        current_user_id = str(current_user["_id"])
        followed_user_ids = await self.subscriptions_repository.find_followed_user_ids(
            current_user_id
        )
        joined_forum_ids = await self.subscriptions_repository.find_joined_forum_ids(
            current_user_id
        )
        query = self._build_home_feed_query(
            current_user_id=current_user_id,
            followed_user_ids=followed_user_ids,
            joined_forum_ids=joined_forum_ids,
            selected_types=selected_types,
            source=source,
            cursor_payload=cursor_payload,
        )
        documents = await self.feed_repository.find_feeds(
            query=query,
            limit=limit + 1,
        )

        repost_documents = await self._find_visible_reposted_feeds(
            current_user_id=current_user_id,
            followed_user_ids=followed_user_ids,
            joined_forum_ids=joined_forum_ids,
            selected_types=selected_types,
            source=source,
            limit=limit + 1,
            cursor_payload=cursor_payload,
        )
        merged_documents = self._merge_feed_documents(documents + repost_documents)
        page_documents = merged_documents[:limit]

        return await self._build_feed_response(
            documents=page_documents,
            has_more=len(merged_documents) > limit,
            limit=limit,
            source=source,
            selected_types=selected_types,
        )

    async def get_public_detail(
        self,
        *,
        scope: FeedRouteScope,
        handle_id: str,
        feed_type: FeedEntityType,
        feed_id: str,
        current_user: dict[str, Any] | None,
    ) -> FeedDetailResponse:
        """Resolve a public feed route and authorize access to the feed."""
        document = await self._resolve_public_feed_document(
            scope=scope,
            handle_id=handle_id,
            feed_type=feed_type,
            feed_id=feed_id,
            current_user=current_user,
        )

        return await self._build_feed_detail_response(document)

    async def list_parent_comments(
        self,
        *,
        scope: FeedRouteScope,
        handle_id: str,
        feed_type: FeedEntityType,
        feed_id: str,
        current_user: dict[str, Any] | None,
        limit: int,
        cursor: str | None,
    ) -> FeedCommentsPageResponse:
        """Return one page of parent comments for a public feed route."""
        document = await self._resolve_public_feed_document(
            scope=scope,
            handle_id=handle_id,
            feed_type=feed_type,
            feed_id=feed_id,
            current_user=current_user,
        )
        cursor_payload = self._decode_comment_cursor(cursor)
        comments = await self.feed_comments_repository.find_parent_comments(
            feed_id=str(document["_id"]),
            limit=limit + 1,
            cursor_payload=cursor_payload,
        )

        return self._build_comments_page_response(
            comments=comments,
            limit=limit,
            parent_comment=None,
        )

    async def list_comment_replies(
        self,
        *,
        scope: FeedRouteScope,
        handle_id: str,
        feed_type: FeedEntityType,
        feed_id: str,
        comment_id: str,
        current_user: dict[str, Any] | None,
        limit: int,
        cursor: str | None,
    ) -> FeedCommentsPageResponse:
        """Return one page of replies for a parent comment in a public feed route."""
        document = await self._resolve_public_feed_document(
            scope=scope,
            handle_id=handle_id,
            feed_type=feed_type,
            feed_id=feed_id,
            current_user=current_user,
        )
        parent_comment = await self.feed_comments_repository.find_comment_by_id(
            feed_id=str(document["_id"]),
            comment_id=comment_id,
        )

        if parent_comment is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Comment not found.",
            )

        cursor_payload = self._decode_comment_cursor(cursor)
        replies = await self.feed_comments_repository.find_replies(
            feed_id=str(document["_id"]),
            parent_comment=comment_id,
            limit=limit + 1,
            cursor_payload=cursor_payload,
        )

        return self._build_comments_page_response(
            comments=replies,
            limit=limit,
            parent_comment=comment_id,
        )

    async def list_user_feeds(
        self,
        *,
        user_id: str,
        current_user: dict[str, Any] | None,
        types: list[FeedEntityType] | None,
        limit: int,
        cursor: str | None,
    ) -> FeedResponse:
        """List visible feeds published in a user's profile container."""
        user = await self.feed_repository.find_user_by_handle(normalize_handle(user_id))

        if user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found.",
            )

        return await self._list_container_feeds(
            container_type="user",
            container_id=str(user["_id"]),
            current_user=current_user,
            types=types,
            limit=limit,
            cursor=cursor,
            source="users",
        )

    async def list_forum_feeds(
        self,
        *,
        forum_id: str,
        current_user: dict[str, Any] | None,
        types: list[FeedEntityType] | None,
        limit: int,
        cursor: str | None,
    ) -> FeedResponse:
        """List visible feeds published in a forum container."""
        forum = await self.feed_repository.find_forum_by_forum_id(forum_id)

        if forum is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Forum not found.",
            )

        return await self._list_container_feeds(
            container_type="forum",
            container_id=str(forum["_id"]),
            current_user=current_user,
            types=types,
            limit=limit,
            cursor=cursor,
            source="forums",
        )

    async def _list_container_feeds(
        self,
        *,
        container_type: str,
        container_id: str,
        current_user: dict[str, Any] | None,
        types: list[FeedEntityType] | None,
        limit: int,
        cursor: str | None,
        source: FeedSource,
    ) -> FeedResponse:
        selected_types = types or ["news", "opinion"]
        cursor_payload = self._decode_cursor(cursor)
        query = self._build_container_feed_query(
            container_type=container_type,
            container_id=container_id,
            selected_types=selected_types,
            cursor_payload=cursor_payload,
        )
        documents = await self.feed_repository.find_feeds(query=query, limit=limit + 1)
        visible_documents = []

        for document in documents:
            if await self._can_view_feed(document, current_user):
                visible_documents.append(document)

        page_documents = visible_documents[:limit]

        return await self._build_feed_response(
            documents=page_documents,
            has_more=len(visible_documents) > limit,
            limit=limit,
            source=source,
            selected_types=selected_types,
        )

    def _validate_create_payload(
        self,
        *,
        payload: FeedCreateRequest,
        author_id: str,
    ) -> None:
        """Validate type, container, visibility, and subtype data invariants."""
        visibility_scope = payload.visibility.scope

        if payload.type == "news":
            if visibility_scope != "global":
                raise self._bad_feed_request("News feeds must be globally visible.")
            if payload.newsData is None:
                raise self._bad_feed_request("News feeds require newsData.")
            if payload.opinionData is not None:
                raise self._bad_feed_request("News feeds cannot include opinionData.")
            return

        if visibility_scope == "global":
            raise self._bad_feed_request(
                "Opinion feeds can only use followers or forum visibility."
            )
        if payload.opinionData is None:
            raise self._bad_feed_request("Opinion feeds require opinionData.")
        if payload.newsData is not None:
            raise self._bad_feed_request("Opinion feeds cannot include newsData.")
        if visibility_scope == "followers" and payload.container.type != "user":
            raise self._bad_feed_request(
                "Follower-visible opinions must belong to a user container."
            )
        if visibility_scope == "forum" and payload.container.type != "forum":
            raise self._bad_feed_request(
                "Forum-visible opinions must belong to a forum container."
            )
        if payload.container.type == "user" and str(payload.container.id) != author_id:
            raise self._bad_feed_request(
                "User-container feeds must belong to the authenticated user."
            )

    async def _ensure_container_exists(
        self,
        *,
        container_type: str,
        container_id: str,
    ) -> None:
        if container_type == "user":
            owner = await self.feed_repository.find_user_by_id(container_id)
            detail = "User container not found."
        else:
            owner = await self.feed_repository.find_forum_by_id(container_id)
            detail = "Forum container not found."

        if owner is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)

    async def _resolve_owner(
        self,
        *,
        scope: FeedRouteScope,
        handle_id: str,
    ) -> dict[str, Any]:
        if scope == "u":
            owner = await self.feed_repository.find_user_by_handle(
                normalize_handle(handle_id)
            )
            detail = "User not found."
        else:
            owner = await self.feed_repository.find_forum_by_forum_id(handle_id)
            detail = "Forum not found."

        if owner is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)

        return owner

    async def _resolve_public_feed_document(
        self,
        *,
        scope: FeedRouteScope,
        handle_id: str,
        feed_type: FeedEntityType,
        feed_id: str,
        current_user: dict[str, Any] | None,
    ) -> dict[str, Any]:
        """Resolve a public feed route and enforce visibility rules."""
        owner = await self._resolve_owner(scope=scope, handle_id=handle_id)
        container_type = self.feed_repository.owner_type_from_scope(scope)
        document = await self.feed_repository.find_by_public_route(
            container_type=container_type,
            container_id=str(owner["_id"]),
            feed_type=feed_type,
            feed_id=feed_id,
        )

        if document is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Feed not found.",
            )

        if not await self._can_view_feed(document, current_user):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot view this feed.",
            )

        return document

    async def _can_view_feed(
        self,
        document: dict[str, Any],
        current_user: dict[str, Any] | None,
    ) -> bool:
        visibility = document.get("visibility") or {}
        visibility_scope = visibility.get("scope")
        feed_type = document.get("type")

        if visibility_scope == "global":
            return feed_type == "news"

        if current_user is None:
            return False

        current_user_id = str(current_user["_id"])
        author_id = str(document.get("authorId"))

        if current_user_id == author_id:
            return True

        if visibility_scope == "followers":
            return await self.subscriptions_repository.is_following(
                follower_id=current_user_id,
                following_id=author_id,
            )

        if visibility_scope == "forum":
            container = document.get("container") or {}

            if container.get("type") != "forum":
                return False

            return await self.subscriptions_repository.is_forum_member(
                user_id=current_user_id,
                forum_id=str(container.get("id")),
            )

        return False

    async def _find_visible_reposted_feeds(
        self,
        *,
        current_user_id: str,
        followed_user_ids: list[str],
        joined_forum_ids: list[str],
        selected_types: list[FeedEntityType],
        source: FeedSource,
        limit: int,
        cursor_payload: dict[str, Any] | None,
    ) -> list[dict[str, Any]]:
        if source == "forums":
            return []

        reposts = await self.feed_interactions_repository.find_active_reposts_by_user_ids(
            [current_user_id, *followed_user_ids],
            limit=limit,
            cursor_payload=cursor_payload,
        )
        feeds_by_id = await self.feed_repository.find_feeds_by_ids(
            [str(repost["feedId"]) for repost in reposts]
        )
        visible_documents = []

        for repost in reposts:
            document = feeds_by_id.get(str(repost["feedId"]))

            if document is None or document.get("type") not in selected_types:
                continue
            if not self._matches_home_visibility(
                document=document,
                current_user_id=current_user_id,
                followed_user_ids=followed_user_ids,
                joined_forum_ids=joined_forum_ids,
                source=source,
            ):
                continue

            visible_documents.append(document)

        return visible_documents

    def _build_home_feed_query(
        self,
        *,
        current_user_id: str,
        followed_user_ids: list[str],
        joined_forum_ids: list[str],
        selected_types: list[FeedEntityType],
        source: FeedSource,
        cursor_payload: dict[str, Any] | None,
    ) -> dict[str, Any]:
        visibility_filters: list[dict[str, Any]] = []

        if "news" in selected_types and source == "global":
            visibility_filters.append(
                {
                    "type": "news",
                    "visibility.scope": "global",
                }
            )

        if "news" in selected_types and source == "users":
            visibility_filters.append(
                {
                    "type": "news",
                    "visibility.scope": "global",
                    "container.type": "user",
                    "container.id": {"$in": [current_user_id, *followed_user_ids]},
                }
            )

        if "news" in selected_types and source == "forums":
            visibility_filters.append(
                {
                    "type": "news",
                    "visibility.scope": "global",
                    "container.type": "forum",
                    "container.id": {"$in": joined_forum_ids},
                }
            )

        if "opinion" in selected_types:
            if source in {"global", "users"}:
                visibility_filters.append(
                    {
                        "type": "opinion",
                        "visibility.scope": "followers",
                        "container.type": "user",
                        "$or": [
                            {"authorId": current_user_id},
                            {"authorId": {"$in": followed_user_ids}},
                        ],
                    }
                )
            if source == "global":
                visibility_filters.append(
                    {
                        "type": "opinion",
                        "visibility.scope": "forum",
                        "$or": [
                            {"authorId": current_user_id},
                            {"container.id": {"$in": joined_forum_ids}},
                        ],
                    }
                )
            if source == "forums":
                visibility_filters.append(
                    {
                        "type": "opinion",
                        "visibility.scope": "forum",
                        "container.type": "forum",
                        "container.id": {"$in": joined_forum_ids},
                    }
                )

        query: dict[str, Any] = {
            "status": "published",
            "$or": visibility_filters or [{"_id": {"$exists": False}}],
        }

        self._apply_cursor_filter(query=query, cursor_payload=cursor_payload)

        return query

    def _build_container_feed_query(
        self,
        *,
        container_type: str,
        container_id: str,
        selected_types: list[FeedEntityType],
        cursor_payload: dict[str, Any] | None,
    ) -> dict[str, Any]:
        query: dict[str, Any] = {
            "status": "published",
            "container.type": container_type,
            "container.id": {"$in": self.feed_repository.id_variants(container_id)},
            "type": {"$in": selected_types},
        }

        self._apply_cursor_filter(query=query, cursor_payload=cursor_payload)

        return query

    def _matches_home_visibility(
        self,
        *,
        document: dict[str, Any],
        current_user_id: str,
        followed_user_ids: list[str],
        joined_forum_ids: list[str],
        source: FeedSource,
    ) -> bool:
        visibility_scope = (document.get("visibility") or {}).get("scope")
        container = document.get("container") or {}

        if document.get("type") == "news" and visibility_scope == "global":
            if source == "global":
                return True
            if source == "users":
                return (
                    container.get("type") == "user"
                    and str(container.get("id")) in {current_user_id, *followed_user_ids}
                )
            if source == "forums":
                return (
                    container.get("type") == "forum"
                    and str(container.get("id")) in joined_forum_ids
                )
        if document.get("authorId") == current_user_id and source != "forums":
            return True
        if visibility_scope == "followers":
            return str(document.get("authorId")) in followed_user_ids
        if visibility_scope == "forum":
            return str(container.get("id")) in joined_forum_ids

        return False

    async def _build_feed_response(
        self,
        *,
        documents: list[dict[str, Any]],
        has_more: bool,
        limit: int,
        source: FeedSource,
        selected_types: list[FeedEntityType],
    ) -> FeedResponse:
        items = [
            await self._build_feed_item(document, include_all_pages=False)
            for document in documents
        ]
        next_cursor = None

        if has_more and items:
            last_item = items[-1]
            next_cursor = encode_feed_cursor(
                published_at=last_item.publishedAt,
                entity_id=last_item.entityId,
                entity_type=last_item.entityType,
            )

        return FeedResponse(
            items=items,
            nextCursor=next_cursor,
            hasMore=has_more,
            limit=limit,
            source=source,
            types=selected_types,
        )

    async def _build_feed_detail_response(
        self,
        document: dict[str, Any],
    ) -> FeedDetailResponse:
        """Build a detail response with all pages and a parent-comment preview."""
        parent_comments = await self.feed_comments_repository.find_parent_comments(
            feed_id=str(document["_id"]),
            limit=PARENT_COMMENTS_PREVIEW_LIMIT + 1,
        )
        page_comments = parent_comments[:PARENT_COMMENTS_PREVIEW_LIMIT]

        return FeedDetailResponse(
            item=await self._build_feed_item(document, include_all_pages=True),
            parentComments=[
                self._build_comment_response(comment)
                for comment in page_comments
            ],
            parentCommentsLimit=PARENT_COMMENTS_PREVIEW_LIMIT,
            parentCommentsNextCursor=self._build_comment_next_cursor(
                page_comments
            )
            if len(parent_comments) > PARENT_COMMENTS_PREVIEW_LIMIT
            else None,
            hasMoreParentComments=len(parent_comments) > PARENT_COMMENTS_PREVIEW_LIMIT,
        )

    def _build_comments_page_response(
        self,
        *,
        comments: list[dict[str, Any]],
        limit: int,
        parent_comment: str | None,
    ) -> FeedCommentsPageResponse:
        page_comments = comments[:limit]
        has_more = len(comments) > limit

        return FeedCommentsPageResponse(
            items=[self._build_comment_response(comment) for comment in page_comments],
            nextCursor=self._build_comment_next_cursor(page_comments)
            if has_more
            else None,
            hasMore=has_more,
            limit=limit,
            parentComment=parent_comment,
        )

    @classmethod
    def _build_comment_next_cursor(
        cls,
        comments: list[dict[str, Any]],
    ) -> str | None:
        if not comments:
            return None

        last_comment = cls._to_jsonable(comments[-1])
        return encode_comment_cursor(
            created_at=last_comment["createdAt"],
            comment_id=str(last_comment["_id"]),
        )

    async def _build_feed_item(
        self,
        document: dict[str, Any],
        *,
        include_all_pages: bool,
    ) -> FeedItem:
        author_id = str(document.get("authorId"))
        container = document.get("container") or {}
        forum_id = str(container.get("id")) if container.get("type") == "forum" else None
        users_by_id = await self.feed_repository.find_users_by_ids({author_id})
        forums_by_id = (
            await self.feed_repository.find_forums_by_ids({forum_id})
            if forum_id
            else {}
        )

        return build_feed_item(
            entity_type=document["type"],
            document=document,
            author_doc=users_by_id.get(author_id),
            forum_doc=forums_by_id.get(forum_id) if forum_id else None,
            include_all_pages=include_all_pages,
        )

    @classmethod
    def _build_comment_response(cls, document: dict[str, Any]) -> FeedComment:
        jsonable_document = cls._to_jsonable(document)

        return FeedComment.model_validate(
            {
                "_id": str(jsonable_document["_id"]),
                "feedId": str(jsonable_document["feedId"]),
                "authorId": str(jsonable_document["authorId"]),
                "parentComment": (
                    str(jsonable_document["parentComment"])
                    if jsonable_document.get("parentComment") is not None
                    else None
                ),
                "text": str(jsonable_document.get("text") or ""),
                "attachments": jsonable_document.get(
                    "attachments",
                    {"links": [], "media": []},
                ),
                "likes": int(jsonable_document.get("likes", 0)),
                "dislikes": int(jsonable_document.get("dislikes", 0)),
                "intent": jsonable_document.get("intent"),
                "isVerified": jsonable_document.get("isVerified"),
                "mode": jsonable_document.get("mode"),
                "positionId": jsonable_document.get("positionId"),
                "createdAt": jsonable_document["createdAt"],
                "updatedAt": jsonable_document["updatedAt"],
            }
        )
        
    @classmethod
    def _to_jsonable(cls, value: Any) -> Any:
        if isinstance(value, ObjectId):
            return str(value)

        if isinstance(value, datetime):
            return value.isoformat()

        if isinstance(value, date):
            return value.isoformat()

        if isinstance(value, list):
            return [cls._to_jsonable(item) for item in value]

        if isinstance(value, dict):
            return {
                str(key): cls._to_jsonable(inner_value)
                for key, inner_value in value.items()
            }

        return value

    @staticmethod
    def _merge_feed_documents(documents: list[dict[str, Any]]) -> list[dict[str, Any]]:
        documents_by_id: dict[str, dict[str, Any]] = {}

        for document in documents:
            documents_by_id[str(document["_id"])] = document

        return sorted(
            documents_by_id.values(),
            key=lambda document: (
                str(document.get("publishedAt") or ""),
                str(document.get("_id") or ""),
            ),
            reverse=True,
        )

    @staticmethod
    def _apply_cursor_filter(
        *,
        query: dict[str, Any],
        cursor_payload: dict[str, Any] | None,
    ) -> None:
        if cursor_payload is None:
            return

        published_at = FeedService._parse_cursor_datetime(cursor_payload["publishedAt"])
        entity_id = cursor_payload["_id"]

        if published_at is None:
            return

        query["$and"] = [
            *query.get("$and", []),
            {
                "$or": [
                    {"publishedAt": {"$lt": published_at}},
                    {
                        "publishedAt": published_at,
                        "_id": {"$lt": entity_id},
                    },
                ]
            },
        ]

    @staticmethod
    def _decode_cursor(cursor: str | None) -> dict[str, Any] | None:
        if cursor is None:
            return None

        try:
            return decode_feed_cursor(cursor)
        except InvalidFeedCursorError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid cursor.",
            ) from exc

    @staticmethod
    def _decode_comment_cursor(cursor: str | None) -> dict[str, Any] | None:
        if cursor is None:
            return None

        try:
            return decode_comment_cursor(cursor)
        except InvalidFeedCursorError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid cursor.",
            ) from exc

    @staticmethod
    def _parse_cursor_datetime(value: str) -> datetime | None:
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None

    @staticmethod
    def _generate_feed_id() -> str:
        return "".join(secrets.choice(feed_id_ALPHABET) for _ in range(feed_id_LENGTH))

    @staticmethod
    def _bad_feed_request(detail: str) -> HTTPException:
        return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)
