"""The Mathematical Indicator (agresiva/tmi). Escenarios derivados A MANO de las líneas del Pine (no de la propia
implementación), lookahead, horario de verano, límites de sesión, huecos, reinicio, duplicados, analista caído,
conflictos indicador/cuenta, sin llenados hacia atrás, aislamiento y la herramienta de paridad.

Ojo: ninguna de estas pruebas demuestra paridad con TradingView (para eso hace falta agresiva/tmi/paridad.py con datos
exportados de TradingView; ver audit/agresiva/tmi/PARIDAD.md)."""
import copy
import csv
import json
import os
import random
import re
import shutil
import tempfile
import unittest

from agresiva.tmi import analista as AN
from agresiva.tmi import ejecucion as EJ
from agresiva.tmi import paridad as PA
from agresiva.tmi import pine
from agresiva.tmi import preset as P
from agresiva.tmi import vivo as V
from agresiva.tmi.indicador import Indicador

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
Q = 900_000
MIN = 60_000
DIA = 86_400_000
T0 = 1767225600000                     # 01/01/2026 00:00 UTC (jueves)


def utc(s):
    import calendar
    import time
    return calendar.timegm(time.strptime(s, "%Y-%m-%d %H:%M")) * 1000


def serie(n, semilla=7, t0=T0, px=100.0):
    r = random.Random(semilla)
    out = []
    for i in range(n):
        o = px
        c = o * (1 + r.gauss(0, 0.004))
        h = max(o, c) * (1 + abs(r.gauss(0, 0.002)))
        lo = min(o, c) * (1 - abs(r.gauss(0, 0.002)))
        out.append([t0 + i * Q, round(o, 4), round(h, 4), round(lo, 4), round(c, 4)])
        px = c
    return out


def correr(velas, ind=None):
    ind = ind or Indicador(P.cfg(), simbolo="X", decimales=4)
    evs = []
    for v in velas:
        evs += ind.paso(*v)
    return ind, evs


def calentado(n=80, t0=utc("2026-01-14 15:00")):
    """Indicador con historia plana (rango 1, cierre = apertura): ATR ≈ 1 y nada que operar."""
    ind = Indicador(P.cfg(), simbolo="X", decimales=4)
    for i in range(n):
        ind.paso(t0 + i * Q, 100.0, 100.5, 99.5, 100.0)
    return ind


def poner_orden(ind, lado=1, trig=105.0, top=104.0, bot=101.0, blo=103.5, bhi=105.0):
    S = ind.s
    S.update(st=1, sd=lado, trig=trig, rTop=top, rBot=bot, bBar=S["n"], bT=S["t"], bLo=blo, bHi=bhi, wickSeen=False,
             rBars=8, rLiq=False, rZone=False, rT0=S["t"])


def poner_operacion(ind, lado=1, eP=100.0, sP=99.0, r1=101.0, tgt=102.5, pre=None):
    S = ind.s
    S.update(st=2, sd=lado, eP=eP, sP=sP, sP0=sP, risk=abs(eP - sP), r1=r1, tgt=tgt, tgtSrc="prueba", preLvl=pre,
             eBar=S["n"], eT=S["t"], beOn=False, partDone=False, fastDone=False, fastCnt=0, bT=S["t"], rBars=8)


def nombres(evs):
    return [e["evento"] for e in evs]


# ================================================================ primitivas de Pine
class Primitivas(unittest.TestCase):
    def test_atr_es_rma_con_semilla_sma(self):
        # ta.atr(14) = ta.rma(ta.tr(true), 14): las 14 primeras, media simple; luego (prev*13 + tr)/14
        st = pine.atr_nuevo()
        trs = []
        pc = None
        velas = [(10 + i % 3, 9 - i % 2, 9.5) for i in range(20)]
        vals = []
        for h, lo, c in velas:
            tr = h - lo if pc is None else max(h - lo, abs(h - pc), abs(lo - pc))
            trs.append(tr)
            pc = c
            vals.append(pine.atr_paso(st, h, lo, c))
        self.assertIsNone(vals[12])
        self.assertAlmostEqual(vals[13], sum(trs[:14]) / 14)
        self.assertAlmostEqual(vals[14], (vals[13] * 13 + trs[14]) / 14)

    def test_pivotes_como_ta_pivothigh(self):
        # el centro > los más nuevos y >= los más viejos (empate a la izquierda vale; a la derecha, no)
        self.assertEqual(pine.pivote_alto([1, 5, 5, 2, 1], 2), 5)
        self.assertIsNone(pine.pivote_alto([1, 2, 5, 5, 1], 2))
        self.assertEqual(pine.pivote_bajo([5, 1, 1, 3, 4], 2), 1)

    def test_inicio_de_semana_en_lunes_utc(self):
        self.assertEqual(pine.inicio_tf(utc("2026-01-07 13:00"), "W"), utc("2026-01-05 00:00"))
        self.assertEqual(pine.inicio_tf(utc("2026-01-05 00:00"), "W"), utc("2026-01-05 00:00"))
        self.assertEqual(pine.inicio_tf(utc("2026-01-07 13:45"), "240"), utc("2026-01-07 12:00"))


class SesionesYHorarioDeVerano(unittest.TestCase):
    def setUp(self):
        c = P.cfg()
        self.s = pine.Sesiones([(1, c["ssAsia"], c["tzAsia"]), (2, c["ssLon"], c["tzLon"]), (4, c["ssNyse"], c["tzNyse"])])

    def test_londres_invierno_y_verano(self):
        self.assertEqual(self.s.indice(utc("2026-01-15 08:00")), 2)        # GMT
        self.assertEqual(self.s.indice(utc("2026-01-15 07:00")), 0)
        self.assertEqual(self.s.indice(utc("2026-07-15 07:00")), 2)        # BST
        self.assertEqual(self.s.indice(utc("2026-07-15 08:00")), 0)

    def test_nyse_invierno_y_verano(self):
        self.assertEqual(self.s.indice(utc("2026-01-15 14:30")), 4)
        self.assertEqual(self.s.indice(utc("2026-01-15 13:30")), 0)
        self.assertEqual(self.s.indice(utc("2026-07-15 13:30")), 4)

    def test_semanas_en_que_solo_ha_cambiado_ee_uu(self):
        # EE. UU. cambia el 08/03/2026 y Europa el 29/03/2026: en medio, Londres sigue a las 08:00 UTC y NYSE ya a las 13:30
        self.assertEqual(self.s.indice(utc("2026-03-16 08:00")), 2)
        self.assertEqual(self.s.indice(utc("2026-03-16 13:30")), 4)
        self.assertEqual(self.s.indice(utc("2026-03-30 07:00")), 2)

    def test_limites_de_sesion_fin_excluido(self):
        self.assertEqual(self.s.indice(utc("2026-01-15 08:45")), 2)        # última vela de 15 min dentro
        self.assertEqual(self.s.indice(utc("2026-01-15 09:00")), 0)        # «0800-0900»: la de las 09:00 ya no
        self.assertEqual(self.s.indice(utc("2026-01-15 00:00")), 1)        # Asia 09:00 de Tokio (sin horario de verano)
        self.assertEqual(self.s.indice(utc("2026-07-15 00:45")), 1)
        self.assertEqual(self.s.indice(utc("2026-07-15 01:00")), 0)

    def test_respaldo_sin_base_de_zonas_da_lo_mismo_que_zoneinfo(self):
        # En Windows sin tzdata, zoneinfo no encuentra ninguna zona: la regla fija debe dar las mismas ventanas.
        ses = [(1, P.ORIGINAL["ssAsia"], P.ORIGINAL["tzAsia"]), (2, P.ORIGINAL["ssLon"], P.ORIGINAL["tzLon"]),
               (4, P.ORIGINAL["ssNyse"], P.ORIGINAL["tzNyse"])]
        real = pine.Sesiones(ses)
        fija = pine.Sesiones(ses)
        fija.sesiones = [(i, r, pine.ZonaFija(tz)) for (i, r, _), (_, _, tz) in zip(fija.sesiones, ses)]
        d0 = pine.dia_utc(utc("2010-01-01 00:00"))
        for dia in range(d0, d0 + 21 * 366):
            self.assertEqual(real._ventanas(dia), fija._ventanas(dia), dia)

    def test_zona_desconocida_sin_regla_no_se_inventa(self):
        with self.assertRaises(ValueError):
            pine.ZonaFija("Europe/Madrid")


# ================================================================ marcos superiores (request.security expr[1] + lookahead_on)
class MarcosSuperiores(unittest.TestCase):
    def test_vela_diaria_anterior_constante_y_nueva_en_la_primera_vela(self):
        ind = Indicador(P.cfg(), simbolo="X", decimales=4)
        velas = serie(3 * 96)
        nuevos = []
        for v in velas:
            ind.paso(*v)
            d = ind.s["series"]["D"]
            nuevos.append((v[0], d["out"]["T"] if d["out"] else None))
        dia1 = [x for x in nuevos if utc("2026-01-02 00:00") <= x[0] < utc("2026-01-03 00:00")]
        self.assertEqual({x[1] for x in dia1}, {utc("2026-01-01 00:00")})       # todo el día 2 ve el día 1 cerrado
        d1 = velas[:96]
        cerr = ind.s["series"]["D"]["cerr"]
        self.assertEqual(cerr[0][2], max(v[2] for v in d1))
        self.assertEqual(cerr[0][3], min(v[3] for v in d1))
        self.assertEqual((cerr[0][1], cerr[0][4]), (d1[0][1], d1[-1][4]))


# ================================================================ escenarios a mano (líneas 965-1139 del Pine)
class OrdenStop(unittest.TestCase):
    def test_rotura_sin_mecha_previa_se_cancela(self):
        ind = calentado()
        poner_orden(ind)
        t = ind.s["t"] + Q
        evs = ind.paso(t, 104.5, 105.2, 104.5, 105.1)          # rompe 105 y no bajó antes: «nipple wick»
        self.assertEqual(nombres(evs), ["STOP_ORDER_CANCELLED"])
        self.assertEqual(evs[0]["paquete"]["trade"]["note"], "nipple wick · broke with no dip first")
        self.assertEqual(ind.s["st"], 0)

    def test_mecha_en_una_vela_y_rotura_en_la_siguiente(self):
        ind = calentado()
        poner_orden(ind)
        t = ind.s["t"]
        evs = ind.paso(t + Q, 104.6, 104.8, 104.0, 104.7)      # mecha 0,6 ≥ 0,10·ATR y ≥ 20 % del rango; no toca 105
        self.assertIn("_MECHA", nombres(evs))
        self.assertTrue(ind.s["wickSeen"])
        evs = ind.paso(t + 2 * Q, 104.9, 105.3, 104.85, 105.2)
        self.assertIn("ENTRY", nombres(evs))
        S = ind.s
        self.assertEqual((S["eP"], S["sP"], S["risk"], S["r1"]), (105.0, 103.5, 1.5, 106.5))    # max(o, trig); bLo − 0 ticks
        self.assertEqual(S["tgtSrc"], "3R cap · open space")                                     # sin niveles: tope 3R
        self.assertAlmostEqual(S["tgt"], 109.5)

    def test_mecha_y_rotura_en_la_misma_vela_si_abrio_por_debajo(self):
        ind = calentado()
        poner_orden(ind)
        evs = ind.paso(ind.s["t"] + Q, 104.6, 105.4, 103.9, 105.2)
        self.assertIn("ENTRY", nombres(evs))
        self.assertEqual(ind.s["eP"], 105.0)

    def test_cierre_de_vuelta_dentro_del_rango(self):
        ind = calentado()
        poner_orden(ind)
        evs = ind.paso(ind.s["t"] + Q, 104.2, 104.4, 103.8, 103.9)
        self.assertEqual(evs[-1]["paquete"]["trade"]["note"], "closed back inside the range")

    def test_caduca_tras_max_wait(self):
        ind = calentado()
        poner_orden(ind)
        t = ind.s["t"]
        for k in range(1, 6):
            self.assertNotIn("STOP_ORDER_CANCELLED", nombres(ind.paso(t + k * Q, 104.5, 104.6, 104.45, 104.5)))
        evs = ind.paso(t + 6 * Q, 104.5, 104.6, 104.45, 104.5)
        self.assertEqual(evs[-1]["paquete"]["trade"]["note"], "stop order expired")


class Operacion(unittest.TestCase):
    def test_el_stop_se_mira_primero(self):
        ind = calentado()
        poner_operacion(ind)
        evs = ind.paso(ind.s["t"] + Q, 100.2, 103.0, 98.5, 102.0)     # toca stop y objetivo: gana el stop (línea 1071)
        op = evs[-1]["operacion"]
        self.assertEqual((op["motivo"], op["salida"], op["r"]), ("Stopped", 99.0, -1.0))

    def test_hueco_por_debajo_del_stop_sale_a_la_apertura(self):
        ind = calentado()
        poner_operacion(ind)
        op = ind.paso(ind.s["t"] + Q, 98.0, 98.4, 97.5, 98.2)[-1]["operacion"]
        self.assertEqual((op["salida"], op["r"]), (98.0, -2.0))

    def test_1r_parcial_y_resto_en_la_entrada(self):
        ind = calentado()
        poner_operacion(ind)
        t = ind.s["t"]
        evs = ind.paso(t + Q, 100.3, 101.2, 100.2, 100.9)
        self.assertEqual(nombres(evs), ["BREAKEVEN"])
        self.assertEqual((ind.s["sP"], ind.s["partDone"]), (100.0, True))
        op = ind.paso(t + 2 * Q, 100.8, 100.9, 99.9, 100.1)[-1]["operacion"]
        self.assertEqual(op["r"], 0.5)                                      # 50 % a 1R + 50 % a 0R
        self.assertEqual(op["motivo"], "rest out at breakeven · 50% banked at 1R")

    def test_objetivo_tras_el_parcial(self):
        ind = calentado()
        poner_operacion(ind)
        t = ind.s["t"]
        ind.paso(t + Q, 100.3, 101.2, 100.2, 100.9)
        op = ind.paso(t + 2 * Q, 101.0, 102.6, 100.9, 102.4)[-1]["operacion"]
        self.assertEqual((op["salida"], op["r"]), (102.5, 1.75))

    def test_demasiado_rapido(self):
        ind = calentado()
        poner_operacion(ind, tgt=110.0)
        t = ind.s["t"]
        self.assertEqual(nombres(ind.paso(t + Q, 100.0, 100.6, 99.95, 100.5)), [])
        self.assertEqual(nombres(ind.paso(t + 2 * Q, 100.5, 101.2, 100.4, 101.1)), ["BREAKEVEN"])
        evs = ind.paso(t + 3 * Q, 101.1, 101.7, 101.0, 101.6)
        self.assertEqual(nombres(evs), ["TOO_FAST_TAKE_PROFIT", "EXIT"])
        self.assertAlmostEqual(evs[-1]["operacion"]["r"], 1.3)

    def test_salida_por_tiempo_a_los_240_minutos(self):
        ind = calentado()
        poner_operacion(ind, tgt=110.0, r1=105.0)
        t = ind.s["t"]
        for k in range(1, 15):
            self.assertNotIn("EXIT", nombres(ind.paso(t + k * Q, 100.2, 100.3, 100.1, 100.2)))
        op = ind.paso(t + 15 * Q, 100.2, 100.3, 100.1, 100.25)[-1]["operacion"]
        self.assertEqual((op["motivo"], op["salida"]), ("Time exit", 100.25))


# ================================================================ reglas del Pine, una a una (derivadas de SPECIFICATION.md y del .pine)
class ReglasAMano(unittest.TestCase):
    def test_etiquetas_de_marco(self):
        self.assertEqual([pine.tf_label(x) for x in ("15", "60", "240", "D", "W")], ["15m", "1H", "4H", "D", "W"])

    def test_en_un_grafico_de_15_min_no_se_pide_el_marco_de_15(self):
        ind = Indicador(P.cfg())
        self.assertTrue(ind.oOk)                 # 1 h sí (f_tfOk: estrictamente mayor que el gráfico)
        self.assertFalse(ind.qOk)                # 15 min no: los niveles de 15 min salen del propio gráfico (tfc 4)

    def test_giro_de_cuerpos(self):
        # techo (n=1): la vela de antes verde y la última roja → cuerpo más alto de las dos
        self.assertEqual(pine.giro_cuerpo([[0, 100, 103, 99, 102], [1, 102, 102.5, 100, 101]], 1), (102, None))
        self.assertEqual(pine.giro_cuerpo([[0, 102, 103, 99, 100], [1, 100, 102, 99.5, 101]], 1), (None, 100))
        self.assertEqual(pine.giro_cuerpo([[0, 100, 103, 99, 102], [1, 101, 102.5, 100, 102]], 1), (None, None))

    def test_escalera_dos_maximos_y_dos_minimos_crecientes(self):
        altos = [10, 11, 15, 11, 10, 12, 18, 12, 11]
        bajos = [5, 4, 1, 4, 5, 4, 3, 4, 5]
        st = pine.escalera_nueva()
        r = None
        for i in range(1, len(altos) + 1):
            r = pine.escalera_paso(st, altos[:i], bajos[:i], 2)
        self.assertEqual(r, 1)

    def test_niveles_fusion_rotura_y_tope(self):
        ind = Indicador(P.cfg())
        ind._feed(0, 100.0, 100.5, 99.5, 101.0, None, 1, 0.15)
        ind._feed(0, 100.0, 100.5, 99.5, 101.1, None, 2, 0.15)      # a 0,1 < 0,15: suma un toque
        self.assertEqual([x[3] for x in ind.s["lvls"]], [1])
        ind._feed(0, 101.5, 101.6, 100.0, None, None, 3, 0.15)       # cierra por encima: roto (y se conserva uno roto)
        self.assertTrue(ind.s["lvls"][0][4])
        for k, px in enumerate((105.0, 106.0, 107.0, 108.0)):
            ind._feed(0, 100.0, 100.5, 99.5, px, None, 10 + k, 0.15)
        sin_romper = [x[0] for x in ind.s["lvls"] if not x[4]]
        self.assertEqual(sin_romper, [106.0, 107.0, 108.0])           # keepLvl = 3: sale el más viejo

    def test_zonas_las_estropea_un_nivel_de_1h_no_uno_del_grafico(self):
        ind = Indicador(P.cfg())
        ind.s["zones"] = [[110.0, 100.0, 1, 0, True]]
        ind._add(105.0, 1, 1, 4, 0.1)                                 # nivel del gráfico (tfc 4): no toca la zona
        self.assertTrue(ind.s["zones"][0][4])
        ind._add(100.5, 2, 1, 2, 0.1)                                 # 1 h pero dentro del 8 % del borde: tampoco
        self.assertTrue(ind.s["zones"][0][4])
        ind._add(105.0, 3, -1, 2, 0.1)                                # 1 h en medio de la zona: la estropea
        self.assertFalse(ind.s["zones"][0][4])

    def test_zona_limpia_tres_verdes_y_dos_rojas(self):
        from agresiva.tmi.indicador import _limpia_paso
        st = {"rDir": 0, "rCount": 0, "rOpp": 0, "rStart": None, "rExt": None, "rT0": None}
        velas = [[1, 100, 101, 100, 101], [2, 101, 102, 101, 102], [3, 102, 103, 102, 103], [4, 103, 103, 102, 102.5],
                 [5, 102.5, 102.6, 101.8, 102]]
        res = None
        for i, v in enumerate(velas):
            res = _limpia_paso(st, v, velas[i - 1] if i else v, 1.0, 3, 1.5)
        self.assertEqual(res, (103, 100, 1, 1))                       # del open de la primera al cierre extremo

    def test_story(self):
        ind = Indicador(P.cfg())
        self.assertEqual(ind._resolve(1, 1, None, False, False, "weekly"), (1, "2 candles agree"))
        self.assertEqual(ind._resolve(1, -1, 1, True, False, "weekly")[0], -1)        # techo diario manda
        self.assertEqual(ind._resolve(-1, 1, -1, False, True, "weekly")[0], 1)         # suelo diario manda
        self.assertEqual(ind._resolve(1, -1, -1, False, False, "weekly"), (-1, "Mixed → weekly staircase down"))
        self.assertEqual(ind._resolve(-1, 1, 0, False, False, "daily"), (-1, "Mixed → daily candle (stronger)"))

    # ---------------------------------------------------------------- armado de la orden (908-962) y orden de los descartes
    def _preparar(self):
        ind = calentado(n=80, t0=utc("2026-01-14 11:00"))           # última vela de calentamiento: 15/01 06:45 UTC
        t = utc("2026-01-15 07:00")
        for k, (o, c) in enumerate(((100.0, 101.0), (101.0, 100.2), (100.4, 101.2), (101.0, 100.3))):
            ind.paso(t + k * Q, o, max(o, c) + 0.1, min(o, c) - 0.1, c)    # rango: 2 rojas, cuerpos entre 100 y 101,2
        evs = ind.paso(t + 4 * Q, 100.3, 100.5, 100.2, 100.4)          # 08:00 UTC: empieza Londres (invierno)
        self.assertIn("SESSION_BIAS", nombres(evs))
        ind.s["sBias"] = 1                                              # día de compras (la story se prueba aparte)
        return ind, t + 5 * Q

    def test_sin_zona_limpia_se_descarta(self):
        ind, t = self._preparar()
        evs = ind.paso(t, 101.1, 101.62, 101.08, 101.6)
        self.assertEqual([e.get("motivo") for e in evs if e["evento"] == "_DESCARTE"], ["no clean zone here"])

    def test_con_zona_limpia_arma_la_orden_en_el_maximo(self):
        ind, t = self._preparar()
        ind.s["zones"] = [[102.0, 101.0, 1, 0, True]]
        evs = ind.paso(t, 101.1, 101.62, 101.08, 101.6)
        self.assertIn("STOP_ORDER_PLACED", nombres(evs))
        pk = [e for e in evs if e["evento"] == "STOP_ORDER_PLACED"][0]["paquete"]
        self.assertEqual((pk["order"]["price"], pk["order"]["stop_loss"], pk["setup"]["range_top"]), (101.62, 101.08, 101.2))

    def test_vela_de_ruptura_demasiado_grande_va_antes_que_la_zona(self):
        ind, t = self._preparar()
        evs = ind.paso(t, 100.9, 101.75, 100.85, 101.7)               # rango de la vela 0,9 > 50 % de 1,2
        self.assertEqual([e.get("motivo") for e in evs if e["evento"] == "_DESCARTE"], ["breakout candle > 50% of the range"])

    def test_bloqueo_diario_va_primero(self):
        ind, t = self._preparar()
        ind.s["blkL"] = True
        evs = ind.paso(t, 100.9, 101.75, 100.85, 101.7)
        self.assertEqual([e.get("motivo") for e in evs if e["evento"] == "_DESCARTE"], ["AT DAILY CEILING · come back tomorrow"])

    def test_rango_necesita_dos_velas_contrarias(self):
        ind = Indicador(P.cfg())
        plano = [[0, 100.0, 100.5, 99.5, 100.0] for _ in range(30)]
        una = plano + [[0, 100.0, 100.6, 99.9, 100.5], [0, 100.5, 100.9, 100.4, 100.8], [0, 100.8, 101.0, 100.5, 100.6],
                       [0, 100.6, 101.0, 100.5, 100.9], [0, 100.9, 101.7, 100.9, 101.6]]
        self.assertFalse(ind._find_range(1, 1.0, una)[0])              # una sola roja: no hay rango
        dos = plano + [[0, 100.0, 100.6, 99.9, 100.5], [0, 100.8, 100.9, 100.4, 100.5], [0, 100.8, 101.0, 100.5, 100.6],
                       [0, 100.6, 101.0, 100.5, 100.9], [0, 100.9, 101.7, 100.9, 101.6]]
        ok, top, bot, k = ind._find_range(1, 1.0, dos)
        self.assertEqual((ok, top, bot, k), (True, 100.9, 100.0, 20))  # se queda con el rango más largo que vale

    def test_barrido_de_liquidez(self):
        # k = 3: se recorren hist[-4], hist[-3], hist[-2] (la vela actual no cuenta)
        hist = [[0, 100, 101, 99.0, 100.5], [0, 100.5, 101, 98.5, 98.8], [0, 98.8, 99.5, 98.0, 98.4], [0, 98.4, 101, 98.3, 100.8]]
        self.assertFalse(Indicador._liq_grab(1, 3, hist))               # perfora pero cierra debajo: no barre
        hist[1] = [0, 100.5, 101, 98.5, 99.5]                           # perfora 99,0 y cierra encima
        self.assertTrue(Indicador._liq_grab(1, 3, hist))
        self.assertFalse(Indicador._liq_grab(1, 1, hist))               # con k < 2 nunca hay barrido

# ================================================================ sin mirar el futuro, reinicio y duplicados
class LookaheadReinicioDuplicados(unittest.TestCase):
    VELAS = serie(8000)

    def test_sin_lookahead(self):
        _, completos = correr(self.VELAS)
        self.assertGreater(nombres(completos).count("STOP_ORDER_PLACED"), 3)
        for corte in (2500, 5000, 7000):
            _, parciales = correr(self.VELAS[:corte])
            hasta = self.VELAS[corte - 1][0]
            self.assertEqual(json.dumps([e for e in completos if e["t"] <= hasta], sort_keys=True),
                             json.dumps(parciales, sort_keys=True))

    def test_reinicio_con_estado_json_da_lo_mismo(self):
        _, seguido = correr(self.VELAS)
        ind, antes = correr(self.VELAS[:4000])
        estado = json.loads(json.dumps(ind.s))
        ind2 = Indicador(P.cfg(), estado=estado, simbolo="X", decimales=4)
        _, despues = correr(self.VELAS[4000:], ind2)
        self.assertEqual(json.dumps(antes + despues, sort_keys=True), json.dumps(seguido, sort_keys=True))

    def test_vela_repetida_no_se_procesa_dos_veces(self):
        ind = Indicador(P.cfg(), simbolo="X", decimales=4)
        for v in self.VELAS[:300]:
            ind.paso(*v)
        n = ind.s["n"]
        self.assertEqual(ind.paso(*self.VELAS[299]), [])
        self.assertEqual(ind.paso(*self.VELAS[100]), [])
        self.assertEqual(ind.s["n"], n)

    def test_orden_duplicada_en_la_cuenta(self):
        cu = EJ.CuentaTMI(EJ.estado_nuevo(T0, 232.0))
        arm = {"lado": 1, "trig": 105.0, "stop": 103.5, "t_ruptura": T0, "t_activa": T0 + Q}
        self.assertEqual(cu.colocar("BTC", arm, {"sz_dec": 4, "apal_max": 20}, T0 + Q, {})["estado"], "valida")
        self.assertEqual(cu.colocar("BTC", arm, {"sz_dec": 4, "apal_max": 20}, T0 + Q, {})["estado"], "duplicada")

    def test_diario_sin_lineas_repetidas_tras_un_corte(self):
        d = tempfile.mkdtemp()
        try:
            ruta = os.path.join(d, "registro", "tmi.jsonl")
            V.Diario(ruta).anotar("x-1", "tmi_paquete", a=1)
            self.assertFalse(V.Diario(ruta).anotar("x-1", "tmi_paquete", a=1))    # otro proceso tras reiniciar
            with open(ruta, encoding="utf-8") as fh:
                self.assertEqual(len(fh.readlines()), 1)
        finally:
            shutil.rmtree(d)


# ================================================================ capa B: sin llenados hacia atrás, huecos, conflictos
class CapaB(unittest.TestCase):
    MERCADO = {"sz_dec": 4, "apal_max": 20}

    def cuenta(self, **c):
        return EJ.CuentaTMI(EJ.estado_nuevo(T0, 232.0), EJ.cfg_b(**c))

    def armar(self, cu, t=T0):
        return cu.colocar("BTC", {"lado": 1, "trig": 105.0, "stop": 103.5, "t_ruptura": t, "t_activa": t + Q},
                          self.MERCADO, t + Q, {})

    def test_una_vela_anterior_a_la_orden_no_la_llena(self):
        cu = self.cuenta()
        self.armar(cu)
        self.assertEqual(cu.subvela("BTC", T0, 104.0, 106.0, 103.9, 105.5), [])          # empezó antes de colocarla
        self.assertIn("BTC", cu.d["ordenes"])
        evs = cu.subvela("BTC", T0 + Q, 104.8, 105.4, 104.7, 105.2)
        self.assertEqual(evs[0]["tipo"], "tmi_entrada")
        self.assertAlmostEqual(evs[0]["px"], 105.0 * 1.0005)                               # disparo + deslizamiento

    def test_hueco_a_favor_de_la_orden_se_llena_a_la_apertura(self):
        cu = self.cuenta()
        self.armar(cu)
        e = cu.subvela("BTC", T0 + Q, 106.0, 106.5, 105.8, 106.2)[0]
        self.assertTrue(e["hueco"])
        self.assertAlmostEqual(e["px"], 106.0 * 1.0005)

    def test_limite_solo_si_el_precio_la_cruza(self):
        cu = self.cuenta()
        self.armar(cu)
        cu.subvela("BTC", T0 + Q, 104.8, 105.4, 104.7, 105.2)
        p = cu.d["abiertas"]["BTC"]
        p.update(plan=True, eP_A=105.0, r1=106.5, tgt=109.5, preLvl=None, parcial_pct=50.0, sz_dec=4)
        cu.subvela("BTC", T0 + Q + MIN, 106.0, 106.5, 105.9, 106.4)                       # toca 106,5 sin cruzarlo
        self.assertFalse(p["parcial"])
        cu.subvela("BTC", T0 + Q + 2 * MIN, 106.4, 106.6, 106.3, 106.55)
        self.assertTrue(p["parcial"])
        self.assertTrue(p["be"])

    def test_orden_llenada_y_cancelada_por_el_indicador_se_cierra_divergente(self):
        cu = self.cuenta()
        self.armar(cu)
        cu.subvela("BTC", T0 + Q, 104.8, 105.4, 104.7, 105.2)
        ind_s = {"bT": T0, "sd": 1, "trig": 105.0, "bLo": 103.5, "bHi": 105.0}
        canc = {"evento": "STOP_ORDER_CANCELLED", "t": T0 + Q, "paquete": {"trade": {"note": "nipple wick · broke with no dip first"}}}
        evs = cu.cierre_15m("BTC", [canc], ind_s, [T0 + Q, 104.8, 105.4, 104.7, 105.2], T0 + 2 * Q, self.MERCADO, {})
        self.assertEqual(evs[0]["salida"], "cierre_divergente")
        self.assertTrue(cu.d["cerradas"][-1]["divergente"])
        self.assertEqual(cu.d["contadores"]["divergentes"], 1)

    def test_salida_del_indicador_cierra_a_mercado_al_cierre(self):
        cu = self.cuenta()
        self.armar(cu)
        cu.subvela("BTC", T0 + Q, 104.8, 105.4, 104.7, 105.2)
        ind_s = {"bT": T0, "sd": 1, "trig": 105.0, "bLo": 103.5, "bHi": 105.0, "eP": 105.0, "r1": 106.5, "tgt": 109.5,
                 "preLvl": None}
        op = {"r": 0.2, "motivo": "Time exit", "t_ruptura": T0, "entrada": 105.0, "r1": 106.5, "objetivo": 109.5,
              "nivel_previo": None}
        evs = cu.cierre_15m("BTC", [{"evento": "EXIT", "t": T0 + Q, "operacion": op}], ind_s,
                            [T0 + Q, 104.8, 105.4, 104.7, 105.3], T0 + 2 * Q, self.MERCADO, {})
        self.assertEqual(evs[-1]["salida"], "cierre_indicador")
        self.assertEqual(cu.d["cerradas"][-1]["r_indicador"], 0.2)

    def test_tras_mecha_no_ejecuta_si_mecha_y_rotura_van_juntas(self):
        cu = self.cuenta(politica_orden="tras_mecha")
        ind_s = {"bT": T0, "sd": 1, "trig": 105.0, "bLo": 103.5, "bHi": 105.0}
        cu.cierre_15m("BTC", [{"evento": "STOP_ORDER_PLACED", "t": T0}], ind_s, [T0, 104, 105, 103.5, 104.9], T0 + Q,
                      self.MERCADO, {})
        self.assertNotIn("BTC", cu.d["ordenes"])
        ind_s.update(eP=105.0, r1=106.5, tgt=109.5, preLvl=None)
        cu.cierre_15m("BTC", [{"evento": "ENTRY", "t": T0 + Q}], ind_s, [T0 + Q, 104.6, 105.4, 103.9, 105.2], T0 + 2 * Q,
                      self.MERCADO, {})
        self.assertEqual(cu.d["senales"][-1]["estado"], "no_ejecutada")
        self.assertEqual(cu.d["contadores"]["ejecutadas"], 0)

    def test_limites_globales_de_la_agresiva(self):
        cu = self.cuenta(max_abiertas=1)
        self.armar(cu)
        r = cu.colocar("ETH", {"lado": 1, "trig": 10.0, "stop": 9.8, "t_ruptura": T0, "t_activa": T0 + Q}, self.MERCADO, T0 + Q, {})
        self.assertEqual(r["estado"], "rechazada_global")
        cu2 = self.cuenta()
        cu2.d["sin_entradas_hasta_ms"] = T0 + DIA
        self.assertEqual(self.armar(cu2)["estado"], "rechazada_global")

    def test_tamano_por_riesgo_y_liquidacion_mas_alla_del_stop(self):
        cu = self.cuenta()
        s = self.armar(cu)
        o = cu.d["ordenes"]["BTC"]
        self.assertLessEqual(o["riesgo_usd"], 232 * 0.005 + 1e-9)
        self.assertGreater(1 / o["apal"] * 0.8, (105.0 - 103.5) / 105.0)
        self.assertEqual(s["estado"], "valida")


# ================================================================ analista
SAMPLE = os.path.join(RAIZ, "audit", "agresiva", "tmi", "sample_packet.json")


class Analista(unittest.TestCase):
    def paquete(self):
        with open(SAMPLE, encoding="utf-8") as fh:
            return json.load(fh)

    def test_ejemplo_del_repositorio_original(self):
        a = AN.analizar(self.paquete(), cuenta_usd=10000, riesgo_pct=0.5, sz_dec=0)
        self.assertEqual((a["decision"], a["risk_reward_target"], a["target"], a["risk_amount"]), ("TAKE", 1.31, 21140.1, 36.0))
        self.assertLessEqual(a["confidence"], 80)               # sin 1,5R de recorrido no pasa de 80 (hard_rules)

    def test_no_toca_el_paquete(self):
        pk = self.paquete()
        antes = copy.deepcopy(pk)
        AN.analizar(pk, cuenta_usd=232)
        self.assertEqual(pk, antes)

    def test_contra_el_sesgo_o_bloqueado_nunca_take(self):
        pk = self.paquete()
        pk["story"]["bias"] = "SELL"
        a = AN.analizar(pk, cuenta_usd=232)
        self.assertEqual(a["decision"], "SKIP")
        self.assertEqual(AN.divergencia("STOP_ORDER_PLACED", a)["analista"], "SKIP")
        pk = self.paquete()
        pk["zone"]["blocked_today"] = True
        self.assertEqual(AN.analizar(pk, cuenta_usd=232)["decision"], "SKIP")

    def test_esquema_desconocido_se_ignora(self):
        self.assertEqual(AN.analizar({"schema": "otro", "event": "ENTRY"})["decision"], "SKIP")
        self.assertEqual(AN.analizar(None)["decision"], "SKIP")

    def test_analista_caido_no_cambia_nada(self):
        d = tempfile.mkdtemp()
        try:
            m = V.MotorTMI(d, info=lambda carga: [], esperar=lambda s: None)
            original = AN.analizar

            def roto(*a, **k):
                raise RuntimeError("sin analista")
            AN.analizar = roto
            try:
                m._paquetes("BTC", [{"evento": "STOP_ORDER_PLACED", "t": T0, "paquete": self.paquete()}])
            finally:
                AN.analizar = original
            self.assertEqual(m.contadores["analista_no_disponible"], 1)
            with open(os.path.join(d, "registro", "tmi.jsonl"), encoding="utf-8") as fh:
                self.assertEqual(json.loads(fh.readline())["evento"], "STOP_ORDER_PLACED")
        finally:
            shutil.rmtree(d)


# ================================================================ motor en vivo con una API falsa
def _agregar(velas, paso):
    out = {}
    for t, o, h, lo, c in velas:
        k = t // paso * paso
        if k not in out:
            out[k] = [k, o, h, lo, c]
        else:
            x = out[k]
            x[2], x[3], x[4] = max(x[2], h), min(x[3], lo), c
    return [out[k] for k in sorted(out)]


class ApiFalsa:
    """candleSnapshot y fundingHistory con una serie sintética de 15 min (1 min = la vela de 15 min troceada)."""
    PASOS = {"15m": Q, "1h": 3_600_000, "4h": 14_400_000, "1d": DIA}

    def __init__(self, velas):
        self.v15 = velas
        self.cache = {k: _agregar(velas, p) for k, p in self.PASOS.items() if k != "15m"}
        self.cache["15m"] = velas
        self.llamadas = []

    def __call__(self, carga):
        self.llamadas.append(carga["type"])
        assert carga["type"] in ("candleSnapshot", "fundingHistory"), carga["type"]
        if carga["type"] == "fundingHistory":
            return []
        r = carga["req"]
        if r["interval"] == "1m":
            out = []
            for t, o, h, lo, c in self.v15:
                if r["startTime"] - Q <= t <= r["endTime"]:
                    for k in range(15):
                        px = o + (c - o) * k / 15
                        out.append([t + k * MIN, px, max(px, h if k == 7 else px), min(px, lo if k == 3 else px), px])
            vs = [x for x in out if r["startTime"] <= x[0] <= r["endTime"]]
        else:
            vs = [x for x in self.cache[r["interval"]] if r["startTime"] <= x[0] <= r["endTime"]]
        return [{"t": x[0], "o": x[1], "h": x[2], "l": x[3], "c": x[4]} for x in vs[-5000:]]


class MotorEnVivo(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        with open(os.path.join(self.d, "config.json"), "w", encoding="utf-8") as fh:
            json.dump({"modo": "simulado"}, fh)
        self.velas = serie(9000, semilla=3, t0=utc("2025-12-01 00:00"))
        self.api = ApiFalsa(self.velas)
        self.mercado = {"X": {"sz_dec": 2, "apal_max": 10}}

    def tearDown(self):
        shutil.rmtree(self.d)

    def motor(self):
        return V.MotorTMI(self.d, info=self.api, esperar=lambda s: None)

    def test_prepara_desde_un_lunes_y_no_opera_el_calentamiento(self):
        fin = self.velas[8000][0]
        m = self.motor()
        out = m.pasada(fin / 1000, self.mercado, {"X": 100.0}, ["X"])
        self.assertEqual(out["estado"], "activo")
        g = m.d["graficos"]["X"]
        self.assertEqual(((g["desde"] // DIA) + 3) % 7, 0)                    # lunes
        self.assertLessEqual(g["repaso"], V.VELAS_REPASO)
        self.assertEqual(out["cuenta"]["contadores"]["validas"], 0)           # el repaso no arma órdenes
        self.assertEqual(m.ind["X"].s["t"], fin - Q)

    def test_sigue_y_reanuda_tras_reiniciar(self):
        m = self.motor()
        m.pasada(self.velas[8000][0] / 1000, self.mercado, {"X": 100.0}, ["X"])
        for k in range(8001, 8400, 3):
            m.pasada(self.velas[k][0] / 1000 + 5, self.mercado, {"X": self.velas[k][4]}, ["X"])
        m2 = self.motor()                                                     # otro proceso: lee papel_tmi.json
        self.assertEqual(m2.ind["X"].s["t"], m.ind["X"].s["t"])
        for k in range(8400, 8900, 3):
            m2.pasada(self.velas[k][0] / 1000 + 5, self.mercado, {"X": self.velas[k][4]}, ["X"])
        self.assertEqual(m2.ind["X"].s["t"], self.velas[8898][0] - Q)
        with open(os.path.join(self.d, "registro", "tmi.jsonl"), encoding="utf-8") as fh:
            ids = [json.loads(x)["id"] for x in fh]
        self.assertEqual(len(ids), len(set(ids)))

    def test_apagado_y_fuera_de_simulado(self):
        with open(os.path.join(self.d, "agresiva_config.json"), "w", encoding="utf-8") as fh:
            json.dump({"tmi": {"activo": False}}, fh)
        self.assertEqual(self.motor().pasada(self.velas[8000][0] / 1000, self.mercado, {}, ["X"])["estado"], "apagado")
        os.remove(os.path.join(self.d, "agresiva_config.json"))
        with open(os.path.join(self.d, "config.json"), "w", encoding="utf-8") as fh:
            json.dump({"modo": "real"}, fh)
        n = len(self.api.llamadas)
        self.assertEqual(self.motor().pasada(self.velas[8000][0] / 1000, self.mercado, {}, ["X"])["estado"], "parado")
        self.assertEqual(len(self.api.llamadas), n)                            # ni siquiera lee velas

    def test_semanas_completas_e_inicio_del_repaso(self):
        diarias = _agregar(self.velas, DIA)
        ws = V.semanas(diarias)
        self.assertTrue(all(((w[0] // DIA) + 3) % 7 == 0 for w in ws))
        ini = V.inicio_repaso(utc("2026-12-09 10:00"))
        self.assertEqual(((ini // DIA) + 3) % 7, 0)
        self.assertLessEqual((utc("2026-12-09 10:00") - ini) // Q, V.VELAS_REPASO)


# ================================================================ preset, aislamiento y paridad
class PresetYAislamiento(unittest.TestCase):
    def test_preset_original_sin_cambios(self):
        self.assertEqual(P.cfg(), P.ORIGINAL)
        self.assertEqual(P.diferencias(P.cfg()), {})
        self.assertEqual(P.diferencias(P.cfg(maxWait=7)), {"maxWait": 7})
        with self.assertRaises(ValueError):
            P.cfg(inventado=1)
        with self.assertRaises(ValueError):
            P.cfg(maxWait=0)

    def test_licencia_mit_y_referencia(self):
        with open(os.path.join(RAIZ, "agresiva", "tmi", "LICENSE_ORIGINAL.txt"), encoding="utf-8") as fh:
            self.assertIn("MIT License", fh.read())
        self.assertEqual(P.REFERENCIA["commit"], "8a537190d1e3ed9f59835ed5e6c7f6f87d1cb65d")

    def test_sin_codigo_de_ordenes_ni_ia_ni_tradingview(self):
        carpeta = os.path.join(RAIZ, "agresiva", "tmi")
        for f in sorted(os.listdir(carpeta)):
            if not f.endswith(".py"):
                continue
            with open(os.path.join(carpeta, f), encoding="utf-8") as fh:
                txt = fh.read()
            for prohibido in ("exchange.order", "Exchange(", "private_key", "HL_API_WALLET", "market_open", "/exchange",
                              "/fapi/v1/order", "/api/v3/order", "X-MBX-APIKEY", "import papel", "from papel",
                              "import ledger", "from ledger", "api.groq.com", "GROQ_API_KEY", "tradingview.com"):
                self.assertNotIn(prohibido, txt, f"{f}: {prohibido}")
            for tipo in re.findall(r'info\(\{"type":\s*"(\w+)"', txt):
                self.assertIn(tipo, ("candleSnapshot", "fundingHistory"), f"{f}: consulta {tipo}")

    def test_nada_de_la_raiz_importa_el_indicador(self):
        for f in sorted(os.listdir(RAIZ)):
            if f.endswith(".py"):
                with open(os.path.join(RAIZ, f), encoding="utf-8") as fh:
                    self.assertNotRegex(fh.read(), r"(?m)^\s*(from|import) agresiva\b", f)


class Paridad(unittest.TestCase):
    """Prueba la HERRAMIENTA de comparación (con un CSV hecho por la propia réplica). No demuestra paridad externa."""

    def csv(self, velas, cambiar=None):
        ind = Indicador(P.cfg(), simbolo="X", decimales=4)
        d = tempfile.mkdtemp()
        ruta = os.path.join(d, "tv.csv")
        with open(ruta, "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["time", "open", "high", "low", "close", "Session bias (1 buy · -1 sell · 0 none)",
                        "State (0 looking · 1 stop order · 2 in trade)", "Trade side (1 long · -1 short · 0 flat)"])
            for i, v in enumerate(velas):
                ind.paso(*v)
                s = ind.s
                fila = [v[0] // 1000, *v[1:], s["sBias"], s["st"], s["sd"] if s["st"] == 2 else 0]
                if cambiar and i == cambiar:
                    fila[6] = 1 - fila[6] if fila[6] in (0, 1) else 0
                w.writerow(fila)
        return d, ruta

    def test_csv_identico_da_100(self):
        d, ruta = self.csv(serie(4000))
        try:
            inf = PA.comparar(PA.leer_csv(ruta), ignorar_dias=5)
            self.assertEqual(inf["iguales_pct"], 100.0)
        finally:
            shutil.rmtree(d)

    def test_detecta_una_diferencia(self):
        d, ruta = self.csv(serie(4000), cambiar=3000)
        try:
            inf = PA.comparar(PA.leer_csv(ruta), ignorar_dias=5)
            self.assertLess(inf["iguales_pct"], 100.0)
            self.assertEqual(inf["primeras_diferencias"][0]["t"], serie(4000)[3000][0])
        finally:
            shutil.rmtree(d)


if __name__ == "__main__":
    unittest.main()
