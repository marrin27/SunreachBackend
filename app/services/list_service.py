from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from fastapi import HTTPException, status

from app.mappers.post_mapper import build_post_item
from app.mappers.user_mapper import build_listed_featured_source
from app.models.list import (
    ListCreateRequest,
    ListPostPositionUpdateRequest,
    ListUpdateRequest,
)
from app.repositories.lists_repository import ListsRepository
from app.repositories.post_repository import PostRepository
from app.repositories.users_repository import UsersRepository
from app.utils.normalization import normalize_handle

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
        users_repository: UsersRepository | None = None,
    ) -> None:
        self.lists_repository = lists_repository
        self.post_repository = post_repository
        self.users_repository = users_repository

    async def create_list(
        self,
        current_user: dict[str, Any],
        payload: ListCreateRequest,
    ) -> dict[str, Any]:
        now = datetime.now(UTC).isoformat()
        document: dict[str, Any] = {
            "_id": str(uuid4()),
            "name": payload.name,
            "description": payload.description,
            "visibility": payload.visibility.value,
            "defaultSort": payload.defaultSort,
            "preview": None,
            "newsCount": 0,
            "createdByUserId": str(current_user["_id"]),
            "createdAt": now,
            "updatedAt": now,
            "type": "custom",
        }

        created = await self.lists_repository.insert_list(document)

        return {**created, "createdBy": build_listed_featured_source(current_user)}

    async def list_my_and_saved_lists(
        self,
        current_user: dict[str, Any],
    ) -> dict[str, Any]:
        user_id = str(current_user["_id"])
        own_lists = await self.lists_repository.find_lists_by_owner(
            user_id
        )
        saved_ids = await self.lists_repository.find_saved_list_ids_for_user(
            user_id
        )
        saved_lists = await self.lists_repository.find_public_lists_by_ids(saved_ids)

        unique_lists: dict[str, dict[str, Any]] = {}
        for list_document in own_lists + saved_lists:
            unique_lists[list_document["_id"]] = list_document

        return await self._assemble_list_page(list(unique_lists.values()))

    async def get_list(
        self,
        *,
        current_user: dict[str, Any],
        list_id: str,
    ) -> dict[str, Any]:
        """Return one list's metadata when the requester may read it.

        Public lists are readable by anyone, so a profile can open another
        user's list; private lists are only readable by their owner.
        """
        list_document = await self._get_list_or_404(list_id)
        self._assert_read_permission(list_document, current_user)

        page = await self._assemble_list_page([list_document])

        return page["items"][0]

    async def update_list(
        self,
        *,
        current_user: dict[str, Any],
        list_id: str,
        payload: ListUpdateRequest,
    ) -> dict[str, Any]:
        """Update name, description, visibility or default sort of a list the requester created."""
        list_document = await self._get_list_or_404(list_id)
        self._assert_write_permission(list_document, current_user)

        fields: dict[str, Any] = {
            key: value
            for key, value in payload.model_dump(exclude_none=True).items()
        }
        if "visibility" in fields:
            fields["visibility"] = payload.visibility.value
        fields["updatedAt"] = datetime.now(UTC).isoformat()

        updated = await self.lists_repository.update_list_fields(list_id, fields)
        if updated is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="List not found.",
            )

        page = await self._assemble_list_page([updated])
        return page["items"][0]

    async def list_public_lists_by_user(
        self,
        identifier: str,
    ) -> dict[str, Any]:
        """Return the public lists created by a user, by user id or handle.

        Private lists never appear here, whoever asks: this feeds the Lists tab
        of someone else's profile.
        """
        user = await self.post_repository.find_user_by_id(identifier)

        if user is None:
            user = await self.post_repository.find_user_by_handle(
                normalize_handle(identifier)
            )

        if user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found.",
            )

        documents = await self.lists_repository.find_public_lists_by_owner(
            str(user["_id"])
        )

        return await self._assemble_list_page(documents)

    async def _assemble_list_page(
        self,
        documents: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Attach previews and creators to list documents for a list response."""
        items = [
            await self._ensure_preview_metadata(document) for document in documents
        ]

        creators_by_id = await self._load_list_creators(items)
        previews_by_list_id = await self._build_preview_envelopes(items)
        items = [
            {
                **document,
                "preview": previews_by_list_id.get(str(document["_id"])),
                "createdBy": creators_by_id.get(
                    str(document.get("createdByUserId") or "")
                ),
            }
            for document in items
        ]

        return {"items": items, "count": len(items)}

    async def _build_preview_envelopes(
        self,
        list_documents: list[dict[str, Any]],
    ) -> dict[str, dict[str, Any] | None]:
        """Turn the stored raw preview of each list into a post envelope.

        Authors and forums are loaded in two batched queries for the whole page.
        """
        previews = {
            str(document["_id"]): document.get("preview")
            for document in list_documents
        }
        envelopes = await self._build_post_envelopes(
            [preview for preview in previews.values() if isinstance(preview, dict)]
        )

        return {
            list_id: (
                envelopes.get(str(preview.get("_id")))
                if isinstance(preview, dict)
                else None
            )
            for list_id, preview in previews.items()
        }

    async def _build_post_envelopes(
        self,
        post_documents: list[dict[str, Any]],
    ) -> dict[str, dict[str, Any]]:
        """Build ``PostItem`` envelopes (as JSON dicts) keyed by post id."""
        valid_documents = [
            document
            for document in post_documents
            if document.get("_id") is not None and document.get("type")
        ]

        if not valid_documents:
            return {}

        author_ids = {
            str(document["authorId"])
            for document in valid_documents
            if document.get("authorId")
        }
        forum_ids = {
            str(document["container"]["id"])
            for document in valid_documents
            if (document.get("container") or {}).get("type") == "forum"
            and (document.get("container") or {}).get("id")
        }
        authors_by_id = await self.post_repository.find_users_by_ids(author_ids)
        forums_by_id = await self.post_repository.find_forums_by_ids(forum_ids)

        envelopes: dict[str, dict[str, Any]] = {}
        for document in valid_documents:
            container = document.get("container") or {}
            forum_id = (
                str(container.get("id")) if container.get("type") == "forum" else None
            )
            item = build_post_item(
                entity_type=document["type"],
                document=document,
                author_doc=authors_by_id.get(str(document.get("authorId"))),
                forum_doc=forums_by_id.get(forum_id) if forum_id else None,
            )
            envelopes[str(document["_id"])] = item.model_dump(mode="json")

        return envelopes

    async def _load_list_creators(
        self,
        list_documents: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Batch-load list creators so a list page never queries per item."""
        if self.users_repository is None:
            return {}

        owner_ids = sorted(
            {
                str(document["createdByUserId"])
                for document in list_documents
                if document.get("createdByUserId")
            }
        )

        if not owner_ids:
            return {}

        owner_docs = await self.users_repository.find_by_ids(owner_ids)

        return {
            str(document["_id"]): build_listed_featured_source(document)
            for document in owner_docs
        }

    async def refresh_all_list_previews(self) -> int:
        """Rebuild preview metadata for every stored list."""
        refreshed = 0
        async for list_document in self.lists_repository.iter_all_lists():
            await self._refresh_list_preview(list_document)
            refreshed += 1
        return refreshed

    async def save_public_list(
        self,
        current_user: dict[str, Any],
        list_id: str,
    ) -> bool:
        list_document = await self._get_list_or_404(list_id)

        if str(list_document["createdByUserId"]) == str(current_user["_id"]):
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
        # Leave room between default positions for later manual reordering.
        position = max_position + 1000.0

        list_post_document: dict[str, Any] = {
            "_id": str(uuid4()),
            "listId": list_id,
            "postId": post_id,
            "addedByUserId": str(current_user["_id"]),
            "addedAt": datetime.now(UTC).isoformat(),
            "position": position,
        }

        inserted = await self.lists_repository.insert_list_post(list_post_document)
        await self._refresh_list_preview(list_document)

        formatted = await self._format_list_post_items(
            [{"listPost": inserted, "post": post_document}]
        )
        return formatted[0]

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

        response_items = await self._format_list_post_items(page_items)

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
        formatted = await self._format_list_post_items(
            [{"listPost": updated, "post": post_document}]
        )
        return formatted[0]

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

    async def _ensure_preview_metadata(
        self,
        list_document: dict[str, Any],
        ) -> dict[str, Any]:
        """ Backfill ``preview``/``newsCount`` for lists that never had them
        
        Lists loaded from seed data (or created before previews existed) have no
        ``preview`` key, so their overview card would be empty until a write
        (add/remove/reorder) refreshed it. ``preview: None`` is a valid stored
        value (empty list) and is NOT recomputed.
        """
        if "preview" in list_document:
            return list_document
        
        preview_post, news_count = await self._refresh_list_preview(list_document)
        
        return{**list_document,"preview":preview_post, "newsCount": news_count}
    
    async def _refresh_list_preview(
        self,
        list_document: dict[str, Any],
    ) -> tuple[dict[str, Any] | None, int]:
    
        sort_criteria = list_document.get("defaultSort", "manual")
        list_post_documents = await self.lists_repository.find_list_post_documents_for_list(
            str(list_document["_id"])
        )
        items = await self._build_list_post_items(list_post_documents)
        sorted_items = self._sort_list_post_items(items, sort_criteria)

        preview_post = None
        if sorted_items:
            # Keep the overview card aligned with the first item in default order.
            preview_post = self._build_preview_payload(sorted_items[0]["post"])

        await self.lists_repository.update_list_preview(
            str(list_document["_id"]),
            preview_post,
            news_count=len(sorted_items),
        )
        
        return preview_post, len(sorted_items)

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
        # "added*" orders use the list relation's timestamp; content orders use
        # the post's own publication time and stats.
        if sort_criteria == "manual":
            return sorted(
                items,
                key=lambda item: (
                    item["listPost"].get("position", 0),
                    str(item["post"].get("_id", "")),
                ),
            )

        if sort_criteria == "addedRecent":
            return sorted(
                items,
                key=lambda item: (
                    self._timestamp_sort_key(item["listPost"].get("addedAt")),
                ),
                reverse=True,
            )

        if sort_criteria == "addedFirst":
            return sorted(
                items,
                key=lambda item: self._timestamp_sort_key(
                    item["listPost"].get("addedAt")
                ),
            )

        if sort_criteria == "recent":
            return sorted(
                items,
                key=lambda item: (
                    self._timestamp_sort_key(item["post"].get("publishedAt")),
                ),
                reverse=True,
            )

        if sort_criteria == "oldest":
            return sorted(
                items,
                key=lambda item: self._timestamp_sort_key(
                    item["post"].get("publishedAt"),
                    missing_last=True,
                ),
            )

        if sort_criteria == "popular":
            return sorted(
                items,
                key=lambda item: (
                    self._popularity_score(item["post"]),
                    self._timestamp_sort_key(item["post"].get("publishedAt")),
                ),
                reverse=True,
            )

        return items

    @staticmethod
    def _timestamp_sort_key(value: Any, *, missing_last: bool = False) -> datetime:
        if value is None:
            if missing_last:
                return datetime.max.replace(tzinfo=UTC)
            return datetime.min.replace(tzinfo=UTC)
        if isinstance(value, str):
            value = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)

    @staticmethod
    def _popularity_score(post_document: dict[str, Any]) -> int:
        """Rank posts by the sum of likes, comments, reposts, and views."""
        stats = post_document.get("stats") or {}
        return (
            int(stats.get("likes", 0))
            + int(stats.get("comments", 0))
            + int(stats.get("reposts", 0))
            + int(stats.get("views", 0))
        )

    async def _format_list_post_items(
        self,
        items: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """Attach a ``PostItem`` envelope (author and forum included) to each item."""
        envelopes = await self._build_post_envelopes(
            [
                self._build_preview_payload(item["post"])
                for item in items
                if item["post"] is not None
            ]
        )

        return [
            {
                **item["listPost"],
                "post": (
                    envelopes.get(str(item["post"]["_id"]))
                    if item["post"] is not None
                    else None
                ),
            }
            for item in items
        ]

    @staticmethod
    def _build_preview_payload(post_document: dict[str, Any]) -> dict[str, Any]:
        preview = dict(post_document)
        if preview.get("_id") is not None:
            preview["_id"] = str(preview["_id"])
        return preview

    async def _get_list_or_404(self, list_id: str) -> dict[str, Any]:
        list_document = await self.lists_repository.find_list_by_id(list_id)
        if list_document is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="List not found.",
            )
        return list_document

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
        if list_document.get("visibility") == "private" and str(
            list_document.get("createdByUserId")
        ) != str(current_user["_id"]):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Private lists may only be read by their creator.",
            )

    @staticmethod
    def _assert_write_permission(
        list_document: dict[str, Any],
        current_user: dict[str, Any],
    ) -> None:
        if str(list_document.get("createdByUserId")) != str(current_user["_id"]):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only the creator can modify the list.",
            )