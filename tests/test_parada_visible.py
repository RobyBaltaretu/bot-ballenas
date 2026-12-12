"""F1-02 (A2-E-008, A2-E-014, A3-U-025, A2-S-007): la parada experimental es proporcionada, visible y se revisa desde
el Taller; las alertas del Alertador llegan al panel y al feed aunque no haya Telegram, y cada tipo del catálogo tiene
quien lo emita."""
import ast
import json
import os
import shutil
import tempfile
import unittest

import alertas
import parada_experimental as pe
import taller
from ejecucion import Ejecutor
from gestor import Gestor
from ledger import Ledger
from riesgo import limites_efectivos
from tests import test_bot as tb
from tests.comunes import LOG, MercadoFalso, config, nuevo_papel
from tests.test_panel_observabilidad import Panel

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class CorteDeRed(unittest.TestCase):
    """El escenario de 2A_parada_por_degradado.py: 5 lecturas fallidas -> degradado; luego la red vuelve."""

    def test_en_simulado_no_queda_parada_tras_recuperarse(self):
        d = tempfile.mkdtemp(prefix="parada-red-")
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        c = config()
        m = MercadoFalso()
        papel, info = nuevo_papel(d, m)
        led = Ledger(os.path.join(d, "registro"))
        ej = Ejecutor(papel, info, "simulado", led, "simulado", LOG, c["ordenes"], esperar=lambda s: None)
        g = Gestor(c, ej, info, "simulado", led, {"posiciones": {}}, {a["name"]: a for a in m.meta()["universe"]}, LOG,
                   "simulado", lambda *a, **k: None, lambda: None, None, esperar=lambda s: None)
        bueno = g.info

        class Caida:
            def __getattr__(self, _):
                raise ConnectionError("502 Bad Gateway (simulado)")
        g.info = Caida()
        for _ in range(ej.umbral):
            g.leer()
        self.assertTrue(ej.degradado)
        estado = {"saldo_inicio_dia": 1000, "saldo_inicio_semana": 1000, "saldo_maximo": 1000}
        m1 = pe.motivos(estado, 1000, c, limites_efectivos(c), ej.degradado, {})
        self.assertNotIn("error", m1)                         # en simulado no para
        nuevos = pe.nuevos(m1, pe.estado_parada(led.leer()[0])["reconocidos"])
        if nuevos:
            pe.activar(led, "simulado", {k: m1[k] for k in nuevos})
        g.info = bueno
        for _ in range(3):
            g.leer()
        self.assertIsNone(ej.degradado)
        self.assertFalse(pe.estado_parada(led.leer()[0])["activa"])
        # En real sigue igual que antes: un error persistente para.
        self.assertIn("error", pe.motivos(estado, 1000, c, limites_efectivos(c), "5 errores", {}, modo="real"))


class ParadaVisible(tb.BotShadowYSimulado):
    def _bot(self):
        b, ledger = self.nuevo("simulado")
        b.leer_precios()
        b.conciliacion_ok = b.conciliacion_inicial()
        b.c["ordenes"]["entrada_limite"] = False
        return b, ledger

    def test_con_parada_activa_el_panel_no_dice_operando_y_al_revisar_vuelve(self):
        b, ledger = self._bot()
        eq = b.equity()[0]
        b.estado["saldo_maximo"] = eq * 2                     # caída del 50 %: parada
        b.procesar_candidatas([self.candidata()])
        self.assertEqual(b.estado["posiciones"], {})
        self.assertTrue(any("parada experimental" in x for x in b.bloqueos), b.bloqueos)
        b.escribir_panel()
        with open(os.path.join(self.dir, "panel_datos.json"), encoding="utf-8") as fh:
            pd = json.load(fh)
        self.assertFalse(pd["operando"])
        self.assertTrue(pd["parada"]["activa"])
        self.assertIn("caida", pd["parada"]["motivos"])
        self.assertEqual(pd["parada"]["confirmacion"], pe.CONFIRMACION)
        # El Taller la muestra con su arreglo (escribiendo la confirmación).
        chk = {x["id"]: x for x in taller._proteccion({}, pd, pd["ts"])}
        self.assertEqual(chk["parada"]["estado"], "mal")
        self.assertEqual(chk["parada"]["arreglo"]["cmd"], "/revisarparada")
        self.assertEqual(chk["parada"]["arreglo"]["escribir"], pe.CONFIRMACION)
        self.assertNotEqual(chk["bloqueos"]["estado"], "ok")
        # Revisada: todo vuelve a ok.
        ok, msg = b.ejecutar_comando({"cmd": "/revisarparada", "args": [pe.CONFIRMACION], "origen": "panel"})
        self.assertTrue(ok, msg)
        b.estado["saldo_maximo"] = eq
        b.procesar_candidatas([])
        b.escribir_panel()
        with open(os.path.join(self.dir, "panel_datos.json"), encoding="utf-8") as fh:
            pd = json.load(fh)
        self.assertFalse(pd["parada"]["activa"])
        self.assertFalse(any("parada experimental" in x for x in pd["bloqueos"]))
        self.assertEqual({x["id"]: x for x in taller._proteccion({}, pd, pd["ts"])}["parada"]["estado"], "ok")

    def test_alertas_llegan_al_panel_y_al_feed_sin_telegram(self):
        b, _ = self._bot()
        self.assertFalse(b.tg.activo)
        b._alertador().emitir("stop_ausente", "ETH", "ETH: stop no verificado")
        self.assertTrue(any("stop no verificado" in m for _, _, m, _ in b.alertas))
        if b.feed.activo:
            evs = [e for e in b.feed.recientes() if e.get("fuente") == "alertador"] if hasattr(b.feed, "recientes") else None
            if evs is not None:
                self.assertTrue(evs)

    def test_vigilancia_emite_y_resuelve(self):
        b, _ = self._bot()
        enviados = []
        b._alertas = alertas.Alertador(lambda t, g: enviados.append((g, t)))
        b.ej.degradado = "5 errores seguidos"
        b._vigilar_alertas(b.equity()[0], ahora=1000.0)
        self.assertEqual(enviados, [])                         # periodo de gracia
        b._vigilar_alertas(b.equity()[0], ahora=1000.0 + b.ALERTA_GRACIA_S)
        self.assertTrue(any("error_persistente" in t or "degradada" in t for _, t in enviados), enviados)
        n = len(enviados)
        b._vigilar_alertas(b.equity()[0], ahora=1000.0 + b.ALERTA_GRACIA_S + 30)
        self.assertEqual(len(enviados), n)                     # no repite en cada ciclo
        b.ej.degradado = None
        b._vigilar_alertas(b.equity()[0], ahora=1000.0 + b.ALERTA_GRACIA_S + 60)
        self.assertTrue(enviados[-1][1].startswith("[RESUELTA]"))


class CadaTipoTieneEmisor(unittest.TestCase):
    def test_catalogo(self):
        with open(os.path.join(AQUI, "bot.py"), encoding="utf-8") as fh:
            arbol = ast.parse(fh.read())
        emitidos = set()
        for nodo in ast.walk(arbol):
            # ("tipo", clave) en _condiciones_alerta y emitir("tipo", ...) en el resto del bot
            if isinstance(nodo, ast.Tuple) and nodo.elts and isinstance(nodo.elts[0], ast.Constant):
                emitidos.add(nodo.elts[0].value)
            if isinstance(nodo, ast.Call) and getattr(nodo.func, "attr", None) == "emitir" and nodo.args \
                    and isinstance(nodo.args[0], ast.Constant):
                emitidos.add(nodo.args[0].value)
        faltan = set(alertas.CATALOGO) - emitidos
        self.assertFalse(faltan, f"tipos del catálogo sin emisor: {faltan}")


class PanelRevisarParada(Panel):
    def test_revisarparada_solo_local_y_con_confirmacion(self):
        import panel
        self.assertIn("/revisarparada", panel.COMANDOS_TALLER)
        st, r = self.post({"cmd": "/revisarparada"})
        self.assertEqual(st, 400, r)
        st, r = self.post({"cmd": "/revisarparada", "confirmacion": pe.CONFIRMACION})
        self.assertEqual(st, 202, r)
        with open(os.path.join(self.dir, "comandos_panel.json"), encoding="utf-8") as fh:
            orden = json.load(fh)[-1]
        self.assertEqual(orden["cmd"], "/revisarparada")
        self.assertEqual(orden["args"], [pe.CONFIRMACION])


def load_tests(loader, estandar, patron):
    """Solo las pruebas de este archivo (las clases base de test_bot y del panel traen las suyas)."""
    suite = unittest.TestSuite()
    for cls in (CorteDeRed, ParadaVisible, CadaTipoTieneEmisor, PanelRevisarParada):
        for nombre in sorted(cls.__dict__):
            if nombre.startswith("test"):
                suite.addTest(cls(nombre))
    return suite


if __name__ == "__main__":
    unittest.main()
