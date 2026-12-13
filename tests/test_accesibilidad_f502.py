"""F5-02 (A3-U-011, A3-U-012, A3-U-016, A3-U-018): accesibilidad del panel.

Comprobaciones sobre el código del navegador (sin servidor ni navegador). La medida con Playwright a 390 px y el
repintado de la liga se hicieron a mano (registro_desarrollo/CORRECCIONES_AUDITORIA.md, F5-02).
"""

import os
import re
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(RAIZ, "panel_web", "assets")


def leer(*partes):
    with open(os.path.join(ASSETS, *partes), encoding="utf-8") as fh:
        return fh.read()


def regla(css, selector):
    """Cuerpo de la primera regla cuyo selector es exactamente `selector`."""
    m = re.search(r"(?m)^\s*" + re.escape(selector) + r"\s*\{([^}]*)\}", css)
    return m.group(1) if m else None


def luminancia(hexa):
    h = hexa.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contraste(a, b):
    la, lb = sorted((luminancia(a), luminancia(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


class Contraste(unittest.TestCase):
    def setUp(self):
        self.css = leer("app.css")

    def test_boton_de_peligro_legible_en_los_dos_temas(self):
        cuerpo = regla(self.css, "button.peligro-btn")
        self.assertIsNotNone(cuerpo)
        self.assertNotIn("color: #fff;", cuerpo)
        self.assertIn("var(--peligro-texto, #06080a)", cuerpo)
        rojos = re.findall(r"--rojo: (#[0-9a-f]{6});", self.css)
        self.assertEqual(len(rojos), 2, "un rojo para el tema oscuro y otro para el claro")
        self.assertGreaterEqual(contraste(rojos[0], "#06080a"), 4.5)
        self.assertIn("--peligro-texto: #ffffff;", self.css)
        self.assertGreaterEqual(contraste(rojos[1], "#ffffff"), 4.5)

    def test_boton_de_ayuda_con_area_de_24(self):
        cuerpo = regla(self.css, ".info-btn")
        self.assertIn("width: 24px", cuerpo)
        self.assertIn("height: 24px", cuerpo)
        kpis = regla(self.css, ".kpis .info-btn")
        self.assertNotRegex(kpis, r"width:\s*1\dpx", "los ⓘ de los KPI no vuelven a 15 px")

    def test_meses_sin_opacidad_y_con_la_cifra_escrita(self):
        js = leer("js", "vistas", "estrategias.js")
        meses = js[js.index("function meses("):]
        meses = meses[:meses.index("\n}\n")]
        self.assertNotIn("opacity", meses)
        self.assertIn("mes-r", meses)
        self.assertIn("conSigno(x.r", meses.split("mes-r", 1)[1])
        self.assertNotIn("opacity", regla(self.css, ".mes") or "")

    def test_resumen_obsoleto_sin_opacidad(self):
        # Con datos viejos, la tarjeta entera iba a opacidad ,55: los ⓘ (activos) bajaban a 2,49:1.
        cuerpo = re.search(r"\.resumen\.obsoleto \{([^}]*)\}", self.css).group(1)
        self.assertNotIn("opacity", cuerpo)

    def test_estrategias_apagadas_sin_opacidad(self):
        self.assertNotIn("opacity", re.search(r"\.regleta-fila\.apagada \{([^}]*)\}", self.css).group(1))


class Movimiento(unittest.TestCase):
    def test_cinta_se_para_con_un_toque_y_se_recuerda(self):
        html = open(os.path.join(RAIZ, "panel_web", "index.html"), encoding="utf-8").read()
        self.assertRegex(html, r'<button id="pausar-cinta" type="button"[^>]*aria-pressed=')
        marco = leer("js", "marco.js")
        self.assertIn('localStorage.getItem("panel.cinta")', marco)
        self.assertIn('localStorage.setItem("panel.cinta"', marco)
        self.assertIn('addEventListener("click"', marco[marco.index("pausar-cinta"):])
        self.assertIn("animation-play-state: paused", regla(leer("app.css"), ".cinta.pausada .rodillo"))

    def test_pestanas_segun_apg(self):
        dom = leer("js", "dom.js")
        cuerpo = dom[dom.index("export function pestanasVista"):]
        cuerpo = cuerpo[:cuerpo.index("\n}\n")]
        for x in ('role: "tab"', '"aria-controls"', '"aria-selected"', "tabindex", "ArrowRight", "ArrowLeft", "Home", "End"):
            self.assertIn(x, cuerpo)
        # aria-pressed no es válido en role=tab: ningún elemento con role tab lo lleva.
        for raiz, _, archivos in os.walk(os.path.join(ASSETS, "js")):
            for nombre in archivos:
                with open(os.path.join(raiz, nombre), encoding="utf-8") as fh:
                    for linea in fh:
                        if 'role: "tab"' in linea:
                            self.assertNotIn("aria-pressed", linea, nombre)


class Reflujo(unittest.TestCase):
    def test_celdas_y_textos_largos_se_parten(self):
        css = leer("app.css")
        self.assertIn("overflow-wrap: break-word", regla(css, "main"))
        self.assertIn("overflow-x: auto", regla(css, ".tabla-envoltura"))
        self.assertIn("table.resp td { min-width: 0; overflow-wrap: anywhere; }", css)

    def test_lo_que_desbordaba_a_390(self):
        # Reproducido con auditor3/scripts/3B_recorrido.js (iPhone 13) sobre la copia local: un chip sin salto en una
        # tarjeta de la rejilla de dos columnas (Sistema → Componentes, 398 px) y la etiqueta «sin datos» de columnas
        # de 6 px en el gráfico de barras (Agresiva, 413 px).
        css = leer("app.css")
        self.assertIn(".tarjeta .chip { white-space: normal; max-width: 100%; }", css)
        self.assertIn(".col-zona { overflow-x: clip; }", css)
        self.assertIn("writing-mode: vertical-rl", css[css.index(".col-pilar.vacio b { writing-mode"):])


class Desplegables(unittest.TestCase):
    def test_reemplazar_conserva_los_desplegables(self):
        dom = leer("js", "dom.js")
        cuerpo = dom[dom.index("export function reemplazar"):]
        cuerpo = cuerpo[:cuerpo.index("\n}\n")]
        self.assertIn("estadoDesplegables(el)", cuerpo)
        self.assertIn("restaurarDesplegables(el, previos)", cuerpo)
        self.assertIn('el.tagName === "MAIN"', cuerpo, "al cambiar de vista no se arrastra el estado de la anterior")
        self.assertIn("d.dataset.clave", dom)

    def test_las_vistas_que_se_sondean_repintan_con_reemplazar(self):
        for vista in ("agresiva.js", "liga.js", "carry.js"):
            js = leer("js", "vistas", vista)
            self.assertNotIn(".replaceChildren(", js, vista)
            self.assertIn("reemplazar(raiz", js, vista)
        # Las fichas de las cerradas de la agresiva tienen una clave propia (su resumen cambia de texto).
        self.assertIn('"data-clave": `op-', leer("js", "vistas", "agresiva.js"))


if __name__ == "__main__":
    unittest.main()
