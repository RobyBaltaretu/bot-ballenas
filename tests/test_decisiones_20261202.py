"""Decisiones de Roberto del 02/12/2026 (tras la revisión de P13). Sin red.

- ruptura_4h y fuerza_4h operan en SIMULADO (fuerza_4h sale del archivo); en real nada cambia sin promoción.
- El simulado usa los límites del piloto real (simulado.limites = "piloto", ya vigente desde P08-T01).
- piloto_real.mercados = las 10 monedas más líquidas, y en simulado solo se ABREN posiciones en ellas
  (simulado.solo_mercados_piloto); la señal se sigue en sombra.
"""
import json
import os
import unittest

import estados_estrategia as ee
from configuracion import ErrorConfig, validar
from tests import test_bot as tb
from tests.comunes import config

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIEZ = ["BTC", "ETH", "SOL", "HYPE", "ZEC", "TRUMP", "NEAR", "XMR", "WLFI", "XRP"]


class Estados(unittest.TestCase):
    def test_fuerza_4h_vuelve_al_archivo_y_momentum_sale(self):
        # 02/12: fuerza salió del archivo; 17/12 (simplificación, decisiones 2 y 3): fuerza vuelve y momentum sale.
        self.assertIn("fuerza_4h", ee.ARCHIVADAS)
        self.assertNotIn("momentum_4h", ee.ARCHIVADAS)

    def test_ruptura_y_momentum_operan_en_simulado_y_no_en_real_sin_promocion(self):
        cfg = {"estados_estrategia": {"por_defecto": "SOMBRA",
                                      "estrategias": {"ruptura_4h": "SIMULADO_VALIDACION",
                                                      "momentum_4h": "SIMULADO_VALIDACION"}}}
        for clave in ("ruptura_4h", "momentum_4h"):
            est = ee.estado_efectivo(cfg, clave, "simulado")
            self.assertTrue(ee.puede_operar(est, "simulado"), clave)
            self.assertEqual(ee.estado_efectivo(cfg, clave, "real"), ee.SOMBRA, clave)
        self.assertEqual(ee.estado_efectivo(cfg, "fuerza_4h", "simulado"), ee.RECHAZADO)


class ConfigJson(unittest.TestCase):
    def test_config_del_repositorio_refleja_las_decisiones(self):
        with open(os.path.join(RAIZ, "config.json"), encoding="utf-8") as fh:
            c = json.load(fh)
        self.assertEqual(c["modo"], "simulado")
        self.assertEqual(c["piloto_real"]["mercados"], DIEZ)
        self.assertTrue(c["simulado"]["solo_mercados_piloto"])
        self.assertEqual(c["simulado"]["limites"], "piloto")
        # fuerza_4h operó en simulado del 02/12 al 17/12/2026; la simplificación la deja FUERA (decisión 3 de Roberto)
        # y momentum_4h entra a prueba (decisión 2, fase 2).
        self.assertEqual(c["estados_estrategia"]["estrategias"], {"ruptura_4h": "SIMULADO_VALIDACION",
                                                                  "momentum_4h": "SIMULADO_VALIDACION"})

    def test_validacion_de_la_opcion_nueva(self):
        c = config()
        c["simulado"]["solo_mercados_piloto"] = "si"
        with self.assertRaises(ErrorConfig) as e:
            validar(c)
        self.assertIn("solo_mercados_piloto", str(e.exception))


class SoloMercadosDelPiloto(tb.BotShadowYSimulado):
    def _bot(self, mercados, solo=True):
        b, ledger = self.nuevo("simulado")
        b.c["estados_estrategia"] = {"por_defecto": "SOMBRA", "estrategias": {"ruptura_4h": "SIMULADO_VALIDACION"}}
        b.c["simulado"] = {"limites": "piloto", "solo_mercados_piloto": solo}       # como en producción
        b.c["piloto_real"]["mercados"] = mercados
        b.c["ordenes"]["entrada_limite"] = False
        b.leer_precios()
        b.conciliacion_ok = b.conciliacion_inicial()
        return b, ledger

    def test_fuera_de_los_mercados_del_piloto_no_abre_y_queda_en_sombra(self):
        b, ledger = self._bot(["BTC"])
        b.procesar_candidatas([self.candidata("ETH")])
        self.assertEqual(b.estado["posiciones"], {})
        dec = [e for e in ledger.leer()[0] if e["tipo"] == "decision"][-1]
        self.assertTrue(any("mercados del piloto" in m for m in dec["motivos"]), dec["motivos"])
        self.assertTrue(any(r["tipo"] == "sombra" and r["moneda"] == "ETH" for r in b.memoria.datos["registros"]))

    def test_dentro_de_los_mercados_del_piloto_abre_con_los_limites_del_piloto(self):
        b, ledger = self._bot(["ETH"])
        eq = b.equity()[0]
        b.procesar_candidatas([self.candidata("ETH")])
        self.assertIn("ETH", b.estado["posiciones"], b.bloqueos)
        plan = [e for e in ledger.leer()[0] if e["tipo"] == "decision" and e.get("aprobada")][-1]["plan"]
        lim = b.c["piloto_real"]
        self.assertLessEqual(plan["riesgo_usd"], eq * lim["riesgo_por_operacion_pct"] / 100 * 1.001)
        self.assertLessEqual(plan["apalancamiento"], lim["apalancamiento_max"])

    def test_sin_la_opcion_el_simulado_opera_en_todo_el_universo(self):
        b, ledger = self._bot(["BTC"], solo=False)
        b.procesar_candidatas([self.candidata("ETH")])
        self.assertIn("ETH", b.estado["posiciones"], b.bloqueos)


def load_tests(loader, estandar, patron):
    suite = unittest.TestSuite()
    for cls in (Estados, ConfigJson, SoloMercadosDelPiloto):
        for nombre in sorted(cls.__dict__):
            if nombre.startswith("test"):
                suite.addTest(cls(nombre))
    return suite
