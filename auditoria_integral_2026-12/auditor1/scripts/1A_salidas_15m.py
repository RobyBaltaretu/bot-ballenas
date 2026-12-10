"""1A_salidas_15m.py — Auditor 1, parte 1A. ¿La ventaja de «solo stop + tiempo» sobre la salida actual de ruptura_4h es
un artefacto del supuesto intrabar «peor» de las velas de 4 h? Repite las MISMAS entradas de 1A_backtest.py con velas de
15 min y una gestión como la del bot en vivo:
  - stop inicial a 1 R; paso a sin pérdidas INMEDIATO al avanzar breakeven_tras_r (gestor: no espera al cierre);
  - objetivo 1 (orden límite) con cobro parcial solo si el precio lo CRUZA (CP-M22), y stop a sin pérdidas;
  - stop dinámico (trailing) que solo se mueve al CERRAR una vela de 4 h, con el extremo de las velas cerradas (CP-M04);
  - objetivo final por cruce; cierre por tiempo a las 30 velas de 4 h;
  - dentro de una vela de 15 min, si se tocan stop y objetivo, cuenta el stop (sigue siendo conservador, pero la
    ambigüedad es 16 veces menor).
Mismos costes que el laboratorio (taker 0,045 %, maker 0,015 %, deslizamiento 0,02 % + 5 % del ATR relativo) y
funding de Binance.

Uso: python 1A_salidas_15m.py <copia_repo> <dir_agg_4h> <dir_15m> <dir_funding> <csv_operaciones> <salida_json>
"""
import bisect
import csv
import json
import math
import os
import random
import sys

COPIA, DIR_AGG, DIR_15, DIR_FUND, CSV_OPS, SALIDA = sys.argv[1:7]
sys.path.insert(0, COPIA)
import senales as sn          # noqa: E402

TF = 4 * 3600
M15 = 900
FEE_T, FEE_M = 0.00045, 0.00015
SAL = {"tp1_r": 1.5, "parcial_pct": 50, "tp_final_r": 4.0, "trailing_r": 1.5, "breakeven_tras_r": 1.0,
       "mover_stop_min_r": 0.25}
BARRAS = 30


def fund_de(m):
    p = os.path.join(DIR_FUND, m + ".json")
    if not os.path.exists(p):
        return None
    regs = sorted(json.load(open(p)))
    t = [r[0] / 1000 for r in regs]
    acum = [0.0]
    for r in regs:
        acum.append(acum[-1] + r[1] * 100)
    return t, acum


def fund_suma(f, t0, t1):
    if not f:
        return 0.0
    t, acum = f
    return acum[bisect.bisect_right(t, t1)] - acum[bisect.bisect_right(t, t0)]


def simular(v15, i0, lado, entrada, sl_pct, desl, limite, modo):
    """modo 'actual' o 'tiempo'. v15: listas (t,o,h,l,c) de 15 min; i0: primera vela de 15 min de la entrada."""
    s = 1 if lado == "L" else -1
    rd = entrada * sl_pct / 100
    sl = entrada - s * rd
    tp1 = entrada + s * SAL["tp1_r"] * rd
    tpf = entrada + s * SAL["tp_final_r"] * rd
    be = entrada + s * entrada * (FEE_T + FEE_T) * 1.2
    feer = lambda f: f * 100 / sl_pct            # noqa: E731
    restante, real, amb = 1.0, 0.0, 0
    tp1_hecho = en_be = False
    mejor_cerrado = entrada                       # extremo favorable de las velas de 4 h YA cerradas
    mejor_bloque = entrada
    T, O, H, L, Cc = v15
    k = i0
    bloque_actual = int(T[i0] // TF)

    def realizar(fr, px, fee):
        return fr * (s * (px - entrada) / rd - feer(FEE_T) - feer(fee))

    while k < len(T) and T[k] < limite:
        b = int(T[k] // TF)
        if b != bloque_actual:                    # se cerró una vela de 4 h: el trailing se recalcula
            mejor_cerrado = mejor_bloque if s * (mejor_bloque - mejor_cerrado) > 0 else mejor_cerrado
            bloque_actual = b
            if modo == "actual" and tp1_hecho:
                nuevo = mejor_cerrado - s * SAL["trailing_r"] * rd
                if s * (nuevo - sl) >= SAL["mover_stop_min_r"] * rd:
                    sl = nuevo
        o, h, l, c = O[k], H[k], L[k], Cc[k]
        adv = l if s == 1 else h
        fav = h if s == 1 else l
        if s * (adv - sl) <= 0:
            px = o if (k > i0 and s * (o - sl) < 0) else sl
            px *= 1 - s * desl
            if modo == "actual" and s * (fav - (tpf if tp1_hecho else tp1)) > 0:
                amb += 1
            real += realizar(restante, px, FEE_T)
            return real, "stop", T[k] + M15, amb
        if modo == "actual":
            if not tp1_hecho and s * (fav - tp1) > 0:
                real += realizar(SAL["parcial_pct"] / 100, tp1, FEE_M)
                restante -= SAL["parcial_pct"] / 100
                tp1_hecho = en_be = True
                sl = be
                if s * (adv - sl) <= 0:
                    amb += 1
                    real += realizar(restante, sl * (1 - s * desl), FEE_T)
                    return real, "stop_be_misma_vela", T[k] + M15, amb
            if s * (fav - tpf) > 0:
                real += realizar(restante, tpf, FEE_M)
                return real, "objetivo_final", T[k] + M15, amb
            if not en_be and s * (fav - entrada) / rd >= SAL["breakeven_tras_r"]:
                en_be = True
                sl = be
                if s * (adv - sl) <= 0:
                    amb += 1
                    real += realizar(restante, sl * (1 - s * desl), FEE_T)
                    return real, "stop_be_misma_vela", T[k] + M15, amb
        if s * (fav - mejor_bloque) > 0:
            mejor_bloque = fav
        k += 1
    if k == 0 or k > len(T):
        return None
    px = Cc[k - 1] * (1 - s * desl)
    real += realizar(restante, px, FEE_T)
    return real, "tiempo", T[k - 1] + M15, amb


def main():
    ops = list(csv.DictReader(open(CSV_OPS)))
    por = {}
    for o in ops:
        por.setdefault(o["moneda"], []).append(o)
    filas = []
    for m, lst in sorted(por.items()):
        d4 = json.load(open(os.path.join(DIR_AGG, m + ".json")))
        velas = [{"t": t, "o": a, "h": b, "l": c_, "c": e} for t, a, b, c_, e in zip(d4["t"], d4["o"], d4["h"], d4["l"], d4["c"])]
        ctx = sn.Contexto(velas)
        idx4 = {t: i for i, t in enumerate(ctx.t)}
        raw = sorted(json.load(open(os.path.join(DIR_15, m + ".json"))))
        T = [r[0] / 1000 for r in raw]
        v15 = (T, [r[1] for r in raw], [r[2] for r in raw], [r[3] for r in raw], [r[4] for r in raw])
        f = fund_de(m)
        for o in lst:
            t = float(o["t"])
            j = idx4.get(t)
            if j is None or j < 1:
                continue
            lado, sl_pct = o["lado"], float(o["sl_pct"])
            s = 1 if lado == "L" else -1
            desl = 0.0002 + 0.05 * ctx.atr[j - 1] / ctx.c[j - 1]
            entrada = ctx.o[j] * (1 + s * desl)
            i0 = bisect.bisect_left(T, t)
            limite = t + BARRAS * TF
            res = {}
            for modo in ("actual", "tiempo"):
                r = simular(v15, i0, lado, entrada, sl_pct, desl, limite, modo)
                if r is None:
                    break
                rr, motivo, cierre, amb = r
                rr -= s * fund_suma(f, t, cierre) / sl_pct
                res[modo] = (rr, motivo, amb)
            if len(res) < 2:
                continue
            filas.append({"t": t, "moneda": m, "lado": lado, "r_4h_peor": float(o["r"]),
                          "r_15m_actual": round(res["actual"][0], 4), "r_15m_tiempo": round(res["tiempo"][0], 4),
                          "motivo_15m_actual": res["actual"][1], "ambiguas_15m": res["actual"][2]})
    def resumen(xs, dias):
        n = len(xs)
        m_ = sum(xs) / n
        # t por días
        dd = {}
        for x, d in zip(xs, dias):
            dd[d] = dd.get(d, 0.0) + x
        v = list(dd.values())
        mm = sum(v) / len(v)
        sd = math.sqrt(sum((a - mm) ** 2 for a in v) / (len(v) - 1))
        # bootstrap de bloques de 10 días de calendario
        d0, d1 = min(dd), max(dd)
        cnt = {}
        for d in dias:
            cnt[d] = cnt.get(d, 0) + 1
        S = [dd.get(d, 0.0) for d in range(d0, d1 + 1)]
        N = [cnt.get(d, 0) for d in range(d0, d1 + 1)]
        rng = random.Random(20261210)
        est = []
        for _ in range(2000):
            ts = tn = 0.0
            for _b in range(0, len(S), 10):
                a = rng.randrange(0, max(1, len(S) - 9))
                ts += sum(S[a:a + 10])
                tn += sum(N[a:a + 10])
            if tn:
                est.append(ts / tn)
        est.sort()
        return {"n": n, "dias": len(v), "r_medio": round(m_, 4), "t_dias": round(mm / (sd / math.sqrt(len(v))), 2),
                "ic95_boot_dias": [round(est[50], 4), round(est[1949], 4)]}
    dias = [int(x["t"] // 86400) for x in filas]
    out = {"n": len(filas),
           "r_4h_peor": resumen([x["r_4h_peor"] for x in filas], dias),
           "r_15m_actual": resumen([x["r_15m_actual"] for x in filas], dias),
           "r_15m_tiempo": resumen([x["r_15m_tiempo"] for x in filas], dias),
           "diferencia_15m_tiempo_menos_actual": resumen([x["r_15m_tiempo"] - x["r_15m_actual"] for x in filas], dias),
           "ambiguas_15m_pct": round(sum(1 for x in filas if x["ambiguas_15m"]) / len(filas) * 100, 2),
           "motivos_15m_actual": {}}
    for x in filas:
        out["motivos_15m_actual"][x["motivo_15m_actual"]] = out["motivos_15m_actual"].get(x["motivo_15m_actual"], 0) + 1
    json.dump(out, open(SALIDA, "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
