"""Opaque cursor helpers for post pagination."""

from __future__ import annotations

import base64
import json

from app.models.post import PostEntityType


class InvalidPostCursorError(ValueError):
    """Raised when a post cursor cannot be decoded or validated."""


def encode_post_cursor(
    *,
    published_at: str,
    entity_id: str,
    entity_type: PostEntityType,
) -> str:
    """Encode the last item position in a URL-safe cursor."""
    payload = {
        "publishedAt": published_at,
        "_id": entity_id,
        "entityType": entity_type,
    }
    raw_payload = json.dumps(payload, separators=(",", ":")).encode("utf-8")

    return base64.urlsafe_b64encode(raw_payload).decode("ascii").rstrip("=")


def encode_comment_cursor(
    *,
    created_at: str,
    comment_id: str,
) -> str:
    """Encode the last comment position in a URL-safe cursor."""
    payload = {
        "createdAt": created_at,
        "_id": comment_id,
    }
    raw_payload = json.dumps(payload, separators=(",", ":")).encode("utf-8")

    return base64.urlsafe_b64encode(raw_payload).decode("ascii").rstrip("=")


def decode_post_cursor(cursor: str) -> dict[str, str]:
    """Decode and validate a post pagination cursor."""
    try:
        padding = "=" * (-len(cursor) % 4)
        raw_payload = base64.urlsafe_b64decode(f"{cursor}{padding}")
        payload = json.loads(raw_payload.decode("utf-8"))
    except Exception as exc:
        raise InvalidPostCursorError("Invalid cursor.") from exc

    if not isinstance(payload, dict):
        raise InvalidPostCursorError("Invalid cursor.")

    published_at = payload.get("publishedAt")
    entity_id = payload.get("_id")
    entity_type = payload.get("entityType")

    if not isinstance(published_at, str) or not published_at:
        raise InvalidPostCursorError("Invalid cursor.")

    if not isinstance(entity_id, str) or not entity_id:
        raise InvalidPostCursorError("Invalid cursor.")

    if entity_type not in {"news", "opinion"}:
        raise InvalidPostCursorError("Invalid cursor.")

    return {
        "publishedAt": published_at,
        "_id": entity_id,
        "entityType": entity_type,
    }


def decode_comment_cursor(cursor: str) -> dict[str, str]:
    """Decode and validate a comment pagination cursor."""
    try:
        padding = "=" * (-len(cursor) % 4)
        raw_payload = base64.urlsafe_b64decode(f"{cursor}{padding}")
        payload = json.loads(raw_payload.decode("utf-8"))
    except Exception as exc:
        raise InvalidPostCursorError("Invalid cursor.") from exc

    if not isinstance(payload, dict):
        raise InvalidPostCursorError("Invalid cursor.")

    created_at = payload.get("createdAt")
    comment_id = payload.get("_id")

    if not isinstance(created_at, str) or not created_at:
        raise InvalidPostCursorError("Invalid cursor.")

    if not isinstance(comment_id, str) or not comment_id:
        raise InvalidPostCursorError("Invalid cursor.")

    return {
        "createdAt": created_at,
        "_id": comment_id,
    }