"""1A_escenarios_riesgo.py — Auditor 1, parte 1A. Escenarios adversos con el dimensionado REAL del bot
(riesgo.dimensionar, riesgo.limites_efectivos, riesgo.riesgo_salto, riesgo.comprobar_salto, estrategia.factor_capital)
importado de una COPIA privada del repositorio. Solo cálculo: sin red, sin órdenes, no escribe en el repositorio.

Uso: python 1A_escenarios_riesgo.py <copia_repo> <salida.json>
"""
import json
import os
import sys

COPIA, SALIDA = sys.argv[1:3]
sys.path.insert(0, COPIA)
os.chdir(COPIA)
import configuracion as conf          # noqa: E402
import riesgo                          # noqa: E402
from estrategia import factor_capital  # noqa: E402

C, _ = conf.migrar(conf.cargar("config.json"))
C = conf.validar(C, entorno={})
EQ = 232.0
out = {"equity_usd": EQ, "modo": C["modo"], "limites_simulado": None, "limites_real": None}
lim_sim = riesgo.limites_efectivos(C)
C_real = dict(C, modo="real")
lim_real = riesgo.limites_efectivos(C_real)
claves = ("riesgo_por_operacion_pct", "riesgo_abierto_max_pct", "max_posiciones_abiertas", "apalancamiento_max",
          "perdida_diaria_max_pct", "perdida_semanal_max_pct", "drawdown_max_pct", "max_mismo_lado", "riesgo_salto_max_pct",
          "perdida_max_total_pct", "margen_max_por_operacion_pct")
out["limites_simulado"] = {k: lim_sim.get(k) for k in claves}
out["limites_real"] = {k: lim_real.get(k) for k in claves}
out["perdida_max_usd_piloto"] = C["piloto_real"].get("perdida_max_usd")

# ---------------------------------------------------------------- tamaño por distancia de stop
tam = {}
for sl in (0.5, 1.0, 1.5, 3.0, 6.0, 9.0, 12.0):
    d = riesgo.dimensionar(EQ, EQ, 100.0, sl, 4, 10, C, limites=lim_sim)
    if d.get("ok"):
        tam[str(sl)] = {"notional_usd": round(d["notional"], 2), "notional_pct_equity": round(d["notional"] / EQ * 100, 1),
                        "apalancamiento": d["apalancamiento"], "riesgo_base_usd": round(d["riesgo_usd"], 2),
                        "limitado_por": d["limitado_por"]}
    else:
        tam[str(sl)] = {"ok": False, "motivo": d.get("motivo")}
out["dimensionado_simulado"] = tam


def escenario(sl, n=3, salto=0.20, lado="L"):
    """n posiciones del mismo lado con el mismo stop; el precio de TODAS salta 'salto' en contra de una vez."""
    d = riesgo.dimensionar(EQ, EQ, 100.0, sl, 4, 10, C, limites=lim_sim)
    if not d.get("ok"):
        return None
    notional = d["notional"]
    taker = C["comisiones"]["taker_pct"] / 100
    pos = [{"lado": lado, "tam": notional / 100.0, "entrada": 100.0, "sl": 100.0 * (1 - sl / 100), "moneda": f"M{k}"}
           for k in range(n)]
    salto_usd = sum(riesgo.riesgo_salto(p, C) for p in pos)
    # Bloquearía comprobar_salto la n-ésima?
    nueva = {"lado": lado, "riesgo_salto_usd": riesgo.riesgo_salto(pos[-1], C)}
    bloqueo = riesgo.comprobar_salto(nueva, pos[:-1], EQ, C, limites=lim_sim)
    gap_usd = n * notional * (salto + taker)
    return {"sl_pct": sl, "posiciones": n, "notional_total_pct": round(n * notional / EQ * 100, 1),
            "perdida_stops_en_trigger_pct": round(n * d["riesgo_usd"] / EQ * 100, 2),
            "perdida_stops_en_limite_10pct_pct": round(salto_usd / EQ * 100, 2),
            "perdida_salto_20pct_pct": round(gap_usd / EQ * 100, 2),
            "comprobar_salto_bloquea_la_ultima": bloqueo}


out["salto_20pct_correlacion_1"] = [escenario(sl) for sl in (0.5, 1.5, 3.0, 6.0, 9.0, 12.0)]


# ---------------------------------------------------------------- racha de 10 pérdidas
def racha(riesgo_pct, n=10, r_perdida=-1.087, con_gestion=True):
    """r_perdida: R medio observado en las salidas por stop-loss del simulado (n 21, GET /api/operaciones)."""
    gc = C["gestion_capital"]
    saldo, maximo, ultimos = EQ, EQ, [0.0] * 8
    pasos = []
    for k in range(n):
        f, motivos = factor_capital(saldo, maximo, ultimos, gc, saldo_inicio_dia=None, saldo_inicio_semana=None) \
            if con_gestion else (1.0, [])
        perdida = saldo * riesgo_pct / 100 * f * -r_perdida
        saldo -= perdida
        ultimos.append(r_perdida)
        pasos.append({"op": k + 1, "factor": round(f, 3), "saldo": round(saldo, 2)})
    return {"riesgo_pct": riesgo_pct, "con_gestion_capital": con_gestion, "caida_pct": round((1 - saldo / EQ) * 100, 2),
            "pasos": pasos}


out["racha_10_perdidas"] = [racha(1.0), racha(1.0, con_gestion=False), racha(3.0), racha(3.0, con_gestion=False)]

# ---------------------------------------------------------------- funding extremo
fe = C["riesgo"]
out["funding_extremo"] = {
    "regla_salida": {"pct_h": fe.get("salida_funding_extremo_pct_h"), "horas": fe.get("salida_funding_extremo_horas")},
    "coste_en_R_hasta_salir": {str(sl): round(fe.get("salida_funding_extremo_pct_h", 0.05) * fe.get("salida_funding_extremo_horas", 3) / sl, 3)
                               for sl in (1.5, 3.0, 6.0, 9.0)},
    "nota": "coste en R = tasa %/h × horas / sl_pct, si el funding se queda JUSTO por encima del umbral; una tasa mayor "
            "escala proporcionalmente (con 1 %/h durante 3 h y stop del 3 %: 1 R)."}
json.dump(out, open(SALIDA, "w"), indent=1, ensure_ascii=False)
print(json.dumps(out, indent=1, ensure_ascii=False))
