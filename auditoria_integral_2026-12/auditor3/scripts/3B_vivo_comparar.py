"""Auditoría 3B: compara lo que sirve el panel EN VIVO con Hyperliquid (solo POST /info público) y entre sus propias APIs.

Uso: python -I 3B_vivo_comparar.py <carpeta_api_vivo> <salida.json>
- Panel: solo GET a https://bot.kreatyalabs.com/api/... (ya descargadas en <carpeta_api_vivo>, salvo /api/velas).
- Hyperliquid: solo POST https://api.hyperliquid.xyz/info con allMids, metaAndAssetCtxs y candleSnapshot.
Nada de esto envía órdenes ni toca cuentas.
"""
import json
import os
import sys
import time
import urllib.request

carpeta, salida = sys.argv[1], sys.argv[2]
PANEL = "https://bot.kreatyalabs.com"
HL = "https://api.hyperliquid.xyz/info"


def leer(nombre):
    with open(os.path.join(carpeta, nombre), encoding="utf-8") as fh:
        return json.load(fh)


def get_panel(ruta):
    req = urllib.request.Request(PANEL + ruta, headers={"Accept": "application/json", "User-Agent": "auditoria-lectura"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def info(cuerpo):
    req = urllib.request.Request(HL, data=json.dumps(cuerpo).encode(), headers={"Content-Type": "application/json"},
                                 method="POST")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


out = {"hora_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "comprobaciones": []}


def anota(nombre, ok, detalle):
    out["comprobaciones"].append({"nombre": nombre, "ok": ok, "detalle": detalle})


datos = leer("datos.json")
bot = datos["bot"]
ops = leer("operaciones_estado_cerrada_por_pagina_200.json")
vias = leer("vias.json")

# 1) Cuánto gana: Inicio (resumen_cerradas «Todo») frente a Historial (resumen de /api/operaciones) y Por vía.
todo = datos.get("cerradas", {}).get("Todo", {})
anota("ganancia_inicio_vs_historial_vs_vias", False if round(todo.get("pnl", 0), 2) != round(ops["resumen"]["pnl_neto"], 2) else True, {
    "inicio_todo": todo, "historial": ops["resumen"], "por_via_total": vias.get("total"),
    "saldo_menos_inicial": round(bot["saldo"] - bot["saldo_inicial"], 4),
    "historial_desde": time.strftime("%Y-%m-%d", time.gmtime(min(f["cerrada_ts"] for f in ops["filas"] if f["cerrada_ts"]))),
    "por_via_desde": time.strftime("%Y-%m-%d", time.gmtime(vias.get("desde") or 0)),
})

# 2) Precios: posiciones del bot frente a allMids (si las hay).
mids = info({"type": "allMids"})
pos = bot.get("posiciones") or []
anota("posiciones_vs_allMids", True if not pos else None, {
    "n_posiciones": len(pos),
    "filas": [{"moneda": p.get("moneda"), "marca_panel": p.get("precio_mark"), "mid_hl": float(mids.get(p.get("moneda"), "nan")),
               "dif_pct": (p["precio_mark"] / float(mids[p["moneda"]]) - 1) * 100 if p.get("precio_mark") and p.get("moneda") in mids else None}
              for p in pos]})

# 3) Velas del gráfico del panel (/api/velas, archivo del bot) frente a candleSnapshot de Hyperliquid (BTC y HYPE, 1 h).
fin_ms = int(time.time() // 3600 * 3600 * 1000)
for moneda in ("BTC", "HYPE"):
    desde = fin_ms - 48 * 3600 * 1000
    try:
        pv = get_panel(f"/api/velas?moneda={moneda}&iv=1h&desde={desde / 1000:.0f}&hasta={fin_ms / 1000:.0f}")
        hv = info({"type": "candleSnapshot", "req": {"coin": moneda, "interval": "1h", "startTime": desde, "endTime": fin_ms}})
        hl = {int(v["t"]) // 1000: (float(v["o"]), float(v["h"]), float(v["l"]), float(v["c"])) for v in hv}
        difs = []
        for t, o, h_, l, c in pv.get("velas", []):
            if int(t) in hl:
                ho, hh, hlw, hc = hl[int(t)]
                difs.append(max(abs(o / ho - 1), abs(h_ / hh - 1), abs(l / hlw - 1), abs(c / hc - 1)) * 100)
        anota(f"velas_{moneda}_panel_vs_hl", bool(difs) and max(difs) < 0.05, {
            "velas_panel": len(pv.get("velas", [])), "comunes": len(difs), "dif_max_pct": round(max(difs), 5) if difs else None,
            "ultima_panel": time.strftime("%m-%d %H:%M", time.gmtime(pv["velas"][-1][0])) if pv.get("velas") else None})
    except Exception as e:  # noqa: BLE001
        anota(f"velas_{moneda}_panel_vs_hl", None, {"error": str(e)[:200]})

# 4) Últimas cerradas del historial: el precio medio de entrada/salida cae dentro de la vela de 1 h de Hyperliquid.
filas = sorted([f for f in ops["filas"] if f.get("cerrada_ts")], key=lambda f: -f["cerrada_ts"])[:6]
res = []
for f in filas:
    try:
        r = {"moneda": f["moneda"], "estrategia": f["estrategia"], "via": f.get("via")}
        for lado, ts, px in (("entrada", f["abierta_ts"], f["precio_medio_entrada"]), ("salida", f["cerrada_ts"], f["precio_medio_salida"])):
            ini = int(ts // 3600 * 3600 * 1000)
            v = info({"type": "candleSnapshot", "req": {"coin": f["moneda"], "interval": "1h", "startTime": ini, "endTime": ini + 3600 * 1000}})
            v = [x for x in v if int(x["t"]) == ini]
            if v and px:
                lo, hi = float(v[0]["l"]), float(v[0]["h"])
                r[lado] = {"px": px, "vela_l": lo, "vela_h": hi, "dentro": lo * 0.999 <= px <= hi * 1.001}
            else:
                r[lado] = {"px": px, "vela": "sin vela"}
        res.append(r)
    except Exception as e:  # noqa: BLE001
        res.append({"moneda": f.get("moneda"), "error": str(e)[:200]})
anota("cerradas_precios_dentro_de_vela_hl", all(x.get(k, {}).get("dentro", True) for x in res for k in ("entrada", "salida")), res)

# 5) Universo de la agresiva (25 de más volumen) frente al volumen de 24 h de Hyperliquid ahora.
try:
    ag = leer("agresiva.json")
    meta, ctx = info({"type": "metaAndAssetCtxs"})
    vol = sorted(((u["name"], float(c.get("dayNtlVlm") or 0)) for u, c in zip(meta["universe"], ctx)), key=lambda x: -x[1])
    top = [n for n, _ in vol[:25]]
    uni = ag.get("universo") or []
    uni_n = [u if isinstance(u, str) else u.get("moneda") or u.get("coin") for u in uni] if isinstance(uni, list) else list(uni)
    anota("universo_agresiva_vs_volumen_hl", None, {"universo_panel": uni_n[:30], "top25_hl_ahora": top,
                                                     "coinciden": len(set(uni_n) & set(top))})
    # funding actual de las monedas del radar del carry (referencia; el radar usa una media reciente, no la tasa de ahora)
    car = leer("carry.json")
    fund = {u["name"]: float(c.get("funding") or 0) * 24 * 365 * 100 for u, c in zip(meta["universe"], ctx)}
    anota("radar_carry_vs_funding_actual_hl", None, [{"moneda": r["coin"], "radar_pct_anual": r["funding_anual_pct"],
                                                      "funding_ahora_pct_anual_hl": round(fund.get(r["coin"], float("nan")), 2)}
                                                     for r in car.get("radar") or []])
    # cambio de BTC en 24 h que enseña el centro de inteligencia frente a prevDayPx
    intel = leer("inteligencia.json")
    m = (intel.get("contexto") or {}).get("mercado") or {}
    btc = next(c for u, c in zip(meta["universe"], ctx) if u["name"] == "BTC")
    anota("btc_24h_inteligencia_vs_hl", None, {"panel_cambio_24h_pct": m.get("cambio_24h_pct"),
                                              "hl_cambio_vs_prevDayPx_pct": round((float(btc["markPx"]) / float(btc["prevDayPx"]) - 1) * 100, 2),
                                              "nota": "el panel usa velas de 1 h archivadas (último cierre); HL usa el precio de marca de ahora"})
except Exception as e:  # noqa: BLE001
    anota("universo_y_funding", None, {"error": str(e)[:200]})

# 6) Frescura de cada fuente que pinta el panel
ahora = datos["ahora"]
fres = {"bot(panel_datos)": bot.get("ts"), "agresiva": leer("agresiva.json").get("ts"), "tmi": leer("agresiva.json").get("tmi", {}).get("ts"),
        "carry": leer("carry.json").get("ts"), "laboratorio(generado)": None, "noticias": leer("noticias.json").get("ts"),
        "inteligencia(evaluacion)": (leer("inteligencia.json").get("evaluacion") or {}).get("ts"), "taller": leer("taller.json").get("ts")}
lab = leer("laboratorio.json").get("generado")
out["frescura_seg"] = {k: (round(ahora - v) if isinstance(v, (int, float)) else v) for k, v in fres.items()}
out["frescura_seg"]["laboratorio(generado)"] = lab
with open(salida, "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False, indent=1)
for c in out["comprobaciones"]:
    print(c["nombre"], c["ok"], json.dumps(c["detalle"], ensure_ascii=False)[:400])
print("frescura", out["frescura_seg"])
