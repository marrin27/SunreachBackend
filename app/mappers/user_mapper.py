from __future__ import annotations

from typing import Any

from app.models.user import FeaturedSource, FollowedUserSummary, PublicUserProfile

"""Utilities for converting raw user documents into public API profiles."""


def _safe_int(value: Any, default: int = 0) -> int:
    """Safely parse an integer value, returning the default if parsing fails."""
    try:
        parsed_value = int(value)
    except (TypeError, ValueError):
        return default

    return max(parsed_value, 0)


def _safe_str_or_none(value: Any) -> str | None:
    """Return a trimmed string or None if the value is missing or empty."""
    if value is None:
        return None

    parsed_value = str(value).strip()

    if not parsed_value:
        return None

    return parsed_value


def _build_joined(value: Any) -> dict[str, Any] | None:
    """Return `{"month": "June", "year": 2017}` or None.

    The profile UI formats the join date from a month (English name) and a
    year, so the stored structure is passed through instead of being
    flattened into a string. Incomplete or malformed values become None.
    """
    if not isinstance(value, dict):
        return None

    month = _safe_str_or_none(value.get("month"))
    year = value.get("year")

    # bool is an int subclass, but it is not a meaningful join year.
    if month is None or isinstance(year, bool):
        return None

    try:
        return {"month": month, "year": int(year)}
    except (TypeError, ValueError):
        return None


def _safe_list_of_strings(value: Any) -> list[str]:
    """Return a list of strings from a raw list-like value."""
    if not isinstance(value, list):
        return []

    return [str(item) for item in value if item is not None]


def _build_initials(display_name: str) -> str:
    """Build fallback initials from the display name."""
    clean_name = display_name.replace("@", " ").strip()
    parts = [part for part in clean_name.split() if part]

    if not parts:
        return "U"

    if len(parts) == 1:
        return parts[0][:2].upper()

    return f"{parts[0][0]}{parts[1][0]}".upper()


def _normalize_visible_handle(user_doc: dict[str, Any]) -> str:
    """Return the stored handle without a leading @, or a fallback identifier."""
    handle = user_doc.get("handle")

    if not handle:
        handle = (
            user_doc.get("handleNormalized")
            or user_doc.get("handle_normalized")
            or str(user_doc.get("_id", "user"))[-8:]
        )

    return str(handle).strip().lstrip("@")


def build_public_user_profile(user_doc: dict[str, Any]) -> PublicUserProfile:
    """Convert a raw user document into the public profile schema."""
    display_name = (
        user_doc.get("displayName")
        or user_doc.get("username")
        or user_doc.get("name")
        or user_doc.get("handle")
        or "User"
    )

    display_name = str(display_name)
    stats = user_doc.get("stats")

    if not isinstance(stats, dict):
        stats = {}

    public_user = {
        "_id": str(user_doc.get("_id")),
        "displayName": display_name,
        "handle": _normalize_visible_handle(user_doc),
        "initials": str(user_doc.get("initials") or _build_initials(display_name)),
        "avatarUrl": _safe_str_or_none(user_doc.get("avatarUrl")),
        "isVerified": bool(user_doc.get("isVerified", False)),
        "avatarColor": str(user_doc.get("avatarColor") or "#2563eb"),
        "coverImage": _safe_str_or_none(user_doc.get("coverImage")),
        "coverAlt": _safe_str_or_none(user_doc.get("coverAlt")),
        "bio": _safe_str_or_none(user_doc.get("bio")),
        "location": _safe_str_or_none(user_doc.get("location")),
        "website": _safe_str_or_none(user_doc.get("website")),
        "joined": _build_joined(user_doc.get("joined")),
        "stats": {
            "following": _safe_int(stats.get("following")),
            "followers": _safe_int(stats.get("followers")),
            "posts": _safe_int(stats.get("posts")),
            "forumMemberships": _safe_int(stats.get("forumMemberships")),
        },
        "reputation": _safe_int(user_doc.get("reputation")),
        "highlights": _safe_list_of_strings(user_doc.get("highlights")),
        "tags": _safe_list_of_strings(user_doc.get("tags")),
    }

    return PublicUserProfile.model_validate(public_user)


def build_listed_featured_source(user_doc: dict[str, Any]) -> FeaturedSource | None:
    """Build the compact profile used by discovery, search and explore.

    The handle is returned as stored (no leading `@`, original casing).
    Returns None when the document has no id or handle.
    """
    handle = str(
        user_doc.get("handle") or user_doc.get("handleNormalized") or ""
    ).strip().lstrip("@")
    user_id = user_doc.get("_id")

    if not handle or user_id is None:
        return None

    profile = build_public_user_profile(user_doc)

    return FeaturedSource(
        id=str(user_id),
        handle=handle,
        displayName=profile.displayName,
        initials=profile.initials,
        avatarUrl=profile.avatarUrl,
        bio=profile.bio or "",
    )


def build_followed_user_summary(user_doc: dict[str, Any]) -> FollowedUserSummary | None:
    """Build the minimal followed-user record (id, handle, name, avatar).

    Returns None when the document has no id or handle.
    """
    featured_source = build_listed_featured_source(user_doc)

    if featured_source is None:
        return None

    return FollowedUserSummary(
        id=featured_source.id,
        handle=featured_source.handle,
        displayName=featured_source.displayName,
        avatarUrl=featured_source.avatarUrl,
    )
