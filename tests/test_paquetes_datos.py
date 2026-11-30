"""P04-T06: paquetes de datos reproducibles: manifiesto con procedencia, zona horaria, esquema, cómo regenerarlo y
licencia; hash verificable; datos pesados o no redistribuibles fuera de git."""
import os
import unittest

import laboratorio as lab
import manifiesto_datos as md
from tests.test_manifiesto_datos import velas

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Paquetes(unittest.TestCase):
    def setUp(self):
        self.merc = {"4h": [lab.Mercado("ETH", "4h", velas(400), None), lab.Mercado("SOL", "4h", velas(400), None)]}

    def test_declara_procedencia_zona_esquema_regeneracion_y_licencia(self):
        m = md.construir(self.merc, None, {"ETH": {"fuente": "binance", "4h": {"velas_externas": 120}}})
        self.assertEqual(m["zona_horaria"], "UTC")
        self.assertIn("t", m["esquema_vela"])
        self.assertIn("--desde-version", m["regenerar"])
        self.assertIn("No se redistribuyen", m["licencia"])
        self.assertEqual(m["series"]["ETH|4h"]["procedencia"], {"hyperliquid": True, "externa": "binance",
                                                               "velas_externas": 120})
        self.assertIsNone(m["series"]["SOL|4h"]["procedencia"]["externa"])
        self.assertEqual(md.verificar(m), [])

    def test_hash_verificable_detecta_cambios(self):
        m = md.construir(self.merc)
        m["series"]["ETH|4h"]["meses"]["2025-01"] = "otro"
        self.assertIn("el hash no corresponde a las series", md.verificar(m))
        m2 = md.construir(self.merc)
        del m2["licencia"]
        self.assertIn("falta licencia", md.verificar(m2))

    def test_lo_ausente_se_informa(self):
        m = md.construir({"4h": [lab.Mercado("ETH", "4h", velas(400, quitar=range(100, 140)), None)]})
        self.assertTrue(m["resumen"]["con_huecos"])
        self.assertIn("ETH|4h", m["resumen"]["funding_incompleto"])

    def test_datos_pesados_o_no_redistribuibles_fuera_de_git(self):
        with open(os.path.join(RAIZ, ".gitignore"), encoding="utf-8") as fh:
            ignorado = {l.strip() for l in fh}
        for carpeta in ("datos_backtest/", "datos_lab_versiones/"):
            self.assertIn(carpeta, ignorado)


if __name__ == "__main__":
    unittest.main()
