"""Estudio largo de la cuenta agresiva (29/11/2026, pedido por Roberto): la MISMA lógica de la cuenta (agresiva.historia
.simular) sobre velas de 15 min de Binance desde el 01/01/2021, año a año, con las señales SIN los filtros nuevos (para
analizarlas todas), y para cada operación los rasgos del mercado en la vela de la señal. Solo lectura de datos públicos
de Binance y Hyperliquid; caché propia (no toca la de la cuenta). Uso:
  python estudio_largo.py <raiz_bot> <carpeta_cache> <salida.json>"""
import bisect
import gzip
import json
import math
import os
import sys
import time
from datetime import datetime, timezone

RAIZ, CACHE, SALIDA = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, RAIZ)
os.chdir(RAIZ)
import requests  # noqa: E402

import calendario_macro  # noqa: E402
from agresiva import historia as hi  # noqa: E402
from agresiva import logica  # noqa: E402
from agresiva.motor import _info, simbolo_binance, tramos_margen  # noqa: E402

Q, DIA, H = hi.Q, hi.DIA, 3_600_000
DESDE = int(datetime(2021, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)
AHORA = (int(time.time() * 1000) // Q) * Q
os.makedirs(os.path.join(CACHE, "15m"), exist_ok=True)
os.makedirs(os.path.join(CACHE, "1d"), exist_ok=True)
os.makedirs(os.path.join(CACHE, "funding"), exist_ok=True)
SES = requests.Session()


def pedir(url, params):
    for intento in range(8):
        try:
            r = SES.get(url, params=params, timeout=30)
        except requests.RequestException:
            time.sleep(5 * (intento + 1))
            continue
        if r.status_code in (418, 429):
            time.sleep(30)
            continue
        return r.json() if r.status_code == 200 else None
    return None


def leer_gz(ruta):
    try:
        with gzip.open(ruta, "rt", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def escribir_gz(ruta, datos):
    tmp = ruta + ".tmp"
    with gzip.open(tmp, "wt", encoding="utf-8") as fh:
        json.dump(datos, fh, separators=(",", ":"))
    os.replace(tmp, ruta)


def velas(simbolo, iv, desde, hasta, clave):
    """[[t, o, h, l, c, v_usdt]] de Binance en [desde, hasta), con caché por clave (completa: no se vuelve a pedir)."""
    ruta = os.path.join(CACHE, iv, f"{simbolo}_{clave}.json.gz")
    d = leer_gz(ruta)
    if d is not None:
        return d
    paso = {"15m": Q, "1d": DIA}[iv]
    out, t = [], desde
    while t < hasta:
        lote = pedir(hi.BINANCE, {"symbol": simbolo, "interval": iv, "startTime": t, "endTime": hasta - 1, "limit": 1500})
        if not lote:
            break
        out += [[int(k[0]), float(k[1]), float(k[2]), float(k[3]), float(k[4]), float(k[7])] for k in lote]
        nuevo = int(lote[-1][0]) + paso
        if nuevo <= t:
            break
        t = nuevo
        time.sleep(0.15)
    out = [x for x in out if x[0] + paso <= hasta]
    escribir_gz(ruta, out)              # la clave lleva el día si el tramo no está cerrado
    return out


def funding(simbolo, desde, hasta, clave):
    ruta = os.path.join(CACHE, "funding", f"{simbolo}_{clave}.json.gz")
    d = leer_gz(ruta)
    if d is not None:
        return d
    out, t = [], desde
    while t < hasta:
        lote = pedir(hi.BINANCE_FUNDING, {"symbol": simbolo, "startTime": t, "endTime": hasta - 1, "limit": 1000})
        if not lote:
            break
        out += [[int(f["fundingTime"]), float(f["fundingRate"])] for f in lote]
        if len(lote) < 1000:
            break
        t = int(lote[-1]["fundingTime"]) + 1
        time.sleep(0.2)
    escribir_gz(ruta, out)
    return out


def a_dict(v):
    return {"t": v[0], "o": v[1], "h": v[2], "l": v[3], "c": v[4], "v": v[5]}


# ---------------------------------------------------------------- universo diario
meta, _ = _info({"type": "metaAndAssetCtxs"}, requests.post)
tramos = tramos_margen(meta)
hl = {a["name"]: a for a in meta["universe"]}                       # incluye las retiradas de Hyperliquid
info_b = pedir(hi.BINANCE_INFO, {}) or {}
en_binance = {s["symbol"] for s in info_b.get("symbols", []) if s.get("contractType") == "PERPETUAL"}
candidatas = {coin: simbolo_binance(coin) for coin in hl if simbolo_binance(coin) in en_binance}
print(f"{len(candidatas)} monedas en Hyperliquid y Binance", flush=True)
diarias = {}
for coin, sim in sorted(candidatas.items()):
    vs = velas(sim, "1d", DESDE - 10 * DIA, AHORA // DIA * DIA, f"1d_{AHORA // DIA}")
    if vs:
        diarias[coin] = [a_dict(v) for v in vs]
universo = {d: s for d, s in hi.universo_por_dia(diarias, 20).items() if DESDE <= d < AHORA}
print(f"universo: {len(universo)} días", flush=True)
btc_d = {v["t"]: v["c"] for v in diarias.get("BTC", [])}
btc_d_t = sorted(btc_d)
eventos = calendario_macro.cargar()
ev_t = [e[0] * 1000 for e in eventos]

vivo = [json.loads(l) for l in open("registro/agresiva.jsonl", encoding="utf-8")]
vivo_cerradas = [e for e in vivo if e.get("tipo") == "senal_cerrada"]
c_sin_filtros = logica.cfg(**dict(json.load(open("agresiva_config.json", encoding="utf-8")) if os.path.exists(
    "agresiva_config.json") else {}, excluir_regla_lado=[], stop_min_operar_pct=0))


def rasgos(serie, pos, coin, t, lado, btc, pos_btc, ema50, ema200_btc, atr_s, fund, univ_hoy, series):
    i = pos.get(t)
    if i is None or i < 100:
        return None
    s = lado
    cl = lambda k: serie[k]["c"]
    j = pos_btc.get(t) if btc else None
    r = {"hora": int(t // H % 24), "dia_semana": int((t // DIA + 3) % 7),
         "atr_pct": atr_s[i] / cl(i) * 100, "ret_4h": (cl(i) / cl(i - 16) - 1) * 100 * s,
         "ret_24h": (cl(i) / cl(i - 96) - 1) * 100 * s,
         "vol_rel": serie[i]["v"] / max(1e-9, sum(x["v"] for x in serie[i - 96:i]) / 96),
         "a_favor_ema50": (cl(i) > ema50[i]) == (s == 1)}
    hi24, lo24 = max(x["h"] for x in serie[i - 96:i + 1]), min(x["l"] for x in serie[i - 96:i + 1])
    r["dist_extremo_24h_pct"] = ((hi24 - cl(i)) if s == 1 else (cl(i) - lo24)) / cl(i) * 100   # 0 = en el máximo (largos)
    if j is not None and j >= 200:
        bc = lambda k: btc[k]["c"]
        r["btc_ret_4h"] = (bc(j) / bc(j - 16) - 1) * 100 * s
        r["btc_ret_24h"] = (bc(j) / bc(j - 96) - 1) * 100 * s
        rets = [math.log(bc(k) / bc(k - 1)) for k in range(j - 95, j + 1)]
        r["btc_vol_24h_pct"] = (sum(x * x for x in rets) / len(rets)) ** 0.5 * math.sqrt(96) * 100
        r["btc_a_favor_ema200"] = (bc(j) > ema200_btc[j]) == (s == 1)
    k = bisect.bisect_right(btc_d_t, t - DIA) - 1           # tendencia diaria de BTC (cierres diarios ANTERIORES)
    if k >= 50:
        sma = sum(btc_d[btc_d_t[x]] for x in range(k - 49, k + 1)) / 50
        r["btc_diario_a_favor"] = (btc_d[btc_d_t[k]] > sma) == (s == 1)
    if fund:
        ft = [x[0] for x in fund]
        m = bisect.bisect_right(ft, t) - 1
        if m >= 0:
            r["funding_contra_pct"] = fund[m][1] * 100 * s       # > 0: la posición paga (cada 8 h)
    subiendo = n = 0
    for otra in univ_hoy:
        so = series.get(otra)
        if so is None:
            continue
        po = so["pos"].get(t)
        if po is None or po < 96:
            continue
        n += 1
        subiendo += so["v"][po]["c"] > so["v"][po - 96]["c"]
    if n:
        r["amplitud_a_favor"] = (subiendo / n) if s == 1 else (1 - subiendo / n)    # % del universo que va a favor
    m = bisect.bisect_left(ev_t, t)
    cerca = [abs(ev_t[x] - t) for x in (m - 1, m) if 0 <= x < len(ev_t)]
    r["horas_a_macro"] = min(cerca) / H if cerca else None
    r["macro_antes"] = any(0 <= ev_t[x] - t <= 12 * H for x in (m,) if 0 <= x < len(ev_t))
    return r



def independientes(series, mercado, dias_univ, c):
    """Cada señal como una operación propia (sin la cuenta: sin cupo, sin frenos, sin saldo mínimo), con la lógica de la
    pierna gemela: entrada a la apertura de la vela siguiente con deslizamiento, stop y 5 objetivos, stop a la entrada
    tras el primero, cierre a horas_max. Una a la vez por moneda. Tamaño fijo (1 000 $ a 3×); sin funding."""
    out = []
    for coin, vs in series.items():
        if coin == "BTC" and not any("BTC" in s for s in dias_univ.values()):
            continue
        ind = logica.indicadores(vs)
        libre_desde = 0
        for i in range(logica.MIN_VELAS, len(vs) - 1):
            t = vs[i]["t"]
            if t < libre_desde or coin not in dias_univ.get(t // DIA * DIA, ()):
                continue
            det = logica.detectar_en(vs, i, ind, c)
            if not det:
                continue
            sig = vs[i + 1]
            if sig["t"] != t + Q:
                continue
            lado = det["lado"]
            entrada = sig["o"] * (1 + lado * c["desliz_pct"] / 100)
            pl = logica.plan(lado, entrada, det["atr"], c)
            sz = 1000.0 / entrada
            p = logica.nueva_pierna("gemela", lado, entrada, sz, 3, mercado[coin]["apal_max"], pl,
                                    1000.0 * c["comision_taker_pct"] / 100, sig["t"], 1000.0)
            fin_t = sig["t"] + c["horas_max"] * H
            j = i + 1
            while j < len(vs) and p["sz"] > 0:
                v = vs[j]
                if v["t"] >= fin_t or (j > i + 1 and v["t"] != vs[j - 1]["t"] + Q):
                    logica.cerrar_mercado(p, v["o"], c, v["t"], "tiempo")
                    break
                logica.avanzar(p, v, c)
                j += 1
            if p["sz"] > 0:
                logica.cerrar_mercado(p, vs[j - 1]["c"], c, vs[j - 1]["t"], "fin_datos")
            libre_desde = p.get("cerrada_ms") or vs[j - 1]["t"]
            out.append({"id": f"IND-{coin}-{t}", "coin": coin, "regla": det["regla"], "lado": lado, "t_senal": t,
                        "abierta_ms": sig["t"], "stop_pct": pl["stop_pct"], "apal_max_mercado": mercado[coin]["apal_max"],
                        "gemela": {"r": logica.resultado_r(p), "salida": p.get("salida"), "objetivos_tocados": p["toc"],
                                   "cerrada_ms": p.get("cerrada_ms"), "pnl_usd": p["pnl_usd"]}})
    return out


filas = []
anios = list(range(2021, datetime.now(timezone.utc).year + 1))
for anio in anios:
    ini = int(datetime(anio, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)
    fin = min(int(datetime(anio + 1, 1, 1, tzinfo=timezone.utc).timestamp() * 1000), AHORA)
    dias_univ = {d: s for d, s in universo.items() if ini <= d < fin}
    vivos_anio = [e for e in vivo_cerradas if ini <= int(e["id"].rsplit("-", 1)[1]) < fin]
    monedas = sorted({c for s in dias_univ.values() for c in s} | {e["coin"] for e in vivos_anio} | {"BTC"})
    series, mercado, fund_all = {}, {}, {}
    for n_m, coin in enumerate(monedas):
        sim = candidatas.get(coin)
        if not sim:
            continue
        vs = velas(sim, "15m", ini - 3 * DIA, fin, f"{anio}" if fin < AHORA - DIA else f"{anio}_{AHORA // DIA}")
        if not vs:
            continue
        if coin != "BTC":
            dias = {d for d, s in dias_univ.items() if coin in s} | {int(e["id"].rsplit("-", 1)[1]) // DIA * DIA
                                                                     for e in vivos_anio if e["coin"] == coin}
            guardar = {d - k * DIA for d in dias for k in range(0, 4)}
            vs = [v for v in vs if v[0] // DIA * DIA in guardar]
        if len(vs) < logica.MIN_VELAS:
            continue
        series[coin] = [a_dict(v) for v in vs]
        a = hl[coin]
        mercado[coin] = {"sz_dec": int(a.get("szDecimals", 0)), "apal_max": int(a.get("maxLeverage", 1)),
                         "tramos": tramos.get(coin, [])}
        f = funding(sim, ini - 3 * DIA, fin, f"{anio}" if fin < AHORA - DIA else f"{anio}_{AHORA // DIA}")
        fund_all[coin] = f
        if n_m % 10 == 0:
            print(f"  {anio}: {n_m + 1}/{len(monedas)} monedas", flush=True)
    fund_vela = {c: {x[0] // Q * Q: x[1] for x in f} for c, f in fund_all.items()}
    cuenta = {"cerradas": independientes(series, mercado, dias_univ, c_sin_filtros)}
    quiebras = []
    pos = {k: {v["t"]: i for i, v in enumerate(vs)} for k, vs in series.items()}
    info_s = {k: {"v": vs, "pos": pos[k]} for k, vs in series.items()}
    btc = series.get("BTC")
    ema200_btc = logica.ema([v["c"] for v in btc], 200) if btc else None
    ema50 = {k: logica.ema([v["c"] for v in vs], 50) for k, vs in series.items()}
    atr_s = {k: logica.atr(vs) for k, vs in series.items()}

    def fila(s, fuente):
        t = s.get("t_senal") or int(s["id"].rsplit("-", 1)[1])
        g, ag = s.get("gemela") or {}, s.get("agresiva") or {}
        hoy = dias_univ.get(t // DIA * DIA, set())
        ra = rasgos(series[s["coin"]], pos[s["coin"]], s["coin"], t, s["lado"], btc, pos.get("BTC", {}), ema50[s["coin"]],
                    ema200_btc, atr_s[s["coin"]], fund_all.get(s["coin"]), hoy, info_s) if s["coin"] in series else None
        return {"fuente": fuente, "anio": anio, "id": s["id"], "coin": s["coin"], "regla": s["regla"], "lado": s["lado"],
                "t": t, "stop_pct": s.get("stop_pct"), "apal_max": s.get("apal_max_mercado"),
                "r": g.get("r") if g.get("r") is not None else ag.get("r"), "r_agresiva": ag.get("r"),
                "pnl_agresiva": ag.get("pnl_usd"), "salida": g.get("salida") or ag.get("salida"),
                "objetivos": g.get("objetivos_tocados") if g else ag.get("objetivos_tocados"),
                "horas": ((ag.get("cerrada_ms") or g.get("cerrada_ms") or 0) - s.get("abierta_ms", 0)) / H,
                "rasgos": ra}
    corte_vivo = min((int(e["id"].rsplit("-", 1)[1]) for e in vivo_cerradas), default=AHORA)
    filas += [fila(s, "historia") for s in cuenta["cerradas"]
              if (s.get("t_senal") or int(s["id"].rsplit("-", 1)[1])) < corte_vivo]
    filas += [fila(s, "vivo") for s in vivos_anio]
    print(f"{anio}: {len(series)} monedas · {sum(1 for f in filas if f['anio'] == anio)} operaciones · "
          f"{len(quiebras)} quiebras", flush=True)
    json.dump({"desde": DESDE, "hasta": AHORA, "filas": filas}, open(SALIDA, "w", encoding="utf-8"))
print("hecho", len(filas), flush=True)
