"""F0-01 (auditoría integral 12/2026, A1-Q-001 y A3-I-001): el laboratorio estuvo caído del 30/11 al 12/12 sin que
ninguna prueba lo viera (laboratorio.con_aprendizaje llamaba a Memoria.valorar, retirado el 30/11). Estas pruebas
ejecutan laboratorio.main() DE PRINCIPIO A FIN con datos sintéticos mínimos (--desde-version) en una copia temporal
del código, sin red, y fallan ante cualquier excepción. También: un bloque informativo que falla no tumba el
laboratorio, uno que decide sí; la agenda repite un laboratorio fallido al día siguiente y el Taller lo marca «mal»."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

from tests.comunes import ConCarpeta

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

RUNNER = r'''
import os, sys, random
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI); os.chdir(AQUI)
import tests  # corta la red (CP-M19): cualquier intento lanza RedProhibida y el proceso termina con error
import laboratorio as lab, versiones_datos as vdat
from senales import SerieFunding
from tests.comunes import config
H = 3600


def velas(n, iv_s, semilla, t0):
    rng, out, px = random.Random(semilla), [], 100.0
    for k in range(n):
        o = px
        px = px * (1 + rng.gauss(0.0002, 0.012))
        out.append({"t": (t0 + k * iv_s) * 1000, "T": (t0 + (k + 1) * iv_s) * 1000 - 1, "o": str(o),
                    "h": str(max(o, px) * (1 + abs(rng.gauss(0, 0.004)))),
                    "l": str(min(o, px) * (1 - abs(rng.gauss(0, 0.004)))), "c": str(px), "v": "100000", "n": 10})
    return out


def main():
    fin = 1_780_000_000 // (4 * H) * 4 * H
    n4, n1 = 900, 1500
    regs = [{"time": (fin - 4000 * H + k * H) * 1000, "fundingRate": "0.0000125"} for k in range(4000)]
    mercados = {"1h": [], "4h": []}
    for i, m in enumerate(("BTC", "ETH", "SOL")):
        f = SerieFunding(regs)
        mercados["1h"].append(lab.Mercado(m, "1h", velas(n1, H, i + 1, fin - n1 * H), f))
        mercados["4h"].append(lab.Mercado(m, "4h", velas(n4, 4 * H, i + 11, fin - n4 * 4 * H), f))
    d = lab.completar_datos(["BTC", "ETH", "SOL"], mercados, config()["universo"], {"1h": {}, "4h": {}}, {},
                            {"series": {}, "funding": {}}, True, False)
    ruta = vdat.guardar("lab-humo", d, fin * 1000, carpeta=os.path.join(AQUI, "datos_lab_versiones"))
    lab.descargar_spot = lambda *a, **k: {}      # contado de Binance: descarga aparte, no versionada (sin red aquí)
    fallo = os.environ.get("HUMO_FALLO")
    if fallo == "decide":                         # control: un AttributeError en un bloque que decide tiene que verse
        def roto(*a, **k):
            raise AttributeError("fallo inyectado en walk_forward")
        lab.walk_forward = roto
    elif fallo == "informa":                      # un bloque informativo roto no puede tumbar el laboratorio
        def roto(*a, **k):
            raise AttributeError("fallo inyectado en un bloque informativo")
        lab.probar_libro = roto
        lab.experimento_regimen = roto
    sys.argv = ["laboratorio.py", "--desde-version", ruta, "--sin-ballenas", "--rapido"]
    lab.main()
    print("HUMO_OK")


if __name__ == "__main__":
    main()
'''


def copia_codigo(destino):
    """Solo el código y config.json: el laboratorio escribe en su carpeta y nunca puede tocar la del bot."""
    for n in os.listdir(AQUI):
        p = os.path.join(AQUI, n)
        if n.endswith(".py") or n in ("config.json", "requirements-bloqueado.txt"):   # F4-03: la huella la incluye
            shutil.copy2(p, destino)
        elif os.path.isdir(p) and n != "tests" and os.path.exists(os.path.join(p, "__init__.py")):
            shutil.copytree(p, os.path.join(destino, n), ignore=shutil.ignore_patterns("__pycache__"))
    os.makedirs(os.path.join(destino, "tests"))
    for n in ("__init__.py", "comunes.py"):
        shutil.copy2(os.path.join(AQUI, "tests", n), os.path.join(destino, "tests"))
    with open(os.path.join(destino, "runner_humo.py"), "w", encoding="utf-8") as fh:
        fh.write(RUNNER)


class HumoLaboratorio(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp(prefix="humo_lab_")
        copia_codigo(cls.dir)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir, ignore_errors=True)

    def lanzar(self, fallo=None):
        for n in ("estrategia_elegida.json", "cerebro_modelo.json", "laboratorio_variantes.json",
                  "laboratorio_holdout.json"):
            try:
                os.remove(os.path.join(self.dir, n))
            except OSError:
                pass
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
        env.pop("HUMO_FALLO", None)
        if fallo:
            env["HUMO_FALLO"] = fallo
        return subprocess.run([sys.executable, "-B", "runner_humo.py"], cwd=self.dir, env=env, capture_output=True,
                              text=True, encoding="utf-8", errors="replace", timeout=600)

    def test_laboratorio_completo_termina_con_codigo_0(self):
        p = self.lanzar()
        self.assertEqual(p.returncode, 0, p.stdout[-3000:] + p.stderr[-3000:])
        self.assertIn("HUMO_OK", p.stdout)
        with open(os.path.join(self.dir, "estrategia_elegida.json"), encoding="utf-8") as fh:
            doc = json.load(fh)
        self.assertEqual(doc["errores_informativos"], [])
        self.assertTrue(doc["resultados"])
        for r in doc["resultados"].values():
            self.assertNotIn("validacion_con_aprendizaje", r)
        # F2-01: cada estrategia simulada trae la población que se opera, con su veredicto
        estrategias = [r for r in doc["resultados"].values() if r.get("modulo") and r.get("intervalo") == "4h"
                       and "veredicto" in r]
        self.assertTrue(estrategias)
        for r in estrategias:
            pp = r["poblacion_produccion"]
            self.assertIn(pp["estado"], ("supera", "no_supera", "no_evaluable", "exploratorio"), pp)
            self.assertLessEqual(pp["n"], r["fuera_de_muestra"]["n"] if r["fuera_de_muestra"].get("n") else 10 ** 9)
            self.assertIn("no_reproduce", pp)
            # F2-02: el estudio de salidas recorre las velas de 4 h con las de 1 h y dice cuánto pesa el orden
            sens = (r.get("estudio_salidas") or {}).get("sensibilidad_intrabar")
            # (las velas sintéticas de 1 h y 4 h de esta prueba son series distintas: no casan y se usa la vela entera)
            if sens and sens["n"]:
                self.assertIn("velas_con_1h", sens)
                self.assertTrue(sens["resolucion"])
        self.assertTrue(os.path.exists(os.path.join(self.dir, "cerebro_modelo.json")))

    def test_un_attributeerror_en_lo_que_decide_hace_fallar_la_prueba(self):
        p = self.lanzar("decide")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("AttributeError", p.stderr)
        self.assertNotIn("HUMO_OK", p.stdout)

    def test_un_bloque_informativo_roto_no_tumba_el_laboratorio(self):
        p = self.lanzar("informa")
        self.assertEqual(p.returncode, 0, p.stdout[-3000:] + p.stderr[-3000:])
        with open(os.path.join(self.dir, "estrategia_elegida.json"), encoding="utf-8") as fh:
            doc = json.load(fh)
        bloques = {x["bloque"] for x in doc["errores_informativos"]}
        self.assertIn("libro_1h", bloques)
        self.assertIn("experimento_regimen", bloques)


class ReintentoYTaller(ConCarpeta):
    def escribir(self, filas):
        os.makedirs(os.path.join(self.dir, "registro"), exist_ok=True)
        with open(os.path.join(self.dir, "registro", "laboratorio_semanal.jsonl"), "w", encoding="utf-8") as fh:
            for f in filas:
                fh.write(json.dumps(f) + "\n")
            fh.write('{"ts": "cortada')                          # una línea cortada al final no confunde

    def test_ultima_ejecucion_y_reintento(self):
        import laboratorio_semanal as ls
        self.assertIsNone(ls.ultima_ejecucion(self.dir))
        self.escribir([{"ts": "a", "codigo": 0}, {"ts": "b", "codigo": 1, "log": "x.log"}])
        fila = ls.ultima_ejecucion(self.dir)
        self.assertEqual(fila["codigo"], 1)
        ahora = time.time()
        self.assertFalse(ls.toca_reintento(fila, ahora - 3600, ahora))          # recién fallado: espera
        self.assertTrue(ls.toca_reintento(fila, ahora - 21 * 3600, ahora))      # al día siguiente: se repite
        self.assertFalse(ls.toca_reintento({"codigo": 0}, 0, ahora))

    def test_la_agenda_repite_un_laboratorio_fallido(self):
        import bot as B
        b = B.Bot.__new__(B.Bot)
        b.c, b.estado = {"agenda": {"activa": True}}, {}
        lanzados = []
        b.lanzar_laboratorio = lambda: lanzados.append("lab") or (True, "")
        b.lanzar_investigacion = lambda: lanzados.append("inv") or (True, "")
        b._en_marcha = lambda: None
        aqui = B.AQUI
        B.AQUI = self.dir
        try:
            self.escribir([{"ts": "b", "codigo": 1}])
            martes = time.mktime((2026, 12, 15, 10, 0, 0, 0, 0, -1))
            b.estado["agenda"] = {"laboratorio": martes - 22 * 3600, "investigacion": martes}
            ruta = os.path.join(self.dir, "registro", "laboratorio_semanal.jsonl")
            os.utime(ruta, (martes - 22 * 3600, martes - 22 * 3600))
            b.agenda(martes)
            self.assertEqual(lanzados, ["lab"])
            # Con el último en código 0 no se repite.
            self.escribir([{"ts": "c", "codigo": 0}])
            os.utime(ruta, (martes - 22 * 3600, martes - 22 * 3600))
            b._agenda_ts = 0
            b.agenda(martes + 700)
            self.assertEqual(lanzados, ["lab"])
        finally:
            B.AQUI = aqui

    def test_el_taller_marca_mal_un_laboratorio_fallido(self):
        import taller
        self.escribir([{"ts": "20261213T030000Z", "codigo": 1, "log": "laboratorio_semanal_x.log"}])
        with open(os.path.join(self.dir, "estrategia_elegida.json"), "w", encoding="utf-8") as fh:
            fh.write("{}")
        out = taller._cerebro(self.dir, {}, time.time())
        lab = next(x for x in out if x["id"] == "laboratorio")
        self.assertEqual(lab["estado"], "mal")
        self.assertIn("código de salida 1", lab["resumen"])
        self.escribir([{"ts": "20261213T030000Z", "codigo": 0}])
        lab = next(x for x in taller._cerebro(self.dir, {}, time.time()) if x["id"] == "laboratorio")
        self.assertEqual(lab["estado"], "ok")
        self.assertIn("código de salida 0", lab["resumen"])


if __name__ == "__main__":
    unittest.main()
