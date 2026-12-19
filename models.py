from dataclasses import dataclass
from enum import Enum


class Estado(Enum):
    NUEVO = "Nuevo"
    LISTO = "Listo"
    EJECUTANDO = "Ejecutando"
    TERMINADO = "Terminado"


# @dataclass crea automáticamente la clase y el __init__.
# Es importante porque reduce código repetitivo y facilita leer qué datos tiene cada proceso.
@dataclass
class Proceso:
    nombre: str                  # "P1", "P2"
    llegada: int                 # En qué segundo llega el proceso
    duracion: int                # Cuántos segundos necesita usar la CPU (ráfaga)
    prioridad: int = 0           # Se usará en el algoritmo de Prioridades (0 por defecto)
    estado: Estado = Estado.NUEVO

    # Estos valores se llenan solos cuando corre la simulación.
    # Se inicializan en 0 o None porque todavía no sabemos el resultado antes de simular.
    restante: int = 0            # Cuánto tiempo le falta para terminar (útil en Round Robin)
    inicio: int | None = None    # Segundo en que empezó a ejecutarse por primera vez
    fin: int | None = None       # Segundo en que terminó por completo
    espera: int = 0              # Cuánto tiempo estuvo esperando sin usar la CPU
    retorno: int = 0             # Tiempo total desde que llegó hasta que terminó

    # __post_init__ corre automáticamente justo después de crear el Proceso.
    # Es importante para proteger el simulador de datos inválidos (ej. duraciones negativas).
    def __post_init__(self):
        if self.llegada < 0:
            raise ValueError(f"La llegada de {self.nombre} no puede ser negativa.")
        if self.duracion <= 0:
            raise ValueError(f"La duración de {self.nombre} debe ser mayor a 0.")
        self.restante = self.duracion


# Guarda toda la respuesta final de un algoritmo en un solo paquete.
# Es importante porque así la interfaz gráfica (GUI) y las pruebas reciben siempre el mismo formato.
@dataclass
class Resultado:
    algoritmo: str               # Nombre del algoritmo (ej: "FCFS")
    procesos: list[Proceso]      # Lista de procesos ya con sus tiempos calculados
    gantt: list[tuple]           # Pasos en orden: (nombre, inicio, duracion) para dibujar el gráfico
    espera_promedio: float       # Promedio de espera de todos los procesos
    retorno_promedio: float      # Promedio de retorno de todos los procesos
    uso_cpu: float               # Porcentaje del tiempo en que la CPU estuvo trabajando