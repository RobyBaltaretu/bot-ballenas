"""La cuenta agresiva y la liga deben poder abrirse también desde el móvil (01/12/2026, pedido por Roberto).

En pantallas estrechas el menú lateral se oculta y la barra inferior solo tiene Cuenta, Operaciones, Evidencia y
Más (antes «Salud»): lo demás tiene que estar en «Más», y la agresiva además se ve en Inicio. Sin enlaces a vistas retiradas.
"""
import os
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def leer(*partes):
    with open(os.path.join(RAIZ, "panel_web", *partes), encoding="utf-8") as fh:
        return fh.read()


class AccesosPanel(unittest.TestCase):
    def test_mas_lleva_a_la_agresiva_y_a_la_liga(self):
        mas = leer("assets", "js", "vistas", "mas.js")
        self.assertIn('"#/agresiva"', mas)
        self.assertIn('"#/liga"', mas)

    def test_inicio_y_evidencia_enlazan_la_agresiva(self):
        self.assertIn('href: "#/agresiva"', leer("assets", "js", "vistas", "inicio.js"))
        est = leer("assets", "js", "vistas", "estrategias.js")
        self.assertIn('href: "#/agresiva"', est)
        self.assertIn('href: "#/liga"', est)

    def test_en_el_movil_la_barra_inferior_llega_a_mas(self):
        html = leer("index.html")
        nav = html[html.index('id="navegacion"'):html.index("</nav>")]
        self.assertIn('href="#/mas"', nav)                      # sin esto, «Más» (y Experimentos) no se abre en el móvil
        mas = leer("assets", "js", "vistas", "mas.js")
        self.assertLess(mas.index('"Salud"'), mas.index('"Experimentos"'))
        self.assertIn('"#/sistema"', mas)

    def test_el_menu_lateral_las_conserva(self):
        html = leer("index.html")
        self.assertIn('href="#/agresiva"', html)
        self.assertIn('href="#/liga"', html)

    def test_sin_enlaces_al_panel_clasico_retirado(self):
        for nombre in os.listdir(os.path.join(RAIZ, "panel_web", "assets", "js", "vistas")):
            self.assertNotIn('"/clasico"', leer("assets", "js", "vistas", nombre), nombre)


if __name__ == "__main__":
    unittest.main()
