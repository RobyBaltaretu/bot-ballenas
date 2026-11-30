"""P06-T01: cada evaluación del carry acaba en oportunidad o en un rechazo con código; «sin oportunidad» y «datos
inválidos» se distinguen; cero entradas también deja evidencia. Sin bajar umbrales y sin red."""
import unittest

from carry import logica as lg

ALTO = [0.02] * 48           # 0,02 %/h ≈ 175 %/año, siempre positivo (pasa el criterio neto adverso)
MEDIO = [0.005] * 48         # ≈ 43,8 %/año: pasaba el umbral de 20 %/año pero no el neto adverso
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



class CriterioNeto(unittest.TestCase):
    """P06-T03: el criterio neto adverso solo AÑADE exigencia: nunca deja entrar algo que antes no entraba."""

    def test_cifras_del_criterio(self):
        c = lg.cfg()
        self.assertAlmostEqual(lg.coste_ida_vuelta_pct(c), 0.31)
        # 0,31 × 2 + 0,3 de base adversa + 0,1 de margen = 1,02 % en 72 h -> ≈ 124 %/año
        self.assertAlmostEqual(lg.funding_minimo_neto_anual_pct(c), 1.02 / 72 * 8760, places=6)
        self.assertLess(lg.neto_esperado_pct(20 / 8760, c), 0)          # el viejo umbral de 20 %/año pierde
        self.assertGreater(lg.neto_esperado_pct(200 / 8760, c), 0)

    def test_lo_que_solo_pasaba_el_umbral_viejo_ya_no_entra(self):
        e = lg.evaluar_moneda("M", MEDIO, 0.1, lg.cfg())
        self.assertEqual(e["codigo"], "NETO_ADVERSO_NEGATIVO")
        self.assertEqual(e["categoria"], "sin_oportunidad")
        self.assertLess(e["neto_adverso_pct"], 0)

    def test_nunca_menos_exigente(self):
        import random
        rng = random.Random(7)
        viejo = lg.cfg(horizonte_neto_h=10**9)                             # sin criterio neto, en la práctica
        for _ in range(300):
            serie = [rng.uniform(-0.01, 0.05) for _ in range(48)]
            base = rng.uniform(-0.8, 0.8)
            ahora = lg.evaluar_moneda("X", serie, base, lg.cfg())["codigo"] == "OPORTUNIDAD"
            antes = lg.evaluar_moneda("X", serie, base, viejo)["codigo"] == "OPORTUNIDAD"
            self.assertTrue(antes or not ahora)                            # ahora ⊆ antes

    def test_criterio_prerregistrado(self):
        for k in ("id", "fecha", "regla", "por_que", "abandono"):
            self.assertTrue(lg.CRITERIO_NETO.get(k), k)


if __name__ == "__main__":
    unittest.main()
