"""Política de puertas de la liga de estrategias (P13). Única fuente de los umbrales: nada de constantes escondidas.

La política es VERSIONADA (id + version + vigente_desde), tiene HASH y se valida al arrancar (configuracion.validar).
Cada versión de estrategia guarda una COPIA de la política de su familia en su prerregistro al nacer: cambiar la
política después no rebaja las puertas de una versión que ya está midiendo (no se mueven los postes a mitad de
partido). Las versiones nuevas usan la política vigente.

Cerrada por defecto: una familia sin política, o con «promocionable: False», nunca promociona.

Lo que la liga NO puede tocar (lo comprueba validar): modo, piloto_real, riesgo.TECHOS_REAL, promociones reales,
testnet. Sus niveles de riesgo son SOLO del simulado y nunca suben de 1 % por operación, 3 % agregado y 2x.
"""
import copy
import hashlib
import json

ID_POLITICA = "liga-puertas"
# v2 (12/12/2026, F2-03): los IC de las puertas (R neto y uplift) remuestrean DÍAS enteros (validacion.ic_por_bloques)
# y el DSR es el del laboratorio (R por día, N = familias). Los umbrales no cambian; el intervalo es más ancho.
VERSION_POLITICA = 2
VIGENTE_DESDE = "2026-12-12"
UNIDAD_IC = "dia_utc"

# Topes duros de los niveles simulados de la liga (§15 del encargo P13). La configuración puede bajarlos, nunca subirlos.
TOPES_NIVEL = {
    "SIMULADO_PROBATORIO": {"riesgo_por_operacion_pct": 0.25, "max_posiciones_por_estrategia": 1,
                            "riesgo_agregado_pct": 0.50, "apalancamiento_max": 2},
    "SIMULADO_CONFIRMATORIO": {"riesgo_por_operacion_pct": 0.50, "max_posiciones_por_estrategia": 2,
                               "riesgo_agregado_pct": 1.50, "apalancamiento_max": 2},
    "SIMULADO_APROBADO": {"riesgo_por_operacion_pct": 1.0, "max_posiciones_por_estrategia": 2,
                          "riesgo_agregado_pct": 3.0, "apalancamiento_max": 2},
}
ORDEN_NIVELES = ("SIMULADO_PROBATORIO", "SIMULADO_CONFIRMATORIO", "SIMULADO_APROBADO")
CLAVES_PROHIBIDAS = ("modo", "real", "piloto_real", "techos_real", "TECHOS_REAL", "testnet", "promociones",
                     "aprobacion", "wallet")


def _puerta_direccional(fase_uplift):
    """Puerta inicial de las estrategias de 1 h y 4 h (§12). fase_uplift: «no_claramente_negativo» (probatoria: el
    extremo superior del IC del uplift > 0) o «favorable» (confirmatoria y aprobada: el inferior > 0)."""
    return {
        "min_ops": 60, "min_dias_naturales": 45, "min_n_efectivo": 30,
        "r_neto_min": 0.10, "ic_inferior_min": 0.0,
        "uplift_min": 0.0, "uplift_ic": fase_uplift,
        "subperiodos": 3, "subperiodos_positivos_min": 2,
        "top5_max_frac": 0.50,
        "caida_max_r": 20.0,            # caída máxima prerregistrada (en R acumulados)
        "dsr_min": 0.95, "pbo_max": 0.50,
        "calidad_datos_min": 0.90,      # fracción de propuestas con datos frescos y muestreo OHLC
        "costes_completos": True,
    }


DEFECTO = {
    "activa": True,                 # mide y evalúa SIN capital
    # ADR-006 (propuesta) / decisión expresa de Roberto del 01/12/2026: la liga puede promocionar SOLA, pero SOLO a
    # niveles simulados. Con False, evalúa y explica, pero nunca cambia un estado.
    "autopromocion": True,
    "evaluacion": "runtime",        # runtime: la evalúa el bot | offline: solo `python liga.py` (informe)
    "frecuencia_min": 60,
    "familias_elegibles": ["direccional", "selector", "agresiva", "carry"],
    "caducidad_dias": 365,
    "enfriamiento_dias": 7,
    "nivel_confianza": 0.90,
    "max_edad_datos_s": 900,
    "politica": {
        "id": ID_POLITICA, "version": VERSION_POLITICA, "vigente_desde": VIGENTE_DESDE, "unidad_ic": UNIDAD_IC,
        "familias": {
            "direccional": {
                "promocionable": True,
                "referencia": "no_operar",
                "puertas": {"SIMULADO_PROBATORIO": _puerta_direccional("no_claramente_negativo"),
                            "SIMULADO_CONFIRMATORIO": _puerta_direccional("favorable"),
                            "SIMULADO_APROBADO": _puerta_direccional("favorable")},
                "degradacion": {"ventana_ops": 30, "min_ops": 20, "r_neto_medio_min": 0.0, "uplift_min": 0.0,
                                "caida_max_r": 20.0, "top5_max_frac": 0.70, "costes_max_frac_bruto": 1.0,
                                "confirmaciones": 2, "separacion_h": 20, "fallos_ejecucion_max": 3},
                "rechazo": {"min_ops": 100, "ic_superior_max": 0.0},
            },
            # Cerebro, memoria y exploración amplia: se miden como filtros, pero promocionarlos significaría que vuelvan
            # a decidir (ADR-001). Eso exige una decisión de Roberto: cerrado por defecto.
            "selector": {"promocionable": False, "referencia": "aceptar_todo",
                         "motivo": "un selector promovido volvería a decidir qué se opera (ADR-001): lo decide Roberto"},
            # Cuenta agresiva: experimento INDEPENDIENTE. Su «confirmatorio» es solo una etiqueta de evidencia: sigue
            # en su propia cuenta simulada y su riesgo no lo cambia la liga.
            "agresiva": {
                "promocionable": True, "referencia": "gemela",
                "puertas": {"SIMULADO_CONFIRMATORIO": {
                    "min_ops": 200, "min_dias_naturales": 60, "min_n_efectivo": 30,
                    "r_neto_min": 0.0, "r_neto_estricto": True, "ic_inferior_min": 0.0,
                    "uplift_min": 0.0, "uplift_ic": "no_claramente_negativo",
                    "meses_positivos_min_frac": 0.66, "top5_max_frac": 0.50,
                    "caida_max_pct": 50.0, "costes_max_frac_bruto": 0.60,
                    "calidad_datos_min": 0.90, "costes_completos": True}},
                "degradacion": {"ventana_ops": 60, "min_ops": 40, "r_neto_medio_min": 0.0,
                                "confirmaciones": 2, "separacion_h": 20},
            },
            # Carry: se juzga por CICLOS cerrados (no 60 operaciones direccionales). Cada oportunidad pasa además su
            # propia puerta antes de abrir las dos patas (carry_oportunidad).
            "carry": {
                "promocionable": True, "referencia": "no_operar",
                "puertas": {"SIMULADO_CONFIRMATORIO": {
                    "min_ciclos": 30, "min_fechas_distintas": 20, "min_dias_observacion": 30,
                    "pnl_neto_min_usd": 0.0, "adverso_positivo": True, "desequilibrios_max": 0,
                    "funding_realizado_min_frac": 0.5}},
                "degradacion": {"desequilibrios_max": 0},
            },
        },
    },
    "riesgo_niveles": copy.deepcopy(TOPES_NIVEL),
    # §14: puerta de cada OPORTUNIDAD de carry antes de abrir las dos patas en simulado.
    "carry_oportunidad": {
        "max_desfase_s": 120,           # libros y precios de las dos patas tomados con ≤ 2 min de diferencia
        "max_edad_s": 300,              # datos más viejos: no se abre
        "profundidad_min_x": 3.0,       # el libro de cada pata debe cubrir ≥ 3 × el tamaño
        "margen_seguridad_pct": 0.05,   # colchón adicional sobre el neto adverso
        "exposicion_desnuda_max_usd": 1.0,
    },
}


def politica_de(cfg):
    return ((cfg or {}).get("liga") or {}).get("politica") or {}


def hash_politica(pol):
    return hashlib.sha256(json.dumps(pol, sort_keys=True, default=str).encode()).hexdigest()[:16]


def familia(cfg_o_pol, nombre):
    pol = cfg_o_pol if "familias" in (cfg_o_pol or {}) else politica_de(cfg_o_pol)
    return (pol.get("familias") or {}).get(nombre)


def instantanea(cfg, nombre_familia):
    """Copia congelada de la política de una familia para el prerregistro de una versión nueva."""
    pol = politica_de(cfg)
    fam = familia(pol, nombre_familia)
    return {"id": pol.get("id"), "version": pol.get("version"), "vigente_desde": pol.get("vigente_desde"),
            "hash": hash_politica(pol), "familia": nombre_familia,
            "reglas": copy.deepcopy(fam) if fam else None}


def limites_nivel(cfg, nivel):
    """Límites de riesgo simulado de un nivel: lo configurado, recortado SIEMPRE a TOPES_NIVEL."""
    tope = TOPES_NIVEL.get(nivel)
    if not tope:
        return None
    conf = (((cfg or {}).get("liga") or {}).get("riesgo_niveles") or {}).get(nivel) or {}
    return {k: min(v, conf.get(k, v)) if isinstance(conf.get(k, v), (int, float)) else v for k, v in tope.items()}


def _buscar_prohibidas(obj, ruta, errores):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in CLAVES_PROHIBIDAS:
                errores.append(f"liga.{ruta}{k}: la liga no puede tocar «{k}» (real, testnet y promociones son "
                               f"decisiones manuales de Roberto)")
            _buscar_prohibidas(v, f"{ruta}{k}.", errores)


def validar(lg, errores):
    """Validaciones cruzadas del bloque liga (añade a «errores»)."""
    if not isinstance(lg, dict):
        errores.append('"liga" debe ser un objeto')
        return
    _buscar_prohibidas(lg, "", errores)
    for k in ("activa", "autopromocion"):
        if not isinstance(lg.get(k), bool):
            errores.append(f"liga.{k} debe ser true o false")
    if lg.get("evaluacion") not in ("runtime", "offline"):
        errores.append('liga.evaluacion debe ser "runtime" u "offline"')
    for k, lo, hi in (("frecuencia_min", 1, 1440), ("caducidad_dias", 1, 3650), ("enfriamiento_dias", 0, 365),
                      ("max_edad_datos_s", 1, 86400)):
        v = lg.get(k)
        if not isinstance(v, (int, float)) or isinstance(v, bool) or not lo <= v <= hi:
            errores.append(f"liga.{k} debe estar entre {lo} y {hi}")
    nc = lg.get("nivel_confianza")
    if not isinstance(nc, (int, float)) or not 0.5 < nc < 1:
        errores.append("liga.nivel_confianza debe estar entre 0,5 y 1 (excluidos)")
    elegibles = lg.get("familias_elegibles")
    if not isinstance(elegibles, list) or not all(isinstance(x, str) for x in elegibles):
        errores.append("liga.familias_elegibles debe ser una lista de familias")
    pol = lg.get("politica") or {}
    for k in ("id", "version", "vigente_desde"):
        if not pol.get(k):
            errores.append(f"liga.politica.{k} es obligatorio (la política se versiona)")
    fams = pol.get("familias") or {}
    for nombre, fam in fams.items():
        if not isinstance(fam, dict) or not isinstance(fam.get("promocionable"), bool):
            errores.append(f"liga.politica.familias.{nombre}.promocionable debe ser true o false")
            continue
        for nivel, p in (fam.get("puertas") or {}).items():
            if nivel not in TOPES_NIVEL:
                errores.append(f"liga.politica.familias.{nombre}.puertas.{nivel}: solo niveles simulados "
                               f"({', '.join(TOPES_NIVEL)})")
            for k in ("min_ops", "min_ciclos"):
                if k in p and (not isinstance(p[k], int) or isinstance(p[k], bool) or p[k] <= 0):
                    errores.append(f"liga.politica.familias.{nombre}.puertas.{nivel}.{k} debe ser un entero positivo")
            for k in ("min_dias_naturales", "min_dias_observacion"):
                if k in p and (not isinstance(p[k], (int, float)) or p[k] <= 0):
                    errores.append(f"liga.politica.familias.{nombre}.puertas.{nivel}.{k} debe ser positivo")
            for k in ("top5_max_frac", "calidad_datos_min", "pbo_max", "dsr_min"):
                if k in p and (not isinstance(p[k], (int, float)) or not 0 <= p[k] <= 1):
                    errores.append(f"liga.politica.familias.{nombre}.puertas.{nivel}.{k} debe estar entre 0 y 1")
            if "uplift_ic" in p and p["uplift_ic"] not in ("no_claramente_negativo", "favorable"):
                errores.append(f"liga.politica.familias.{nombre}.puertas.{nivel}.uplift_ic no válido")
    if "carry" in fams and not (fams["carry"].get("puertas") or {}).get("SIMULADO_CONFIRMATORIO", {}).get("min_ciclos"):
        errores.append("liga.politica.familias.carry necesita su propia política por ciclos (min_ciclos), no la "
                       "de las estrategias direccionales")
    if "agresiva" in fams and fams["agresiva"].get("puertas"):
        if set(fams["agresiva"]["puertas"]) - {"SIMULADO_CONFIRMATORIO"}:
            errores.append("liga.politica.familias.agresiva solo puede tener la etiqueta SIMULADO_CONFIRMATORIO: es una "
                           "cuenta independiente y no entra en los niveles de la cuenta principal")
    rn = lg.get("riesgo_niveles") or {}
    previo = None
    for nivel in ORDEN_NIVELES:
        conf = rn.get(nivel) or {}
        for k, v in conf.items():
            tope = TOPES_NIVEL[nivel].get(k)
            if tope is None:
                errores.append(f"liga.riesgo_niveles.{nivel}.{k}: clave desconocida")
            elif not isinstance(v, (int, float)) or isinstance(v, bool) or v <= 0:
                errores.append(f"liga.riesgo_niveles.{nivel}.{k} debe ser positivo")
            elif v > tope:
                errores.append(f"liga.riesgo_niveles.{nivel}.{k} = {v} supera el tope del nivel ({tope})")
        actual = limites_nivel({"liga": lg}, nivel)
        if previo and actual["riesgo_por_operacion_pct"] < previo["riesgo_por_operacion_pct"]:
            errores.append(f"liga.riesgo_niveles: el riesgo de {nivel} no puede ser menor que el del nivel anterior")
        previo = actual
    co = lg.get("carry_oportunidad") or {}
    for k in ("max_desfase_s", "max_edad_s", "profundidad_min_x"):
        if not isinstance(co.get(k), (int, float)) or co.get(k) <= 0:
            errores.append(f"liga.carry_oportunidad.{k} debe ser positivo")
