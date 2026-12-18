"""Panel de tres cuentas (simplificación, 18/12/2026; sustituye a las pruebas de «cuatro vistas» y de accesos).

Roberto: «separa las cuentas para verlas completas por separado» y «desmonta lo que no aporta valor». Navegación:
Resumen, una página por cuenta (principal, agresiva y TMI), Noticias; Salud y Configuración en el menú lateral y al pie
del resumen. Las rutas retiradas redirigen (un marcador antiguo no se queda en blanco)."""
import os
import re
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(RAIZ, "panel_web")
VISTAS = os.path.join(WEB, "assets", "js", "vistas")


def leer(*p):
    with open(os.path.join(WEB, *p), encoding="utf-8") as fh:
        return fh.read()


class TresCuentas(unittest.TestCase):
    def test_barra_inferior(self):
        html = leer("index.html")
        nav = html[html.index('id="navegacion"'):html.index("</nav>")]
        etiquetas = [x.strip() for x in re.findall(r"\n\s+([^<\n]+)</a>", nav)]
        self.assertEqual(etiquetas, ["Resumen", "Principal", "Agresiva", "TMI", "Noticias"])
        for id_ in ("principal", "agresiva", "tmi"):
            self.assertIn(f'href="#/cuenta/{id_}"', nav)

    def test_menu_lateral_y_pie_llegan_a_salud_y_configuracion(self):
        html = leer("index.html")
        self.assertIn('href="#/salud"', html)
        self.assertIn('href="#/configuracion"', html)
        inicio = leer("assets", "js", "vistas", "inicio.js")
        self.assertIn('"#/salud"', inicio)                      # en el móvil no hay menú lateral
        self.assertIn('"#/configuracion"', inicio)

    def test_vistas_retiradas(self):
        for v in ("actividad", "agresiva", "agresiva_tmi", "aprendizaje", "ballenas", "carry", "estrategias", "liga",
                  "mas", "objetivo", "tmi", "mesa", "sombras", "macro"):
            self.assertFalse(os.path.exists(os.path.join(VISTAS, v + ".js")), v)
        for archivo in ("ceto.js", "nucleo.js", "modelo_cuenta.js"):
            self.assertFalse(os.path.exists(os.path.join(WEB, "assets", "js", archivo)), archivo)

    def test_rutas_antiguas_redirigen(self):
        app = leer("assets", "js", "app.js")
        antiguas = app[app.index("const ANTIGUAS"):app.index("};", app.index("const ANTIGUAS"))]
        for v in ("agresiva", "tmi", "mas", "estrategias", "liga", "objetivo", "carry"):
            self.assertRegex(antiguas, rf"\b{v}:", v)

    def test_ninguna_vista_enlaza_rutas_retiradas(self):
        retiradas = ("#/agresiva\"", "#/tmi\"", "#/mas\"", "#/liga\"", "#/estrategias\"", "#/objetivo\"", "#/carry\"",
                     "#/sombras", "#/macro", '"/clasico"')
        for nombre in os.listdir(VISTAS):
            texto = leer("assets", "js", "vistas", nombre)
            for r in retiradas:
                self.assertNotIn(r, texto, f"{nombre}: {r}")

    def test_cada_cuenta_con_su_color(self):
        css = leer("assets", "app.css")
        for id_ in ("principal", "agresiva", "tmi"):
            self.assertIn(f".c-{id_} {{ --cuenta: var(--c-{id_}); }}", css)
        self.assertIn("--c-principal:", css)

    def test_la_pagina_de_cuenta_lee_su_api(self):
        cuenta = leer("assets", "js", "vistas", "cuenta.js")
        self.assertIn("/api/cuenta?id=", cuenta)
        self.assertNotIn("innerHTML", cuenta)
        self.assertNotIn("window.__", cuenta)


if __name__ == "__main__":
    unittest.main()
