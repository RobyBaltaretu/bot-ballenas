"""F6-02: prerregistro de la próxima hipótesis candidata con la población de producción, PREPARADO y SIN REGISTRAR.

- El borrador vive en preregistro.BORRADORES: el laboratorio solo recorre HIPOTESIS, así que no se evalúa ni cuenta.
- Las hipótesis ya registradas no cambian (huellas y comprobaciones de siempre).
- Si Roberto lo registra, el laboratorio sabe juzgarlo con la población de producción (filtros + cartera del piloto,
  vacía en la fecha de registro) y con el criterio «IC inferior por días > 0 con costes al doble».
"""

import unittest
from unittest import mock

import laboratorio as lab
import preregistro as pr
from tests import comunes

DIA = 86400
REG = "2026-12-20T00:00:00Z"
REG_TS = 1_797_724_800          # 2026-12-20 00:00 UTC


class Borrador(unittest.TestCase):
    def test_el_borrador_no_esta_registrado(self):
        self.assertIn("ruptura_4h_produccion", pr.BORRADORES)
        self.assertNotIn("ruptura_4h_produccion", pr.HIPOTESIS)
        for d in pr.HIPOTESIS.values():
            self.assertNotEqual(d.get("poblacion"), "produccion")
        self.assertEqual(lab.hipotesis_produccion("ruptura_4h", "1"), [])

    def test_las_hipotesis_registradas_no_cambian(self):
        huellas = {k: pr.huella(d) for k, d in pr.HIPOTESIS.items()}
        self.assertEqual(huellas, {"fuerza_4h": "4836e293b617", "carry_realista": "0cd29314870d",
                                   "ruptura_4h_regimen": "5271f5bf4aff"})

    def test_definicion_para_registrar(self):
        antes = dict(pr.BORRADORES["ruptura_4h_produccion"])
        d = pr.definicion_para_registrar("ruptura_4h_produccion", REG)
        self.assertEqual(d["registro"], REG)
        self.assertEqual(d["correccion"], len(pr.HIPOTESIS) + 1)
        self.assertEqual(pr.registro_ts(d), REG_TS)
        self.assertEqual(d["poblacion"], "produccion")
        self.assertEqual(d["criterio"], "ic_dias_costes_x2")
        self.assertEqual(pr.BORRADORES["ruptura_4h_produccion"], antes, "no modifica el borrador")
        self.assertNotIn("ruptura_4h_produccion", pr.HIPOTESIS, "no registra nada")
        self.assertEqual(pr.definicion_para_registrar("ruptura_4h_produccion", REG, 5)["correccion"], 5)
        with self.assertRaises(ValueError):
            pr.definicion_para_registrar("ruptura_4h_produccion", "mañana")

    def test_el_laboratorio_no_evalua_borradores(self):
        with mock.patch.object(pr, "cargar_estado", return_value={"hipotesis": {}}), \
                mock.patch.object(pr, "guardar_estado"):
            out = lab.evaluar_preregistro({}, {}, {"4h": [], "1h": []}, comunes.config())
        self.assertEqual(set(out), set(pr.HIPOTESIS))


def muestra(r, n=30, dias=20):
    return [{"t": REG_TS + (i % dias) * DIA + i * 60, "cierre_ts": REG_TS + (i % dias) * DIA + 3600 + i * 60,
             "r": r(i), "moneda": f"M{i}", "lado": "L"} for i in range(n)]


class Juicio(unittest.TestCase):
    def test_sin_criterio_las_tres_reglas_de_siempre(self):
        v = pr.juzgar(muestra(lambda i: 0.5 + (i % 3) * 0.1), [0.4] * 30, 3)
        self.assertEqual(len(v["comprobaciones"]), 3)

    def test_criterio_ic_rechaza_si_con_costes_x2_no_es_positivo(self):
        m = muestra(lambda i: 0.6 if i % 2 else -0.2)
        # Media y t por días aprueban; con costes al doble la media sigue > 0 pero el IC inferior no.
        estres = [0.9 if i % 2 else -0.85 for i in range(30)]
        v = pr.juzgar(m, estres, 4, "ic_dias_costes_x2")
        self.assertEqual(len(v["comprobaciones"]), 4)
        ic = v["comprobaciones"][-1]
        self.assertIn("IC inferior", ic["regla"])
        self.assertFalse(ic["cumple"])
        self.assertEqual(v["estado"], "rechazada")

    def test_criterio_ic_aprueba_una_ventaja_clara(self):
        m = muestra(lambda i: 0.8 + (i % 5) * 0.05)
        v = pr.juzgar(m, [t["r"] - 0.1 for t in m], 4, "ic_dias_costes_x2")
        self.assertTrue(all(c["cumple"] for c in v["comprobaciones"]), v["comprobaciones"])
        self.assertEqual(v["estado"], "confirmada")

    def test_evaluar_pasa_el_criterio_de_la_definicion(self):
        d = pr.definicion_para_registrar("ruptura_4h_produccion", REG)
        m = muestra(lambda i: 0.6 if i % 2 else -0.2)
        with mock.patch.dict(pr.HIPOTESIS, {"ruptura_4h_produccion": d}):
            r = pr.evaluar("ruptura_4h_produccion", m, REG_TS + 60 * DIA,
                           lambda ms: [0.9 if i % 2 else -0.85 for i in range(len(ms))], {"hipotesis": {}})
        self.assertEqual(len(r["comprobaciones"]), 4)


class PoblacionProduccion(unittest.TestCase):
    def test_solo_desde_el_registro_y_con_la_cartera_del_piloto(self):
        d = pr.definicion_para_registrar("ruptura_4h_produccion", REG)
        c = comunes.config()
        antes = [{"t": REG_TS - DIA, "cierre_ts": REG_TS + DIA, "r": 1.0, "moneda": "BTC", "lado": "L"}]
        # Cinco a la vez en monedas distintas: el piloto tiene menos huecos y no las toma todas.
        despues = [{"t": REG_TS + 3600, "cierre_ts": REG_TS + 5 * 3600, "r": 0.5, "moneda": m, "lado": "L"}
                   for m in ("ETH", "SOL", "HYPE", "ZEC", "XRP")]
        llamadas = {}

        def falso(nombre, params, salida, ms, fees, umbrales, filtro, filtro_universo=None):
            llamadas.update(nombre=nombre, params=params, filtro=filtro)
            return antes + despues

        with mock.patch.object(lab, "operaciones_filtradas", side_effect=falso):
            ops = lab.operaciones_prereg_produccion("ruptura", "ruptura_4h", d, [], c, {}, lambda p: {})
        self.assertEqual(llamadas["params"], d["params"])
        self.assertIsInstance(llamadas["filtro"], lab.FiltroProduccion)
        self.assertTrue(all(t["t"] >= REG_TS for t in ops), "lo anterior al registro no cuenta")
        huecos = lab.limites_piloto(c)["max_posiciones_abiertas"]
        self.assertEqual(len(ops), min(huecos, lab.limites_piloto(c)["max_mismo_lado"], 5))
        self.assertLess(len(ops), 5)

    def test_evaluar_usa_la_poblacion_de_produccion(self):
        d = pr.definicion_para_registrar("ruptura_4h_produccion", REG)
        prod = muestra(lambda i: 0.3)
        with mock.patch.dict(pr.HIPOTESIS, {"ruptura_4h_produccion": d}), \
                mock.patch.object(pr, "cargar_estado", return_value={"hipotesis": {}}), \
                mock.patch.object(pr, "guardar_estado"), \
                mock.patch.object(pr, "evaluar", wraps=pr.evaluar) as ev:
            self.assertEqual(lab.hipotesis_produccion("ruptura_4h", "1"), [("ruptura_4h_produccion", d)])
            lab.evaluar_preregistro({"ruptura_4h": ("1", [(d["params"], muestra(lambda i: -1.0))])}, {},
                                    {"4h": [], "1h": []}, comunes.config(), {"ruptura_4h_produccion": prod})
            usados = {llam.args[0]: llam.args[1] for llam in ev.call_args_list}
        self.assertIs(usados["ruptura_4h_produccion"], prod, "no usa las operaciones sin filtrar del módulo")
        with mock.patch.dict(pr.HIPOTESIS, {"ruptura_4h_produccion": d}), \
                mock.patch.object(pr, "cargar_estado", return_value={"hipotesis": {}}), \
                mock.patch.object(pr, "guardar_estado"):
            out = lab.evaluar_preregistro({}, {}, {"4h": [], "1h": []}, comunes.config(), {})
        self.assertEqual(out["ruptura_4h_produccion"]["estado"], "no_evaluable")


if __name__ == "__main__":
    unittest.main()
