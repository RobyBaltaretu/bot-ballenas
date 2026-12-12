"""Revisiones prefijadas (P11-T04). SOLO escriben informes en registro/: no cambian configuración, estados de
estrategia, promociones, prerregistros ni parámetros. Abrir sus resultados no altera ninguna hipótesis.

  semanal  integridad: ledger legible, cadena de accesos del holdout, manifiesto de datos, configuración efectiva al
           día, copia buena del estado.
  mensual  evidencia (sin cambiar reglas): referencias, uplift del cerebro, concentración y presupuesto.
  final    la de cada hipótesis la hace el laboratorio con su prerregistro (preregistro.evaluar), una sola vez.
"""
import json
import os
import time
from datetime import datetime, timezone


def _escribir(raiz, nombre, datos):
    carpeta = os.path.join(raiz, "registro")
    os.makedirs(carpeta, exist_ok=True)
    ruta = os.path.join(carpeta, nombre)
    with open(ruta + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(datos, fh, ensure_ascii=False, indent=1, default=str)
    os.replace(ruta + ".tmp", ruta)
    return ruta


def revision_semanal(raiz, ahora=None):
    import manifiesto_datos as md
    import validacion as vd
    from ledger import Ledger
    ahora = ahora or time.time()
    out = {"tipo": "semanal", "ts": ahora, "comprobaciones": {}}
    c = out["comprobaciones"]
    try:
        _, problemas = Ledger(os.path.join(raiz, "registro")).leer()
        c["ledger_lineas_ilegibles"] = len(problemas)
    except Exception as e:  # noqa: BLE001
        c["ledger_lineas_ilegibles"] = f"no se pudo leer: {type(e).__name__}"
    try:
        c["holdout_cadena"] = vd.RegistroHoldout(os.path.join(raiz, "laboratorio_holdout.json")).verificar_accesos() or "ok"
    except vd.ErrorRegistro as e:
        c["holdout_cadena"] = f"MANIPULADO: {e}"
    man = md.leer(os.path.join(raiz, "registro", "manifiesto_datos.json"))
    c["manifiesto_datos"] = "sin manifiesto" if man is None else (md.verificar(man) if man.get("version", 1) >= 2
                                                                   else "versión antigua (sin verificación)")
    c["estado_copia_buena"] = os.path.exists(os.path.join(raiz, "estado.json.bak"))
    try:
        import manual
        actual = manual.configuracion_efectiva_md(manual.cargar(os.path.join(raiz, "config.json")))
        with open(os.path.join(raiz, "CONFIGURACION_EFECTIVA.md"), encoding="utf-8") as fh:
            c["configuracion_efectiva_al_dia"] = fh.read() == actual
    except Exception as e:  # noqa: BLE001
        c["configuracion_efectiva_al_dia"] = f"no comprobable: {type(e).__name__}"
    fecha = datetime.fromtimestamp(ahora, timezone.utc).strftime("%Y-%m-%d")
    out["ruta"] = _escribir(raiz, f"revision_semanal_{fecha}.json", out)
    return out


def revision_mensual(raiz, ahora=None):
    import experimentos
    import referencias as rf
    ahora = ahora or time.time()
    out = {"tipo": "mensual", "ts": ahora, "nota": "solo evidencia: no cambia reglas, parámetros ni estados"}
    try:
        from compat import leer_json
        regs = leer_json(os.path.join(raiz, "aprendizaje.json")).get("registros", [])
        senales = rf.senales_de_memoria(regs)
        out["referencias_operadas"] = rf.comparar(senales, lambda s: s["operada"])
        juzg = sorted(rf.juzgadas_del_cerebro(regs), key=lambda r: r.get("ts") or 0)
        out["uplift_cerebro"] = rf.uplift_cerebro([{"r": r["resultado_r"], "abrir": bool(r["cerebro"].get("abrir")),
                                                    "prediccion": r["cerebro"].get("prediccion"), "ts": r.get("ts")} for r in juzg])
        out["concentracion_operadas"] = rf.concentracion(
            [{"r_neto": r.get("resultado_r"), "lado": r.get("lado"), "moneda": r.get("moneda"),
              "estrategia": r.get("modulo"), "cerrada_ts": r.get("cierre_ts")} for r in regs if r.get("tipo") == "real"])
    except (OSError, ValueError) as e:
        out["evidencia"] = f"no disponible: {type(e).__name__}"
    out["presupuesto"] = experimentos.medir_presupuesto(raiz)
    out["cuadro"] = cuadro_mensual(raiz, ahora=ahora)                    # P11-T05
    try:                                                                 # P13: la liga, por familia y con sus cambios
        import liga
        import veredicto
        out["liga"] = veredicto.informe_liga(liga.tabla_guardada(raiz), desde=ahora - 31 * 86400)
    except Exception as e:  # noqa: BLE001
        out["liga"] = f"no disponible: {type(e).__name__}"
    mes = datetime.fromtimestamp(ahora, timezone.utc).strftime("%Y-%m")
    out["ruta"] = _escribir(raiz, f"revision_mensual_{mes}.json", out)
    return out


def toca(ultima_ts, ahora, tipo):
    """¿Toca la revisión? semanal: lunes (UTC) si la última fue hace > 6 días; mensual: día 1 si fue hace > 25 días."""
    d = datetime.fromtimestamp(ahora, timezone.utc)
    if tipo == "semanal":
        return d.weekday() == 0 and ahora - (ultima_ts or 0) > 6 * 86400
    return d.day == 1 and ahora - (ultima_ts or 0) > 25 * 86400


# ================================================================== P11-T05: cuadro mensual mínimo
def cuadro_mensual(raiz, desde_ts=None, ahora=None):
    """Cifras del mes, cada una con su fuente, SIN puntuación compuesta (no se mezcla nada que pueda ocultar un
    resultado negativo). Lo que no se puede calcular queda como None con el motivo."""
    import estados_estrategia as ee
    import ejecucion_publica as ep
    import experimentos
    import referencias as rf
    import supervisor
    from ledger import Ledger, iso_a_epoch, sumable_al_principal
    ahora = ahora or time.time()
    desde_ts = desde_ts if desde_ts is not None else ahora - 30 * 86400
    c = {}

    def fila(nombre, valor, fuente):
        c[nombre] = {"valor": valor, "fuente": fuente}

    try:
        lg = Ledger(os.path.join(raiz, "registro"))
        eventos, _ = lg.leer()
        ops, _ = lg.operaciones()
        mes = [o for o in ops.values() if o.get("estado") == "cerrada" and sumable_al_principal(o)
               and (iso_a_epoch(o.get("cerrada_ts")) or 0) >= desde_ts]
        rs = [o["r_neto"] for o in mes if o.get("r_neto") is not None]
        dias_rs = [iso_a_epoch(o.get("cerrada_ts")) for o in mes if o.get("r_neto") is not None]
        fila("operaciones_cerradas", len(mes), "ledger (principal, FILL_REALISTA)")
        fila("pnl_neto_usd", round(sum(o["pnl_neto"] or 0 for o in mes), 2), "ledger")
        fila("r_medio", round(sum(rs) / len(rs), 4) if rs else None, "ledger")
        fila("ic95_r_medio", rf.ic_bootstrap(rs, dias_rs), "bootstrap por días de cierre (referencias.ic_bootstrap)")
        fila("caida_max_r", rf.caida_maxima(rs), "ledger")
        bruto = sum(abs(o.get("pnl_bruto") or 0) for o in mes)
        fila("costes_sobre_bruto", round(sum(o.get("comisiones") or 0 for o in mes) / bruto, 4) if bruto else None,
             "ledger (comisiones / |PnL bruto|)")
        conc = rf.concentracion([{"r_neto": o.get("r_neto"), "lado": o.get("lado"), "moneda": o.get("moneda"),
                                  "estrategia": o.get("estrategia"),
                                  "cerrada_ts": iso_a_epoch(o.get("cerrada_ts"))} for o in mes])
        fila("n_efectivo", conc["n_efectivo"], "referencias.concentracion")
        fila("depende_de_una_operacion", conc["depende_de_una"], "referencias.concentracion")
        ej = ep.resumen(eventos)
        fila("error_ejecucion_pct", ej["error_pct"], "ejecucion_publica (fill simulado frente a libro público)")
    except Exception as e:  # noqa: BLE001
        fila("ledger", None, f"no legible: {type(e).__name__}")
    try:
        from compat import leer_json
        regs = leer_json(os.path.join(raiz, "aprendizaje.json")).get("registros", [])
        juzg = sorted((r for r in rf.juzgadas_del_cerebro(regs) if (r.get("ts") or 0) >= desde_ts),
                      key=lambda r: r.get("ts") or 0)
        u = rf.uplift_cerebro([{"r": r["resultado_r"], "abrir": bool(r["cerebro"].get("abrir")),
                                "prediccion": r["cerebro"].get("prediccion"), "ts": r.get("ts")} for r in juzg])
        fila("uplift_cerebro_r_medio", u.get("r_incremental_medio"), "aprendizaje.json (referencias.uplift_cerebro)")
        fila("uplift_cerebro_ic95", u.get("ic95_r_incremental_medio"), "aprendizaje.json")
    except (OSError, ValueError) as e:
        fila("uplift_cerebro_r_medio", None, f"no disponible: {type(e).__name__}")
    try:
        with open(os.path.join(raiz, "carry_estado.json"), encoding="utf-8") as fh:
            ce = json.load(fh)
        fila("carry_evaluaciones", (ce.get("resumen_evaluaciones") or {}).get("por_categoria"), "carry_estado.json")
        fila("carry_cierres", (ce.get("resumen") or {}).get("n_cerradas"), "carry_estado.json")
    except (OSError, ValueError):
        fila("carry_evaluaciones", None, "carry_estado.json no disponible")
    try:
        with open(os.path.join(raiz, "incidentes.json"), encoding="utf-8") as fh:
            inc = json.load(fh).get("incidentes") or []
        lista = inc.values() if isinstance(inc, dict) else inc
        fila("incidentes_activos", sum(1 for i in lista if i.get("estado") == "activo"), "incidentes.json")
    except (OSError, ValueError):
        fila("incidentes_activos", None, "incidentes.json no disponible")
    fila("horas_roberto", None, "no medido")
    fila("componentes_retirados", sorted(set(supervisor.ARCHIVADOS) | {f"estrategia:{k}" for k in ee.ARCHIVADAS}
                                         | {"panel clásico", "Mesa", "Sónar", "analista IA"}),
         "supervisor.ARCHIVADOS + estados_estrategia.ARCHIVADAS + P09")
    fila("presupuesto", experimentos.medir_presupuesto(raiz), "experimentos.medir_presupuesto")
    return {"desde": desde_ts, "hasta": ahora, "cifras": c,
            "nota": "sin puntuación compuesta: cada cifra se lee por separado, con su fuente"}
