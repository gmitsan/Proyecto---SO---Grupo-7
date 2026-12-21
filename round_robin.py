from collections import deque
from base_algorithm import AlgoritmoBase
from models import Estado, Proceso, Resultado


# --- Helpers de acceso y ordenamiento ---

def obtener_llegada(proceso: Proceso) -> tuple[int, str]:
    # devuelve la clave (llegada, nombre) para ordenar llegadas y desempatar
    return (proceso.llegada, proceso.nombre)


# --- Validacion de casos especiales ---

def validar_quantum(quantum: int) -> None:
    # verifica que el quantum sea un entero positivo valido
    if not isinstance(quantum, int) or isinstance(quantum, bool) or quantum <= 0:
        raise ValueError(f"El quantum debe ser un entero mayor a 0, recibido: {quantum}")


def validar_procesos(procesos: list[Proceso]) -> None:
    # verifica que cada proceso tenga tiempos de llegada y rafaga validos
    for proceso in procesos:
        if proceso.llegada < 0:
            raise ValueError(f"Tiempo de llegada invalido en proceso: {proceso.nombre}")
        if proceso.duracion <= 0:
            raise ValueError(f"Duracion (rafaga) invalida en proceso: {proceso.nombre}")


# --- Gestion de cola circular y ejecucion por quantum exacto (Round Robin) ---

def encolar_llegadas(
    pendientes: deque[Proceso],
    cola_listos: deque[Proceso],
    reloj: int,
) -> None:
    # mueve a la cola circular de listos todos los procesos que ya llegaron hasta el reloj actual
    while pendientes and pendientes[0].llegada <= reloj:
        proceso = pendientes.popleft()
        proceso.estado = Estado.LISTO
        cola_listos.append(proceso)


def registrar_bloque_libre(
    gantt: list[tuple],
    inicio: int,
    duracion: int,
) -> None:
    # registra un bloque de tiempo libre/espera en el Gantt, fusionandolo si ya habia uno contiguo
    if duracion <= 0:
        return
    if gantt and gantt[-1][0] == "LIBRE" and gantt[-1][1] + gantt[-1][2] == inicio:
        _, inicio_ant, duracion_ant = gantt[-1]
        gantt[-1] = ("LIBRE", inicio_ant, duracion_ant + duracion)
    else:
        gantt.append(("LIBRE", inicio, duracion))


def avanzar_tiempo_ocioso(
    pendientes: deque[Proceso],
    gantt: list[tuple],
    reloj: int,
) -> tuple[int, int]:
    # si no hay procesos listos en el tiempo actual, avanza el reloj directamente
    # hasta la llegada del siguiente proceso y registra el bloque LIBRE en el Gantt
    siguiente_llegada = pendientes[0].llegada
    tiempo_libre = siguiente_llegada - reloj
    if tiempo_libre > 0:
        registrar_bloque_libre(gantt, reloj, tiempo_libre)
        reloj = siguiente_llegada
    return reloj, tiempo_libre


def ejecutar_turno(
    actual: Proceso,
    reloj: int,
    quantum: int,
) -> tuple[int, int, int, int, str]:
    # ejecuta el proceso dentro de un turno de quantum exacto (NO se reinicia si termina antes)
    actual.estado = Estado.EJECUTANDO
    if actual.inicio is None:
        actual.inicio = reloj

    tiempo_ejecucion = min(quantum, actual.restante)
    reloj_fin_proceso = reloj + tiempo_ejecucion
    actual.restante -= tiempo_ejecucion

    # si el proceso termina antes de consumir todo el quantum, el tiempo restante del quantum
    # NO se reinicia: queda como tiempo libre (LIBRE) y suma al waiting time de los demas procesos
    tiempo_sobrante = quantum - tiempo_ejecucion
    reloj_fin_quantum = reloj_fin_proceso + tiempo_sobrante

    if actual.restante == 0:
        decision = "TERMINADO"
    else:
        decision = "QUANTUM_AGOTADO"

    return (
        tiempo_ejecucion,
        tiempo_sobrante,
        reloj_fin_proceso,
        reloj_fin_quantum,
        decision,
    )


# --- Ejecucion principal del scheduler ---

class RoundRobin(AlgoritmoBase):
    """
    Algoritmo de planificacion Round Robin (apropiativo con quantum exacto configurable).

    - Usa una cola circular FIFO (collections.deque) para los procesos listos.
    - Los quantums se cuentan exactos y NO se reinician cuando un proceso termina antes:
      el tiempo restante del quantum queda libre ("LIBRE") hasta completar el quantum,
      contando automaticamente como waiting time (TE) para los procesos en espera.
    - Si llega un proceso nuevo antes o al finalizar el quantum actual, entra a la cola
      antes de reencolar el proceso desalojado.
    """

    def __init__(self, quantum: int = 2):
        validar_quantum(quantum)
        super().__init__(nombre=f"Round Robin (q={quantum})")
        self.quantum = quantum
        self.historial: list[dict] = []

    def simular(self, procesos: list[Proceso]) -> Resultado:
        validar_quantum(self.quantum)
        validar_procesos(procesos)

        self.historial = []
        if not procesos:
            return self.calcular_resultados([], [], 0)

        # sacamos una copia independiente ordenada por (llegada, nombre)
        pendientes = deque(self.copiar_y_ordenar(procesos))
        cola_listos: deque[Proceso] = deque()
        terminados: list[Proceso] = []
        gantt: list[tuple] = []

        reloj = 0
        paso = 1

        # encolar procesos que llegan en t = 0
        encolar_llegadas(pendientes, cola_listos, reloj)

        while cola_listos or pendientes:
            # si aun no ha llegado ningun proceso al reloj actual, avanza el reloj al proximo
            if not cola_listos:
                reloj, _ = avanzar_tiempo_ocioso(pendientes, gantt, reloj)
                encolar_llegadas(pendientes, cola_listos, reloj)

            # tomar el siguiente proceso al frente de la cola circular
            actual = cola_listos.popleft()
            inicio_turno = reloj

            # ejecutar el turno contando el quantum exacto (sin reiniciarlo si termina antes)
            (
                tiempo_ejecucion,
                tiempo_sobrante,
                reloj_fin_proceso,
                reloj_fin_quantum,
                decision,
            ) = ejecutar_turno(actual, reloj, self.quantum)

            # registrar en el diagrama de Gantt la ejecucion del proceso en este quantum
            gantt.append((actual.nombre, inicio_turno, tiempo_ejecucion))

            # si sobro tiempo del quantum, registrarlo como LIBRE hasta completar el quantum exacto
            if tiempo_sobrante > 0:
                registrar_bloque_libre(gantt, reloj_fin_proceso, tiempo_sobrante)

            # avanzar el reloj al final del quantum exacto
            reloj = reloj_fin_quantum

            # primero entran a la cola los procesos nuevos que llegaron durante todo el quantum
            encolar_llegadas(pendientes, cola_listos, reloj)

            # actualizar estado del proceso actual (TF corresponde al instante real en que termino)
            if actual.restante == 0:
                actual.tf = reloj_fin_proceso
                actual.estado = Estado.TERMINADO
                terminados.append(actual)
            else:
                actual.estado = Estado.LISTO
                cola_listos.append(actual)

            # guardar registro completo de este paso para trazabilidad
            self.historial.append({
                "paso": paso,
                "proceso": actual.nombre,
                "desde": inicio_turno,
                "hasta_proceso": reloj_fin_proceso,
                "hasta_quantum": reloj_fin_quantum,
                "ejecutado": tiempo_ejecucion,
                "sobrante_quantum": tiempo_sobrante,
                "restante": actual.restante,
                "decision": decision,
                "cola_listos": [p.nombre for p in cola_listos],
            })
            paso += 1

        terminados.sort(key=obtener_llegada)
        return self.calcular_resultados(terminados, gantt, reloj)


# --- Calculo e impresion de metricas ---

def calcular_metricas_extra(resultado: Resultado, historial: list[dict]) -> dict:
    total = len(resultado.procesos)
    if total == 0:
        return {}

    tiempo_total = (
        resultado.gantt[-1][1] + resultado.gantt[-1][2] if resultado.gantt else 0
    )
    tr_promedio = round(sum(p.tr for p in resultado.procesos) / total, 2)
    tiempo_ocioso = sum(dur for nombre, _, dur in resultado.gantt if nombre == "LIBRE")
    sobrante_quantum_total = sum(item["sobrante_quantum"] for item in historial)

    # cambios de contexto: transiciones entre procesos distintos en la CPU
    bloques_cpu = [nombre for nombre, _, _ in resultado.gantt if nombre != "LIBRE"]
    cambios_contexto = sum(
        1 for i in range(1, len(bloques_cpu)) if bloques_cpu[i] != bloques_cpu[i - 1]
    )

    desalojos = sum(1 for item in historial if item["decision"] == "QUANTUM_AGOTADO")
    finalizaciones = sum(1 for item in historial if item["decision"] == "TERMINADO")

    return {
        "total_procesos": total,
        "tiempo_total": tiempo_total,
        "tr_promedio": tr_promedio,
        "tiempo_ocioso": tiempo_ocioso,
        "sobrante_quantum_total": sobrante_quantum_total,
        "cambios_contexto": cambios_contexto,
        "desalojos": desalojos,
        "finalizaciones": finalizaciones,
        "turnos_totales": len(historial),
    }


def imprimir_resultados(resultado: Resultado, historial: list[dict]) -> None:
    print(f"************ SECUENCIA DE ATENCION ({resultado.algoritmo}) ************")
    for item in historial:
        texto_decision = (
            "Proceso terminado (quantum completado con tiempo libre)"
            if item["decision"] == "TERMINADO" and item["sobrante_quantum"] > 0
            else "Proceso terminado (quantum exacto)"
            if item["decision"] == "TERMINADO"
            else "Quantum agotado (reencolado)"
        )
        cola_str = ", ".join(item["cola_listos"]) if item["cola_listos"] else "Vacia"
        print(
            f"Paso {item['paso']}: Tiempo {item['desde']} -> {item['hasta_proceso']} "
            f"(Proceso {item['proceso']}) | Fin de quantum: {item['hasta_quantum']}"
        )
        print(f"  Tiempo ejecutado: {item['ejecutado']} ms")
        if item["sobrante_quantum"] > 0:
            print(
                f"  Quantum libre (waiting time): {item['sobrante_quantum']} ms "
                f"({item['hasta_proceso']} -> {item['hasta_quantum']})"
            )
        print(f"  Rafaga restante: {item['restante']} ms")
        print(f"  Cola de listos: [{cola_str}]")
        print(f"  Decision: {texto_decision}")

    print("\n********** DIAGRAMA DE GANTT ************")
    bloques_texto = [
        f"{nombre} ({inicio}-{inicio + duracion})"
        for nombre, inicio, duracion in resultado.gantt
    ]
    print(" | ".join(bloques_texto))

    extra = calcular_metricas_extra(resultado, historial)

    print("\n********** METRICAS GLOBALES ************")
    print(f"Total de procesos: {extra.get('total_procesos', 0)}")
    print(f"Tiempo total de ejecucion: {extra.get('tiempo_total', 0)} ms")
    print(f"TTR promedio (retorno): {resultado.ttr_promedio} ms")
    print(f"TE promedio (espera): {resultado.te_promedio} ms")
    print(f"TR promedio (respuesta): {extra.get('tr_promedio', 0.0)} ms")
    print(f"Uso de CPU: {resultado.uso_cpu}%")
    print(f"Throughput: {resultado.throughput} procesos/ms")
    print(f"Cambios de contexto: {extra.get('cambios_contexto', 0)}")
    print(
        f"Turnos (quantums exactos): {extra.get('turnos_totales', 0)} "
        f"({extra.get('desalojos', 0)} desalojos, {extra.get('finalizaciones', 0)} finalizaciones)"
    )
    print(
        f"Tiempo libre por quantum sobrante: {extra.get('sobrante_quantum_total', 0)} ms"
    )
    print(f"Tiempo ocioso total (LIBRE): {extra.get('tiempo_ocioso', 0)} ms")

    print("\n**************** METRICAS POR PROCESO ************")
    for p in resultado.procesos:
        print(f"Proceso {p.nombre}:")
        print(f"  Llegada: {p.llegada} ms | Rafaga: {p.duracion} ms | Inicio: {p.inicio} ms")
        print(f"  TF: {p.tf} ms | TTR: {p.ttr} ms | TE: {p.te} ms | TR: {p.tr} ms")


# --- Datos de prueba y ejecucion directa ---

if __name__ == "__main__":
    procesos_prueba = [
        Proceso("P1", llegada=0, duracion=4),
        Proceso("P2", llegada=2, duracion=1),
        Proceso("P3", llegada=5, duracion=6),
        Proceso("P4", llegada=6, duracion=7),
        Proceso("P5", llegada=7, duracion=3),
    ]

    rr = RoundRobin(quantum=3)
    resultado = rr.simular(procesos_prueba)
    imprimir_resultados(resultado, rr.historial)
