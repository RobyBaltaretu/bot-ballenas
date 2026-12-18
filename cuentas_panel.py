"""Las tres cuentas del bot con un MISMO modelo para el panel (simplificación, 18/12/2026, pedido por Roberto).

Principal (`panel_datos.json` + ledger), agresiva (`agresiva_estado.json`) y TMI (`tmi_estado.json`) son cuentas
simuladas SEPARADAS: cada una con su dinero, sus reglas y su prerregistro. Este módulo las proyecta a un solo formato
para que el panel las enseñe igual, completas y por separado. Nunca suma saldos de cuentas distintas.

Solo lectura y «sin efecto»: ningún módulo de decisión lo importa; recibe los datos ya leídos y devuelve diccionarios.

Modelo de una cuenta:
    id, nombre, descripcion, ts, estado {codigo, texto, motivo}, valor, inicial, rend_usd, rend_pct, hoy_usd,
    hoy_pct, pico, caida_pct (desde el máximo, ahora), caida_max_pct, curva [[t_s, valor]], abiertas [...],
    cerradas [...], stats {...}, estrategias [...], frenos [...], descartes [[motivo, n]], reglas [...], avisos [...]
"""
import math
import time

MAX_PUNTOS_CURVA = 360
MAX_CERRADAS = 200
LADOS = {"L": "L", "S": "S", 1: "L", -1: "S", "1": "L", "-1": "S", "largo": "L", "corto": "S"}

NOMBRES = {
    "principal": ("Principal", "Estrategias de 4 h en las 10 monedas del piloto, con las 7 reglas de riesgo."),
    "agresiva": ("Agresiva", "Rupturas de 15 min con stop corto, apalancamiento alto y cinco objetivos."),
    "tmi": ("TMI", "The Mathematical Indicator con su preset ORIGINAL, en velas de 15 min."),
}
NOMBRES_ESTRATEGIA = {"ruptura_4h": "Ruptura 4 h", "momentum_4h": "Momentum 4 h", "ruptura_15m": "Ruptura 15 min",
                      "tmi_15m": "Mathematical Indicator"}


def _num(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def _r(x, d=4):
    v = _num(x)
    return round(v, d) if v is not None else None


def _seg(t):
    """Epoch en segundos de un epoch en s o ms, o de una fecha ISO (o None)."""
    if isinstance(t, str) and not t.replace(".", "", 1).isdigit():
        try:
            from datetime import datetime, timezone
            d = datetime.fromisoformat(t.replace("Z", "+00:00"))
            return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).timestamp()
        except ValueError:
            return None
    v = _num(t)
    if v is None:
        return None
    return v / 1000 if v > 1e11 else v


def lado(x):
    return LADOS.get(x, LADOS.get(str(x)) if x is not None else None)


def reducir_curva(puntos, maximo=MAX_PUNTOS_CURVA):
    """[[t, v], ...] ordenados por t (en segundos) y reducidos a `maximo` puntos conservando el primero y el último."""
    limpios = []
    for p in puntos or []:
        if not isinstance(p, (list, tuple)) or len(p) < 2:
            continue
        t, v = _seg(p[0]), _num(p[1])
        if t is not None and v is not None:
            limpios.append([t, round(v, 4)])
    limpios.sort(key=lambda p: p[0])
    if len(limpios) <= maximo:
        return limpios
    # Reparto por TIEMPO (no por número de puntos): una historia diaria antigua y una reciente cada pocos minutos
    # quedan igual de dibujadas. De cada tramo se queda el último punto; el primero y el último, siempre.
    t0, t1 = limpios[0][0], limpios[-1][0]
    ancho = (t1 - t0) / (maximo - 1) or 1
    tramos = {}
    for p in limpios:
        tramos[int((p[0] - t0) // ancho)] = p
    salida = [limpios[0]] + [tramos[k] for k in sorted(tramos)]
    if salida[-1] is not limpios[-1]:
        salida.append(limpios[-1])
    return [p for i, p in enumerate(salida) if i == 0 or p is not salida[i - 1]]


def estadistica(cerradas):
    """n, acierto, R medio y total, PnL y t de las cerradas con resultado conocido."""
    rs = [c["r"] for c in cerradas if c.get("r") is not None]
    pnl = [c["pnl_usd"] for c in cerradas if c.get("pnl_usd") is not None]
    n = len(rs)
    out = {"n": len(cerradas), "con_r": n, "pnl_usd": round(sum(pnl), 2) if pnl else None}
    if n:
        m = sum(rs) / n
        sd = (sum((r - m) ** 2 for r in rs) / (n - 1)) ** 0.5 if n > 1 else None
        out.update(r_media=round(m, 3), r_total=round(sum(rs), 2), acierto_pct=round(sum(r > 0 for r in rs) / n * 100, 1),
                   t=round(m / (sd / n ** 0.5), 2) if sd else None)
    return out


def _caida(valor, pico):
    return round((1 - valor / pico) * 100, 2) if valor and pico and pico > 0 else None


def _pct(a, b):
    return round((a / b - 1) * 100, 2) if a is not None and b else None


def _freno(nombre, valor, limite, unidad="%", explicacion=None):
    """Un freno con su estado: ok, aviso (≥ 70 % del camino) o mal (alcanzado). valor y limite en la misma escala;
    los de pérdida van en negativo (−1,2 % frente a −3 %)."""
    estado = None
    if valor is not None and limite:
        uso = valor / limite if limite else 0
        estado = "mal" if uso >= 1 else "aviso" if uso >= 0.7 else "ok"
    return {"nombre": nombre, "valor": _r(valor, 2), "limite": limite, "unidad": unidad, "estado": estado,
            "explicacion": explicacion}


def _prerregistro(p):
    if not isinstance(p, dict):
        return None
    return {k: p.get(k) for k in ("clave", "registrado", "desde", "n", "dias", "muestra", "min_dias", "estado", "motivo",
                                  "resultado", "veredicto", "criterios")}


def _hoy_inicio(ahora):
    return ahora - ahora % 86400


def _cambio_hoy(curva, valor, ahora):
    """Cambio del día UTC con la curva: el primer punto de hoy (o el último de ayer) frente al valor de ahora."""
    if valor is None or not curva:
        return None, None
    inicio = _hoy_inicio(ahora)
    antes = [v for t, v in curva if t <= inicio]
    base = antes[-1] if antes else curva[0][1]
    return round(valor - base, 2), _pct(valor, base)


# ----------------------------------------------------------------------------------------------------- principal
def principal(pd, ops_cerradas, por_que_no=None, config=None, ahora=None, bot_vivo=None, curva_diaria=None):
    """pd = panel_datos.json; ops_cerradas = operaciones del ledger que cuentan (ledger.seleccion_cuenta) desde la
    puesta a cero; por_que_no = panel.por_que_no_opera; config = config.json fusionado (para riesgos por estrategia)."""
    ahora = ahora or time.time()
    pd = pd if isinstance(pd, dict) else {}
    nombre, desc = NOMBRES["principal"]
    valor, inicial, pico = _num(pd.get("saldo")), _num(pd.get("saldo_inicial")), _num(pd.get("saldo_maximo"))
    # historial_saldo solo guarda los últimos días: delante va la curva diaria (registro/curva_valor.jsonl, CP-M17).
    reciente = [p for p in pd.get("historial_saldo") or [] if isinstance(p, (list, tuple)) and len(p) > 1]
    primero = min((_seg(p[0]) or 0 for p in reciente), default=None)
    antes = [[_seg(x.get("ts")), x.get("equity")] for x in curva_diaria or [] if isinstance(x, dict)]
    antes = [p for p in antes if p[0] is not None and (primero is None or p[0] < primero)]
    curva = reducir_curva(antes + reciente)
    bloqueos = pd.get("bloqueos") or []
    if not pd.get("ts"):
        estado = {"codigo": "sin_datos", "texto": "Sin datos del bot", "motivo": None}
    elif bot_vivo is False:
        estado = {"codigo": "parada", "texto": "El bot no da señales", "motivo": None}
    elif bloqueos:
        estado = {"codigo": "pausa", "texto": "Entradas en pausa", "motivo": " · ".join(bloqueos)}
    else:
        estado = {"codigo": "activa", "texto": "Operando", "motivo": None}
    ini_d = _num(pd.get("saldo_inicio_dia"))
    abiertas = []
    for p in pd.get("posiciones") or []:
        r_usd = _num(p.get("riesgo_usd")) or _num(p.get("r_usd"))
        pnl = _num(p.get("pnl_no_realizado"))
        abiertas.append({"id": p.get("trade_id"), "moneda": p.get("moneda"), "lado": lado(p.get("lado")),
                         "estrategia": p.get("estrategia"), "entrada": _num(p.get("entrada")), "stop": _num(p.get("sl")),
                         "objetivo": _num(p.get("tpf")), "precio": _num(p.get("precio_mark")) or _num(p.get("precio_mid")),
                         "pnl_usd": _r(pnl, 2), "r": _r(pnl / r_usd, 2) if pnl is not None and r_usd else None,
                         "riesgo_usd": _r(r_usd, 2), "desde": _seg(p.get("abierta_ts")), "hasta": _seg(p.get("limite_ts")),
                         "stop_verificado": p.get("stop_verificado"), "en_breakeven": p.get("en_breakeven"),
                         "href": f"#/operacion/{p.get('trade_id')}" if p.get("trade_id") else None})
    cerradas = []
    for o in ops_cerradas or []:
        cerradas.append({"id": o.get("trade_id"), "moneda": o.get("moneda"), "lado": lado(o.get("lado")),
                         "estrategia": o.get("estrategia"), "desde": _seg(o.get("abierta_ts")),
                         "hasta": _seg(o.get("cerrada_ts")), "pnl_usd": _r(o.get("pnl_neto"), 2),
                         "r": _r(o.get("r_neto"), 3), "salida": o.get("causa_salida"),
                         "href": f"#/operacion/{o.get('trade_id')}" if o.get("trade_id") else None})
    cerradas.sort(key=lambda c: c.get("hasta") or 0, reverse=True)
    cfg = config or {}
    ee = (cfg.get("estados_estrategia") or {})
    riesgo_general = (pd.get("limites_vigentes") or {}).get("riesgo_por_operacion_pct") or \
        (cfg.get("piloto_real") or {}).get("riesgo_por_operacion_pct")
    pre = pd.get("prerregistros") or {}
    estrategias = []
    for clave, pkey in (("ruptura_4h", "ruptura_4h_v2"), ("momentum_4h", "momentum_4h_v3")):
        if (ee.get("estrategias") or {}).get(clave) != "SIMULADO_VALIDACION" and pkey not in pre:
            continue
        tope = (ee.get("riesgo_max_pct") or {}).get(clave)
        propias = [c for c in cerradas if c.get("estrategia") == clave]
        estrategias.append({"clave": clave, "nombre": NOMBRES_ESTRATEGIA.get(clave, clave),
                            "version": "v2" if clave == "ruptura_4h" else "v3",
                            "riesgo_pct": min(x for x in (tope, riesgo_general) if x is not None) if (tope or riesgo_general) else None,
                            "opera": (ee.get("estrategias") or {}).get(clave) == "SIMULADO_VALIDACION",
                            "stats": estadistica(propias), "prerregistro": _prerregistro(pre.get(pkey))})
    lim = pd.get("limites") or {}
    frenos = []
    for k, nombre_f, expl in (("dia", "Pérdida del día", "Se pausa hasta el día siguiente (UTC)."),
                              ("semana", "Pérdida de la semana", "Se pausa hasta la semana siguiente."),
                              ("caida", "Caída desde el máximo", "Se para hasta revisarla.")):
        x = lim.get(k) or {}
        v = _num(x.get("valor_pct"))
        frenos.append(_freno(nombre_f, min(v, 0.0) if v is not None else None, x.get("limite_pct"), "%", expl))
    ra = lim.get("riesgo_abierto") or {}
    frenos.append(_freno("Riesgo abierto", _num(ra.get("valor_pct")), ra.get("limite_pct"), "%", "Suma del riesgo de lo abierto."))
    lv = pd.get("limites_vigentes") or {}
    if lv.get("max_posiciones"):
        frenos.append(_freno("Posiciones abiertas", float(len(abiertas)), lv["max_posiciones"], "",
                             f"Como mucho {lv['max_posiciones']}."))
    # Los rechazos de antes de la fase 3 no llevan «regla N ·»: se juntan con los nuevos del mismo motivo.
    v7 = ((por_que_no or {}).get("ventanas") or {}).get("7d") or {}
    try:
        from riesgo import regla_de
    except Exception:  # noqa: BLE001
        regla_de = None
    juntos = {}
    for motivo, n in v7.get("motivos") or []:
        m = str(motivo)
        if regla_de and not m.startswith("regla "):
            r = regla_de(m)
            if r is None and "stop" in m.lower():
                r = 5                       # «stop más lejos de lo permitido» (texto antiguo): regla del stop
            m = f"regla {r} · {m}" if r is not None else m
        juntos[m] = juntos.get(m, 0) + (n or 0)
    descartes = sorted(([m, n] for m, n in juntos.items()), key=lambda x: -x[1])
    avisos = []
    if pd.get("sin_stop"):
        avisos.append("Posiciones sin stop verificado: " + ", ".join(pd["sin_stop"]))
    if (por_que_no or {}).get("aviso"):
        avisos.append(f"{(por_que_no or {}).get('dias_sin_entradas')} días sin entradas.")
    sombra = {"texto": "Señales de estrategias que no operan en esta cuenta (solo se siguen para medirlas), últimos 7 días.",
              "motivos": [[m, n] for m, n in v7.get("motivos_sombra") or []], "n": v7.get("sombra")}
    try:
        import riesgo                       # solo para el texto de las reglas (no decide nada aquí)
        reglas = [f"{n}. {t}" for n, t in sorted(riesgo.REGLAS_SIMPLES.items())]
    except Exception:  # noqa: BLE001
        reglas = []
    hoy_usd = round(valor - ini_d, 2) if valor is not None and ini_d else None
    return _cuenta("principal", nombre, desc, pd.get("ts"), estado, valor, inicial, pico, curva, abiertas, cerradas,
                   estrategias, frenos, descartes, reglas, avisos, hoy=(hoy_usd, _pct(valor, ini_d)),
                   extra={"modo": pd.get("modo"), "ultima_entrada": (por_que_no or {}).get("ultima_entrada_ts"),
                          "propuestas_7d": v7.get("propuestas_operables"), "entradas_7d": v7.get("entradas"),
                          "sombra": sombra})


# ------------------------------------------------------------------------------------------------------ agresiva
def agresiva(ag, ahora=None):
    """ag = agresiva_estado.json (o /api/agresiva, que añade «sombra» y «referencia»)."""
    ahora = ahora or time.time()
    ag = ag if isinstance(ag, dict) else {}
    nombre, desc = NOMBRES["agresiva"]
    a = ag.get("agresiva") or {}
    crit = ag.get("criterios") or {}
    valor, inicial, pico = _num(a.get("equity_usd")), _num(a.get("inicial_usd")), _num(a.get("pico_usd"))
    curva = reducir_curva([[p[0], p[1]] for p in ag.get("curva") or [] if isinstance(p, (list, tuple)) and len(p) > 1])
    estado = _estado_cuenta(ag, a.get("estado"), a.get("motivo_pausa"))
    abiertas = []
    for s in ag.get("abiertas") or []:
        p = s.get("agresiva")
        if not p:
            continue                                   # solo la pierna de la cuenta (la gemela es una medida aparte)
        abiertas.append({"id": s.get("id"), "moneda": s.get("coin"), "lado": lado(s.get("lado")),
                         "estrategia": s.get("regla"), "entrada": _num(p.get("entrada")), "stop": _num(p.get("stop")),
                         "objetivo": _num((p.get("objetivos") or [None])[-1]) if p.get("objetivos") else None,
                         "precio": _num(p.get("precio") or p.get("marca")), "pnl_usd": _r(p.get("neto_usd"), 2),
                         "r": _r(p.get("r_actual"), 2), "riesgo_usd": None,
                         "desde": _seg(s.get("abierta_ms")), "hasta": None, "apalancamiento": p.get("apal"),
                         "liquidacion": _num(p.get("liq")), "objetivos_tocados": p.get("toc"),
                         "riesgo_pct": _r(p.get("riesgo_pct"), 2),
                         "velas": (s.get("velas") or {}).get("15m") or (s.get("velas") or {}).get("1m"),
                         "velas_seg": 900000 if (s.get("velas") or {}).get("15m") else 60000})
    cerradas = []
    for s in ag.get("cerradas") or []:
        p = s.get("agresiva")
        if not p:
            continue
        cerradas.append({"id": s.get("id"), "moneda": s.get("coin"), "lado": lado(s.get("lado")), "estrategia": s.get("regla"),
                         "desde": _seg(s.get("abierta_ms")), "hasta": _seg(p.get("cerrada_ms") or s.get("cerrada_ms")),
                         "pnl_usd": _r(p.get("pnl_usd"), 2), "r": _r(p.get("r"), 3), "salida": p.get("salida")})
    cerradas.sort(key=lambda c: c.get("hasta") or 0, reverse=True)
    pre = _prerregistro(ag.get("prerregistro"))
    ref = ag.get("referencia") or {}
    estrategias = [{"clave": "ruptura_15m", "nombre": NOMBRES_ESTRATEGIA["ruptura_15m"], "version": "v7",
                    "riesgo_pct": crit.get("riesgo_pct"), "opera": True,
                    "stats": estadistica([c for c in cerradas if c.get("estrategia") == "ruptura_15m"]),
                    "prerregistro": pre,
                    "referencia": {"texto": "Regla base sin filtros (mismas señales, solo mide)",
                                   "n": ref.get("n"), "uplift": (ref.get("uplift") or {}).get("r_media"),
                                   "ic90": ref.get("ic90")} if ref else None}]
    dia = _num(a.get("equity_dia_usd"))
    frenos = [
        _freno("Pérdida del día", min(_pct(valor, dia) or 0.0, 0.0) if dia else None,
               -crit["freno_diario_pct"] if crit.get("freno_diario_pct") else None, "%",
               "Sin entradas el resto del día UTC."),
        _freno("Caída desde el máximo", -(_caida(valor, pico) or 0.0) if pico else None,
               -crit["freno_caida_pct"] if crit.get("freno_caida_pct") else None, "%",
               f"Pausa de {crit.get('pausa_freno_h', 24)} h (una vez por etapa)."),
        _freno("Pérdida total (quiebra)", min(_pct(valor, inicial) or 0.0, 0.0) if inicial else None,
               -(100 - crit["quiebra_pct"]) if crit.get("quiebra_pct") else None, "%",
               "Por debajo del 10 % del inicial cierra y se para."),
        _freno("Posiciones abiertas", float(len(abiertas)), crit.get("max_abiertas"), "",
               f"Como mucho {crit.get('max_abiertas', 3)}."),
    ]
    motivos = {}
    for x in (ag.get("sombra") or {}).get("descartes") or ag.get("descartadas") or []:
        if not _reciente(x.get("t") or x.get("ts"), ahora, 7 * 86400):
            continue
        m = x.get("grupo") or str(x.get("motivo") or "otro").split(":")[0][:60]
        motivos[m] = motivos.get(m, 0) + 1
    descartes = sorted(([m, n] for m, n in motivos.items()), key=lambda x: -x[1])
    reglas = [
        f"Riesgo del {crit.get('riesgo_pct', 5)} % hasta el stop por operación; apalancamiento hasta "
        f"{crit.get('apalancamiento', 20)}× recortado al máximo de la moneda.",
        f"Stop de 1,5 ATR (entre {crit.get('stop_min_pct', 0.8)} % y {crit.get('stop_max_pct', 3)} %); se opera solo con stop ≥ 2 %.",
        "Cinco objetivos (0,5 / 1 / 1,5 / 2 / 3 R, 20 % cada uno); stop a la entrada tras el primero; cierre a las 48 h.",
        f"Como mucho {crit.get('max_abiertas', 3)} abiertas; universo de las monedas de más volumen.",
        f"Frenos: −{crit.get('freno_diario_pct', 15)} % en el día, −{crit.get('freno_caida_pct', 50)} % desde el máximo y "
        f"quiebra por debajo del {crit.get('quiebra_pct', 10)} % del inicial.",
    ]
    avisos = [x.get("mensaje") or str(x) for x in (ag.get("alertas") or [])[:5]]
    som = ag.get("sombra") or {}
    sombra = None
    if som:
        g = som.get("grupos") or {}
        sombra = {"texto": "La regla base sin filtros, medida con las mismas señales (1x, solo mide; no es dinero).",
                  "grupos": [["Lo que la versión actual opera", g.get("pasa") or {}],
                             ["Lo que sus filtros quitan", g.get("filtradas") or {}],
                             ["Todas las señales", som.get("total") or {}]],
                  "abiertas": som.get("n_referencias_abiertas"),
                  "cerradas": [{"moneda": c.get("coin"), "lado": lado(c.get("lado")), "estrategia": c.get("regla"),
                                "hasta": _seg(c.get("cerrada_ms")), "r": _r(c.get("r"), 3),
                                "opera": bool(c.get("pasa_filtros")), "filtro": c.get("filtro")}
                               for c in (som.get("referencias_cerradas") or [])[:40]]}
    hoy = (round(valor - dia, 2) if valor is not None and dia else None, _pct(valor, dia))
    return _cuenta("agresiva", nombre, desc, ag.get("ts"), estado, valor, inicial, pico, curva, abiertas, cerradas,
                   estrategias, frenos, descartes, reglas, avisos, hoy=hoy, caida_max=a.get("caida_max_pct"),
                   extra={"universo": ag.get("universo") or [], "etapa": (ag.get("etapa") or {}).get("n"), "sombra": sombra})


# ----------------------------------------------------------------------------------------------------------- TMI
def tmi(t, ahora=None):
    """t = tmi_estado.json."""
    ahora = ahora or time.time()
    t = t if isinstance(t, dict) else {}
    nombre, desc = NOMBRES["tmi"]
    c = t.get("cuenta") or {}
    ce = t.get("config_ejecucion") or {}
    valor, inicial = _num(c.get("equity_usd")), _num(c.get("inicial_usd"))
    curva = reducir_curva(t.get("curva"))
    pico = max([v for _, v in curva] + ([valor] if valor is not None else []), default=None)
    estado = _estado_cuenta(t, c.get("estado"), c.get("motivo_pausa"))
    abiertas = []
    for p in t.get("abiertas") or []:
        riesgo_usd = _num(p.get("riesgo_usd"))
        abiertas.append({"id": p.get("id"), "moneda": p.get("coin"), "lado": lado(p.get("lado")), "estrategia": "tmi_15m",
                         "entrada": _num(p.get("entrada")), "stop": _num(p.get("stop")), "objetivo": _num(p.get("tgt")),
                         "precio": _num(p.get("marca")), "pnl_usd": _r(p.get("pnl_usd"), 2), "r": _r(p.get("r_abierta"), 2),
                         "riesgo_usd": _r(riesgo_usd, 2), "desde": _seg(p.get("t_entrada")), "hasta": None,
                         "apalancamiento": p.get("apal"), "en_breakeven": p.get("be"),
                         "velas": p.get("velas"), "velas_seg": 900000})
    cerradas = []
    for p in t.get("cerradas") or []:
        cerradas.append({"id": p.get("id"), "moneda": p.get("coin"), "lado": lado(p.get("lado")), "estrategia": "tmi_15m",
                         "desde": _seg(p.get("t_entrada")), "hasta": _seg(p.get("t_salida")),
                         "pnl_usd": _r(p.get("pnl_usd"), 2), "r": _r(p.get("r"), 3), "salida": p.get("salida")})
    cerradas.sort(key=lambda x: x.get("hasta") or 0, reverse=True)
    estrategias = [{"clave": "tmi_15m", "nombre": NOMBRES_ESTRATEGIA["tmi_15m"], "version": "ORIGINAL",
                    "riesgo_pct": ce.get("riesgo_pct"), "opera": True, "stats": estadistica(cerradas),
                    "prerregistro": _prerregistro(t.get("prerregistro"))}]
    hoy_usd, hoy_pct = _cambio_hoy(curva, valor, ahora)
    frenos = [
        _freno("Pérdida del día", min(hoy_pct or 0.0, 0.0) if hoy_pct is not None else None,
               -ce["freno_diario_pct"] if ce.get("freno_diario_pct") else None, "%", "Sin entradas el resto del día UTC."),
        _freno("Caída desde el máximo", -(_caida(valor, pico) or 0.0) if pico else None,
               -ce["freno_caida_pct"] if ce.get("freno_caida_pct") else None, "%",
               f"Pausa de {ce.get('pausa_freno_h', 24)} h."),
        _freno("Posiciones abiertas", float(len(abiertas)), ce.get("max_abiertas"), "",
               f"Como mucho {ce.get('max_abiertas', 3)}."),
    ]
    motivos = {}
    for s in t.get("senales") or []:
        if s.get("estado") in ("descartada", "rechazada_global", "no_ejecutada") and _reciente(s.get("t"), ahora, 7 * 86400):
            m = str(s.get("motivo") or s.get("estado"))[:60]
            motivos[m] = motivos.get(m, 0) + 1
    descartes = sorted(([m, n] for m, n in motivos.items()), key=lambda x: -x[1])
    reglas = [
        "Preset ORIGINAL del indicador, sin tocar (paridad con TradingView sin demostrar).",
        f"Riesgo del {ce.get('riesgo_pct', 0.5)} % por operación; apalancamiento hasta {ce.get('apalancamiento', 10)}×.",
        f"Como mucho {ce.get('max_abiertas', 3)} abiertas; costes y deslizamiento como la agresiva.",
        f"Frenos: −{ce.get('freno_diario_pct', 15)} % en el día y −{ce.get('freno_caida_pct', 50)} % desde el máximo.",
    ]
    avisos = [x.get("mensaje") or str(x) for x in (t.get("alertas") or [])[:5]]
    ri = t.get("resumen_indicador") or {}
    sombra = {"texto": "El indicador tal cual (R teórica de TradingView) frente a lo que ejecuta la cuenta con costes.",
              "grupos": [["Indicador (teórico)", ri], ["Cuenta (con costes)", t.get("resumen") or {}]],
              "senales": [{"moneda": s.get("coin"), "lado": lado(s.get("lado")), "hasta": _seg(s.get("t")),
                           "estado": s.get("estado"), "motivo": s.get("motivo")} for s in (t.get("senales") or [])[-30:][::-1]]}
    return _cuenta("tmi", nombre, desc, t.get("ts"), estado, valor, inicial, pico, curva, abiertas, cerradas, estrategias,
                   frenos, descartes, reglas, avisos, hoy=(hoy_usd, hoy_pct), caida_max=c.get("caida_max_pct"),
                   extra={"sombra": sombra})


# ---------------------------------------------------------------------------------------------------------- común
def _reciente(t, ahora, ventana):
    s = _seg(t)
    return s is not None and ahora - s <= ventana


def _estado_cuenta(d, estado_cuenta, motivo_pausa):
    if not d.get("ts"):
        return {"codigo": "sin_datos", "texto": "Sin datos", "motivo": None}
    if d.get("estado") not in (None, "activo"):
        return {"codigo": "parada", "texto": "Motor parado", "motivo": d.get("motivo")}
    if estado_cuenta in ("pausa", "en_pausa", "pausada") or motivo_pausa:
        return {"codigo": "pausa", "texto": "En pausa", "motivo": motivo_pausa}
    if estado_cuenta in ("quiebra", "quebrada"):
        return {"codigo": "parada", "texto": "En quiebra", "motivo": motivo_pausa}
    return {"codigo": "activa", "texto": "Operando", "motivo": None}


def _cuenta(id_, nombre, desc, ts, estado, valor, inicial, pico, curva, abiertas, cerradas, estrategias, frenos,
            descartes, reglas, avisos, hoy=(None, None), caida_max=None, extra=None):
    # La curva termina en la MISMA cifra que se enseña (con su redondeo): sin «caída falsa» al final del gráfico.
    curva = [list(p) for p in curva]
    if valor is not None and curva:
        fin = max(curva[-1][0], _seg(ts) or curva[-1][0])
        if fin == curva[-1][0]:
            curva[-1][1] = round(valor, 2)
        else:
            curva.append([fin, round(valor, 2)])
    pico_real = max(x for x in (pico, valor, max((v for _, v in curva), default=None)) if x is not None) \
        if any(x is not None for x in (pico, valor)) or curva else None
    d = {"id": id_, "nombre": nombre, "descripcion": desc, "ts": _seg(ts), "estado": estado,
         "valor": _r(valor, 2), "inicial": _r(inicial, 2),
         "rend_usd": round(valor - inicial, 2) if valor is not None and inicial is not None else None,
         "rend_pct": _pct(valor, inicial), "hoy_usd": hoy[0], "hoy_pct": hoy[1], "pico": _r(pico_real, 2),
         "caida_pct": _caida(valor, pico_real), "caida_max_pct": _r(caida_max, 2),
         "curva": curva, "abiertas": abiertas, "cerradas": cerradas[:MAX_CERRADAS], "stats": estadistica(cerradas),
         "estrategias": estrategias, "frenos": frenos, "descartes": descartes[:12], "reglas": reglas,
         "avisos": [a for a in avisos if a]}
    d.update(extra or {})
    return d


def resumen(cuenta):
    """La tarjeta de una cuenta para la portada (sin la historia completa)."""
    if not isinstance(cuenta, dict):
        return None
    pre = [dict(e["prerregistro"], estrategia=e.get("nombre")) for e in cuenta.get("estrategias") or []
           if isinstance(e.get("prerregistro"), dict)]
    return {k: cuenta.get(k) for k in ("id", "nombre", "descripcion", "ts", "estado", "valor", "inicial", "rend_usd",
                                        "rend_pct", "hoy_usd", "hoy_pct", "caida_pct", "stats", "avisos")} | {
        "abiertas": len(cuenta.get("abiertas") or []), "curva": reducir_curva(cuenta.get("curva"), 90),
        "prerregistros": [{k: p.get(k) for k in ("clave", "estrategia", "n", "muestra", "estado")} for p in pre],
        "frenos_en_aviso": [f["nombre"] for f in cuenta.get("frenos") or [] if f.get("estado") in ("aviso", "mal")]}
