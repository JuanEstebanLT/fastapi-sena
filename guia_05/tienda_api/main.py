"""Aplicacion principal de la Guia 5 con persistencia SQLite3."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from guia_05.tienda_api.database import crear_tablas, sembrar_datos
from guia_05.tienda_api.routers import categorias, productos, usuarios


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Prepara el esquema y los datos iniciales antes de servir solicitudes."""
    crear_tablas()
    sembrar_datos()
    yield


app = FastAPI(
    title="Tienda API — Guía 5",
    description="API de tienda con persistencia de datos mediante SQLite3.",
    version="5.0.0",
    lifespan=lifespan,
)

app.include_router(usuarios.router)
app.include_router(productos.router)
app.include_router(categorias.router)


@app.get("/", tags=["Inicio"])
def inicio():
    return {
        "mensaje": "Tienda API con persistencia SQLite3 funcionando. Visita /docs"
    }
