import sqlite3
from pathlib import Path

# Ubicación de la base de datos
RUTA_DB = Path(__file__).resolve().parent / "taller.db"

# EJERCICIO 1: Conexión y creación de la tabla

conexion = sqlite3.connect(RUTA_DB)
cursor = conexion.cursor()

cursor.execute("""
    CREATE TABLE IF NOT EXISTS estudiantes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT NOT NULL,
        edad INTEGER,
        promedio REAL
    )
""")

conexion.commit()
conexion.close()

print("Base de datos creada correctamente.")
print("Tabla estudiantes creada correctamente.")

#----------------------------------------------------------
# EJERCICIO 2: Insertar datos

conexion = sqlite3.connect(RUTA_DB)
cursor = conexion.cursor()
cursor.execute("DELETE FROM estudiantes")

# Insertar un estudiante con execute()
cursor.execute("""
    INSERT INTO estudiantes (nombre, edad, promedio)
    VALUES (?, ?, ?)
""", ("Laura", 20, 4.5))

# Insertar varios estudiantes con executemany()
estudiantes = [
    ("Carlos", 22, 3.8),
    ("Ana", 19, 4.7),
    ("Daniel", 24, 4.2),
    ("Sofia", 21, 4.9)
]

cursor.executemany("""
    INSERT INTO estudiantes (nombre, edad, promedio)
    VALUES (?, ?, ?)
""", estudiantes)

conexion.commit()
conexion.close()

print("Estudiantes registrados correctamente.")

#----------------------------------------------------------
# EJERCICIO 3: Consultar datos

conexion = sqlite3.connect(RUTA_DB)
cursor = conexion.cursor()

# Consultar todos los estudiantes
print("\n--- Todos los estudiantes ---")
cursor.execute("SELECT * FROM estudiantes")
print(cursor.fetchall())

# Filtrar estudiantes mayores de 20 años
print("\n--- Estudiantes mayores de 20 años ---")
cursor.execute(
    "SELECT * FROM estudiantes WHERE edad > ?",
    (20,)
)
print(cursor.fetchall())

# Ordenar por promedio de mayor a menor
print("\n--- Estudiantes ordenados por promedio ---")
cursor.execute("""
    SELECT * FROM estudiantes
    ORDER BY promedio DESC
""")
print(cursor.fetchall())

# Consultar los tres mejores promedios
print("\n--- Tres mejores promedios ---")
cursor.execute("""
    SELECT * FROM estudiantes
    ORDER BY promedio DESC
    LIMIT 3
""")
print(cursor.fetchall())

# Consultar un solo estudiante
print("\n--- Consultar a Laura ---")
cursor.execute(
    "SELECT * FROM estudiantes WHERE nombre = ?",
    ("Laura",)
)
print(cursor.fetchone())

conexion.close()

#----------------------------------------------------------
# EJERCICIO 4: Actualizar y eliminar registros

conexion = sqlite3.connect(RUTA_DB)
cursor = conexion.cursor()

# Obtener el ID actual de Carlos
cursor.execute(
    "SELECT id FROM estudiantes WHERE nombre = ?",
    ("Carlos",)
)
id_carlos = cursor.fetchone()[0]

# Actualizar el promedio de Carlos
cursor.execute("""
    UPDATE estudiantes
    SET promedio = ?
    WHERE id = ?
""", (4.6, id_carlos))

print("\n--- Actualizar estudiante ---")
print("Filas actualizadas:", cursor.rowcount)

# Obtener el ID actual de Daniel
cursor.execute(
    "SELECT id FROM estudiantes WHERE nombre = ?",
    ("Daniel",)
)
id_daniel = cursor.fetchone()[0]

# Eliminar a Daniel
cursor.execute("""
    DELETE FROM estudiantes
    WHERE id = ?
""", (id_daniel,))

print("\n--- Eliminar estudiante ---")
print("Filas eliminadas:", cursor.rowcount)

conexion.commit()

# Consultar el resultado final
print("\n--- Tabla después de actualizar y eliminar ---")
cursor.execute("SELECT * FROM estudiantes")
print(cursor.fetchall())

conexion.close()

#----------------------------------------------------------
# EJERCICIO 5: Leer por nombre de columna

conexion = sqlite3.connect(RUTA_DB)

# Permitir el acceso mediante nombres de columnas
conexion.row_factory = sqlite3.Row

cursor = conexion.cursor()

cursor.execute("SELECT * FROM estudiantes")
filas = cursor.fetchall()

# Acceder a los datos por nombre
print("\n--- Lectura por nombre de columna ---")

for fila in filas:
    print(f"Nombre: {fila['nombre']}, Promedio: {fila['promedio']}")

# Convertir las filas a diccionarios
print("\n--- Registros como diccionarios ---")

for fila in filas:
    print(dict(fila))

conexion.close()

#----------------------------------------------------------
# DEMOSTRACIÓN: Inyección SQL y su prevención
# Ejercicio académico sobre una base de datos local de prueba.

conexion = sqlite3.connect(RUTA_DB)
conexion.row_factory = sqlite3.Row
cursor = conexion.cursor()

dato = "' OR '1'='1"

# Consulta insegura: únicamente para la demostración
print("\n--- CONSULTA INSEGURA ---")

consulta_insegura = f"SELECT * FROM estudiantes WHERE nombre = '{dato}'"

print("Consulta:", consulta_insegura)

cursor.execute(consulta_insegura)
resultados = cursor.fetchall()

for fila in resultados:
    print(dict(fila))

print("Registros encontrados:", len(resultados))

# Consulta segura mediante parámetros
print("\n--- CONSULTA SEGURA ---")

consulta_segura = "SELECT * FROM estudiantes WHERE nombre = ?"

print("Consulta:", consulta_segura)

cursor.execute(consulta_segura, (dato,))
resultados = cursor.fetchall()

print("Resultados:", [dict(fila) for fila in resultados])
print("Registros encontrados:", len(resultados))

conexion.close()
