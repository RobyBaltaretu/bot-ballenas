"""F2-05 (A1-Q-010, A3-U-024; decisión de Roberto del 12/12: «llevar el criterio neto al laboratorio»). El laboratorio
validaba otra regla (funding ≥ 20 %/año, sin tiempo máximo) que la que opera la cuenta ficticia del carry (además,
neto adverso a 72 h > 0, ≈ 124 %/año, y salida a 14 días), y anualizaba sobre los días invertidos. Ahora mide la regla
operada con su rentabilidad por día de calendario, el veredicto la usa y el panel enseña el listón que abre la puerta."""
import json
import os
import unittest

import laboratorio as lab
import panel
import veredicto
from carry import logica
from senales import SerieFunding
from tests import comunes
from tests import test_carry_motor as tcm

H4 = 4 * 3600_000


def mercado(tasa_por_hora, n=3000):
    velas = [{"t": k * H4, "o": 100, "h": 101, "l": 99, "c": 100.0, "v": 10} for k in range(n)]
    fund = SerieFunding([{"time": k * 3600_000, "fundingRate": str(tasa_por_hora)} for k in range(n * 4)])
    return lab.Mercado("BTC", "4h", velas, fund)


def particion(m):
    t1 = m.ctx.t[-1]
    return {"pliegues": [(t1 * 0.2, t1 * 0.5), (t1 * 0.5, t1 * 0.8)], "holdout": (t1 * 0.8, t1)}


SPOT = {"BTC": [{"t": k * 2 * H4, "c": 100.0} for k in range(1500)]}


class ReglaOperada(unittest.TestCase):
    def setUp(self):
        lab.configurar_globales(comunes.config())

    def test_el_liston_es_el_neto_y_no_el_20(self):
        self.assertAlmostEqual(logica.funding_minimo_neto_anual_pct(), 124.1, places=1)
        m = mercado(0.0001)                                   # ≈ 87,6 %/año: pasa el 20 % pero no el neto
        ro = lab.carry_regla_operada([m], SPOT, particion(m), 0, {"BTC": 0})
        self.assertEqual(ro["fuera_de_muestra"]["n"], 0)
        self.assertGreater(ro["descartes_entrada"].get("neto adverso negativo", 0), 0)
        self.assertEqual(ro["criterio"]["funding_minimo_neto_anual_pct"], 124.1)
        self.assertEqual(ro["estado"], "no_evaluable")

    def test_con_funding_alto_entra_y_sale_a_los_14_dias(self):
        m = mercado(0.0002)                                   # ≈ 175 %/año: pasa el neto
        ro = lab.carry_regla_operada([m], SPOT, particion(m), 0, {"BTC": 0})
        fm = ro["fuera_de_muestra"]
        self.assertGreater(fm["n"], 0)
        self.assertEqual(set(fm["salidas"]), {"tiempo máximo"})
        self.assertTrue(all(14 <= x <= 15 for x in [fm["dias_invertidos"] / fm["n"]]))
        self.assertEqual(ro["coste_ida_vuelta_pct"], logica.coste_ida_vuelta_pct())

    def test_rentabilidad_por_calendario(self):
        ts = [{"r": 2.0, "dias": 10, "funding_pct": 2.3, "base_pct": 0, "peor_base_pct": 0}]
        st = lab.resumen_carry(ts, 100)
        self.assertEqual(st["rentab_anual_capital_pct"], 36.5)        # por día invertido: 1 % en 10 días
        self.assertEqual(st["rentab_anual_calendario_pct"], 3.65)     # por calendario: 1 % en 100 días
        self.assertEqual(lab.dias_calendario({"pliegues": [(0, 86400), (86400, 3 * 86400)],
                                              "holdout": (3 * 86400, 4 * 86400)}), (3.0, 1.0))

    def test_carry_realista_publica_las_dos_rentabilidades(self):
        m = mercado(0.0001)
        r = lab.carry_realista([m], SPOT, (0.00045, 0.00015), particion(m), 0, {"BTC": 0})
        for k in ("fuera_de_muestra", "holdout"):
            if r[k].get("n"):
                self.assertIn("rentab_anual_calendario_pct", r[k])


class Veredicto(unittest.TestCase):
    def lab(self, ro):
        return {"investigacion": {"carry_realista": {"holdout": {"rentab_anual_capital_pct": 40, "t": 9, "n": 99},
                                                     **({"regla_operada": ro} if ro is not None else {})}}}

    def test_juzga_la_regla_operada_por_calendario(self):
        ro = {"estado": "supera", "criterio": {"funding_minimo_neto_anual_pct": 124.1},
              "holdout": {"rentab_anual_calendario_pct": 4.0, "rentab_anual_capital_pct": 40.0, "t": 3.5, "n": 31}}
        c = veredicto._carry(self.lab(ro), True)
        self.assertTrue(c["aguanta"])
        self.assertEqual(c["rentab_anual_pct"], 4.0)                 # no los 40 %/año por día invertido
        self.assertEqual(c["liston_neto_anual_pct"], 124.1)

    def test_sin_la_regla_operada_no_se_juzga_con_la_otra(self):
        c = veredicto._carry(self.lab(None), True)
        self.assertFalse(c["medido"])
        self.assertFalse(c["aguanta"])
        self.assertIn("aún no mide la regla que se opera", c["aviso"])

    def test_resumen_lab_guarda_la_regla_operada(self):
        ro = {"estado": "no_supera", "holdout": {"n": 3}, "criterio": {"id": "carry-neto-v1"}}
        r = veredicto.resumen_lab(self.lab(ro))
        self.assertEqual(r["investigacion"]["carry_realista"]["regla_operada"]["estado"], "no_supera")


class Panel(unittest.TestCase):
    setUp, escribir, motor = tcm.CarryMotor.setUp, tcm.CarryMotor.escribir, tcm.CarryMotor.motor

    def test_el_motor_publica_el_liston_efectivo(self):
        m = self.motor()
        m.pasada()
        with open(os.path.join(self.raiz, "carry_estado.json"), encoding="utf-8") as fh:
            cr = json.load(fh)["criterios"]
        self.assertEqual(cr["funding_minimo_neto_anual_pct"], round(logica.funding_minimo_neto_anual_pct(m.c), 1))
        self.assertEqual(cr["criterio_neto"], logica.CRITERIO_NETO["id"])

    def test_el_panel_lleva_el_laboratorio_de_la_regla(self):
        ro = {"estado": "no_evaluable", "motivo": "0 ciclos", "criterio": {"funding_minimo_neto_anual_pct": 124.1},
              "fuera_de_muestra": {"n": 0}, "holdout": {"n": 0}}
        datos = {"carry_estado.json": {"ts": 1}, "panel_datos.json": {},
                 "estrategia_elegida.json": {"investigacion": {"carry_realista": {"regla_operada": ro}}}}
        orig = panel.leer_json
        panel.leer_json = lambda nombre, defecto=None: datos.get(nombre, defecto)
        try:
            d = panel.datos_carry()
        finally:
            panel.leer_json = orig
        self.assertEqual(d["laboratorio"]["estado"], "no_evaluable")
        self.assertEqual(d["laboratorio"]["criterio"]["funding_minimo_neto_anual_pct"], 124.1)


if __name__ == "__main__":
    unittest.main()
