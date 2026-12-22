from __future__ import annotations

from typing import Any

from fastapi import FastAPI
from pymongo import ASCENDING, DESCENDING, AsyncMongoClient

from app.core.config import get_settings

"""MongoDB connection helpers and automatic index creation."""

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

    # Legacy/imported users may lack normalized fields; only normalized string
    # values participate in these uniqueness constraints.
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
    
    posts_collection = db[settings.mongo_posts_collection]
    follows_collection = db[settings.mongo_follows_collection]
    forum_memberships_collection = db[settings.mongo_forum_memberships_collection]
    forums_collection = db[settings.mongo_forums_collection]
    media_collection = db[settings.mongo_media_collection]
    post_interactions_collection = db[settings.mongo_post_interactions_collection]
    post_comments_collection = db[settings.mongo_post_comments_collection]

    await posts_collection.create_index(
        [
            ("container.type", ASCENDING),
            ("container.id", ASCENDING),
            ("type", ASCENDING),
            ("publicId", ASCENDING),
        ],
        unique=True,
        name="uniq_post_public_route",
    )

    await posts_collection.create_index(
        [
            ("container.type", ASCENDING),
            ("container.id", ASCENDING),
            ("publishedAt", DESCENDING),
        ],
        name="idx_posts_by_container_published",
    )

    await posts_collection.create_index(
        [
            ("authorId", ASCENDING),
            ("publishedAt", DESCENDING),
        ],
        name="idx_posts_by_author_published",
    )

    await posts_collection.create_index(
        [
            ("visibility.scope", ASCENDING),
            ("type", ASCENDING),
            ("publishedAt", DESCENDING),
        ],
        name="idx_posts_by_visibility_type_published",
    )

    # Enforce one follow per ordered user pair in MongoDB itself; an
    # application-side check alone would still allow concurrent duplicates.
    await follows_collection.create_index(
        [
            ("followerId", 1),
            ("followedId", 1),
        ],
        unique=True,
        name="uniq_follows_follower_followed",
    )

    await forum_memberships_collection.create_index(
        [
            ("userId", 1),
            ("status", 1),
            ("forumId", 1),
        ],
        name="idx_forum_memberships_user_status_forum",
    )

    await forums_collection.create_index(
        [
            ("routeSlug", 1),
        ],
        unique=True,
        name="uniq_forum_forum_id",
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

    # This unique key backs one vote and one repost per user/post, while still
    # allowing both interaction kinds for the same pair.
    await post_interactions_collection.create_index(
        [
            ("postId", ASCENDING),
            ("userId", ASCENDING),
            ("kind", ASCENDING),
        ],
        unique=True,
        name="uniq_interaction_kind_per_user_per_post",
    )

    await post_interactions_collection.create_index(
        [
            ("postId", ASCENDING),
            ("kind", ASCENDING),
            ("value", ASCENDING),
        ],
        name="idx_post_interactions_post_kind_value",
    )

    await post_interactions_collection.create_index(
        [
            ("kind", ASCENDING),
            ("value", ASCENDING),
            ("userId", ASCENDING),
            ("createdAt", DESCENDING),
        ],
        name="idx_post_interactions_kind_value_user_created",
    )

    await post_comments_collection.create_index(
        [
            ("postId", ASCENDING),
            ("parentComment", ASCENDING),
            ("createdAt", DESCENDING),
            ("_id", DESCENDING),
        ],
        name="idx_post_comments_tree_created_id",
    )

    lists_collection = db[settings.mongo_user_lists_collection]
    saved_lists_collection = db[settings.mongo_saved_lists_collection]
    list_posts_collection = db[settings.mongo_list_posts_collection]

    await lists_collection.create_index(
        [("createdByUserId", ASCENDING)],
        name="idx_lists_created_by_user",
    )
    await lists_collection.create_index(
        [("visibility", ASCENDING)],
        name="idx_lists_visibility",
    )

    # Ignore legacy records without a complete string relationship key.
    await saved_lists_collection.create_index(
        [("userId", ASCENDING), ("listId", ASCENDING)],
        unique=True,
        name="uniq_saved_lists_user_id_list_id",
        partialFilterExpression={
            "userId": {"$type": "string"},
            "listId": {"$type": "string"},
        },
    )
    await saved_lists_collection.create_index(
        [("userId", ASCENDING)],
        name="idx_saved_lists_user_id",
    )

    await list_posts_collection.create_index(
        [("listId", ASCENDING), ("position", ASCENDING)],
        name="idx_list_posts_list_id_position",
    )
    # Preserve compatibility with incomplete imported relation documents.
    await list_posts_collection.create_index(
        [("listId", ASCENDING), ("postId", ASCENDING)],
        unique=True,
        name="uniq_list_posts_list_id_post_id",
        partialFilterExpression={
            "listId": {"$type": "string"},
            "postId": {"$type": "string"},
        },
    )

    notifications_collection = db[settings.mongo_notifications_collection]
    trends_collection = db[settings.mongo_trends_collection]
    history_collection = db[settings.mongo_history_collection]

    await notifications_collection.create_index(
        [
            ("recipientId", ASCENDING),
            ("occurredAt", DESCENDING),
            ("_id", DESCENDING),
        ],
        name="idx_notifications_recipient_occurred",
    )

    await trends_collection.create_index(
        [("tabId", ASCENDING), ("order", ASCENDING)],
        name="idx_trends_tab_order",
    )

    await history_collection.create_index(
        [("userId", ASCENDING), ("postId", ASCENDING)],
        unique=True,
        name="uniq_history_user_post",
    )
    await history_collection.create_index(
        [
            ("userId", ASCENDING),
            ("viewedAt", DESCENDING),
            ("_id", DESCENDING),
        ],
        name="idx_history_user_viewed",
    )