from models import Estado, Proceso, Resultado
from base_algorithm import AlgoritmoBase


class Prioridades(AlgoritmoBase):
    """
    Algoritmo de planificación por Prioridades (con y sin desalojo).

    - apropiativo=False: Sin desalojo (no expropiativo).
    - apropiativo=True:  Con desalojo (expropiativo / preempción).
    - Convención: número de prioridad más bajo = mayor prioridad (ej. 1 > 2).
    - Desempate: orden de llegada y luego nombre del proceso.
    """

    def __init__(self, apropiativo: bool = False):
        nombre = (
            "Prioridades (Con desalojo)"
            if apropiativo
            else "Prioridades (Sin desalojo)"
        )
        super().__init__(nombre)
        self.apropiativo = apropiativo

    def simular(self, procesos: list[Proceso]) -> Resultado:
        cola_procesos = self.copiar_y_ordenar(procesos)
        if not cola_procesos:
            return self.calcular_resultados([], [], 0)

        if self.apropiativo:
            return self._simular_con_desalojo(cola_procesos)
        return self._simular_sin_desalojo(cola_procesos)

    def _simular_sin_desalojo(self, cola_procesos: list[Proceso]) -> Resultado:
        tiempo = 0
        pendientes = list(cola_procesos)
        listos: list[Proceso] = []
        terminados: list[Proceso] = []
        gantt: list[tuple] = []

        while len(terminados) < len(cola_procesos):
            while pendientes and pendientes[0].llegada <= tiempo:
                p = pendientes.pop(0)
                p.estado = Estado.LISTO
                listos.append(p)

            if not listos:
                siguiente_llegada = pendientes[0].llegada
                gantt.append(("LIBRE", tiempo, siguiente_llegada - tiempo))
                tiempo = siguiente_llegada
                continue

            listos.sort(key=lambda p: (p.prioridad, p.llegada, p.nombre))
            actual = listos.pop(0)

            actual.estado = Estado.EJECUTANDO
            if actual.inicio is None:
                actual.inicio = tiempo

            gantt.append((actual.nombre, tiempo, actual.duracion))
            tiempo += actual.duracion
            actual.restante = 0
            actual.tf = tiempo
            actual.estado = Estado.TERMINADO
            terminados.append(actual)

        terminados.sort(key=lambda p: (p.llegada, p.nombre))
        return self.calcular_resultados(terminados, gantt, tiempo)

    def _simular_con_desalojo(self, cola_procesos: list[Proceso]) -> Resultado:
        tiempo = 0
        pendientes = list(cola_procesos)
        listos: list[Proceso] = []
        terminados: list[Proceso] = []
        gantt: list[tuple] = []

        proceso_anterior = None
        inicio_bloque = 0
        duracion_bloque = 0

        def cerrar_bloque():
            if proceso_anterior is not None and duracion_bloque > 0:
                gantt.append((proceso_anterior, inicio_bloque, duracion_bloque))

        while len(terminados) < len(cola_procesos):
            while pendientes and pendientes[0].llegada <= tiempo:
                p = pendientes.pop(0)
                p.estado = Estado.LISTO
                listos.append(p)

            if not listos:
                if proceso_anterior != "LIBRE":
                    cerrar_bloque()
                    proceso_anterior = "LIBRE"
                    inicio_bloque = tiempo
                    duracion_bloque = 1
                else:
                    duracion_bloque += 1
                tiempo += 1
                continue

            listos.sort(key=lambda p: (p.prioridad, p.llegada, p.nombre))
            actual = listos[0]

            if actual.inicio is None:
                actual.inicio = tiempo

            actual.estado = Estado.EJECUTANDO

            if proceso_anterior != actual.nombre:
                cerrar_bloque()
                proceso_anterior = actual.nombre
                inicio_bloque = tiempo
                duracion_bloque = 1
            else:
                duracion_bloque += 1

            actual.restante -= 1
            tiempo += 1

            if actual.restante == 0:
                listos.pop(0)
                actual.tf = tiempo
                actual.estado = Estado.TERMINADO
                terminados.append(actual)
            else:
                actual.estado = Estado.LISTO

        cerrar_bloque()
        terminados.sort(key=lambda p: (p.llegada, p.nombre))
        return self.calcular_resultados(terminados, gantt, tiempo)