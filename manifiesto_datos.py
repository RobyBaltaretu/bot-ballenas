"""Manifiesto de los datos con que trabajó el laboratorio: cobertura, huecos e historia que cambia.

Idea tomada del «research dataset manifest» de HyperGrok. El laboratorio ya guardaba un hash ligero de los datos
(validacion.hash_datos: primera/última vela y último cierre). Aquí, por cada moneda e intervalo:

  - velas, primera y última, y HUECOS (velas que faltan entre la primera y la última) con el mayor en horas;
  - cobertura del funding (horas con dato / horas esperadas);
  - un hash por mes del contenido de las velas. Comparado con el manifiesto anterior, un mes ya cerrado cuyo hash
    cambia significa que la historia se ha reescrito (otra fuente, una corrección del exchange, una caché rota):
    resultados de semanas distintas dejarían de ser comparables sin saberlo.

Solo describe e informa: no filtra ni cambia datos ni decide nada (archivo «sin efecto» en promocion.py).
"""
import hashlib
import json
import os
from datetime import datetime, timezone

VERSION = 2
# P04-T06: lo que todo paquete de datos declara (procedencia, zona horaria, esquema, cómo regenerarlo, licencia).
ZONA_HORARIA = "UTC"
ESQUEMA_VELA = {"t": "inicio de la vela, ms desde 1970 (UTC)", "o": "apertura", "h": "máximo", "l": "mínimo",
                "c": "cierre", "v": "volumen en unidades de la moneda"}
REGENERAR = "python laboratorio.py --desde-version datos_lab_versiones/<run_id>.json.gz (mismos datos, mismo hash)"
LICENCIA = ("datos públicos de Hyperliquid y, si se amplía la historia, de Binance/Bybit (solo lectura). No se "
            "redistribuyen: datos_lab_versiones/ y datos_backtest/ están fuera de git (.gitignore).")
MINUTOS = {"1h": 60, "4h": 240}
HUECO_AVISO = 0.01          # más de un 1 % de velas que faltan en una serie: se señala


def _mes(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m")


def serie(m):
    """Manifiesto de un mercado del laboratorio (laboratorio.Mercado)."""
    ctx, paso = m.ctx, MINUTOS[m.intervalo] * 60
    t = list(ctx.t)
    if not t:
        return {"velas": 0}
    faltan, mayor = 0, 0.0
    for a, b in zip(t, t[1:]):
        hueco = round((b - a) / paso) - 1
        if hueco > 0:
            faltan += hueco
            mayor = max(mayor, (b - a - paso) / 3600)
    meses = {}
    for i, ti in enumerate(t):
        meses.setdefault(_mes(ti), hashlib.sha256()).update(
            json.dumps([ti, ctx.o[i], ctx.h[i], ctx.l[i], ctx.c[i]]).encode())
    esperadas = round((t[-1] - t[0]) / paso) + 1
    out = {"velas": len(t), "inicio": t[0], "fin": t[-1], "faltan": faltan,
           "faltan_pct": round(100 * faltan / esperadas, 3) if esperadas else 0.0, "mayor_hueco_h": round(mayor, 1),
           "meses": {k: h.hexdigest()[:10] for k, h in meses.items()}}
    f = getattr(m, "funding", None)
    ft = [x for x in (getattr(f, "t", None) or []) if t[0] <= x <= t[-1]]
    if ft:
        horas = (min(t[-1], ft[-1]) - max(t[0], ft[0])) / 3600 + 1
        out["funding_cobertura_pct"] = round(100 * min(1.0, len(set(int(x // 3600) for x in ft)) / horas), 1) if horas > 0 else None
    else:
        out["funding_cobertura_pct"] = 0.0
    return out


def _meses_completos(s):
    """Meses de una serie que se pueden comparar: todos menos el último (puede ser el mes en curso) y menos el primero
    si la serie no empieza en su primer instante (la ventana del laboratorio lo corta y se mueve cada semana)."""
    meses = sorted(s.get("meses") or {})
    if len(meses) < 2:
        return set()
    completos = set(meses[:-1])
    ini = s.get("inicio")
    if ini is None or ini > datetime.strptime(meses[0], "%Y-%m").replace(tzinfo=timezone.utc).timestamp():
        completos.discard(meses[0])
    return completos


def construir(mercados, anterior=None, historia_externa=None):
    """mercados: {"1h": [Mercado], "4h": [...]}. anterior: manifiesto previo (o None). historia_externa: informe del
    ampliador (laboratorio: d["historia_externa"]) para declarar la procedencia de cada serie. Devuelve el manifiesto."""
    series = {}
    for iv, lista in mercados.items():
        for m in lista:
            s = serie(m)
            ext = ((historia_externa or {}).get(m.moneda) or {})
            extra = (ext.get(iv) or {}).get("velas_externas", 0) if ext.get("fuente") else 0
            s["procedencia"] = {"hyperliquid": True, "externa": ext.get("fuente") if extra else None,
                                "velas_externas": extra}
            series[f"{m.moneda}|{iv}"] = s
    cambiadas = []
    previas = (anterior or {}).get("series") or {}
    for clave, s in series.items():
        p = previas.get(clave)
        if not p or not s.get("meses"):
            continue
        # A1-Q-017 (auditoría integral 12/2026): solo los meses COMPLETOS en los dos manifiestos. El primero de cada serie
        # es parcial y se mueve con la ventana del laboratorio, y el último del anterior era el mes en curso (parcial):
        # los dos cambian de huella sin que se reescriba ningún precio.
        previos = p.get("meses") or {}
        if not previos:
            continue
        validos = _meses_completos(s) & _meses_completos(p)
        distintos = [mes for mes, h in previos.items()
                     if mes in validos and mes in s["meses"] and s["meses"][mes] != h]
        if distintos:
            cambiadas.append({"serie": clave, "meses": sorted(distintos)})
    huecos = sorted(({"serie": k, "faltan": s["faltan"], "faltan_pct": s["faltan_pct"], "mayor_hueco_h": s["mayor_hueco_h"]}
                     for k, s in series.items() if s.get("faltan_pct", 0) > HUECO_AVISO * 100), key=lambda x: -x["faltan_pct"])
    sin_funding = sorted(k for k, s in series.items() if (s.get("funding_cobertura_pct") or 0) < 90)
    h = hashlib.sha256(json.dumps({k: s.get("meses") for k, s in sorted(series.items())}, sort_keys=True).encode())
    return {"version": VERSION, "generado": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "hash": h.hexdigest()[:16], "series": series,
            "zona_horaria": ZONA_HORARIA, "esquema_vela": ESQUEMA_VELA, "regenerar": REGENERAR, "licencia": LICENCIA,
            "resumen": {"series": len(series), "con_huecos": huecos, "funding_incompleto": sin_funding,
                        "historia_cambiada": cambiadas, "comparado_con": (anterior or {}).get("hash")}}


def verificar(manifiesto):
    """P04-T06: recalcula el hash desde las huellas por mes. Lista de problemas (vacía si cuadra)."""
    series = manifiesto.get("series") or {}
    h = hashlib.sha256(json.dumps({k: s.get("meses") for k, s in sorted(series.items())}, sort_keys=True).encode())
    problemas = [] if h.hexdigest()[:16] == manifiesto.get("hash") else ["el hash no corresponde a las series"]
    for campo in ("zona_horaria", "esquema_vela", "regenerar", "licencia"):
        if not manifiesto.get(campo):
            problemas.append(f"falta {campo}")
    return problemas


def leer(ruta):
    try:
        with open(ruta, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def guardar(ruta, manifiesto):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(manifiesto, fh, ensure_ascii=False)
    os.replace(ruta + ".tmp", ruta)


def texto(resumen):
    """Líneas para el registro del laboratorio."""
    r = resumen or {}
    lineas = [f"Datos: {r.get('series', 0)} series · {len(r.get('con_huecos') or [])} con huecos > {HUECO_AVISO * 100:.0f} % · "
              f"{len(r.get('funding_incompleto') or [])} con funding < 90 % · {len(r.get('historia_cambiada') or [])} con historia cambiada"]
    for x in (r.get("con_huecos") or [])[:5]:
        lineas.append(f"  hueco {x['serie']}: faltan {x['faltan']} velas ({x['faltan_pct']} %), el mayor de {x['mayor_hueco_h']} h")
    for x in (r.get("historia_cambiada") or [])[:5]:
        lineas.append(f"  HISTORIA CAMBIADA {x['serie']}: {', '.join(x['meses'][:6])}")
    return lineas
