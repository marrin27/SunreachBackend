from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from fastapi import HTTPException, status

from app.models.list import (
    ListCreateRequest,
    ListPostPositionUpdateRequest,
)
from app.repositories.lists_repository import ListsRepository
from app.repositories.post_repository import PostRepository

ALLOWED_SORTS = {
    "recent",
    "oldest",
    "addedRecent",
    "addedFirst",
    "popular",
    "manual",
}


class ListService:
    """Business logic for list management, access control and preview synchronization."""

    def __init__(
        self,
        lists_repository: ListsRepository,
        post_repository: PostRepository,
    ) -> None:
        self.lists_repository = lists_repository
        self.post_repository = post_repository

    async def create_list(
        self,
        current_user: dict[str, Any],
        payload: ListCreateRequest,
    ) -> dict[str, Any]:
        now = datetime.now(UTC)
        document: dict[str, Any] = {
            "title": payload.title,
            "description": payload.description,
            "visibility": payload.visibility,
            "defaultSort": payload.defaultSort,
            "preview": None,
            "createdByUserId": current_user["_id"],
            "createdAt": now,
            "updatedAt": now,
            "type": "custom",
        }

        return self._normalize_list_document(
            await self.lists_repository.insert_list(document)
        )

    async def list_my_and_saved_lists(
        self,
        current_user: dict[str, Any],
    ) -> dict[str, Any]:
        own_lists = await self.lists_repository.find_lists_by_owner(
            current_user["_id"]
        )
        saved_ids = await self.lists_repository.find_saved_list_ids_for_user(
            current_user["_id"]
        )
        saved_lists = await self.lists_repository.find_public_lists_by_ids(saved_ids)

        unique_lists: dict[str, dict[str, Any]] = {}
        for list_document in own_lists + saved_lists:
            unique_lists[str(list_document["_id"])] = self._normalize_list_document(
                list_document
            )

        items = list(unique_lists.values())

        return {"items": items, "count": len(items)}

    async def save_public_list(
        self,
        current_user: dict[str, Any],
        list_id: str,
    ) -> bool:
        list_document = await self._get_list_or_404(list_id)

        if list_document["createdByUserId"] == current_user["_id"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot save your own list.",
            )

        if list_document["visibility"] != "public":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only public lists can be saved.",
            )

        return await self.lists_repository.insert_saved_list(
            {
                "_id": str(uuid4()),
                "listId": list_id,
                "userId": str(current_user["_id"]),
                "savedAt": datetime.now(UTC).isoformat(),
            }
        )

    async def remove_list(
        self,
        current_user: dict[str, Any],
        list_id: str,
    ) -> None:
        list_document = await self._get_list_or_404(list_id)
        user_id = str(current_user["_id"])

        if str(list_document.get("createdByUserId")) == user_id:
            deleted = await self.lists_repository.delete_list_and_relations(list_id)
            if deleted == 0:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="List not found.",
                )
            return

        deleted = await self.lists_repository.delete_saved_list(list_id, user_id)
        if deleted == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Saved list not found.",
            )

    async def add_post_to_list(
        self,
        current_user: dict[str, Any],
        list_id: str,
        post_id: str,
    ) -> dict[str, Any]:
        list_document = await self._get_list_or_404(list_id)
        self._assert_write_permission(list_document, current_user)

        post_documents = await self.post_repository.find_posts_by_ids([post_id])
        post_document = post_documents.get(post_id)

        if post_document is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Post not found.",
            )

        existing = await self.lists_repository.find_list_post_by_list_and_post(
            list_id,
            post_id,
        )
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Post already exists in this list.",
            )

        max_position = await self.lists_repository.find_max_position(list_id)
        position = max_position + 1000.0
        now = datetime.now(UTC)

        list_post_document: dict[str, Any] = {
            "listId": list_id,
            "postId": post_id,
            "addedAt": now,
            "position": position,
        }

        inserted = await self.lists_repository.insert_list_post(list_post_document)
        await self._refresh_list_preview(list_document)

        return self._format_list_post_item(
            {
                "listPost": inserted,
                "post": post_document,
            }
        )

    async def list_list_posts(
        self,
        current_user: dict[str, Any],
        list_id: str,
        sort: str | None,
        limit: int,
        skip: int,
    ) -> dict[str, Any]:
        list_document = await self._get_list_or_404(list_id)
        self._assert_read_permission(list_document, current_user)

        sort_criteria = sort or list_document.get("defaultSort", "manual")
        if sort_criteria not in ALLOWED_SORTS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid sort criteria.",
            )

        list_post_documents = await self.lists_repository.find_list_post_documents_for_list(
            list_id
        )
        items = await self._build_list_post_items(list_post_documents)
        sorted_items = self._sort_list_post_items(items, sort_criteria)
        page_items = sorted_items[skip : skip + limit]

        response_items = [self._format_list_post_item(item) for item in page_items]

        return {
            "items": response_items,
            "count": len(sorted_items),
            "limit": limit,
            "skip": skip,
        }

    async def update_list_post_position(
        self,
        current_user: dict[str, Any],
        list_id: str,
        post_id: str,
        payload: ListPostPositionUpdateRequest,
    ) -> dict[str, Any]:
        list_post_document = await self._get_list_post_for_list_and_post_or_404(
            list_id=list_id,
            post_id=post_id,
        )
        list_document = await self._get_list_or_404(list_post_document["listId"])
        self._assert_write_permission(list_document, current_user)

        list_post_id = str(list_post_document["_id"])
        updated = await self.lists_repository.update_list_post_position(
            list_post_id,
            payload.position,
        )

        if updated is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="List post relation not found.",
            )

        post_document = (
            await self.post_repository.find_posts_by_ids([updated["postId"]])
        ).get(updated["postId"])

        await self._refresh_list_preview(list_document)
        return self._format_list_post_item(
            {
                "listPost": updated,
                "post": post_document,
            }
        )

    async def delete_list_post(
        self,
        current_user: dict[str, Any],
        list_id: str,
        post_id: str,
    ) -> None:
        list_post_document = await self._get_list_post_for_list_and_post_or_404(
            list_id=list_id,
            post_id=post_id,
        )
        list_document = await self._get_list_or_404(list_post_document["listId"])
        self._assert_write_permission(list_document, current_user)

        list_post_id = str(list_post_document["_id"])
        deleted = await self.lists_repository.delete_list_post(list_post_id)
        if deleted == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="List post relation not found.",
            )

        await self._refresh_list_preview(list_document)

    async def _refresh_list_preview(self, list_document: dict[str, Any]) -> None:
        sort_criteria = list_document.get("defaultSort", "manual")
        list_post_documents = await self.lists_repository.find_list_post_documents_for_list(
            str(list_document["_id"])
        )
        items = await self._build_list_post_items(list_post_documents)
        sorted_items = self._sort_list_post_items(items, sort_criteria)

        preview_post = None
        if sorted_items:
            preview_post = self._build_preview_payload(sorted_items[0]["post"])

        await self.lists_repository.update_list_preview(
            str(list_document["_id"]),
            preview_post,
        )

    async def _build_list_post_items(
        self,
        list_post_documents: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        post_ids = [document["postId"] for document in list_post_documents]
        posts_by_id = await self.post_repository.find_posts_by_ids(post_ids)
        items: list[dict[str, Any]] = []

        for list_post_document in list_post_documents:
            post_document = posts_by_id.get(list_post_document["postId"])
            if post_document is None:
                continue

            items.append(
                {
                    "listPost": list_post_document,
                    "post": post_document,
                }
            )

        return items

    def _sort_list_post_items(
        self,
        items: list[dict[str, Any]],
        sort_criteria: str,
    ) -> list[dict[str, Any]]:
        if sort_criteria == "manual":
            return sorted(
                items,
                key=lambda item: (
                    float(item["listPost"].get("position", 0.0)),
                    str(item["post"].get("_id", "")),
                ),
            )

        if sort_criteria == "addedRecent":
            return sorted(
                items,
                key=lambda item: (
                    item["listPost"].get("addedAt") or datetime.min,
                ),
                reverse=True,
            )

        if sort_criteria == "addedFirst":
            return sorted(
                items,
                key=lambda item: item["listPost"].get("addedAt") or datetime.min,
            )

        if sort_criteria == "recent":
            return sorted(
                items,
                key=lambda item: (
                    item["post"].get("publishedAt") or datetime.min,
                ),
                reverse=True,
            )

        if sort_criteria == "oldest":
            return sorted(
                items,
                key=lambda item: item["post"].get("publishedAt") or datetime.max,
            )

        if sort_criteria == "popular":
            return sorted(
                items,
                key=lambda item: (
                    self._popularity_score(item["post"]),
                    item["post"].get("publishedAt") or datetime.min,
                ),
                reverse=True,
            )

        return items

    @staticmethod
    def _popularity_score(post_document: dict[str, Any]) -> int:
        stats = post_document.get("stats") or {}
        return (
            int(stats.get("likes", 0))
            + int(stats.get("comments", 0))
            + int(stats.get("reposts", 0))
            + int(stats.get("views", 0))
        )

    @staticmethod
    def _format_list_post_item(item: dict[str, Any]) -> dict[str, Any]:
        list_post = item["listPost"].copy()
        list_post["_id"] = str(list_post["_id"])
        list_post["listId"] = str(list_post["listId"])
        list_post["postId"] = str(list_post["postId"])

        post_payload = dict(item["post"]) if item["post"] is not None else None
        if isinstance(post_payload, dict) and post_payload.get("_id") is not None:
            post_payload["_id"] = str(post_payload["_id"])

        return {
            **list_post,
            "post": post_payload,
        }

    @staticmethod
    def _build_preview_payload(post_document: dict[str, Any]) -> dict[str, Any]:
        preview: dict[str, Any] = {
            "_id": str(post_document.get("_id")),
            "publicId": post_document.get("publicId"),
            "publishedAt": post_document.get("publishedAt"),
            "entity": post_document.get("entity"),
            "author": post_document.get("author"),
            "forum": post_document.get("forum"),
            "stats": post_document.get("stats"),
        }

        if "type" in post_document:
            preview["type"] = post_document["type"]

        if "visibility" in post_document:
            preview["visibility"] = post_document["visibility"]

        if "container" in post_document:
            preview["container"] = post_document.get("container")

        return preview

    async def _get_list_or_404(self, list_id: str) -> dict[str, Any]:
        list_document = await self.lists_repository.find_list_by_id(list_id)
        if list_document is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="List not found.",
            )
        return list_document

    @staticmethod
    def _normalize_list_document(list_document: dict[str, Any]) -> dict[str, Any]:
        normalized = dict(list_document)
        normalized["_id"] = str(normalized["_id"])
        if "createdByUserId" in normalized:
            normalized["createdByUserId"] = str(normalized["createdByUserId"])
        return normalized

    async def _get_list_post_or_404(self, list_post_id: str) -> dict[str, Any]:
        list_post_document = await self.lists_repository.find_list_post_by_id(
            list_post_id
        )
        if list_post_document is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="List post relation not found.",
            )
        return list_post_document

    async def _get_list_post_for_list_and_post_or_404(
        self,
        *,
        list_id: str,
        post_id: str,
    ) -> dict[str, Any]:
        list_post_document = await self.lists_repository.find_list_post_by_list_and_post(
            list_id,
            post_id,
        )
        if list_post_document is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="List post relation not found.",
            )
        return list_post_document

    @staticmethod
    def _assert_read_permission(
        list_document: dict[str, Any],
        current_user: dict[str, Any],
    ) -> None:
        if list_document.get("visibility") == "private" and list_document.get(
            "createdByUserId"
        ) != current_user["_id"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Private lists may only be read by their creator.",
            )

    @staticmethod
    def _assert_write_permission(
        list_document: dict[str, Any],
        current_user: dict[str, Any],
    ) -> None:
        if list_document.get("createdByUserId") != current_user["_id"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only the creator can modify the list.",
            )