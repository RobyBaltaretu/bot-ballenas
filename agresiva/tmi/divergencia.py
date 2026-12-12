"""F2-06 (A1-G-115): cuánto cambia el TMI en vivo por empezar con historia CORTA.

En vivo (agresiva.tmi.vivo.MotorTMI.preparar) el indicador no ve toda la historia: siembra las series diaria, semanal, de
4 h y de 1 h con velas ya cerradas y solo repasa las últimas ~4 800 velas de 15 min (unos 50 días; Hyperliquid no sirve
más). El backtest (agresiva.tmi.historia) corre desde el principio de los datos. Esta medida repite las dos cosas con
LAS MISMAS velas de 15 min y compara las operaciones de las semanas siguientes al corte:

  completa: el indicador desde la primera vela (como el backtest);
  cortada:  D/W/4 h/1 h sembradas con velas agregadas de las de 15 min anteriores al corte (como hace el vivo con las del
            exchange) y repaso de 15 min solo desde inicio_repaso(corte).

Una operación coincide si tiene el mismo lado y la misma vela de entrada. Solo mide: no opera ni cambia nada.

    python -m agresiva.tmi.divergencia --datos DIR [--monedas BTC,ETH] [--cortes 6] [--semanas 4] [--salida f.json]

DIR tiene una lista JSON [t, o, h, l, c, ...] de velas de 15 min por moneda (el mismo formato que agresiva.tmi.historia).
"""

import argparse
import json
import os
import sys

from agresiva.tmi import preset as P
from agresiva.tmi.indicador import Indicador
from agresiva.tmi.vivo import DIA, HORA, Q, VELAS_D, VELAS_H, VELAS_O, inicio_repaso, semanas


def agregar(filas, paso_ms):
    """Velas de 15 min -> velas de paso_ms (alineadas a 00:00 UTC). Solo las COMPLETAS (sin huecos)."""
    out, cur, n = [], None, 0
    por_vela = paso_ms // Q
    for r in filas:
        t, o, h, l, c = r[0], r[1], r[2], r[3], r[4]
        ini = t - t % paso_ms
        if cur is None or cur[0] != ini:
            if cur is not None and n == por_vela:
                out.append(cur)
            cur, n = [ini, o, h, l, c], 0
        else:
            cur[2], cur[3], cur[4] = max(cur[2], h), min(cur[3], l), c
        n += 1
    if cur is not None and n == por_vela:
        out.append(cur)
    return out


def _operaciones(ind, filas, desde_ms, hasta_ms):
    ops = []
    for r in filas:
        if r[0] >= hasta_ms:
            break
        for e in ind.paso(r[0], r[1], r[2], r[3], r[4]):
            op = e.get("operacion")
            if op and e["evento"] in ("EXIT", "_EXIT") and op.get("t_entrada") is not None and op["t_entrada"] >= desde_ms:
                ops.append(op)
    return ops


def completa(filas, corte_ms, hasta_ms, c_ind=None, decimales=8, simbolo=""):
    ind = Indicador(c_ind or P.cfg(), simbolo=simbolo, decimales=decimales)
    return _operaciones(ind, filas, corte_ms, hasta_ms)


def cortada(filas, corte_ms, hasta_ms, c_ind=None, decimales=8, simbolo=""):
    ini = inicio_repaso(corte_ms)
    previas = [r for r in filas if r[0] + Q <= ini]
    ind = Indicador(c_ind or P.cfg(), simbolo=simbolo, decimales=decimales)
    d1 = agregar(previas, DIA)[-VELAS_D:]
    ind.sembrar("D", d1)
    ind.sembrar("W", semanas(d1))
    ind.sembrar("H", agregar(previas, 4 * HORA)[-VELAS_H:])
    if ind.oOk:
        ind.sembrar("O", agregar(previas, HORA)[-VELAS_O:])
    return _operaciones(ind, [r for r in filas if r[0] >= ini], corte_ms, hasta_ms)


def comparar(ops_a, ops_b):
    clave = lambda o: (o["t_entrada"], o["lado"])
    a, b = {clave(o): o for o in ops_a}, {clave(o): o for o in ops_b}
    comunes = sorted(set(a) & set(b))
    misma_salida = sum(1 for k in comunes if a[k].get("t_salida") == b[k].get("t_salida")
                       and abs((a[k].get("r") or 0) - (b[k].get("r") or 0)) < 1e-6)
    union = len(set(a) | set(b))
    return {"completa": len(a), "cortada": len(b), "coinciden": len(comunes), "coinciden_y_misma_salida": misma_salida,
            "solo_completa": len(set(a) - set(b)), "solo_cortada": len(set(b) - set(a)),
            "distintas_pct": round(100 * (union - misma_salida) / union, 1) if union else None,
            "r_completa": round(sum(o.get("r") or 0 for o in ops_a), 3),
            "r_cortada": round(sum(o.get("r") or 0 for o in ops_b), 3)}


def medir(filas, cortes, semanas_despues=4, c_ind=None, decimales=8, simbolo=""):
    """Para cada corte (ms), las operaciones de las semanas_despues semanas siguientes con historia completa y cortada."""
    out = []
    for corte in cortes:
        hasta = corte + semanas_despues * 7 * DIA
        out.append({"corte": corte, "hasta": hasta,
                    **comparar(completa(filas, corte, hasta, c_ind, decimales, simbolo),
                               cortada(filas, corte, hasta, c_ind, decimales, simbolo))})
    return out


def total(filas_por_moneda):
    """Suma de todas las monedas y cortes."""
    claves = ("completa", "cortada", "coinciden", "coinciden_y_misma_salida", "solo_completa", "solo_cortada")
    t = {k: sum(x[k] for xs in filas_por_moneda.values() for x in xs) for k in claves}
    union = t["completa"] + t["cortada"] - t["coinciden"]
    t["distintas_pct"] = round(100 * (union - t["coinciden_y_misma_salida"]) / union, 1) if union else None
    return t


def principal(argv=None):
    ap = argparse.ArgumentParser(description="Divergencia del TMI con historia completa y cortada (solo mide)")
    ap.add_argument("--datos", required=True)
    ap.add_argument("--monedas", default="")
    ap.add_argument("--cortes", type=int, default=6)
    ap.add_argument("--semanas", type=int, default=4)
    ap.add_argument("--salida", default="")
    a = ap.parse_args(argv)
    monedas = [m for m in a.monedas.split(",") if m] or sorted(f[:-5] for f in os.listdir(a.datos) if f.endswith(".json"))
    res = {}
    for coin in monedas:
        with open(os.path.join(a.datos, coin + ".json"), encoding="utf-8") as fh:
            filas = json.load(fh)
        if len(filas) < 2 * 4800:
            continue
        fin = filas[-1][0] - a.semanas * 7 * DIA
        ini = filas[0][0] + 400 * DIA if filas[-1][0] - filas[0][0] > 500 * DIA else filas[0][0] + 4800 * Q
        paso = max(7 * DIA, (fin - ini) // max(1, a.cortes))
        cortes = [((ini + k * paso) // DIA) * DIA for k in range(a.cortes) if ini + k * paso < fin]
        res[coin] = medir(filas, cortes, a.semanas, simbolo=coin)
        print(coin, total({coin: res[coin]}), flush=True)
    out = {"por_moneda": res, "total": total(res), "semanas_despues": a.semanas,
           "nota": "Mismas velas de 15 min en las dos; la cortada siembra D/W/4h/1h con velas agregadas de esas mismas 15 min "
                   "(en vivo vienen del exchange). Mide la sensibilidad a la historia, no la paridad con TradingView."}
    print("total:", out["total"])
    if a.salida:
        with open(a.salida, "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(principal())
