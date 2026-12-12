"""F4-04 (A2-S-016): agresiva/tmi/historia.py (antes al 15 %): las capas A, B y C corren de punta a punta con velas
sintéticas de 15 min y sus informes son coherentes. No dice nada de si el indicador gana."""

import json
import os
import random
import unittest

from agresiva.tmi import historia as TH
from tests.comunes import ConCarpeta

Q, DIA = TH.Q, TH.DIA
T0 = 1_700_006_400_000 // DIA * DIA          # medianoche UTC


def filas(n, semilla, inicio=10.0):
    rng = random.Random(semilla)
    out, px, deriva = [], inicio, 0.0
    for i in range(n):
        if i % 96 == 0:
            deriva = rng.choice((-0.002, 0.0, 0.002))
        o = px
        px = max(0.01, px * (1 + deriva + rng.gauss(0, 0.006)))
        h, lo = max(o, px) * (1 + abs(rng.gauss(0, 0.002))), min(o, px) * (1 - abs(rng.gauss(0, 0.002)))
        out.append([T0 + i * Q, o, h, lo, px, 1_000_000.0])
    return out


class Historia(ConCarpeta):
    @classmethod
    def setUpClass(cls):
        cls.datos = {c: filas(96 * 40, s) for s, c in enumerate(("AAA", "BBB", "CCC"), 1)}
        cls.res_a = {c: TH.correr_a(c, f)[1:] for c, f in cls.datos.items()}
        cls.desde, cls.hasta = T0 + 10 * DIA, T0 + 40 * DIA
        cls.universo = {d: {"AAA", "BBB", "CCC"} for d in range(T0, cls.hasta, DIA)}

    def test_capa_a(self):
        ops = [o for _, oo, _ in self.res_a.values() for o in oo]
        inf = TH.informe_a(self.res_a, self.universo, self.desde, self.hasta)
        self.assertLessEqual(inf["operaciones"], len(ops))
        self.assertEqual(inf["total"]["n"], inf["operaciones"])
        if inf["operaciones"]:
            self.assertEqual(sum(inf["por_salida"].values()), inf["operaciones"])
            self.assertGreaterEqual(inf["curva_r"]["caida_max_r"], 0)
        # Fuera del universo no cuenta nada.
        self.assertEqual(TH.informe_a(self.res_a, {}, self.desde, self.hasta)["operaciones"], 0)

    def test_capa_b_y_su_informe(self):
        funding = {"AAA": [[T0 + 12 * DIA + k * 3600_000, 0.0001] for k in range(200)]}
        cuenta, quiebras = TH.capa_b(self.res_a, self.universo, {"AAA": {"sz_dec": 2, "apal_max": 5}}, funding,
                                     self.desde, self.hasta)
        inf = TH.informe_b(cuenta, quiebras)
        self.assertEqual(inf["operaciones"], len(cuenta.d["cerradas"]))
        self.assertEqual(inf["quiebras"], len(quiebras))
        self.assertTrue(all(0 <= e["caida_max_pct"] <= 100 for e in inf["caida_por_etapa"]))
        self.assertAlmostEqual(inf["pnl_usd"], round(sum(f["pnl_usd"] for f in cuenta.d["cerradas"]), 2), places=2)
        self.assertIn("senales_fuera_universo", inf["contadores"])

    def test_utilidades(self):
        self.assertEqual(TH._stats([]), {"n": 0})
        s = TH._stats([1.0, -1.0, 0.0, 2.0])
        self.assertEqual((s["n"], s["r_total"], s["breakeven_pct"]), (4, 2.0, 25.0))
        dia = TH.pnl_diario([{"t": T0 + 5, "p": 3.0}, {"t": T0 + DIA + 1, "p": -1.0}, {"t": None, "p": 9}],
                            lambda f: f["t"], lambda f: f["p"], T0, T0 + 3 * DIA)
        self.assertEqual(list(dia.values()), [3.0, -1.0, 0.0])
        self.assertEqual(TH._caida([10, -5, -5, 20], 100), (10, 10.0))        # % sobre el saldo inicial
        self.assertIsNone(TH._correlacion([1, 2], [1, 2]))
        self.assertIsNone(TH._correlacion([1, 1, 1], [1, 2, 3]))
        self.assertEqual(TH._correlacion([1, 2, 3], [2, 4, 6]), 1.0)
        self.assertEqual(TH._iso(T0), "2023-11-15")

    def test_capa_c(self):
        for c, f in self.datos.items():
            with open(os.path.join(self.dir, c + ".json"), "w") as fh:
                json.dump(f, fh)
        meta = [{"universe": [{"name": c, "szDecimals": 2, "maxLeverage": 5} for c in self.datos],
                 "marginTables": []}]
        res = TH.capa_c(self.dir, self.universo, meta, None, self.desde, self.hasta, [], 232.0)
        self.assertEqual(res["dias"], 30)
        self.assertEqual(res["tmi"]["operaciones"], 0)
        self.assertEqual(res["combinada"]["inicial_usd"], res["agresiva"]["inicial_usd"] + 232.0)


if __name__ == "__main__":
    unittest.main()
