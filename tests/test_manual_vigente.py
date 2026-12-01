"""P09-T06: manual vigente breve, separado del historial, con los valores citados comprobados contra el código."""
import os
import re
import unittest

import cerrojo_real
import estados_estrategia as ee
import manual
import preregistro as pr
from carry import logica as carry

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = ("ESTADO_ACTUAL.md", "CONFIGURACION_EFECTIVA.md", "EXPERIMENTOS.md", "OPERACION_Y_RECUPERACION.md",
        "CRITERIOS_DE_PROMOCION.md")


def leer(nombre):
    with open(os.path.join(RAIZ, nombre), encoding="utf-8") as fh:
        return fh.read()


class ManualVigente(unittest.TestCase):
    def test_existen_y_son_breves(self):
        for d in DOCS:
            self.assertLess(len(leer(d).splitlines()), 120, d)

    def test_la_configuracion_efectiva_esta_al_dia(self):
        self.assertEqual(leer("CONFIGURACION_EFECTIVA.md"), manual.configuracion_efectiva_md(manual.cargar()),
                         "regenera con: python manual.py")

    def test_valores_citados_coinciden_con_el_codigo(self):
        estado = leer("ESTADO_ACTUAL.md")
        self.assertEqual(ee.estado_configurado({"estados_estrategia": {"por_defecto": "SOMBRA", "estrategias": {}}}, "x"),
                         "SOMBRA")
        self.assertIn("`SOMBRA`", estado)
        self.assertTrue(cerrojo_real.INVESTIGACION)
        self.assertIn("cerrojo_real.INVESTIGACION", estado)
        self.assertIn(f"≈ {carry.funding_minimo_neto_anual_pct():.0f} %/año", estado)
        self.assertIn(f"≥ {pr.PRERREGISTRO_RUPTURA_REGIMEN['ventaja_minima_r']:.2f} R".replace(".", ","), estado)
        exp = leer("EXPERIMENTOS.md")
        self.assertIn(f"≈ {pr.n_para_potencia(0.10, 1.336):,}".replace(",", "."), exp)

    def test_los_historicos_se_rotulan_y_mandan_al_manual(self):
        for nombre in ("LEEME.md", "CLAUDE.md"):
            self.assertIn("Manual vigente", leer(nombre), nombre)
        leeme = leer("LEEME.md")
        self.assertNotIn("sigue en `http://localhost:8080/clasico`", leeme)
        self.assertNotIn("Riesgo por operación (1 % por defecto)", leeme)
        self.assertRegex(leer("CLAUDE.md"), r"## Estado a 19/11/2026 \(HISTÓRICO")


if __name__ == "__main__":
    unittest.main()
