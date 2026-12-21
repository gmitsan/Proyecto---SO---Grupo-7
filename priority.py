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
        nombre = "Prioridades (Con desalojo)" if apropiativo else "Prioridades (Sin desalojo)"
        super().__init__(nombre=nombre)
        self.apropiativo = apropiativo

    def simular(self, procesos: list[Proceso]) -> Resultado:
        cola = self.copiar_y_ordenar(procesos)
        listos = []
        terminados = []
        gantt = []
        reloj = 0

        while cola or listos:
            # Agrega los procesos que ya llegaron
            while cola and cola[0].llegada <= reloj:
                p = cola.pop(0)
                p.estado = Estado.LISTO
                listos.append(p)

            # Si no hay nadie listo, la CPU queda libre 1 unidad
            if not listos:
                if gantt and gantt[-1][0] == "LIBRE":
                    gantt[-1] = ("LIBRE", gantt[-1][1], gantt[-1][2] + 1)
                else:
                    gantt.append(("LIBRE", reloj, 1))
                reloj += 1
                continue

            # Elige el de mayor prioridad (desempata por llegada y nombre)
            listos.sort(key=lambda p: (p.prioridad, p.llegada, p.nombre))
            p = listos[0]

            if p.inicio is None:
                p.inicio = reloj
            p.estado = Estado.EJECUTANDO

            # Con desalojo avanza 1; sin desalojo corre completo
            paso = 1 if self.apropiativo else p.restante

            if gantt and gantt[-1][0] == p.nombre:
                gantt[-1] = (p.nombre, gantt[-1][1], gantt[-1][2] + paso)
            else:
                gantt.append((p.nombre, reloj, paso))

            p.restante -= paso
            reloj += paso

            if p.restante == 0:
                listos.pop(0)
                p.tf = reloj
                p.estado = Estado.TERMINADO
                terminados.append(p)
            else:
                p.estado = Estado.LISTO

        terminados.sort(key=lambda p: (p.llegada, p.nombre))
        return self.calcular_resultados(terminados, gantt, reloj)
