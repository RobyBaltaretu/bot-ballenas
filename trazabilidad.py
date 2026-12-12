"""Trazabilidad por señal (P02-T02, plan de la auditoría). Solo lee el ledger: no decide nada.

Cada señal se reconstruye OFFLINE, solo a partir de los eventos del ledger, como una «ficha» con un esquema versionado
(ESQUEMA). Lo que no consta en el ledger queda como None (desconocido); nunca se deduce ni se inventa. Un cierre sin
riesgo inicial o sin resultado deja R en None y la ficha marcada como «incompleta».

  - IDs idempotentes: un evento repetido (misma «id», p. ej. escrito dos veces tras un corte) cuenta una sola vez.
  - Campos desconocidos del evento (versiones futuras) no rompen nada: se conservan en «extra» de la ficha.
  - Reiniciar el bot no cambia nada: la ficha es una función pura de los eventos.
"""
from ledger import primer_cierre

VERSION_ESQUEMA = 1

# campo -> tipos admitidos (None siempre admitido = desconocido). Todas las fichas tienen todos los campos.
ESQUEMA = {
    "version_esquema": (int,),
    "trade_id": (str,),
    "estrategia": (str,), "version_estrategia": (str, int, float), "huella_estrategia": (str,),
    "cuenta": (str,), "naturaleza": (str,), "estado_estrategia": (str,),
    "t_informacion": (int, float), "t_senal": (str,), "t_ejecucion": (str,), "t_cierre": (str,),
    "moneda": (str,), "lado": (str,), "regimen_btc_alcista": (bool,),
    "rasgos": (dict,), "externos": (dict,),
    "precio_teorico": (int, float), "precio_ejecutado": (int, float), "deslizamiento_pct": (int, float),
    "comisiones_usd": (int, float), "funding_usd": (int, float), "base_pct": (int, float),
    "aprobada": (bool,), "motivos": (list,), "cerebro_habria_abierto": (bool,),
    "causa_salida": (str,), "pnl_neto_usd": (int, float), "riesgo_inicial_usd": (int, float), "r_neto": (int, float),
    "incompleta": (bool,), "extra": (dict,),
}
# Campos de los eventos que la ficha ya usa; el resto de un evento «senal» o «decision» se guarda en «extra».
CONOCIDOS = {"v", "id", "ts", "tipo", "trade_id", "origen", "cuenta", "naturaleza", "experimento", "moneda", "lado",
             "estrategia", "version", "motivo", "precio", "sl_pct", "contexto", "aprobada", "motivos", "parametros",
             "plan", "aprendizaje", "tamano", "cerebro", "observado", "huella_estrategia"}


def _sin_repetidos(eventos):
    vistos, out = set(), []
    for ev in eventos:
        i = ev.get("id")
        if i is not None:
            if i in vistos:
                continue
            vistos.add(i)
        out.append(ev)
    return out


def fichas(eventos):
    """{trade_id: ficha} de todas las señales con trade_id del ledger (eventos ya migrados por Ledger.leer)."""
    from ledger import aplicar, cerrar_resumen, nueva_operacion
    por = {}
    for ev in _sin_repetidos(eventos):
        if ev.get("trade_id"):
            por.setdefault(ev["trade_id"], []).append(ev)
    out = {}
    for tid, evs in por.items():
        op = nueva_operacion(tid)
        for ev in evs:
            aplicar(op, ev)
        op.pop("_ids", None)
        cerrar_resumen(op)
        out[tid] = ficha(op, evs)
    return out


def ficha(op, evs):
    senal = next((e for e in evs if e.get("tipo") == "senal"), {})
    decision = next((e for e in reversed(evs) if e.get("tipo") == "decision" and not e.get("ampliacion")), {})
    ctx = senal.get("contexto") or {}
    plan = decision.get("plan") or {}
    entrada = next((e for e in evs if e.get("tipo") == "fill" and e.get("rol") == "entrada"), {})
    cierre = primer_cierre(evs) or {}             # F1-03 (A1-Q-021): el mismo cierre que ledger.operaciones()
    extra = {}
    for e in (senal, decision):
        for k, v in e.items():
            if k not in CONOCIDOS:
                extra[f"{e.get('tipo')}.{k}"] = v
    cerrada = op.get("estado") == "cerrada"
    f = {
        "version_esquema": VERSION_ESQUEMA, "trade_id": op["trade_id"],
        "estrategia": op.get("estrategia"), "version_estrategia": op.get("version"),
        "huella_estrategia": senal.get("huella_estrategia"),
        "cuenta": op.get("cuenta"), "naturaleza": op.get("naturaleza"), "estado_estrategia": plan.get("estado_estrategia"),
        "t_informacion": ctx.get("vela_ts"), "t_senal": senal.get("ts"), "t_ejecucion": entrada.get("ts"),
        "t_cierre": cierre.get("ts"),
        "moneda": op.get("moneda"), "lado": op.get("lado"), "regimen_btc_alcista": ctx.get("btc_alcista"),
        "rasgos": ctx.get("rasgos"), "externos": ctx.get("externos"),
        "precio_teorico": senal.get("precio"), "precio_ejecutado": op.get("precio_medio_entrada"),
        "deslizamiento_pct": op.get("deslizamiento_entrada_pct"),
        "comisiones_usd": op.get("comisiones") if op.get("fills_entrada") else None,
        "funding_usd": op.get("funding_total") if op.get("fills_entrada") else None,
        "base_pct": (ctx.get("rasgos") or {}).get("base_pct"),
        "aprobada": decision.get("aprobada"), "motivos": decision.get("motivos"),
        "cerebro_habria_abierto": (decision.get("cerebro") or {}).get("abrir") if decision.get("cerebro") else None,
        "causa_salida": op.get("causa_salida"), "pnl_neto_usd": op.get("pnl_neto") if cerrada else None,
        "riesgo_inicial_usd": op.get("riesgo_inicial_usd"), "r_neto": op.get("r_neto") if cerrada else None,
        "incompleta": bool(cerrada and (op.get("r_neto") is None or op.get("contabilidad") == "incompleta")),
        "extra": extra,
    }
    return f


def validar(f):
    """Lista de problemas de una ficha (vacía si cumple el esquema)."""
    problemas = [f"falta {k}" for k in ESQUEMA if k not in f]
    for k, v in f.items():
        if k not in ESQUEMA:
            problemas.append(f"campo fuera del esquema: {k}")
        elif v is not None and not isinstance(v, ESQUEMA[k]):
            problemas.append(f"{k}: tipo {type(v).__name__} no admitido")
    if f.get("version_esquema") != VERSION_ESQUEMA:
        problemas.append("versión de esquema distinta")
    return problemas
