from __future__ import annotations

from datetime import date, datetime
from typing import Any

from bson import ObjectId

from app.models.post import (
    PostAuthorSummary,
    PostEntityType,
    PostForumSummary,
    PostItem,
)


def _to_jsonable(value: Any) -> Any:
    """Convert MongoDB/Python-native values into JSON-safe values."""
    if isinstance(value, ObjectId):
        return str(value)

    # datetime subclasses date, so handle it first to preserve the time component.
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
) -> PostAuthorSummary | None:
    if not author_doc:
        return None

    return PostAuthorSummary.model_validate(
        {
            "_id": str(author_doc.get("_id")),
            "displayName": str(author_doc.get("displayName") or "User"),
            "handle": str(author_doc.get("handle") or "user").strip().lstrip("@"),
            "initials": str(author_doc.get("initials") or "U"),
            "avatarUrl": author_doc.get("avatarUrl"),
            "isVerified": bool(author_doc.get("isVerified", False)),
        }
    )


def _build_forum_summary(
    forum_doc: dict[str, Any] | None,
) -> PostForumSummary | None:
    if not forum_doc:
        return None

    return PostForumSummary.model_validate(
        {
            "_id": str(forum_doc.get("_id")),
            "title": str(forum_doc.get("title") or "Forum"),
            "routeSlug": str(forum_doc.get("routeSlug") or forum_doc.get("_id")),
            "bannerUrl": forum_doc.get("bannerUrl"),
            "bannerAlt": forum_doc.get("bannerAlt"),
        }
    )


def build_post_item(
    *,
    entity_type: PostEntityType,
    document: dict[str, Any],
    author_doc: dict[str, Any] | None,
    forum_doc: dict[str, Any] | None,
    include_all_pages: bool = False,
) -> PostItem:
    """Build the public post item envelope returned by post endpoints."""
    jsonable_document = _to_jsonable(document)
    prepared_document = _prepare_post_pages(
        document=jsonable_document,
        entity_type=entity_type,
        include_all_pages=include_all_pages,
    )

    if entity_type == "news":
        prepared_document = _resolve_news_reputation(prepared_document)

    return PostItem(
        entityType=entity_type,
        entityId=str(prepared_document["_id"]),
        publicId=str(prepared_document.get("publicId") or ""),
        publishedAt=str(prepared_document.get("publishedAt") or ""),
        entity=prepared_document,
        author=_build_author_summary(author_doc),
        forum=_build_forum_summary(forum_doc),
    )


def _resolve_news_reputation(document: dict[str, Any]) -> dict[str, Any]:
    """Ensure every news item has a `reputation` object, WITHOUT
    recomputing status here.

    Status is written exactly once, at verdict time, by the classification
    job (see app/services/news_reputation.py's
    resolve_news_reputation_status — currently invoked by
    scripts/backfill_news_reputation_scores.py as a stand-in for that job).
    It is intentionally NOT recomputed on every read: a verdict reflects
    the score, signals, and threshold rules in effect at the moment it was
    produced, and must stay stable even if those rules are tuned later —
    otherwise old, already-judged content would silently reclassify itself
    the moment a threshold changes, which is the opposite of what a
    verdict should mean.

    This function only fills in an honest default for news items that
    have no verdict yet.
    """
    if not isinstance(document.get("reputation"), dict):
        document["reputation"] = {"status": "pending", "score": None}

    return document


def _prepare_post_pages(
    *,
    document: dict[str, Any],
    entity_type: PostEntityType,
    include_all_pages: bool,
) -> dict[str, Any]:
    """Expose page count while hiding secondary pages from list responses.

    `pageCount` always means "extra pages beyond the main one" (0 when the
    news has no extra pages) — never "total pages". Callers that want the
    total shown to the user (main page counts as page 1) must add 1
    themselves; this field never does it inconsistently on their behalf.
    """
    data_key = "newsData" if entity_type == "news" else "opinionData"
    subtype_data = document.get(data_key)

    pages = subtype_data.get("pages") if isinstance(subtype_data, dict) else None
    if not isinstance(pages, list):
        pages = []

    # pageCount means extra pages beyond the main one; default to 0 extra pages
    # when there's no explicit pages array (meaning just the main page exists)
    document["pageCount"] = len(pages) if isinstance(subtype_data, dict) and "pages" in subtype_data else 0

    if not include_all_pages and pages:
        subtype_data["pages"] = pages[:1]

    return document