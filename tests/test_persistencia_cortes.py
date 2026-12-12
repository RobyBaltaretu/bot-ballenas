"""F1-03 (A2-E-002..007, A1-Q-021): un corte o un reinicio no congelan mercados, no duplican stops y no pierden
eventos contables. Reproduce los escenarios de 2A_reinicios.py (auditoría de diciembre de 2026) con el «proceso» que
muere en un punto concreto (una BaseException, que el bot no captura) y un Gestor NUEVO con lo último guardado."""
import json
import os
import shutil
import tempfile
import unittest

import bot
import curva_valor
import papel as papel_mod
import revision_proceso
import trazabilidad
from ejecucion import Ejecutor
from feed import Feed
from gestor import Gestor
from ledger import Ledger, cierres_unicos, nuevo_trade_id
from papel import CuentaPapel, InfoConPapel, PapelDanado
from tests.comunes import LOG, MercadoFalso, config, mover


class Corte(BaseException):
    """El proceso muere en ese instante."""


class Mundo:
    def __init__(self, carpeta, **cambios):
        self.carpeta = carpeta
        self.c = config(ordenes__entrada_limite=False, **cambios)
        self.m = MercadoFalso()
        self.disco = None
        self.alertas = []
        self.arrancar({"posiciones": {}})

    def guardar(self):
        self.disco = json.dumps(self.estado)

    def arrancar(self, estado):
        self.papel = CuentaPapel(self.m, os.path.join(self.carpeta, "papel.json"), 1000.0, 0.00015, 0.00045, LOG)
        self.info = InfoConPapel(self.m, self.papel, "simulado")
        self.ledger = Ledger(os.path.join(self.carpeta, "registro"))
        self.estado = estado
        ej = Ejecutor(self.papel, self.info, "simulado", self.ledger, "simulado", LOG, self.c["ordenes"],
                      esperar=lambda s: None)
        meta = {a["name"]: a for a in self.m.meta()["universe"]}
        self.g = Gestor(self.c, ej, self.info, "simulado", self.ledger, self.estado, meta, LOG, "simulado",
                        lambda t, s="info", tid=None: self.alertas.append((s, t)), self.guardar, None,
                        esperar=lambda s: None)

    def reiniciar(self):
        self.arrancar(json.loads(self.disco) if self.disco else {"posiciones": {}})

    def cortar_en(self, predicado):
        original = self.papel.order

        def orden(name, is_buy, sz, px, tipo, reduce_only=False, cloid=None, builder=None):
            if predicado(tipo, reduce_only):
                original(name, is_buy, sz, px, tipo, reduce_only, cloid)
                raise Corte("corte después de enviar, sin respuesta")
            return original(name, is_buy, sz, px, tipo, reduce_only, cloid)
        self.papel.order = orden

    def plan(self):
        return {"trade_id": nuevo_trade_id(), "moneda": "ETH", "lado": "L", "tam": 0.05, "apalancamiento": 2,
                "sl_pct": 2.0, "salida": dict(self.c["salida"], breakeven_tras_r=1.0), "duracion_min": 600,
                "estrategia": "prueba_1h", "version": "1", "precio_ref": self.m.precios["ETH"], "riesgo_usd": 4.0,
                "motivo": "prueba"}

    def stops(self):
        return [round(o["sz"], 6) for o in self.papel.d["ordenes"] if o["coin"] == "ETH" and o["tipo"] == "stop"]

    def conciliar(self, n=3):
        for _ in range(n):
            self.papel.procesar()
            self.g.conciliar(self.m.precios)

    def causas(self):
        return [e.get("causa") for e in self.ledger.leer()[0] if e.get("tipo") == "cierre"]


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="cortes-")
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)


class OrdenesPropiasTrasUnCorte(Base):
    def test_R4_stop_puesto_sin_guardar_se_adopta(self):
        w = Mundo(self.dir)
        w.cortar_en(lambda tipo, ro: "trigger" in tipo)
        with self.assertRaises(Corte):
            w.g.abrir(w.plan())
        self.assertFalse(json.loads(w.disco)["posiciones"]["ETH"].get("stop_cloid"))
        w.reiniciar()
        w.conciliar()
        self.assertEqual(w.stops(), [0.05])                    # un solo stop (antes, dos)
        self.assertEqual(w.g.ej.congelados, {})                 # sin congelar (antes, «otra instancia»)
        op = w.estado["posiciones"]["ETH"]
        self.assertTrue(op.get("stop_cloid"))
        # R4b: con el precio a favor, la gestión sigue (sin pérdidas).
        px0 = w.m.precios["ETH"]
        for i in range(10):
            mover(w.papel, w.m, "ETH", px0 * (1 + 0.005 * (i + 1)))
            w.papel.procesar()
            w.g.conciliar(w.m.precios)
            w.g.gestionar(op, w.m.precios["ETH"])
        self.assertTrue(op.get("en_breakeven"))
        self.assertEqual(len(w.stops()), 1)

    def test_R5c_ampliacion_cortada_se_completa(self):
        w = Mundo(self.dir, piramide__activa=True)
        op = w.g.abrir(w.plan())
        w.guardar()
        w.cortar_en(lambda tipo, ro: not ro and (tipo.get("limit") or {}).get("tif") == "Ioc")
        with self.assertRaises(Corte):
            w.g.ampliar(op, 0.025, "prueba")
        self.assertTrue(json.loads(w.disco)["posiciones"]["ETH"].get("ampliacion_intentada"))   # guardado antes
        w.reiniciar()
        w.conciliar(5)
        self.assertEqual(w.g.ej.congelados, {})
        self.assertEqual(w.stops(), [0.075])                   # un stop que cubre toda la posición
        self.assertAlmostEqual(w.estado["posiciones"]["ETH"]["tam"], 0.075)


class CausaDelCierre(Base):
    def test_R6_cierre_cortado_conserva_la_causa(self):
        w = Mundo(self.dir)
        op = w.g.abrir(w.plan())
        w.guardar()
        w.cortar_en(lambda tipo, ro: ro and (tipo.get("limit") or {}).get("tif") == "Ioc")
        with self.assertRaises(Corte):
            w.g.cerrar(op, "tiempo máximo (prueba)")
        self.assertEqual(json.loads(w.disco)["posiciones"]["ETH"]["estado"], "cerrando")
        w.reiniciar()
        w.conciliar()
        self.assertEqual(w.causas(), ["tiempo máximo (prueba)"])

    def test_R6b_cierre_escrito_y_corte_no_se_duplica(self):
        w = Mundo(self.dir)
        op = w.g.abrir(w.plan())
        w.guardar()
        reg = w.ledger.registrar

        def registrar(tipo, *a, **k):
            r = reg(tipo, *a, **k)
            if tipo == "cierre":
                raise Corte("corte tras escribir el cierre")
            return r
        w.ledger.registrar = registrar
        with self.assertRaises(Corte):
            w.g.cerrar(op, "tiempo máximo (prueba)")
        w.reiniciar()
        w.conciliar()
        self.assertEqual(w.causas(), ["tiempo máximo (prueba)"])
        self.assertNotIn("ETH", w.estado["posiciones"])


class Ledger_(Base):
    def test_R9_linea_cortada_no_arrastra_a_la_siguiente(self):
        led = Ledger(os.path.join(self.dir, "registro"))
        led.registrar("alerta", None, "simulado", mensaje="uno")
        with open(led.ruta, "a", encoding="utf-8") as fh:
            fh.write('{"v":2,"id":"cortado","ts":"2026-12-01T00:00:00.000Z","tipo":"fill","trade_id":"t')
        ev = led.registrar("fill", "t-buena", "simulado", moneda="ETH", rol="entrada", fill_id="f1", sz=1.0, px=10.0)
        evs, problemas = led.leer()
        self.assertIn(ev["id"], [e["id"] for e in evs])
        self.assertEqual(len(problemas), 1)

    def test_R10_rotacion_bloqueada_se_aplaza(self):
        led = Ledger(os.path.join(self.dir, "registro"))
        led.registrar("alerta", None, "simulado", mensaje="uno")
        led.max_bytes = 10
        original = os.replace

        def replace(a, b):
            raise PermissionError(13, "Acceso denegado (simulado)")
        os.replace = replace
        try:
            import compat
            dormir = compat.time.sleep
            compat.time.sleep = lambda s: None
            try:
                led.registrar("orden_estado", "t1", "simulado", moneda="ETH", rol="stop", estado="abierta")
            finally:
                compat.time.sleep = dormir
        finally:
            os.replace = original
        self.assertIn("aplazada", led.ultimo_error)
        self.assertTrue(any(e["tipo"] == "orden_estado" for e in led.leer()[0]))

    def test_todas_las_lecturas_cuentan_el_mismo_cierre(self):
        led = Ledger(os.path.join(self.dir, "registro"))
        tid = "op-1"
        led.registrar("senal", tid, "simulado", moneda="ETH", lado="L", estrategia="x_4h")
        led.registrar("fill", tid, "simulado", moneda="ETH", rol="entrada", fill_id="f1", sz=1.0, px=10.0, lado="L")
        for causa, pnl in (("tiempo máximo", 5.0), ("stop-loss", -3.0)):      # el segundo: repetido tras un corte
            led.registrar("cierre", tid, "simulado", moneda="ETH", causa=causa, pnl_neto=pnl, r_neto=pnl / 4,
                          cierre_id=f"{tid}:cierre")
        evs, _ = led.leer()
        self.assertEqual(len(cierres_unicos(evs)), 1)
        self.assertEqual(curva_valor.cierres_del_ledger(evs)[0][1], 5.0)
        self.assertEqual(len(curva_valor.cierres_del_ledger(evs)), 1)
        self.assertEqual(trazabilidad.fichas(evs)[tid]["t_cierre"], cierres_unicos(evs)[0]["ts"])
        op = led.operaciones()[0][tid]
        self.assertEqual(op.get("causa_salida"), "tiempo máximo")
        n = revision_proceso.nota(op)
        self.assertIsNotNone(n)
        f = Feed(os.path.join(self.dir, "feed"))
        publicados = [f.desde_ledger(e) for e in evs if e["tipo"] == "cierre"]
        self.assertEqual(sum(1 for p in publicados if p), 1)


class EstadoYPapelDanados(Base):
    def test_R7d_segundo_arranque_tampoco_arranca_a_ciegas(self):
        ruta = os.path.join(self.dir, "estado.json")
        with open(ruta, "w", encoding="utf-8") as fh:
            fh.write('{"posiciones": {"ETH": {"trade_id": "t1"}')        # cortado, sin .bak
        with self.assertRaises(bot.EstadoDanado):
            bot.cargar_estado_seguro(ruta)
        with self.assertRaises(bot.EstadoDanado):                       # antes: arrancaba con el estado vacío
            bot.cargar_estado_seguro(ruta)
        # Con una copia buena, arranca con ella.
        with open(ruta + ".bak", "w", encoding="utf-8") as fh:
            json.dump({"posiciones": {"ETH": {"trade_id": "t1"}}}, fh)
        self.assertEqual(bot.cargar_estado_seguro(ruta)["posiciones"]["ETH"]["trade_id"], "t1")

    def test_R8_papel_danado_usa_la_copia_o_no_arranca(self):
        ruta = os.path.join(self.dir, "papel.json")
        m = MercadoFalso()
        p = CuentaPapel(m, ruta, 1000.0, 0.00015, 0.00045, LOG)
        p.d["efectivo"] = 987.0
        p._bak_ts = 0.0
        p._guardar()
        self.assertTrue(os.path.exists(ruta + ".bak"))
        with open(ruta, "w", encoding="utf-8") as fh:
            fh.write('{"efectivo": 9')                                 # cortado
        p2 = CuentaPapel(m, ruta, 1000.0, 0.00015, 0.00045, LOG)
        self.assertEqual(p2.d["efectivo"], 987.0)
        self.assertTrue(any(f.startswith("papel.json.danado-") for f in os.listdir(self.dir)))
        os.remove(ruta + ".bak")
        open(ruta, "w").close()                                          # vacío y sin copia
        with self.assertRaises(PapelDanado):
            papel_mod.CuentaPapel(m, ruta, 1000.0, 0.00015, 0.00045, LOG)
        self.assertTrue(os.path.exists(ruta))                           # el original no se toca


if __name__ == "__main__":
    unittest.main()
