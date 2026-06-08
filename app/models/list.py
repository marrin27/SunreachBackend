from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


ListVisibility = Literal["public", "private"]
ListSortCriteria = Literal[
    "recent",
    "oldest",
    "addedRecent",
    "addedFirst",
    "popular",
    "manual",
]


class ListCreateRequest(BaseModel):
    title: str
    description: str | None = None
    visibility: ListVisibility = "private"
    defaultSort: ListSortCriteria = "manual"


class ListResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str = Field(alias="_id")
    title: str
    description: str | None = None
    visibility: ListVisibility
    defaultSort: ListSortCriteria
    preview: dict[str, Any] | None = None
    createdByUserId: str
    createdAt: datetime
    updatedAt: datetime | None = None


class ListPageResponse(BaseModel):
    items: list[ListResponse]
    count: int


class ListFeedCreateRequest(BaseModel):
    listId: str
    feedId: str


class ListFeedPositionUpdateRequest(BaseModel):
    position: float


class ListFeedItemResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str = Field(alias="_id")
    listId: str
    feedId: str
    addedAt: datetime
    position: float
    feed: dict[str, Any] | None = None


class ListFeedsPageResponse(BaseModel):
    items: list[ListFeedItemResponse]
    count: int
    limit: int
    skip: int
