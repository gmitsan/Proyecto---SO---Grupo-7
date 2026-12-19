from dataclasses import dataclass
from enum import Enum


# Usamos Enum para tener una lista fija de los 4 estados posibles de un proceso
class Estado(Enum):
    NUEVO = "Nuevo"
    LISTO = "Listo"
    EJECUTANDO = "Ejecutando"
    TERMINADO = "Terminado"


# Con @dataclass nos ahorramos escribir el __init__ a mano y queda claro
# k datos tiene cada proceso que va a pasar por el simulador
@dataclass
class Proceso:
    nombre: str                  # "P1", "P2" ...
    llegada: int                 # tiempo en la que llega a la cola
    duracion: int                # tiempo de CPU necesita para terminar (rafaga)
    prioridad: int = 0           # Lo dejamos en 0 por defecto para los algoritmos que no lo usan
    estado: Estado = Estado.NUEVO

    # Estos campos se van llenando mientras corre la simulacion:
    restante: int = 0            # cuanto le falta por ejecutarse (clave para Round Robin)
    inicio: int | None = None    # la primera vez que toca la CPU

    # Metricas por proceso 
    tf: int | None = None        # TF: Tiempo de Finalizacion (cuándo termina)
    ttr: int = 0                 # TTR: Tiempo de Retorno (TF - llegada)
    te: int = 0                  # TE: Tiempo de Espera (TTR - duracion)
    tr: int = 0                  # TR: Tiempo de Respuesta (inicio - llegada)

    # Esto corre automaticamente apenas se crea un Proceso
    # Lo pusimos para frenar de una vez si alguien mete datos invalidos, como una rafaga de 0 o negativa
    def __post_init__(self):
        if self.llegada < 0:
            raise ValueError(f"La llegada de {self.nombre} no puede ser negativa.")
        if self.duracion <= 0:
            raise ValueError(f"La duración de {self.nombre} debe ser mayor a 0.")
        self.restante = self.duracion


# Esta clase es la caja donde metemos todo lo que devolvió un algoritmo
# Aqui SI van las metricas del sistema
@dataclass
class Resultado:
    algoritmo: str               # "FCFS", "SJF" ...
    procesos: list[Proceso]      # Lista de procesos ya terminados con sus metricas propias
    gantt: list[tuple]           # Bloques (nombre, inicio, duracion) listos para dibujar el Gantt
    ttr_promedio: float          # m_sistema1: promedio de TTR
    te_promedio: float           # m_sistema2: promedio de TE (waiting time)
    uso_cpu: float               # m_sistema3: % del tiempo en que la CPU trabajo
    throughput: float            # m_sistema4: procesos terminados por unidad de tiempo