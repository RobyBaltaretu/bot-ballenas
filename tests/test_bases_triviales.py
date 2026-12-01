"""P07-T02: referencias triviales del cerebro, causales y sobre las mismas candidatas; el cerebro debe superarlas."""
import os
import re
import unittest

import validacion as vd
from tests.test_laboratorio_validez import LAB, ops

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIA = 86400


def cand(t, estrategia, r, lado="L", tendencia=1.0, dur=DIA):
    return {"t": t, "cierre_ts": t + dur, "estrategia": estrategia, "r": r, "lado": lado,
            "rasgos": {"tendencia": tendencia}, "moneda": "ETH"}


class BasesTriviales(unittest.TestCase):
    def test_media_por_estrategia_es_causal(self):
        cs = [cand(i * DIA * 2, "buena", 1.0) for i in range(8)] + [cand(i * DIA * 2 + 1, "mala", -1.0) for i in range(8)]
        b = vd.bases_triviales(sorted(cs, key=lambda x: x["t"]), min_historia=5)["media por estrategia (histórica)"]
        # Las 5 primeras de «buena» aún no tienen historia suficiente: solo entran las 3 últimas. «mala», nunca.
        self.assertEqual([x["estrategia"] for x in b], ["buena"] * 3)
        futuro = [dict(x) for x in cs]
        futuro[-1]["r"] = 100.0                                  # cambiar el último resultado no cambia lo anterior
        b2 = vd.bases_triviales(sorted(futuro, key=lambda x: x["t"]), min_historia=5)["media por estrategia (histórica)"]
        self.assertEqual([x["t"] for x in b], [x["t"] for x in b2])

    def test_regla_de_regimen(self):
        cs = [cand(0, "x", 1, "L", 2.0), cand(1, "x", 1, "S", 2.0), cand(2, "x", 1, "S", -1.0), cand(3, "x", 1, "L", None)]
        b = vd.bases_triviales(cs)["regla de régimen (tendencia a favor)"]
        self.assertEqual([x["t"] for x in b], [0, 2])

    def test_el_cerebro_debe_superar_tambien_las_triviales(self):
        oos = ops(120, 0.3)
        base_buena = ops(120, 0.6, semilla=9)                   # una regla trivial MEJOR que el «cerebro»
        ho = ops(40, 0.3, t0=200 * DIA, semilla=2)
        sin = vd.veredicto(oos, ho, 1, LAB, {"operar todas": ops(120, 0.0, semilla=3)})
        con = vd.veredicto(oos, ho, 1, LAB, {"operar todas": ops(120, 0.0, semilla=3), "trivial": base_buena})
        self.assertNotEqual(sin["estado"], "no_supera")
        self.assertEqual(con["estado"], "no_supera")

    def test_el_laboratorio_las_usa_en_el_cerebro(self):
        with open(os.path.join(RAIZ, "laboratorio.py"), encoding="utf-8") as fh:
            texto = fh.read()
        self.assertRegex(texto, r"triviales = vd\.bases_triviales\(base_oos\)")
        self.assertRegex(texto, r"vd\.veredicto\(oos, ho_vis, n_variantes, lab, bases,")


if __name__ == "__main__":
    unittest.main()
