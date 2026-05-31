from __future__ import annotations

from datetime import date, datetime
from typing import Any

from bson import ObjectId

from app.models.feed import (
    FeedAuthorSummary,
    FeedForumSummary,
    FeedEntityType,
    FeedItem,
)


def _to_jsonable(value: Any) -> Any:
    """Convert MongoDB/Python-native values into JSON-safe values."""
    if isinstance(value, ObjectId):
        return str(value)

    if isinstance(value, datetime):
        return value.isoformat()

    if isinstance(value, date):
        return value.isoformat()

    if isinstance(value, list):
        return [_to_jsonable(item) for item in value]

    if isinstance(value, dict):
        return {
            str(key): _to_jsonable(inner_value)
            for key, inner_value in value.items()
        }

    return value


def _build_author_summary(
    author_doc: dict[str, Any] | None,
) -> FeedAuthorSummary | None:
    if not author_doc:
        return None

    return FeedAuthorSummary.model_validate(
        {
            "_id": str(author_doc.get("_id")),
            "displayName": str(author_doc.get("displayName") or "User"),
            "handle": str(author_doc.get("handle") or "@user"),
            "initials": str(author_doc.get("initials") or "U"),
            "avatarUrl": author_doc.get("avatarUrl"),
            "avatarColor": str(author_doc.get("avatarColor") or "#64748b"),
            "isVerified": bool(author_doc.get("isVerified", False)),
        }
    )


def _build_forum_summary(
    forum_doc: dict[str, Any] | None,
) -> FeedForumSummary | None:
    if not forum_doc:
        return None

    return FeedForumSummary.model_validate(
        {
            "_id": str(forum_doc.get("_id")),
            "title": str(forum_doc.get("title") or "Forum"),
            "routeSlug": str(forum_doc.get("routeSlug") or forum_doc.get("_id")),
            "bannerUrl": forum_doc.get("bannerUrl"),
            "bannerAlt": forum_doc.get("bannerAlt"),
        }
    )


def build_feed_item(
    *,
    entity_type: FeedEntityType,
    document: dict[str, Any],
    author_doc: dict[str, Any] | None,
    forum_doc: dict[str, Any] | None,
    include_all_pages: bool = False,
) -> FeedItem:
    """Build the public feed item envelope returned by feed endpoints."""
    jsonable_document = _to_jsonable(document)
    prepared_document = _prepare_feed_pages(
        document=jsonable_document,
        entity_type=entity_type,
        include_all_pages=include_all_pages,
    )

    return FeedItem(
        entityType=entity_type,
        entityId=str(prepared_document["_id"]),
        publicId=str(prepared_document.get("publicId") or ""),
        publishedAt=str(prepared_document.get("publishedAt") or ""),
        entity=prepared_document,
        author=_build_author_summary(author_doc),
        forum=_build_forum_summary(forum_doc),
    )


def _prepare_feed_pages(
    *,
    document: dict[str, Any],
    entity_type: FeedEntityType,
    include_all_pages: bool,
) -> dict[str, Any]:
    """Expose page count while hiding secondary pages from list responses."""
    data_key = "newsData" if entity_type == "news" else "opinionData"
    subtype_data = document.get(data_key)

    if not isinstance(subtype_data, dict):
        document["pageCount"] = 1
        return document

    pages = subtype_data.get("pages")

    if not isinstance(pages, list) or not pages:
        document["pageCount"] = 1
        return document

    document["pageCount"] = len(pages)

    if not include_all_pages:
        subtype_data["pages"] = pages[:1]

    return document
