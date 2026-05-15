from __future__ import annotations

"""Autenticación y helpers JWT.

Se unifica la lógica de decodificación en `verify_jwt_token()` para que pueda ser
reutilizada tanto por los endpoints FastAPI (`Depends`) como por el gateway
WebSocket.
"""

from datetime import datetime, timedelta, timezone
from typing import Annotated, Dict
import secrets
import mysql.connector
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt

from app.configuraciones.general_config import get_settings
from ..database.connection import get_db_connection
from app.middlewares.logs.logger_app import intento_acceso_sin_permiso

settings = get_settings()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


# ---------------------------------------------------------------------------
# utilidades básicas
# ---------------------------------------------------------------------------

def hash_token(token: str) -> str:
    """Devuelve SHA‑256 del token para búsquedas en revocación."""
    import hashlib

    return hashlib.sha256(token.encode()).hexdigest()


def crear_token(data: Dict) -> str:
    """Genera un JWT con expiración configurable."""
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


# ---------------------------------------------------------------------------
# Objeto ligero de usuario (para WebSocket gateway y dependencias)
# ---------------------------------------------------------------------------

class AuthUser:
    __slots__ = ("id", "role")

    def __init__(self, user_id: str | int, role: str):
        self.id = user_id
        self.role = role

    def __repr__(self) -> str:  # debug friendly
        return f"AuthUser(id={self.id}, role='{self.role}')"


# ---------------------------------------------------------------------------
# Función reutilizable de verificación JWT
# ---------------------------------------------------------------------------

def verify_jwt_token(token: str) -> AuthUser:
    """Decodifica y valida un JWT.

    * Lanza ``ValueError`` si está corrupto, expirado o incompleto.
    * **No** consulta BD; sólo valida firma, expiración y estructura.
    """

    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    except JWTError as exc:
        raise ValueError("token corrupto o no decodificable") from exc

    user_id = payload.get("sub")
    role = payload.get("rol")
    exp_timestamp = payload.get("exp")

    if not user_id or not role or not exp_timestamp:
        raise ValueError("token incompleto o mal formado")

    # Comprobar expiración manualmente para lanzar ValueError coherente
    if datetime.now(timezone.utc).timestamp() > exp_timestamp:
        raise ValueError("token expirado")
    return AuthUser(user_id, role)



# ---------------------------------------------------------------------------
# Dependencia FastAPI: valida + consulta revocación / permisos
# ---------------------------------------------------------------------------

def get_current_specialist(
    request: Request,
    token: Annotated[str, Depends(oauth2_scheme)],
) -> Dict:
    """Extrae y valida el especialista desde el JWT.

    – Usa ``verify_jwt_token`` para la parte criptográfica.
    – Comprueba revocación y rol en BD.
    – Registra incidentes de seguridad.
    """

    client_ip = request.client.host
    client_port = request.client.port
    metodo = request.method
    ruta = request.url.path

    # 1. Validar firma y campos obligatorios
    try:
        user = verify_jwt_token(token)
    except ValueError as err:
        intento_acceso_sin_permiso(
            user_id="unknown",
            motivo=str(err),
            ip=client_ip,
            puerto=str(client_port),
            metodo=metodo,
            ruta=ruta,
        )
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Recurso no encontrado")

    # 2. Verificar revocación y rol permitido
    conn = None
    try:
        token_hash = hash_token(token)
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # token revocado: tabla y campo adaptados
        cursor.execute("SELECT 1 FROM TOK_token_revocado WHERE TOK_hash = %s", (token_hash,))
        if cursor.fetchone():
            intento_acceso_sin_permiso(
                user_id=str(user.id),
                motivo="token revocado",
                ip=client_ip,
                puerto=str(client_port),
                metodo=metodo,
                ruta=ruta,
            )
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Recurso no encontrado")

        # rol permitido
        if user.role not in ("Medico", "Farmaceutico"):
            intento_acceso_sin_permiso(
                user_id=str(user.id),
                motivo=f"rol no autorizado ({user.role})",
                ip=client_ip,
                puerto=str(client_port),
                metodo=metodo,
                ruta=ruta,
            )
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Recurso no encontrado")

        return {"user_id": user.id, "rol": user.role, "token": token}

    except mysql.connector.Error as err:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno")
    finally:
        if conn and conn.is_connected():
            conn.close()

def get_admin(
    request: Request,
    token: Annotated[str, Depends(oauth2_scheme)],
) -> Dict:
    client_ip = request.client.host
    client_port = request.client.port
    metodo = request.method
    ruta = request.url.path

    # 1. Validar firma y campos obligatorios
    try:
        user = verify_jwt_token(token)
    except ValueError as err:
        intento_acceso_sin_permiso(
            user_id="unknown",
            motivo=str(err),
            ip=client_ip,
            puerto=str(client_port),
            metodo=metodo,
            ruta=ruta,
        )
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Recurso no encontrado")

    user_id = user.id
    role = user.role

    # 2. Verificar revocación y que sea Admin
    conn = None
    try:
        token_hash = hash_token(token)
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT 1 FROM TOK_token_revocado WHERE TOK_hash = %s", (token_hash,))
        if cursor.fetchone():
            intento_acceso_sin_permiso(
                user_id=str(user_id),
                motivo="token revocado",
                ip=client_ip,
                puerto=str(client_port),
                metodo=metodo,
                ruta=ruta,
            )
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Recurso no encontrado")
        if role != "Admin":
            intento_acceso_sin_permiso(
                user_id=str(user_id),
                motivo=f"rol no autorizado ({role})",
                ip=client_ip,
                puerto=str(client_port),
                metodo=metodo,
                ruta=ruta,
            )
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Recurso no encontrado")
        return {"user_id": user_id, "rol": role, "token": token}
    except Exception:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error interno")
    finally:
        if conn and conn.is_connected():
            conn.close()

def crear_refresh_token():
    return secrets.token_urlsafe(64)
