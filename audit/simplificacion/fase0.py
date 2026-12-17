"""Fase 0 del plan de simplificación (registro_desarrollo/PLAN_SIMPLIFICACION.md), pedida por Roberto el 17/12/2026.

Mide, con los datos EXACTOS del último laboratorio guardado (datos_lab_versiones/), cómo rendirían en la cuenta
principal las versiones simples que se proponen, frente a como se operan hoy. Solo lee: no escribe nada en la carpeta
del bot (ni registro de variantes, ni holdout, ni promociones). No activa ni cambia nada.

Población: las 10 monedas del piloto, con la cartera del piloto (1 % por operación, 3 posiciones, 3 % de riesgo
abierto; vd.cartera_produccion). Fuera de muestra: los parámetros que el walk-forward eligió en cada tramo
(`elecciones_por_tramo` del laboratorio). Holdout: los parámetros finales, informado aparte.

Variantes, siempre con las mismas señales de partida:
  hoy        salida de la estrategia, stop ≤ 25 %, filtros de hoy (régimen, funding en contra, volatilidad extrema)
  simple     solo stop o tiempo máximo, stop ≤ 8 %, solo el régimen de BTC (lo que propone el plan)
  y dos intermedias para separar efectos: «hoy con stop ≤ 8 %» y «salida simple con stop ≤ 25 %».

Ojo: las versiones simples salen de estudios hechos con estos mismos datos. Esto dice qué cabe esperar y con qué
frecuencia; no es una validación. Por eso se prerregistran y se juzgan con datos nuevos.

Uso: python fase0.py <raiz_codigo> <raiz_datos> <salida.json>
"""
import json
import os
import sys
from datetime import datetime, timezone

CODIGO, DATOS, SALIDA = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, CODIGO)
sys.dont_write_bytecode = True
import configuracion as conf  # noqa: E402
import laboratorio as L  # noqa: E402
import validacion as vd  # noqa: E402
import versiones_datos  # noqa: E402
from senales import barras_max  # noqa: E402

c = conf.validar(dict(conf.DEFECTOS, **json.load(open(os.path.join(DATOS, "config.json"), encoding="utf-8"))),
                 entorno={})
lab = c["laboratorio"]
L.configurar_globales(c)
fees = (c["comisiones"]["taker_pct"] / 100, c["comisiones"]["maker_pct"] / 100)
elegida = json.load(open(os.path.join(DATOS, "estrategia_elegida.json"), encoding="utf-8"))
carpeta = os.path.join(DATOS, "datos_lab_versiones")
ruta = os.path.join(carpeta, elegida["run_id"] + ".json.gz")
d, fin_ms = versiones_datos.cargar(ruta, compacto=True)
ms = d["mercados"]["4h"]
btc = d["btc"]["4h"]
L.VELAS_FINAS.clear()
L.VELAS_FINAS.update({m.moneda: m for m in d["mercados"].get("1h") or []})
t0, t1 = min(m.ctx.t[0] for m in ms), max(m.ctx.t[-1] for m in ms)
part = vd.particionar(t0, t1, lab["pliegues"], lab["fraccion_holdout"])
embargo = lab["embargo_barras"] * 240 * 60
lim = L.limites_piloto(c)
dia = lambda ts: datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%d")
print("datos", elegida["run_id"], versiones_datos.hash_de(d), "· pruebas", dia(part["pliegues"][0][0]), "→",
      dia(part["holdout"][0]), "· holdout →", dia(t1), flush=True)
piloto = sorted((c.get("piloto_real") or {}).get("mercados") or [])
ms_p = [m for m in ms if m.moneda in piloto]
print("monedas del piloto con datos:", ", ".join(m.moneda for m in ms_p), flush=True)


class SoloRegimen(L.FiltroProduccion):
    """Lo que propone el plan: solo mercados del piloto y régimen de BTC (fuera funding en contra y volatilidad)."""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.funding_max = None
        self.m1h = {}


def operaciones(nombre, clave, params, salida, sl_max, filtro_cls):
    L.SL_MAX_PCT = sl_max
    filtro = filtro_cls(c, clave, btc, d["mercados"].get("1h"))
    trades = []
    extras = L.extras_modulo(nombre, params, ms_p, {})
    for m in ms_p:
        fn = extras.get(m.moneda)
        if fn is not None:
            trades += L.simular(m, nombre, params, salida, barras_max(nombre, params), fees, fn, filtro=filtro)
    return sorted(trades, key=lambda t: t["t"]), dict(filtro.descartes)


def resumen(hechas, cart, dias_periodo):
    rs = [t["r"] for t in hechas]
    ic = vd.ic_por_bloques(rs, [vd.dia_utc(t["t"]) for t in hechas]) if len(rs) >= 2 else None
    salidas = {}
    for t in hechas:
        salidas[t["salida"]] = salidas.get(t["salida"], 0) + 1
    return {"n": len(rs), "ops_mes": round(len(rs) / (dias_periodo / 30.44), 2) if dias_periodo else None,
            "r_medio": round(vd.media(rs), 4) if rs else None,
            "ganan_pct": round(100 * sum(r > 0 for r in rs) / len(rs), 1) if rs else None,
            "ic90_dias": [ic["inferior"], ic["superior"]] if ic else None,
            "resultado_pct": cart.get("resultado_pct"), "caida_max_pct": cart.get("caida_max_pct"),
            "descartadas_cartera": cart.get("descartadas"), "salidas": salidas}


def medir(nombre, clave, salida, sl_max, filtro_cls):
    res = elegida["resultados"][clave]
    cache = {}

    def ops(params):
        k = json.dumps(params, sort_keys=True)
        if k not in cache:
            cache[k] = operaciones(nombre, clave, params, salida, sl_max, filtro_cls)
        return cache[k][0]

    oos = []
    for (ini, fin), el in zip(part["pliegues"], res["elecciones_por_tramo"]):
        oos += vd.en_tramo_purgado(ops(el["params"]), ini, fin, embargo)
    ho = vd.en_tramo_purgado(ops(res["params"]), part["holdout"][0], float("inf"))
    out = {}
    for etiqueta, cand, dias in (("fuera_de_muestra", oos, (part["holdout"][0] - part["pliegues"][0][0]) / 86400),
                                 ("holdout", ho, (t1 - part["holdout"][0]) / 86400)):
        cart = vd.cartera_produccion(cand, lim, semilla=int(lab.get("semilla", 12345)), con_operaciones=True)
        hechas = cart.pop("_operaciones")
        out[etiqueta] = dict(resumen(hechas, cart, dias), candidatas=len(cand))
    out["descartes_filtros_params_finales"] = cache[json.dumps(res["params"], sort_keys=True)][1]
    return out


salida_hoy = {k: L.salida_de(n, c) for k, n in (("ruptura_4h", "ruptura"), ("momentum_4h", "momentum"))}
simple = {k: dict(s, **L.SALIDA_SOLO_TIEMPO) for k, s in salida_hoy.items()}
variantes = {
    "hoy": (salida_hoy, 25.0, L.FiltroProduccion),
    "hoy_stop8": (salida_hoy, 8.0, L.FiltroProduccion),
    "simple_stop25": (simple, 25.0, SoloRegimen),
    "simple": (simple, 8.0, SoloRegimen),
}
informe = {"generado": datetime.now(timezone.utc).isoformat(timespec="seconds"), "datos": elegida["run_id"],
           "hash_datos": versiones_datos.hash_de(d), "monedas": [m.moneda for m in ms_p],
           "limites": {k: lim.get(k) for k in ("riesgo_por_operacion_pct", "max_posiciones_abiertas",
                                                "riesgo_abierto_max_pct")},
           "periodo": {"pruebas_desde": dia(part["pliegues"][0][0]), "holdout_desde": dia(part["holdout"][0]),
                       "hasta": dia(t1)},
           "nota": "Mismos datos que el laboratorio del que salen las ideas: orienta, no valida.",
           "estrategias": {}}
for clave, nombre in (("ruptura_4h", "ruptura"), ("momentum_4h", "momentum")):
    informe["estrategias"][clave] = {}
    for v, (sal, slm, fc) in variantes.items():
        r = medir(nombre, clave, sal[clave], slm, fc)
        informe["estrategias"][clave][v] = r
        o, h = r["fuera_de_muestra"], r["holdout"]
        print(f"{clave:<12} {v:<14} OOS n {o['n']:>4} ({o['ops_mes']}/mes) R {o['r_medio']} IC {o['ic90_dias']} "
              f"cartera {o['resultado_pct']} % caída {o['caida_max_pct']} % · holdout n {h['n']} R {h['r_medio']} "
              f"cartera {h['resultado_pct']} %", flush=True)
L.SL_MAX_PCT = c["riesgo"]["sl_max_pct"]
with open(SALIDA, "w", encoding="utf-8") as fh:
    json.dump(informe, fh, ensure_ascii=False, indent=1)
print("guardado", SALIDA)
