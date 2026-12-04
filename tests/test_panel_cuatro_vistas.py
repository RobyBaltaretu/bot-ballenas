"""P09-T01 (ADR-004): panel de cuatro vistas (Cuenta, Operaciones, Evidencia, Salud) sin decoración sin efecto en las
decisiones: ni núcleo 3D, ni Mesa, ni Ceto, ni Macro, ni Sónar de sombras.

04/12/2026 (Roberto): en la barra inferior del móvil el botón de la cuarta vista se llama «Más» (abre #/mas, que empieza
por la salud del bot y lleva a lo demás, p. ej. Noticias). La vista sigue siendo la misma."""
import os
import re
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(RAIZ, "panel_web")


def leer(*p):
    with open(os.path.join(WEB, *p), encoding="utf-8") as fh:
        return fh.read()


class CuatroVistas(unittest.TestCase):
    def test_la_navegacion_principal_tiene_las_cuatro_vistas(self):
        html = leer("index.html")
        nav = html[html.index('id="navegacion"'):html.index("</nav>")]
        etiquetas = [x.strip() for x in re.findall(r"\n\s+([^<\n]+)</a>", nav)]
        self.assertEqual(etiquetas, ["Cuenta", "Operaciones", "Evidencia", "Más"])

    def test_sin_decoracion(self):
        for archivo in ("assets/js/ceto.js", "assets/js/nucleo.js", "assets/js/vistas/mesa.js",
                        "assets/js/vistas/sombras.js", "assets/js/vistas/macro.js"):
            self.assertFalse(os.path.exists(os.path.join(WEB, *archivo.split("/"))), archivo)
        todo = leer("index.html") + leer("assets", "js", "app.js") + leer("assets", "js", "vistas", "inicio.js") \
            + leer("assets", "js", "vistas", "objetivo.js") + leer("assets", "js", "vistas", "mas.js")
        for palabra in ("crearNucleo", "pestanaMesa", "ceto(", "#/sombras", "#/macro"):
            self.assertNotIn(palabra, todo)


if __name__ == "__main__":
    unittest.main()
