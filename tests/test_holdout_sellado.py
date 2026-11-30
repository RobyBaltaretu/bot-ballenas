"""P04-T02: sellado del holdout con manifiesto verificable y cadena de accesos. Reuso, manipulación y cambio de
configuración. No se abre ningún holdout real: todo con archivos temporales."""
import json
import os
import shutil
import tempfile
import unittest

import validacion as vd

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class HoldoutSellado(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.ruta = os.path.join(self.dir, "ho.json")
        self.man = vd.manifiesto("datos1", "codigo1", "config1", {"clave": "ruptura_4h", "params": {"n": 20}})

    def test_manifiesto_cambia_con_cualquier_parte(self):
        base = self.man["huella"]
        for cambio in (("datos2", "codigo1", "config1", {"clave": "ruptura_4h", "params": {"n": 20}}),
                       ("datos1", "codigo2", "config1", {"clave": "ruptura_4h", "params": {"n": 20}}),
                       ("datos1", "codigo1", "config2", {"clave": "ruptura_4h", "params": {"n": 20}}),
                       ("datos1", "codigo1", "config1", {"clave": "ruptura_4h", "params": {"n": 21}})):
            self.assertNotEqual(vd.manifiesto(*cambio)["huella"], base, cambio)
        self.assertEqual(vd.manifiesto("datos1", "codigo1", "config1", {"params": {"n": 20}, "clave": "ruptura_4h"})["huella"],
                         base)                                            # el orden de las claves no importa

    def test_una_sola_apertura_independiente_por_tramo(self):
        r = vd.RegistroHoldout(self.ruta)
        a1 = r.marcar("ruptura_4h", 1000.0, self.man, ahora=1)
        a2 = r.marcar("ruptura_4h", 1000.0, self.man, ahora=2)              # reabrir lo mismo: reuso
        a3 = r.marcar("ruptura_4h", 2000.0, self.man, ahora=3)              # tramo nuevo
        self.assertEqual([a1["independiente"], a2["independiente"], a3["independiente"]], [True, False, True])
        self.assertEqual(r.fresco([{"t": 900.0}, {"t": 1500.0}, {"t": 2500.0}], "ruptura_4h"), [{"t": 2500.0}])
        r.guardar()
        self.assertEqual(vd.RegistroHoldout(self.ruta).verificar_accesos(), [])

    def test_cambio_de_configuracion_queda_anotado(self):
        r = vd.RegistroHoldout(self.ruta)
        r.marcar("ruptura_4h", 1000.0, self.man, ahora=1)
        otro = vd.manifiesto("datos1", "codigo1", "config_retocada", {"clave": "ruptura_4h", "params": {"n": 20}})
        a = r.marcar("ruptura_4h", 1000.0, otro, ahora=2)
        self.assertTrue(a["cambia_manifiesto"])
        self.assertFalse(a["independiente"])                                 # mismos datos ya vistos: nunca independiente

    def test_manipular_el_registro_falla_cerrado(self):
        r = vd.RegistroHoldout(self.ruta)
        for k in range(3):
            r.marcar("x", 1000.0 + k, self.man, ahora=k)
        r.guardar()
        with open(self.ruta, encoding="utf-8") as fh:
            d = json.load(fh)
        for nombre, alterar in (("contenido", lambda d: d["accesos"][1].update(hasta=1.0)),
                                ("borrado", lambda d: d["accesos"].pop(1)),
                                ("reordenado", lambda d: d["accesos"].reverse())):
            mal = json.loads(json.dumps(d))
            alterar(mal)
            with open(self.ruta, "w", encoding="utf-8") as fh:
                json.dump(mal, fh)
            if os.path.exists(self.ruta + ".bak"):
                os.remove(self.ruta + ".bak")
            with self.subTest(nombre), self.assertRaises(vd.ErrorRegistro):
                vd.RegistroHoldout(self.ruta)

    def test_el_registro_actual_sin_accesos_sigue_cargando(self):
        ruta = os.path.join(self.dir, "actual.json")
        shutil.copy(os.path.join(RAIZ, "laboratorio_holdout.json"), ruta)
        r = vd.RegistroHoldout(ruta)
        self.assertEqual(r.verificar_accesos(), [])
        self.assertTrue(r.d["experimentos"])


if __name__ == "__main__":
    unittest.main()
