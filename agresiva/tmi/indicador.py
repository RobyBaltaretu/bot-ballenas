"""Capa A: The Mathematical Indicator vela a vela (velas CERRADAS de 15 min), con la semántica del Pine original.

Fuente de verdad: mathematical-indicator.pine (preset.REFERENCIA). Cada bloque cita las líneas que reproduce y el ORDEN
de evaluación es el del Pine (niveles → zonas → story → sesiones → posición → rango → disparo → orden stop →
cancelación → operación → salida → paquetes). La matriz de paridad (audit/agresiva/tmi/PARIDAD.md) enlaza cada línea
con su función y su prueba.

Datos de marcos superiores (request.security(..., expr[1], lookahead_on), líneas 454-460): durante cada vela del marco
superior se usan los valores de la vela ANTERIOR ya cerrada, iguales en todas las velas del gráfico que caen dentro, y
«nuevo» (f_isNew) se activa en la primera vela del gráfico de cada vela superior. Aquí las velas superiores se forman
agregando las del gráfico en UTC (o se siembran con velas superiores cerradas del exchange, para tener más historia).

Hipótesis dentro de la vela (las del propio indicador, línea 29-30): una orden stop se llena cuando una vela posterior la
cruza; si la mecha del «rubber band» y la rotura caen en la misma vela, se supone que la mecha fue primero (solo si la
vela abrió del lado bueno del disparo). Después de entrar, en cada vela se mira primero el stop, luego 1R, luego el nivel
previo, luego el objetivo. Todo eso es de la capa A: la capa B (ejecucion.py) no lo usa para llenar órdenes.

El estado es un dict serializable a JSON (None = na), para guardar y reanudar sin reconstruir nada.
"""

from agresiva.tmi import pine
from agresiva.tmi import preset as P

HIST_GRAFICO = 26


# ---------------------------------------------------------------- series de marcos superiores
def serie_nueva(tf, n_piv, len_esc, limpia=False):
    return {"tf": tf, "n": n_piv, "L": len_esc, "cur": None, "cerr": [], "atr": pine.atr_nuevo(),
            "esc": pine.escalera_nueva(), "out": None, "prevT": None,
            "limpia": {"rDir": 0, "rCount": 0, "rOpp": 0, "rStart": None, "rExt": None, "rT0": None} if limpia else None}


def _limpia_paso(st, bar, prev, a, min_run, min_move):
    """f_clean (líneas 383-423) en la vela `bar` de su serie; `prev` es la vela anterior de la serie (open[1]...)."""
    t, o, _, _, c = bar
    cd = 1 if c > o else -1 if c < o else 0
    zt = zb = z0 = None
    zd = 0
    if st["rDir"] == 0:
        if cd != 0:
            st.update(rDir=cd, rCount=1, rOpp=0, rStart=o, rExt=c, rT0=t)
    elif cd == st["rDir"]:
        st["rCount"] += 1
        st["rOpp"] = 0
        if (st["rDir"] == 1 and c > st["rExt"]) or (st["rDir"] == -1 and c < st["rExt"]):
            st["rExt"] = c
    elif cd == -st["rDir"]:
        st["rOpp"] += 1
        if st["rOpp"] >= 2:
            if st["rCount"] >= min_run and a is not None and abs(st["rExt"] - st["rStart"]) >= min_move * a:
                zt, zb = max(st["rStart"], st["rExt"]), min(st["rStart"], st["rExt"])
                zd, z0 = st["rDir"], st["rT0"]
            # open[1], close[1], time[1]: la vela anterior de la serie (siempre existe: hubo al menos dos opuestas)
            st.update(rDir=cd, rCount=2, rOpp=0, rStart=prev[1],
                      rExt=max(c, prev[4]) if cd == 1 else min(c, prev[4]), rT0=prev[0])
    return zt, zb, zd, z0


def _cerrar(s, c):
    """La vela en curso de la serie se cierra: calcula f_htf (líneas 374-379) en ella. Sus valores serán el `[1]` que
    verán las velas del gráfico de la vela superior siguiente."""
    bar = s["cur"]
    prev = s["cerr"][-1] if s["cerr"] else None
    s["cerr"].append(bar)
    guarda = max(2 * s["n"], 2 * s["L"] + 1, 2)
    if len(s["cerr"]) > guarda:
        del s["cerr"][: len(s["cerr"]) - guarda]
    a = pine.atr_paso(s["atr"], bar[2], bar[3], bar[4])
    res, sup = pine.giro_cuerpo(s["cerr"], s["n"])
    esc = pine.escalera_paso(s["esc"], [b[2] for b in s["cerr"]], [b[3] for b in s["cerr"]], s["L"])
    out = {"T": bar[0], "O": bar[1], "H": bar[2], "L": bar[3], "C": bar[4], "res": res, "sup": sup, "atr": a, "stair": esc}
    if s["limpia"] is not None:
        if prev is None:              # primera vela de la serie: f_clean solo puede arrancar un tramo
            prev = bar
        out["zona"] = _limpia_paso(s["limpia"], bar, prev, a, c["zoneRun"], c["zoneMove"])
    s["out"] = out
    s["cur"] = None


def alimentar(s, bar, c):
    """Añade una vela del gráfico a la serie. Devuelve True si en esta vela cambia la vela superior cerrada (f_isNew)."""
    ini = pine.inicio_tf(bar[0], s["tf"])
    if s["cur"] is not None and s["cur"][0] != ini:
        _cerrar(s, c)
    if s["cur"] is None:
        s["cur"] = [ini, bar[1], bar[2], bar[3], bar[4]]
    else:
        cur = s["cur"]
        cur[2] = max(cur[2], bar[2])
        cur[3] = min(cur[3], bar[3])
        cur[4] = bar[4]
    T = s["out"]["T"] if s["out"] else None
    nuevo = T is not None and (s["prevT"] is None or T != s["prevT"])
    s["prevT"] = T
    return nuevo


def sembrar(s, velas, c):
    """Velas YA CERRADAS del marco de la serie (del exchange), anteriores a la primera vela del gráfico."""
    if s["cur"] is not None or (s["out"] and velas and velas[0][0] <= s["out"]["T"]):
        raise ValueError("solo se siembra una serie vacía y en orden")
    for v in velas:
        s["cur"] = [pine.inicio_tf(v[0], s["tf"]), v[1], v[2], v[3], v[4]]
        _cerrar(s, c)


def _sgn(a, b):
    if a is None or b is None:
        return 0
    return 1 if a > b else -1 if a < b else 0


def _fmt_r(x):
    """str.tostring(x, "#.#")."""
    s = f"{x:.1f}"
    return s[:-2] if s.endswith(".0") else s


class Indicador:
    """Un gráfico (una moneda) del indicador. `paso()` procesa una vela cerrada y devuelve sus eventos."""

    def __init__(self, c=None, estado=None, simbolo="", decimales=8):
        self.c = c or P.cfg()
        self.simbolo = simbolo
        self.dec = decimales
        c = self.c
        self.chart = c["chart_tf"]
        self.dOk = pine.tf_ok(c["tfDay"], self.chart)
        self.hOk = pine.tf_ok(c["tf4h"], self.chart)
        self.oOk = pine.tf_ok(c["tfL3"], self.chart) and c["lvl1"]
        self.qOk = pine.tf_ok(c["tfL4"], self.chart) and c["lvl15"]
        self.zTf = c["tfZone"] if pine.minutos(c["tfZone"]) >= pine.minutos(self.chart) else self.chart
        ses = [(1, c["ssAsia"], c["tzAsia"], c["onAsia"]), (2, c["ssLon"], c["tzLon"], c["onLon"]),
               (3, c["ssNy"], c["tzNy"], c["onNy"]), (4, c["ssNyse"], c["tzNyse"], c["onNyse"]),
               (5, c["ssPow"], c["tzPow"], c["onPow"])]
        self.ses = pine.Sesiones([(i, s, tz) for i, s, tz, on in ses if on])
        self.s = estado if estado is not None else self._nuevo()

    def _nuevo(self):
        c = self.c
        series = {"D": serie_nueva(c["tfDay"], c["pivHtf"], c["stairLen"]),
                  "H": serie_nueva(c["tf4h"], c["pivHtf"], c["stairLen"]),
                  "W": serie_nueva(c["tfWeek"], 1, c["stairLen"]),
                  "Z": serie_nueva(self.zTf, 1, c["stairLen"], limpia=True)}
        if self.oOk:
            series["O"] = serie_nueva(c["tfL3"], c["pivLtf"], c["stairLen"])
        if self.qOk:
            series["Q"] = serie_nueva(c["tfL4"], c["pivLtf"], c["stairLen"])
        return {
            "v": 1, "n": -1, "t": None, "hist": [], "atr": pine.atr_nuevo(), "series": series,
            "lvls": [],              # [precio, dir, tfc, toques, roto, t]
            "zones": [],             # [techo, suelo, dir, t0, activa]
            "ses_prev": 0, "dia_prev": None,
            "sBias": 0, "sWhy": "", "sD": 0, "sH": 0, "sStory": None, "sMode": 1, "preHi": None, "preLo": None,
            "sIdx": 0, "tradesSess": 0, "blkL": False, "blkS": False,
            "st": 0, "sd": 0, "rTop": None, "rBot": None, "rT0": None, "rBars": 0, "rLiq": False, "rZone": False,
            "bHi": None, "bLo": None, "bBar": None, "bT": None, "trig": None, "wickSeen": False,
            "eP": None, "sP": None, "sP0": None, "risk": None, "r1": None, "tgt": None, "tgtSrc": "", "preLvl": None,
            "eBar": None, "eT": None, "beOn": False, "partDone": False, "fastDone": False, "fastCnt": 0,
            "lastSkip": "",
            "nTr": 0, "nW": 0, "nL": 0, "nBE": 0, "sumR": 0.0, "grossW": 0.0, "grossL": 0.0, "lastR": None, "lastExit": "",
        }

    def sembrar(self, tf_clave, velas):
        sembrar(self.s["series"][tf_clave], velas, self.c)

    # ------------------------------------------------------------ niveles (líneas 497-661)
    def _trim(self, tfc, d):
        cnt = brk = 0
        lv = self.s["lvls"]
        for i in range(len(lv) - 1, -1, -1):
            x = lv[i]
            if x[2] == tfc and x[1] == d:
                if x[4]:
                    brk += 1
                    if brk > 1 or not self.c["showBroken"]:
                        del lv[i]
                else:
                    cnt += 1
                    if cnt > self.c["keepLvl"]:
                        del lv[i]

    def _check(self, tfc, c, h, l):
        for x in self.s["lvls"]:
            if x[2] == tfc and not x[4]:
                brk = (c is not None and c > x[0]) if x[1] == 1 else (c is not None and c < x[0])
                tch = (h is not None and h >= x[0]) if x[1] == 1 else (l is not None and l <= x[0])
                if brk:
                    x[4] = True
                elif tch:
                    x[3] += 1
        self._trim(tfc, 1)
        self._trim(tfc, -1)

    def _mess(self, px):
        for z in self.s["zones"]:
            pad = (z[0] - z[1]) * 0.08
            if z[4] and z[1] + pad < px < z[0] - pad:
                z[4] = False

    def _add(self, px, t, d, tfc, tol):
        merged = False
        for x in self.s["lvls"]:
            if not merged and x[2] == tfc and x[1] == d and not x[4] and abs(x[0] - px) <= tol:
                x[3] += 1
                merged = True
        if not merged:
            self.s["lvls"].append([px, d, tfc, 0, False, t])
            self._trim(tfc, d)
            if 1 <= tfc <= 3:
                self._mess(px)

    def _feed(self, tfc, c, h, l, res, sup, t, tol):
        self._check(tfc, c, h, l)
        if res is not None:
            self._add(res, t, 1, tfc, tol)
        if sup is not None:
            self._add(sup, t, -1, tfc, tol)

    def _daily_map(self, px, prox):
        ceil = flr = None
        atC = atF = False
        for x in self.s["lvls"]:
            if x[2] == 0 and not x[4]:
                if x[1] == 1:
                    if x[0] >= px:
                        ceil = x[0] if ceil is None else min(ceil, x[0])
                    if prox is not None and px >= x[0] - prox:
                        atC = True
                else:
                    if x[0] <= px:
                        flr = x[0] if flr is None else max(flr, x[0])
                    if prox is not None and px <= x[0] + prox:
                        atF = True
        return ceil, flr, atC, atF

    def next_level(self, side, frm, min_dist):
        """f_nextLevel (líneas 648-661): nivel sin romper más cercano por delante, cualquier marco."""
        best, btfc = None, -1
        for x in self.s["lvls"]:
            if not x[4] and x[1] == side:
                ahead = x[0] > frm + min_dist if side == 1 else x[0] < frm - min_dist
                nearer = best is None or (x[0] < best if side == 1 else x[0] > best)
                if ahead and nearer:
                    best, btfc = x[0], x[2]
        return best, btfc

    def in_zone(self, px):
        return any(z[4] and z[1] <= px <= z[0] for z in self.s["zones"])

    def tf_name(self, tfc):
        c = self.c
        return pine.tf_label([c["tfDay"], c["tf4h"], c["tfL3"], c["tfL4"], self.chart][tfc])

    # ------------------------------------------------------------ rango (líneas 799-840)
    def _find_range(self, side, a, hist):
        c = self.c
        top = bot = None
        opp, ok, bTop, bBot, bK = 0, False, None, None, 0
        close = hist[-1][4]
        for k in range(1, c["maxRangeBars"] + 1):
            if k >= len(hist):              # open[k] = na: top/bot pasan a na y nada vuelve a valer
                break
            _, o, _, _, cl = hist[-1 - k]
            top = max(o, cl) if top is None else max(top, o, cl)
            bot = min(o, cl) if bot is None else min(bot, o, cl)
            opp += (1 if cl < o else 0) if side == 1 else (1 if cl > o else 0)
            hgt = top - bot
            if a is not None and hgt > c["maxRangeAtr"] * a:
                break
            outside = close > top if side == 1 else close < bot
            if k >= c["minRangeBars"] and opp >= c["minOpp"] and a is not None and hgt >= c["minRangeAtr"] * a and outside:
                ok, bTop, bBot, bK = True, top, bot, k
        return ok, bTop, bBot, bK

    @staticmethod
    def _liq_grab(side, k, hist):
        grab, ext = False, None
        if k >= 2:
            for i in range(k, 0, -1):
                _, _, h, l, cl = hist[-1 - i]
                if ext is not None:
                    if side == 1 and l < ext and cl > ext:
                        grab = True
                    if side == -1 and h > ext and cl < ext:
                        grab = True
                ext = (l if side == 1 else h) if ext is None else (min(ext, l) if side == 1 else max(ext, h))
        return grab

    # ------------------------------------------------------------ una vela
    def paso(self, t, o, h, l, c):
        """Procesa una vela CERRADA del gráfico. Devuelve la lista de eventos en el orden de las alertas del Pine."""
        S, C = self.s, self.c
        if S["t"] is not None and t <= S["t"]:
            return []                      # idempotente: una vela ya vista no se procesa dos veces
        bar = [t, o, h, l, c]
        S["n"] += 1
        S["t"] = t
        S["hist"].append(bar)
        if len(S["hist"]) > HIST_GRAFICO:
            del S["hist"][: len(S["hist"]) - HIST_GRAFICO]
        hist = S["hist"]
        n = S["n"]
        atr = pine.atr_paso(S["atr"], h, l, c)                      # 441
        cRng, cBody = h - l, abs(c - o)                              # 445-446
        dia = pine.dia_utc(t)
        newDay = S["dia_prev"] is None or dia != S["dia_prev"]      # 444 timeframe.change("D")
        S["dia_prev"] = dia

        se = S["series"]                                             # 454-460
        dNew = alimentar(se["D"], bar, C)
        hNew = alimentar(se["H"], bar, C)
        oNew = alimentar(se["O"], bar, C) if "O" in se else False
        qNew = alimentar(se["Q"], bar, C) if "Q" in se else False
        alimentar(se["W"], bar, C)
        zNew = alimentar(se["Z"], bar, C)
        d = se["D"]["out"] or {}
        hh = se["H"]["out"] or {}
        w = se["W"]["out"] or {}
        cRes, cSup = pine.giro_cuerpo(hist, C["pivLtf"])             # 463
        cTT = hist[-1 - C["pivLtf"]][0] if len(hist) > C["pivLtf"] else None

        # ② niveles (605-615)
        if self.dOk and C["lvlD"] and dNew:
            self._feed(0, d["C"], d["H"], d["L"], d["res"], d["sup"], d["T"], C["mergeAtr"] * (d["atr"] or 0))
        if self.hOk and C["lvl4"] and hNew:
            self._feed(1, hh["C"], hh["H"], hh["L"], hh["res"], hh["sup"], hh["T"], C["mergeAtr"] * (hh["atr"] or 0))
        if self.oOk and oNew:
            x = se["O"]["out"]
            self._feed(2, x["C"], x["H"], x["L"], x["res"], x["sup"], x["T"], C["mergeAtr"] * (x["atr"] or 0))
        if self.qOk and qNew:
            x = se["Q"]["out"]
            self._feed(3, x["C"], x["H"], x["L"], x["res"], x["sup"], x["T"], C["mergeAtr"] * (x["atr"] or 0))
        if C["lvlC"]:
            self._feed(4, c, h, l, cRes, cSup, cTT, C["mergeAtr"] * (atr or 0))

        # ② zonas limpias (666-675)
        zo = (se["Z"]["out"] or {}).get("zona")
        if zNew and zo and zo[0] is not None and zo[2] != 0:
            S["zones"].append([zo[0], zo[1], zo[2], zo[3], True])
            while len(S["zones"]) > C["keepZones"]:
                S["zones"].pop(0)

        # ① story (690-722)
        dDir = _sgn(d.get("C"), d.get("O")) if self.dOk else 0
        hDir = _sgn(hh.get("C"), hh.get("O")) if self.hOk else 0
        wStair = w.get("stair")
        storyStair = d.get("stair") if wStair is None else wStair
        storyTf = "daily" if wStair is None else "weekly"
        dAtr = d.get("atr")
        base = dAtr if dAtr is not None else (atr * 10 if atr is not None else None)
        prox = C["proxAtr"] * base if base is not None else None
        dCeil, dFloor, atCeil, atFloor = self._daily_map(c, prox)
        liveBias, liveWhy = self._resolve(dDir, hDir, storyStair, atCeil, atFloor, storyTf)

        # 725-727
        hH, hL, hC, hO, hAtr = hh.get("H"), hh.get("L"), hh.get("C"), hh.get("O"), hh.get("atr")
        preRange = hH - hL if hH is not None else None
        preRan = bool(self.hOk and preRange is not None and preRange > 0
                      and abs(hC - hO) >= C["trendBody"] / 100 * preRange and preRange >= C["trendSize"] * (hAtr or 0))
        preDir = _sgn(hC, hO)

        # sesiones (730-736)
        sessIdx = self.ses.indice(t)
        sessStart = sessIdx != 0 and sessIdx != S["ses_prev"]
        S["ses_prev"] = sessIdx

        ev = {}
        if newDay:                                                   # 759-761
            S["blkL"] = S["blkS"] = False
        if sessStart:                                                # 763-774
            S.update(sBias=liveBias, sWhy=liveWhy, sD=dDir, sH=hDir, sStory=storyStair,
                     sMode=2 if (C["modeOn"] and preRan and preDir == liveBias and liveBias != 0) else 1,
                     preHi=hH, preLo=hL, sIdx=sessIdx, tradesSess=0)
            ev["SESSION_BIAS"] = True
        if sessIdx != 0 and C["blockCeil"]:                          # 786-790
            if S["sBias"] == 1 and atCeil:
                S["blkL"] = True
            if S["sBias"] == -1 and atFloor:
                S["blkS"] = True
        posPct = (c - dFloor) / (dCeil - dFloor) * 100 if (dCeil is not None and dFloor is not None and dCeil > dFloor) else None

        # ③ rango y vela de ruptura (836-840)
        okL, topL, botL, kL = self._find_range(1, atr, hist)
        okS, topS, botS, kS = self._find_range(-1, atr, hist)
        liqL, liqS = self._liq_grab(1, kL, hist), self._liq_grab(-1, kS, hist)
        strongC = cRng > 0 and cBody >= C["minBodyPct"] / 100 * cRng

        why, exitPx, exitR = "", None, None
        doCancel = doExit = False
        skip = None
        # 908-962
        if S["st"] == 0 and sessIdx != 0 and S["sIdx"] == sessIdx and S["tradesSess"] < C["maxTradesSess"] and S["sBias"] != 0:
            side = S["sBias"]
            ok = (okL and c > o and strongC) if side == 1 else (okS and c < o and strongC)
            if ok:
                top, bot, k = (topL, botL, kL) if side == 1 else (topS, botS, kS)
                hgt = top - bot
                px = h if side == 1 else l
                pbLvl = None
                if S["preHi"] is not None and S["preLo"] is not None:
                    span = S["preHi"] - S["preLo"]
                    pbLvl = S["preHi"] - C["pbDepth"] / 100 * span if side == 1 else S["preLo"] + C["pbDepth"] / 100 * span
                sizeOk = cRng <= C["maxBreakPct"] / 100 * hgt
                pbOk = S["sMode"] != 2 or pbLvl is None or (bot <= pbLvl if side == 1 else top >= pbLvl)
                blkOk = not (S["blkL"] if side == 1 else S["blkS"])
                zOk = not C["zoneReq"] or self.in_zone(px)
                if not blkOk:
                    skip = "AT DAILY CEILING · come back tomorrow" if side == 1 else "AT DAILY FLOOR · come back tomorrow"
                elif not sizeOk:
                    skip = f"breakout candle > {C['maxBreakPct']:.0f}% of the range"
                elif not pbOk:
                    skip = "pre-session ran · wait for a pullback"
                elif not zOk:
                    skip = "no clean zone here"
                else:
                    S.update(st=1, sd=side, rTop=top, rBot=bot, rBars=k, rT0=hist[-1 - k][0],
                             rLiq=liqL if side == 1 else liqS, rZone=self.in_zone(px), bHi=h, bLo=l, bBar=n, bT=t,
                             trig=px, wickSeen=False, lastSkip="")
                    ev["STOP_ORDER_PLACED"] = True
                if skip:
                    S["lastSkip"] = skip

        # 965-1044: orden stop en marcha
        if S["st"] == 1 and n > S["bBar"]:
            sd, trig = S["sd"], S["trig"]
            lw = (min(o, c) - l) if sd == 1 else (h - max(o, c))
            wickNow = atr is not None and lw >= C["wickAtr"] * atr and cRng > 0 and lw >= C["wickPct"] / 100 * cRng
            hit = h >= trig if sd == 1 else l <= trig
            if hit:
                dipFirst = S["wickSeen"] or (wickNow and (o < trig if sd == 1 else o > trig))
                if dipFirst:
                    fillPx = max(o, trig) if sd == 1 else min(o, trig)
                    buf = C["bufTicks"] * self._tick()
                    stp = S["bLo"] - buf if sd == 1 else S["bHi"] + buf
                    rsk = abs(fillPx - stp)
                    if rsk <= 0:
                        doCancel, why = True, "no room for a stop"
                    else:
                        if not S["wickSeen"]:
                            ev["_WICK"] = True
                        r1 = fillPx + sd * rsk
                        S.update(st=2, eP=fillPx, sP=stp, sP0=stp, risk=rsk, r1=r1, eBar=n, eT=t, beOn=False,
                                 partDone=False, fastDone=False, fastCnt=0)
                        S["tradesSess"] += 1
                        ev["ENTRY"] = True
                        nl, _ = self.next_level(sd, fillPx, rsk * 0.05)
                        far, farTfc = self.next_level(sd, r1 - sd * rsk * 0.02, 0)
                        capPx = fillPx + sd * C["maxR"] * rsk
                        if C["exitPlan"] == P.EX_1R:
                            S["tgt"], S["tgtSrc"] = r1, "1:1"
                        elif far is None or (far > capPx if sd == 1 else far < capPx):
                            S["tgt"], S["tgtSrc"] = capPx, _fmt_r(C["maxR"]) + "R cap · open space"
                        else:
                            S["tgt"], S["tgtSrc"] = far, self.tf_name(farTfc) + (" ceiling" if sd == 1 else " floor")
                        S["preLvl"] = nl if (nl is not None and (nl < r1 if sd == 1 else nl > r1)) else None
                        if (c <= stp) if sd == 1 else (c >= stp):          # 1026
                            doExit, exitPx, why = True, stp, "Stopped"
                else:
                    doCancel, why = True, "nipple wick · broke with no dip first"
            else:
                if wickNow and not S["wickSeen"]:
                    S["wickSeen"] = True
                    ev["_WICK"] = True
                    ev["_MECHA"] = True             # interno (no es alerta del Pine): la mecha llegó y la orden sigue
                if (c < S["rTop"]) if sd == 1 else (c > S["rBot"]):
                    doCancel, why = True, "closed back inside the range"
                elif n - S["bBar"] >= C["maxWait"]:
                    doCancel, why = True, "stop order expired"

        if doCancel:                                                  # 1046-1049
            S["st"] = 0
            S["lastSkip"] = why
            ev["STOP_ORDER_CANCELLED"] = True

        # 1068-1109: en la operación
        if S["st"] == 2 and n > S["eBar"]:
            sd, eP = S["sd"], S["eP"]
            stopped = l <= S["sP"] if sd == 1 else h >= S["sP"]
            if stopped:
                doExit = True
                exitPx = min(o, S["sP"]) if sd == 1 else max(o, S["sP"])
                if S["beOn"]:
                    why = (f"rest out at breakeven · {C['partPct']:.0f}% banked at 1R"
                           if (S["partDone"] and C["partPct"] > 0 and C["exitPlan"] == P.EX_LEVEL) else "Breakeven")
                else:
                    why = "Stopped"
            else:
                if not S["partDone"] and (h >= S["r1"] if sd == 1 else l <= S["r1"]):
                    if C["exitPlan"] == P.EX_1R:
                        doExit, exitPx, why = True, S["r1"], "1:1 target"
                    else:
                        S["partDone"] = True
                        if not S["beOn"]:
                            S["beOn"], S["sP"] = True, eP
                            ev["BREAKEVEN"] = True
                if (not doExit and not S["beOn"] and S["preLvl"] is not None
                        and (h >= S["preLvl"] if sd == 1 else l <= S["preLvl"])):
                    S["beOn"], S["sP"] = True, eP
                    ev["BREAKEVEN"] = True
                if not doExit and (h >= S["tgt"] if sd == 1 else l <= S["tgt"]):
                    doExit, exitPx, why = True, S["tgt"], "Target · " + S["tgtSrc"]
                if not doExit:
                    pc = hist[-2][4] if len(hist) >= 2 else None
                    recta = (c > o and pc is not None and c > pc) if sd == 1 else (c < o and pc is not None and c < pc)
                    S["fastCnt"] = S["fastCnt"] + 1 if recta else 0
                    rNow = (c - eP) * sd / S["risk"]
                    if C["fastOn"] and not S["fastDone"] and rNow >= C["fastR"] and S["fastCnt"] >= C["fastBars"]:
                        S["fastDone"] = True
                        ev["TOO_FAST_TAKE_PROFIT"] = True
                        if C["fastExit"]:
                            doExit, exitPx, why = True, c, "Too fast · took profit"
                if not doExit and C["maxHoldMin"] > 0 and (t + pine.minutos(self.chart) * pine.MIN_MS) - S["eT"] >= C["maxHoldMin"] * 60_000:
                    doExit, exitPx, why = True, c, "Time exit"

        operacion = None
        if doExit:                                                    # 1121-1139
            usePart = S["partDone"] and C["partPct"] > 0 and C["exitPlan"] == P.EX_LEVEL
            partial = C["partPct"] / 100 if usePart else 0.0
            remain = 1 - C["partPct"] / 100 if usePart else 1.0
            exitR = partial + remain * (exitPx - S["eP"]) * S["sd"] / S["risk"]
            S["nTr"] += 1
            S["sumR"] += exitR
            if exitR > 0.05:
                S["nW"] += 1
                S["grossW"] += exitR
            elif exitR < -0.05:
                S["nL"] += 1
                S["grossL"] += -exitR
            else:
                S["nBE"] += 1
            S["lastR"], S["lastExit"] = exitR, why
            S["st"] = 0
            ev["EXIT"] = True
            operacion = {"simbolo": self.simbolo, "lado": S["sd"], "t_ruptura": S["bT"], "t_entrada": S["eT"], "t_salida": t,
                         "entrada": S["eP"], "stop": S["sP0"], "riesgo": S["risk"], "r1": S["r1"], "objetivo": S["tgt"],
                         "fuente_objetivo": S["tgtSrc"], "nivel_previo": S["preLvl"], "salida": exitPx, "r": exitR,
                         "motivo": why, "parcial": usePart, "breakeven": S["beOn"], "sesion": S["sIdx"],
                         "velas": n - S["eBar"], "rango_velas": S["rBars"], "liquidez": S["rLiq"]}

        ctx = {"t": t, "o": o, "h": h, "l": l, "c": c, "atr": atr, "cRng": cRng, "cBody": cBody, "sessIdx": sessIdx,
               "dCeil": dCeil, "dFloor": dFloor, "atCeil": atCeil, "atFloor": atFloor, "posPct": posPct,
               "exitPx": exitPx, "exitR": exitR, "why": why, "storyTf": storyTf, "wick": bool(ev.get("_WICK")),
               "skip": skip}
        self.ultimo_ctx = ctx
        eventos = []
        estado_ahora = self.status_now()
        orden = [("SESSION_BIAS", estado_ahora), ("STOP_ORDER_PLACED", "ORDER_WORKING"), ("STOP_ORDER_CANCELLED", "CANCELLED"),
                 ("ENTRY", "OPEN"), ("BREAKEVEN", "OPEN"),
                 ("TOO_FAST_TAKE_PROFIT", "OPEN" if S["st"] == 2 else "CLOSED"), ("EXIT", "CLOSED")]
        if C["botMode"] != P.PK_OFF:
            for nombre, status in orden:
                if ev.get(nombre):
                    e = {"evento": nombre, "t": t, "paquete": self.paquete(nombre, status, ctx)}
                    if nombre == "EXIT":
                        e["operacion"] = operacion
                    eventos.append(e)
            if C["botMode"] == P.PK_EVERY and not eventos:
                eventos.append({"evento": "BAR_CLOSE", "t": t, "paquete": self.paquete("BAR_CLOSE", estado_ahora, ctx)})
        if skip:
            eventos.append({"evento": "_DESCARTE", "t": t, "motivo": skip, "lado": S["sBias"]})
        if ev.get("_MECHA") and S["st"] == 1:
            eventos.append({"evento": "_MECHA", "t": t})
        if operacion and not any(e["evento"] == "EXIT" for e in eventos):
            eventos.append({"evento": "_EXIT", "t": t, "operacion": operacion})
        return eventos

    def _resolve(self, d, h, story, atC, atF, storyTf):
        """f_resolve (697-720)."""
        tie = self.c["tieMode"]
        if d != 0 and d == h:
            return d, "2 candles agree"
        if tie == P.TIE_SKIP:
            return 0, "Mixed → stand aside"
        if tie == P.TIE_DAILY:
            return d, "Mixed → daily candle wins"
        if atC and not atF:
            return -1, "Mixed → at a daily ceiling → SELL"
        if atF and not atC:
            return 1, "Mixed → at a daily floor → BUY"
        if story is not None and story != 0:
            return story, "Mixed → " + storyTf + " staircase " + ("up" if story == 1 else "down")
        return (d if d != 0 else h), "Mixed → daily candle (stronger)"

    def _tick(self):
        return 10 ** -self.dec

    def status_now(self):
        st = self.s["st"]
        return "OPEN" if st == 2 else "ORDER_WORKING" if st == 1 else "FLAT"

    # ------------------------------------------------------------ paquete JSON (líneas 1194-1228)
    def _num(self, x):
        return None if x is None else round(x, self.dec)

    @staticmethod
    def _r(x, nd):
        return None if x is None else round(x, nd)

    def paquete(self, ev, status, ctx):
        S, C = self.s, self.c
        st, sd = S["st"], S["sd"]
        c_ = ctx["c"]
        oNow = (c_ - S["eP"]) * sd / S["risk"] if (st == 2 and S["risk"]) else None
        wr = S["nW"] / S["nTr"] * 100 if S["nTr"] > 0 else None
        hasS = st >= 1 or ev in ("STOP_ORDER_CANCELLED", "EXIT", "TOO_FAST_TAKE_PROFIT")
        hasT = st == 2 or ev in ("EXIT", "TOO_FAST_TAKE_PROFIT")
        sdx = sd if hasS else 0
        nombres = {1: "Asia", 2: "London", 3: "New York", 4: "NYSE", 5: "Power Hour"}
        sesion = nombres.get(S["sIdx"], "—")
        bias = {1: "BUY", -1: "SELL"}.get(S["sBias"], "NONE")
        modo = "PULLBACK" if S["sMode"] == 2 else "BREAKOUT"
        dirw = lambda x: {1: "UP", -1: "DOWN"}.get(x, "FLAT")
        stair = None if S["sStory"] is None else {1: "UP", -1: "DOWN"}.get(S["sStory"], "BOX")
        nCeil, nCeilT = self.next_level(1, c_, 0)
        nFloor, nFloorT = self.next_level(-1, c_, 0)
        rng, atr = ctx["cRng"], ctx["atr"]
        buf = C["bufTicks"] * self._tick()
        return {
            "schema": P.SCHEMA, "event": ev, "tag": C["botTag"], "symbol": self.simbolo, "timeframe": self.chart,
            "time": _iso(ctx["t"] + pine.minutos(self.chart) * pine.MIN_MS),
            "state_code": f"MATH|{self.simbolo}|{self.chart}|{sesion.upper()}|{bias}|{modo}|{status}",
            "candle": {"open": self._num(ctx["o"]), "high": self._num(ctx["h"]), "low": self._num(ctx["l"]),
                       "close": self._num(c_),
                       "direction": "bull" if c_ > ctx["o"] else "bear" if c_ < ctx["o"] else "flat",
                       "body_pct": self._r(ctx["cBody"] / rng * 100, 1) if rng > 0 else None,
                       "upper_wick_pct": self._r((ctx["h"] - max(ctx["o"], c_)) / rng * 100, 1) if rng > 0 else None,
                       "lower_wick_pct": self._r((min(ctx["o"], c_) - ctx["l"]) / rng * 100, 1) if rng > 0 else None,
                       "range_atr": self._r(rng / atr, 2) if (atr and atr > 0) else None},
            "session": {"name": sesion, "live": ctx["sessIdx"] != 0, "trades": S["tradesSess"], "max_trades": C["maxTradesSess"]},
            "story": {"bias": bias, "daily_candle": dirw(S["sD"]), "h4_candle": dirw(S["sH"]),
                      "staircase": stair or "UNKNOWN", "staircase_tf": ctx["storyTf"], "reason": S["sWhy"]},
            "zone": {"mode": modo, "daily_ceiling": self._num(ctx["dCeil"]), "daily_floor": self._num(ctx["dFloor"]),
                     "position_pct": self._r(ctx["posPct"], 1), "at_daily_ceiling": ctx["atCeil"],
                     "at_daily_floor": ctx["atFloor"],
                     "blocked_today": S["blkL"] if S["sBias"] == 1 else S["blkS"] if S["sBias"] == -1 else False,
                     "in_clean_zone": self.in_zone(c_), "next_ceiling": self._num(nCeil),
                     "next_ceiling_tf": None if nCeil is None else self.tf_name(nCeilT), "next_floor": self._num(nFloor),
                     "next_floor_tf": None if nFloor is None else self.tf_name(nFloorT)},
            "setup": {"side": {1: "LONG", -1: "SHORT"}.get(sdx, "NONE"), "range_top": self._num(S["rTop"]) if hasS else None,
                      "range_bottom": self._num(S["rBot"]) if hasS else None, "range_candles": S["rBars"] if hasS else None,
                      "liquidity_grab": bool(hasS and S["rLiq"]), "in_clean_zone": bool(hasS and S["rZone"]),
                      "breakout_high": self._num(S["bHi"]) if hasS else None,
                      "breakout_low": self._num(S["bLo"]) if hasS else None,
                      "rubber_band": bool(hasS and (S["wickSeen"] or ctx["wick"]))},
            "order": {"active": st == 1, "type": "STOP", "action": {1: "BUY", -1: "SELL"}.get(sdx, "NONE"),
                      "price": self._num(S["trig"]) if hasS else None,
                      "stop_loss": self._num((S["bLo"] - buf) if sd == 1 else (S["bHi"] + buf)) if hasS and S["bLo"] is not None else None,
                      "cancel_after_candles": C["maxWait"]},
            "trade": {"status": status, "entry": self._num(S["eP"]) if hasT else None,
                      "stop": self._num(S["sP"]) if hasT else None, "risk_per_unit": self._num(S["risk"]) if hasT else None,
                      "take_profit_1r": self._num(S["r1"]) if hasT else None, "target": self._num(S["tgt"]) if hasT else None,
                      "target_source": S["tgtSrc"] if hasT else None, "breakeven": bool(hasT and S["beOn"]),
                      "close_pct_at_1r": round(C["partPct"]) if C["exitPlan"] == P.EX_LEVEL else 0,
                      "open_r": self._r(oNow, 2),
                      "exit_price": self._num(ctx["exitPx"]) if ev == "EXIT" else None,
                      "result_r": self._r(ctx["exitR"], 2) if ev == "EXIT" else None,
                      "note": ctx["why"] if ev in ("EXIT", "STOP_ORDER_CANCELLED") else ""},
            "record": {"trades": S["nTr"], "wins": S["nW"], "breakeven": S["nBE"], "losses": S["nL"],
                       "win_rate": self._r(wr, 1), "net_r": round(S["sumR"], 2), "note": "this chart's history, no fees"},
        }


def _iso(ms):
    import time as _t
    return _t.strftime("%Y-%m-%dT%H:%M:%SZ", _t.gmtime(ms / 1000))
