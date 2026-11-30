"""Conexion, esquema y datos iniciales de la tienda en SQLite."""

import os
import sqlite3
from pathlib import Path

import bcrypt


VARIABLE_RUTA_DB = "TIENDA_DB_PATH"
RUTA_DB_PREDETERMINADA = Path(__file__).resolve().with_name("tienda.db")
VERSION_DATOS_INICIALES = 1


def _obtener_ruta_db() -> Path:
    """Resuelve la ruta configurada o usa tienda.db junto a este modulo."""
    ruta_configurada = os.getenv(VARIABLE_RUTA_DB)
    ruta = Path(ruta_configurada) if ruta_configurada else RUTA_DB_PREDETERMINADA
    return ruta.expanduser().resolve()


def obtener_conexion() -> sqlite3.Connection:
    """Abre una conexion preparada para trabajar con filas y llaves foraneas."""
    conexion = sqlite3.connect(
        str(_obtener_ruta_db()),
        check_same_thread=False,
    )
    try:
        conexion.row_factory = sqlite3.Row
        conexion.execute("PRAGMA foreign_keys = ON")
        return conexion
    except Exception:
        conexion.close()
        raise


def crear_tablas() -> None:
    """Crea el esquema de la tienda sin reemplazar tablas existentes."""
    conexion = obtener_conexion()
    try:
        conexion.execute(
            """
            CREATE TABLE IF NOT EXISTS categorias (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL UNIQUE,
                descripcion TEXT
            )
            """
        )
        conexion.execute(
            """
            CREATE TABLE IF NOT EXISTS productos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                precio REAL NOT NULL CHECK (precio > 0),
                stock INTEGER NOT NULL DEFAULT 0 CHECK (stock >= 0),
                categoria_id INTEGER NOT NULL,
                creado_por TEXT,
                FOREIGN KEY (categoria_id) REFERENCES categorias(id)
                    ON DELETE RESTRICT
            )
            """
        )
        conexion.execute(
            """
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                correo TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                rol TEXT NOT NULL CHECK (rol IN ('admin', 'cliente'))
            )
            """
        )
        conexion.commit()
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


def _hashear_password(password: str) -> str:
    """Genera un hash bcrypt; la contrasena original nunca se almacena."""
    return bcrypt.hashpw(
        password.encode("utf-8"), bcrypt.gensalt()
    ).decode("utf-8")


def sembrar_datos() -> None:
    """Inserta una sola vez los datos academicos iniciales de la tienda."""
    conexion = obtener_conexion()
    try:
        # El bloqueo evita que dos inicializaciones simultaneas siembren datos.
        conexion.execute("BEGIN IMMEDIATE")
        version_actual = conexion.execute("PRAGMA user_version").fetchone()[0]
        if version_actual >= VERSION_DATOS_INICIALES:
            conexion.commit()
            return

        categorias = (
            ("Perifericos", None),
            ("Pantallas", None),
            ("Audio", None),
        )
        conexion.executemany(
            """
            INSERT OR IGNORE INTO categorias (nombre, descripcion)
            VALUES (?, ?)
            """,
            categorias,
        )

        productos = (
            ("Teclado mecanico", 120000.0, "Perifericos"),
            ("Mouse gamer", 85000.0, "Perifericos"),
            ("Monitor 24", 650000.0, "Pantallas"),
        )
        for nombre, precio, categoria in productos:
            categoria_id = conexion.execute(
                "SELECT id FROM categorias WHERE nombre = ?",
                (categoria,),
            ).fetchone()["id"]
            conexion.execute(
                """
                INSERT INTO productos (nombre, precio, categoria_id)
                SELECT ?, ?, ?
                WHERE NOT EXISTS (
                    SELECT 1
                    FROM productos
                    WHERE nombre = ? AND categoria_id = ?
                )
                """,
                (nombre, precio, categoria_id, nombre, categoria_id),
            )

        usuarios = (
            ("admin@tienda.com", "admin123", "admin"),
            ("ana@tienda.com", "ana123", "cliente"),
        )
        for correo, password, rol in usuarios:
            conexion.execute(
                """
                INSERT OR IGNORE INTO usuarios (correo, password_hash, rol)
                VALUES (?, ?, ?)
                """,
                (correo, _hashear_password(password), rol),
            )

        # Es una constante de version del esquema, no un dato externo.
        conexion.execute("PRAGMA user_version = 1")
        conexion.commit()
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()
