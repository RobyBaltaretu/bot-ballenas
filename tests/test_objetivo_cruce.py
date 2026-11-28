"""CP-M22 (auditoría 26/11/2026): en el laboratorio (SimSalida) un objetivo se llenaba con solo tocarlo. Ahora, como en
el simulador en vivo, solo si el precio lo cruza."""
import unittest

from estrategia import SimSalida

SALIDA = {"parcial_activo": True, "tp1_r": 1.0, "parcial_pct": 50, "tp_final_r": 2.0, "trailing_r": 1.0,
          "breakeven_tras_r": 1.0, "mover_stop_min_r": 0.25}


def sim(parcial=True):
    return SimSalida("L", 100.0, 1.0, dict(SALIDA, parcial_activo=parcial), 1e12, 0.0, 0.0, 0.0)


class ObjetivoPorCruce(unittest.TestCase):
    def test_toque_exacto_del_tp1_no_llena(self):
        s = sim()
        self.assertFalse(s.paso(101.0, 100.5, 100.8, 1))            # máximo justo en el TP1 (101)
        self.assertFalse(s.tp1_hecho)
        self.assertFalse(s.paso(101.01, 100.5, 100.8, 2))           # lo cruza: ahora sí
        self.assertTrue(s.tp1_hecho)

    def test_toque_exacto_del_objetivo_final_no_cierra(self):
        s = sim(parcial=False)
        self.assertFalse(s.paso(102.0, 101.0, 101.5, 1))            # justo en el objetivo final (102)
        self.assertTrue(s.paso(102.01, 101.0, 101.5, 2))
        self.assertEqual(s.motivo, "objetivo final")

    def test_cortos_igual(self):
        s = SimSalida("S", 100.0, 1.0, dict(SALIDA, parcial_activo=False), 1e12, 0.0, 0.0, 0.0)
        self.assertFalse(s.paso(99.5, 98.0, 98.5, 1))               # mínimo justo en el objetivo (98)
        self.assertTrue(s.paso(99.5, 97.99, 98.5, 2))


if __name__ == "__main__":
    unittest.main()
