"""Date/time helpers kept for compatibility with legacy callers."""

from __future__ import annotations

from datetime import date, datetime

import pytz


try:
    from dateutil.parser import isoparse

    _HAS_DATEUTIL = True
except ImportError:  # pragma: no cover
    _HAS_DATEUTIL = False


def _parse_iso_date(value: str) -> date:
    """Parse an ISO date string into a date object."""
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).date()
    except ValueError:
        pass

    if _HAS_DATEUTIL:
        try:
            return isoparse(value).date()
        except (ValueError, TypeError):
            pass

    raise ValueError(f"Invalid date format: {value!r}")


def now_spain() -> datetime:
    """Return the current Europe/Madrid time as a naive datetime."""
    tz = pytz.timezone("Europe/Madrid")

    return datetime.now(tz).replace(tzinfo=None)
