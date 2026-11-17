"""View-history models used by the API requests and responses."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.models.post import PostItem


class HistoryCreateRequest(BaseModel):
    """Body of `POST /history`."""

    postId: str = Field(min_length=1, max_length=64)


class HistoryCreateResponse(BaseModel):
    """Result of recording a view."""

    postId: str
    viewedAt: str


class HistoryItem(BaseModel):
    """One history entry; `post` is null when the post is no longer visible."""

    id: str = Field(alias="_id")
    postId: str
    viewedAt: str
    post: PostItem | None = None


class HistoryResponse(BaseModel):
    """Cursor-paginated history."""

    items: list[HistoryItem]
    nextCursor: str | None = None
    hasMore: bool = False
    limit: int
