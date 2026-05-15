# app/utils/rate_limit.py
from slowapi import Limiter
from slowapi.util import get_remote_address
from app.configuraciones.general_config import get_settings

settings = get_settings()
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=[settings.RATE_LIMIT or "100/minute"],
)
