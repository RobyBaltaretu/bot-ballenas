"""Velas diarias PÚBLICAS de Hyperliquid (POST /info candleSnapshot, solo lectura) para reconstruir el universo de la
agresiva como en vivo (volumen nocional diario de Hyperliquid = v × cierre). Uso: python 1B_bajar_hl1d.py <dir_salida>
<desde_ms> <hasta_ms> MONEDA..."""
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
    body = json.dumps({"type": "candleSnapshot", "req": {"coin": coin, "interval": "1d", "startTime": desde,
                                                           "endTime": hasta}}).encode()
    try:
        req = urllib.request.Request(URL, data=body, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as r:
            velas = json.load(r)
    except Exception as e:                       # moneda sin velas (retirada) o error: se anota vacío
        velas = []
        print(coin, "error", type(e).__name__, flush=True)
    json.dump([[v["t"], float(v["o"]), float(v["h"]), float(v["l"]), float(v["c"]), float(v["v"])] for v in velas],
              open(ruta, "w"))
    print(coin, len(velas), flush=True)
    time.sleep(1.2)
