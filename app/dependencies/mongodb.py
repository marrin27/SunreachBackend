from __future__ import annotations

from typing import Any

from fastapi import Depends, HTTPException, Request, status

from app.core.config import get_settings

"""FastAPI dependency providers for MongoDB database access."""

settings = get_settings()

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
    return db[settings.mongo_users_collection]


async def get_refresh_tokens_collection(
    db: Any = Depends(get_mongo_database),
) -> Any:
    return db[settings.mongo_refresh_tokens_collection]


async def get_posts_collection(
    db: Any = Depends(get_mongo_database),
) -> Any:
    return db[settings.mongo_posts_collection]


async def get_lists_collection(
    db: Any = Depends(get_mongo_database),
) -> Any:
    return db[settings.mongo_user_lists_collection]


async def get_saved_lists_collection(
    db: Any = Depends(get_mongo_database),
) -> Any:
    return db[settings.mongo_saved_lists_collection]


async def get_list_posts_collection(
    db: Any = Depends(get_mongo_database),
) -> Any:
    return db[settings.mongo_list_posts_collection]


async def get_follows_collection(
    db: Any = Depends(get_mongo_database),
) -> Any:
    return db[settings.mongo_follows_collection]


async def get_forum_memberships_collection(
    db: Any = Depends(get_mongo_database),
) -> Any:
    return db[settings.mongo_forum_memberships_collection]


async def get_forums_collection(
    db: Any = Depends(get_mongo_database),
) -> Any:
    return db[settings.mongo_forums_collection]


async def get_media_collection(
    db: Any = Depends(get_mongo_database),
) -> Any:
    return db[settings.mongo_media_collection]


async def get_post_interactions_collection(
    db: Any = Depends(get_mongo_database),
) -> Any:
    return db[settings.mongo_post_interactions_collection]


async def get_post_comments_collection(
    db: Any = Depends(get_mongo_database),
) -> Any:
    return db[settings.mongo_post_comments_collection]


async def get_notifications_collection(
    db: Any = Depends(get_mongo_database),
) -> Any:
    return db[settings.mongo_notifications_collection]


async def get_trends_collection(
    db: Any = Depends(get_mongo_database),
) -> Any:
    return db[settings.mongo_trends_collection]


async def get_history_collection(
    db: Any = Depends(get_mongo_database),
) -> Any:
    return db[settings.mongo_history_collection]