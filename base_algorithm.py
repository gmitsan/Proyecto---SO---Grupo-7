from abc import ABC, abstractmethod
from copy import deepcopy
from models import Proceso, Resultado


# Esta clase no es un algoritmo como tal, es el molde que van a heredar todos los demas
# La hicimos abstracta (ABC) para obligar a que FCFS, SJF, RR y Prioridades tengan k
# si o si una función llamada simular(), y asi evitar incompatibilidades cuando juntemos todo
class AlgoritmoBase(ABC):

    def __init__(self, nombre: str):
        self.nombre = nombre

    # Antes de simular, sacamos una copia completa de los procesos y los ordenamos por llegada
    # El deepcopy es importante por k si no lo usamos, el primer algoritmo que corra
    # modifica los procesos originales (los deja terminados) y le daña los datos al siguiente algoritmo
    def copiar_y_ordenar(self, procesos: list[Proceso]) -> list[Proceso]:
        copia = deepcopy(procesos)
        return sorted(copia, key=lambda p: (p.llegada, p.nombre))

    # Aqui metimos todas las fórmulas en un solo lugar: las individuales (TF, TTR, TE, TR)
    # y las del sistema (promedios, uso de CPU y throughput).
    # Así no tenemos que copiar y pegar estas cuentas en los 4 archivos de algoritmos.
    def calcular_resultados(
        self, procesos: list[Proceso], gantt: list[tuple], tiempo_total: int
    ) -> Resultado:
        # Por si acaso mandan una lista vacia, devolvemos todo en 0 para que no explote el programa
        if not procesos:
            return Resultado(self.nombre, [], [], 0.0, 0.0, 0.0, 0.0)

        # Metricas por proceso (cada uno calcula las suyas):
        for p in procesos:
            p.ttr = p.tf - p.llegada        # TTR = TF - Llegada
            p.te = p.ttr - p.duracion       # TE  = TTR - Ráfaga
            p.tr = p.inicio - p.llegada     # TR  = Primera ejecución - Llegada

        # Metricas del sistema (un solo valor general):
        cantidad = len(procesos)
        ttr_prom = sum(p.ttr for p in procesos) / cantidad
        te_prom = sum(p.te for p in procesos) / cantidad

        # Para el uso de CPU solo sumamos los bloques donde si se ejecuto un proceso,
        # ignorando los momentos en los que la CPU se quedó sin hacer nada ("LIBRE")
        tiempo_trabajado = 0
        for nombre, _, duracion in gantt:
            if nombre != "LIBRE":
                tiempo_trabajado += duracion

        if tiempo_total > 0:
            uso_cpu = (tiempo_trabajado / tiempo_total) * 100
            # Throughput: cuantos procesos se completaron por cada unidad de tiempo
            throughput = cantidad / tiempo_total
        else:
            uso_cpu = 0.0
            throughput = 0.0


        return Resultado(
            algoritmo=self.nombre,
            procesos=procesos,
            gantt=gantt,
            ttr_promedio=round(ttr_prom, 2),
            te_promedio=round(te_prom, 2),
            uso_cpu=round(uso_cpu, 2),
            throughput=round(throughput, 4),
        )

    # Este metodo queda vacio a proposito porque cada algoritmo decide el orden a su manera
    @abstractmethod
    def simular(self, procesos: list[Proceso]) -> Resultado:
        pass