from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.models.user import FeaturedSource


class ListVisibility(StrEnum):
    PUBLIC = "public"
    PRIVATE = "private"


ListSortCriteria = Literal[
    "recent",
    "oldest",
    "addedRecent",
    "addedFirst",
    "popular",
    "manual",
]


class ListCreateRequest(BaseModel):
    name: str
    description: str = ""
    visibility: ListVisibility = ListVisibility.PRIVATE
    defaultSort: ListSortCriteria = "manual"


class ListResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str = Field(alias="_id")
    name: str
    description: str
    visibility: ListVisibility
    defaultSort: ListSortCriteria
    preview: dict[str, Any] | None = Field(
        default=None,
        description="The same post payload returned as items[].post by the list posts endpoint.",
    )
    newsCount: int = Field(
        default=0,
        description="Number of currently available posts attached to this list.",
    )
    createdByUserId: str
    createdBy: FeaturedSource | None = Field(
        default=None,
        description="Public identity of the list creator, inlined to avoid client hydration.",
    )
    createdAt: datetime
    updatedAt: datetime | None = None


class ListPageResponse(BaseModel):
    items: list[ListResponse]
    count: int


class ListPostPositionUpdateRequest(BaseModel):
    position: float


class ListPostItemResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str = Field(alias="_id")
    listId: str
    postId: str
    addedAt: datetime
    position: float
    post: dict[str, Any] | None = None


class ListPostsPageResponse(BaseModel):
    items: list[ListPostItemResponse]
    count: int
    limit: int
    skip: int