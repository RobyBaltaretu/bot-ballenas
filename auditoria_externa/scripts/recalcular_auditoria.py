#!/usr/bin/env python3
"""Recalcula las cifras principales de la auditoría sin red y sin importar el bot.

Uso:
    python auditoria_externa/scripts/recalcular_auditoria.py [raiz_repo]

La salida es JSON por stdout. Solo lee archivos versionados de la instantánea.
"""
from __future__ import annotations

import json
import math
import random
import statistics
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path


ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]
RESET_TS = 1793227496.0  # 2026-10-28 22:44:56 UTC; puesta a cero documentada y usada por el forense previo


def load(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def ledger_events():
    return [json.loads(line) for line in (ROOT / "registro/ledger.jsonl").read_text(encoding="utf-8").splitlines() if line]


def bootstrap_ci(values, repetitions=20_000, seed=20261130):
    if len(values) < 3:
        return None
    rng = random.Random(seed)
    n = len(values)
    means = sorted(sum(rng.choice(values) for _ in range(n)) / n for _ in range(repetitions))
    return [round(means[int(0.025 * repetitions)], 3), round(means[int(0.975 * repetitions)], 3)]


def stats(values, pnl=None):
    values = [float(x) for x in values if isinstance(x, (int, float))]
    if not values:
        return {"n": 0}
    mean = statistics.mean(values)
    sd = statistics.stdev(values) if len(values) > 1 else None
    t = mean / (sd / math.sqrt(len(values))) if sd else None
    out = {
        "n": len(values),
        "r_medio": round(mean, 3),
        "desviacion_r": round(sd, 3) if sd is not None else None,
        "t": round(t, 2) if t is not None else None,
        "ic95_bootstrap": bootstrap_ci(values),
        "ganadoras_pct": round(100 * sum(x > 0 for x in values) / len(values), 1),
    }
    if pnl is not None:
        out["pnl_neto_usd"] = round(sum(float(x) for x in pnl if isinstance(x, (int, float))), 2)
    return out


def via(decision):
    plan = (decision or {}).get("plan") or {}
    brain = (decision or {}).get("cerebro") or {}
    if plan.get("cartera_funding"):
        return "cartera_funding"
    if plan.get("exploracion_amplia"):
        return "exploracion_amplia"
    prediction = brain.get("prediccion")
    if brain.get("exploracion") and isinstance(prediction, (int, float)) and prediction > 0.05:
        return "cerebro_exploracion"
    if brain.get("abrir") or (isinstance(prediction, (int, float)) and prediction > 0.05):
        return "cerebro"
    return "memoria"


def operations(events):
    grouped = defaultdict(list)
    for event in events:
        if event.get("trade_id"):
            grouped[event["trade_id"]].append(event)
    result = []
    for trade_id, rows in grouped.items():
        close = next((x for x in rows if x.get("tipo") == "cierre"), None)
        fills = [x for x in rows if x.get("tipo") == "fill"]
        if not close or close.get("sin_ejecucion") or not fills:
            continue
        decision = next((x for x in rows if x.get("tipo") == "decision" and x.get("aprobada")), None)
        result.append({
            "trade_id": trade_id,
            "ts": datetime.fromisoformat(close["ts"].replace("Z", "+00:00")).timestamp(),
            "estrategia": close.get("estrategia") or "?",
            "lado": close.get("lado") or "?",
            "r": close.get("r_neto"),
            "pnl": close.get("pnl_neto"),
            "contabilidad": close.get("contabilidad"),
            "via": via(decision),
        })
    return result


def group_stats(ops, key):
    groups = defaultdict(list)
    for op in ops:
        if isinstance(op["r"], (int, float)):
            groups[op[key]].append(op)
    return {
        str(k): stats([x["r"] for x in rows], [x["pnl"] for x in rows])
        for k, rows in sorted(groups.items(), key=lambda item: str(item[0]))
    }


def brain_probe(memory):
    rows = [r for r in memory.get("registros", [])
            if r.get("tipo") in ("real", "sombra") and r.get("cerebro")
            and isinstance(r.get("resultado_r"), (int, float))
            and isinstance((r.get("cerebro") or {}).get("prediccion"), (int, float))]
    judged = [r for r in rows if not (r.get("cerebro") or {}).get("abstencion")]
    accepted = [r["resultado_r"] for r in judged if (r.get("cerebro") or {}).get("abrir")]
    rejected = [r["resultado_r"] for r in judged if not (r.get("cerebro") or {}).get("abrir")]
    return {"aceptadas": stats(accepted), "rechazadas": stats(rejected),
            "diferencia_aceptadas_menos_rechazadas_r": round(statistics.mean(accepted) - statistics.mean(rejected), 3)}


def power(values, observed_days):
    """MDE normal aproximado, alfa 5 % bilateral y potencia 80 % (1.96 + 0.84)."""
    sd = statistics.stdev(values)
    n = len(values)
    mde = 2.80 * sd / math.sqrt(n)
    per_month = n / (observed_days / 30.4375)
    targets = {}
    for effect in (0.10, 0.20, 0.30):
        needed = math.ceil((2.80 * sd / effect) ** 2)
        targets[str(effect)] = {"operaciones": needed, "meses_al_ritmo_observado": round(needed / per_month, 1)}
    return {"metodo": "aproximacion normal, alfa bilateral 5 %, potencia 80 %, operaciones tratadas como independientes",
            "mde_r_actual": round(mde, 3), "objetivos": targets,
            "advertencia": "la dependencia por día/mercado aumenta estas necesidades"}


def lab_summary(lab):
    out = {}
    for name, row in lab.get("resultados", {}).items():
        verdict = row.get("veredicto") or {}
        oos = row.get("fuera_de_muestra") or {}
        holdout = row.get("holdout") or {}
        dsr = verdict.get("deflated_sharpe") or {}
        out[name] = {"estado": verdict.get("estado") or row.get("estado_evaluacion"),
                     "oos_n": oos.get("n"), "oos_r_medio": oos.get("r_medio"), "oos_t": oos.get("t"),
                     "holdout_n": holdout.get("n"), "holdout_r_medio": holdout.get("r_medio"),
                     "t_dias": verdict.get("t_dias"), "dsr": dsr.get("dsr"),
                     "pbo": (verdict.get("pbo") or {}).get("pbo")}
    return out


def inventory():
    by_ext = defaultdict(lambda: {"archivos": 0, "lineas": 0})
    excluded = {".git", ".venv", "__pycache__"}
    for path in ROOT.rglob("*"):
        if not path.is_file() or any(part in excluded for part in path.parts):
            continue
        if path.suffix not in {".py", ".js", ".html", ".md"}:
            continue
        try:
            lines = len(path.read_text(encoding="utf-8").splitlines())
        except UnicodeDecodeError:
            continue
        by_ext[path.suffix]["archivos"] += 1
        by_ext[path.suffix]["lineas"] += lines
    return dict(sorted(by_ext.items()))


events = ledger_events()
ops = operations(events)
valid = [o for o in ops if isinstance(o["r"], (int, float))]
# La puesta a cero se identifica por el instante guardado en panel_datos.probador.desde.
since_reset = [o for o in valid if o["ts"] >= RESET_TS]

paper = load("papel.json")
panel = load("panel_datos.json")
lab = load("estrategia_elegida.json")
brain = load("cerebro_modelo.json")
carry = load("carry_estado.json")
aggressive = load("agresiva_estado.json")
memory = load("aprendizaje.json")

top = sorted((o["pnl"] for o in since_reset if isinstance(o["pnl"], (int, float))), reverse=True)[:2]
days = 28.0  # 03/11 a 30/11, periodo de los cierres posteriores a la puesta a cero del snapshot
result = {
    "fuentes": {"ledger": "registro/ledger.jsonl", "corte": "instantánea git del 29/11/2026"},
    "ledger": {
        "cierres_total": len(ops), "cierres_con_r": len(valid), "cierres_contabilidad_incompleta": sum(o["contabilidad"] == "incompleta" for o in ops),
        "desde_puesta_a_cero": stats([o["r"] for o in since_reset], [o["pnl"] for o in since_reset]),
        "dos_mayores_pnl_usd": round(sum(top), 2),
        "pnl_sin_dos_mayores_usd": round(sum(o["pnl"] for o in since_reset if isinstance(o["pnl"], (int, float))) - sum(top), 2),
        "por_estrategia": group_stats(since_reset, "estrategia"),
        "por_via": group_stats(since_reset, "via"),
        "por_lado": group_stats(since_reset, "lado"),
    },
    "cerebro_probador": brain_probe(memory),
    "potencia": power([o["r"] for o in since_reset], days),
    "contabilidad": {
        "papel_saldo_inicial": paper.get("saldo_inicial"), "papel_efectivo": round(paper.get("efectivo", 0), 2),
        "papel_posiciones": len(paper.get("posiciones", {})), "panel_valor_cuenta": round(panel.get("saldo", 0), 2),
        "panel_libre": round(panel.get("libre", 0), 2), "diferencia_panel_menos_efectivo": round(panel.get("saldo", 0) - paper.get("efectivo", 0), 2),
        "conciliacion_ok": panel.get("conciliacion_ok"),
        "nota": "panel incluye PnL no realizado; efectivo no debe igualar valor de cuenta con posiciones abiertas",
    },
    "laboratorio": {"run_id": lab.get("run_id"), "generado": lab.get("generado"),
                    "variantes_totales": (lab.get("criterio") or {}).get("variantes_totales"),
                    "resultados": lab_summary(lab)},
    "cerebro_modelo": {"version": brain.get("version"), "modelos": {k: v.get("estado_laboratorio") for k, v in brain.get("modelos", {}).items()}},
    "carry": {"estado": carry.get("estado"), "cerradas": (carry.get("resumen") or {}).get("n_cerradas"),
              "pnl_neto_usd": (carry.get("resumen") or {}).get("pnl_neto_usd"),
              "umbral_anual_pct": (carry.get("criterios") or {}).get("funding_min_anual_pct"),
              "coste_ida_vuelta_pct": carry.get("coste_ida_vuelta_pct"), "radar": carry.get("radar")},
    "agresiva": {"vivo": ((aggressive.get("resumen") or {}).get("total") or {}).get("agresiva"),
                 "historia_120_dias": ((aggressive.get("historia") or {}).get("total") or {}).get("agresiva")},
    "inventario": inventory(),
}
print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
