"""Implementación INDEPENDIENTE de The Mathematical Indicator (capa teórica) escrita por el auditor 1 (parte 1B)
directamente desde mathematical-indicator.pine (commit 8a53719), SIN importar nada de agresiva/tmi.

Estructura deliberadamente distinta de la del bot:
  - los marcos superiores (D, 240, 60, W) se precalculan agrupando TODAS las velas de 15 min por periodo UTC y se
    indexan por grupo; cada vela del gráfico usa el grupo ANTERIOR (cerrado) = expr[1] + lookahead_on (Pine 454-458);
  - la zona limpia (f_clean, Pine 383-427) se calcula vela a vela y la vela i usa la salida de la vela i-1 (zt[1]);
  - las sesiones se calculan convirtiendo la hora de APERTURA de la vela a la zona horaria con zoneinfo.

Parámetro `empate_pivote`: "nuevo" (centro >= izquierda y > derecha, lo que dice el bot que mide pynecore) o
"estricto" (centro > todas): sirve para medir la sensibilidad a una regla que no está documentada por TradingView.

Uso: python 1B_tmi_independiente.py <velas.json> [desde_ms] [hasta_ms]  -> imprime JSON con las operaciones.
Solo lee archivos; no usa red.
"""
import datetime as dt
import json
import sys
from zoneinfo import ZoneInfo

M15 = 900_000
DIA = 86_400_000

# Preset ORIGINAL (Pine 87-164), copiado a mano del .pine
P = dict(onAsia=True, ssAsia=(9, 0, 10, 0), tzAsia="Asia/Tokyo",
         onLon=True, ssLon=(8, 0, 9, 0), tzLon="Europe/London",
         onNy=False, ssNy=(8, 30, 9, 30), tzNy="America/New_York",
         onNyse=True, ssNyse=(9, 30, 10, 30), tzNyse="America/New_York",
         onPow=False, ssPow=(15, 0, 16, 0), tzPow="America/New_York",
         maxTradesSess=2, maxHoldMin=240, stairLen=2, pivHtf=1, pivLtf=2, keepLvl=3, mergeAtr=0.15,
         zoneRun=3, zoneMove=1.5, zoneReq=True, keepZones=8, proxAtr=0.25, blockCeil=True,
         modeOn=True, trendBody=60.0, trendSize=1.0, pbDepth=38.2,
         minRangeBars=3, maxRangeBars=20, minOpp=2, minRangeAtr=0.5, maxRangeAtr=4.0, minBodyPct=50.0,
         maxBreakPct=50.0, wickAtr=0.10, wickPct=20.0, maxWait=6, partPct=50.0, maxR=3.0,
         fastOn=True, fastR=1.5, fastBars=3, fastExit=True)


def rma_series(vals, n):
    out, s, cnt, acc = [], None, 0, 0.0
    for x in vals:
        if s is None:
            cnt += 1
            acc += x
            if cnt >= n:
                s = acc / n
        else:
            s = (s * (n - 1) + x) / n
        out.append(s)
    return out


def atr_series(o, h, l, c, n=14):
    tr = []
    for i in range(len(c)):
        if i == 0:
            tr.append(h[i] - l[i])
        else:
            tr.append(max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1])))
    return rma_series(tr, n)


def body_piv(o, c, j, n):
    """f_bodyPiv(n) evaluado en el índice j (Pine 334-350)."""
    if j - (2 * n - 1) < 0:
        return None, None
    is_res = is_sup = True
    hib = max(o[j], c[j])
    lob = min(o[j], c[j])
    for i in range(2 * n):
        k = j - i
        green, red = c[k] > o[k], c[k] < o[k]
        if i < n:
            is_res = is_res and red
            is_sup = is_sup and green
        else:
            is_res = is_res and green
            is_sup = is_sup and red
        hib = max(hib, o[k], c[k])
        lob = min(lob, o[k], c[k])
    return (hib if is_res else None), (lob if is_sup else None)


def pivot(vals, j, L, alto, empate):
    """ta.pivothigh/pivotlow(src, L, L) en j: centro j-L."""
    if j - 2 * L < 0:
        return None
    ctr = vals[j - L]
    izq = vals[j - 2 * L:j - L]
    der = vals[j - L + 1:j + 1]
    if alto:
        ok_i = all(ctr >= v for v in izq) if empate == "nuevo" else all(ctr > v for v in izq)
        ok_d = all(ctr > v for v in der)
    else:
        ok_i = all(ctr <= v for v in izq) if empate == "nuevo" else all(ctr < v for v in izq)
        ok_d = all(ctr < v for v in der)
    return ctr if (ok_i and ok_d) else None


def stair_series(h, l, L, empate):
    """f_stair (Pine 353-367) en cada índice."""
    out, h1, h2, l1, l2 = [], None, None, None, None
    for j in range(len(h)):
        ph = pivot(h, j, L, True, empate)
        pl = pivot(l, j, L, False, empate)
        if ph is not None:
            h2, h1 = h1, ph
        if pl is not None:
            l2, l1 = l1, pl
        if h2 is None or l2 is None:
            out.append(None)
        elif h1 > h2 and l1 > l2:
            out.append(1)
        elif h1 < h2 and l1 < l2:
            out.append(-1)
        else:
            out.append(0)
    return out


def grupo(t, tf):
    if tf == "W":
        d = t // DIA
        return (d - (d + 3) % 7)        # lunes
    return t // ({"D": DIA, "240": 4 * 3600_000, "60": 3600_000}[tf])


class HTF:
    """Velas de un marco superior agregadas de las de 15 min, con sus series."""

    def __init__(self, bars, tf, n, L, empate):
        self.g_of = []
        keys, O, H, Lo, C = [], [], [], [], []
        for b in bars:
            g = grupo(b[0], tf)
            if not keys or keys[-1] != g:
                keys.append(g)
                O.append(b[1]); H.append(b[2]); Lo.append(b[3]); C.append(b[4])
            else:
                H[-1] = max(H[-1], b[2]); Lo[-1] = min(Lo[-1], b[3]); C[-1] = b[4]
            self.g_of.append(len(keys) - 1)
        self.O, self.H, self.L, self.C = O, H, Lo, C
        self.atr = atr_series(O, H, Lo, C)
        self.piv = [body_piv(O, C, j, n) for j in range(len(C))]
        self.stair = stair_series(H, Lo, L, empate)

    def prev(self, i):
        """Índice del grupo cerrado anterior a la vela i del gráfico (None si no hay)."""
        g = self.g_of[i] - 1
        return g if g >= 0 else None

    def nuevo(self, i):
        """f_isNew(time[1] del marco): cambia el grupo anterior cerrado (y existe)."""
        if self.prev(i) is None:
            return False
        return i == 0 or self.g_of[i] != self.g_of[i - 1]


def en_sesion(t, ses, tz):
    lt = dt.datetime.fromtimestamp(t / 1000, tz=dt.timezone.utc).astimezone(tz)
    m = lt.hour * 60 + lt.minute
    a = ses[0] * 60 + ses[1]
    b = ses[2] * 60 + ses[3]
    return a <= m < b


def correr(bars, empate="nuevo", p=P):
    n = len(bars)
    T = [b[0] for b in bars]; O = [b[1] for b in bars]; H = [b[2] for b in bars]
    L = [b[3] for b in bars]; C = [b[4] for b in bars]
    atr = atr_series(O, H, L, C)
    D = HTF(bars, "D", p["pivHtf"], p["stairLen"], empate)
    H4 = HTF(bars, "240", p["pivHtf"], p["stairLen"], empate)
    H1 = HTF(bars, "60", p["pivLtf"], p["stairLen"], empate)
    W = HTF(bars, "W", 1, p["stairLen"], empate)
    sesiones = []
    for idx, on, ss, tz in ((1, p["onAsia"], p["ssAsia"], p["tzAsia"]), (2, p["onLon"], p["ssLon"], p["tzLon"]),
                            (3, p["onNy"], p["ssNy"], p["tzNy"]), (4, p["onNyse"], p["ssNyse"], p["tzNyse"]),
                            (5, p["onPow"], p["ssPow"], p["tzPow"])):
        if on:
            sesiones.append((idx, ss, ZoneInfo(tz)))

    # f_clean en el marco de la zona (= gráfico de 15 min): salida en cada vela
    zclean = [None] * n
    rDir = rCount = rOpp = 0
    rStart = rExt = rT0 = None
    for i in range(n):
        cd = 1 if C[i] > O[i] else -1 if C[i] < O[i] else 0
        z = None
        if rDir == 0:
            if cd != 0:
                rDir, rCount, rOpp, rStart, rExt, rT0 = cd, 1, 0, O[i], C[i], T[i]
        elif cd == rDir:
            rCount += 1
            rOpp = 0
            if (rDir == 1 and C[i] > rExt) or (rDir == -1 and C[i] < rExt):
                rExt = C[i]
        elif cd == -rDir:
            rOpp += 1
            if rOpp >= 2:
                if rCount >= p["zoneRun"] and atr[i] is not None and abs(rExt - rStart) >= p["zoneMove"] * atr[i]:
                    z = (max(rStart, rExt), min(rStart, rExt), rDir, rT0)
                rDir, rCount, rOpp = cd, 2, 0
                rStart = O[i - 1]
                rExt = max(C[i], C[i - 1]) if cd == 1 else min(C[i], C[i - 1])
                rT0 = T[i - 1]
        zclean[i] = z

    lvls = []      # dicts: price, dir, tfc, touches, broken
    zones = []     # dicts: top, bot, dir, active

    def trim(tfc, d):
        cnt = brk = 0
        for k in range(len(lvls) - 1, -1, -1):
            lv = lvls[k]
            if lv["tfc"] == tfc and lv["dir"] == d:
                if lv["broken"]:
                    brk += 1
                    if brk > 1:
                        del lvls[k]
                else:
                    cnt += 1
                    if cnt > p["keepLvl"]:
                        del lvls[k]

    def check(tfc, c, h, l):
        for lv in lvls:
            if lv["tfc"] == tfc and not lv["broken"]:
                brk = (c > lv["price"]) if lv["dir"] == 1 else (c < lv["price"])
                tch = (h >= lv["price"]) if lv["dir"] == 1 else (l <= lv["price"])
                if brk:
                    lv["broken"] = True
                elif tch:
                    lv["touches"] += 1
        trim(tfc, 1)
        trim(tfc, -1)

    def add(px, d, tfc, tol):
        merged = False
        for lv in lvls:
            if not merged and lv["tfc"] == tfc and lv["dir"] == d and not lv["broken"] and abs(lv["price"] - px) <= tol:
                lv["touches"] += 1
                merged = True
        if not merged:
            lvls.append(dict(price=px, dir=d, tfc=tfc, touches=0, broken=False))
            trim(tfc, d)
            if 1 <= tfc <= 3:
                for z in zones:
                    pad = (z["top"] - z["bot"]) * 0.08
                    if z["active"] and z["bot"] + pad < px < z["top"] - pad:
                        z["active"] = False

    def feed(tfc, c, h, l, res, sup, tol):
        check(tfc, c, h, l)
        if res is not None:
            add(res, 1, tfc, tol)
        if sup is not None:
            add(sup, -1, tfc, tol)

    def in_zone(px):
        return any(z["active"] and z["bot"] <= px <= z["top"] for z in zones)

    def next_level(side, frm, md):
        best, btfc = None, -1
        for lv in lvls:
            if not lv["broken"] and lv["dir"] == side:
                ahead = lv["price"] > frm + md if side == 1 else lv["price"] < frm - md
                nearer = best is None or (lv["price"] < best if side == 1 else lv["price"] > best)
                if ahead and nearer:
                    best, btfc = lv["price"], lv["tfc"]
        return best, btfc

    st = sd = 0
    sBias = 0; sMode = 1; preHi = preLo = None; sIdx = 0; tradesSess = 0
    blkL = blkS = False
    prev_idx = 0
    prev_day = None
    rTop = rBot = None; bHi = bLo = None; bBar = None; trig = None; wickSeen = False
    eP = sP = risk = r1 = tgt = preLvl = None; eBar = None; eT = None
    beOn = partDone = fastDone = False; fastCnt = 0
    t_break = None; sP0 = None
    trades = []
    for i in range(n):
        a = atr[i]
        cRng = H[i] - L[i]
        cBody = abs(C[i] - O[i])
        day = T[i] // DIA
        newDay = prev_day is None or day != prev_day
        prev_day = day
        # niveles (Pine 605-615)
        for tfc, ser in ((0, D), (1, H4), (2, H1)):
            if ser.nuevo(i):
                j = ser.prev(i)
                res, sup = ser.piv[j]
                feed(tfc, ser.C[j], ser.H[j], ser.L[j], res, sup, p["mergeAtr"] * (ser.atr[j] or 0.0))
        cres, csup = body_piv(O, C, i, p["pivLtf"])
        feed(4, C[i], H[i], L[i], cres, csup, p["mergeAtr"] * (a or 0.0))
        # zonas (Pine 666-675): salida de f_clean de la vela anterior
        if i >= 1 and zclean[i - 1] is not None and zclean[i - 1][2] != 0:
            zt, zb, zd, _ = zclean[i - 1]
            zones.append(dict(top=zt, bot=zb, dir=zd, active=True))
            while len(zones) > p["keepZones"]:
                zones.pop(0)
        # story (690-722)
        jd, jh, jw = D.prev(i), H4.prev(i), W.prev(i)
        dDir = 0 if jd is None else (1 if D.C[jd] > D.O[jd] else -1 if D.C[jd] < D.O[jd] else 0)
        hDir = 0 if jh is None else (1 if H4.C[jh] > H4.O[jh] else -1 if H4.C[jh] < H4.O[jh] else 0)
        wStair = None if jw is None else W.stair[jw]
        dStair = None if jd is None else D.stair[jd]
        story = dStair if wStair is None else wStair
        dAtr = None if jd is None else D.atr[jd]
        base = dAtr if dAtr is not None else (a * 10 if a is not None else None)
        prox = p["proxAtr"] * base if base is not None else None
        atC = atF = False
        dCeil = dFloor = None
        for lv in lvls:
            if lv["tfc"] == 0 and not lv["broken"] and prox is not None:
                if lv["dir"] == 1 and C[i] >= lv["price"] - prox:
                    atC = True
                if lv["dir"] == -1 and C[i] <= lv["price"] + prox:
                    atF = True
        if dDir != 0 and dDir == hDir:
            liveBias = dDir
        elif atC and not atF:
            liveBias = -1
        elif atF and not atC:
            liveBias = 1
        elif story is not None and story != 0:
            liveBias = story
        else:
            liveBias = dDir if dDir != 0 else hDir
        # pre-sesión (725-727)
        preRan, preDir, hHi, hLo = False, 0, None, None
        if jh is not None:
            hHi, hLo = H4.H[jh], H4.L[jh]
            rg = hHi - hLo
            preRan = rg > 0 and abs(H4.C[jh] - H4.O[jh]) >= p["trendBody"] / 100 * rg and rg >= p["trendSize"] * (H4.atr[jh] or 0.0)
            preDir = 1 if H4.C[jh] > H4.O[jh] else -1 if H4.C[jh] < H4.O[jh] else 0
        # sesiones (730-736)
        idx = 0
        for k, ss, tz in sesiones:
            if en_sesion(T[i], ss, tz):
                idx = k
                break
        sessStart = idx != 0 and idx != prev_idx
        prev_idx = idx
        if newDay:
            blkL = blkS = False
        if sessStart:
            sBias = liveBias
            sMode = 2 if (p["modeOn"] and preRan and preDir == liveBias and liveBias != 0) else 1
            preHi, preLo = hHi, hLo
            sIdx = idx
            tradesSess = 0
        if idx != 0 and p["blockCeil"]:
            if sBias == 1 and atC:
                blkL = True
            if sBias == -1 and atF:
                blkS = True

        # rango (799-820)
        def find_range(side):
            top = bot = None
            opp = 0
            res = (False, None, None, 0)
            for k in range(1, p["maxRangeBars"] + 1):
                if i - k < 0:
                    break
                top = max(O[i - k], C[i - k]) if top is None else max(top, O[i - k], C[i - k])
                bot = min(O[i - k], C[i - k]) if bot is None else min(bot, O[i - k], C[i - k])
                opp += (1 if C[i - k] < O[i - k] else 0) if side == 1 else (1 if C[i - k] > O[i - k] else 0)
                hgt = top - bot
                if a is not None and hgt > p["maxRangeAtr"] * a:
                    break
                outside = C[i] > top if side == 1 else C[i] < bot
                if k >= p["minRangeBars"] and opp >= p["minOpp"] and a is not None and hgt >= p["minRangeAtr"] * a and outside:
                    res = (True, top, bot, k)
            return res

        strongC = cRng > 0 and cBody >= p["minBodyPct"] / 100 * cRng
        doExit = doCancel = False
        exitPx = None
        why = ""
        if st == 0 and idx != 0 and sIdx == idx and tradesSess < p["maxTradesSess"] and sBias != 0:
            side = sBias
            ok_r, top, bot, k = find_range(side)
            ok = ok_r and strongC and (C[i] > O[i] if side == 1 else C[i] < O[i])
            if ok:
                hgt = top - bot
                px = H[i] if side == 1 else L[i]
                pbLvl = None
                if preHi is not None:
                    pbLvl = preHi - p["pbDepth"] / 100 * (preHi - preLo) if side == 1 else preLo + p["pbDepth"] / 100 * (preHi - preLo)
                sizeOk = cRng <= p["maxBreakPct"] / 100 * hgt
                pbOk = sMode != 2 or pbLvl is None or (bot <= pbLvl if side == 1 else top >= pbLvl)
                blkOk = not (blkL if side == 1 else blkS)
                zOk = (not p["zoneReq"]) or in_zone(px)
                if blkOk and sizeOk and pbOk and zOk:
                    st, sd = 1, side
                    rTop, rBot = top, bot
                    bHi, bLo, bBar, trig = H[i], L[i], i, px
                    wickSeen = False
                    t_break = T[i]
        if st == 1 and i > bBar:
            lw = (min(O[i], C[i]) - L[i]) if sd == 1 else (H[i] - max(O[i], C[i]))
            wickNow = a is not None and lw >= p["wickAtr"] * a and cRng > 0 and lw >= p["wickPct"] / 100 * cRng
            hit = H[i] >= trig if sd == 1 else L[i] <= trig
            if hit:
                if wickSeen or (wickNow and (O[i] < trig if sd == 1 else O[i] > trig)):
                    fillPx = max(O[i], trig) if sd == 1 else min(O[i], trig)
                    stp = bLo if sd == 1 else bHi
                    rsk = abs(fillPx - stp)
                    if rsk <= 0:
                        doCancel = True
                    else:
                        st = 2
                        eP, sP, sP0, risk = fillPx, stp, stp, rsk
                        r1 = fillPx + sd * rsk
                        eBar, eT = i, T[i]
                        beOn = partDone = fastDone = False
                        fastCnt = 0
                        tradesSess += 1
                        nl, _ = next_level(sd, fillPx, rsk * 0.05)
                        far, _ = next_level(sd, r1 - sd * rsk * 0.02, 0)
                        cap = fillPx + sd * p["maxR"] * rsk
                        if far is None or (far > cap if sd == 1 else far < cap):
                            tgt = cap
                        else:
                            tgt = far
                        preLvl = nl if (nl is not None and (nl < r1 if sd == 1 else nl > r1)) else None
                        if (C[i] <= sP) if sd == 1 else (C[i] >= sP):
                            doExit, exitPx, why = True, sP, "Stopped"
                else:
                    doCancel = True
            else:
                if wickNow and not wickSeen:
                    wickSeen = True
                if (C[i] < rTop) if sd == 1 else (C[i] > rBot):
                    doCancel = True
                elif i - bBar >= p["maxWait"]:
                    doCancel = True
        if doCancel:
            st = 0
        if st == 2 and i > eBar:
            stopped = L[i] <= sP if sd == 1 else H[i] >= sP
            if stopped:
                doExit = True
                exitPx = min(O[i], sP) if sd == 1 else max(O[i], sP)
                why = "Breakeven" if beOn else "Stopped"
            else:
                if not partDone and (H[i] >= r1 if sd == 1 else L[i] <= r1):
                    partDone = True
                    if not beOn:
                        beOn, sP = True, eP
                if not doExit and not beOn and preLvl is not None and (H[i] >= preLvl if sd == 1 else L[i] <= preLvl):
                    beOn, sP = True, eP
                if not doExit and (H[i] >= tgt if sd == 1 else L[i] <= tgt):
                    doExit, exitPx, why = True, tgt, "Target"
                if not doExit:
                    recta = (C[i] > O[i] and C[i] > C[i - 1]) if sd == 1 else (C[i] < O[i] and C[i] < C[i - 1])
                    fastCnt = fastCnt + 1 if recta else 0
                    rNow = (C[i] - eP) * sd / risk
                    if p["fastOn"] and not fastDone and rNow >= p["fastR"] and fastCnt >= p["fastBars"]:
                        fastDone = True
                        if p["fastExit"]:
                            doExit, exitPx, why = True, C[i], "Too fast"
                if not doExit and p["maxHoldMin"] > 0 and (T[i] + M15) - eT >= p["maxHoldMin"] * 60_000:
                    doExit, exitPx, why = True, C[i], "Time exit"
        if doExit:
            part = p["partPct"] / 100 if (partDone and p["partPct"] > 0) else 0.0
            rem = 1 - part
            r = part + rem * (exitPx - eP) * sd / risk
            trades.append({"lado": sd, "t_ruptura": t_break, "t_entrada": eT, "t_salida": T[i], "entrada": eP,
                           "stop": sP0, "salida": exitPx, "r": round(r, 6), "motivo": why, "parcial": part > 0})
            st = 0
    return trades


if __name__ == "__main__":
    bars = json.load(open(sys.argv[1]))
    bars = [b[:5] for b in bars]
    desde = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    hasta = int(sys.argv[3]) if len(sys.argv) > 3 else 10 ** 15
    empate = sys.argv[4] if len(sys.argv) > 4 else "nuevo"
    ops = [o for o in correr(bars, empate) if desde <= o["t_ruptura"] < hasta]
    print(json.dumps(ops))
