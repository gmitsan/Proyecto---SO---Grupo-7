import csv
import json
from pathlib import Path
from models import Proceso


# pathlib maneja automáticamente las rutas en Windows sin dar errores.
CARPETA_DATA = Path(__file__).parent / "data"


# Lee un archivo CSV o JSON y devuelve una lista de objetos Proceso listos para simular
def cargar_procesos(ruta_archivo: str | Path) -> list[Proceso]:
    ruta = Path(ruta_archivo)

    if not ruta.exists():
        raise FileNotFoundError(f"No se encontró el archivo: {ruta}")

    extension = ruta.suffix.lower()

    if extension == ".csv":
        return _leer_csv(ruta)
    elif extension == ".json":
        return _leer_json(ruta)
    else:
        raise ValueError(f"Formato no soportado ({extension}). Usa un archivo .csv o .json.")


# Lee archivos CSV con columnas: nombre, llegada, duracion, prioridad
def _leer_csv(ruta: Path) -> list[Proceso]:
    procesos = []
    with open(ruta, mode="r", encoding="utf-8") as archivo:
        lector = csv.DictReader(archivo)
        for fila in lector:
            p = Proceso(
                nombre=fila["nombre"].strip(),
                llegada=int(fila["llegada"]),
                duracion=int(fila["duracion"]),
                prioridad=int(fila.get("prioridad", 0)),
            )
            procesos.append(p)
    return procesos


# Lee archivos JSON con una lista de diccionarios (mismos campos que el CSV)
def _leer_json(ruta: Path) -> list[Proceso]:
    procesos = []
    with open(ruta, mode="r", encoding="utf-8") as archivo:
        datos = json.load(archivo)
        for item in datos:
            p = Proceso(
                nombre=str(item["nombre"]).strip(),
                llegada=int(item["llegada"]),
                duracion=int(item["duracion"]),
                prioridad=int(item.get("prioridad", 0)),
            )
            procesos.append(p)
    return procesos


# Guarda una lista de procesos en CSV o JSON (por si el usuario crea un caso manual en la GUI)
def guardar_procesos(procesos: list[Proceso], ruta_archivo: str | Path) -> None:
    ruta = Path(ruta_archivo)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    extension = ruta.suffix.lower()

    if extension == ".csv":
        with open(ruta, mode="w", encoding="utf-8", newline="") as archivo:
            escritor = csv.writer(archivo)
            escritor.writerow(["nombre", "llegada", "duracion", "prioridad"])
            for p in procesos:
                escritor.writerow([p.nombre, p.llegada, p.duracion, p.prioridad])

    elif extension == ".json":
        datos = []
        for p in procesos:
            datos.append({
                "nombre": p.nombre,
                "llegada": p.llegada,
                "duracion": p.duracion,
                "prioridad": p.prioridad,
            })
        with open(ruta, mode="w", encoding="utf-8") as archivo:
            json.dump(datos, archivo, indent=4, ensure_ascii=False)
    else:
        raise ValueError(f"Formato no soportado ({extension}). Usa .csv o .json.")