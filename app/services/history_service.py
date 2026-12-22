"""History service: record views and list them newest first."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from bson import ObjectId
from fastapi import HTTPException, status

from app.models.history import HistoryCreateResponse, HistoryItem, HistoryResponse
from app.repositories.history_repository import HistoryRepository
from app.services.post_service import PostService
from app.utils.keyset_cursor import (
    InvalidKeysetCursorError,
    decode_keyset_cursor,
    encode_keyset_cursor,
)


def _to_utc_iso(value: datetime) -> str:
    """Serialize a stored (naive UTC) or aware datetime as an ISO-8601 string."""
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)

    return value.isoformat()


class HistoryService:
    """Per-user view history over visible posts."""

    def __init__(
        self,
        *,
        history_repository: HistoryRepository,
        post_service: PostService,
    ) -> None:
        self.history_repository = history_repository
        self.post_service = post_service

    async def record_view(
        self,
        *,
        current_user: dict[str, Any],
        post_id: str,
    ) -> HistoryCreateResponse:
        """Record that the user viewed a post.

        Responds 404 both when the post does not exist and when it is not
        visible to the user, so existence is not leaked.
        """
        items = await self.post_service.get_visible_post_items(
            post_ids=[post_id.strip()],
            current_user=current_user,
        )
        post_item = next(iter(items.values()), None)

        if post_item is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Post not found.",
            )

        viewed_at = datetime.now(UTC)
        await self.history_repository.upsert_view(
            user_id=str(current_user["_id"]),
            post_id=post_item.entityId,
            viewed_at=viewed_at.replace(tzinfo=None),
        )

        return HistoryCreateResponse(
            postId=post_item.entityId,
            viewedAt=_to_utc_iso(viewed_at),
        )

    async def list_history(
        self,
        *,
        current_user: dict[str, Any],
        limit: int,
        cursor: str | None,
    ) -> HistoryResponse:
        cursor_after = self._decode_cursor(cursor)
        documents = await self.history_repository.find_page(
            user_id=str(current_user["_id"]),
            cursor_after=cursor_after,
            limit=limit + 1,
        )
        has_more = len(documents) > limit
        page_documents = documents[:limit]
        # A stored view does not grant lasting access; re-check current post
        # visibility so deleted or newly private content is not returned.
        posts_by_id = await self.post_service.get_visible_post_items(
            post_ids=[str(document["postId"]) for document in page_documents],
            current_user=current_user,
        )
        items = [
            HistoryItem.model_validate(
                {
                    "_id": str(document["_id"]),
                    "postId": str(document["postId"]),
                    "viewedAt": _to_utc_iso(document["viewedAt"]),
                    "post": posts_by_id.get(str(document["postId"])),
                }
            )
            for document in page_documents
        ]
        next_cursor = None

        if has_more and page_documents:
            last_document = page_documents[-1]
            next_cursor = encode_keyset_cursor(
                sort_key=last_document["viewedAt"].isoformat(),
                item_id=str(last_document["_id"]),
            )

        return HistoryResponse(
            items=items,
            nextCursor=next_cursor,
            hasMore=has_more,
            limit=limit,
        )

    async def delete_entry(self, *, current_user: dict[str, Any], post_id: str) -> None:
        await self.history_repository.delete_entry(
            user_id=str(current_user["_id"]),
            post_id=post_id.strip(),
        )

    async def delete_all(self, *, current_user: dict[str, Any]) -> None:
        await self.history_repository.delete_all(user_id=str(current_user["_id"]))

    @staticmethod
    def _decode_cursor(cursor: str | None) -> tuple[datetime, ObjectId] | None:
        if cursor is None:
            return None

        try:
            sort_key, item_id = decode_keyset_cursor(cursor)
            viewed_at = datetime.fromisoformat(sort_key)

            if not ObjectId.is_valid(item_id):
                raise InvalidKeysetCursorError("Invalid cursor.")

            return viewed_at, ObjectId(item_id)
        except (InvalidKeysetCursorError, ValueError) as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid cursor.",
            ) from exc
