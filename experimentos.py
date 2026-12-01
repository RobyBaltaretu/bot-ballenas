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


# ================================================================== P11-T02: cementerio de hipótesis
REABRIR = ("solo con una hipótesis MATERIALMENTE nueva: otro disparador, otro filtro u otra razón económica. Otros "
           "umbrales de la misma idea no cuentan como nueva (son la misma familia fina)")


def importar_cementerio(investigacion=None, elegida=None):
    """Lápidas de todo lo rechazado, leídas de los registros existentes SIN modificarlos.
    investigacion: contenido de investigacion.json; elegida: de estrategia_elegida.json (veredictos del laboratorio)."""
    import validacion as vd
    lapidas = []
    for i, idea in sorted(((investigacion or {}).get("ideas") or {}).items()):
        if idea.get("estado") != "cementerio":
            continue
        defn = idea.get("def") or {}
        m = idea.get("metricas") or {}
        lapidas.append({"id": f"inv:{i}", "nombre": idea.get("descripcion") or i, "origen": "investigacion",
                        "familia": vd.familia_idea_fina(defn), "version": defn.get("version"),
                        "datos": f"investigación del {idea.get('fecha', DESCONOCIDO)}",
                        "resultado": {k: m.get(k) for k in ("n", "r_medio", "t", "t_requerido")},
                        "motivo": idea.get("motivo") or m.get("motivo") or DESCONOCIDO, "reabrir_si": REABRIR})
    for clave, r in sorted(((elegida or {}).get("resultados") or {}).items()):
        ver = (r or {}).get("veredicto") or {}
        if ver.get("estado") not in ("no_supera",):
            continue
        lapidas.append({"id": f"lab:{clave}", "nombre": clave, "origen": "laboratorio", "familia": f"lab:{clave}",
                        "version": r.get("version"), "datos": f"laboratorio {(elegida or {}).get('run_id', DESCONOCIDO)}",
                        "resultado": {"t": ver.get("t"), "t_requerido": ver.get("t_requerido")},
                        "motivo": next((c["regla"] for c in ver.get("comprobaciones") or [] if not c.get("cumple")),
                                       ver.get("motivo") or DESCONOCIDO),
                        "reabrir_si": REABRIR})
    return lapidas


def _palabras(texto):
    import re
    return {w for w in re.findall(r"[a-záéíóúñ]+", str(texto).lower()) if len(w) > 3}


def similares(nueva, lapidas, umbral=0.6):
    """Lápidas materialmente iguales a una idea nueva: misma familia fina, o nombres muy parecidos (Jaccard)."""
    import validacion as vd
    fam = vd.familia_idea_fina(nueva["def"]) if isinstance(nueva.get("def"), dict) else nueva.get("familia")
    pal = _palabras(nueva.get("nombre") or nueva.get("descripcion") or "")
    out = []
    for l in lapidas:
        if fam and fam != "inv:?" and l.get("familia") == fam:
            out.append(dict(l, por="misma familia"))
            continue
        lp = _palabras(l.get("nombre"))
        if pal and lp and len(pal & lp) / len(pal | lp) >= umbral:
            out.append(dict(l, por="nombre parecido"))
    return out


def aviso_duplicado(nueva, lapidas):
    """Texto de aviso si la idea nueva duplica una enterrada (o None)."""
    s = similares(nueva, lapidas)
    if not s:
        return None
    return (f"Esta idea se parece a {len(s)} hipótesis ya enterrada(s) (p. ej. «{s[0]['nombre']}»: {s[0]['motivo']}). "
            f"Reabrir exige {REABRIR}.")


# ================================================================== P11-T03: presupuesto de investigación
# Política (PROPUESTA: los valores los fija Roberto). Exceder un límite no para nada por sí solo: pide una decisión.
PRESUPUESTO = {
    "experimentos_activos": 3,            # a la vez (laboratorio, hipótesis prerregistradas, carry...)
    "laboratorio_min_semana": 240,        # CPU: minutos del laboratorio semanal
    "horas_roberto_mes": 4,               # atención humana
    "capital_real_usd": 0,                # durante la investigación: cero (cerrojo_real)
}


def medir_presupuesto(raiz, fichas=None):
    """Consumo frente al presupuesto. Lo que no se mide se dice («no medido»); nunca se inventa."""
    import json
    import os
    import cerrojo_real
    import preregistro as pr
    fichas = fichas or FICHAS
    activos = [k for k, f in fichas.items() if not f.get("congelada")]
    estado_pr = (pr.cargar_estado(os.path.join(raiz, "preregistro_estado.json")) or {}).get("hipotesis") or {}
    activos += [f"hipotesis:{k}" for k, v in estado_pr.items() if not v.get("anulado") and not v.get("veredicto")]
    try:
        with open(os.path.join(raiz, "config.json"), encoding="utf-8") as fh:
            if (json.load(fh).get("carry") or {}).get("activa"):
                activos.append("carry")
    except (OSError, ValueError):
        pass
    lab_min = None
    try:
        with open(os.path.join(raiz, "registro", "laboratorio_semanal.jsonl"), encoding="utf-8") as fh:
            lineas = [json.loads(x) for x in fh if x.strip()]
        lab_min = lineas[-1].get("duracion_min") if lineas else None
    except (OSError, ValueError):
        pass
    filas = [("experimentos_activos", len(activos), ", ".join(activos)),
             ("laboratorio_min_semana", lab_min, "última ejecución del laboratorio semanal"),
             ("horas_roberto_mes", None, "no se mide todavía"),
             ("capital_real_usd", 0 if cerrojo_real.INVESTIGACION else None, "cerrojo de investigación puesto")]
    out = []
    for recurso, consumo, detalle in filas:
        limite = PRESUPUESTO[recurso]
        estado = ("no medido" if consumo is None else
                  "dentro" if consumo <= limite else "EXCEDIDO: requiere decisión de Roberto")
        out.append({"recurso": recurso, "limite": limite, "consumo": consumo, "estado": estado, "detalle": detalle})
    return out
