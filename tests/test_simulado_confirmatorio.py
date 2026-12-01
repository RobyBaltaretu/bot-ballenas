"""P08-T01: la cuenta simulada confirmatoria usa los límites del piloto real (1 %/3 %/2x con la configuración
actual); el bloque riesgo (3 %/9 %/5x) solo vale como prueba de estrés rotulada. TECHOS_REAL no cambia."""
import copy
import json
import os
import unittest

import configuracion as conf
import riesgo

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def config_real():
    with open(os.path.join(RAIZ, "config.json"), encoding="utf-8") as fh:
        c, _ = conf.migrar(json.load(fh))
    return conf.validar(c, entorno={})


class Confirmatorio(unittest.TestCase):
    def test_con_la_configuracion_actual_el_simulado_usa_los_del_piloto(self):
        c = config_real()
        self.assertEqual(c["simulado"]["limites"], "piloto")                  # el config.json actual no lo dice
        r = riesgo.limites_efectivos(c)
        self.assertEqual((r["riesgo_por_operacion_pct"], r["riesgo_abierto_max_pct"], r["apalancamiento_max"]),
                         (1.0, 3.0, 2))
        self.assertEqual(r["max_posiciones_abiertas"], 3)
        ef = conf.efectiva(c)
        self.assertIn("P08-T01", ef["fuente"]["riesgo_por_operacion_pct"])

    def test_estres_conserva_el_bloque_riesgo_y_se_rotula(self):
        c = copy.deepcopy(config_real())
        c["simulado"] = {"limites": "estres"}
        r = riesgo.limites_efectivos(c)
        self.assertEqual((r["riesgo_por_operacion_pct"], r["riesgo_abierto_max_pct"], r["apalancamiento_max"]),
                         (3.0, 9.0, 5))

    def test_valor_desconocido_no_se_admite(self):
        c = copy.deepcopy(config_real())
        c["simulado"] = {"limites": "agresivo"}
        with self.assertRaises(conf.ErrorConfig):
            conf.validar(c, entorno={})

    def test_no_toca_los_techos_reales(self):
        self.assertEqual(riesgo.TECHOS_REAL["riesgo_por_operacion_pct"], 1.0)
        self.assertEqual(riesgo.TECHOS_REAL["riesgo_abierto_max_pct"], 3.0)
        self.assertEqual(riesgo.TECHOS_REAL["apalancamiento_max"], 2)
        c = copy.deepcopy(config_real())
        c["modo"] = "real"
        self.assertLessEqual(riesgo.limites_efectivos(c)["riesgo_por_operacion_pct"], 1.0)


if __name__ == "__main__":
    unittest.main()
