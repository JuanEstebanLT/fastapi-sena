import sqlite3
from datetime import timedelta

import bcrypt
import jwt
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from guia_05.tienda_api.database import (
    crear_tablas,
    obtener_conexion,
    sembrar_datos,
)
from guia_05.tienda_api.main import app
from guia_05.tienda_api.seguridad import (
    ALGORITMO_JWT,
    buscar_usuario,
    crear_token,
    requerir_admin,
)


CLAVE_JWT_PRUEBAS = "clave-exclusiva-pruebas-guia-05-no-produccion"


@pytest.fixture
def ruta_db_temporal(tmp_path, monkeypatch):
    """Aisla cada prueba de la base de datos local de trabajo."""
    ruta = tmp_path / "tienda_pruebas.db"
    monkeypatch.setenv("TIENDA_DB_PATH", str(ruta))
    monkeypatch.setenv("JWT_SECRET_KEY", CLAVE_JWT_PRUEBAS)
    return ruta


def inicializar_base() -> None:
    crear_tablas()
    sembrar_datos()


def iniciar_sesion_api(cliente, correo: str, password: str) -> str:
    respuesta = cliente.post(
        "/auth/login",
        data={"username": correo, "password": password},
    )
    assert respuesta.status_code == 200
    assert set(respuesta.json()) == {"access_token", "token_type"}
    assert respuesta.json()["token_type"] == "bearer"
    return respuesta.json()["access_token"]


def autorizacion(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_crear_tablas_crea_base_y_esquema(ruta_db_temporal):
    assert not ruta_db_temporal.exists()

    crear_tablas()

    assert ruta_db_temporal.is_file()
    conexion = obtener_conexion()
    try:
        tablas = {
            fila["name"]
            for fila in conexion.execute(
                "SELECT name FROM sqlite_master WHERE type = ?",
                ("table",),
            )
        }
        assert {"categorias", "productos", "usuarios"}.issubset(tablas)
        assert conexion.row_factory is sqlite3.Row
    finally:
        conexion.close()


def test_cada_conexion_activa_llaves_foraneas(ruta_db_temporal):
    crear_tablas()

    for _ in range(2):
        conexion = obtener_conexion()
        try:
            assert conexion.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        finally:
            conexion.close()


def test_integridad_referencial_y_eliminacion_restringida(ruta_db_temporal):
    inicializar_base()
    conexion = obtener_conexion()
    try:
        with pytest.raises(sqlite3.IntegrityError):
            conexion.execute(
                """
                INSERT INTO productos (nombre, precio, categoria_id)
                VALUES (?, ?, ?)
                """,
                ("Producto huerfano", 1000, 9999),
            )
        conexion.rollback()

        perifericos_id = conexion.execute(
            "SELECT id FROM categorias WHERE nombre = ?",
            ("Perifericos",),
        ).fetchone()["id"]
        with pytest.raises(sqlite3.IntegrityError):
            conexion.execute(
                "DELETE FROM categorias WHERE id = ?", (perifericos_id,)
            )
        conexion.rollback()
    finally:
        conexion.close()


def test_restricciones_unique_en_categorias_y_usuarios(ruta_db_temporal):
    inicializar_base()
    conexion = obtener_conexion()
    try:
        with pytest.raises(sqlite3.IntegrityError):
            conexion.execute(
                "INSERT INTO categorias (nombre) VALUES (?)", ("Audio",)
            )
        conexion.rollback()

        with pytest.raises(sqlite3.IntegrityError):
            conexion.execute(
                """
                INSERT INTO usuarios (correo, password_hash, rol)
                VALUES (?, ?, ?)
                """,
                ("admin@tienda.com", "hash-no-utilizado", "admin"),
            )
        conexion.rollback()
    finally:
        conexion.close()


def test_restricciones_check_de_productos_y_roles(ruta_db_temporal):
    crear_tablas()
    conexion = obtener_conexion()
    try:
        cursor = conexion.execute(
            "INSERT INTO categorias (nombre) VALUES (?)", ("Pruebas",)
        )
        categoria_id = cursor.lastrowid
        conexion.commit()

        for precio, stock in ((0, 0), (1000, -1)):
            with pytest.raises(sqlite3.IntegrityError):
                conexion.execute(
                    """
                    INSERT INTO productos
                        (nombre, precio, stock, categoria_id)
                    VALUES (?, ?, ?, ?)
                    """,
                    ("Producto invalido", precio, stock, categoria_id),
                )
            conexion.rollback()

        with pytest.raises(sqlite3.IntegrityError):
            conexion.execute(
                """
                INSERT INTO usuarios (correo, password_hash, rol)
                VALUES (?, ?, ?)
                """,
                ("editor@tienda.com", "hash-no-utilizado", "editor"),
            )
        conexion.rollback()
    finally:
        conexion.close()


@pytest.mark.parametrize(
    ("correo", "password", "rol"),
    (
        ("admin@tienda.com", "admin123", "admin"),
        ("ana@tienda.com", "ana123", "cliente"),
    ),
)
def test_usuarios_guardan_hashes_bcrypt(
    ruta_db_temporal, correo, password, rol
):
    inicializar_base()
    conexion = obtener_conexion()
    try:
        usuario = conexion.execute(
            """
            SELECT correo, password_hash, rol
            FROM usuarios
            WHERE correo = ?
            """,
            (correo,),
        ).fetchone()
        assert usuario["password_hash"] != password
        assert usuario["password_hash"].startswith("$2")
        assert bcrypt.checkpw(
            password.encode("utf-8"),
            usuario["password_hash"].encode("utf-8"),
        )
        assert usuario["rol"] == rol
    finally:
        conexion.close()


def test_siembra_repetida_no_duplica_datos(ruta_db_temporal):
    inicializar_base()
    sembrar_datos()

    conexion = obtener_conexion()
    try:
        assert conexion.execute(
            "SELECT COUNT(*) FROM categorias"
        ).fetchone()[0] == 3
        assert conexion.execute(
            "SELECT COUNT(*) FROM productos"
        ).fetchone()[0] == 3
        assert conexion.execute(
            "SELECT COUNT(*) FROM usuarios"
        ).fetchone()[0] == 2
        assert conexion.execute("PRAGMA user_version").fetchone()[0] == 1
    finally:
        conexion.close()


def test_cambios_persisten_al_reabrir_base(ruta_db_temporal):
    inicializar_base()
    conexion = obtener_conexion()
    try:
        conexion.execute(
            "UPDATE productos SET stock = ? WHERE nombre = ?",
            (7, "Monitor 24"),
        )
        conexion.commit()
    finally:
        conexion.close()

    conexion_reabierta = obtener_conexion()
    try:
        stock = conexion_reabierta.execute(
            "SELECT stock FROM productos WHERE nombre = ?",
            ("Monitor 24",),
        ).fetchone()["stock"]
        assert stock == 7
    finally:
        conexion_reabierta.close()


def test_siembra_no_restaura_productos_eliminados(ruta_db_temporal):
    inicializar_base()
    conexion = obtener_conexion()
    try:
        conexion.execute(
            "DELETE FROM productos WHERE nombre = ?", ("Mouse gamer",)
        )
        conexion.commit()
    finally:
        conexion.close()

    sembrar_datos()

    conexion = obtener_conexion()
    try:
        cantidad = conexion.execute(
            "SELECT COUNT(*) FROM productos WHERE nombre = ?",
            ("Mouse gamer",),
        ).fetchone()[0]
        assert cantidad == 0
        assert conexion.execute(
            "SELECT COUNT(*) FROM productos"
        ).fetchone()[0] == 2
    finally:
        conexion.close()


def test_aplicacion_inicia_y_endpoint_raiz_responde(ruta_db_temporal):
    with TestClient(app) as cliente:
        respuesta = cliente.get("/")

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "mensaje": "Tienda API con persistencia SQLite3 funcionando. Visita /docs"
    }
    assert app.title == "Tienda API — Guía 5"
    assert app.version == "5.0.0"


def test_documentacion_automatica_esta_disponible(ruta_db_temporal):
    with TestClient(app) as cliente:
        assert cliente.get("/docs").status_code == 200
        assert cliente.get("/redoc").status_code == 200
        esquema = cliente.get("/openapi.json")

    assert esquema.status_code == 200
    assert esquema.json()["info"]["title"] == "Tienda API — Guía 5"
    contenido = esquema.json()
    assert {"/auth/registro", "/auth/login", "/auth/yo"}.issubset(
        contenido["paths"]
    )
    oauth2 = contenido["components"]["securitySchemes"][
        "OAuth2PasswordBearer"
    ]
    assert oauth2["flows"]["password"]["tokenUrl"] == "/auth/login"


def test_lifespan_crea_base_tablas_y_datos_iniciales(ruta_db_temporal):
    assert not ruta_db_temporal.exists()

    with TestClient(app):
        assert ruta_db_temporal.is_file()

    conexion = obtener_conexion()
    try:
        tablas = {
            fila["name"]
            for fila in conexion.execute(
                "SELECT name FROM sqlite_master WHERE type = ?",
                ("table",),
            )
        }
        assert {"categorias", "productos", "usuarios"}.issubset(tablas)
        assert conexion.execute(
            "SELECT COUNT(*) FROM categorias"
        ).fetchone()[0] == 3
        assert conexion.execute(
            "SELECT COUNT(*) FROM productos"
        ).fetchone()[0] == 3
        assert conexion.execute(
            "SELECT COUNT(*) FROM usuarios"
        ).fetchone()[0] == 2
    finally:
        conexion.close()


def test_reiniciar_aplicacion_no_duplica_datos(ruta_db_temporal):
    with TestClient(app):
        pass
    with TestClient(app):
        pass

    conexion = obtener_conexion()
    try:
        cantidades = {
            "categorias": conexion.execute(
                "SELECT COUNT(*) FROM categorias"
            ).fetchone()[0],
            "productos": conexion.execute(
                "SELECT COUNT(*) FROM productos"
            ).fetchone()[0],
            "usuarios": conexion.execute(
                "SELECT COUNT(*) FROM usuarios"
            ).fetchone()[0],
        }
        assert cantidades == {
            "categorias": 3,
            "productos": 3,
            "usuarios": 2,
        }
    finally:
        conexion.close()


def test_cambios_persisten_despues_de_reiniciar_aplicacion(
    ruta_db_temporal,
):
    with TestClient(app):
        conexion = obtener_conexion()
        try:
            conexion.execute(
                "UPDATE productos SET stock = ? WHERE nombre = ?",
                (15, "Teclado mecanico"),
            )
            conexion.commit()
        finally:
            conexion.close()

    with TestClient(app):
        conexion = obtener_conexion()
        try:
            producto = conexion.execute(
                "SELECT stock FROM productos WHERE nombre = ?",
                ("Teclado mecanico",),
            ).fetchone()
            assert producto["stock"] == 15
        finally:
            conexion.close()


def test_registro_exitoso_almacena_bcrypt_y_no_revela_secretos(
    ruta_db_temporal,
):
    datos = {
        "correo": "Nueva.Cliente@Example.COM",
        "password": "segura123",
    }
    with TestClient(app) as cliente:
        respuesta = cliente.post("/auth/registro", json=datos)

    assert respuesta.status_code == 201
    assert respuesta.json()["correo"] == "nueva.cliente@example.com"
    assert respuesta.json()["rol"] == "cliente"
    assert set(respuesta.json()) == {"id", "correo", "rol"}

    usuario = buscar_usuario("nueva.cliente@example.com")
    assert usuario is not None
    assert usuario["password_hash"] != datos["password"]
    assert usuario["password_hash"].startswith("$2")
    assert bcrypt.checkpw(
        datos["password"].encode("utf-8"),
        usuario["password_hash"].encode("utf-8"),
    )


def test_registro_duplicado_devuelve_400(ruta_db_temporal):
    with TestClient(app) as cliente:
        respuesta = cliente.post(
            "/auth/registro",
            json={
                "correo": "ADMIN@TIENDA.COM",
                "password": "otra123",
            },
        )

    assert respuesta.status_code == 400
    assert "password" not in respuesta.text.lower()
    assert "hash" not in respuesta.text.lower()


def test_registro_valida_datos_y_limite_en_bytes_de_bcrypt(
    ruta_db_temporal,
):
    casos_invalidos = (
        {"correo": "correo-invalido", "password": "segura123"},
        {"correo": "cliente@example.com", "password": "123"},
        {"correo": "cliente@example.com", "password": "á" * 37},
        {"password": "segura123"},
    )
    with TestClient(app) as cliente:
        for datos in casos_invalidos:
            assert cliente.post("/auth/registro", json=datos).status_code == 422


def test_registro_no_admite_asignacion_de_rol_admin(ruta_db_temporal):
    with TestClient(app) as cliente:
        respuesta = cliente.post(
            "/auth/registro",
            json={
                "correo": "intruso@tienda.com",
                "password": "segura123",
                "rol": "admin",
            },
        )

    assert respuesta.status_code == 422
    assert buscar_usuario("intruso@tienda.com") is None


def test_login_inicial_de_admin_y_cliente_genera_jwt_valido(
    ruta_db_temporal,
):
    with TestClient(app) as cliente:
        for correo, password in (
            ("admin@tienda.com", "admin123"),
            ("ana@tienda.com", "ana123"),
        ):
            token = iniciar_sesion_api(cliente, correo, password)
            contenido = jwt.decode(
                token,
                CLAVE_JWT_PRUEBAS,
                algorithms=[ALGORITMO_JWT],
            )
            assert contenido["sub"] == correo
            assert 1799 <= contenido["exp"] - contenido["iat"] <= 1801
            assert "rol" not in contenido


def test_login_rechaza_credenciales_incorrectas_y_password_extenso(
    ruta_db_temporal,
):
    intentos = (
        ("admin@tienda.com", "incorrecta"),
        ("nadie@tienda.com", "admin123"),
        ("admin@tienda.com", "á" * 100),
    )
    with TestClient(app) as cliente:
        for correo, password in intentos:
            respuesta = cliente.post(
                "/auth/login",
                data={"username": correo, "password": password},
            )
            assert respuesta.status_code == 401
            assert respuesta.headers["www-authenticate"] == "Bearer"
            assert "password_hash" not in respuesta.text


def test_perfil_requiere_token_y_rechaza_token_invalido_o_vencido(
    ruta_db_temporal,
):
    token_vencido = crear_token(
        "ana@tienda.com",
        expira_en=timedelta(seconds=-1),
    )
    with TestClient(app) as cliente:
        respuestas = (
            cliente.get("/auth/yo"),
            cliente.get(
                "/auth/yo",
                headers=autorizacion("token-invalido"),
            ),
            cliente.get(
                "/auth/yo",
                headers=autorizacion(token_vencido),
            ),
        )

    for respuesta in respuestas:
        assert respuesta.status_code == 401
        assert respuesta.headers["www-authenticate"] == "Bearer"


def test_perfil_consulta_rol_actual_en_sqlite_y_no_revela_hash(
    ruta_db_temporal,
):
    with TestClient(app) as cliente:
        token = iniciar_sesion_api(cliente, "ana@tienda.com", "ana123")

        conexion = obtener_conexion()
        try:
            conexion.execute(
                "UPDATE usuarios SET rol = ? WHERE correo = ?",
                ("admin", "ana@tienda.com"),
            )
            conexion.commit()
        finally:
            conexion.close()

        respuesta = cliente.get("/auth/yo", headers=autorizacion(token))

    assert respuesta.status_code == 200
    assert respuesta.json()["correo"] == "ana@tienda.com"
    assert respuesta.json()["rol"] == "admin"
    assert set(respuesta.json()) == {"id", "correo", "rol"}


def test_dependencia_de_administrador_aplica_roles_de_sqlite(
    ruta_db_temporal,
):
    inicializar_base()
    administrador = buscar_usuario("admin@tienda.com")
    cliente = buscar_usuario("ana@tienda.com")
    assert administrador is not None
    assert cliente is not None
    assert requerir_admin(administrador)["correo"] == "admin@tienda.com"

    with pytest.raises(HTTPException) as error:
        requerir_admin(cliente)
    assert error.value.status_code == 403


def test_token_de_usuario_eliminado_deja_de_ser_valido(ruta_db_temporal):
    with TestClient(app) as cliente:
        token = iniciar_sesion_api(cliente, "ana@tienda.com", "ana123")
        conexion = obtener_conexion()
        try:
            conexion.execute(
                "DELETE FROM usuarios WHERE correo = ?",
                ("ana@tienda.com",),
            )
            conexion.commit()
        finally:
            conexion.close()

        respuesta = cliente.get("/auth/yo", headers=autorizacion(token))

    assert respuesta.status_code == 401
    assert respuesta.headers["www-authenticate"] == "Bearer"


def test_usuario_registrado_persiste_despues_de_reiniciar_aplicacion(
    ruta_db_temporal,
):
    datos = {"correo": "persistente@tienda.com", "password": "segura123"}
    with TestClient(app) as cliente:
        assert cliente.post("/auth/registro", json=datos).status_code == 201

    with TestClient(app) as cliente:
        token = iniciar_sesion_api(
            cliente,
            datos["correo"],
            datos["password"],
        )
        perfil = cliente.get("/auth/yo", headers=autorizacion(token))

    assert perfil.status_code == 200
    assert perfil.json()["correo"] == datos["correo"]
    assert perfil.json()["rol"] == "cliente"


def obtener_categoria_id(nombre: str) -> int:
    conexion = obtener_conexion()
    try:
        fila = conexion.execute(
            "SELECT id FROM categorias WHERE nombre = ?",
            (nombre,),
        ).fetchone()
        assert fila is not None
        return fila["id"]
    finally:
        conexion.close()


def datos_producto(categoria_id: int, **cambios):
    datos = {
        "nombre": "Webcam HD",
        "precio": 175000,
        "stock": 8,
        "categoria_id": categoria_id,
    }
    datos.update(cambios)
    return datos


def test_consultas_publicas_de_productos_y_producto_inexistente(
    ruta_db_temporal,
):
    with TestClient(app) as cliente:
        listado = cliente.get("/productos")
        assert listado.status_code == 200
        assert len(listado.json()) == 3
        producto_id = listado.json()[0]["id"]

        detalle = cliente.get(f"/productos/{producto_id}")
        inexistente = cliente.get("/productos/99999")

    assert detalle.status_code == 200
    assert detalle.json()["id"] == producto_id
    assert set(detalle.json()) == {
        "id",
        "nombre",
        "precio",
        "stock",
        "categoria_id",
        "creado_por",
    }
    assert inexistente.status_code == 404


def test_admin_y_cliente_crean_productos_con_autoria_correcta(
    ruta_db_temporal,
):
    with TestClient(app) as cliente:
        categoria_id = obtener_categoria_id("Perifericos")
        token_admin = iniciar_sesion_api(
            cliente, "admin@tienda.com", "admin123"
        )
        token_cliente = iniciar_sesion_api(
            cliente, "ana@tienda.com", "ana123"
        )

        datos_admin = datos_producto(categoria_id)
        datos_admin.pop("stock")
        creado_admin = cliente.post(
            "/productos",
            json=datos_admin,
            headers=autorizacion(token_admin),
        )
        creado_cliente = cliente.post(
            "/productos",
            json=datos_producto(categoria_id, nombre="Audifonos USB"),
            headers=autorizacion(token_cliente),
        )

    assert creado_admin.status_code == 201
    assert creado_admin.json()["mensaje"] == "Producto creado"
    assert creado_admin.json()["producto"]["stock"] == 0
    assert (
        creado_admin.json()["producto"]["creado_por"]
        == "admin@tienda.com"
    )
    assert creado_cliente.status_code == 201
    assert (
        creado_cliente.json()["producto"]["creado_por"]
        == "ana@tienda.com"
    )


def test_creacion_requiere_token_y_categoria_existente(ruta_db_temporal):
    with TestClient(app) as cliente:
        categoria_id = obtener_categoria_id("Perifericos")
        sin_token = cliente.post(
            "/productos",
            json=datos_producto(categoria_id),
        )
        token = iniciar_sesion_api(cliente, "ana@tienda.com", "ana123")
        categoria_inexistente = cliente.post(
            "/productos",
            json=datos_producto(99999),
            headers=autorizacion(token),
        )

    assert sin_token.status_code == 401
    assert categoria_inexistente.status_code == 400


def test_creacion_valida_nombre_precio_stock_y_campos_del_servidor(
    ruta_db_temporal,
):
    with TestClient(app) as cliente:
        categoria_id = obtener_categoria_id("Perifericos")
        token = iniciar_sesion_api(cliente, "ana@tienda.com", "ana123")
        casos_invalidos = (
            datos_producto(categoria_id, nombre=""),
            datos_producto(categoria_id, nombre="   "),
            datos_producto(categoria_id, precio=0),
            datos_producto(categoria_id, precio=-1),
            datos_producto(categoria_id, stock=-1),
            datos_producto(categoria_id, id=25),
            datos_producto(categoria_id, creado_por="intruso@tienda.com"),
        )
        for datos in casos_invalidos:
            respuesta = cliente.post(
                "/productos",
                json=datos,
                headers=autorizacion(token),
            )
            assert respuesta.status_code == 422


def test_actualizacion_autenticada_conserva_autoria_original(
    ruta_db_temporal,
):
    with TestClient(app) as cliente:
        perifericos_id = obtener_categoria_id("Perifericos")
        pantallas_id = obtener_categoria_id("Pantallas")
        token_cliente = iniciar_sesion_api(
            cliente, "ana@tienda.com", "ana123"
        )
        creado = cliente.post(
            "/productos",
            json=datos_producto(perifericos_id),
            headers=autorizacion(token_cliente),
        ).json()["producto"]

        actualizacion = datos_producto(
            pantallas_id,
            nombre="Webcam 4K",
            precio=310000,
            stock=4,
        )
        sin_token = cliente.put(
            f"/productos/{creado['id']}",
            json=actualizacion,
        )
        token_admin = iniciar_sesion_api(
            cliente, "admin@tienda.com", "admin123"
        )
        respuesta = cliente.put(
            f"/productos/{creado['id']}",
            json=actualizacion,
            headers=autorizacion(token_admin),
        )

    assert sin_token.status_code == 401
    assert respuesta.status_code == 200
    assert respuesta.json()["mensaje"] == "Producto actualizado"
    actualizado = respuesta.json()["producto"]
    assert actualizado["nombre"] == "Webcam 4K"
    assert actualizado["categoria_id"] == pantallas_id
    assert actualizado["creado_por"] == "ana@tienda.com"


def test_actualizacion_maneja_producto_y_categoria_inexistentes(
    ruta_db_temporal,
):
    with TestClient(app) as cliente:
        categoria_id = obtener_categoria_id("Perifericos")
        token = iniciar_sesion_api(cliente, "ana@tienda.com", "ana123")
        producto_inexistente = cliente.put(
            "/productos/99999",
            json=datos_producto(categoria_id),
            headers=autorizacion(token),
        )
        categoria_inexistente = cliente.put(
            "/productos/1",
            json=datos_producto(99999),
            headers=autorizacion(token),
        )

    assert producto_inexistente.status_code == 404
    assert categoria_inexistente.status_code == 400


def test_eliminacion_aplica_autenticacion_y_rol_administrador(
    ruta_db_temporal,
):
    with TestClient(app) as cliente:
        categoria_id = obtener_categoria_id("Perifericos")
        token_cliente = iniciar_sesion_api(
            cliente, "ana@tienda.com", "ana123"
        )
        creado = cliente.post(
            "/productos",
            json=datos_producto(categoria_id),
            headers=autorizacion(token_cliente),
        ).json()["producto"]

        sin_token = cliente.delete(f"/productos/{creado['id']}")
        como_cliente = cliente.delete(
            f"/productos/{creado['id']}",
            headers=autorizacion(token_cliente),
        )
        token_admin = iniciar_sesion_api(
            cliente, "admin@tienda.com", "admin123"
        )
        como_admin = cliente.delete(
            f"/productos/{creado['id']}",
            headers=autorizacion(token_admin),
        )
        consulta = cliente.get(f"/productos/{creado['id']}")

    assert sin_token.status_code == 401
    assert como_cliente.status_code == 403
    assert como_admin.status_code == 200
    assert como_admin.json()["mensaje"] == "Producto eliminado"
    assert como_admin.json()["producto"] == creado
    assert consulta.status_code == 404


def test_eliminacion_de_producto_inexistente_devuelve_404(
    ruta_db_temporal,
):
    with TestClient(app) as cliente:
        token_admin = iniciar_sesion_api(
            cliente, "admin@tienda.com", "admin123"
        )
        respuesta = cliente.delete(
            "/productos/99999",
            headers=autorizacion(token_admin),
        )

    assert respuesta.status_code == 404


def test_crud_de_producto_persiste_entre_reinicios(ruta_db_temporal):
    with TestClient(app) as cliente:
        categoria_id = obtener_categoria_id("Perifericos")
        token_cliente = iniciar_sesion_api(
            cliente, "ana@tienda.com", "ana123"
        )
        creado = cliente.post(
            "/productos",
            json=datos_producto(categoria_id, nombre="Producto persistente"),
            headers=autorizacion(token_cliente),
        ).json()["producto"]

    with TestClient(app) as cliente:
        token_admin = iniciar_sesion_api(
            cliente, "admin@tienda.com", "admin123"
        )
        respuesta = cliente.put(
            f"/productos/{creado['id']}",
            json=datos_producto(
                categoria_id,
                nombre="Producto persistente actualizado",
                stock=25,
            ),
            headers=autorizacion(token_admin),
        )
        assert respuesta.status_code == 200

    with TestClient(app) as cliente:
        persistido = cliente.get(f"/productos/{creado['id']}")
        assert persistido.status_code == 200
        assert persistido.json()["stock"] == 25
        assert persistido.json()["creado_por"] == "ana@tienda.com"

        token_admin = iniciar_sesion_api(
            cliente, "admin@tienda.com", "admin123"
        )
        assert cliente.delete(
            f"/productos/{creado['id']}",
            headers=autorizacion(token_admin),
        ).status_code == 200

    with TestClient(app) as cliente:
        assert cliente.get(f"/productos/{creado['id']}").status_code == 404


def test_entradas_con_contenido_sql_se_tratan_como_datos(
    ruta_db_temporal,
):
    nombre_sql = "Monitor'); DROP TABLE usuarios; --"
    nombre_actualizado = 'Webcam"; DELETE FROM productos; --'
    with TestClient(app) as cliente:
        categoria_id = obtener_categoria_id("Perifericos")
        token_cliente = iniciar_sesion_api(
            cliente, "ana@tienda.com", "ana123"
        )
        creado = cliente.post(
            "/productos",
            json=datos_producto(categoria_id, nombre=nombre_sql),
            headers=autorizacion(token_cliente),
        )
        assert creado.status_code == 201
        producto_id = creado.json()["producto"]["id"]

        actualizado = cliente.put(
            f"/productos/{producto_id}",
            json=datos_producto(categoria_id, nombre=nombre_actualizado),
            headers=autorizacion(token_cliente),
        )
        assert actualizado.status_code == 200
        assert actualizado.json()["producto"]["nombre"] == nombre_actualizado

        assert cliente.get("/productos").status_code == 200
        assert iniciar_sesion_api(
            cliente, "admin@tienda.com", "admin123"
        )


def test_consultas_publicas_de_categorias_y_categoria_inexistente(
    ruta_db_temporal,
):
    with TestClient(app) as cliente:
        listado = cliente.get("/categorias")
        assert listado.status_code == 200
        assert [categoria["nombre"] for categoria in listado.json()] == [
            "Perifericos",
            "Pantallas",
            "Audio",
        ]

        categoria_id = listado.json()[0]["id"]
        detalle = cliente.get(f"/categorias/{categoria_id}")
        inexistente = cliente.get("/categorias/99999")

    assert detalle.status_code == 200
    assert detalle.json() == {
        "id": categoria_id,
        "nombre": "Perifericos",
        "descripcion": None,
    }
    assert inexistente.status_code == 404


def test_admin_y_cliente_pueden_crear_categorias(ruta_db_temporal):
    with TestClient(app) as cliente:
        token_admin = iniciar_sesion_api(
            cliente, "admin@tienda.com", "admin123"
        )
        token_cliente = iniciar_sesion_api(
            cliente, "ana@tienda.com", "ana123"
        )
        creada_admin = cliente.post(
            "/categorias",
            json={"nombre": "  Redes  ", "descripcion": "Conectividad"},
            headers=autorizacion(token_admin),
        )
        creada_cliente = cliente.post(
            "/categorias",
            json={"nombre": "Accesorios", "descripcion": None},
            headers=autorizacion(token_cliente),
        )

    assert creada_admin.status_code == 201
    assert creada_admin.json()["mensaje"] == "Categoria creada"
    assert creada_admin.json()["categoria"]["nombre"] == "Redes"
    assert creada_admin.json()["categoria"]["descripcion"] == "Conectividad"
    assert creada_cliente.status_code == 201
    assert creada_cliente.json()["categoria"]["nombre"] == "Accesorios"


def test_creacion_de_categoria_requiere_token_y_rechaza_duplicados(
    ruta_db_temporal,
):
    with TestClient(app) as cliente:
        sin_token = cliente.post(
            "/categorias",
            json={"nombre": "Sin autenticar"},
        )
        token_cliente = iniciar_sesion_api(
            cliente, "ana@tienda.com", "ana123"
        )
        duplicada = cliente.post(
            "/categorias",
            json={"nombre": "Audio"},
            headers=autorizacion(token_cliente),
        )

    assert sin_token.status_code == 401
    assert duplicada.status_code == 400
    assert "sqlite" not in duplicada.text.lower()
    assert "unique" not in duplicada.text.lower()


def test_categoria_rechaza_datos_invalidos_y_campos_adicionales(
    ruta_db_temporal,
):
    casos_invalidos = (
        {},
        {"nombre": ""},
        {"nombre": "   "},
        {"nombre": "A" * 101},
        {"nombre": "Valida", "id": 50},
        {"nombre": "Valida", "campo_extra": True},
    )
    with TestClient(app) as cliente:
        token = iniciar_sesion_api(cliente, "ana@tienda.com", "ana123")
        for datos in casos_invalidos:
            respuesta = cliente.post(
                "/categorias",
                json=datos,
                headers=autorizacion(token),
            )
            assert respuesta.status_code == 422


def test_actualizacion_de_categoria_y_casos_de_error(ruta_db_temporal):
    with TestClient(app) as cliente:
        audio_id = obtener_categoria_id("Audio")
        perifericos_id = obtener_categoria_id("Perifericos")
        datos = {"nombre": "Sonido", "descripcion": "Audio profesional"}

        sin_token = cliente.put(f"/categorias/{audio_id}", json=datos)
        token = iniciar_sesion_api(cliente, "ana@tienda.com", "ana123")
        actualizada = cliente.put(
            f"/categorias/{audio_id}",
            json=datos,
            headers=autorizacion(token),
        )
        inexistente = cliente.put(
            "/categorias/99999",
            json={"nombre": "No existe"},
            headers=autorizacion(token),
        )
        duplicada = cliente.put(
            f"/categorias/{audio_id}",
            json={"nombre": "Perifericos"},
            headers=autorizacion(token),
        )
        perifericos = cliente.get(f"/categorias/{perifericos_id}")

    assert sin_token.status_code == 401
    assert actualizada.status_code == 200
    assert actualizada.json()["mensaje"] == "Categoria actualizada"
    assert actualizada.json()["categoria"] == {
        "id": audio_id,
        "nombre": "Sonido",
        "descripcion": "Audio profesional",
    }
    assert inexistente.status_code == 404
    assert duplicada.status_code == 400
    assert perifericos.json()["nombre"] == "Perifericos"


def test_eliminacion_de_categoria_aplica_autenticacion_y_rol(
    ruta_db_temporal,
):
    with TestClient(app) as cliente:
        audio_id = obtener_categoria_id("Audio")
        sin_token = cliente.delete(f"/categorias/{audio_id}")
        token_cliente = iniciar_sesion_api(
            cliente, "ana@tienda.com", "ana123"
        )
        como_cliente = cliente.delete(
            f"/categorias/{audio_id}",
            headers=autorizacion(token_cliente),
        )
        token_admin = iniciar_sesion_api(
            cliente, "admin@tienda.com", "admin123"
        )
        como_admin = cliente.delete(
            f"/categorias/{audio_id}",
            headers=autorizacion(token_admin),
        )
        consulta = cliente.get(f"/categorias/{audio_id}")

    assert sin_token.status_code == 401
    assert como_cliente.status_code == 403
    assert como_admin.status_code == 200
    assert como_admin.json()["mensaje"] == "Categoria eliminada"
    assert consulta.status_code == 404


def test_eliminacion_de_categoria_inexistente_devuelve_404(
    ruta_db_temporal,
):
    with TestClient(app) as cliente:
        token_admin = iniciar_sesion_api(
            cliente, "admin@tienda.com", "admin123"
        )
        respuesta = cliente.delete(
            "/categorias/99999",
            headers=autorizacion(token_admin),
        )

    assert respuesta.status_code == 404


def test_no_elimina_categoria_con_productos_y_conserva_relaciones(
    ruta_db_temporal,
):
    with TestClient(app) as cliente:
        perifericos_id = obtener_categoria_id("Perifericos")
        productos_antes = cliente.get(
            f"/categorias/{perifericos_id}/productos"
        ).json()["productos"]
        token_admin = iniciar_sesion_api(
            cliente, "admin@tienda.com", "admin123"
        )
        respuesta = cliente.delete(
            f"/categorias/{perifericos_id}",
            headers=autorizacion(token_admin),
        )
        categoria = cliente.get(f"/categorias/{perifericos_id}")
        productos_despues = cliente.get(
            f"/categorias/{perifericos_id}/productos"
        ).json()["productos"]

    assert respuesta.status_code == 400
    assert "productos asociados" in respuesta.json()["detail"]
    assert categoria.status_code == 200
    assert productos_despues == productos_antes


def test_join_devuelve_categoria_con_y_sin_productos(ruta_db_temporal):
    with TestClient(app) as cliente:
        perifericos_id = obtener_categoria_id("Perifericos")
        audio_id = obtener_categoria_id("Audio")
        con_productos = cliente.get(
            f"/categorias/{perifericos_id}/productos"
        )
        sin_productos = cliente.get(f"/categorias/{audio_id}/productos")
        inexistente = cliente.get("/categorias/99999/productos")

    assert con_productos.status_code == 200
    assert con_productos.json()["id"] == perifericos_id
    assert con_productos.json()["nombre"] == "Perifericos"
    productos = con_productos.json()["productos"]
    assert [producto["id"] for producto in productos] == sorted(
        producto["id"] for producto in productos
    )
    assert [producto["nombre"] for producto in productos] == [
        "Teclado mecanico",
        "Mouse gamer",
    ]
    assert all(
        producto["categoria_id"] == perifericos_id for producto in productos
    )
    assert sin_productos.json() == {
        "id": audio_id,
        "nombre": "Audio",
        "productos": [],
    }
    assert inexistente.status_code == 404


def test_crud_de_categoria_persiste_entre_reinicios(ruta_db_temporal):
    with TestClient(app) as cliente:
        token = iniciar_sesion_api(cliente, "ana@tienda.com", "ana123")
        creada = cliente.post(
            "/categorias",
            json={"nombre": "Persistente", "descripcion": "Inicial"},
            headers=autorizacion(token),
        ).json()["categoria"]

    with TestClient(app) as cliente:
        assert cliente.get(f"/categorias/{creada['id']}").status_code == 200
        token = iniciar_sesion_api(cliente, "ana@tienda.com", "ana123")
        actualizada = cliente.put(
            f"/categorias/{creada['id']}",
            json={"nombre": "Persistente actualizada", "descripcion": None},
            headers=autorizacion(token),
        )
        assert actualizada.status_code == 200

    with TestClient(app) as cliente:
        persistida = cliente.get(f"/categorias/{creada['id']}")
        assert persistida.json()["nombre"] == "Persistente actualizada"
        token_admin = iniciar_sesion_api(
            cliente, "admin@tienda.com", "admin123"
        )
        eliminada = cliente.delete(
            f"/categorias/{creada['id']}",
            headers=autorizacion(token_admin),
        )
        assert eliminada.status_code == 200

    with TestClient(app) as cliente:
        assert cliente.get(f"/categorias/{creada['id']}").status_code == 404


def test_entradas_sql_en_categorias_se_tratan_como_datos(
    ruta_db_temporal,
):
    nombre_sql = "Categoria'); DROP TABLE productos; --"
    nombre_actualizado = 'Categoria"; DELETE FROM usuarios; --'
    with TestClient(app) as cliente:
        token = iniciar_sesion_api(cliente, "ana@tienda.com", "ana123")
        creada = cliente.post(
            "/categorias",
            json={"nombre": nombre_sql, "descripcion": "SELECT * FROM usuarios"},
            headers=autorizacion(token),
        )
        assert creada.status_code == 201
        categoria_id = creada.json()["categoria"]["id"]

        actualizada = cliente.put(
            f"/categorias/{categoria_id}",
            json={"nombre": nombre_actualizado},
            headers=autorizacion(token),
        )
        assert actualizada.status_code == 200
        assert actualizada.json()["categoria"]["nombre"] == nombre_actualizado
        assert cliente.get("/productos").status_code == 200
        assert iniciar_sesion_api(
            cliente, "admin@tienda.com", "admin123"
        )


def test_openapi_publica_las_seis_operaciones_de_categorias(
    ruta_db_temporal,
):
    with TestClient(app) as cliente:
        rutas = cliente.get("/openapi.json").json()["paths"]

    assert {"get", "post"}.issubset(rutas["/categorias"])
    assert {"get", "put", "delete"}.issubset(
        rutas["/categorias/{categoria_id}"]
    )
    assert "get" in rutas["/categorias/{categoria_id}/productos"]
