from abc import ABC, abstractmethod
from copy import deepcopy
from models import Proceso, Resultado


# ABC (Abstract Base Class) funciona como un contrato o molde obligatorio.
# Es importante porque obliga a que todos los algoritmos tengan la función "simular()",
# evitando que el código de cada compañero se mezcle o sea incompatible con la GUI.
class AlgoritmoBase(ABC):

    def __init__(self, nombre: str):
        self.nombre = nombre

    # Crea una copia de la lista de procesos y los ordena por hora de llegada.
    # Es MUY importante usar deepcopy para no modificar la lista original,
    # así puedes correr los 4 algoritmos seguidos con exactamente los mismos datos.
    def copiar_y_ordenar(self, procesos: list[Proceso]) -> list[Proceso]:
        copia = deepcopy(procesos)
        return sorted(copia, key=lambda p: (p.llegada, p.nombre))

    # Centraliza las fórmulas matemáticas en un solo lugar.
    # Es importante porque garantiza que todos los algoritmos calculen las métricas igual
    # y evita repetir estas mismas fórmulas en 4 archivos distintos.
    def calcular_resultados(
        self, procesos: list[Proceso], gantt: list[tuple], tiempo_total: int
    ) -> Resultado:
        if not procesos:
            return Resultado(self.nombre, [], [], 0.0, 0.0, 0.0)

        for p in procesos:
            # Fórmulas clásicas de Sistemas Operativos:
            p.retorno = p.fin - p.llegada
            p.espera = p.retorno - p.duracion

        cantidad = len(procesos)
        espera_prom = sum(p.espera for p in procesos) / cantidad
        retorno_prom = sum(p.retorno for p in procesos) / cantidad

        # Sumamos solo el tiempo en que la CPU trabajó (ignorando cuando estuvo "LIBRE")
        tiempo_trabajado = sum(duracion for nombre, _, duracion in gantt if nombre != "LIBRE")
        uso_cpu = (tiempo_trabajado / tiempo_total * 100) if tiempo_total > 0 else 0.0

        return Resultado(
            algoritmo=self.nombre,
            procesos=procesos,
            gantt=gantt,
            espera_promedio=round(espera_prom, 2),
            retorno_promedio=round(retorno_prom, 2),
            uso_cpu=round(uso_cpu, 2),
        )

    # @abstractmethod exige que cada algoritmo (FCFS, SJF, etc.) escriba su propia lógica aquí.
    @abstractmethod
    def simular(self, procesos: list[Proceso]) -> Resultado:
        pass