"""Dependency factories that wire repositories, storage, and services."""

from __future__ import annotations

from typing import Any

from fastapi import Depends

from app.dependencies.mongodb import (
    get_feed_comments_collection,
    get_feed_interactions_collection,
    get_feeds_collection,
    get_follows_collection,
    get_forum_memberships_collection,
    get_forums_collection,
    get_list_feeds_collection,
    get_lists_collection,
    get_media_collection,
    get_refresh_tokens_collection,
    get_user_lists_collection,
    get_users_collection,
)
from app.repositories.feed_comments_repository import FeedCommentsRepository
from app.repositories.feed_interactions_repository import FeedInteractionsRepository
from app.repositories.feed_repository import FeedRepository
from app.repositories.lists_repository import ListsRepository
from app.repositories.media_repository import MediaRepository
from app.repositories.refresh_tokens_repository import RefreshTokensRepository
from app.repositories.subscriptions_repository import SubscriptionsRepository
from app.repositories.users_repository import UsersRepository
from app.services.auth_service import AuthService
from app.services.feed_interaction_service import FeedInteractionService
from app.services.feed_service import FeedService
from app.services.list_service import ListService
from app.services.media_service import MediaService
from app.services.media_storage import MediaStorage, build_media_storage
from app.services.user_service import UserService


def get_users_repository(
    users_collection: Any = Depends(get_users_collection),
) -> UsersRepository:
    """Build the users repository for request-scoped dependency injection."""
    return UsersRepository(users_collection)


def get_refresh_tokens_repository(
    refresh_tokens_collection: Any = Depends(get_refresh_tokens_collection),
) -> RefreshTokensRepository:
    """Build the refresh-token repository."""
    return RefreshTokensRepository(refresh_tokens_collection)


def get_media_repository(
    media_collection: Any = Depends(get_media_collection),
) -> MediaRepository:
    """Build the media metadata repository."""
    return MediaRepository(media_collection)


def get_media_storage() -> MediaStorage:
    """Build the configured media storage backend."""
    return build_media_storage()


def get_media_service(
    media_repository: MediaRepository = Depends(get_media_repository),
    media_storage: MediaStorage = Depends(get_media_storage),
) -> MediaService:
    """Build the media service with its repository and storage adapter."""
    return MediaService(
        media_repository=media_repository,
        media_storage=media_storage,
    )


def get_feed_interactions_repository(
    feed_interactions_collection: Any = Depends(get_feed_interactions_collection),
) -> FeedInteractionsRepository:
    """Build the feed-interaction repository."""
    return FeedInteractionsRepository(feed_interactions_collection)


def get_feed_comments_repository(
    feed_comments_collection: Any = Depends(get_feed_comments_collection),
) -> FeedCommentsRepository:
    """Build the feed-comments repository."""
    return FeedCommentsRepository(feed_comments_collection)


def get_auth_service(
    users_repository: UsersRepository = Depends(get_users_repository),
    refresh_tokens_repository: RefreshTokensRepository = Depends(
        get_refresh_tokens_repository
    ),
) -> AuthService:
    """Build the authentication service."""
    return AuthService(
        users_repository=users_repository,
        refresh_tokens_repository=refresh_tokens_repository,
    )


def get_subscriptions_repository(
    follows_collection: Any = Depends(get_follows_collection),
    forum_memberships_collection: Any = Depends(get_forum_memberships_collection),
) -> SubscriptionsRepository:
    """Build the subscriptions repository."""
    return SubscriptionsRepository(
        follows_collection=follows_collection,
        forum_memberships_collection=forum_memberships_collection,
    )


def get_lists_repository(
    lists_collection: Any = Depends(get_lists_collection),
    user_lists_collection: Any = Depends(get_user_lists_collection),
    list_feeds_collection: Any = Depends(get_list_feeds_collection),
) -> ListsRepository:
    """Build the list and list-feed repository."""
    return ListsRepository(
        lists_collection=lists_collection,
        user_lists_collection=user_lists_collection,
        list_feeds_collection=list_feeds_collection,
    )


def get_feed_repository(
    feeds_collection: Any = Depends(get_feeds_collection),
    users_collection: Any = Depends(get_users_collection),
    forums_collection: Any = Depends(get_forums_collection),
) -> FeedRepository:
    """Build the feed repository with its source collections."""
    return FeedRepository(
        feeds_collection=feeds_collection,
        users_collection=users_collection,
        forums_collection=forums_collection,
    )


def get_list_service(
    lists_repository: ListsRepository = Depends(get_lists_repository),
    feed_repository: FeedRepository = Depends(get_feed_repository),
) -> ListService:
    """Build the list service for list and list-feed operations."""
    from app.services.list_service import ListService

    return ListService(
        lists_repository=lists_repository,
        feed_repository=feed_repository,
    )


def get_feed_interaction_service(
    feed_repository: FeedRepository = Depends(get_feed_repository),
    subscriptions_repository: SubscriptionsRepository = Depends(
        get_subscriptions_repository
    ),
    feed_interactions_repository: FeedInteractionsRepository = Depends(
        get_feed_interactions_repository
    ),
) -> FeedInteractionService:
    """Build the feed-interaction service."""
    return FeedInteractionService(
        feed_repository=feed_repository,
        subscriptions_repository=subscriptions_repository,
        feed_interactions_repository=feed_interactions_repository,
    )


def get_feed_service(
    feed_repository: FeedRepository = Depends(get_feed_repository),
    feed_comments_repository: FeedCommentsRepository = Depends(
        get_feed_comments_repository
    ),
    subscriptions_repository: SubscriptionsRepository = Depends(
        get_subscriptions_repository
    ),
    feed_interactions_repository: FeedInteractionsRepository = Depends(
        get_feed_interactions_repository
    ),
) -> FeedService:
    """Build the personalized feed service."""
    return FeedService(
        feed_repository=feed_repository,
        feed_comments_repository=feed_comments_repository,
        subscriptions_repository=subscriptions_repository,
        feed_interactions_repository=feed_interactions_repository,
    )


def get_user_service(
    feed_repository: FeedRepository = Depends(get_feed_repository),
    users_repository: UsersRepository = Depends(get_users_repository),
    subscriptions_repository: SubscriptionsRepository = Depends(
        get_subscriptions_repository
    ),
) -> UserService:
    """Build the user profile service."""
    return UserService(
        users_repository=users_repository,
        feed_repository=feed_repository,
        subscriptions_repository=subscriptions_repository,
    )
