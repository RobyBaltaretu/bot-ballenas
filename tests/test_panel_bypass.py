"""P09-T03 (con ADR-004: Roberto mantiene el túnel sin clave). Matriz de intentos de saltarse la barrera del panel:
por el túnel sin contraseña se puede VER, pero ninguna ruta de escritura acepta nada, ni con comandos remotos activados;
y desde este equipo, sin token, con otro origen o con otro tipo de contenido, tampoco."""
import os
import unittest

import panel
from tests import test_panel_observabilidad as base

ESCRITURA = (("/api/comando", {"cmd": "/pausa"}), ("/api/incidente", {"id": "x"}),
             ("/api/config", {"cambios": {"riesgo.riesgo_por_operacion_pct": 0.5}}),
             ("/api/config/restaurar", {"copia": "x"}))
TUNEL = ({"X-Forwarded-For": "8.8.8.8"}, {"x-forwarded-for": "8.8.8.8"}, {"Cf-Connecting-Ip": "1.2.3.4"},
         {"X-Real-Ip": "1.2.3.4"}, {"Forwarded": "for=1.2.3.4"}, {"X-Forwarded-For": "127.0.0.1"})


class Bypass(base.Panel):
    def setUp(self):
        super().setUp()
        panel.Manejador.tunel_sin_clave = True
        panel.Manejador.comandos_remotos = True          # ni siquiera así

    def tearDown(self):
        panel.Manejador.tunel_sin_clave = False
        panel.Manejador.comandos_remotos = False
        super().tearDown()

    def test_por_el_tunel_sin_clave_se_ve_pero_no_se_escribe_nada(self):
        for cab in TUNEL:
            self.assertEqual(self.get("/api/datos", cab)[0], 200, cab)
            for ruta, cuerpo in ESCRITURA:
                with self.subTest(cabecera=cab, ruta=ruta):
                    self.assertEqual(self.post(cuerpo, cab, ruta=ruta)[0], 403)
        self.assertFalse(os.path.exists(os.path.join(self.dir, "comandos_panel.json")))

    def test_sin_token_otro_origen_u_otro_tipo_se_rechaza_tambien_en_local(self):
        for ruta, cuerpo in ESCRITURA:
            with self.subTest(ruta=ruta):
                self.assertEqual(self.post(cuerpo, {"X-Panel-Token": "falso"}, ruta=ruta)[0], 403)
                self.assertEqual(self.post(cuerpo, {"Origin": "https://malo.example"}, ruta=ruta)[0], 403)
                self.assertEqual(self.post(cuerpo, {"Sec-Fetch-Site": "cross-site"}, ruta=ruta)[0], 403)
                self.assertEqual(self.post(cuerpo, {"Content-Type": "text/plain"}, ruta=ruta)[0], 415)

    def test_desde_este_equipo_tampoco_se_cambia_modo_ni_piloto(self):
        for cambios in ({"modo": "real"}, {"piloto_real.capital_max_usd": 99999}, {"panel.tunel_sin_clave": False},
                        {"estados_estrategia.por_defecto": "SIMULADO_VALIDACION"}):
            st, r = self.post({"cambios": cambios}, ruta="/api/config")
            self.assertNotEqual(st, 200, cambios)
            self.assertFalse(r.get("ok"), cambios)


class CredencialesDelPanel(unittest.TestCase):
    def test_el_panel_no_conserva_credenciales_de_hyperliquid(self):
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "panel.py"),
                  encoding="utf-8") as fh:
            texto = fh.read()
        self.assertIn("cerrojo_real.limpiar_credenciales(os.environ)", texto)


def load_tests(loader, estandar, patron):
    """Solo las pruebas de este archivo (sin repetir las heredadas de base.Panel)."""
    suite = unittest.TestSuite()
    for cls in (Bypass, CredencialesDelPanel):
        for nombre in sorted(cls.__dict__):
            if nombre.startswith("test"):
                suite.addTest(cls(nombre))
    return suite
