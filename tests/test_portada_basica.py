"""F5-01 (A3-U-009, A3-U-004, A3-U-014, A3-U-021): la portada contesta lo básico. Solo presentación: ninguna prueba
toca reglas, límites ni órdenes. Las de JavaScript se ejecutan con Node si está instalado (en el PC de Roberto no hay
Node: allí se saltan y quedan las comprobaciones estáticas)."""

import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import unittest

import compat
import panel
import taller
import veredicto

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JS = os.path.join(AQUI, "panel_web", "assets", "js")
DECIMAL_CON_PUNTO = re.compile(r"(?<![\w.])\d+\.\d+(?![.\d])")


def leer(*partes):
    with open(os.path.join(JS, *partes), encoding="utf-8") as fh:
        return fh.read()


class DatosDelBot(unittest.TestCase):
    """«Retrasado» tiene que poder aparecer, y la tira necesita los límites que rigen ahora."""

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self._aqui = panel.AQUI
        panel.AQUI = self.dir
        panel.CACHE = panel.CacheLedger()
        panel._LIM.update(clave=None, valor={})
        shutil.copy(os.path.join(AQUI, "config.json"), os.path.join(self.dir, "config.json"))

    def tearDown(self):
        panel.AQUI = self._aqui
        panel.CACHE = panel.CacheLedger()
        panel._LIM.update(clave=None, valor={})
        shutil.rmtree(self.dir, ignore_errors=True)

    def datos_con_edad(self, edad):
        with open(os.path.join(self.dir, "panel_datos.json"), "w", encoding="utf-8") as fh:
            json.dump({"ts": time.time() - edad, "modo": "simulado", "posiciones": []}, fh)
        return panel.todos_los_datos()

    def test_300_s_es_retrasado_no_sin_senales(self):
        # Antes (umbral 120 s) un dato de 300 s ya era «sin señales» y la franja nunca decía «retrasado».
        self.assertTrue(self.datos_con_edad(300)["bot_vivo"])
        self.assertFalse(self.datos_con_edad(900)["bot_vivo"])
        self.assertTrue(self.datos_con_edad(5)["bot_vivo"])

    def test_limites_vigentes_para_la_tira(self):
        lv = self.datos_con_edad(5)["limites_vigentes"]
        # En simulado con «piloto» rigen los del piloto (config.json: 3 posiciones y 3 % de riesgo abierto).
        self.assertEqual(lv["max_posiciones"], 3)
        self.assertEqual(lv["riesgo_abierto_max_pct"], 3.0)


class FormatoNumerico(unittest.TestCase):
    def test_num_es(self):
        self.assertEqual(compat.num_es(36.98, 2, True), "+36,98")
        self.assertEqual(compat.num_es(-0.0406, 4), "−0,0406")
        self.assertEqual(compat.num_es(12345.678), "12.345,68")
        self.assertEqual(compat.num_es(1234.5, 1), "1234,5")
        self.assertEqual(compat.num_es(-0.001), "0,00")
        self.assertEqual(compat.num_es(None), "—")

    def test_textos_del_taller_con_coma(self):
        self.assertEqual(taller.humano(10.9 * 86400), "10,9 días")
        self.assertEqual(taller.humano(2.5 * 3600), "2,5 h")

    def test_informe_sin_punto_decimal_ni_usd(self):
        filas = [{"r_neto": 0.5123, "pnl_neto": 3.21, "estrategia": "ruptura_4h", "cerrada_ts": 100 + i, "moneda": "ETH"}
                 for i in range(3)] + [{"r_neto": -0.2, "pnl_neto": -1.1, "estrategia": "fuerza_4h", "cerrada_ts": 200,
                                        "moneda": "BTC"}]
        r = veredicto.resumen_determinista(filas)
        texto = " ".join(x if isinstance(x, str) else x.get("texto", "") for x in r["hallazgos"])
        self.assertNotIn("USD", texto)
        self.assertEqual(DECIMAL_CON_PUNTO.findall(texto), [], texto)
        self.assertIn("8,53 $", texto)


class FrontalEstatico(unittest.TestCase):
    """Comprobaciones del código del panel que no necesitan navegador."""

    def test_una_sola_zona_horaria(self):
        fmt = leer("formato.js")
        self.assertIn('export const ZONA = "UTC"', fmt)
        for linea in fmt.splitlines():
            if "new Intl.DateTimeFormat" in linea:
                self.assertIn("timeZone: ZONA", linea)
        for raiz, _, archivos in os.walk(JS):
            for a in archivos:
                if not a.endswith(".js"):
                    continue
                with open(os.path.join(raiz, a), encoding="utf-8") as fh:
                    s = fh.read()
                for patron in ("toLocaleString(", "toLocaleDateString(", "toLocaleTimeString(", ".getHours()",
                               ".getDate()", ".getMonth()", "toDateString("):
                    self.assertNotIn(patron, s, f"{a}: {patron} usa la hora local")
                for m in re.finditer(r"new Intl\.DateTimeFormat\([^)]*\)", s):
                    self.assertIn("timeZone", m.group(0), f"{a}: formateador de fechas sin zona")

    def test_cabecera_con_las_tres_cuentas(self):
        # Simplificación (18/12/2026): la cabecera ya no lleva la tira de contadores de la principal ni el embudo; en
        # su lugar, el valor de cada una de las tres cuentas (enlace a su página) y el estado del bot.
        marco = leer("marco.js")
        self.assertIn("function chipCuenta(", marco)
        self.assertIn("#/cuenta/${c.id}", marco)
        self.assertNotIn('contador("Variantes"', marco)
        self.assertNotIn('contador("Listón t"', marco)
        for raiz, _, archivos in os.walk(JS):
            for a in archivos:
                with open(os.path.join(raiz, a), encoding="utf-8") as fh:
                    self.assertNotIn("function embudo(", fh.read(), a)

    def test_normalizador_conectado(self):
        self.assertIn("vigilarNumeros()", leer("app.js"))


@unittest.skipUnless(shutil.which("node"), "sin Node: las pruebas de JavaScript se saltan")
class FrontalConNode(unittest.TestCase):
    """formato.js con Node (sin navegador: dom.js se sustituye por un h() mínimo)."""

    def node(self, codigo):
        fmt = leer("formato.js").replace('import {h} from "./dom.js";', "const h = () => null;")
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "formato.mjs"), "w", encoding="utf-8") as fh:
                fh.write(fmt)
            with open(os.path.join(d, "prueba.mjs"), "w", encoding="utf-8") as fh:
                fh.write('import * as f from "./formato.mjs";\n' + codigo)
            r = subprocess.run(["node", os.path.join(d, "prueba.mjs")], capture_output=True, text=True,
                               encoding="utf-8", timeout=60,
                               env={**os.environ, "TZ": "Europe/Madrid"})
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.strip()

    def test_fecha_en_utc_con_zona(self):
        # 23:30 UTC del 11/12 es ya el 12/12 en Madrid: el panel debe decir 11/12 23:30 UTC.
        ts = 1_797_031_800  # 2026-12-11T23:30:00Z
        salida = json.loads(self.node(f"console.log(JSON.stringify([f.fecha({ts}), f.fechaMin({ts}), "
                                      f"f.nombreDia({ts}, {ts} + 3600), f.nombreDia({ts}, {ts} + 1700)]));"))
        self.assertEqual(salida[0], "11/12, 23:30:00 UTC")
        self.assertEqual(salida[1], "11/12, 23:30 UTC")
        self.assertEqual(salida[2], "Ayer (UTC)")
        self.assertEqual(salida[3], "Hoy (UTC)")

    def test_texto_es(self):
        salida = json.loads(self.node(
            'console.log(JSON.stringify(["funding -0.0406%/h en contra", "máx 12.0", "127.0.0.1", "v1.2.3", '
            '"gpt-oss-120b", "ya 2,5"].map(f.textoES)));'))
        self.assertEqual(salida, ["funding −0,0406%/h en contra", "máx 12,0", "127.0.0.1", "v1.2.3", "gpt-oss-120b",
                                  "ya 2,5"])


if __name__ == "__main__":
    unittest.main()
