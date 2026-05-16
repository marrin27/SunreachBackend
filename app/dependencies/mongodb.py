from __future__ import annotations

"""FastAPI dependency providers for MongoDB database access."""

from typing import Any

from fastapi import Depends, HTTPException, Request, status

from app.database.mongodb import get_users_collection_name


async def get_mongo_database(request: Request) -> Any:
    """Return the MongoDB database instance from app state or raise HTTP 503."""
    db = getattr(request.app.state, "mongo_db", None)

    if db is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The database is not available.",
        )

    return db


async def get_users_collection(
    db: Any = Depends(get_mongo_database),
) -> Any:
    return db[get_users_collection_name()]