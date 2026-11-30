"""P01-T08: memoria reducida al probador mínimo. Nunca opera; esquema versionado; migración no destructiva."""
import json
import os
import shutil
import tempfile
import unittest
from unittest import mock

import aprendizaje
from aprendizaje import Memoria
from tests.comunes import config

# Archivo con el formato anterior (sin version_esquema), con campos que ya no se leen y casos de backtest.
V1 = {"registros": [
    {"id": "a1", "tipo": "real", "moneda": "ETH", "lado": "L", "modulo": "x_4h", "rasgos": {"fuerza": 1.0},
     "ballenas": ["0xabc"], "juicio_aprendizaje": {"abrir": False, "juzgada": True}, "explorando": True,
     "resultado_r": 1.5, "cierre_ts": 100, "ts": 50, "cerebro": {"abrir": True, "prediccion": 0.2, "abstencion": False}},
    {"id": "a2", "tipo": "sombra", "moneda": "BTC", "lado": "S", "modulo": "x_4h", "rasgos": {},
     "exploracion_amplia": True, "resultado_r": -1.0, "cierre_ts": 200, "ts": 60,
     "cerebro": {"abrir": False, "prediccion": -0.1, "abstencion": False}},
    {"id": "a3", "tipo": "backtest", "moneda": "SOL", "lado": "L", "modulo": "x_4h", "rasgos": {}, "resultado_r": 9.0,
     "cierre_ts": 300, "ts": 70},
]}


class MemoriaMinima(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.ruta = os.path.join(self.dir, "aprendizaje.json")
        with open(self.ruta, "w", encoding="utf-8") as fh:
            json.dump(V1, fh)
        c = config()
        self.args = (c["aprendizaje"], c["salida"], (0, 0, 0))

    def test_nunca_opera(self):
        for metodo in ("valorar", "vetada", "_distancia", "_peso_tipo", "recargar_lab"):
            self.assertFalse(hasattr(Memoria, metodo), metodo)

    def test_migracion_v1_conserva_todo(self):
        m = Memoria(self.ruta, *self.args)
        self.assertEqual(m.datos["version_esquema"], aprendizaje.VERSION_ESQUEMA)
        self.assertEqual([r["id"] for r in m.datos["registros"]], ["a1", "a2", "a3"])     # ni el backtest se borra
        m.guardar()
        with open(self.ruta, encoding="utf-8") as fh:
            guardado = json.load(fh)
        a1 = next(r for r in guardado["registros"] if r["id"] == "a1")
        for campo in ("juicio_aprendizaje", "explorando", "ballenas"):                      # obsoletos, conservados
            self.assertIn(campo, a1)
        self.assertEqual(guardado["migraciones"][0]["desde"], 1)
        self.assertEqual(Memoria(self.ruta, *self.args).migracion, [])                     # segunda carga: nada

    def test_el_backtest_no_cuenta_como_cerrado(self):
        m = Memoria(self.ruta, *self.args)
        self.assertEqual(sorted(r["id"] for r in m.cerrados()), ["a1", "a2"])

    def test_probador_compara_aceptadas_y_rechazadas(self):
        p = Memoria(self.ruta, *self.args).probador()
        self.assertEqual(p["cerebro"]["aceptadas"]["n"], 1)
        self.assertEqual(p["cerebro"]["aceptadas"]["r_medio"], 1.5)
        self.assertEqual(p["cerebro"]["rechazadas"]["r_medio"], -1.0)

    def test_lo_que_excede_el_maximo_se_archiva_no_se_borra(self):
        m = Memoria(self.ruta, *self.args)
        for k in range(5):
            m.datos["registros"].append({"id": f"n{k}", "tipo": "real", "moneda": "ETH", "resultado_r": 0.1,
                                         "cierre_ts": 1000 + k})
        with mock.patch.object(aprendizaje, "MAX_REGISTROS", 4):
            m.guardar()
        with open(self.ruta, encoding="utf-8") as fh:
            quedan = [r["id"] for r in json.load(fh)["registros"]]
        with open(aprendizaje.ruta_archivo(self.ruta), encoding="utf-8") as fh:
            archivados = [json.loads(x)["id"] for x in fh]
        self.assertEqual(len(quedan), 4)
        self.assertEqual(sorted(quedan + archivados), sorted(["a1", "a2", "a3"] + [f"n{k}" for k in range(5)]))


if __name__ == "__main__":
    unittest.main()
