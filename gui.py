import csv
import json
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from models import Proceso, Resultado

try:
    from fcfs import FCFS
except ImportError:
    FCFS = None

try:
    from sjf import SJF
except ImportError:
    SJF = None

try:
    from round_robin import RoundRobin
except ImportError:
    RoundRobin = None

try:
    from priority import Prioridades
except ImportError:
    Prioridades = None


class SimuladorGUI:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Simulador de Planificación de CPU - Grupo 7")
        self.root.geometry("1200x760")

        self.procesos_base: list[Proceso] = []
        self._construir_interfaz()

    def _construir_interfaz(self):
        paned = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        frame_izq = ttk.Frame(paned, width=330)
        frame_der = ttk.Frame(paned)
        paned.add(frame_izq, weight=1)
        paned.add(frame_der, weight=3)

        # --- PANEL IZQUIERDO: ENTRADA Y CONFIGURACIÓN ---
        lf_carga = ttk.LabelFrame(frame_izq, text="1. Carga de Procesos", padding=8)
        lf_carga.pack(fill=tk.X, pady=(0, 8))

        ttk.Button(lf_carga, text="Cargar JSON / CSV", command=self.cargar_archivo).pack(fill=tk.X, pady=2)
        ttk.Button(lf_carga, text="Limpiar Lista", command=self.limpiar_procesos).pack(fill=tk.X, pady=2)

        frm_manual = ttk.Frame(lf_carga)
        frm_manual.pack(fill=tk.X, pady=(6, 0))
        self.entries = {}
        for idx, campo in enumerate(["nombre", "llegada", "duracion", "prioridad"]):
            ttk.Label(frm_manual, text=f"{campo.capitalize()}:").grid(row=idx, column=0, sticky=tk.W, pady=2)
            ent = ttk.Entry(frm_manual, width=15)
            ent.grid(row=idx, column=1, sticky=tk.EW, pady=2, padx=(4, 0))
            self.entries[campo] = ent

        ttk.Button(lf_carga, text="Agregar Proceso", command=self.agregar_proceso_manual).pack(fill=tk.X, pady=(6, 0))

        # Selección de algoritmo
        lf_alg = ttk.LabelFrame(frame_izq, text="2. Algoritmo y Parámetros", padding=8)
        lf_alg.pack(fill=tk.X, pady=(0, 8))

        ttk.Label(lf_alg, text="Algoritmo:").pack(anchor=tk.W)
        self.combo_alg = ttk.Combobox(
            lf_alg,
            values=[
                "FCFS",
                "SJF",
                "Round Robin",
                "Prioridades (No Apropiativo)",
                "Prioridades (Apropiativo)",
            ],
            state="readonly",
        )
        self.combo_alg.current(0)
        self.combo_alg.pack(fill=tk.X, pady=(2, 6))

        ttk.Label(lf_alg, text="Quantum (Round Robin):").pack(anchor=tk.W)
        self.spin_quantum = ttk.Spinbox(lf_alg, from_=1, to=50, width=10)
        self.spin_quantum.set(2)
        self.spin_quantum.pack(fill=tk.X, pady=(2, 8))

        ttk.Button(lf_alg, text="▶ Ejecutar Simulación", command=self.ejecutar_simulacion).pack(fill=tk.X, pady=2)
        ttk.Button(lf_alg, text="📊 Comparar Todos", command=self.comparar_todos).pack(fill=tk.X, pady=2)
        ttk.Button(lf_alg, text="💾 Exportar Gráficos (PNG)", command=self.exportar_graficos).pack(fill=tk.X, pady=2)

        # Resumen de métricas globales
        lf_resumen = ttk.LabelFrame(frame_izq, text="3. Métricas Globales", padding=8)
        lf_resumen.pack(fill=tk.BOTH, expand=True)

        self.lbl_espera = ttk.Label(lf_resumen, text="Espera Promedio (TE): --", font=("Segoe UI", 10, "bold"))
        self.lbl_espera.pack(anchor=tk.W, pady=2)
        self.lbl_retorno = ttk.Label(lf_resumen, text="Retorno Promedio (TTR): --", font=("Segoe UI", 10, "bold"))
        self.lbl_retorno.pack(anchor=tk.W, pady=2)
        self.lbl_cpu = ttk.Label(lf_resumen, text="Uso de CPU: --", font=("Segoe UI", 10, "bold"))
        self.lbl_cpu.pack(anchor=tk.W, pady=2)

        self.txt_conclusion = tk.Text(lf_resumen, height=6, wrap=tk.WORD, state=tk.DISABLED)
        self.txt_conclusion.pack(fill=tk.BOTH, expand=True, pady=(6, 0))

        # --- PANEL DERECHO: TABLA Y PESTAÑAS VISUALES ---
        columnas = ("nombre", "llegada", "duracion", "prioridad", "inicio", "fin", "espera", "retorno")
        self.tree = ttk.Treeview(frame_der, columns=columnas, show="headings", height=8)
        for col in columnas:
            self.tree.heading(col, text=col.capitalize())
            self.tree.column(col, width=90, anchor=tk.CENTER)
        self.tree.pack(fill=tk.X, pady=(0, 8))

        self.notebook = ttk.Notebook(frame_der)
        self.notebook.pack(fill=tk.BOTH, expand=True)

        # Pestaña 1: Gantt Gráfico y Textual
        tab_gantt = ttk.Frame(self.notebook)
        self.notebook.add(tab_gantt, text="Diagrama de Gantt")

        self.fig_gantt = Figure(figsize=(8, 3), dpi=100)
        self.ax_gantt = self.fig_gantt.add_subplot(111)
        self.canvas_gantt = FigureCanvasTkAgg(self.fig_gantt, master=tab_gantt)
        self.canvas_gantt.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        self.txt_gantt = tk.Text(tab_gantt, height=4, font=("Consolas", 10))
        self.txt_gantt.pack(fill=tk.X, padx=4, pady=4)

        # Pestaña 2: Gráfico Comparativo
        tab_comp = ttk.Frame(self.notebook)
        self.notebook.add(tab_comp, text="Comparativa de Algoritmos")

        self.fig_comp = Figure(figsize=(8, 3.5), dpi=100)
        self.ax_comp = self.fig_comp.add_subplot(111)
        self.canvas_comp = FigureCanvasTkAgg(self.fig_comp, master=tab_comp)
        self.canvas_comp.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    # --- LÓGICA DE DATOS ---
    def agregar_proceso_manual(self):
        try:
            nombre = self.entries["nombre"].get().strip()
            if not nombre:
                raise ValueError("El nombre del proceso es obligatorio.")
            prioridad_raw = self.entries["prioridad"].get().strip()
            p = Proceso(
                nombre=nombre,
                llegada=int(self.entries["llegada"].get()),
                duracion=int(self.entries["duracion"].get()),
                prioridad=int(prioridad_raw) if prioridad_raw else 0,
            )
            self.procesos_base.append(p)
            self._refrescar_tabla_procesos(self.procesos_base)
            for ent in self.entries.values():
                ent.delete(0, tk.END)
        except ValueError as e:
            messagebox.showerror("Dato inválido", str(e))

    def cargar_archivo(self):
        ruta = filedialog.askopenfilename(filetypes=[("JSON/CSV", "*.json *.csv")])
        if not ruta:
            return
        path = Path(ruta)
        try:
            nuevos: list[Proceso] = []
            if path.suffix.lower() == ".json":
                datos = json.loads(path.read_text(encoding="utf-8"))
                for d in datos:
                    nuevos.append(
                        Proceso(
                            d["nombre"],
                            int(d["llegada"]),
                            int(d["duracion"]),
                            int(d.get("prioridad", 0)),
                        )
                    )
            elif path.suffix.lower() == ".csv":
                with path.open(encoding="utf-8", newline="") as f:
                    for row in csv.DictReader(f):
                        nuevos.append(
                            Proceso(
                                row["nombre"],
                                int(row["llegada"]),
                                int(row["duracion"]),
                                int(row.get("prioridad", 0) or 0),
                            )
                        )
            self.procesos_base = nuevos
            self._refrescar_tabla_procesos(self.procesos_base)
        except Exception as e:
            messagebox.showerror("Error al cargar", f"No se pudo leer el archivo:\n{e}")

    def limpiar_procesos(self):
        self.procesos_base.clear()
        self._refrescar_tabla_procesos([])

    def _refrescar_tabla_procesos(self, lista_procesos: list[Proceso]):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for p in lista_procesos:
            fin = getattr(p, "tf", getattr(p, "fin", "-"))
            espera = getattr(p, "te", getattr(p, "espera", "-"))
            retorno = getattr(p, "ttr", getattr(p, "retorno", "-"))
            self.tree.insert(
                "",
                tk.END,
                values=(
                    p.nombre,
                    p.llegada,
                    p.duracion,
                    p.prioridad,
                    getattr(p, "inicio", "-"),
                    "-" if fin is None else fin,
                    "-" if espera is None else espera,
                    "-" if retorno is None else retorno,
                ),
            )

    def _set_conclusion(self, texto: str):
        self.txt_conclusion.config(state=tk.NORMAL)
        self.txt_conclusion.delete("1.0", tk.END)
        self.txt_conclusion.insert(tk.END, texto)
        self.txt_conclusion.config(state=tk.DISABLED)

    # --- CONEXIÓN CON ALGORITMOS Y RENDERIZADO ---
    def _instanciar_algoritmo(self, seleccion: str):
        if seleccion == "FCFS":
            if FCFS is None:
                raise ImportError("No se pudo importar FCFS desde fcfs.py")
            return FCFS()
        if seleccion == "SJF":
            if SJF is None:
                raise ImportError("No se pudo importar SJF desde sjf.py")
            return SJF()
        if seleccion == "Round Robin":
            if RoundRobin is None:
                raise ImportError("No se pudo importar RoundRobin desde round_robin.py")
            quantum = int(self.spin_quantum.get())
            try:
                return RoundRobin(quantum=quantum)
            except TypeError:
                return RoundRobin(quantum)
        if seleccion in ("Prioridades (No Apropiativo)", "Prioridad"):
            if Prioridades is None:
                raise ImportError("No se pudo importar Prioridades desde priority.py")
            try:
                return Prioridades(apropiativo=False)
            except TypeError:
                return Prioridades()
        if seleccion == "Prioridades (Apropiativo)":
            if Prioridades is None:
                raise ImportError("No se pudo importar Prioridades desde priority.py")
            try:
                return Prioridades(apropiativo=True)
            except TypeError:
                return Prioridades()
        raise NotImplementedError(f"Conectar clase de {seleccion} cuando esté implementada.")

    def ejecutar_simulacion(self):
        if not self.procesos_base:
            messagebox.showwarning("Sin procesos", "Carga o agrega al menos un proceso.")
            return
        try:
            alg = self._instanciar_algoritmo(self.combo_alg.get())
            resultado: Resultado = alg.simular(self.procesos_base)
            self._mostrar_resultado(resultado)
        except NotImplementedError as e:
            messagebox.showinfo("Módulo pendiente", str(e))
        except Exception as e:
            messagebox.showerror("Error en simulación", str(e))

    def _mostrar_resultado(self, res: Resultado):
        self._refrescar_tabla_procesos(res.procesos)
        self.lbl_espera.config(text=f"Espera Promedio (TE): {res.te_promedio:.2f}")
        self.lbl_retorno.config(text=f"Retorno Promedio (TTR): {res.ttr_promedio:.2f}")
        self.lbl_cpu.config(text=f"Uso de CPU: {res.uso_cpu:.2f}%")
        self._set_conclusion(
            f"Algoritmo: {res.algoritmo} | Throughput: {getattr(res, 'throughput', 0.0):.4f} proc/u.t."
        )
        self._dibujar_gantt(res)

    def _dibujar_gantt(self, res: Resultado):
        self.ax_gantt.clear()
        nombres = sorted({p.nombre for p in res.procesos})
        paleta = ["#4e79a7", "#f28e2b", "#e15759", "#76b7b2", "#59a14f", "#edc948"]
        colores = {n: paleta[i % len(paleta)] for i, n in enumerate(nombres)}
        colores["LIBRE"] = "#d9d9d9"

        ticks = set()
        gantt_texto = []
        for bloque in res.gantt:
            nombre, inicio, duracion = bloque
            fin = inicio + duracion
            ticks.update([inicio, fin])
            gantt_texto.append(f"[{inicio}]--{nombre}--[{fin}]")

            self.ax_gantt.broken_barh(
                [(inicio, duracion)],
                (10, 8),
                facecolors=colores.get(nombre, "#4e79a7"),
                edgecolors="black",
            )
            self.ax_gantt.text(
                inicio + duracion / 2,
                14,
                nombre,
                ha="center",
                va="center",
                fontweight="bold",
                fontsize=9,
            )

        self.ax_gantt.set_ylim(5, 25)
        self.ax_gantt.set_yticks([])
        self.ax_gantt.set_xticks(sorted(ticks))
        self.ax_gantt.set_xlabel("Tiempo (unidades de CPU)")
        self.ax_gantt.set_title(f"Diagrama de Gantt - {res.algoritmo}")
        self.ax_gantt.grid(axis="x", linestyle="--", alpha=0.5)
        self.fig_gantt.tight_layout()
        self.canvas_gantt.draw()

        self.txt_gantt.delete("1.0", tk.END)
        self.txt_gantt.insert(tk.END, " ".join(gantt_texto))

    def comparar_todos(self):
        if not self.procesos_base:
            messagebox.showwarning("Sin procesos", "Carga o agrega al menos un proceso.")
            return

        candidatos = [
            "FCFS",
            "SJF",
            "Round Robin",
            "Prioridades (No Apropiativo)",
            "Prioridades (Apropiativo)",
        ]
        resultados: list[Resultado] = []
        omitidos: list[str] = []

        for nombre in candidatos:
            try:
                alg = self._instanciar_algoritmo(nombre)
                resultados.append(alg.simular(self.procesos_base))
            except Exception:
                omitidos.append(nombre)

        if not resultados:
            messagebox.showinfo("Sin algoritmos disponibles", "Ningún algoritmo pudo ejecutarse todavía.")
            return

        etiquetas = [r.algoritmo for r in resultados]
        te_vals = [r.te_promedio for r in resultados]
        ttr_vals = [r.ttr_promedio for r in resultados]

        self.ax_comp.clear()
        x = list(range(len(etiquetas)))
        ancho = 0.36
        self.ax_comp.bar([i - ancho / 2 for i in x], te_vals, width=ancho, label="TE Promedio")
        self.ax_comp.bar([i + ancho / 2 for i in x], ttr_vals, width=ancho, label="TTR Promedio")

        self.ax_comp.set_xticks(x)
        self.ax_comp.set_xticklabels(etiquetas, rotation=15, ha="right")
        self.ax_comp.set_ylabel("Unidades de tiempo")
        self.ax_comp.set_title("Comparativa de Tiempos Promedio")
        self.ax_comp.legend()
        self.ax_comp.grid(axis="y", linestyle="--", alpha=0.5)
        self.fig_comp.tight_layout()
        self.canvas_comp.draw()

        mejor = min(resultados, key=lambda r: r.te_promedio)
        nota = f"Menor TE promedio: {mejor.algoritmo} ({mejor.te_promedio:.2f})."
        if omitidos:
            nota += f" Omitidos: {', '.join(omitidos)}."
        self._set_conclusion(nota)
        self.notebook.select(1)

    def exportar_graficos(self):
        try:
            self.fig_gantt.savefig("diagrama_gantt.png", dpi=300)
            self.fig_comp.savefig("comparativa_algoritmos.png", dpi=300)
            messagebox.showinfo(
                "Exportado",
                "Gráficos guardados como diagrama_gantt.png y comparativa_algoritmos.png",
            )
        except Exception as e:
            messagebox.showerror("Error al exportar", str(e))


if __name__ == "__main__":
    root = tk.Tk()
    app = SimuladorGUI(root)
    root.mainloop()