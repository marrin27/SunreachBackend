"""Opaque cursor helpers for user pagination (discovery and people search)."""

from __future__ import annotations

import base64
import json


class InvalidUserCursorError(ValueError):
    """Raised when a user cursor cannot be decoded or validated."""


def encode_user_cursor(*, reputation: int | float, handle_normalized: str) -> str:
    """Encode the last item position in a URL-safe cursor."""
    payload = {"r": reputation, "h": handle_normalized}
    raw_payload = json.dumps(payload, separators=(",", ":")).encode("utf-8")

    return base64.urlsafe_b64encode(raw_payload).decode("ascii").rstrip("=")


def decode_user_cursor(cursor: str) -> tuple[int | float, str]:
    """Decode and validate a user pagination cursor."""
    try:
        padding = "=" * (-len(cursor) % 4)
        raw_payload = base64.urlsafe_b64decode(f"{cursor}{padding}")
        payload = json.loads(raw_payload.decode("utf-8"))
    except Exception as exc:
        raise InvalidUserCursorError("Invalid cursor.") from exc

    if not isinstance(payload, dict):
        raise InvalidUserCursorError("Invalid cursor.")

    reputation = payload.get("r")
    handle_normalized = payload.get("h")

    if isinstance(reputation, bool) or not isinstance(reputation, (int, float)):
        raise InvalidUserCursorError("Invalid cursor.")

    if not isinstance(handle_normalized, str) or not handle_normalized:
        raise InvalidUserCursorError("Invalid cursor.")

    return reputation, handle_normalized