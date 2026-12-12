"""P08-T03: parada experimental persistente. Salta con un límite, todo vuelve a sombra y no se reinicia sola: ni al
reiniciar, ni borrando estado.json, ni cambiando la hora; solo una revisión explícita la levanta."""
import os
import unittest
from unittest import mock

import parada_experimental as pe
from ledger import Ledger
from tests import test_bot as tb


class Logica(unittest.TestCase):
    def test_motivos_por_clave(self):
        from tests.comunes import config
        c = config()
        est = {"saldo_inicio_dia": 100, "saldo_inicio_semana": 100, "saldo_maximo": 140}
        m = pe.motivos(est, 90, c, c["riesgo"], degradado="5 errores", conciliacion={"fuera_de_tolerancia": True,
                                                                                    "diferencia_usd": -20}, modo="real")
        self.assertEqual(sorted(m), ["caida", "dia", "divergencia", "error"])
        # F1-02 (A2-E-008): en simulado un error de ejecución no deja una parada persistente.
        m = pe.motivos(est, 90, c, c["riesgo"], degradado="5 errores", conciliacion={"fuera_de_tolerancia": True,
                                                                                    "diferencia_usd": -20}, modo="simulado")
        self.assertEqual(sorted(m), ["caida", "dia", "divergencia"])

    def test_estado_desde_el_ledger_y_reconocidos(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            L = Ledger(d)
            self.assertFalse(pe.estado_parada(L.leer()[0])["activa"])
            pe.activar(L, "simulado", {"dia": "pérdida"})
            self.assertTrue(pe.estado_parada(Ledger(d).leer()[0])["activa"])          # otro proceso la ve
            pe.revisar(L, "simulado", "panel", {"dia": "pérdida"})
            e = pe.estado_parada(Ledger(d).leer()[0])
            self.assertFalse(e["activa"])
            self.assertEqual(e["reconocidos"], {"dia"})
            self.assertEqual(pe.nuevos({"dia": "x", "caida": "y"}, e["reconocidos"]), ["caida"])


class EnElBot(tb.BotShadowYSimulado):
    def _bot(self):
        b, ledger = self.nuevo("simulado")
        b.leer_precios()
        b.conciliacion_ok = b.conciliacion_inicial()
        b.c["ordenes"]["entrada_limite"] = False
        return b, ledger

    def test_salta_vuelve_a_sombra_y_persiste_hasta_revisar(self):
        b, ledger = self._bot()
        eq = b.equity()[0]
        b.estado["saldo_maximo"] = eq * 2                          # caída del 50 % > 25 %
        b.procesar_candidatas([self.candidata()])
        self.assertEqual(b.estado["posiciones"], {})
        dec = [e for e in ledger.leer()[0] if e["tipo"] == "decision"][-1]
        self.assertTrue(any("parada experimental" in m for m in dec["motivos"]), dec["motivos"])
        # la causa desaparece, se borra el estado y se cambia la hora: sigue parada
        b.estado["saldo_maximo"] = eq
        b2, _ = self.nuevo("simulado")
        b2.estado = {k: v for k, v in b2.estado.items() if k in ("posiciones", "shadow_abiertas", "enfriamiento")}
        with mock.patch("time.time", return_value=4_000_000_000.0):
            self.assertTrue(b2._parada_experimental(b2.equity()[0])["activa"])
        ok, _ = b2.ejecutar_comando({"cmd": "/revisarparada", "args": []})
        self.assertFalse(ok)                                       # sin confirmación no se levanta
        ok, msg = b2.ejecutar_comando({"cmd": "/revisarparada", "args": [pe.CONFIRMACION], "origen": "panel"})
        self.assertTrue(ok, msg)
        self.assertFalse(b2._parada_experimental(b2.equity()[0])["activa"])
        b3, _ = self.nuevo("simulado")                             # tras reiniciar sigue revisada
        self.assertFalse(b3._parada_experimental(b3.equity()[0])["activa"])

    def test_un_motivo_ya_revisado_no_vuelve_a_parar_pero_uno_nuevo_si(self):
        b, ledger = self._bot()
        eq = b.equity()[0]
        b.estado["saldo_maximo"] = eq * 2
        self.assertTrue(b._parada_experimental(eq)["activa"])
        b.ejecutar_comando({"cmd": "/revisarparada", "args": [pe.CONFIRMACION], "origen": "panel"})
        self.assertFalse(b._parada_experimental(eq)["activa"])     # la caída sigue, pero ya se revisó
        b.estado["saldo_inicio_dia"] = eq * 2                     # pérdida del día del 50 %: motivo nuevo
        self.assertTrue(b._parada_experimental(eq)["activa"])      # un motivo nuevo vuelve a parar


class AlertaDeParada(tb.BotShadowYSimulado):
    def test_la_parada_avisa_una_vez_por_el_alertador(self):
        b, _ = self.nuevo("simulado")
        b.leer_precios()
        b.conciliacion_ok = b.conciliacion_inicial()
        enviados = []
        b.tg.enviar = lambda texto, sev="info": enviados.append((sev, texto))
        eq = b.equity()[0]
        b.estado["saldo_maximo"] = eq * 2
        b._parada_experimental(eq)
        b._parada_experimental(eq)                                  # sigue activa: no repite
        self.assertEqual(len(enviados), 1)
        self.assertEqual(enviados[0][0], "error")
        self.assertIn("revisarparada", enviados[0][1])


def load_tests(loader, estandar, patron):
    import unittest as u
    suite = u.TestSuite()
    for cls in (Logica, EnElBot, AlertaDeParada):
        for nombre in sorted(cls.__dict__):
            if nombre.startswith("test"):
                suite.addTest(cls(nombre))
    return suite
