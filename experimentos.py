"""Ficha obligatoria por experimento (P11-T01) y cementerio de hipótesis (P11-T02). Gobierno: no decide operaciones.

Ficha: ningún proceso de investigación se agenda ni se lanza a mano sin una ficha COMPLETA y no congelada. Los campos
que no se conocen se escriben como DESCONOCIDO (nunca se inventan) y una ficha con algún DESCONOCIDO no es completa.

  ADR-002 (aprobada por Roberto el 30/11/2026): congelación de 3 meses, sin funciones ni variantes nuevas. Por eso la
  ronda nocturna de investigación, que genera ~60 ideas nuevas cada noche, queda CONGELADA: sigue su ficha migrada para
  que se vea qué falta, pero no se agenda. El laboratorio semanal sí: vuelve a pasar la MISMA rejilla (no añade
  familias) y es el que alimenta la hipótesis prerregistrada ruptura_4h_regimen.
"""
DESCONOCIDO = "DESCONOCIDO"
CAMPOS = ("hipotesis_economica", "datos", "costes", "parametros", "variantes", "n", "metrica", "exito", "abandono",
          "holdout", "decision")

FICHAS = {
    "laboratorio_semanal": {
        "hipotesis_economica": "las estrategias de la rejilla fija (ruptura, retroceso, reversión, funding, fuerza, "
                               "momentum en 4 h) capturan tendencia o reversión una vez descontados costes",
        "datos": "velas 4 h de Hyperliquid (+ historia pública Binance/Bybit si se amplía), universo point-in-time",
        "costes": "modelo_costes v1, escenario central; estrés con costes x2",
        "parametros": "rejilla fija de senales.MODULOS (sin ampliarla: ADR-002)",
        "variantes": "las ya registradas en laboratorio_variantes.json (repetirlas no añade familias)",
        "n": "≥ 30 operaciones y ≥ 30 fechas independientes fuera de muestra (validacion.veredicto)",
        "metrica": "R neto medio por operación y t por días",
        "exito": "veredicto «supera» con DSR, meseta, holdout de un solo uso y exceso sobre el mercado",
        "abandono": "«no_supera» en la ejecución: la estrategia sigue en SOMBRA o pasa a RECHAZADO (P05-T01)",
        "holdout": "último 15 % del periodo, de un solo uso, con cadena de accesos (P04-T02)",
        "decision": "solo informa; ninguna estrategia cambia de estado sin decisión de Roberto",
        "congelada": False,
    },
    "investigacion_nocturna": {
        "hipotesis_economica": DESCONOCIDO,          # genera ideas al azar dentro de una gramática: no hay UNA hipótesis
        "datos": "los mismos que el laboratorio",
        "costes": "modelo_costes v1, escenario central",
        "parametros": "aleatorios dentro de la gramática de investigacion.py",
        "variantes": "~60 nuevas por noche (840 probadas hasta el 29/11/2026, ninguna aprobada)",
        "n": "etapa 1 y etapa 2 de investigacion.py",
        "metrica": "R neto medio y t",
        "exito": "superar las dos etapas y el listón corregido por familias finas",
        "abandono": DESCONOCIDO,                     # no tenía criterio de abandono: seguía cada noche
        "holdout": "holdout de investigación por intervalo (laboratorio_holdout.json)",
        "decision": "las aprobadas pasaban a aspirantes en observación",
        "congelada": True,
        "motivo_congelada": "ADR-002: sin variantes nuevas durante 3 meses; además le faltan hipótesis y abandono",
    },
}


def faltan(clave, fichas=None):
    """Campos que faltan o son DESCONOCIDO. Una clave sin ficha devuelve todos."""
    f = (fichas or FICHAS).get(clave)
    if not f:
        return list(CAMPOS)
    return [c for c in CAMPOS if not f.get(c) or f.get(c) == DESCONOCIDO]


def puede_agendarse(clave, fichas=None):
    """(bool, motivo). Solo con ficha completa y no congelada."""
    f = (fichas or FICHAS).get(clave)
    if not f:
        return False, f"{clave}: sin ficha de experimento (P11-T01): no se agenda"
    if f.get("congelada"):
        return False, f"{clave}: congelado ({f.get('motivo_congelada', 'sin motivo')})"
    falta = faltan(clave, fichas)
    if falta:
        return False, f"{clave}: ficha incompleta, faltan {', '.join(falta)}"
    return True, "ficha completa"
