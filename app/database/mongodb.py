from __future__ import annotations

"""MongoDB connection helpers and automatic index creation."""

from typing import Any

from fastapi import FastAPI
from pymongo import ASCENDING, AsyncMongoClient

from app.core.config import get_settings


settings = get_settings()


async def connect_mongodb(app: FastAPI) -> None:
    """Create an async MongoDB client and connect it to the FastAPI app state."""

    client = AsyncMongoClient(settings.mongo_uri)

    try:
        await client.admin.command("ping")

        db = client[settings.mongo_db_name]

        app.state.mongo_client = client
        app.state.mongo_db = db

        await create_mongodb_indexes(db)
    except Exception:
        await client.close()
        raise


async def close_mongodb(app: FastAPI) -> None:
    """Close the MongoDB client connection stored in the app state."""
    client = getattr(app.state, "mongo_client", None)

    if client is not None:
        await client.close()

    app.state.mongo_client = None
    app.state.mongo_db = None


async def ping_mongodb(app: FastAPI) -> None:
    """Execute a ping against MongoDB to verify connectivity."""
    client = getattr(app.state, "mongo_client", None)

    if client is None:
        raise RuntimeError("MongoDB is not initialized.")

    await client.admin.command("ping")


async def create_mongodb_indexes(db: Any) -> None:
    """Ensure required MongoDB indexes exist for the users collection."""
    users_collection = db[settings.mongo_users_collection]

    await users_collection.create_index(
        [("emailNormalized", ASCENDING)],
        unique=True,
        name="uniq_users_email_normalized",
        partialFilterExpression={"emailNormalized": {"$type": "string"}},
    )

    await users_collection.create_index(
        [("handleNormalized", ASCENDING)],
        unique=True,
        name="uniq_users_handle_normalized",
        partialFilterExpression={"handleNormalized": {"$type": "string"}},
    )

    await users_collection.create_index(
        [("isActive", ASCENDING)],
        name="idx_users_is_active",
    )
    
    refresh_tokens_collection = db[settings.mongo_refresh_tokens_collection]

    await refresh_tokens_collection.create_index(
        [("tokenHash", ASCENDING)],
        unique=True,
        name="uniq_refresh_tokens_token_hash",
    )

    await refresh_tokens_collection.create_index(
        [("userId", ASCENDING)],
        name="idx_refresh_tokens_user_id",
    )

    await refresh_tokens_collection.create_index(
        [("familyId", ASCENDING)],
        name="idx_refresh_tokens_family_id",
    )

    await refresh_tokens_collection.create_index(
        [("expiresAt", ASCENDING)],
        name="idx_refresh_tokens_expires_at",
    )

    await refresh_tokens_collection.create_index(
        [("revokedAt", ASCENDING)],
        name="idx_refresh_tokens_revoked_at",
    )
    
    news_collection = db[settings.mongo_news_collection]
    opinions_collection = db[settings.mongo_opinions_collection]
    follows_collection = db[settings.mongo_follows_collection]
    forum_memberships_collection = db[settings.mongo_forum_memberships_collection]
    forums_collection = db[settings.mongo_forums_collection]
    media_collection = db[settings.mongo_media_collection]
    feed_interactions_collection = db[settings.mongo_feed_interactions_collection]

    await news_collection.create_index(
        [
            ("author", 1),
            ("newsedAt", -1),
            ("_id", -1),
        ],
        name="idx_news_author_newsed_at_id",
    )

    await news_collection.create_index(
        [
            ("scope.forum", 1),
            ("newsedAt", -1),
            ("_id", -1),
        ],
        name="idx_news_forum_newsed_at_id",
    )

    await opinions_collection.create_index(
        [
            ("author", 1),
            ("status", 1),
            ("newsedAt", -1),
            ("_id", -1),
        ],
        name="idx_opinions_author_status_newsed_at_id",
    )

    await opinions_collection.create_index(
        [
            ("scope.forum", 1),
            ("status", 1),
            ("newsedAt", -1),
            ("_id", -1),
        ],
        name="idx_opinions_forum_status_newsed_at_id",
    )

    await follows_collection.create_index(
        [
            ("follower", 1),
            ("status", 1),
            ("following", 1),
        ],
        name="idx_follows_follower_status_following",
    )

    await forum_memberships_collection.create_index(
        [
            ("profile", 1),
            ("status", 1),
            ("forum", 1),
        ],
        name="idx_forum_memberships_profile_status_forum",
    )

    await forums_collection.create_index(
        [
            ("routeSlug", 1),
        ],
        unique=True,
        name="uniq_forums_route_slug",
    )

    await media_collection.create_index(
        [("id", ASCENDING)],
        unique=True,
        name="uniq_media_id",
    )

    await media_collection.create_index(
        [("status", ASCENDING)],
        name="idx_media_status",
    )

    await media_collection.create_index(
        [("created_at", ASCENDING)],
        name="idx_media_created_at",
    )

    await feed_interactions_collection.create_index(
        [
            ("postId", ASCENDING),
            ("userId", ASCENDING),
            ("kind", ASCENDING),
        ],
        unique=True,
        name="uniq_feed_interaction_post_user_kind",
    )

    await feed_interactions_collection.create_index(
        [
            ("userId", ASCENDING),
            ("kind", ASCENDING),
            ("value", ASCENDING),
            ("createdAt", -1),
        ],
        name="idx_feed_interaction_user_kind_value_created_at",
    )

    await feed_interactions_collection.create_index(
        [
            ("postId", ASCENDING),
            ("kind", ASCENDING),
            ("value", ASCENDING),
        ],
        name="idx_feed_interaction_post_kind_value",
    )
