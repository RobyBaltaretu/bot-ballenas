"""Referencias obligatorias de cualquier informe de rendimiento (P02-T03, plan de la auditoría). Solo calcula.

Toda política (lo que el bot operó, lo que el cerebro aceptaría...) se compara contra tres referencias calculadas
sobre EL MISMO conjunto de señales, con el MISMO resultado por señal (misma salida, mismos costes): así no se comparan
periodos ni universos distintos.

  no_operar       no entrar nunca: 0 R en cada señal.
  todas_validas   entrar en todas las señales válidas.
  regla_simple    regla fija sin cerebro ni contexto externo: solo las señales a favor del régimen de BTC
                  (si el régimen de una señal es desconocido, esa señal no entra).

El exceso es emparejado: por cada señal, R de la política menos R de la referencia. Se publica la suma, la media, un
IC bootstrap emparejado (semilla fija: reproducible) y la caída máxima acumulada de cada una.
"""
import random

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


def ic_bootstrap(difs, iteraciones=2000, semilla=12345, nivel=0.95):
    if len(difs) < 2:
        return None
    rng = random.Random(semilla)
    n = len(difs)
    medias = sorted(sum(difs[rng.randrange(n)] for _ in range(n)) / n for _ in range(iteraciones))
    a = (1 - nivel) / 2
    return [round(medias[int(a * iteraciones)], 6), round(medias[int((1 - a) * iteraciones) - 1], 6)]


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
        out["referencias"][nombre] = {
            "n": sum(1 for s in usables if seleccion_referencia(nombre, s)), "r_total": round(sum(ref), 6),
            "caida_max_r": caida_maxima(ref),
            "exceso_r_total": round(sum(difs), 6),
            "exceso_r_medio": round(sum(difs) / len(difs), 6) if difs else None,
            "ic95_exceso_medio": ic_bootstrap(difs, iteraciones, semilla)}
    return out


def senales_de_memoria(registros):
    """Registros de aprendizaje.json (real y sombra, con el veredicto del cerebro) -> señales para comparar."""
    out = []
    for r in sorted(registros, key=lambda x: x.get("ts") or 0):
        if r.get("tipo") not in ("real", "sombra"):
            continue
        out.append({"r": r.get("resultado_r"), "valida": True, "lado": r.get("lado"),
                    "regimen_btc_alcista": (r.get("rasgos") or {}).get("btc_alcista"),
                    "operada": r.get("tipo") == "real", "cerebro_abrir": (r.get("cerebro") or {}).get("abrir"),
                    "estrategia": r.get("modulo"), "moneda": r.get("moneda"), "ts": r.get("ts")})
    return out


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


if __name__ == "__main__":
    main()
