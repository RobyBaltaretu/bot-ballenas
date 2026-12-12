"""P01-T06: el analista de IA está retirado del runtime. Cero consultas a modelos de lenguaje; resumen determinista.

Única excepción (decisión de Roberto, 03/12/2026): noticias_ia.py traduce y opina sobre titulares públicos en el proceso
del panel. No es el analista: no ve la cuenta ni decide nada (tests/test_noticias.py lo comprueba)."""
import os
import tempfile
import re
import unittest

import veredicto

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Lo que corre mientras el bot está en marcha (proceso del bot y proceso del panel).
RUNTIME = ("bot.py", "panel.py", "gestor.py", "ejecucion.py", "motor.py", "laboratorio_semanal.py", "investigacion.py",
           "notificaciones.py", "observabilidad.py", "taller.py")


# F3-03 (A3-I-013): carpetas y archivos que no cuentan (con su motivo).
EXCLUIR_CARPETAS = {".git", ".venv", "venv", "__pycache__", "node_modules",
                    "tests"}                     # las pruebas simulan a Groq con clientes falsos
AUTORIZADOS = {"noticias_ia.py",                 # la única excepción a P01-T06 (Roberto, 03/12/2026)
               "analista_ia.py"}                 # archivado: nada lo importa (lo comprueba test_nadie_importa...)
_GROQ = re.compile(r"api\.groq\.com|GROQ_API_KEY|^\s*(import|from)\s+groq\b", re.M)


def buscar_groq(raiz):
    """Rutas relativas de los .py (fuera de las exclusiones) que hablan con Groq."""
    malos = []
    for carpeta, subcarpetas, archivos in os.walk(raiz):
        subcarpetas[:] = sorted(c for c in subcarpetas if c not in EXCLUIR_CARPETAS)
        for nombre in sorted(archivos):
            ruta = os.path.join(carpeta, nombre)
            rel = os.path.relpath(ruta, raiz)
            if not nombre.endswith(".py") or rel in AUTORIZADOS:
                continue
            with open(ruta, encoding="utf-8", errors="replace") as fh:
                if _GROQ.search(fh.read()):
                    malos.append(rel)
    return malos


class SinIA(unittest.TestCase):
    def test_ningun_modulo_del_runtime_importa_el_analista_ni_llama_a_groq(self):
        for nombre in RUNTIME:
            with open(os.path.join(RAIZ, nombre), encoding="utf-8") as fh:
                texto = fh.read()
            with self.subTest(archivo=nombre):
                self.assertNotRegex(texto, r"(?m)^\s*(import|from)\s+analista_ia\b", "importa el analista de IA")
                self.assertNotIn("api.groq.com", texto)
                self.assertNotIn("GROQ_API_KEY", texto)

    def test_solo_noticias_ia_habla_con_groq(self):
        """F3-03 (A3-I-013): se recorre TODO el repositorio (subpaquetes como agresiva/, agresiva/tmi/, carry/, audit/...),
        no solo la raíz. Exclusiones explícitas: las pruebas (usan clientes falsos), el entorno y el analista archivado."""
        self.assertEqual(buscar_groq(RAIZ), [])

    def test_una_llamada_plantada_en_un_subpaquete_se_detecta(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "agresiva", "tmi"))
            os.makedirs(os.path.join(d, "tests"))
            with open(os.path.join(d, "agresiva", "tmi", "plantado.py"), "w", encoding="utf-8") as fh:
                fh.write('URL = "https://api.groq.com/openai/v1/chat/completions"\n')
            os.makedirs(os.path.join(d, "carry"))
            with open(os.path.join(d, "carry", "x.py"), "w", encoding="utf-8") as fh:
                fh.write("import groq\n")
            with open(os.path.join(d, "tests", "falso.py"), "w", encoding="utf-8") as fh:
                fh.write('K = "GROQ_API_KEY"\n')       # las pruebas quedan fuera a propósito
            with open(os.path.join(d, "noticias_ia.py"), "w", encoding="utf-8") as fh:
                fh.write('K = "GROQ_API_KEY"\n')       # el único autorizado
            self.assertEqual(buscar_groq(d), [os.path.join("agresiva", "tmi", "plantado.py"), os.path.join("carry", "x.py")])

    def test_el_panel_no_arranca_ningun_hilo_del_analista(self):
        with open(os.path.join(RAIZ, "panel.py"), encoding="utf-8") as fh:
            texto = fh.read()
        hilos = re.findall(r"threading\.Thread\(target=(\w+)", texto)
        self.assertNotIn("bucle_analista", hilos)
        self.assertIn("bucle_veredicto", hilos)


class ResumenDeterminista(unittest.TestCase):
    FILAS = [{"estrategia": "a", "r_neto": 3.0, "pnl_neto": 30.0, "cerrada_ts": 100},
             {"estrategia": "a", "r_neto": 2.0, "pnl_neto": 20.0, "cerrada_ts": 200},
             {"estrategia": "b", "r_neto": -1.0, "pnl_neto": -10.0, "cerrada_ts": 300},
             {"estrategia": "b", "r_neto": -0.5, "pnl_neto": -5.0, "cerrada_ts": 400}]

    def test_cifras_conocidas_y_fuente(self):
        r = veredicto.resumen_determinista(self.FILAS, ahora=1000)
        self.assertEqual(r["total"], {"n": 4, "r_medio": 0.875, "pnl_usd": 35.0})
        self.assertEqual(r["r_medio_sin_dos_mejores"], -0.75)          # la ganancia depende de dos operaciones
        self.assertEqual(r["ia"], {"estado": "retirada"})
        self.assertIn("ledger.jsonl", r["fuente"])
        self.assertTrue(any("es concluyente" in h for h in r["hallazgos"]))
        self.assertEqual(r["por_estrategia"]["b"]["n"], 2)

    def test_respeta_la_puesta_a_cero_y_sin_operaciones(self):
        r = veredicto.resumen_determinista(self.FILAS, desde=250, ahora=1000)
        self.assertEqual(r["total"]["n"], 2)
        vacio = veredicto.resumen_determinista([], ahora=1000)
        self.assertEqual(vacio["total"]["n"], 0)
        self.assertIsNone(vacio["r_medio_sin_dos_mejores"])

    def test_es_determinista(self):
        self.assertEqual(veredicto.resumen_determinista(self.FILAS, ahora=5), veredicto.resumen_determinista(self.FILAS, ahora=5))


class ResumenConConcentracion(unittest.TestCase):
    def test_el_resumen_avisa_si_depende_de_una_operacion(self):
        filas = [{"estrategia": "a", "r_neto": 10.0, "pnl_neto": 10.0, "cerrada_ts": 1}] + \
                [{"estrategia": "a", "r_neto": -1.0, "pnl_neto": -1.0, "cerrada_ts": 2}] * 9
        r = veredicto.resumen_determinista(filas, ahora=5)
        self.assertTrue(r["concentracion"]["depende_de_una"])
        self.assertTrue(any("depende de una sola operación" in h for h in r["hallazgos"]))


if __name__ == "__main__":
    unittest.main()
