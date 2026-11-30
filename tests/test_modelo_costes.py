"""P03-T01: modelo único de costes. Unidades, signo, monotonía por tamaño y escenario, y mismas cifras que antes
en laboratorio, sombras, simulado y riesgo (centralizar no cambia ningún resultado)."""
import math
import unittest

import modelo_costes as mc
from tests.comunes import config

LIBRO = [(100.0, 10.0), (100.1, 10.0), (100.3, 20.0), (101.0, 100.0)]     # lado contrario (px, sz)


class ModeloCostes(unittest.TestCase):
    def setUp(self):
        self.c = config()

    def test_unidades_central_a_mano(self):
        c = self.c
        maker, taker = c["comisiones"]["maker_pct"] / 100, c["comisiones"]["taker_pct"] / 100
        r = mc.coste_ida_vuelta(c, "central", spread_pct=0.1)
        entrada = maker if c["ordenes"]["entrada_limite"] else taker
        esperado = entrada + taker + 0.1 / 100 / 2 + c["riesgo"]["deslizamiento_estimado_pct"] / 100
        self.assertAlmostEqual(r["total"], esperado)
        self.assertEqual(r["version"], mc.VERSION_MODELO)
        self.assertTrue(r["impacto_conocido"])                                   # sin tamaño: impacto 0, conocido
        sin_libro = mc.coste_ida_vuelta(c, "central", notional_usd=1000)
        self.assertFalse(sin_libro["impacto_conocido"])                          # con tamaño y sin libro: se dice
        self.assertEqual(sin_libro["impacto"], 0.0)

    def test_escenarios_ordenados(self):
        for kw in ({}, {"notional_usd": 5000, "niveles": LIBRO}, {"salida_por_stop": True, "spread_pct": 0.2},
                   {"funding_contra_pct_h": 0.01, "horas": 24}):
            e = mc.tres_escenarios(self.c, **kw)
            with self.subTest(**{k: str(v) for k, v in kw.items()}):
                self.assertLessEqual(e["optimista"]["total"], e["central"]["total"])
                self.assertLessEqual(e["central"]["total"], e["adverso"]["total"])

    def test_monotonia_por_tamano(self):
        anterior = -1.0
        for notional in (0, 100, 500, 1000, 2000, 3000, 5000):
            t = mc.coste_ida_vuelta(self.c, "central", notional_usd=notional, niveles=LIBRO)["total"]
            self.assertGreaterEqual(t, anterior, notional)
            anterior = t
        self.assertEqual(mc.coste_ida_vuelta(self.c, "central", notional_usd=10**9, niveles=LIBRO)["total"], math.inf)
        a = mc.coste_ida_vuelta(self.c, "central", notional_usd=1000, profundidad_usd=1e6)["total"]
        b = mc.coste_ida_vuelta(self.c, "central", notional_usd=100_000, profundidad_usd=1e6)["total"]
        self.assertLess(a, b)

    def test_signo_nunca_mejora_el_resultado(self):
        favor = mc.coste_ida_vuelta(self.c, "central", funding_contra_pct_h=-0.05, horas=100, spread_pct=-1)
        base = mc.coste_ida_vuelta(self.c, "central")
        self.assertEqual(favor["funding"], 0.0)                  # el funding a favor no resta coste
        self.assertEqual(favor["media_horquilla"], 0.0)          # una horquilla «negativa» no existe
        self.assertAlmostEqual(favor["total"], base["total"])
        for e in mc.ESCENARIOS:
            r = mc.coste_ida_vuelta(self.c, e, notional_usd=500, niveles=LIBRO, salida_por_stop=True)
            self.assertTrue(all(r[k] >= 0 for k in ("comision_entrada", "comision_salida", "media_horquilla",
                                                    "deslizamiento", "impacto", "funding", "stop_severo")), e)
        with self.assertRaises(ValueError):
            mc.coste_ida_vuelta(self.c, "milagroso")

    def test_coste_en_r(self):
        self.assertAlmostEqual(mc.coste_en_r(0.002, 1.0), 0.2)
        self.assertEqual(mc.coste_en_r(0.002, 0), math.inf)


class MismasCifrasQueAntes(unittest.TestCase):
    """Centralizar no cambia nada: las cifras de cada consumidor son las de antes de P03-T01."""

    def test_simulacion_riesgo_y_laboratorio(self):
        import laboratorio
        import riesgo
        from estrategia import costes
        c = config()
        com = c["comisiones"]
        maker, taker = com["maker_pct"] / 100, com["taker_pct"] / 100
        entrada = maker if c["ordenes"]["entrada_limite"] else taker
        self.assertEqual(costes(c), (entrada, taker, maker))
        antes = (com["maker_pct"] if c["ordenes"].get("entrada_limite", True) else com["taker_pct"]) + com["taker_pct"] \
            + 0.12 / 2 + c["riesgo"]["deslizamiento_estimado_pct"]
        self.assertAlmostEqual(riesgo.coste_esperado_pct(c, 0.12), antes)
        self.assertEqual(laboratorio.DESLIZAMIENTO, 0.0002)
        self.assertEqual(mc.para_laboratorio(c)[:2], (taker, maker))
        c["ordenes"]["entrada_limite"] = False
        self.assertEqual(costes(c)[0], taker)


if __name__ == "__main__":
    unittest.main()
