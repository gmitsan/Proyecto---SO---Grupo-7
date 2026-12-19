from base_algorithm import AlgoritmoBase
from models import Estado, Proceso, Resultado


# Heredamos de AlgoritmoBase para no tener que repetir ni el deepcopy ni las fórmulas.
class FCFS(AlgoritmoBase):

    def __init__(self):
        super().__init__(nombre="FCFS")

    def simular(self, procesos: list[Proceso]) -> Resultado:
        # Primero sacamos una copia ya ordenada por orden de llegada 
        cola = self.copiar_y_ordenar(procesos)
        gantt = []   # Aquí vamos anotando en que orden y cuanto tiempo corrio cada proceso
        reloj = 0    # Nuestro reloj de la simulación, arranca en 0

        for p in cola:
            p.estado = Estado.LISTO

            # Si el reloj va por detras de la llegada del siguiente proceso, significa que
            # la CPU se quedo esperando sin nada que hacer. Anotamos ese hueco como "LIBRE"
            # para que el grafico de Gantt y el porcentaje de uso de CPU salgan reales.
            if reloj < p.llegada:
                tiempo_libre = p.llegada - reloj
                gantt.append(("LIBRE", reloj, tiempo_libre))
                reloj = p.llegada

            # En FCFS no se interrumpe a nadie: el proceso agarra la CPU y corre hasta terminar.
            p.estado = Estado.EJECUTANDO
            p.inicio = reloj
            reloj += p.duracion
            p.tf = reloj                    # TF: Tiempo de Finalización
            p.restante = 0
            p.estado = Estado.TERMINADO

            # Guardamos el bloque en el Gantt: (quien corrio, cuando empezo, cuanto duro)
            gantt.append((p.nombre, p.inicio, p.duracion))

        # Al terminar la fila, le pasamos todo a la clase base para que haga los calculos finales
        # (TF, TTR, TE, TR por proceso, más promedios, uso de CPU y throughput del sistema)
        return self.calcular_resultados(cola, gantt, reloj)