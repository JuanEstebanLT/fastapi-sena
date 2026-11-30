<div align="center">

# FastAPI · SENA

**Desarrollo de API REST con Python | Guías de aprendizaje**

[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Framework-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Pytest](https://img.shields.io/badge/Pruebas-pytest-0A9EDC?logo=pytest&logoColor=white)](https://docs.pytest.org/)
[![CI](https://github.com/JuanEstebanLT/fastapi-sena/actions/workflows/pruebas-fastapi.yml/badge.svg)](https://github.com/JuanEstebanLT/fastapi-sena/actions/workflows/pruebas-fastapi.yml)

**Servicio Nacional de Aprendizaje (SENA)**  
**Programa:** Análisis y Desarrollo de Software (ADSO)  
**Instructor:** Mateo Arroyave

**Responsable del repositorio:** [Juan Esteban Lezcano Tejada](https://github.com/JuanEstebanLT)  
**Integrantes:** Juan Esteban Lezcano Tejada · Mariana Suárez · Emanuel Villa

[Guías](#guías-de-aprendizaje) · [Arquitectura](#arquitectura-y-estructura) · [Instalación](#instalación) · [Pruebas](#pruebas-automatizadas) · [Evidencias](#organización-de-evidencias)

</div>

---

## Presentación

Repositorio académico que reúne el desarrollo progresivo de aplicaciones REST con **FastAPI**, conforme a las guías del curso. Cada guía se implementa en un módulo independiente, con sus propias instrucciones, ejemplos de ejecución y evidencias. Esta estructura facilita la revisión del instructor y permite continuar el proyecto sin alterar las actividades ya entregadas.

La **Guía 1** introduce las solicitudes HTTP de consulta, parámetros y documentación interactiva. La **Guía 2** amplía el proyecto mediante operaciones CRUD, validación de datos con **Pydantic** y separación de rutas mediante **APIRouter**. La **Guía 3** protege ese CRUD con OAuth2, hashes bcrypt, JWT y autorización por roles. La **Guía 5** incorpora persistencia con SQLite3, integridad referencial, consultas parametrizadas y operaciones relacionales. La Guía 4 no se desarrolló por indicación del instructor.

> **Alcance:** las aplicaciones son prácticas locales independientes. Los datos CRUD y los usuarios de las Guías 2 y 3 se almacenan temporalmente en memoria. La Guía 5 utiliza una base SQLite local persistente. No hay despliegue público.

## Guías de aprendizaje

| Guía | Contenido | Acceso al código y documentación | Evidencias | Sustentación |
| :--- | :--- | :--- | :--- | :--- |
| **01 · Fundamentos** | Endpoints GET, parámetros de ruta y consulta, Swagger UI | [README](guia_01/README.md) · [Laboratorio](guia_01/laboratorio_ev03/main.py) · [Catálogo](guia_01/catalogo_ev04/main.py) | [Informe PDF](evidencias/guia_01/Guia_01_Informe_Final_FastAPI.pdf) | [YouTube](https://youtu.be/39X68AKH1gg) · [MP4](evidencias/guia_01/Guia_01_Sustentacion_FastAPI.mp4) |
| **02 · CRUD modular** | POST, GET, PUT, DELETE; BaseModel, Pydantic y APIRouter | [README](guia_02/README.md) · [Productos](guia_02/tienda_api/routers/productos.py) · [Categorías](guia_02/tienda_api/routers/categorias.py) | [Informe PDF](evidencias/guia_02/GA2_FastAPI_Informe_Final_APA7_v1.0.pdf) · [Más evidencias](evidencias/guia_02/README.md) | [YouTube](https://youtu.be/8UsyPKH7UBY) · [MP4](evidencias/guia_02/GA2_FastAPI_Sustentacion_v1.0.mp4) |
| **03 · Seguridad** | OAuth2, bcrypt, JWT y roles sobre el CRUD modular | [README](guia_03/README.md) · [Aplicación](guia_03/tienda_api/main.py) · [Seguridad](guia_03/tienda_api/seguridad.py) | [Informe PDF v1.0](evidencias/guia_03/GA3_FastAPI_Informe_Final_APA7_v1.0.pdf) · [Índice](evidencias/guia_03/README.md) | [YouTube](https://youtu.be/20fL3UtHwVo) · [MP4](evidencias/guia_03/GA3_FastAPI_Sustentacion_v1.0.mp4) |
| **05 · Persistencia SQLite** | SQLite3, relaciones, persistencia, SQL parametrizado y seguridad JWT | [README](guia_05/README.md) · [Aplicación](guia_05/tienda_api/main.py) · [Base de datos](guia_05/tienda_api/database.py) | [Informe PDF v1.1](evidencias/guia_05/GA5_FastAPI_Informe_Final_APA7_v1.1.pdf) | [YouTube](https://youtu.be/lfJ-Z3wketU) · [Video de persistencia MP4](evidencias/guia_05/GA5_EV03_Prueba_Persistencia.mp4) |

Los informes finales de las Guías 2, 3 y 5 se encuentran publicados en PDF en sus carpetas de evidencias. Cada informe y su video están disponibles tanto en la carpeta de su guía como en el índice central.

**[Consultar el índice central de evidencias](evidencias/README.md)**

## Arquitectura y estructura

Cada guía define su propia aplicación FastAPI. Se utilizan paquetes de Python para aislar el contenido de las prácticas y routers para separar los recursos del catálogo y la autenticación.

~~~text
fastapi-sena/
├── README.md
├── requirements.txt                  # Dependencias de ejecución
├── requirements-dev.txt              # Dependencias de pruebas
├── .gitignore
├── guia_01/
│   ├── README.md
│   ├── main.py
│   ├── laboratorio_ev03/
│   │   └── main.py
│   ├── catalogo_ev04/
│   │   └── main.py
│   └── evidencias/
│       ├── README.md
│       ├── Guia_FastAPI_Final.pdf
│       └── Guia1 - FastAPI.mp4
├── guia_02/
│   ├── README.md
│   ├── tienda_api/
│   │   ├── main.py
│   │   └── routers/
│   │       ├── productos.py
│   │       └── categorias.py
│   └── evidencias/
│       ├── README.md
│       ├── GA2_FastAPI_Informe_Final_APA7_v1.0.pdf
│       └── GA2_FastAPI_Sustentacion_v1.0.mp4
├── guia_03/
│   ├── README.md
│   ├── tienda_api/
│   │   ├── main.py
│   │   ├── seguridad.py
│   │   └── routers/
│   │       ├── auth.py
│   │       ├── productos.py
│   │       └── categorias.py
│   └── evidencias/
│       ├── README.md
│       ├── GA3_FastAPI_Informe_Final_APA7_v1.0.pdf
│       └── GA3_FastAPI_Sustentacion_v1.0.mp4
├── guia_05/
│   ├── README.md
│   ├── taller_sql/
│   │   └── taller_sql.py
│   ├── tienda_api/
│   │   ├── database.py
│   │   ├── main.py
│   │   ├── seguridad.py
│   │   └── routers/
│   │       ├── usuarios.py
│   │       ├── productos.py
│   │       └── categorias.py
│   └── evidencias/
│       ├── GA5_FastAPI_Informe_Final_APA7_v1.1.pdf
│       └── GA5_EV03_Prueba_Persistencia.mp4
├── evidencias/                       # Índice central, sin archivos sueltos
│   ├── README.md
│   ├── guia_01/
│   │   ├── README.md
│   │   ├── Guia_01_Informe_Final_FastAPI.pdf
│   │   └── Guia_01_Sustentacion_FastAPI.mp4
│   ├── guia_02/
│   │   ├── README.md
│   │   ├── GA2_FastAPI_Informe_Final_APA7_v1.0.pdf
│   │   └── GA2_FastAPI_Sustentacion_v1.0.mp4
│   ├── guia_03/
│   │   ├── README.md
│   │   ├── GA3_FastAPI_Informe_Final_APA7_v1.0.pdf
│   │   └── GA3_FastAPI_Sustentacion_v1.0.mp4
│   └── guia_05/
│       ├── GA5_FastAPI_Informe_Final_APA7_v1.1.pdf
│       └── GA5_EV03_Prueba_Persistencia.mp4
├── tests/
│   ├── test_guia_01.py
│   ├── test_guia_02.py
│   ├── test_guia_03.py
│   └── test_guia_05.py
└── .github/workflows/
    └── pruebas-fastapi.yml
~~~

**Nota:** el árbol destaca los archivos principales. Las carpetas de paquetes Python también contienen archivos `__init__.py`.

### Archivos principales por guía

| Archivo | Función |
| :--- | :--- |
| [`guia_01/main.py`](guia_01/main.py) | Punto de partida de la primera guía |
| [`guia_01/laboratorio_ev03/main.py`](guia_01/laboratorio_ev03/main.py) | Laboratorio de seis endpoints GET |
| [`guia_01/catalogo_ev04/main.py`](guia_01/catalogo_ev04/main.py) | Catálogo de cinco endpoints GET |
| [`guia_02/tienda_api/main.py`](guia_02/tienda_api/main.py) | Aplicación principal; registra los routers |
| [`guia_02/tienda_api/routers/productos.py`](guia_02/tienda_api/routers/productos.py) | CRUD de productos y validación de entrada |
| [`guia_02/tienda_api/routers/categorias.py`](guia_02/tienda_api/routers/categorias.py) | CRUD de categorías y validación de entrada |
| [`guia_03/tienda_api/main.py`](guia_03/tienda_api/main.py) | Aplicación protegida de la Guía 3 |
| [`guia_03/tienda_api/seguridad.py`](guia_03/tienda_api/seguridad.py) | Hashes, JWT y dependencias de autorización |
| [`guia_05/tienda_api/main.py`](guia_05/tienda_api/main.py) | Aplicación persistente; inicializa SQLite y registra los routers |
| [`guia_05/tienda_api/database.py`](guia_05/tienda_api/database.py) | Conexión, esquema, integridad referencial y datos iniciales |
| [`guia_05/tienda_api/seguridad.py`](guia_05/tienda_api/seguridad.py) | Autenticación y autorización respaldadas por SQLite |
| [`guia_05/taller_sql/taller_sql.py`](guia_05/taller_sql/taller_sql.py) | Taller académico de SQL e inyección controlada |
| [`tests/test_guia_01.py`](tests/test_guia_01.py) | Pruebas automatizadas de la Guía 1 |
| [`tests/test_guia_02.py`](tests/test_guia_02.py) | Pruebas automatizadas de la Guía 2 |
| [`tests/test_guia_03.py`](tests/test_guia_03.py) | Pruebas automatizadas de autenticación y roles de la Guía 3 |
| [`tests/test_guia_05.py`](tests/test_guia_05.py) | Pruebas de persistencia, seguridad, CRUD e integridad de la Guía 5 |

## Instalación

**Requisitos:** Python 3.12 o compatible, `pip` y Git. Los comandos siguientes están pensados para Windows; se ejecutan desde la raíz del repositorio.

**1. Clonar y crear un entorno virtual**

~~~powershell
git clone https://github.com/JuanEstebanLT/fastapi-sena.git
cd fastapi-sena
py -m venv venv
~~~

**2. Activar el entorno**

En PowerShell:

~~~powershell
.\venv\Scripts\Activate.ps1
~~~

En CMD:

~~~bat
venv\Scripts\activate.bat
~~~

**3. Instalar dependencias**

~~~powershell
python -m pip install -r requirements.txt
~~~

Para ejecutar las pruebas automatizadas:

~~~powershell
python -m pip install -r requirements-dev.txt
~~~

## Ejecutar las aplicaciones

Iniciar **una aplicación por vez** en el puerto 8000. Detenerla con **Ctrl + C** antes de iniciar otra.

**Guía 1 — Laboratorio de endpoints GET**

~~~powershell
python -m uvicorn guia_01.laboratorio_ev03.main:app --reload
~~~

**Guía 1 — Catálogo**

~~~powershell
python -m uvicorn guia_01.catalogo_ev04.main:app --reload
~~~

**Guía 2 — API de tienda con CRUD**

~~~powershell
python -m uvicorn guia_02.tienda_api.main:app --reload
~~~

**Guía 3 — API de tienda protegida**

Configure primero `JWT_SECRET_KEY` como explica el [README de la Guía 3](guia_03/README.md) y ejecute:

~~~powershell
python -m uvicorn guia_03.tienda_api.main:app --reload
~~~

**Guía 5 — API de tienda persistente con SQLite**

Configure primero `JWT_SECRET_KEY` como explica el [README de la Guía 5](guia_05/README.md) y ejecute:

~~~powershell
python -m uvicorn guia_05.tienda_api.main:app --reload
~~~

Con el servidor activo:

- **Swagger UI:** http://127.0.0.1:8000/docs
- **ReDoc:** http://127.0.0.1:8000/redoc
- **Especificación OpenAPI:** http://127.0.0.1:8000/openapi.json

La Guía 2 publica **cinco endpoints de productos y cinco de categorías**, además de una ruta de bienvenida. El servidor genera los identificadores y devuelve respuestas HTTP apropiadas, como 200, 201, 404 y 422.

## Pruebas automatizadas

La validación técnica utiliza `pytest` y `TestClient`. Para ejecutar las pruebas desde la raíz:

~~~powershell
python -m pytest tests/test_guia_01.py -q
python -m pytest tests/test_guia_02.py -q
python -m pytest tests/test_guia_03.py -q
python -m pytest tests/test_guia_05.py -q
python -m pytest tests -q
~~~

La ejecución también está configurada en [GitHub Actions](.github/workflows/pruebas-fastapi.yml) para comprobar los cambios enviados a `main`. Las pruebas cubren rutas, CRUD, validación, autenticación, persistencia, SQL parametrizado, integridad referencial y permisos por roles. La validación local final de la Guía 5 registró **71 pruebas aprobadas**.

> Las pruebas automatizadas **complementan**, pero no reemplazan, las capturas reales de Swagger UI requeridas como evidencia práctica.

## Organización de evidencias

Las evidencias se presentan en **dos ubicaciones por guía**:

1. **Carpeta individual:** `guia_XX/evidencias/`. Contiene los documentos y las grabaciones correspondientes a la guía.
2. **Índice central:** `evidencias/guia_XX/`. Reúne una copia organizada para facilitar la consulta de todas las guías desde un mismo punto.

La carpeta `evidencias/` contiene únicamente el índice y las subcarpetas identificadas por guía; **no mantiene informes o videos sueltos**.

- [Evidencias generales — índice](evidencias/README.md)
- [Evidencias Guía 1 — carpeta central](evidencias/guia_01/README.md) · [carpeta individual](guia_01/evidencias/README.md)
- [Evidencias Guía 2 — carpeta central](evidencias/guia_02/README.md) · [carpeta individual](guia_02/evidencias/README.md)
- [Evidencias Guía 3 — carpeta central](evidencias/guia_03/README.md) · [carpeta individual](guia_03/evidencias/README.md)
- [Evidencias Guía 5 — informe central](evidencias/guia_05/GA5_FastAPI_Informe_Final_APA7_v1.1.pdf) · [informe individual](guia_05/evidencias/GA5_FastAPI_Informe_Final_APA7_v1.1.pdf) · [sustentación en YouTube](https://youtu.be/lfJ-Z3wketU) · [video central](evidencias/guia_05/GA5_EV03_Prueba_Persistencia.mp4) · [video individual](guia_05/evidencias/GA5_EV03_Prueba_Persistencia.mp4)

**Estado de entrega:** las Guías 1, 2 y 3 conservan su código y evidencias publicadas. La Guía 5 cuenta con código persistente, pruebas automatizadas, informe final PDF y video de persistencia MP4 publicados en las dos carpetas de evidencias.

## Referencias técnicas

- [Documentación oficial de FastAPI](https://fastapi.tiangolo.com/)
- [FastAPI: aplicaciones en múltiples archivos](https://fastapi.tiangolo.com/tutorial/bigger-applications/)
- [Pydantic: modelos](https://docs.pydantic.dev/latest/concepts/models/)
- [Documentación de Uvicorn](https://www.uvicorn.org/)
- [Documentación de pytest](https://docs.pytest.org/)
- [Documentación de SQLite](https://www.sqlite.org/docs.html)

---

<div align="center">

**Proyecto académico · SENA · ADSO**  
**Responsable del repositorio:** [Juan Esteban Lezcano Tejada (JuanEstebanLT)](https://github.com/JuanEstebanLT)

</div>
