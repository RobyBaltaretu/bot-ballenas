"""Decisiones de Roberto del 17/12/2026: fase 1 del plan de simplificación (registro_desarrollo/PLAN_SIMPLIFICACION.md,
§13). Se apaga con la configuración, sin borrar código. Sin red."""
import json
import os
import unittest

import bot
import estados_estrategia as ee
from configuracion import DEFECTOS, validar

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def config_repo():
    with open(os.path.join(RAIZ, "config.json"), encoding="utf-8") as fh:
        return json.load(fh)


class Fase1Apagado(unittest.TestCase):
    def test_config_json_apaga_lo_que_dice_el_plan(self):
        c = config_repo()
        self.assertEqual(c["modo"], "simulado")
        self.assertFalse(c["liga"]["activa"])
        self.assertFalse(c["ballenas"]["activo"])
        self.assertEqual(c["ballenas"]["modo_senal"], "investigacion")
        self.assertFalse(c["ballenas"]["usar_como_veto"])
        self.assertFalse(c["estrategias"]["ballenas_1h"]["activa"])
        self.assertFalse(c["contexto_externo"]["activo"])
        self.assertFalse(c["carry"]["activa"])                    # decisión 1: pausado, sin borrar nada
        self.assertFalse(c["piramide"]["activa"])
        self.assertFalse(c["exploracion_amplia"]["activa"])
        self.assertFalse(c["cartera_funding"]["activa"])
        self.assertFalse(c["cerebro"]["decide"])
        self.assertEqual(c["cerebro"]["exploracion_simulado"], [])
        self.assertEqual(c["riesgo"]["sl_max_pct"], 8)            # decisiones 5 y 5 bis
        self.assertEqual(c["simulado"]["fuera_del_piloto"], "sombra")
        self.assertNotIn("noticias", c)                           # decisión 6: noticias e inteligencia, como estaban
        self.assertTrue(DEFECTOS["noticias"]["activa"])

    def test_solo_opera_ruptura_en_la_principal(self):
        c = validar(dict(DEFECTOS, **config_repo()), entorno={})
        operan = [k for k in ("ruptura_4h", "fuerza_4h", "momentum_4h", "retroceso_4h", "reversion_4h", "funding_4h",
                              "ballenas_1h", "ruptura_1h", "retroceso_1h", "funding_1h")
                  if ee.puede_operar(ee.estado_efectivo(c, k, "simulado"), "simulado")]
        self.assertEqual(operan, ["ruptura_4h"])
        for k in operan:                                          # en real, nada sin promoción
            self.assertFalse(ee.puede_operar(ee.estado_efectivo(c, k, "real"), "real"))

    def test_la_config_valida_y_no_toca_el_piloto_real(self):
        c = validar(dict(DEFECTOS, **config_repo()), entorno={})
        self.assertEqual(c["piloto_real"]["riesgo_por_operacion_pct"], 1.0)
        self.assertEqual(c["piloto_real"]["max_posiciones_abiertas"], 3)
        self.assertEqual(bot.claves_sin_efecto(c)[:1], ["aprendizaje.* (memoria por vecinos) solo mide: no cambia "
                                                        "tamaños ni veta (CP-E04, ADR-001)."])


if __name__ == "__main__":
    unittest.main()
