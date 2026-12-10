"""Descarga velas PÚBLICAS de 15 min de Hyperliquid (POST /info, candleSnapshot; solo lectura) para las monedas de las
operaciones en vivo de la agresiva. Uso: python 1B_bajar_hl15.py <dir_salida> <desde_ms> <hasta_ms> MONEDA...
"""
import json
import os
import sys
import time
import urllib.request

URL = "https://api.hyperliquid.xyz/info"
out, desde, hasta = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
for coin in sys.argv[4:]:
    ruta = os.path.join(out, coin + ".json")
    if os.path.exists(ruta):
        continue
    filas, t = {}, desde
    while t < hasta:
        body = json.dumps({"type": "candleSnapshot", "req": {"coin": coin, "interval": "15m", "startTime": t,
                                                               "endTime": min(hasta, t + 4000 * 900_000)}}).encode()
        req = urllib.request.Request(URL, data=body, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as r:
            velas = json.load(r)
        for v in velas:
            filas[v["t"]] = [v["t"], float(v["o"]), float(v["h"]), float(v["l"]), float(v["c"]), float(v["v"])]
        t += 4000 * 900_000
        time.sleep(1.5)
    json.dump([filas[k] for k in sorted(filas)], open(ruta, "w"))
    print(coin, len(filas), flush=True)
