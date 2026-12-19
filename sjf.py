from base_algorithm import AlgoritmoBase
from models import Estado, Proceso, Resultado


# Heredamos de AlgoritmoBase para reutilizar el deepcopy y el cálculo de métricas.
class SJF(AlgoritmoBase):

    def __init__(self):
        super().__init__(nombre="SJF")

    def simular(self, procesos: list[Proceso]) -> Resultado:
        # Sacamos una copia segura ordenada inicialmente por orden de llegada
        pendientes = self.copiar_y_ordenar(procesos)
        terminados = []  # se guardan todos los procesos a medida que acaban
        gantt = []       # bloques (nombre, inicio, duracion) para el grafico de gantt
        reloj = 0        

        # mientras queden procesos sin ejecutar, seguimos simulando
        while len(pendientes) > 0:
            # aqui severifican cuales procesos ya llegaron hasta el momento actual del reloj
            disponibles = []
            for p in pendientes:
                if p.llegada <= reloj:
                    p.estado = Estado.LISTO
                    disponibles.append(p)

            # si todavía no ha llegado ninguno, la CPU se queda esperando ("LIBRE")
            # hasta la llegada del siguiente proceso en la lista
            if len(disponibles) == 0:
                siguiente_llegada = pendientes[0].llegada
                tiempo_libre = siguiente_llegada - reloj
                gantt.append(("LIBRE", reloj, tiempo_libre))
                reloj = siguiente_llegada
                continue

            # agarramos al primero de la lista de disponibles y vamos comparando sus duraciones a ver 
            # cual el el siguiente a ser ejecutado, el cual es el de menor duracion
            elegido = disponibles[0]
            for p in disponibles[1:]:
                if p.duracion < elegido.duracion:
                    elegido = p
                elif p.duracion == elegido.duracion:
                    if p.llegada < elegido.llegada:
                        elegido = p
                    elif p.llegada == elegido.llegada and p.nombre < elegido.nombre:
                        elegido = p

            # al que sea elegido lo sacamos de la lista de pendientes y se va a ejecutar
            pendientes.remove(elegido)

            elegido.estado = Estado.EJECUTANDO
            elegido.inicio = reloj
            reloj += elegido.duracion
            elegido.tf = reloj                 
            elegido.restante = 0
            elegido.estado = Estado.TERMINADO

            # guardamos el bloque en el gantt y pasamos el proceso a terminados
            gantt.append((elegido.nombre, elegido.inicio, elegido.duracion))
            terminados.append(elegido)

        # aqui le pasamos la lista de terminados a la clase base para calcular
        # las metricas correspondientes tanto indivisuales como globales del sistema
        return self.calcular_resultados(terminados, gantt, reloj)