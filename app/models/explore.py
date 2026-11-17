"""Explore (trends) models used by the API responses."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.models.user import FeaturedSource


class Trend(BaseModel):
    """One trending topic, as stored in the `trends` collection."""

    id: str = Field(alias="_id")
    tabId: str
    order: int
    topic: str
    description: str = ""
    media: str | None = None
    mediaAlt: str | None = None
    mentionsCount: int | None = None
    mentionsUnit: str | None = None
    activityLabel: str | None = None
    voices: list[FeaturedSource] = Field(default_factory=list)


class TrendListResponse(BaseModel):
    """List of trends (no cursor pagination in v0)."""

    items: list[Trend]
    limit: int
