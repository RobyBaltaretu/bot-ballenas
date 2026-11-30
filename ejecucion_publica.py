"""Precio ejecutable público frente al fill simulado (P03-T02, plan de la auditoría). Offline y de solo lectura.

El bot guarda en cada decisión una foto PÚBLICA del libro (bid, ask, profundidad y hora; bot.evaluar ->
decision.plan.libro_publico). Este módulo la cruza con el primer fill de entrada de la misma operación y mide el error
del simulador: cuánto mejor o peor llenó la cuenta simulada que el precio ejecutable público de ese momento.

  error_pct = dirección × (precio de fill − precio ejecutable) / precio ejecutable × 100
             (positivo = el simulador llenó PEOR que el libro; negativo = MEJOR, sospechoso de optimista)
  ejecutable = ask para comprar (largo), bid para vender (corto).

Una foto más antigua que MAX_ANTIGUEDAD_S respecto al fill se rechaza (no sirve para calibrar). No usa wallet, ni
/exchange, ni red: solo el ledger. Ningún multiplicador se aplica a nada desde aquí (P03-T03 decide con muestra).
"""
MAX_ANTIGUEDAD_S = 60


def _percentil(xs, p):
    if not xs:
        return None
    xs = sorted(xs)
    k = (len(xs) - 1) * p / 100
    i = int(k)
    j = min(i + 1, len(xs) - 1)
    return round(xs[i] + (xs[j] - xs[i]) * (k - i), 6)


def emparejar(eventos, max_antiguedad_s=MAX_ANTIGUEDAD_S):
    """[{trade_id, lado, ejecutable, fill, error_pct, antiguedad_s}] y motivos de descarte {motivo: n}."""
    from ledger import iso_a_epoch
    decisiones, fills = {}, {}
    for ev in eventos:
        tid = ev.get("trade_id")
        if not tid:
            continue
        if ev.get("tipo") == "decision" and ev.get("aprobada") and (ev.get("plan") or {}).get("libro_publico"):
            decisiones[tid] = ev
        elif ev.get("tipo") == "fill" and ev.get("rol") == "entrada" and tid not in fills:
            fills[tid] = ev
    pares, descartes = [], {}
    for tid, dec in decisiones.items():
        f = fills.get(tid)
        if f is None:
            descartes["sin_fill"] = descartes.get("sin_fill", 0) + 1
            continue
        libro = dec["plan"]["libro_publico"]
        lado = dec.get("lado")
        ejecutable = libro.get("ask") if lado == "L" else libro.get("bid")
        t_fill = iso_a_epoch(f.get("ts"))
        antig = t_fill - libro["ts_local"] if t_fill is not None and libro.get("ts_local") else None
        if antig is None or antig > max_antiguedad_s or antig < -5:
            descartes["foto_caducada"] = descartes.get("foto_caducada", 0) + 1
            continue
        try:
            px = float(f.get("px"))
        except (TypeError, ValueError):
            descartes["fill_sin_precio"] = descartes.get("fill_sin_precio", 0) + 1
            continue
        s = 1 if lado == "L" else -1
        pares.append({"trade_id": tid, "lado": lado, "ejecutable": ejecutable, "fill": px,
                      "error_pct": round(s * (px - ejecutable) / ejecutable * 100, 6), "antiguedad_s": round(antig, 3),
                      "naturaleza": f.get("naturaleza")})
    return pares, descartes


def resumen(eventos, max_antiguedad_s=MAX_ANTIGUEDAD_S):
    pares, descartes = emparejar(eventos, max_antiguedad_s)
    errores = [p["error_pct"] for p in pares]
    return {"n": len(pares), "descartes": descartes,
            "error_pct": {"p50": _percentil(errores, 50), "p90": _percentil(errores, 90), "p99": _percentil(errores, 99)},
            "mejor_que_el_libro": sum(1 for e in errores if e < 0),
            "nota": "positivo = el simulador llena peor que el libro público; negativo = mejor (optimista)"}
