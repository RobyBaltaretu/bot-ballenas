"""CP-M13 (auditoría 26/11/2026): la cuenta simulada nunca miraba el margen. Hecha de otra forma: una apertura que
Hyperliquid rechazaría por margen NO se rechaza (rechazarla o achicarla reduciría la operativa del simulado, que Roberto
no quiere); se ejecuta y queda anotada para saber cuántas veces el simulado hace algo imposible en real."""
from tests.comunes import ConCarpeta, MercadoFalso, nuevo_papel

IOC = {"limit": {"tif": "Ioc"}}


class MargenSimulado(ConCarpeta):
    def setUp(self):
        super().setUp()
        self.m = MercadoFalso()
        self.papel, _ = nuevo_papel(self.dir, self.m, saldo=100.0)
        self.papel.update_leverage(2, "ETH")
        self.papel.update_leverage(2, "SOL")

    def test_dos_aperturas_que_juntas_superan_el_margen(self):
        self.papel.order("ETH", True, 0.03, 4100.0, IOC)       # 120 $ a 2x = 60 $ de margen: cabe
        self.assertNotIn("margen_excedido", self.papel.d)
        self.papel.order("SOL", True, 0.5, 210.0, IOC)         # 100 $ a 2x = 50 $; solo quedan ~40 $
        self.assertIn("SOL", self.papel.d["posiciones"])       # no se rechaza: el simulado sigue operando igual
        self.assertEqual(self.papel.d["margen_excedido_n"], 1)
        rec = self.papel.d["margen_excedido"][-1]
        self.assertEqual(rec["moneda"], "SOL")
        self.assertGreater(rec["margen_necesario"], rec["margen_libre"])
        self.assertIn("margen insuficiente en real", self.papel.d["fills"][-1]["nota"])

    def test_cerrar_no_pide_margen(self):
        self.papel.order("ETH", True, 0.045, 4100.0, IOC)      # usa 90 de los 100 $
        self.papel.order("ETH", False, 0.045, 3900.0, IOC)     # cerrar (sin reduce_only) no es una apertura
        self.assertNotIn("margen_excedido", self.papel.d)
