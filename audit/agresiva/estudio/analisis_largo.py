"""Patrones de la cuenta agresiva en 2021-2026: por rasgo y grupo, R medio por año y en vivo. «Claro» = mismo signo en
>= 5 de los años con datos y |t| >= 3 en total. Uso: python analisis_largo.py <estudio_largo.json> <salida_informe.json>"""
import json
import math
import statistics as st
import sys
from collections import defaultdict
from datetime import datetime, timezone

d = json.load(open(sys.argv[1], encoding="utf-8"))
F = [f for f in d["filas"] if f["r"] is not None and f["rasgos"]]
hist = [f for f in F if f["fuente"] == "historia"]
viv = [f for f in F if f["fuente"] == "vivo"]
anios = sorted({f["anio"] for f in hist})


def est(fs):
    xs = [f["r"] for f in fs]
    if len(xs) < 2:
        return {"n": len(xs), "r": round(xs[0], 3) if xs else None, "t": None}
    m, sd = st.mean(xs), st.stdev(xs)
    return {"n": len(xs), "r": round(m, 3), "t": round(m / (sd / math.sqrt(len(xs))), 2) if sd else None}


def cubo(v, cortes, etiquetas):
    for c, e in zip(cortes, etiquetas):
        if v < c:
            return e
    return etiquetas[-1]


G = {
    "regla y lado": lambda f: f"{f['regla']} {'largo' if f['lado'] == 1 else 'corto'}",
    "hora UTC": lambda f: f"{f['rasgos']['hora'] // 4 * 4:02d}-{f['rasgos']['hora'] // 4 * 4 + 4:02d} h",
    "día": lambda f: ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"][f["rasgos"]["dia_semana"]],
    "stop %": lambda f: cubo(f["stop_pct"], [1.0, 1.2, 1.6, 2.2], ["<1,0", "1,0-1,2", "1,2-1,6", "1,6-2,2", "≥2,2"]),
    "ATR 15 min %": lambda f: cubo(f["rasgos"]["atr_pct"], [0.4, 0.6, 0.9, 1.3], ["<0,4", "0,4-0,6", "0,6-0,9", "0,9-1,3", "≥1,3"]),
    "movimiento previo 4 h a favor": lambda f: cubo(f["rasgos"]["ret_4h"], [-3, -1, 1, 3], ["<−3 %", "−3..−1", "−1..+1", "+1..+3", ">+3 %"]),
    "movimiento previo 24 h a favor": lambda f: cubo(f["rasgos"]["ret_24h"], [-8, -3, 3, 8], ["<−8 %", "−8..−3", "−3..+3", "+3..+8", ">+8 %"]),
    "distancia al extremo de 24 h": lambda f: cubo(f["rasgos"]["dist_extremo_24h_pct"], [0.5, 2, 5], ["<0,5 % (en el extremo)", "0,5-2 %", "2-5 %", ">5 %"]),
    "volumen relativo": lambda f: cubo(f["rasgos"]["vol_rel"], [0.7, 1.5, 3], ["<0,7", "0,7-1,5", "1,5-3", "≥3"]),
    "BTC 4 h a favor": lambda f: "sin dato" if f["rasgos"].get("btc_ret_4h") is None else cubo(f["rasgos"]["btc_ret_4h"], [-1.5, -0.5, 0.5, 1.5], ["<−1,5 %", "−1,5..−0,5", "±0,5", "+0,5..+1,5", ">+1,5 %"]),
    "BTC 24 h a favor": lambda f: "sin dato" if f["rasgos"].get("btc_ret_24h") is None else cubo(f["rasgos"]["btc_ret_24h"], [-4, -1, 1, 4], ["<−4 %", "−4..−1", "±1", "+1..+4", ">+4 %"]),
    "volatilidad de BTC 24 h": lambda f: "sin dato" if f["rasgos"].get("btc_vol_24h_pct") is None else cubo(f["rasgos"]["btc_vol_24h_pct"], [1.5, 2.5, 4], ["<1,5 %", "1,5-2,5", "2,5-4", ">4 %"]),
    "BTC a favor de su EMA200 (15 min)": lambda f: str(f["rasgos"].get("btc_a_favor_ema200")),
    "BTC diario a favor de su media de 50 días": lambda f: str(f["rasgos"].get("btc_diario_a_favor")),
    "precio a favor de su EMA50": lambda f: str(f["rasgos"]["a_favor_ema50"]),
    "funding en contra (cada 8 h)": lambda f: "sin dato" if f["rasgos"].get("funding_contra_pct") is None else cubo(f["rasgos"]["funding_contra_pct"], [-0.01, 0.005, 0.02, 0.05], ["cobra >0,01 %", "cobra poco", "paga ≤0,02 %", "paga 0,02-0,05", "paga >0,05 %"]),
    "amplitud del mercado a favor": lambda f: "sin dato" if f["rasgos"].get("amplitud_a_favor") is None else cubo(f["rasgos"]["amplitud_a_favor"], [0.3, 0.5, 0.7], ["<30 %", "30-50 %", "50-70 %", ">70 %"]),
    "cerca de una cita macro (FOMC/IPC)": lambda f: "sin dato" if f["rasgos"].get("horas_a_macro") is None else cubo(f["rasgos"]["horas_a_macro"], [3, 12, 48], ["<3 h", "3-12 h", "12-48 h", ">48 h"]),
}

informe = {"total": {"historia": est(hist), "vivo": est(viv), "por_anio": {a: est([f for f in hist if f["anio"] == a]) for a in anios}},
           "rasgos": {}, "claros": []}
for nombre, g in G.items():
    grupos = defaultdict(list)
    for f in F:
        try:
            grupos[g(f)].append(f)
        except (TypeError, KeyError):
            continue
    filas = {}
    for k, fs in sorted(grupos.items()):
        h = [f for f in fs if f["fuente"] == "historia"]
        por = {a: est([f for f in h if f["anio"] == a]) for a in anios}
        tot, v = est(h), est([f for f in fs if f["fuente"] == "vivo"])
        signos = [p["r"] for p in por.values() if p["n"] >= 15 and p["r"] is not None]
        neg, pos = sum(x < 0 for x in signos), sum(x > 0 for x in signos)
        filas[k] = {"total": tot, "por_anio": por, "vivo": v, "anios_neg": neg, "anios_pos": pos, "anios": len(signos)}
        if tot["t"] is not None and len(signos) >= 5 and abs(tot["t"]) >= 3 and max(neg, pos) >= len(signos) - 1:
            informe["claros"].append({"rasgo": nombre, "grupo": k, "total": tot, "vivo": v,
                                      "signo": "pierde" if tot["r"] < 0 else "gana", "anios": f"{max(neg, pos)}/{len(signos)}"})
    informe["rasgos"][nombre] = filas

# Días: R sumado de todas las señales cerradas ese día (como mide la cuenta sus días buenos y malos)
por_dia = defaultdict(list)
for f in hist + viv:
    por_dia[f["t"] // 86_400_000].append(f)
dias = sorted(((sum(x["r"] for x in fs), k, len(fs)) for k, fs in por_dia.items() if len(fs) >= 3))
fecha = lambda k: datetime.fromtimestamp(k * 86400, timezone.utc).strftime("%Y-%m-%d")
informe["peores_dias"] = [{"dia": fecha(k), "r_total": round(r, 2), "n": n} for r, k, n in dias[:15]]
informe["mejores_dias"] = [{"dia": fecha(k), "r_total": round(r, 2), "n": n} for r, k, n in dias[-15:][::-1]]
json.dump(informe, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)

print("TOTAL historia", informe["total"]["historia"], "· vivo", informe["total"]["vivo"])
print("por año", {a: (x["n"], x["r"]) for a, x in informe["total"]["por_anio"].items()})
print("\nPATRONES CLAROS (mismo signo casi todos los años y |t| ≥ 3):")
for c in sorted(informe["claros"], key=lambda c: c["total"]["r"]):
    print(f"  {c['signo']:<6} {c['rasgo']:<38} {c['grupo']:<22} R {c['total']['r']:+.3f} t {c['total']['t']:+.1f} "
          f"n {c['total']['n']:5d} · años {c['anios']} · vivo {c['vivo']['n']} ops {c['vivo']['r']}")
print("\nPEORES DÍAS:", informe["peores_dias"][:10])
print("MEJORES DÍAS:", informe["mejores_dias"][:10])
