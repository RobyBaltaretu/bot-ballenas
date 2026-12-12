"""F4-04 (A2-S-016): todos los módulos se importan y los main() de las herramientas corren con datos mínimos.

Se hace en una COPIA del código (nunca en la carpeta del bot) y en procesos aparte con la red cortada por un proxy
inexistente: una retirada de código que rompa un camino que ninguna otra prueba recorre (un import, un main) se ve aquí.
"""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

import promocion
from tests.test_laboratorio_humo import copia_codigo

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAQUETES = ("carry", "agresiva", os.path.join("agresiva", "tmi"), "estudios_ext")

# (orden, código de salida esperado, texto que debe aparecer en la salida)
MAINS = [
    (["informe.py"], 0, "Registros: 0"),
    (["comprobar.py"], 0, "Comprobaciones de despliegue"),
    (["cerrojo_real.py"], 2, "Uso: python cerrojo_real.py"),
    (["diagnostico.py"], 0, "Diagnóstico en"),
    (["liga.py"], 0, "ordenar no es promocionar"),
    (["referencias.py", "aprendizaje.json"], 0, "cerebro_uplift"),
    (["promocion.py", "estado"], 0, ""),
    (["bot.py", "--validar-config"], 0, ""),
    (["bot.py", "--help"], 0, "--validar-config"),
    (["laboratorio.py", "--help"], 0, "usage"),
    (["investigacion.py", "--help"], 0, "usage"),
    (["laboratorio_semanal.py", "--help"], 0, "usage"),
]


def modulos():
    out = [n[:-3] for n in sorted(os.listdir(AQUI)) if n.endswith(".py")]
    for p in PAQUETES:
        carpeta = os.path.join(AQUI, p)
        out += [p.replace(os.sep, ".") + "." + n[:-3] for n in sorted(os.listdir(carpeta))
                if n.endswith(".py") and n != "__init__.py"]
    return out


class ModulosYMains(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp(prefix="mains_")
        copia_codigo(cls.dir)
        with open(os.path.join(cls.dir, "aprendizaje.json"), "w", encoding="utf-8") as fh:
            fh.write('{"registros": []}')

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir, ignore_errors=True)

    def correr(self, args, timeout=180):
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1",
                   HTTPS_PROXY="http://127.0.0.1:9", HTTP_PROXY="http://127.0.0.1:9", NO_PROXY="")
        return subprocess.run([sys.executable, "-B"] + args, cwd=self.dir, env=env, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=timeout)

    def test_la_copia_tiene_todo_lo_que_pide_la_huella(self):
        for f in promocion.ARCHIVOS_CODIGO + promocion.ARCHIVOS_DEPENDENCIAS:
            self.assertTrue(os.path.exists(os.path.join(self.dir, f)), f)

    def test_todos_los_modulos_se_importan(self):
        lista = modulos()
        self.assertGreater(len(lista), 90)
        codigo = ("import importlib, sys, traceback\n"
                  f"fallos = []\nfor m in {lista!r}:\n"
                  "    try:\n        importlib.import_module(m)\n"
                  "    except BaseException as e:\n        fallos.append(f'{m}: {type(e).__name__}: {e}')\n"
                  "print('FALLOS', len(fallos)); print('\\n'.join(fallos))\n")
        p = self.correr(["-c", codigo])
        self.assertEqual(p.returncode, 0, p.stderr[-2000:])
        self.assertIn("FALLOS 0", p.stdout, p.stdout[-3000:])

    def test_los_main_corren_con_datos_minimos(self):
        for args, codigo, texto in MAINS:
            with self.subTest(" ".join(args)):
                p = self.correr(args)
                self.assertEqual(p.returncode, codigo, (p.stdout[-1500:], p.stderr[-1500:]))
                self.assertIn(texto, p.stdout + p.stderr)
                self.assertNotIn("Traceback", p.stderr)


if __name__ == "__main__":
    unittest.main()
