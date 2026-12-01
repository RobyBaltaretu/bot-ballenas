"""P10-T01: la campaña de mutaciones (tests/mutaciones.py) sigue siendo aplicable: cada barrera que muta existe tal
cual en el código. Si alguien reescribe una barrera, esta prueba obliga a actualizar su mutación."""
import os
import unittest

from tests import mutaciones

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class MutacionesAplicables(unittest.TestCase):
    def test_cada_mutacion_encuentra_su_barrera(self):
        for nombre, archivo, buscar, poner, pruebas in mutaciones.MUTACIONES:
            with self.subTest(nombre):
                with open(os.path.join(RAIZ, archivo), encoding="utf-8") as fh:
                    self.assertEqual(fh.read().count(buscar), 1, f"{archivo}: «{buscar[:60]}»")
                self.assertNotEqual(buscar, poner)
                self.assertTrue(pruebas)

    def test_cubre_las_barreras_del_plan(self):
        temas = " ".join(n for n, *_ in mutaciones.MUTACIONES)
        for tema in ("sombra", "real", "auth", "antigüedad", "holdout", "costes", "stops", "conciliación", "reduce-only"):
            self.assertIn(tema, temas)


if __name__ == "__main__":
    unittest.main()
