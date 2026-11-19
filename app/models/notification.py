"""Notification models used by the API responses."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.models.post import PostItem
from app.models.user import FeaturedSource


class NotificationSource(BaseModel):
    """What a notification refers to."""

    kind: str
    postId: str | None = None
    commentId: str | None = None
    replyId: str | None = None


class NotificationReply(BaseModel):
    """The reply a "replies" notification points to."""

    id: str
    text: str
    createdAt: str | None = None
    author: FeaturedSource | None = None


class Notification(BaseModel):
    """One notification of the authenticated user (v0: read-only, seeded)."""

    id: str = Field(alias="_id")
    type: str
    eventText: str
    occurredAt: str | None = None
    source: NotificationSource
    actor: FeaturedSource | None = None
    post: PostItem | None = None
    reply: NotificationReply | None = None


class NotificationResponse(BaseModel):
    """Cursor-paginated notifications."""

    items: list[Notification]
    nextCursor: str | None = None
    hasMore: bool = False
    limit: int
