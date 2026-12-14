"""
Herramientas de validación del laboratorio (funciones puras, sin red, probadas en tests/).

Objetivo: que un resultado del laboratorio sea difícil de engañar.
  - Sin fugas: los parámetros se eligen solo con datos ANTERIORES al tramo que se evalúa, y se PURGAN las
    operaciones de entrenamiento que seguían abiertas cuando empieza el tramo de prueba (más un EMBARGO).
  - Walk-forward: varios tramos de prueba consecutivos, cada uno con parámetros elegidos antes.
  - Holdout final: el último tramo no se usa para nada hasta el final y se cuenta cuántas veces se ha mirado.
  - Pruebas múltiples: el umbral de t es el valor crítico de una t de Student de UNA cola con n−1 grados de
    libertad al nivel α/k (Bonferroni), donde k es el número EFECTIVO de variantes probadas desde siempre
    (laboratorio + investigación, registro en laboratorio_variantes.json), no solo las de esta ejecución.
  - Purga en TODAS las particiones: una operación solo cuenta en un tramo si abre Y cierra dentro de él (con un
    embargo antes del final): ningún resultado usa precios de la partición siguiente (ni del holdout).
  - Holdout de UN SOLO USO por experimento: laboratorio_holdout.json guarda hasta dónde se ha mirado ya. Solo
    los datos posteriores cuentan como confirmación independiente; si no hay bastantes, el resultado se degrada
    a 'exploratorio' (nunca 'supera').
  - Muestra insuficiente, línea base vacía o insuficiente, holdout corto o datos que faltan -> 'no_evaluable'.
  - Bootstrap por bloques: intervalo de confianza de la media respetando que las operaciones seguidas se parecen.
  - Líneas base: entrada aleatoria con la misma gestión y "siempre largo".
  - Estrés de costes en ESCENARIOS explícitos y reproducibles (costes ×2, deslizamiento ×3, huecos en stops,
    combinado), no un multiplicador opaco.
  - Universo en el momento: solo cuentan operaciones en monedas que ERAN líquidas entonces.
  - Meseta de parámetros (17/11/2026, idea de tick-stock-panel): los parámetros elegidos no pueden ser un PICO
    aislado; sus vecinos en la rejilla (un parámetro movido un paso) deben rendir parecido fuera de muestra.

Nada de aquí autoriza dinero real: el resultado es evidencia para promocion.py.
"""

import hashlib
import json
import math
import random
from statistics import NormalDist


# ============================================================ particiones
def particionar(t0, t1, pliegues=5, fraccion_holdout=0.15, fraccion_inicial=0.4):
    """Tramos walk-forward sobre [t0, t1).
    - holdout: el último 'fraccion_holdout' del periodo.
    - Antes del holdout: un primer bloque solo de entrenamiento ('fraccion_inicial') y luego 'pliegues' tramos
      de prueba consecutivos. Cada tramo se entrena con TODO lo anterior (ventana creciente).
    Devuelve {"pliegues": [(inicio_prueba, fin_prueba)], "holdout": (inicio, fin)}."""
    if not t1 > t0 or pliegues < 1 or not 0 < fraccion_holdout < 0.5:
        raise ValueError("partición imposible")
    inicio_holdout = t1 - (t1 - t0) * fraccion_holdout
    inicio_pruebas = t0 + (inicio_holdout - t0) * fraccion_inicial
    paso = (inicio_holdout - inicio_pruebas) / pliegues
    tramos = [(inicio_pruebas + k * paso, inicio_pruebas + (k + 1) * paso) for k in range(pliegues)]
    return {"pliegues": tramos, "holdout": (inicio_holdout, t1)}


def entrenamiento_purgado(trades, inicio_prueba, embargo_seg):
    """Operaciones utilizables para elegir parámetros antes de 'inicio_prueba': abrieron antes y ya estaban
    CERRADAS (con margen de embargo) cuando empieza la prueba. Así ninguna mira datos del tramo de prueba."""
    limite = inicio_prueba - embargo_seg
    return [t for t in trades if t["t"] < limite and t.get("cierre_ts", t["t"]) <= limite]


def en_tramo_purgado(trades, inicio, fin, embargo_seg=0):
    """Operaciones que ABREN en [inicio, fin) y CIERRAN antes de fin − embargo. Una operación que cruza el
    límite usaría precios de la partición siguiente: se purga (no se cuenta en ninguna de las dos)."""
    limite = fin - embargo_seg
    return [t for t in trades if inicio <= t["t"] < fin and t.get("cierre_ts", t["t"]) <= limite]


# ============================================================ estadística
def media(xs):
    return sum(xs) / len(xs) if xs else None


def estadistico_t(xs):
    if len(xs) < 2:
        return 0.0
    m = media(xs)
    d = math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))
    return m / (d / math.sqrt(len(xs))) if d else 0.0


def _beta_incompleta(a, b, x):
    """Beta incompleta regularizada I_x(a, b) (fracción continua de Lentz; Numerical Recipes)."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    ln_beta = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x)
    if x > (a + 1) / (a + b + 2):
        return 1.0 - _beta_incompleta(b, a, 1 - x)
    tiny = 1e-300
    c, d = 1.0, 1.0 - (a + b) * x / (a + 1)
    d = 1.0 / (d if abs(d) > tiny else tiny)
    f = d
    for m in range(1, 400):
        m2 = 2 * m
        num = m * (b - m) * x / ((a + m2 - 1) * (a + m2))
        d = 1.0 + num * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + num / c if abs(c) > tiny else tiny
        f *= d * c
        num = -(a + m) * (a + b + m) * x / ((a + m2) * (a + m2 + 1))
        d = 1.0 + num * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + num / c if abs(c) > tiny else tiny
        delta = d * c
        f *= delta
        if abs(delta - 1.0) < 1e-12:
            break
    return math.exp(ln_beta) * f / a


def t_cdf(t, gl):
    """Función de distribución de una t de Student con 'gl' grados de libertad."""
    x = gl / (gl + t * t)
    p = 0.5 * _beta_incompleta(gl / 2, 0.5, x)
    return 1 - p if t > 0 else p


def t_critico(gl, alfa_una_cola):
    """Valor t tal que P(T > t) = alfa (una cola). gl infinito o enorme -> normal."""
    if gl is None or gl > 1e6:
        return NormalDist().inv_cdf(1 - alfa_una_cola)
    gl = max(1, int(gl))
    lo, hi = 0.0, 1.0
    while 1 - t_cdf(hi, gl) > alfa_una_cola and hi < 1e7:
        hi *= 2
    for _ in range(200):
        mid = (lo + hi) / 2
        if 1 - t_cdf(mid, gl) > alfa_una_cola:
            lo = mid
        else:
            hi = mid
    return hi


def t_requerido(n_variantes, alfa=0.05, n_ops=None):
    """Umbral de t de UNA cola: Student-t con n_ops − 1 grados de libertad al nivel alfa / n_variantes
    (Bonferroni). Sin n_ops se usa la normal (equivale a muestra muy grande; menos exigente)."""
    n = max(1, int(n_variantes))
    gl = (n_ops - 1) if n_ops and n_ops > 1 else None
    return t_critico(gl, alfa / n)


def bootstrap_bloques(xs, bloque=10, iteraciones=1000, semilla=12345, nivel=0.90):
    """IC de la media con bootstrap de bloques móviles (respeta la dependencia entre operaciones seguidas)."""
    n = len(xs)
    if n < max(10, bloque):
        return None
    rng = random.Random(semilla)
    b = max(1, min(bloque, n))
    medias = []
    for _ in range(iteraciones):
        muestra = []
        while len(muestra) < n:
            i = rng.randrange(0, n - b + 1)
            muestra.extend(xs[i:i + b])
        medias.append(sum(muestra[:n]) / n)
    medias.sort()
    lo = medias[int((1 - nivel) / 2 * iteraciones)]
    hi = medias[min(iteraciones - 1, int((1 + nivel) / 2 * iteraciones))]
    return {"nivel": nivel, "inferior": round(lo, 4), "superior": round(hi, 4)}


# ------------------------------------------------------------------ F2-03: una sola utilidad de IC por DÍAS
MIN_DIAS_CONCLUYENTE = 30          # «concluyente» exige 30 DÍAS distintos, no 30 observaciones


def dia_utc(ts):
    """Día UTC (entero) de una marca de tiempo en segundos (o en ms, si es enorme)."""
    if ts is None:
        return None
    ts = float(ts)
    return int((ts / 1000 if ts > 1e11 else ts) // 86400)


def bootstrap_dias(dias, estadistico, nivel=0.90, iteraciones=2000, semilla=12345, bloque_dias=1):
    """Bootstrap por bloques de DÍAS (F2-03): remuestrea con repetición días enteros (en bloques de `bloque_dias` días
    seguidos de los que tienen datos), así las observaciones del mismo día (mismo cierre, mismo lado, mismo movimiento de
    mercado) entran o salen juntas. estadistico(lista de días remuestreada) -> número o None. Devuelve (inferior,
    superior) o None con menos de 2 días."""
    ds = sorted(set(dias))
    D = len(ds)
    if D < 2:
        return None
    b = max(1, min(int(bloque_dias or 1), D))
    rng = random.Random(semilla)
    vals = []
    for _ in range(iteraciones):
        m = []
        while len(m) < D:
            i = rng.randrange(0, D - b + 1)
            m.extend(ds[i:i + b])
        v = estadistico(m[:D])
        if v is not None:
            vals.append(v)
    if len(vals) < max(2, iteraciones // 2):
        return None
    vals.sort()
    k = len(vals)
    return vals[int((1 - nivel) / 2 * k)], vals[min(k - 1, int((1 + nivel) / 2 * k))]


def ic_por_bloques(valores, dias, nivel=0.90, iteraciones=2000, semilla=12345, bloque_dias=1,
                   min_dias=MIN_DIAS_CONCLUYENTE):
    """ÚNICA utilidad para el IC de una media de observaciones que llegan en racimos (F2-03: liga, referencias,
    marcadores de la IA, estudios). La unidad independiente es el DÍA UTC: se remuestrean días enteros y la media se
    recalcula por observación (suma de las elegidas / número de ellas). valores y dias van emparejados (dias: día UTC,
    p. ej. dia_utc(ts), o cualquier clave de agrupación). «concluyente» solo con min_dias días distintos o más.
    Devuelve None con menos de 2 observaciones."""
    pares = [(float(v), d) for v, d in zip(valores, dias) if v is not None and d is not None]
    if len(pares) < 2:
        return None
    por_dia = {}
    for v, d in pares:
        s = por_dia.setdefault(d, [0.0, 0])
        s[0] += v
        s[1] += 1

    def est(muestra):
        n = sum(por_dia[d][1] for d in muestra)
        return sum(por_dia[d][0] for d in muestra) / n if n else None

    ic = bootstrap_dias(list(por_dia), est, nivel, iteraciones, semilla, bloque_dias)
    return {"nivel": nivel, "inferior": round(ic[0], 6) if ic else None, "superior": round(ic[1], 6) if ic else None,
            "media": round(sum(v for v, _ in pares) / len(pares), 6), "n": len(pares), "dias": len(por_dia),
            "unidad": "día UTC", "concluyente": len(por_dia) >= min_dias}


def escenarios_estres(trades, taker_pct, deslizamiento_pct, hueco_stop_r=0.15):
    """Escenarios ADVERSOS explícitos y reproducibles (cada uno resta su coste en R a cada operación):
      costes_x2         otra vez las comisiones taker y el deslizamiento de ida y vuelta (costes al doble)
      deslizamiento_x3  deslizamiento de ida y vuelta tres veces mayor
      huecos_en_stops   las salidas por stop se ejecutan 'hueco_stop_r' R peor (gaps, mark ≠ mid)
      combinado         costes ×2 + huecos en stops
    Devuelve {nombre: {"descripcion", "trades"}}."""
    def coste_desl(t):        # deslizamiento de ida y vuelta de ESA operación (variable) o el fijo
        return 2 * (t.get("deslizamiento_pct") if t.get("deslizamiento_pct") is not None else deslizamiento_pct)

    def stop(t):
        return str(t.get("salida", "")).startswith("stop")
    out = {
        "costes_x2": ("comisiones y deslizamiento de ida y vuelta al doble",
                      [dict(t, r=t["r"] - (2 * taker_pct + coste_desl(t)) / t["sl_pct"]) for t in trades if t.get("sl_pct")]),
        "deslizamiento_x3": ("deslizamiento ×3",
                             [dict(t, r=t["r"] - 2 * coste_desl(t) / t["sl_pct"]) for t in trades if t.get("sl_pct")]),
        "huecos_en_stops": (f"salidas por stop {hueco_stop_r} R peor",
                            [dict(t, r=t["r"] - (hueco_stop_r if stop(t) else 0.0)) for t in trades]),
    }
    if any("funding_r" in t for t in trades):
        out["funding_x3"] = ("funding pagado ×3 (y sin cobrar el favorable)",
                             [dict(t, r=t["r"] - 2 * abs(t.get("funding_r") or 0.0)) for t in trades])
    out["combinado"] = ("costes ×2 y huecos en stops",
                        [dict(t, r=t["r"] - (hueco_stop_r if stop(t) else 0.0)) for t in out["costes_x2"][1]])
    return {k: {"descripcion": d, "trades": v} for k, (d, v) in out.items()}


def desglose(trades, clave):
    grupos = {}
    for t in trades:
        grupos.setdefault(clave(t), []).append(t["r"])
    return {str(k): {"n": len(v), "r_medio": round(media(v), 3), "r_total": round(sum(v), 2)}
            for k, v in sorted(grupos.items(), key=lambda x: str(x[0]))}


def trimestre(t):
    from datetime import datetime, timezone
    d = datetime.fromtimestamp(t, timezone.utc)
    return f"{d.year}-T{(d.month - 1) // 3 + 1}"


def estabilidad(trades):
    """Estabilidad temporal: resultado por trimestre y fracción de trimestres con media > 0."""
    por = desglose(trades, lambda t: trimestre(t["t"]))
    con_datos = [v for v in por.values() if v["n"] >= 5]
    return {"por_trimestre": por, "trimestres_positivos": sum(1 for v in con_datos if v["r_medio"] > 0),
            "trimestres_evaluables": len(con_datos)}


def exposicion_lados(trades):
    n = len(trades)
    largos = sum(1 for t in trades if t.get("lado") == "L")
    return {"largos_pct": round(largos / n * 100, 1) if n else None,
            "cortos_pct": round((n - largos) / n * 100, 1) if n else None}


# ============================================================ universo en el momento
def universo_en_el_tiempo(volumenes, n_monedas, ventana_seg=30 * 86400, paso_seg=86400, vol_min_ventana=0.0):
    """volumenes: {moneda: iterable de (t, volumen_usd_de_la_vela)} ordenados.
    Devuelve una función f(moneda, t) -> bool: ¿estaba la moneda entre las 'n_monedas' de más volumen en los
    'ventana_seg' anteriores a t? (Se calcula por días para que sea rápido.) Evita elegir el universo con
    el volumen de HOY (sesgo de supervivencia). Con vol_min_ventana > 0 además exige ese volumen acumulado en la
    ventana (el mismo mínimo diario que aplica el bot en vivo, × días de la ventana)."""
    from array import array

    # Una lista de tuplas y dos listas de números por vela duplicaban millones de objetos
    # ya presentes en Mercado.ctx. Los arrays compactos conservan el cálculo y permiten
    # consumir cada serie una sola vez, incluso si es un generador.
    acumulados = {}
    t_min = t_max = None
    for m, serie in volumenes.items():
        ts, acc, s = array("d"), array("d"), 0.0
        for t, vol in serie:
            s += vol
            ts.append(t)
            acc.append(s)
        if ts:
            acumulados[m] = (ts, acc)
            t_min = ts[0] if t_min is None else min(t_min, ts[0])
            t_max = ts[-1] if t_max is None else max(t_max, ts[-1])
    if not acumulados:
        # P04-T01: sin datos de volumen no hay universo (antes valía todo: fallaba abierto).
        vacio = lambda moneda, t: False      # noqa: E731
        vacio.miembros, vacio.paso_seg = {}, paso_seg
        return vacio

    def vol_ventana(m, t):
        import bisect
        ts, acc = acumulados[m]
        i = bisect.bisect_left(ts, t) - 1
        j = bisect.bisect_left(ts, t - ventana_seg) - 1
        if i < 0:
            return 0.0
        return acc[i] - (acc[j] if j >= 0 else 0.0)

    miembros = {}
    dia = t_min
    while dia <= t_max + paso_seg:
        orden = sorted(acumulados, key=lambda m: vol_ventana(m, dia), reverse=True)
        miembros[int(dia // paso_seg)] = {m for m in orden[:n_monedas]
                                          if vol_ventana(m, dia) > 0 and vol_ventana(m, dia) >= vol_min_ventana}
        dia += paso_seg

    def esta(moneda, t):
        return moneda in miembros.get(int(t // paso_seg), set())
    esta.miembros, esta.paso_seg = miembros, paso_seg
    return esta


VERSION_UNIVERSO = 1


def cobertura_universo(esta, monedas):
    """P04-T01: qué sabía el universo point-in-time en cada fecha. Publica cuándo entra cada moneda por primera vez,
    cuántas hay cada día, las que nunca entraron (ausencias) y una huella reproducible de todo el universo."""
    import hashlib
    import json
    miembros = getattr(esta, "miembros", {}) or {}
    paso = getattr(esta, "paso_seg", 86400)
    primera = {}
    for dia in sorted(miembros):
        for m in miembros[dia]:
            primera.setdefault(m, dia * paso)
    tamanos = [len(v) for v in miembros.values()]
    canon = json.dumps({str(d): sorted(v) for d, v in sorted(miembros.items())}, sort_keys=True)
    return {"version": VERSION_UNIVERSO, "dias": len(miembros),
            "primera_entrada": dict(sorted(primera.items())),
            "nunca": sorted(set(monedas) - set(primera)),
            "tamano_min": min(tamanos) if tamanos else 0, "tamano_max": max(tamanos) if tamanos else 0,
            "huella": hashlib.sha256(canon.encode()).hexdigest()[:16],
            "aviso": "las monedas retiradas (delisted) no están en los datos de Hyperliquid: sesgo de supervivencia"}


# ============================================================ líneas base
def _r_de(res):
    """simular_en puede devolver un número (R) o {"r", "cierre_ts"}."""
    if res is None:
        return None, None
    if isinstance(res, dict):
        return res.get("r"), res.get("cierre_ts")
    return res, None


def linea_base_aleatoria(trades, simular_en, semilla=12345, t_min=None, t_max=None):
    """Misma cantidad de operaciones, en las mismas monedas y semanas, con el MISMO stop, la misma salida, la
    misma duración y los mismos costes, pero con lado y vela de entrada al azar. Solo dentro de [t_min, t_max]:
    la línea base tampoco puede usar precios de otra partición (si cierra después de t_max, se descarta).
    'simular_en(moneda, t, lado, sl_pct)' devuelve el R (o {"r", "cierre_ts"}) con la gestión real, o None."""
    rng = random.Random(semilla)
    out = []
    for t in trades:
        lado = rng.choice(("L", "S"))
        desplazamiento = rng.uniform(-3.5, 3.5) * 86400
        te = t["t"] + desplazamiento
        if (t_min is not None and te < t_min) or (t_max is not None and te >= t_max):
            te = t["t"]                      # se queda dentro de la partición
        r, cierre = _r_de(simular_en(t["moneda"], te, lado, t["sl_pct"]))
        if r is None or (t_max is not None and cierre is not None and cierre > t_max):
            continue
        out.append({"t": te, "r": r, "moneda": t["moneda"], "lado": lado, "sl_pct": t["sl_pct"], "cierre_ts": cierre})
    return out


def linea_base_largo(trades, simular_en, t_max=None):
    out = []
    for t in trades:
        r, cierre = _r_de(simular_en(t["moneda"], t["t"], "L", t["sl_pct"]))
        if r is None or (t_max is not None and cierre is not None and cierre > t_max):
            continue
        out.append({"t": t["t"], "r": r, "moneda": t["moneda"], "lado": "L", "sl_pct": t["sl_pct"], "cierre_ts": cierre})
    return out


def base_comparable(base, oos, min_fraccion=0.5, min_ops=15):
    """Una línea base solo sirve si tiene una muestra comparable a la de la estrategia."""
    return base is not None and len(base) >= max(min_ops, int(len(oos) * min_fraccion))


# ============================================================ cartera con las restricciones del bot
LIMITES_CARTERA = ("máximo de posiciones", "una por moneda", "máximo del mismo lado", "riesgo por operación (fijo)",
                   "riesgo abierto máximo", "operaciones por día", "pérdida diaria (realizada)",
                   "pérdida semanal (realizada)", "caída máxima desde el pico (realizada)")
# Lo que el bot aplica en vivo y esta cartera NO reproduce: su resultado no equivale a la curva real del bot.
LIMITES_NO_MODELADOS = ("exposición por moneda, bruta, neta y ponderada por beta", "correlación entre posiciones",
                        "margen libre y apalancamiento", "impacto en el libro y liquidez", "tamaño por precio/stop real "
                        "(se supone riesgo fijo por operación)", "suelo de emergencia", "gestión de capital (reducciones)",
                        "valoración diaria a mercado (solo resultados realizados)")


def cartera_produccion(trades, riesgo_cfg, equity=1.0, semilla=None, con_operaciones=False):
    """Recorre las operaciones en orden temporal aplicando los límites de producción: máximo de posiciones,
    una por moneda, máximo del mismo lado, riesgo por operación, riesgo abierto máximo, operaciones por día y
    los bloqueos por pérdida diaria/semanal y caída desde el pico (con lo REALIZADO). Los cierres se aplican por
    orden de cierre (determinista). Las operaciones que siguen abiertas al final se CENSURAN (no se componen
    como si hubieran cerrado). Devuelve el resultado compuesto, qué se descartó por cada límite y qué límites del
    bot NO se modelan (LIMITES_NO_MODELADOS).
    F2-01: dentro de una misma vela el orden decide quién se queda los huecos. Por defecto, la señal más fuerte primero
    (y a igualdad, por moneda); con `semilla`, a igualdad de vela y fuerza, al azar reproducible. con_operaciones
    devuelve también las operaciones tomadas en «_operaciones»."""
    abiertas, saldo, maximo, caida = [], equity, equity, 0.0
    hechas, descartes, por_dia = [], {}, {}
    inicio_dia, inicio_semana = {}, {}
    r_total, dias_invertidos = 0.0, set()
    rpo = riesgo_cfg["riesgo_por_operacion_pct"] / 100
    if semilla is None:
        orden = sorted(trades, key=lambda x: (x["t"], -x.get("fuerza", 0), str(x.get("moneda")), x.get("lado", "")))
    else:
        rng = random.Random(semilla)
        azar = {id(x): rng.random() for x in sorted(trades, key=lambda x: (x["t"], str(x.get("moneda")), x.get("lado", "")))}
        orden = sorted(trades, key=lambda x: (x["t"], -x.get("fuerza", 0), azar[id(x)]))
    ultimo_t = orden[-1]["t"] if orden else 0
    for t in orden:
        for a in sorted((a for a in abiertas if a["cierre_ts"] <= t["t"]), key=lambda a: (a["cierre_ts"], a["t"])):
            abiertas.remove(a)
            saldo *= 1 + rpo * a["r"]
            r_total += a["r"]
            maximo = max(maximo, saldo)
            caida = max(caida, (maximo - saldo) / maximo)
        dia = int(t["t"] // 86400)
        semana = int((t["t"] // 86400 + 3) // 7)            # semanas lunes-domingo (UTC)
        inicio_dia.setdefault(dia, saldo)
        inicio_semana.setdefault(semana, saldo)
        motivo = None
        if (saldo / inicio_dia[dia] - 1) * 100 <= -riesgo_cfg.get("perdida_diaria_max_pct", 1e9):
            motivo = "pérdida diaria"
        elif (saldo / inicio_semana[semana] - 1) * 100 <= -riesgo_cfg.get("perdida_semanal_max_pct", 1e9):
            motivo = "pérdida semanal"
        elif (1 - saldo / maximo) * 100 >= riesgo_cfg.get("drawdown_max_pct", 1e9):
            motivo = "caída máxima"
        elif len(abiertas) >= riesgo_cfg["max_posiciones_abiertas"]:
            motivo = "máximo de posiciones"
        elif any(a["moneda"] == t["moneda"] for a in abiertas):
            motivo = "ya hay posición en la moneda"
        elif sum(1 for a in abiertas if a["lado"] == t["lado"]) >= riesgo_cfg["max_mismo_lado"]:
            motivo = "máximo del mismo lado"
        elif (len(abiertas) + 1) * riesgo_cfg["riesgo_por_operacion_pct"] > riesgo_cfg["riesgo_abierto_max_pct"]:
            motivo = "riesgo abierto máximo"
        elif por_dia.get(dia, 0) >= riesgo_cfg["max_operaciones_dia"]:
            motivo = "operaciones por día"
        if motivo:
            descartes[motivo] = descartes.get(motivo, 0) + 1
            continue
        abiertas.append(t)
        por_dia[dia] = por_dia.get(dia, 0) + 1
        hechas.append(t)
        for d in range(int(t["t"] // 86400), int(t["cierre_ts"] // 86400) + 1):
            dias_invertidos.add(d)
    # Las que siguen abiertas tras la última entrada de la muestra se CENSURAN: no se componen (su cierre cae
    # fuera de lo evaluado y componerlas en un orden arbitrario falsearía la curva). Se informan aparte.
    censuradas = list(abiertas)
    return {"operaciones": len(hechas), "candidatas": len(orden), "rechazadas": len(orden) - len(hechas),
            "resultado_pct": round((saldo / equity - 1) * 100, 2), "resultado_r": round(r_total, 3),
            "caida_max_pct": round(caida * 100, 2), "descartadas": descartes, "dias_invertidos": len(dias_invertidos),
            "abiertas_al_final_censuradas": len(censuradas),
            "limites_aplicados": list(LIMITES_CARTERA), "limites_no_modelados": list(LIMITES_NO_MODELADOS),
            "nota": "riesgo fijo por operación y solo resultados realizados: aproximación, no la curva real del bot",
            **({"_operaciones": hechas} if con_operaciones else {})}


def diferencia_emparejada(oos, base, cfg_lab):
    """Candidato − línea base, sumando R por DÍA de calendario en el MISMO periodo (días sin operaciones = 0,
    es decir, en efectivo). Bootstrap por bloques de días contiguos (conserva la dependencia temporal y, al
    agregar por día, la correlación entre monedas del mismo día). None si no hay días comunes suficientes."""
    if not oos or not base:
        return None
    d0 = int(min(min(t["t"] for t in oos), min(t["t"] for t in base)) // 86400)
    d1 = int(max(max(t["t"] for t in oos), max(t["t"] for t in base)) // 86400)
    if d1 - d0 + 1 < 10:
        return None
    cand, bas = [0.0] * (d1 - d0 + 1), [0.0] * (d1 - d0 + 1)
    for serie, ts in ((cand, oos), (bas, base)):
        for t in ts:
            serie[int(t["t"] // 86400) - d0] += t["r"]
    dif = [a - b for a, b in zip(cand, bas)]
    ic = bootstrap_bloques(dif, max(5, cfg_lab.get("bloque_bootstrap", 10)), cfg_lab.get("bootstrap_iteraciones", 1000),
                           cfg_lab.get("semilla", 12345))
    return {"dias": len(dif), "media_dia": round(media(dif), 5), "ic": ic}


def meseta(combos, elegidos, rejilla, desde, hasta, min_ops=10, fraccion_meseta=0.6):
    """¿Los parámetros elegidos están en una MESETA o son un PICO aislado (sobreajuste)?
    combos: [(params, trades)] con TODA la rejilla; se mide el R medio de cada combinación FIJA en el periodo fuera
    de muestra [desde, hasta). Vecinos: el mismo juego con un solo parámetro movido un paso en su lista de valores.
    Tolerancia: 5 % de max(|R elegido|, rango de R de la rejilla). Fracción de vecinos dentro de la tolerancia (o
    mejores): ≥ fraccion_meseta -> 'meseta'; > 0 -> 'pendiente'; 0 -> 'pico'; sin vecinos medibles -> 'aislado'."""
    def clave(p):
        return json.dumps(p, sort_keys=True)

    def r_medio(trades):
        rs = [t["r"] for t in trades if desde <= t["t"] < hasta]
        return media(rs) if len(rs) >= min_ops else None
    por = {clave(p): r_medio(ts) for p, ts in combos}
    mejor = por.get(clave(elegidos))
    if mejor is None:
        return {"estado": "no_evaluable", "motivo": f"los parámetros elegidos tienen menos de {min_ops} operaciones "
                                                    f"en el periodo fuera de muestra", "vecinos": []}
    vecinos = []
    for k, valores in rejilla.items():
        if elegidos.get(k) not in valores:
            continue
        j = valores.index(elegidos[k])
        for jj in (j - 1, j + 1):
            if 0 <= jj < len(valores):
                v = por.get(clave(dict(elegidos, **{k: valores[jj]})))
                vecinos.append({"cambia": {k: valores[jj]}, "r_medio": None if v is None else round(v, 4)})
    medibles = [v for v in vecinos if v["r_medio"] is not None]
    todos = [x for x in por.values() if x is not None]
    tol = 0.05 * max(abs(mejor), max(todos) - min(todos))
    base = {"r_elegido": round(mejor, 4), "tolerancia": round(tol, 4), "vecinos": vecinos}
    if not medibles:
        return dict(base, estado="aislado", fraccion=None)
    cerca = sum(1 for v in medibles if v["r_medio"] >= mejor - tol)
    frac = cerca / len(medibles)
    estado = "meseta" if frac >= fraccion_meseta else ("pendiente" if frac > 0 else "pico")
    return dict(base, estado=estado, fraccion=round(frac, 2))


# ============================================================ ficha de probabilidades (qué cabe esperar)
SALIDAS = {"stop": "stop inicial", "protegido": "stop movido (sin pérdidas o dinámico)", "objetivo": "objetivo final",
           "tiempo": "tiempo máximo", "otra": "otra salida"}


def tipo_salida(motivo):
    m = str(motivo or "").lower()
    if m == "stop-loss":
        return "stop"
    if m.startswith("stop"):
        return "protegido"
    if m.startswith("objetivo"):
        return "objetivo"
    if m.startswith("tiempo"):
        return "tiempo"
    return "otra"


def wilson(k, n, z=1.96):
    """Intervalo de Wilson al 95 % de una proporción (en %). None si n = 0."""
    if not n:
        return None
    p = k / n
    den = 1 + z * z / n
    centro = (p + z * z / (2 * n)) / den
    margen = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return {"inferior": round(max(0.0, centro - margen) * 100, 1), "superior": round(min(1.0, centro + margen) * 100, 1)}


def probabilidades(trades, cfg_lab=None, min_n=30):
    """«Qué cabe esperar» de una estrategia con sus operaciones FUERA DE MUESTRA (idea de la «Time Machine» de
    day-trader-skill, pero con los datos del laboratorio: años de velas, costes y sin elegir a posteriori).
    Reparto por tipo de salida, % de ganadoras con IC de Wilson, R medio con IC bootstrap por bloques (95 %) y una
    lectura honesta: 'a_favor' / 'en_contra' solo si el IC del R medio excluye 0; si no, 'azar'."""
    cfg_lab = cfg_lab or {}
    rs = [t["r"] for t in trades]
    n = len(rs)
    if not n:
        return {"n": 0, "lectura": "sin_datos"}
    por = {}
    for clave in SALIDAS:
        xs = [t["r"] for t in trades if tipo_salida(t.get("salida")) == clave]
        por[clave] = {"n": len(xs), "pct": round(len(xs) / n * 100, 1), "r_medio": round(media(xs), 3) if xs else None}
    gan = sum(1 for x in rs if x > 0)
    ic = bootstrap_bloques(rs, cfg_lab.get("bloque_bootstrap", 10), cfg_lab.get("bootstrap_iteraciones", 1000),
                           cfg_lab.get("semilla", 12345), nivel=0.95)
    if n < min_n or ic is None:
        lectura = "muestra_pequena"
    elif ic["inferior"] > 0:
        lectura = "a_favor"
    elif ic["superior"] < 0:
        lectura = "en_contra"
    else:
        lectura = "azar"
    return {"n": n, "salidas": por, "ganadoras_pct": round(gan / n * 100, 1), "ganadoras_ic": wilson(gan, n),
            "r_medio": round(media(rs), 4), "r_ic": ic, "lectura": lectura,
            "nota": "fuera de muestra del laboratorio, con costes; describe el pasado, no garantiza el futuro"}


def curva_estrategia(trades, max_puntos=160):
    """Curva de capital FUERA DE MUESTRA en R (para el panel, 18/11/2026): R acumulado por fecha de cierre, caída
    desde el máximo, resultado por mes y métricas de la ficha (acierto, R:R, esperanza, operaciones, caída máxima).
    Solo describe el pasado; no entra en ningún veredicto."""
    ts = sorted((t for t in trades if t.get("r") is not None), key=lambda t: (t.get("cierre_ts") or t["t"], t["t"]))
    if not ts:
        return {"n": 0}
    acum, maximo, puntos, peor = 0.0, 0.0, [], 0.0
    for t in ts:
        acum += t["r"]
        maximo = max(maximo, acum)
        peor = min(peor, acum - maximo)
        puntos.append([int(t.get("cierre_ts") or t["t"]), round(acum, 3), round(acum - maximo, 3)])
    if len(puntos) > max_puntos:                     # se submuestrea conservando el último punto
        paso = len(puntos) / max_puntos
        puntos = [puntos[int(k * paso)] for k in range(max_puntos - 1)] + [puntos[-1]]
    from datetime import datetime, timezone
    meses = {}
    for t in ts:
        m = datetime.fromtimestamp(t.get("cierre_ts") or t["t"], timezone.utc).strftime("%Y-%m")
        x = meses.setdefault(m, {"n": 0, "r": 0.0})
        x["n"] += 1
        x["r"] = round(x["r"] + t["r"], 3)
    ganan = [t["r"] for t in ts if t["r"] > 0]
    pierden = [-t["r"] for t in ts if t["r"] < 0]
    rr = media(ganan) / media(pierden) if ganan and pierden else None
    return {"n": len(ts), "puntos": puntos, "meses": meses, "acierto_pct": round(len(ganan) / len(ts) * 100, 1),
            "rr": round(rr, 2) if rr else None, "esperanza_r": round(media([t["r"] for t in ts]), 4),
            "caida_max_r": round(-peor, 2), "r_total": round(acum, 2),
            "meses_positivos": sum(1 for x in meses.values() if x["r"] > 0), "meses_total": len(meses)}


# ============================================================ veredicto
def veredicto(oos, holdout, n_variantes, cfg_lab, baselines=None, estres=None, veteranas=None, min_ops=30,
              holdout_fresco=None, escenarios=None, cartera=None, meseta_params=None, exceso=None, dsr=None, pbo_res=None):
    """Aplica las reglas para poder decir 'hay ventaja' (sin prometer nada). Devuelve dict con 'estado':
      'supera'        cumple TODO, incluido el holdout FRESCO (la parte no consultada antes: el holdout es
                      acumulativo, con cadena de accesos; lo ya mirado deja de contar como independiente)
      'exploratorio'  cumple todo pero el holdout independiente no basta (ya se había mirado): NO es evidencia
                      para promoción; hace falta esperar a tener datos nuevos
      'no_supera'     falla alguna regla
      'no_evaluable'  muestra insuficiente, línea base vacía/insuficiente u holdout corto: no se puede juzgar
    holdout: operaciones del holdout completo (ya purgadas). holdout_fresco: solo las que no se habían mirado
    antes (None = no se lleva registro: se trata TODO el holdout como fresco).
    Fase 2 de la auditoría: exceso (exceso_mercado: debe ser significativo, CP-A01), dsr (deflated_sharpe ≥ DSR_MIN,
    CP-A03) y pbo_res (pbo, solo informa); y el fuera de muestra necesita ≥ MIN_N_EFECTIVO fechas distintas (CP-A02)."""
    r_oos = [t["r"] for t in oos]
    r_ho = [t["r"] for t in holdout]
    if len(r_oos) < min_ops:
        return {"estado": "no_evaluable", "motivo": f"solo {len(r_oos)} operaciones fuera de muestra (mínimo {min_ops})",
                "comprobaciones": []}
    ne = n_efectivo(oos)
    if ne < MIN_N_EFECTIVO:
        return {"estado": "no_evaluable", "n_efectivo": ne,
                "motivo": f"solo {ne} fechas distintas fuera de muestra (mínimo {MIN_N_EFECTIVO}): las operaciones del "
                          f"mismo día o rebalanceo no son independientes", "comprobaciones": []}
    min_ho = max(10, min_ops // 3)
    if len(r_ho) < min_ho:
        return {"estado": "no_evaluable", "motivo": f"holdout con {len(r_ho)} operaciones (mínimo {min_ho})",
                "comprobaciones": []}
    for nombre, base in (baselines or {}).items():
        if not base_comparable(base, oos):
            return {"estado": "no_evaluable", "motivo": f"línea base '{nombre}' vacía o insuficiente "
                                                        f"({len(base or [])} operaciones para {len(oos)})",
                    "comprobaciones": []}
    ic = bootstrap_bloques(r_oos, cfg_lab["bloque_bootstrap"], cfg_lab["bootstrap_iteraciones"], cfg_lab["semilla"])
    t_oos = estadistico_t(r_oos)
    req = t_requerido(n_variantes, n_ops=len(r_oos))
    # Las operaciones del mismo día (y de monedas correlacionadas) NO son independientes: se repite la prueba
    # sumando el resultado por día, que es la unidad que de verdad aporta información nueva.
    por_dia = {}
    for t in oos:
        por_dia[int(t["t"] // 86400)] = por_dia.get(int(t["t"] // 86400), 0.0) + t["r"]
    t_dias = estadistico_t(list(por_dia.values())) if len(por_dia) >= 2 else 0.0
    req_dias = t_requerido(n_variantes, n_ops=max(2, len(por_dia)))
    comp = [
        ("media fuera de muestra > 0", media(r_oos) > 0, round(media(r_oos), 4)),
        (f"t por días ≥ {req_dias:.2f} (resultado sumado por día: {len(por_dia)} días, no supone operaciones "
         f"independientes)", t_dias >= req_dias, round(t_dias, 2)),
        (f"t ≥ {req:.2f} (Student, una cola, {len(r_oos) - 1} gl, corrigiendo por {n_variantes} variantes)",
         t_oos >= req, round(t_oos, 2)),
        ("límite inferior del IC bootstrap > 0", bool(ic and ic["inferior"] > 0), ic),
        ("holdout final con media > 0", media(r_ho) > 0, round(media(r_ho), 4)),
    ]
    for nombre, base in (baselines or {}).items():
        mb = media([t["r"] for t in base])
        comp.append((f"mejor que la línea base '{nombre}' ({len(base)} operaciones comparables)", media(r_oos) > mb,
                     round(mb, 4)))
        # Comparar medias de muestras distintas no basta: diferencia EMPAREJADA por día, mismo periodo.
        de = diferencia_emparejada(oos, base, cfg_lab)
        if de is None:
            return {"estado": "no_evaluable", "motivo": f"no hay días comunes suficientes para comparar con '{nombre}'",
                    "comprobaciones": []}
        comp.append((f"diferencia emparejada por día frente a '{nombre}': IC bootstrap inferior > 0 ({de['dias']} días)",
                     bool(de["ic"] and de["ic"]["inferior"] > 0), de))
    if cartera is not None:
        # Solo se declara ventaja si sobrevive a los límites de producción que la cartera SÍ aplica (y se dice
        # cuáles no modela).
        comp.append(("cartera con los límites del bot con resultado > 0", cartera.get("resultado_pct", 0) > 0,
                     {k: cartera.get(k) for k in ("operaciones", "resultado_pct", "caida_max_pct", "descartadas",
                                                  "abiertas_al_final_censuradas", "limites_no_modelados")}))
    if estres is not None:
        me = media([t["r"] for t in estres]) if estres else None
        comp.append(("sigue > 0 con costes al doble", bool(me and me > 0), None if me is None else round(me, 4)))
    for nombre, esc in (escenarios or {}).items():
        if nombre == "combinado":
            continue                         # se informa, pero no decide (sería exigir dos peores casos a la vez)
        me = media([t["r"] for t in esc["trades"]]) if esc["trades"] else None
        comp.append((f"sigue > 0 en el escenario '{esc['descripcion']}'", bool(me and me > 0),
                     None if me is None else round(me, 4)))
    if veteranas is not None and len(veteranas) >= 10:
        mv = media([t["r"] for t in veteranas])
        comp.append(("positiva en monedas con historia completa", mv > 0, round(mv, 4)))
    if exceso is not None:
        u = exceso.get("universo_mismo_lado") or {}
        comp.append((f"exceso frente al universo en el mismo lado con IC inferior > 0 ({u.get('n', 0)} operaciones)",
                     bool(u.get("ic") and u["ic"]["inferior"] > 0), {"media_pct": u.get("media_pct"), "ic": u.get("ic")}))
    if dsr is not None:
        comp.append((f"Deflated Sharpe ≥ {DSR_MIN} ({dsr['n_pruebas']} pruebas reales, {dsr['observaciones']} días)",
                     dsr["dsr"] >= DSR_MIN, dsr))
    if meseta_params is not None and meseta_params.get("estado") in ("meseta", "pendiente", "pico"):
        # Un pico aislado (ningún vecino de la rejilla rinde parecido) es la firma del sobreajuste.
        comp.append(("parámetros en meseta, no un pico aislado (vecinos de la rejilla parecidos fuera de muestra)",
                     meseta_params["estado"] != "pico",
                     {k: meseta_params.get(k) for k in ("estado", "fraccion", "r_elegido", "tolerancia")}))
    ok = all(c[1] for c in comp)
    fresco = holdout if holdout_fresco is None else holdout_fresco
    independiente = len(fresco) >= min_ho
    if ok and independiente:
        mf = media([t["r"] for t in fresco])
        comp.append((f"holdout NO consultado antes ({len(fresco)} operaciones) con media > 0", mf > 0, round(mf, 4)))
        ok = mf > 0
    estado = "supera" if ok and independiente else ("exploratorio" if ok else "no_supera")
    out = {"estado": estado, "t": round(t_oos, 2), "t_requerido": round(req, 2), "t_dias": round(t_dias, 2),
           "ic_bootstrap": ic, "n_efectivo": ne, "exceso_mercado": exceso, "deflated_sharpe": dsr, "pbo": pbo_res,
           "holdout_independiente": independiente, "n_holdout_fresco": len(fresco),
           "comprobaciones": [{"regla": c[0], "cumple": c[1], "valor": c[2]} for c in comp]}
    if estado == "exploratorio":
        out["motivo"] = (f"el holdout ya se había consultado: solo {len(fresco)} operaciones nuevas (mínimo {min_ho}). "
                         f"Resultado exploratorio; no cuenta como evidencia hasta tener datos nuevos.")
    return out


def bases_triviales(candidatas, min_historia=5):
    """P07-T02: referencias triviales del cerebro sobre LAS MISMAS candidatas (mismo periodo, salida y costes), sin
    mirar el futuro:
      - media por estrategia: entra si la media de R de su estrategia, con lo CERRADO antes de esta señal, es > 0
        (al menos 'min_historia' casos);
      - regla de régimen: entra si va a favor de la tendencia de la propia moneda (rasgo «tendencia» del cerebro).
    «Aceptar todo» es la línea base que ya existía y «no operar» es la regla media > 0."""
    media_e, regimen = [], []
    for x in candidatas:
        previas = [y["r"] for y in candidatas
                   if y.get("estrategia") == x.get("estrategia") and (y.get("cierre_ts") or float("inf")) < x["t"]]
        if len(previas) >= min_historia and sum(previas) / len(previas) > 0:
            media_e.append(x)
        tend = (x.get("rasgos") or {}).get("tendencia")
        if tend is not None and tend != 0 and (x.get("lado") == "L") == (tend > 0):
            regimen.append(x)
    return {"media por estrategia (histórica)": media_e, "regla de régimen (tendencia a favor)": regimen}


def exigir_ajuste_multiple(ver, n_variantes, n_familias=None):
    """P04-T03: ningún resultado se PUBLICA como «supera» sin el ajuste por comparaciones múltiples (número real de
    variantes/familias y Deflated Sharpe) y sin la comprobación de meseta de parámetros vecinos. Si falta algo, el
    estado baja a «exploratorio» y se dice qué falta. Deja constancia en ver["comparaciones_multiples"]."""
    falta = []
    if not n_variantes:
        falta.append("número de variantes probadas")
    if not ver.get("deflated_sharpe"):
        falta.append("Deflated Sharpe con las pruebas reales")
    meseta = any("meseta" in (c.get("regla") or "") for c in ver.get("comprobaciones") or [])
    if not meseta:
        falta.append("meseta de parámetros vecinos")
    ver["comparaciones_multiples"] = {"n_variantes": n_variantes, "n_familias": n_familias,
                                      "deflated_sharpe": bool(ver.get("deflated_sharpe")),
                                      "pbo": ver.get("pbo") is not None, "meseta": meseta, "falta": falta}
    if ver.get("estado") == "supera" and falta:
        ver["estado"] = "exploratorio"
        ver["motivo"] = "no se publica como «supera» sin " + ", ".join(falta) + " (P04-T03)"
    return ver


# ============================================================ registros: variantes y holdout acumulativo (cadena de accesos)
class ErrorRegistro(RuntimeError):
    """Registro de variantes u holdout ilegible: empezar vacío haría la validación MÁS permisiva."""


def leer_registro(ruta, vacio):
    """Lee un registro JSON. Archivo ausente -> 'vacio'. Corrupto -> se intenta la copia .bak (la última buena);
    si tampoco vale, ErrorRegistro (falla cerrado: no se sigue como si no hubiera historia)."""
    import os
    if not os.path.exists(ruta) and not os.path.exists(ruta + ".bak"):
        return vacio
    for r in (ruta, ruta + ".bak"):
        try:
            with open(r, encoding="utf-8") as fh:
                d = json.load(fh)
            if isinstance(d, dict):
                return d
        except (OSError, ValueError):
            continue
    raise ErrorRegistro(f"{os.path.basename(ruta)} está dañado y no hay copia válida: revísalo antes de seguir "
                        f"(empezar de cero rebajaría los umbrales del laboratorio)")


def guardar_registro(ruta, d, **kw):
    """Escritura atómica y durable; antes, la versión anterior VÁLIDA pasa a .bak."""
    import os
    import shutil
    if os.path.exists(ruta):
        try:
            with open(ruta, encoding="utf-8") as fh:
                json.load(fh)
            shutil.copy2(ruta, ruta + ".bak")
        except (OSError, ValueError):
            pass                                  # no se respalda un archivo roto encima de la copia buena
    tmp = ruta + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(d, fh, **kw)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, ruta)


def familia_idea(definicion):
    """Familia de una idea de investigación: disparador × intervalo (p. ej. «inv:rsi@1h»). Las variantes de una misma
    familia (otros umbrales, filtros o salidas) están muy correlacionadas: no son pruebas independientes."""
    try:
        return f"inv:{definicion['disparador']['tipo']}@{definicion.get('intervalo', '?')}"
    except (KeyError, TypeError):
        return "inv:?"


def familia_idea_fina(definicion):
    """CP-M20 (auditoría 26/11): familia FINA de una idea de investigación: disparador × filtros × tipo de salida ×
    intervalo. Dos ideas que solo difieren en el filtro ya no se cuentan como la misma prueba. Solo corrige el listón
    de la investigación (efectivas(fina=True)); el del laboratorio sigue con las familias gruesas (Roberto, 19/11)."""
    try:
        filtros = ",".join(sorted(str(f.get("tipo", "?")) for f in definicion.get("filtros") or [])) or "sin_filtro"
        salida = definicion.get("salida")
        salida = salida if isinstance(salida, str) else (salida or {}).get("tipo", "?")
        return f"inv:{definicion['disparador']['tipo']}|{filtros}|{salida}@{definicion.get('intervalo', '?')}"
    except (KeyError, TypeError, AttributeError):
        return "inv:?"


class RegistroVariantes:
    """Todas las variantes probadas DESDE SIEMPRE (laboratorio e investigación), cada una con su FAMILIA.

    Desde el 19/11/2026 (decisión de Roberto) el umbral de t se corrige por el número de FAMILIAS (pruebas
    aproximadamente independientes), no por el de variantes: Bonferroni sobre ~1 100 variantes casi todas vecinas de la
    misma rejilla trataba como independientes pruebas que no lo son y exigía t ≥ ~4,2. Repetir pruebas o ampliar una
    rejilla sigue sin «regalar» nada (no añade familias), pero una idea de un TIPO nuevo sí sube el listón.
    Familias: laboratorio = módulo × intervalo; investigación = disparador × intervalo; cerebro = una."""

    def __init__(self, ruta):
        self.ruta = ruta
        self.d = leer_registro(ruta, {"version": 1, "variantes": {}})
        self.d.setdefault("variantes", {})
        self.d.setdefault("familias", {})
        self.d.setdefault("familias_finas", {})            # CP-M20: solo ideas de investigación

    @staticmethod
    def id_variante(origen, definicion):
        return origen + ":" + hashlib.sha256(json.dumps(definicion, sort_keys=True, default=str).encode()).hexdigest()[:16]

    def añadir(self, ids, ts=None, familias=None, familias_finas=None):
        """familias: {id: familia} opcional (también rellena la familia de ids ya registrados que no la tenían).
        familias_finas: {id: familia fina} de las ideas de investigación (CP-M20)."""
        import time
        for i in ids:
            self.d["variantes"].setdefault(i, int(ts or time.time()))
        for i, f in (familias or {}).items():
            if i in self.d["variantes"] and f:
                self.d["familias"].setdefault(i, f)
        for i, f in (familias_finas or {}).items():
            if i in self.d["variantes"] and f:
                self.d.setdefault("familias_finas", {}).setdefault(i, f)
        return self.total()

    def familia(self, i):
        f = self.d["familias"].get(i)
        if f:
            return f
        if i.startswith("cerebro:"):
            return "cerebro"
        # Sin familia conocida (registros antiguos): se agrupan por origen. Las del laboratorio antiguas son versiones
        # o rejillas anteriores de los mismos módulos; cuentan como UNA familia más (prudente).
        return i.split(":", 1)[0] + ":antiguas"

    def total(self, extra=0):
        return len(self.d["variantes"]) + extra

    def efectivas(self, extra=0, fina=False):
        """Número de familias distintas: es el que corrige el umbral de t. fina=True (CP-M20, listón de la
        investigación): las ideas de investigación cuentan por disparador × filtros × salida × intervalo."""
        finas = (self.d.get("familias_finas") or {}) if fina else {}
        return max(1, len({finas.get(i) or self.familia(i) for i in self.d["variantes"]}) + extra)

    def guardar(self):
        guardar_registro(self.ruta, self.d)


def min_holdout(min_ops=30):
    """Operaciones mínimas del holdout (las mismas que exige veredicto con ese min_ops)."""
    return max(10, min_ops // 3)


def sellar_holdout(holdout, fresco, minimo):
    """Holdout ACUMULATIVO. 'fresco' = operaciones del holdout que nadie ha mirado aún.
    - Si ya son >= 'minimo': se ABRE. Devuelve (holdout completo, fresco, sello) y el llamador lo marca como visto.
    - Si no: queda SELLADO. Devuelve (holdout sin las frescas, [], sello): su resultado no se calcula ni se
      muestra y el llamador NO lo marca, así se acumula semana a semana en vez de gastarse cada vez.
    Contar cuántas hay no revela su resultado."""
    abierto = len(fresco) >= minimo
    sello = {"abierto": abierto, "n_reservado": len(fresco), "minimo": minimo}
    if abierto:
        return list(holdout), list(fresco), sello
    ids = {id(t) for t in fresco}
    return [t for t in holdout if id(t) not in ids], [], sello


class RegistroHoldout:
    """Hasta dónde se ha MIRADO ya el holdout de cada experimento. Formato v2:
    {"version": 2, "experimentos": {clave: {"visto_hasta": ts, "consultas": n}}, "usos": {...formato v1...}}.
    La migración desde v1 conserva 'usos' (reversible) y, como no se sabe qué estrategia miró qué, marca como
    vistos los holdouts de cada intervalo hasta la última modificación del archivo (conservador)."""

    def __init__(self, ruta):
        import os
        self.ruta = ruta
        d = leer_registro(ruta, {})
        if d.get("version") != 2:
            visto = os.path.getmtime(ruta) if d and os.path.exists(ruta) else None
            usos = {k: v for k, v in d.items() if isinstance(v, int)}
            exp = {}
            for k in usos:
                iv = k.split(":", 1)[0]
                if visto:
                    exp[f"intervalo:{iv}"] = {"visto_hasta": visto, "consultas": usos[k]}
            d = {"version": 2, "experimentos": exp, "usos": usos}
        self.d = d
        self.d.setdefault("accesos", [])
        problemas = self.verificar_accesos()
        if problemas:
            # P04-T02: un registro de accesos manipulado falla cerrado (no se sigue como si no se hubiera mirado nada).
            raise ErrorRegistro("laboratorio_holdout.json: el registro de accesos al holdout no cuadra ("
                                + "; ".join(problemas[:3]) + "). Revísalo antes de seguir.")

    def visto_hasta(self, clave, intervalo=None):
        e = self.d["experimentos"].get(clave) or (self.d["experimentos"].get(f"intervalo:{intervalo}") if intervalo else None)
        return (e or {}).get("visto_hasta")

    def fresco(self, trades, clave, intervalo=None):
        """Solo las operaciones del holdout que ABREN después de lo ya mirado."""
        v = self.visto_hasta(clave, intervalo)
        return list(trades) if v is None else [t for t in trades if t["t"] >= v]

    def marcar(self, clave, hasta, manifiesto_=None, ahora=None):
        """Marca el holdout como mirado hasta 'hasta' y deja constancia (P04-T02) en una cadena de accesos con hash:
        qué se abrió, cuándo y con qué datos, código, configuración e hipótesis (manifiesto). Devuelve el acceso.
        'independiente' solo es True la PRIMERA vez que se abre ese tramo para esa clave; si el manifiesto cambia
        respecto al acceso anterior de la misma clave, queda anotado como experimento nuevo sobre datos ya vistos."""
        import time
        e = self.d["experimentos"].setdefault(clave, {"visto_hasta": None, "consultas": 0})
        previo_visto = e["visto_hasta"]
        e["visto_hasta"] = max(e["visto_hasta"] or 0, hasta)
        e["consultas"] += 1
        anteriores = [a for a in self.d["accesos"] if a.get("clave") == clave]
        acceso = {"clave": clave, "hasta": hasta, "ts": ahora if ahora is not None else time.time(),
                  "manifiesto": (manifiesto_ or {}).get("huella"),
                  "independiente": previo_visto is None or hasta > previo_visto,
                  "cambia_manifiesto": bool(anteriores and manifiesto_ and anteriores[-1].get("manifiesto")
                                            != manifiesto_.get("huella")),
                  "previo": self.d["accesos"][-1]["hash"] if self.d["accesos"] else None}
        acceso["hash"] = _hash_acceso(acceso)
        self.d["accesos"].append(acceso)
        return acceso

    def verificar_accesos(self):
        """Problemas de la cadena de accesos (vacía si cuadra): un acceso borrado, cambiado o reordenado se detecta."""
        problemas, previo = [], None
        for i, a in enumerate(self.d.get("accesos") or []):
            if a.get("previo") != previo:
                problemas.append(f"acceso {i}: no enlaza con el anterior")
            if a.get("hash") != _hash_acceso(a):
                problemas.append(f"acceso {i}: contenido alterado")
            previo = a.get("hash")
        return problemas

    def guardar(self):
        guardar_registro(self.ruta, self.d, indent=1)


def _hash_acceso(a):
    datos = {k: v for k, v in a.items() if k != "hash"}
    return hashlib.sha256(json.dumps(datos, sort_keys=True, default=str).encode()).hexdigest()[:24]


def manifiesto(hash_datos_, hash_codigo, hash_config, hipotesis):
    """P04-T02: lo que identifica un experimento ANTES de abrir su holdout. Cambiar cualquiera de las cuatro partes es
    otro experimento (que, sobre un holdout ya mirado, nunca vuelve a llamarse independiente)."""
    partes = {"datos": hash_datos_, "codigo": hash_codigo, "config": hash_config,
              "hipotesis": hipotesis if isinstance(hipotesis, str) else json.dumps(hipotesis, sort_keys=True, default=str)}
    return dict(partes, huella=hashlib.sha256(json.dumps(partes, sort_keys=True).encode()).hexdigest()[:24])


def hash_archivos(rutas):
    h = hashlib.sha256()
    for r in sorted(rutas):
        try:
            with open(r, "rb") as fh:
                h.update(fh.read())
        except OSError:
            h.update(b"<ausente>")
    return h.hexdigest()[:16]


# ============================================================ reproducibilidad
def hash_datos(mercados):
    """Hash del conjunto de datos usado (moneda, intervalo, primera/última vela, nº de velas, último cierre)."""
    h = hashlib.sha256()
    for m in sorted(mercados, key=lambda x: (x.moneda, x.intervalo)):
        ctx = m.ctx
        h.update(json.dumps([m.moneda, m.intervalo, len(ctx), ctx.t[0], ctx.t[-1], ctx.c[-1]]).encode())
    return h.hexdigest()[:16]

# ============================================================ fase 2 de la auditoría (26/11/2026)
MIN_N_EFECTIVO = 30          # CP-A02: fechas independientes mínimas para cualquier juicio
DSR_MIN = 0.95               # CP-A03: Deflated Sharpe Ratio mínimo para «supera»
EULER = 0.5772156649015329


def n_efectivo(trades):
    """CP-A02: tamaño EFECTIVO de la muestra = fechas independientes, no operaciones. Las operaciones del mismo
    rebalanceo (campo «rebalanceo») o del mismo día UTC de entrada cuentan una vez: 60 operaciones de 4 fechas = 4."""
    return len({t.get("rebalanceo") or int(t["t"] // 86400) for t in trades})


def _phi(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _phi_inv(p):
    """Inversa de la normal estándar (bisección: lenta pero exacta de sobra y sin dependencias)."""
    p = min(max(p, 1e-12), 1 - 1e-12)
    lo, hi = -12.0, 12.0
    for _ in range(100):
        mid = (lo + hi) / 2
        if _phi(mid) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def sharpe(xs):
    """Sharpe por observación (sin anualizar): media / desviación típica muestral."""
    if len(xs) < 2:
        return 0.0
    m = media(xs)
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))
    return m / sd if sd > 0 else 0.0


def _asimetria_curtosis(xs):
    n = len(xs)
    m = media(xs)
    var = sum((x - m) ** 2 for x in xs) / n
    if var <= 0:
        return 0.0, 3.0
    sd = math.sqrt(var)
    return sum(((x - m) / sd) ** 3 for x in xs) / n, sum(((x - m) / sd) ** 4 for x in xs) / n


def serie_diaria(trades, desde=None, hasta=None):
    """{día UTC: R sumado} de las operaciones (el día es la unidad independiente, como en el t por días)."""
    out = {}
    for t in trades:
        if (desde is not None and t["t"] < desde) or (hasta is not None and t["t"] >= hasta):
            continue
        d = int(t["t"] // 86400)
        out[d] = out.get(d, 0.0) + t["r"]
    return out


def deflated_sharpe(xs, n_pruebas, var_sr=None):
    """CP-A03: Deflated Sharpe Ratio (Bailey y López de Prado, 2014). Probabilidad de que el Sharpe verdadero sea > 0
    teniendo en cuenta cuántas pruebas se hicieron (el mejor de N intentos tiene un Sharpe alto por azar), la longitud
    de la serie, su asimetría y su curtosis. var_sr: varianza de los Sharpe de los intentos (si no se da, la de una
    serie sin ventaja: 1/(T-1)). Devuelve None con menos de 3 observaciones."""
    T = len(xs)
    if T < 3:
        return None
    sr = sharpe(xs)
    g3, g4 = _asimetria_curtosis(xs)
    var = var_sr if var_sr is not None and var_sr > 0 else 1.0 / (T - 1)
    N = max(1, int(n_pruebas))
    sr0 = 0.0 if N == 1 else math.sqrt(var) * ((1 - EULER) * _phi_inv(1 - 1 / N) + EULER * _phi_inv(1 - 1 / (N * math.e)))
    den = max(1 - g3 * sr + (g4 - 1) / 4 * sr * sr, 1e-9)
    z = (sr - sr0) * math.sqrt(T - 1) / math.sqrt(den)
    return {"dsr": round(_phi(z), 4), "sharpe": round(sr, 4), "sharpe_umbral": round(sr0, 4), "n_pruebas": N,
            "observaciones": T, "asimetria": round(g3, 3), "curtosis": round(g4, 3)}


def dsr_por_dias(observaciones, n_pruebas, var_sr=None):
    """F2-03 (A1-Q-011): el MISMO Deflated Sharpe para el laboratorio y la liga. observaciones: [(ts, R)]; la serie es
    el R sumado por día UTC con operaciones (como el t por días del laboratorio) y n_pruebas, el número de FAMILIAS
    (RegistroVariantes.efectivas(), decisión de Roberto del 02/12). var_sr: varianza de los Sharpe de la rejilla del
    módulo si se conoce (aproximación: los intentos de una rejilla están muy correlacionados); sin ella, la de una serie
    sin ventaja, 1/(T-1). Lo dicen «unidad» y «varianza_origen»."""
    serie = {}
    for ts, r in observaciones:
        if ts is None or r is None:
            continue
        d = dia_utc(ts)
        serie[d] = serie.get(d, 0.0) + float(r)
    res = deflated_sharpe([serie[d] for d in sorted(serie)], n_pruebas, var_sr)
    if res is not None:
        res["unidad"] = "R sumado por día UTC"
        res["varianza_origen"] = ("rejilla de parámetros del módulo (aproximación)" if var_sr is not None and var_sr > 0
                                  else "serie sin ventaja: 1/(T-1)")
    return res


def varianza_sharpe(series):
    """Varianza de los Sharpe de varias series (los intentos de una rejilla) con ≥ 10 observaciones; None si < 5."""
    srs = [sharpe(list(s.values())) for s in series if len(s) >= 10]
    if len(srs) < 5:
        return None
    m = media(srs)
    return sum((x - m) ** 2 for x in srs) / (len(srs) - 1)


def pbo(series, n_bloques=8):
    """CP-A03: probabilidad de sobreajuste del backtest por validación cruzada combinatoria simétrica (CSCV, Bailey et
    al. 2015). series: una {día: R} por intento (combinación de parámetros). Se parte el periodo en n_bloques; para cada
    forma de elegir la mitad como «dentro de muestra», se toma el mejor intento dentro y se mira su puesto fuera. PBO =
    fracción de veces en que el elegido queda en la mitad mala fuera de muestra. None si no hay ≥ 2 intentos o días."""
    import itertools
    originales = [i for i, s in enumerate(series) if s]          # índice en la lista recibida (para «elegidos»)
    series = [s for s in series if s]
    dias = sorted({d for s in series for d in s})
    if len(series) < 2 or len(dias) < n_bloques * 2:
        return None
    tam = len(dias) / n_bloques
    bloque_de = {d: min(int(k / tam), n_bloques - 1) for k, d in enumerate(dias)}
    M = [[0.0] * n_bloques for _ in series]
    for c, s in enumerate(series):
        for d, r in s.items():
            M[c][bloque_de[d]] += r
    malas, total = 0, 0
    n = len(series)
    elegidos = {}
    for dentro in itertools.combinations(range(n_bloques), n_bloques // 2):
        fuera = [b for b in range(n_bloques) if b not in dentro]
        is_ = [sum(M[c][b] for b in dentro) for c in range(n)]
        oos = [sum(M[c][b] for b in fuera) for c in range(n)]
        mejor = max(range(n), key=lambda c: is_[c])
        elegidos[originales[mejor]] = elegidos.get(originales[mejor], 0) + 1
        puesto = sum(1 for c in range(n) if oos[c] <= oos[mejor])          # 1 = el peor, n = el mejor
        w = puesto / (n + 1)
        malas += int(math.log(w / (1 - w)) <= 0)
        total += 1
    # F2-03 (A1-Q-011): un PBO de 0 no implica ventaja. Con una rejilla heterogénea (p. ej. una combinación que pierde
    # siempre) el mejor dentro de muestra cae siempre en la mitad buena fuera. «elegidos»: cuántas veces fue elegido cada
    # intento (índice en `series`); pocos índices distintos = unas pocas combinaciones dominan.
    return {"pbo": round(malas / total, 3), "intentos": n, "bloques": n_bloques, "particiones": total,
            "elegidos": {str(k): v for k, v in sorted(elegidos.items(), key=lambda kv: -kv[1])},
            "nota": "PBO bajo no es ventaja: solo dice que el mejor dentro de muestra no suele quedar en la mitad mala "
                    "fuera. Mira el DSR y el exceso de mercado."}


def exceso_mercado(trades, precio, monedas, alcista=None, cfg_lab=None):
    """CP-A01: referencia de mercado de cada operación. Para la ventana entrada → cierre:
      exceso frente al universo = lado × (movimiento de su moneda − movimiento medio de TODAS las monedas con datos),
        en % de precio: lo que aporta elegir ESA moneda frente a operar el mercado entero en el mismo lado;
      exceso frente a BTC > EMA200 = lado × movimiento de su moneda − lo que hizo la regla «largo en BTC si está sobre
        su media de 200 velas, fuera si no» en la misma ventana.
    precio(moneda, ts) -> precio o None; alcista(ts) -> True/False/None (régimen de BTC al entrar).
    Devuelve medias e IC bootstrap por bloques. Una evidencia sin exceso significativo no cuenta (ver veredicto)."""
    cfg_lab = cfg_lab or {}
    ex_u, ex_b = [], []
    for t in trades:
        t0, t1 = t.get("t"), t.get("cierre_ts")
        if t0 is None or t1 is None or t1 <= t0:
            continue
        p0, p1 = precio(t["moneda"], t0), precio(t["moneda"], t1)
        if not p0 or not p1:
            continue
        s = 1 if t["lado"] == "L" else -1
        propio = p1 / p0 - 1
        rets = []
        for m in monedas:
            a, b = precio(m, t0), precio(m, t1)
            if a and b:
                rets.append(b / a - 1)
        if rets:
            ex_u.append(s * (propio - media(rets)) * 100)
        if alcista is not None:
            pb0, pb1 = precio("BTC", t0), precio("BTC", t1)
            reg = alcista(t0)
            if pb0 and pb1 and reg is not None:
                ex_b.append((s * propio - ((pb1 / pb0 - 1) if reg else 0.0)) * 100)

    def resumen(xs):
        if not xs:
            return {"n": 0, "media_pct": None, "ic": None}
        ic = bootstrap_bloques(xs, cfg_lab.get("bloque_bootstrap", 10), cfg_lab.get("bootstrap_iteraciones", 1000),
                               cfg_lab.get("semilla", 12345)) if len(xs) >= 2 else None
        return {"n": len(xs), "media_pct": round(media(xs), 4), "ic": ic}
    return {"universo_mismo_lado": resumen(ex_u), "btc_ema200": resumen(ex_b),
            "definicion": "en % de precio, por operación, de la entrada al cierre; IC bootstrap por bloques"}


def cartera_tendencia_btc(btc_ctx, desde, hasta, media_velas=200):
    """CP-A04: línea base de CARTERA «BTC > EMA200»: largo en BTC en cada vela si la anterior cerró sobre su media de
    200 velas, fuera si no. Rentabilidad compuesta y caída máxima en [desde, hasta), frente a mantener BTC."""
    if btc_ctx is None or len(btc_ctx.c) <= media_velas + 1:
        return None
    ema = btc_ctx.ema(media_velas)
    valor = pico = 1.0
    caida = dentro = n = 0
    mantener = 1.0
    for k in range(media_velas + 1, len(btc_ctx.c)):
        if not (desde <= btc_ctx.t[k] < hasta):
            continue
        r = btc_ctx.c[k] / btc_ctx.c[k - 1] - 1
        mantener *= 1 + r
        n += 1
        if btc_ctx.c[k - 1] > ema[k - 1]:
            valor *= 1 + r
            dentro += 1
        pico = max(pico, valor)
        caida = max(caida, 1 - valor / pico)
    if not n:
        return None
    return {"rentabilidad_pct": round((valor - 1) * 100, 2), "caida_max_pct": round(caida * 100, 2),
            "tiempo_dentro_pct": round(dentro / n * 100, 1), "mantener_btc_pct": round((mantener - 1) * 100, 2),
            "velas": n, "regla": f"largo en BTC si la vela anterior cerró sobre su EMA de {media_velas} velas; si no, fuera"}
