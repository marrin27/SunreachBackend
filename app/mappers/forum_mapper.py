"""Mapping helpers that turn forum documents into API responses."""

from __future__ import annotations

from typing import Any

from app.models.post import ForumResponse


def _safe_count(value: Any) -> int | None:
    """Return a non-negative int counter, or None when it is not meaningful."""
    # bool is an int subclass, but it is not a meaningful count.
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return None

    return value


def _safe_string_list(value: Any) -> list[str]:
    """Return the non-empty strings of a stored list, in order."""
    if not isinstance(value, list):
        return []

    return [item.strip() for item in value if isinstance(item, str) and item.strip()]


def build_forum_response(
    document: dict[str, Any],
    *,
    is_member: bool,
    created_by: dict[str, Any] | None = None,
    members: list[dict[str, Any]] | None = None,
    my_role: str | None = None,
) -> ForumResponse:
    """Build the public forum response for one forum document.

    `created_by` and `members` are already-resolved user summaries: the forum
    document only stores ids, so the caller loads the users once for a batch.
    """
    forum_id = str(document.get("_id"))

    return ForumResponse.model_validate(
        {
            "_id": forum_id,
            "title": str(document.get("title") or "Forum"),
            "routeSlug": str(document.get("routeSlug") or forum_id),
            "bannerUrl": document.get("bannerUrl"),
            "bannerAlt": document.get("bannerAlt"),
            "description": str(document.get("description") or ""),
            "memberCount": _safe_count(document.get("memberCount")),
            "isMember": is_member,
            "myRole": my_role,
            "createdAt": document.get("createdAt"),
            "createdBy": created_by,
            "discussionCount": _safe_count(document.get("discussionCount")),
            "tabs": _safe_string_list(document.get("tabs")),
            "rules": _safe_string_list(document.get("rules")),
            "bannedHandles": _safe_string_list(document.get("bannedProfiles")),
            "members": members or [],
        }
    )
