from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.featured_sources import router as featured_sources_router
from app.api.v1.forums import router as forums_router
from app.api.v1.health import router as health_router
from app.api.v1.lists import router as lists_router
from app.api.v1.media import router as media_router
from app.api.v1.post import router as post_router
from app.api.v1.users import router as users_router

api_router = APIRouter()

api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(featured_sources_router)
api_router.include_router(post_router)
api_router.include_router(forums_router)
api_router.include_router(lists_router)
api_router.include_router(media_router)
api_router.include_router(users_router)