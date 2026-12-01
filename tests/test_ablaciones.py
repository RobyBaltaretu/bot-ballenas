"""P07-T04: ablaciones del cerebro por familia de fuentes, con los mismos tramos y un modelo determinista."""
import random
import unittest

import cerebro as cb

DIA = 86400


def candidatas(n=600, semilla=3):
    rng = random.Random(semilla)
    out = []
    for i in range(n):
        util = rng.gauss(0, 1)                    # «tendencia»: de verdad predice el resultado
        ruido = rng.gauss(0, 1)                   # «flujo1»: ruido
        r = 0.8 * util + rng.gauss(0, 1)
        out.append({"t": i * DIA / 2, "cierre_ts": i * DIA / 2 + 3600, "r": r, "estrategia": "x",
                    "rasgos": {"tendencia": util, "impulso6": 0.0, "volatilidad": 1.0, "funding8h": 0.0,
                               "dif_funding8h": None, "flujo1": ruido, "flujo6": None, "base_pct": None}})
    return out


class Ablaciones(unittest.TestCase):
    def setUp(self):
        self.cand = candidatas()
        t1 = self.cand[-1]["t"]
        self.part = {"pliegues": [(t1 * f, t1 * (f + 0.15)) for f in (0.4, 0.55, 0.7)], "holdout": (t1 * 0.85, t1)}

    def test_quitar_lo_util_empeora_y_quitar_ruido_no(self):
        a = cb.ablaciones(self.cand, self.part, 0)
        self.assertGreater(a["familias"]["precio_hl"]["contribucion_r"], 0.2)         # la tendencia aporta mucho
        self.assertLess(abs(a["familias"]["binance_bybit"]["contribucion_r"]), 0.2)   # el ruido, casi nada
        self.assertFalse(a["familias"]["memoria"]["en_el_modelo"])
        self.assertIn("conjunta_sin_externos", a)

    def test_determinista_y_mismos_tramos(self):
        self.assertEqual(cb.ablaciones(self.cand, self.part, 0), cb.ablaciones(self.cand, self.part, 0))


if __name__ == "__main__":
    unittest.main()
