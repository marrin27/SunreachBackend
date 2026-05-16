from __future__ import annotations

"""Middleware that guards against abusive request patterns by tracking failed events per IP."""

import time
import asyncio
from collections import defaultdict, deque
from dataclasses import dataclass, field
from typing import Deque, Dict, Set
from app.core.config import get_settings
from fastapi import FastAPI, Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

settings = get_settings()

@dataclass(slots=True)
class GuardConfig:
    window: int = int(settings.ABUSE_WINDOW)
    threshold: int = int(settings.ABUSE_THRESHOLD)
    base_ban: int = int(settings.ABUSE_BASE_BAN)
    ban_factor: float = float(settings.ABUSE_BAN_FACTOR)
    exclude_paths: Set[str] = field(default_factory=lambda: {"/health"})

# Error policy defines how many events trigger a ban per status code.

ERROR_POLICY = {
    401: (5, True),
    422: (8, True),
    403: (5, True),
    404: (5, True),
    498: (5, True),
    500: (None, False), 501: (None, False), 502: (None, False), 503: (None, False),
}

class AbuseGuard(BaseHTTPMiddleware):
    """A middleware that tracks error events per IP and bans abusive clients."""

    def __init__(self, app: FastAPI, config: GuardConfig | None = None) -> None:
        super().__init__(app)
        self.cfg = config or GuardConfig()
        self._errors: Dict[str, Deque[float]] = defaultdict(deque)
        self._bans: Dict[str, tuple[float, int]] = {}  # {ip: (ban_until, strikes)}
        self._last_ban: Dict[str, tuple[float, float]] = {}  # {ip: (fin_ban, duracion_ultimo_ban)}
        self._lock = asyncio.Lock()

    async def dispatch(self, request: Request, call_next):
        """Inspect requests and potentially ban clients that exceed error thresholds."""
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

        # --- POLÍTICA POR CÓDIGO Y ENDPOINT ---
        status = response.status_code
        if status == 401 and path == "/auth/login":
            threshold, should_ban = 5, True
        elif status == 401:
            threshold, should_ban = self.cfg.threshold, True
        else:
            threshold, should_ban = ERROR_POLICY.get(status, (self.cfg.threshold, True))

        if (
            should_ban
            and status >= 400
            and path not in self.cfg.exclude_paths
        ):
            async with self._lock:
                dq = self._errors[ip]
                dq.append(now)
                while dq and now - dq[0] > self.cfg.window:
                    dq.popleft()

                # --- Strike logic with memory proportional to the last ban duration ---
                strikes = 1
                last_ban_info = self._last_ban.get(ip)
                if last_ban_info:
                    fin_ban, duracion_ban = last_ban_info
                    tiempo_desde_ban = now - fin_ban
                    # If the client has not relapsed before the previous ban duration expired, reset to strike 1
                    if tiempo_desde_ban < duracion_ban:
                        # Relapsed before the ban penalty period expired: increase severity
                        _, prev_strikes = self._bans.get(ip, (now, 0))
                        strikes = prev_strikes + 1

                if threshold and len(dq) >= threshold:
                    ban_seconds = self.cfg.base_ban * (self.cfg.ban_factor ** (strikes - 1))
                    ban_until = now + ban_seconds
                    self._bans[ip] = (ban_until, strikes)
                    self._errors.pop(ip, None)
                    self._last_ban[ip] = (ban_until, ban_seconds)

        return response

    def _prune(self, ip: str, now: float) -> None:
        """Remove old error records and expired bans from internal state."""
        dq = self._errors.get(ip)
        if dq:
            while dq and now - dq[0] > self.cfg.window:
                dq.popleft()
            if not dq:
                self._errors.pop(ip, None)
        for banned_ip, (until, _) in list(self._bans.items()):
            if until <= now:
                self._bans.pop(banned_ip, None)
        # Clean up memory for IPs that have behaved well for a long time (optional)
        for mem_ip, (fin_ban, duracion) in list(self._last_ban.items()):
            if now - fin_ban > duracion:
                self._last_ban.pop(mem_ip, None)
