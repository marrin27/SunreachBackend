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
        handle_normalized = normalize_handle(identifier).lstrip("@")

        return await self.users_collection.find_one(
            {
                "$or": [
                    # Escape and anchor the normalized email for an exact match.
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

    async def find_discover_users(
        self,
        *,
        exclude_user_ids: list[str],
        cursor_after: tuple[int | float, str] | None,
        limit: int,
    ) -> list[dict[str, Any]]:
        """Return active users ordered by reputation (desc) then handle (asc)."""
        exclude_ids: list[Any] = []

        for user_id in exclude_user_ids:
            exclude_ids.extend(self._id_variants(user_id))

        match: dict[str, Any] = {
            "isActive": {"$ne": False},
            "handleNormalized": {"$type": "string", "$ne": ""},
        }

        if exclude_ids:
            match["_id"] = {"$nin": exclude_ids}

        return await self._find_user_page(
            match=match,
            cursor_after=cursor_after,
            limit=limit,
        )

    async def search_users(
        self,
        *,
        query: str,
        cursor_after: tuple[int | float, str] | None,
        limit: int,
    ) -> list[dict[str, Any]]:
        """Search active users by handle or display name (substring, case-insensitive)."""
        display_needle = query.strip()
        handle_needle = display_needle.lstrip("@").lower()

        if not handle_needle:
            return []

        match: dict[str, Any] = {
            "isActive": {"$ne": False},
            "handleNormalized": {"$type": "string", "$ne": ""},
            "$or": [
                {"handleNormalized": {"$regex": re.escape(handle_needle)}},
                {
                    "displayName": {
                        "$regex": re.escape(display_needle),
                        "$options": "i",
                    }
                },
            ],
        }

        return await self._find_user_page(
            match=match,
            cursor_after=cursor_after,
            limit=limit,
        )

    async def _find_user_page(
        self,
        *,
        match: dict[str, Any],
        cursor_after: tuple[int | float, str] | None,
        limit: int,
    ) -> list[dict[str, Any]]:
        """Run a keyset-paginated user query ordered by reputation then handle.

        Users without a `reputation` field are treated as reputation 0 so the
        order stays total and the cursor stays consistent.
        """
        pipeline: list[dict[str, Any]] = [
            {"$match": match},
            # Normalize missing reputation in-query so sorting and cursor values
            # use the same value for users who have no score stored.
            {"$addFields": {"reputationSort": {"$ifNull": ["$reputation", 0]}}},
        ]

        if cursor_after is not None:
            reputation, handle_normalized = cursor_after
            # Continue after the cursor in the mixed descending/ascending order:
            # lower reputation first, then higher handle for ties.
            pipeline.append(
                {
                    "$match": {
                        "$or": [
                            {"reputationSort": {"$lt": reputation}},
                            {
                                "reputationSort": reputation,
                                "handleNormalized": {"$gt": handle_normalized},
                            },
                        ]
                    }
                }
            )

        pipeline.extend(
            [
                {"$sort": {"reputationSort": -1, "handleNormalized": 1}},
                {"$limit": limit},
                # Omit credential and contact fields from discovery/search results.
                {"$project": {"passwordHash": 0, "email": 0, "emailNormalized": 0}},
            ]
        )

        cursor = await self.users_collection.aggregate(pipeline)

        return [document async for document in cursor]

    async def find_active_by_handles(
        self,
        handles: list[str],
    ) -> dict[str, dict[str, Any]]:
        """Return active users keyed by `handleNormalized` for the given handles."""
        if not handles:
            return {}

        cursor = self.users_collection.find(
            {
                "handleNormalized": {"$in": handles},
                "isActive": {"$ne": False},
            },
            {"passwordHash": 0, "email": 0, "emailNormalized": 0},
        )

        return {
            str(document.get("handleNormalized")): document
            async for document in cursor
        }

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
