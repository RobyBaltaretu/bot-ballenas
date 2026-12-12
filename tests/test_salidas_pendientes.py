"""F1-01 (A2-E-001, A3-U-023): una salida que falla ya no se queda en «cerrando» para siempre.

Antes, si la lectura de la cuenta fallaba dentro de cerrar() o las IOC reduce-only no cerraban la posición, la operación
quedaba en «cerrando», sin objetivos, sin tiempo máximo, sin stop dinámico y sin que nadie lo reintentara. Ahora:
gestionar() la reintenta en cada ciclo con su causa original; al llegar al tope, congela el mercado y alerta (y el bot
abre un incidente); los objetivos se cancelan solo tras leer la cuenta; la vigilancia de liquidación sigue viéndola; la
portada y el Taller lo muestran.
"""
import os
import shutil
import tempfile
import time
import types
import unittest

from bot import Bot
from ejecucion import Ejecutor
from gestor import Gestor, salida_atascada
from ledger import Ledger, nuevo_trade_id
from observabilidad import Sistema
import taller
from tests.comunes import LOG, MercadoFalso, config, mover, nuevo_papel


class InfoQueFalla:
    """Info de la cuenta simulada cuya lectura de estado falla (502) las veces que se le diga."""

    def __init__(self, info):
        self._info = info
        self.fallos = 0

    def user_state(self, *a, **k):
        if self.fallos > 0:
            self.fallos -= 1
            raise ConnectionError("502 Bad Gateway (simulado)")
        return self._info.user_state(*a, **k)

    def __getattr__(self, n):
        return getattr(self._info, n)


def rechazar_ioc(papel, veces):
    """El exchange rechaza las IOC reduce-only de cierre las veces indicadas (None = siempre)."""
    original = papel.order
    cuenta = {"n": veces}

    def orden(name, is_buy, sz, px, tipo, reduce_only=False, cloid=None, builder=None):
        if reduce_only and (tipo.get("limit") or {}).get("tif") == "Ioc" and (cuenta["n"] is None or cuenta["n"] > 0):
            if cuenta["n"] is not None:
                cuenta["n"] -= 1
            return {"status": "ok", "response": {"type": "order", "data": {"statuses": [
                {"error": "Order could not immediately match against any resting orders. asset=1"}]}}}
        return original(name, is_buy, sz, px, tipo, reduce_only, cloid)
    papel.order = orden
    return cuenta


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="salidas-")
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.c = config(ordenes__entrada_limite=False)
        self.m = MercadoFalso()
        self.papel, info = nuevo_papel(self.dir, self.m)
        self.ledger = Ledger(os.path.join(self.dir, "registro"))
        self.estado = {"posiciones": {}}
        self.alertas = []
        self.ej = Ejecutor(self.papel, info, "simulado", self.ledger, "simulado", LOG, self.c["ordenes"], esperar=lambda s: None)
        meta = {a["name"]: a for a in self.m.meta()["universe"]}
        self.info = InfoQueFalla(info)
        self.g = Gestor(self.c, self.ej, self.info, "simulado", self.ledger, self.estado, meta, LOG, "simulado",
                        lambda t, s="info", tid=None: self.alertas.append((s, t)), lambda: None, None, esperar=lambda s: None)

    def abrir(self):
        sal = dict(self.c["salida"], trailing_sin_parcial=True, breakeven_tras_r=1.0, trailing_r=1.0)
        op = self.g.abrir({"trade_id": nuevo_trade_id(), "moneda": "ETH", "lado": "L", "tam": 0.05, "apalancamiento": 2,
                           "sl_pct": 2.0, "salida": sal, "duracion_min": 60, "estrategia": "prueba_1h", "version": "1",
                           "precio_ref": self.m.precios["ETH"], "riesgo_usd": 4.0, "motivo": "prueba"})
        self.assertEqual(op["estado"], "abierta")
        return op

    def eventos(self, tid, tipo):
        evs, _ = self.ledger.leer()
        return [e for e in evs if e.get("trade_id") == tid and e.get("tipo") == tipo]

    def tps_abiertos(self, op):
        return sum(1 for o in op["ordenes"].values() if o["rol"] in ("tp1", "tpf") and o["estado"] in ("abierta", "parcial"))

    def ciclo(self, op, ahora):
        self.papel.procesar()
        self.g.conciliar(self.m.precios)
        self.g.gestionar(op, self.m.precios["ETH"], ahora=ahora)


class ReintentoDelCierre(Base):
    def test_lectura_fallida_se_reintenta_y_cierra_por_tiempo_maximo(self):
        op = self.abrir()
        tid, tps = op["trade_id"], self.tps_abiertos(op)
        self.assertGreater(tps, 0)
        vence = op["abierta_ts"] + 2 * 3600
        self.info.fallos = 1                                     # la primera lectura dentro de cerrar() falla
        self.g.gestionar(op, self.m.precios["ETH"], ahora=vence)
        self.assertEqual(op["estado"], "cerrando")
        self.assertEqual(op["cierre_intentos"], 1)
        # Los objetivos NO se cancelan si no se ha podido leer la cuenta.
        self.assertEqual(self.tps_abiertos(op), tps)
        self.assertTrue(any("no pude leer la cuenta" in t for _, t in self.alertas))
        self.ciclo(op, vence + 30)
        self.assertNotIn("ETH", self.papel.d["posiciones"])
        self.assertNotIn("ETH", self.g.ops)
        cierres = self.eventos(tid, "cierre")
        self.assertEqual(len(cierres), 1)
        self.assertTrue(cierres[0]["causa"].startswith("tiempo máximo"))
        self.assertEqual(len(self.eventos(tid, "salida_solicitada")), 1)

    def test_ioc_rechazadas_se_reintentan_en_el_ciclo_siguiente(self):
        op = self.abrir()
        tid = op["trade_id"]
        rechazar_ioc(self.papel, 3)                              # los tres deslizamientos del primer intento
        vence = op["abierta_ts"] + 2 * 3600
        self.g.gestionar(op, self.m.precios["ETH"], ahora=vence)
        self.assertEqual(op["estado"], "cerrando")
        self.assertIn("ETH", self.papel.d["posiciones"])
        self.ciclo(op, vence + 30)
        self.assertNotIn("ETH", self.papel.d["posiciones"])
        self.assertTrue(self.eventos(tid, "cierre")[0]["causa"].startswith("tiempo máximo"))

    def test_tope_congela_alerta_espera_y_al_cerrar_descongela(self):
        op = self.abrir()
        tid = op["trade_id"]
        control = rechazar_ioc(self.papel, None)                 # el exchange rechaza siempre
        tope = self.c["ordenes"]["cierre_intentos_max"]
        espera = self.c["ordenes"]["cierre_reintento_tras_tope_seg"]
        t = op["abierta_ts"] + 2 * 3600
        for i in range(tope):
            self.ciclo(op, t + i)
        self.assertEqual(op["estado"], "cerrando")
        self.assertEqual(op["cierre_intentos"], tope)
        self.assertEqual(self.ej.congelados["ETH"]["tipo"], "cierre")
        self.assertTrue(any(e.get("clase") == "salida_atascada" for e in self.eventos(tid, "alerta")))
        # Tras el tope no se martillea: dentro de la espera no se envía nada.
        enviadas = len(self.eventos(tid, "orden_enviada"))
        self.ciclo(op, t + tope + 1)
        self.assertEqual(len(self.eventos(tid, "orden_enviada")), enviadas)
        self.assertEqual(op["cierre_intentos"], tope)
        # Pasada la espera, se reintenta; si el exchange ya acepta, cierra y el mercado se descongela.
        control["n"] = 0
        self.ciclo(op, t + tope + espera + 1)
        self.assertNotIn("ETH", self.papel.d["posiciones"])
        self.assertNotIn("ETH", self.ej.congelados)
        self.assertTrue(self.eventos(tid, "cierre")[0]["causa"].startswith("tiempo máximo"))

    def test_liquidacion_sigue_vigilada_en_cerrando(self):
        op = self.abrir()
        rechazar_ioc(self.papel, None)
        self.g.cerrar(op, "prueba", ahora=time.time())
        self.assertEqual(op["estado"], "cerrando")
        op["cierre_proximo_ts"] = time.time() + 3600
        cuenta = {"posiciones": {"ETH": {"lado": "L", "tam": op["tam"], "notional": op["tam"] * 3900.0,
                                         "liq": op["sl"] + 1.0}}}
        self.g.vigilar_liquidacion(cuenta)
        self.assertIn("ETH", self.g.riesgo_liquidacion)
        self.assertEqual(op["cierre_proximo_ts"], 0)            # sin esperas: se reintenta enseguida
        self.assertEqual(op["estado"], "cerrando")


class Avisos(unittest.TestCase):
    def test_salida_atascada(self):
        ahora = 1_000_000.0
        self.assertIsNone(salida_atascada({"estado": "abierta"}, ahora + 10, ahora, 15))
        self.assertIsNone(salida_atascada({"estado": "cerrando", "cerrando_desde_ts": ahora - 5}, ahora + 99, ahora, 15))
        r = salida_atascada({"estado": "cerrando", "cerrando_desde_ts": ahora - 600, "causa_pendiente": "tiempo máximo (4 h)",
                             "cierre_intentos": 5, "cierre_ultimo_fallo": "x"}, ahora + 99, ahora, 15)
        self.assertEqual(r["gravedad"], "mal")
        self.assertIn("tiempo máximo", r["motivo"])
        self.assertIn("congelado", r["motivo"])
        self.assertEqual(salida_atascada({"estado": "cerrando", "cierre_intentos": 2}, 0, ahora, 15)["gravedad"], "mal")
        vencida = salida_atascada({"estado": "abierta"}, ahora - 3600, ahora, 15)
        self.assertEqual(vencida["gravedad"], "mal")
        self.assertIn("tiempo máximo", vencida["motivo"])

    def test_taller_salidas_pendientes(self):
        bot = {"conciliacion_ts": 100.0, "conciliacion_ok": True, "posiciones": [
            {"moneda": "ETH", "estado": "cerrando", "stop_verificado": True,
             "salida_atascada": {"gravedad": "mal", "motivo": "la salida (tiempo máximo) sigue pendiente"}}]}
        chk = {x["id"]: x for x in taller._proteccion({}, bot, 120.0)}
        self.assertEqual(chk["salidas"]["estado"], "mal")
        self.assertIn("ETH", chk["salidas"]["resumen"])
        bot["posiciones"][0].pop("salida_atascada")
        self.assertEqual({x["id"]: x for x in taller._proteccion({}, bot, 120.0)}["salidas"]["estado"], "aviso")
        bot["posiciones"] = []
        self.assertEqual({x["id"]: x for x in taller._proteccion({}, bot, 120.0)}["salidas"]["estado"], "ok")

    def test_incidente_al_tope_y_resuelto_al_cerrar(self):
        d = tempfile.mkdtemp(prefix="salidas-inc-")
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        sis = Sistema(d)
        op = {"moneda": "ETH", "estado": "cerrando", "cierre_intentos": 5, "causa_pendiente": "tiempo máximo (4 h)",
              "cierre_ultimo_fallo": "las órdenes de cierre no cerraron la posición"}
        falso = types.SimpleNamespace(c=config(), estado={"posiciones": {"ETH": op}}, sistema=sis, _salidas_atascadas=set())
        Bot._vigilar_salidas(falso)
        activos = [i for i in sis.incidentes if i["estado"] == "activo"]
        self.assertEqual([i["clave"] for i in activos], ["salida_atascada:ETH"])
        falso.estado["posiciones"] = {}
        Bot._vigilar_salidas(falso)
        self.assertFalse([i for i in sis.incidentes if i["estado"] == "activo"])


if __name__ == "__main__":
    unittest.main()
