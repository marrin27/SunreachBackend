from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass
from time import monotonic

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response


@dataclass(frozen=True)
class GuardConfig:
    window: int = 60
    threshold: int = 100
    base_ban: int = 300
    ban_factor: int = 2


class AbuseGuard(BaseHTTPMiddleware):
    """Simple in-memory request guard keyed by client host."""

    def __init__(self, app, config: GuardConfig) -> None:
        super().__init__(app)
        self.config = config
        self._requests: dict[str, deque[float]] = defaultdict(deque)
        self._banned_until: dict[str, float] = {}

    async def dispatch(self, request: Request, call_next) -> Response:
        if self.config.threshold <= 0 or self.config.window <= 0:
            return await call_next(request)

        # Wall-clock adjustments must not extend or shorten a request window.
        now = monotonic()
        client_id = self._client_id(request)
        banned_until = self._banned_until.get(client_id, 0.0)

        if banned_until > now:
            return JSONResponse(
                status_code=429,
                content={"detail": "Too many requests."},
                headers={"Retry-After": str(max(1, int(banned_until - now)))},
            )

        hits = self._requests[client_id]
        while hits and hits[0] <= now - self.config.window:
            hits.popleft()

        hits.append(now)

        if len(hits) > self.config.threshold:
            ban_seconds = max(1, self.config.base_ban * max(1, self.config.ban_factor))
            self._banned_until[client_id] = now + ban_seconds
            return JSONResponse(
                status_code=429,
                content={"detail": "Too many requests."},
                headers={"Retry-After": str(ban_seconds)},
            )

        return await call_next(request)

    @staticmethod
    def _client_id(request: Request) -> str:
        # A proxy must overwrite this header; otherwise clients can spoof their rate-limit key.
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            return forwarded_for.split(",", 1)[0].strip()

        if request.client is not None:
            return request.client.host

        return "unknown"
