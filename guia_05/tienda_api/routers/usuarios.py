"""Registro, inicio de sesion y perfil de usuarios persistidos en SQLite."""

import re
import sqlite3
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, ConfigDict, Field, field_validator

from guia_05.tienda_api.database import obtener_conexion
from guia_05.tienda_api.seguridad import (
    MAXIMO_PASSWORD_BCRYPT_BYTES,
    UsuarioDB,
    buscar_usuario,
    crear_token,
    hashear_password,
    obtener_usuario_actual,
    verificar_password,
)


router = APIRouter(prefix="/auth", tags=["Autenticacion"])


class TokenRespuesta(BaseModel):
    access_token: str
    token_type: Literal["bearer"]


class UsuarioPublico(BaseModel):
    id: int
    correo: str
    rol: Literal["admin", "cliente"]


class RegistroEntrada(BaseModel):
    model_config = ConfigDict(extra="forbid")

    correo: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=6, max_length=72)

    @field_validator("correo")
    @classmethod
    def validar_correo(cls, correo: str) -> str:
        correo_normalizado = correo.strip().lower()
        if re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", correo_normalizado) is None:
            raise ValueError("El correo electronico no tiene un formato valido")
        return correo_normalizado

    @field_validator("password")
    @classmethod
    def validar_password_bcrypt(cls, password: str) -> str:
        if len(password.encode("utf-8")) > MAXIMO_PASSWORD_BCRYPT_BYTES:
            raise ValueError("La contrasena no puede superar 72 bytes")
        return password


def _usuario_publico(usuario: UsuarioDB) -> UsuarioPublico:
    return UsuarioPublico(
        id=usuario["id"],
        correo=usuario["correo"],
        rol=usuario["rol"],
    )


@router.post("/registro", response_model=UsuarioPublico, status_code=201)
def registrar_usuario(datos: RegistroEntrada) -> UsuarioPublico:
    password_hash = hashear_password(datos.password)
    conexion = obtener_conexion()
    try:
        cursor = conexion.execute(
            """
            INSERT INTO usuarios (correo, password_hash, rol)
            VALUES (?, ?, ?)
            """,
            (datos.correo, password_hash, "cliente"),
        )
        conexion.commit()
        return UsuarioPublico(
            id=cursor.lastrowid,
            correo=datos.correo,
            rol="cliente",
        )
    except sqlite3.IntegrityError as error:
        conexion.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El correo electronico ya esta registrado",
        ) from error
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


@router.post("/login", response_model=TokenRespuesta)
def iniciar_sesion(
    formulario: Annotated[OAuth2PasswordRequestForm, Depends()],
) -> TokenRespuesta:
    usuario = buscar_usuario(formulario.username)
    if usuario is None or not verificar_password(
        formulario.password,
        usuario["password_hash"],
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Correo o contrasena incorrectos",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return TokenRespuesta(
        access_token=crear_token(usuario["correo"]),
        token_type="bearer",
    )


@router.get("/yo", response_model=UsuarioPublico)
def consultar_perfil(
    usuario_actual: Annotated[UsuarioDB, Depends(obtener_usuario_actual)],
) -> UsuarioPublico:
    return _usuario_publico(usuario_actual)
