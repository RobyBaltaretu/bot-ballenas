"""P01-T07: Macro, CoinGlass y liquidaciones fuera del runtime y del panel operativo. Sus estudios se conservan."""
import os
import re
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def leer(*partes):
    with open(os.path.join(RAIZ, *partes), encoding="utf-8") as fh:
        return fh.read()


class FueraDelRuntime(unittest.TestCase):
    def test_el_bot_no_genera_candidatas_de_liquidaciones(self):
        self.assertNotRegex(leer("bot.py"), r"\.senales_liquidaciones\(")

    def test_el_panel_no_sirve_macro(self):
        panel = leer("panel.py")
        self.assertNotIn("/api/macro", panel)
        self.assertNotIn("def resumen_macro", panel)
        self.assertNotIn("calendario_macro", panel)
        self.assertNotIn("vistas/macro.js", leer("panel_web", "assets", "js", "app.js"))
        self.assertNotIn("#/macro", leer("panel_web", "index.html"))
        self.assertFalse(os.path.exists(os.path.join(RAIZ, "panel_web", "assets", "js", "vistas", "macro.js")))

    def test_ningun_modulo_del_runtime_usa_coinglass(self):
        for nombre in ("bot.py", "panel.py", "diagnostico.py", "motor.py", "mercado.py", "cerebro_vivo.py"):
            with self.subTest(archivo=nombre):
                self.assertNotRegex(leer(nombre), r"(?m)^\s*(import|from)\s+coinglass\b")

    def test_sin_claves_opcionales_el_diagnostico_no_falla(self):
        import tempfile
        import diagnostico
        with tempfile.TemporaryDirectory() as d:
            res = diagnostico.generar(d)
        self.assertNotIn("coinglass", " ".join(res.get("desconocido", [])))
        self.assertNotIn("fuentes_opcionales", res)

    def test_los_estudios_se_conservan(self):
        for nombre in ("calendario_macro.py", "mercado.py", "investigacion.py"):
            self.assertTrue(os.path.exists(os.path.join(RAIZ, nombre)), nombre)
        self.assertIn("def senales_liquidaciones", leer("mercado.py"))
        self.assertIn("def estudio_macro", leer("investigacion.py"))
        self.assertFalse(os.path.exists(os.path.join(RAIZ, "coinglass.py")))   # borrado el 18/12/2026 (fase 4)


if __name__ == "__main__":
    unittest.main()
