"""Notification service (v0: read-only notifications with identity inline)."""

from __future__ import annotations

from typing import Any

from fastapi import HTTPException, status

from app.mappers.user_mapper import build_listed_featured_source
from app.models.notification import (
    Notification,
    NotificationResponse,
    NotificationSource,
)
from app.repositories.notifications_repository import NotificationsRepository
from app.repositories.users_repository import UsersRepository
from app.services.post_service import PostService
from app.utils.keyset_cursor import (
    InvalidKeysetCursorError,
    decode_keyset_cursor,
    encode_keyset_cursor,
)


class NotificationService:
    """List the notifications of the authenticated user."""

    def __init__(
        self,
        *,
        notifications_repository: NotificationsRepository,
        users_repository: UsersRepository,
        post_service: PostService,
    ) -> None:
        self.notifications_repository = notifications_repository
        self.users_repository = users_repository
        self.post_service = post_service

    async def list_notifications(
        self,
        *,
        current_user: dict[str, Any],
        limit: int,
        cursor: str | None,
    ) -> NotificationResponse:
        cursor_after = self._decode_cursor(cursor)
        documents = await self.notifications_repository.find_for_recipient(
            recipient_id=str(current_user["_id"]),
            cursor_after=cursor_after,
            limit=limit + 1,
        )
        has_more = len(documents) > limit
        page_documents = documents[:limit]
        actor_ids = [
            str(document["actorId"])
            for document in page_documents
            if document.get("actorId")
        ]
        post_ids = [
            str(source["postId"])
            for source in (self._source_of(document) for document in page_documents)
            if source.get("postId")
        ]
        actor_docs = await self.users_repository.find_by_ids(actor_ids)
        actors_by_id = {str(actor_doc["_id"]): actor_doc for actor_doc in actor_docs}
        posts_by_id = await self.post_service.get_visible_post_items(
            post_ids=post_ids,
            current_user=current_user,
        )
        items: list[Notification] = []

        for document in page_documents:
            source = self._source_of(document)
            actor_doc = actors_by_id.get(str(document.get("actorId")))
            post_id = source.get("postId")
            occurred_at = document.get("occurredAt")
            items.append(
                Notification.model_validate(
                    {
                        "_id": str(document["_id"]),
                        "type": str(document.get("type") or ""),
                        "eventText": str(document.get("eventText") or ""),
                        "occurredAt": str(occurred_at) if occurred_at else None,
                        "source": NotificationSource(
                            kind=str(source.get("kind") or "post"),
                            postId=str(post_id) if post_id else None,
                            commentId=self._optional_str(source.get("commentId")),
                            replyId=self._optional_str(source.get("replyId")),
                        ),
                        "actor": (
                            build_listed_featured_source(actor_doc)
                            if actor_doc
                            else None
                        ),
                        "post": posts_by_id.get(str(post_id)) if post_id else None,
                    }
                )
            )

        next_cursor = None

        if has_more and page_documents:
            last_document = page_documents[-1]
            next_cursor = encode_keyset_cursor(
                sort_key=str(last_document.get("occurredSort") or ""),
                item_id=str(last_document["_id"]),
            )

        return NotificationResponse(
            items=items,
            nextCursor=next_cursor,
            hasMore=has_more,
            limit=limit,
        )

    @staticmethod
    def _decode_cursor(cursor: str | None) -> tuple[str, str] | None:
        if cursor is None:
            return None

        try:
            return decode_keyset_cursor(cursor)
        except InvalidKeysetCursorError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid cursor.",
            ) from exc

    @staticmethod
    def _source_of(document: dict[str, Any]) -> dict[str, Any]:
        source = document.get("source")

        return source if isinstance(source, dict) else {}

    @staticmethod
    def _optional_str(value: Any) -> str | None:
        return str(value) if value else None
