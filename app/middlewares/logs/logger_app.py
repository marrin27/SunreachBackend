import structlog
logger = structlog.get_logger("app_logger")


# =============================
# 📘 Peticiones HTTP
# =============================

def registrar_peticion_http(method: str, path: str, status: int, ip: str, port: int, user: str, user_agent: str, duration_ms: float):
    """
    Registra una petición HTTP exitosa en el logger configurado.
    """
    logger.info(
        f"[ACCESO] {method} {path} {status} - IP: {ip}:{port} - Usuario: {user} - Agente: \"{user_agent}\" - Duración: {duration_ms}ms"
    )

# =============================
# 🔐 Seguridad y Autenticación
# =============================

def intento_acceso_sin_permiso(user_id: str, motivo: str, ip: str, puerto: str, metodo: str, ruta: str):
    """
    Registra un intento de acceso no autorizado.
    """
    logger.warning(
        f"[ACCESO DENEGADO] {metodo} {ruta} - Usuario: {user_id} intentó acceder sin permisos - IP: {ip}:{puerto} MOTIVO: {motivo}"
    )

# =============================
# ⚠️ Errores HTTP y Validaciones
# =============================

def error_NoExiste(method: str, url: str, ip: str, port: int):
    """
    Registra rutas inexistentes (404 de FastAPI).
    """
    logger.warning(f"[RUTA INCORRECTA] - {method} {url} - IP: {ip}:{port}")

def error_http(status: int, method: str, url: str, ip: str, port: int, detalle: str = "-"):
    """
    Registra errores HTTP de la aplicación.
    """
    logger.warning(f"[{status}] - {method} {url} - IP: {ip}:{port} - Detalle: {detalle}")
