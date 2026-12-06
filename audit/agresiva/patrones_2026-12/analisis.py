"""Análisis según PRERREGISTRO.md. Uso: python analisis.py bn.jsonl hl.jsonl resultado.json"""
import bisect, json, random, statistics, sys
from datetime import datetime, timezone

BN, HL, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
DIA = 86_400_000
ms = lambda y, m, d: int(datetime(y, m, d, tzinfo=timezone.utc).timestamp() * 1000)
D0, D1, V0, V1 = ms(2023, 1, 1), ms(2025, 1, 1), ms(2025, 1, 1), ms(2026, 12, 1)
RASGOS = [f"F{k}" for k in range(1, 17)]
NOMBRES = {"F1": "eficiencia_24h", "F2": "eficiencia_btc_24h", "F3": "eficiencia_4h", "F4": "exceso_ruptura_atr",
           "F5": "cuerpo_vela", "F6": "mecha_superior", "F7": "volumen_relativo", "F8": "extension_ema50_atr",
           "F9": "rango_24h_relativo", "F10": "rupturas_fallidas_24h", "F11": "rupturas_simultaneas",
           "F12": "expansion_atr", "F13": "rsi", "F14": "btc_ret_1h", "F15": "stop_pct",
           "F16": "rupturas_ganadoras_previas"}


def leer(ruta, pob="P1"):
    return [f for f in map(json.loads, open(ruta)) if pob in f["pob"]]


def r(f, e="E0"):
    return f["res"][e]["r"]


def media(xs):
    return statistics.mean(xs) if xs else None


def por_dia(filas, val):
    g = {}
    for f in filas:
        g.setdefault(f["t"] // DIA, []).append(val(f))
    return list(g.values())


def boot_media(filas, val, n=5000, semilla=7):
    dias = por_dia(filas, val)
    if not dias:
        return None
    rnd = random.Random(semilla)
    ms_ = []
    for _ in range(n):
        xs = [x for _ in dias for x in dias[rnd.randrange(len(dias))]]
        ms_.append(sum(xs) / len(xs))
    ms_.sort()
    return [ms_[int(0.05 * n)], ms_[int(0.95 * n)]]


def boot_dif(filas, dentro, val, n=2000, semilla=7):
    """media(resto) − media(dentro), remuestreando días. Devuelve (dif, se, ic90)."""
    g = {}
    for f in filas:
        g.setdefault(f["t"] // DIA, []).append((dentro(f), val(f)))
    dias = list(g.values())
    def dif(xs):
        a = [v for d, v in xs if not d]; b = [v for d, v in xs if d]
        return (sum(a) / len(a) - sum(b) / len(b)) if a and b else None
    base = dif([x for d in dias for x in d])
    rnd = random.Random(semilla)
    vals = []
    for _ in range(n):
        x = dif([y for _ in dias for y in dias[rnd.randrange(len(dias))]])
        if x is not None:
            vals.append(x)
    vals.sort()
    se = statistics.pstdev(vals)
    return base, se, [vals[int(0.05 * len(vals))], vals[int(0.95 * len(vals))]]


def cortes(xs):
    xs = sorted(xs)
    return [xs[int(len(xs) * q)] for q in (0.2, 0.4, 0.6, 0.8)]


def quintil(v, c):
    return bisect.bisect_right(c, v) if v is not None else None


def tabla(filas, k, c):
    q = [[] for _ in range(5)]
    for f in filas:
        b = quintil(f["rasgos"].get(k), c)
        if b is not None:
            q[min(b, 4)].append(r(f))
    return [{"n": len(x), "r": round(media(x), 4) if x else None} for x in q]


bn, hl = leer(BN), leer(HL)
D = [f for f in bn if D0 <= f["t"] < D1]
V = [f for f in bn if V0 <= f["t"] < V1]
res = {"n": {"D": len(D), "V": len(V), "HL": len(hl)}, "resumen": {}, "rasgos": {}, "candidatos": [], "salidas": {}}
for nombre, fs in (("D", D), ("V", V), ("HL", hl)):
    rr = [r(f) for f in fs]
    if not rr:
        continue
    res["resumen"][nombre] = {"n": len(rr), "r_medio": round(media(rr), 4), "ic90": boot_media(fs, r),
                              "ganadoras_pct": round(sum(x > 0 for x in rr) / len(rr) * 100, 1),
                              "stop_completo_pct": round(sum(f["res"]["E0"]["salida"] == "stop" for f in fs) / len(fs) * 100, 1),
                              "mfe_mediana_perdedoras": round(statistics.median(f["mfe"] for f in fs if r(f) < -0.5), 3)
                              if any(r(f) < -0.5 for f in fs) else None,
                              "desde": datetime.fromtimestamp(min(f["t"] for f in fs) / 1000, timezone.utc).strftime("%Y-%m-%d"),
                              "hasta": datetime.fromtimestamp(max(f["t"] for f in fs) / 1000, timezone.utc).strftime("%Y-%m-%d")}

cands = []
for k in RASGOS:
    xs = [f["rasgos"].get(k) for f in D if f["rasgos"].get(k) is not None]
    if len(xs) < 200:
        res["rasgos"][k] = {"nombre": NOMBRES[k], "nota": "pocos datos"}
        continue
    c = cortes(xs)
    tD, tV, tH = tabla(D, k, c), tabla(V, k, c), tabla(hl, k, c)
    medias = [x["r"] for x in tD]
    fila = {"nombre": NOMBRES[k], "cortes": [round(x, 4) for x in c], "D": tD, "V": tV, "HL": tH}
    for ext in (0, 4):
        if medias[ext] is None:
            continue
        validas = [m for m in medias if m is not None]
        es_peor = medias[ext] == min(validas)
        filas_k = [f for f in D if f["rasgos"].get(k) is not None]
        dentro = (lambda f, ext=ext: min(quintil(f["rasgos"][k], c), 4) == ext)
        dif, se, _ = boot_dif(filas_k, dentro, r)
        t = dif / se if se > 0 else 0
        fila[f"Q{ext + 1}"] = {"peor": es_peor, "dif_resto_menos_q": round(dif, 4), "t": round(t, 2)}
        if es_peor and abs(t) >= 3.0 and dif > 0:
            cands.append((abs(t), k, ext, c))
    res["rasgos"][k] = fila
cands.sort(reverse=True)
for t, k, ext, c in cands[:3]:
    dentro = (lambda f, k=k, ext=ext, c=c: f["rasgos"].get(k) is not None and min(quintil(f["rasgos"][k], c), 4) == ext)
    filasV = [f for f in V if f["rasgos"].get(k) is not None]
    dif, se, ic = boot_dif(filasV, dentro, r, n=5000)
    quedan = [f for f in filasV if not dentro(f)]
    quedanH = [f for f in hl if f["rasgos"].get(k) is not None and not dentro(f)]
    fueraH = [f for f in hl if dentro(f)]
    res["candidatos"].append({
        "rasgo": k, "nombre": NOMBRES[k], "excluir_quintil": ext + 1, "t_D": round(t, 2),
        "regla": (f"no abrir si {NOMBRES[k]} ≤ {c[0]:.4g}" if ext == 0 else f"no abrir si {NOMBRES[k]} > {c[3]:.4g}"),
        "V": {"dif": round(dif, 4), "ic90": [round(x, 4) for x in ic], "pasa": ic[0] > 0,
              "excluidas": len(filasV) - len(quedan), "quedan": len(quedan),
              "r_quedan": round(media([r(f) for f in quedan]), 4), "ic90_quedan": boot_media(quedan, r),
              "gana_dinero": (boot_media(quedan, r) or [-1])[0] > 0},
        "HL": {"quedan": len(quedanH), "r_quedan": round(media([r(f) for f in quedanH]), 4) if quedanH else None,
               "fuera": len(fueraH), "r_fuera": round(media([r(f) for f in fueraH]), 4) if fueraH else None}})

for e in ("E0", "E1", "E2", "E3", "E4"):
    res["salidas"][e] = {}
    for nombre, fs in (("D", D), ("V", V), ("HL", hl)):
        fs2 = [f for f in fs if e in f["res"]]
        if fs2:
            res["salidas"][e][nombre] = {"n": len(fs2), "r": round(media([r(f, e) for f in fs2]), 4),
                                         "ic90": boot_media(fs2, lambda f: r(f, e), n=2000)}
# P2 informativo
for nombre, ruta in (("bn", BN), ("hl", HL)):
    p2 = leer(ruta, "P2")
    for per, a, b in (("D", D0, D1), ("V", V0, V1), ("todo", 0, 10 ** 15)):
        fs = [f for f in p2 if a <= f["t"] < b]
        if fs:
            res.setdefault("P2", {})[f"{nombre}_{per}"] = {"n": len(fs), "r": round(media([r(f) for f in fs]), 4)}
# reciente (HL) desde el 29/11
rec = [f for f in hl if f["t"] >= ms(2026, 11, 29)]
res["reciente_hl"] = [{"coin": f["coin"], "t": datetime.fromtimestamp(f["t"] / 1000, timezone.utc).strftime("%m-%d %H:%M"),
                       "stop": f["stop_pct"], "r": round(r(f), 3), "salida": f["res"]["E0"]["salida"],
                       "mfe": round(f["mfe"], 2), **{NOMBRES[k]: (round(v, 3) if isinstance(v, float) else v)
                                                      for k, v in f["rasgos"].items()}} for f in sorted(rec, key=lambda f: f["t"])]
json.dump(res, open(OUT, "w"), indent=1, ensure_ascii=False)
print(json.dumps({k: res[k] for k in ("n", "resumen", "candidatos")}, indent=1, ensure_ascii=False))
