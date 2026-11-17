"""Opaque keyset cursor helpers for notifications and history pagination."""

from __future__ import annotations

import base64
import json


class InvalidKeysetCursorError(ValueError):
    """Raised when a keyset cursor cannot be decoded or validated."""


def encode_keyset_cursor(*, sort_key: str, item_id: str) -> str:
    """Encode the last item position (sort key and id) in a URL-safe cursor."""
    payload = {"s": sort_key, "i": item_id}
    raw_payload = json.dumps(payload, separators=(",", ":")).encode("utf-8")

    return base64.urlsafe_b64encode(raw_payload).decode("ascii").rstrip("=")


def decode_keyset_cursor(cursor: str) -> tuple[str, str]:
    """Decode and validate a keyset cursor into `(sort_key, item_id)`."""
    try:
        padding = "=" * (-len(cursor) % 4)
        raw_payload = base64.urlsafe_b64decode(f"{cursor}{padding}")
        payload = json.loads(raw_payload.decode("utf-8"))
    except Exception as exc:
        raise InvalidKeysetCursorError("Invalid cursor.") from exc

    if not isinstance(payload, dict):
        raise InvalidKeysetCursorError("Invalid cursor.")

    sort_key = payload.get("s")
    item_id = payload.get("i")

    if not isinstance(sort_key, str):
        raise InvalidKeysetCursorError("Invalid cursor.")

    if not isinstance(item_id, str) or not item_id:
        raise InvalidKeysetCursorError("Invalid cursor.")

    return sort_key, item_id
