"""F2-03 (A1-Q-011, A1-Q-014, A1-Q-016, A3-I-004): una sola utilidad estadística. Las observaciones del mismo día no
son independientes: el IC remuestrea días, «concluyente» exige 30 días distintos y el DSR es el mismo (N = familias,
R por día) en el laboratorio y en la liga."""
import inspect
import os
import random
import unittest

import inteligencia as intel
import investigacion as inv
import laboratorio
import liga_metricas as lm
import noticias_ia as nia
import referencias as rf
import validacion as vd

T0 = 1_780_000_000


def racimos(dias=6, por_dia=10, semilla=7):
    """Operaciones en racimos: dentro del día, el mismo movimiento de mercado."""
    rng = random.Random(semilla)
    xs, ds = [], []
    for d in range(dias):
        efecto = rng.gauss(0.15, 1.0)
        for _ in range(por_dia):
            xs.append(efecto + rng.gauss(0, 0.3))
            ds.append(d)
    return xs, ds


def ic_iid(xs, nivel=0.90, it=2000):
    rng = random.Random(1)
    n = len(xs)
    m = sorted(sum(xs[rng.randrange(n)] for _ in range(n)) / n for _ in range(it))
    return m[int((1 - nivel) / 2 * it)], m[int((1 + nivel) / 2 * it) - 1]


class Utilidad(unittest.TestCase):
    def test_racimos_dan_un_ic_mas_ancho_que_el_iid(self):
        xs, ds = racimos()
        r = vd.ic_por_bloques(xs, ds)
        lo, hi = ic_iid(xs)
        self.assertGreater(r["superior"] - r["inferior"], 1.5 * (hi - lo))
        self.assertEqual((r["n"], r["dias"], r["unidad"]), (60, 6, "día UTC"))
        self.assertFalse(r["concluyente"])

    def test_concluyente_con_30_dias_no_con_30_casos(self):
        self.assertFalse(vd.ic_por_bloques([1.0, 0.0] * 50, [0, 1] * 50)["concluyente"])
        self.assertFalse(vd.ic_por_bloques([float(i % 3) for i in range(29)], list(range(29)))["concluyente"])
        self.assertTrue(vd.ic_por_bloques([float(i % 3) for i in range(30)], list(range(30)))["concluyente"])
        self.assertIsNone(vd.ic_por_bloques([1.0], [0]))
        un_dia = vd.ic_por_bloques([1.0, 2.0, 3.0], [5, 5, 5])
        self.assertIsNone(un_dia["inferior"])            # con un solo día no hay intervalo

    def test_reproducible(self):
        xs, ds = racimos()
        self.assertEqual(vd.ic_por_bloques(xs, ds), vd.ic_por_bloques(xs, ds))


class Liga(unittest.TestCase):
    def props(self):
        xs, ds = racimos()
        return [{"id": i, "r_neto": x, "r_bruto": x, "ts_entrada": T0 + d * 86400 + i, "cierre_ts": T0 + d * 86400 + 3600,
                 "tipo": "hipotetica", "calidad": "buena", "costes_completos": True}
                for i, (x, d) in enumerate(zip(xs, ds))], xs, ds

    def test_ic_de_la_liga_por_dias(self):
        props, xs, ds = self.props()
        m = lm.metricas(props, T0 + 30 * 86400, 0.90, 27)
        r = vd.ic_por_bloques(xs, [vd.dia_utc(T0 + d * 86400) for d in ds], nivel=0.90)
        self.assertEqual(m["ic_r_neto"], [r["inferior"], r["superior"]])
        self.assertEqual((m["ic_unidad"], m["ic_dias"]), (lm.UNIDAD_IC, 6))
        lo, hi = ic_iid(xs)
        self.assertGreater(m["ic_r_neto"][1] - m["ic_r_neto"][0], 1.5 * (hi - lo))

    def test_mismo_dsr_que_el_laboratorio(self):
        props, xs, _ = self.props()
        m = lm.metricas(props, T0 + 30 * 86400, 0.90, 27)
        esperado = vd.dsr_por_dias([(p["ts_entrada"], p["r_neto"]) for p in props], 27)
        self.assertEqual(m["dsr"], round(esperado["dsr"], 4))
        self.assertEqual(esperado["observaciones"], 6)                  # días, no operaciones
        fuente = inspect.getsource(laboratorio)
        self.assertIn("vd.dsr_por_dias([(t[\"t\"], t[\"r\"]) for t in oos], n_variantes", fuente)
        self.assertNotIn("deflated_sharpe(list(vd.serie_diaria(oos).values()), reg_var.total()", fuente)


class Referencias(unittest.TestCase):
    def test_sin_bootstrap_propio(self):
        fuente = inspect.getsource(rf)
        self.assertNotIn("import random", fuente)
        self.assertIn("vd.ic_por_bloques", inspect.getsource(lm._ic))
        xs, ds = racimos()
        self.assertEqual(rf.ic_bootstrap(xs, ds, nivel=0.90),
                         [vd.ic_por_bloques(xs, ds, 0.90)["inferior"], vd.ic_por_bloques(xs, ds, 0.90)["superior"]])


class Marcadores(unittest.TestCase):
    def test_inteligencia_no_concluyente_con_pocos_dias(self):
        filas = [{"ret": 0.01, "favor": 0.01 if i % 3 else -0.01, "ajustado": None, "dia": i % 2, "evento": f"e{i % 4}"}
                 for i in range(60)]
        r = intel._resumen(filas)
        self.assertEqual((r["n"], r["dias"], r["acontecimientos"]), (60, 2, 4))
        self.assertFalse(r["concluyente"])
        self.assertIn("ic_frente_siempre_alcista_pp", r)

    def test_marcador_de_noticias_por_dias(self):
        class P:
            def precio(self, s, t):
                return 101.0
        post = [{"postura": "compra", "precio": 100.0, "ts": T0 + i, "moneda": "BTC"} for i in range(40)]
        m = nia.marcador(post, P(), ahora=T0 + 10 * 86400)["horizontes"]["24h"]
        self.assertEqual((m["evaluadas"], m["dias"]), (40, 1))
        self.assertFalse(m["concluyente"])
        post = [{"postura": "compra", "precio": 100.0, "ts": T0 + i * 86400, "moneda": "BTC"} for i in range(31)]
        m = nia.marcador(post, P(), ahora=T0 + 40 * 86400)["horizontes"]["24h"]
        self.assertTrue(m["concluyente"])
        self.assertEqual(m["frente_siempre_compra_pp"], 0.0)


class EstudioRegimen(unittest.TestCase):
    def test_pares_dependientes_no_validan(self):
        # 20 pares que comparten días: en unos pocos días el filtro gana mucho y en el resto pierde un poco. La prueba
        # de signos (19-20 de 20) da p≈0; el IC por días ve que es un solo efecto de mercado y no lo valida.
        rng = random.Random(3)
        pares, filas = [], []
        for _ in range(20):
            sin, con = [], []
            for d in range(40):
                efecto = 3.0 if d < 3 else -0.1
                sin += [(d, rng.gauss(0, 0.2)) for _ in range(3)]
                con += [(d, efecto + rng.gauss(0, 0.2))]
            pares.append({"sin": sin, "con": con})
            filas.append({"intervalo": "4h", "disparo": "x", "n_sin": len(sin), "n_con": len(con),
                          "r_sin": sum(r for _, r in sin) / len(sin), "r_con": sum(r for _, r in con) / len(con)})
        r = inv.resumir_regimen(filas, pares)
        self.assertGreaterEqual(r["mejora_en"], 19)
        self.assertLess(r["p_signos"], 0.001)
        self.assertEqual(r["ic_diferencia_dias"]["dias"], 40)
        self.assertLessEqual(r["ic_diferencia_dias"]["inferior"], 0)
        self.assertFalse(r["validado"])
        self.assertIn("CRITERIO", r["lectura"])
        self.assertEqual(inv.ESTUDIO_REGIMEN_SALIDA, "produccion")


class Pbo(unittest.TestCase):
    def test_dice_que_combinaciones_dominan(self):
        series = [{d: (-1.0 if k == 0 else 0.01 * ((d * 7 + k) % 5 - 2)) for d in range(40)} for k in range(4)]
        r = vd.pbo([{}] + series)                   # la serie vacía no descoloca los índices
        self.assertNotIn("0", r["elegidos"])        # la vacía nunca se elige
        self.assertNotIn("1", r["elegidos"])        # la que pierde siempre tampoco
        self.assertEqual(sum(r["elegidos"].values()), r["particiones"])


if __name__ == "__main__":
    unittest.main()
