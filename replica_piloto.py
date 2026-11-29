"""Réplica del piloto real (29/11/2026, pedida por Roberto): de las operaciones del SIMULADO, cuáles habría podido abrir
el piloto real y con qué resultado. SOLO MIDE: no decide, no cambia nada y ninguna ruta de decisión lo usa (por eso está
en promocion.ARCHIVOS_SIN_EFECTO). Lo muestra el panel (Operaciones → Piloto real).

Tres niveles, de menos a más parecido al real:
  1. «universo»: las operaciones del simulado en los mercados de piloto_real.mercados (hoy BTC, ETH y SOL), tal cual.
  2. «con_limites»: lo mismo, recorrido en orden de apertura con los límites del real (los de piloto_real y
     riesgo.TECHOS_REAL, gana el más prudente): máximo de posiciones, riesgo abierto, apalancamiento (si el stop es tan
     corto que el riesgo pedido exige más apalancamiento del permitido, la operación se abre más pequeña), freno por
     pérdida del día y parada por pérdida máxima del piloto. El resultado en dólares se escala al capital del piloto
     (capital_max_usd, sin interés compuesto); el R es el de la operación del simulado.
  3. «reglas_real»: además, solo las vías que existen en real (cerebro con modelo aprobado o, sin cerebro, la memoria)
     y solo estrategias promovidas a real_habilitado. La exploración (del cerebro y amplia) y la cartera de funding no
     existen en real.

Limitaciones (se muestran en el panel): el precio, el deslizamiento y las comisiones son los del simulado (no están
calibrados con ejecuciones reales); con otros límites el bot habría tenido otros huecos libres y quizá habría abierto
operaciones distintas que aquí no aparecen; las ampliaciones van incluidas en el R de cada operación."""

import math
from datetime import datetime, timezone

VIAS_REAL = ("cerebro", "memoria")
NIVELES = ("universo", "con_limites", "reglas_real")


def _ts(v):
    if v is None or isinstance(v, (int, float)):
        return v
    try:
        return datetime.fromisoformat(str(v).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def limites(piloto, techos):
    """Los límites que aplicaría el real: el más prudente entre piloto_real y TECHOS_REAL."""
    p, t = piloto or {}, techos or {}

    def menor(clave_p, clave_t=None, defecto=None):
        vals = [x for x in (p.get(clave_p), t.get(clave_t or clave_p)) if isinstance(x, (int, float))]
        return min(vals) if vals else defecto

    return {"mercados": list(p.get("mercados") or []),
            "capital_usd": float(p.get("capital_max_usd") or 0) or None,
            "riesgo_pct": menor("riesgo_por_operacion_pct"),
            "riesgo_abierto_pct": menor("riesgo_abierto_max_pct"),
            "max_posiciones": menor("max_posiciones_abiertas"),
            "apalancamiento_max": menor("apalancamiento_max"),
            "perdida_diaria_pct": t.get("perdida_diaria_max_pct"),
            "perdida_max_usd": p.get("perdida_max_usd")}


def _en_universo(moneda, mercados):
    return "*" in mercados or moneda in mercados


def _distancia_stop(op):
    """Distancia relativa del stop inicial (riesgo / nocional). None si no se puede saber."""
    pe, te, rr = op.get("precio_medio_entrada"), op.get("tam_entrada"), op.get("riesgo_inicial_usd")
    if not pe or not te or not rr:
        return None
    return rr / (pe * te)


def _estadistica(lista, campo_pnl):
    cerradas = [o for o in lista if o["estado"] == "cerrada"]
    rs = [o["r_neto"] for o in cerradas if o.get("r_neto") is not None]
    n = len(rs)
    media = sum(rs) / n if n else None
    t = None
    if n >= 3:
        var = sum((r - media) ** 2 for r in rs) / (n - 1)
        t = round(media / math.sqrt(var / n), 2) if var > 0 else None
    pnls = [o[campo_pnl] for o in cerradas if o.get(campo_pnl) is not None]
    return {"cerradas": n, "sin_resultado": len(cerradas) - n,
            "abiertas": sum(1 for o in lista if o["estado"] != "cerrada"),
            "r_medio": round(media, 3) if media is not None else None, "r_total": round(sum(rs), 3) if n else None,
            "t": t, "ganan_pct": round(100 * sum(1 for r in rs if r > 0) / n, 1) if n else None,
            "pnl_usd": round(sum(pnls), 2) if pnls else None}


def _filas(ops, desde):
    """Operaciones ejecutadas del simulado desde `desde`, normalizadas y en orden de apertura."""
    filas = []
    for o in ops:
        if o.get("origen") != "simulado":
            continue
        abierta = _ts(o.get("abierta_ts"))
        if abierta is None or abierta < (desde or 0):
            continue
        filas.append({"trade_id": o.get("trade_id"), "moneda": o.get("moneda"), "lado": o.get("lado"),
                      "estrategia": o.get("estrategia"), "via": o.get("via") or "desconocida",
                      "estado": "cerrada" if o.get("estado") == "cerrada" else "abierta",
                      "abierta_ts": abierta, "cerrada_ts": _ts(o.get("cerrada_ts")),
                      "r_neto": o.get("r_neto"), "pnl_simulado": o.get("pnl_neto"),
                      "distancia_stop": _distancia_stop(o)})
    filas.sort(key=lambda f: f["abierta_ts"])
    return filas


def _recorrer(filas, lim):
    """Recorre en orden de apertura aplicando los límites del real. Devuelve (aceptadas, descartes, parado_ts)."""
    capital = lim["capital_usd"] or 0.0
    riesgo_pct = lim["riesgo_pct"] or 0.0
    aceptadas, abiertas = [], []
    descartes = {"sin_hueco": 0, "riesgo_abierto": 0, "perdida_diaria": 0, "piloto_parado": 0}
    parado_ts = None

    def realizado(hasta, desde_ts=None):
        return sum(a["pnl_piloto"] for a in aceptadas
                   if a["estado"] == "cerrada" and a.get("pnl_piloto") is not None and a["cerrada_ts"] is not None
                   and a["cerrada_ts"] <= hasta and (desde_ts is None or a["cerrada_ts"] >= desde_ts))

    for f in filas:
        ahora = f["abierta_ts"]
        abiertas = [a for a in abiertas if not (a["estado"] == "cerrada" and a["cerrada_ts"] is not None
                                                and a["cerrada_ts"] <= ahora)]
        if parado_ts is None and lim["perdida_max_usd"] and realizado(ahora) <= -abs(lim["perdida_max_usd"]) + 1e-9:
            parado_ts = max(a["cerrada_ts"] for a in aceptadas if a["estado"] == "cerrada" and a["cerrada_ts"])
        if parado_ts is not None:
            descartes["piloto_parado"] += 1
            continue
        dia = datetime.fromtimestamp(ahora, timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
        if lim["perdida_diaria_pct"] and capital and \
                realizado(ahora, dia) <= -capital * lim["perdida_diaria_pct"] / 100 + 1e-9:
            descartes["perdida_diaria"] += 1
            continue
        if lim["max_posiciones"] is not None and len(abiertas) >= lim["max_posiciones"]:
            descartes["sin_hueco"] += 1
            continue
        riesgo = riesgo_pct
        reducida = False
        d = f["distancia_stop"]
        if d and lim["apalancamiento_max"] and riesgo / 100 / d > lim["apalancamiento_max"]:
            riesgo, reducida = lim["apalancamiento_max"] * d * 100, True
        if lim["riesgo_abierto_pct"] is not None and \
                sum(a["riesgo_pct"] for a in abiertas) + riesgo > lim["riesgo_abierto_pct"] + 1e-9:
            descartes["riesgo_abierto"] += 1
            continue
        a = dict(f, riesgo_pct=round(riesgo, 4), reducida_apalancamiento=reducida,
                 pnl_piloto=(f["r_neto"] * capital * riesgo / 100) if f["r_neto"] is not None and capital else None)
        aceptadas.append(a)
        abiertas.append(a)
    return aceptadas, descartes, parado_ts


def _nivel(lista, campo_pnl, descartes=None, parado_ts=None):
    por_via, por_moneda = {}, {}
    for o in lista:
        por_via.setdefault(o["via"], []).append(o)
        por_moneda.setdefault(o["moneda"] or "—", []).append(o)
    salida = dict(_estadistica(lista, campo_pnl),
                  por_via={k: _estadistica(v, campo_pnl) for k, v in sorted(por_via.items())},
                  por_moneda={k: _estadistica(v, campo_pnl) for k, v in sorted(por_moneda.items())},
                  operaciones=[{k: o.get(k) for k in ("trade_id", "moneda", "lado", "estrategia", "via", "estado",
                                                      "abierta_ts", "cerrada_ts", "r_neto", campo_pnl,
                                                      "riesgo_pct", "reducida_apalancamiento")}
                               for o in lista[-50:]])
    if descartes is not None:
        salida["descartadas"] = descartes
        salida["reducidas_apalancamiento"] = sum(1 for o in lista if o.get("reducida_apalancamiento"))
        salida["parado_ts"] = parado_ts
    return salida


def calcular(ops, piloto, techos, promovidas=(), desde=0.0):
    """ops: operaciones de ledger.operaciones() (valores). piloto: config["piloto_real"]. techos: riesgo.TECHOS_REAL.
    promovidas: estrategias con etapa real_habilitado vigente. desde: última puesta a cero del simulado."""
    lim = limites(piloto, techos)
    filas = _filas(ops, desde)
    dentro = [f for f in filas if _en_universo(f["moneda"], lim["mercados"])]
    fuera = [f for f in filas if not _en_universo(f["moneda"], lim["mercados"])]
    con_lim, desc, parado = _recorrer(dentro, lim)
    elegibles = [f for f in dentro if f["via"] in VIAS_REAL and f["estrategia"] in set(promovidas)]
    real, desc_r, parado_r = _recorrer(elegibles, lim)
    fechas = [f["abierta_ts"] for f in filas]
    return {"desde": desde or None, "primera_ts": min(fechas) if fechas else None,
            "ultima_ts": max(fechas) if fechas else None, "limites": lim,
            "promovidas": sorted(promovidas), "vias_real": list(VIAS_REAL),
            "simulado_total": _estadistica(filas, "pnl_simulado"),
            "fuera_universo": _estadistica(fuera, "pnl_simulado"),
            "universo": _nivel(dentro, "pnl_simulado"),
            "con_limites": _nivel(con_lim, "pnl_piloto", desc, parado),
            "reglas_real": dict(_nivel(real, "pnl_piloto", desc_r, parado_r),
                                fuera_por_via=sum(1 for f in dentro if f["via"] not in VIAS_REAL),
                                fuera_por_promocion=sum(1 for f in dentro if f["via"] in VIAS_REAL
                                                        and f["estrategia"] not in set(promovidas))),
            "nota": ("Solo mide. Precio, deslizamiento y comisiones son los del simulado (sin calibrar con ejecuciones "
                     "reales). Con otros límites el bot habría tenido otros huecos libres y quizá habría abierto "
                     "operaciones que aquí no aparecen. Con menos de 30 cerradas nada es concluyente.")}
