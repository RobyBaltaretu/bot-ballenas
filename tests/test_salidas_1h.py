"""F2-02 (A1-Q-005): las salidas de las estrategias de 4 h se recorren con sus velas de 1 h. Con la vela de 4 h entera,
el criterio «peor» cerraba en el stop recién movido a sin pérdidas aunque el precio hubiera bajado ANTES de subir; con
las velas finas, el orden se conoce hasta la hora y el «peor» queda solo dentro de cada vela de 1 h. El stop dinámico
sigue moviéndose solo al cierre de la vela de 4 h (como el bot, CP-M04)."""
import random
import unittest

import laboratorio as lab
from estrategia import SimSalida
from senales import MODULOS, combinaciones
from tests.comunes import config

H = 3600
SAL = {"parcial_activo": False, "parcial_pct": 50, "tp1_r": 1.0, "tp_final_r": 3.0, "breakeven_tras_r": 1.0,
       "trailing_r": 1.0, "trailing_sin_parcial": False, "mover_stop_min_r": 0.0}


def sim(salida=None, politica="peor"):
    # largo en 100 con stop al 2 % (98): 1 R = 2; sin pérdidas a partir de 102; objetivo final 106
    return SimSalida("L", 100.0, 2.0, dict(SAL, **(salida or {})), 10 ** 12, 0.0, 0.0, 0.0, politica_intrabar=politica)


class OrdenDentroDeLaVela(unittest.TestCase):
    VELA = (102.5, 99.0, 101.0)            # alto, bajo, cierre de la vela de 4 h

    def test_baja_y_luego_sube_no_es_un_stop(self):
        gruesa = sim()
        self.assertTrue(gruesa.paso(*self.VELA, 4 * H))                    # «peor» con la vela entera: stop sin pérdidas
        self.assertEqual(gruesa.motivo, "stop sin pérdidas")
        fina = sim()
        finas = [(100, 100.2, 99.0, 99.5, H), (99.5, 101.0, 99.4, 100.8, 2 * H), (100.8, 102.5, 100.5, 101.5, 3 * H),
                 (101.5, 101.8, 100.9, 101.0, 4 * H)]
        self.assertFalse(fina.paso_fino(finas, *self.VELA, 4 * H))         # bajó antes de subir: sigue abierta
        self.assertTrue(fina.en_breakeven)

    def test_sube_y_luego_baja_si_es_un_stop(self):
        fina = sim()
        finas = [(100, 102.5, 100.2, 102.0, H), (102.0, 102.1, 99.0, 99.5, 2 * H), (99.5, 101, 99.2, 100.5, 3 * H),
                 (100.5, 101.2, 100.1, 101.0, 4 * H)]
        self.assertTrue(fina.paso_fino(finas, *self.VELA, 4 * H))
        self.assertEqual(fina.motivo, "stop sin pérdidas")
        self.assertEqual(fina.cierre_ts, 2 * H)                            # en la vela de 1 h en que ocurrió

    def test_el_stop_dinamico_se_mueve_al_cierre_de_la_vela_de_4h(self):
        s = sim({"parcial_activo": True})
        finas = [(100, 102.5, 100.2, 102.3, H), (102.3, 104.0, 102.2, 103.5, 2 * H),
                 (103.5, 103.6, 101.5, 102.0, 3 * H), (102.0, 102.8, 101.8, 102.5, 4 * H)]
        self.assertFalse(s.paso_fino(finas, 104.0, 100.2, 102.5, 4 * H))    # moviéndolo cada hora habría saltado a 102
        self.assertAlmostEqual(s.sl, 102.0)                                 # al cierre: mejor 104 − 1 R

    def test_sin_velas_finas_es_igual_que_paso(self):
        a, b = sim(), sim()
        self.assertEqual(a.paso(*self.VELA, 4 * H), b.paso_fino(None, *self.VELA, 4 * H))
        self.assertEqual((a.sl, a.motivo, a.resultado_r()), (b.sl, b.motivo, b.resultado_r()))

    def test_toca_algo(self):
        s = sim()
        self.assertFalse(s.toca_algo(101.5, 98.5))                         # ni stop ni 1 R ni objetivo
        self.assertTrue(s.toca_algo(102.0, 99.0))                          # 1 R: pasa a sin pérdidas
        self.assertTrue(s.toca_algo(101.0, 97.9))                          # stop


def mercados(n1=4 * 1500, semilla=7, monedas=4):
    fin = 1_780_000_000 // (4 * H) * 4 * H
    m4, m1 = [], {}
    for s_ in range(monedas):
        rng, px, v1 = random.Random(semilla + s_), 100.0, []
        t0 = fin - n1 * H
        for k in range(n1):
            o = px
            px *= 1 + rng.gauss(0.0, 0.009)
            v1.append({"t": (t0 + k * H) * 1000, "o": o, "h": max(o, px) * (1 + abs(rng.gauss(0, .003))),
                       "l": min(o, px) * (1 - abs(rng.gauss(0, .003))), "c": px, "v": 1e6})
        v4 = [{"t": v1[k]["t"], "o": v1[k]["o"], "h": max(x["h"] for x in v1[k:k + 4]),
               "l": min(x["l"] for x in v1[k:k + 4]), "c": v1[k + 3]["c"], "v": 4e6} for k in range(0, n1, 4)]
        m4.append(lab.Mercado(f"M{s_}", "4h", v4, None))
        m1[f"M{s_}"] = lab.Mercado(f"M{s_}", "1h", v1, None)
    return m4, m1


class Laboratorio(unittest.TestCase):
    def setUp(self):
        self.c = config()
        lab.configurar_globales(self.c)
        self.fees = (self.c["comisiones"]["taker_pct"] / 100, self.c["comisiones"]["maker_pct"] / 100)
        self.addCleanup(lab.VELAS_FINAS.clear)

    def diferencia(self, m4, nombre="retroceso"):
        params = combinaciones(MODULOS[nombre]["rejilla"])[0]
        sal, bm = lab.salida_de(nombre, self.c), lab.barras_max(nombre, params)
        r = {}
        for pol in ("peor", "favorable"):
            tr = [t for m in m4 for t in lab.simular(m, nombre, params, sal, bm, self.fees, lambda i: None, politica=pol)]
            r[pol] = sum(t["r"] for t in tr) / len(tr)
        return r["favorable"] - r["peor"]

    def test_peor_y_favorable_casi_iguales_con_velas_de_1h(self):
        m4, m1 = mercados()
        lab.VELAS_FINAS.clear()
        sin = self.diferencia(m4)
        lab.VELAS_FINAS.update(m1)
        con = self.diferencia(m4)
        self.assertGreater(sin, 0.02)                                       # con la vela entera, el orden pesa
        self.assertLess(con, 0.02)                                          # criterio de aceptación de F2-02

    def test_finas_de(self):
        m4, m1 = mercados(n1=4 * 100, monedas=1)
        lab.VELAS_FINAS.update(m1)
        f = lab.finas_de(m4[0], 10)
        self.assertEqual(len(f), 4)
        self.assertEqual(f[0][0], m4[0].ctx.o[10])
        self.assertEqual(max(x[1] for x in f), m4[0].ctx.h[10])
        self.assertEqual(f[-1][4], m4[0].ctx.t[10] + 4 * H)
        self.assertIsNone(lab.finas_de(m1["M0"], 10))                      # una vela de 1 h no se subdivide
        otro = lab.Mercado("M0", "4h", [dict(t=m4[0].ctx.t[k] * 1000, o=m4[0].ctx.o[k], h=m4[0].ctx.h[k] * 1.01,
                                             l=m4[0].ctx.l[k], c=m4[0].ctx.c[k], v=1) for k in range(len(m4[0].ctx))],
                           None)
        self.assertIsNone(lab.finas_de(otro, 10))                         # no casan con la vela de 4 h: entera
        lab.VELAS_FINAS.clear()
        self.assertIsNone(lab.finas_de(m4[0], 10))


if __name__ == "__main__":
    unittest.main()
