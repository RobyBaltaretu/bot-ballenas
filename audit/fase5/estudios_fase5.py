"""Estudios de la fase 5 de la auditoría (CP-V01, CP-V02 y CP-V05), pedidos por Roberto el 29/11/2026.

Usa los datos EXACTOS de la última versión del laboratorio (datos_lab_versiones/) y SOLO el tramo fuera de muestra
anterior al holdout (menos el embargo): el holdout sellado no se mira ni se gasta. No escribe nada en la carpeta del
bot (ni registros de variantes, ni holdout, ni promociones). Solo informa: no activa ni cambia nada.

  V05 · Ablación de los filtros de entrada de las estrategias activas de 4 h (momentum, ruptura, fuerza), con sus
        parámetros elegidos por walk-forward: régimen de BTC, funding en contra, volatilidad extrema, enfriamiento por
        moneda (persecución: no se puede simular, el laboratorio entra a la apertura siguiente). Para cada filtro, «con
        todo» frente a «con todo menos ese filtro» y lo que ese filtro quita, con IC al 95 %.
  V02 · Cartera de funding como se opera (cartera_funding.py): cada lunes 00:00 UTC, largo en las 2 de funding medio
        de 7 días más bajo y corto en las 2 más altas de las 30 de más volumen, stop 3 volatilidades diarias, hasta el
        lunes siguiente; funding de Hyperliquid cobrado/pagado. Frente a elegir las monedas al azar.
  V01 · Cartera neutral de fuerza: cada lunes, largo en las k monedas más fuertes (subida en ATR en `lookback` velas)
        y corto en las k más débiles, siempre las dos patas. Definición principal fijada de antemano (lookback 42,
        k 2, stop 3 ATR); el resto de combinaciones solo como sensibilidad (no se elige la mejor).

Uso: python estudios_fase5.py <raiz_bot> <salida.json>
"""
import bisect
import json
import math
import os
import random
import statistics as st
import sys
from datetime import datetime, timezone

RAIZ, SALIDA = sys.argv[1], sys.argv[2]
sys.path.insert(0, RAIZ)
os.chdir(RAIZ)
import cartera_funding as cf  # noqa: E402
import configuracion as conf  # noqa: E402
import laboratorio as L  # noqa: E402
import validacion as vd  # noqa: E402
import versiones_datos  # noqa: E402
from senales import funding_contra, puntos_fuerza  # noqa: E402

SEMILLA = 20261129
SEMANA = 7 * 86400

c = conf.validar(dict(conf.DEFECTOS, **json.load(open("config.json", encoding="utf-8"))), entorno={})
lab = c["laboratorio"]
L.configurar_globales(c)
fees = (c["comisiones"]["taker_pct"] / 100, c["comisiones"]["maker_pct"] / 100)
ruta = sorted(f for f in os.listdir("datos_lab_versiones") if f.endswith(".json.gz"))[-1]
d, fin_ms = versiones_datos.cargar(os.path.join("datos_lab_versiones", ruta))
iv = "4h"
ms = d["mercados"][iv]
por_moneda = {m.moneda: m for m in ms}
fu = d["filtro_universo"][iv]
btc = d["btc"][iv]
t0, t1 = min(m.ctx.t[0] for m in ms), max(m.ctx.t[-1] for m in ms)
part = vd.particionar(t0, t1, lab["pliegues"], lab["fraccion_holdout"])
inicio_pruebas = part["pliegues"][0][0]
embargo = lab["embargo_barras"] * 240 * 60
fin_oos = part["holdout"][0] - embargo
dia = lambda ts: datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%d")
print("datos", ruta, versiones_datos.hash_de(d), "· fuera de muestra", dia(inicio_pruebas), "→", dia(fin_oos), flush=True)


def ic_media(xs, n=2000, semilla=SEMILLA):
    if len(xs) < 2:
        return None
    rnd = random.Random(semilla)
    medias = sorted(st.mean(rnd.choices(xs, k=len(xs))) for _ in range(n))
    return [round(medias[int(0.025 * n)], 4), round(medias[int(0.975 * n) - 1], 4)]


def resumen(ts, clave="r"):
    xs = [t[clave] for t in ts]
    if not xs:
        return {"n": 0}
    m = st.mean(xs)
    sd = st.stdev(xs) if len(xs) > 1 else 0.0
    return {"n": len(xs), "r_medio": round(m, 4), "t": round(m / (sd / math.sqrt(len(xs))), 2) if sd else None,
            "ic95": ic_media(xs), "ganan_pct": round(100 * sum(x > 0 for x in xs) / len(xs), 1),
            "r_total": round(sum(xs), 2), "dias": len({dia(t["t"]) for t in ts}) if ts and "t" in ts[0] else None}


# ====================================================================== V05 · ablación de filtros
def v05():
    mods = ["momentum", "ruptura", "fuerza"]
    simulados = L.simular_todos(mods, ms, c, fees, False, inicio_pruebas, fu, 1)
    todos = []
    elegidos = {}
    for k in mods:
        _, combos = simulados[k]
        params, oos, _holdout, _el, _fin = L.walk_forward(combos, part, embargo)   # el holdout NO se usa
        elegidos[k] = params
        todos += [dict(t, modulo=k) for t in oos if t["t"] < fin_oos and (t.get("cierre_ts") or 0) <= fin_oos]
    alcista = L.alcista_btc(btc)
    fmax = c["filtros_entrada"]["funding_max_en_contra_pct"]
    vmax = c["riesgo"].get("volatilidad_extrema_atr", 4)
    enfr = c["enfriamiento_min"] * 60
    cierres = {}
    for t in todos:
        cierres.setdefault(t["moneda"], []).append(t["cierre_ts"])
    for v in cierres.values():
        v.sort()
    for t in todos:
        m, sg = por_moneda[t["moneda"]], (1 if t["lado"] == "L" else -1)
        a = alcista(t["t"])
        fc = funding_contra(sg, m.funding, t["t"]) if m.funding else None
        i = m.idx_t.get(t["t"], 0) - 1
        rango = (m.ctx.h[i] - m.ctx.l[i]) / m.ctx.atr[i] if i > 0 and m.ctx.atr[i] else 0.0
        cs = cierres[t["moneda"]]
        p = bisect.bisect_right(cs, t["t"]) - 1
        t["bloquea"] = {
            "regimen_btc": a is None or (sg == 1) != bool(a),
            "funding_en_contra": (fc or 0.0) > fmax,
            "volatilidad_extrema": rango > vmax,
            "enfriamiento": p >= 0 and t["t"] - cs[p] < enfr,
        }
    filtros = list(todos[0]["bloquea"]) if todos else []
    pasa = lambda t, salvo=None: not any(v for k, v in t["bloquea"].items() if k != salvo)
    con_todo = [t for t in todos if pasa(t)]
    out = {"parametros_walk_forward": elegidos, "sin_filtros": resumen(todos), "con_todos": resumen(con_todo),
           "nota_persecucion": "no se puede simular: el laboratorio entra a la apertura de la vela siguiente a la señal",
           "nota_volatilidad": f"aproximación: rango de la vela de 4 h de la señal > {vmax} ATR (el bot mira la última "
                               "vela de 1 h)", "filtros": {}, "por_modulo": {}}
    for f in filtros:
        sin_f = [t for t in todos if pasa(t, f)]
        quita = [t for t in sin_f if t["bloquea"][f]]
        out["filtros"][f] = {"con_todo_menos_este": resumen(sin_f), "lo_que_quita": resumen(quita),
                             "lectura": lectura(quita)}
    for k in mods:
        tk = [t for t in todos if t["modulo"] == k]
        out["por_modulo"][k] = {"sin_filtros": resumen(tk), "con_todos": resumen([t for t in tk if pasa(t)]),
                                "lo_que_quita": {f: resumen([t for t in tk if pasa(t, f) and t["bloquea"][f]])
                                                 for f in filtros}}
    return out


def lectura(quita):
    r = resumen(quita)
    if r["n"] < 30:
        return "pocos casos (< 30): no concluyente"
    lo, hi = r["ic95"]
    if hi < 0:
        return "acierta: lo que quita pierde (IC < 0)"
    if lo > 0:
        return "se equivoca: lo que quita gana (IC > 0)"
    return "neutro: lo que quita no se distingue de 0"


# ====================================================================== carteras semanales (V01 y V02)
def lunes():
    s = cf.inicio_semana(inicio_pruebas) + SEMANA
    while s + SEMANA <= fin_oos:
        yield s
        s += SEMANA


def universo(s):
    """Monedas elegibles el lunes s: en el universo del laboratorio y con velas cerradas justo antes."""
    filas = []
    for m in ms:
        j = bisect.bisect_left(m.ctx.t, s)
        if j < 200 or j >= len(m.ctx.t) - 1 or m.ctx.t[j] - s > 4 * 3600 or not fu(m.moneda, s):
            continue
        vol24 = sum(float(x.get("v") or 0) * float(x["c"]) for x in m.ctx.v[j - 6:j])
        filas.append((m, j, vol24))
    return filas


def pata(m, j, lado, sl_pct, salida, barras):
    sl_pct = max(L.SL_MIN_PCT, min(L.SL_MAX_PCT, sl_pct))
    res = L.simular_entrada(m, j, lado, sl_pct, salida, barras, fees)
    if res is None or res[1].cierre_ts > fin_oos:
        return None
    r, sim, _, _ = res
    return {"t": m.ctx.t[j], "moneda": m.moneda, "lado": lado, "r": round(r, 4), "salida": sim.motivo,
            "funding_r": round(sim.funding_r, 4), "sl_pct": round(sl_pct, 3)}


def resumen_cartera(semanas):
    """semanas = [{"t": lunes, "patas": [...]}]: R por semana = suma de las patas (mismo riesgo cada una)."""
    sem = [{"t": s["t"], "r": sum(p["r"] for p in s["patas"])} for s in semanas if s["patas"]]
    patas = [p for s in semanas for p in s["patas"]]
    curva, pico, caida = 0.0, 0.0, 0.0
    for x in sem:
        curva += x["r"]
        pico = max(pico, curva)
        caida = max(caida, pico - curva)
    return {"semanas": resumen(sem), "patas": resumen(patas), "largos": resumen([p for p in patas if p["lado"] == "L"]),
            "cortos": resumen([p for p in patas if p["lado"] == "S"]), "caida_max_r": round(caida, 2),
            "funding_r_total": round(-sum(p["funding_r"] for p in patas), 2)}


def azar(elegibles_por_semana, k, stop_fn, salida, barras, reps=200):
    """Mismas semanas, mismo número de patas y misma regla de stop, con monedas al azar. Devuelve R total por réplica."""
    rnd = random.Random(SEMILLA)
    totales = []
    for _ in range(reps):
        tot = 0.0
        for filas in elegibles_por_semana:
            if len(filas) < 2 * k:
                continue
            elegidas = rnd.sample(filas, 2 * k)
            for n, fila in enumerate(elegidas):
                p = pata(fila[0], fila[1], "L" if n < k else "S", stop_fn(fila), salida, barras)
                tot += p["r"] if p else 0.0
        totales.append(tot)
    return totales


def comparar_azar(total, totales):
    return {"r_total_estrategia": round(total, 2), "r_total_azar_medio": round(st.mean(totales), 2),
            "azar_p5_p95": [round(sorted(totales)[int(0.05 * len(totales))], 2),
                            round(sorted(totales)[int(0.95 * len(totales)) - 1], 2)],
            "fraccion_azar_mejor_o_igual": round(sum(x >= total for x in totales) / len(totales), 3)}


def v02():
    salida = dict(c["salida"], **cf.SALIDA)
    barras = 42
    mult = c["cartera_funding"].get("stop_vol_diarias", 3.0)
    variantes = {"como_se_opera_2_por_lado": 2, "tercio_entero": 99}
    out, elegibles = {}, []
    for nombre, k in variantes.items():
        semanas = []
        for s in lunes():
            filas, idx = [], {}
            for m, j, vol in universo(s):
                f = cf.fila(m.moneda, vol, m.funding, m.ctx.c[:j], s)
                if f:
                    filas.append(f)
                    idx[m.moneda] = (m, j, f)
            largos, cortos, _n = cf.seleccionar(filas, k, c["cartera_funding"].get("universo_max", 30))
            if k == 2:
                top = sorted(filas, key=lambda x: -x["volumen"])[:c["cartera_funding"].get("universo_max", 30)]
                elegibles.append([(idx[f["moneda"]][0], idx[f["moneda"]][1], f["vol"]) for f in top])
            n = min(len(largos), len(cortos))
            patas = []
            for lado, lista in (("L", largos[:n]), ("S", cortos[:n])):
                for f in lista:
                    m, j, _ = idx[f["moneda"]]
                    p = pata(m, j, lado, cf.stop_pct(f["vol"], mult, L.SL_MIN_PCT, L.SL_MAX_PCT), salida, barras)
                    if p:
                        patas.append(p)
            semanas.append({"t": s, "patas": patas})
        out[nombre] = resumen_cartera(semanas)
    total = out["como_se_opera_2_por_lado"]["semanas"].get("r_total", 0.0)
    out["frente_al_azar"] = comparar_azar(total, azar(elegibles, 2, lambda f: f[2] * mult, salida, barras))
    return out


def v01():
    salida = dict(c["salida"], **{"parcial_activo": False, "tp1_r": 98, "tp_final_r": 99, "trailing_r": 99,
                                  "breakeven_tras_r": 99, "sin_objetivo": True})
    barras, sl_atr = 42, 3.0
    out, elegibles = {"principal": "lookback 42 · k 2 · stop 3 ATR (fijada antes de mirar)", "variantes": {}}, []
    stop_de = lambda m, j: sl_atr * m.ctx.atr[j - 1] / m.ctx.c[j - 1] * 100
    for lookback in (42, 84, 180):
        for k in (1, 2, 3):
            semanas = []
            for s in lunes():
                filas = []
                for m, j, _vol in universo(s):
                    pf = puntos_fuerza(m.ctx, j - 1, lookback)
                    if pf is not None and m.ctx.atr[j - 1]:
                        filas.append((pf, m.moneda, m, j))
                if (lookback, k) == (42, 2):
                    elegibles.append([(m, j, None) for _, _, m, j in filas])
                if len(filas) < max(6, 2 * k):
                    semanas.append({"t": s, "patas": []})
                    continue
                filas.sort(key=lambda x: (-x[0], x[1]))
                patas = []
                for lado, lista in (("L", filas[:k]), ("S", filas[::-1][:k])):
                    for _, _, m, j in lista:
                        p = pata(m, j, lado, stop_de(m, j), salida, barras)
                        if p:
                            patas.append(p)
                semanas.append({"t": s, "patas": patas})
            out["variantes"][f"lookback {lookback} · k {k}"] = resumen_cartera(semanas)
    total = out["variantes"]["lookback 42 · k 2"]["semanas"].get("r_total", 0.0)
    out["frente_al_azar"] = comparar_azar(total, azar(elegibles, 2, lambda f: stop_de(f[0], f[1]), salida, barras))
    return out


resultado = {"datos": ruta, "fuera_de_muestra": [dia(inicio_pruebas), dia(fin_oos)],
             "holdout": "no usado (sellado)", "semilla": SEMILLA}
for nombre, fn in (("V02_cartera_funding", v02), ("V01_fuerza_neutral", v01), ("V05_ablacion", v05)):
    print("==", nombre, flush=True)
    resultado[nombre] = fn()
    json.dump(resultado, open(SALIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    print(json.dumps(resultado[nombre], ensure_ascii=False, default=str)[:3000], flush=True)
print("terminado", flush=True)
