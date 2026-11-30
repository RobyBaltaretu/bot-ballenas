"""CP-E05 y CP-E12 (auditoría 26/11/2026; aplicados el 29/11/2026 por decisión de Roberto): ni «relajación» tras
muchas horas sin operar ni freno por «objetivo diario conseguido». RA-08 (30/11/2026): sin restos de CP-E05 en el
código, el panel ni la huella."""
import inspect
import os
import re
import unittest

import config_panel
import promocion
from aprendizaje import Memoria
from estrategia import factor_capital
from tests.comunes import config

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class SinRelajacion(unittest.TestCase):
    def test_r_esperado_negativo_se_rechaza(self):
        c = config()
        m = Memoria(None, dict(c["aprendizaje"], min_casos_parecidos=3, distancia_max=99), c["salida"], (0, 0, 0))
        rasgos = {"fuerza": 1.0}
        m.datos["registros"] = [{"tipo": "real", "moneda": "ETH", "modulo": "x_4h", "rasgos": rasgos, "resultado_r": -0.05,
                                 "cierre_ts": 1000 + k} for k in range(10)]
        v = m.valorar("ETH", rasgos, ahora=10_000, modulo="x_4h")
        self.assertFalse(v["abrir"])
        self.assertEqual(factor_capital(100, 100, [], c["gestion_capital"]), (1.0, []))
        self.assertNotIn("horas_sin_operar_para_relajar", c["gestion_capital"])

    def test_objetivo_diario_no_reduce(self):
        c = config()
        self.assertEqual(c["gestion_capital"]["objetivo_diario_pct"], 0)
        f, motivos = factor_capital(103.5, 103.5, [], c["gestion_capital"], saldo_inicio_dia=100)   # +3,5 % hoy
        self.assertEqual(f, 1.0, motivos)


class SinRestosCPE05(unittest.TestCase):
    """RA-08: ninguna referencia viva a la relajación ni al ajuste «explorar en simulado»."""

    def test_valorar_y_factor_capital_sin_parametros_de_relajacion(self):
        self.assertNotIn("relajado", inspect.signature(Memoria.valorar).parameters)
        self.assertNotIn("horas_sin_operar", inspect.signature(factor_capital).parameters)

    def test_ningun_archivo_vivo_los_menciona(self):
        patron = re.compile(r"filtros_relajados|relajado\s*=|horas_sin_operar\b|explorar_en_simulado|factor_exploracion")
        vivos = list(promocion.ARCHIVOS_CODIGO) + list(promocion.ARCHIVOS_SIN_EFECTO) + ["config_panel.py", "panel.py"]
        for raiz, _, nombres in os.walk(os.path.join(RAIZ, "panel_web")):
            vivos += [os.path.relpath(os.path.join(raiz, n), RAIZ) for n in nombres if n.endswith(".js")]
        for nombre in vivos:
            ruta = os.path.join(RAIZ, nombre)
            if not os.path.exists(ruta) or nombre == "configuracion.py":        # DEFECTOS los conserva (sin efecto)
                continue
            if nombre == "promocion.py":                                          # solo para clasificarlos
                continue
            with open(ruta, encoding="utf-8") as fh:
                encontrados = patron.findall(fh.read())
            self.assertEqual(encontrados, [], nombre)

    def test_el_panel_ya_no_ofrece_el_ajuste(self):
        claves = {c["ruta"] for c in config_panel.CAMPOS}
        self.assertNotIn("aprendizaje.explorar_en_simulado", claves)
        self.assertIn("aprendizaje.activo", claves)                              # el resto del bloque sigue

    def test_claves_sin_efecto_fuera_de_la_huella(self):
        a, b = config(), config()
        b["aprendizaje"] = dict(b["aprendizaje"], explorar_en_simulado=not a["aprendizaje"]["explorar_en_simulado"],
                                factor_exploracion=0.9)
        self.assertEqual(promocion.config_decisiva(a), promocion.config_decisiva(b))
        self.assertNotIn("explorar_en_simulado", promocion.config_decisiva(a)["aprendizaje"])
        b["aprendizaje"]["r_minimo_para_entrar"] = 0.3                          # lo que sí decide, sigue dentro
        self.assertNotEqual(promocion.config_decisiva(a), promocion.config_decisiva(b))
        self.assertIn("explorar_en_simulado", config()["aprendizaje"])          # DEFECTOS los conserva


if __name__ == "__main__":
    unittest.main()
