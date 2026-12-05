"""05/12/2026: «[WinError 5] Acceso denegado» al reemplazar aprendizaje.json en Windows (el panel lo tenía abierto).
compat.reemplazar espera más (unos 10 s con esperas crecientes) y compat.leer_json suelta el archivo antes de
interpretarlo, que es lo que lo mantenía abierto."""
import json
import os
import shutil
import tempfile
import unittest
from unittest import mock

import compat


class Reemplazar(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.origen, self.destino = os.path.join(self.dir, "a.tmp"), os.path.join(self.dir, "a.json")
        with open(self.origen, "w", encoding="utf-8") as fh:
            fh.write("{}")

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_aguanta_un_bloqueo_de_varios_segundos(self):
        real = os.replace
        fallos = {"n": 0}

        def ocupado(a, b):
            if fallos["n"] < 12:                       # unos 4 s de bloqueo con las esperas crecientes
                fallos["n"] += 1
                raise PermissionError(13, "Acceso denegado")
            return real(a, b)
        esperas = []
        with mock.patch.object(compat.os, "replace", ocupado):
            compat.reemplazar(self.origen, self.destino, dormir=esperas.append)
        self.assertTrue(os.path.exists(self.destino))
        self.assertEqual(esperas[:5], [0.05, 0.1, 0.2, 0.4, 0.5])
        self.assertGreater(sum(esperas), 2)                # antes se rendía a los 2 s

    def test_se_rinde_con_un_bloqueo_permanente(self):
        esperas = []
        with mock.patch.object(compat.os, "replace", side_effect=PermissionError(13, "Acceso denegado")):
            with self.assertRaises(PermissionError):
                compat.reemplazar(self.origen, self.destino, dormir=esperas.append)
        self.assertLess(sum(esperas), 15)
        self.assertGreater(sum(esperas), 8)

    def test_leer_json_suelta_el_archivo_antes_de_interpretar(self):
        with open(self.destino, "w", encoding="utf-8-sig") as fh:
            json.dump({"registros": [1, 2]}, fh)
        abiertos = []
        original = json.loads

        def interpretar(texto, *a, **k):
            abiertos.append(any(not f.closed for f in vigilados))
            return original(texto, *a, **k)
        vigilados = []
        abrir = open

        def abrir_vigilado(*a, **k):
            f = abrir(*a, **k)
            vigilados.append(f)
            return f
        with mock.patch("builtins.open", abrir_vigilado), mock.patch.object(compat.json, "loads", interpretar):
            self.assertEqual(compat.leer_json(self.destino), {"registros": [1, 2]})
        self.assertEqual(abiertos, [False])                # al interpretar, el archivo ya estaba cerrado
        with self.assertRaises(OSError):
            compat.leer_json(os.path.join(self.dir, "no_existe.json"))


if __name__ == "__main__":
    unittest.main()
