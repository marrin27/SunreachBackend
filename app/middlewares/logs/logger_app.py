"""Structured logging helpers for API requests, security, and HTTP errors."""

import structlog
logger = structlog.get_logger("app_logger")


# =============================
# HTTP Requests
# =============================

def registrar_peticion_http(method: str, path: str, status: int, ip: str, port: int, user: str, user_agent: str, duration_ms: float):
    """Log a successful HTTP request to the configured structured logger."""
    logger.info(
        f"[ACCESO] {method} {path} {status} - IP: {ip}:{port} - Usuario: {user} - Agente: \"{user_agent}\" - Duración: {duration_ms}ms"
    )

# =============================
# Security and Authentication
# =============================

def intento_acceso_sin_permiso(user_id: str, motivo: str, ip: str, puerto: str, metodo: str, ruta: str):
    """Log an unauthorized access attempt with the relevant request details."""
    logger.warning(
        f"[ACCESO DENEGADO] {metodo} {ruta} - Usuario: {user_id} intentó acceder sin permisos - IP: {ip}:{puerto} MOTIVO: {motivo}"
    )

# =============================
# HTTP Errors and Validation
# =============================

def error_NoExiste(method: str, url: str, ip: str, port: int):
    """Log missing routes as 404 errors in the structured logger."""
    logger.warning(f"[RUTA INCORRECTA] - {method} {url} - IP: {ip}:{port}")

def error_http(status: int, method: str, url: str, ip: str, port: int, detalle: str = "-"):
    """Log HTTP errors with a status code and optional detail message."""
    logger.warning(f"[{status}] - {method} {url} - IP: {ip}:{port} - Detalle: {detalle}")
