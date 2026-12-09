"""Comparación con TradingView, vela a vela. Es la ÚNICA forma de demostrar paridad externa: las pruebas de este paquete
están escritas leyendo el Pine, no contra datos de TradingView, así que no la demuestran (informe, sección 3).

Qué hace falta (lo hace una persona en TradingView; aquí no hay cuenta ni se usa TradingView en producción):
  1. Gráfico de 15 min del mercado (por ejemplo BINANCE:BTCUSDT.P), zona horaria del gráfico en UTC.
  2. Añadir «The Mathematical Indicator» con el preset ORIGINAL (sin tocar ningún ajuste).
  3. Menú del gráfico → «Export chart data…» → «Chart data» con «Time format: UNIX timestamp». El CSV trae time, open,
     high, low, close y los tres plots de la ventana de datos del indicador (líneas 1183-1185 del Pine):
       «Session bias (1 buy · -1 sell · 0 none)», «State (0 looking · 1 stop order · 2 in trade)» y
       «Trade side (1 long · -1 short · 0 flat)».
  4. (Opcional) Los paquetes de las alertas del indicador (webhook) en un .jsonl, uno por línea.

Uso:
  python -m agresiva.tmi.paridad --csv BTC_15.csv [--paquetes alertas.jsonl] [--ignorar-dias 30] [--simbolo BTC]

El indicador de Python se alimenta con las MISMAS velas del CSV (desde la primera). TradingView calcula los marcos
superiores con su propia historia (request.security), que puede empezar antes que el gráfico: por eso se ignoran los
primeros días (--ignorar-dias) y por eso las diferencias del principio no cuentan como fallo de la réplica.
"""

import argparse
import csv
import json
import sys

from agresiva.tmi import preset as P
from agresiva.tmi.indicador import Indicador

COLUMNAS = {"sesgo": "Session bias", "estado": "State", "lado": "Trade side"}
DIA = 86_400_000


def leer_csv(ruta):
    """Filas [t_ms, o, h, l, c, {sesgo, estado, lado}] del CSV exportado de TradingView."""
    with open(ruta, encoding="utf-8-sig", newline="") as fh:
        r = csv.reader(fh)
        cab = next(r)
        idx = {k: i for i, k in enumerate(c.strip() for c in cab)}
        col = {}
        for clave, prefijo in COLUMNAS.items():
            hit = [i for k, i in idx.items() if k.startswith(prefijo)]
            if not hit:
                raise ValueError(f"falta la columna «{prefijo} …» en el CSV (¿se exportó con el indicador puesto?)")
            col[clave] = hit[0]
        filas = []
        for x in r:
            if not x or not x[idx["time"]].strip():
                continue
            t = x[idx["time"]].strip()
            t_ms = int(float(t)) * 1000 if t.replace(".", "", 1).isdigit() else None
            if t_ms is None:
                raise ValueError("el tiempo no es UNIX: exporta con «Time format: UNIX timestamp»")
            num = lambda v: None if v.strip() in ("", "NaN") else float(v)
            filas.append([t_ms, float(x[idx["open"]]), float(x[idx["high"]]), float(x[idx["low"]]), float(x[idx["close"]]),
                          {k: num(x[i]) for k, i in col.items()}])
    filas.sort(key=lambda f: f[0])
    return filas


def comparar(filas, ignorar_dias=30, simbolo="", decimales=8, c=None):
    """Pasa las velas por el indicador y compara los tres plots. Devuelve el informe."""
    ind = Indicador(c or P.cfg(), simbolo=simbolo, decimales=decimales)
    desde = filas[0][0] + ignorar_dias * DIA if filas else 0
    total = iguales = 0
    por_campo = {k: 0 for k in COLUMNAS}
    primeras, eventos = [], []
    for t, o, h, l, cl, tv in filas:
        for e in ind.paso(t, o, h, l, cl):
            if e["evento"] in ("SESSION_BIAS", "STOP_ORDER_PLACED", "STOP_ORDER_CANCELLED", "ENTRY", "BREAKEVEN",
                               "TOO_FAST_TAKE_PROFIT", "EXIT"):
                eventos.append(e)
        if t < desde:
            continue
        s = ind.s
        py = {"sesgo": s["sBias"], "estado": s["st"], "lado": s["sd"] if s["st"] == 2 else 0}
        total += 1
        dif = {k: (tv[k], py[k]) for k in COLUMNAS if tv[k] is not None and int(tv[k]) != py[k]}
        for k in COLUMNAS:
            if k not in dif:
                por_campo[k] += 1
        if not dif:
            iguales += 1
        elif len(primeras) < 20:
            primeras.append({"t": t, "diferencias": {k: {"tradingview": a, "python": b} for k, (a, b) in dif.items()}})
    return {"velas_comparadas": total, "velas_iguales": iguales,
            "iguales_pct": round(iguales / total * 100, 3) if total else None,
            "por_campo_pct": {k: round(v / total * 100, 3) if total else None for k, v in por_campo.items()},
            "primeras_diferencias": primeras, "ignoradas_dias": ignorar_dias, "eventos_python": eventos}


def comparar_paquetes(eventos_py, ruta_jsonl, desde_ms=0):
    """Paquetes de las alertas de TradingView frente a los de Python: mismo evento en la misma hora y mismos precios."""
    tv = []
    with open(ruta_jsonl, encoding="utf-8") as fh:
        for linea in fh:
            linea = linea.strip()
            if linea:
                tv.append(json.loads(linea))
    clave = lambda p: (p.get("event"), p.get("time"))
    py = {clave(e["paquete"]): e["paquete"] for e in eventos_py}
    campos = (("order", "price"), ("order", "stop_loss"), ("trade", "entry"), ("trade", "stop"), ("trade", "target"),
              ("trade", "result_r"), ("story", "bias"))
    iguales, faltan, distintos = 0, [], []
    for p in tv:
        if p.get("schema") != P.SCHEMA:
            continue
        q = py.get(clave(p))
        if q is None:
            faltan.append(clave(p))
            continue
        dif = {f"{a}.{b}": ((p.get(a) or {}).get(b), (q.get(a) or {}).get(b)) for a, b in campos
               if (p.get(a) or {}).get(b) != (q.get(a) or {}).get(b)}
        if dif:
            distintos.append({"paquete": clave(p), "diferencias": dif})
        else:
            iguales += 1
    tv_claves = {clave(p) for p in tv}
    sobran = [k for k in py if k not in tv_claves]
    return {"paquetes_tradingview": len(tv), "iguales": iguales, "faltan_en_python": faltan[:50],
            "distintos": distintos[:50], "solo_en_python": sobran[:50]}


def principal(argv=None):
    ap = argparse.ArgumentParser(description="Paridad con TradingView (CSV exportado del gráfico de 15 min)")
    ap.add_argument("--csv", required=True)
    ap.add_argument("--paquetes", help="alertas del indicador (un JSON por línea)")
    ap.add_argument("--ignorar-dias", type=int, default=30)
    ap.add_argument("--simbolo", default="")
    ap.add_argument("--salida")
    a = ap.parse_args(argv)
    filas = leer_csv(a.csv)
    inf = comparar(filas, a.ignorar_dias, a.simbolo)
    if a.paquetes:
        inf["paquetes"] = comparar_paquetes(inf["eventos_python"], a.paquetes)
    eventos = inf.pop("eventos_python")
    inf["eventos_python_n"] = len(eventos)
    print(json.dumps(inf, ensure_ascii=False, indent=1))
    if a.salida:
        with open(a.salida, "w", encoding="utf-8") as fh:
            json.dump(inf, fh, ensure_ascii=False, indent=1)
    return 0 if inf["iguales_pct"] == 100 else 1


if __name__ == "__main__":
    sys.exit(principal())
