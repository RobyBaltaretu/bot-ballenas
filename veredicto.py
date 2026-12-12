"""
Veredicto por periodos de dos semanas: ¿el bot va adelante o no vale?

Semanas de LUNES a DOMINGO (UTC) contadas desde el lunes 02/11/2026, y periodos de dos semanas: 02/11-15/11, 16/11-29/11,
30/11-13/12... (Roberto, 28/11). El panel siempre muestra el periodo en curso y, al terminar uno, su veredicto final queda
archivado en registro/veredictos.jsonl (archivar()). Cada periodo se juzga con el laboratorio que le tocaba (el último
hecho entre 8 días antes de su inicio y su final), que se guarda en registro/laboratorios_veredicto.jsonl en cuanto
aparece (guardar_lab()). La prueba original (04/11-18/11, «periodo 0») queda archivada aparte con su regla de entonces.
Los criterios son los mismos en todos los periodos.

Los criterios se fijaron ANTES de ver los resultados y no los decide ninguna IA: es este código y nada más. Solo lee y
calcula: no cambia ningún límite, no toca el modo y no acerca nada a dinero real (eso sigue exigiendo promocion.py y la
aprobación expresa de Roberto).

  adelante           alguna estrategia supera el laboratorio (holdout incluido) y en vivo no va claramente peor
  cambiar_de_rumbo   ninguna estrategia de dirección lo supera, pero el carry de funding aguanta con costes
  no_vale            nada de lo anterior: no se pone dinero real

El objetivo de 20-50 € por semana se informa aparte: en dos semanas el saldo depende sobre todo de la suerte y de
estrategias que se operan para aprender, así que no decide el veredicto.
"""

import json
import os
import time
from datetime import datetime, timezone
from math import sqrt

from compat import num_es      # F5-01 (A3-U-021): coma decimal y «$» en los textos, como el panel

INICIO_TS = datetime(2026, 11, 4, tzinfo=timezone.utc).timestamp()    # periodo 0: la prueba de dos semanas
FIN_TS = datetime(2026, 11, 19, tzinfo=timezone.utc).timestamp()      # incluye todo el día 18
ANCLA_TS = datetime(2026, 11, 2, tzinfo=timezone.utc).timestamp()     # lunes 02/11: inicio de la semana 1 y del periodo 1
SEMANA = 7 * 86400
PERIODO_S = 2 * SEMANA          # cada periodo: dos semanas de lunes a domingo
MARGEN_LAB_S = 8 * 86400        # cuenta el laboratorio de la semana anterior al inicio (se ejecuta los domingos)
ARCHIVO = os.path.join("registro", "veredictos.jsonl")
ARCHIVO_LABS = os.path.join("registro", "laboratorios_veredicto.jsonl")
EUR_USD = 1.16                  # referencia del proyecto: 232 USD ≈ 200 €
OBJETIVO_EUR_SEMANA = (20, 50)
OBJETIVO_EUR_MES = (300, 400)
MIN_OPS_CONTRASTE = 10          # con menos operaciones en vivo no se puede contradecir al laboratorio
SIGMAS_PEOR = 2.0               # «claramente peor»: 2 desviaciones por debajo de lo previsto (1 R por operación)
CARRY_T_MIN = 3.0
CARRY_N_MIN = 30


def _ts(texto):
    try:
        return datetime.fromisoformat(str(texto).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def _resumen_r(filas):
    rs = [f["r_neto"] for f in filas if f.get("r_neto") is not None]
    return {"n": len(rs), "r_medio": round(sum(rs) / len(rs), 3) if rs else None,
            "pnl_usd": round(sum(f.get("pnl_neto") or 0 for f in filas), 2)}


def en_vivo(cerradas):
    """Resultado en vivo por estrategia desde el inicio de la prueba."""
    claves = sorted({f.get("estrategia") or "?" for f in cerradas})
    return {k: _resumen_r([f for f in cerradas if (f.get("estrategia") or "?") == k]) for k in claves}


def _contraste(previsto, vivo):
    """¿Lo visto en vivo contradice al laboratorio? Devuelve True, False o None si aún no hay datos para decirlo."""
    if not vivo or vivo["n"] < MIN_OPS_CONTRASTE or previsto is None:
        return None
    return vivo["r_medio"] < previsto - SIGMAS_PEOR / sqrt(vivo["n"])


def periodo(n):
    """Periodo n ≥ 1: dos semanas de lunes 00:00 a domingo 23:59 UTC, la primera desde el lunes 02/11. Vale el laboratorio
    hecho entre 8 días antes del inicio y el final (uno posterior no lo juzga). El 0 es la prueba original (04/11-18/11),
    con su regla de entonces: cualquier laboratorio desde su inicio."""
    if n <= 0:
        return {"n": 0, "inicio": INICIO_TS, "fin": FIN_TS, "lab_desde": INICIO_TS, "lab_hasta": None, "prueba": True}
    inicio = ANCLA_TS + (n - 1) * PERIODO_S
    return {"n": n, "inicio": inicio, "fin": inicio + PERIODO_S, "lab_desde": inicio - MARGEN_LAB_S, "lab_hasta": inicio + PERIODO_S}


def periodo_de(ahora):
    """El periodo que contiene ese instante (se renueva solo cada dos semanas, siempre un lunes)."""
    return periodo(max(1, int((ahora - ANCLA_TS) // PERIODO_S) + 1))


def semana_de(ahora):
    """(número, inicio, fin) de la semana de lunes a domingo que contiene ese instante (la 1 empieza el 02/11)."""
    k = int((ahora - ANCLA_TS) // SEMANA)
    return k + 1, ANCLA_TS + k * SEMANA, ANCLA_TS + (k + 1) * SEMANA


def _lab_vale(lab, per):
    g = _ts((lab or {}).get("generado"))
    return g is not None and g >= per["lab_desde"] and (per["lab_hasta"] is None or g < per["lab_hasta"])


def elegir_lab(per, actual, historial_labs=()):
    """El laboratorio que juzga el periodo: el más reciente que le vale, sea el vigente (estrategia_elegida.json) o uno ya
    guardado. Si ninguno vale, el vigente (y evaluar() dirá que no cuenta)."""
    validos = [x for x in [actual, *historial_labs] if x and _lab_vale(x, per)]
    return max(validos, key=lambda x: _ts(x["generado"])) if validos else (actual or {})


def resumen_lab(lab):
    """Lo que el veredicto necesita de un laboratorio (para guardarlo antes de que el siguiente lo sobrescriba)."""
    car = ((lab.get("investigacion") or {}).get("carry_realista") or {})
    return {"generado": lab.get("generado"), "fuente": "estrategia_elegida.json",
            "resultados": {k: {"estado_evaluacion": r.get("estado_evaluacion"),
                               "holdout": {"r_medio": (r.get("holdout") or {}).get("r_medio")},
                               "fuera_de_muestra": {"r_medio": (r.get("fuera_de_muestra") or r.get("validacion") or {}).get("r_medio")}}
                           for k, r in (lab.get("resultados") or {}).items()},
            "investigacion": {"carry_realista": {"holdout": car.get("holdout") or {},
                                                 "solo_monedas_con_contado_en_hyperliquid":
                                                     {"n": (car.get("solo_monedas_con_contado_en_hyperliquid") or {}).get("n")},
                                                 "regla_operada": {k: (car.get("regla_operada") or {}).get(k)
                                                                   for k in ("holdout", "estado", "criterio")}}}}


def historial_labs(raiz):
    try:
        with open(os.path.join(raiz, ARCHIVO_LABS), encoding="utf-8") as fh:
            return [json.loads(l) for l in fh if l.strip()]
    except (OSError, ValueError):
        return []


def guardar_lab(raiz, lab):
    """Guarda el resumen del laboratorio vigente si aún no está (el siguiente laboratorio sobrescribe el archivo)."""
    if not lab or not lab.get("generado") or any(x.get("generado") == lab["generado"] for x in historial_labs(raiz)):
        return False
    os.makedirs(os.path.dirname(os.path.join(raiz, ARCHIVO_LABS)), exist_ok=True)
    with open(os.path.join(raiz, ARCHIVO_LABS), "a", encoding="utf-8") as fh:
        fh.write(json.dumps(resumen_lab(lab), ensure_ascii=False, sort_keys=True) + "\n")
    return True


def _laboratorio(lab, vivo, per):
    """Estrategias que superan un laboratorio que cuenta para el periodo (los de antes del margen no cuentan)."""
    vigente = _lab_vale(lab, per)
    pasan = []
    for clave, r in (lab.get("resultados") or {}).items() if vigente else ():
        holdout = (r.get("holdout") or {}).get("r_medio")
        if r.get("estado_evaluacion") == "supera" and holdout is not None and holdout > 0:
            previsto = (r.get("fuera_de_muestra") or r.get("validacion") or {}).get("r_medio")
            pasan.append({"clave": clave, "r_previsto": previsto, "vivo": vivo.get(clave),
                          "contradice": _contraste(previsto, vivo.get(clave))})
    return vigente, pasan


def _carry(lab, vigente):
    """F2-05 (A1-Q-010, decisión de Roberto del 12/12): se juzga la regla que OPERA la cuenta ficticia del carry
    (criterio neto y salida a 14 días, laboratorio → carry_realista.regla_operada) y con la rentabilidad por día de
    CALENDARIO del holdout (la de por día invertido inflaba la rentabilidad y abarataba el capital necesario). La
    regla del 20 %/año sin neto sigue solo como hipótesis prerregistrada (preregistro.py), con su propio juicio."""
    r = ((lab.get("investigacion") or {}).get("carry_realista") or {}) if vigente else {}
    ro = r.get("regla_operada") or {}
    h = ro.get("holdout") or {} if not ro.get("error") else {}
    rentab, t, n = h.get("rentab_anual_calendario_pct"), h.get("t"), h.get("n")
    aguanta = rentab is not None and rentab > 0 and (t or 0) >= CARRY_T_MIN and (n or 0) >= CARRY_N_MIN
    sin_regla = bool(r) and not h
    return {"medido": bool(h), "aguanta": aguanta, "rentab_anual_pct": rentab, "t": t, "n": n,
            "regla": "operada", "estado_laboratorio": ro.get("estado"),
            "liston_neto_anual_pct": (ro.get("criterio") or {}).get("funding_minimo_neto_anual_pct"),
            "rentabilidad": "por día de calendario del holdout",
            "n_contado_hyperliquid": (r.get("solo_monedas_con_contado_en_hyperliquid") or {}).get("n"),
            "aviso": ("Este laboratorio aún no mide la regla que se opera (criterio neto y 14 días): llega con el "
                      "siguiente." if sin_regla else
                      "Regla que opera la cuenta ficticia, modelada con el contado de Binance. Faltan costes y riesgos "
                      "sin medir (préstamo, margen del corto, desajuste entre patas), así que aun aguantando es "
                      "provisional.")}


def _semana(cerradas, latente, ahora, desde, hasta, numero):
    filas = [f for f in cerradas if desde <= f["cerrada_ts"] < hasta]
    conocidas = [f["pnl_neto"] for f in filas if f.get("pnl_neto") is not None]
    en_curso = desde <= ahora < hasta
    pnl = sum(conocidas)
    total = pnl + (latente or 0) if en_curso else pnl
    return {"semana": numero, "desde": desde, "hasta": hasta, "empezada": ahora >= desde, "en_curso": en_curso,
            "n": len(filas), "desconocidas": len(filas) - len(conocidas), "cerradas_usd": round(pnl, 2),
            "latente_usd": round(latente, 2) if en_curso and latente is not None else None,
            "total_usd": round(total, 2), "total_eur": round(total / EUR_USD, 2),
            "en_positivo": total > 0, "llega_al_objetivo": total / EUR_USD >= OBJETIVO_EUR_SEMANA[0]}


def semanas_desde(cerradas, latente=None, ahora=None):
    """Todas las semanas de lunes a domingo (UTC) desde el lunes 02/11 hasta la de ahora, la más reciente primero. La en
    curso suma también lo abierto (latente). Solo informa: el objetivo semanal no decide el veredicto."""
    ahora = ahora if ahora is not None else datetime.now(timezone.utc).timestamp()
    n_actual = semana_de(ahora)[0]
    return [_semana(cerradas, latente, ahora, ANCLA_TS + (k - 1) * SEMANA, ANCLA_TS + k * SEMANA, k)
            for k in range(n_actual, 0, -1)]


def _semanas(cerradas, latente, ahora, per):
    if not per.get("prueba"):
        n0 = int((per["inicio"] - ANCLA_TS) // SEMANA) + 1
        return [_semana(cerradas, latente, ahora, per["inicio"] + i * SEMANA, per["inicio"] + (i + 1) * SEMANA, n0 + i)
                for i in range(2)]
    out = []
    for i in range(2):
        desde = per["inicio"] + i * SEMANA
        hasta = desde + SEMANA if i == 0 else per["fin"]
        filas = [f for f in cerradas if desde <= f["cerrada_ts"] < hasta]
        conocidas = [f["pnl_neto"] for f in filas if f.get("pnl_neto") is not None]
        en_curso = desde <= ahora < hasta
        pnl = sum(conocidas)
        total = pnl + (latente or 0) if en_curso else pnl
        out.append({"semana": i + 1, "desde": desde, "hasta": hasta, "empezada": ahora >= desde, "en_curso": en_curso,
                    "n": len(filas), "desconocidas": len(filas) - len(conocidas), "cerradas_usd": round(pnl, 2),
                    "latente_usd": round(latente, 2) if en_curso and latente is not None else None,
                    "total_usd": round(total, 2), "total_eur": round(total / EUR_USD, 2),
                    "en_positivo": total > 0, "llega_al_objetivo": total / EUR_USD >= OBJETIVO_EUR_SEMANA[0]})
    return out


def contra_mercado(cerradas):
    """¿El resultado es del bot o del mercado? Compara con las MISMAS operaciones (mismas monedas, entradas y salidas)
    hechas todas cortas o todas largas, con las mismas comisiones. Si todo corto habría ganado igual o más, lo ganado se
    explica por la caída del mercado y no por elegir bien. Solo informa: no entra en los criterios de la prueba."""
    filas = [f for f in cerradas if f.get("pnl_bruto") is not None and f.get("lado") in ("L", "S")]
    if not filas:
        return {"n": 0, "lectura": "Aún no hay operaciones cerradas con resultado conocido para comparar."}
    movimiento = sum((1 if f["lado"] == "L" else -1) * f["pnl_bruto"] for f in filas)     # lo que ganaría un largo en todas
    comisiones = sum(f.get("comisiones") or 0 for f in filas)
    bruto = sum(f["pnl_bruto"] for f in filas)
    bot, corto, largo = bruto - comisiones, -movimiento - comisiones, movimiento - comisiones
    cortos = sum(f["lado"] == "S" for f in filas)
    if bot <= corto:
        lectura = (f"Las mismas {len(filas)} operaciones, todas cortas, habrían dado {num_es(corto, 2, True)} $ frente a {num_es(bot, 2, True)} $ del bot: "
                   "el resultado se explica por la caída del mercado, no por elegir bien la dirección.")
    else:
        lectura = (f"Las mismas {len(filas)} operaciones, todas cortas, habrían dado {num_es(corto, 2, True)} $ frente a {num_es(bot, 2, True)} $ del bot: "
                   f"elegir la dirección sumó {num_es(bot - corto, 2, True)} $ (con tan pocas operaciones aún puede ser azar).")
    return {"n": len(filas), "bot_usd": round(bot, 2), "todo_corto_usd": round(corto, 2), "todo_largo_usd": round(largo, 2),
            "cortos": cortos, "largos": len(filas) - cortos, "mejor_que_todo_corto": bot > corto,
            "nota": "Sin funding en ninguna de las tres cifras (comisiones iguales).", "lectura": lectura}


def _capital_necesario(rentab_anual_pct):
    """Capital que haría falta para 300-400 €/mes con esa rentabilidad anual: lo que hay que tener para ese objetivo."""
    if not rentab_anual_pct or rentab_anual_pct <= 0:
        return None
    return [round(m * 12 / (rentab_anual_pct / 100)) for m in OBJETIVO_EUR_MES]


def evaluar(lab, cerradas, latente=None, saldo=None, ahora=None, per=None):
    """lab: estrategia_elegida.json. cerradas: [{estrategia, cerrada_ts, pnl_neto, r_neto}] de la cuenta simulada.
    per: el periodo a juzgar (periodo(n)); por defecto, el que contiene «ahora»."""
    ahora = ahora if ahora is not None else datetime.now(timezone.utc).timestamp()
    per = per or periodo_de(ahora)
    cerradas = [f for f in cerradas if f.get("cerrada_ts") and per["inicio"] <= f["cerrada_ts"] < per["fin"]]
    vivo = en_vivo(cerradas)
    vigente, pasan = _laboratorio(lab, vivo, per)
    carry = _carry(lab, vigente)
    confirmadas = [p for p in pasan if p["contradice"] is not True]
    if confirmadas:
        resultado = "adelante"
    elif carry["aguanta"]:
        resultado = "cambiar_de_rumbo"
    else:
        resultado = "no_vale"
    terminada = ahora >= per["fin"]
    if not vigente:
        # Sin laboratorio que cuente para el periodo no se puede juzgar: «pendiente» mientras dura y, si acaba así,
        # «sin_laboratorio» (la prueba original lo daba por «no vale»; se conserva para el periodo 0).
        resultado = "pendiente" if not terminada else ("no_vale" if per["n"] == 0 else "sin_laboratorio")
    criterios = [
        {"clave": "laboratorio", "texto": "Alguna estrategia supera un laboratorio de estas dos semanas, holdout incluido",
         "estado": "cumple" if pasan else ("no_cumple" if vigente else "pendiente"),
         "detalle": ", ".join(p["clave"] for p in pasan) if pasan else
                    ("Ninguna en el último laboratorio." if vigente else "Aún no hay laboratorio de estas semanas.")},
        {"clave": "vivo", "texto": "En vivo no va claramente peor de lo que predice el laboratorio",
         "estado": "pendiente" if not pasan or all(p["contradice"] is None for p in pasan) else
                   ("cumple" if confirmadas else "no_cumple"),
         "detalle": f"Se contrasta a partir de {MIN_OPS_CONTRASTE} operaciones de la estrategia que supere el laboratorio."},
        {"clave": "carry", "texto": "El carry de funding aguanta con costes (alternativa si no hay estrategia)",
         "estado": "cumple" if carry["aguanta"] else ("no_cumple" if vigente else "pendiente"),
         "detalle": carry["aviso"] if vigente else "Aún no hay laboratorio de estas semanas."},
    ]
    return {"periodo": per["n"], "prueba": bool(per.get("prueba")), "inicio": per["inicio"], "fin": per["fin"],
            "terminada": terminada, "resultado": resultado, "lab_fuente": lab.get("fuente"),
            "provisional": not terminada, "dias_restantes": max(0, round((per["fin"] - ahora) / 86400, 1)),
            "lab_generado": lab.get("generado"), "lab_vigente": vigente, "criterios": criterios, "estrategias_superan": pasan,
            "carry": carry, "en_vivo": vivo, "contra_mercado": contra_mercado(cerradas),
            "semanas": _semanas(cerradas, latente, ahora, per),
            "objetivo": {"eur_semana": OBJETIVO_EUR_SEMANA, "eur_mes": OBJETIVO_EUR_MES,
                         "pct_semana_sobre_saldo": [round(e * EUR_USD / saldo * 100, 1) for e in OBJETIVO_EUR_SEMANA] if saldo else None,
                         "capital_eur_con_carry": _capital_necesario(carry["rentab_anual_pct"])}}


# ---------------------------------------------------------------- archivo de periodos cerrados (automático)
def historial(raiz):
    """Veredictos finales de los periodos ya terminados, del más reciente al más antiguo."""
    try:
        with open(os.path.join(raiz, ARCHIVO), encoding="utf-8") as fh:
            filas = [json.loads(l) for l in fh if l.strip()]
    except (OSError, ValueError):
        return []
    return sorted(filas, key=lambda f: f.get("periodo") or 0, reverse=True)


def archivar(raiz, lab, cerradas, ahora=None):
    """Guarda el laboratorio vigente (guardar_lab) y el veredicto final de los periodos terminados que aún no estén
    archivados (todos desde el 02/11, y la prueba original como periodo 0), cada uno con SU laboratorio. Lo llama el panel
    en cada vuelta del analista, así que ocurre solo, minutos después del cierre. Nunca reescribe una línea ya guardada.
    Devuelve los periodos archivados en esta llamada."""
    ahora = ahora if ahora is not None else datetime.now(timezone.utc).timestamp()
    guardar_lab(raiz, lab)
    labs = historial_labs(raiz)
    hechos = {f.get("periodo") for f in historial(raiz)}
    actual = periodo_de(ahora)["n"]
    nuevos = []
    for n in range(0, actual):
        per = periodo(n)
        if n in hechos or ahora < per["fin"]:
            continue
        lab_p = lab if n == 0 else elegir_lab(per, lab, labs)
        v = evaluar(lab_p, cerradas, None, None, ahora=per["fin"], per=per)
        v.update(archivado_ts=ahora, archivado_tarde=ahora - per["fin"] > 86400)
        os.makedirs(os.path.dirname(os.path.join(raiz, ARCHIVO)), exist_ok=True)
        with open(os.path.join(raiz, ARCHIVO), "a", encoding="utf-8") as fh:
            fh.write(json.dumps(v, ensure_ascii=False, sort_keys=True) + "\n")
        nuevos.append(n)
    return nuevos


def resumen_determinista(cerradas, desde=None, ahora=None):
    """P01-T06: sustituye al informe de la IA. Cifras calculadas por código, con su fuente, sin texto generado.
    cerradas: filas de operaciones cerradas del modo (r_neto, pnl_neto, estrategia, cerrada_ts)."""
    ahora = time.time() if ahora is None else ahora
    filas = [f for f in cerradas if desde is None or (f.get("cerrada_ts") or 0) >= desde]
    total = _resumen_r(filas)
    rs = sorted((f["r_neto"] for f in filas if f.get("r_neto") is not None), reverse=True)
    sin_mejores = round(sum(rs[2:]) / len(rs[2:]), 3) if len(rs) > 2 else None
    # F1-06 (A3-U-001): «cerradas» cuenta TODAS las que cuentan (como Inicio y «Por vía»); las que no tienen R, aparte.
    desconocidas = sum(1 for f in filas if f.get("pnl_neto") is None)
    hallazgos = [f"Operaciones cerradas: {len(filas)}"
                 + (f" ({total['n']} con R" + (f", {desconocidas} sin resultado" if desconocidas else "") + ")."
                    if total["n"] != len(filas) else ".")]
    if total["n"]:
        hallazgos.append(f"Media {num_es(total['r_medio'], 3, True)} R; resultado neto {num_es(total['pnl_usd'], 2, True)} $.")
        ganan = sum(1 for r in rs if r > 0)
        hallazgos.append(f"Ganan {ganan} de {len(rs)} ({100 * ganan / len(rs):.0f} %).")
        if sin_mejores is not None:
            hallazgos.append(f"Sin las dos mejores, la media queda en {num_es(sin_mejores, 3, True)} R.")
    import referencias
    conc = referencias.concentracion([dict(f) for f in filas])          # P02-T05: todo informe revela concentración
    if conc["depende_de_una"]:
        hallazgos.append("El resultado positivo depende de una sola operación: sin ella sería negativo.")
    if conc["n_efectivo"]:
        hallazgos.append(f"Equivale a {num_es(conc['n_efectivo'], 1)} operaciones independientes (concentración).")
    if total["n"] < MIN_OPS_CONTRASTE:
        hallazgos.append(f"Con menos de {MIN_OPS_CONTRASTE} operaciones nada de esto es concluyente.")
    cierres = [f.get("cerrada_ts") for f in filas if f.get("cerrada_ts")]
    return {"ts": ahora, "hallazgos": hallazgos, "total": total, "por_estrategia": en_vivo(filas),
            # F1-04 (A3-U-015): la fecha de los DATOS (último cierre contado), no la del cálculo.
            "datos_ts": max(cierres) if cierres else None,
            "cerradas": len(filas), "desconocidas": desconocidas, "desde": desde,
            "concentracion": conc,
            "r_medio_sin_dos_mejores": sin_mejores,
            "ia": {"estado": "retirada"},
            "fuente": "registro/ledger.jsonl (operaciones cerradas del modo actual); cálculo: veredicto.resumen_determinista"}


# ------------------------------------------------------------------ P13: informe determinista de la liga
def informe_liga(tabla, desde=None):
    """Informe de la liga SIN IA: clasificación, promociones, degradaciones, próximas a puerta, bloqueadas, motivos,
    cambios de versión, resultado por familia, concentración, costes y referencias. No recomienda nada: ordenar no
    es promocionar y ninguna cifra es una recomendación financiera."""
    filas = list((tabla or {}).get("filas") or [])
    eventos = [e for e in (tabla or {}).get("eventos") or [] if desde is None or (e.get("ts") or 0) >= desde]
    por_tipo = {}
    for e in eventos:
        por_tipo.setdefault(e.get("tipo"), []).append(
            {k: e.get(k) for k in ("ts", "participante", "version", "de", "a", "motivo")})

    def corto(f):
        m = f.get("metricas") or {}
        return {"id": f.get("id"), "estado": f.get("estado"), "version": f.get("version"), "familia": f.get("familia"),
                "n": m.get("n_cerradas"), "r_neto_medio": m.get("r_neto_medio"), "ic": m.get("ic_r_neto"),
                "uplift": m.get("uplift_medio"), "costes_sobre_bruto": m.get("costes_sobre_bruto"),
                "top5_frac_beneficio": m.get("top5_frac_beneficio"), "caida_max_r": m.get("caida_max_r"),
                "faltan": f.get("criterios_pendientes") or []}
    cerca = [corto(f) for f in filas if f.get("promocionable") and 0 < len(f.get("criterios_pendientes") or []) <= 2]
    familias = {}
    for f in filas:
        m = f.get("metricas") or {}
        g = familias.setdefault(f.get("familia") or "?", {"participantes": 0, "operaciones": 0, "r_total": 0.0})
        g["participantes"] += 1
        g["operaciones"] += m.get("n_cerradas") or 0
        if m.get("r_neto_medio") is not None and m.get("n_cerradas"):
            g["r_total"] = round(g["r_total"] + m["r_neto_medio"] * m["n_cerradas"], 4)
    hallazgos = [f"{len(filas)} participantes en la liga."]
    niveles = [f for f in filas if f.get("estado") in ("SIMULADO_PROBATORIO", "SIMULADO_CONFIRMATORIO",
                                                         "SIMULADO_APROBADO")]
    hallazgos.append(f"{len(niveles)} con nivel simulado en la cuenta principal" + (
        ": " + ", ".join(f"{f['id']} ({f['estado']})" for f in niveles) if niveles else
        " (ninguna estrategia ha superado una puerta)."))
    bloq = [f for f in filas if f.get("estado") == "BLOQUEADA"]
    if bloq:
        hallazgos.append("Bloqueadas: " + "; ".join(f"{f['id']}: {f.get('motivo')}" for f in bloq) + ".")
    if cerca:
        hallazgos.append("A una o dos condiciones de su puerta: " + ", ".join(c["id"] for c in cerca) + ".")
    hallazgos.append("Implementar la puerta no significa que ninguna estrategia la haya superado; la liga nunca "
                     "promociona a testnet ni a real.")
    return {"hallazgos": hallazgos, "clasificacion": [corto(f) for f in filas],
            "promociones": por_tipo.get("promocion", []), "degradaciones": por_tipo.get("degradacion", []),
            "bloqueos": por_tipo.get("bloqueo", []), "cambios_version": por_tipo.get("nueva_version", []),
            "proximas_a_puerta": cerca, "bloqueadas": [corto(f) for f in bloq], "por_familia": familias,
            "referencias": {f["id"]: {"referencia": (f.get("metricas") or {}).get("referencia_nota") or "no operar",
                                      "uplift": (f.get("metricas") or {}).get("uplift_medio"),
                                      "ic_uplift": (f.get("metricas") or {}).get("ic_uplift")} for f in filas},
            "nota": "solo informa; no es una recomendación financiera",
            "fuente": "liga_estado.json y registro/liga_eventos.jsonl; cálculo: veredicto.informe_liga"}
