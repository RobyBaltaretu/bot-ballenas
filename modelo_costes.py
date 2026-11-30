"""Modelo de costes único (P03-T01, plan de la auditoría). Fuente de las cifras de coste del laboratorio, de las
sombras y de la cuenta simulada.

Tres escenarios, todos con costes NO NEGATIVOS (un coste nunca mejora el resultado):
  optimista  entrada maker, salida taker, mitad del deslizamiento supuesto.
  central    lo que ya suponía el bot: entrada maker si se entra con límite (taker si no), salida taker,
             media horquilla y el deslizamiento estimado (riesgo.deslizamiento_estimado_pct).
  adverso    entrada y salida taker, el doble de deslizamiento y, si la salida es por stop, el deslizamiento severo.

Por mercado y tamaño: el impacto sale del libro (riesgo.impacto_pct) si se conoce; si no, una ley de raíz cuadrada
prudente sobre la profundidad conocida (o ninguno si no hay datos, y queda marcado «impacto_desconocido»). El funding
solo cuenta si va EN CONTRA; el funding a favor no se resta como «coste negativo».

Todas las cifras son fracción del notional, salvo que el nombre diga «_pct». VERSION_MODELO entra en los informes.
"""
import math

VERSION_MODELO = 1
ESCENARIOS = ("optimista", "central", "adverso")
MULT_DESLIZAMIENTO = {"optimista": 0.5, "central": 1.0, "adverso": 2.0}
# Deslizamiento mínimo por entrada que usa el laboratorio (fracción). Antes vivía en laboratorio.DESLIZAMIENTO.
DESLIZAMIENTO_LABORATORIO = 0.0002


def comisiones(cfg):
    """(maker, taker) en fracción, desde el bloque único «comisiones»."""
    com = cfg["comisiones"]
    return com["maker_pct"] / 100, com["taker_pct"] / 100


def para_simulacion(cfg):
    """(entrada, taker, maker) en fracción para simular una operación (sombras y estrategia.costes)."""
    maker, taker = comisiones(cfg)
    entrada = maker if cfg["ordenes"].get("entrada_limite", True) else taker
    return entrada, taker, maker


def para_laboratorio(cfg):
    """(taker, maker, deslizamiento mínimo por entrada) en fracción, para el laboratorio."""
    maker, taker = comisiones(cfg)
    return taker, maker, DESLIZAMIENTO_LABORATORIO


def impacto(notional_usd, niveles=None, profundidad_usd=None):
    """(impacto en fracción, conocido). Con libro: recorrido real de los niveles. Sin libro pero con profundidad:
    raíz cuadrada (0,1 % · sqrt(notional / profundidad)). Sin nada: (0.0, False)."""
    if notional_usd <= 0:
        return 0.0, True
    if niveles:
        from riesgo import impacto_pct
        imp = impacto_pct(niveles, notional_usd)
        if imp is None:
            return math.inf, True             # el libro no cubre el tamaño: coste infinito (no se puede ejecutar)
        return imp / 100, True
    if profundidad_usd and profundidad_usd > 0:
        return 0.001 * math.sqrt(notional_usd / profundidad_usd), True
    return 0.0, False


def coste_ida_vuelta(cfg, escenario="central", notional_usd=0.0, spread_pct=0.0, niveles=None, profundidad_usd=None,
                     funding_contra_pct_h=0.0, horas=0.0, salida_por_stop=False):
    """Desglose del coste de entrar y salir. Devuelve {"total", partes..., "escenario", "version", "impacto_conocido"}."""
    if escenario not in ESCENARIOS:
        raise ValueError(f"escenario desconocido: {escenario}")
    maker, taker = comisiones(cfg)
    r = cfg["riesgo"]
    if escenario == "optimista":
        entrada = maker
    elif escenario == "central":
        entrada = maker if cfg["ordenes"].get("entrada_limite", True) else taker
    else:
        entrada = taker
    desl = MULT_DESLIZAMIENTO[escenario] * r["deslizamiento_estimado_pct"] / 100
    imp, conocido = impacto(notional_usd, niveles, profundidad_usd)
    partes = {
        "comision_entrada": entrada,
        "comision_salida": taker,
        "media_horquilla": max(0.0, spread_pct) / 100 / 2,
        "deslizamiento": desl,
        "impacto": 2 * imp,                                        # entrada y salida
        "funding": max(0.0, funding_contra_pct_h or 0.0) / 100 * max(0.0, horas or 0.0),
        "stop_severo": (r.get("stop_deslizamiento_severo_pct", 1.0) / 100
                        if salida_por_stop and escenario == "adverso" else 0.0),
    }
    for k, v in partes.items():
        if v < 0:
            raise ValueError(f"coste negativo en {k}: un coste nunca puede mejorar el resultado")
    return dict(partes, total=sum(partes.values()), escenario=escenario, version=VERSION_MODELO,
                impacto_conocido=conocido)


def tres_escenarios(cfg, **kw):
    return {e: coste_ida_vuelta(cfg, e, **kw) for e in ESCENARIOS}


def coste_en_r(coste_frac, sl_pct):
    """Coste expresado en R (fracción del riesgo): coste / distancia al stop."""
    return coste_frac / (sl_pct / 100) if sl_pct and sl_pct > 0 else math.inf
