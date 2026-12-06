"""Mapping helpers that turn forum documents into API responses."""

from __future__ import annotations

from typing import Any

from app.models.post import ForumResponse


def build_forum_response(
    document: dict[str, Any],
    *,
    is_member: bool,
) -> ForumResponse:
    """Build the public forum summary for one forum document."""
    forum_id = str(document.get("_id"))
    member_count = document.get("memberCount")

    # bool is an int subclass, but it is not a meaningful member count.
    if isinstance(member_count, bool) or not isinstance(member_count, int):
        member_count = None
    elif member_count < 0:
        member_count = None

    return ForumResponse.model_validate(
        {
            "_id": forum_id,
            "title": str(document.get("title") or "Forum"),
            "routeSlug": str(document.get("routeSlug") or forum_id),
            "bannerUrl": document.get("bannerUrl"),
            "bannerAlt": document.get("bannerAlt"),
            "description": str(document.get("description") or ""),
            "memberCount": member_count,
            "isMember": is_member,
        }
    )
