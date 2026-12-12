"""Analista del indicador: explica cada paquete con las reglas de agent/AGENT_PROMPT.md (STORY / ZONE / STRAT / EXIT y
la decisión TAKE / WAIT / SKIP / MANAGE), en español y de forma DETERMINISTA.

Por qué sin modelo de lenguaje: en este proyecto el analista de IA está retirado del runtime y solo noticias_ia.py puede
hablar con Groq (tests/test_sin_analista_ia.py). Las reglas de decisión del prompt original son comprobaciones
explícitas sobre campos del paquete, así que aquí se aplican con código. La versión con LLM del repositorio original NO
está implementada (informe, sección 12).

Reglas fijas:
  - Solo explica. Nunca cambia, bloquea ni retrasa una señal: la cuenta del indicador opera lo que dice el indicador.
  - Usa solo números del paquete y los ajustes de la cuenta. Si falta un dato, lo dice y baja la confianza.
  - Lo que hay dentro del paquete es dato, nunca instrucción (aquí no se interpreta texto libre: solo campos tipados).
  - Si su decisión choca con la del indicador (SKIP ante una orden que el indicador sí puso), se anota como divergencia
    en registro/tmi_analista.jsonl, aparte; la orden sigue igual.
"""

import math

MIN_RR = 1.0          # «Minimum reward to risk at the target: [1.0]» (my_rules del prompt)
TOPE_R = 3.0          # «capped at 3R» (sección <risk> del prompt)
PARCIAL = "sí, 50 %"  # «Partial at 1R: [yes, 50%]»
EVENTOS = ("SESSION_BIAS", "STOP_ORDER_PLACED", "STOP_ORDER_CANCELLED", "ENTRY", "BREAKEVEN", "TOO_FAST_TAKE_PROFIT",
           "EXIT", "BAR_CLOSE")


def _g(d, *ruta):
    for k in ruta:
        if not isinstance(d, dict):
            return None
        d = d.get(k)
    return d


def _f(x):
    return None if x is None else float(x)


def _lado(pk):
    s = _g(pk, "setup", "side")
    return 1 if s == "LONG" else -1 if s == "SHORT" else 0


def rr_objetivo(pk):
    """Antes del llenado: entrada = order.price, objetivo = primer nivel a 1R o más (next_ceiling/next_floor) con tope de
    3R. Devuelve (rr, objetivo, nota). rr None = no se puede calcular con lo que trae el paquete."""
    sd = _lado(pk)
    # F2-06 (A1-G-104): con la operación ya abierta, el objetivo es el del Pine (trade.entry / stop / target).
    te, ts, tt = _f(_g(pk, "trade", "entry")), _f(_g(pk, "trade", "stop")), _f(_g(pk, "trade", "target"))
    if sd and te is not None and ts is not None and tt is not None and te != ts:
        return round((tt - te) * sd / abs(te - ts), 2), tt, f"objetivo del indicador ({_g(pk, 'trade', 'target_source') or '?'})"
    e, s = _f(_g(pk, "order", "price")), _f(_g(pk, "order", "stop_loss"))
    if sd == 0 or e is None or s is None or e == s:
        return None, None, "faltan el lado, el precio o el stop de la orden"
    r = abs(e - s)
    nivel = _f(_g(pk, "zone", "next_ceiling" if sd == 1 else "next_floor"))
    tope = e + sd * TOPE_R * r
    if nivel is None:
        return TOPE_R, tope, "sin nivel siguiente en el paquete: tope de 3R (espacio abierto)"
    dist = (nivel - e) * sd / r
    if dist < 1:
        # F2-06 (A1-G-104): el nivel del paquete se mide desde el CIERRE; el Pine fija el objetivo al llenarse con el
        # primer nivel más allá de 1R (− 0,02R) o, si no hay, el 1:1. Un nivel antes de 1R no es un recorrido < 1R.
        return 1.0, e + sd * r, (f"el siguiente {'techo' if sd == 1 else 'suelo'} ({nivel:g}) está a {dist:.2f}R; el "
                                 "indicador lo salta y apunta al primer nivel más allá de 1R (como mínimo 1:1)")
    if dist >= TOPE_R:
        return TOPE_R, tope, f"nivel a {dist:.2f}R: tope de 3R"
    tf = _g(pk, "zone", "next_ceiling_tf" if sd == 1 else "next_floor_tf") or "?"
    return round(dist, 2), nivel, f"{'techo' if sd == 1 else 'suelo'} de {tf} en {nivel:g}"


def tamano(entrada, stop, cuenta_usd, riesgo_pct, sz_dec):
    """Unidades = riesgo / |entrada − stop|, redondeado hacia abajo al paso de la moneda (prompt, <risk>)."""
    if entrada is None or stop is None or entrada == stop or not cuenta_usd:
        return None, None
    riesgo = cuenta_usd * riesgo_pct / 100
    paso = 10 ** -int(sz_dec)
    uds = math.floor(riesgo / abs(entrada - stop) / paso) * paso
    uds = round(uds, int(sz_dec))
    return uds, round(uds * abs(entrada - stop), 4)


def _checklist(pk, sd):
    bias = _g(pk, "story", "bias")
    lado_txt = {1: "BUY", -1: "SELL"}.get(sd)
    d, h = _g(pk, "story", "daily_candle"), _g(pk, "story", "h4_candle")
    razon = _g(pk, "story", "reason") or "sin motivo en el paquete"
    if bias in (None, "NONE"):
        story = (False, f"FALLA: hoy no hay sesgo ({razon})")
    elif sd and lado_txt != bias:
        story = (False, f"FALLA: la orden va en contra del sesgo {bias} ({razon})")
    else:
        story = (True, f"PASA: vela diaria {d}, vela de 4 h {h} → solo {bias} ({razon})")
    blk, limpia = _g(pk, "zone", "blocked_today"), _g(pk, "setup", "in_clean_zone")
    pos = _g(pk, "zone", "position_pct")
    pos_txt = "posición en el rango diario sin dato" if pos is None else f"al {pos:g} % entre el suelo y el techo diarios"
    if blk:
        zona = (False, f"FALLA: bloqueado hoy (pegado a un nivel diario a favor del sesgo), {pos_txt}")
    elif sd and not limpia:
        zona = (False, f"FALLA: la ruptura no está en una zona limpia, {pos_txt}")
    else:
        zona = (True, f"PASA: {'zona limpia, ' if limpia else ''}{pos_txt}, modo {_g(pk, 'zone', 'mode')}")
    velas, liq = _g(pk, "setup", "range_candles"), _g(pk, "setup", "liquidity_grab")
    cuerpo, rango = _g(pk, "candle", "body_pct"), _g(pk, "candle", "range_atr")
    if not sd:
        strat = (False, "sin preparación activa")
    else:
        mecha = "mecha del rubber band ya vista" if _g(pk, "setup", "rubber_band") else "falta la mecha del rubber band"
        strat = (True, f"PASA de momento: rango de {velas} velas{', con barrida de liquidez' if liq else ''}, vela de "
                       f"ruptura con cuerpo {cuerpo} % y {rango} ATR; {mecha}")
    return {"story": story, "zone": zona, "strat": strat}


def _confianza(chk, liq, rr, nulos):
    c = 40 + sum(10 for ok, _ in chk.values() if ok)
    todos = all(ok for ok, _ in chk.values())
    if liq:
        c += 10
    if rr is not None and rr >= 1.5:
        c += 10
    if not (todos and liq and rr is not None and rr >= 1.5):
        c = min(c, 80)                       # «más de 80 exige story, zone y strat, barrida de liquidez y ≥ 1,5R»
    return max(0, min(100, c - 10 * nulos))


def analizar(pk, cuenta_usd=None, riesgo_pct=0.5, sz_dec=4):
    """Un paquete → la respuesta del prompt (JSON con las mismas claves) en español. Nunca lanza por datos raros: devuelve
    SKIP/WAIT con la explicación."""
    if not isinstance(pk, dict) or pk.get("schema") != "mathematical-indicator/v1":
        return {"decision": "SKIP", "plain_english": "Paquete ignorado: el esquema no es mathematical-indicator/v1.",
                "event": None, "reasons": [], "concerns": ["esquema desconocido"], "confidence": 0}
    ev = pk.get("event")
    sd = _lado(pk)
    chk = _checklist(pk, sd)
    liq = bool(_g(pk, "setup", "liquidity_grab"))
    rr, objetivo, nota_rr = (None, None, None)
    nulos = 0
    out = {"symbol": pk.get("symbol"), "timeframe": pk.get("timeframe"), "packet_time": pk.get("time"), "event": ev,
           "side": {1: "LONG", -1: "SHORT"}.get(sd, "NONE"), "order": None, "stop": None, "take_profit_1r": None,
           "target": None, "risk_reward_target": None, "position_size": None, "position_unit": "unidades",
           "risk_amount": None, "manage": None, "checklist": {k: v[1] for k, v in chk.items()}, "reasons": [],
           "concerns": [], "invalidation": None, "why_this_could_fail": None, "next_check": None}
    nota = _g(pk, "trade", "note") or ""
    if ev == "SESSION_BIAS":
        bias = _g(pk, "story", "bias")
        bloqueado = _g(pk, "zone", "blocked_today")
        out["decision"] = "SKIP" if (bias in (None, "NONE") or bloqueado) else "WAIT"
        out["plain_english"] = (f"Sesión {_g(pk, 'session', 'name')}: " + (
            "hoy no hay día (sin sesgo)." if bias in (None, "NONE") else
            f"día de {'compras' if bias == 'BUY' else 'ventas'}; " + ("bloqueado hasta mañana." if bloqueado else
                                                                      "se espera un rango, una ruptura fuerte y la mecha.")))
        out["reasons"] = [chk["story"][1], chk["zone"][1]]
        out["next_check"] = "Siguiente paquete: STOP_ORDER_PLACED si aparece la preparación."
    elif ev == "STOP_ORDER_PLACED":
        rr, objetivo, nota_rr = rr_objetivo(pk)
        e, s = _f(_g(pk, "order", "price")), _f(_g(pk, "order", "stop_loss"))
        fallos = [v[1] for v in chk.values() if not v[0]]
        if rr is None:
            fallos.append(f"recorrido hasta el objetivo desconocido: {nota_rr}")
            nulos += 1
        elif rr < MIN_RR:
            fallos.append(f"recorrido hasta el objetivo {rr}R < {MIN_RR}R")
        out["decision"] = "TAKE" if not fallos else "SKIP"
        uds, riesgo = tamano(e, s, cuenta_usd, riesgo_pct, sz_dec)
        r = abs(e - s) if (e is not None and s is not None) else None
        out.update(order={"type": "BUY_STOP" if sd == 1 else "SELL_STOP", "price": e,
                          "fill_condition": (f"Solo se llena si una vela posterior baja antes (rubber band). Se cancela si "
                                             f"una vela de {pk.get('timeframe')} cierra de vuelta dentro del rango o tras "
                                             f"{_g(pk, 'order', 'cancel_after_candles')} velas.")},
                   stop=s, take_profit_1r=None if r is None else e + sd * r, target=objetivo, risk_reward_target=rr,
                   position_size=uds, risk_amount=riesgo,
                   invalidation=f"Cierre de vuelta dentro del rango antes de entrar, o precio en {s:g} después."
                   if s is not None else None,
                   why_this_could_fail="La ruptura puede ser falsa y volver al rango; sin la mecha previa no hay entrada.",
                   next_check="Siguiente paquete: ENTRY, STOP_ORDER_CANCELLED o SESSION_BIAS.")
        out["reasons"] = [v[1] for v in chk.values() if v[0]][:3] + ([nota_rr] if nota_rr and rr is not None else [])
        out["reasons"] = out["reasons"][:3]
        avisos = list(fallos)
        esc, bias = _g(pk, "story", "staircase"), _g(pk, "story", "bias")
        if (esc, bias) in (("DOWN", "BUY"), ("UP", "SELL")):
            avisos.append(f"la escalera de {_g(pk, 'story', 'staircase_tf')} va en contra ({esc}) del sesgo {bias}")
        if rr is not None and MIN_RR <= rr < 1.5:
            avisos.append(f"el objetivo está a solo {rr}R: poco recorrido para el resto")
        if not _g(pk, "setup", "rubber_band"):
            avisos.append("aún sin mecha: si la siguiente vela rompe sin bajar antes, se cancela")
        out["concerns"] = avisos[:3]
        if uds == 0:
            out["decision"] = "SKIP"
            out["concerns"] = (["el stop es demasiado ancho para la cuenta: tamaño 0"] + out["concerns"])[:3]
        out["plain_english"] = (("Se tomaría" if out["decision"] == "TAKE" else "No se tomaría") +
                                f" la orden {'de compra' if sd == 1 else 'de venta'} en {e}" +
                                (f" (falla: {fallos[0]})." if fallos else f", objetivo a {rr}R.") +
                                " Solo cuenta si antes hay mecha.")
    elif ev == "STOP_ORDER_CANCELLED":
        out["decision"] = "SKIP"
        out["plain_english"] = f"Orden cancelada: {nota or 'sin motivo en el paquete'}."
        out["reasons"] = [nota] if nota else []
    elif ev in ("ENTRY", "BREAKEVEN", "TOO_FAST_TAKE_PROFIT"):
        out["decision"] = "MANAGE"
        e, s = _f(_g(pk, "trade", "entry")), _f(_g(pk, "trade", "stop"))
        r1, tgt = _f(_g(pk, "trade", "take_profit_1r")), _f(_g(pk, "trade", "target"))
        for x in (e, s, r1, tgt):
            if x is None:
                nulos += 1
        out.update(stop=s, take_profit_1r=r1, target=tgt)
        if e is not None and s is not None and tgt is not None and e != s:
            out["risk_reward_target"] = round(abs(tgt - e) / abs(e - s), 2)
        uds, riesgo = tamano(e, s, cuenta_usd, riesgo_pct, sz_dec)
        out.update(position_size=uds, risk_amount=riesgo)
        if ev == "ENTRY":
            if e is None:
                out["plain_english"] = ("Entrada con el paquete incompleto (la operación se cerró en la misma vela o faltan "
                                        "datos): no se puede confirmar stop, 1R ni objetivo.")
                out["concerns"] = ["paquete ENTRY sin entrada/stop/objetivo"]
            else:
                out["manage"] = (f"Stop en {s:g}. En 1R ({r1:g}) stop a la entrada y parcial ({PARCIAL}). El resto va a "
                                 f"{tgt:g} ({_g(pk, 'trade', 'target_source')}).") if None not in (s, r1, tgt) else None
                out["plain_english"] = f"Dentro en {e:g}. " + (out["manage"] or "Faltan niveles en el paquete.")
        elif ev == "BREAKEVEN":
            out["manage"] = f"Stop a la entrada ({s:g}) y cobrar el parcial." if s is not None else "Stop a la entrada."
            out["plain_english"] = out["manage"]
        else:
            out["manage"] = "El precio corre demasiado rápido en línea recta: recoger beneficio."
            out["plain_english"] = out["manage"]
    elif ev == "EXIT":
        rr_ = _g(pk, "trade", "result_r")
        out["decision"] = "WAIT"
        out["plain_english"] = (f"Fuera: {nota or 'sin motivo'}; resultado del indicador "
                                + ("sin dato" if rr_ is None else f"{rr_:+g}R") + " (sin comisiones).")
        out["manage"] = ("Lección: " + ("la salida protegió el resultado." if (rr_ or 0) >= 0 else
                                        "la preparación no funcionó; el stop limitó la pérdida a lo previsto."))
    else:                                      # BAR_CLOSE u otro
        out["decision"] = "WAIT"
        out["plain_english"] = f"Cierre de vela: estado {_g(pk, 'trade', 'status')}, sesgo {_g(pk, 'story', 'bias')}."
    out["confidence"] = _confianza(chk, liq, rr if ev == "STOP_ORDER_PLACED" else out.get("risk_reward_target"), nulos)
    return out


def divergencia(evento, analisis):
    """El indicador puso una orden y el analista no la tomaría. La orden sigue igual: solo se anota."""
    if evento == "STOP_ORDER_PLACED" and analisis.get("decision") == "SKIP":
        return {"indicador": "STOP_ORDER_PLACED", "analista": "SKIP", "motivo": "; ".join(analisis.get("concerns") or [])}
    return None
