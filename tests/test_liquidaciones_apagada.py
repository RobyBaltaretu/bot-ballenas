"""CP-E09 (auditoría 26/11/2026; decisión de Roberto el 29/11: «si va perdiendo y no aporta, sí»). En sombra +0,006 R
en 141 casos (cero), en el laboratorio −0,04 R y en la resimulación realista de la auditoría −0,07 R; nunca operaba.
Apagada en config.json: ninguna candidata liquidaciones_1h."""
import json
import os
import unittest

import logging

from mercado import Mercado
from tests.comunes import MercadoFalso, config

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class LiquidacionesApagada(unittest.TestCase):
    def test_config_la_apaga_y_no_hay_candidatas(self):
        with open(os.path.join(RAIZ, "config.json"), encoding="utf-8") as fh:
            self.assertFalse(json.load(fh)["mercado"]["liquidaciones"]["activo"])
        c = config()
        c["mercado"]["liquidaciones"]["activo"] = False
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            m = Mercado(c, logging.getLogger("prueba"), d)
            m.foto(MercadoFalso(), ["BTC", "ETH"])
            self.assertEqual(m.senales_liquidaciones(["BTC", "ETH"], {}), [])


if __name__ == "__main__":
    unittest.main()
