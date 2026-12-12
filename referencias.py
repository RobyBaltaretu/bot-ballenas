"""Referencias obligatorias de cualquier informe de rendimiento (P02-T03, plan de la auditoría). Solo calcula.

Toda política (lo que el bot operó, lo que el cerebro aceptaría...) se compara contra tres referencias calculadas
sobre EL MISMO conjunto de señales, con el MISMO resultado por señal (misma salida, mismos costes): así no se comparan
periodos ni universos distintos.

  no_operar       no entrar nunca: 0 R en cada señal.
  todas_validas   entrar en todas las señales válidas.
  regla_simple    regla fija sin cerebro ni contexto externo: solo las señales a favor del régimen de BTC
                  (si el régimen de una señal es desconocido, esa señal no entra).

El exceso es emparejado: por cada señal, R de la política menos R de la referencia. Se publica la suma, la media, un
IC bootstrap emparejado por bloques de DÍAS (F2-03: validacion.ic_por_bloques; semilla fija, reproducible) y la caída
máxima acumulada de cada una.
"""
import validacion as vd

REFERENCIAS = ("no_operar", "todas_validas", "regla_simple")


def seleccion_referencia(nombre, senal):
    if nombre == "no_operar":
        return False
    if nombre == "todas_validas":
        return bool(senal.get("valida", True))
    if nombre == "regla_simple":
        reg = senal.get("regimen_btc_alcista")
        return bool(senal.get("valida", True)) and reg is not None and (senal.get("lado") == "L") == reg
    raise ValueError(f"referencia desconocida: {nombre}")


def _serie(senales, elegir):
    return [s["r"] if elegir(s) else 0.0 for s in senales]


def caida_maxima(serie):
    pico = acum = peor = 0.0
    for x in serie:
        acum += x
        pico = max(pico, acum)
        peor = max(peor, pico - acum)
    return round(peor, 6)


def ic_bootstrap(difs, dias, iteraciones=2000, semilla=12345, nivel=0.95):
    """[inferior, superior] del IC de la media, remuestreando DÍAS enteros (F2-03, A1-Q-014): ya no remuestrea
    observaciones una a una. dias: el día UTC (o marca de tiempo) de cada observación; sin días, None."""
    dias = [vd.dia_utc(d) if isinstance(d, float) or (isinstance(d, int) and d > 10 ** 6) else d for d in dias]
    r = vd.ic_por_bloques(difs, dias, nivel=nivel, iteraciones=iteraciones, semilla=semilla)
    if not r or r["inferior"] is None:
        return None
    return [r["inferior"], r["superior"]]


def comparar(senales, politica, iteraciones=2000, semilla=12345):
    """senales: [{"r": R neto con la misma salida y costes, "valida": bool, "lado": "L"/"S",
    "regimen_btc_alcista": bool|None, ...}] (en orden temporal; señales sin R se descartan y se cuentan).
    politica: función(señal) -> bool (¿la política la operó / la aceptaría?)."""
    usables = [s for s in senales if s.get("r") is not None]
    sin_r = len(senales) - len(usables)
    pol = _serie(usables, politica)
    out = {"n_senales": len(usables), "sin_resultado": sin_r,
           "politica": {"n": sum(1 for s in usables if politica(s)), "r_total": round(sum(pol), 6),
                        "caida_max_r": caida_maxima(pol)},
           "referencias": {}}
    for nombre in REFERENCIAS:
        ref = _serie(usables, lambda s, n=nombre: seleccion_referencia(n, s))
        difs = [p - r for p, r in zip(pol, ref)]
        dias = [s.get("ts") for s in usables]
        out["referencias"][nombre] = {
            "n": sum(1 for s in usables if seleccion_referencia(nombre, s)), "r_total": round(sum(ref), 6),
            "caida_max_r": caida_maxima(ref),
            "exceso_r_total": round(sum(difs), 6),
            "exceso_r_medio": round(sum(difs) / len(difs), 6) if difs else None,
            "ic95_exceso_medio": ic_bootstrap(difs, dias, iteraciones, semilla),
            "ic_unidad": "día UTC de la señal"}
    return out


def senales_de_memoria(registros):
    """Registros de aprendizaje.json (real y sombra, con el veredicto del cerebro) -> señales para comparar."""
    out = []
    for r in sorted(registros, key=lambda x: x.get("ts") or 0):
        if r.get("tipo") not in ("real", "sombra") or r.get("solo_liga"):     # H6: población anterior a P13
            continue
        out.append({"r": r.get("resultado_r"), "valida": True, "lado": r.get("lado"),
                    "regimen_btc_alcista": (r.get("rasgos") or {}).get("btc_alcista"),
                    "operada": r.get("tipo") == "real", "cerebro_abrir": (r.get("cerebro") or {}).get("abrir"),
                    "estrategia": r.get("modulo"), "moneda": r.get("moneda"), "ts": r.get("ts")})
    return out


# ------------------------------------------------------------------ P02-T04: aceptadas frente a rechazadas
def _media(xs):
    return round(sum(xs) / len(xs), 4) if xs else None


def juzgadas_del_cerebro(registros):
    """Las mismas que usa el probador: real o sombra, cerradas, con predicción y sin abstención."""
    return [r for r in registros if r.get("tipo") in ("real", "sombra") and r.get("cerebro")
            and r.get("resultado_r") is not None and r["cerebro"].get("prediccion") is not None
            and not r["cerebro"].get("abstencion") and not r.get("solo_liga")]     # H6


def comparar_cerebro(registros, iteraciones=2000, semilla=12345):
    """Comparación aceptadas/rechazadas del cerebro.
    bruta:     como el probador (mezcla ejecuciones, estrategias y periodos): solo para reproducir la cifra observada.
    homogenea: misma ejecución (solo sombras: las dos ramas modeladas igual), misma estrategia (estratos con las dos
               ramas) y misma ventana temporal (solapamiento de las dos ramas). Diferencia por estrato ponderada por
               n_a·n_r/(n_a+n_r), con IC bootstrap estratificado. Lo que no se puede emparejar se cuenta, no se fuerza.
    Es una CORRELACIÓN: no demuestra que el cerebro cause nada."""
    regs = juzgadas_del_cerebro(registros)
    acep = [r["resultado_r"] for r in regs if r["cerebro"].get("abrir")]
    rech = [r["resultado_r"] for r in regs if not r["cerebro"].get("abrir")]
    bruta = {"aceptadas": {"n": len(acep), "r_medio": _media(acep)}, "rechazadas": {"n": len(rech), "r_medio": _media(rech)},
             "diferencia": round(_media(acep) - _media(rech), 4) if acep and rech else None}
    confusores = {}
    for r in regs:
        k = ("aceptada" if r["cerebro"].get("abrir") else "rechazada", r["tipo"], r.get("modulo") or "?")
        confusores[k] = confusores.get(k, 0) + 1
    excluidas = {"ejecucion_distinta": sum(1 for r in regs if r["tipo"] != "sombra")}
    sombras = [r for r in regs if r["tipo"] == "sombra"]
    ts_a = [r.get("ts") or 0 for r in sombras if r["cerebro"].get("abrir")]
    ts_r = [r.get("ts") or 0 for r in sombras if not r["cerebro"].get("abrir")]
    if ts_a and ts_r:
        ini, fin = max(min(ts_a), min(ts_r)), min(max(ts_a), max(ts_r))
        dentro = [r for r in sombras if ini <= (r.get("ts") or 0) <= fin]
    else:
        dentro = []
    excluidas["fuera_de_ventana_comun"] = len(sombras) - len(dentro)
    estratos = {}
    for r in dentro:
        e = estratos.setdefault(r.get("modulo") or "?", {"a": [], "r": []})
        e["a" if r["cerebro"].get("abrir") else "r"].append(r["resultado_r"])
    validos = {k: v for k, v in estratos.items() if v["a"] and v["r"]}
    excluidas["estrategia_sin_pareja"] = sum(len(v["a"]) + len(v["r"]) for k, v in estratos.items() if k not in validos)

    def combinada(est):
        num = den = 0.0
        for v in est.values():
            w = len(v["a"]) * len(v["r"]) / (len(v["a"]) + len(v["r"]))
            num += w * (sum(v["a"]) / len(v["a"]) - sum(v["r"]) / len(v["r"]))
            den += w
        return num / den if den else None

    dif = combinada(validos)
    ic = None
    if dif is not None:
        # F2-03 (A1-Q-014): se remuestrean DÍAS enteros (las del mismo día entran o salen juntas), no casos sueltos.
        por_dia = {}
        for r in dentro:
            if (r.get("modulo") or "?") in validos:
                por_dia.setdefault(vd.dia_utc(r.get("ts")), []).append(
                    (r.get("modulo") or "?", bool(r["cerebro"].get("abrir")), r["resultado_r"]))

        def est_dias(muestra):
            est = {}
            for d in muestra:
                for mod, abrir, res in por_dia[d]:
                    est.setdefault(mod, {"a": [], "r": []})["a" if abrir else "r"].append(res)
            return combinada({k: v for k, v in est.items() if v["a"] and v["r"]})

        lim = vd.bootstrap_dias([d for d in por_dia if d is not None], est_dias, 0.95, iteraciones, semilla) \
            if None not in por_dia else None
        ic = [round(lim[0], 4), round(lim[1], 4)] if lim else None
    homogenea = {"estratos": {k: {"n_aceptadas": len(v["a"]), "n_rechazadas": len(v["r"]),
                                  "diferencia": round(sum(v["a"]) / len(v["a"]) - sum(v["r"]) / len(v["r"]), 4)}
                              for k, v in sorted(validos.items())},
                 "n": sum(len(v["a"]) + len(v["r"]) for v in validos.values()),
                 "diferencia": round(dif, 4) if dif is not None else None, "ic95": ic, "ic_unidad": "día UTC",
                 "excluidas": excluidas}
    return {"bruta": bruta, "confusores": {"|".join(k): n for k, n in sorted(confusores.items())},
            "homogenea": homogenea, "nota": "correlación, no causalidad; con pocos casos por estrato no es concluyente"}


# ------------------------------------------------------------------ P02-T05: concentración
def _grupo(filas, clave, valor):
    out = {}
    for f in filas:
        k = str(f.get(clave)) if f.get(clave) is not None else "desconocido"
        out.setdefault(k, []).append(f[valor])
    return {k: {"n": len(v), "total": round(sum(v), 4), "medio": round(sum(v) / len(v), 4)} for k, v in sorted(out.items())}


def concentracion(filas, valor="r_neto"):
    """¿De qué depende el resultado? filas: operaciones cerradas con 'valor' (r_neto o pnl_neto), lado, moneda,
    estrategia, regimen_btc_alcista y cerrada_ts (epoch). Las filas sin valor se cuentan aparte, no se inventan.
    Herfindahl sobre la contribución absoluta de cada operación; n efectivo = 1 / Herfindahl."""
    import time as _t
    validas = [f for f in filas if f.get(valor) is not None]
    xs = sorted((f[valor] for f in validas), reverse=True)
    total = sum(xs)
    absoluto = sum(abs(x) for x in xs)
    hhi = sum((abs(x) / absoluto) ** 2 for x in xs) if absoluto else None
    sin = {k: (round(sum(xs[k:]), 4) if len(xs) > k else None) for k in (1, 2, 5)}
    for f in validas:
        f.setdefault("_mes", _t.strftime("%Y-%m", _t.gmtime(f["cerrada_ts"])) if f.get("cerrada_ts") else None)
    return {"valor": valor, "n": len(validas), "sin_valor": len(filas) - len(validas), "total": round(total, 4),
            "mejores": {k: round(sum(xs[:k]), 4) for k in (1, 2, 5)},
            "total_sin_mejores": sin,
            "herfindahl": round(hhi, 4) if hhi is not None else None,
            "n_efectivo": round(1 / hhi, 2) if hhi else None,
            "por_lado": _grupo(validas, "lado", valor), "por_regimen": _grupo(validas, "regimen_btc_alcista", valor),
            "por_moneda": _grupo(validas, "moneda", valor), "por_estrategia": _grupo(validas, "estrategia", valor),
            "por_mes": _grupo(validas, "_mes", valor),
            "depende_de_una": bool(total > 0 and sin[1] is not None and sin[1] <= 0)}


# ------------------------------------------------------------------ P07-T03: valor económico incremental del cerebro
def uplift_cerebro(senales, iteraciones=2000, semilla=12345, bandas=4):
    """Valor económico del filtro del cerebro frente a «operar todas» sobre las MISMAS señales (emparejado).
    senales: [{"r", "prediccion", "abrir" (bool), "ts", "riesgo_usd" opcional}] en orden temporal (sin "ts", sin IC); las de abstención o sin R
    no entran (se cuentan). La exactitud NO es la métrica principal: lo es el R (y USD) incremental neto con su IC.
      incremental por señal = R si la acepta − R si se operase todo = −R de las que rechaza."""
    usables = [s for s in senales if s.get("r") is not None and s.get("abrir") is not None]
    fuera = len(senales) - len(usables)
    if not usables:
        return {"n": 0, "fuera": fuera}
    pol = [s["r"] if s["abrir"] else 0.0 for s in usables]
    todas = [s["r"] for s in usables]
    inc = [p - t for p, t in zip(pol, todas)]
    usd = [(s["r"] if s["abrir"] else 0.0) * s["riesgo_usd"] - s["r"] * s["riesgo_usd"]
           for s in usables if s.get("riesgo_usd") is not None]
    acept = [s for s in usables if s["abrir"]]
    rech = [s for s in usables if not s["abrir"]]
    con_pred = sorted((s for s in usables if s.get("prediccion") is not None), key=lambda s: s["prediccion"])
    calib = []
    if con_pred:
        tam = max(1, len(con_pred) // bandas)
        for i in range(0, len(con_pred), tam):
            g = con_pred[i:i + tam]
            calib.append({"prediccion_media": round(sum(x["prediccion"] for x in g) / len(g), 4),
                          "r_real_medio": round(sum(x["r"] for x in g) / len(g), 4), "n": len(g)})
    return {"n": len(usables), "fuera": fuera,
            "r_incremental_total": round(sum(inc), 4), "r_incremental_medio": round(sum(inc) / len(inc), 4),
            "ic95_r_incremental_medio": ic_bootstrap(inc, [s.get("ts") for s in usables], iteraciones, semilla),
            "ic_unidad": "día UTC de la señal",
            "usd_incremental_total": round(sum(usd), 2) if usd else None,
            "caida_max_r": {"cerebro": caida_maxima(pol), "operar_todas": caida_maxima(todas)},
            "cobertura": round(len(acept) / len(usables), 4),
            "falsos_positivos": sum(1 for s in acept if s["r"] < 0), "falsos_negativos": sum(1 for s in rech if s["r"] > 0),
            "calibracion": calib,
            "nota": "uplift > 0 con IC por encima de 0 = el filtro añade valor; la exactitud por sí sola no dice nada"}


def main(argv=None):
    """python referencias.py [aprendizaje.json]: compara lo operado y lo que el cerebro aceptaría con las referencias."""
    import json
    import sys
    argv = sys.argv[1:] if argv is None else argv
    ruta = argv[0] if argv else "aprendizaje.json"
    with open(ruta, encoding="utf-8") as fh:
        senales = senales_de_memoria(json.load(fh).get("registros", []))
    for nombre, politica in (("operadas", lambda s: s["operada"]), ("cerebro_aceptaria", lambda s: s["cerebro_abrir"] is True)):
        print(nombre, json.dumps(comparar(senales, politica), ensure_ascii=False))
    with open(ruta, encoding="utf-8") as fh:
        regs = json.load(fh).get("registros", [])
    print("cerebro_aceptadas_rechazadas", json.dumps(comparar_cerebro(regs), ensure_ascii=False))
    juzg = sorted(juzgadas_del_cerebro(regs), key=lambda r: r.get("ts") or 0)
    print("cerebro_uplift", json.dumps(uplift_cerebro([{"r": r["resultado_r"], "abrir": bool(r["cerebro"].get("abrir")),
                                                        "prediccion": r["cerebro"].get("prediccion"), "ts": r.get("ts")} for r in juzg]),
                                       ensure_ascii=False))


if __name__ == "__main__":
    main()
