from __future__ import annotations

from pathlib import Path

from slowapi import Limiter
from slowapi.util import get_remote_address

from app.core.config import get_settings

settings = get_settings()

limiter = Limiter(
    key_func=get_remote_address,
    default_limits=[settings.rate_limit] if settings.rate_limit else [],
    config_filename=str(Path(__file__).with_name("slowapi.env")),
)
