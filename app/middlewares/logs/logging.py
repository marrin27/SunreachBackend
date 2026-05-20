"""Request logging middleware that attaches request IDs and logs HTTP metrics."""

import time
import uuid

import structlog
from fastapi import Request
from jwt.exceptions import InvalidTokenError
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.security import decode_token
from app.middlewares.logs.logger_app import registrar_peticion_http


logger = structlog.get_logger("app_logger")


class LoggingMiddleware(BaseHTTPMiddleware):
    """Middleware for adding request IDs and structured request logging."""

    def __init__(self, app):
        super().__init__(app)

    async def dispatch(self, request: Request, call_next):
        req_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        structlog.contextvars.bind_contextvars(request_id=req_id)
        request.state.request_id = req_id

        start = time.perf_counter_ns()
        response = await call_next(request)
        duration = (time.perf_counter_ns() - start) / 1_000_000

        user = "-"
        auth = request.headers.get("authorization", "")

        if auth.startswith("Bearer "):
            try:
                payload = decode_token(auth.split()[1], expected_type="access")
                user = payload.get("sub", "-")
            except (InvalidTokenError, IndexError):
                user = "invalid-token"

        registrar_peticion_http(
            request.method,
            request.url.path,
            response.status_code,
            request.client.host,
            request.client.port,
            user,
            request.headers.get("user-agent", "-"),
            round(duration, 2),
        )

        logger.info(
            "request.completed",
            method=request.method,
            path=request.url.path,
            status=response.status_code,
            ip=request.client.host,
            duration_ms=round(duration, 2),
        )

        response.headers["X-Request-ID"] = req_id
        structlog.contextvars.clear_contextvars()
        return response
