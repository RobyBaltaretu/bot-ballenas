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
        # F2-03: el IC remuestrea días; cada copia de las cuatro señales, un día distinto.
        sen = [dict(s, ts=1_700_000_000 + i // 4 * 86400) for i, s in enumerate(SENALES * 10)]
        a = ref.comparar(sen, POLITICA)["referencias"]["todas_validas"]["ic95_exceso_medio"]
        b = ref.comparar(sen, POLITICA)["referencias"]["todas_validas"]["ic95_exceso_medio"]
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



def _reg(modulo, abrir, r, tipo="sombra", ts=100):
    return {"tipo": tipo, "modulo": modulo, "resultado_r": r, "ts": ts,
            "cerebro": {"abrir": abrir, "prediccion": 0.1 if abrir else -0.1, "abstencion": False}}


class AceptadasRechazadas(unittest.TestCase):
    """P02-T04: una diferencia bruta que solo viene de la mezcla de estrategias (paradoja de Simpson) desaparece en
    la comparación homogénea; lo que no se puede emparejar se cuenta."""
    REGS = ([_reg("A", True, 2.0)] + [_reg("A", False, 2.0)] * 9 + [_reg("B", True, 0.0)] * 9 + [_reg("B", False, 0.0)]
            + [_reg("A", True, 5.0, tipo="real")]                 # otra ejecución: fuera
            + [_reg("C", False, 1.0)]                             # estrategia sin pareja: fuera
            + [_reg("A", False, 9.0, ts=999)]                     # fuera de la ventana común
            + [dict(_reg("A", True, 9.0), cerebro={"abrir": True, "prediccion": None})])   # sin juicio: fuera

    def test_bruta_reproduce_la_mezcla_y_homogenea_la_corrige(self):
        out = ref.comparar_cerebro(self.REGS)
        self.assertEqual(out["bruta"]["aceptadas"]["n"], 11)
        self.assertLess(out["bruta"]["diferencia"], -1.0)
        h = out["homogenea"]
        self.assertEqual(h["diferencia"], 0.0)
        self.assertEqual(h["excluidas"], {"ejecucion_distinta": 1, "fuera_de_ventana_comun": 1, "estrategia_sin_pareja": 1})
        self.assertEqual(h["n"], 20)
        self.assertEqual(sorted(h["estratos"]), ["A", "B"])

    def test_sin_pareja_no_se_fuerza(self):
        out = ref.comparar_cerebro([_reg("A", True, 1.0), _reg("B", False, -1.0)])
        self.assertIsNone(out["homogenea"]["diferencia"])
        self.assertIsNone(out["homogenea"]["ic95"])
        self.assertIn("no causalidad", out["nota"])

    def test_reproduce_la_cifra_del_probador(self):
        from aprendizaje import Memoria
        from tests.comunes import config
        c = config()
        m = Memoria(None, c["aprendizaje"], c["salida"], (0, 0, 0))
        m.datos["registros"] = [dict(r, lado="L", moneda="ETH", rasgos={}) for r in self.REGS]
        p = m.probador()["cerebro"]
        b = ref.comparar_cerebro(self.REGS)["bruta"]
        self.assertEqual((p["aceptadas"]["n"], p["rechazadas"]["n"]), (b["aceptadas"]["n"], b["rechazadas"]["n"]))
        self.assertAlmostEqual(p["aceptadas"]["r_medio"] - p["rechazadas"]["r_medio"], b["diferencia"], places=2)



class Concentracion(unittest.TestCase):
    """P02-T05: una ganancia que depende de una sola operación tiene que verse."""
    FILAS = ([{"r_neto": 10.0, "lado": "L", "moneda": "SOL", "estrategia": "a", "regimen_btc_alcista": True,
               "cerrada_ts": 1_795_000_000}]
             + [{"r_neto": -1.0, "lado": "S", "moneda": "ETH", "estrategia": "b", "regimen_btc_alcista": None,
                 "cerrada_ts": 1_795_000_000 + 40 * 86400}] * 9
             + [{"r_neto": None, "lado": "L"}])

    def test_una_sola_operacion_explica_la_ganancia(self):
        c = ref.concentracion(self.FILAS)
        self.assertEqual((c["n"], c["sin_valor"], c["total"]), (10, 1, 1.0))
        self.assertEqual(c["mejores"][1], 10.0)
        self.assertEqual(c["total_sin_mejores"][1], -9.0)
        self.assertEqual(c["total_sin_mejores"][5], -5.0)
        self.assertTrue(c["depende_de_una"])
        # |10| y nueve |−1|: cuotas 10/19 y 1/19 -> HHI = (100 + 9) / 361
        self.assertAlmostEqual(c["herfindahl"], round(109 / 361, 4))
        self.assertAlmostEqual(c["n_efectivo"], round(361 / 109, 2))
        self.assertEqual(c["por_lado"]["L"], {"n": 1, "total": 10.0, "medio": 10.0})
        self.assertEqual(c["por_regimen"]["desconocido"]["n"], 9)
        self.assertEqual(sorted(c["por_mes"]), ["2026-11", "2026-12"])

    def test_resultado_repartido_no_depende_de_una(self):
        c = ref.concentracion([{"r_neto": 1.0, "cerrada_ts": 1} for _ in range(10)])
        self.assertFalse(c["depende_de_una"])
        self.assertAlmostEqual(c["n_efectivo"], 10.0)



class UpliftCerebro(unittest.TestCase):
    """P07-T03: valor económico incremental emparejado frente a operar todas."""

    def test_cifras_conocidas(self):
        s = [{"r": 2.0, "abrir": True, "prediccion": 0.5, "riesgo_usd": 10.0},
             {"r": -1.0, "abrir": False, "prediccion": -0.3, "riesgo_usd": 10.0},
             {"r": 1.0, "abrir": False, "prediccion": -0.1, "riesgo_usd": 10.0},
             {"r": -1.0, "abrir": True, "prediccion": 0.2, "riesgo_usd": 10.0},
             {"r": None, "abrir": True}]
        u = ref.uplift_cerebro(s, bandas=2)
        self.assertEqual((u["n"], u["fuera"]), (4, 1))
        self.assertEqual(u["r_incremental_total"], 0.0)          # evita −1 pero se pierde +1
        self.assertEqual(u["usd_incremental_total"], 0.0)
        self.assertEqual(u["cobertura"], 0.5)
        self.assertEqual((u["falsos_positivos"], u["falsos_negativos"]), (1, 1))
        self.assertEqual([c["n"] for c in u["calibracion"]], [2, 2])

    def test_un_filtro_que_quita_lo_bueno_tiene_uplift_negativo(self):
        s = [{"r": 1.0, "abrir": False, "prediccion": -0.1, "ts": 1_700_000_000 + i * 86400} for i in range(30)] + \
            [{"r": -0.2, "abrir": True, "prediccion": 0.1, "ts": 1_700_000_000 + i * 86400} for i in range(30)]
        u = ref.uplift_cerebro(s)
        self.assertLess(u["r_incremental_medio"], 0)
        self.assertLess(u["ic95_r_incremental_medio"][1], 0)


if __name__ == "__main__":
    unittest.main()
