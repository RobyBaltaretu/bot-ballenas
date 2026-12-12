"""Réplica del piloto real (29/11/2026, pedida por Roberto): de las operaciones del SIMULADO, cuáles habría podido abrir
el piloto real y con qué resultado. SOLO MIDE: no decide, no cambia nada y ninguna ruta de decisión lo usa (por eso está
en promocion.ARCHIVOS_SIN_EFECTO). Lo muestra el panel (Operaciones → Piloto real).

Tres niveles, de menos a más parecido al real:
  1. «universo»: las operaciones del simulado en los mercados de piloto_real.mercados (hoy BTC, ETH y SOL), tal cual.
  2. «con_limites»: lo mismo, recorrido en orden cronológico con lo que haría el real (RA-03, 30/11/2026):
     - el TAMAÑO de cada operación con riesgo.dimensionar y riesgo.limites_efectivos en modo real (los de piloto_real y
       riesgo.TECHOS_REAL, gana el más prudente): incluye el margen máximo por operación, el margen libre, los
       escenarios de stop severo y de stop a precio límite, y la orden mínima de Hyperliquid. Si no cabe, no entra;
     - los controles agregados del real (riesgo.comprobar_agregados): posiciones, mismo lado, riesgo abierto y
       exposición por mercado, bruta y neta;
     - los frenos de riesgo.bloqueos_duros: pérdida del día, de la semana, caída desde el máximo, operaciones por día y
       pausa tras una racha de pérdidas (gestor), y la parada por pérdida máxima del piloto: al llegar, lo que siga
       abierto se da por cerrado en ese momento (resultado desconocido).
     El valor de la cuenta del piloto empieza en capital_max_usd y se mueve con lo REALIZADO de sus operaciones; para el
     tamaño se limita a capital_max_usd, como bot.equity() en real. El resultado de cada operación es su R del simulado
     por el riesgo hasta el stop que le habría dado el real.
  3. «reglas_real»: además, solo las vías que existen en real (desde ADR-001, la estrategia por su estado: en simulado
     «configuracion» y en real «promocion»; antes, el cerebro con modelo aprobado o, sin cerebro, la memoria) y solo
     estrategias promovidas a real_habilitado. La liga no existe en real. La exploración (del cerebro y amplia) y la cartera de funding no
     existen en real.

Lo que NO replica (NO_REPLICA, se muestra en el panel): lo no realizado (los frenos y la parada solo ven lo cerrado,
porque no hay precios de cada instante), el funding previsto y la horquilla en el tamaño, el desplome conjunto
(comprobar_salto), la exposición ponderada por beta, los filtros de entrada (costes, datos, conciliación…), el precio,
el deslizamiento y las comisiones reales (son los del simulado, sin calibrar), y que con otros límites el bot habría
tenido otros huecos y quizá otras operaciones."""

import math
from datetime import datetime, timedelta, timezone

import riesgo

# F1-07 (A1-Q-012): desde ADR-001 (30/11/2026) lo que abre en real es una estrategia promovida por su ESTADO
# (PILOTO_REAL); en simulado, la misma estrategia figura como «configuracion» (SIMULADO_VALIDACION). La liga no existe
# en real. «cerebro» y «memoria» quedan para las operaciones anteriores a ADR-001.
VIAS_REAL = ("configuracion", "promocion", "cerebro", "memoria")
NIVELES = ("universo", "con_limites", "reglas_real")
# Datos del mercado que el ledger no guarda por operación. Con apalancamiento ≤ 2× el máximo de la moneda solo mueve la
# distancia a la liquidación (≥ 47 % con 20×), y 4 decimales de tamaño apenas cambian el nocional.
APAL_MAX_MERCADO = 20
SZ_DECIMALES = 4
# F2-07 (A1-Q-009): escenario fijo de desplome. comprobar_salto supone que cada stop llena a su precio límite (disparo ±
# 10 %); un salto mayor no está cubierto. La réplica MIDE (no descarta) cuánto se perdería si el precio saltara este % en
# contra de todas las posiciones del mismo lado a la vez.
SALTO_FIJO_PCT = 20.0
DESCARTES = ("piloto_parado", "perdida_diaria", "perdida_semanal", "caida_maxima", "max_operaciones_dia", "pausa_racha",
             "sin_hueco", "mismo_lado", "riesgo_abierto", "exposicion", "tamano", "sin_stop")
NO_REPLICA = [
    "lo no realizado: los frenos del día, de la semana, la caída máxima y la parada solo ven lo ya cerrado (no hay "
    "precios de cada instante); el real usa el valor de la cuenta con lo abierto, así que frenaría antes en una racha",
    "el funding previsto y la horquilla en el cálculo del tamaño (el real los suma al coste y abre algo más pequeño)",
    "el límite de desplome conjunto (riesgo.comprobar_salto) y la exposición ponderada por beta frente a BTC (el "
    "escenario de un salto fijo del 20 % se mide aparte, en «salto_fijo»)",
    "los filtros de entrada que no son de riesgo (costes excesivos, datos frescos, conciliación, enfriamiento…)",
    "el precio, el deslizamiento y las comisiones: son los del simulado, sin calibrar con ejecuciones reales",
    "con otros límites el bot habría tenido otros huecos libres y quizá habría abierto operaciones que aquí no aparecen",
]


def _ts(v):
    if v is None or isinstance(v, (int, float)):
        return v
    try:
        return datetime.fromisoformat(str(v).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def contexto_real(piloto, techos, cfg=None):
    """(cfg en modo real, límites efectivos) para dimensionar como el real. cfg: la configuración del bot tal como está
    en config.json (lo que falte se toma de configuracion.DEFECTOS, como hace el bot al validar). Nunca modifica la que
    recibe."""
    import configuracion
    c = configuracion._fusionar(configuracion.DEFECTOS, cfg or {})
    c["modo"] = "real"
    c["piloto_real"] = dict(c.get("piloto_real") or {}, **(piloto or {}))
    r = riesgo.limites_efectivos(c)
    for k, techo in (techos or {}).items():
        if k in r and isinstance(techo, (int, float)):
            r[k] = min(r[k], techo)
    return c, r


def limites(piloto, techos, r=None):
    """Los límites que aplicaría el real: el más prudente entre piloto_real y TECHOS_REAL (y, con r, los efectivos)."""
    p, t = piloto or {}, techos or {}

    def menor(clave_p, clave_t=None, defecto=None):
        vals = [x for x in (p.get(clave_p), t.get(clave_t or clave_p), (r or {}).get(clave_p))
                if isinstance(x, (int, float))]
        return min(vals) if vals else defecto

    salida = {"mercados": list(p.get("mercados") or []),
              "capital_usd": float(p.get("capital_max_usd") or 0) or None,
              "riesgo_pct": menor("riesgo_por_operacion_pct"),
              "riesgo_abierto_pct": menor("riesgo_abierto_max_pct"),
              "max_posiciones": menor("max_posiciones_abiertas"),
              "apalancamiento_max": menor("apalancamiento_max"),
              "perdida_diaria_pct": menor("perdida_diaria_max_pct"),
              "perdida_max_usd": p.get("perdida_max_usd")}
    if r:
        salida.update(perdida_semanal_pct=r.get("perdida_semanal_max_pct"), caida_max_pct=r.get("drawdown_max_pct"),
                      max_operaciones_dia=r.get("max_operaciones_dia"),
                      margen_max_por_operacion_pct=r.get("margen_max_por_operacion_pct"),
                      max_mismo_lado=r.get("max_mismo_lado"),
                      pausa_tras_perdidas_seguidas=r.get("pausa_tras_perdidas_seguidas"),
                      minutos_pausa_tras_racha=r.get("minutos_pausa_tras_racha"))
    return salida


def _en_universo(moneda, mercados):
    return "*" in mercados or moneda in mercados


def _distancia_stop(op):
    """Distancia relativa del stop inicial (riesgo / nocional). None si no se puede saber."""
    # F1-06 (A1-Q-007): con la entrada ORIGINAL (1 R es el riesgo de la entrada original; la ampliación es aparte).
    pe = op.get("precio_entrada_original") or op.get("precio_medio_entrada")
    te = op.get("tam_entrada_original") or op.get("tam_entrada")
    rr = op.get("riesgo_inicial_usd")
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
                      "precio": o.get("precio_medio_entrada"), "distancia_stop": _distancia_stop(o)})
    filas.sort(key=lambda f: f["abierta_ts"])
    return filas


def _inicio_dia(ts):
    return datetime.fromtimestamp(ts, timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0).timestamp()


def _inicio_semana(ts):
    d = datetime.fromtimestamp(ts, timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    return (d - timedelta(days=d.weekday())).timestamp()           # lunes 00:00 UTC (semana ISO, como riesgo.ventana_utc)


def _motivo_agregado(texto):
    if "misma dirección" in texto:
        return "mismo_lado"
    if "posiciones abiertas" in texto:
        return "sin_hueco"
    if "riesgo abierto" in texto:
        return "riesgo_abierto"
    return "exposicion"


def _recorrer(filas, lim, c_real, r):
    """Recorre en orden cronológico aplicando el tamaño, los controles y los frenos del real.
    Devuelve (aceptadas, descartes, parado_ts, salto_fijo)."""
    capital = lim["capital_usd"] or 0.0
    perdida_max = lim["perdida_max_usd"]
    aceptadas, abiertas = [], []
    descartes = {k: 0 for k in DESCARTES}
    curva = []                                    # [(ts del cierre, valor de la cuenta tras él)]
    st = {"realizado": 0.0, "maximo": capital, "perdidas_seguidas": 0, "pausa_hasta": 0.0, "parado_ts": None}

    def valor_antes(ts):
        """Valor de la cuenta (realizado) justo antes de ts."""
        v = capital
        for t, x in curva:
            if t < ts:
                v = x
        return v

    def cerrar_hasta(ts):
        for a in sorted((a for a in abiertas if a["estado"] == "cerrada" and a["cerrada_ts"] is not None
                         and a["cerrada_ts"] <= ts), key=lambda a: a["cerrada_ts"]):
            if a not in abiertas:                 # ya cerrada por la parada
                continue
            abiertas.remove(a)
            pnl = a.get("pnl_piloto")
            if pnl is not None:
                st["realizado"] += pnl
                curva.append((a["cerrada_ts"], capital + st["realizado"]))
                st["maximo"] = max(st["maximo"], capital + st["realizado"])
                n = r.get("pausa_tras_perdidas_seguidas") or 0
                if pnl < 0:
                    st["perdidas_seguidas"] += 1
                    if n and st["perdidas_seguidas"] >= n:
                        st["pausa_hasta"] = a["cerrada_ts"] + (r.get("minutos_pausa_tras_racha") or 0) * 60
                        st["perdidas_seguidas"] = 0
                else:
                    st["perdidas_seguidas"] = 0
            if st["parado_ts"] is None and perdida_max and st["realizado"] <= -abs(perdida_max) + 1e-9:
                st["parado_ts"] = a["cerrada_ts"]
                for b in abiertas:                # el real lo cierra todo al llegar a la pérdida máxima
                    b.update(estado="cerrada", cerrada_ts=st["parado_ts"], r_neto=None, pnl_piloto=None,
                             cerrada_por="parada_piloto")
                abiertas.clear()

    for f in filas:
        ahora = f["abierta_ts"]
        cerrar_hasta(ahora)
        if st["parado_ts"] is not None:
            descartes["piloto_parado"] += 1
            continue
        valor = capital + st["realizado"]
        dia, semana = _inicio_dia(ahora), _inicio_semana(ahora)
        ini_d, ini_s = valor_antes(dia), valor_antes(semana)
        motivo = None
        if lim["perdida_diaria_pct"] and ini_d and (valor / ini_d - 1) * 100 <= -lim["perdida_diaria_pct"] + 1e-9:
            motivo = "perdida_diaria"
        elif r.get("perdida_semanal_max_pct") and ini_s and \
                (valor / ini_s - 1) * 100 <= -r["perdida_semanal_max_pct"] + 1e-9:
            motivo = "perdida_semanal"
        elif r.get("drawdown_max_pct") and st["maximo"] and \
                (1 - valor / st["maximo"]) * 100 >= r["drawdown_max_pct"] - 1e-9:
            motivo = "caida_maxima"
        elif r.get("max_operaciones_dia") and \
                sum(1 for a in aceptadas if a["abierta_ts"] >= dia) >= r["max_operaciones_dia"]:
            motivo = "max_operaciones_dia"
        elif ahora < st["pausa_hasta"]:
            motivo = "pausa_racha"
        if motivo:
            descartes[motivo] += 1
            continue
        d = f["distancia_stop"]
        if not d or not f["precio"]:
            descartes["sin_stop"] += 1
            continue
        eq = min(valor, capital)                  # bot.equity(): en real, como mucho capital_max_usd
        libre = min(valor - sum(a["margen"] for a in abiertas), capital)
        dim = riesgo.dimensionar(eq, libre, f["precio"], d * 100, SZ_DECIMALES, APAL_MAX_MERCADO, c_real, limites=r)
        if not dim["ok"]:
            descartes["tamano"] += 1
            continue
        motivos = riesgo.comprobar_agregados({"moneda": f["moneda"], "lado": f["lado"], "notional": dim["notional"],
                                              "riesgo_usd": dim["riesgo_usd"]}, abiertas, [], eq, c_real, limites=r)
        if motivos:
            descartes[_motivo_agregado(motivos[0])] += 1
            continue
        riesgo_stop = dim["riesgo_stop_usd"]
        reducida = dim["riesgo_usd"] < dim["riesgo_permitido_usd"] * 0.99
        limitado = None
        if reducida:
            # cota de cada escenario de stop = presupuesto / pérdida por USD de nocional; si el nocional queda por
            # debajo de todas, lo limitó el margen (máximo por operación o margen libre)
            cotas = [dim["presupuestos_usd"][k] / (dim["escenarios_usd"][k] / dim["notional"])
                     for k in dim["presupuestos_usd"] if dim["escenarios_usd"].get(k)]
            limitado = "margen" if cotas and dim["notional"] < min(cotas) * 0.99 else dim["limitado_por"]
        a = dict(f, riesgo_pct=round(riesgo_stop / eq * 100, 4) if eq else None, riesgo_usd=dim["riesgo_usd"],
                 notional=dim["notional"], margen=dim["margen"], apalancamiento=dim["apalancamiento"],
                 reducida_apalancamiento=reducida, limitado_por=limitado,
                 pnl_piloto=(f["r_neto"] * riesgo_stop) if f["r_neto"] is not None else None)
        aceptadas.append(a)
        abiertas.append(a)
        mismo = [b for b in abiertas if b["lado"] == f["lado"]]
        taker = ((c_real.get("comisiones") or {}).get("taker_pct") or 0) / 100
        perdida = sum(b["notional"] * (SALTO_FIJO_PCT / 100 + taker * (1 - SALTO_FIJO_PCT / 100)) for b in mismo)
        pct = perdida / eq * 100 if eq else None
        if pct is not None:
            st["salto_max_pct"] = max(st.get("salto_max_pct") or 0.0, pct)
            limite = r.get("riesgo_salto_max_pct")
            if limite and pct > limite + 1e-9:
                st["salto_excede"] = st.get("salto_excede", 0) + 1
    cerrar_hasta(math.inf)                        # la parada también puede llegar después de la última apertura
    salto = {"salto_pct": SALTO_FIJO_PCT, "peor_perdida_pct": round(st.get("salto_max_pct") or 0.0, 2),
             "limite_pct": r.get("riesgo_salto_max_pct"), "aperturas_por_encima": st.get("salto_excede", 0),
             "nota": f"si el precio saltara un {SALTO_FIJO_PCT:g} % en contra de todas las posiciones del mismo lado a la "
                     "vez (sin que llenen sus stops), en el peor momento; solo mide: el real no tiene este control"}
    return aceptadas, descartes, st["parado_ts"], salto


def _nivel(lista, campo_pnl, descartes=None, parado_ts=None, salto=None):
    por_via, por_moneda = {}, {}
    for o in lista:
        por_via.setdefault(o["via"], []).append(o)
        por_moneda.setdefault(o["moneda"] or "—", []).append(o)
    salida = dict(_estadistica(lista, campo_pnl),
                  por_via={k: _estadistica(v, campo_pnl) for k, v in sorted(por_via.items())},
                  por_moneda={k: _estadistica(v, campo_pnl) for k, v in sorted(por_moneda.items())},
                  operaciones=[{k: o.get(k) for k in ("trade_id", "moneda", "lado", "estrategia", "via", "estado",
                                                      "abierta_ts", "cerrada_ts", "r_neto", campo_pnl,
                                                      "riesgo_pct", "reducida_apalancamiento", "limitado_por",
                                                      "cerrada_por")}
                               for o in lista[-50:]])
    if descartes is not None:
        salida["descartadas"] = descartes
        salida["reducidas_apalancamiento"] = sum(1 for o in lista if o.get("reducida_apalancamiento"))
        salida["cerradas_por_parada"] = sum(1 for o in lista if o.get("cerrada_por") == "parada_piloto")
        salida["parado_ts"] = parado_ts
    if salto is not None:
        salida["salto_fijo"] = salto
    return salida


def calcular(ops, piloto, techos, promovidas=(), desde=0.0, cfg=None):
    """ops: operaciones de ledger.operaciones() (valores). piloto: config["piloto_real"]. techos: riesgo.TECHOS_REAL.
    promovidas: estrategias con etapa real_habilitado vigente. desde: última puesta a cero del simulado.
    cfg: configuración completa del bot (comisiones, riesgo, órdenes); sin ella, configuracion.DEFECTOS."""
    c_real, r = contexto_real(piloto, techos, cfg)
    lim = limites(piloto, techos, r)
    filas = _filas(ops, desde)
    dentro = [f for f in filas if _en_universo(f["moneda"], lim["mercados"])]
    fuera = [f for f in filas if not _en_universo(f["moneda"], lim["mercados"])]
    con_lim, desc, parado, salto = _recorrer(dentro, lim, c_real, r)
    elegibles = [f for f in dentro if f["via"] in VIAS_REAL and f["estrategia"] in set(promovidas)]
    real, desc_r, parado_r, salto_r = _recorrer(elegibles, lim, c_real, r)
    fechas = [f["abierta_ts"] for f in filas]
    return {"desde": desde or None, "primera_ts": min(fechas) if fechas else None,
            "ultima_ts": max(fechas) if fechas else None, "limites": lim,
            "promovidas": sorted(promovidas), "vias_real": list(VIAS_REAL),
            "simulado_total": _estadistica(filas, "pnl_simulado"),
            "fuera_universo": _estadistica(fuera, "pnl_simulado"),
            "universo": _nivel(dentro, "pnl_simulado"),
            "con_limites": _nivel(con_lim, "pnl_piloto", desc, parado, salto),
            "reglas_real": dict(_nivel(real, "pnl_piloto", desc_r, parado_r, salto_r),
                                fuera_por_via=sum(1 for f in dentro if f["via"] not in VIAS_REAL),
                                fuera_por_promocion=sum(1 for f in dentro if f["via"] in VIAS_REAL
                                                        and f["estrategia"] not in set(promovidas))),
            "no_replica": list(NO_REPLICA),
            "nota": ("Solo mide. El tamaño de cada operación es el que calcularía el real (riesgo.dimensionar con sus "
                     "límites); los frenos y la parada usan solo lo REALIZADO, no el valor de la cuenta con lo abierto. "
                     "Con menos de 30 cerradas nada es concluyente.")}
