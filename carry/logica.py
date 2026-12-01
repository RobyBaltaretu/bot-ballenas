"""Fase 1 del carry: la lógica pura. Sin red, sin órdenes, sin estado; todo son funciones de datos.

Se cobra el funding de un perpetuo CORTO cubierto con la misma cantidad COMPRADA al contado, de modo que el precio
no importa. Solo se gana si el funding cobrado supera las cuatro operaciones (abrir y cerrar cada pata) y lo que se
separe la base entre los dos precios. Las tasas de funding entran como % por hora (positivo = los largos pagan a los
cortos, es decir, lo que nos interesa).

No hay stop de precio: la cobertura es la otra pata. El riesgo real es de margen (el corto en perpetuo puede acercarse
a la liquidación en una subida fuerte aunque el contado gane lo mismo, porque están en cuentas separadas), de base y de
que el funding cambie de signo.
"""

import math

CFG_DEFECTO = {
    "comision_perp_pct": 0.045,        # taker nivel 0
    "comision_spot_pct": 0.07,         # taker nivel 0 del contado
    "deslizamiento_pct": 0.02,         # por operación, sobre el nocional
    "funding_min_anual_pct": 20.0,     # funding esperado mínimo para entrar (el del laboratorio)
    "horas_amortizacion_max": 72,      # las 4 comisiones deben recuperarse en este plazo
    "positivas_min_pct": 70.0,         # % de las últimas 48 h con funding positivo
    "semivida_funding_h": 24,          # peso de lo reciente en el funding esperado
    "base_max_pct": 0.5,               # |base| máxima para entrar
    "base_salida_pct": 1.0,            # base que obliga a salir
    "funding_salida_anual_pct": 5.0,   # funding medio por debajo de esto durante `horas_funding_bajo` horas = salir
    "horas_funding_bajo": 12,
    "horas_max": 24 * 14,
    "capital_max_pct": 50.0,           # % de la cuenta que puede estar en carry (las dos patas)
    "max_posiciones": 3,
    "max_por_moneda_pct": 20.0,        # % de la cuenta en una moneda
    "apalancamiento_perp": 2,          # del corto; el contado va sin apalancar
    "apalancamiento_max_moneda": 20,   # para estimar el margen de mantenimiento
    "liquidacion_salida_pct": 15.0,    # salir si el precio está a menos de esto % de la liquidación del corto
    "notional_min_usd": 10.0,          # mínimo por pata
    # P06-T03 (prerregistrado en CRITERIO_NETO): además de lo anterior, el beneficio neto esperado en el escenario
    # ADVERSO a 'horizonte_neto_h' tiene que ser positivo. Solo añade exigencia: nunca deja entrar algo que antes no.
    "horizonte_neto_h": 72,            # horas de funding que se dan por seguras (prudente: no hay evidencia de más)
    "base_adversa_pct": 0.3,           # cuánto puede moverse la base en contra entre entrar y salir
    "margen_seguridad_pct": 0.1,       # colchón por errores de modelo
    "multiplicador_costes_adverso": 2.0,
}
# P06-T03: criterio de entrada por beneficio neto, fijado ANTES de mirar resultados nuevos. Cambiarlo es otro criterio.
CRITERIO_NETO = {
    "id": "carry-neto-v1", "fecha": "2026-12-01",
    "regla": "funding_h × horizonte_neto_h − costes de las 4 operaciones × multiplicador adverso − base_adversa − margen "
             "> 0; se exige ADEMÁS de los filtros anteriores (funding ≥ 20 %/año, positivas, amortización, base)",
    "por_que": "el umbral de 20 %/año no garantizaba beneficio neto: con costes de ida y vuelta de ~0,31 % (0,62 % en "
               "adverso) y 72 h de funding seguro, 20 %/año da +0,16 % de funding y pierde",
    "abandono": "si en 3 meses no hay ninguna entrada válida con este criterio, el carry se archiva (P06-T06)",
}
HORAS_ANIO = 24 * 365


def cfg(**cambios):
    return dict(CFG_DEFECTO, **cambios)


def base_pct(precio_spot, precio_perp):
    """P06-T02: base en % con un signo fijo y documentado:  base = (precio_spot / precio_perp − 1) × 100.
    Negativa = el perpetuo está POR ENCIMA del contado (contango: vender el perpetuo y comprar el contado parte con
    ventaja); positiva = el perpetuo está por debajo. Los dos precios tienen que ser del MISMO momento. None si falta
    alguno o no es un precio válido (nunca se inventa)."""
    try:
        s, p = float(precio_spot), float(precio_perp)
    except (TypeError, ValueError):
        return None
    if not (math.isfinite(s) and math.isfinite(p)) or s <= 0 or p <= 0:
        return None
    return (s / p - 1) * 100


def coste_ida_vuelta_pct(c=None):
    """% del nocional que cuestan las cuatro operaciones (perp abrir y cerrar, contado comprar y vender)."""
    c = c or CFG_DEFECTO
    return round(2 * (c["comision_perp_pct"] + c["comision_spot_pct"]) + 4 * c["deslizamiento_pct"], 4)


def neto_esperado_pct(funding_h_pct, c=None, escenario="adverso"):
    """P06-T03: beneficio neto esperado (% del nocional) a horizonte_neto_h horas. En «adverso» los costes se
    multiplican y se resta la base en contra y el margen; en «central», costes normales y sin base adversa."""
    c = c or CFG_DEFECTO
    funding = max(0.0, funding_h_pct or 0.0) * c["horizonte_neto_h"]
    if escenario == "adverso":
        costes = coste_ida_vuelta_pct(c) * c["multiplicador_costes_adverso"]
        return funding - costes - c["base_adversa_pct"] - c["margen_seguridad_pct"]
    return funding - coste_ida_vuelta_pct(c)


def funding_minimo_neto_anual_pct(c=None):
    """Funding anual mínimo con el que el escenario adverso sale positivo (lo que de verdad hay que superar)."""
    c = c or CFG_DEFECTO
    necesario = coste_ida_vuelta_pct(c) * c["multiplicador_costes_adverso"] + c["base_adversa_pct"] + c["margen_seguridad_pct"]
    return necesario / c["horizonte_neto_h"] * HORAS_ANIO


def funding_esperado(historial_h, c=None):
    """Funding esperado de una moneda a partir de sus tasas horarias recientes (la más antigua primero).
    Media ponderada (lo reciente pesa más), no el último valor. None si no hay datos suficientes (< 24 horas)."""
    c = c or CFG_DEFECTO
    xs = [float(x) for x in historial_h if x is not None and math.isfinite(float(x))]
    if len(xs) < 24:
        return None
    n = len(xs)
    pesos = [0.5 ** ((n - 1 - i) / c["semivida_funding_h"]) for i in range(n)]
    h_pct = sum(p * x for p, x in zip(pesos, xs)) / sum(pesos)
    ultimas = xs[-48:]
    return {"h_pct": h_pct, "anual_pct": h_pct * HORAS_ANIO,
            "positivas_pct": 100 * sum(1 for x in ultimas if x > 0) / len(ultimas), "horas_datos": n}


def horas_amortizacion(funding_h_pct, c=None):
    """Horas que tarda el funding en pagar las cuatro operaciones. inf si el funding no es positivo."""
    if not funding_h_pct or funding_h_pct <= 0:
        return math.inf
    return coste_ida_vuelta_pct(c) / funding_h_pct


# P06-T01: toda evaluación termina en una OPORTUNIDAD o en un rechazo con código. La categoría separa «no hay
# oportunidad» (los datos son buenos y no compensa) de «datos inválidos» (no se puede juzgar).
CATEGORIA = {"OPORTUNIDAD": "oportunidad", "YA_ABIERTA": "abierta",
             "FUNDING_BAJO": "sin_oportunidad", "FUNDING_INESTABLE": "sin_oportunidad",
             "AMORTIZACION_LENTA": "sin_oportunidad", "BASE_FUERA": "sin_oportunidad", "NETO_ADVERSO_NEGATIVO": "sin_oportunidad",
             "SIN_DATOS_FUNDING": "datos_invalidos", "SIN_DATOS_BASE": "datos_invalidos"}


def evaluar_moneda(coin, historial_h, base, c=None, abierta=False):
    """Evaluación estructurada de UNA moneda (sin red): código, categoría y todas las cifras que la justifican."""
    c = c or CFG_DEFECTO
    f = funding_esperado(historial_h or [], c)
    out = {"coin": coin, "funding_anual_pct": round(f["anual_pct"], 2) if f else None,
           "funding_h_pct": f["h_pct"] if f else None, "positivas_pct": round(f["positivas_pct"], 1) if f else None,
           "horas_datos": f["horas_datos"] if f else len([x for x in (historial_h or []) if x is not None]),
           "base_pct": None if base is None else round(base, 4),
           "costes_pct": {"perp_entrada": c["comision_perp_pct"] + c["deslizamiento_pct"],
                          "perp_salida": c["comision_perp_pct"] + c["deslizamiento_pct"],
                          "spot_entrada": c["comision_spot_pct"] + c["deslizamiento_pct"],
                          "spot_salida": c["comision_spot_pct"] + c["deslizamiento_pct"]},
           "horas_amortizacion": None, "umbral_anual_pct": c["funding_min_anual_pct"],
           "neto_adverso_pct": round(neto_esperado_pct(f["h_pct"], c), 4) if f else None,
           "neto_central_pct": round(neto_esperado_pct(f["h_pct"], c, "central"), 4) if f else None}
    if f is not None and f["h_pct"] > 0:
        out["horas_amortizacion"] = round(horas_amortizacion(f["h_pct"], c), 1)
    if abierta:
        codigo = "YA_ABIERTA"
    elif f is None:
        codigo = "SIN_DATOS_FUNDING"
    elif f["anual_pct"] < c["funding_min_anual_pct"]:
        codigo = "FUNDING_BAJO"
    elif f["positivas_pct"] < c["positivas_min_pct"]:
        codigo = "FUNDING_INESTABLE"
    elif horas_amortizacion(f["h_pct"], c) > c["horas_amortizacion_max"]:
        codigo = "AMORTIZACION_LENTA"
    elif base is None:
        codigo = "SIN_DATOS_BASE"
    elif abs(base) > c["base_max_pct"]:
        codigo = "BASE_FUERA"
    elif neto_esperado_pct(f["h_pct"], c) <= 0:
        codigo = "NETO_ADVERSO_NEGATIVO"
    else:
        codigo = "OPORTUNIDAD"
    return dict(out, codigo=codigo, categoria=CATEGORIA[codigo])


def resumen_evaluaciones(evaluaciones):
    """{categoría: n} y {código: n}: cero entradas también es evidencia (cuántas por qué)."""
    por_cat, por_cod = {}, {}
    for e in evaluaciones:
        por_cat[e["categoria"]] = por_cat.get(e["categoria"], 0) + 1
        por_cod[e["codigo"]] = por_cod.get(e["codigo"], 0) + 1
    return {"por_categoria": por_cat, "por_codigo": por_cod, "n": len(evaluaciones)}


def oportunidades(funding_hist, base_pct, terreno, c=None, abiertas=()):
    """Monedas donde entrar. funding_hist: {coin: [tasas horarias %]}. base_pct: {coin: %}. terreno: {coin: datos de
    carry.terreno} con las monedas de contado aptas. Devuelve [{coin, ...}] de mejor a peor funding esperado, y los
    motivos de las descartadas en 'descartadas'."""
    c = c or CFG_DEFECTO
    ok, descartadas = [], {}
    for coin in sorted(terreno):
        if coin in abiertas:
            descartadas[coin] = "ya hay carry abierto"
            continue
        f = funding_esperado(funding_hist.get(coin) or [], c)
        if f is None:
            descartadas[coin] = "pocos datos de funding"
            continue
        b = base_pct.get(coin)
        h = horas_amortizacion(f["h_pct"], c)
        if f["anual_pct"] < c["funding_min_anual_pct"]:
            descartadas[coin] = f"funding {f['anual_pct']:.1f} %/año < {c['funding_min_anual_pct']} %"
        elif f["positivas_pct"] < c["positivas_min_pct"]:
            descartadas[coin] = f"funding positivo solo el {f['positivas_pct']:.0f} % de las últimas horas"
        elif h > c["horas_amortizacion_max"]:
            descartadas[coin] = f"las comisiones tardan {h:.0f} h en recuperarse (máx. {c['horas_amortizacion_max']})"
        elif b is None or abs(b) > c["base_max_pct"]:
            descartadas[coin] = f"base {b} % fuera de ±{c['base_max_pct']} %"
        elif neto_esperado_pct(f["h_pct"], c) <= 0:
            descartadas[coin] = (f"beneficio neto adverso {neto_esperado_pct(f['h_pct'], c):+.3f} % a "
                                 f"{c['horizonte_neto_h']} h (hace falta ≥ {funding_minimo_neto_anual_pct(c):.0f} %/año)")
        else:
            ok.append({"coin": coin, "funding_anual_pct": round(f["anual_pct"], 2), "funding_h_pct": f["h_pct"],
                       "positivas_pct": round(f["positivas_pct"], 1), "horas_amortizacion": round(h, 1), "base_pct": b})
    evaluaciones = [evaluar_moneda(coin, funding_hist.get(coin), base_pct.get(coin), c, abierta=coin in abiertas)
                    for coin in sorted(terreno)]
    return {"entrar": sorted(ok, key=lambda x: -x["funding_anual_pct"]), "descartadas": descartadas,
            "evaluaciones": evaluaciones, "resumen": resumen_evaluaciones(evaluaciones)}


def tamano(cuenta_usd, posiciones, coin, c=None):
    """Cuánto poner en una posición nueva. cuenta_usd = capital total simulado (perpetuos + contado). posiciones =
    [{coin, capital_usd}] ya abiertas. Devuelve {ok, notional_usd, margen_perp_usd, capital_usd, motivo}."""
    c = c or CFG_DEFECTO
    lev = max(1, c["apalancamiento_perp"])
    en_uso = sum(p["capital_usd"] for p in posiciones)
    if len(posiciones) >= c["max_posiciones"]:
        return {"ok": False, "motivo": f"máximo de {c['max_posiciones']} posiciones de carry"}
    libre = cuenta_usd * c["capital_max_pct"] / 100 - en_uso
    tope_moneda = cuenta_usd * c["max_por_moneda_pct"] / 100 - sum(p["capital_usd"] for p in posiciones if p["coin"] == coin)
    capital = min(libre, tope_moneda)
    # Capital de la posición = contado (N) + margen del corto (N / lev)  ->  N = capital / (1 + 1/lev)
    notional = capital / (1 + 1 / lev)
    if capital <= 0 or notional < c["notional_min_usd"]:
        return {"ok": False, "motivo": f"capital disponible {max(capital, 0):.2f} $ da menos de {c['notional_min_usd']} $ por pata"}
    return {"ok": True, "notional_usd": round(notional, 2), "margen_perp_usd": round(notional / lev, 2),
            "capital_usd": round(notional * (1 + 1 / lev), 2), "apalancamiento": lev}


def distancia_liquidacion_pct(apalancamiento, c=None):
    """% que puede SUBIR el precio desde la entrada hasta la liquidación de un corto aislado (estimación: 1/lev menos el
    margen de mantenimiento, que es 1/(2·apalancamiento máximo de la moneda))."""
    c = c or CFG_DEFECTO
    return round(100 / max(1, apalancamiento) - 100 / (2 * c["apalancamiento_max_moneda"]), 2)


def evaluar_salida(pos, mercado, c=None, ahora=0):
    """¿Hay que cerrar el carry? pos: {coin, abierta_ts, entrada_perp, apalancamiento}. mercado: {funding_hist,
    base_pct, precio_perp, horquilla_spot_pct}. Devuelve (salir, motivo). Sin stop de precio."""
    c = c or CFG_DEFECTO
    liq = pos["entrada_perp"] * (1 + distancia_liquidacion_pct(pos["apalancamiento"], c) / 100)
    precio = mercado.get("precio_perp")
    if precio and (liq - precio) / precio * 100 < c["liquidacion_salida_pct"]:
        return True, f"el precio está a {(liq - precio) / precio * 100:.1f} % de la liquidación del corto"
    b = mercado.get("base_pct")
    if b is not None and abs(b) > c["base_salida_pct"]:
        return True, f"la base se abrió a {b:+.2f} % (máx. {c['base_salida_pct']} %)"
    recientes = [x for x in (mercado.get("funding_hist") or [])[-c["horas_funding_bajo"]:] if x is not None]
    if len(recientes) >= c["horas_funding_bajo"] and sum(recientes) / len(recientes) * HORAS_ANIO < c["funding_salida_anual_pct"]:
        return True, f"funding medio de {sum(recientes) / len(recientes) * HORAS_ANIO:.1f} %/año durante {len(recientes)} h"
    if ahora and (ahora - pos["abierta_ts"]) / 3600 > c["horas_max"]:
        return True, f"tiempo máximo de {c['horas_max']} h"
    spread = mercado.get("horquilla_spot_pct")
    if spread is not None and spread > 3 * 0.05:
        return True, f"la liquidez del contado empeoró (horquilla {spread:.3f} %)"
    return False, None


# ================================================================== P06-T05: ¿compensa con el capital disponible?
# Supuestos a la vista (cámbialos si no te sirven; cambiar el criterio es una decisión de Roberto, no del código):
VIABILIDAD = {
    "horas_humanas_mes": 2.0,          # revisar alertas, desequilibrios, conciliar: estimación, no medida
    "valor_hora_usd": 10.0,            # SUPUESTO: valor de una hora de Roberto, solo para comparar
    "rotaciones_mes": 4,               # entradas y salidas al mes (cada una paga las 4 comisiones)
    "fraccion_tiempo_invertido": 0.5,  # parte del mes con carry abierto (el funding alto no dura siempre)
}
# Criterio explícito: NO COMPENSA si el beneficio neto mensual del escenario CENTRAL no supera el coste humano mensual
# (horas × valor), o si el del escenario ADVERSO es negativo.


def viabilidad(capital_usd, funding_anual_pct, c=None, v=None):
    """Dólares netos al mes esperados con este capital y este funding anual, frente al coste humano. Sin red."""
    c = c or CFG_DEFECTO
    v = dict(VIABILIDAD, **(v or {}))
    tam = tamano(capital_usd, [], "X", dict(c, max_por_moneda_pct=c["capital_max_pct"]))
    if not tam["ok"]:
        return {"compensa": False, "motivo": tam["motivo"], "capital_usd": capital_usd}
    n = tam["notional_usd"]
    horas = 730 * v["fraccion_tiempo_invertido"]
    funding_usd = n * funding_anual_pct / 100 / HORAS_ANIO * horas
    costes_central = n * coste_ida_vuelta_pct(c) / 100 * v["rotaciones_mes"]
    costes_adverso = costes_central * c["multiplicador_costes_adverso"] + n * c["base_adversa_pct"] / 100 * v["rotaciones_mes"]
    central, adverso = funding_usd - costes_central, funding_usd - costes_adverso
    humano = v["horas_humanas_mes"] * v["valor_hora_usd"]
    compensa = central > humano and adverso > 0
    motivo = ("compensa" if compensa else
              f"no compensa: {central:+.2f} $/mes central frente a {humano:.0f} $/mes de coste humano"
              + ("" if adverso > 0 else f"; {adverso:+.2f} $/mes en adverso"))
    return {"compensa": compensa, "motivo": motivo, "capital_usd": capital_usd, "notional_por_pata_usd": n,
            "capital_inmovilizado_usd": tam["capital_usd"], "funding_anual_pct": funding_anual_pct,
            "funding_usd_mes": round(funding_usd, 2), "costes_usd_mes": round(costes_central, 2),
            "neto_central_usd_mes": round(central, 2), "neto_adverso_usd_mes": round(adverso, 2),
            "coste_humano_usd_mes": round(humano, 2), "supuestos": v}


def tabla_viabilidad(capitales=(200.0, 232.0), fundings=(0.29, 7.56, 20.0, 124.1, 200.0), c=None):
    return [viabilidad(k, f, c) for k in capitales for f in fundings]


if __name__ == "__main__":
    for fila in tabla_viabilidad():
        print(f"{fila['capital_usd']:>6.0f} $ · funding {fila['funding_anual_pct']:>6.2f} %/año · neto central "
              f"{fila.get('neto_central_usd_mes', 0):+7.2f} $/mes · adverso {fila.get('neto_adverso_usd_mes', 0):+7.2f} "
              f"$/mes · {fila['motivo']}")
