from __future__ import annotations

import base64
import json
from typing import Any


class InvalidFeedCursorError(ValueError):
    pass


def encode_feed_cursor(
    *,
    newsed_at: str,
    entity_id: str,
    entity_type: str,
) -> str:
    payload = {
        "newsedAt": newsed_at,
        "_id": entity_id,
        "entityType": entity_type,
    }

    raw = json.dumps(
        payload,
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")

    return base64.urlsafe_b64encode(raw).decode("utf-8").rstrip("=")


def decode_feed_cursor(cursor: str) -> dict[str, Any]:
    try:
        padding = "=" * (-len(cursor) % 4)
        raw = base64.urlsafe_b64decode((cursor + padding).encode("utf-8"))
        payload = json.loads(raw.decode("utf-8"))
    except Exception as exc:
        raise InvalidFeedCursorError("Cursor inválido.") from exc

    newsed_at = payload.get("newsedAt")
    entity_id = payload.get("_id")
    entity_type = payload.get("entityType")

    if not isinstance(newsed_at, str) or not newsed_at:
        raise InvalidFeedCursorError("Cursor inválido.")

    if not isinstance(entity_id, str) or not entity_id:
        raise InvalidFeedCursorError("Cursor inválido.")

    if entity_type not in {"news", "opinion"}:
        raise InvalidFeedCursorError("Cursor inválido.")

    return payload