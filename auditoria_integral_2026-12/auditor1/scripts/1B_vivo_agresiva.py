"""Reconstrucción de las operaciones EN VIVO (simuladas) de la cuenta agresiva y su gemela, auditor 1 (parte 1B).

Fuentes (solo lectura):
  - registro/agresiva.jsonl del repositorio (25/11-29/11/2026): eventos senal_cerrada / senal_descartada;
  - evidencias/vivo_20261209T1050Z/api_agresiva.json.gz (09/12/2026 10:50 UTC): las 100 últimas cerradas;
  - velas PÚBLICAS de 15 min de Hyperliquid (1B_bajar_hl15.py) para latencia frente a la vela y MAE/MFE.

Criterios FIJADOS ANTES de calcular (no se cambiaron después):
  - deslizamiento de entrada = lado × (entrada / precio_senal − 1), en % y en R (÷ stop_pct);
  - frente a la hipótesis del backtest (apertura de la vela siguiente + 0,05 %): lado × (entrada / open_sig − 1);
  - MAE/MFE con las velas de 15 min de Hyperliquid desde la vela de entrada hasta la de cierre, en R de la distancia
    inicial al stop (aproximación: la vela de entrada se cuenta entera);
  - clases de pérdida (pierna con r < 0): «stop sin objetivo 1» (MFE < 0,5 R), «stop en entrada tras objetivo 1 con
    costes» (salida stop_entrada), «entrada tardía» (deslizamiento > 0,25 R y la pierna habría sido ≥ 0 sin él);
  - métricas: media de R con IC 95 % t de Student, bootstrap por DÍAS (bloques de día UTC, 5 000 réplicas, semilla 1);
    con n < 30 o IC que cruza 0 se escribe «inconcluyente».
Uso: python 1B_vivo_agresiva.py <raiz_repo> <evidencia.json.gz> <dir_hl15> <salida.json>
"""
import gzip
import json
import math
import os
import random
import sys
import time
from collections import defaultdict

raiz, evid, dir_hl, salida = sys.argv[1:5]
Q = 900_000


def cargar():
    ev = [json.loads(l) for l in open(os.path.join(raiz, "registro", "agresiva.jsonl"))]
    ce = {e["id"]: e for e in ev if e.get("tipo") == "senal_cerrada"}
    d = json.load(gzip.open(evid))
    for c in d["cerradas"]:
        ce[c["id"]] = c
    desc = [e for e in ev if e.get("tipo") == "senal_descartada"]
    return sorted(ce.values(), key=lambda x: x["abierta_ms"]), d, desc


def version(ms, cambios):
    v = 1
    for c in sorted(cambios, key=lambda x: x["ts"]):
        if ms / 1000 >= c["ts"]:
            v = c["version"]
    return v


def velas(coin):
    ruta = os.path.join(dir_hl, coin + ".json")
    if not os.path.exists(ruta):
        return {}
    return {f[0]: f for f in json.load(open(ruta))}


def stats(xs):
    n = len(xs)
    if n == 0:
        return {"n": 0}
    m = sum(xs) / n
    if n > 1:
        sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))
        se = sd / math.sqrt(n)
        tcrit = 2.0 if n >= 30 else {2: 12.7, 3: 4.3, 4: 3.18, 5: 2.78, 6: 2.57, 7: 2.45, 8: 2.36, 9: 2.31, 10: 2.26}.get(n, 2.1)
        ic = [m - tcrit * se, m + tcrit * se]
        t = m / se if se > 0 else None
    else:
        sd, ic, t = None, [None, None], None
    g = sum(x for x in xs if x > 0)
    p = -sum(x for x in xs if x < 0)
    racha = mx = 0
    for x in xs:
        racha = racha + 1 if x < 0 else 0
        mx = max(mx, racha)
    lect = "inconcluyente" if (n < 30 or ic[0] is None or ic[0] <= 0 <= ic[1]) else ("positiva" if m > 0 else "negativa")
    return {"n": n, "media": round(m, 4), "ic95": [round(x, 4) if x is not None else None for x in ic],
            "t": round(t, 2) if t else None, "acierto_pct": round(100 * sum(1 for x in xs if x > 0) / n, 1),
            "pf": round(g / p, 3) if p > 0 else None, "racha_perdedora_max": mx, "lectura": lect}


def boot_dias(pares, reps=5000, semilla=1):
    """pares: [(dia, r)]. Media de R remuestreando días completos."""
    por = defaultdict(list)
    for d, r in pares:
        por[d].append(r)
    dias = list(por)
    if len(dias) < 3:
        return None
    rnd = random.Random(semilla)
    meds = []
    for _ in range(reps):
        xs = []
        for _ in dias:
            xs.extend(por[rnd.choice(dias)])
        meds.append(sum(xs) / len(xs))
    meds.sort()
    return [round(meds[int(0.025 * reps)], 4), round(meds[int(0.975 * reps)], 4)]


def main():
    ops, d, desc = cargar()
    cambios = d.get("cambios_reglas") or []
    cache = {}
    filas = []
    for o in ops:
        t_sig = int(o["id"].rsplit("-", 1)[1])
        vv = cache.setdefault(o["coin"], velas(o["coin"]))
        sig = vv.get(t_sig)
        sig_sig = vv.get(t_sig + Q)
        base = {"id": o["id"], "coin": o["coin"], "regla": o["regla"], "lado": o["lado"], "t_senal": t_sig,
                "dia": time.strftime("%Y-%m-%d", time.gmtime(t_sig / 1000)), "version": version(o["abierta_ms"], cambios),
                "latencia_s": round((o["abierta_ms"] - (t_sig + Q)) / 1000, 1), "precio_senal": o["precio_senal"],
                "stop_pct": o["stop_pct"], "apal_max_mercado": o.get("apal_max_mercado"),
                "cierre_hl_vela_senal": sig[4] if sig else None, "open_hl_vela_sig": sig_sig[1] if sig_sig else None}
        for pierna in ("agresiva", "gemela"):
            p = o.get(pierna)
            if not p:
                continue
            f = dict(base)
            f["pierna"] = pierna
            lado = o["lado"]
            f.update({k: p.get(k) for k in ("entrada", "salida_px", "salida", "apal", "liq", "objetivos_tocados", "pnl_usd",
                                            "r", "comisiones_usd", "funding_usd", "riesgo_pct", "margen_usd")})
            f["desliz_senal_pct"] = round(lado * (p["entrada"] / o["precio_senal"] - 1) * 100, 4)
            f["desliz_senal_r"] = round(f["desliz_senal_pct"] / o["stop_pct"], 4)
            if sig_sig:
                f["desliz_vs_open_pct"] = round(lado * (p["entrada"] / sig_sig[1] - 1) * 100, 4)
                f["desliz_vs_open_r"] = round(f["desliz_vs_open_pct"] / o["stop_pct"], 4)
            riesgo_usd = p["pnl_usd"] / p["r"] if p.get("r") else None
            f["riesgo_usd"] = round(riesgo_usd, 4) if riesgo_usd else None
            bruto = p["pnl_usd"] + p["comisiones_usd"] - (p.get("funding_usd") or 0)
            f["bruto_usd"] = round(bruto, 4)
            f["r_bruto"] = round(bruto / riesgo_usd, 4) if riesgo_usd else None
            f["costes_r"] = round(p["comisiones_usd"] / riesgo_usd, 4) if riesgo_usd else None
            # distancia de liquidación frente al stop
            if p.get("liq"):
                f["liq_dist_pct"] = round(abs(p["liq"] / p["entrada"] - 1) * 100, 3)
                f["liq_antes_stop"] = f["liq_dist_pct"] < o["stop_pct"]
            # MAE/MFE con velas de 15 min de Hyperliquid
            dist = p["entrada"] * o["stop_pct"] / 100
            hi = lo = None
            t = t_sig + Q
            fin = p.get("cerrada_ms") or o.get("cerrada_ms")
            while fin and t <= fin:
                v = vv.get(t)
                if v:
                    hi = v[2] if hi is None else max(hi, v[2])
                    lo = v[3] if lo is None else min(lo, v[3])
                t += Q
            if hi is not None:
                fav = (hi - p["entrada"]) if lado == 1 else (p["entrada"] - lo)
                adv = (p["entrada"] - lo) if lado == 1 else (hi - p["entrada"])
                f["mfe_r"] = round(fav / dist, 3)
                f["mae_r"] = round(adv / dist, 3)
            # clase de la pérdida
            if p["r"] is not None and p["r"] < 0:
                if f["salida"] == "stop" and f.get("mfe_r") is not None and f["mfe_r"] < 0.5:
                    cl = "stop sin objetivo 1 (la señal no avanzó)"
                elif f["salida"] == "stop":
                    cl = "stop sin objetivo 1 pese a MFE ≥ 0,5 R (recorrido de vela/marca o latencia)"
                elif f["salida"] == "stop_entrada":
                    cl = "stop en entrada tras objetivo 1: costes > parcial"
                elif f["salida"] == "liquidacion":
                    cl = "liquidación"
                else:
                    cl = "otra (" + str(f["salida"]) + ")"
                if f["desliz_senal_r"] > 0.25 and p["r"] + f["desliz_senal_r"] >= 0:
                    cl += " + entrada tardía decisiva"
                f["clase_perdida"] = cl
            filas.append(f)

    res = {"n_senales_cerradas": len(ops), "filas": filas, "grupos": {}}
    for pierna in ("agresiva", "gemela"):
        sub = [f for f in filas if f["pierna"] == pierna]
        g = {"todas": stats([f["r"] for f in sub]),
             "boot_dias_ic95": boot_dias([(f["dia"], f["r"]) for f in sub]),
             "pnl_usd": round(sum(f["pnl_usd"] for f in sub), 2),
             "comisiones_usd": round(sum(f["comisiones_usd"] for f in sub), 2),
             "funding_usd": round(sum(f["funding_usd"] or 0 for f in sub), 2),
             "bruto_usd": round(sum(f["bruto_usd"] for f in sub), 2),
             "r_bruto": stats([f["r_bruto"] for f in sub if f["r_bruto"] is not None]),
             "desliz_senal_r": stats([f["desliz_senal_r"] for f in sub]),
             "desliz_vs_open_r": stats([f["desliz_vs_open_r"] for f in sub if "desliz_vs_open_r" in f]),
             "latencia_s": stats([f["latencia_s"] for f in sub]),
             "costes_r": stats([f["costes_r"] for f in sub if f["costes_r"] is not None]),
             "salidas": {}, "por_regla": {}, "por_version": {}, "por_lado": {}, "por_regla_lado": {},
             "clases_perdida": {}, "liq_antes_stop": sum(1 for f in sub if f.get("liq_antes_stop"))}
        for f in sub:
            g["salidas"][f["salida"]] = g["salidas"].get(f["salida"], 0) + 1
            if "clase_perdida" in f:
                g["clases_perdida"][f["clase_perdida"]] = g["clases_perdida"].get(f["clase_perdida"], 0) + 1
        for clave, fn in (("por_regla", lambda f: f["regla"]), ("por_version", lambda f: "v%d" % f["version"]),
                          ("por_lado", lambda f: "largo" if f["lado"] == 1 else "corto"),
                          ("por_regla_lado", lambda f: f["regla"] + (" largo" if f["lado"] == 1 else " corto"))):
            grupos = defaultdict(list)
            for f in sub:
                grupos[fn(f)].append(f)
            for k, fs in sorted(grupos.items()):
                g[clave][k] = dict(stats([x["r"] for x in fs]), pnl_usd=round(sum(x["pnl_usd"] for x in fs), 2),
                                   r_bruto_media=round(sum(x["r_bruto"] for x in fs if x["r_bruto"] is not None) / len(fs), 4))
        res["grupos"][pierna] = g
    # v5 vigente: ruptura largo con stop >= 2 %
    v5 = [f for f in filas if f["pierna"] == "agresiva" and f["version"] == 5]
    res["v5_agresiva"] = dict(stats([f["r"] for f in v5]), pnl_usd=round(sum(f["pnl_usd"] for f in v5), 2),
                              boot_dias_ic95=boot_dias([(f["dia"], f["r"]) for f in v5]),
                              dias=len({f["dia"] for f in v5}))
    v5g = [f for f in filas if f["pierna"] == "gemela" and f["version"] == 5]
    res["v5_gemela"] = dict(stats([f["r"] for f in v5g]), pnl_usd=round(sum(f["pnl_usd"] for f in v5g), 2),
                            boot_dias_ic95=boot_dias([(f["dia"], f["r"]) for f in v5g]))
    # descartadas del registro del repositorio (motivos)
    mot = defaultdict(int)
    for e in desc:
        m = (e.get("motivo") or e.get("filtrada") or "?")
        mot[m.split(":")[0][:60]] += 1
    res["descartadas_registro"] = dict(mot)
    res["api_contadores"] = d.get("contadores")
    res["api_resumen_total"] = d.get("resumen", {}).get("total")
    res["api_curva_puntos"] = len(d.get("curva") or [])
    json.dump(res, open(salida, "w"), indent=1, ensure_ascii=False)
    for pierna in ("agresiva", "gemela"):
        g = res["grupos"][pierna]
        print(pierna, g["todas"], "boot", g["boot_dias_ic95"], "pnl", g["pnl_usd"], "bruto", g["bruto_usd"],
              "com", g["comisiones_usd"])
        print("  r_bruto", g["r_bruto"])
        print("  desliz_senal_r", g["desliz_senal_r"])
        print("  desliz_vs_open_r", g["desliz_vs_open_r"])
        print("  latencia_s", g["latencia_s"])
        print("  costes_r", g["costes_r"])
        print("  salidas", g["salidas"])
        print("  clases", g["clases_perdida"])
        print("  liq_antes_stop", g["liq_antes_stop"])
        for k in ("por_version", "por_regla_lado"):
            for kk, vv in g[k].items():
                print("   ", k, kk, vv)
    print("v5 agresiva", res["v5_agresiva"])
    print("v5 gemela", res["v5_gemela"])
    print("descartadas", res["descartadas_registro"])


main()
