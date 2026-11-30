"""CRUD de productos persistidos en SQLite."""

import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field, field_validator

from guia_05.tienda_api.database import obtener_conexion
from guia_05.tienda_api.seguridad import (
    UsuarioDB,
    obtener_usuario_actual,
    requerir_admin,
)


router = APIRouter(prefix="/productos", tags=["Productos"])


class ProductoBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombre: str = Field(min_length=1, max_length=100)
    precio: float = Field(gt=0, allow_inf_nan=False)
    categoria_id: int = Field(gt=0)

    @field_validator("nombre")
    @classmethod
    def validar_nombre(cls, nombre: str) -> str:
        nombre_limpio = nombre.strip()
        if not nombre_limpio:
            raise ValueError("El nombre no puede estar vacio")
        return nombre_limpio


class ProductoCrear(ProductoBase):
    stock: int = Field(default=0, ge=0)


class ProductoActualizar(ProductoBase):
    stock: int = Field(ge=0)


class ProductoPublico(BaseModel):
    id: int
    nombre: str
    precio: float
    stock: int
    categoria_id: int
    creado_por: str | None


class ProductoOperacion(BaseModel):
    mensaje: str
    producto: ProductoPublico


def _fila_a_producto(fila: sqlite3.Row) -> dict[str, object]:
    return dict(fila)


def _categoria_existe(
    conexion: sqlite3.Connection,
    categoria_id: int,
) -> bool:
    return (
        conexion.execute(
            "SELECT 1 FROM categorias WHERE id = ?",
            (categoria_id,),
        ).fetchone()
        is not None
    )


def _error_categoria() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="La categoria indicada no existe",
    )


def _error_integridad() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="No fue posible guardar el producto por una restriccion de integridad",
    )


@router.get("", response_model=list[ProductoPublico])
def listar_productos() -> list[dict[str, object]]:
    conexion = obtener_conexion()
    try:
        filas = conexion.execute(
            """
            SELECT id, nombre, precio, stock, categoria_id, creado_por
            FROM productos
            ORDER BY id
            """
        ).fetchall()
        return [_fila_a_producto(fila) for fila in filas]
    finally:
        conexion.close()


@router.get("/{producto_id}", response_model=ProductoPublico)
def obtener_producto(producto_id: int) -> dict[str, object]:
    conexion = obtener_conexion()
    try:
        fila = conexion.execute(
            """
            SELECT id, nombre, precio, stock, categoria_id, creado_por
            FROM productos
            WHERE id = ?
            """,
            (producto_id,),
        ).fetchone()
        if fila is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Producto no encontrado",
            )
        return _fila_a_producto(fila)
    finally:
        conexion.close()


@router.post("", response_model=ProductoOperacion, status_code=201)
def crear_producto(
    datos: ProductoCrear,
    usuario_actual: Annotated[UsuarioDB, Depends(obtener_usuario_actual)],
) -> ProductoOperacion:
    conexion = obtener_conexion()
    try:
        if not _categoria_existe(conexion, datos.categoria_id):
            raise _error_categoria()

        cursor = conexion.execute(
            """
            INSERT INTO productos
                (nombre, precio, stock, categoria_id, creado_por)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                datos.nombre,
                datos.precio,
                datos.stock,
                datos.categoria_id,
                usuario_actual["correo"],
            ),
        )
        fila = conexion.execute(
            """
            SELECT id, nombre, precio, stock, categoria_id, creado_por
            FROM productos
            WHERE id = ?
            """,
            (cursor.lastrowid,),
        ).fetchone()
        conexion.commit()
        return ProductoOperacion(
            mensaje="Producto creado",
            producto=_fila_a_producto(fila),
        )
    except HTTPException:
        conexion.rollback()
        raise
    except sqlite3.IntegrityError as error:
        conexion.rollback()
        raise _error_integridad() from error
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


@router.put("/{producto_id}", response_model=ProductoOperacion)
def actualizar_producto(
    producto_id: int,
    datos: ProductoActualizar,
    _usuario_actual: Annotated[UsuarioDB, Depends(obtener_usuario_actual)],
) -> ProductoOperacion:
    conexion = obtener_conexion()
    try:
        if not _categoria_existe(conexion, datos.categoria_id):
            raise _error_categoria()

        cursor = conexion.execute(
            """
            UPDATE productos
            SET nombre = ?, precio = ?, stock = ?, categoria_id = ?
            WHERE id = ?
            """,
            (
                datos.nombre,
                datos.precio,
                datos.stock,
                datos.categoria_id,
                producto_id,
            ),
        )
        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Producto no encontrado",
            )

        fila = conexion.execute(
            """
            SELECT id, nombre, precio, stock, categoria_id, creado_por
            FROM productos
            WHERE id = ?
            """,
            (producto_id,),
        ).fetchone()
        conexion.commit()
        return ProductoOperacion(
            mensaje="Producto actualizado",
            producto=_fila_a_producto(fila),
        )
    except HTTPException:
        conexion.rollback()
        raise
    except sqlite3.IntegrityError as error:
        conexion.rollback()
        raise _error_integridad() from error
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


@router.delete("/{producto_id}", response_model=ProductoOperacion)
def eliminar_producto(
    producto_id: int,
    _administrador: Annotated[UsuarioDB, Depends(requerir_admin)],
) -> ProductoOperacion:
    conexion = obtener_conexion()
    try:
        fila = conexion.execute(
            """
            SELECT id, nombre, precio, stock, categoria_id, creado_por
            FROM productos
            WHERE id = ?
            """,
            (producto_id,),
        ).fetchone()
        cursor = conexion.execute(
            "DELETE FROM productos WHERE id = ?",
            (producto_id,),
        )
        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Producto no encontrado",
            )

        conexion.commit()
        return ProductoOperacion(
            mensaje="Producto eliminado",
            producto=_fila_a_producto(fila),
        )
    except HTTPException:
        conexion.rollback()
        raise
    except sqlite3.IntegrityError as error:
        conexion.rollback()
        raise _error_integridad() from error
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()
