"""1A_prep_datos.py — Auditor 1, parte 1A. Prepara velas de 4 h (y el rango de la última vela de 1 h frente a su ATR)
a partir de las velas de 15 min de Binance ([[ts_ms,o,h,l,c,vol_usd],...]) SIN modificar los originales.

Uso: python 1A_prep_datos.py <dir_velas_15m> <dir_salida>
Salida por moneda: {"t":[ms...], "o":[], "h":[], "l":[], "c":[], "v":[vol_usd], "n15":[n velas de 15 min],
                    "volext":[rango de la última vela de 1 h del bloque / ATR14 de 1 h]}
Solo lectura de los datos de entrada. No hace peticiones de red.
"""
import json
import os
import sys

H4 = 4 * 3600 * 1000
H1 = 3600 * 1000


def atr(h, l, c, n=14):            # misma fórmula que senales.atr_serie (Wilder)
    out, a = [], None
    for i in range(len(c)):
        tr = h[i] - l[i] if i == 0 else max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1]))
        a = tr if a is None else (a * (n - 1) + tr) / n
        out.append(a)
    return out


def agrupar(filas, paso):
    out = {}
    for ts, o, h, l, c, v in filas:
        k = ts // paso * paso
        b = out.get(k)
        if b is None:
            out[k] = [o, h, l, c, v, 1, ts]
        else:
            if ts < b[6]:
                b[0], b[6] = o, ts
            b[1] = max(b[1], h)
            b[2] = min(b[2], l)
            b[3] = c if ts >= b[6] else b[3]
            b[4] += v
            b[5] += 1
    return out


def main(src, dst):
    os.makedirs(dst, exist_ok=True)
    for nombre in sorted(os.listdir(src)):
        if not nombre.endswith(".json"):
            continue
        destino = os.path.join(dst, nombre)
        if os.path.exists(destino):
            continue
        filas = json.load(open(os.path.join(src, nombre)))
        filas.sort(key=lambda x: x[0])
        # 1 h: para el filtro de volatilidad extrema (bot.evaluar: rango de la última vela de 1 h / ATR14 de 1 h > 4)
        g1 = agrupar(filas, H1)
        k1 = sorted(g1)
        h1 = [g1[k][1] for k in k1]
        l1 = [g1[k][2] for k in k1]
        c1 = [g1[k][3] for k in k1]
        a1 = atr(h1, l1, c1)
        ratio1 = {k: ((h1[i] - l1[i]) / a1[i] if a1[i] else None) for i, k in enumerate(k1)}
        g4 = agrupar(filas, H4)
        k4 = sorted(g4)
        out = {"t": k4, "o": [], "h": [], "l": [], "c": [], "v": [], "n15": [], "volext": []}
        for k in k4:
            b = g4[k]
            # cierre: el de la última vela de 15 min del bloque
            out["o"].append(b[0]); out["h"].append(b[1]); out["l"].append(b[2])
            out["v"].append(round(b[4], 2)); out["n15"].append(b[5])
            out["volext"].append(ratio1.get(k + H4 - H1))
        # cierre exacto: última de 15 min dentro del bloque
        ult = {}
        for ts, o, h, l, c, v in filas:
            ult[ts // H4 * H4] = c
        out["c"] = [ult[k] for k in k4]
        json.dump(out, open(destino, "w"))
        print(nombre, len(k4))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
