"""F4-04 (A2-S-016): pruebas de informe.py y comprobar.py (antes al 0 % y al 16 %). Sin red ni procesos externos."""

import contextlib
import io
import json
import os
import time
import unittest
import zipfile
from unittest import mock

import comprobar
import informe
from tests.comunes import ConCarpeta


def registro(tipo="real", r=1.0, moneda="ETH", lado="L", cierre="stop-loss", **extra):
    return dict({"tipo": tipo, "resultado_r": r, "moneda": moneda, "lado": lado, "cierre": cierre, "ts": 1_765_000_000,
                 "modulo": "ruptura", "origen": "simulado", "ballenas": []}, **extra)


def salida(fn, *a):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        res = fn(*a)
    return res, buf.getvalue()


class Informe(ConCarpeta):
    def test_tipo_de_cierre(self):
        self.assertEqual(informe.tipo_cierre({"cierre": "tiempo máximo (24 h)"}), "tiempo máximo")
        self.assertEqual(informe.tipo_cierre({"cierre": "salida de ballenas"}), "salida de las ballenas")
        self.assertEqual(informe.tipo_cierre({"cierre": "stop dinámico"}), "stop dinámico")
        self.assertEqual(informe.tipo_cierre({"cierre": "stop u objetivo", "resultado_r": 0.5}), "objetivo / stop en ganancia")
        self.assertEqual(informe.tipo_cierre({"cierre": "stop u objetivo", "resultado_r": -1}), "stop-loss")
        self.assertEqual(informe.tipo_cierre({"cierre": None}), "otros (límites, fallos)")

    def test_resumen_y_tabla(self):
        self.assertEqual(informe.resumen([]), "   —")
        texto = informe.resumen([1.0, -1.0, 2.0])
        self.assertIn("3 casos", texto)
        self.assertIn("67% ganadoras", texto)
        self.assertIn("+0.67 R", texto)
        _, out = salida(informe.tabla, "prueba", {"a": [1.0], "b": [2.0, 2.0]}, 2)
        self.assertIn("b", out)
        self.assertNotIn("  a ", out)
        _, out = salida(informe.tabla, "vacía", {}, 1)
        self.assertIn("aún sin datos", out)

    def test_sin_archivo(self):
        with mock.patch.object(informe, "RUTA", os.path.join(self.dir, "no_existe.json")):
            _, out = salida(informe.main)
        self.assertIn("Todavía no hay aprendizaje.json", out)

    def test_informe_completo(self):
        regs = [registro(r=1.5), registro(r=-1.0, lado="S", cierre="tiempo máximo"), registro(tipo="shadow", r=0.2),
                registro(tipo="backtest", r=9.0), registro(r=None)]
        regs += [registro(tipo="sombra", r=0.5 * (-1) ** i, motivos_descarte=["stop muy ajustado"], ballenas=["0xabc" * 3])
                 for i in range(4)]
        ruta = os.path.join(self.dir, "aprendizaje.json")
        with open(ruta, "w", encoding="utf-8") as fh:
            json.dump({"registros": regs}, fh)
        with mock.patch.object(informe, "RUTA", ruta):
            _, out = salida(informe.main)
        self.assertIn("Registros: 8 (1 siguiéndose ahora)", out)          # el de backtest no cuenta
        self.assertIn("Operaciones del bot (ficticias)", out)
        self.assertIn("stop muy ajustado", out)
        self.assertIn("Por dirección", out)
        self.assertIn("¿Aporta el filtro de aprendizaje?", out)
        self.assertNotIn("+9.0", out)


class Comprobar(ConCarpeta):
    def setUp(self):
        super().setUp()
        self._aqui = comprobar.AQUI
        comprobar.AQUI = self.dir
        comprobar.RESULTADOS.clear()
        self.addCleanup(setattr, comprobar, "AQUI", self._aqui)
        self.addCleanup(comprobar.RESULTADOS.clear)

    def correr(self, fn, *a):
        comprobar.RESULTADOS.clear()
        salida(fn, *a)
        return list(comprobar.RESULTADOS)

    def escribir(self, nombre, contenido):
        with open(os.path.join(self.dir, nombre), "w", encoding="utf-8") as fh:
            fh.write(contenido if isinstance(contenido, str) else json.dumps(contenido))

    def test_config_valida_e_invalida(self):
        import shutil
        raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        shutil.copy(os.path.join(raiz, "config.json"), os.path.join(self.dir, "config.json"))
        res = self.correr(comprobar.comprobar_config)
        self.assertTrue(res[0][0], res)
        self.escribir("config.json", {"modo": "inventado"})
        res = self.correr(comprobar.comprobar_config)
        self.assertEqual((res[0][0], res[0][1]), (False, True))

    @unittest.skipIf(os.name == "nt", "permisos POSIX")
    def test_permisos_de_env(self):
        self.escribir(".env", "X=1\n")
        os.chmod(os.path.join(self.dir, ".env"), 0o644)
        self.assertEqual(self.correr(comprobar.comprobar_permisos)[0][:2], (False, True))
        os.chmod(os.path.join(self.dir, ".env"), 0o600)
        self.assertTrue(self.correr(comprobar.comprobar_permisos)[0][0])

    def test_paquete_con_env(self):
        with zipfile.ZipFile(os.path.join(self.dir, "entrega.zip"), "w") as z:
            z.writestr("bot/.env", "X=1")
        with zipfile.ZipFile(os.path.join(self.dir, "limpio.zip"), "w") as z:
            z.writestr("bot/bot.py", "")
        res = {t: ok for ok, _, t in self.correr(comprobar.comprobar_permisos)}
        self.assertFalse(res["el paquete entrega.zip no contiene .env"])
        self.assertTrue(res["el paquete limpio.zip no contiene .env"])

    def test_copias(self):
        self.assertEqual(self.correr(comprobar.comprobar_copias)[0][:2], (False, False))   # sin configurar: aviso
        self.escribir(".copia.env", "")
        self.assertEqual(self.correr(comprobar.comprobar_copias)[0][:2], (False, True))    # sin ninguna hecha
        from datetime import datetime, timezone
        self.escribir(".ultima_copia", datetime.now(timezone.utc).isoformat())
        self.assertTrue(self.correr(comprobar.comprobar_copias)[0][0])
        self.escribir(".ultima_copia", "2020-01-01T00:00:00Z")
        self.assertFalse(self.correr(comprobar.comprobar_copias)[0][0])

    def test_salud(self):
        res = self.correr(comprobar.comprobar_salud, False)
        self.assertIsNone(res[0][0])                                            # desconocido, nunca «bien»
        self.assertEqual(self.correr(comprobar.comprobar_salud, True)[0][:2], (False, True))
        self.escribir("estado_sistema.json", {"latido_ts": time.time() - 3600, "estado_global": "fallido"})
        self.escribir("panel_latido.json", {"ts": time.time()})
        res = self.correr(comprobar.comprobar_salud, True)
        self.assertEqual(res[0][:2], (False, True))                             # latido viejo con el bot en marcha
        self.assertEqual(res[1][:2], (False, True))                             # estado global fallido: crítico
        self.assertTrue(res[2][0])                                              # el panel sí late
        self.escribir("estado_sistema.json", {"latido_ts": time.time(), "estado_global": "correcto"})
        self.assertTrue(all(ok for ok, _, _ in self.correr(comprobar.comprobar_salud, True)))

    def test_instancia_libre(self):
        self.assertFalse(salida(comprobar.comprobar_instancia, {"modo": "simulado"})[0])

    def test_servicios_sin_systemd(self):
        with mock.patch.object(comprobar.shutil, "which", return_value=None):
            res = self.correr(comprobar.comprobar_servicios)
        self.assertEqual(len(res), 1)
        self.assertTrue(res[0][0])

    def test_main_devuelve_1_con_un_critico(self):
        def critico(*a):
            comprobar.anotar(False, "fallo inventado")
        with mock.patch.multiple(comprobar, comprobar_config=lambda: None, comprobar_instancia=lambda c: False,
                                 comprobar_permisos=critico, comprobar_copias=lambda: None,
                                 comprobar_salud=lambda e: None, comprobar_servicios=lambda: None):
            codigo, out = salida(comprobar.main)
        self.assertEqual(codigo, 1)
        self.assertIn("1 PROBLEMA(S) CRÍTICO(S)", out)
        with mock.patch.multiple(comprobar, comprobar_config=lambda: None, comprobar_instancia=lambda c: False,
                                 comprobar_permisos=lambda: comprobar.anotar(None, "no sé"), comprobar_copias=lambda: None,
                                 comprobar_salud=lambda e: None, comprobar_servicios=lambda: None):
            comprobar.RESULTADOS.clear()
            codigo, out = salida(comprobar.main)
        self.assertEqual(codigo, 0)
        self.assertIn("no todo está confirmado", out)


if __name__ == "__main__":
    unittest.main()
