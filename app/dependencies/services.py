"""Dependency factories that wire repositories, storage, and services."""

from __future__ import annotations

from typing import Any

from fastapi import Depends

from app.dependencies.mongodb import (
    get_follows_collection,
    get_forum_memberships_collection,
    get_forums_collection,
    get_history_collection,
    get_list_posts_collection,
    get_lists_collection,
    get_media_collection,
    get_notifications_collection,
    get_post_comments_collection,
    get_post_interactions_collection,
    get_posts_collection,
    get_refresh_tokens_collection,
    get_saved_lists_collection,
    get_trends_collection,
    get_users_collection,
)
from app.repositories.history_repository import HistoryRepository
from app.repositories.lists_repository import ListsRepository
from app.repositories.media_repository import MediaRepository
from app.repositories.notifications_repository import NotificationsRepository
from app.repositories.post_comments_repository import PostCommentsRepository
from app.repositories.post_interactions_repository import PostInteractionsRepository
from app.repositories.post_repository import PostRepository
from app.repositories.refresh_tokens_repository import RefreshTokensRepository
from app.repositories.subscriptions_repository import SubscriptionsRepository
from app.repositories.trends_repository import TrendsRepository
from app.repositories.users_repository import UsersRepository
from app.services.auth_service import AuthService
from app.services.explore_service import ExploreService
from app.services.forum_service import ForumService
from app.services.history_service import HistoryService
from app.services.list_service import ListService
from app.services.media_service import MediaService
from app.services.media_storage import MediaStorage, build_media_storage
from app.services.notification_service import NotificationService
from app.services.post_interaction_service import PostInteractionService
from app.services.post_service import PostService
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


def get_post_interactions_repository(
    post_interactions_collection: Any = Depends(get_post_interactions_collection),
) -> PostInteractionsRepository:
    """Build the post-interaction repository."""
    return PostInteractionsRepository(post_interactions_collection)


def get_post_comments_repository(
    post_comments_collection: Any = Depends(get_post_comments_collection),
) -> PostCommentsRepository:
    """Build the post-comments repository."""
    return PostCommentsRepository(post_comments_collection)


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
    saved_lists_collection: Any = Depends(get_saved_lists_collection),
    list_posts_collection: Any = Depends(get_list_posts_collection),
) -> ListsRepository:
    """Build the list and list-post repository."""
    return ListsRepository(
        lists_collection=lists_collection,
        saved_lists_collection=saved_lists_collection,
        list_posts_collection=list_posts_collection,
    )


def get_post_repository(
    posts_collection: Any = Depends(get_posts_collection),
    users_collection: Any = Depends(get_users_collection),
    forums_collection: Any = Depends(get_forums_collection),
) -> PostRepository:
    """Build the post repository with its source collections."""
    return PostRepository(
        posts_collection=posts_collection,
        users_collection=users_collection,
        forums_collection=forums_collection,
    )


def get_list_service(
    lists_repository: ListsRepository = Depends(get_lists_repository),
    post_repository: PostRepository = Depends(get_post_repository),
    users_repository: UsersRepository = Depends(get_users_repository),
) -> ListService:
    """Build the list service for list and list-post operations."""
    return ListService(
        lists_repository=lists_repository,
        post_repository=post_repository,
        users_repository=users_repository,
    )


def get_post_interaction_service(
    post_repository: PostRepository = Depends(get_post_repository),
    subscriptions_repository: SubscriptionsRepository = Depends(
        get_subscriptions_repository
    ),
    post_interactions_repository: PostInteractionsRepository = Depends(
        get_post_interactions_repository
    ),
) -> PostInteractionService:
    """Build the post-interaction service."""
    return PostInteractionService(
        post_repository=post_repository,
        subscriptions_repository=subscriptions_repository,
        post_interactions_repository=post_interactions_repository,
    )


def get_post_service(
    post_repository: PostRepository = Depends(get_post_repository),
    post_comments_repository: PostCommentsRepository = Depends(
        get_post_comments_repository
    ),
    subscriptions_repository: SubscriptionsRepository = Depends(
        get_subscriptions_repository
    ),
    post_interactions_repository: PostInteractionsRepository = Depends(
        get_post_interactions_repository
    ),
) -> PostService:
    """Build the personalized post service."""
    return PostService(
        post_repository=post_repository,
        post_comments_repository=post_comments_repository,
        subscriptions_repository=subscriptions_repository,
        post_interactions_repository=post_interactions_repository,
    )


def get_forum_service(
    post_repository: PostRepository = Depends(get_post_repository),
    subscriptions_repository: SubscriptionsRepository = Depends(
        get_subscriptions_repository
    ),
) -> ForumService:
    """Build the forum service for detail, discovery and search."""
    return ForumService(
        post_repository=post_repository,
        subscriptions_repository=subscriptions_repository,
    )


def get_user_service(
    post_repository: PostRepository = Depends(get_post_repository),
    users_repository: UsersRepository = Depends(get_users_repository),
    subscriptions_repository: SubscriptionsRepository = Depends(
        get_subscriptions_repository
    ),
) -> UserService:
    """Build the user profile service."""
    return UserService(
        users_repository=users_repository,
        post_repository=post_repository,
        subscriptions_repository=subscriptions_repository,
    )


def get_trends_repository(
    trends_collection: Any = Depends(get_trends_collection),
) -> TrendsRepository:
    """Build the trends repository."""
    return TrendsRepository(trends_collection)


def get_notifications_repository(
    notifications_collection: Any = Depends(get_notifications_collection),
) -> NotificationsRepository:
    """Build the notifications repository."""
    return NotificationsRepository(notifications_collection)


def get_history_repository(
    history_collection: Any = Depends(get_history_collection),
) -> HistoryRepository:
    """Build the view-history repository."""
    return HistoryRepository(history_collection)


def get_explore_service(
    trends_repository: TrendsRepository = Depends(get_trends_repository),
    users_repository: UsersRepository = Depends(get_users_repository),
    post_service: PostService = Depends(get_post_service),
) -> ExploreService:
    """Build the explore (trends) service."""
    return ExploreService(
        trends_repository=trends_repository,
        users_repository=users_repository,
        post_service=post_service,
    )


def get_notification_service(
    notifications_repository: NotificationsRepository = Depends(
        get_notifications_repository
    ),
    users_repository: UsersRepository = Depends(get_users_repository),
    post_comments_repository: PostCommentsRepository = Depends(
        get_post_comments_repository
    ),
    post_service: PostService = Depends(get_post_service),
) -> NotificationService:
    """Build the notification service."""
    return NotificationService(
        notifications_repository=notifications_repository,
        users_repository=users_repository,
        post_comments_repository=post_comments_repository,
        post_service=post_service,
    )


def get_history_service(
    history_repository: HistoryRepository = Depends(get_history_repository),
    post_service: PostService = Depends(get_post_service),
) -> HistoryService:
    """Build the view-history service."""
    return HistoryService(
        history_repository=history_repository,
        post_service=post_service,
    )