"""P04-T01: universo point-in-time. Una moneda que hoy es la de más volumen no puede aparecer en fechas en las que
aún no existía; sin datos no hay universo; la cobertura (primera entrada, ausencias, huella) se publica."""
import unittest

import validacion as vd

DIA = 86400


def serie(desde_dia, hasta_dia, vol):
    return [(d * DIA, vol) for d in range(desde_dia, hasta_dia)]


class UniversoPIT(unittest.TestCase):
    def setUp(self):
        # NUEVA nace el día 50 y desde entonces mueve 100 veces más que las demás (hoy sería la primera del ranking).
        self.vols = {"BTC": serie(0, 100, 10.0), "ETH": serie(0, 100, 5.0), "NUEVA": serie(50, 100, 1000.0),
                     "PEQUE": serie(0, 100, 0.1)}
        self.esta = vd.universo_en_el_tiempo(self.vols, n_monedas=2, ventana_seg=10 * DIA)

    def test_una_moneda_futura_no_aparece_en_el_pasado(self):
        for dia in range(0, 51):
            self.assertFalse(self.esta("NUEVA", dia * DIA + 1), dia)
        self.assertTrue(self.esta("NUEVA", 52 * DIA))
        self.assertTrue(self.esta("BTC", 20 * DIA))
        self.assertFalse(self.esta("ETH", 60 * DIA))        # la desplaza NUEVA cuando ya existe

    def test_sin_datos_no_hay_universo(self):
        for vacio in ({}, {"BTC": []}):
            f = vd.universo_en_el_tiempo(vacio, 5)
            self.assertFalse(f("BTC", 10 * DIA))

    def test_generadores_dan_el_mismo_universo_y_cobertura(self):
        generadores = {m: (vela for vela in serie) for m, serie in self.vols.items()}
        con_generadores = vd.universo_en_el_tiempo(generadores, 2, 10 * DIA)
        for moneda in self.vols:
            for dia in range(101):
                self.assertEqual(self.esta(moneda, dia * DIA), con_generadores(moneda, dia * DIA))
        self.assertEqual(vd.cobertura_universo(self.esta, list(self.vols)),
                         vd.cobertura_universo(con_generadores, list(self.vols)))

    def test_cobertura_publicada_y_reproducible(self):
        cob = vd.cobertura_universo(self.esta, list(self.vols))
        self.assertEqual(cob["version"], vd.VERSION_UNIVERSO)
        self.assertGreaterEqual(cob["primera_entrada"]["NUEVA"], 50 * DIA)
        self.assertEqual(cob["nunca"], ["PEQUE"])
        self.assertEqual((cob["tamano_min"] <= 2, cob["tamano_max"]), (True, 2))
        otra = vd.cobertura_universo(vd.universo_en_el_tiempo(self.vols, 2, 10 * DIA), list(self.vols))
        self.assertEqual(cob["huella"], otra["huella"])
        cambiado = dict(self.vols, NUEVA=serie(40, 100, 1000.0))
        self.assertNotEqual(cob["huella"],
                            vd.cobertura_universo(vd.universo_en_el_tiempo(cambiado, 2, 10 * DIA), list(self.vols))["huella"])
        self.assertIn("supervivencia", cob["aviso"])


if __name__ == "__main__":
    unittest.main()
