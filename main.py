import argparse
import sys
import tkinter as tk
from pathlib import Path

from fcfs import FCFS
from file_handler import CARPETA_DATA, cargar_procesos
from gui import SimuladorGUI
from models import Proceso, Resultado
from priority import Prioridades
from round_robin import RoundRobin

from sjf import SJF

from tabulate import tabulate


CARPETA_DATOS = Path(CARPETA_DATA) if CARPETA_DATA else Path(__file__).resolve().parent / "data"


def _resolver_archivo_data(ruta_str: str) -> Path:
    candidata = Path(ruta_str)
    if candidata.exists():
        return candidata
    en_data = CARPETA_DATOS / ruta_str
    if en_data.exists():
        return en_data
    return candidata


def _construir_algoritmos(quantum: int, apropiativo: bool) -> dict[str, object]:
    algoritmos: dict[str, object] = {
        "fcfs": FCFS(),
        "rr": RoundRobin(quantum=quantum),
        "prioridades": Prioridades(apropiativo=apropiativo),
    }
    if SJF is not None:
        algoritmos["sjf"] = SJF()
    return algoritmos


def _gantt_textual(resultado: Resultado) -> str:
    if not resultado.gantt:
        return "(sin bloques)"
    return " | ".join(
        f"[{inicio}] {nombre} [{inicio + duracion}]"
        for nombre, inicio, duracion in resultado.gantt
    )


def _imprimir_tabla_procesos(resultado: Resultado) -> None:
    filas = [
        [
            p.nombre,
            p.llegada,
            p.duracion,
            p.prioridad,
            p.inicio,
            p.tf,
            p.te,
            p.ttr,
            p.tr,
            p.estado.value,
        ]
        for p in resultado.procesos
    ]
    headers = [
        "Proceso", "Llegada", "Ráfaga", "Prioridad", "Inicio",
        "TF", "TE", "TTR", "TR", "Estado",
    ]
    print(f"\n=== {resultado.algoritmo} ===")
    print(tabulate(filas, headers=headers, tablefmt="github") if tabulate else filas)
    print(f"Gantt: {_gantt_textual(resultado)}")
    print(
        f"TE prom: {resultado.te_promedio:.2f} | TTR prom: {resultado.ttr_promedio:.2f} | "
        f"Uso CPU: {resultado.uso_cpu:.2f}% | Throughput: {resultado.throughput:.4f}"
    )


def ejecutar_cli(args: argparse.Namespace) -> int:
    if not args.archivo:
        print("Error: en modo --cli debes indicar --archivo <ruta|nombre_en_data>.")
        return 1

    ruta_resuelta = _resolver_archivo_data(args.archivo)
    procesos: list[Proceso] = cargar_procesos(ruta_resuelta)
    algoritmos = _construir_algoritmos(args.quantum, args.apropiativo)

    if args.comparar:
        resultados: list[Resultado] = []
        for alg in algoritmos.values():
            res = alg.simular(procesos)
            resultados.append(res)
            _imprimir_tabla_procesos(res)

        resumen = [
            [r.algoritmo, r.te_promedio, r.ttr_promedio, r.uso_cpu, r.throughput]
            for r in resultados
        ]
        headers = ["Algoritmo", "TE Prom", "TTR Prom", "Uso CPU (%)", "Throughput"]
        print("\n=== COMPARATIVA GLOBAL ===")
        print(tabulate(resumen, headers=headers, tablefmt="github") if tabulate else resumen)
        mejor = min(resultados, key=lambda r: (r.te_promedio, r.ttr_promedio))
        print(
            f"Conclusión automática: Mejor algoritmo -> {mejor.algoritmo} "
            f"(TE prom: {mejor.te_promedio:.2f})"
        )
        return 0

    clave = args.algoritmo.lower()
    if clave not in algoritmos:
        print(f"Algoritmo '{args.algoritmo}' no disponible. Disponibles: {', '.join(algoritmos)}")
        return 1

    _imprimir_tabla_procesos(algoritmos[clave].simular(procesos))
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Simulador de Planificación de CPU - Grupo 7")
    parser.add_argument("--cli", action="store_true", help="Ejecuta en modo consola.")
    parser.add_argument("--archivo", type=str, help="Ruta o nombre de archivo .csv/.json (busca en data/).")
    parser.add_argument("--algoritmo", type=str, default="fcfs", help="fcfs | sjf | rr | prioridades")
    parser.add_argument("--quantum", type=int, default=2, help="Quantum para Round Robin.")
    parser.add_argument("--apropiativo", action="store_true", help="Prioridades con desalojo.")
    parser.add_argument("--comparar", action="store_true", help="Compara todos los algoritmos.")
    return parser.parse_args(argv)


def main() -> int:
    args = parse_args()
    if args.cli:
        return ejecutar_cli(args)
    root = tk.Tk()
    SimuladorGUI(root)
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())