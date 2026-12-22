from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any


class ListsRepository:
    """Repository for list documents, saved lists and list post relationships."""

    def __init__(
        self,
        lists_collection: Any,
        saved_lists_collection: Any,
        list_posts_collection: Any,
    ) -> None:
        self.lists_collection = lists_collection
        self.saved_lists_collection = saved_lists_collection
        self.list_posts_collection = list_posts_collection

    async def insert_list(self, document: dict[str, Any]) -> dict[str, Any]:
        await self.lists_collection.insert_one(document)
        return document

    async def update_list_fields(
        self,
        list_id: str,
        fields: dict[str, Any],
    ) -> dict[str, Any] | None:
        return await self.lists_collection.find_one_and_update(
            {"_id": list_id},
            {"$set": fields},
            return_document=True,
        )

    async def find_list_by_id(self, list_id: str) -> dict[str, Any] | None:
        return await self.lists_collection.find_one({"_id": list_id})

    async def find_lists_by_owner(self, owner_id: str) -> list[dict[str, Any]]:
        cursor = self.lists_collection.find({"createdByUserId": owner_id})
        return [document async for document in cursor]

    async def find_public_lists_by_owner(self, owner_id: str) -> list[dict[str, Any]]:
        """Return the lists a user created that anyone can see, newest first."""
        cursor = self.lists_collection.find(
            {"createdByUserId": owner_id, "visibility": "public"}
        ).sort("createdAt", -1)
        return [document async for document in cursor]

    async def iter_all_lists(self) -> AsyncIterator[dict[str, Any]]:
        cursor = self.lists_collection.find({})
        async for document in cursor:
            yield document

    async def find_lists_by_ids(self, list_ids: list[str]) -> list[dict[str, Any]]:
        if not list_ids:
            return []

        cursor = self.lists_collection.find({"_id": {"$in": list_ids}})
        return [document async for document in cursor]

    async def find_public_lists_by_ids(self, list_ids: list[str]) -> list[dict[str, Any]]:
        if not list_ids:
            return []

        cursor = self.lists_collection.find(
            {
                "$and": [
                    {"_id": {"$in": list_ids}},
                    {"visibility": "public"},
                ]
            }
        )
        return [document async for document in cursor]

    async def find_saved_list_ids_for_user(self, user_id: str) -> list[str]:
        cursor = self.saved_lists_collection.find({"userId": user_id}, {"listId": 1})
        return [document["listId"] for document in await cursor.to_list(length=None)]

    async def insert_saved_list(self, document: dict[str, Any]) -> bool:
        result = await self.saved_lists_collection.update_one(
            {
                "listId": document["listId"],
                "userId": document["userId"],
            },
            {"$setOnInsert": document},
            upsert=True,
        )
        return result.upserted_id is not None

    async def delete_saved_list(self, list_id: str, user_id: str) -> int:
        result = await self.saved_lists_collection.delete_one(
            {"listId": list_id, "userId": user_id}
        )
        return result.deleted_count

    async def delete_list_and_relations(self, list_id: str) -> int:
        # Remove dependent records first so a successful parent deletion leaves
        # no saved-list or list-post references behind.
        await self.list_posts_collection.delete_many({"listId": list_id})
        await self.saved_lists_collection.delete_many({"listId": list_id})
        result = await self.lists_collection.delete_one({"_id": list_id})
        return result.deleted_count

    async def find_list_post_by_id(self, list_post_id: str) -> dict[str, Any] | None:
        return await self.list_posts_collection.find_one({"_id": list_post_id})

    async def find_list_post_by_list_and_post(
        self,
        list_id: str,
        post_id: str,
    ) -> dict[str, Any] | None:
        return await self.list_posts_collection.find_one(
            {
                "listId": list_id,
                "postId": post_id,
            }
        )

    async def find_list_post_documents_for_list(self, list_id: str) -> list[dict[str, Any]]:
        cursor = self.list_posts_collection.find({"listId": list_id})
        return [document async for document in cursor]

    async def find_max_position(self, list_id: str) -> float:
        document = await self.list_posts_collection.find_one(
            {"listId": list_id},
            sort=[("position", -1)],
        )

        if document is None or document.get("position") is None:
            return 0.0

        return float(document["position"])

    async def insert_list_post(self, document: dict[str, Any]) -> dict[str, Any]:
        await self.list_posts_collection.insert_one(document)
        return document

    async def update_list_post_position(
        self,
        list_post_id: str,
        position: float,
    ) -> dict[str, Any] | None:
        result = await self.list_posts_collection.find_one_and_update(
            {"_id": list_post_id},
            {"$set": {"position": position}},
            return_document=True,
        )
        return result

    async def delete_list_post(self, list_post_id: str) -> int:
        result = await self.list_posts_collection.delete_one({"_id": list_post_id})
        return result.deleted_count

    async def update_list_preview(
        self,
        list_id: str,
        preview: dict[str, Any] | None,
        news_count: int,
    ) -> None:
        await self.lists_collection.update_one(
            {"_id": list_id},
            {"$set": {"preview": preview, "newsCount": news_count}},
        )