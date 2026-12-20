import unittest

from fcfs import FCFS
from models import Proceso
from priority import Prioridades
from round_robin import RoundRobin
from sjf import SJF


class TestSimulacionSO(unittest.TestCase):
    """Pruebas automatizadas para FCFS, SJF, Prioridades y Round Robin."""

    def setUp(self):
        self.conjunto_1 = [
            Proceso("P1", llegada=0, duracion=8, prioridad=3),
            Proceso("P2", llegada=1, duracion=4, prioridad=1),
            Proceso("P3", llegada=2, duracion=9, prioridad=4),
            Proceso("P4", llegada=3, duracion=5, prioridad=2),
        ]
        self.conjunto_2 = [
            Proceso("P1", llegada=0, duracion=10, prioridad=2),
            Proceso("P2", llegada=2, duracion=3, prioridad=1),
            Proceso("P3", llegada=4, duracion=6, prioridad=3),
            Proceso("P4", llegada=6, duracion=1, prioridad=1),
            Proceso("P5", llegada=8, duracion=4, prioridad=2),
        ]
        self.conjunto_3 = [
            Proceso("P1", llegada=0, duracion=7, prioridad=0),
            Proceso("P2", llegada=2, duracion=4, prioridad=0),
            Proceso("P3", llegada=4, duracion=1, prioridad=0),
            Proceso("P4", llegada=5, duracion=4, prioridad=0),
        ]

    # --- FCFS ---
    def test_fcfs_conjunto_1(self):
        res = FCFS().simular(self.conjunto_1)
        self.assertEqual(
            res.gantt,
            [("P1", 0, 8), ("P2", 8, 4), ("P3", 12, 9), ("P4", 21, 5)],
        )
        self.assertAlmostEqual(res.ttr_promedio, 15.25, places=2)
        self.assertAlmostEqual(res.te_promedio, 8.75, places=2)
        self.assertAlmostEqual(res.uso_cpu, 100.0, places=2)

    def test_fcfs_conjunto_2(self):
        res = FCFS().simular(self.conjunto_2)
        self.assertEqual(
            res.gantt,
            [
                ("P1", 0, 10),
                ("P2", 10, 3),
                ("P3", 13, 6),
                ("P4", 19, 1),
                ("P5", 20, 4),
            ],
        )
        tfs = {p.nombre: p.tf for p in res.procesos}
        self.assertEqual(tfs, {"P1": 10, "P2": 13, "P3": 19, "P4": 20, "P5": 24})
        self.assertAlmostEqual(res.uso_cpu, 100.0, places=2)

    def test_fcfs_con_cpu_libre(self):
        ps = [Proceso("P1", 0, 2, 1), Proceso("P2", 5, 3, 1)]
        res = FCFS().simular(ps)
        self.assertEqual(
            res.gantt,
            [("P1", 0, 2), ("LIBRE", 2, 3), ("P2", 5, 3)],
        )
        self.assertLess(res.uso_cpu, 100.0)

    # --- SJF (Sin desalojo) ---
    def test_sjf_conjunto_1(self):
        res = SJF().simular(self.conjunto_1)
        self.assertEqual(
            res.gantt,
            [("P1", 0, 8), ("P2", 8, 4), ("P4", 12, 5), ("P3", 17, 9)],
        )
        self.assertAlmostEqual(res.ttr_promedio, 14.25, places=2)
        self.assertAlmostEqual(res.te_promedio, 7.75, places=2)

    def test_sjf_conjunto_2(self):
        res = SJF().simular(self.conjunto_2)
        self.assertEqual(
            [nombre for nombre, _, _ in res.gantt],
            ["P1", "P4", "P2", "P5", "P3"],
        )
        self.assertAlmostEqual(res.uso_cpu, 100.0, places=2)

    def test_sjf_desempate_llegada_y_nombre(self):
        ps = [
            Proceso("P2", 0, 4, 1),
            Proceso("P1", 0, 4, 1),
            Proceso("P3", 1, 2, 1),
        ]
        res = SJF().simular(ps)
        self.assertEqual(res.gantt[0][0], "P1")

    # --- Prioridades (Sin y con desalojo) ---
    def test_prioridades_sin_desalojo_conjunto_1(self):
        res = Prioridades(apropiativo=False).simular(self.conjunto_1)
        self.assertEqual(
            res.gantt,
            [("P1", 0, 8), ("P2", 8, 4), ("P4", 12, 5), ("P3", 17, 9)],
        )
        self.assertAlmostEqual(res.ttr_promedio, 14.25, places=2)
        self.assertAlmostEqual(res.te_promedio, 7.75, places=2)

    def test_prioridades_sin_desalojo_conjunto_2(self):
        res = Prioridades(apropiativo=False).simular(self.conjunto_2)
        self.assertEqual(
            [nombre for nombre, _, _ in res.gantt],
            ["P1", "P2", "P4", "P5", "P3"],
        )
        self.assertAlmostEqual(res.uso_cpu, 100.0, places=2)

    def test_prioridades_con_desalojo_basico(self):
        ps = [
            Proceso("P1", 0, 4, 2),
            Proceso("P2", 1, 3, 1),
            Proceso("P3", 2, 2, 3),
        ]
        res = Prioridades(apropiativo=True).simular(ps)
        tfs = {p.nombre: p.tf for p in res.procesos}
        self.assertEqual(tfs, {"P1": 7, "P2": 4, "P3": 9})
        self.assertAlmostEqual(res.ttr_promedio, 5.67, places=2)
        self.assertAlmostEqual(res.te_promedio, 2.67, places=2)

    def test_prioridades_lista_vacia(self):
        res = Prioridades(apropiativo=False).simular([])
        self.assertEqual(res.procesos, [])
        self.assertEqual(res.gantt, [])

    # --- Round Robin (quantum exacto) ---
    def test_round_robin_quantum_invalido(self):
        with self.assertRaises(ValueError):
            RoundRobin(quantum=0)
        with self.assertRaises(ValueError):
            RoundRobin(quantum=-2)

    def test_round_robin_lista_vacia(self):
        res = RoundRobin(quantum=2).simular([])
        self.assertEqual(res.procesos, [])
        self.assertEqual(res.gantt, [])

    def test_round_robin_quantum_exacto_con_sobrante(self):
        ps = [Proceso("P1", 0, 1, 1), Proceso("P2", 1, 2, 1)]
        res = RoundRobin(quantum=3).simular(ps)
        self.assertIn(("LIBRE", 1, 2), res.gantt)
        tfs = {p.nombre: p.tf for p in res.procesos}
        self.assertEqual(tfs["P1"], 1)
        self.assertEqual(tfs["P2"], 5)

    # --- Prueba general de consistencia en conjunto_3 ---
    def test_conjunto_3_todos_terminan(self):
        algoritmos = [
            FCFS(),
            SJF(),
            Prioridades(apropiativo=False),
            Prioridades(apropiativo=True),
            RoundRobin(quantum=2),
        ]
        for alg in algoritmos:
            res = alg.simular(self.conjunto_3)
            self.assertEqual(len(res.procesos), 4, f"Falló {alg.nombre}")
            for p in res.procesos:
                self.assertEqual(p.restante, 0, f"{p.nombre} no terminó en {alg.nombre}")
                self.assertIsNotNone(p.tf, f"{p.nombre} sin TF en {alg.nombre}")


if __name__ == "__main__":
    unittest.main()
