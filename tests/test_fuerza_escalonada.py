"""F2-04 (A1-Q-004): fuerza_4h rebalancea cada 84 velas con la fase anclada al epoch, y su resultado depende de esa fase.
Decisión de Roberto (12/12, opción a): sigue operando la fase 0 sin cambios; las demás fases del rebalanceo escalonado se
miden en sombra en vivo («fuerza_fase<N>_4h», nunca operan ni compiten en la liga) y en un estudio del laboratorio."""
import types
import unittest

import laboratorio as lab
import liga
import motor as motor_mod
from senales import fases_escalonadas, m_fuerza
from tests.comunes import config
from tests.test_salidas_1h import mercados

H4 = 4 * 3600
PARAMS = {"lookback": 42, "rebalanceo": 84, "top": 1, "sl_atr": 2.5}


class Ctx:
    """Contexto mínimo para m_fuerza: horas de 4 h, cierres y ATR."""
    def __init__(self, n, t0):
        self.t = [t0 + k * H4 for k in range(n)]
        self.c = [100.0] * n
        self.h = [101.0] * n
        self.l = [99.0] * n
        self.atr = [1.0] * n


class Fases(unittest.TestCase):
    def test_desfases(self):
        self.assertEqual(fases_escalonadas(84, 6), [0, 14, 28, 42, 56, 70])
        self.assertEqual(fases_escalonadas(42, 6), [0, 7, 14, 21, 28, 35])
        self.assertEqual(fases_escalonadas(84, 1), [0])
        self.assertEqual(fases_escalonadas(4, 12), [0, 1, 2, 3])          # nunca más fases que velas

    def test_la_fase_0_es_la_de_siempre_y_las_demas_se_desplazan(self):
        t0 = (1_780_000_000 // (84 * H4)) * 84 * H4                         # vela con int(t/tf) % 84 == 0
        ctx = Ctx(400, t0 - 200 * H4)
        i0 = ctx.t.index(t0)
        extra = {"arriba": 0, "abajo": 9, "puntos": 2.0}
        self.assertIsNotNone(m_fuerza(ctx, i0, PARAMS, extra))              # sin «fase»: igual que antes
        self.assertIsNotNone(m_fuerza(ctx, i0, dict(PARAMS, fase=0), extra))
        self.assertIsNone(m_fuerza(ctx, i0, dict(PARAMS, fase=14), extra))
        self.assertIsNotNone(m_fuerza(ctx, i0 + 14, dict(PARAMS, fase=14), extra))
        self.assertIsNone(m_fuerza(ctx, i0 + 14, PARAMS, extra))


class SombraEnVivo(unittest.TestCase):
    def falso(self, activa=True):
        m = types.SimpleNamespace(c=dict(config(), fuerza_escalonada={"activa": activa, "fases": 6}))
        m.rasgos = lambda *a, **k: {}
        return m

    def generar(self, activa=True, desplazar=14):
        t0 = (1_780_000_000 // (84 * H4)) * 84 * H4
        ctx = Ctx(400, t0 - 200 * H4)
        i = ctx.t.index(t0) + desplazar
        estr = [{"clave": "fuerza_4h", "modulo": "fuerza", "params": PARAMS, "version": "2", "salida": {},
                 "barras_max": 83, "activa": True}]
        rangos = {42: {"BTC": {"arriba": 0, "abajo": 9, "puntos": 2.0}}}
        return motor_mod.Motor._fuerza_escalonada(self.falso(activa), estr, rangos, "BTC", ctx, i, "4h", 240, None,
                                                  None, 0, 200)

    def test_cada_fase_es_una_sombra_que_no_opera(self):
        out = self.generar(desplazar=14)
        self.assertEqual([c["estrategia"] for c in out], ["fuerza_fase14_4h"])
        c = out[0]
        self.assertTrue(c["solo_investigacion"])
        self.assertFalse(c["validada"])
        self.assertEqual(c["escalonada"], {"base": "fuerza_4h", "fase": 14})
        self.assertEqual(c["parametros"]["fase"], 14)

    def test_la_fase_0_no_se_duplica(self):
        self.assertEqual(self.generar(desplazar=0), [])                    # la fase 0 ya la propone fuerza_4h

    def test_se_apaga(self):
        self.assertEqual(self.generar(activa=False, desplazar=14), [])

    def test_la_liga_no_las_cuenta(self):
        cat = liga.catalogo(config(), {}, claves_vistas=["fuerza_fase14_4h", "fuerza_fase28_4h"])
        self.assertFalse([p for p in cat if p["id"].startswith("fuerza_fase")])


class EstudioDelLaboratorio(unittest.TestCase):
    def setUp(self):
        self.c = config()
        lab.configurar_globales(self.c)
        self.fees = (self.c["comisiones"]["taker_pct"] / 100, self.c["comisiones"]["maker_pct"] / 100)
        lab.VELAS_FINAS.clear()

    def test_estudio_por_fases(self):
        m4, _ = mercados(n1=4 * 1200, monedas=7)
        sal, bm = lab.salida_de("fuerza", self.c), lab.barras_max("fuerza", PARAMS)
        lab_cfg = {"bloque_bootstrap": 10, "bootstrap_iteraciones": 200, "semilla": 1}
        out = lab.estudio_fases("fuerza", PARAMS, sal, bm, m4, self.fees, None, lambda p: None, 0, 10 ** 12, 0,
                                lab_cfg, 6)
        self.assertEqual(out["fases"], 6)
        self.assertEqual(sorted(map(int, out["por_fase"])), [0, 14, 28, 42, 56, 70])
        self.assertEqual(out["escalonada"]["n"], sum(v["n"] for v in out["por_fase"].values()))
        self.assertGreater(out["escalonada"]["n"], 0)
        lo, hi = out["rango_r_medio"]
        self.assertLessEqual(lo, hi)
        self.assertIsNone(lab.estudio_fases("ruptura", PARAMS, sal, bm, m4, self.fees, None, lambda p: None, 0, 1, 0,
                                            lab_cfg, 6))

    def test_breakeven_en_tp1_para_ruptura(self):
        """Resto de F2-02: el sin pérdidas de ruptura (1 R) va antes de su TP1 (1,5 R); el estudio lo compara."""
        m4, _ = mercados(n1=4 * 1200, monedas=3)
        from senales import MODULOS, combinaciones
        params = combinaciones(MODULOS["ruptura"]["rejilla"])[0]
        # La ruptura v2 (17/12/2026) ya no tiene TP1 ni sin pérdidas: el estudio se comprueba con la salida de la v1.
        v2 = lab.salida_de("ruptura", self.c)
        self.assertGreaterEqual(v2["breakeven_tras_r"], v2["tp1_r"])      # con la v2 el estudio no añade la variante
        sal = dict(lab.salida_de("ruptura", self.c), parcial_activo=True, tp1_r=1.5, tp_final_r=4.0, trailing_r=1.5,
                   breakeven_tras_r=1.0, sin_objetivo=False)
        self.assertLess(sal["breakeven_tras_r"], sal["tp1_r"])
        lab_cfg = {"bloque_bootstrap": 10, "bootstrap_iteraciones": 200, "semilla": 1}
        out = lab.estudio_salidas("ruptura", params, sal, lab.barras_max("ruptura", params), m4, self.fees, None,
                                  lambda p: None, 0, 10 ** 12, 0, lab_cfg)
        be = out.get("breakeven_en_tp1")
        self.assertIsNotNone(be)
        self.assertEqual(be["breakeven_variante_r"], sal["tp1_r"])
        self.assertAlmostEqual(be["diferencia_media"], be["r_variante"] - be["r_actual"], places=3)


if __name__ == "__main__":
    unittest.main()
