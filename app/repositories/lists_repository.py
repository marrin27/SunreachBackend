from __future__ import annotations

from typing import Any

from bson import ObjectId


class ListsRepository:
    """Repository for list documents, saved lists and list feed relationships."""

    def __init__(
        self,
        lists_collection: Any,
        user_lists_collection: Any,
        list_feeds_collection: Any,
    ) -> None:
        self.lists_collection = lists_collection
        self.user_lists_collection = user_lists_collection
        self.list_feeds_collection = list_feeds_collection

    @staticmethod
    def _id_variants(value: str) -> list[Any]:
        variants: list[Any] = [value]

        if ObjectId.is_valid(value):
            variants.append(ObjectId(value))

        return variants

    async def insert_list(self, document: dict[str, Any]) -> dict[str, Any]:
        await self.lists_collection.insert_one(document)
        return document

    async def find_list_by_id(self, list_id: str) -> dict[str, Any] | None:
        return await self.lists_collection.find_one(
            {"_id": {"$in": self._id_variants(list_id)}}
        )

    async def find_lists_by_owner(self, owner_id: str) -> list[dict[str, Any]]:
        cursor = self.lists_collection.find({"createdByUserId": owner_id})
        return [document async for document in cursor]

    async def find_lists_by_ids(self, list_ids: list[str]) -> list[dict[str, Any]]:
        if not list_ids:
            return []

        variants: list[Any] = []
        for list_id in list_ids:
            variants.extend(self._id_variants(list_id))

        cursor = self.lists_collection.find(
            {"_id": {"$in": variants}}
        )
        return [document async for document in cursor]

    async def find_public_lists_by_ids(self, list_ids: list[str]) -> list[dict[str, Any]]:
        if not list_ids:
            return []

        variants: list[Any] = []
        for list_id in list_ids:
            variants.extend(self._id_variants(list_id))

        cursor = self.lists_collection.find(
            {
                "$and": [
                    {"_id": {"$in": variants}},
                    {"visibility": "public"},
                ]
            }
        )
        return [document async for document in cursor]

    async def find_saved_list_ids_for_user(self, user_id: str) -> list[str]:
        cursor = self.user_lists_collection.find({"userId": user_id}, {"listId": 1})
        return [document["listId"] for document in await cursor.to_list(length=None)]

    async def user_list_exists(self, list_id: str, user_id: str) -> bool:
        document = await self.user_lists_collection.find_one(
            {
                "listId": list_id,
                "userId": user_id,
            }
        )
        return document is not None

    async def insert_user_list(self, document: dict[str, Any]) -> dict[str, Any]:
        await self.user_lists_collection.insert_one(document)
        return document

    async def find_list_feed_by_id(self, list_feed_id: str) -> dict[str, Any] | None:
        return await self.list_feeds_collection.find_one(
            {"_id": {"$in": self._id_variants(list_feed_id)}}
        )

    async def find_list_feed_by_list_and_feed(
        self,
        list_id: str,
        feed_id: str,
    ) -> dict[str, Any] | None:
        return await self.list_feeds_collection.find_one(
            {
                "listId": {"$in": self._id_variants(list_id)},
                "feedId": feed_id,
            }
        )

    async def find_list_feed_documents_for_list(self, list_id: str) -> list[dict[str, Any]]:
        cursor = self.list_feeds_collection.find(
            {"listId": {"$in": self._id_variants(list_id)}}
        )
        return [document async for document in cursor]

    async def find_max_position(self, list_id: str) -> float:
        document = await self.list_feeds_collection.find_one(
            {"listId": {"$in": self._id_variants(list_id)}},
            sort=[("position", -1)],
        )

        if document is None or document.get("position") is None:
            return 0.0

        return float(document["position"])

    async def insert_list_feed(self, document: dict[str, Any]) -> dict[str, Any]:
        await self.list_feeds_collection.insert_one(document)
        return document

    async def update_list_feed_position(
        self,
        list_feed_id: str,
        position: float,
    ) -> dict[str, Any] | None:
        result = await self.list_feeds_collection.find_one_and_update(
            {"_id": {"$in": self._id_variants(list_feed_id)}},
            {"$set": {"position": position}},
            return_document=True,
        )
        return result

    async def delete_list_feed(self, list_feed_id: str) -> int:
        result = await self.list_feeds_collection.delete_one(
            {"_id": {"$in": self._id_variants(list_feed_id)}}
        )
        return result.deleted_count

    async def update_list_preview(self, list_id: str, preview: dict[str, Any] | None) -> None:
        await self.lists_collection.update_one(
            {"_id": {"$in": self._id_variants(list_id)}},
            {"$set": {"preview": preview}},
        )
