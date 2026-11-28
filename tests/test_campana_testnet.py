"""CP-A10 (auditoría 26/11/2026): la campaña de la testnet se prueba aquí con la cuenta simulada y un mercado falso
(sin red). Contra la testnet solo la lanza Roberto, con claves propias de la testnet."""
import os
import unittest

from despliegue import campana_testnet as ct
from tests.comunes import ConCarpeta, MercadoFalso, config, nuevo_papel


class Campana(ConCarpeta):
    def test_los_10_escenarios_pasan_en_la_cuenta_simulada(self):
        c = config(ordenes__entrada_limite=True)
        m = MercadoFalso()
        papel, info = nuevo_papel(self.dir, m)
        meta = {a["name"]: a for a in m.meta()["universe"]}
        nuevo = ct._gestores(c, papel, info, "simulado", "simulado", self.dir, meta, esperar=lambda s: None)
        res = ct.escenarios(nuevo, lambda: m.precios["ETH"], "ETH", c)
        self.assertEqual(len(res), 10)
        self.assertEqual([r["escenario"] for r in res if not r["ok"]], [], res)

    def test_nunca_usa_las_claves_de_la_red_principal(self):
        with open(os.path.join(os.path.dirname(ct.__file__), "campana_testnet.py"), encoding="utf-8") as fh:
            codigo = fh.read()
        self.assertNotIn('getenv("HL_API_WALLET_KEY"', codigo)
        self.assertNotIn('getenv("HL_DIRECCION_CUENTA"', codigo)
        self.assertIn("constants.TESTNET_API_URL", codigo)
        self.assertNotIn("MAINNET_API_URL, skip_ws=True, timeout=20)\n        ex = Exchange", codigo)


if __name__ == "__main__":
    unittest.main()
