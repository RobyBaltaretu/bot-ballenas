"""Paridad simulado ↔ laboratorio y equivalencia Hyperliquid ↔ fuente externa («sin efecto»: solo informa).

SOLO LECTURA del ledger y de las velas que archiva el bot; no opera, no sale a la red y ninguna ruta de decisión lo usa.
El laboratorio lo llama al final de cada ejecución (bloques `paridad` y `equivalencia_mercados` de
estrategia_elegida.json; detalle completo en registro/estudio_paridad.json). `python -m estudios_ext.paridad` lo ejecuta
a mano.

1) PARIDAD (A1-Q-019 de la auditoría integral de diciembre de 2026). Cada operación cerrada del ledger se reproduce con
   `estrategia.SimSalida`, el simulador del laboratorio:
     A) PARIDAD DE SALIDA: entra al precio REAL del fill, con el stop REAL, y gestiona la salida vela a vela de 1 h con la
        `salida` GUARDADA en la propia operación (la del plan aprobado; antes, la de la configuración de hoy).
     B) PARIDAD DE ENTRADA: entra como el laboratorio (apertura de la vela siguiente a la señal, a mercado, con el
        deslizamiento mínimo) con el stop de la señal.
   La causa de cierre se compara NORMALIZADA (texto antes del paréntesis: «tiempo máximo (120 h)» = «tiempo máximo»).
   Las operaciones AMPLIADAS van aparte: su resultado vivo mezcla la ampliación; se comparan con el resultado SIN
   ampliación que guarda el cierre (estimado: el funding de la parte añadida no se separa).
   Desglose por causa de cierre (la del vivo) con IC al 95 %. Criterio fijado de antemano: ≥ 30 comparables y
   |diferencia media A| < 0,10 R. Resultados en R y SIN funding (SimSalida no lo incluye).
   El laboratorio NO añade el deslizamiento de los stops a sus costes por esto (decisión de Roberto): el desglose solo
   informa de cuánto peor salen en vivo.

2) EQUIVALENCIA (A3-I-018). El laboratorio usa velas de Binance/Bybit donde Hyperliquid no tiene historia. Por moneda,
   compara las velas de 1 h de Hyperliquid archivadas por el bot (datos_archivo/velas/1h) con las de la fuente externa
   aceptada en el mismo periodo: diferencia de cierre (p95, en pb) y correlación de la rentabilidad de 4 h. Marca las
   monedas con p95 > 15 pb o correlación < 0,999. No cambia qué datos usa el laboratorio."""

import datetime
import json
import math
import os

import archivo
from estrategia import SimSalida
from senales import INTERVALOS, MODULOS

AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(AQUI, "registro", "estudio_paridad.json")
DESLIZAMIENTO_LAB = 0.0002
MIN_OPS = 30
DIFERENCIA_MAX_R = 0.10
# Equivalencia (A3-I-018)
P95_MAX_PB = 15.0
CORR_MIN = 0.999
MIN_VELAS_COMUNES = 100


def _ts(texto):
    return datetime.datetime.fromisoformat(texto.replace("Z", "+00:00")).timestamp()


def causa_normal(texto):
    """'tiempo máximo (120 h)' -> 'tiempo máximo'. None si no hay causa."""
    if not texto:
        return None
    return str(texto).split("(")[0].strip().lower() or None


def leer_ledger(ruta):
    out = []
    try:
        with open(ruta, encoding="utf-8") as fh:
            for linea in fh:
                try:
                    out.append(json.loads(linea))
                except ValueError:
                    continue
    except OSError:
        pass
    return out


def operaciones(eventos):
    """Agrupa el ledger por trade_id y devuelve las operaciones CERRADAS con lo necesario para reproducirlas."""
    por = {}
    for e in eventos:
        if isinstance(e, dict) and e.get("trade_id"):
            por.setdefault(e["trade_id"], []).append(e)
    out = []
    for tid, evs in por.items():
        cierre = next((e for e in evs if e.get("tipo") == "cierre"), None)
        fill = next((e for e in evs if e.get("tipo") == "fill" and e.get("rol") == "entrada"), None)
        senal = next((e for e in evs if e.get("tipo") == "senal"), None)
        stop = next((e for e in evs if e.get("tipo") == "proteccion" and e.get("clase") == "stop"), None)
        decisiones = [e for e in evs if e.get("tipo") == "decision" and e.get("aprobada")]
        if not (cierre and fill and senal and stop):
            continue
        entrada = next((d for d in decisiones if not d.get("ampliacion")), None)
        plan = (entrada or {}).get("plan") or {}
        amp = cierre.get("ampliacion") if isinstance(cierre.get("ampliacion"), dict) else None
        ampliada = bool(amp) or any(e.get("tipo") == "fill" and e.get("rol") == "ampliacion" for e in evs)
        riesgo = cierre.get("riesgo_inicial_usd")
        fund = cierre.get("funding") or 0.0
        px = float(fill["px"])
        r_sin_fund = ((cierre["pnl_neto"] - fund) / riesgo) if riesgo else None
        r_sin_amp = None
        if amp and riesgo and amp.get("pnl_sin_ampliacion") is not None:
            r_sin_amp = (float(amp["pnl_sin_ampliacion"]) - fund) / riesgo
        out.append({"trade_id": tid, "moneda": cierre["moneda"], "lado": cierre["lado"], "estrategia": cierre["estrategia"],
                    "t_entrada": (fill.get("ts_exchange") or 0) / 1000 or _ts(fill["ts"]), "px_entrada": px,
                    "maker": bool(fill.get("maker")), "sl_pct_real": abs(px - float(stop["trigger"])) / px * 100,
                    "sl_pct_senal": float(senal["sl_pct"]), "vela_ts": (senal.get("contexto") or {}).get("vela_ts"),
                    "causa_vivo": cierre.get("causa"), "t_cierre": _ts(cierre["ts"]),
                    "r_vivo": cierre.get("r_neto"), "riesgo_usd": riesgo,
                    "r_vivo_sin_funding": r_sin_fund, "ampliada": ampliada, "r_sin_ampliacion_sin_funding": r_sin_amp,
                    "salida": plan.get("salida") if isinstance(plan.get("salida"), dict) else None,
                    "duracion_min": plan.get("duracion_min"),
                    "exploracion_amplia": any((d.get("plan") or {}).get("exploracion_amplia") for d in decisiones)})
    return sorted(out, key=lambda x: x["t_entrada"])


def _cfg_salida(cfg, modulo):
    return dict(cfg["salida"], **MODULOS[modulo]["salida"])


def reproducir(op, cfg, carpeta_archivo):
    """Devuelve las dos reproducciones (o el motivo por el que no se pudo)."""
    modulo, _, iv = op["estrategia"].rpartition("_")
    if modulo not in MODULOS or iv not in INTERVALOS:
        return {"motivo": f"estrategia {op['estrategia']} sin módulo reproducible"}
    # La salida GUARDADA en la operación manda (es la que se gestionó); si no consta, la de la configuración.
    salida = dict(op["salida"]) if op.get("salida") else _cfg_salida(cfg, modulo)
    fuente_salida = "operacion" if op.get("salida") else "configuracion"
    tf = INTERVALOS[iv] * 60
    barras = MODULOS[modulo]["barras_max"]
    if op.get("duracion_min"):
        barras = max(1, int(float(op["duracion_min"]) * 60 // tf))
    tope_global = (cfg.get("riesgo") or {}).get("duracion_max_global_h")
    if tope_global:
        barras = min(barras, int(tope_global * 3600 // tf))
    taker, maker = cfg["comisiones"]["taker_pct"] / 100, cfg["comisiones"]["maker_pct"] / 100
    s = 1 if op["lado"] == "L" else -1
    res = {"salida_de": fuente_salida}

    def correr(sim, velas, desde_t, paso_s):
        for v in velas:
            t = int(v["t"]) / 1000
            if t < desde_t:
                continue
            if sim.paso(float(v["h"]), float(v["l"]), float(v["c"]), t + paso_s, float(v["o"]) if t > desde_t else None):
                break
        return sim

    # A) salida: entra al precio real, vela de 1 h a partir de la hora siguiente al fill.
    v1 = archivo.leer_velas(carpeta_archivo, op["moneda"], "1h")
    if v1:
        desde = (op["t_entrada"] // 3600 + 1) * 3600
        sim_a = SimSalida(op["lado"], op["px_entrada"], op["sl_pct_real"], salida, op["t_entrada"] + barras * tf,
                          maker if op["maker"] else taker, taker, maker, desl_mercado=DESLIZAMIENTO_LAB)
        correr(sim_a, v1, desde, 3600)
        res["A"] = {"cerrada": sim_a.cerrada, "r": sim_a.resultado_r() if sim_a.cerrada else None,
                    "causa": sim_a.motivo, "t_cierre": sim_a.cierre_ts}
    # B) entrada del laboratorio: apertura de la vela siguiente a la señal, a mercado, en el intervalo de la estrategia.
    vi = archivo.leer_velas(carpeta_archivo, op["moneda"], iv)
    if vi and op.get("vela_ts"):
        j0 = float(op["vela_ts"]) + tf
        vela = next((v for v in vi if int(v["t"]) / 1000 == j0), None)
        if vela:
            entrada = float(vela["o"]) * (1 + s * DESLIZAMIENTO_LAB)
            sim_b = SimSalida(op["lado"], entrada, op["sl_pct_senal"], salida, j0 + barras * tf, taker, taker, maker,
                              desl_mercado=DESLIZAMIENTO_LAB)
            correr(sim_b, vi, j0, tf)
            res["B"] = {"cerrada": sim_b.cerrada, "r": sim_b.resultado_r() if sim_b.cerrada else None,
                        "causa": sim_b.motivo, "entrada": round(entrada, 8)}
    return res


def _media(xs):
    return round(sum(xs) / len(xs), 3) if xs else None


def resumen(xs):
    """n, media e IC al 95 % (normal; con n < 2, sin IC)."""
    n = len(xs)
    if not n:
        return {"n": 0, "media": None, "ic95": None}
    m = sum(xs) / n
    if n < 2:
        return {"n": n, "media": round(m, 3), "ic95": None}
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))
    h = 1.96 * sd / math.sqrt(n)
    return {"n": n, "media": round(m, 3), "ic95": [round(m - h, 3), round(m + h, 3)]}


def informe(ledger, config, carpeta_archivo):
    ops = operaciones(leer_ledger(ledger))
    filas, dif_a, dif_b, mismas, salida_op = [], [], [], [], 0
    por_causa, dif_amp = {}, []
    for op in ops:
        rep = reproducir(op, config, carpeta_archivo)
        a, b = rep.get("A") or {}, rep.get("B") or {}
        fila = {k: op[k] for k in ("trade_id", "moneda", "lado", "estrategia", "causa_vivo", "r_vivo", "r_vivo_sin_funding",
                                   "exploracion_amplia", "ampliada")}
        fila.update(r_A=a.get("r"), causa_A=a.get("causa"), r_B=b.get("r"), causa_B=b.get("causa"),
                    salida_de=rep.get("salida_de"), motivo=rep.get("motivo"))
        filas.append(fila)
        if op["ampliada"]:
            # La reproducción no amplía: se compara con el resultado SIN ampliación (estimado) y va aparte.
            if op["r_sin_ampliacion_sin_funding"] is not None and a.get("r") is not None:
                dif_amp.append(a["r"] - op["r_sin_ampliacion_sin_funding"])
            continue
        base = op["r_vivo_sin_funding"]
        if base is not None and a.get("r") is not None:
            d = a["r"] - base
            dif_a.append(d)
            mismas.append(1 if causa_normal(a.get("causa")) == causa_normal(op["causa_vivo"]) else 0)
            por_causa.setdefault(causa_normal(op["causa_vivo"]) or "sin causa", []).append((base, a["r"], d))
            salida_op += rep.get("salida_de") == "operacion"
        if base is not None and b.get("r") is not None:
            dif_b.append(b["r"] - base)
    n = len(dif_a)
    suficiente = n >= MIN_OPS
    media_a = _media(dif_a)
    desglose = {c: {"n": len(xs), "r_vivo_medio": _media([x[0] for x in xs]), "r_reproduccion_media": _media([x[1] for x in xs]),
                    "diferencia_A_menos_vivo": resumen([x[2] for x in xs])}
                for c, xs in sorted(por_causa.items(), key=lambda kv: -len(kv[1]))}
    return {"estudio": "paridad_simulado_laboratorio", "operaciones_cerradas": len(ops), "comparables_A": n,
            "comparables_B": len(dif_b), "con_salida_de_la_operacion": salida_op,
            "A_salida": {"diferencia_media_r": media_a, "diferencia_abs_media_r": _media([abs(x) for x in dif_a]),
                         "diferencia": resumen(dif_a),
                         "misma_causa_de_cierre_pct": round(100 * sum(mismas) / len(mismas), 1) if mismas else None,
                         "causa_normalizada": True},
            "B_entrada_laboratorio": {"diferencia_media_r": _media(dif_b), "diferencia_abs_media_r": _media([abs(x) for x in dif_b]),
                                      "diferencia": resumen(dif_b)},
            "por_causa": desglose,
            "ampliadas": {"n": sum(1 for o in ops if o["ampliada"]), "diferencia_sin_ampliacion": resumen(dif_amp),
                          "nota": "fuera de la comparación principal: se comparan con su resultado SIN ampliación "
                                  "(estimado; el funding de la parte añadida no se separa)"},
            "criterio": f"≥ {MIN_OPS} comparables y |diferencia media A| < {DIFERENCIA_MAX_R} R",
            "veredicto": ("sin muestra suficiente para concluir" if not suficiente else
                          ("paridad aceptable" if abs(media_a) < DIFERENCIA_MAX_R else "NO hay paridad: revisar salidas")),
            "filas": filas}


def informe_laboratorio(ledger, config, carpeta_archivo, ruta_salida=SALIDA):
    """Lo que llama el laboratorio: guarda el informe completo en 'ruta_salida' y devuelve el resumen (sin filas)."""
    res = informe(ledger, config, carpeta_archivo)
    res["generado"] = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    if ruta_salida:
        os.makedirs(os.path.dirname(ruta_salida), exist_ok=True)
        tmp = ruta_salida + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(res, fh, ensure_ascii=False, indent=1)
        os.replace(tmp, ruta_salida)
    return {k: v for k, v in res.items() if k != "filas"}


# ============================================================ equivalencia Hyperliquid ↔ externo (A3-I-018)
def _percentil(xs, q):
    xs = sorted(xs)
    if not xs:
        return None
    k = (len(xs) - 1) * q
    i = int(k)
    return xs[i] if i + 1 >= len(xs) else xs[i] + (xs[i + 1] - xs[i]) * (k - i)


def _correlacion(a, b):
    n = len(a)
    if n < 3:
        return None
    ma, mb = sum(a) / n, sum(b) / n
    sa = math.sqrt(sum((x - ma) ** 2 for x in a))
    sb = math.sqrt(sum((y - mb) ** 2 for y in b))
    if sa == 0 or sb == 0:
        return None
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (sa * sb)


def comparar_velas(velas_hl, velas_ext):
    """Velas de 1 h comunes (misma hora de apertura): p95 y mediana de |cierre HL / cierre externo − 1| en pb y
    correlación de la rentabilidad de 4 h (cierres cada 4 velas comunes consecutivas, sin solaparse)."""
    ext = {}
    for v in velas_ext:
        try:
            ext[int(v["t"])] = float(v["c"])
        except (KeyError, TypeError, ValueError):
            continue
    pares = []
    for v in velas_hl:
        try:
            t, c = int(v["t"]), float(v["c"])
        except (KeyError, TypeError, ValueError):
            continue
        if t in ext and ext[t] > 0 and c > 0:
            pares.append((t, c, ext[t]))
    out = {"velas_comunes": len(pares)}
    if len(pares) < MIN_VELAS_COMUNES:
        return dict(out, estado="sin_muestra", motivo=f"solo {len(pares)} velas de 1 h en común (mínimo {MIN_VELAS_COMUNES})")
    difs = [abs(c / e - 1) * 1e4 for _, c, e in pares]
    r_hl, r_ext = [], []
    por_t = {t: (c, e) for t, c, e in pares}
    t0 = pares[0][0]
    for t, c, e in pares:
        if (t - t0) % (4 * 3_600_000):
            continue
        sig = por_t.get(t + 4 * 3_600_000)
        if sig:
            r_hl.append(math.log(sig[0] / c))
            r_ext.append(math.log(sig[1] / e))
    corr = _correlacion(r_hl, r_ext)
    p95 = _percentil(difs, 0.95)
    out.update(desde=datetime.datetime.fromtimestamp(pares[0][0] / 1000, datetime.timezone.utc).date().isoformat(),
               hasta=datetime.datetime.fromtimestamp(pares[-1][0] / 1000, datetime.timezone.utc).date().isoformat(),
               p95_pb=round(p95, 2), mediana_pb=round(_percentil(difs, 0.5), 2),
               corr_4h=round(corr, 5) if corr is not None else None, rentabilidades_4h=len(r_hl))
    motivos = []
    if p95 > P95_MAX_PB:
        motivos.append(f"p95 de la diferencia de cierre {p95:.1f} pb > {P95_MAX_PB:g}")
    if corr is None or corr < CORR_MIN:
        motivos.append("correlación de 4 h " + ("sin calcular" if corr is None else f"{corr:.4f}") + f" < {CORR_MIN}")
    out["estado"] = "marcada" if motivos else "equivalente"
    if motivos:
        out["motivo"] = "; ".join(motivos)
    return out


def equivalencia(carpeta_archivo, series_ext, monedas, informe_ext=None):
    """Por moneda, velas de 1 h archivadas de Hyperliquid frente a la serie externa aceptada por el laboratorio
    ('series_ext': {(moneda, '1h'): velas}). 'informe_ext' ({moneda: {'fuente', 'simbolo'}}) solo etiqueta."""
    por_moneda = {}
    for m in monedas:
        ext = series_ext.get((m, "1h")) or []
        inf = (informe_ext or {}).get(m) or {}
        if not ext:
            por_moneda[m] = {"estado": "sin_serie_externa"}
            continue
        hl = archivo.leer_velas(carpeta_archivo, m, "1h")
        por_moneda[m] = dict(comparar_velas(hl, ext), fuente=inf.get("fuente"), simbolo=inf.get("simbolo"))
    marcadas = sorted(m for m, x in por_moneda.items() if x.get("estado") == "marcada")
    return {"criterio": f"p95 de la diferencia de cierre ≤ {P95_MAX_PB:g} pb y correlación de 4 h ≥ {CORR_MIN} "
                        f"(velas de 1 h de Hyperliquid archivadas por el bot frente a la fuente externa)",
            "comparadas": sum(1 for x in por_moneda.values() if x.get("estado") in ("marcada", "equivalente")),
            "marcadas": marcadas, "por_moneda": por_moneda,
            "nota": "solo informa: no cambia qué datos usa el laboratorio"}
