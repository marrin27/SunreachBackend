from __future__ import annotations

"""Health and readiness probes for the API service."""

from fastapi import APIRouter, Request, status

from app.database.mongodb import ping_mongodb


router = APIRouter(tags=["health"])


@router.get(
    "/healthz",
    status_code=status.HTTP_200_OK,
)
async def healthz() -> dict[str, str]:
    return {
        "status": "ok",
        "service": "api",
    }


@router.get(
    "/readyz",
    status_code=status.HTTP_200_OK,
)
async def readyz(request: Request) -> dict[str, str]:
    await ping_mongodb(request.app)

    return {
        "status": "ready",
        "database": "mongodb",
    }