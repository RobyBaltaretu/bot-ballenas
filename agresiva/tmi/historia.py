"""Pruebas con historia del indicador (velas de 15 min), sin optimizar nada: preset ORIGINAL y reglas fijas.

  A (teórica): el indicador tal cual, con su R y sus hipótesis dentro de la vela, sin costes (lo que pinta TradingView).
  B (ejecutable): la cuenta ficticia del indicador (ejecucion.CuentaTMI) con órdenes en reposo, comisiones,
     deslizamiento, funding, tamaño mínimo y los controles globales de la agresiva. En la historia la vela de ejecución es
     la propia vela de 15 min, recorrida como en la agresiva (alcista o→l→h→c, bajista o→h→l→c).
  C (combinada): B sumada día a día a la cuenta agresiva simulada con su propia lógica (agresiva.historia.simular) en el
     mismo periodo y el mismo universo; cada una con su dinero.

Universo: cada día, las `monedas` de más volumen de los 7 días ANTERIORES (agresiva.historia.universo_por_dia). Los
indicadores corren desde el principio de los datos de cada moneda (la historia les da sus niveles y su escalera); solo
cuentan las señales de la moneda en los días en que está en el universo y a partir de `desde` (calentamiento).

Uso (lee velas ya descargadas, una lista JSON [t, o, h, l, c, volumen_usdt] por moneda):
  python -m agresiva.tmi.historia --datos DIR --universo universo.json [--funding DIR] [--desde 2023-03-01] --salida f.json
"""

import argparse
import calendar
import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

from agresiva.tmi import ejecucion as EJ
from agresiva.tmi import preset as P
from agresiva.tmi.indicador import Indicador

Q = 900_000
DIA = 86_400_000
VENTANA_B = 30
_SNAP = ("sd", "trig", "bLo", "bHi", "bT", "eP", "r1", "tgt", "preLvl")


def _iso(ms):
    return time.strftime("%Y-%m-%d", time.gmtime(ms / 1000))


def correr_a(coin, filas, c_ind=None, decimales=8):
    """Capa A en una moneda. Devuelve {t: (eventos_reducidos, snap)} solo de las velas con eventos, y las operaciones."""
    ind = Indicador(c_ind or P.cfg(), simbolo=coin, decimales=decimales)
    por_t, ops, filas_b = {}, [], {}
    hasta_i = -1
    for i, r in enumerate(filas):
        evs = ind.paso(r[0], r[1], r[2], r[3], r[4])
        if any(e["evento"] == "STOP_ORDER_PLACED" for e in evs):
            hasta_i = i + VENTANA_B          # una orden vive ≤ maxWait velas y la operación ≤ maxHoldMin: 30 velas sobran
        if i <= hasta_i:
            filas_b[r[0]] = r[:5]
        if not evs:
            continue
        red = []
        for e in evs:
            x = {"evento": e["evento"], "t": e["t"]}
            if e["evento"] == "STOP_ORDER_CANCELLED":
                x["paquete"] = {"trade": {"note": e["paquete"]["trade"]["note"]}}
            if "operacion" in e:
                x["operacion"] = e["operacion"]
                ops.append(e["operacion"])
            if e["evento"] == "_DESCARTE":
                x.update(motivo=e["motivo"], lado=e["lado"])
            red.append(x)
        por_t[r[0]] = (red, {k: ind.s[k] for k in _SNAP})
    return coin, por_t, ops, filas_b


def _trabajo(args):
    coin, ruta, c_ind = args
    with open(ruta) as fh:
        filas = json.load(fh)
    return correr_a(coin, filas, c_ind)


def capa_a(datos_dir, coins, c_ind=None, procesos=4):
    trabajos = [(coin, os.path.join(datos_dir, coin + ".json"), c_ind) for coin in coins]
    out = {}
    with ProcessPoolExecutor(procesos) as ex:
        for coin, por_t, ops, filas_b in ex.map(_trabajo, trabajos, chunksize=1):
            out[coin] = (por_t, ops, filas_b)
    return out


def _stats(rs):
    if not rs:
        return {"n": 0}
    n = len(rs)
    m = sum(rs) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in rs) / (n - 1)) if n > 1 else 0.0
    se = sd / math.sqrt(n) if n > 1 else None
    return {"n": n, "r_media": round(m, 4), "r_total": round(sum(rs), 2), "t": round(m / se, 2) if se else None,
            "ic95": [round(m - 1.96 * se, 4), round(m + 1.96 * se, 4)] if se else None,
            "acierto_pct": round(sum(1 for x in rs if x > 0.05) / n * 100, 1),
            "breakeven_pct": round(sum(1 for x in rs if abs(x) <= 0.05) / n * 100, 1),
            "perdidas_pct": round(sum(1 for x in rs if x < -0.05) / n * 100, 1)}


def informe_a(res_a, universo, desde, hasta):
    ops = []
    for coin, (_, oo, _) in res_a.items():
        for o in oo:
            if desde <= o["t_ruptura"] < hasta and coin in universo.get(o["t_ruptura"] // DIA * DIA, ()):
                ops.append(o)
    ops.sort(key=lambda o: o["t_entrada"])
    rs = [o["r"] for o in ops]
    por = lambda clave: {k: _stats([o["r"] for o in ops if clave(o) == k]) for k in sorted({clave(o) for o in ops}, key=str)}
    anios = por(lambda o: _iso(o["t_entrada"])[:4])
    motivos = {}
    for o in ops:
        m = o["motivo"].split(" · ")[0]
        motivos[m] = motivos.get(m, 0) + 1
    return {"operaciones": len(ops), "total": _stats(rs), "por_lado": por(lambda o: "largo" if o["lado"] == 1 else "corto"),
            "por_sesion": por(lambda o: {1: "Asia", 2: "London", 3: "New York", 4: "NYSE", 5: "Power Hour"}.get(o["sesion"])),
            "por_anio": anios, "por_salida": motivos, "parcial_1r": sum(1 for o in ops if o["parcial"]),
            "curva_r": _curva_r(ops)}


def _curva_r(ops):
    acum, out, pico, caida = 0.0, [], 0.0, 0.0
    for o in ops:
        acum += o["r"]
        pico = max(pico, acum)
        caida = max(caida, pico - acum)
        out.append([o["t_salida"], round(acum, 3)])
    paso = max(1, len(out) // 400)
    return {"puntos": out[::paso], "caida_max_r": round(caida, 2)}


def capa_b(res_a, universo, meta, funding, desde, hasta, cb=None):
    """Recorre el tiempo vela a vela con la cuenta del indicador. meta: {coin: {sz_dec, apal_max}}."""
    cb = cb or EJ.cfg_b()
    cuenta = EJ.CuentaTMI(EJ.estado_nuevo(desde, cb["cuenta_inicial_usd"]), cb, max_cerradas=None)
    eventos = {coin: por_t for coin, (por_t, _, _) in res_a.items()}
    velas = {coin: {t: r for t, r in fb.items() if desde - Q <= t < hasta} for coin, (_, _, fb) in res_a.items()}
    tiempos = sorted({t for v in velas.values() for t in v})
    fund = {coin: sorted(f) for coin, f in (funding or {}).items()}
    fpos = {coin: 0 for coin in fund}
    ultimo = {}
    quiebras = []
    contadores_universo = {"senales_fuera_universo": 0}
    for t in tiempos:
        fin = t + Q
        hoy = universo.get(t // DIA * DIA, set())
        activas = set(cuenta.d["abiertas"]) | set(cuenta.d["ordenes"])
        candidatas = sorted(c for c in activas | {c for c in eventos if t in eventos[c]} if t in velas.get(c, {}))
        for coin in candidatas:
            r = velas[coin][t]
            if coin in cuenta.d["abiertas"] and coin in fund:          # funding cobrado en esta vela, a su apertura
                fs, k = fund[coin], fpos[coin]
                while k < len(fs) and fs[k][0] < t:
                    k += 1
                while k < len(fs) and fs[k][0] < fin:
                    if fs[k][0] > cuenta.d["abiertas"][coin]["t_entrada"]:
                        cuenta.funding(coin, r[1], fs[k][1], fs[k][0])
                    k += 1
                fpos[coin] = k
            cuenta.subvela(coin, t, r[1], r[2], r[3], r[4], fin)
            evs, snap = eventos.get(coin, {}).get(t, ([], None))
            if evs:
                arma = any(e["evento"] == "STOP_ORDER_PLACED" for e in evs)
                if arma and (coin not in hoy or t < desde):
                    contadores_universo["senales_fuera_universo"] += 1
                    evs = [e for e in evs if e["evento"] not in ("STOP_ORDER_PLACED", "_DESCARTE")]
                elif coin not in hoy or t < desde:
                    evs = [e for e in evs if e["evento"] != "_DESCARTE"]
                cuenta.cierre_15m(coin, evs, snap or {}, r, fin, meta.get(coin, {"sz_dec": 3, "apal_max": 3}), ultimo)
        for coin in candidatas:
            ultimo[coin] = velas[coin][t][4]
        for coin in list(cuenta.d["abiertas"]):
            if coin in velas and t in velas[coin]:
                ultimo[coin] = velas[coin][t][4]
        evs = cuenta.frenos(fin, ultimo, ultimo)
        if any(e["tipo"] == "tmi_quiebra" for e in evs):
            quiebras.append(fin)                        # como la agresiva: se cuenta la quiebra y se sigue en etapa nueva
            cuenta.reiniciar(fin)
        cuenta.anotar_curva(fin, ultimo, cada_ms=DIA)
    cuenta.d["contadores"].update(contadores_universo)
    return cuenta, quiebras


def informe_b(cuenta, quiebras):
    cer = cuenta.d["cerradas"]
    rs = [f["r"] for f in cer if f["r"] is not None]
    pnl = sum(f["pnl_usd"] for f in cer)
    com = sum(f["comisiones_usd"] for f in cer)
    fun = sum(f["funding_usd"] for f in cer)
    curva = cuenta.d["curva"]
    por_etapa = caidas_por_etapa(cuenta)
    caida = max((e["caida_max_pct"] for e in por_etapa), default=0.0)
    salidas = {}
    for f in cer:
        salidas[f["salida"]] = salidas.get(f["salida"], 0) + 1
    emparejadas = [(f["r"], f["r_indicador"]) for f in cer if f.get("r_indicador") is not None and f["r"] is not None]
    return {"operaciones": len(cer), "total_r": _stats(rs), "pnl_usd": round(pnl, 2), "comisiones_usd": round(com, 2),
            "funding_usd": round(fun, 2), "saldo_final_usd": round(cuenta.d["saldo_usd"], 2),
            "inicial_usd": cuenta.d["inicial_usd"], "caida_max_pct": round(caida, 2), "caida_por_etapa": por_etapa,
            "caida_nota": "la peor caída desde el máximo DENTRO de cada etapa (tras una quiebra la cuenta vuelve al saldo "
                          "inicial y empieza otra); las quiebras van aparte",
            "quiebras": len(quiebras),
            "quiebras_dias": [_iso(q) for q in quiebras], "etapas": cuenta.d.get("etapas", []),
            "dias_por_etapa": [round((e["fin_ms"] - e["inicio_ms"]) / DIA, 1) for e in cuenta.d.get("etapas", [])],
            "estado": cuenta.d["estado"], "contadores": cuenta.d["contadores"], "por_salida": salidas,
            "divergentes": _stats([f["r"] for f in cer if f["divergente"]]),
            "emparejadas": {"n": len(emparejadas),
                            "r_b_media": round(sum(a for a, _ in emparejadas) / len(emparejadas), 4) if emparejadas else None,
                            "r_a_media": round(sum(b for _, b in emparejadas) / len(emparejadas), 4) if emparejadas else None},
            "por_anio": {a: _stats([f["r"] for f in cer if _iso(f["t_entrada"])[:4] == a and f["r"] is not None])
                         for a in sorted({_iso(f["t_entrada"])[:4] for f in cer})},
            "curva": curva[:: max(1, len(curva) // 400)]}


def caidas_por_etapa(cuenta):
    """F2-06 (A1-G-103): caída máxima de la capa B por ETAPA, en % del máximo de esa etapa (≤ 100 %). Antes se medía
    sobre el resultado acumulado de todas las etapas (con reinicios tras quiebra) y salía 182,8 %."""
    d = cuenta.d
    limites = [(e["inicio_ms"], e["fin_ms"]) for e in d.get("etapas", [])]
    limites.append((d.get("etapa_inicio_ms", d.get("creada_ms", 0)), float("inf")))
    out = []
    for k, (ini, fin) in enumerate(limites, 1):
        saldo = pico = float(d["inicial_usd"])
        caida = 0.0
        filas = sorted((f for f in d["cerradas"] if ini <= f["t_salida"] < fin), key=lambda f: f["t_salida"])
        for f in filas:
            saldo += f["pnl_usd"]
            pico = max(pico, saldo)
            caida = max(caida, (pico - saldo) / pico * 100 if pico > 0 else 0.0)
        out.append({"etapa": k, "operaciones": len(filas), "caida_max_pct": round(min(caida, 100.0), 2)})
    return out


def pnl_diario(filas, clave_t, clave_pnl, desde, hasta):
    """{día: $} de las operaciones cerradas cada día (0 los días sin cierres)."""
    out = {d: 0.0 for d in range(desde // DIA * DIA, hasta, DIA)}
    for f in filas:
        t, v = clave_t(f), clave_pnl(f)
        if t is not None and v is not None and desde <= t < hasta:
            out[t // DIA * DIA] = out.get(t // DIA * DIA, 0.0) + v
    return out


def _caida(serie, inicial):
    acum, pico, caida = inicial, inicial, 0.0
    for v in serie:
        acum += v
        pico = max(pico, acum)
        caida = max(caida, pico - acum)
    return round(caida, 2), round(caida / inicial * 100, 2)


def _correlacion(a, b):
    n = len(a)
    if n < 3:
        return None
    ma, mb = sum(a) / n, sum(b) / n
    va = sum((x - ma) ** 2 for x in a)
    vb = sum((x - mb) ** 2 for x in b)
    if va <= 0 or vb <= 0:
        return None
    return round(sum((x - ma) * (y - mb) for x, y in zip(a, b)) / math.sqrt(va * vb), 3)


def capa_c(datos_dir, universo, hl_meta, funding_dir, desde, hasta, cerradas_b, inicial_b):
    """C (combinada): la cuenta agresiva con SUS reglas vigentes (logica.cfg() por defecto, sin cambios) sobre la MISMA
    ventana y el MISMO universo diario, con su propia historia (agresiva.historia.simular), y la cuenta del indicador
    (capa B). Cada una con su dinero; se suman día a día. No mezcla señales ni decisiones: solo resultados."""
    from agresiva import historia as AH
    from agresiva import logica
    from agresiva.motor import tramos_margen
    c = logica.cfg()
    meta = hl_meta[0]
    tramos = tramos_margen(meta)
    hl = {a["name"]: a for a in meta["universe"]}
    uni = {d: v for d, v in universo.items() if desde <= d < hasta}
    coins = sorted({x for v in uni.values() for x in v})
    series, mercado, funding = {}, {}, {}
    for coin in coins:
        ruta = os.path.join(datos_dir, coin + ".json")
        if not os.path.exists(ruta):
            continue
        with open(ruta) as fh:
            filas = json.load(fh)
        vs = [{"t": r[0], "o": r[1], "h": r[2], "l": r[3], "c": r[4], "v": r[5]} for r in filas
              if desde - 2 * DIA <= r[0] and r[0] + Q <= hasta]
        if len(vs) < logica.MIN_VELAS:
            continue
        a = hl.get(coin, {})
        series[coin] = vs
        mercado[coin] = {"sz_dec": int(a.get("szDecimals", 2)), "apal_max": int(a.get("maxLeverage", 3)),
                         "tramos": tramos.get(coin, [])}
        rf = os.path.join(funding_dir, coin + ".json") if funding_dir else None
        if rf and os.path.exists(rf):
            with open(rf) as fh:
                funding[coin] = {int(t) // Q * Q: v for t, v in json.load(fh) if desde - 2 * DIA <= int(t) <= hasta}
    cuenta, quiebras = AH.simular(series, mercado, c, funding=funding, universo=uni)
    cer_ag = cuenta.d["cerradas"]
    dia_ag = pnl_diario(cer_ag, lambda f: (f.get("agresiva") or {}).get("cerrada_ms"),
                        lambda f: (f.get("agresiva") or {}).get("pnl_usd"), desde, hasta)
    dia_b = pnl_diario(cerradas_b, lambda f: f["t_salida"], lambda f: f["pnl_usd"], desde, hasta)
    dias = sorted(dia_ag)
    a = [dia_ag[d] for d in dias]
    b = [dia_b.get(d, 0.0) for d in dias]
    ini_ag = float(c["cuenta_inicial_usd"])
    comb = [x + y for x, y in zip(a, b)]
    return {"desde": _iso(desde), "hasta": _iso(hasta), "dias": len(dias), "monedas": len(series),
            "agresiva": {"operaciones": len(cer_ag), "pnl_usd": round(sum(a), 2), "quiebras": len(quiebras),
                         "caida_max": _caida(a, ini_ag), "inicial_usd": ini_ag,
                         "reglas": c["reglas"], "version_reglas": "logica.CFG_DEFECTO (vigente)"},
            "tmi": {"operaciones": sum(1 for f in cerradas_b if desde <= f["t_salida"] < hasta), "pnl_usd": round(sum(b), 2),
                    "caida_max": _caida(b, inicial_b), "inicial_usd": inicial_b},
            "combinada": {"inicial_usd": ini_ag + inicial_b, "pnl_usd": round(sum(comb), 2),
                          "caida_max": _caida(comb, ini_ag + inicial_b)},
            "correlacion_diaria": _correlacion(a, b),
            "dias_los_dos_pierden": sum(1 for x, y in zip(a, b) if x < 0 and y < 0),
            "dias_con_cierres": {"agresiva": sum(1 for x in a if x), "tmi": sum(1 for y in b if y)},
            "curva": [[d, round(sum(a[: i + 1]), 2), round(sum(b[: i + 1]), 2)] for i, d in enumerate(dias)][:: max(1, len(dias) // 300)],
            "nota": ("Cada cuenta con su dinero y sus reglas; la agresiva se reinicia tras quebrar (como en su historia) y "
                     "la del indicador también. La suma es de resultados en $, no una cartera optimizada.")}


def principal(argv=None):
    ap = argparse.ArgumentParser(description="Historia de The Mathematical Indicator (capas A y B, preset ORIGINAL)")
    ap.add_argument("--datos", required=True)
    ap.add_argument("--universo", required=True)
    ap.add_argument("--funding")
    ap.add_argument("--meta", help="metaAndAssetCtxs de Hyperliquid (JSON) para decimales y apalancamiento máximo")
    ap.add_argument("--desde", default="2023-03-01")
    ap.add_argument("--hasta")
    ap.add_argument("--procesos", type=int, default=4)
    ap.add_argument("--salida", required=True)
    ap.add_argument("--cache-a", help="pickle de la capa A (se crea si no existe; evita recalcularla)")
    ap.add_argument("--c-desde", help="inicio de la capa C (combinada con la agresiva); sin él no se calcula")
    ap.add_argument("--sensibilidad", action="store_true",
                    help="repite B con la orden tras la mecha y con deslizamiento 0,01 % (no optimiza: informa)")
    a = ap.parse_args(argv)
    universo = {int(k): set(v) for k, v in json.load(open(a.universo)).items()}
    desde = calendar.timegm(time.strptime(a.desde, "%Y-%m-%d")) * 1000
    hasta = calendar.timegm(time.strptime(a.hasta, "%Y-%m-%d")) * 1000 if a.hasta else 10 ** 15
    coins = sorted({c for d, v in universo.items() if desde <= d < hasta for c in v}
                   & {f[:-5] for f in os.listdir(a.datos)})
    t0 = time.time()
    if a.cache_a and os.path.exists(a.cache_a):
        import pickle
        with open(a.cache_a, "rb") as fh:
            res_a = pickle.load(fh)
    else:
        res_a = capa_a(a.datos, coins, procesos=a.procesos)
        if a.cache_a:
            import pickle
            with open(a.cache_a, "wb") as fh:
                pickle.dump(res_a, fh)
    print(f"capa A: {len(coins)} monedas en {time.time() - t0:.0f} s", flush=True)
    ia = informe_a(res_a, universo, desde, hasta)
    meta = {}
    if a.meta:
        m = json.load(open(a.meta))
        for x in m[0]["universe"]:
            meta[x["name"]] = {"sz_dec": int(x.get("szDecimals", 0)), "apal_max": int(x.get("maxLeverage", 1))}
    funding = {}
    if a.funding:
        for coin in coins:
            ruta = os.path.join(a.funding, coin + ".json")
            if os.path.exists(ruta):
                funding[coin] = json.load(open(ruta))
    t0 = time.time()
    cuenta, quiebra = capa_b(res_a, universo, meta, funding, desde, hasta)
    ib = informe_b(cuenta, quiebra)
    print(f"capa B en {time.time() - t0:.0f} s", flush=True)
    sens = {}
    if a.sensibilidad:
        for nombre, cambios in (("tras_mecha", {"politica_orden": "tras_mecha"}), ("desliz_0_01", {"desliz_pct": 0.01}),
                                ("tras_mecha_desliz_0_01", {"politica_orden": "tras_mecha", "desliz_pct": 0.01})):
            cu, qb = capa_b(res_a, universo, meta, funding, desde, hasta, EJ.cfg_b(**cambios))
            x = informe_b(cu, qb)
            x.pop("curva", None)
            x.pop("etapas", None)
            sens[nombre] = dict(x, cambios=cambios)
            print("B", nombre, x["total_r"], x["pnl_usd"], "$", flush=True)
    comb = None
    if a.c_desde and a.meta:
        c_desde = calendar.timegm(time.strptime(a.c_desde, "%Y-%m-%d")) * 1000
        c_hasta = min(hasta, max(f["t_salida"] for f in cuenta.d["cerradas"]) // DIA * DIA + DIA) if cuenta.d["cerradas"] else hasta
        t0 = time.time()
        comb = capa_c(a.datos, universo, json.load(open(a.meta)), a.funding, c_desde, c_hasta, cuenta.d["cerradas"],
                      cuenta.d["inicial_usd"])
        print(f"capa C en {time.time() - t0:.0f} s:", {k: comb[k] for k in ("agresiva", "tmi", "combinada", "correlacion_diaria")},
              flush=True)
    out = {"referencia": P.REFERENCIA, "preset": "ORIGINAL", "config_indicador": P.ORIGINAL, "config_ejecucion": EJ.CFG_B,
           "desde": a.desde, "hasta": a.hasta, "monedas": len(coins), "capa_a": ia, "capa_b": ib,
           "cerradas_b": cuenta.d["cerradas"], "senales_b": cuenta.d["contadores"], "sensibilidad_b": sens, "capa_c": comb,
           "ops_a": [o for coin in sorted(res_a) for o in res_a[coin][1]]}
    with open(a.salida, "w") as fh:
        json.dump(out, fh, ensure_ascii=False)
    print("A:", ia["total"])
    print("B:", ib["total_r"], ib["pnl_usd"], "$", "caída", ib["caida_max_pct"], "%")
    return 0


if __name__ == "__main__":
    sys.exit(principal())
