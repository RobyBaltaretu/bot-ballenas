"""CP-M03 (auditoría 26/11/2026): los stops del simulador ven las mechas de las velas de 1 min, como los objetivos
(MODELO 5). Antes solo miraban la marca en el instante de procesar(): una mecha que cruzaba el stop y volvía entre dos
comprobaciones lo dejaba sin saltar (optimista)."""
import time
import unittest

import papel
from tests.comunes import ConCarpeta, nuevo_papel
from tests.test_arreglos_estudio import DiferencialAbierto

SL = {"trigger": {"triggerPx": 3900.0, "isMarket": True, "tpsl": "sl"}}


class StopPorMecha(ConCarpeta):
    def setUp(self):
        super().setUp()
        self.m = DiferencialAbierto()
        self.papel, _ = nuevo_papel(self.dir, self.m)
        self.papel.order("ETH", True, 0.5, 4100.0, {"limit": {"tif": "Ioc"}})   # largo a ~4000
        self.siguiente = (int(time.time() * 1000) // 60_000 + 1) * 60_000

    def test_mecha_que_cruza_el_stop_y_vuelve_cierra(self):
        self.papel.order("ETH", False, 0.5, 3500.0, SL, reduce_only=True)
        self.m.velas = [{"t": self.siguiente, "o": "3995.0", "l": "3890.0", "h": "4001.0"}]   # bajó a 3890 y volvió
        self.papel.procesar()                                    # el precio de ahora sigue en 4000
        self.assertNotIn("ETH", self.papel.d["posiciones"])
        fill = self.papel.d["fills"][-1]
        self.assertAlmostEqual(float(fill["px"]), 3900.0 * (1 - papel.DESL_STOP_MECHA))    # al disparo, algo peor
        self.assertTrue(fill["crossed"])                         # comisión tomadora

    def test_hueco_se_llena_a_la_apertura(self):
        self.papel.order("ETH", False, 0.5, 3500.0, SL, reduce_only=True)
        self.m.velas = [{"t": self.siguiente, "o": "3850.0", "l": "3840.0", "h": "3990.0"}]   # abrió ya por debajo
        self.papel.procesar()
        self.assertAlmostEqual(float(self.papel.d["fills"][-1]["px"]), 3850.0 * (1 - papel.DESL_STOP_MECHA))

    def test_misma_regla_que_un_objetivo(self):
        # Una mecha del mismo tamaño hacia arriba llena el objetivo (regla de siempre) y hacia abajo salta el stop.
        self.papel.order("ETH", False, 0.5, 4100.0, {"limit": {"tif": "Gtc"}}, reduce_only=True)
        self.m.velas = [{"t": self.siguiente, "o": "4005.0", "l": "3995.0", "h": "4110.0"}]
        self.papel.procesar()
        self.assertNotIn("ETH", self.papel.d["posiciones"])

    def test_sin_mecha_no_salta_y_la_vela_anterior_a_la_orden_no_cuenta(self):
        self.papel.order("ETH", False, 0.5, 3500.0, SL, reduce_only=True)
        actual = self.siguiente - 60_000
        self.m.velas = [{"t": actual, "o": "3995.0", "l": "3800.0", "h": "4001.0"},          # empezó antes
                        {"t": self.siguiente, "o": "3995.0", "l": "3950.0", "h": "4001.0"}]
        self.papel.procesar()
        self.assertIn("ETH", self.papel.d["posiciones"])
        self.assertEqual(self.papel.d["ordenes"][0]["visto_ms"], self.siguiente)            # ya revisado hasta ahí

    def test_modelo_5(self):
        self.assertGreaterEqual(papel.MODELO, 5)                         # 6 desde RA-10 (30/11/2026)


if __name__ == "__main__":
    unittest.main()
