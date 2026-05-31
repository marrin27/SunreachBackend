"""Application entrypoint for the News Social API backend."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.staticfiles import StaticFiles

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.database.mongodb import close_mongodb, connect_mongodb
from app.middlewares.BloqueoIP.anti_abuse import AbuseGuard, GuardConfig
from app.middlewares.logs.errors import http_exception_handler, validation_exception_handler
from app.middlewares.logs.logging import LoggingMiddleware
from app.services.firebase import init_firebase
from app.services.rate_limit import limiter


settings = get_settings()


def _split_csv(value: Any) -> list[str]:
    """Normalize common CSV-style values into a list of strings."""
    if value is None:
        return []

    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]

    if isinstance(value, tuple):
        return [str(item).strip() for item in value if str(item).strip()]

    if isinstance(value, str):
        return [item.strip() for item in value.split(",") if item.strip()]

    return []


def _as_bool(value: Any, default: bool = False) -> bool:
    """Convert a value to boolean using common truthy string rules."""
    if value is None:
        return default

    if isinstance(value, bool):
        return value

    return str(value).strip().lower() in {"1", "true", "yes", "y", "on"}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize and tear down external application resources."""
    await connect_mongodb(app)

    # Firebase is optional and only initialized when explicitly enabled.
    if settings.firebase_enabled:
        init_firebase()

    try:
        yield
    finally:
        await close_mongodb(app)


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(429, _rate_limit_exceeded_handler)


cors_origins = _split_csv(settings.cors_allowed_origins)

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

abuse_config = GuardConfig(
    window=settings.abuse_window,
    threshold=settings.abuse_threshold,
    base_ban=settings.abuse_base_ban,
    ban_factor=settings.abuse_ban_factor,
)

app.add_middleware(AbuseGuard, config=abuse_config)
app.add_middleware(LoggingMiddleware)

app.add_exception_handler(StarletteHTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)

if settings.storage_driver.strip().lower() == "local":
    app.mount(
        settings.local_media_route,
        StaticFiles(directory=settings.local_media_dir, check_dir=False),
        name="simulated-media",
    )

app.include_router(api_router, prefix="/api/v1")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=_as_bool(settings.app_reload, default=True),
    )
