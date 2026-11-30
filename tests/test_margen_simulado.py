"""CP-M13 (auditoría 26/11/2026) tal como se aprobó (RA-10, 30/11/2026): si el margen libre no alcanza, la cuenta simulada
redimensiona la apertura a lo que cabe (lo que Hyperliquid aceptaría). Solo actúa cuando en real la orden sería
imposible: lo que cabe entra entero y cerrar no pide margen. Si no cabe ni la orden mínima, se rechaza como en
Hyperliquid (decisión de Roberto, 30/11/2026)."""
import os

from tests.comunes import ConCarpeta, MercadoFalso, nuevo_papel

IOC = {"limit": {"tif": "Ioc"}}
GTC = {"limit": {"tif": "Gtc"}}


class MargenSimulado(ConCarpeta):
    def setUp(self):
        super().setUp()
        self.m = MercadoFalso()
        self.papel, _ = nuevo_papel(self.dir, self.m, saldo=100.0)
        for moneda in ("ETH", "SOL", "BTC"):
            self.papel.update_leverage(2, moneda)

    def libre(self):
        return self.papel._margen_libre()[1]

    def test_contador_desde_el_principio(self):
        self.assertEqual(self.papel.d["margen_excedido_n"], 0)              # antes salía None hasta el primer caso

    def test_lo_que_cabe_entra_entero(self):
        self.papel.order("ETH", True, 0.03, 4100.0, IOC)                    # 120 $ a 2x = 60 $ de margen: cabe
        self.assertAlmostEqual(self.papel.d["posiciones"]["ETH"]["szi"], 0.03)
        self.assertEqual(self.papel.d["margen_excedido_n"], 0)
        self.assertNotIn("margen_excedido", self.papel.d)

    def test_dos_grandes_abiertas_y_la_tercera_entra_redimensionada(self):
        self.papel.order("ETH", True, 0.01, 4100.0, IOC)                    # 40 $ → 20 $ de margen
        self.papel.order("BTC", True, 0.0006, 101000.0, IOC)                # 60 $ → 30 $ de margen
        self.assertEqual(self.papel.d["margen_excedido_n"], 0)              # las dos caben enteras
        libre = self.libre()                                                 # ≈ 50 $ libres
        self.papel.order("SOL", True, 0.6, 210.0, IOC)                      # 120 $ → 60 $: no cabe entera
        sol = self.papel.d["posiciones"]["SOL"]["szi"]
        self.assertGreater(sol, 0)                                           # entra: no se bloquea
        self.assertLess(sol, 0.6)                                            # pero redimensionada
        self.assertLessEqual(sol * 200.0 / 2, libre + 1e-6)                  # cabe en el margen libre (con la comisión)
        self.assertGreaterEqual(self.libre(), -1e-6)
        self.assertEqual(self.papel.d["margen_excedido_n"], 1)
        rec = self.papel.d["margen_excedido"][-1]
        self.assertEqual((rec["moneda"], rec["accion"], rec["sz_pedido"]), ("SOL", "redimensionada", 0.6))
        self.assertAlmostEqual(rec["sz_ejecutado"], sol)
        self.assertIn("redimensionada", self.papel.d["fills"][-1]["nota"])

    def test_la_respuesta_dice_lo_que_entro(self):
        self.papel.order("ETH", True, 0.02, 4100.0, IOC)                    # 40 $ de margen
        r = self.papel.order("SOL", True, 0.8, 210.0, IOC)                  # 80 $ de margen; quedan ~60
        f = r["response"]["data"]["statuses"][0]["filled"]
        self.assertAlmostEqual(float(f["totalSz"]), self.papel.d["posiciones"]["SOL"]["szi"])
        self.assertLess(float(f["totalSz"]), 0.8)

    def test_gtc_recortada_no_deja_el_resto_en_el_libro(self):
        self.papel.order("ETH", True, 0.02, 4100.0, IOC)
        self.papel.order("SOL", True, 0.8, 210.0, GTC)                      # cruza: entra lo que cabe
        self.assertLess(self.papel.d["posiciones"]["SOL"]["szi"], 0.8)
        self.assertEqual([o for o in self.papel.d["ordenes"] if o["coin"] == "SOL"], [])

    def test_si_no_cabe_ni_la_minima_se_rechaza_como_hyperliquid(self):
        """Decisión de Roberto (30/11/2026): si no cabe ni la orden mínima de 10 $, se rechaza como en real."""
        self.papel.order("ETH", True, 0.0495, 4100.0, IOC)                  # ≈ 99 $ de margen: casi todo
        efectivo = self.papel.d["efectivo"]
        fills = len(self.papel.d["fills"])
        r = self.papel.order("SOL", True, 0.1, 210.0, IOC, cloid="0x" + "1" * 32)   # 20 $ → 10 $ de margen; no cabe
        estado = r["response"]["data"]["statuses"][0]
        self.assertIn("Insufficient margin", estado.get("error", ""))
        self.assertNotIn("SOL", self.papel.d["posiciones"])                 # no entra nada
        self.assertEqual(len(self.papel.d["fills"]), fills)                 # ni fill ni comisión
        self.assertEqual(self.papel.d["efectivo"], efectivo)
        rec = self.papel.d["margen_excedido"][-1]
        self.assertEqual((rec["accion"], rec["sz_ejecutado"]), ("rechazada", 0.0))
        self.assertEqual(self.papel.d["margen_excedido_n"], 1)
        self.assertEqual(self.papel.query_order(cloid="0x" + "1" * 32)["order"]["status"], "rejected")

    def test_limite_en_reposo_sin_margen_se_cancela_por_margen(self):
        from tests.comunes import mover
        self.papel.order("SOL", True, 0.1, 195.0, GTC, cloid="0x" + "2" * 32)    # no cruza: queda en el libro
        self.papel.order("ETH", True, 0.0495, 4100.0, IOC)                  # luego se gasta casi todo el margen
        mover(self.papel, self.m, "SOL", 194.0)                             # el precio llega: se llenaría
        self.papel.procesar()
        self.assertNotIn("SOL", self.papel.d["posiciones"])
        self.assertEqual([o for o in self.papel.d["ordenes"] if o["coin"] == "SOL"], [])
        self.assertEqual(self.papel.query_order(cloid="0x" + "2" * 32)["order"]["status"], "marginCanceled")
        self.assertEqual(self.papel.d["margen_excedido"][-1]["accion"], "rechazada")

    def test_cerrar_no_pide_margen(self):
        self.papel.order("ETH", True, 0.045, 4100.0, IOC)                   # usa 90 de los 100 $
        self.papel.order("ETH", False, 0.045, 3900.0, IOC)                  # cerrar (sin reduce_only) no es una apertura
        self.assertNotIn("margen_excedido", self.papel.d)
        self.assertNotIn("ETH", self.papel.d["posiciones"])

    def test_el_contador_se_guarda(self):
        self.papel.order("ETH", True, 0.02, 4100.0, IOC)
        self.papel.order("SOL", True, 0.8, 210.0, IOC)
        import json
        with open(os.path.join(self.dir, "papel.json"), encoding="utf-8") as fh:
            self.assertEqual(json.load(fh)["margen_excedido_n"], 1)
