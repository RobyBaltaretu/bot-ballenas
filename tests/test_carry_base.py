"""P06-T02: fórmula, signo, unidad y sincronía de la base del carry, con precios conocidos."""
import json
import math
import os
import tempfile
import time
import unittest

from carry import logica as lg
from carry.motor import MotorCarry
from tests.test_carry_motor import ApiFalsa


class Formula(unittest.TestCase):
    def test_signo_y_unidad_con_precios_conocidos(self):
        self.assertAlmostEqual(lg.base_pct(99.0, 100.0), -1.0)        # perp por encima del contado: negativa
        self.assertAlmostEqual(lg.base_pct(101.0, 100.0), 1.0)        # perp por debajo: positiva
        self.assertAlmostEqual(lg.base_pct(100.0, 100.0), 0.0)
        self.assertAlmostEqual(lg.base_pct(100_020.0, 100_000.0), 0.02)  # en %, no en fracción

    def test_precios_invalidos_no_inventan_base(self):
        for s, p in ((None, 100), (100, None), (0, 100), (100, 0), (-1, 100), (float("nan"), 100), ("x", 100),
                     (float("inf"), 100)):
            self.assertIsNone(lg.base_pct(s, p), (s, p))


class Sincronia(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.raiz = self.tmp.name
        self.ahora = 1_800_000_000.0
        os.makedirs(os.path.join(self.raiz, "datos_mercado"))
        with open(os.path.join(self.raiz, "config.json"), "w", encoding="utf-8") as fh:
            json.dump({"modo": "simulado"}, fh)
        # El terreno se generó hace 20 h con el contado a 98 000 (precio VIEJO); ahora el contado está a 100 020.
        with open(os.path.join(self.raiz, "datos_mercado", "spot_hl.json"), "w", encoding="utf-8") as fh:
            json.dump({"generado": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(self.ahora - 20 * 3600)),
                       "aptas": {"BTC": {"par": "UBTC/USDC", "token": "UBTC", "sz_decimals": 5, "mid": 98_000.0,
                                         "vol_24h_usd": 5e7}}}, fh)

    def motor(self, api):
        return MotorCarry(self.raiz, post=api, reloj=lambda: self.ahora, esperar=lambda s: None)

    def test_la_base_usa_el_contado_de_ahora_no_el_del_terreno(self):
        api = ApiFalsa(self.ahora, tasa=0.00005, marca=100_000.0, spot=100_020.0)
        est = self.motor(api).pasada()
        ev = {e["coin"]: e for e in est["evaluaciones"]}["BTC"]
        self.assertAlmostEqual(ev["base_pct"], 0.02, places=4)            # no -2,0 % (98 000 frente a 100 000)
        self.assertIn("spotMetaAndAssetCtxs", api.llamadas)

    def test_sin_contado_de_ahora_no_hay_base_y_se_dice(self):
        class SinContado(ApiFalsa):
            def __call__(self, url, json=None, timeout=0):
                if json["type"] == "spotMetaAndAssetCtxs":
                    raise ConnectionError("sin red")
                return super().__call__(url, json, timeout)
        est = self.motor(SinContado(self.ahora, tasa=0.00005)).pasada()
        ev = {e["coin"]: e for e in est["evaluaciones"]}["BTC"]
        self.assertIsNone(ev["base_pct"])
        self.assertEqual(ev["categoria"], "datos_invalidos")
        self.assertEqual(est["posiciones"], [])


if __name__ == "__main__":
    unittest.main()
