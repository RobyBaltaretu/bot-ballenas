"""P05-T02: prerregistro formal de ruptura_4h_regimen. Valida el esquema y NO cambia la hipótesis registrada."""
import json
import os
import unittest

import preregistro as pr
import estados_estrategia as ee

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = pr.PRERREGISTRO_RUPTURA_REGIMEN


class PrerregistroRuptura(unittest.TestCase):
    def test_cumple_el_esquema_y_su_potencia_es_coherente(self):
        self.assertEqual(pr.validar_prerregistro(P), [])
        self.assertLessEqual(pr.n_para_potencia(P["ventaja_minima_r"], P["desviacion_r"], P["alfa"], P["potencia"]),
                             max(P["n_requerido"], 1) * 1.2)                # ~30: lo que la muestra fija puede detectar
        self.assertIn("NO demuestra", P["supuestos"])

    def test_no_cambia_la_hipotesis_registrada(self):
        self.assertEqual(pr.huella(pr.HIPOTESIS["ruptura_4h_regimen"]), P["definicion_huella"])
        with open(os.path.join(RAIZ, "preregistro_estado.json"), encoding="utf-8") as fh:
            estado = json.load(fh)
        self.assertEqual(estado["hipotesis"]["ruptura_4h_regimen"]["huella"], P["definicion_huella"])
        self.assertEqual((pr.MIN_OPS, pr.MIN_DIAS), (P["n_requerido"], P["duracion_min_dias"]))
        self.assertEqual(pr.correccion(pr.HIPOTESIS["ruptura_4h_regimen"]), 3)

    def test_no_se_activa_fuera_de_sombra(self):
        self.assertEqual(ee.estado_efectivo({}, "ruptura_4h", "simulado"), ee.SOMBRA)
        self.assertIn("nunca fuera de sombra", P["activacion"])


if __name__ == "__main__":
    unittest.main()
