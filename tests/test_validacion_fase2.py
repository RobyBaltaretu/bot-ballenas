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


class DeflatedSharpe(unittest.TestCase):
    def test_formula_con_un_solo_intento(self):
        rng = random.Random(1)
        xs = [rng.gauss(0.2, 1.0) for _ in range(400)]
        d = vd.deflated_sharpe(xs, 1)
        self.assertEqual(d["sharpe_umbral"], 0.0)                      # un intento: no hay que descontar nada
        sr, g3, g4 = d["sharpe"], d["asimetria"], d["curtosis"]
        z = sr * math.sqrt(len(xs) - 1) / math.sqrt(1 - g3 * sr + (g4 - 1) / 4 * sr * sr)
        self.assertAlmostEqual(d["dsr"], 0.5 * (1 + math.erf(z / math.sqrt(2))), places=3)
        self.assertGreater(d["dsr"], 0.99)

    def test_umbral_conocido(self):
        # Con 10 intentos y varianza de Sharpe 0,01: SR0 = 0,1·((1−γ)·Φ⁻¹(0,9) + γ·Φ⁻¹(1 − 1/(10e))) ≈ 0,157.
        d = vd.deflated_sharpe([0.1, -0.05, 0.2, 0.0, 0.05] * 20, 10, var_sr=0.01)
        self.assertAlmostEqual(d["sharpe_umbral"], 0.157, places=2)

    def test_muchos_intentos_desinflan_un_sharpe_modesto(self):
        rng = random.Random(2)
        xs = [rng.gauss(0.12, 1.0) for _ in range(120)]
        self.assertLess(vd.deflated_sharpe(xs, 1000)["dsr"], vd.DSR_MIN)
        self.assertGreater(vd.deflated_sharpe(xs, 1000)["sharpe_umbral"], vd.deflated_sharpe(xs, 10)["sharpe_umbral"])

    def test_veredicto_exige_dsr(self):
        lab = config()["laboratorio"]
        oos, ho = trades(200, 60), [dict(t, t=t["t"] + 100 * D, cierre_ts=t["cierre_ts"] + 100 * D) for t in trades(40, 20)]
        malo = {"dsr": 0.6, "sharpe": 0.1, "sharpe_umbral": 0.3, "n_pruebas": 1098, "observaciones": 60,
                "asimetria": 0.0, "curtosis": 3.0}
        v = vd.veredicto(oos, ho, 1, lab, dsr=malo)
        regla = next(c for c in v["comprobaciones"] if c["regla"].startswith("Deflated Sharpe"))
        self.assertFalse(regla["cumple"])
        self.assertNotEqual(v["estado"], "supera")


class PBO(unittest.TestCase):
    def test_ruido_puro_da_mitad_y_un_ganador_claro_cero(self):
        rng = random.Random(3)
        ruido = [{d: rng.gauss(0, 1) for d in range(160)} for _ in range(20)]
        p = vd.pbo(ruido)["pbo"]
        self.assertTrue(0.2 <= p <= 0.8, p)
        claro = ruido[:-1] + [{d: rng.gauss(0, 1) + 3.0 for d in range(160)}]     # gana en todos los bloques
        self.assertEqual(vd.pbo(claro)["pbo"], 0.0)
        self.assertIsNone(vd.pbo(ruido[:1]))


class ExcesoMercado(unittest.TestCase):
    PRECIOS = {("A", 0): 100.0, ("A", 10): 110.0, ("B", 0): 50.0, ("B", 10): 50.0, ("C", 0): 20.0, ("C", 10): 20.0,
               ("BTC", 0): 1000.0, ("BTC", 10): 1050.0}

    def precio(self, m, ts):
        return self.PRECIOS.get((m, ts))

    def op(self, lado):
        return {"t": 0, "cierre_ts": 10, "moneda": "A", "lado": lado, "r": 1.0}

    def test_exceso_frente_al_universo_y_a_btc(self):
        e = vd.exceso_mercado([self.op("L")], self.precio, ["A", "B", "C", "BTC"], alcista=lambda t: True)
        # Universo (A +10 %, B 0, C 0, BTC +5 %): media +3,75 %; A largo: +10 − 3,75 = +6,25 %.
        self.assertAlmostEqual(e["universo_mismo_lado"]["media_pct"], 6.25)
        self.assertAlmostEqual(e["btc_ema200"]["media_pct"], 5.0)            # la regla de BTC ganó +5 %
        corto = vd.exceso_mercado([self.op("S")], self.precio, ["A", "B", "C", "BTC"], alcista=lambda t: False)
        self.assertAlmostEqual(corto["universo_mismo_lado"]["media_pct"], -6.25)
        self.assertAlmostEqual(corto["btc_ema200"]["media_pct"], -10.0)      # la regla estaba fuera: 0 %

    def test_veredicto_sin_exceso_significativo_no_cuenta(self):
        lab = config()["laboratorio"]
        oos, ho = trades(200, 60), [dict(t, t=t["t"] + 100 * D, cierre_ts=t["cierre_ts"] + 100 * D) for t in trades(40, 20)]
        sin = {"universo_mismo_lado": {"n": 200, "media_pct": 0.01, "ic": {"inferior": -0.2, "superior": 0.2}}}
        v = vd.veredicto(oos, ho, 1, lab, exceso=sin)
        regla = next(c for c in v["comprobaciones"] if c["regla"].startswith("exceso frente al universo"))
        self.assertFalse(regla["cumple"])
        self.assertNotEqual(v["estado"], "supera")


class CtxBTC:
    def __init__(self, cierres):
        self.c = cierres
        self.t = [k * 3600 for k in range(len(cierres))]

    def ema(self, n):
        a, out, e = 2 / (n + 1), [], self.c[0]
        for x in self.c:
            e = a * x + (1 - a) * e
            out.append(e)
        return out


class TendenciaBTC(unittest.TestCase):
    def test_subida_dentro_y_bajada_fuera(self):
        sube = CtxBTC([100 * 1.01 ** k for k in range(20)])
        r = vd.cartera_tendencia_btc(sube, 0, 1e12, media_velas=3)
        self.assertEqual(r["tiempo_dentro_pct"], 100.0)
        self.assertAlmostEqual(r["rentabilidad_pct"], r["mantener_btc_pct"])
        baja = CtxBTC([100 * 0.99 ** k for k in range(20)])
        r = vd.cartera_tendencia_btc(baja, 0, 1e12, media_velas=3)
        self.assertEqual((r["tiempo_dentro_pct"], r["rentabilidad_pct"]), (0.0, 0.0))
        self.assertLess(r["mantener_btc_pct"], 0)


if __name__ == "__main__":
    unittest.main()
