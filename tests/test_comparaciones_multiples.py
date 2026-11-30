"""P04-T03: no se publica «supera» sin el ajuste por comparaciones múltiples (variantes y Deflated Sharpe) ni sin la
meseta de parámetros vecinos; cada veredicto del laboratorio y de la investigación pasa por esa puerta."""
import os
import re
import unittest

import validacion as vd
from tests.test_laboratorio_validez import DIA, LAB, ops

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DSR_OK = {"dsr": 0.99, "n_pruebas": 50, "observaciones": 120}


class Puerta(unittest.TestCase):
    def setUp(self):
        self.oos, self.ho = ops(120, 0.6), ops(40, 0.6, t0=200 * DIA, semilla=2)
        self.bases = {"aleatoria": ops(120, 0.0, semilla=3)}

    def ver(self, **kw):
        return vd.veredicto(self.oos, self.ho, 10, LAB, self.bases, **kw)

    def test_sin_dsr_ni_meseta_baja_a_exploratorio(self):
        v = self.ver()
        self.assertEqual(v["estado"], "supera")                     # el veredicto «crudo» lo daría por bueno
        v = vd.exigir_ajuste_multiple(v, 10)
        self.assertEqual(v["estado"], "exploratorio")
        self.assertIn("Deflated Sharpe", v["motivo"])
        self.assertIn("meseta", v["motivo"])
        self.assertEqual(v["comparaciones_multiples"]["n_variantes"], 10)

    def test_con_todo_sigue_superando(self):
        v = vd.exigir_ajuste_multiple(self.ver(dsr=DSR_OK, meseta_params={"estado": "meseta", "fraccion": 1.0}), 10, 4)
        self.assertEqual(v["estado"], "supera", v.get("motivo"))
        self.assertEqual(v["comparaciones_multiples"]["falta"], [])
        self.assertEqual(v["comparaciones_multiples"]["n_familias"], 4)

    def test_sin_numero_de_variantes_no_se_publica(self):
        v = vd.exigir_ajuste_multiple(self.ver(dsr=DSR_OK, meseta_params={"estado": "meseta", "fraccion": 1.0}), 0)
        self.assertEqual(v["estado"], "exploratorio")
        self.assertIn("número de variantes", v["motivo"])

    def test_no_sube_nada_que_no_superaba(self):
        malo = vd.veredicto(ops(120, -0.2), self.ho, 10, LAB, self.bases)
        self.assertEqual(vd.exigir_ajuste_multiple(dict(malo), 10)["estado"], malo["estado"])

    def test_cada_veredicto_del_laboratorio_e_investigacion_pasa_la_puerta(self):
        for nombre in ("laboratorio.py", "investigacion.py"):
            with open(os.path.join(RAIZ, nombre), encoding="utf-8") as fh:
                texto = fh.read()
            veredictos = len(re.findall(r"=\s*vd\.veredicto\(", texto))
            puertas = len(re.findall(r"vd\.exigir_ajuste_multiple\(", texto))
            self.assertGreater(veredictos, 0, nombre)
            self.assertEqual(veredictos, puertas, nombre)


if __name__ == "__main__":
    unittest.main()
