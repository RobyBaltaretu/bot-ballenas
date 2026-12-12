"""Evaluador común de la liga (P13): esquema único de propuestas, métricas y condiciones de cada puerta. SOLO calcula.

Todas las participantes se reducen al MISMO esquema de propuesta (ver PROPUESTA) con el mismo convenio de R
(1 R = distancia al stop), el mismo modelo de costes (modelo_costes vía las sombras y el simulado) y la misma regla de
antigüedad de datos. Una propuesta «hipotetica» es una sombra (resultado modelado, nunca dinero); una «simulada» es una
operación de la cuenta simulada (dinero ficticio, del ledger). Se informan por separado y nunca se suman en USD.

Toda cifra se reconstruye OFFLINE desde aprendizaje.json (sombras), el ledger y los registros propios de la agresiva y
del carry: mismos datos -> mismo resultado (bootstrap con semilla fija).
"""
import math
import time
from datetime import datetime, timezone

import referencias as rf
import validacion as vd

PROPUESTA = ("id", "participante", "version", "experimento", "tipo", "ts_info", "ts_senal", "ts_entrada", "cierre_ts",
             "moneda", "lado", "regimen", "entrada_teorica", "entrada_ejecutable", "sl_pct", "salida",
             "comisiones_r", "deslizamiento_r", "funding_r", "adicionales_r", "r_bruto", "r_neto", "pnl_hipotetico_r",
             "pnl_simulado_usd", "benchmark", "motivo", "calidad", "edad_datos_s", "costes_completos", "lookahead",
             "aceptada_por")


def _fecha(ts):
    return datetime.fromtimestamp(ts, timezone.utc).date().isoformat()


# ------------------------------------------------------------------ adaptadores -> esquema común
def desde_sombra(r, op=None, max_edad_s=900):
    """Registro de aprendizaje.json (tipo sombra/shadow o real) -> propuesta. op: operación del ledger (si era real)."""
    lg = r.get("liga") or {}
    c = r.get("liga_costes") or {}
    simulada = r.get("tipo") == "real"
    r_base = r.get("resultado_r")
    if simulada:
        ok_op = bool(op) and op.get("contabilidad") != "incompleta" and op.get("r_neto") is not None
        r_neto = op.get("r_neto") if ok_op else None
        r_bruto = op.get("r_bruto") if ok_op else None
        rr = (op or {}).get("riesgo_inicial_usd") or None
        com = (op.get("comisiones") / rr) if ok_op and rr else None
        fun = (-(op.get("funding_total") or 0) / rr) if ok_op and rr else None
        des = 0.0 if ok_op else None             # en el simulado el deslizamiento ya está en los fills
        completos = ok_op and rr is not None
        pnl_usd = op.get("pnl_neto") if ok_op else None
    else:
        com, des, fun = c.get("comisiones_r"), c.get("deslizamiento_r"), c.get("funding_r")
        completos = r_base is not None and None not in (com, des, fun)
        r_neto = None if r_base is None else round(r_base - (fun or 0.0), 6)
        r_bruto = None if r_base is None or com is None or des is None else round(r_base + com + des, 6)
        pnl_usd = None
    ts_info, ts_senal, ts_ent = lg.get("ts_info"), lg.get("ts_senal"), r.get("ts")
    lookahead = None
    if ts_info is not None and ts_senal is not None and ts_ent is not None:
        lookahead = not (ts_info <= ts_senal + 1 and ts_senal <= ts_ent + 1)
    edad = lg.get("edad_datos_s")
    fresca = edad is not None and edad <= max_edad_s
    calidad = "buena" if (fresca and r.get("muestreo", "ohlc_1h") in ("ohlc_1h", None) or simulada and fresca) \
        else ("desconocida" if edad is None else "pobre")
    return {
        "id": r.get("id"), "participante": r.get("modulo"), "version": lg.get("version"), "trade_id": r.get("trade_id"),
        "experimento": lg.get("experimento"), "tipo": "simulada" if simulada else "hipotetica",
        "ts_info": ts_info, "ts_senal": ts_senal, "ts_entrada": ts_ent, "cierre_ts": r.get("cierre_ts"),
        "moneda": r.get("moneda"), "lado": r.get("lado"),
        "regimen": (r.get("rasgos") or {}).get("btc_alcista"),
        "entrada_teorica": lg.get("entrada_teorica"), "entrada_ejecutable": r.get("entrada"),
        "sl_pct": r.get("sl_pct"), "salida": r.get("cierre"),
        "comisiones_r": com, "deslizamiento_r": des, "funding_r": fun, "adicionales_r": c.get("adicionales_r", 0.0),
        "r_bruto": r_bruto, "r_neto": r_neto, "pnl_hipotetico_r": None if simulada else r_neto,
        "pnl_simulado_usd": pnl_usd, "benchmark": None,
        "motivo": "; ".join(r.get("motivos_descarte") or []) or ("operada en simulado" if simulada else None),
        "calidad": calidad, "edad_datos_s": edad, "costes_completos": bool(completos), "lookahead": lookahead,
        "aceptada_por": {"cerebro": (r.get("cerebro") or {}).get("abrir"),
                         "cerebro_prediccion": (r.get("cerebro") or {}).get("prediccion"),
                         "cerebro_abstencion": (r.get("cerebro") or {}).get("abstencion"),
                         "exploracion_amplia": bool(r.get("exploracion_amplia"))},
    }


def desde_agresiva(ev, pierna="agresiva"):
    """Evento «senal_cerrada» de registro/agresiva.jsonl -> propuesta (cuenta simulada INDEPENDIENTE)."""
    p = ev.get(pierna) or {}
    if not p:
        return None
    ts_ent = (ev.get("abierta_ms") or 0) / 1000 or None
    cierre = (p.get("cerrada_ms") or 0) / 1000 or None
    r_neto = p.get("r")
    rr = None
    if p.get("pnl_usd") is not None and r_neto:
        rr = p["pnl_usd"] / r_neto if r_neto else None
    com = (p.get("comisiones_usd") / abs(rr)) if rr and p.get("comisiones_usd") is not None else None
    fun = (-(p.get("funding_usd") or 0) / abs(rr)) if rr else None
    r_bruto = None if r_neto is None or com is None or fun is None else round(r_neto + com + fun, 6)
    return {
        "id": ev.get("id"), "participante": "agresiva" if pierna == "agresiva" else "agresiva_gemela",
        "version": ev.get("_version"), "experimento": "agresiva", "tipo": "simulada",
        "ts_info": ts_ent, "ts_senal": ts_ent, "ts_entrada": ts_ent, "cierre_ts": cierre,
        "moneda": ev.get("coin"), "lado": "L" if ev.get("lado") == 1 else "S", "regimen": None,
        "entrada_teorica": ev.get("precio_senal"), "entrada_ejecutable": p.get("entrada"), "sl_pct": ev.get("stop_pct"),
        "salida": p.get("salida"), "comisiones_r": com, "deslizamiento_r": 0.0 if com is not None else None,
        "funding_r": fun, "adicionales_r": 0.0, "r_bruto": r_bruto, "r_neto": r_neto, "pnl_hipotetico_r": None,
        "pnl_simulado_usd": p.get("pnl_usd"), "benchmark": None, "motivo": ev.get("regla"),
        "calidad": "buena", "edad_datos_s": None, "costes_completos": com is not None, "lookahead": False,
        "aceptada_por": {}}


# ------------------------------------------------------------------ métricas
def _media(xs):
    return sum(xs) / len(xs) if xs else None


UNIDAD_IC = "día UTC de entrada"


def _ic(xs, dias, nivel, iteraciones=2000):
    """F2-03 (A1-Q-014): IC de la media por bloques de DÍAS (validacion.ic_por_bloques), no remuestreando operaciones
    una a una: las del mismo cierre y lado entran o salen juntas. Sigue devolviendo [inferior, superior] (o None)."""
    r = vd.ic_por_bloques(xs, dias, nivel=nivel, iteraciones=iteraciones)
    if not r or r["inferior"] is None:
        return None
    return [r["inferior"], r["superior"]]


def _subperiodos(cerradas, k):
    """Parte la muestra en k tramos CONSECUTIVOS de igual número de operaciones (orden temporal). R medio de cada uno."""
    if len(cerradas) < k:
        return []
    tam = len(cerradas) / k
    out = []
    for i in range(k):
        g = cerradas[int(round(i * tam)):int(round((i + 1) * tam))]
        out.append(round(_media([p["r_neto"] for p in g]), 4) if g else None)
    return out


def _por(cerradas, clave):
    g = {}
    for p in cerradas:
        k = str(p.get(clave)) if p.get(clave) is not None else "desconocido"
        g.setdefault(k, []).append(p["r_neto"])
    return {k: {"n": len(v), "r_medio": round(_media(v), 4), "r_total": round(sum(v), 4)} for k, v in sorted(g.items())}


def metricas(propuestas, ahora, nivel_confianza=0.90, n_variantes=1, desde_ts=None, referencia=None, max_edad_s=900):
    """Todas las cifras de la liga de UNA muestra (propuestas de una versión, ya filtradas). referencia:
    función(propuesta) -> R de la referencia en esa misma propuesta (emparejado); None = «no operar» (0 R)."""
    todas = sorted(propuestas, key=lambda p: p.get("ts_entrada") or 0)
    cerradas = [p for p in todas if p.get("r_neto") is not None and p.get("cierre_ts") is not None]
    abiertas = sum(1 for p in todas if p.get("cierre_ts") is None)
    xs = [p["r_neto"] for p in cerradas]
    brutos = [p["r_bruto"] for p in cerradas if p.get("r_bruto") is not None]
    ts = [p["ts_entrada"] for p in cerradas if p.get("ts_entrada")]
    inicio = desde_ts if desde_ts is not None else (min(ts) if ts else None)
    dias_nat = round((ahora - inicio) / 86400, 2) if inicio else 0.0
    fechas = sorted({_fecha(t) for t in ts})
    n_ef = vd.n_efectivo([{"entrada_ts": t, "t": t} for t in ts]) if ts else 0
    ganadoras = [x for x in xs if x > 0]
    perdedoras = [x for x in xs if x < 0]
    costes_r = [(p.get("comisiones_r") or 0) + (p.get("deslizamiento_r") or 0) + (p.get("funding_r") or 0)
                + (p.get("adicionales_r") or 0) for p in cerradas]
    bruto_total = sum(brutos) if brutos else None
    ordenadas = sorted(xs, reverse=True)
    total = sum(xs)
    mejores = {k: round(sum(ordenadas[:k]), 4) for k in (1, 2, 5)} if xs else {}
    top5_frac = (sum(max(0.0, x) for x in ordenadas[:5]) / total) if total > 0 else None
    refs = [referencia(p) if referencia else 0.0 for p in cerradas]
    dias_x = [vd.dia_utc(p.get("ts_entrada") or p.get("cierre_ts")) for p in cerradas]
    difs, dias_d = [], []
    for x, r, d in zip(xs, refs, dias_x):
        if r is not None:
            difs.append(x - r)
            dias_d.append(d)
    conc = rf.concentracion([{"r_neto": p["r_neto"], "lado": p.get("lado"), "moneda": p.get("moneda"),
                              "estrategia": p.get("participante"), "regimen_btc_alcista": p.get("regimen"),
                              "cerrada_ts": p.get("cierre_ts")} for p in cerradas]) if cerradas else None
    # F2-03 (A1-Q-011): el mismo DSR que el laboratorio (R sumado por día, N = familias).
    dsr = vd.dsr_por_dias([(p.get("ts_entrada") or p.get("cierre_ts"), p["r_neto"]) for p in cerradas],
                          max(1, int(n_variantes or 1))) if len(xs) >= 3 else None
    dsr = dsr.get("dsr") if isinstance(dsr, dict) else dsr
    buenas = sum(1 for p in todas if p.get("calidad") == "buena")
    return {
        "n_propuestas": len(todas), "n_cerradas": len(cerradas), "n_abiertas": abiertas,
        "n_hipoteticas": sum(1 for p in cerradas if p["tipo"] == "hipotetica"),
        "n_simuladas": sum(1 for p in cerradas if p["tipo"] == "simulada"),
        "dias_naturales": dias_nat, "dias_efectivos": len(fechas), "n_efectivo": n_ef,
        "r_bruto_medio": round(_media(brutos), 4) if brutos else None,
        "r_neto_medio": round(_media(xs), 4) if xs else None,
        "nivel_confianza": nivel_confianza, "ic_r_neto": _ic(xs, dias_x, nivel_confianza),
        "ic_unidad": UNIDAD_IC, "ic_dias": len({d for d in dias_x if d is not None}),
        "pnl_hipotetico_r": round(sum(p["r_neto"] for p in cerradas if p["tipo"] == "hipotetica"), 4),
        "pnl_simulado_usd": round(sum(p.get("pnl_simulado_usd") or 0 for p in cerradas if p["tipo"] == "simulada"), 2),
        "caida_max_r": rf.caida_maxima(xs) if xs else 0.0,
        "beneficio_bruto_r": round(bruto_total, 4) if bruto_total is not None else None,
        "costes_r": round(sum(costes_r), 4),
        "costes_sobre_bruto": round(sum(costes_r) / bruto_total, 4) if bruto_total and bruto_total > 0 else None,
        "uplift_medio": round(_media(difs), 4) if difs else None,
        "ic_uplift": _ic(difs, dias_d, nivel_confianza),
        "acierto_pct": round(len(ganadoras) / len(xs) * 100, 1) if xs else None,
        "payoff": round(_media(ganadoras) / abs(_media(perdedoras)), 3) if ganadoras and perdedoras else None,
        "subperiodos_r": _subperiodos(cerradas, 3), "por_mes": por_mes(cerradas),
        "por_activo": _por(cerradas, "moneda"), "por_regimen": _por(cerradas, "regimen"), "por_lado": _por(cerradas, "lado"),
        "mejores": mejores, "total_sin_mejores": (conc or {}).get("total_sin_mejores"),
        "top5_frac_beneficio": round(top5_frac, 4) if top5_frac is not None else None,
        "concentracion_herfindahl": (conc or {}).get("herfindahl"),
        "dsr": round(dsr, 4) if isinstance(dsr, (int, float)) and not math.isnan(dsr) else None,
        "pbo": None, "pbo_nota": "no procede: sin serie de variantes de esta versión en vivo",
        "n_variantes": int(n_variantes or 1),
        "calidad_datos": round(buenas / len(todas), 4) if todas else None,
        "costes_completos": all(p.get("costes_completos") for p in cerradas) if cerradas else False,
        "lookahead": any(p.get("lookahead") is True for p in todas),
        "sin_resultado": len(todas) - len(cerradas) - abiertas,
        "desde": inicio, "hasta": ahora,
    }


# ------------------------------------------------------------------ condiciones de una puerta
def _cond(cid, texto, obligatoria, umbral, observado, cumple, falta=None):
    return {"id": cid, "condicion": texto, "obligatoria": obligatoria, "umbral": umbral, "observado": observado,
            "cumple": bool(cumple), "falta": falta}


def condiciones(m, puerta, extra=None):
    """Lista de condiciones (obligatorias e informativas) de una puerta con su valor observado y lo que falta.
    extra: {promocionable, motivo_no_promocionable, discrepancia_contable, preregistro}. (A-15: la condición
    «congelada» se quitó: siempre se cumplía; la congelación la garantiza el versionado, que cambia de versión si cambia
    cualquier cosa material.)"""
    extra = extra or {}
    p = puerta
    out = []
    if "min_ops" in p:
        n = m["n_cerradas"]
        out.append(_cond("muestra", f"≥ {p['min_ops']} operaciones cerradas", True, p["min_ops"], n,
                         n >= p["min_ops"], max(0, p["min_ops"] - n)))
    if "min_dias_naturales" in p:
        d = m["dias_naturales"]
        out.append(_cond("dias", f"≥ {p['min_dias_naturales']} días naturales", True, p["min_dias_naturales"], d,
                         d >= p["min_dias_naturales"], round(max(0.0, p["min_dias_naturales"] - d), 1)))
    if "min_n_efectivo" in p:
        n = m["n_efectivo"]
        out.append(_cond("n_efectivo", f"n efectivo ≥ {p['min_n_efectivo']} (días independientes)", True,
                         p["min_n_efectivo"], n, n >= p["min_n_efectivo"], max(0, p["min_n_efectivo"] - n)))
    if "r_neto_min" in p:
        r = m["r_neto_medio"]
        estricto = p.get("r_neto_estricto")
        ok = r is not None and (r > p["r_neto_min"] if estricto else r >= p["r_neto_min"])
        out.append(_cond("r_neto", f"R medio neto {'>' if estricto else '≥'} {p['r_neto_min']:+.2f} R", True,
                         p["r_neto_min"], r, ok))
    if "ic_inferior_min" in p:
        ic = m["ic_r_neto"]
        out.append(_cond("ic", f"extremo inferior del IC{int(m['nivel_confianza'] * 100)} > {p['ic_inferior_min']:g}",
                         True, p["ic_inferior_min"], ic, bool(ic) and ic[0] > p["ic_inferior_min"]))
    if "uplift_min" in p:
        u = m["uplift_medio"]
        out.append(_cond("uplift", f"uplift neto frente a la referencia > {p['uplift_min']:g} R", True, p["uplift_min"],
                         u, u is not None and u > p["uplift_min"]))
    if "uplift_ic" in p:
        ic = m["ic_uplift"]
        if p["uplift_ic"] == "favorable":
            ok, txt = bool(ic) and ic[0] > 0, "IC del uplift entero por encima de 0"
        else:
            ok, txt = bool(ic) and ic[1] > 0, "IC del uplift no claramente negativo (extremo superior > 0)"
        out.append(_cond("uplift_ic", txt, True, p["uplift_ic"], ic, ok))
    if "subperiodos" in p:
        sp = m["subperiodos_r"]
        pos = sum(1 for x in sp if x is not None and x > 0)
        out.append(_cond("estabilidad", f"≥ {p['subperiodos_positivos_min']} de {p['subperiodos']} subperiodos positivos",
                         True, p["subperiodos_positivos_min"], sp, len(sp) == p["subperiodos"]
                         and pos >= p["subperiodos_positivos_min"]))
    if "meses_positivos_min_frac" in p:
        meses = (m.get("por_mes") or {})
        pos = sum(1 for v in meses.values() if v["r_total"] > 0)
        frac = pos / len(meses) if meses else 0.0
        out.append(_cond("estabilidad_mensual", f"≥ {int(p['meses_positivos_min_frac'] * 100)} % de meses positivos",
                         True, p["meses_positivos_min_frac"], round(frac, 3), len(meses) >= 2
                         and frac >= p["meses_positivos_min_frac"]))
    out.append(_cond("lookahead", "ninguna propuesta con información posterior a la señal (lookahead)", True, False,
                     m["lookahead"], not m["lookahead"]))
    dis = extra.get("discrepancia_contable")
    out.append(_cond("contabilidad", "ninguna discrepancia contable ni contaminación de la cuenta principal", True,
                     False, dis or False, not dis))
    if "calidad_datos_min" in p:
        q = m["calidad_datos"]
        out.append(_cond("calidad", f"≥ {int(p['calidad_datos_min'] * 100)} % de propuestas con datos frescos", True,
                         p["calidad_datos_min"], q, q is not None and q >= p["calidad_datos_min"]))
    if p.get("costes_completos"):
        out.append(_cond("costes", "costes completos (comisiones, deslizamiento y funding)", True, True,
                         m["costes_completos"], m["costes_completos"]))
    if "costes_max_frac_bruto" in p:
        c = m["costes_sobre_bruto"]
        out.append(_cond("costes_razonables", f"costes ≤ {int(p['costes_max_frac_bruto'] * 100)} % del beneficio bruto",
                         True, p["costes_max_frac_bruto"], c, c is not None and c <= p["costes_max_frac_bruto"]))
    if "top5_max_frac" in p:
        t = m["top5_frac_beneficio"]
        out.append(_cond("concentracion", f"las 5 mejores explican ≤ {int(p['top5_max_frac'] * 100)} % del beneficio",
                         True, p["top5_max_frac"], t, t is not None and t <= p["top5_max_frac"]))
    if "caida_max_r" in p:
        out.append(_cond("caida", f"caída máxima < {p['caida_max_r']:g} R (prerregistrada)", True, p["caida_max_r"],
                         m["caida_max_r"], m["caida_max_r"] < p["caida_max_r"]))
    if "caida_max_pct" in p:
        c = m.get("caida_max_pct")
        out.append(_cond("caida", f"caída máxima de la cuenta < {p['caida_max_pct']:g} %", True, p["caida_max_pct"], c,
                         c is not None and c < p["caida_max_pct"]))
    if "dsr_min" in p:
        varias = m["n_variantes"] > 1
        out.append(_cond("dsr", f"DSR ≥ {p['dsr_min']} con {m['n_variantes']} variantes probadas", varias, p["dsr_min"],
                         m["dsr"], (m["dsr"] is not None and m["dsr"] >= p["dsr_min"]) if varias else True))
    if "pbo_max" in p:
        out.append(_cond("pbo", f"PBO ≤ {p['pbo_max']} (cuando procede)", m["pbo"] is not None, p["pbo_max"],
                         m["pbo"] if m["pbo"] is not None else m["pbo_nota"],
                         m["pbo"] is None or m["pbo"] <= p["pbo_max"]))
    out.append(_cond("prerregistro", "versión con prerregistro (política congelada al nacer)", True, True,
                     bool(extra.get("preregistro")), bool(extra.get("preregistro"))))
    prom = extra.get("promocionable", True)
    out.append(_cond("politica", "la política permite promocionarla", True, True,
                     prom if prom else extra.get("motivo_no_promocionable"), prom))
    return out


def supera(conds):
    return all(c["cumple"] for c in conds if c["obligatoria"])


def resumen_falta(conds):
    out = []
    for c in conds:
        if c["obligatoria"] and not c["cumple"]:
            falta = "" if c["falta"] is None else f"; faltan {c['falta']}"
            out.append(f"{c['condicion']} (observado: {c['observado']}{falta})")
    return out


def por_mes(cerradas):
    g = {}
    for p in cerradas:
        if p.get("cierre_ts"):
            k = time.strftime("%Y-%m", time.gmtime(p["cierre_ts"]))
            g.setdefault(k, []).append(p["r_neto"])
    return {k: {"n": len(v), "r_total": round(sum(v), 4)} for k, v in sorted(g.items())}
