"""Descarga pública (solo lectura): velas de 15 min de futuros USDT-M de data.binance.vision (2023-01 -> hoy) para las
monedas de Hyperliquid (también retiradas) que existan en Binance, y velas de 15 min de Hyperliquid (últimos ~52 días)."""
import io, json, os, sys, time, zipfile, csv
from concurrent.futures import ThreadPoolExecutor
import requests
RAIZ = "/home/user/bot-ballenas"
sys.path.insert(0, RAIZ)
from agresiva.motor import simbolo_binance
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos")
S = requests.Session()
def get(url, tries=5):
    for i in range(tries):
        try:
            r = S.get(url, timeout=60)
            if r.status_code in (200, 404): return r
        except requests.RequestException: pass
        time.sleep(2 * (i + 1))
    return None
def post(carga):
    for i in range(6):
        try:
            r = S.post("https://api.hyperliquid.xyz/info", json=carga, timeout=60)
            if r.status_code == 200: return r.json()
        except requests.RequestException: pass
        time.sleep(3 * (i + 1))
    return None
meta = post({"type": "metaAndAssetCtxs"})
universo = [a["name"] for a in meta[0]["universe"]]
json.dump(meta, open(os.path.join(OUT, "hl_meta.json"), "w"))
meses = [f"{y}-{m:02d}" for y in range(2023, 2027) for m in range(1, 13) if (y, m) <= (2026, 11)]
dias_dic = [f"2026-12-{d:02d}" for d in range(1, 6)]
BASE = "https://data.binance.vision/data/futures/um"
def filas_zip(contenido):
    z = zipfile.ZipFile(io.BytesIO(contenido))
    out = []
    for row in csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]), encoding="utf-8")):
        if not row or not row[0].isdigit(): continue
        out.append([int(row[0]), float(row[1]), float(row[2]), float(row[3]), float(row[4]), float(row[7])])
    return out
def una_moneda(coin):
    sim = simbolo_binance(coin)
    ruta = os.path.join(OUT, "bn", f"{coin}.json")
    if os.path.exists(ruta): return coin, "cache"
    # sonda: ¿existe en algún momento?
    existe = False
    for m in ("2026-11", "2025-06", "2024-06", "2023-06"):
        r = get(f"{BASE}/monthly/klines/{sim}/15m/{sim}-15m-{m}.zip")
        if r is not None and r.status_code == 200: existe = True; break
    if not existe: return coin, "no"
    velas = []
    for m in meses:
        r = get(f"{BASE}/monthly/klines/{sim}/15m/{sim}-15m-{m}.zip")
        if r is not None and r.status_code == 200: velas += filas_zip(r.content)
    for d in dias_dic:
        r = get(f"{BASE}/daily/klines/{sim}/15m/{sim}-15m-{d}.zip")
        if r is not None and r.status_code == 200: velas += filas_zip(r.content)
    velas = sorted({v[0]: v for v in velas}.values())
    json.dump(velas, open(ruta, "w"))
    return coin, len(velas)
os.makedirs(os.path.join(OUT, "bn"), exist_ok=True)
with ThreadPoolExecutor(12) as ex:
    for coin, n in ex.map(una_moneda, universo):
        print(coin, n, flush=True)
# Hyperliquid 15 min, últimos 5000
os.makedirs(os.path.join(OUT, "hl"), exist_ok=True)
fin = int(time.time() * 1000) // 900000 * 900000
vols = sorted(((float(c.get("dayNtlVlm") or 0), a["name"]) for a, c in zip(meta[0]["universe"], meta[1])), reverse=True)
for _, coin in vols[:60]:
    d = post({"type": "candleSnapshot", "req": {"coin": coin, "interval": "15m", "startTime": fin - 5000 * 900000, "endTime": fin}})
    if d:
        json.dump([[int(x["t"]), float(x["o"]), float(x["h"]), float(x["l"]), float(x["c"]), float(x["v"]) * float(x["c"])] for x in d],
                  open(os.path.join(OUT, "hl", f"{coin}.json"), "w"))
    print("HL", coin, len(d or []), flush=True)
    time.sleep(0.5)
print("FIN")
