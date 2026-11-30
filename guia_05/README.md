# Guía 5 — Persistencia de datos con SQLite3

**SENA · Análisis y Desarrollo de Software (ADSO)**
**Equipo:** Juan Esteban Lezcano Tejada · Mariana Suárez · Emanuel Villa

La Guía 5 convierte la tienda protegida de la Guía 3 en una API persistente. Los usuarios, productos y categorías se almacenan en SQLite mediante el módulo estándar `sqlite3`, sin ORM. La aplicación conserva OAuth2, JWT, bcrypt y autorización por roles, y agrega integridad referencial, consultas parametrizadas y operaciones relacionales.

## Objetivos

- Crear y conectar una base SQLite local.
- Modelar usuarios, productos y categorías con relaciones e integridad.
- Persistir operaciones CRUD después de reiniciar el servidor.
- Evitar inyección SQL en la API mediante parámetros `?`.
- Consultar categorías y productos relacionados mediante `LEFT JOIN`.
- Validar seguridad, persistencia y respuestas HTTP con pruebas automatizadas.

## Tecnologías

- Python 3.12 o compatible.
- FastAPI y Uvicorn.
- Pydantic v2.
- SQLite3 de la biblioteca estándar de Python.
- PyJWT con el algoritmo HS256.
- bcrypt para hashes de contraseñas.
- OAuth2 Password Bearer y `python-multipart`.
- pytest, HTTPX y `TestClient` para pruebas.

## Requisitos previos

- Python 3.12 o una versión compatible disponible como `python` o `py`.
- `pip` y Git.
- Una terminal ubicada en la raíz del repositorio.
- Una clave JWT local generada de forma aleatoria.

## Estructura

```text
guia_05/
├── __init__.py
├── README.md
├── taller_sql/
│   └── taller_sql.py
├── tienda_api/
│   ├── __init__.py
│   ├── database.py
│   ├── main.py
│   ├── seguridad.py
│   └── routers/
│       ├── __init__.py
│       ├── usuarios.py
│       ├── productos.py
│       └── categorias.py
└── evidencias/
    ├── GA5_FastAPI_Informe_Final_APA7_v1.1.pdf
    └── GA5_EV03_Prueba_Persistencia.mp4
```

Las pruebas de la guía se encuentran en [`tests/test_guia_05.py`](../tests/test_guia_05.py). La base operativa predeterminada es `guia_05/tienda_api/tienda.db`; es un archivo local ignorado por Git.

## Instalación y entorno virtual

### Windows PowerShell

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
```

Si la política de PowerShell impide activar scripts, se puede invocar directamente `venv\Scripts\python.exe` sin cambiar la política del sistema.

### Linux

```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
```

`requirements.txt` contiene solamente las dependencias de ejecución. `requirements-dev.txt` incluye además las herramientas necesarias para las pruebas.

## Configuración segura de JWT

La aplicación exige la variable de entorno `JWT_SECRET_KEY` para firmar y validar tokens. No existe una clave real en el repositorio y los archivos `.env` están ignorados.

Generar una clave temporal y asignarla en PowerShell:

```powershell
$env:JWT_SECRET_KEY = python -c "import secrets; print(secrets.token_urlsafe(48))"
```

En Linux:

```bash
export JWT_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
```

La variable dura solamente durante la sesión de la terminal. En un sistema productivo debe configurarse mediante un gestor de secretos y no escribirse en el código, documentación, historial de Git o capturas.

La ruta de la base también puede aislarse opcionalmente con `TIENDA_DB_PATH`. Si no se define, se utiliza `guia_05/tienda_api/tienda.db`.

## Ejecución

Desde la raíz del repositorio y con `JWT_SECRET_KEY` configurada:

### Windows PowerShell

```powershell
python -m uvicorn guia_05.tienda_api.main:app --reload
```

Sin activar el entorno:

```powershell
.\venv\Scripts\python.exe -m uvicorn guia_05.tienda_api.main:app --reload
```

### Linux

```bash
python -m uvicorn guia_05.tienda_api.main:app --reload
```

Con el servidor activo:

- Swagger UI: <http://127.0.0.1:8000/docs>
- ReDoc: <http://127.0.0.1:8000/redoc>
- OpenAPI JSON: <http://127.0.0.1:8000/openapi.json>

## Inicialización mediante lifespan

`main.py` utiliza un administrador de contexto `lifespan`. Antes de aceptar solicitudes llama a `crear_tablas()` y `sembrar_datos()`. La primera función crea las tablas si no existen; la segunda inserta una sola vez los registros académicos iniciales y registra la versión en `PRAGMA user_version`.

Este ciclo evita reinicializaciones manuales y no borra los datos existentes al reiniciar Uvicorn. Todas las conexiones activan `PRAGMA foreign_keys = ON`.

## Persistencia y modelo relacional

SQLite almacena la información en un archivo local. Cada operación abre una conexión mediante `obtener_conexion()`, usa filas `sqlite3.Row` y cierra la conexión en un bloque `finally`.

| Tabla | Campos principales | Restricciones |
|---|---|---|
| `usuarios` | `id`, `correo`, `password_hash`, `rol` | Correo único; rol `admin` o `cliente` |
| `categorias` | `id`, `nombre`, `descripcion` | Nombre obligatorio y único |
| `productos` | `id`, `nombre`, `precio`, `stock`, `categoria_id`, `creado_por` | Precio positivo, stock no negativo y categoría obligatoria |

La relación es **categorías 1:N productos**: una categoría puede contener muchos productos y cada producto referencia una categoría mediante `productos.categoria_id`. La llave foránea usa `ON DELETE RESTRICT`, por lo que una categoría con productos no puede eliminarse. `creado_por` conserva el correo del autor como dato de auditoría y no es una llave foránea.

Las escrituras exitosas ejecutan `commit()`. Ante errores se ejecuta `rollback()` y se cierra la conexión. La base local, sus archivos journal/WAL y las bases del taller están excluidos de Git.

## Usuarios académicos

| Correo | Contraseña de demostración | Rol |
|---|---|---|
| `admin@tienda.com` | `admin123` | `admin` |
| `ana@tienda.com` | `ana123` | `cliente` |

Son cuentas exclusivamente locales. SQLite almacena hashes bcrypt, nunca las contraseñas originales. El registro público crea siempre usuarios con rol `cliente`.

## Endpoints y permisos

| Método | Ruta | Permiso | Resultado principal |
|---|---|---|---|
| GET | `/` | Público | Estado de la API |
| POST | `/auth/registro` | Público | Registra un cliente |
| POST | `/auth/login` | Público | Devuelve un JWT bearer |
| GET | `/auth/yo` | Token válido | Perfil y rol actuales |
| GET | `/productos` | Público | Lista de productos |
| GET | `/productos/{producto_id}` | Público | Producto individual |
| POST | `/productos` | Token válido | Crea y registra `creado_por` |
| PUT | `/productos/{producto_id}` | Token válido | Actualiza un producto |
| DELETE | `/productos/{producto_id}` | Administrador | Elimina un producto |
| GET | `/categorias` | Público | Lista de categorías |
| GET | `/categorias/{categoria_id}` | Público | Categoría individual |
| POST | `/categorias` | Token válido | Crea una categoría |
| PUT | `/categorias/{categoria_id}` | Token válido | Actualiza una categoría |
| DELETE | `/categorias/{categoria_id}` | Administrador | Elimina una categoría sin productos |
| GET | `/categorias/{categoria_id}/productos` | Público | Categoría y productos relacionados |

Un token ausente o inválido produce 401. Un usuario `cliente` autenticado que intenta eliminar recibe 403. Tanto clientes como administradores pueden crear y actualizar productos y categorías.

## Consultas parametrizadas y LEFT JOIN

Todos los valores externos de la API se envían a SQLite mediante marcadores `?`:

```python
conexion.execute(
    "SELECT id, nombre FROM categorias WHERE id = ?",
    (categoria_id,),
)
```

No se construyen sentencias de la API con f-strings ni concatenación. Esto impide que caracteres SQL enviados por el usuario cambien la estructura de la consulta.

La consulta de productos por categoría utiliza:

```sql
FROM categorias AS c
LEFT JOIN productos AS p ON c.id = p.categoria_id
WHERE c.id = ?
ORDER BY p.id
```

`LEFT JOIN` conserva la fila de la categoría aunque no tenga coincidencias en `productos`. En ese caso SQLite devuelve columnas de producto con `NULL` y la API responde con una lista `productos` vacía. Los alias separan los campos homónimos de ambas tablas y `ORDER BY p.id` mantiene un orden determinista.

## Respuestas HTTP

| Código | Uso |
|---|---|
| 200 | Consulta, actualización o eliminación exitosa |
| 201 | Usuario, producto o categoría creados |
| 400 | Duplicado, categoría inválida o intento de borrar una categoría relacionada |
| 401 | Credenciales o token ausentes, inválidos o vencidos |
| 403 | Operación de administrador solicitada por un cliente |
| 404 | Producto o categoría inexistente |
| 422 | Cuerpo, formulario o campos rechazados por Pydantic |

Los errores de integridad se convierten en mensajes controlados y no exponen detalles internos de SQLite.

## Taller SQL

Ejecutar desde la raíz:

```powershell
python guia_05/taller_sql/taller_sql.py
```

En Linux se utiliza el mismo comando con `python` o `python3`. El script crea `guia_05/taller_sql/taller.db`, ejecuta creación, inserción, consulta, actualización y eliminación, y compara una consulta segura con una consulta deliberadamente vulnerable.

La interpolación SQL incluida en esa demostración es intencional, está aislada de la API y utiliza solamente la base local del taller. No debe copiarse a código de aplicación.

## Pruebas automatizadas

Instalar `requirements-dev.txt` y ejecutar desde la raíz:

```powershell
python -m pytest tests/test_guia_05.py -q
python -m pytest tests -q
python -m compileall -q guia_05 tests
```

Las pruebas utilizan `tmp_path`, una variable `TIENDA_DB_PATH` temporal y una clave JWT exclusiva. No escriben en `tienda.db`. Cubren esquema, datos iniciales, bcrypt, JWT, roles, CRUD, persistencia entre reinicios, integridad referencial, consultas parametrizadas y `LEFT JOIN`.

## Evidencias

| Evidencia | Contenido |
|---|---|
| EV01 | Fundamentos y análisis documentados en el informe académico |
| EV02 | Taller práctico de SQLite en [`taller_sql.py`](taller_sql/taller_sql.py) |
| EV03 | Persistencia de la API y demostración audiovisual después de reiniciar |
| EV04 | CRUD persistente de categorías y consulta relacional con productos |

- [Informe final APA 7, versión 1.1](evidencias/GA5_FastAPI_Informe_Final_APA7_v1.1.pdf)
- [Video de sustentación de la Guía 5 en YouTube](https://youtu.be/lfJ-Z3wketU)
- [Video EV03 de persistencia](evidencias/GA5_EV03_Prueba_Persistencia.mp4)
- [Copia central del informe](../evidencias/guia_05/GA5_FastAPI_Informe_Final_APA7_v1.1.pdf)
- [Copia central del video](../evidencias/guia_05/GA5_EV03_Prueba_Persistencia.mp4)

Las dos ubicaciones conservan copias idénticas verificables mediante SHA-256. Los archivos PDF y MP4 son evidencias académicas y no deben modificarse durante la ejecución o las pruebas.

## Alcance y limitaciones

- La solución es académica y local; no incluye migraciones, despliegue productivo, recuperación de contraseña ni revocación de tokens.
- SQLite es apropiado para esta práctica, pero una aplicación distribuida requeriría una estrategia de base de datos y concurrencia diferente.
- Los nombres únicos usan la comparación predeterminada de SQLite.
- La base local no forma parte del repositorio.

[Volver al README principal](../README.md).
