"""F1-04 (A3-U-005, A3-U-006): el Taller vigila lo que dice vigilar. Ningún subsistema sin vigilar sale en verde."""

import json
import os
import unittest
from unittest import mock

import taller
from tests.test_taller import AHORA, Taller, sano


def load_tests(loader, tests, pattern):
    # Solo las pruebas propias (Vigila hereda de Taller y no debe volver a ejecutar las suyas).
    suite = unittest.TestSuite()
    for caso in (Vigila, PortadaConDatosViejos):
        suite.addTests(caso(n) for n in sorted(vars(caso)) if n.startswith("test_"))
    return suite


class Vigila(Taller):
    def poner(self, nombre, datos, edad=None):
        ruta = os.path.join(self.d, nombre)
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        with open(ruta, "w", encoding="utf-8") as fh:
            json.dump(datos, fh)

    def con_carry(self, **carry):
        s, b = sano()
        b["carry"].update(carry)
        self.escribir(sis=s, bot=b)

    # ---------------------------------------------------------------- carry
    def test_hilo_del_carry_parado_es_aviso_en_la_primera_revision(self):
        self.con_carry(vivo=False)
        r, c = self.rev()
        self.assertEqual(c["carry"]["estado"], "aviso")
        self.assertEqual(r["estado"], "aviso")
        self.assertIn("carry", r["trabajos"])

    def test_carry_sin_pasadas_en_tres_intervalos_es_aviso(self):
        self.con_carry(ts=AHORA - 3 * 600 - 1)
        _, c = self.rev()
        self.assertEqual(c["carry"]["estado"], "aviso")
        self.con_carry(ts=AHORA - 3 * 600 + 60)
        _, c = self.rev()
        self.assertEqual(c["carry"]["estado"], "ok")

    def test_carry_en_fallo_es_aviso(self):
        self.con_carry(estado="fallo", motivo="fallo en la pasada: ValueError")
        _, c = self.rev()
        self.assertEqual(c["carry"]["estado"], "aviso")

    def test_carry_sin_datos_no_es_verde(self):
        s, b = sano()
        del b["carry"]
        self.escribir(sis=s, bot=b)
        _, c = self.rev()
        self.assertEqual(c["carry"]["estado"], "desconocido")

    def test_carry_apagado_a_proposito_es_ok(self):
        self.con_carry(vivo=False)
        self.poner("config.json", {"carry": {"activa": False}})
        _, c = self.rev()
        self.assertEqual(c["carry"]["estado"], "ok")

    # ---------------------------------------------------------------- TMI
    def test_tmi_sin_escribir_es_aviso(self):
        self.escribir()
        self.poner("tmi_estado.json", {"ts": AHORA - 400, "estado": "activo"})
        r, c = self.rev()
        self.assertEqual(c["tmi"]["estado"], "aviso")
        self.assertEqual(r["estado"], "aviso")
        self.poner("tmi_estado.json", {"ts": AHORA - 30, "estado": "activo"})
        _, c = self.rev()
        self.assertEqual(c["tmi"]["estado"], "ok")

    def test_tmi_parado_sin_apagarlo_es_aviso_y_apagado_es_ok(self):
        self.escribir()
        self.poner("tmi_estado.json", {"ts": AHORA - 30, "estado": "parado", "motivo": "la cuenta agresiva está apagada"})
        _, c = self.rev()
        self.assertEqual(c["tmi"]["estado"], "aviso")
        self.poner("agresiva_config.json", {"tmi": {"activo": False}})
        _, c = self.rev()
        self.assertEqual(c["tmi"]["estado"], "ok")

    # ---------------------------------------------------------------- agresiva
    def test_agresiva_parada_es_aviso_salvo_apagada_en_su_config(self):
        self.escribir()
        self.poner("agresiva_estado.json", {"ts": AHORA - 30, "estado": "parado", "motivo": "el bot no está en modo simulado"})
        _, c = self.rev()
        self.assertEqual(c["agresiva"]["estado"], "aviso")
        self.poner("agresiva_config.json", {"activo": False})
        _, c = self.rev()
        self.assertEqual(c["agresiva"]["estado"], "ok")

    # ---------------------------------------------------------------- noticias e inteligencia
    def test_noticias_viejas_o_con_fuentes_en_error_son_aviso(self):
        self.escribir()
        nombre = os.path.join("registro", "noticias", "estado.json")
        self.poner(nombre, {"ts": AHORA - 60, "fuentes": {"a": {"nombre": "A", "estado": "ok"}}})
        _, c = self.rev()
        self.assertEqual(c["noticias"]["estado"], "ok")
        self.poner(nombre, {"ts": AHORA - 3 * 300 - 1, "fuentes": {}})
        _, c = self.rev()
        self.assertEqual(c["noticias"]["estado"], "aviso")
        self.poner(nombre, {"ts": AHORA - 60, "fuentes": {"a": {"nombre": "A", "estado": "error", "error": "x"}}})
        _, c = self.rev()
        self.assertEqual(c["noticias"]["estado"], "aviso")
        self.assertIn("A", c["noticias"]["resumen"])

    def test_inteligencia_sin_evaluar_en_tres_periodos_es_aviso(self):
        self.escribir()
        nombre = os.path.join("registro", "noticias", "evaluacion.json")
        self.poner(nombre, {"ts": AHORA - 3 * 1800 - 1})
        _, c = self.rev()
        self.assertEqual(c["inteligencia"]["estado"], "aviso")
        self.poner(nombre, {"ts": AHORA - 600})
        _, c = self.rev()
        self.assertEqual(c["inteligencia"]["estado"], "ok")

    # ---------------------------------------------------------------- liga
    def test_liga_con_bloqueadas_o_caducadas_es_aviso(self):
        self.escribir()
        def part(estado):
            return {"version_activa": "x:v1", "versiones": {"x:v1": {"estado": estado}}}
        self.poner("liga_estado.json", {"participantes": {"a": part("SOMBRA")}, "ultima_evaluacion_ts": AHORA - 60})
        _, c = self.rev()
        self.assertEqual(c["liga"]["estado"], "ok")
        self.poner("liga_estado.json", {"participantes": {"a": part("SOMBRA"), "b": part("BLOQUEADA"),
                                                         "c": part("CADUCADA")}})
        _, c = self.rev()
        self.assertEqual(c["liga"]["estado"], "aviso")
        self.assertIn("b", c["liga"]["resumen"])
        self.assertIn("c", c["liga"]["resumen"])

    # ---------------------------------------------------------------- A3-U-006
    def test_lee_los_json_sin_dejarlos_abiertos(self):
        self.escribir()
        with mock.patch("json.load", side_effect=AssertionError("json.load(fh) deja el archivo abierto")):
            r, _ = self.rev()
        self.assertEqual(r["estado"], "ok")

    def test_ningun_subsistema_sin_vigilar(self):
        self.escribir()
        _, c = self.rev()
        for id_ in ("carry", "tmi", "agresiva", "noticias", "inteligencia", "liga", "parada", "laboratorio"):
            self.assertIn(id_, c)



class PortadaConDatosViejos(unittest.TestCase):
    """A3-U-015: con el bot sin señales ninguna tarjeta dice «Permitidas» sin rotular y el informe se fecha con sus datos."""

    def test_informe_lleva_la_fecha_de_sus_datos(self):
        import veredicto
        filas = [{"r_neto": 0.5, "pnl_neto": 1.0, "estrategia": "x", "cerrada_ts": 100.0},
                 {"r_neto": -0.2, "pnl_neto": -0.4, "estrategia": "x", "cerrada_ts": 250.0}]
        r = veredicto.resumen_determinista(filas, ahora=10_000.0)
        self.assertEqual(r["datos_ts"], 250.0)
        self.assertEqual(r["ts"], 10_000.0)
        self.assertIsNone(veredicto.resumen_determinista([], ahora=1.0)["datos_ts"])

    def test_portada_no_dice_permitidas_con_datos_viejos(self):
        # 18/12/2026: el informe del día ya no está en el resumen; cada cuenta dice si su foto es vieja.
        vistas = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                              "panel_web", "assets", "js", "vistas")
        with open(os.path.join(vistas, "cuenta.js"), encoding="utf-8") as fh:
            js = fh.read()
        self.assertIn("viejos(c) ?", js)
        self.assertIn('"aviso obsoleto"', js)
        self.assertIn("Sin datos recientes", js)
        with open(os.path.join(vistas, "inicio.js"), encoding="utf-8") as fh:
            self.assertNotIn("informe completo (${fecha(inf.ts)})", fh.read())


if __name__ == "__main__":
    unittest.main()
