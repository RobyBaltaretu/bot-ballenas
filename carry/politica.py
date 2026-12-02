"""Puerta de cada OPORTUNIDAD de carry antes de abrir las dos patas en simulado (P13 §14). Función pura, sin red.

Promover una oportunidad (abrir sus dos patas en la cuenta ficticia del carry) NO es promover la estrategia: la
estrategia carry se juzga aparte, por ciclos cerrados (liga, familia «carry»). Nunca hay carry real: no existe código
de órdenes reales para el carry.

datos = {
  "coin", "ahora", "notional_usd", "capital_libre_usd", "margen_perp_usd", "exposicion_desnuda_usd",
  "spot": {"existe", "comprable", "libro": {"compras": [(px, sz)], "ventas": [(px, sz)]}, "ts"},
  "perp": {"existe", "libro": {...}, "ts"},
  "funding_h_pct", "funding_valido", "base_pct", "base_calculada",
}
pol = config liga.carry_oportunidad; c = carry.logica.cfg (comisiones, deslizamiento, horizonte, márgenes).
"""
from carry import logica


def _profundidad_usd(lado):
    return sum(px * sz for px, sz in (lado or []))


def _cond(cid, texto, cumple, observado=None):
    return {"id": cid, "condicion": texto, "cumple": bool(cumple), "observado": observado}


def evaluar_oportunidad(d, pol, c=None):
    c = c or logica.CFG_DEFECTO
    sp, pp = d.get("spot") or {}, d.get("perp") or {}
    ls, lpp = sp.get("libro") or {}, pp.get("libro") or {}
    ahora = d.get("ahora") or 0
    nocional = float(d.get("notional_usd") or 0)
    out = []
    out.append(_cond("dos_patas", "existen las dos patas (contado y perpetuo)", sp.get("existe") and pp.get("existe")))
    out.append(_cond("contado_comprable", "el contado se puede comprar", sp.get("comprable")))
    ts_s, ts_p = sp.get("ts"), pp.get("ts")
    desfase = abs(ts_s - ts_p) if ts_s is not None and ts_p is not None else None
    out.append(_cond("sincronia", f"datos de las dos patas con ≤ {pol['max_desfase_s']} s de diferencia",
                     desfase is not None and desfase <= pol["max_desfase_s"], desfase))
    edad = (ahora - min(ts_s, ts_p)) if desfase is not None else None
    out.append(_cond("frescura", f"datos con ≤ {pol['max_edad_s']} s de antigüedad",
                     edad is not None and edad <= pol["max_edad_s"], edad))
    validos = True
    for lb in (ls, lpp):
        cb, vt = lb.get("compras") or [], lb.get("ventas") or []
        if not cb or not vt or cb[0][0] <= 0 or vt[0][0] <= cb[0][0]:
            validos = False
    out.append(_cond("bid_ask", "bid/ask válidos en los dos libros (bid > 0 y ask > bid)", validos))
    prof_s, prof_p = _profundidad_usd(ls.get("ventas")), _profundidad_usd(lpp.get("compras"))
    out.append(_cond("profundidad", f"cada libro cubre ≥ {pol['profundidad_min_x']} × el tamaño",
                     nocional > 0 and min(prof_s, prof_p) >= pol["profundidad_min_x"] * nocional,
                     round(min(prof_s, prof_p), 2)))
    fh = d.get("funding_h_pct")
    out.append(_cond("funding", "funding previsto válido y positivo (el corto cobra)",
                     d.get("funding_valido", fh is not None) and fh is not None and fh > 0, fh))
    out.append(_cond("base", "base calculada con precios de las dos patas", d.get("base_calculada") and
                     d.get("base_pct") is not None and abs(d["base_pct"]) <= c["base_max_pct"], d.get("base_pct")))
    costes = logica.coste_ida_vuelta_pct(c)
    out.append(_cond("costes", "costes de las dos entradas y las dos salidas, con deslizamiento", costes > 0,
                     round(costes, 4)))
    neto = logica.neto_esperado_pct(fh, c, "adverso") - pol.get("margen_seguridad_pct", 0.0) if fh is not None else None
    out.append(_cond("neto_adverso", "beneficio neto positivo en el escenario adverso, con margen de seguridad",
                     neto is not None and neto > 0, None if neto is None else round(neto, 4)))
    desnuda = float(d.get("exposicion_desnuda_usd") or 0)
    out.append(_cond("exposicion", f"exposición desnuda ≤ {pol['exposicion_desnuda_max_usd']} $",
                     desnuda <= pol["exposicion_desnuda_max_usd"], desnuda))
    nec = nocional * 1.01 + float(d.get("margen_perp_usd") or 0) * 1.02
    out.append(_cond("capital", "capital ficticio suficiente para las dos patas",
                     float(d.get("capital_libre_usd") or 0) >= nec > 0, round(nec, 2)))
    ok = all(x["cumple"] for x in out)
    avisos = []
    if d.get("hora_exchange") is False:
        # H4: sin la hora del exchange, la sincronía se mide con la hora de LECTURA (dos lecturas seguidas: casi siempre
        # «sincronizadas»). No bloquea, pero queda a la vista.
        avisos.append("sin hora del exchange en algún libro: sincronía medida con la hora de lectura")
    return {"ok": ok, "condiciones": out, "avisos": avisos,
            "motivo": None if ok else "; ".join(x["condicion"] for x in out if not x["cumple"])}
