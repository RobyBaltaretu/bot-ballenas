"""3A: predicción del cerebro en vivo frente al resultado (aprendizaje.json, foto del repositorio del 29/11/2026).
Solo lectura. Uso: python 3A_cerebro_vivo.py <ruta_repo> <salida.json>
Mide: aceptadas frente a rechazadas (como aprendizaje.Memoria.probador), dentro de cada estrategia, correlación de
rangos predicción-resultado, calibración por quintiles (predicción media frente a R medio) y bootstrap de la
diferencia. Las sombras tienen resultado MODELADO (no operado)."""
import json, math, random, sys, collections

ruta, salida = sys.argv[1], sys.argv[2]
d = json.load(open(f"{ruta}/aprendizaje.json", encoding="utf-8"))
regs = [r for r in d["registros"] if r["tipo"] in ("real", "sombra") and r.get("cerebro")]
cerr = [r for r in regs if r.get("resultado_r") is not None and r["cerebro"].get("prediccion") is not None]
juzg = [r for r in cerr if not r["cerebro"].get("abstencion")]

def st(xs):
    n = len(xs)
    if not n:
        return {"n": 0}
    m = sum(xs) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1)) if n > 1 else None
    return {"n": n, "r_medio": round(m, 4), "sd": round(sd, 4) if sd else None,
            "t": round(m / (sd / math.sqrt(n)), 2) if sd else None, "ganan_pct": round(100 * sum(x > 0 for x in xs) / n, 1)}

def boot_dif(a, b, it=5000, seed=7):
    rnd = random.Random(seed)
    if len(a) < 2 or len(b) < 2:
        return None
    ds = []
    for _ in range(it):
        ma = sum(rnd.choice(a) for _ in a) / len(a)
        mb = sum(rnd.choice(b) for _ in b) / len(b)
        ds.append(ma - mb)
    ds.sort()
    return {"dif": round(sum(a) / len(a) - sum(b) / len(b), 4), "ic95": [round(ds[int(.025 * it)], 4), round(ds[int(.975 * it)], 4)]}

def rangos(xs):
    o = sorted(range(len(xs)), key=lambda i: xs[i]); r = [0] * len(xs); i = 0
    while i < len(o):
        j = i
        while j + 1 < len(o) and xs[o[j + 1]] == xs[o[i]]:
            j += 1
        for k in range(i, j + 1):
            r[o[k]] = (i + j) / 2
        i = j + 1
    return r

def spearman(x, y):
    if len(x) < 5:
        return None
    rx, ry = rangos(x), rangos(y); n = len(x)
    mx, my = sum(rx) / n, sum(ry) / n
    cov = sum((a - mx) * (b - my) for a, b in zip(rx, ry)); vx = sum((a - mx) ** 2 for a in rx); vy = sum((b - my) ** 2 for b in ry)
    rho = cov / math.sqrt(vx * vy) if vx and vy else None
    t = rho * math.sqrt((n - 2) / (1 - rho ** 2)) if rho is not None and abs(rho) < 1 else None
    return {"n": n, "rho": round(rho, 4) if rho is not None else None, "t_aprox": round(t, 2) if t else None}

out = {"fuente": "aprendizaje.json (repositorio, 29/11/2026)", "registros_con_cerebro": len(regs),
       "cerrados_con_prediccion": len(cerr), "juzgados_sin_abstencion": len(juzg)}
ac = [r["resultado_r"] for r in juzg if r["cerebro"].get("abrir")]
re_ = [r["resultado_r"] for r in juzg if not r["cerebro"].get("abrir")]
ab = [r["resultado_r"] for r in cerr if r["cerebro"].get("abstencion")]
out["global"] = {"aceptadas": st(ac), "rechazadas": st(re_), "abstenciones": st(ab), "aceptadas_menos_rechazadas": boot_dif(ac, re_)}
out["por_tipo"] = {t: {"aceptadas": st([r["resultado_r"] for r in juzg if r["tipo"] == t and r["cerebro"].get("abrir")]),
                       "rechazadas": st([r["resultado_r"] for r in juzg if r["tipo"] == t and not r["cerebro"].get("abrir")])}
                   for t in ("real", "sombra")}
por = collections.defaultdict(list)
for r in juzg:
    por[r.get("modulo")].append(r)
out["por_estrategia"] = {}
for k, rs in sorted(por.items(), key=lambda kv: -len(kv[1])):
    a = [r["resultado_r"] for r in rs if r["cerebro"].get("abrir")]; b = [r["resultado_r"] for r in rs if not r["cerebro"].get("abrir")]
    out["por_estrategia"][k] = {"aceptadas": st(a), "rechazadas": st(b),
                                "spearman_pred_r": spearman([r["cerebro"]["prediccion"] for r in rs], [r["resultado_r"] for r in rs]),
                                "exploracion": sum(1 for r in rs if r["cerebro"].get("exploracion"))}
out["spearman_global"] = spearman([r["cerebro"]["prediccion"] for r in juzg], [r["resultado_r"] for r in juzg])
# calibración: quintiles de predicción
js = sorted(juzg, key=lambda r: r["cerebro"]["prediccion"]); q = []
for i in range(5):
    tr = js[i * len(js) // 5:(i + 1) * len(js) // 5]
    if tr:
        q.append({"quintil": i + 1, "n": len(tr), "pred_media": round(sum(r["cerebro"]["prediccion"] for r in tr) / len(tr), 4),
                  "r_medio": round(sum(r["resultado_r"] for r in tr) / len(tr), 4)})
out["calibracion_quintiles"] = q
# Brier-like: error cuadrático de la predicción en R
out["mse_pred"] = round(sum((r["cerebro"]["prediccion"] - r["resultado_r"]) ** 2 for r in juzg) / len(juzg), 4) if juzg else None
mr = sum(r["resultado_r"] for r in juzg) / len(juzg) if juzg else 0
out["mse_media_constante"] = round(sum((mr - r["resultado_r"]) ** 2 for r in juzg) / len(juzg), 4) if juzg else None
fechas = sorted(r["ts"] for r in juzg)
out["rango_fechas_ts"] = [fechas[0], fechas[-1]] if fechas else None
out["dias_distintos"] = len({int(t // 86400) for t in fechas})
json.dump(out, open(salida, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({k: out[k] for k in ("global", "spearman_global", "calibracion_quintiles", "mse_pred", "mse_media_constante", "dias_distintos")}, ensure_ascii=False, indent=1))
