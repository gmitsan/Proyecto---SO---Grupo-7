from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from file_handler import CARPETA_DATA, cargar_procesos, guardar_procesos
from models import Proceso, Resultado

from fcfs import FCFS
from sjf import SJF
from round_robin import RoundRobin
from priority import Prioridades



CARPETA_DATOS = Path(CARPETA_DATA) if CARPETA_DATA else Path(__file__).resolve().parent / "data"


class SimuladorGUI:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Simulador de Planificación de CPU - Grupo 7 (UCAB)")
        self.root.geometry("1280x800")

        self.procesos_base: list[Proceso] = []
        self.indice_edicion: int | None = None
        self._construir_interfaz()

    def _construir_interfaz(self):
        paned = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        frame_izq = ttk.Frame(paned, width=350)
        frame_der = ttk.Frame(paned)
        paned.add(frame_izq, weight=1)
        paned.add(frame_der, weight=3)

        # --- A. PANEL DE CONTROL: PROCESOS ---
        lf_carga = ttk.LabelFrame(frame_izq, text="1. Procesos (Manual / data/)", padding=8)
        lf_carga.pack(fill=tk.X, pady=(0, 8))

        fila_arch = ttk.Frame(lf_carga)
        fila_arch.pack(fill=tk.X, pady=2)
        ttk.Button(fila_arch, text="Cargar JSON/CSV", command=self.cargar_archivo).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 2)
        )
        ttk.Button(fila_arch, text="Guardar Lista", command=self.guardar_archivo).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(2, 0)
        )

        frm_manual = ttk.Frame(lf_carga)
        frm_manual.pack(fill=tk.X, pady=(6, 0))
        self.entries: dict[str, ttk.Entry] = {}
        for idx, campo in enumerate(["nombre", "llegada", "duracion", "prioridad"]):
            ttk.Label(frm_manual, text=f"{campo.capitalize()}:").grid(row=idx, column=0, sticky=tk.W, pady=2)
            ent = ttk.Entry(frm_manual, width=16)
            ent.grid(row=idx, column=1, sticky=tk.EW, pady=2, padx=(4, 0))
            self.entries[campo] = ent

        fila_btn = ttk.Frame(lf_carga)
        fila_btn.pack(fill=tk.X, pady=(6, 0))
        self.btn_guardar_proc = ttk.Button(
            fila_btn, text="Agregar Proceso", command=self.guardar_proceso_manual
        )
        self.btn_guardar_proc.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 2))
        ttk.Button(fila_btn, text="Cancelar Ed.", command=self.cancelar_edicion).pack(
            side=tk.LEFT, padx=(2, 0)
        )

        fila_lista = ttk.Frame(lf_carga)
        fila_lista.pack(fill=tk.X, pady=(4, 0))
        ttk.Button(fila_lista, text="Eliminar Seleccionado", command=self.eliminar_seleccionado).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 2)
        )
        ttk.Button(fila_lista, text="Limpiar Lista", command=self.limpiar_procesos).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(2, 0)
        )

        # --- A. PANEL DE CONTROL: ALGORITMO Y PARÁMETROS ---
        lf_alg = ttk.LabelFrame(frame_izq, text="2. Algoritmo y Parámetros", padding=8)
        lf_alg.pack(fill=tk.X, pady=(0, 8))

        ttk.Label(lf_alg, text="Algoritmo:").pack(anchor=tk.W)
        self.combo_alg = ttk.Combobox(
            lf_alg,
            values=[
                "FCFS",
                "SJF",
                "Round Robin",
                "Prioridades (Sin desalojo)",
                "Prioridades (Con desalojo)",
            ],
            state="readonly",
        )
        self.combo_alg.current(0)
        self.combo_alg.pack(fill=tk.X, pady=(2, 6))

        ttk.Label(lf_alg, text="Quantum (Round Robin):").pack(anchor=tk.W)
        self.spin_quantum = ttk.Spinbox(lf_alg, from_=1, to=50, width=10)
        self.spin_quantum.set(2)
        self.spin_quantum.pack(fill=tk.X, pady=(2, 8))

        ttk.Button(lf_alg, text="▶ Ejecutar Simulación", command=self.ejecutar_simulacion).pack(
            fill=tk.X, pady=2
        )
        ttk.Button(lf_alg, text="📊 Comparar Todos", command=self.comparar_todos).pack(
            fill=tk.X, pady=2
        )
        ttk.Button(lf_alg, text="💾 Exportar Gráficos (PNG)", command=self.exportar_graficos).pack(
            fill=tk.X, pady=2
        )

        # --- C. PANEL DE RESULTADOS: MÉTRICAS GLOBALES Y CONCLUSIÓN ---
        lf_resumen = ttk.LabelFrame(frame_izq, text="3. Métricas del Sistema y Conclusión", padding=8)
        lf_resumen.pack(fill=tk.BOTH, expand=True)

        self.lbl_espera = ttk.Label(lf_resumen, text="Espera Promedio (TE): --", font=("Segoe UI", 10, "bold"))
        self.lbl_espera.pack(anchor=tk.W, pady=2)
        self.lbl_retorno = ttk.Label(lf_resumen, text="Retorno Promedio (TTR): --", font=("Segoe UI", 10, "bold"))
        self.lbl_retorno.pack(anchor=tk.W, pady=2)
        self.lbl_cpu = ttk.Label(lf_resumen, text="Uso de CPU: --", font=("Segoe UI", 10, "bold"))
        self.lbl_cpu.pack(anchor=tk.W, pady=2)
        self.lbl_throughput = ttk.Label(lf_resumen, text="Throughput: --", font=("Segoe UI", 10, "bold"))
        self.lbl_throughput.pack(anchor=tk.W, pady=2)

        self.txt_conclusion = tk.Text(lf_resumen, height=6, wrap=tk.WORD, state=tk.DISABLED)
        self.txt_conclusion.pack(fill=tk.BOTH, expand=True, pady=(6, 0))

        # --- PANEL DERECHO: TABLA DE PROCESOS Y PESTAÑAS ---
        columnas = ("nombre", "llegada", "duracion", "prioridad", "inicio", "tf", "te", "ttr", "tr", "estado")
        self.tree = ttk.Treeview(frame_der, columns=columnas, show="headings", height=8)
        anchos = {
            "nombre": 75,
            "llegada": 75,
            "duracion": 80,
            "prioridad": 75,
            "inicio": 75,
            "tf": 70,
            "te": 70,
            "ttr": 70,
            "tr": 70,
            "estado": 105,
        }
        for col in columnas:
            titulo = col.upper() if col in ("tf", "te", "ttr", "tr") else col.capitalize()
            self.tree.heading(col, text=titulo)
            self.tree.column(col, width=anchos[col], anchor=tk.CENTER)
        self.tree.pack(fill=tk.X, pady=(0, 8))
        self.tree.bind("<<TreeviewSelect>>", self._on_seleccionar_proceso)

        self.notebook = ttk.Notebook(frame_der)
        self.notebook.pack(fill=tk.BOTH, expand=True)

        # Pestaña 1: Gantt Gráfico + Textual
        tab_gantt = ttk.Frame(self.notebook)
        self.notebook.add(tab_gantt, text="Diagrama de Gantt")

        self.fig_gantt = Figure(figsize=(8, 3), dpi=100)
        self.ax_gantt = self.fig_gantt.add_subplot(111)
        self.canvas_gantt = FigureCanvasTkAgg(self.fig_gantt, master=tab_gantt)
        self.canvas_gantt.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        self.txt_gantt = tk.Text(tab_gantt, height=4, font=("Consolas", 10))
        self.txt_gantt.pack(fill=tk.X, padx=4, pady=4)

        # Pestaña 2: Tabla Comparativa + Gráfico de Barras
        tab_comp = ttk.Frame(self.notebook)
        self.notebook.add(tab_comp, text="Comparativa de Algoritmos")

        cols_comp = ("algoritmo", "te_prom", "ttr_prom", "uso_cpu", "throughput")
        self.tree_comp = ttk.Treeview(tab_comp, columns=cols_comp, show="headings", height=5)
        titulos_comp = {
            "algoritmo": "Algoritmo",
            "te_prom": "TE Promedio",
            "ttr_prom": "TTR Promedio",
            "uso_cpu": "Uso CPU (%)",
            "throughput": "Throughput",
        }
        for col in cols_comp:
            self.tree_comp.heading(col, text=titulos_comp[col])
            self.tree_comp.column(col, width=140, anchor=tk.CENTER)
        self.tree_comp.pack(fill=tk.X, padx=4, pady=(4, 6))

        self.fig_comp = Figure(figsize=(8, 3.2), dpi=100)
        self.ax_comp = self.fig_comp.add_subplot(111)
        self.canvas_comp = FigureCanvasTkAgg(self.fig_comp, master=tab_comp)
        self.canvas_comp.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    # --- GESTIÓN DE PROCESOS ---
    def _on_seleccionar_proceso(self, _event=None):
        sel = self.tree.selection()
        if not sel:
            return
        idx = self.tree.index(sel[0])
        if idx >= len(self.procesos_base):
            return
        p = self.procesos_base[idx]
        self.indice_edicion = idx
        self.entries["nombre"].delete(0, tk.END)
        self.entries["nombre"].insert(0, p.nombre)
        self.entries["llegada"].delete(0, tk.END)
        self.entries["llegada"].insert(0, str(p.llegada))
        self.entries["duracion"].delete(0, tk.END)
        self.entries["duracion"].insert(0, str(p.duracion))
        self.entries["prioridad"].delete(0, tk.END)
        self.entries["prioridad"].insert(0, str(p.prioridad))
        self.btn_guardar_proc.config(text="Actualizar Proceso")

    def cancelar_edicion(self):
        self.indice_edicion = None
        self.btn_guardar_proc.config(text="Agregar Proceso")
        for ent in self.entries.values():
            ent.delete(0, tk.END)

    def guardar_proceso_manual(self):
        try:
            nombre = self.entries["nombre"].get().strip()
            if not nombre:
                raise ValueError("El nombre/ID del proceso es obligatorio.")
            prioridad_raw = self.entries["prioridad"].get().strip()
            p = Proceso(
                nombre=nombre,
                llegada=int(self.entries["llegada"].get()),
                duracion=int(self.entries["duracion"].get()),
                prioridad=int(prioridad_raw) if prioridad_raw else 0,
            )
            if self.indice_edicion is not None and self.indice_edicion < len(self.procesos_base):
                self.procesos_base[self.indice_edicion] = p
            else:
                self.procesos_base.append(p)
            self.cancelar_edicion()
            self._refrescar_tabla_procesos(self.procesos_base)
        except ValueError as e:
            messagebox.showerror("Dato inválido", str(e))

    def eliminar_seleccionado(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Sin selección", "Selecciona un proceso en la tabla para eliminar.")
            return
        idx = self.tree.index(sel[0])
        if idx < len(self.procesos_base):
            self.procesos_base.pop(idx)
            self.cancelar_edicion()
            self._refrescar_tabla_procesos(self.procesos_base)

    def cargar_archivo(self):
        CARPETA_DATOS.mkdir(parents=True, exist_ok=True)
        ruta = filedialog.askopenfilename(
            initialdir=str(CARPETA_DATOS),
            title="Seleccionar archivo de procesos (data/)",
            filetypes=[("JSON/CSV", "*.json *.csv"), ("JSON", "*.json"), ("CSV", "*.csv")],
        )
        if not ruta:
            return
        try:
            self.procesos_base = cargar_procesos(Path(ruta))
            self.cancelar_edicion()
            self._refrescar_tabla_procesos(self.procesos_base)
        except Exception as e:
            messagebox.showerror("Error al cargar", f"No se pudo leer el archivo:\n{e}")

    def guardar_archivo(self):
        if not self.procesos_base:
            messagebox.showwarning("Sin procesos", "No hay procesos para guardar.")
            return
        CARPETA_DATOS.mkdir(parents=True, exist_ok=True)
        ruta = filedialog.asksaveasfilename(
            initialdir=str(CARPETA_DATOS),
            defaultextension=".json",
            filetypes=[("JSON", "*.json"), ("CSV", "*.csv")],
        )
        if not ruta:
            return
        try:
            guardar_procesos(self.procesos_base, Path(ruta))
            messagebox.showinfo("Guardado", f"Procesos guardados en:\n{ruta}")
        except Exception as e:
            messagebox.showerror("Error al guardar", str(e))

    def limpiar_procesos(self):
        self.procesos_base.clear()
        self.cancelar_edicion()
        self._refrescar_tabla_procesos([])

    def _refrescar_tabla_procesos(self, lista_procesos: list[Proceso]):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for p in lista_procesos:
            estado_txt = p.estado.value if hasattr(p.estado, "value") else str(p.estado)
            self.tree.insert(
                "",
                tk.END,
                values=(
                    p.nombre,
                    p.llegada,
                    p.duracion,
                    p.prioridad,
                    "-" if p.inicio is None else p.inicio,
                    "-" if p.tf is None else p.tf,
                    p.te,
                    p.ttr,
                    p.tr,
                    estado_txt,
                ),
            )

    def _set_conclusion(self, texto: str):
        self.txt_conclusion.config(state=tk.NORMAL)
        self.txt_conclusion.delete("1.0", tk.END)
        self.txt_conclusion.insert(tk.END, texto)
        self.txt_conclusion.config(state=tk.DISABLED)

    # --- ALGORITMOS Y RENDERIZADO ---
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
            return RoundRobin(quantum=quantum)
        if seleccion == "Prioridades (Sin desalojo)":
            if Prioridades is None:
                raise ImportError("No se pudo importar Prioridades desde priority.py")
            return Prioridades(apropiativo=False)
        if seleccion == "Prioridades (Con desalojo)":
            if Prioridades is None:
                raise ImportError("No se pudo importar Prioridades desde priority.py")
            return Prioridades(apropiativo=True)
        raise NotImplementedError(f"Algoritmo no soportado: {seleccion}")

    def ejecutar_simulacion(self):
        if not self.procesos_base:
            messagebox.showwarning("Sin procesos", "Carga un JSON/CSV desde data/ o agrega procesos.")
            return
        try:
            alg = self._instanciar_algoritmo(self.combo_alg.get())
            resultado: Resultado = alg.simular(self.procesos_base)
            self._mostrar_resultado(resultado)
        except Exception as e:
            messagebox.showerror("Error en simulación", str(e))

    def _mostrar_resultado(self, res: Resultado):
        self._refrescar_tabla_procesos(res.procesos)
        self.lbl_espera.config(text=f"Espera Promedio (TE): {res.te_promedio:.2f}")
        self.lbl_retorno.config(text=f"Retorno Promedio (TTR): {res.ttr_promedio:.2f}")
        self.lbl_cpu.config(text=f"Uso de CPU: {res.uso_cpu:.2f}%")
        self.lbl_throughput.config(text=f"Throughput: {res.throughput:.4f} proc/u.t.")
        self._set_conclusion(f"Simulación individual: {res.algoritmo}.")
        self._dibujar_gantt(res)
        self.notebook.select(0)

    def _dibujar_gantt(self, res: Resultado):
        self.ax_gantt.clear()
        nombres = sorted({p.nombre for p in res.procesos})
        paleta = ["#4e79a7", "#f28e2b", "#e15759", "#76b7b2", "#59a14f", "#edc948"]
        colores = {n: paleta[i % len(paleta)] for i, n in enumerate(nombres)}
        colores["LIBRE"] = "#d9d9d9"

        ticks = set()
        gantt_texto = []
        for nombre, inicio, duracion in res.gantt:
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
                inicio + duracion / 2, 14, nombre,
                ha="center", va="center", fontweight="bold", fontsize=9,
            )

        self.ax_gantt.set_ylim(5, 25)
        self.ax_gantt.set_yticks([])
        self.ax_gantt.set_xticks(sorted(ticks))
        self.ax_gantt.set_xlabel("Tiempo (unidades)")
        self.ax_gantt.set_title(f"Diagrama de Gantt - {res.algoritmo}")
        self.ax_gantt.grid(axis="x", linestyle="--", alpha=0.5)
        self.fig_gantt.tight_layout()
        self.canvas_gantt.draw()

        self.txt_gantt.delete("1.0", tk.END)
        self.txt_gantt.insert(tk.END, " ".join(gantt_texto))

    def comparar_todos(self):
        if not self.procesos_base:
            messagebox.showwarning("Sin procesos", "Carga un JSON/CSV desde data/ o agrega procesos.")
            return

        candidatos = [
            "FCFS",
            "SJF",
            "Round Robin",
            "Prioridades (Sin desalojo)",
            "Prioridades (Con desalojo)",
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
            messagebox.showinfo("Sin algoritmos disponibles", "Ningún algoritmo pudo ejecutarse.")
            return

        for item in self.tree_comp.get_children():
            self.tree_comp.delete(item)
        for r in resultados:
            self.tree_comp.insert(
                "",
                tk.END,
                values=(
                    r.algoritmo,
                    f"{r.te_promedio:.2f}",
                    f"{r.ttr_promedio:.2f}",
                    f"{r.uso_cpu:.2f}",
                    f"{r.throughput:.4f}",
                ),
            )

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

        mejor_te = min(resultados, key=lambda r: (r.te_promedio, r.ttr_promedio))
        conclusion = (
            f"Mejor algoritmo para este caso: {mejor_te.algoritmo} "
            f"(TE prom: {mejor_te.te_promedio:.2f}, TTR prom: {mejor_te.ttr_promedio:.2f}, "
            f"CPU: {mejor_te.uso_cpu:.2f}%)."
        )
        if omitidos:
            conclusion += f" No disponibles: {', '.join(omitidos)}."
        self._set_conclusion(conclusion)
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
    SimuladorGUI(root)
    root.mainloop()