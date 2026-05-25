"""Middleware that guards against abusive request patterns by IP address."""

from __future__ import annotations

import asyncio
import time
from collections import defaultdict, deque
from dataclasses import dataclass, field
from typing import Deque, Dict, Set

from fastapi import FastAPI, Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import get_settings


settings = get_settings()


@dataclass(slots=True)
class GuardConfig:
    """Configuration for the abuse guard middleware."""

    window: int = int(settings.abuse_window)
    threshold: int = int(settings.abuse_threshold)
    base_ban: int = int(settings.abuse_base_ban)
    ban_factor: float = float(settings.abuse_ban_factor)
    exclude_paths: Set[str] = field(default_factory=lambda: {"/health"})


# Each entry maps an HTTP status code to (threshold, should_ban).
ERROR_POLICY = {
    401: (5, True),
    422: (8, True),
    403: (5, True),
    404: (5, True),
    498: (5, True),
    500: (None, False),
    501: (None, False),
    502: (None, False),
    503: (None, False),
}


class AbuseGuard(BaseHTTPMiddleware):
    """Track error bursts per IP and temporarily ban abusive clients."""

    def __init__(self, app: FastAPI, config: GuardConfig | None = None) -> None:
        super().__init__(app)
        self.cfg = config or GuardConfig()
        self._errors: Dict[str, Deque[float]] = defaultdict(deque)
        self._bans: Dict[str, tuple[float, int]] = {}
        self._last_ban: Dict[str, tuple[float, float]] = {}
        self._lock = asyncio.Lock()

    async def dispatch(self, request: Request, call_next):
        """Inspect requests and apply bans when clients exceed error thresholds."""
        ip = request.client.host
        path = request.url.path
        now = time.monotonic()

        ban = self._bans.get(ip)
        if ban and ban[0] > now:
            return Response(
                "Too many failed attempts. Try again later.",
                status_code=403,
            )

        async with self._lock:
            ban = self._bans.get(ip)
            if ban and ban[0] > now:
                return Response(
                    "Too many failed attempts. Try again later.",
                    status_code=403,
                )
            self._prune(ip, now)

        response = await call_next(request)
        status_code = response.status_code

        if status_code == 401 and path == "/auth/login":
            threshold, should_ban = 5, True
        elif status_code == 401:
            threshold, should_ban = self.cfg.threshold, True
        else:
            threshold, should_ban = ERROR_POLICY.get(
                status_code,
                (self.cfg.threshold, True),
            )

        if should_ban and status_code >= 400 and path not in self.cfg.exclude_paths:
            async with self._lock:
                error_events = self._errors[ip]
                error_events.append(now)

                while error_events and now - error_events[0] > self.cfg.window:
                    error_events.popleft()

                strikes = self._calculate_strikes(ip, now)

                if threshold and len(error_events) >= threshold:
                    ban_seconds = self.cfg.base_ban * (
                        self.cfg.ban_factor ** (strikes - 1)
                    )
                    ban_until = now + ban_seconds
                    self._bans[ip] = (ban_until, strikes)
                    self._errors.pop(ip, None)
                    self._last_ban[ip] = (ban_until, ban_seconds)

        return response

    def _calculate_strikes(self, ip: str, now: float) -> int:
        """Increase strike count when a client relapses soon after a ban."""
        strikes = 1
        last_ban_info = self._last_ban.get(ip)

        if last_ban_info is None:
            return strikes

        ban_finished_at, last_ban_duration = last_ban_info
        elapsed_since_ban = now - ban_finished_at

        if elapsed_since_ban < last_ban_duration:
            _, previous_strikes = self._bans.get(ip, (now, 0))
            strikes = previous_strikes + 1

        return strikes

    def _prune(self, ip: str, now: float) -> None:
        """Remove old error records, expired bans, and stale strike memory."""
        error_events = self._errors.get(ip)

        if error_events:
            while error_events and now - error_events[0] > self.cfg.window:
                error_events.popleft()

            if not error_events:
                self._errors.pop(ip, None)

        for banned_ip, (until, _) in list(self._bans.items()):
            if until <= now:
                self._bans.pop(banned_ip, None)

        for remembered_ip, (ban_finished_at, ban_duration) in list(
            self._last_ban.items()
        ):
            if now - ban_finished_at > ban_duration:
                self._last_ban.pop(remembered_ip, None)
