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
        with open(os.path.join(raiz, "aprendizaje.json"), encoding="utf-8") as fh:
            regs = json.load(fh).get("registros", [])
        senales = rf.senales_de_memoria(regs)
        out["referencias_operadas"] = rf.comparar(senales, lambda s: s["operada"])
        juzg = sorted(rf.juzgadas_del_cerebro(regs), key=lambda r: r.get("ts") or 0)
        out["uplift_cerebro"] = rf.uplift_cerebro([{"r": r["resultado_r"], "abrir": bool(r["cerebro"].get("abrir")),
                                                    "prediccion": r["cerebro"].get("prediccion")} for r in juzg])
        out["concentracion_operadas"] = rf.concentracion(
            [{"r_neto": r.get("resultado_r"), "lado": r.get("lado"), "moneda": r.get("moneda"),
              "estrategia": r.get("modulo"), "cerrada_ts": r.get("cierre_ts")} for r in regs if r.get("tipo") == "real"])
    except (OSError, ValueError) as e:
        out["evidencia"] = f"no disponible: {type(e).__name__}"
    out["presupuesto"] = experimentos.medir_presupuesto(raiz)
    mes = datetime.fromtimestamp(ahora, timezone.utc).strftime("%Y-%m")
    out["ruta"] = _escribir(raiz, f"revision_mensual_{mes}.json", out)
    return out


def toca(ultima_ts, ahora, tipo):
    """¿Toca la revisión? semanal: lunes (UTC) si la última fue hace > 6 días; mensual: día 1 si fue hace > 25 días."""
    d = datetime.fromtimestamp(ahora, timezone.utc)
    if tipo == "semanal":
        return d.weekday() == 0 and ahora - (ultima_ts or 0) > 6 * 86400
    return d.day == 1 and ahora - (ultima_ts or 0) > 25 * 86400
