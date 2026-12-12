"""Liga de estrategias en sombra con autopromoción SOLO a niveles simulados (P13; ADR-005/ADR-006 propuestas,
decisión de Roberto del 01/12/2026).

Qué hace:
  1. Registro canónico: cada participante (estrategia, selector, cuenta agresiva, carry) con un ID estable y una
     VERSIÓN inmutable por cada huella material (entrada, salida, parámetros, filtros, universo, costes, código...).
     Si la huella cambia, la versión anterior se cierra (no se borra) y la nueva empieza en SOMBRA con muestra cero.
  2. Evaluador común: todas se reducen al mismo esquema de propuesta (liga_metricas) y se miden con las mismas
     métricas, referencias e intervalos.
  3. Puertas versionadas (liga_politica): cada versión congela la política de su familia en su prerregistro.
  4. Promoción y degradación automáticas, idempotentes y auditadas, SOLO por
     estados_estrategia.TRANSICIONES_AUTOMATICAS: nunca testnet, nunca real, nunca más riesgo real.

Lo que NO hace: no envía órdenes, no toca papel.json, no escribe en el ledger principal, no cambia config.json ni
promociones reales. Su efecto sobre el bot es un único dato: el nivel simulado de cada estrategia
(estados_operativos), que el bot usa con los topes de riesgo de liga_politica.limites_nivel.

Persistencia: liga_estado.json (escritura atómica + copia .bak) y registro/liga_eventos.jsonl (auditoría, solo se
añade). Cada transición tiene un ID estable derivado de (versión, origen, destino, evidencia, política): repetir la
evaluación con los mismos datos no duplica nada. Tras un reinicio, los eventos que no llegaron al estado se reaplican.
"""
import ast
import copy
import hashlib
import json
import os
import threading
import time

import estados_estrategia as ee
import liga_metricas as lm
import liga_politica as lp
import validacion as vd

AQUI = os.path.dirname(os.path.abspath(__file__))
ESQUEMA = 1
EXPERIMENTO = "liga-2026-12"
TOLERANCIA_RELOJ_S = 300
BLOQUEO_CADUCO_S = 600
# A-01 (revisión del 01/12/2026): la hora del sistema se contrasta con la del mercado (cierre de la última vela que
# devolvió el exchange). Si no cuadran, no se evalúa ni se guarda nada. Y una caducidad exige verse dos veces.
TOLERANCIA_MERCADO_S = 6 * 3600
CONFIRMAR_CADUCIDAD_S = 20 * 3600
SIN_DUENO = "?"                   # incidencias del ledger que no se pueden atribuir a ninguna estrategia

# Código MATERIAL de las direccionales (H7, decisión de Roberto del 02/12/2026): solo lo que cambia el resultado de una
# sombra: generación de señales y universo, simulación de la salida, costes, cómo se abre y avanza la sombra y el sello
# de la propuesta. «archivo.py:Clase.metodo» = solo ese fragmento (por AST, sin importar). Antes entraban bot.py,
# riesgo.py y papel.py enteros, y cualquier cambio (6 de 8 días entre el 24/11 y el 01/12) reiniciaba todas las muestras.
# Si cambia algo material que no está aquí, sube VERSION_MATERIAL.
VERSION_MATERIAL = 1
CODIGO_DIRECCIONAL = ("senales.py", "modelo_costes.py", "estrategia.py:SimSalida", "aprendizaje.py:avanzar_ohlc",
                      "aprendizaje.py:costes_sombra", "aprendizaje.py:Memoria._nuevo", "aprendizaje.py:Memoria.abrir_sombra",
                      "aprendizaje.py:Memoria.actualizar_sombras", "motor.py:Motor.actualizar_universo",
                      "motor.py:Motor.nuevas_senales", "bot.py:Bot._sello_liga")
CODIGO_SELECTOR = CODIGO_DIRECCIONAL + ("cerebro.py", "cerebro_vivo.py", "mercado_unificado.py")
CODIGO_BALLENAS = CODIGO_DIRECCIONAL + ("ballenas.py",)
CODIGO_AGRESIVA = ("agresiva/logica.py", "agresiva/cuenta.py", "agresiva/motor.py")
# Configuración que NO es material para la versión de una estrategia (la propia liga, los estados y las
# activaciones; el cerebro solo mide; los mercados y límites del piloto solo deciden si se opera o se sigue en sombra).
# Todo lo demás de promocion.config_decisiva sí lo es.
CONFIG_NO_MATERIAL = ("liga", "estados_estrategia", "estrategias", "cerebro", "piloto_real", "simulado")

# Participantes que ya no se generan en vivo (retirados): solo medición OFFLINE de su historia; nunca se reactivan.
OFFLINE = {"liquidaciones_1h": "liquidaciones retiradas (CP-E09): solo su historia",
           "cartera_funding": "cartera direccional de funding archivada (P01-T04): solo su historia"}
NOMBRES = {"ruptura": "Ruptura", "retroceso": "Retroceso", "reversion": "Reversión", "funding": "Funding direccional",
           "fuerza": "Fuerza relativa", "momentum": "Momentum", "ballenas": "Ballenas",
           "ballenas_aperturas": "Ballenas (solo aperturas)", "liquidaciones": "Liquidaciones"}


def _h(obj, n=16):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()[:n]


def _fragmento(src, ruta_nodo):
    """Código fuente de «Clase.metodo» o «funcion» dentro de src (AST), o None si no existe."""
    cuerpo = ast.parse(src).body
    nodo = None
    for parte in ruta_nodo.split("."):
        nodo = next((n for n in cuerpo if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
                     and n.name == parte), None)
        if nodo is None:
            return None
        cuerpo = nodo.body
    return ast.get_source_segment(src, nodo)


def _leer_fuente(nombre, carpeta):
    archivo, _, ruta_nodo = nombre.partition(":")
    try:
        with open(os.path.join(carpeta, *archivo.split("/")), "rb") as fh:
            src = fh.read().replace(b"\r\n", b"\n").decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    if not ruta_nodo:
        return src
    try:
        return _fragmento(src, ruta_nodo)
    except SyntaxError:
        return None


def fragmentos_que_faltan(nombres, carpeta=AQUI):
    """Las entradas de una lista de código material que no se encuentran (archivo o función renombrados)."""
    return [n for n in nombres if _leer_fuente(n, carpeta) is None]


def hash_archivos(nombres, carpeta=AQUI):
    """Hash del código material: archivos enteros o fragmentos «archivo.py:Clase.metodo»."""
    h = hashlib.sha256()
    for nombre in nombres:
        src = _leer_fuente(nombre, carpeta)
        h.update(nombre.encode() + b"\0" + (src.encode("utf-8") if src is not None else b"FALTA") + b"\0")
    return h.hexdigest()[:16]


def config_material(cfg):
    import promocion
    try:
        d = promocion.config_decisiva(cfg)
    except Exception:  # noqa: BLE001
        d = {k: v for k, v in (cfg or {}).items() if k not in ("panel",)}
    return {k: v for k, v in d.items() if k not in CONFIG_NO_MATERIAL}


def nombre_de(clave):
    base, _, iv = clave.rpartition("_")
    return f"{NOMBRES.get(base, base.replace('_', ' ').capitalize())} {iv.replace('h', ' h')}" if iv in ("1h", "4h") \
        else clave


# ------------------------------------------------------------------ catálogo de participantes
def catalogo(cfg, definiciones, claves_vistas=(), identidad_cerebro=None, carpeta=AQUI, n_variantes=None):
    """Lista de participantes con su huella material. definiciones: {clave: definición del motor} de lo que el bot
    genera EN VIVO. claves_vistas: claves que aparecen en las sombras (cualquier familia que siga en el registro)."""
    import promocion
    cfgm = config_material(cfg)
    cod_dir = hash_archivos(CODIGO_DIRECCIONAL, carpeta)
    cod_bal = hash_archivos(CODIGO_BALLENAS, carpeta)
    cod_sel = hash_archivos(CODIGO_SELECTOR, carpeta)
    try:
        from mercado_unificado import VERSION_RASGOS
    except Exception:  # noqa: BLE001
        VERSION_RASGOS = None
    nv = n_variantes or {}
    out = []
    claves = sorted(set(definiciones) | set(claves_vistas) | set(ee.ARCHIVADAS))
    for clave in claves:
        if not clave or clave.startswith("cartera_funding"):
            continue                       # la cartera de funding tiene su propio participante (abajo)
        if clave.startswith("fuerza_fase"):
            continue                       # F2-04: fases desplazadas de fuerza, solo medición en sombra (no compiten)
        # Lo retirado del runtime (OFFLINE) nunca se mide en vivo aunque el motor conserve su definición.
        d = None if clave in OFFLINE else definiciones.get(clave)
        modulo = (d or {}).get("modulo") or clave.rpartition("_")[0]
        es_bal = modulo.startswith("ballenas")
        motivo = None
        if clave in ee.ARCHIVADAS:
            motivo = "archivada (P05-T01): reabrirla es una decisión de Roberto, no de la liga"
        elif modulo in ee.MODULOS_SOLO_OBSERVACION or modulo == "ballenas_aperturas":
            motivo = "módulo solo de observación (P01-T03): necesita una ablación aprobada"
        elif d is None:
            motivo = OFFLINE.get(clave, "no se genera en vivo: solo medición offline de su historia")
        defn = {k: (d or {}).get(k) for k in ("clave", "modulo", "intervalo", "version", "params", "salida",
                                              "barras_max", "duracion_min")}
        cod = cod_bal if es_bal else cod_dir
        mat = {"def": defn, "config": cfgm, "codigo": cod, "rasgos": VERSION_RASGOS, "material": VERSION_MATERIAL} \
            if d else {"offline": clave}
        out.append({"id": clave, "nombre": nombre_de(clave), "familia": "direccional",
                    "tipo_evaluacion": "runtime" if d else "offline",
                    "clave_operativa": clave if d else None, "filtro": None, "base": None,
                    "huella": _h(mat), "hash_codigo": cod if d else None, "hash_parametros": _h(defn) if d else None,
                    "promocionable": motivo is None, "motivo_no_promocionable": motivo,
                    "n_variantes": int(nv.get(clave) or 1), "referencia": "mercado",
                    "preregistro_externo": None, "estado_inicial": ee.SOMBRA})
    # Derivada prerregistrada: ruptura 4 h solo a favor del régimen de BTC (CP-A05).
    padre = next((p for p in out if p["id"] == "ruptura_4h"), None)
    if padre:
        out.append(dict(padre, id="ruptura_4h_regimen", nombre="Ruptura 4 h por régimen", filtro="regimen",
                        base="ruptura_4h", huella=_h({"padre": padre["huella"], "filtro": "regimen_btc_ema200_4h"}),
                        referencia="base_sin_filtro", preregistro_externo="ruptura_4h_regimen",
                        n_variantes=int(nv.get("ruptura_4h_regimen") or padre["n_variantes"])))
    for p in out:
        if p["id"] == "fuerza_4h":
            p["preregistro_externo"] = "fuerza_4h"
    # Selectores: se miden como filtros sobre las mismas sombras. Su política está cerrada (ADR-001).
    mat_sel = {"config": (cfg or {}).get("cerebro"), "codigo": cod_sel, "modelo": identidad_cerebro}
    for iv in ("4h", "1h"):
        out.append({"id": f"cerebro_{iv}", "nombre": f"Cerebro {iv.replace('h', ' h')} (selector)",
                    "familia": "selector", "tipo_evaluacion": "runtime", "clave_operativa": None, "filtro": "cerebro",
                    "base": None, "huella": _h(dict(mat_sel, iv=iv, modelo=(identidad_cerebro or {}).get(iv)
                                                    if isinstance(identidad_cerebro, dict) else identidad_cerebro)),
                    "hash_codigo": cod_sel, "hash_parametros": _h((cfg or {}).get("cerebro")), "promocionable": False,
                    "motivo_no_promocionable": None, "n_variantes": int(nv.get(f"cerebro_{iv}") or 1),
                    "referencia": "aceptar_todo", "preregistro_externo": None, "estado_inicial": ee.SOMBRA})
    for sid, nom, mot in (("memoria", "Memoria por vecinos (selector)", "retirada como decisión (P01-T08)"),
                          ("exploracion_amplia", "Exploración amplia (selector)", "retirada como vía (P01-T02)")):
        out.append({"id": sid, "nombre": nom, "familia": "selector", "tipo_evaluacion": "offline",
                    "clave_operativa": None, "filtro": sid, "base": None, "huella": _h({"offline": sid}),
                    "hash_codigo": None, "hash_parametros": None, "promocionable": False,
                    "motivo_no_promocionable": mot, "n_variantes": 1, "referencia": "aceptar_todo",
                    "preregistro_externo": None, "estado_inicial": ee.SOMBRA})
    out.append({"id": "cartera_funding", "nombre": "Cartera de funding direccional", "familia": "direccional",
                "tipo_evaluacion": "offline", "clave_operativa": None, "filtro": "cartera_funding", "base": None,
                "huella": _h({"offline": "cartera_funding"}), "hash_codigo": None, "hash_parametros": None,
                "promocionable": False, "motivo_no_promocionable": OFFLINE["cartera_funding"], "n_variantes": 1,
                "referencia": "mercado", "preregistro_externo": None, "estado_inicial": ee.SOMBRA})
    # Cuenta agresiva: experimento INDEPENDIENTE (ADR-005). Su versión = versión de reglas + su código.
    cod_agr = hash_archivos(CODIGO_AGRESIVA, carpeta)
    v_agr = datos_agresiva(carpeta).get("version")
    out.append({"id": "agresiva", "nombre": "Cuenta agresiva (independiente)", "familia": "agresiva",
                "tipo_evaluacion": "cuenta simulada independiente", "clave_operativa": None, "filtro": None,
                "base": None, "huella": _h({"reglas": v_agr, "codigo": cod_agr}), "hash_codigo": cod_agr,
                "hash_parametros": None, "promocionable": True, "motivo_no_promocionable": None, "n_variantes": 1,
                "referencia": "regla_sin_filtros", "preregistro_externo": None,
                "estado_inicial": ee.SIMULADO_EXPERIMENTAL})
    out.append({"id": "carry_cubierto", "nombre": "Carry de funding cubierto (2 patas)", "familia": "carry",
                "tipo_evaluacion": "carry por oportunidad", "clave_operativa": None, "filtro": None, "base": None,
                "huella": promocion.huella_carry_segura(cfg, carpeta), "hash_codigo": None, "hash_parametros":
                _h((cfg or {}).get("carry")), "promocionable": True, "motivo_no_promocionable": None,
                "n_variantes": 1, "referencia": "no_operar", "preregistro_externo": "carry_realista",
                "estado_inicial": ee.SIMULADO_EXPERIMENTAL})
    elegibles = set(((cfg or {}).get("liga") or {}).get("familias_elegibles") or [])
    return [p for p in out if not elegibles or p["familia"] in elegibles]


# ------------------------------------------------------------------ fuentes de datos (offline)
def leer_json(ruta, defecto):
    try:
        with open(ruta, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return defecto


def leer_jsonl(ruta):
    out = []
    try:
        with open(ruta, encoding="utf-8") as fh:
            for linea in fh:
                try:
                    out.append(json.loads(linea))
                except ValueError:
                    continue
    except OSError:
        pass
    return out


def _epoch(v):
    if isinstance(v, (int, float)):
        return float(v)
    try:
        from datetime import datetime
        return datetime.fromisoformat(str(v).replace("Z", "+00:00")).timestamp()
    except (TypeError, ValueError):
        return None


def datos_agresiva(raiz):
    """Muestra histórica, forward y versión actual de la agresiva, SIN mezclarlas."""
    eventos = leer_jsonl(os.path.join(raiz, "registro", "agresiva.jsonl"))
    cambios = sorted(((e.get("version"), _epoch(e.get("ts"))) for e in eventos if e.get("tipo") == "cambio_reglas"
                      and e.get("version")), key=lambda x: x[1] or 0)
    inicio = next((_epoch(e.get("ts")) for e in eventos if e.get("tipo") == "inicio"), None)
    version, desde = (cambios[-1] if cambios else (1, inicio))
    cerradas = [e for e in eventos if e.get("tipo") == "senal_cerrada"]
    for e in cerradas:
        t = (e.get("abierta_ms") or 0) / 1000
        e["_version"] = max([v for v, ts in cambios if ts and ts <= t] or [1])
    # A-03: piernas de referencia (ruptura_15m sin filtros) que el motor de la agresiva cierra con su resultado en R.
    referencias = []
    for e in eventos:
        if e.get("tipo") == "referencia_cerrada" and e.get("r") is not None and e.get("t_senal"):
            t = e["t_senal"] / 1000
            referencias.append({"id": e.get("id"), "t": t, "r": float(e["r"]), "pasa": bool(e.get("pasa_filtros")),
                                "_version": max([v for v, ts in cambios if ts and ts <= t] or [1])})
    hist = leer_json(os.path.join(raiz, "agresiva_historia.json"), {})
    estado = leer_json(os.path.join(raiz, "agresiva_estado.json"), {})
    return {"version": version, "version_desde": desde, "cerradas": cerradas, "inicio": inicio,
            "referencias": referencias,
            "historia": {"desde": hist.get("desde"), "hasta": hist.get("hasta"),
                         "total": hist.get("total"), "parametros": hist.get("parametros")},
            "curva": estado.get("curva"), "resumen": estado.get("resumen"), "cambios": cambios,
            "agresiva_cfg": estado.get("agresiva")}


def datos_carry(raiz):
    cartera = leer_json(os.path.join(raiz, "papel_carry.json"), {})
    est = leer_json(os.path.join(raiz, "carry_estado.json"), {})
    cerradas = cartera.get("cerradas") or est.get("cerradas") or []
    return {"cerradas": cerradas, "radar": est.get("radar") or [], "descartadas": est.get("descartadas") or {},
            "oportunidades": est.get("oportunidades") or [], "congeladas": est.get("congeladas") or {},
            "exposicion_desnuda": cartera.get("exposicion_desnuda") or {}, "ts": est.get("ts")}


def registros_completos(registros, ruta_aprendizaje):
    """A-11: registros de aprendizaje.json MÁS los que Memoria.guardar archivó (aprendizaje_archivo.jsonl, más de
    MAX_REGISTROS). Sin esto, la muestra de la liga encogía al archivarse lo antiguo. Sin duplicar por id."""
    registros = list(registros or ())
    if not ruta_aprendizaje:
        return registros
    import aprendizaje
    vistos = {r.get("id") for r in registros}
    archivados = [r for r in leer_jsonl(aprendizaje.ruta_archivo(ruta_aprendizaje)) if r.get("id") not in vistos]
    return archivados + registros


class PreciosArchivo:
    """A-02: precios de cierre de las velas de 1 h que el bot ya archiva (datos_archivo/velas/1h). Solo lectura, sin
    red. precio(moneda, ts) = cierre de la última vela de 1 h cerrada en ts (None si no hay o es de hace más de 2 h)."""

    def __init__(self, carpeta):
        self.carpeta = carpeta
        self._series = {}

    def monedas(self):
        try:
            return sorted(f[:-6] for f in os.listdir(os.path.join(self.carpeta, "velas", "1h")) if f.endswith(".jsonl"))
        except OSError:
            return []

    def precio(self, moneda, ts):
        import bisect
        if moneda not in self._series:
            import archivo
            filas = [v for v in archivo.leer_velas(self.carpeta, moneda, "1h") if v.get("c") is not None]
            self._series[moneda] = ([int(v["t"]) / 1000 + 3600 for v in filas], [float(v["c"]) for v in filas])
        cierres, precios = self._series[moneda]
        j = bisect.bisect_right(cierres, ts) - 1
        if j < 0 or ts - cierres[j] > 7200:
            return None
        return precios[j]


MIN_MONEDAS_MERCADO = 5


def referencia_mercado_r(p, precios, monedas):
    """A-02 (decisión de Roberto del 02/12/2026): R de operar el UNIVERSO ENTERO en el mismo lado y la misma ventana
    (entrada → cierre de la propuesta), en unidades de su riesgo (distancia al stop) y con sus mismos costes. Es la
    referencia de mercado de CP-A01 llevada a la liga: lo que gana una estrategia solo por la marea del mercado no es
    ventaja. None si faltan datos (entonces esa propuesta no cuenta para el uplift)."""
    t0, t1, sl = p.get("ts_entrada"), p.get("cierre_ts"), p.get("sl_pct")
    if not t0 or not t1 or t1 <= t0 or not sl:
        return None
    rets = []
    for m in monedas:
        a, b = precios.precio(m, t0), precios.precio(m, t1)
        if a and b:
            rets.append(b / a - 1)
    if len(rets) < MIN_MONEDAS_MERCADO:
        return None
    s = 1 if p.get("lado") == "L" else -1
    costes = sum(p.get(k) or 0.0 for k in ("comisiones_r", "deslizamiento_r", "funding_r", "adicionales_r"))
    return s * (sum(rets) / len(rets)) / (sl / 100) - costes


ESTADOS_FALLO_ORDEN = ("rechazada", "error", "fallida")
ACCIONES_FALLO_STOP = ("ausente_o_incorrecto", "fallo", "no_enviado", "no_verificado")


def incidencias_ledger(ops, eventos):
    """Por estrategia, la LISTA de incidencias con su hora (epoch o None si no se conoce):
      huerfana        operación cerrada con contabilidad incompleta (hora del cierre);
      stop_error      evento «proteccion» de stop ausente, fallido, no enviado o no verificado;
      fallo_ejecucion evento «orden_estado» rechazado (el ledger escribe «orden_estado»; «orden» se admite por si
                      algún registro antiguo lo usó).
    La atribución a la estrategia sale del propio evento o de su trade_id (ops). Se cuentan después por ventana con
    contar_incidencias: una incidencia de una versión anterior NO bloquea a la versión actual (H1)."""
    out = {}
    est_de = {tid: o.get("estrategia") for tid, o in (ops or {}).items()}

    def anotar(clave, tipo, ts, tid):
        out.setdefault(clave or SIN_DUENO, []).append({"tipo": tipo, "ts": _epoch(ts) if ts is not None else None,
                                                 "trade_id": tid})
    for tid, o in (ops or {}).items():
        if o.get("estado") == "cerrada" and o.get("contabilidad") == "incompleta":
            anotar(o.get("estrategia"), "huerfana", o.get("cerrada_ts"), tid)
    for ev in eventos or ():
        tid = ev.get("trade_id")
        clave = ev.get("estrategia") or est_de.get(tid)
        if ev.get("tipo") == "proteccion" and ev.get("clase") == "stop" and ev.get("accion") in ACCIONES_FALLO_STOP:
            anotar(clave, "stop_error", ev.get("ts"), tid)
        elif ev.get("tipo") in ("orden_estado", "orden") and ev.get("estado") in ESTADOS_FALLO_ORDEN:
            anotar(clave, "fallo_ejecucion", ev.get("ts"), tid)
    return out


def contar_incidencias(lista, desde):
    """Cuenta las incidencias desde «desde» (epoch). Una incidencia SIN hora cuenta siempre: si no se sabe cuándo
    pasó, no se puede dar por antigua (cerrado por defecto)."""
    c = {"huerfanas": 0, "stop_error": 0, "fallos_ejecucion": 0}
    nombre = {"huerfana": "huerfanas", "stop_error": "stop_error", "fallo_ejecucion": "fallos_ejecucion"}
    for x in lista or ():
        if x.get("ts") is None or desde is None or x["ts"] >= desde:
            c[nombre[x["tipo"]]] += 1
    return c


def contaminacion(registros, ops):
    """Invariante: una sombra (hipotética) nunca puede tener una operación con fills en el ledger principal."""
    malas = []
    for r in registros or ():
        if r.get("tipo") in ("sombra", "shadow", "aspirante") and r.get("trade_id"):
            o = (ops or {}).get(r["trade_id"])
            if o and (o.get("fills_entrada") or o.get("estado") in ("abierta", "cerrada")):
                malas.append(r["trade_id"])
    return malas


# ------------------------------------------------------------------ estado persistente
class ErrorLiga(RuntimeError):
    pass


# F4-02 (A2-S-015): ids de eventos que se guardan en liga_estado.json (lo anterior queda tras la marca de agua).
MAX_EVENTOS_APLICADOS = 2000

class Liga:
    def __init__(self, raiz=AQUI, cfg=None, reloj=time.time):
        self.raiz = raiz
        self.cfg = cfg or {}
        self.reloj = reloj
        self.ruta = os.path.join(raiz, "liga_estado.json")
        self.ruta_eventos = os.path.join(raiz, "registro", "liga_eventos.jsonl")
        self.ruta_lock = os.path.join(raiz, "liga.lock")
        self._mutex = threading.Lock()
        self.estado = self.cargar()

    @property
    def lg(self):
        return (self.cfg.get("liga") or {}) if isinstance(self.cfg, dict) else {}

    # --- persistencia
    def _vacio(self):
        return {"esquema": ESQUEMA, "creado_ts": self.reloj(), "ultima_evaluacion_ts": None, "participantes": {},
                "eventos_aplicados": [], "migracion": {"desde": "sin estado previo (P13)", "ts": self.reloj(),
                                                       "nota": "nada nace promovido: todas empiezan con muestra cero"}}

    def cargar(self):
        est = leer_json(self.ruta, None)
        if est is None:
            est = leer_json(self.ruta + ".bak", None)
        if not isinstance(est, dict):
            est = self._vacio()
        est.setdefault("esquema", ESQUEMA)
        est.setdefault("participantes", {})
        est.setdefault("eventos_aplicados", [])
        # Recuperación: eventos escritos que no llegaron al estado (corte entre las dos escrituras).
        aplicados = set(est["eventos_aplicados"])
        marca = est.get("eventos_marca_ts")
        eventos = leer_jsonl(self.ruta_eventos)
        # A-09: TODOS los IDs escritos cuentan como aplicados (también «nueva_version» y «etiqueta»): así registrar() no
        # vuelve a escribir la misma línea tras un corte; las transiciones, además, se reaplican al estado.
        # F4-02 (A2-S-015): lo anterior a la marca de agua ya estaba aplicado (su id se podó de la lista).
        for ev in eventos:
            if marca is not None and isinstance(ev.get("ts"), (int, float)) and ev["ts"] <= marca:
                continue
            if ev.get("id") and ev["id"] not in aplicados:
                v = (est["participantes"].get(ev.get("participante")) or {}).get("versiones", {}).get(ev.get("version"))
                if ev.get("tipo") in ("promocion", "degradacion", "bloqueo", "desbloqueo", "caducidad", "rechazo",
                                      "renovacion") and v is not None and v.get("estado") == ev.get("de"):
                    v["estado"], v["estado_desde"], v["nivel_desde"] = ev["a"], ev["ts"], ev["ts"]
                    v["motivo"] = ev.get("motivo")
                    v["ultima_transicion"] = {k: ev.get(k) for k in ("id", "tipo", "de", "a", "ts", "motivo")}
                est["eventos_aplicados"].append(ev["id"])
                aplicados.add(ev["id"])
        self._podar_aplicados(est, eventos)
        return est

    @staticmethod
    def _podar_aplicados(est, eventos):
        """F4-02 (A2-S-015): eventos_aplicados se queda en los MAX_EVENTOS_APLICADOS ids más recientes. Lo que sale pasa
        a una marca de agua (eventos_marca_ts: hora del evento podado más reciente): la recuperación no reaplica nada
        de antes de la marca, así que una transición antigua no puede volver a aplicarse."""
        lista = est["eventos_aplicados"]
        if len(lista) <= MAX_EVENTOS_APLICADOS:
            return
        ts_de = {e.get("id"): e.get("ts") for e in eventos if e.get("id")}
        fuera = lista[:-MAX_EVENTOS_APLICADOS]
        tss = [t for t in (ts_de.get(i) for i in fuera) if isinstance(t, (int, float))]
        if len(tss) < len(fuera):
            return                    # sin la hora de todos los podados no se puede fijar la marca con seguridad
        nueva = max(tss)
        quedan = lista[-MAX_EVENTOS_APLICADOS:]
        # Un evento que se queda pero es anterior a la marca seguiría fuera de la recuperación: no pasa nada, ya está
        # aplicado. Uno escrito después de la marca y sin aplicar se recupera.
        est["eventos_marca_ts"] = max(nueva, est.get("eventos_marca_ts") or nueva)
        est["eventos_aplicados"] = quedan
        est["eventos_podados"] = int(est.get("eventos_podados") or 0) + len(fuera)

    def guardar(self):
        if getattr(self, "solo_memoria", False):
            return
        os.makedirs(os.path.dirname(self.ruta) or ".", exist_ok=True)
        tmp = self.ruta + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(self.estado, fh, ensure_ascii=False, indent=1, default=str)
            fh.flush()
            os.fsync(fh.fileno())
        if os.path.exists(self.ruta):
            try:
                os.replace(self.ruta, self.ruta + ".bak")
            except OSError:
                pass
        os.replace(tmp, self.ruta)

    def _ya_aplicado(self, ev_id):
        """F4-02 (A2-S-015): el conjunto se rehace solo si la lista cambió por fuera (antes: set() en cada evento)."""
        lista = self.estado["eventos_aplicados"]
        cache = getattr(self, "_cache_aplicados", None)
        if cache is None or cache[0] is not lista or cache[1] != len(lista):
            cache = (lista, len(lista), set(lista))
            self._cache_aplicados = cache
        return ev_id in cache[2]

    def _evento(self, ev):
        """Añade un evento de auditoría si no existe ya (idempotente). Devuelve True si es nuevo."""
        if self._ya_aplicado(ev["id"]):
            return False
        if getattr(self, "solo_memoria", False):
            self._anotar_aplicado(ev["id"])
            self.estado.setdefault("_eventos_memoria", []).append(ev)
            return True
        os.makedirs(os.path.dirname(self.ruta_eventos), exist_ok=True)
        with open(self.ruta_eventos, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(ev, ensure_ascii=False, default=str) + "\n")
            fh.flush()
            os.fsync(fh.fileno())
        self._anotar_aplicado(ev["id"])
        return True

    def _anotar_aplicado(self, ev_id):
        self.estado["eventos_aplicados"].append(ev_id)
        cache = getattr(self, "_cache_aplicados", None)
        if cache is not None and cache[0] is self.estado["eventos_aplicados"]:
            cache[2].add(ev_id)
            self._cache_aplicados = (cache[0], len(cache[0]), cache[2])

    def _tomar_lock(self):
        if getattr(self, "solo_memoria", False):
            return True
        ahora = time.time()
        try:
            fd = os.open(self.ruta_lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode())
            os.close(fd)
            return True
        except FileExistsError:
            try:
                if ahora - os.path.getmtime(self.ruta_lock) > BLOQUEO_CADUCO_S:
                    os.remove(self.ruta_lock)
                    return self._tomar_lock()
            except OSError:
                pass
            return False

    def _soltar_lock(self):
        if getattr(self, "solo_memoria", False):
            return
        try:
            os.remove(self.ruta_lock)
        except OSError:
            pass

    # --- registro y versiones
    def registrar(self, participantes, ahora=None):
        """Alta idempotente de participantes y versionado inmutable. Devuelve las versiones nuevas."""
        ahora = self.reloj() if ahora is None else ahora
        caduca = float(self.lg.get("caducidad_dias", 365)) * 86400
        nuevas = []
        for p in participantes:
            reg = self.estado["participantes"].setdefault(p["id"], {
                "id": p["id"], "versiones": {}, "version_activa": None, "alta_ts": ahora})
            for k in ("nombre", "familia", "tipo_evaluacion", "clave_operativa", "filtro", "base", "referencia",
                      "promocionable", "motivo_no_promocionable", "n_variantes", "preregistro_externo"):
                reg[k] = p.get(k)
            reg["experimento"] = EXPERIMENTO
            huella = p.get("huella") or "desconocida"
            act = reg["versiones"].get(reg.get("version_activa") or "")
            if act and act.get("huella") == huella:
                continue
            n = len(reg["versiones"]) + 1
            vid = f"{p['id']}:v{n}"
            ev_id = _h({"tipo": "nueva_version", "p": p["id"], "huella": huella, "n": n})
            if act:
                act["cerrada_ts"] = ahora
                act["motivo_cierre"] = "cambió la huella material (código, parámetros, costes, universo...)"
            estado_ini = p.get("estado_inicial") or ee.SOMBRA
            reg["versiones"][vid] = {
                "version": vid, "n": n, "huella": huella, "hash_codigo": p.get("hash_codigo"),
                "hash_parametros": p.get("hash_parametros"), "inicio_ts": ahora, "caduca_ts": ahora + caduca,
                "cerrada_ts": None, "estado": estado_ini, "estado_desde": ahora, "nivel_desde": ahora,
                "motivo": "versión nueva: muestra cero" + (f" (sustituye a {act['version']})" if act else ""),
                "preregistro": {"id": f"liga:{vid}", "registrado_ts": ahora, "externo": p.get("preregistro_externo"),
                                "politica": lp.instantanea(self.cfg, p["familia"])},
                "pendiente_degradacion": None, "ultima_transicion": None, "etiqueta": None,
                "ultima_evaluacion": None}
            reg["version_activa"] = vid
            self._evento({"id": ev_id, "ts": ahora, "tipo": "nueva_version", "participante": p["id"], "version": vid,
                          "de": act["version"] if act else None, "a": estado_ini, "huella": huella,
                          "hash_codigo": p.get("hash_codigo"), "motivo": reg["versiones"][vid]["motivo"]})
            nuevas.append(vid)
        return nuevas

    def version_activa(self, pid):
        reg = self.estado["participantes"].get(pid) or {}
        return reg.get("version_activa")

    def estados_operativos(self):
        """{clave operativa del bot: nivel simulado}. Solo direccionales en vivo; el mayor nivel si hay varias
        participantes con la misma clave (la derivada por régimen solo cuenta si el filtro de régimen está activo)."""
        regimen = bool((((self.cfg.get("filtros_entrada") or {}).get("regimen_btc")) or {}).get("activo"))
        orden = {n: i for i, n in enumerate(lp.ORDEN_NIVELES)}
        out = {}
        for pid, reg in self.estado["participantes"].items():
            if reg.get("familia") != "direccional":
                continue
            clave = reg.get("clave_operativa")
            if not clave:
                continue
            if reg.get("filtro") == "regimen" and not regimen:
                continue
            v = (reg.get("versiones") or {}).get(reg.get("version_activa") or "") or {}
            nivel = v.get("estado")
            if nivel in ee.NIVELES_SIMULADOS and orden[nivel] >= orden.get(out.get(clave), -1):
                out[clave] = nivel
        return out

    # --- evaluación
    def evaluar(self, fuentes, ahora=None):
        """fuentes: {"registros": aprendizaje, "ops": ledger.operaciones, "eventos": ledger.leer, "agresiva":
        datos_agresiva, "carry": datos_carry, "discrepancia_global": str|None}. Devuelve el resumen de la pasada."""
        ahora = self.reloj() if ahora is None else ahora
        with self._mutex:
            if not self._tomar_lock():
                return {"ok": False, "motivo": "otra evaluación de la liga está en curso"}
            try:
                ult = self.estado.get("ultima_evaluacion_ts")
                ref = fuentes.get("reloj_mercado")
                if ref and abs(ahora - ref) > TOLERANCIA_MERCADO_S:
                    return {"ok": False, "motivo": f"la hora del sistema ({ahora:.0f}) no cuadra con la del mercado "
                                                   f"({ref:.0f}): no se evalúa ni se guarda nada"}
                if ult and ahora < ult - TOLERANCIA_RELOJ_S:
                    if not ref:
                        return {"ok": False, "motivo": f"reloj hacia atrás ({ahora:.0f} < {ult:.0f}): no se evalúa"}
                    # El mercado confirma la hora de ahora: la pasada anterior se hizo con el reloj adelantado.
                    self.estado["reloj_corregido"] = {"ts": ahora, "anterior": ult, "mercado": ref}
                    ult = None
                res = self._evaluar(fuentes, ahora)
                self.estado["ultima_evaluacion_ts"] = max(ahora, ult or 0)
                self.guardar()
                return res
            finally:
                self._soltar_lock()

    def _propuestas(self, fuentes, ahora):
        max_edad = self.lg.get("max_edad_datos_s", 900)
        ops = fuentes.get("ops") or {}
        props = []
        for r in fuentes.get("registros") or ():
            if r.get("tipo") not in ("sombra", "real"):
                continue
            p = lm.desde_sombra(r, ops.get(r.get("trade_id")) if r.get("tipo") == "real" else None, max_edad)
            if p["ts_entrada"] and p["ts_entrada"] > ahora + TOLERANCIA_RELOJ_S:
                continue                                  # del «futuro»: reloj o datos mal; no cuenta
            p["_selector"] = (r.get("liga") or {}).get("selector")
            p["_cartera"] = bool(r.get("cartera_funding"))
            props.append(p)
        precios = fuentes.get("precios")
        if precios is not None:
            monedas = precios.monedas()
            for p in props:
                if p.get("r_neto") is not None and p.get("cierre_ts"):
                    p["_ref_mercado"] = referencia_mercado_r(p, precios, monedas)
        return props

    def _muestra(self, reg, v, props, fuentes):
        """Propuestas de ESTA versión (y solo de ella) desde que entró en su nivel actual."""
        pid, filtro = reg["id"], reg.get("filtro")
        if reg["familia"] == "agresiva":
            ag = fuentes.get("agresiva") or {}
            vact = ag.get("version")
            out = []
            for e in ag.get("cerradas") or ():
                if e.get("_version") != vact:
                    continue
                pa = lm.desde_agresiva(e, "agresiva")
                if pa is None:
                    continue
                pa["version"] = v["version"]
                out.append(pa)
            desde = self._desde(reg, v, fuentes)
            return [p for p in out if (p.get("ts_entrada") or 0) >= desde]
        if reg.get("tipo_evaluacion") == "offline":
            if filtro == "cartera_funding":
                return [p for p in props if p["_cartera"]]
            if filtro == "exploracion_amplia":
                return [p for p in props if p["aceptada_por"].get("exploracion_amplia")]
            if filtro == "memoria":
                return []
            return [p for p in props if p["participante"] == pid]
        if reg["familia"] == "selector":
            iv = pid.rpartition("_")[2]
            return [p for p in props if (p.get("participante") or "").endswith("_" + iv) and p.get("_selector") ==
                    v["version"] and (p.get("ts_entrada") or 0) >= v["nivel_desde"]]
        base = reg.get("base") or pid
        breg = self.estado["participantes"].get(base) or {}
        if reg.get("base") and breg.get("tipo_evaluacion") == "offline":
            out = [p for p in props if p["participante"] == base]          # solo historia (sin versión conocida)
        else:
            bvid = breg.get("version_activa") if reg.get("base") else v["version"]
            out = [p for p in props if p["participante"] == base and p.get("version") == bvid
                   and (p.get("ts_entrada") or 0) >= v["nivel_desde"]]
        if filtro == "regimen":
            out = [p for p in out if p.get("regimen") is not None and (p.get("lado") == "L") == p["regimen"]]
        return out

    def _desde(self, reg, v, fuentes):
        """Inicio de la muestra que cuenta para la SIGUIENTE puerta. La agresiva en su etapa experimental cuenta su
        muestra forward desde que entró en vigor su versión de reglas actual (no desde el alta en la liga)."""
        if reg["familia"] == "agresiva" and v["estado"] == ee.SIMULADO_EXPERIMENTAL:
            return (fuentes.get("agresiva") or {}).get("version_desde") or v["nivel_desde"]
        return v["nivel_desde"]

    @staticmethod
    def _referencia(reg):
        """R de la referencia en la MISMA propuesta (emparejado). None = «no operar» (0 R)."""
        if reg.get("referencia") == "mercado":
            return lambda p: p.get("_ref_mercado")
        return None

    def _metricas(self, reg, v, muestra, fuentes, ahora):
        nc = self.lg.get("nivel_confianza", 0.90)
        if reg["familia"] == "selector" and reg.get("filtro") == "cerebro":
            pseudo = [dict(p, r_neto=(p["r_neto"] if p["aceptada_por"].get("cerebro") else 0.0), _todas=p["r_neto"])
                      for p in muestra if p.get("r_neto") is not None and p["aceptada_por"].get("cerebro") is not None
                      and not p["aceptada_por"].get("cerebro_abstencion")]
            m = lm.metricas(pseudo, ahora, nc, reg.get("n_variantes"), v["nivel_desde"], lambda p: p["_todas"])
            m["referencias"] = {"aceptar_todo": m["uplift_medio"], "rechazar_todo": m["r_neto_medio"]}
            m["_ids"] = [p["id"] for p in pseudo]
            return m
        m = lm.metricas(muestra, ahora, nc, reg.get("n_variantes"), self._desde(reg, v, fuentes), self._referencia(reg))
        if reg.get("referencia") == "base_sin_filtro":
            base = self.estado["participantes"].get(reg["base"]) or {}
            bv = (base.get("versiones") or {}).get(base.get("version_activa") or "") or {}
            props = self._ultimas_props
            todas = [p for p in props if p["participante"] == reg["base"] and p.get("version") == bv.get("version")
                     and (p.get("ts_entrada") or 0) >= v["nivel_desde"] and p.get("r_neto") is not None]
            ids = {p["id"] for p in muestra}
            # Emparejado sobre TODAS las señales de la base: política = R si pasa el filtro, 0 si no; referencia = R.
            difs = [(p["r_neto"] if p["id"] in ids else 0.0) - p["r_neto"] for p in todas]
            m["uplift_medio"] = round(sum(difs) / len(difs), 4) if difs else None
            m["ic_uplift"] = lm._ic(difs, [vd.dia_utc(p.get("ts_entrada")) for p in todas], nc)
            m["referencia_nota"] = "uplift frente a operar TODAS las señales de ruptura 4 h (mismos costes y salidas)"
        elif reg.get("referencia") == "mercado":
            con_ref = [p for p in muestra if p.get("r_neto") is not None and p.get("cierre_ts")
                       and p.get("_ref_mercado") is not None]
            m["n_con_referencia"] = len(con_ref)
            m["referencias"] = {"no_operar": m["r_neto_medio"], "mercado": m["uplift_medio"]}
            m["referencia_nota"] = ("uplift frente a operar el universo entero en el mismo lado y la misma ventana, en R "
                                    "y con los mismos costes (CP-A01); sin precios archivados, la propuesta no cuenta")
        if reg["familia"] == "agresiva":
            ag = fuentes.get("agresiva") or {}
            desde = self._desde(reg, v, fuentes)
            # A-03: emparejado sobre TODAS las señales de la regla base (ruptura_15m sin filtros): política = R si pasa
            # los filtros de la versión actual, 0 si no; referencia = R. Mismas velas, salidas y costes.
            refs = [x for x in ag.get("referencias") or () if x.get("_version") == ag.get("version") and x["t"] >= desde]
            difs = [(x["r"] if x["pasa"] else 0.0) - x["r"] for x in refs]
            m["uplift_medio"] = round(sum(difs) / len(difs), 4) if difs else None
            m["ic_uplift"] = lm._ic(difs, [vd.dia_utc(x["t"]) for x in refs], self.lg.get("nivel_confianza", 0.90))
            m["n_con_referencia"] = len(refs)
            m["referencia_nota"] = ("uplift frente a la regla base sin filtros (ruptura_15m en los dos lados y con "
                                    "cualquier stop), señal a señal, con las mismas velas, salidas y costes")
            curva = [x for x in (ag.get("curva") or []) if isinstance(x, (list, tuple)) and x and x[0] >= desde] \
                if isinstance(ag.get("curva"), list) else ag.get("curva")
            m["caida_max_pct"] = _caida_pct(curva or [])           # solo la curva de la versión actual
            m["historia"] = ag.get("historia")            # 723 operaciones negativas: visibles, nunca borradas
            m["version_reglas"] = ag.get("version")
            por_v = {}
            for e in ag.get("cerradas") or ():
                pa = lm.desde_agresiva(e, "agresiva")
                if pa and pa.get("r_neto") is not None:
                    por_v.setdefault(str(e.get("_version")), []).append(pa["r_neto"])
            m["forward_por_version"] = {k: {"n": len(x), "r_medio": round(sum(x) / len(x), 4)}
                                        for k, x in sorted(por_v.items())}
            m["muestras"] = "historia (backtest) · forward de todas las versiones · forward de la versión actual: " \
                            "se muestran por separado y solo la última cuenta para la puerta"
        deg = (((v.get("preregistro") or {}).get("politica") or {}).get("reglas") or {}).get("degradacion") or {}
        m["_ventana"] = ventana(muestra, int(deg.get("ventana_ops", 30)))
        m["_ids"] = [p["id"] for p in muestra if p.get("r_neto") is not None and p.get("cierre_ts")]
        return m

    @staticmethod
    def _de_la_principal(reg):
        """A-06: la conciliación de la cuenta PRINCIPAL solo afecta a lo que se mide u opera en ella (no a la agresiva
        ni al carry, que tienen su propia cuenta)."""
        return reg.get("familia") in ("direccional", "selector")

    def _extra(self, reg, v, m, fuentes, incid):
        disc = fuentes.get("discrepancia_global") if self._de_la_principal(reg) else None
        # H1: solo las incidencias desde que empezó la muestra de esta puerta (no las de versiones anteriores).
        inc = contar_incidencias(incid.get(reg.get("clave_operativa") or reg["id"]), self._desde(reg, v, fuentes))
        if inc.get("huerfanas"):
            disc = disc or f"{inc['huerfanas']} operación(es) huérfana(s) con contabilidad incompleta en la muestra"
        if m.get("_contaminadas"):
            disc = disc or f"sombras con fills en la cuenta principal: {m['_contaminadas'][:3]}"
        fam_pol = ((v.get("preregistro") or {}).get("politica") or {}).get("reglas")
        prom = bool(reg.get("promocionable")) and bool(fam_pol and fam_pol.get("promocionable"))
        motivo = reg.get("motivo_no_promocionable") or (fam_pol or {}).get("motivo") or \
            ("la familia no tiene política de promoción" if not fam_pol else None)
        return {"promocionable": prom, "motivo_no_promocionable": motivo, "discrepancia_contable": disc,
                "preregistro": bool(v.get("preregistro") and fam_pol)}

    def _transicionar(self, reg, v, destino, tipo, motivo, ahora, m=None, conds=None, evidencia=None):
        origen = v["estado"]
        ee.transicion_automatica(origen, destino)                  # la barrera: nunca testnet ni real
        pol = (v.get("preregistro") or {}).get("politica") or {}
        ev_id = _h({"p": reg["id"], "v": v["version"], "de": origen, "a": destino, "evidencia": evidencia,
                    "politica": pol.get("hash"), "tipo": tipo})
        ev = {"id": ev_id, "ts": ahora, "tipo": tipo, "participante": reg["id"], "version": v["version"],
              "de": origen, "a": destino, "motivo": motivo, "evaluacion_id": evidencia,
              "politica": {k: pol.get(k) for k in ("id", "version", "hash", "vigente_desde")},
              "hash_codigo": v.get("hash_codigo"),
              "metricas": {k: (m or {}).get(k) for k in ("n_cerradas", "dias_naturales", "n_efectivo", "r_neto_medio",
                                                         "ic_r_neto", "uplift_medio", "ic_uplift", "caida_max_r",
                                                         "top5_frac_beneficio", "costes_sobre_bruto", "dsr")},
              "condiciones": conds or []}
        if not self._evento(ev):
            return False
        v["estado"], v["estado_desde"], v["nivel_desde"], v["motivo"] = destino, ahora, ahora, motivo
        v["pendiente_degradacion"] = None
        v["ultima_transicion"] = {k: ev[k] for k in ("id", "tipo", "de", "a", "ts", "motivo")}
        if destino != ee.SIMULADO_APROBADO:
            v["etiqueta"] = None
        return True

    def _evaluar(self, fuentes, ahora):
        props = self._propuestas(fuentes, ahora)
        self._ultimas_props = props
        incid = incidencias_ledger(fuentes.get("ops"), fuentes.get("eventos"))
        self._contaminadas = set(contaminacion(fuentes.get("registros"), fuentes.get("ops")))
        autoprom = bool(self.lg.get("autopromocion")) and bool(self.lg.get("activa", True))
        enfr = float(self.lg.get("enfriamiento_dias", 7)) * 86400
        cambios = []
        for pid, reg in sorted(self.estado["participantes"].items()):
            v = (reg.get("versiones") or {}).get(reg.get("version_activa") or "")
            if not v:
                continue
            fam_pol = ((v.get("preregistro") or {}).get("politica") or {}).get("reglas") or {}
            if reg["familia"] == "carry":
                m, conds, dest_ok = self._evaluar_carry(reg, v, fuentes, ahora, fam_pol)
            else:
                muestra = self._muestra(reg, v, props, fuentes)
                m = self._metricas(reg, v, muestra, fuentes, ahora)
                # H1: solo contamina a esta versión una sombra de SU muestra con fills en la cuenta principal.
                m["_contaminadas"] = sorted(p["trade_id"] for p in muestra if p.get("tipo") == "hipotetica"
                                            and p.get("trade_id") in self._contaminadas)
                extra = self._extra(reg, v, m, fuentes, incid)
                # Las condiciones se calculan con la puerta NOMINAL de su familia (informan aunque no promocione);
                # pero solo hay «siguiente puerta» si de verdad puede promocionar (A-07).
                nominal = self._siguiente(reg, v, nominal=True)
                puerta = (fam_pol.get("puertas") or {}).get(nominal) if nominal else None
                conds = lm.condiciones(m, puerta, extra) if puerta else lm.condiciones(m, {}, extra)
                dest_ok = puerta is not None and self._siguiente(reg, v) is not None and lm.supera(conds)
            evid = _h({"ids": sorted(str(x) for x in (m.get("_ids") or [])), "n": m.get("n_cerradas"),
                       "r": m.get("r_neto_medio"), "desde": v["nivel_desde"]})
            sig = self._siguiente(reg, v)
            v["ultima_evaluacion"] = {"ts": ahora, "id": evid, "metricas": {k: x for k, x in m.items()
                                                                         if not k.startswith("_")},
                                      "condiciones": conds, "siguiente": sig,
                                      "faltan": lm.resumen_falta(conds) if sig else [],
                                      "sin_puerta": None if sig else self._sin_puerta(reg, v)}
            hecho = self._decidir(reg, v, m, conds, dest_ok, fuentes, incid, ahora, autoprom, enfr, evid, fam_pol)
            if hecho:
                cambios.append(hecho)
        return {"ok": True, "ts": ahora, "cambios": cambios, "n_participantes": len(self.estado["participantes"])}

    def _siguiente(self, reg, v, nominal=False):
        """Siguiente puerta. nominal=True: la de su familia aunque no pueda promocionar (para informar). Si no, None
        cuando la participante o su familia no son promocionables o no hay puerta para ese nivel (A-07)."""
        e = v["estado"]
        if reg["familia"] in ("agresiva", "carry"):
            sig = ee.SIMULADO_CONFIRMATORIO if e == ee.SIMULADO_EXPERIMENTAL else None
        else:
            sig = {ee.SOMBRA: ee.SIMULADO_PROBATORIO, ee.SIMULADO_PROBATORIO: ee.SIMULADO_CONFIRMATORIO,
                   ee.SIMULADO_CONFIRMATORIO: ee.SIMULADO_APROBADO, ee.SIMULADO_APROBADO: ee.SIMULADO_APROBADO}.get(e)
        if nominal or sig is None:
            return sig
        fam = ((v.get("preregistro") or {}).get("politica") or {}).get("reglas") or {}
        if not reg.get("promocionable") or not fam.get("promocionable") or not (fam.get("puertas") or {}).get(sig):
            return None
        return sig

    def _sin_puerta(self, reg, v):
        fam = ((v.get("preregistro") or {}).get("politica") or {}).get("reglas") or {}
        return reg.get("motivo_no_promocionable") or fam.get("motivo") or (
            "su familia no tiene puerta para este nivel" if fam.get("promocionable") else
            "la política no permite promocionarla")

    def _integridad(self, reg, v, m, fuentes, incid):
        """Fallos que BLOQUEAN de inmediato (sin histéresis)."""
        motivos = []
        if m.get("lookahead"):
            motivos.append("lookahead: una propuesta usa información posterior a la señal")
        if fuentes.get("discrepancia_global") and self._de_la_principal(reg):
            motivos.append(f"fallo contable: {fuentes['discrepancia_global']}")
        if m.get("_contaminadas"):
            motivos.append("una sombra aparece con fills en la cuenta principal (contaminación)")
        # H1: incidencias desde que la versión entró en su nivel actual.
        inc = contar_incidencias(incid.get(reg.get("clave_operativa") or ""), v.get("nivel_desde"))
        if v["estado"] in ee.NIVELES_SIMULADOS:
            if inc.get("stop_error"):
                motivos.append(f"{inc['stop_error']} error(es) de stop")
            if inc.get("huerfanas"):
                motivos.append(f"{inc['huerfanas']} posición(es) huérfana(s)")
            fam = ((v.get("preregistro") or {}).get("politica") or {}).get("reglas") or {}
            lim = (fam.get("degradacion") or {}).get("fallos_ejecucion_max", 3)
            if inc.get("fallos_ejecucion", 0) >= lim:
                motivos.append(f"{inc['fallos_ejecucion']} fallos de ejecución simulada")
            # A-05: lo que no se puede atribuir a ninguna estrategia bloquea TODOS los niveles (cerrado por defecto).
            sd = contar_incidencias(incid.get(SIN_DUENO), v.get("nivel_desde"))
            if sd.get("huerfanas") or sd.get("stop_error"):
                motivos.append(f"incidencia sin estrategia en el ledger ({sd['huerfanas']} huérfana(s), "
                               f"{sd['stop_error']} error(es) de stop): se revisa antes de seguir")
        if not (v.get("preregistro") or {}).get("politica"):
            motivos.append("falta el prerregistro de la versión")
        return motivos

    def _decidir(self, reg, v, m, conds, dest_ok, fuentes, incid, ahora, autoprom, enfr, evid, fam_pol):
        e = v["estado"]
        if e == ee.RECHAZADO:
            return None
        integ = self._integridad(reg, v, m, fuentes, incid) if e != ee.CADUCADA else []
        if integ:
            if e != ee.BLOQUEADA and ee.BLOQUEADA in ee.TRANSICIONES_AUTOMATICAS.get(e, ()):
                if self._transicionar(reg, v, ee.BLOQUEADA, "bloqueo", "; ".join(integ), ahora, m, conds, evid):
                    return {"participante": reg["id"], "de": e, "a": ee.BLOQUEADA}
            return None
        if not autoprom:
            return None
        en_enfriamiento = bool(v.get("ultima_transicion")) and ahora - v["estado_desde"] < enfr
        if e == ee.CADUCADA:
            # A-01: la caducidad ya no es para siempre. Tras el enfriamiento, la versión vuelve a SOMBRA con muestra
            # nueva y otra fecha de caducidad (las cifras anteriores quedan en su evento).
            if not en_enfriamiento and self._transicionar(reg, v, ee.SOMBRA, "renovacion", "versión caducada: vuelve "
                                                          "a medirse desde cero con otra fecha de caducidad", ahora, m,
                                                          conds, evid):
                v["caduca_ts"] = ahora + float(self.lg.get("caducidad_dias", 365)) * 86400
                v["caducidad_vista_ts"] = None
                return {"participante": reg["id"], "de": e, "a": ee.SOMBRA}
            return None
        if e == ee.BLOQUEADA:
            if not en_enfriamiento:
                destino = ee.SIMULADO_EXPERIMENTAL if reg["familia"] in ("agresiva", "carry") else ee.SOMBRA
                if self._transicionar(reg, v, destino, "desbloqueo", "causas resueltas tras el enfriamiento; la "
                                      "muestra vuelve a empezar", ahora, m, conds, evid):
                    return {"participante": reg["id"], "de": e, "a": destino}
            return None
        if ahora >= v.get("caduca_ts", float("inf")) and ee.CADUCADA in ee.TRANSICIONES_AUTOMATICAS.get(e, ()):
            # A-01: una sola pasada con el reloj adelantado no basta: la caducidad tiene que verse dos veces, separadas
            # al menos CONFIRMAR_CADUCIDAD_S.
            vista = v.get("caducidad_vista_ts")
            if vista is None:
                v["caducidad_vista_ts"] = ahora
            elif ahora - vista >= CONFIRMAR_CADUCIDAD_S and self._transicionar(
                    reg, v, ee.CADUCADA, "caducidad", "la versión superó su fecha de caducidad", ahora, m, conds, evid):
                return {"participante": reg["id"], "de": e, "a": ee.CADUCADA}
            return None
        v["caducidad_vista_ts"] = None
        # Degradación estadística (niveles que operan o etiqueta confirmatoria): ventana fija, mínimo, histéresis.
        if e in ee.NIVELES_SIMULADOS or (e == ee.SIMULADO_CONFIRMATORIO and reg["familia"] in ("agresiva", "carry")):
            motivo = self._motivo_degradar(reg, v, m, fam_pol, ahora)
            if motivo:
                pend = v.get("pendiente_degradacion") or {"n": 0, "ultima_ts": None, "primera_ts": ahora}
                deg = fam_pol.get("degradacion") or {}
                sep = float(deg.get("separacion_h", 20)) * 3600
                if pend["ultima_ts"] is None or ahora - pend["ultima_ts"] >= sep:
                    pend = {"n": pend["n"] + 1, "ultima_ts": ahora, "primera_ts": pend["primera_ts"], "motivo": motivo}
                v["pendiente_degradacion"] = pend
                grave = motivo.startswith("GRAVE")
                if grave or (pend["n"] >= int(deg.get("confirmaciones", 2)) and not en_enfriamiento):
                    destino = self._destino_degradar(reg, e, grave)
                    if self._transicionar(reg, v, destino, "degradacion", motivo, ahora, m, conds, evid):
                        return {"participante": reg["id"], "de": e, "a": destino}
                return None
            v["pendiente_degradacion"] = None               # se recuperó: la cuenta vuelve a cero (histéresis)
        if en_enfriamiento:
            return None                                    # tras cualquier transición, nada estadístico en N días
        sig = self._siguiente(reg, v)
        if dest_ok and sig:
            if e == ee.SIMULADO_APROBADO:
                if v.get("etiqueta") != ee.ETIQUETA_CANDIDATA_TESTNET:
                    v["etiqueta"] = ee.ETIQUETA_CANDIDATA_TESTNET   # informativa: NO inicia testnet
                    self._evento({"id": _h({"etq": v["version"], "e": evid}), "ts": ahora, "tipo": "etiqueta",
                                  "participante": reg["id"], "version": v["version"], "de": e, "a": e,
                                  "motivo": "CANDIDATA_TESTNET (solo informa: testnet exige decisión de Roberto)"})
                return None
            if self._transicionar(reg, v, sig, "promocion", "superó todas las condiciones obligatorias de la puerta",
                                  ahora, m, conds, evid):
                return {"participante": reg["id"], "de": e, "a": sig}
            return None
        rech = fam_pol.get("rechazo") or {}
        ic = m.get("ic_r_neto")
        if e == ee.SOMBRA and rech and m.get("n_cerradas", 0) >= rech.get("min_ops", 10 ** 9) and ic \
                and ic[1] < rech.get("ic_superior_max", 0.0):
            if self._transicionar(reg, v, ee.RECHAZADO, "rechazo", f"IC entero por debajo de 0 con "
                                  f"{m['n_cerradas']} operaciones", ahora, m, conds, evid):
                return {"participante": reg["id"], "de": e, "a": ee.RECHAZADO}
        return None

    def _motivo_degradar(self, reg, v, m, fam_pol, ahora):
        deg = fam_pol.get("degradacion") or {}
        if reg["familia"] == "carry":
            if (m.get("desequilibrios") or 0) > deg.get("desequilibrios_max", 0):
                return "GRAVE: desequilibrio entre patas del carry"
            return None
        if m.get("caida_max_r") is not None and deg.get("caida_max_r") is not None and \
                m["caida_max_r"] >= deg["caida_max_r"]:
            return f"GRAVE: caída máxima {m['caida_max_r']} R ≥ {deg['caida_max_r']} R"
        cs = m.get("costes_sobre_bruto")
        # «Los costes eliminan el beneficio»: había beneficio BRUTO y los costes se lo comen. Si ya se pierde antes de
        # costes, no es un problema de costes (lo recoge el R medio de la ventana).
        if deg.get("costes_max_frac_bruto") is not None and (m.get("beneficio_bruto_r") or 0) > 0 and \
                m["n_cerradas"] >= deg.get("min_ops", 20) and cs is not None and cs >= deg["costes_max_frac_bruto"]:
            return "GRAVE: los costes eliminan el beneficio"
        ventana = (m.get("_ventana") or [])
        if len(ventana) < deg.get("min_ops", 20):
            return None
        rmed = sum(ventana) / len(ventana)
        if rmed < deg.get("r_neto_medio_min", 0.0):
            return f"R medio de las últimas {len(ventana)} = {rmed:+.3f} R < {deg.get('r_neto_medio_min', 0.0):+.2f} R"
        t5 = m.get("top5_frac_beneficio")
        if t5 is not None and deg.get("top5_max_frac") is not None and t5 > deg["top5_max_frac"]:
            return f"concentración: las 5 mejores explican {t5:.0%} del beneficio"
        u = m.get("uplift_medio")
        if deg.get("uplift_min") is not None and u is not None and u < deg["uplift_min"]:
            return f"perdió el uplift mínimo ({u:+.3f} R)"
        return None

    def _destino_degradar(self, reg, e, grave):
        if reg["familia"] in ("agresiva", "carry"):
            return ee.SIMULADO_EXPERIMENTAL
        if grave:
            return ee.SOMBRA
        return {ee.SIMULADO_APROBADO: ee.SIMULADO_CONFIRMATORIO, ee.SIMULADO_CONFIRMATORIO: ee.SIMULADO_PROBATORIO,
                ee.SIMULADO_PROBATORIO: ee.SOMBRA}[e]

    def _evaluar_carry(self, reg, v, fuentes, ahora, fam_pol):
        import datetime as _dt
        c = fuentes.get("carry") or {}
        cer = [x for x in c.get("cerradas") or () if x.get("huella") and x.get("huella") == v.get("huella")
               and (x.get("ts") or 0) >= v["nivel_desde"]]
        ts = sorted(float(x["ts"]) for x in cer if x.get("ts"))
        fechas = {_dt.datetime.fromtimestamp(t, _dt.timezone.utc).date() for t in ts}
        dias = (ts[-1] - ts[0]) / 86400 if len(ts) > 1 else 0.0
        pnl = sum(float(x.get("pnl_neto_usd") or 0) for x in cer)
        fund = sum(float(x.get("funding_cobrado_usd") or 0) for x in cer)
        com = sum(float(x.get("comisiones_usd") or 0) for x in cer)
        prev = sum(float(x.get("funding_previsto_usd") or 0) for x in cer)
        deseq = len(c.get("congeladas") or {})
        desnuda = sum(float(x or 0) for x in (c.get("exposicion_desnuda") or {}).values())
        adverso = sum(float(x.get("pnl_neto_usd") or 0) - float(x.get("comisiones_usd") or 0) for x in cer)
        m = {"n_cerradas": len(cer), "fechas_distintas": len(fechas), "dias_observacion": round(dias, 1),
             "pnl_neto_usd": round(pnl, 4), "funding_realizado_usd": round(fund, 4),
             "funding_previsto_usd": round(prev, 4) if prev else None, "comisiones_usd": round(com, 4),
             "resultado_adverso_usd": round(adverso, 4), "desequilibrios": deseq,
             "exposicion_desnuda_usd": round(desnuda, 4), "horas_medias": round(sum(float(x.get("horas") or 0)
                                                                                    for x in cer) / len(cer), 2)
             if cer else None, "oportunidades": len(c.get("oportunidades") or []),
             "rechazos": c.get("descartadas"), "radar": len(c.get("radar") or []), "_ids": [x.get("ts") for x in cer]}
        p = (fam_pol.get("puertas") or {}).get(ee.SIMULADO_CONFIRMATORIO) or {}
        frac = (fund / prev) if prev else None
        conds = [
            lm._cond("ciclos", f"≥ {p.get('min_ciclos')} ciclos cerrados", True, p.get("min_ciclos"), len(cer),
                     len(cer) >= p.get("min_ciclos", 10 ** 9), max(0, p.get("min_ciclos", 0) - len(cer))),
            lm._cond("fechas", f"≥ {p.get('min_fechas_distintas')} días distintos con cierres", True,
                     p.get("min_fechas_distintas"), len(fechas), len(fechas) >= p.get("min_fechas_distintas", 10 ** 9)),
            lm._cond("dias", f"≥ {p.get('min_dias_observacion')} días de observación", True,
                     p.get("min_dias_observacion"), round(dias, 1), dias >= p.get("min_dias_observacion", 10 ** 9)),
            lm._cond("neto", f"resultado neto > {p.get('pnl_neto_min_usd', 0)} $", True, p.get("pnl_neto_min_usd"),
                     round(pnl, 4), pnl > p.get("pnl_neto_min_usd", 0)),
            lm._cond("adverso", "positivo también en el escenario adverso (comisiones dobles)", True, True,
                     round(adverso, 4), adverso > 0 if p.get("adverso_positivo") else True),
            lm._cond("desequilibrios", "sin desequilibrios entre patas", True, p.get("desequilibrios_max", 0), deseq,
                     deseq <= p.get("desequilibrios_max", 0)),
            lm._cond("funding", f"funding realizado ≥ {int(p.get('funding_realizado_min_frac', 0) * 100)} % del "
                     "previsto", True, p.get("funding_realizado_min_frac"), round(frac, 3) if frac is not None else
                     "sin previsión registrada", frac is not None and frac >= p.get("funding_realizado_min_frac", 0)),
            lm._cond("prerregistro", "versión con prerregistro", True, True, bool(fam_pol), bool(fam_pol)),
        ]
        ok = bool(p) and v["estado"] == ee.SIMULADO_EXPERIMENTAL and lm.supera(conds)
        return m, conds, ok

    # --- informe para el panel / veredicto
    def tabla(self, ahora=None):
        ahora = self.reloj() if ahora is None else ahora
        filas = []
        for pid, reg in self.estado["participantes"].items():
            v = (reg.get("versiones") or {}).get(reg.get("version_activa") or "") or {}
            ue = v.get("ultima_evaluacion") or {}
            m = ue.get("metricas") or {}
            conds = ue.get("condiciones") or []
            filas.append({
                "id": pid, "nombre": reg.get("nombre"), "familia": reg.get("familia"),
                "version": v.get("version"), "estado": v.get("estado"), "etiqueta": v.get("etiqueta"),
                "cuenta": {"agresiva": "agresiva (independiente)", "carry": "carry (propia)"}.get(
                    reg.get("familia"), "principal (simulada)" if v.get("estado") in ee.NIVELES_SIMULADOS
                    else "ninguna (sombra)"),
                "tipo_evaluacion": reg.get("tipo_evaluacion"), "metricas": m,
                "criterios_superados": [c["condicion"] for c in conds if c["cumple"] and c["obligatoria"]],
                "criterios_pendientes": ue.get("faltan") or [], "condiciones": conds,
                "siguiente": ue.get("siguiente"), "sin_puerta": ue.get("sin_puerta"), "caduca_ts": v.get("caduca_ts"),
                "hash": (v.get("huella") or "")[:8], "ultima_transicion": v.get("ultima_transicion"),
                "motivo": v.get("motivo"), "pendiente_degradacion": v.get("pendiente_degradacion"),
                "promocionable": reg.get("promocionable"), "motivo_no_promocionable": reg.get("motivo_no_promocionable"),
                "versiones_anteriores": [{"version": x["version"], "estado": x["estado"], "cerrada_ts": x.get("cerrada_ts"),
                                          "n": ((x.get("ultima_evaluacion") or {}).get("metricas") or {}).get("n_cerradas")}
                                         for k, x in sorted((reg.get("versiones") or {}).items()) if k != v.get("version")],
            })
        # Orden: estado (más avanzado primero) y R medio neto, pero el ranking NO promueve nada (solo las puertas).
        peso = {ee.SIMULADO_APROBADO: 0, ee.SIMULADO_CONFIRMATORIO: 1, ee.SIMULADO_PROBATORIO: 2,
                ee.SIMULADO_EXPERIMENTAL: 3, ee.SOMBRA: 4, ee.BLOQUEADA: 5, ee.CADUCADA: 6, ee.RECHAZADO: 7}
        def r_de(f):
            r = (f["metricas"] or {}).get("r_neto_medio")
            return r if isinstance(r, (int, float)) else -99.0          # A-08: un R de 0,0 no es «sin dato»
        filas.sort(key=lambda f: (peso.get(f["estado"], 9), -r_de(f)))
        for i, f in enumerate(filas, 1):
            f["puesto"] = i
        return {"ts": ahora, "filas": filas, "eventos": leer_jsonl(self.ruta_eventos)[-50:],
                "politica": {"id": lp.politica_de(self.cfg).get("id"), "version": lp.politica_de(self.cfg).get("version"),
                             "hash": lp.hash_politica(lp.politica_de(self.cfg))},
                "autopromocion": bool(self.lg.get("autopromocion")),
                "nota": "ordenar no es promocionar: solo las puertas promocionan, y nunca a testnet ni a real"}


def _caida_pct(curva):
    """Caída máxima (%) de una curva de valor {"agresiva": [[ts, valor], ...]} o lista de valores."""
    serie = curva.get("agresiva") if isinstance(curva, dict) else curva
    vals = [float(x[1] if isinstance(x, (list, tuple)) else (x.get("valor") if isinstance(x, dict) else x))
            for x in (serie or []) if x is not None]
    pico, peor = None, 0.0
    for x in vals:
        pico = x if pico is None else max(pico, x)
        if pico:
            peor = max(peor, (pico - x) / pico * 100)
    return round(peor, 2) if vals else None


def tabla_guardada(raiz=AQUI, cfg=None, ahora=None):
    """La tabla tal y como la dejó la última evaluación del bot (liga_estado.json). Solo lee: para el panel."""
    lig = Liga.__new__(Liga)
    lig.solo_memoria = True
    lig.raiz, lig.cfg, lig.reloj = raiz, cfg or {}, time.time
    lig.ruta = os.path.join(raiz, "liga_estado.json")
    lig.ruta_eventos = os.path.join(raiz, "registro", "liga_eventos.jsonl")
    lig.ruta_lock = os.path.join(raiz, "liga.lock")
    lig._mutex = threading.Lock()
    lig.estado = leer_json(lig.ruta, None) or {"participantes": {}, "eventos_aplicados": []}
    t = lig.tabla(ahora)
    t["ultima_evaluacion_ts"] = lig.estado.get("ultima_evaluacion_ts")
    return t


def ventana(muestra, n):
    cer = sorted((p for p in muestra if p.get("r_neto") is not None and p.get("cierre_ts")),
                 key=lambda p: p["cierre_ts"])
    return [p["r_neto"] for p in cer[-n:]]


# ------------------------------------------------------------------ CLI offline (reconstrucción determinista)
def fuentes_desde_disco(raiz=AQUI):
    from ledger import Ledger
    regs = registros_completos((leer_json(os.path.join(raiz, "aprendizaje.json"), {}) or {}).get("registros") or [],
                               os.path.join(raiz, "aprendizaje.json"))
    try:
        lg = Ledger(os.path.join(raiz, "registro"))
        eventos, _ = lg.leer()
        ops, _ = lg.operaciones()
    except Exception:  # noqa: BLE001
        eventos, ops = [], {}
    return {"registros": regs, "ops": ops, "eventos": eventos, "agresiva": datos_agresiva(raiz),
            "carry": datos_carry(raiz), "discrepancia_global": None,
            "precios": PreciosArchivo(os.path.join(raiz, "datos_archivo"))}


def informe_offline(raiz=AQUI, cfg=None, ahora=None, fuentes=None, autopromocion=False):
    """Reconstruye métricas y condiciones SIN escribir nada (copia en memoria del estado guardado). Con los mismos
    datos da el mismo resultado. autopromocion=False: solo dice qué pasaría, no simula transiciones."""
    cfg = copy.deepcopy(cfg or {})
    cfg.setdefault("liga", copy.deepcopy(lp.DEFECTO))
    cfg["liga"]["autopromocion"] = bool(autopromocion)
    ahora = ahora if ahora is not None else time.time()
    lig = Liga.__new__(Liga)
    lig.solo_memoria = True
    lig.raiz, lig.cfg, lig.reloj = raiz, cfg, (lambda: ahora)
    lig.ruta = os.path.join(raiz, "liga_estado.json")
    lig.ruta_eventos = os.path.join(raiz, "registro", "liga_eventos.jsonl")
    lig.ruta_lock = os.path.join(raiz, "liga.lock")
    lig._mutex = threading.Lock()
    lig.estado = copy.deepcopy(leer_json(lig.ruta, None) or {"participantes": {}, "eventos_aplicados": []})
    lig.estado.setdefault("eventos_aplicados", [])
    lig.estado.setdefault("participantes", {})
    fuentes = fuentes if fuentes is not None else fuentes_desde_disco(raiz)
    if not lig.estado["participantes"]:
        vistas = {r.get("modulo") for r in fuentes.get("registros") or () if r.get("modulo")}
        lig.registrar(catalogo(cfg, {}, vistas, carpeta=raiz), ahora)
    lig._evaluar(fuentes, ahora)
    return lig.tabla(ahora)


def main(argv=None):
    import sys
    import manual
    cfg = manual.cargar(os.path.join(AQUI, "config.json"))
    t = informe_offline(AQUI, cfg)
    for f in t["filas"]:
        m = f["metricas"] or {}
        print(f"{f['puesto']:>2}. {f['estado']:<22} {f['id']:<22} v={f['version']} n={m.get('n_cerradas')} "
              f"R={m.get('r_neto_medio')} faltan={len(f['criterios_pendientes'])}")
    print(t["nota"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
