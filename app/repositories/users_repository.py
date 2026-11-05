"""Repository layer for user lookup against MongoDB."""

from __future__ import annotations

import re
from typing import Any

from bson import ObjectId

from app.utils.normalization import normalize_email, normalize_handle


class UsersRepository:
    """Read user documents without exposing MongoDB details to services."""

    def __init__(self, users_collection: Any) -> None:
        self.users_collection = users_collection
        
    async def find_by_id_or_handle(self, identifier: str) -> dict[str, Any] | None:
        """Find a user document by Mongo ObjectId when the identifier looks like
        one, otherwise by handle.

        Handles are unique and public, so any non-ObjectId-looking identifier is
        treated as a handle lookup. This lets callers pass whichever identifier
        they already have without needing two separate endpoints.
        """
        if ObjectId.is_valid(identifier):
            return await self.find_by_id(identifier)
        return await self.find_by_handle(identifier)

    async def find_by_identifier(self, identifier: str) -> dict[str, Any] | None:
        """Find a user document by normalized email or handle."""
        email_normalized = normalize_email(identifier)
        handle_normalized = normalize_handle(identifier)

        return await self.users_collection.find_one(
            {
                "$or": [
                    {
                        "emailNormalized": {
                            "$regex": f"^{re.escape(email_normalized)}$",
                            "$options": "i",
                        }
                    },
                    {"handleNormalized": handle_normalized},
                ]
            }
        )

    async def find_by_id(self, user_id: str) -> dict[str, Any] | None:
        """Find a user document by its string or ObjectId identifier."""
        filters: list[dict[str, Any]] = [{"_id": user_id}]

        if ObjectId.is_valid(user_id):
            filters.append({"_id": ObjectId(user_id)})

        return await self.users_collection.find_one({"$or": filters})
    
    async def find_by_handle(self, handle: str) -> dict[str, Any] | None:
        """Find a user document by its normalized handle."""
        handle_normalized = normalize_handle(handle)
        if handle_normalized.startswith("@"):
            handle_normalized = handle_normalized[1:]
        return await self.users_collection.find_one(
            {"handleNormalized": handle_normalized}
        )

    async def find_featured_users(self, limit: int = 3) -> list[dict[str, Any]]:
        """Return active users with registered handles for public discovery."""
        cursor = self.users_collection.find(
            {
                "isActive": {"$ne": False},
                "handleNormalized": {"$type": "string", "$ne": ""},
            }
        ).sort([("reputation", -1), ("_id", 1)]).limit(limit)
        return [document async for document in cursor]

    async def find_by_ids(self, user_ids: list[str]) -> list[dict[str, Any]]:
        """Find active users while preserving the requested identifier order."""
        if not user_ids:
            return []

        unique_user_ids = list(dict.fromkeys(user_ids))
        lookup_ids: list[Any] = []

        for user_id in unique_user_ids:
            lookup_ids.extend(self._id_variants(user_id))

        cursor = self.users_collection.find(
            {
                "_id": {"$in": lookup_ids},
                "isActive": {"$ne": False},
            }
        )
        users_by_id: dict[str, dict[str, Any]] = {}

        async for document in cursor:
            users_by_id[str(document["_id"])] = document

        return [
            users_by_id[user_id]
            for user_id in unique_user_ids
            if user_id in users_by_id
        ]

    @staticmethod
    def _id_variants(value: str) -> list[Any]:
        """Return string and ObjectId variants for MongoDB id lookups."""
        variants: list[Any] = [value]

        if ObjectId.is_valid(value):
            variants.append(ObjectId(value))

        return variants
