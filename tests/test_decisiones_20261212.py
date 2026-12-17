"""Decisiones de Roberto del 12/12/2026 (paso 0.3 de la auditoría integral de diciembre). Sin red.

- riesgo.sl_max_pct sube de 12 % a 25 % para todos (desaconsejado por A1-Q-022, decidido por Roberto).
- fuerza_4h no pasa por el filtro de régimen de BTC (filtros_entrada.regimen_btc.excluir_estrategias).
- En simulado también se abren señales fuera de los mercados del piloto, MARCADAS «fuera_piloto» y contadas aparte
  (simulado.fuera_del_piloto = "marcado"): no cuentan para la promoción y van en su propio grupo en el panel.
"""
import json
import os
import unittest

from configuracion import ErrorConfig, validar
from tests import test_bot as tb
from tests.comunes import config

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class ConfigJson(unittest.TestCase):
    def test_config_del_repositorio_refleja_las_decisiones(self):
        with open(os.path.join(RAIZ, "config.json"), encoding="utf-8") as fh:
            c = json.load(fh)
        # Las tres decisiones del 12/12 quedan sustituidas por las del 17/12/2026 (simplificación, fase 1): stop
        # máximo del 8 %, fuerza_4h fuera (ya no hace falta excluirla del régimen) y nada se abre fuera del piloto.
        self.assertEqual(c["riesgo"]["sl_max_pct"], 8)
        self.assertEqual(c["filtros_entrada"]["regimen_btc"]["excluir_estrategias"], [])
        self.assertTrue(c["filtros_entrada"]["regimen_btc"]["activo"])
        self.assertTrue(c["simulado"]["solo_mercados_piloto"])
        self.assertEqual(c["simulado"]["fuera_del_piloto"], "sombra")
        self.assertEqual(c["modo"], "simulado")

    def test_validacion_de_las_opciones_nuevas(self):
        c = config()
        self.assertEqual(c["simulado"]["fuera_del_piloto"], "sombra")              # por defecto, como antes
        self.assertEqual(c["filtros_entrada"]["regimen_btc"]["excluir_estrategias"], [])
        c["simulado"]["fuera_del_piloto"] = "abrir"
        with self.assertRaises(ErrorConfig) as e:
            validar(c)
        self.assertIn("fuera_del_piloto", str(e.exception))
        c = config()
        c["filtros_entrada"]["regimen_btc"]["excluir_estrategias"] = "fuerza_4h"
        with self.assertRaises(ErrorConfig) as e:
            validar(c)
        self.assertIn("excluir_estrategias", str(e.exception))


class Decisiones(tb.BotShadowYSimulado):
    def _bot(self, mercados=("ETH",), fuera="sombra"):
        b, ledger = self.nuevo("simulado")
        b.c["estados_estrategia"] = {"por_defecto": "SOMBRA", "estrategias": {
            "ruptura_4h": "SIMULADO_VALIDACION", "fuerza_4h": "SIMULADO_VALIDACION"}}
        b.c["simulado"] = {"limites": "piloto", "solo_mercados_piloto": True, "fuera_del_piloto": fuera}
        b.c["piloto_real"]["mercados"] = list(mercados)
        b.c["ordenes"]["entrada_limite"] = False
        b.f["regimen_btc"] = {"activo": True, "media": 200, "excluir_estrategias": ["fuerza_4h"]}
        b.leer_precios()
        b.conciliacion_ok = b.conciliacion_inicial()
        return b, ledger

    @staticmethod
    def cand(estrategia="ruptura_4h", moneda="ETH", alcista=False, sl=2.0):
        c = tb.BotShadowYSimulado.candidata(moneda)
        c.update(estrategia=estrategia, modulo=estrategia.split("_")[0], btc_alcista=alcista, sl_pct=sl)
        return c

    def ultima_decision(self, ledger):
        return [e for e in ledger.leer()[0] if e["tipo"] == "decision"][-1]

    def test_la_exclusion_del_filtro_de_regimen_sigue_funcionando(self):
        # 12/12: fuerza_4h se excluía del régimen. Desde el 17/12 fuerza está archivada y la lista va vacía en
        # config.json, pero el mecanismo sigue: una estrategia de la lista entra contra el régimen.
        b, ledger = self._bot()
        b.f["regimen_btc"]["excluir_estrategias"] = ["ruptura_4h"]
        b.procesar_candidatas([self.cand("ruptura_4h", alcista=False)])       # largo con BTC bajista
        self.assertIn("ETH", b.estado["posiciones"], self.ultima_decision(ledger)["motivos"])

    def test_ruptura_4h_sigue_con_el_filtro_de_regimen(self):
        b, ledger = self._bot()
        b.procesar_candidatas([self.cand("ruptura_4h", alcista=False)])
        self.assertEqual(b.estado["posiciones"], {})
        self.assertTrue(any("régimen de BTC" in m for m in self.ultima_decision(ledger)["motivos"]))

    def test_stop_del_20_por_ciento_ya_no_se_descarta_por_sl_max(self):
        b, ledger = self._bot()
        b.c["riesgo"]["sl_max_pct"] = 25
        b.procesar_candidatas([self.cand("ruptura_4h", alcista=True, sl=20.0)])
        motivos = self.ultima_decision(ledger)["motivos"] or []
        self.assertFalse(any("fuera de límites" in m for m in motivos), motivos)

    def test_fuera_del_piloto_con_sombra_no_abre(self):
        b, ledger = self._bot(mercados=("BTC",), fuera="sombra")
        b.procesar_candidatas([self.cand("ruptura_4h", alcista=True)])
        self.assertEqual(b.estado["posiciones"], {})

    def test_fuera_del_piloto_marcado_abre_marcada_y_no_es_evidencia(self):
        b, ledger = self._bot(mercados=("BTC",), fuera="marcado")
        b.procesar_candidatas([self.cand("ruptura_4h", alcista=True)])
        self.assertIn("ETH", b.estado["posiciones"], self.ultima_decision(ledger)["motivos"])
        self.assertTrue(b.estado["posiciones"]["ETH"]["fuera_piloto"])
        dec = [e for e in ledger.leer()[0] if e["tipo"] == "decision" and e.get("aprobada")][-1]
        self.assertTrue(dec["plan"]["fuera_piloto"])
        ops, _ = ledger.operaciones()
        op = next(o for o in ops.values() if o.get("moneda") == "ETH")
        self.assertTrue(op["fuera_piloto"])
        # Al cerrar no se registra como evidencia «paper» de la promoción.
        antes = json.dumps(b.promociones.d, sort_keys=True, default=str)
        b._evidencia_cierre(b.estado["posiciones"]["ETH"], {"r_neto": 1.0})
        self.assertEqual(json.dumps(b.promociones.d, sort_keys=True, default=str), antes)

    def test_dentro_del_piloto_no_va_marcada(self):
        b, ledger = self._bot(mercados=("ETH",), fuera="marcado")
        b.procesar_candidatas([self.cand("ruptura_4h", alcista=True)])
        self.assertIn("ETH", b.estado["posiciones"])
        self.assertFalse(b.estado["posiciones"]["ETH"]["fuera_piloto"])


class PanelVias(unittest.TestCase):
    def test_lo_de_fuera_del_piloto_va_en_su_propio_grupo(self):
        import ledger
        self.assertIn("fuera_piloto", ledger.VIAS)
        op = ledger.nueva_operacion("x")
        ledger.aplicar(op, {"tipo": "decision", "ts": 1, "aprobada": True, "motivos": [],
                            "plan": {"fuera_piloto": True}, "cerebro": {}})
        self.assertTrue(op["fuera_piloto"])


def load_tests(loader, estandar, patron):
    suite = unittest.TestSuite()
    for cls in (ConfigJson, Decisiones, PanelVias):
        for nombre in sorted(cls.__dict__):
            if nombre.startswith("test"):
                suite.addTest(cls(nombre))
    return suite
