"""P08-T06: confirmación local del piloto atada a la huella. Ausente por defecto; un cambio de código o de config la
invalida; no se puede generar sin consola; no levanta el cerrojo."""
import json
import os
import shutil
import tempfile
import unittest

import cerrojo_real as cr
from tests.comunes import config

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Confirmacion(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        import promocion
        for f in promocion.ARCHIVOS_CODIGO + promocion.ARCHIVOS_DEPENDENCIAS:                       # copia del código que decide (para alterarlo)
            shutil.copy(os.path.join(RAIZ, f), os.path.join(self.dir, f))
        self.c = config()

    def test_ausente_por_defecto(self):
        self.assertFalse(os.path.exists(os.path.join(RAIZ, cr.ARCHIVO_CONFIRMACION)))
        self.assertFalse(cr.confirmacion_valida(self.c, self.dir)[0])

    def test_solo_en_consola_y_con_la_frase(self):
        with self.assertRaises(cr.RealBloqueado):
            cr.confirmar_en_consola(self.c, self.dir, entrada=lambda _: cr.FRASE, es_tty=False)
        with self.assertRaises(cr.RealBloqueado):
            cr.confirmar_en_consola(self.c, self.dir, entrada=lambda _: "sí", es_tty=True)
        cr.confirmar_en_consola(self.c, self.dir, entrada=lambda _: cr.FRASE, es_tty=True)
        self.assertTrue(cr.confirmacion_valida(self.c, self.dir)[0])

    def test_un_cambio_de_config_o_de_codigo_la_invalida(self):
        cr.confirmar_en_consola(self.c, self.dir, entrada=lambda _: cr.FRASE, es_tty=True)
        otra = json.loads(json.dumps(self.c))
        otra["piloto_real"]["riesgo_por_operacion_pct"] = 0.4
        self.assertFalse(cr.confirmacion_valida(otra, self.dir)[0])
        with open(os.path.join(self.dir, "riesgo.py"), "a", encoding="utf-8") as fh:
            fh.write("\n# cambio\n")
        ok, motivo = cr.confirmacion_valida(self.c, self.dir)
        self.assertFalse(ok)
        self.assertIn("otra huella", motivo)

    def test_no_levanta_el_cerrojo(self):
        cr.confirmar_en_consola(self.c, self.dir, entrada=lambda _: cr.FRASE, es_tty=True)
        with self.assertRaises(cr.RealBloqueado):
            cr.comprobar_arranque("real")

    def test_fuera_de_git(self):
        with open(os.path.join(RAIZ, ".gitignore"), encoding="utf-8") as fh:
            self.assertIn(cr.ARCHIVO_CONFIRMACION, fh.read())


if __name__ == "__main__":
    unittest.main()
