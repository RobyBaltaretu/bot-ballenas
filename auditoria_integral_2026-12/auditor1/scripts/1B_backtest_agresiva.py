"""Backtest INDEPENDIENTE de la cuenta agresiva (reglas v5) escrito por el auditor 1 (parte 1B), sin importar agresiva/.

Reglas tal y como las describe agresiva/logica.py (commit 8c7a665), reimplementadas a mano:
  ruptura_15m (vela i cerrada): cierre > máximo de los altos de las 20 velas previas, volumen ≥ 1,5 × su media y
  EMA50[i] > EMA50[i-4] (largo); simétrico para corto. Mínimo 60 velas de historia.
  stop % = clamp(1,5 × ATR14 / precio × 100, 0,8, 3,0); v5 opera solo largos con stop ≥ 2 %.
  Entrada a la apertura de la vela siguiente × (1 ± 0,05 %), comisión tomadora 0,045 %.
  Objetivos 0,5/1/1,5/2/3 R, 20 % cada uno a su precio (creadora 0,015 %), solo si el precio los CRUZA; tras el primero,
  stop a la entrada. Stop con 0,05 % de deslizamiento y comisión tomadora; si la vela abre más allá, a la apertura.
  Recorrido de la vela: alcista o→l→h→c, bajista o→h→l→c. Cierre por tiempo a las 48 h (192 velas) a mercado.
  Universo diario: las 25 monedas de más volumen medio de los 7 días ANTERIORES con ≥ 20 M$/día, entre las 214 de la
  carpeta de velas (incluye monedas ya retiradas de Hyperliquid).
Simplificaciones declaradas: sin funding, sin liquidación (la agresiva en vivo no ha tenido ninguna), ATR de Wilder con
semilla SMA (el bot usa media simple creciente en el calentamiento; solo afecta a las primeras 14 velas).

Salida: una fila por señal con R neto, R bruto, R con costes ×2 y ×3, variantes de salida (sin BE, BE tras el objetivo 2,
solo stop+tiempo) y controles (lado contrario, lado al azar, entrada aleatoria en los 7 días previos con el mismo lado y
stop; la de «mismo día» se conserva pero mira el futuro).
Uso: python 1B_backtest_agresiva.py <dir_velas> <salida.json> [semilla]
"""
import json
import math
import os
import random
import sys
import time

Q = 900_000
DIA = 86_400_000
TAKER = 0.045 / 100
MAKER = 0.015 / 100
DESL = 0.05 / 100
OBJ = [0.5, 1.0, 1.5, 2.0, 3.0]
REP = [0.2] * 5
MAXB = 192


def ema(xs, n):
    k, e, out = 2 / (n + 1), None, []
    for x in xs:
        e = x if e is None else e + k * (x - e)
        out.append(e)
    return out


def atr(H, L, C, n=14):
    out, s, acc = [], None, 0.0
    for i in range(len(C)):
        tr = H[i] - L[i] if i == 0 else max(H[i] - L[i], abs(H[i] - C[i - 1]), abs(L[i] - C[i - 1]))
        if s is None:
            acc += tr
            if i + 1 >= n:
                s = acc / n
            out.append(acc / (i + 1))
        else:
            s = (s * (n - 1) + tr) / n
            out.append(s)
    return out


def simular(O, H, L, C, k0, lado, entrada, dist, be_k=0, fee=1.0, desl=1.0, objetivos=True, maxb=MAXB, con_fin=False):
    r, k = _simular(O, H, L, C, k0, lado, entrada, dist, be_k, fee, desl, objetivos, maxb)
    return (r, k) if con_fin else r


def _simular(O, H, L, C, k0, lado, entrada, dist, be_k, fee, desl, objetivos, maxb):
    """R neto por unidad de una pierna que entra a la apertura de la vela k0. be_k: tras el objetivo k (0 = primero) el
    stop pasa a la entrada; None = nunca. fee/desl: multiplicadores de costes (0 = sin costes)."""
    f = lambda px: lado * (px - entrada)
    stop = entrada - lado * dist
    objs = [entrada + lado * r * dist for r in OBJ] if objetivos else []
    resto = 1.0
    pnl = -entrada * TAKER * fee
    toc = 0
    n = len(C)
    for k in range(k0, min(n, k0 + maxb)):
        o, h, l, c = O[k], H[k], L[k], C[k]
        camino = (o, l, h, c) if c >= o else (o, h, l, c)
        # apertura más allá del stop
        if f(o) <= f(stop):
            px = o * (1 - lado * DESL * desl)
            pnl += resto * (lado * (px - entrada) - px * TAKER * fee)
            return pnl / dist, k
        while objetivos and toc < len(objs) and f(o) > f(objs[toc]):
            q = resto if toc == len(objs) - 1 else REP[toc]
            pnl += q * (lado * (objs[toc] - entrada) - objs[toc] * MAKER * fee)
            resto -= q
            if be_k is not None and toc == be_k:
                stop = entrada
            toc += 1
            if resto <= 1e-12:
                return pnl / dist, k
        for a, b in zip(camino, camino[1:]):
            if f(b) < f(a):
                if f(b) <= f(stop) < f(a) + 1e-15:
                    px = stop * (1 - lado * DESL * desl)
                    pnl += resto * (lado * (px - entrada) - px * TAKER * fee)
                    return pnl / dist, k
            elif f(b) > f(a):
                while objetivos and toc < len(objs) and f(a) < f(objs[toc]) < f(b):
                    q = resto if toc == len(objs) - 1 else REP[toc]
                    pnl += q * (lado * (objs[toc] - entrada) - objs[toc] * MAKER * fee)
                    resto -= q
                    if be_k is not None and toc == be_k:
                        stop = entrada
                    toc += 1
                    if resto <= 1e-12:
                        return pnl / dist, k
    k = min(n - 1, k0 + maxb)
    px = O[k] * (1 - lado * DESL * desl) if k < n else C[-1]
    pnl += resto * (lado * (px - entrada) - px * TAKER * fee)
    return pnl / dist, k


def main():
    dird, salida = sys.argv[1], sys.argv[2]
    semilla = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    rnd = random.Random(semilla)
    monedas = sorted(f[:-5] for f in os.listdir(dird) if f.endswith(".json"))
    # 1) volumen diario para el universo
    vol = {}
    for m in monedas:
        for b in json.load(open(os.path.join(dird, m + ".json"))):
            d = b[0] // DIA
            vol.setdefault(d, {}).setdefault(m, 0.0)
            vol[d][m] += b[5]
    dias = sorted(vol)
    universo = {}
    for d in dias:
        tot = {}
        for dd in range(d - 7, d):
            for m, v in vol.get(dd, {}).items():
                tot.setdefault(m, []).append(v)
        cand = [(sum(v) / 7, m) for m, v in tot.items() if len(v) == 7 and sum(v) / 7 >= 20e6]
        cand.sort(reverse=True)
        universo[d] = {m for _, m in cand[:25]}
    # 2) señales y simulación por moneda
    filas = []
    t0 = time.time()
    for m in monedas:
        bars = json.load(open(os.path.join(dird, m + ".json")))
        T = [b[0] for b in bars]; O = [b[1] for b in bars]; H = [b[2] for b in bars]
        L = [b[3] for b in bars]; C = [b[4] for b in bars]; V = [b[5] for b in bars]
        n = len(C)
        if n < 300:
            continue
        e50 = ema(C, 50)
        a = atr(H, L, C)
        porDia = {}
        for i in range(n):
            porDia.setdefault(T[i] // DIA, []).append(i)
        sumv = sum(V[0:20])
        for i in range(20, n - 1):
            if i > 20:
                sumv += V[i - 1] - V[i - 21]
            if i < 59:
                continue
            if T[i + 1] - T[i] != Q:                     # hueco en los datos: no se entra
                continue
            d = T[i] // DIA
            if m not in universo.get(d, ()):
                continue
            mv = sumv / 20
            if mv <= 0 or V[i] < 1.5 * mv:
                continue
            hh = max(H[i - 20:i])
            ll = min(L[i - 20:i])
            lado = 0
            if C[i] > hh and e50[i] > e50[i - 4]:
                lado = 1
            elif C[i] < ll and e50[i] < e50[i - 4]:
                lado = -1
            if not lado or a[i] <= 0:
                continue
            stop_sig = min(max(1.5 * a[i] / C[i] * 100, 0.8), 3.0)
            entrada = O[i + 1] * (1 + lado * DESL)
            stop_pct = min(max(1.5 * a[i] / entrada * 100, 0.8), 3.0)
            dist = entrada * stop_pct / 100
            k0 = i + 1
            r_base, k_fin = simular(O, H, L, C, k0, lado, entrada, dist, con_fin=True)
            fila = {"m": m, "t": T[i], "lado": lado, "stop": round(stop_sig, 4), "r": r_base, "t_fin": T[k_fin] + Q,
                    "r_bruto": simular(O, H, L, C, k0, lado, O[i + 1], O[i + 1] * stop_pct / 100, fee=0, desl=0),
                    "r_c2": simular(O, H, L, C, k0, lado, O[i + 1] * (1 + lado * 2 * DESL), dist, fee=2, desl=2),
                    "r_c3": simular(O, H, L, C, k0, lado, O[i + 1] * (1 + lado * 3 * DESL), dist, fee=3, desl=3),
                    "r_sin_be": simular(O, H, L, C, k0, lado, entrada, dist, be_k=None),
                    "r_be2": simular(O, H, L, C, k0, lado, entrada, dist, be_k=1),
                    "r_solo_stop": simular(O, H, L, C, k0, lado, entrada, dist, objetivos=False)}
            ent_op = O[i + 1] * (1 - lado * DESL)
            fila["r_contrario"] = simular(O, H, L, C, k0, -lado, ent_op, ent_op * stop_pct / 100)
            # entrada aleatoria: misma moneda, mismo día UTC, mismo lado y stop %
            cand = [j for j in porDia[d] if 59 <= j < n - 1]
            j = rnd.choice(cand)
            ent_j = O[j + 1] * (1 + lado * DESL)
            fila["r_aleatoria_mismo_dia"] = simular(O, H, L, C, j + 1, lado, ent_j, ent_j * stop_pct / 100)
            fila["r_azar_lado"] = fila["r"] if rnd.random() < 0.5 else fila["r_contrario"]
            # entrada aleatoria SIN mirar el futuro: una vela al azar de los 7 días ANTERIORES a la señal (misma moneda,
            # mismo lado y stop %). La de «mismo día» de arriba mira el futuro: el día se eligió porque hubo ruptura.
            jj = rnd.randint(max(59, i - 672), i - 1)
            ent_p = O[jj + 1] * (1 + lado * DESL)
            fila["r_aleatoria_previa"] = simular(O, H, L, C, jj + 1, lado, ent_p, ent_p * stop_pct / 100)
            filas.append(fila)
        print(m, len(filas), round(time.time() - t0, 1), flush=True)
    # BTC diario para regímenes
    btc = json.load(open(os.path.join(dird, "BTC.json")))
    dcl = {}
    for b in btc:
        dcl[b[0] // DIA] = b[4]
    ds = sorted(dcl)
    e200 = ema([dcl[d] for d in ds], 200)
    reg = {}
    rets = []
    for k, d in enumerate(ds):
        if k > 0:
            rets.append(math.log(dcl[d] / dcl[ds[k - 1]]))
        vol30 = (sum(x * x for x in rets[-30:]) / max(1, len(rets[-30:]))) ** 0.5 * math.sqrt(365) if rets else None
        reg[d] = {"btc_sobre_ema200": dcl[d] > e200[k], "btc_vol30": vol30}
    # régimen del día ANTERIOR (sin mirar el día de la señal)
    for f in filas:
        r = reg.get(f["t"] // DIA - 1)
        f["btc_sobre_ema200"] = r["btc_sobre_ema200"] if r else None
        f["btc_vol30"] = r["btc_vol30"] if r else None
    # comprar y mantener: universo a partes iguales (rebalanceo diario) y BTC
    dret = {}
    cierres = {}
    for m in monedas:
        for b in json.load(open(os.path.join(dird, m + ".json"))):
            cierres.setdefault(m, {})[b[0] // DIA] = b[4]
    bh = []
    for d in dias:
        u = universo.get(d, ())
        rs = [cierres[m][d] / cierres[m][d - 1] - 1 for m in u if d in cierres[m] and d - 1 in cierres[m]]
        if rs:
            bh.append((d, sum(rs) / len(rs)))
    json.dump({"filas": filas, "comprar_mantener_universo": bh,
               "btc_cierre_diario": [[d, dcl[d]] for d in ds],
               "universo_n": {str(d): len(v) for d, v in universo.items()}}, open(salida, "w"))
    print("señales", len(filas))


main()
