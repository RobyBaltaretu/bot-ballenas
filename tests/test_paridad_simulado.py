"""F2-08 · Paridad del simulado con Hyperliquid (auditoría integral de diciembre de 2026).

- A2-E-010: tras un parón de más de 5 000 min, las velas de 1 min se piden por páginas; si el principio del hueco no se
  puede cubrir, queda marcado como incompleto en huecos_recuperados.
- A2-E-012: el funding de la hora que termina se paga con la tasa PAGADA (fundingHistory), no con la predicha.
- A1-Q-019: la paridad simulado ↔ laboratorio normaliza la causa, usa la salida guardada en la operación, separa las
  ampliaciones, da el desglose por causa con IC y sale en cada laboratorio.
- A3-I-018: equivalencia por moneda entre las velas de Hyperliquid archivadas y la fuente externa del laboratorio.
"""
import json
import math
import os
import shutil
import tempfile
import time
import unittest
from unittest import mock

import paridad_lab as pl
import papel as pp
from tests import comunes
from tests.comunes import ConCarpeta, MercadoFalso, mover, nuevo_papel

MIN = 60_000


class MercadoHL(MercadoFalso):
    """Velas de 1 min como Hyperliquid: como mucho 5 000 por petición y las MÁS RECIENTES del rango. 'retencion' limita
    cuántas guarda el servidor (Hyperliquid solo guarda las 5 000 últimas de cada intervalo)."""

    def __init__(self):
        super().__init__()
        self.velas = []
        self.retencion = None
        self.peticiones = 0

    def candles_snapshot(self, moneda, intervalo, desde, hasta):
        self.peticiones += 1
        guardadas = self.velas[-self.retencion:] if self.retencion else self.velas
        rango = [v for v in guardadas if desde <= v["t"] <= hasta]
        return rango[-5000:]


class HuecoLargo(ConCarpeta):
    def setUp(self):
        super().setUp()
        self.m = MercadoHL()
        self.papel, _ = nuevo_papel(self.dir, self.m)
        self.papel.order("ETH", True, 1.0, 4100.0, {"limit": {"tif": "Ioc"}})
        self.papel.order("ETH", False, 1.0, 3500.0, {"trigger": {"triggerPx": 3900.0, "isMarket": True, "tpsl": "sl"}},
                         reduce_only=True)
        self.papel.procesar()
        dias = 6
        ahora = int(time.time() * 1000)
        self.inicio = (ahora // MIN - dias * 1440) * MIN
        self.papel.d["ultimo_proceso_ms"] = self.inicio
        for o in self.papel.d["ordenes"]:
            o["ts"] = self.inicio - 5 * MIN
        # 6 días de velas tranquilas a 4000; en el minuto 30 una mecha cruza el stop (3900) y el precio vuelve.
        for k in range(1, dias * 1440):
            lo = 3880.0 if k == 30 else 3995.0
            self.m.velas.append({"t": self.inicio + k * MIN, "o": "4000", "h": "4005", "l": str(lo), "c": "4000"})
        mover(self.papel, self.m, "ETH", 4000.0)

    def test_hueco_de_6_dias_se_cubre_entero(self):
        self.papel.procesar()
        self.assertNotIn("ETH", self.papel.d["posiciones"])       # la mecha del principio del hueco se repasó
        rec = self.papel.d["huecos_recuperados"]
        self.assertEqual([r["tipo"] for r in rec], ["stop"])
        self.assertEqual(rec[0]["vela_ms"], self.inicio + 30 * MIN)
        self.assertAlmostEqual(rec[0]["px"], 3900.0)
        self.assertGreater(self.m.peticiones, 1)                   # hizo falta más de una página

    def test_sin_velas_al_principio_queda_marcado(self):
        self.m.retencion = 5000                                    # el servidor solo guarda las 5 000 últimas
        self.papel.procesar()
        self.assertIn("ETH", self.papel.d["posiciones"])           # la mecha no se ve: no se inventa
        rec = [r for r in self.papel.d["huecos_recuperados"] if r["tipo"] == "tramo_incompleto"]
        self.assertEqual(len(rec), 1)
        self.assertEqual(rec[0]["moneda"], "ETH")
        self.assertEqual(rec[0]["desde_ms"], self.inicio)
        self.assertEqual(rec[0]["hasta_ms"], self.m.velas[-5000]["t"])
        self.assertGreater(rec[0]["minutos"], 3000)


class MercadoFunding(MercadoFalso):
    def __init__(self):
        super().__init__()
        self.historia = {}                  # hora -> tasa pagada

    def funding_history(self, moneda, desde, hasta=None):
        return [{"coin": moneda, "fundingRate": str(t), "premium": "0", "time": h * 3_600_000 + 11}
                for h, t in sorted(self.historia.items()) if desde <= h * 3_600_000 <= (hasta or 10**15)]

    def candles_snapshot(self, moneda, intervalo, desde, hasta):
        return []


class FundingTasaPagada(ConCarpeta):
    def setUp(self):
        super().setUp()
        self.m = MercadoFunding()
        self.papel, _ = nuevo_papel(self.dir, self.m)
        self.papel.order("ETH", True, 0.01, 4100.0, {"limit": {"tif": "Ioc"}})
        self.hora = int(time.time() // 3600)
        self.papel.d["ultima_hora_funding"] = self.hora - 1
        self.m.tasas["ETH"] = 0.0009        # predicha para la hora nueva: NO es lo que se paga

    def test_usa_la_tasa_pagada_de_la_hora_que_termina(self):
        self.m.historia[self.hora] = 0.00012
        self.papel._funding()
        f = self.papel.d["funding"][-1]
        self.assertEqual(f["time"], self.hora * 3_600_000)
        self.assertEqual(float(f["delta"]["fundingRate"]), 0.00012)
        self.assertAlmostEqual(float(f["delta"]["usdc"]), -0.01 * 4000.0 * 0.00012, places=10)
        self.assertEqual(f["fuente"], "fundingHistory")
        self.assertNotIn("estimada", f)

    def test_espera_a_que_se_publique(self):
        with mock.patch.object(pp.time, "time", return_value=self.hora * 3600 + 20):
            self.assertFalse(self.papel._funding())                 # aún no está en fundingHistory: espera
        self.assertEqual(self.papel.d["funding"], [])
        self.assertEqual(self.papel.d["ultima_hora_funding"], self.hora - 1)
        self.m.historia[self.hora] = -0.0002
        with mock.patch.object(pp.time, "time", return_value=self.hora * 3600 + 35):
            self.assertFalse(self.papel._funding())                 # no reintenta antes de 30 s
        with mock.patch.object(pp.time, "time", return_value=self.hora * 3600 + 60):
            self.assertTrue(self.papel._funding())
        self.assertEqual(float(self.papel.d["funding"][-1]["delta"]["fundingRate"]), -0.0002)
        self.assertEqual(self.papel.d["ultima_hora_funding"], self.hora)

    def test_pasado_el_plazo_paga_la_predicha_marcada(self):
        with mock.patch.object(pp.time, "time", return_value=self.hora * 3600 + pp.ESPERA_FUNDING_S + 1):
            self.assertTrue(self.papel._funding())
        f = self.papel.d["funding"][-1]
        self.assertTrue(f["estimada"])
        self.assertEqual(f["fuente"], "estimada")
        self.assertEqual(float(f["delta"]["fundingRate"]), 0.0009)

    def test_diferencia_nula_frente_a_funding_history(self):
        """Una muestra de horas seguidas, una a una: lo pagado coincide con fundingHistory × oráculo × tamaño."""
        tasas = [0.0001, -0.00005, 0.00031, 0.0, 0.000125, -0.0002]
        base = self.hora - len(tasas)
        self.papel.d["ultima_hora_funding"] = base - 1
        for k, t in enumerate(tasas):
            self.m.historia[base + k] = t
        for k in range(len(tasas)):
            with mock.patch.object(pp.time, "time", return_value=(base + k) * 3600 + 5):
                self.papel._funding()
        pagos = self.papel.d["funding"]
        self.assertEqual([p["time"] // 3_600_000 for p in pagos], [base + k for k in range(len(tasas))])
        for p, t in zip(pagos, tasas):
            self.assertEqual(float(p["delta"]["fundingRate"]), t)
            self.assertAlmostEqual(float(p["delta"]["usdc"]), -0.01 * 4000.0 * t, places=10)


def evento(tipo, tid, ts, **kw):
    return dict({"v": 1, "id": tipo + tid, "ts": ts, "tipo": tipo, "trade_id": tid, "origen": "simulado"}, **kw)


class ParidadLaboratorio(unittest.TestCase):
    T_FILL = 1_792_756_876                    # 2026-10-23T12:01:16Z

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.ledger = os.path.join(self.dir, "ledger.jsonl")
        self.eventos = []
        h0 = (self.T_FILL // 3600 + 1) * 3600
        carpeta = os.path.join(self.dir, "velas", "1h")
        os.makedirs(carpeta)
        with open(os.path.join(carpeta, "ETH.jsonl"), "w", encoding="utf-8") as fh:
            for k in range(200):                # precio plano a 100: solo sale por tiempo (o por el stop si se pide)
                fh.write(json.dumps({"t": (h0 + k * 3600) * 1000, "o": "100", "h": "100.2", "l": "99.8", "c": "100",
                                     "v": "1"}) + "\n")

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def operacion(self, tid, causa, r, salida=None, duracion_min=None, ampliacion=None):
        base = {"moneda": "ETH", "lado": "L", "estrategia": "ruptura_4h"}
        plan = {"salida": salida, "duracion_min": duracion_min} if salida else {}
        cierre = dict(causa=causa, pnl_neto=r, funding=0.0, riesgo_inicial_usd=1.0, r_neto=r, **base)
        if ampliacion:
            cierre["ampliacion"] = ampliacion
        self.eventos += [
            evento("senal", tid, "2026-10-23T12:00:56.000Z", sl_pct=5.0, contexto={"vela_ts": 1_792_742_400.0}, **base),
            evento("decision", tid, "2026-10-23T12:00:57.000Z", aprobada=True, plan=plan, **base),
            evento("fill", tid, "2026-10-23T12:01:16.723Z", rol="entrada", px=100.0, maker=True,
                   ts_exchange=self.T_FILL * 1000, **base),
            evento("proteccion", tid, "2026-10-23T12:01:17.000Z", clase="stop", trigger=95.0, **base),
            evento("cierre", tid, "2026-10-28T12:00:00.000Z", **cierre)]

    def escribir(self):
        with open(self.ledger, "w", encoding="utf-8") as fh:
            for e in self.eventos:
                fh.write(json.dumps(e) + "\n")

    def test_causa_normalizada(self):
        self.assertEqual(pl.causa_normal("tiempo máximo (120 h)"), "tiempo máximo")
        self.assertEqual(pl.causa_normal("Tiempo máximo"), "tiempo máximo")
        self.assertIsNone(pl.causa_normal(None))

    def test_usa_la_salida_guardada_y_cuenta_la_misma_causa_normalizada(self):
        cfg = comunes.config()
        salida = dict(cfg["salida"], parcial_activo=False, sin_objetivo=True)
        self.operacion("t1", "tiempo máximo (10 h)", 0.0, salida=salida, duracion_min=10 * 60)
        self.escribir()
        res = pl.informe(self.ledger, cfg, self.dir)
        fila = res["filas"][0]
        self.assertEqual(fila["salida_de"], "operacion")
        self.assertEqual(res["con_salida_de_la_operacion"], 1)
        self.assertEqual(pl.causa_normal(fila["causa_A"]), "tiempo máximo")
        self.assertEqual(res["A_salida"]["misma_causa_de_cierre_pct"], 100.0)
        self.assertIn("tiempo máximo", res["por_causa"])

    def test_ampliadas_van_aparte(self):
        cfg = comunes.config()
        salida = dict(cfg["salida"], parcial_activo=False, sin_objetivo=True)
        self.operacion("t1", "tiempo máximo", 0.0, salida=salida, duracion_min=600)
        self.operacion("t2", "tiempo máximo", 2.0, salida=salida, duracion_min=600,
                       ampliacion={"pnl_ampliacion": 2.0, "pnl_sin_ampliacion": 0.0})
        self.escribir()
        res = pl.informe(self.ledger, cfg, self.dir)
        self.assertEqual(res["comparables_A"], 1)                  # la ampliada no entra en la comparación principal
        self.assertEqual(res["ampliadas"]["n"], 1)
        self.assertEqual(res["ampliadas"]["diferencia_sin_ampliacion"]["n"], 1)
        self.assertLess(abs(res["ampliadas"]["diferencia_sin_ampliacion"]["media"]), 0.2)

    def test_desglose_por_causa_con_ic(self):
        r = pl.resumen([0.1, -0.1, 0.2, 0.0])
        self.assertEqual(r["n"], 4)
        sd = math.sqrt(sum((x - 0.05) ** 2 for x in (0.1, -0.1, 0.2, 0.0)) / 3)
        self.assertAlmostEqual(r["ic95"][1] - r["ic95"][0], 2 * 1.96 * sd / 2, places=2)
        self.assertIsNone(pl.resumen([0.3])["ic95"])

    def test_informe_del_laboratorio_guarda_y_resume(self):
        cfg = comunes.config()
        self.operacion("t1", "tiempo máximo", 0.0)
        self.escribir()
        ruta = os.path.join(self.dir, "registro", "estudio_paridad.json")
        res = pl.informe_laboratorio(self.ledger, cfg, self.dir, ruta)
        self.assertNotIn("filas", res)
        with open(ruta, encoding="utf-8") as fh:
            self.assertEqual(len(json.load(fh)["filas"]), 1)

    def test_el_laboratorio_lo_ejecuta_en_cada_ejecucion(self):
        raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(raiz, "laboratorio.py"), encoding="utf-8") as fh:
            src = fh.read()
        self.assertIn('informativo("paridad", paridad_lab.informe_laboratorio', src)
        self.assertIn('informativo("equivalencia_mercados", paridad_lab.equivalencia', src)
        self.assertIn('"paridad": paridad_res, "equivalencia_mercados": equivalencia_res', src)


class Equivalencia(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.dir, "velas", "1h"))
        self.t0 = 1_790_000_000_000 // 3_600_000 * 3_600_000

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def serie(self, n=400, desplaz_pb=0.0, ruido=0.0):
        hl, ext = [], []
        for k in range(n):
            px = 100 * (1 + 0.01 * math.sin(k / 7))
            hl.append({"t": self.t0 + k * 3_600_000, "o": str(px), "h": str(px), "l": str(px), "c": str(px)})
            otro = px * (1 + desplaz_pb / 1e4 + (ruido if (k // 4) % 2 else -ruido))
            ext.append({"t": self.t0 + k * 3_600_000, "c": otro})
        return hl, ext

    def guardar(self, moneda, velas):
        with open(os.path.join(self.dir, "velas", "1h", f"{moneda}.jsonl"), "w", encoding="utf-8") as fh:
            for v in velas:
                fh.write(json.dumps(v) + "\n")

    def test_marca_y_deja_pasar(self):
        hl, ext = self.serie()
        self.guardar("BTC", hl)
        hl2, ext2 = self.serie(desplaz_pb=30.0)
        self.guardar("XMR", hl2)
        hl3, ext3 = self.serie(n=50)
        self.guardar("ZEC", hl3)
        res = pl.equivalencia(self.dir, {("BTC", "1h"): ext, ("XMR", "1h"): ext2, ("ZEC", "1h"): ext3},
                              ["BTC", "XMR", "ZEC", "SOL"], {"XMR": {"fuente": "binance", "simbolo": "XMRUSDT"}})
        pm = res["por_moneda"]
        self.assertEqual(pm["BTC"]["estado"], "equivalente")
        self.assertEqual(pm["XMR"]["estado"], "marcada")
        self.assertIn("p95", pm["XMR"]["motivo"])
        self.assertEqual(pm["XMR"]["fuente"], "binance")
        self.assertEqual(pm["ZEC"]["estado"], "sin_muestra")
        self.assertEqual(pm["SOL"]["estado"], "sin_serie_externa")
        self.assertEqual(res["marcadas"], ["XMR"])
        self.assertEqual(res["comparadas"], 2)

    def test_correlacion_baja_marca(self):
        hl, ext = self.serie(ruido=0.0006)              # 6 pb arriba y abajo: p95 bajo pero rentabilidades distintas
        r = pl.comparar_velas(hl, ext)
        self.assertLessEqual(r["p95_pb"], 15)
        self.assertLess(r["corr_4h"], 0.999)
        self.assertEqual(r["estado"], "marcada")


if __name__ == "__main__":
    unittest.main()
