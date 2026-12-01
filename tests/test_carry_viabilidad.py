"""P06-T05: ¿compensa el carry con 200–230 USD? Dólares netos al mes y coste humano, con criterio explícito."""
import unittest

from carry import logica as lg


class Viabilidad(unittest.TestCase):
    def test_con_los_fundings_observados_pierde(self):
        for capital in (200.0, 232.0):
            for funding in (0.29, 7.56, 20.0):                       # rango de la auditoría y el umbral viejo
                v = lg.viabilidad(capital, funding)
                self.assertFalse(v["compensa"])
                self.assertLess(v["neto_central_usd_mes"], 0)

    def test_monotonia_en_funding_y_capital(self):
        self.assertLess(lg.viabilidad(232, 50)["neto_central_usd_mes"], lg.viabilidad(232, 150)["neto_central_usd_mes"])
        self.assertLess(lg.viabilidad(200, 150)["neto_central_usd_mes"], lg.viabilidad(2000, 150)["neto_central_usd_mes"])

    def test_criterio_explicito_con_el_coste_humano(self):
        sin_coste = {"valor_hora_usd": 0.0}
        self.assertTrue(lg.viabilidad(232, 200, v=sin_coste)["compensa"])     # positivo y sin coste humano: compensa
        self.assertFalse(lg.viabilidad(232, 200)["compensa"])                 # con 20 $/mes de coste humano: no
        self.assertIn("coste humano", lg.viabilidad(232, 200)["motivo"])
        self.assertFalse(lg.viabilidad(232, 30, v=sin_coste)["compensa"])     # adverso negativo: no compensa

    def test_capital_minimo_para_compensar_a_124_por_ciento(self):
        v = lg.viabilidad(232, 124.1)
        self.assertGreater(v["neto_central_usd_mes"], 0)
        necesario = 232 * v["coste_humano_usd_mes"] / v["neto_central_usd_mes"]
        self.assertGreater(necesario, 1000)                              # hace falta > 1.000 USD solo para empatar
        self.assertTrue(lg.viabilidad(necesario * 1.05, 124.1)["compensa"])


if __name__ == "__main__":
    unittest.main()
