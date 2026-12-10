"""Análisis del backtest independiente de la agresiva (salida de 1B_backtest_agresiva.py). Auditor 1, parte 1B.

Todo fijado antes de mirar resultados:
  - conjunto v5 = largos de ruptura con stop ≥ 2 %; conjunto «sin filtros» = todas las rupturas del universo;
  - IC 95 %: bootstrap por bloques de DÍAS UTC (5 000 réplicas, semilla 7) de la media de R;
  - años naturales 2023, 2024, 2025 y 2026 (hasta el 05/12);
  - regímenes con datos del día ANTERIOR: BTC sobre/bajo su EMA200 diaria y terciles de volatilidad de 30 días;
  - walk-forward del procedimiento de filtros: en cada año de prueba Y, con los años < Y se eligen JUNTOS el lado
    ({largo}, {corto} o ambos) y el stop mínimo de la rejilla {0, 1,2, 1,6, 2,0, 2,4} con la mejor media (n ≥ 200);
    se aplica a Y. Así se mide el método de «mirar y filtrar», no la regla ya elegida.
    NOTA DE HONESTIDAD: una primera versión elegía el lado con todas las bandas de stop mezcladas y luego el stop; la
    cambié tras ver su salida porque mezclaba el efecto de los stops cortos con el del lado (error de diseño). Las dos
    salidas están en el informe;
  - control de entrada aleatoria: una vela al azar de los 7 días ANTERIORES (r_aleatoria_previa). La primera versión
    (misma jornada, r_aleatoria_mismo_dia) mira el futuro: el día se eligió porque hubo una ruptura alcista;
  - universo como en vivo (opcional, 3.er argumento): monedas con volumen nocional de Hyperliquid (v × cierre de la vela
    diaria) ≥ 20 M$ el día ANTERIOR, las 25 de más volumen;
  - cuenta con cupo de 3 abiertas (por orden de llegada), riesgo 5 % (y 2 %) del saldo REALIZADO al entrar, frenos:
    15 % en el día UTC → sin entradas hasta el día siguiente; −50 % desde el inicio → 24 h sin entradas (una vez);
    < 10 % del inicial → quiebra. Monte Carlo: días remuestreados con reposición (bloques de 1 día y de 5 días).
Uso: python 1B_analisis_backtest_agresiva.py <bt_agresiva.json> <salida.json> [dir_hl1d]
"""
import json
import math
import random
import sys
import time
from collections import defaultdict

DIA = 86_400_000
Q = 900_000
ent, sal = sys.argv[1], sys.argv[2]
B = json.load(open(ent))
F = B["filas"]
for f in F:
    f["dia"] = f["t"] // DIA
    f["anio"] = time.gmtime(f["t"] / 1000).tm_year


def media(xs):
    return sum(xs) / len(xs) if xs else None


def boot(fs, clave="r", reps=5000, semilla=7, bloque=1):
    por = defaultdict(list)
    for f in fs:
        por[f["dia"] // bloque].append(f[clave])
    ks = list(por)
    if len(ks) < 5:
        return None
    rnd = random.Random(semilla)
    sums = [(sum(por[k]), len(por[k])) for k in ks]
    meds = []
    for _ in range(reps):
        s = n = 0
        for _ in ks:
            a, b = sums[rnd.randrange(len(ks))]
            s += a
            n += b
        meds.append(s / n)
    meds.sort()
    return [round(meds[int(0.025 * reps)], 4), round(meds[int(0.975 * reps)], 4)]


def resumen(fs, clave="r", con_boot=True):
    xs = [f[clave] for f in fs]
    if not xs:
        return {"n": 0}
    m = media(xs)
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / max(1, len(xs) - 1))
    g = sum(x for x in xs if x > 0)
    p = -sum(x for x in xs if x < 0)
    out = {"n": len(xs), "media": round(m, 4), "t_ingenua": round(m / (sd / math.sqrt(len(xs))), 2) if sd > 0 else None,
           "acierto_pct": round(100 * sum(1 for x in xs if x > 0) / len(xs), 1), "pf": round(g / p, 3) if p else None,
           "dias": len({f["dia"] for f in fs})}
    if con_boot:
        ic = boot(fs, clave)
        out["ic95_dias"] = ic
        out["lectura"] = ("inconcluyente" if (ic is None or len(xs) < 30 or ic[0] <= 0 <= ic[1])
                          else ("positiva" if m > 0 else "negativa"))
    return out


# universo de Hyperliquid como en vivo (si se da el directorio de velas diarias de Hyperliquid)
import os
univ_hl = None
if len(sys.argv) > 3:
    volhl = defaultdict(dict)
    for fn in os.listdir(sys.argv[3]):
        for v in json.load(open(os.path.join(sys.argv[3], fn))):
            volhl[v[0] // DIA][fn[:-5]] = v[5] * v[4]
    univ_hl = {}
    for d in volhl:
        prev = volhl.get(d - 1, {})
        c = sorted(((x, m) for m, x in prev.items() if x >= 20e6), reverse=True)[:25]
        univ_hl[d] = {m for _, m in c}
    for f in F:
        f["univ_hl"] = f["m"] in univ_hl.get(f["dia"], ())
R = {"n_senales": len(F)}
v5 = [f for f in F if f["lado"] == 1 and f["stop"] >= 2.0]
R["sin_filtros"] = resumen(F)
R["v5"] = resumen(v5)
if univ_hl is not None:
    v5hl = [f for f in v5 if f["univ_hl"]]
    R["v5_universo_hl"] = resumen(v5hl)
    R["v5_universo_hl_por_anio"] = {a: resumen([f for f in v5hl if f["anio"] == a]) for a in (2023, 2024, 2025, 2026)}
    R["v5_universo_hl_costes"] = {k: resumen(v5hl, k) for k in ("r_bruto", "r", "r_c2")}
    R["universo_hl_monedas_media_dia"] = round(sum(len(v) for v in univ_hl.values()) / max(1, len(univ_hl)), 1)
R["v5_por_anio"] = {a: resumen([f for f in v5 if f["anio"] == a]) for a in (2023, 2024, 2025, 2026)}
R["sin_filtros_por_anio"] = {a: resumen([f for f in F if f["anio"] == a], con_boot=False) for a in (2023, 2024, 2025, 2026)}
# costes y variantes de salida sobre v5
R["v5_costes"] = {k: resumen(v5, k) for k in ("r_bruto", "r", "r_c2", "r_c3")}
R["v5_salidas"] = {k: resumen(v5, k) for k in ("r", "r_sin_be", "r_be2", "r_solo_stop")}
R["v5_controles"] = {k: resumen(v5, k) for k in ("r", "r_contrario", "r_azar_lado", "r_aleatoria_previa", "r_aleatoria_mismo_dia")}
R["v5_diferencia_vs_aleatoria_previa"] = resumen([dict(f, d=f["r"] - f["r_aleatoria_previa"]) for f in v5], "d")
# lados y bandas de stop por año (lo que justificó v4)
bandas = [(0, 1.2), (1.2, 2.0), (2.0, 2.5), (2.5, 3.01)]
R["por_lado_banda_anio"] = {}
for lado in (1, -1):
    for lo, hi in bandas:
        clave = f"{'largo' if lado == 1 else 'corto'} stop {lo}-{hi}"
        R["por_lado_banda_anio"][clave] = {
            "todo": resumen([f for f in F if f["lado"] == lado and lo <= f["stop"] < hi], con_boot=False),
            **{a: resumen([f for f in F if f["lado"] == lado and lo <= f["stop"] < hi and f["anio"] == a], con_boot=False)["media"]
               for a in (2023, 2024, 2025, 2026)}}
R["cortos_stop2"] = resumen([f for f in F if f["lado"] == -1 and f["stop"] >= 2.0])
R["cortos_stop2_por_anio"] = {a: resumen([f for f in F if f["lado"] == -1 and f["stop"] >= 2.0 and f["anio"] == a])
                              for a in (2023, 2024, 2025, 2026)}
# regímenes (v5)
R["v5_regimen_ema200"] = {str(k): resumen([f for f in v5 if f["btc_sobre_ema200"] is k]) for k in (True, False)}
vols = sorted(f["btc_vol30"] for f in F if f["btc_vol30"] is not None)
t1, t2 = vols[len(vols) // 3], vols[2 * len(vols) // 3]
R["umbral_vol"] = [round(t1, 3), round(t2, 3)]
R["v5_regimen_vol"] = {"baja": resumen([f for f in v5 if f["btc_vol30"] is not None and f["btc_vol30"] < t1]),
                       "media": resumen([f for f in v5 if f["btc_vol30"] is not None and t1 <= f["btc_vol30"] < t2]),
                       "alta": resumen([f for f in v5 if f["btc_vol30"] is not None and f["btc_vol30"] >= t2])}
# walk-forward del procedimiento de filtros: lado y stop mínimo elegidos JUNTOS con los años anteriores
wf = {}
for Y in (2024, 2025, 2026):
    tr = [f for f in F if f["anio"] < Y]
    te = [f for f in F if f["anio"] == Y]
    mejor = None
    for lados in ([1], [-1], [1, -1]):
        for smin in (0, 1.2, 1.6, 2.0, 2.4):
            xs = [f["r"] for f in tr if f["lado"] in lados and f["stop"] >= smin]
            if len(xs) >= 200 and (mejor is None or media(xs) > mejor[2]):
                mejor = (lados, smin, media(xs))
    sel = [f for f in te if f["lado"] in mejor[0] and f["stop"] >= mejor[1]]
    wf[Y] = {"lados_elegidos": mejor[0], "stop_min_elegido": mejor[1], "media_entreno": round(mejor[2], 4),
             "prueba": resumen(sel), "v5_fija_misma_prueba": resumen([f for f in te if f["lado"] == 1 and f["stop"] >= 2.0])}
R["walk_forward"] = wf
# comprar y mantener (diario, universo a partes iguales) y BTC
bh = B["comprar_mantener_universo"]
eq = 1.0
for d, r in bh:
    eq *= 1 + r
R["comprar_mantener_universo_x"] = round(eq, 3)
bc = B["btc_cierre_diario"]
R["btc_x"] = round(bc[-1][1] / bc[0][1], 3)
R["btc_desde_hasta"] = [time.strftime("%Y-%m-%d", time.gmtime(bc[0][0] * 86400)), time.strftime("%Y-%m-%d", time.gmtime(bc[-1][0] * 86400))]


# cuenta con cupo y frenos
def cuenta(fs, riesgo=0.05, inicial=232.0, cupo=3):
    fs = sorted(fs, key=lambda f: f["t"])
    eq = inicial
    abiertas = []                     # (t_fin, R, riesgo_usd)
    dia = None
    eq_dia = eq
    pausa_hasta = -1
    f50 = False
    pico = eq
    dd = 0.0
    ops = 0
    pnl_dia = defaultdict(float)
    curva = []
    quiebra_t = None
    for f in fs:
        t = f["t"] + Q
        # cerrar las que terminaron antes de esta entrada
        for a in sorted([a for a in abiertas if a[0] <= t]):
            eq += a[1] * a[2]
            pnl_dia[a[0] // DIA] += a[1] * a[2]
        abiertas = [a for a in abiertas if a[0] > t]
        pico = max(pico, eq)
        dd = max(dd, 1 - eq / pico)
        curva.append((t, eq))
        if eq < inicial * 0.10:
            quiebra_t = t
            break
        d = t // DIA
        if d != dia:
            dia, eq_dia = d, eq
        if not f50 and eq <= inicial * 0.5:
            f50 = True
            pausa_hasta = t + 24 * 3600_000
        if eq <= eq_dia * 0.85:
            pausa_hasta = max(pausa_hasta, (d + 1) * DIA)
        if t < pausa_hasta or len(abiertas) >= cupo:
            continue
        abiertas.append((f["t_fin"], f["r"], eq * riesgo))
        ops += 1
    for a in sorted(abiertas):
        eq += a[1] * a[2]
    return {"ops": ops, "final_usd": round(eq, 2), "caida_max_pct": round(100 * dd, 1),
            "quiebra": quiebra_t is not None,
            "dias_hasta_quiebra": round((quiebra_t - fs[0]["t"]) / DIA, 1) if quiebra_t else None}


# t_fin = hora de salida simulada de la pierna base (la registra 1B_backtest_agresiva.py).
R["cuenta_v5_historica"] = {f"riesgo_{int(r * 100)}": cuenta(v5, r) for r in (0.05, 0.02)}
R["cuenta_v5_por_anio"] = {a: {f"riesgo_{int(r * 100)}": cuenta([f for f in v5 if f["anio"] == a], r) for r in (0.05, 0.02)}
                           for a in (2023, 2024, 2025, 2026)}


def monte_carlo(fs, riesgo, dias_sim, reps=2000, semilla=11, bloque=1):
    por = defaultdict(list)
    for f in fs:
        por[f["dia"]].append(f)
    ds = sorted(por)
    rnd = random.Random(semilla)
    quiebras = 0
    finales = []
    freno50 = 0
    for _ in range(reps):
        sim = []
        dd = 0
        while dd < dias_sim:
            d0 = ds[rnd.randrange(len(ds))]
            for k in range(bloque):
                for f in por.get(d0 + k, ()):
                    g = dict(f)
                    g["t"] = (dd + k) * DIA + (f["t"] % DIA)
                    g["t_fin"] = g["t"] + (f["t_fin"] - f["t"])
                    sim.append(g)
            dd += bloque
        r = cuenta(sim, riesgo)
        quiebras += r["quiebra"]
        finales.append(r["final_usd"] / 232.0)
        freno50 += r["final_usd"] < 116
    finales.sort()
    return {"dias": dias_sim, "reps": reps, "bloque_dias": bloque, "prob_quiebra_pct": round(100 * quiebras / reps, 1),
            "prob_acabar_bajo_50pct": round(100 * freno50 / reps, 1),
            "final_x_p10": round(finales[int(0.1 * reps)], 3), "final_x_mediana": round(finales[reps // 2], 3),
            "final_x_p90": round(finales[int(0.9 * reps)], 3),
            "prob_acabar_perdiendo_pct": round(100 * sum(1 for x in finales if x < 1) / reps, 1)}


R["monte_carlo_v5"] = {}
for riesgo in (0.05, 0.02):
    for dias in (30, 90, 180, 365):
        for bloque in (1, 5):
            R["monte_carlo_v5"][f"riesgo{int(riesgo * 100)}_{dias}d_bloque{bloque}"] = monte_carlo(v5, riesgo, dias, bloque=bloque)
# si el R medio fuera 0 (cero ventaja tras costes): mismo reparto centrado
m5 = media([f["r"] for f in v5])
v5c = [dict(f, r=f["r"] - m5) for f in v5]
R["monte_carlo_v5_centrado_en_0"] = {f"riesgo5_{d}d": monte_carlo(v5c, 0.05, d) for d in (90, 365)}
json.dump(R, open(sal, "w"), indent=1, default=str)
for k in [x for x in ("v5_universo_hl", "v5_universo_hl_por_anio", "v5_universo_hl_costes", "universo_hl_monedas_media_dia") if x in R]:
    print("==", k, json.dumps(R[k], default=str))
for k in ("sin_filtros", "v5", "v5_por_anio", "v5_costes", "v5_salidas", "v5_controles", "v5_diferencia_vs_aleatoria_previa",
          "cortos_stop2", "cortos_stop2_por_anio", "v5_regimen_ema200", "v5_regimen_vol", "walk_forward",
          "comprar_mantener_universo_x", "btc_x", "btc_desde_hasta", "cuenta_v5_historica", "cuenta_v5_por_anio",
          "monte_carlo_v5", "monte_carlo_v5_centrado_en_0"):
    print("==", k, json.dumps(R[k], default=str))
print("== bandas")
for k, v in R["por_lado_banda_anio"].items():
    print(k, v)
