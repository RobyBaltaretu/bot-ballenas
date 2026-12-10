"""1A_mae_mfe_vivo.py — Auditor 1, parte 1A. MAE/MFE (en R) de las operaciones cerradas de ruptura_4h y fuerza_4h del
simulado, con velas PÚBLICAS de 1 h de Hyperliquid (POST /info candleSnapshot, ya descargadas). También el R que habría
dado «solo stop + tiempo» (cierre a las 30 velas de 4 h, o 83 en fuerza) con las mismas velas (aproximación: sin costes
de salida ni funding).
Uso: python 1A_mae_mfe_vivo.py <ops_cerradas.json (GET /api/operaciones)> <dir_velas_1h_hl> <salida.csv>
"""
import csv
import json
import os
import sys
from datetime import datetime, timezone

OPS, DIRV, SAL = sys.argv[1:4]
ops = [o for o in json.load(open(OPS))["filas"] if o["estrategia"] in ("ruptura_4h", "fuerza_4h") and o["tam"]
       and o["riesgo_inicial_usd"] and o["precio_medio_entrada"] and o["r_neto"] is not None]
filas = []
for o in sorted(ops, key=lambda x: x["abierta_ts"]):
    p = os.path.join(DIRV, o["moneda"] + ".json")
    if not os.path.exists(p):
        continue
    v = sorted(json.load(open(p)), key=lambda x: x["t"])
    s = 1 if o["lado"] == "L" else -1
    pe = o["precio_medio_entrada"]
    rd = o["riesgo_inicial_usd"] / o["tam"]                 # distancia al stop inicial en precio
    t0, t1 = o["abierta_ts"] * 1000, o["cerrada_ts"] * 1000
    dentro = [x for x in v if x["t"] + 3600_000 > t0 and x["t"] < t1]
    if not dentro:
        continue
    mfe = max(s * ((float(x["h"]) if s == 1 else float(x["l"])) - pe) for x in dentro) / rd
    mae = min(s * ((float(x["l"]) if s == 1 else float(x["h"])) - pe) for x in dentro) / rd
    barras = 30 if o["estrategia"] == "ruptura_4h" else 83
    lim = t0 + barras * 4 * 3600_000
    r_tiempo, motivo = None, None
    for x in v:
        if x["t"] + 3600_000 <= t0:
            continue
        adv = float(x["l"]) if s == 1 else float(x["h"])
        if s * (adv - (pe - s * rd)) <= 0:
            r_tiempo, motivo = -1.0, "stop"
            break
        if x["t"] + 3600_000 >= lim:
            r_tiempo, motivo = s * (float(x["c"]) - pe) / rd, "tiempo"
            break
    filas.append({"apertura_utc": datetime.fromtimestamp(o["abierta_ts"], timezone.utc).strftime("%Y-%m-%d %H:%M"),
                  "moneda": o["moneda"], "lado": o["lado"], "estrategia": o["estrategia"], "via": o["via"],
                  "salida": o["causa_salida"], "r_neto": round(o["r_neto"], 3), "mfe_r": round(mfe, 2),
                  "mae_r": round(mae, 2), "r_solo_stop_tiempo_aprox": None if r_tiempo is None else round(r_tiempo, 2),
                  "fin_stop_tiempo": motivo, "sl_pct": round(rd / pe * 100, 2)})
with open(SAL, "w") as fh:
    w = csv.DictWriter(fh, fieldnames=list(filas[0].keys()))
    w.writeheader()
    w.writerows(filas)
for f in filas:
    print(f)
