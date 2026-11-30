"""Hashes, tokens JWT y autorizacion respaldada por SQLite."""

import os
from datetime import datetime, timedelta, timezone
from typing import Annotated, Any, TypedDict

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jwt.exceptions import InvalidTokenError

from guia_05.tienda_api.database import obtener_conexion


ALGORITMO_JWT = "HS256"
DURACION_TOKEN_MINUTOS = 30
VARIABLE_CLAVE_JWT = "JWT_SECRET_KEY"
MAXIMO_PASSWORD_BCRYPT_BYTES = 72

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


class UsuarioDB(TypedDict):
    """Representacion interna de un usuario almacenado en SQLite."""

    id: int
    correo: str
    password_hash: str
    rol: str


def _obtener_clave_jwt() -> str:
    """Obtiene la clave de firma sin incluir secretos en el codigo fuente."""
    clave = os.getenv(VARIABLE_CLAVE_JWT)
    if not clave:
        raise RuntimeError(
            f"Debe configurar la variable de entorno {VARIABLE_CLAVE_JWT}."
        )
    return clave


def hashear_password(password: str) -> str:
    """Genera un hash bcrypt respetando su limite de 72 bytes."""
    password_bytes = password.encode("utf-8")
    if len(password_bytes) > MAXIMO_PASSWORD_BCRYPT_BYTES:
        raise ValueError("La contrasena supera el limite de 72 bytes de bcrypt")
    return bcrypt.hashpw(password_bytes, bcrypt.gensalt()).decode("utf-8")


def verificar_password(password: str, password_hash: str) -> bool:
    """Compara una contrasena con un hash bcrypt valido."""
    try:
        password_bytes = password.encode("utf-8")
        if len(password_bytes) > MAXIMO_PASSWORD_BCRYPT_BYTES:
            return False
        return bcrypt.checkpw(password_bytes, password_hash.encode("utf-8"))
    except (TypeError, ValueError):
        return False


def buscar_usuario(correo: str) -> UsuarioDB | None:
    """Consulta un usuario por correo y cierra la conexion al terminar."""
    conexion = obtener_conexion()
    try:
        fila = conexion.execute(
            """
            SELECT id, correo, password_hash, rol
            FROM usuarios
            WHERE correo = ?
            """,
            (correo.strip().lower(),),
        ).fetchone()
        if fila is None:
            return None
        return {
            "id": fila["id"],
            "correo": fila["correo"],
            "password_hash": fila["password_hash"],
            "rol": fila["rol"],
        }
    finally:
        conexion.close()


def crear_token(correo: str, expira_en: timedelta | None = None) -> str:
    """Crea un JWT HS256 identificado por correo y con expiracion limitada."""
    ahora = datetime.now(timezone.utc)
    duracion = (
        expira_en
        if expira_en is not None
        else timedelta(minutes=DURACION_TOKEN_MINUTOS)
    )
    contenido = {
        "sub": correo.strip().lower(),
        "iat": ahora,
        "exp": ahora + duracion,
    }
    return jwt.encode(
        contenido,
        _obtener_clave_jwt(),
        algorithm=ALGORITMO_JWT,
    )


def _error_credenciales() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="No se pudieron validar las credenciales",
        headers={"WWW-Authenticate": "Bearer"},
    )


def obtener_usuario_actual(
    token: Annotated[str, Depends(oauth2_scheme)],
) -> UsuarioDB:
    """Valida el JWT y vuelve a consultar el usuario y su rol en SQLite."""
    try:
        contenido: dict[str, Any] = jwt.decode(
            token,
            _obtener_clave_jwt(),
            algorithms=[ALGORITMO_JWT],
            options={"require": ["sub", "iat", "exp"]},
        )
        correo = contenido.get("sub")
        if not isinstance(correo, str):
            raise _error_credenciales()
    except InvalidTokenError as error:
        raise _error_credenciales() from error

    usuario = buscar_usuario(correo)
    if usuario is None:
        raise _error_credenciales()
    return usuario


def requerir_admin(
    usuario_actual: Annotated[UsuarioDB, Depends(obtener_usuario_actual)],
) -> UsuarioDB:
    """Autoriza exclusivamente al usuario cuyo rol actual sea admin."""
    if usuario_actual["rol"] != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Se requiere el rol administrador",
        )
    return usuario_actual
