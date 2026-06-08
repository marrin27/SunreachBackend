from __future__ import annotations

"""MongoDB connection helpers and automatic index creation."""

from typing import Any

from fastapi import FastAPI
from pymongo import ASCENDING, DESCENDING, AsyncMongoClient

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
    """Ensure required MongoDB indexes exist for the configured collections."""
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
        name="uniq_user_handle_normalized",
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
    
    feeds_collection = db[settings.mongo_feeds_collection]
    follows_collection = db[settings.mongo_follows_collection]
    forum_memberships_collection = db[settings.mongo_forum_memberships_collection]
    forums_collection = db[settings.mongo_forums_collection]
    media_collection = db[settings.mongo_media_collection]
    feed_interactions_collection = db[settings.mongo_feed_interactions_collection]
    feed_comments_collection = db[settings.mongo_feed_comments_collection]

    await feeds_collection.create_index(
        [
            ("container.type", ASCENDING),
            ("container.id", ASCENDING),
            ("type", ASCENDING),
            ("publicId", ASCENDING),
        ],
        unique=True,
        name="uniq_feed_public_route",
    )

    await feeds_collection.create_index(
        [
            ("container.type", ASCENDING),
            ("container.id", ASCENDING),
            ("publishedAt", DESCENDING),
        ],
        name="idx_feeds_by_container_published",
    )

    await feeds_collection.create_index(
        [
            ("authorId", ASCENDING),
            ("publishedAt", DESCENDING),
        ],
        name="idx_feeds_by_author_published",
    )

    await feeds_collection.create_index(
        [
            ("visibility.scope", ASCENDING),
            ("type", ASCENDING),
            ("publishedAt", DESCENDING),
        ],
        name="idx_feeds_by_visibility_type_published",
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
        name="uniq_forum_route_slug",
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
            ("feedId", ASCENDING),
            ("userId", ASCENDING),
            ("kind", ASCENDING),
        ],
        unique=True,
        name="uniq_interaction_kind_per_user_per_feed",
    )

    await feed_interactions_collection.create_index(
        [
            ("feedId", ASCENDING),
            ("kind", ASCENDING),
            ("value", ASCENDING),
        ],
        name="idx_feed_interactions_feed_kind_value",
    )

    await feed_interactions_collection.create_index(
        [
            ("kind", ASCENDING),
            ("value", ASCENDING),
            ("userId", ASCENDING),
            ("createdAt", DESCENDING),
        ],
        name="idx_feed_interactions_kind_value_user_created",
    )

    await feed_comments_collection.create_index(
        [
            ("feedId", ASCENDING),
            ("parentComment", ASCENDING),
            ("createdAt", DESCENDING),
            ("_id", DESCENDING),
        ],
        name="idx_feed_comments_tree_created_id",
    )

    lists_collection = db["lists"]
    user_lists_collection = db["user_lists"]
    list_feeds_collection = db["list_feeds"]

    await lists_collection.create_index(
        [("createdByUserId", ASCENDING)],
        name="idx_lists_created_by_user",
    )
    await lists_collection.create_index(
        [("visibility", ASCENDING)],
        name="idx_lists_visibility",
    )

    await user_lists_collection.create_index(
        [("userId", ASCENDING), ("listId", ASCENDING)],
        unique=True,
        name="uniq_user_lists_user_id_list_id",
    )
    await user_lists_collection.create_index(
        [("userId", ASCENDING)],
        name="idx_user_lists_user_id",
    )

    await list_feeds_collection.create_index(
        [("listId", ASCENDING), ("position", ASCENDING)],
        name="idx_list_feeds_list_id_position",
    )
    await list_feeds_collection.create_index(
        [("listId", ASCENDING), ("feedId", ASCENDING)],
        unique=True,
        name="uniq_list_feeds_list_id_feed_id",
    )
