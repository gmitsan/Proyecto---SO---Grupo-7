import argparse  # Parseo de argumentos de línea de comandos (--cli, --archivo, etc.)
import sys  # Salida con código de estado vía sys.exit
import tkinter as tk  # Ventana principal para la interfaz gráfica
from pathlib import Path  # Manejo multiplataforma de rutas

from fcfs import FCFS  # Planificador FIFO sin desalojo
from file_handler import CARPETA_DATA, cargar_procesos  # Carpeta por defecto y lector JSON/CSV
from gui import SimuladorGUI  # Interfaz gráfica de usuario
from models import Proceso, Resultado  # Estructuras de datos de entrada y salida
from priority import Prioridades  # Planificador por prioridades
from round_robin import RoundRobin  # Planificador circular por quantum

from sjf import SJF  # Planificador por menor ráfaga

from tabulate import tabulate  # Formateo de tablas en consola


# Resuelve la carpeta data/ como fallback al buscar archivos en --cli
CARPETA_DATOS = Path(CARPETA_DATA) if CARPETA_DATA else Path(__file__).resolve().parent / "data"


def _resolver_archivo_data(ruta_str: str) -> Path:
    # Usa la ruta tal cual si existe; si no, busca el nombre dentro de data/
    candidata = Path(ruta_str)
    if candidata.exists():
        return candidata
    en_data = CARPETA_DATOS / ruta_str
    if en_data.exists():
        return en_data
    return candidata


def _construir_algoritmos(quantum: int, apropiativo: bool) -> dict[str, object]:
    # Instancia los algoritmos disponibles con los parámetros de consola
    algoritmos: dict[str, object] = {
        "fcfs": FCFS(),
        "rr": RoundRobin(quantum=quantum),
        "prioridades": Prioridades(apropiativo=apropiativo),
    }
    if SJF is not None:
        algoritmos["sjf"] = SJF()
    return algoritmos


def _gantt_textual(resultado: Resultado) -> str:
    # Convierte bloques (nombre, inicio, duracion) en una línea legible
    if not resultado.gantt:
        return "(sin bloques)"
    return " | ".join(
        f"[{inicio}] {nombre} [{inicio + duracion}]"
        for nombre, inicio, duracion in resultado.gantt
    )


def _imprimir_tabla_procesos(resultado: Resultado) -> None:
    # Imprime métricas por proceso, Gantt textual y promedios globales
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
    # Valida la entrada y ejecuta uno o todos los algoritmos en consola
    if not args.archivo:
        print("Error: en modo --cli debes indicar --archivo <ruta|nombre_en_data>.")
        return 1

    ruta_resuelta = _resolver_archivo_data(args.archivo)
    procesos: list[Proceso] = cargar_procesos(ruta_resuelta)
    algoritmos = _construir_algoritmos(args.quantum, args.apropiativo)

    if args.comparar:
        # Corre todos los algoritmos y muestra ranking por menor TE (desempate por TTR)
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
    # Define las opciones CLI compatibles con el simulador
    parser = argparse.ArgumentParser(description="Simulador de Planificación de CPU - Grupo 7")
    parser.add_argument("--cli", action="store_true", help="Ejecuta en modo consola.")
    parser.add_argument("--archivo", type=str, help="Ruta o nombre de archivo .csv/.json (busca en data/).")
    parser.add_argument("--algoritmo", type=str, default="fcfs", help="fcfs | sjf | rr | prioridades")
    parser.add_argument("--quantum", type=int, default=2, help="Quantum para Round Robin.")
    parser.add_argument("--apropiativo", action="store_true", help="Prioridades con desalojo.")
    parser.add_argument("--comparar", action="store_true", help="Compara todos los algoritmos.")
    return parser.parse_args(argv)


def main() -> int:
    #para ejecutar algun algoritmo por terminal: .\.venv\Scripts\python.exe main.py --cli --archivo conjunto_1.json --algoritmo fcfs
    #por defecti cib gui es .\run.bat
    args = parse_args()
    if args.cli:
        return ejecutar_cli(args)
    root = tk.Tk()
    SimuladorGUI(root)
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())