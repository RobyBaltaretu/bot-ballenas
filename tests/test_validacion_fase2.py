"""Fase 2 de la auditoría (26/11/2026), validación del laboratorio:
CP-A01 referencia de mercado obligatoria · CP-A02 muestra efectiva por fechas · CP-A03 Deflated Sharpe y PBO ·
CP-A04 «BTC > EMA200» como línea base de cartera. Series sintéticas con resultado conocido."""
import math
import random
import unittest

import validacion as vd
from tests.comunes import config

D = 86400


def trades(n, dias, r=0.5):
    return [{"t": (k % dias) * D + k, "r": r, "moneda": "ETH", "lado": "L", "sl_pct": 2.0, "cierre_ts": (k % dias) * D + k + 3600}
            for k in range(n)]


class MuestraEfectiva(unittest.TestCase):
    def test_60_operaciones_de_4_fechas_son_4(self):
        self.assertEqual(vd.n_efectivo(trades(60, 4)), 4)
        # Un rebalanceo cuenta una vez aunque sus patas caigan en días distintos.
        reb = [dict(t, rebalanceo="2026-11-23") for t in trades(10, 3)]
        self.assertEqual(vd.n_efectivo(reb), 1)

    def test_sin_30_fechas_no_se_juzga(self):
        lab = config()["laboratorio"]
        v = vd.veredicto(trades(60, 4), trades(30, 4), 1, lab)
        self.assertEqual(v["estado"], "no_evaluable")
        self.assertIn("4 fechas distintas", v["motivo"])


if __name__ == "__main__":
    unittest.main()
