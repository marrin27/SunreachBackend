"""Custom exception handlers for FastAPI HTTP and validation errors."""

from fastapi import Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from app.middlewares.logs.logger_app import error_NoExiste, error_http
import structlog

logger = structlog.get_logger("app_logger")

async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    """Handle HTTPExceptions in a structured JSON response and log the error."""
    req_id = getattr(request.state, "request_id", "n/a")
    structlog.contextvars.bind_contextvars(request_id=req_id)

    ip, port = request.client.host, request.client.port
    method, url = request.method, str(request.url)
    detail = str(exc.detail)

    # ------------ original error-handling logic ------------
    if exc.status_code == 404 and detail == "Not Found":
        error_NoExiste(method, url, ip, port)
    elif exc.status_code == 401 and detail != "Recurso no encontrado":
        error_http(401, method, url, ip, port, detail)
    else:
        error_http(exc.status_code, method, url, ip, port, detail)
    # --------------------------------------------

    # Additional structured log entry (optional)
    logger.warning("http.error",
                   status=exc.status_code,
                   detail=detail,
                   path=url,
                   ip=ip)

    # Return request ID header for client-side debugging
    resp = JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})
    resp.headers["X-Request-ID"] = req_id
    structlog.contextvars.clear_contextvars()
    return resp

async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle request validation errors and return details to the client."""
    req_id = getattr(request.state, "request_id", "n/a")

    ip, port = request.client.host, request.client.port
    error_http(422, request.method, str(request.url), ip, port)

    logger.warning("validation.error", path=str(request.url), errors=exc.errors())

    resp = JSONResponse(status_code=422, content={"detail": exc.errors()})
    resp.headers["X-Request-ID"] = req_id
    structlog.contextvars.clear_contextvars()
    return resp