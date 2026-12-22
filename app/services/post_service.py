"""Business rules for unified post creation, lookup, and listing."""

from __future__ import annotations

import asyncio
import hashlib
import re
import secrets
import string
from datetime import UTC, date, datetime
from typing import Any

from bson import ObjectId
from fastapi import HTTPException, status
from pymongo.errors import DuplicateKeyError

from app.core.tuning import (
    FOCUSED_REPLIES_LIMIT,
    MAX_THREAD_DEPTH,
    PARENT_COMMENTS_PREVIEW_LIMIT,
    REPLIES_PREVIEW_LIMIT,
    TOPIC_FILL_POOL_SIZE,
    TOPIC_KEYWORD_MIN_LENGTH,
    TOPIC_MAX_KEYWORDS,
)
from app.mappers.post_mapper import _build_author_summary, build_post_item
from app.models.post import (
    PostComment,
    PostCommentsPageResponse,
    PostCreateRequest,
    PostDetailResponse,
    PostEntityType,
    PostItem,
    PostResponse,
    PostRouteScope,
    PostSource,
)
from app.repositories.post_comments_repository import PostCommentsRepository
from app.repositories.post_interactions_repository import PostInteractionsRepository
from app.repositories.post_repository import PostRepository
from app.repositories.subscriptions_repository import SubscriptionsRepository
from app.utils.normalization import normalize_handle
from app.utils.post_cursor import (
    InvalidPostCursorError,
    decode_comment_cursor,
    decode_post_cursor,
    encode_comment_cursor,
    encode_post_cursor,
)

post_id_ALPHABET = string.ascii_letters + string.digits
post_id_LENGTH = 8
MAX_post_id_ATTEMPTS = 8


class PostService:
    """Coordinate post validation, authorization, and response hydration."""

    def __init__(
        self,
        *,
        post_repository: PostRepository,
        post_comments_repository: PostCommentsRepository,
        subscriptions_repository: SubscriptionsRepository,
        post_interactions_repository: PostInteractionsRepository,
    ) -> None:
        self.post_repository = post_repository
        self.post_comments_repository = post_comments_repository
        self.subscriptions_repository = subscriptions_repository
        self.post_interactions_repository = post_interactions_repository

    async def create_post(
        self,
        *,
        current_user: dict[str, Any],
        payload: PostCreateRequest,
    ) -> PostDetailResponse:
        """Create a published post document after enforcing model invariants."""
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

        # A new publicId can resolve a collision on the unique container/type
        # route index; the rest of the post document stays unchanged per attempt.
        for _ in range(MAX_post_id_ATTEMPTS):
            document = {
                **base_document,
                "publicId": self._generate_post_id(),
            }

            try:
                stored_document = await self.post_repository.insert_post(document)
            except DuplicateKeyError:
                continue

            return PostDetailResponse(
                item=await self._build_post_item(
                    stored_document,
                    include_all_pages=True,
                )
            )

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Could not generate a unique public post id.",
        )

    async def get_post(
        self,
        *,
        current_user: dict[str, Any],
        source: PostSource,
        types: list[PostEntityType] | None,
        limit: int,
        cursor: str | None,
    ) -> PostResponse:
        """Return a home post page with global news and permitted opinions."""
        selected_types = types or ["news", "opinion"]
        cursor_payload = self._decode_cursor(cursor)
        current_user_id = str(current_user["_id"])
        followed_user_ids = await self.subscriptions_repository.find_followed_user_ids(
            current_user_id
        )
        joined_forum_ids = await self.subscriptions_repository.find_joined_forum_ids(
            current_user_id
        )
        query = self._build_home_post_query(
            current_user_id=current_user_id,
            followed_user_ids=followed_user_ids,
            joined_forum_ids=joined_forum_ids,
            selected_types=selected_types,
            source=source,
            cursor_payload=cursor_payload,
        )
        documents = await self.post_repository.find_posts(
            query=query,
            limit=limit + 1,
        )

        repost_documents = await self._find_visible_reposted_posts(
            current_user_id=current_user_id,
            followed_user_ids=followed_user_ids,
            joined_forum_ids=joined_forum_ids,
            selected_types=selected_types,
            source=source,
            limit=limit + 1,
            cursor_payload=cursor_payload,
        )
        merged_documents = self._merge_post_documents(documents + repost_documents)
        page_documents = merged_documents[:limit]

        return await self._build_post_response(
            documents=page_documents,
            has_more=len(merged_documents) > limit,
            limit=limit,
            source=source,
            selected_types=selected_types,
        )

    async def get_public_detail(
        self,
        *,
        scope: PostRouteScope,
        handle_id: str,
        post_type: PostEntityType,
        post_id: str,
        current_user: dict[str, Any] | None,
    ) -> PostDetailResponse:
        """Resolve a public post route and authorize access to the post."""
        document = await self._resolve_public_post_document(
            scope=scope,
            handle_id=handle_id,
            post_type=post_type,
            post_id=post_id,
            current_user=current_user,
        )

        return await self._build_post_detail_response(document)

    async def list_parent_comments(
        self,
        *,
        scope: PostRouteScope,
        handle_id: str,
        post_type: PostEntityType,
        post_id: str,
        current_user: dict[str, Any] | None,
        limit: int,
        cursor: str | None,
    ) -> PostCommentsPageResponse:
        """Return one page of parent comments for a public post route."""
        document = await self._resolve_public_post_document(
            scope=scope,
            handle_id=handle_id,
            post_type=post_type,
            post_id=post_id,
            current_user=current_user,
        )
        cursor_payload = self._decode_comment_cursor(cursor)
        comments = await self.post_comments_repository.find_parent_comments(
            post_id=str(document["_id"]),
            limit=limit + 1,
            cursor_payload=cursor_payload,
        )

        return await self._build_comments_page_response(
            comments=comments,
            limit=limit,
            parent_comment=None,
            post_id=str(document["_id"]),
        )

    async def list_comment_replies(
        self,
        *,
        scope: PostRouteScope,
        handle_id: str,
        post_type: PostEntityType,
        post_id: str,
        comment_id: str,
        current_user: dict[str, Any] | None,
        limit: int,
        cursor: str | None,
    ) -> PostCommentsPageResponse:
        """Return one page of replies for a parent comment in a public post route."""
        document = await self._resolve_public_post_document(
            scope=scope,
            handle_id=handle_id,
            post_type=post_type,
            post_id=post_id,
            current_user=current_user,
        )
        parent_comment = await self.post_comments_repository.find_comment_by_id(
            post_id=str(document["_id"]),
            comment_id=comment_id,
        )

        if parent_comment is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Comment not found.",
            )

        cursor_payload = self._decode_comment_cursor(cursor)
        replies = await self.post_comments_repository.find_replies(
            post_id=str(document["_id"]),
            parent_comment=comment_id,
            limit=limit + 1,
            cursor_payload=cursor_payload,
        )

        return await self._build_comments_page_response(
            comments=replies,
            limit=limit,
            parent_comment=comment_id,
        )

    async def get_comment_thread(
        self,
        *,
        scope: PostRouteScope,
        handle_id: str,
        post_type: PostEntityType,
        post_id: str,
        comment_id: str,
        reply_id: str | None,
        current_user: dict[str, Any] | None,
    ) -> PostComment:
        """Return one parent comment with its replies, optionally up to a reply.

        Clients use this to open a comment that is not in a loaded page, for
        example from a notification. `comment_id` may also be a reply id, in
        which case its parent thread is returned focused on that reply. When the
        focused reply is among the first `FOCUSED_REPLIES_LIMIT` replies, every
        reply up to it is included, so `repliesNextCursor` keeps paginating the
        rest. Otherwise the regular reply preview is returned.
        """
        document = await self._resolve_public_post_document(
            scope=scope,
            handle_id=handle_id,
            post_type=post_type,
            post_id=post_id,
            current_user=current_user,
        )
        internal_post_id = str(document["_id"])
        comment = await self.post_comments_repository.find_comment_by_id(
            post_id=internal_post_id,
            comment_id=comment_id,
        )
        focus_reply_id = reply_id

        # Climb to the thread root: a target may be a reply, or a reply to a
        # reply. The nesting is shallow, so the loop is bounded defensively.
        for _ in range(MAX_THREAD_DEPTH):
            if comment is None or comment.get("parentComment") is None:
                break
            focus_reply_id = str(comment["_id"])
            comment = await self.post_comments_repository.find_comment_by_id(
                post_id=internal_post_id,
                comment_id=str(comment["parentComment"]),
            )

        if comment is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Comment not found.",
            )

        replies = await self.post_comments_repository.find_replies(
            post_id=internal_post_id,
            parent_comment=str(comment["_id"]),
            limit=FOCUSED_REPLIES_LIMIT + 1,
        )
        visible = replies[:REPLIES_PREVIEW_LIMIT]

        if focus_reply_id is not None:
            position = next(
                (
                    index
                    for index, reply in enumerate(replies)
                    if str(reply["_id"]) == str(focus_reply_id)
                ),
                None,
            )

            if position is not None and position >= REPLIES_PREVIEW_LIMIT:
                visible = replies[: position + 1]

        has_more = len(replies) > len(visible)
        replies_count = await self.post_comments_repository.count_replies(
            post_id=internal_post_id,
            parent_comment=str(comment["_id"]),
        )
        authors_by_id = await self._hydrate_comment_authors(
            self.post_repository,
            [comment, *visible],
        )

        def build(item: dict[str, Any], **extra: Any) -> PostComment:
            return self._build_comment_response(
                item,
                author_doc=authors_by_id.get(str(item.get("authorId"))),
                **extra,
            )

        return build(
            comment,
            replies=[build(reply) for reply in visible],
            replies_limit=max(REPLIES_PREVIEW_LIMIT, len(visible)),
            replies_count=replies_count,
            replies_next_cursor=(
                self._build_comment_next_cursor(visible) if has_more else None
            ),
            has_more_replies=has_more,
        )

    async def list_user_posts(
        self,
        *,
        user_id: str,
        current_user: dict[str, Any] | None,
        types: list[PostEntityType] | None,
        limit: int,
        cursor: str | None,
    ) -> PostResponse:
        """List visible posts in a user's profile container, by user id or handle."""
        user = await self.post_repository.find_user_by_id(user_id)

        if user is None:
            user = await self.post_repository.find_user_by_handle(
                normalize_handle(user_id)
            )

        if user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found.",
            )

        return await self._list_container_posts(
            container_type="user",
            container_id=str(user["_id"]),
            current_user=current_user,
            types=types,
            limit=limit,
            cursor=cursor,
            source="users",
        )

    async def list_forum_posts(
        self,
        *,
        forum_id: str,
        current_user: dict[str, Any] | None,
        types: list[PostEntityType] | None,
        limit: int,
        cursor: str | None,
    ) -> PostResponse:
        """List visible posts in a forum container, by forum id or route slug."""
        forum = await self.post_repository.find_forum_by_id(forum_id)

        if forum is None:
            forum = await self.post_repository.find_forum_by_forum_id(forum_id)

        if forum is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Forum not found.",
            )

        return await self._list_container_posts(
            container_type="forum",
            container_id=str(forum["_id"]),
            current_user=current_user,
            types=types,
            limit=limit,
            cursor=cursor,
            source="forums",
        )

    async def search_news(
        self,
        *,
        query: str,
        current_user: dict[str, Any],
        limit: int,
        cursor: str | None,
    ) -> PostResponse:
        """Search published global news by text, newest first.

        Only news with global visibility whose owner is active are returned,
        the same rules as the global feed plus the active-owner check.
        """
        needle = query.strip()
        cursor_payload = self._decode_cursor(cursor)

        if not needle:
            return await self._build_post_response(
                documents=[],
                has_more=False,
                limit=limit,
                source="global",
                selected_types=["news"],
            )

        search_query: dict[str, Any] = {
            "type": "news",
            "status": "published",
            "visibility.scope": "global",
            "container.type": {"$ne": "forum"},
            "text": {"$regex": re.escape(needle), "$options": "i"},
        }
        self._apply_cursor_filter(query=search_query, cursor_payload=cursor_payload)
        documents = await self.post_repository.find_posts(
            query=search_query,
            limit=limit + 1,
        )
        active_author_ids = await self.post_repository.find_active_user_ids(
            {str(document.get("authorId")) for document in documents}
        )
        visible_documents = []

        # MongoDB filters the post fields, but active-account state lives in
        # users; discard those candidates before deriving the page envelope.
        for document in documents:
            if str(document.get("authorId")) not in active_author_ids:
                continue

            if await self._can_view_post(document, current_user):
                visible_documents.append(document)

        return await self._build_post_response(
            documents=visible_documents[:limit],
            has_more=len(visible_documents) > limit,
            limit=limit,
            source="global",
            selected_types=["news"],
        )

    async def list_topic_posts(
        self,
        *,
        topic: str,
        seed: str,
        pinned_post_ids: list[str],
        current_user: dict[str, Any],
        limit: int,
        cursor: str | None = None,
    ) -> PostResponse:
        """Return public news to show under a trend (temporary algorithm).

        The selection is deterministic for a trend, so pagination is an offset:
        `cursor` is the number of posts already returned, and `nextCursor` is the
        offset of the following page. One extra post is selected to know whether
        another page exists.

        Trends do not store their posts yet (they will be AI-generated), so a
        trend detail must never be empty. Order of preference:

        1. posts explicitly attached to the trend (`pinned_post_ids`);
        2. posts whose text mentions any keyword of the topic;
        3. filler: the most recent public news, rotated by a hash of `seed`, so
           every trend shows a different (but stable) set of posts.

        Only global news outside forums with an active author are returned.
        When trends get real associations, only steps 2 and 3 need replacing.
        """
        skip = self._parse_offset_cursor(cursor)
        target = skip + limit + 1
        base_filter: dict[str, Any] = {
            "type": "news",
            "status": "published",
            "visibility.scope": "global",
            "container.type": {"$ne": "forum"},
        }
        selected: list[dict[str, Any]] = []
        seen: set[str] = set()

        async def add_visible(documents: list[dict[str, Any]]) -> None:
            active_author_ids = await self.post_repository.find_active_user_ids(
                {str(document.get("authorId")) for document in documents}
            )

            for document in documents:
                if len(selected) >= target:
                    return

                document_id = str(document["_id"])

                if document_id in seen:
                    continue
                if str(document.get("authorId")) not in active_author_ids:
                    continue
                if not await self._can_view_post(document, current_user):
                    continue

                seen.add(document_id)
                selected.append(document)

        if pinned_post_ids:
            id_variants: list[Any] = []

            for post_id in pinned_post_ids:
                id_variants.extend(self.post_repository.id_variants(post_id))

            await add_visible(
                await self.post_repository.find_posts(
                    query={**base_filter, "_id": {"$in": id_variants}},
                    limit=target,
                )
            )

        keywords = self._topic_keywords(topic)

        if keywords and len(selected) < target:
            pattern = "|".join(re.escape(keyword) for keyword in keywords)
            await add_visible(
                await self.post_repository.find_posts(
                    query={
                        **base_filter,
                        "text": {"$regex": pattern, "$options": "i"},
                    },
                    limit=target * 2,
                )
            )

        if len(selected) < target:
            pool = [
                document
                for document in await self.post_repository.find_posts(
                    query=base_filter,
                    limit=TOPIC_FILL_POOL_SIZE,
                )
                if str(document["_id"]) not in seen
            ]

            if pool:
                offset = int(hashlib.sha1(seed.encode()).hexdigest()[:8], 16) % len(pool)
                pool = pool[offset:] + pool[:offset]

            await add_visible(pool)

        has_more = len(selected) > skip + limit
        response = await self._build_post_response(
            documents=selected[skip : skip + limit],
            has_more=has_more,
            limit=limit,
            source="global",
            selected_types=["news"],
        )
        # The topic selection is not ordered by date, so the cursor is an offset.
        response.nextCursor = str(skip + limit) if has_more else None
        return response

    @staticmethod
    def _parse_offset_cursor(cursor: str | None) -> int:
        """Decode an offset cursor produced by `list_topic_posts`."""
        if not cursor:
            return 0

        if not cursor.isdigit():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid cursor.",
            )

        # Cap the offset so a crafted cursor cannot force huge queries.
        return min(int(cursor), 1000)

    @staticmethod
    def _topic_keywords(topic: str) -> list[str]:
        """Return the distinct, lowercase words of a topic worth matching."""
        keywords: list[str] = []

        for word in re.findall(r"\w+", topic.lower()):
            if len(word) >= TOPIC_KEYWORD_MIN_LENGTH and word not in keywords:
                keywords.append(word)

        return keywords[:TOPIC_MAX_KEYWORDS]

    async def get_visible_post_items(
        self,
        *,
        post_ids: list[str],
        current_user: dict[str, Any],
    ) -> dict[str, PostItem]:
        """Return published post items the user may see, keyed by post id.

        Posts that do not exist, are not published, belong to an inactive
        owner or are not visible to the user are left out of the result.
        """
        documents_by_id = await self.post_repository.find_posts_by_ids(post_ids)
        active_author_ids = await self.post_repository.find_active_user_ids(
            {str(document.get("authorId")) for document in documents_by_id.values()}
        )
        items: dict[str, PostItem] = {}

        for post_id, document in documents_by_id.items():
            if str(document.get("authorId")) not in active_author_ids:
                continue

            if not await self._can_view_post(document, current_user):
                continue

            items[post_id] = await self._build_post_item(
                document,
                include_all_pages=False,
            )

        return items

    async def _list_container_posts(
        self,
        *,
        container_type: str,
        container_id: str,
        current_user: dict[str, Any] | None,
        types: list[PostEntityType] | None,
        limit: int,
        cursor: str | None,
        source: PostSource,
    ) -> PostResponse:
        selected_types = types or ["news", "opinion"]
        cursor_payload = self._decode_cursor(cursor)
        query = self._build_container_post_query(
            container_type=container_type,
            container_id=container_id,
            selected_types=selected_types,
            cursor_payload=cursor_payload,
        )
        documents = await self.post_repository.find_posts(query=query, limit=limit + 1)
        visible_documents = []

        for document in documents:
            if await self._can_view_post(document, current_user):
                visible_documents.append(document)

        page_documents = visible_documents[:limit]

        return await self._build_post_response(
            documents=page_documents,
            has_more=len(visible_documents) > limit,
            limit=limit,
            source=source,
            selected_types=selected_types,
        )

    def _validate_create_payload(
        self,
        *,
        payload: PostCreateRequest,
        author_id: str,
    ) -> None:
        """Validate type, container, visibility, and subtype data invariants."""
        visibility_scope = payload.visibility.scope

        if payload.type == "news":
            if visibility_scope != "global":
                raise self._bad_post_request("News posts must be globally visible.")
            if payload.newsData is None:
                raise self._bad_post_request("News posts require newsData.")
            if payload.opinionData is not None:
                raise self._bad_post_request("News posts cannot include opinionData.")
            return

        if visibility_scope == "global":
            raise self._bad_post_request(
                "Opinion posts can only use followers or forum visibility."
            )
        if payload.opinionData is None:
            raise self._bad_post_request("Opinion posts require opinionData.")
        if payload.newsData is not None:
            raise self._bad_post_request("Opinion posts cannot include newsData.")
        if visibility_scope == "followers" and payload.container.type != "user":
            raise self._bad_post_request(
                "Follower-visible opinions must belong to a user container."
            )
        if visibility_scope == "forum" and payload.container.type != "forum":
            raise self._bad_post_request(
                "Forum-visible opinions must belong to a forum container."
            )
        if payload.container.type == "user" and str(payload.container.id) != author_id:
            raise self._bad_post_request(
                "User-container posts must belong to the authenticated user."
            )

    async def _ensure_container_exists(
        self,
        *,
        container_type: str,
        container_id: str,
    ) -> None:
        if container_type == "user":
            owner = await self.post_repository.find_user_by_id(container_id)
            detail = "User container not found."
        else:
            owner = await self.post_repository.find_forum_by_id(container_id)
            detail = "Forum container not found."

        if owner is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)

    async def _resolve_owner(
        self,
        *,
        scope: PostRouteScope,
        handle_id: str,
    ) -> dict[str, Any]:
        if scope == "u":
            owner = await self.post_repository.find_user_by_handle(
                normalize_handle(handle_id)
            )
            detail = "User not found."
        else:
            owner = await self.post_repository.find_forum_by_forum_id(handle_id)
            detail = "Forum not found."

        if owner is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)

        return owner

    async def _resolve_public_post_document(
        self,
        *,
        scope: PostRouteScope,
        handle_id: str,
        post_type: PostEntityType,
        post_id: str,
        current_user: dict[str, Any] | None,
    ) -> dict[str, Any]:
        """Resolve a public post route and enforce visibility rules."""
        owner = await self._resolve_owner(scope=scope, handle_id=handle_id)
        container_type = self.post_repository.owner_type_from_scope(scope)
        document = await self.post_repository.find_by_public_route(
            container_type=container_type,
            container_id=str(owner["_id"]),
            post_type=post_type,
            post_id=post_id,
        )

        if document is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Post not found.",
            )

        if not await self._can_view_post(document, current_user):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot view this post.",
            )

        return document

    async def _can_view_post(
        self,
        document: dict[str, Any],
        current_user: dict[str, Any] | None,
    ) -> bool:
        visibility = document.get("visibility") or {}
        visibility_scope = visibility.get("scope")
        post_type = document.get("type")

        if visibility_scope == "global":
            # Global news is public; every other scope requires an authenticated viewer.
            return post_type == "news"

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

    async def _find_visible_reposted_posts(
        self,
        *,
        current_user_id: str,
        followed_user_ids: list[str],
        joined_forum_ids: list[str],
        selected_types: list[PostEntityType],
        source: PostSource,
        limit: int,
        cursor_payload: dict[str, Any] | None,
    ) -> list[dict[str, Any]]:
        if source == "forums":
            return []

        reposts = await self.post_interactions_repository.find_active_reposts_by_user_ids(
            [current_user_id, *followed_user_ids],
            limit=limit,
            cursor_payload=cursor_payload,
        )
        posts_by_id = await self.post_repository.find_posts_by_ids(
            [str(repost["postId"]) for repost in reposts]
        )
        visible_documents = []

        # Reposts are fetched separately from the feed query, so apply the same
        # visibility rules before merging them into the response page.
        for repost in reposts:
            document = posts_by_id.get(str(repost["postId"]))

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

    def _build_home_post_query(
        self,
        *,
        current_user_id: str,
        followed_user_ids: list[str],
        joined_forum_ids: list[str],
        selected_types: list[PostEntityType],
        source: PostSource,
        cursor_payload: dict[str, Any] | None,
    ) -> dict[str, Any]:
        visibility_filters: list[dict[str, Any]] = []

        if "news" in selected_types and source == "global":
            # Forum posts are exclusive: they only appear in the forum detail
            # and in the forums feed of members, never in the global feed.
            visibility_filters.append(
                {
                    "type": "news",
                    "visibility.scope": "global",
                    "container.type": {"$ne": "forum"},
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

        # Opinion visibility depends on both its scope and its owner/container;
        # keep each source's rules explicit rather than widening a shared filter.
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
            # Keep an empty type/source selection from becoming an unrestricted query.
            "$or": visibility_filters or [{"_id": {"$exists": False}}],
        }

        self._apply_cursor_filter(query=query, cursor_payload=cursor_payload)

        return query

    def _build_container_post_query(
        self,
        *,
        container_type: str,
        container_id: str,
        selected_types: list[PostEntityType],
        cursor_payload: dict[str, Any] | None,
    ) -> dict[str, Any]:
        query: dict[str, Any] = {
            "status": "published",
            "container.type": container_type,
            "container.id": {"$in": self.post_repository.id_variants(container_id)},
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
        source: PostSource,
    ) -> bool:
        visibility_scope = (document.get("visibility") or {}).get("scope")
        container = document.get("container") or {}

        if document.get("type") == "news" and visibility_scope == "global":
            if source == "global":
                return container.get("type") != "forum"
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
            # Match the feed query: authors retain access to their own scoped
            # posts outside the forum-only source.
            return True
        if visibility_scope == "followers":
            return str(document.get("authorId")) in followed_user_ids
        if visibility_scope == "forum":
            return str(container.get("id")) in joined_forum_ids

        return False

    async def _build_post_response(
        self,
        *,
        documents: list[dict[str, Any]],
        has_more: bool,
        limit: int,
        source: PostSource,
        selected_types: list[PostEntityType],
    ) -> PostResponse:
        items = [
            await self._build_post_item(document, include_all_pages=False)
            for document in documents
        ]
        next_cursor = None

        if has_more and items:
            last_item = items[-1]
            next_cursor = encode_post_cursor(
                published_at=last_item.publishedAt,
                entity_id=last_item.entityId,
                entity_type=last_item.entityType,
            )

        return PostResponse(
            items=items,
            nextCursor=next_cursor,
            hasMore=has_more,
            limit=limit,
            source=source,
            types=selected_types,
        )

    async def _build_post_detail_response(
        self,
        document: dict[str, Any],
    ) -> PostDetailResponse:
        """Build a detail response with all pages and a parent-comment preview."""
        parent_comments = await self.post_comments_repository.find_parent_comments(
            post_id=str(document["_id"]),
            limit=PARENT_COMMENTS_PREVIEW_LIMIT + 1,
        )
        page_comments = parent_comments[:PARENT_COMMENTS_PREVIEW_LIMIT]

        return PostDetailResponse(
            item=await self._build_post_item(document, include_all_pages=True),
            parentComments=await self._build_parent_comment_responses(
                post_id=str(document["_id"]),
                parent_comments=page_comments,
            ),
            parentCommentsLimit=PARENT_COMMENTS_PREVIEW_LIMIT,
            parentCommentsNextCursor=self._build_comment_next_cursor(
                page_comments
            )
            if len(parent_comments) > PARENT_COMMENTS_PREVIEW_LIMIT
            else None,
            hasMoreParentComments=len(parent_comments) > PARENT_COMMENTS_PREVIEW_LIMIT,
        )

    async def _build_comments_page_response(
        self,
        *,
        comments: list[dict[str, Any]],
        limit: int,
        parent_comment: str | None,
        post_id: str | None = None,
    ) -> PostCommentsPageResponse:
        page_comments = comments[:limit]
        has_more = len(comments) > limit

        if parent_comment is None and post_id is not None:
            # Top-level pages carry a reply preview for every comment.
            items = await self._build_parent_comment_responses(
                post_id=post_id,
                parent_comments=page_comments,
            )
        else:
            authors_by_id = await self._hydrate_comment_authors(
                self.post_repository,
                page_comments,
            )
            items = [
                self._build_comment_response(
                    comment,
                    author_doc=authors_by_id.get(str(comment.get("authorId"))),
                )
                for comment in page_comments
            ]

        return PostCommentsPageResponse(
            items=items,
            nextCursor=self._build_comment_next_cursor(page_comments)
            if has_more
            else None,
            hasMore=has_more,
            limit=limit,
            parentComment=parent_comment,
        )

    async def _build_parent_comment_responses(
        self,
        *,
        post_id: str,
        parent_comments: list[dict[str, Any]],
    ) -> list[PostComment]:
        """Build top-level comments, each with its first replies attached.

        Without this the client would only learn about replies after opening a
        single comment thread, so sub-comments never showed in the comment list.
        """
        reply_pages, reply_counts = await asyncio.gather(
            asyncio.gather(
                *[
                    self.post_comments_repository.find_replies(
                        post_id=post_id,
                        parent_comment=str(parent["_id"]),
                        limit=REPLIES_PREVIEW_LIMIT + 1,
                    )
                    for parent in parent_comments
                ]
            ),
            asyncio.gather(
                *[
                    self.post_comments_repository.count_replies(
                        post_id=post_id,
                        parent_comment=str(parent["_id"]),
                    )
                    for parent in parent_comments
                ]
            ),
        )
        all_comments = [
            *parent_comments,
            *[reply for page in reply_pages for reply in page[:REPLIES_PREVIEW_LIMIT]],
        ]
        authors_by_id = await self._hydrate_comment_authors(
            self.post_repository,
            all_comments,
        )

        def build(document: dict[str, Any], **extra: Any) -> PostComment:
            return self._build_comment_response(
                document,
                author_doc=authors_by_id.get(str(document.get("authorId"))),
                **extra,
            )

        responses: list[PostComment] = []

        for parent, page, replies_count in zip(
            parent_comments, reply_pages, reply_counts, strict=True
        ):
            visible = page[:REPLIES_PREVIEW_LIMIT]
            has_more = len(page) > REPLIES_PREVIEW_LIMIT
            responses.append(
                build(
                    parent,
                    replies=[build(reply) for reply in visible],
                    replies_limit=REPLIES_PREVIEW_LIMIT,
                    replies_count=replies_count,
                    replies_next_cursor=(
                        self._build_comment_next_cursor(visible) if has_more else None
                    ),
                    has_more_replies=has_more,
                )
            )

        return responses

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

    async def _build_post_item(
        self,
        document: dict[str, Any],
        *,
        include_all_pages: bool,
    ) -> PostItem:
        author_id = str(document.get("authorId"))
        container = document.get("container") or {}
        forum_id = str(container.get("id")) if container.get("type") == "forum" else None
        users_by_id = await self.post_repository.find_users_by_ids({author_id})
        forums_by_id = (
            await self.post_repository.find_forums_by_ids({forum_id})
            if forum_id
            else {}
        )

        return build_post_item(
            entity_type=document["type"],
            document=document,
            author_doc=users_by_id.get(author_id),
            forum_doc=forums_by_id.get(forum_id) if forum_id else None,
            include_all_pages=include_all_pages,
        )

    @classmethod
    async def _hydrate_comment_authors(
        cls,
        post_repository: PostRepository,
        comments: list[dict[str, Any]],
    ) -> dict[str, dict[str, Any]]:
        """Batch-load author documents for a page of comments (avoids N+1)."""
        author_ids = {str(comment.get("authorId")) for comment in comments if comment.get("authorId")}
        if not author_ids:
            return {}

        return await post_repository.find_users_by_ids(author_ids)

    @classmethod
    def _build_comment_response(
        cls,
        document: dict[str, Any],
        author_doc: dict[str, Any] | None = None,
        *,
        replies: list[PostComment] | None = None,
        replies_limit: int = 0,
        replies_count: int = 0,
        replies_next_cursor: str | None = None,
        has_more_replies: bool = False,
    ) -> PostComment:
        jsonable_document = cls._to_jsonable(document)

        return PostComment.model_validate(
            {
                "_id": str(jsonable_document["_id"]),
                "postId": str(jsonable_document["postId"]),
                "authorId": str(jsonable_document["authorId"]),
                "author": _build_author_summary(author_doc) if author_doc else None,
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
                "replies": replies or [],
                "repliesLimit": replies_limit,
                "repliesCount": replies_count,
                "repliesNextCursor": replies_next_cursor,
                "hasMoreReplies": has_more_replies,
            }
        )

    @classmethod
    def _to_jsonable(cls, value: Any) -> Any:
        if isinstance(value, ObjectId):
            return str(value)

        # datetime subclasses date, so handle it first to preserve the time component.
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
    def _merge_post_documents(documents: list[dict[str, Any]]) -> list[dict[str, Any]]:
        documents_by_id: dict[str, dict[str, Any]] = {}

        for document in documents:
            # The same post may arrive from both the ordinary feed and repost lookup.
            documents_by_id[str(document["_id"])] = document

        # _id breaks publication-time ties, matching the database's keyset order.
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

        raw_published_at = cursor_payload["publishedAt"]
        published_at = PostService._parse_cursor_datetime(raw_published_at)

        if published_at is None:
            return

        # MongoDB only compares values of the same BSON type. Documents imported
        # from JSON keep `publishedAt` and `_id` as strings, while documents
        # written by the API use dates and ObjectIds. The cursor is matched in
        # both forms so a string-typed collection still returns its next page.
        entity_id = cursor_payload["_id"]
        id_variants: list[Any] = [entity_id]
        if ObjectId.is_valid(entity_id):
            id_variants.append(ObjectId(entity_id))

        alternatives: list[dict[str, Any]] = []
        for published_at_value in (published_at, raw_published_at):
            alternatives.append({"publishedAt": {"$lt": published_at_value}})
            # Use the same descending (publishedAt, _id) pair as POST_SORT so
            # adjacent pages neither repeat nor skip posts with equal timestamps.
            alternatives.extend(
                {"publishedAt": published_at_value, "_id": {"$lt": id_value}}
                for id_value in id_variants
            )

        query["$and"] = [
            *query.get("$and", []),
            {"$or": alternatives},
        ]

    @staticmethod
    def _decode_cursor(cursor: str | None) -> dict[str, Any] | None:
        if cursor is None:
            return None

        try:
            return decode_post_cursor(cursor)
        except InvalidPostCursorError as exc:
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
        except InvalidPostCursorError as exc:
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
    def _generate_post_id() -> str:
        return "".join(secrets.choice(post_id_ALPHABET) for _ in range(post_id_LENGTH))

    @staticmethod
    def _bad_post_request(detail: str) -> HTTPException:
        return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)