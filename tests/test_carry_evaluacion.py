"""P06-T01: cada evaluación del carry acaba en oportunidad o en un rechazo con código; «sin oportunidad» y «datos
inválidos» se distinguen; cero entradas también deja evidencia. Sin bajar umbrales y sin red."""
import unittest

from carry import logica as lg

ALTO = [0.005] * 48          # 0,005 %/h ≈ 43,8 %/año, siempre positivo
BAJO = [0.0005] * 48         # ≈ 4,4 %/año


class EvaluacionCarry(unittest.TestCase):
    def test_cada_caso_tiene_su_codigo_y_categoria(self):
        c = lg.cfg()
        casos = {
            "OPORTUNIDAD": lg.evaluar_moneda("A", ALTO, 0.1, c),
            "FUNDING_BAJO": lg.evaluar_moneda("B", BAJO, 0.1, c),
            "FUNDING_INESTABLE": lg.evaluar_moneda("C", [0.02, -0.01] * 24, 0.1, c),
            "BASE_FUERA": lg.evaluar_moneda("D", ALTO, 1.4, c),
            "SIN_DATOS_FUNDING": lg.evaluar_moneda("E", [0.01] * 5, 0.1, c),
            "SIN_DATOS_BASE": lg.evaluar_moneda("F", ALTO, None, c),
            "YA_ABIERTA": lg.evaluar_moneda("G", ALTO, 0.1, c, abierta=True),
        }
        for codigo, e in casos.items():
            with self.subTest(codigo=codigo):
                self.assertEqual(e["codigo"], codigo)
                self.assertEqual(e["categoria"], lg.CATEGORIA[codigo])
                self.assertEqual(sorted(e["costes_pct"]), ["perp_entrada", "perp_salida", "spot_entrada", "spot_salida"])
        self.assertEqual(casos["SIN_DATOS_BASE"]["categoria"], "datos_invalidos")
        self.assertEqual(casos["FUNDING_BAJO"]["categoria"], "sin_oportunidad")

    def test_cero_entradas_tambien_es_evidencia(self):
        terreno = {"A": {}, "B": {}, "E": {}}
        r = lg.oportunidades({"A": BAJO, "B": BAJO, "E": [0.01]}, {"A": 0.1, "B": 0.1, "E": 0.1}, terreno, lg.cfg())
        self.assertEqual(r["entrar"], [])
        self.assertEqual(r["resumen"]["por_categoria"], {"sin_oportunidad": 2, "datos_invalidos": 1})
        self.assertEqual(len(r["evaluaciones"]), 3)

    def test_la_estructurada_coincide_con_la_decision_y_no_baja_umbrales(self):
        c = lg.cfg()
        self.assertEqual(c["funding_min_anual_pct"], 20.0)
        terreno = {"A": {}, "B": {}}
        r = lg.oportunidades({"A": ALTO, "B": BAJO}, {"A": 0.1, "B": 0.1}, terreno, c)
        entra = {x["coin"] for x in r["entrar"]}
        self.assertEqual(entra, {e["coin"] for e in r["evaluaciones"] if e["codigo"] == "OPORTUNIDAD"})


if __name__ == "__main__":
    unittest.main()
