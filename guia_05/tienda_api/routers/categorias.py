"""CRUD de categorias persistidas en SQLite y consulta de sus productos."""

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


router = APIRouter(prefix="/categorias", tags=["Categorias"])


class CategoriaBase(BaseModel):
    """Campos editables y validaciones comunes de una categoria."""

    model_config = ConfigDict(extra="forbid")

    nombre: str = Field(min_length=1, max_length=100)
    descripcion: str | None = None

    @field_validator("nombre")
    @classmethod
    def validar_nombre(cls, nombre: str) -> str:
        nombre_limpio = nombre.strip()
        if not nombre_limpio:
            raise ValueError("El nombre no puede estar vacio")
        return nombre_limpio


class CategoriaCrear(CategoriaBase):
    """Datos admitidos al crear una categoria."""


class CategoriaActualizar(CategoriaBase):
    """Datos admitidos al reemplazar una categoria."""


class CategoriaPublica(BaseModel):
    id: int
    nombre: str
    descripcion: str | None


class CategoriaOperacion(BaseModel):
    mensaje: str
    categoria: CategoriaPublica


class ProductoDeCategoria(BaseModel):
    id: int
    nombre: str
    precio: float
    stock: int
    categoria_id: int
    creado_por: str | None


class CategoriaConProductos(BaseModel):
    id: int
    nombre: str
    productos: list[ProductoDeCategoria]


def _fila_a_categoria(fila: sqlite3.Row) -> dict[str, object]:
    return dict(fila)


def _error_categoria_no_encontrada() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Categoria no encontrada",
    )


def _error_nombre_duplicado() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Ya existe una categoria con ese nombre",
    )


def _error_categoria_con_productos() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="No se puede eliminar la categoria porque tiene productos asociados",
    )


@router.get("", response_model=list[CategoriaPublica])
def listar_categorias() -> list[dict[str, object]]:
    conexion = obtener_conexion()
    try:
        # SELECT publico de todas las categorias en un orden estable.
        filas = conexion.execute(
            """
            SELECT id, nombre, descripcion
            FROM categorias
            ORDER BY id
            """
        ).fetchall()
        return [_fila_a_categoria(fila) for fila in filas]
    finally:
        conexion.close()


@router.get(
    "/{categoria_id}/productos",
    response_model=CategoriaConProductos,
)
def listar_productos_de_categoria(
    categoria_id: int,
) -> dict[str, object]:
    conexion = obtener_conexion()
    try:
        # LEFT JOIN conserva la fila de la categoria aunque no tenga productos.
        # Los alias evitan colisiones entre los campos id y nombre de ambas tablas.
        filas = conexion.execute(
            """
            SELECT
                c.id AS categoria_id,
                c.nombre AS categoria_nombre,
                p.id AS producto_id,
                p.nombre AS producto_nombre,
                p.precio,
                p.stock,
                p.categoria_id AS producto_categoria_id,
                p.creado_por
            FROM categorias AS c
            LEFT JOIN productos AS p ON c.id = p.categoria_id
            WHERE c.id = ?
            ORDER BY p.id
            """,
            (categoria_id,),
        ).fetchall()
        if not filas:
            raise _error_categoria_no_encontrada()

        productos = [
            {
                "id": fila["producto_id"],
                "nombre": fila["producto_nombre"],
                "precio": fila["precio"],
                "stock": fila["stock"],
                "categoria_id": fila["producto_categoria_id"],
                "creado_por": fila["creado_por"],
            }
            for fila in filas
            if fila["producto_id"] is not None
        ]
        return {
            "id": filas[0]["categoria_id"],
            "nombre": filas[0]["categoria_nombre"],
            "productos": productos,
        }
    finally:
        conexion.close()


@router.get("/{categoria_id}", response_model=CategoriaPublica)
def obtener_categoria(categoria_id: int) -> dict[str, object]:
    conexion = obtener_conexion()
    try:
        # WHERE parametrizado consulta una sola categoria mediante fetchone().
        fila = conexion.execute(
            """
            SELECT id, nombre, descripcion
            FROM categorias
            WHERE id = ?
            """,
            (categoria_id,),
        ).fetchone()
        if fila is None:
            raise _error_categoria_no_encontrada()
        return _fila_a_categoria(fila)
    finally:
        conexion.close()


@router.post("", response_model=CategoriaOperacion, status_code=201)
def crear_categoria(
    datos: CategoriaCrear,
    _usuario_actual: Annotated[UsuarioDB, Depends(obtener_usuario_actual)],
) -> CategoriaOperacion:
    conexion = obtener_conexion()
    try:
        # INSERT parametrizado impide que los valores se interpreten como SQL.
        cursor = conexion.execute(
            """
            INSERT INTO categorias (nombre, descripcion)
            VALUES (?, ?)
            """,
            (datos.nombre, datos.descripcion),
        )
        categoria = CategoriaPublica(
            id=cursor.lastrowid,
            nombre=datos.nombre,
            descripcion=datos.descripcion,
        )
        conexion.commit()
        return CategoriaOperacion(
            mensaje="Categoria creada",
            categoria=categoria,
        )
    except sqlite3.IntegrityError as error:
        conexion.rollback()
        raise _error_nombre_duplicado() from error
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


@router.put("/{categoria_id}", response_model=CategoriaOperacion)
def actualizar_categoria(
    categoria_id: int,
    datos: CategoriaActualizar,
    _usuario_actual: Annotated[UsuarioDB, Depends(obtener_usuario_actual)],
) -> CategoriaOperacion:
    conexion = obtener_conexion()
    try:
        # UPDATE parametrizado reemplaza ambos campos y rowcount detecta el 404.
        cursor = conexion.execute(
            """
            UPDATE categorias
            SET nombre = ?, descripcion = ?
            WHERE id = ?
            """,
            (datos.nombre, datos.descripcion, categoria_id),
        )
        if cursor.rowcount == 0:
            raise _error_categoria_no_encontrada()

        conexion.commit()
        return CategoriaOperacion(
            mensaje="Categoria actualizada",
            categoria=CategoriaPublica(
                id=categoria_id,
                nombre=datos.nombre,
                descripcion=datos.descripcion,
            ),
        )
    except HTTPException:
        conexion.rollback()
        raise
    except sqlite3.IntegrityError as error:
        conexion.rollback()
        raise _error_nombre_duplicado() from error
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


@router.delete("/{categoria_id}", response_model=CategoriaOperacion)
def eliminar_categoria(
    categoria_id: int,
    _administrador: Annotated[UsuarioDB, Depends(requerir_admin)],
) -> CategoriaOperacion:
    conexion = obtener_conexion()
    try:
        # El bloqueo de escritura hace atomicos el chequeo y el DELETE frente a
        # inserciones concurrentes. La llave foranea sigue siendo la ultima defensa.
        conexion.execute("BEGIN IMMEDIATE")
        fila = conexion.execute(
            """
            SELECT id, nombre, descripcion
            FROM categorias
            WHERE id = ?
            """,
            (categoria_id,),
        ).fetchone()
        if fila is None:
            raise _error_categoria_no_encontrada()

        producto_asociado = conexion.execute(
            """
            SELECT 1
            FROM productos
            WHERE categoria_id = ?
            LIMIT 1
            """,
            (categoria_id,),
        ).fetchone()
        if producto_asociado is not None:
            raise _error_categoria_con_productos()

        cursor = conexion.execute(
            "DELETE FROM categorias WHERE id = ?",
            (categoria_id,),
        )
        if cursor.rowcount == 0:
            raise _error_categoria_no_encontrada()

        conexion.commit()
        return CategoriaOperacion(
            mensaje="Categoria eliminada",
            categoria=CategoriaPublica(**_fila_a_categoria(fila)),
        )
    except HTTPException:
        conexion.rollback()
        raise
    except sqlite3.IntegrityError as error:
        conexion.rollback()
        raise _error_categoria_con_productos() from error
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()
