"""F2-01 (A1-Q-002): el laboratorio también juzga la población que se OPERA (filtros de entrada reproducibles, mercados
del piloto real y su cartera de 3 huecos), con las mismas reglas que bot.procesar_candidatas. La promoción exige ese
veredicto (lo prueba tests/test_validacion_promocion.py) y el laboratorio completo lo calcula
(tests/test_laboratorio_humo.py)."""
import random
import unittest

import laboratorio as lab
import validacion as vd
from senales import SerieFunding
from tests.comunes import config

H = 3600
T0 = 1_780_000_000 // (4 * H) * 4 * H


def velas(n, iv_s, t0, semilla=1, grande_en=None):
    rng, out, px = random.Random(semilla), [], 100.0
    for k in range(n):
        o = px
        px = px * (1 + rng.gauss(0.0, 0.004))
        alto, bajo = max(o, px) * 1.002, min(o, px) * 0.998
        if grande_en is not None and k == grande_en:
            alto, bajo = max(o, px) * 1.12, min(o, px) * 0.88               # vela enorme: más de 4 ATR
        out.append({"t": (t0 + k * iv_s) * 1000, "o": o, "h": alto, "l": bajo, "c": px, "v": 1e6})
    return out


def mercado(moneda, iv="4h", n=400, funding=None, **k):
    s = 4 * H if iv == "4h" else H
    t0 = T0 - n * s
    return lab.Mercado(moneda, iv, velas(n, s, t0, **k), funding)


def senal(lado="L"):
    return {"lado": lado, "sl_pct": 2.0, "fuerza": 1.0, "motivo": "prueba"}


class Filtros(unittest.TestCase):
    def setUp(self):
        self.c = config()
        self.c["piloto_real"]["mercados"] = ["BTC", "ETH"]
        self.c["filtros_entrada"]["regimen_btc"] = {"activo": True, "media": 50, "excluir_estrategias": ["fuerza_4h"]}
        self.btc = mercado("BTC")

    def test_fuera_del_piloto(self):
        f = lab.FiltroProduccion(self.c, "ruptura_4h", self.btc)
        m = mercado("SOL")
        self.assertEqual(f(m, 300, senal()), "fuera de los mercados del piloto")
        self.c["piloto_real"]["mercados"] = ["*"]
        self.assertNotEqual(lab.FiltroProduccion(self.c, "ruptura_4h", self.btc)(m, 300, senal()),
                            "fuera de los mercados del piloto")

    def test_regimen_como_el_bot(self):
        m = mercado("ETH")
        alcista = lab.btc_alcista_en(self.btc.ctx, m.ctx.t[300], 50)
        f = lab.FiltroProduccion(self.c, "ruptura_4h", self.btc)
        a_favor, en_contra = ("L", "S") if alcista else ("S", "L")
        self.assertIsNone(f(m, 300, senal(a_favor)))
        self.assertEqual(f(m, 300, senal(en_contra)), "contra el régimen de BTC")
        self.assertEqual(lab.FiltroProduccion(self.c, "ruptura_4h", None)(m, 300, senal(a_favor)),
                         "régimen de BTC desconocido")                       # sin BTC, no entra (como el bot)
        self.assertIsNone(lab.FiltroProduccion(self.c, "fuerza_4h", self.btc)(m, 300, senal(en_contra)))  # excluida
        self.c["filtros_entrada"]["regimen_btc"]["activo"] = False
        self.assertIsNone(lab.FiltroProduccion(self.c, "ruptura_4h", self.btc)(m, 300, senal(en_contra)))
        self.assertEqual(f.descartes, {"contra el régimen de BTC": 1})

    def test_funding_en_contra(self):
        self.c["filtros_entrada"]["regimen_btc"]["activo"] = False
        self.c["filtros_entrada"]["funding_max_en_contra_pct"] = 0.005
        n = 400 * 4
        regs = [{"time": (T0 - n * H + k * H) * 1000, "fundingRate": "0.0002"} for k in range(n)]   # 0,02 %/h
        m = mercado("ETH", funding=SerieFunding(regs))
        f = lab.FiltroProduccion(self.c, "ruptura_4h", self.btc)
        self.assertEqual(f(m, 300, senal("L")), "funding en contra")         # el largo lo paga
        self.assertIsNone(f(m, 300, senal("S")))                             # el corto lo cobra

    def test_volatilidad_extrema_de_1h(self):
        self.c["filtros_entrada"]["regimen_btc"]["activo"] = False
        m = mercado("ETH")
        i = 300
        n1 = 1600
        t0_1h = T0 - n1 * H
        k = int((m.ctx.t[i] + 4 * H - H - t0_1h) // H)                     # la vela de 1 h que cierra con la señal
        m1 = lab.Mercado("ETH", "1h", velas(n1, H, t0_1h, grande_en=k), None)
        f = lab.FiltroProduccion(self.c, "ruptura_4h", self.btc, [m1])
        self.assertEqual(f(m, i, senal()), "volatilidad extrema")
        self.assertIsNone(f(m, i + 3, senal()))


class NoOcupa(unittest.TestCase):
    def test_una_senal_descartada_no_bloquea_la_siguiente(self):
        m = mercado("ETH")
        llamadas = []

        def detectar(nombre, ctx, i, params, extra):
            return senal() if i in (100, 101) else None

        def filtro(mk, i, s):
            llamadas.append(i)
            return "descartada" if i == 100 else None

        original = lab.detectar
        lab.detectar = detectar
        try:
            salida = dict(config()["salida"], parcial_activo=False, tp1_r=1000, tp_final_r=1000, breakeven_tras_r=1000)
            sin = lab.simular(m, "x", {}, salida, 30, (0.00045, 0.00015))
            con = lab.simular(m, "x", {}, salida, 30, (0.00045, 0.00015), filtro=filtro)
        finally:
            lab.detectar = original
        self.assertEqual([t["t"] for t in sin], [m.ctx.t[101]])             # la 101 cae dentro de la 100
        self.assertEqual([t["t"] for t in con], [m.ctx.t[102]])             # descartada la 100, se toma la 101
        self.assertEqual(llamadas, [100, 101])


class OrdenEnLaVela(unittest.TestCase):
    def trades(self):
        return [{"t": 1000 + k // 2 * 86400, "moneda": f"M{k % 2}", "lado": "L", "r": 1.0 if k % 2 else -1.0,
                 "cierre_ts": 1000 + k // 2 * 86400 + 3600, "fuerza": 1.0} for k in range(40)]

    def test_semilla_reproducible_y_operaciones(self):
        lim = dict(config()["riesgo"], max_posiciones_abiertas=1)
        a = vd.cartera_produccion(self.trades(), lim, semilla=7, con_operaciones=True)
        b = vd.cartera_produccion(self.trades(), lim, semilla=7, con_operaciones=True)
        self.assertEqual([t["moneda"] for t in a["_operaciones"]], [t["moneda"] for t in b["_operaciones"]])
        self.assertEqual(len(a["_operaciones"]), 20)                        # una de cada vela (1 hueco)
        self.assertEqual(len({t["moneda"] for t in a["_operaciones"]}), 2)  # el azar reparte el hueco
        fijo = vd.cartera_produccion(self.trades(), lim, con_operaciones=True)["_operaciones"]
        self.assertEqual({t["moneda"] for t in fijo}, {"M0"})               # sin semilla: orden por moneda, como antes
        self.assertNotIn("_operaciones", vd.cartera_produccion(self.trades(), lim))


if __name__ == "__main__":
    unittest.main()
