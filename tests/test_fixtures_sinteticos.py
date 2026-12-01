"""P10-T02: el paquete de fixtures sintéticos, usado por laboratorio, paper, carry y riesgo, con resultados calculados
a mano."""
import unittest

from tests import fixtures_sinteticos as fx

SALIDA = {"tp1_r": 1.0, "tp_final_r": 2.5, "trailing_r": 1.0, "parcial_activo": False, "parcial_pct": 50,
          "breakeven_tras_r": 1.0, "precio_trailing": "cierre"}


class Laboratorio(unittest.TestCase):
    def test_tendencia_llega_al_objetivo_sin_tocar_el_stop(self):
        from estrategia import SimSalida
        s = SimSalida("L", 100.0, 2.0, dict(SALIDA, breakeven_tras_r=99), 10**12, 0, 0, 0)
        for v in fx.tendencia(10):
            if s.paso(v["h"], v["l"], v["c"], v["t"] / 1000):
                break
        self.assertEqual(s.motivo, "objetivo final")
        self.assertAlmostEqual(s.resultado_r(), 2.5)                    # sin comisiones: exactamente 2,5 R

    def test_gap_sale_a_la_apertura(self):
        from estrategia import SimSalida
        s = SimSalida("L", 100.0, 2.0, SALIDA, 10**12, 0, 0, 0)
        g = fx.gap()
        s.paso(g[1]["h"], g[1]["l"], g[1]["c"], g[1]["t"] / 1000, apertura=g[1]["o"])
        self.assertAlmostEqual(s.resultado_r(), -5.0)                   # (90 − 100) / 2 = −5 R, no −1 R

    def test_rango_cierre_medio_y_extremos(self):
        r = fx.rango(10)
        self.assertAlmostEqual(sum(v["c"] for v in r) / len(r), 100.0)
        self.assertEqual((max(v["h"] for v in r), min(v["l"] for v in r)), (101.0, 99.0))

    def test_datos_ausentes(self):
        from manifiesto_datos import serie
        import laboratorio as lab
        m = lab.Mercado("ETH", "1h", fx.con_huecos(10, (3, 4)), None)
        s = serie(m)
        self.assertEqual(s["faltan"], 2)


class Carry(unittest.TestCase):
    def test_base_y_funding(self):
        from carry import logica as lg
        b = fx.base(99.0, 100.0)
        self.assertAlmostEqual(lg.base_pct(b["spot"], b["perp"]), b["base_pct"])
        self.assertAlmostEqual(b["base_pct"], -1.0)
        self.assertAlmostEqual(sum(fx.funding_constante(0.01, 100)), 1.0)
        self.assertAlmostEqual(lg.funding_esperado(fx.funding_constante(0.01, 48))["anual_pct"], 87.6)


class Paper(unittest.TestCase):
    def test_fill_parcial(self):
        self.assertEqual(fx.fill_parcial(2.0, 0.25)["llenado"], 0.5)

    def test_liquidacion_antes_del_menos_20(self):
        camino = fx.liquidacion_largo(100.0, 5)
        self.assertLess(camino[-1], 100.0 * (1 - 1 / 5))               # cruza el umbral de liquidación a 5x


class Riesgo(unittest.TestCase):
    def test_correlacion_y_beta_conocidas(self):
        import riesgo
        from estrategia import correlacion
        a, b = fx.correlacionadas(60, 2.0)
        self.assertAlmostEqual(correlacion(a, b), 1.0, places=6)
        cierres = lambda vs: {v["t"] // 1000: v["c"] for v in vs}           # noqa: E731
        self.assertAlmostEqual(riesgo.beta(cierres(b), cierres(a), n=59), 2.0, places=6)


if __name__ == "__main__":
    unittest.main()
