"""
Hipótesis PRERREGISTRADAS (17/11/2026, pedido por Roberto): acelerar el veredicto sin hacer trampas.

Por qué: el laboratorio corrige su umbral de t por TODAS las variantes probadas desde siempre (más de mil), así que
pide t ≥ ~4. Es lo correcto cuando se elige la mejor de muchas a posteriori. Aquí se hace lo contrario: se fijan DE
ANTEMANO dos hipótesis concretas (definición cerrada, con fecha) y se juzgan SOLO con datos posteriores a esa fecha.
Como solo se juzgan dos, la corrección es por 2 (t ≥ ~2 en vez de ~4), y sigue siendo honesto porque nada se elige
mirando esos datos.

Reglas (fijas; cambiarlas invalida el preregistro):
  - Datos: solo operaciones ABIERTAS en o después de REGISTRO y ya CERRADAS al final de los datos (las que siguen
    abiertas no cuentan). Las genera la misma regla fija sobre velas nuevas en cada laboratorio.
  - Tamaño de muestra decidido de antemano (sin mirar resultados mientras tanto): las primeras MIN_OPS operaciones
    por fecha de cierre, ampliando solo hasta cubrir MIN_DIAS días distintos. Hasta llegar ahí la hipótesis está
    «acumulando» y su resultado NO se calcula ni se muestra (mirar a medias y parar cuando conviene inflaría los
    falsos positivos).
  - Se juzga UNA sola vez: media > 0, t por días ≥ umbral (Student, una cola, α = 5 % / número de hipótesis) y
    sigue > 0 con costes al doble. El veredicto queda guardado y es definitivo.
  - Si la definición cambia (huella distinta), la hipótesis queda «invalidada»: habría que registrar otra nueva.

CP-A05 (29/11/2026): tercera hipótesis, «ruptura_4h_regimen». Cada hipótesis guarda SU fecha de registro y SU
corrección (cuántas había registradas al registrarla): las dos del 17/11 siguen con α/2 y desde el 17/11 (sus reglas
no cambian y su huella tampoco); la nueva usa α/3 y solo cuenta lo abierto desde el 29/11.

Es SOLO informe: ningún resultado de aquí activa, autoriza ni cambia nada del bot. Pasar a real sigue exigiendo
promocion.py y la aprobación de Roberto.
"""

import hashlib
import json
import os
from datetime import datetime, timezone

import validacion as vd

AQUI = os.path.dirname(os.path.abspath(__file__))
RUTA_ESTADO = os.path.join(AQUI, "preregistro_estado.json")
REGISTRO = "2026-11-17T00:00:00Z"
REGISTRO_TS = int(datetime(2026, 11, 17, tzinfo=timezone.utc).timestamp())
ALFA = 0.05
MIN_OPS = 30
MIN_DIAS = 20

HIPOTESIS = {
    "fuerza_4h": {
        "tipo": "modulo", "modulo": "fuerza", "intervalo": "4h", "version": "2",
        "params": {"lookback": 42, "rebalanceo": 84, "top": 2, "sl_atr": 2.5},
        "unidad": "R",
        "descripcion": "Fuerza relativa en 4 h con los parámetros del laboratorio del 15/11/2026 (el módulo con mejor "
                       "media fuera de muestra: +0,297 R en el holdout, sin significación).",
    },
    "carry_realista": {
        "tipo": "carry_realista", "params": {"umbral_anual_pct": 20},
        "unidad": "% del tamaño de una pata",
        "descripcion": "Carry de funding cubierto (corto en el perpetuo de Hyperliquid + largo en contado) cuando el "
                       "funding medio de 24 h supera el 20 % anual; modelo del laboratorio con base y 4 comisiones.",
    },
    # CP-A05 (29/11/2026, antes de mirar datos nuevos): ruptura de 4 h con los parámetros del laboratorio del 22/11,
    # SOLO a favor del régimen de BTC (cierre de BTC en 4 h frente a su EMA de 200, en la vela de la señal).
    "ruptura_4h_regimen": {
        "tipo": "modulo", "modulo": "ruptura", "intervalo": "4h", "version": "1",
        "params": {"n": 20, "ema": 100, "vol_min": 1.1, "sl_atr": 2.5},
        "filtro": "regimen_btc_ema200_4h", "registro": "2026-11-29T00:00:00Z", "correccion": 3,
        "unidad": "R",
        "descripcion": "Ruptura en 4 h con los parámetros del laboratorio del 22/11/2026, solo a favor de la tendencia de "
                       "BTC (largos con BTC sobre su EMA200 de 4 h, cortos por debajo).",
    },
}
CORRECCION_ORIGINAL = 2          # las dos hipótesis del 17/11 se registraron juntas: α/2, fijo para siempre

# 17/12/2026 (simplificación): hipótesis que ya no se pueden juzgar porque su módulo cambió de versión. No se editan (su
# huella cambiaría); el laboratorio las da por «no evaluables» y la que las sustituye está en PRERREGISTROS_VIVOS.
SUSTITUIDAS = {"ruptura_4h_regimen": "ruptura_4h_v2"}

# F6-02 (auditoría integral de diciembre de 2026): hipótesis PREPARADAS y SIN REGISTRAR. Nada de aquí se evalúa ni
# cuenta: el laboratorio solo recorre HIPOTESIS. Registrar una exige la aprobación expresa de Roberto y consiste en
# copiar la definición que da definicion_para_registrar(clave, fecha) a HIPOTESIS, con la fecha de ese día (solo
# cuentan las operaciones abiertas desde entonces) y la corrección por el número de hipótesis registradas con ella.
# Detalle y alternativas: registro_desarrollo/PRERREGISTRO_F6-02.md.
BORRADORES = {
    "ruptura_4h_produccion": {
        "tipo": "modulo", "modulo": "ruptura", "intervalo": "4h", "version": "1",
        "params": {"n": 20, "ema": 100, "vol_min": 1.1, "sl_atr": 2.5},
        "poblacion": "produccion", "criterio": "ic_dias_costes_x2",
        "unidad": "R",
        "descripcion": "Ruptura en 4 h con los parámetros del laboratorio del 22/11/2026, juzgada SOLO con lo que el bot "
                       "habría abierto: filtros de entrada reproducibles de config.json (régimen de BTC, funding en "
                       "contra, volatilidad extrema), los mercados del piloto real y su cartera (huecos, riesgo abierto, "
                       "una por moneda, frenos con lo realizado), con la configuración vigente al evaluar.",
    },
}


def definicion_para_registrar(clave, registro_iso, n_hipotesis=None):
    """La definición de un borrador tal como habría que copiarla a HIPOTESIS el día que Roberto lo apruebe: con su
    fecha de registro y su corrección (por defecto, las hipótesis ya registradas más esta). No registra nada."""
    defn = dict(BORRADORES[clave])
    datetime.fromisoformat(registro_iso.replace("Z", "+00:00"))          # fecha válida o error
    defn["registro"] = registro_iso
    defn["correccion"] = int(n_hipotesis or len(HIPOTESIS) + 1)
    return defn


def registro_ts(defn):
    """Desde cuándo cuentan las operaciones de esa hipótesis (las del 17/11 no guardan la fecha: REGISTRO)."""
    r = defn.get("registro")
    return REGISTRO_TS if not r else int(datetime.fromisoformat(r.replace("Z", "+00:00")).timestamp())


def correccion(defn):
    return defn.get("correccion", CORRECCION_ORIGINAL)


def huella(definicion):
    return hashlib.sha256(json.dumps(definicion, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]


# La ruta se resuelve al LLAMAR (no al definir la función): así, quien cambia RUTA_ESTADO (pruebas) no escribe en el
# archivo real. El 17/11/2026 una prueba de humo con datos inventados dejó un veredicto falso de fuerza_4h en el real.
def cargar_estado(ruta=None):
    return vd.leer_registro(ruta or RUTA_ESTADO, {"hipotesis": {}})


def guardar_estado(estado, ruta=None):
    vd.guardar_registro(ruta or RUTA_ESTADO, estado)


def muestra_fija(trades, fin_ts, desde_ts=REGISTRO_TS):
    """Muestra decidida de antemano: operaciones abiertas desde el registro y cerradas antes de fin_ts, por fecha de
    cierre; las primeras MIN_OPS ampliadas hasta MIN_DIAS días distintos. None si aún no se llega."""
    validas = sorted((t for t in trades if t["t"] >= desde_ts and t.get("cierre_ts") and t["cierre_ts"] < fin_ts),
                     key=lambda t: (t["cierre_ts"], t["t"], t.get("moneda", "")))
    dias = set()
    for i, t in enumerate(validas):
        dias.add(int(t["t"] // 86400))
        if i + 1 >= MIN_OPS and len(dias) >= MIN_DIAS:
            return validas[:i + 1]
    return None


def progreso(trades, fin_ts, desde_ts=REGISTRO_TS):
    validas = [t for t in trades if t["t"] >= desde_ts and t.get("cierre_ts") and t["cierre_ts"] < fin_ts]
    return {"operaciones": len(validas), "dias": len({int(t["t"] // 86400) for t in validas}),
            "objetivo": {"operaciones": MIN_OPS, "dias": MIN_DIAS}}


def juzgar(muestra, estres_r, n_hipotesis=CORRECCION_ORIGINAL, criterio=None):
    """Prueba única sobre la muestra fija. estres_r: resultados de la misma muestra con costes al doble.
    n_hipotesis: la corrección fijada al registrar la hipótesis (no cuántas hay ahora).
    criterio «ic_dias_costes_x2» (F6-02): además, el límite inferior del IC por días (una cola, α 5 %/n_hipotesis) de
    la media CON COSTES AL DOBLE tiene que ser > 0. Las hipótesis registradas antes no lo llevan."""
    rs = [t["r"] for t in muestra]
    por_dia = {}
    for t in muestra:
        por_dia[int(t["t"] // 86400)] = por_dia.get(int(t["t"] // 86400), 0.0) + t["r"]
    t_dias = vd.estadistico_t(list(por_dia.values()))
    req = vd.t_requerido(n_hipotesis, alfa=ALFA, n_ops=len(por_dia))
    m, me = vd.media(rs), vd.media(estres_r) if estres_r else None
    comp = [{"regla": "media > 0", "cumple": m > 0, "valor": round(m, 4)},
            {"regla": f"t por días ≥ {req:.2f} (una cola, α 5 %/{n_hipotesis}, {len(por_dia)} días)",
             "cumple": t_dias >= req, "valor": round(t_dias, 2)},
            {"regla": "sigue > 0 con costes al doble", "cumple": bool(me is not None and me > 0),
             "valor": None if me is None else round(me, 4)}]
    if criterio == "ic_dias_costes_x2":
        nivel = 1 - 2 * ALFA / n_hipotesis
        ic = vd.ic_por_bloques(estres_r or [], [int(t["t"] // 86400) for t in muestra], nivel=nivel)
        inf = ic["inferior"] if ic else None
        comp.append({"regla": f"IC inferior por días > 0 con costes al doble (una cola, α 5 %/{n_hipotesis})",
                     "cumple": inf is not None and inf > 0, "valor": inf})
    return {"estado": "confirmada" if all(c["cumple"] for c in comp) else "rechazada", "n": len(rs),
            "dias": len(por_dia), "r_medio": round(m, 4), "t_dias": round(t_dias, 2), "t_requerido": round(req, 2),
            "comprobaciones": comp}


def evaluar(clave, trades, fin_ts, estres, estado, ahora=None, salida_global=None):
    """Estado de una hipótesis. estres: función(muestra) -> lista de r con costes al doble.
    Modifica 'estado' (lo guarda quien llama). Un veredicto ya emitido no se recalcula nunca.
    A1-Q-013: si la hipótesis tiene prerregistro formal, el resultado lleva su ventaja mínima detectable y la fe de
    erratas de la salida (con 'salida_global', el bloque «salida» de la configuración con que se generaron las
    operaciones); un «rechazada» sin potencia para ventajas menores lo dice."""
    defn = HIPOTESIS[clave]
    h = huella(defn)
    registrada = defn.get("registro", REGISTRO)
    reg = estado["hipotesis"].setdefault(clave, {"huella": h, "registrada": registrada})
    base = {"clave": clave, "descripcion": defn["descripcion"], "unidad": defn["unidad"], "registrada": registrada,
            "huella": h}
    base.update(publicacion_formal(clave, salida_global))
    if reg.get("huella") != h:
        return dict(base, estado="invalidada", motivo="la definición cambió después de registrarla: no se juzga; "
                                                      "habría que preregistrar una hipótesis nueva")
    if reg.get("veredicto"):
        return dict(base, definitivo=True, **reg["veredicto"])
    if trades is None:
        return dict(base, estado="no_evaluable", motivo="el laboratorio no generó operaciones para esta definición")
    desde = registro_ts(defn)
    muestra = muestra_fija(trades, fin_ts, desde)
    if muestra is None:
        return dict(base, estado="acumulando", progreso=progreso(trades, fin_ts, desde),
                    motivo="se juzga una sola vez al llegar a la muestra fijada; hasta entonces no se mira el resultado")
    ver = dict(juzgar(muestra, estres(muestra), correccion(defn), defn.get("criterio")),
               fecha=datetime.fromtimestamp(ahora or datetime.now(timezone.utc).timestamp(), timezone.utc)
               .isoformat(timespec="seconds"))
    reg["veredicto"] = ver
    return dict(base, definitivo=True, **ver)


def publicacion_formal(clave, salida_global=None):
    """Lo que se publica junto al estado de una hipótesis con prerregistro formal (vacío si no lo tiene)."""
    p = PRERREGISTROS_FORMALES.get(clave)
    if not p:
        return {}
    vmd = round(ventaja_minima_detectable(p["n_requerido"], p["desviacion_r"], p["alfa"], p["potencia"]), 2)
    out = {"id_prerregistro": id_prerregistro(p), "ventaja_minima_detectable_r": vmd,
           "nota_potencia": (f"con {p['n_requerido']} operaciones solo se detecta, con potencia {p['potencia']:g}, una "
                             f"ventaja ≥ {vmd:.2f} R".replace(".", ",") +
                             ": «rechazada» no demuestra que no haya una ventaja menor y no basta para archivar la "
                             "estrategia")}
    errata = FE_DE_ERRATAS.get(clave)
    if errata:
        out["fe_de_erratas"] = dict(errata, salida_real=salida_real(errata["modulo"], salida_global))
    return out


# ================================================================== P04-T04: esquema y potencia obligatorios
# Todo experimento nuevo se prerregistra con estos campos ANTES de mirar datos. Cambiar cualquier campo crea otro ID.
CAMPOS_OBLIGATORIOS = {
    "hipotesis": str,              # qué se espera y por qué (razón económica)
    "metrica_principal": str,      # p. ej. "r_neto_medio_por_dia"
    "ventaja_minima_r": float,     # efecto mínimo que merece la pena detectar (R por operación)
    "desviacion_r": float,         # desviación típica SUPUESTA del R por operación (de dónde sale: "supuestos")
    "alfa": float,                 # error de tipo I, una cola (ya corregido por el número de hipótesis)
    "potencia": float,             # probabilidad de detectar la ventaja mínima si existe
    "duracion_min_dias": int,      # días distintos mínimos
    "costes": str,                 # escenario del modelo de costes (modelo_costes) con el que se juzga
    "stop": str,                   # regla de salida/stop fija
    "criterio_exito": str,
    "criterio_abandono": str,      # SIN criterio de abandono no se admite (se rechaza)
    "supuestos": str,              # de dónde salen la desviación y la ventaja mínima
}


def z_normal(p):
    return vd._phi_inv(p)


def n_para_potencia(ventaja, desviacion, alfa=0.05, potencia=0.8):
    """Operaciones independientes necesarias para detectar 'ventaja' (una cola) con esa potencia, aproximación normal:
    n = ((z_{1-α} + z_{potencia}) · σ / ventaja)²."""
    if ventaja <= 0 or desviacion <= 0 or not 0 < alfa < 0.5 or not 0.5 <= potencia < 1:
        raise ValueError("supuestos de potencia fuera de rango")
    import math
    return math.ceil(((z_normal(1 - alfa) + z_normal(potencia)) * desviacion / ventaja) ** 2)


def ventaja_minima_detectable(n, desviacion, alfa=0.05, potencia=0.8):
    """Efecto mínimo detectable con n operaciones independientes (inversa de n_para_potencia)."""
    import math
    return (z_normal(1 - alfa) + z_normal(potencia)) * desviacion / math.sqrt(n)


def id_prerregistro(defn):
    """ID del experimento: huella del contenido completo. Cualquier cambio da otro ID (otro experimento)."""
    return "pre-" + hashlib.sha256(json.dumps(defn, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]


def validar_prerregistro(defn):
    """Lista de problemas (vacía si se admite). Calcula y exige el tamaño de muestra con los supuestos visibles."""
    problemas = []
    for campo, tipo in CAMPOS_OBLIGATORIOS.items():
        v = defn.get(campo)
        if v is None or (isinstance(v, str) and not v.strip()):
            problemas.append(f"falta {campo}")
        elif tipo is float and not isinstance(v, (int, float)) or tipo is int and not isinstance(v, int) \
                or tipo is str and not isinstance(v, str):
            problemas.append(f"{campo}: tipo no válido")
    if problemas:
        return problemas
    try:
        n = n_para_potencia(defn["ventaja_minima_r"], defn["desviacion_r"], defn["alfa"], defn["potencia"])
    except ValueError as e:
        return [str(e)]
    if defn.get("n_requerido") is not None and defn["n_requerido"] < n:
        problemas.append(f"n_requerido {defn['n_requerido']} < {n} que exige la potencia con esos supuestos")
    import modelo_costes
    if defn["costes"] not in modelo_costes.ESCENARIOS:
        problemas.append(f"costes: escenario desconocido {defn['costes']!r}")
    return problemas


def ficha_potencia(defn):
    """Lo que se publica junto al prerregistro: ID, n necesario y efecto detectable, con los supuestos a la vista."""
    n = n_para_potencia(defn["ventaja_minima_r"], defn["desviacion_r"], defn["alfa"], defn["potencia"])
    return {"id": id_prerregistro(defn), "n_requerido": n, "supuestos": defn["supuestos"],
            "formula": "n = ((z(1-α) + z(potencia)) · σ / ventaja)², aproximación normal, una cola"}


# ================================================================== P05-T02: prerregistro formal de ruptura_4h_regimen
# Formaliza con el esquema de P04-T04 la hipótesis registrada el 29/11/2026 SIN cambiar ninguna regla: misma
# definición (HIPOTESIS["ruptura_4h_regimen"], huella 5271f5bf4aff), misma muestra fija (MIN_OPS operaciones y MIN_DIAS
# días) y misma prueba (juzgar, α/3). Lo único que añade es lo que faltaba por escrito: supuestos de potencia, costes,
# referencias y criterio de abandono. Redactado sin mirar resultados nuevos; ningún parámetro sale del periodo nuevo.
PRERREGISTRO_RUPTURA_REGIMEN = {
    "hipotesis": "las rupturas de 20 velas en 4 h solo a favor de la tendencia de BTC (cierre de BTC frente a su "
                 "EMA200 de 4 h) capturan continuación de tendencia después de costes; contra la tendencia es ruido",
    "definicion_huella": "5271f5bf4aff",
    "activos": "universo point-in-time del laboratorio (las de más volumen de los 30 días anteriores)",
    "regimen": "largos con BTC sobre su EMA200 de 4 h; cortos por debajo; régimen desconocido = no entra",
    "entrada_salida": "ruptura n=20, ema=100, vol_min=1.1, stop 2,5 ATR; salida estándar del bot (tp1 1R parcial, "
                      "objetivo 2,5R, trailing 1R, tiempo máximo)",
    "tamano": "solo sombra/laboratorio: R por operación (no se dimensiona capital)",
    "metrica_principal": "R neto medio por operación y t por días (validacion.estadistico_t por día)",
    "ventaja_minima_r": 0.73,
    "desviacion_r": 1.336,
    "alfa": round(0.05 / 3, 5),
    "potencia": 0.8,
    "n_requerido": 30,
    "duracion_min_dias": 20,
    "costes": "central",
    "stop": "2,5 ATR, salida a mercado con el deslizamiento del modelo de costes",
    "referencias": "no operar, todas las rupturas de 4 h sin filtro y regla simple de régimen (referencias.py)",
    "criterio_exito": "en la muestra fija: media > 0, t por días ≥ umbral (una cola, α 5 %/3) y > 0 con costes x2",
    "criterio_abandono": "si falla cualquiera de las tres en la muestra fija, RECHAZADA y al cementerio; no se amplía la "
                         "muestra, no se cambian parámetros ni el filtro. Si en 3 meses no reúne la muestra, se archiva",
    "supuestos": "σ = 1,336 R (32 cierres reales de la auditoría). Con 30 operaciones solo se detecta, con potencia 0,8, "
                 "una ventaja ≥ 0,73 R (α 5 %/3): una prueba negativa NO demuestra que no haya una ventaja menor",
    "activacion": "nunca fuera de sombra por este resultado; cualquier paso exige promocion.py y a Roberto",
}
PRERREGISTROS_FORMALES = {"ruptura_4h_regimen": PRERREGISTRO_RUPTURA_REGIMEN}

# A1-Q-013 (auditoría integral de diciembre de 2026): el texto «entrada_salida» de PRERREGISTRO_RUPTURA_REGIMEN describe
# la salida estándar del bot, no la del módulo ruptura. NO se edita (cambiaría el ID del prerregistro y es un registro
# hecho antes de mirar datos): se publica esta fe de erratas junto a su estado. La huella de la hipótesis
# (HIPOTESIS["ruptura_4h_regimen"], 5271f5bf4aff) no incluye la salida: va con la versión del módulo, así que las
# operaciones que se juzgan siempre usaron la salida REAL del módulo, la que genera salida_real().
FE_DE_ERRATAS = {
    "ruptura_4h_regimen": {
        "modulo": "ruptura",
        "texto_original": PRERREGISTRO_RUPTURA_REGIMEN["entrada_salida"],
        "nota": "el texto del prerregistro describe la salida estándar del bot por error; las operaciones que se juzgan "
                "usan la salida del módulo ruptura (salida_real). No cambia la hipótesis, su huella, la muestra ni la "
                "prueba; el prerregistro no se edita para no cambiar su ID.",
        "fecha": "2026-12-12",
    },
}


def _num(x):
    return f"{x:g}".replace(".", ",")


def salida_real(modulo, salida_global=None):
    """Texto de la salida que aplica de verdad un módulo: senales.MODULOS[modulo]["salida"] sobre el bloque «salida»
    global ('salida_global'; si falta, el de configuracion.DEFECTOS), con su versión y su tiempo máximo."""
    import senales
    from configuracion import DEFECTOS
    mod = senales.MODULOS[modulo]
    sal = dict(salida_global or DEFECTOS["salida"], **mod["salida"])
    partes = []
    if sal.get("parcial_activo"):
        partes.append(f"TP1 {_num(sal['tp1_r'])} R con el {_num(sal['parcial_pct'])} %")
    else:
        partes.append("sin cierre parcial")
    partes.append("sin objetivo final" if sal.get("sin_objetivo") else f"objetivo final {_num(sal['tp_final_r'])} R")
    # 17/12/2026: 1000 R (laboratorio.SALIDA_SOLO_TIEMPO) o 98-99 R son «nunca»; y sin parcial ni trailing_sin_parcial
    # el stop no persigue (gestor.trailing_activo).
    be = sal.get("breakeven_tras_r")
    sigue = sal.get("trailing_r") and (sal.get("parcial_activo") or sal.get("trailing_sin_parcial"))
    if be and be < 50:
        partes.append(f"stop a sin pérdidas a {_num(be)} R")
    if sigue and sal["trailing_r"] < 50:
        partes.append(f"trailing {_num(sal['trailing_r'])} R" +
                      (" (también sin parcial)" if sal.get("trailing_sin_parcial") else " (tras el TP1)"))
    if not (be and be < 50) and not (sigue and sal["trailing_r"] < 50):
        partes.append("sin stop a sin pérdidas ni trailing")
    partes.append(f"tiempo máximo {mod['barras_max']} velas")
    return f"{modulo} versión {mod.get('version', '1')}: " + ", ".join(partes)


# ================================================================== simplificación (17/12/2026): prerregistros EN VIVO
# Aprobados por Roberto el 17/12/2026 («Apruebo los prerregistros y 8 % para las dos»); texto completo en
# registro_desarrollo/PRERREGISTROS_SIMPLIFICACION.md. A diferencia de HIPOTESIS (operaciones que genera el laboratorio),
# estos se juzgan con las operaciones de verdad de cada cuenta simulada. Registrados con fecha 18/12/2026 00:00 UTC:
# ningún dato posterior se había mirado al fijarlos. Cambiar cualquier campo cambia la huella: sería otra hipótesis.
#   - Cortacircuitos (la única parada antes de tiempo): con ≥ CORTA_MIN_OPS operaciones cerradas, si el R medio de las
#     primeras k (k ≥ 30) cae por debajo del límite, salta y se queda saltado (no depende de cómo vaya después).
#   - Revisión a REVISION_OPS operaciones o REVISION_DIAS días: se enseña la dirección (R medio), nunca «funciona».
#   - Veredicto UNA vez con las primeras «muestra» operaciones (y «min_dias» días distintos): R medio > 0, límite
#     inferior del IC al 90 % por días > 0, > 0 con costes al doble y mejor que su referencia. Sin dato de una de
#     las dos últimas, «incompleto» (nunca «funciona»).
# Solo informa y, con el cortacircuitos, PARA esa estrategia en simulado. Nunca autoriza nada en real.
CORTA_MIN_OPS = 30
REVISION_OPS = 50
REVISION_DIAS = 182
REGISTRO_VIVO = "2026-12-18T00:00:00Z"

PRERREGISTROS_VIVOS = {
    "ruptura_4h_v2": {
        "cuenta": "principal", "estrategia": "ruptura_4h", "modulo": "ruptura", "version": "2",
        "registro": REGISTRO_VIVO,
        "definicion": {"params": {"n": 20, "ema": 100, "vol_min": 1.1, "sl_atr": 2.5}, "regimen": "btc_ema200_4h",
                       "stop": "2,5 ATR; no entra si > 8 % o < sl_min_pct",
                       "salida": "solo stop o tiempo máximo (30 velas de 4 h)", "mercados": "las 10 del piloto",
                       "riesgo_pct": 1.0, "huecos": "3 compartidos con momentum_4h, 3 % de riesgo abierto"},
        "referencia": "mercado en el mismo lado y las mismas fechas",
        "esperable": "~7 operaciones/mes; +0,165 R fuera de muestra (IC90 −0,01..+0,35), +0,33 R en el holdout",
        "cortacircuitos_r": -0.01, "muestra": 300, "min_dias": 0,
    },
    "momentum_4h_v3": {
        "cuenta": "principal", "estrategia": "momentum_4h", "modulo": "momentum", "version": "2",
        "registro": REGISTRO_VIVO,
        "definicion": {"params": {"lookback": 180, "rebalanceo": 42, "umbral_atr": 6.0, "eficiencia_min": 0.1,
                                  "sl_atr": 3.0}, "regimen": "btc_ema200_4h", "stop": "3 ATR; no entra si > 8 %",
                       "salida": "la de la v2 (sin objetivo, sin pérdidas a 1,5 R y trailing 1,5 R, antes del "
                                 "rebalanceo)", "mercados": "las 10 del piloto", "riesgo_pct": 0.5,
                       "huecos": "compartidos con ruptura_4h"},
        "referencia": "mercado en el mismo lado y las mismas fechas",
        "esperable": "~4-5 operaciones/mes; +0,07 R fuera de muestra (IC90 −0,15..+0,31): empate",
        "cortacircuitos_r": -0.15, "muestra": 300, "min_dias": 0,
    },
    "agresiva_v7": {
        "cuenta": "agresiva", "version": 7, "registro": REGISTRO_VIVO,
        "definicion": {"regla": "ruptura_15m en los dos lados", "stop_min_operar_pct": 2.0,
                       "stop": "1,5 ATR entre 0,8 % y 3 %", "objetivos_r": [0.5, 1, 1.5, 2, 3], "horas_max": 48,
                       "riesgo_pct": 5.0, "max_abiertas": 3, "frenos": "pausa 50 %, diario 15 %, quiebra 10 %"},
        "referencia": "regla base sin filtros (referencias REF-) y la gemela",
        "esperable": "en sombra 03-17/12: 149 señales a +0,063 R (t por días 0,55), llegan a golpes",
        "cortacircuitos_r": -0.15, "muestra": 200, "min_dias": 30,
    },
    "tmi_original": {
        "cuenta": "tmi", "registro": REGISTRO_VIVO,
        "definicion": {"regla": "The Mathematical Indicator, preset ORIGINAL (Pine 8a53719), sin tocar",
                       "riesgo_pct": 0.5, "apalancamiento_max": 10, "proceso": "propio, aparte de la agresiva"},
        "referencia": "no operar (R = 0)",
        "esperable": "backtest 2023-2026: −0,13 R (t −5,1): lo esperable es que pierda",
        "cortacircuitos_r": None, "confirma_perdida_r": -0.13, "muestra": 150, "min_dias": 0,
    },
}


def huella_vivo(clave):
    return huella(PRERREGISTROS_VIVOS[clave])


def ops_principal(registros, clave):
    """Operaciones de la cuenta principal de ese prerregistro (aprendizaje.json → registros): tipo real, misma
    estrategia y versión del módulo. Devuelve [{"t", "cierre_ts", "r", "costes_r", "lado", "sl_pct"}]."""
    p = PRERREGISTROS_VIVOS[clave]
    return [{"t": r.get("ts"), "cierre_ts": r.get("cierre_ts"), "r": r.get("resultado_r"), "costes_r": r.get("costes_r"),
             "lado": r.get("lado"), "sl_pct": r.get("sl_pct")}
            for r in registros or [] if r.get("tipo") == "real" and r.get("modulo") == p["estrategia"]
            and str(r.get("version")) == str(p["version"]) and r.get("ts") is not None]


def costes_r(comisiones_usd, funding_usd, riesgo_usd):
    """Costes de UNA operación en R (18/12/2026, para «> 0 con costes al doble»): comisiones (con el deslizamiento ya
    dentro del precio) más el funding PAGADO. El funding cobrado no cuenta: doblar los costes nunca puede mejorar el
    resultado. None si falta el riesgo."""
    if not riesgo_usd or comisiones_usd is None:
        return None
    pagado = max(0.0, -(funding_usd or 0.0))
    return round((abs(comisiones_usd) + pagado) / abs(riesgo_usd), 6)


def referencia_mercado(precios, monedas):
    """Referencia de las estrategias de la principal («mercado en el mismo lado y las mismas fechas»): para cada
    operación, el R de operar el universo entero en su lado y su ventana con su misma distancia al stop y sus mismos
    costes (liga.referencia_mercado_r, velas de 1 h archivadas; sin red). None si faltan datos."""
    import liga                                         # aquí: liga importa módulos que importan este

    def ref(o):
        lado = "L" if o.get("lado") in ("L", "largo", 1, "1") else "C"
        return liga.referencia_mercado_r({"ts_entrada": o.get("t"), "cierre_ts": o.get("cierre_ts"),
                                          "sl_pct": o.get("sl_pct"), "lado": lado,
                                          "adicionales_r": o.get("costes_r") or 0.0}, precios, monedas)
    return ref


MIN_REFERENCIAS = 30                    # señales de la regla base en la ventana para comparar la agresiva con ella


def estado_vivo(clave, ops, ahora_ts, desde_ts=None, estres_r=None, referencia_r=None, referencia_fn=None,
                referencias=None):
    """Estado de un prerregistro en vivo. ops: [{"t": apertura (s), "cierre_ts": cierre (s), "r", "costes_r"?}].
    desde_ts: si la cuenta empezó a aplicar la definición DESPUÉS del registro (p. ej. la migración a la v7), desde
    entonces. Las dos últimas comprobaciones (18/12/2026):
      - costes al doble: estres_r (R de la muestra con los costes otra vez) o, si no, r − costes_r de cada operación;
      - referencia: referencia_r (R de la referencia por operación), o referencia_fn(op) para cada una (principal:
        el mercado), o «referencias» [{"t", "r"}] (agresiva: señales de la regla base sin filtros abiertas en la
        ventana de la muestra, ≥ MIN_REFERENCIAS); el TMI se compara con no operar.
    Si falta el dato de alguna operación, esa comprobación queda sin decidir («incompleto», nunca «funciona»)."""
    p = PRERREGISTROS_VIVOS[clave]
    desde = max(registro_ts(p), desde_ts or 0)
    validas = sorted((o for o in ops or [] if o.get("t") is not None and o["t"] >= desde and o.get("cierre_ts")
                      and o.get("r") is not None), key=lambda o: (o["cierre_ts"], o["t"]))
    rs = [float(o["r"]) for o in validas]
    dias = {int(o["t"] // 86400) for o in validas}
    base = {"clave": clave, "cuenta": p["cuenta"], "registrado": p["registro"], "huella": huella_vivo(clave),
            "desde": datetime.fromtimestamp(desde, timezone.utc).isoformat(timespec="seconds"),
            "n": len(rs), "dias": len(dias), "muestra": p["muestra"], "min_dias": p["min_dias"]}
    cc = p.get("cortacircuitos_r")
    if cc is not None:
        suma = 0.0
        for k, r in enumerate(rs, 1):
            suma += r
            if k >= CORTA_MIN_OPS and suma / k < cc:
                return dict(base, estado="cortacircuitos", r_medio=round(suma / k, 4), en_operacion=k,
                            motivo=f"R medio {suma / k:+.3f} con {k} operaciones, por debajo de {cc:+.2f} R: "
                                   f"se para y se avisa (prerregistro, no se retoca en caliente)")
    if len(rs) >= p["muestra"] and len(dias) >= p["min_dias"]:
        m = rs[:p["muestra"]]
        dias_m = [int(o["t"] // 86400) for o in validas[:p["muestra"]]]
        ic = vd.ic_por_bloques(m, dias_m, nivel=0.90)
        media = sum(m) / len(m)
        ops_m = validas[:p["muestra"]]
        if estres_r is None and all(o.get("costes_r") is not None for o in ops_m):
            estres_r = [float(o["r"]) - float(o["costes_r"]) for o in ops_m]
        if referencia_r is None and referencia_fn is not None:
            refs = [referencia_fn(o) for o in ops_m]
            referencia_r = refs if all(x is not None for x in refs) else None
        me = sum(estres_r[:len(m)]) / len(m) if estres_r and len(estres_r) >= len(m) else None
        mref = sum(referencia_r[:len(m)]) / len(m) if referencia_r and len(referencia_r) >= len(m) else None
        if mref is None and referencias is not None:
            referencias = referencias() if callable(referencias) else referencias
            fin = ops_m[-1]["cierre_ts"]
            en = [float(x["r"]) for x in referencias if x.get("r") is not None and x.get("t") is not None
                  and desde <= x["t"] <= fin]
            mref = sum(en) / len(en) if len(en) >= MIN_REFERENCIAS else None
        if p["cuenta"] == "tmi":
            mref = 0.0                                 # su referencia es no operar
        comp = [{"regla": "R medio > 0", "cumple": media > 0, "valor": round(media, 4)},
                {"regla": "IC al 90 % por días: límite inferior > 0", "cumple": bool(ic and ic["inferior"] is not None
                                                                                   and ic["inferior"] > 0),
                 "valor": ic and ic["inferior"]},
                {"regla": "> 0 con costes al doble", "cumple": None if me is None else me > 0,
                 "valor": None if me is None else round(me, 4)},
                {"regla": f"mejor que su referencia ({p['referencia']})",
                 "cumple": None if mref is None else media > mref, "valor": None if mref is None else round(mref, 4)}]
        if any(c["cumple"] is False for c in comp):
            est = "no_funciona"
        elif all(c["cumple"] for c in comp):
            est = "funciona"
        else:
            est = "incompleto"
        return dict(base, estado=est, r_medio=round(media, 4), comprobaciones=comp, definitivo=est != "incompleto")
    if len(rs) >= REVISION_OPS or (ahora_ts - desde) >= REVISION_DIAS * 86400:
        return dict(base, estado="revision", r_medio=round(sum(rs) / len(rs), 4) if rs else None,
                    motivo="revisión (50 operaciones o 6 meses): solo dice la dirección; «funciona» exige la muestra "
                           f"de {p['muestra']} operaciones")
    return dict(base, estado="acumulando", motivo=f"{len(rs)}/{p['muestra']} operaciones: el resultado no se mira "
                                                  f"hasta la revisión de las {REVISION_OPS}")


def cortacircuitos_principal(registros, estrategia, ahora_ts):
    """¿Ha saltado el cortacircuitos del prerregistro de esa estrategia de la cuenta principal? Devuelve el motivo o
    None (también si no tiene prerregistro en vivo)."""
    for clave, p in PRERREGISTROS_VIVOS.items():
        if p["cuenta"] == "principal" and p["estrategia"] == estrategia:
            e = estado_vivo(clave, ops_principal(registros, clave), ahora_ts)
            if e["estado"] == "cortacircuitos":
                return f"cortacircuitos del prerregistro {clave}: {e['motivo']}"
    return None
