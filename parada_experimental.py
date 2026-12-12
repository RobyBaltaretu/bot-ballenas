"""Parada experimental (P08-T03, plan de la auditoría). Si se pasa un límite de la cuenta del experimento, TODO vuelve
a SOMBRA y se queda así hasta que una persona lo revise. No se reinicia sola: ni al cambiar de día o de semana, ni
borrando estado.json, ni cambiando la hora del equipo.

Cuándo salta (cualquiera):
  - pérdida del día ≥ riesgo.perdida_diaria_max_pct, de la semana ≥ perdida_semanal_max_pct, caída desde el máximo ≥
    drawdown_max_pct (los mismos límites que ya bloqueaban entradas, pero ahora la parada PERSISTE);
  - error operativo: la ejecución se ha degradado (demasiados errores seguidos). SOLO EN REAL desde F1-02 (A2-E-008):
    en simulado un corte de red de ~75 s degradaba la ejecución y dejaba TODAS las entradas paradas hasta una revisión
    manual, aunque la red volviera. En simulado la ejecución degradada sigue bloqueando entradas mientras dura
    (bot.bloqueos_entrada), pero ya no deja una parada persistente;
  - divergencia: la conciliación del PnL atribuido con el valor de la cuenta se sale de su tolerancia.

Dónde vive: en el LEDGER (registro append-only, la verdad contable), como eventos «alerta» con
parada_experimental = "activada" o "revisada". El estado es el ÚLTIMO de esos eventos: borrar estado.json o tocar el
reloj no lo cambia; solo una revisión explícita (comando /revisarparada CONFIRMAR-REVISION desde el propio equipo).
"""
ACTIVADA, REVISADA = "activada", "revisada"
CONFIRMACION = "CONFIRMAR-REVISION"


def motivos(estado, equity, cfg, limites, degradado=None, conciliacion=None, modo=None):
    """Motivos para parar: {clave: texto} (vacío = nada que parar). Claves: dia, semana, caida, error, divergencia.
    «error» solo cuenta en real (modo explícito o, si no se da, cfg["modo"])."""
    r = limites or cfg["riesgo"]
    out = {}
    if equity and equity > 0:
        ini_d, ini_s, mx = estado.get("saldo_inicio_dia"), estado.get("saldo_inicio_semana"), estado.get("saldo_maximo")
        if ini_d and (equity / ini_d - 1) * 100 <= -r["perdida_diaria_max_pct"]:
            out["dia"] = f"pérdida del día {(equity / ini_d - 1) * 100:.1f} % (límite −{r['perdida_diaria_max_pct']} %)"
        if ini_s and (equity / ini_s - 1) * 100 <= -r["perdida_semanal_max_pct"]:
            out["semana"] = f"pérdida de la semana {(equity / ini_s - 1) * 100:.1f} % (límite −{r['perdida_semanal_max_pct']} %)"
        if mx and (1 - equity / mx) * 100 >= r["drawdown_max_pct"]:
            out["caida"] = f"caída desde el máximo {(1 - equity / mx) * 100:.1f} % (límite {r['drawdown_max_pct']} %)"
    if degradado and (modo or (cfg or {}).get("modo")) == "real":
        out["error"] = f"error operativo: {degradado}"
    if conciliacion and conciliacion.get("fuera_de_tolerancia"):
        out["divergencia"] = f"divergencia de la conciliación: {conciliacion.get('diferencia_usd')} USD"
    return out


def estado_parada(eventos):
    """Último estado registrado en el ledger: {"activa", "desde", "motivos", "reconocidos"}. «reconocidos» son las
    claves que la última revisión dio por vistas: no vuelven a parar mientras sigan presentes (solo una NUEVA)."""
    ultimo = None
    for ev in eventos:
        if ev.get("tipo") == "alerta" and ev.get("parada_experimental") in (ACTIVADA, REVISADA):
            ultimo = ev
    if not ultimo:
        return {"activa": False, "desde": None, "motivos": {}, "reconocidos": set()}
    if ultimo["parada_experimental"] == REVISADA:
        return {"activa": False, "desde": None, "motivos": {}, "reconocidos": set(ultimo.get("reconocidos") or [])}
    return {"activa": True, "desde": ultimo.get("ts"), "motivos": dict(ultimo.get("motivos") or {}), "reconocidos": set()}


def nuevos(motivos_, reconocidos):
    """Claves que obligan a parar: las presentes que no estaban reconocidas por la última revisión."""
    return sorted(set(motivos_) - set(reconocidos))


def activar(ledger, origen, motivos_):
    return ledger.registrar("alerta", None, origen, parada_experimental=ACTIVADA, motivos=dict(motivos_),
                            mensaje="PARADA EXPERIMENTAL: todo vuelve a sombra hasta que Roberto lo revise")


def revisar(ledger, origen, quien, motivos_actuales, nota=""):
    return ledger.registrar("alerta", None, origen, parada_experimental=REVISADA, revisada_por=quien, nota=nota,
                            reconocidos=sorted(motivos_actuales),
                            mensaje="parada experimental revisada: se reanuda lo que permitan los estados")
