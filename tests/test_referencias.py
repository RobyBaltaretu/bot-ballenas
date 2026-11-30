"""P02-T03: tres referencias sobre las mismas señales; fixtures con el exceso conocido de antemano."""
import unittest

import referencias as ref

# Cuatro señales con su R neto (misma salida y costes para todas). Política: opera la 1.ª y la 3.ª.
SENALES = [{"r": 2.0, "lado": "L", "regimen_btc_alcista": True, "id": 1},
           {"r": -1.0, "lado": "S", "regimen_btc_alcista": True, "id": 2},
           {"r": 1.0, "lado": "S", "regimen_btc_alcista": False, "id": 3},
           {"r": -1.0, "lado": "L", "regimen_btc_alcista": None, "id": 4}]
POLITICA = lambda s: s["id"] in (1, 3)   # noqa: E731


class Referencias(unittest.TestCase):
    def test_excesos_conocidos(self):
        out = ref.comparar(SENALES, POLITICA)
        self.assertEqual(out["politica"]["r_total"], 3.0)
        r = out["referencias"]
        self.assertEqual(r["no_operar"]["r_total"], 0.0)
        self.assertEqual(r["no_operar"]["exceso_r_total"], 3.0)
        self.assertEqual(r["todas_validas"]["r_total"], 1.0)              # 2 − 1 + 1 − 1
        self.assertEqual(r["todas_validas"]["exceso_r_total"], 2.0)
        # Regla simple: a favor del régimen -> 1 (L, alcista) y 3 (S, bajista); la 4 (régimen desconocido) no entra.
        self.assertEqual(r["regla_simple"]["n"], 2)
        self.assertEqual(r["regla_simple"]["exceso_r_total"], 0.0)       # la política no mejora la regla simple
        self.assertEqual(r["todas_validas"]["exceso_r_medio"], 0.5)

    def test_caida_maxima(self):
        self.assertEqual(ref.caida_maxima([1, -2, 1, -3, 5]), 4.0)
        out = ref.comparar(SENALES, POLITICA)
        self.assertEqual(out["referencias"]["todas_validas"]["caida_max_r"], 1.0)
        self.assertEqual(out["politica"]["caida_max_r"], 0.0)

    def test_ic_reproducible_y_contiene_la_media(self):
        a = ref.comparar(SENALES * 10, POLITICA)["referencias"]["todas_validas"]["ic95_exceso_medio"]
        b = ref.comparar(SENALES * 10, POLITICA)["referencias"]["todas_validas"]["ic95_exceso_medio"]
        self.assertEqual(a, b)
        self.assertLessEqual(a[0], 0.5)
        self.assertGreaterEqual(a[1], 0.5)
        self.assertIsNone(ref.comparar(SENALES[:1], POLITICA)["referencias"]["no_operar"]["ic95_exceso_medio"])

    def test_senales_sin_resultado_se_cuentan_y_no_se_inventan(self):
        out = ref.comparar(SENALES + [{"r": None, "lado": "L", "id": 9}], POLITICA)
        self.assertEqual(out["n_senales"], 4)
        self.assertEqual(out["sin_resultado"], 1)

    def test_desde_la_memoria(self):
        regs = [{"tipo": "real", "resultado_r": 1.0, "lado": "L", "rasgos": {"btc_alcista": True}, "ts": 1,
                 "cerebro": {"abrir": True}},
                {"tipo": "sombra", "resultado_r": -0.5, "lado": "L", "rasgos": {}, "ts": 2, "cerebro": {"abrir": False}},
                {"tipo": "aspirante", "resultado_r": 9.0, "ts": 3}]
        s = ref.senales_de_memoria(regs)
        self.assertEqual(len(s), 2)
        out = ref.comparar(s, lambda x: x["operada"])
        self.assertEqual(out["referencias"]["todas_validas"]["exceso_r_total"], 0.5)


if __name__ == "__main__":
    unittest.main()
