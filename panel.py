"""
Panel web del bot.   Uso:  python panel.py   ->  abre http://localhost:8080

Pestañas: Resumen (modo, cuenta, riesgo, posiciones del bot y externas, alertas) · Operaciones (registro
versionado del ledger con filtros, paginación, CSV y detalle de cada operación) · Aprendizaje · Estrategias
(etapa de promoción) · Ballenas · Observabilidad (SOLO salud del sistema: componentes, incidentes y registros
técnicos; nada de saldo ni operaciones) · Configuración. Cada indicador tiene un botón ⓘ con su explicación
(glosario central en /api/glosario).

Funciona aparte del bot: solo LEE los archivos que el bot escribe. Los comandos se dejan en
comandos_panel.json y el bot los ejecuta (y deja el resultado en comandos_resultado.json).

Seguridad:
  - Por defecto escucha solo en este equipo (127.0.0.1). Fuera de él exige PANEL_PASSWORD (Basic).
  - Las acciones (POST) exigen: token del panel en la cabecera X-Panel-Token (va dentro de la página),
    mismo origen (cabecera Origin), JSON de menos de 4 KB y un máximo de 10 por minuto.
  - Visto desde fuera (otra IP o a través de un túnel), el panel es de SOLO LECTURA salvo que
    panel.comandos_remotos sea true.
  - Solo comandos de una lista cerrada. Cerrar posiciones exige confirmación escrita y el alcance exacto;
    nunca toca posiciones externas. En SHADOW no hay órdenes: el cierre se rechaza con un error explícito.
  - Ningún botón ni endpoint puede saltarse las comprobaciones del modo real ni convertir shadow en real.
  - Sin CORS. Las respuestas ocultan secretos.
"""

import base64
import csv
import hmac
import io
import json
import os
import re
import secrets
import sys
import threading
import time
from collections import defaultdict, deque
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from compat import consola_utf8, reemplazar
from compat import leer_json as compat_leer_json
import config_panel
from configuracion import enmascarar_direccion, sin_secretos
from feed import TIPOS as TIPOS_FEED
from feed import LectorFeed, filtro_desde_parametros
from ledger import VIAS, Ledger, estadistica_cerradas, resumen_cuenta, seleccion_cuenta, sumable_al_principal
from observabilidad import COMPONENTES, leer_logs_estructurados, ocultar_secretos
import parada_experimental
import veredicto

AQUI = os.path.dirname(os.path.abspath(__file__))
MAX_CUERPO = 4096
MAX_CUERPO_CONFIG = 16384
MAX_POST_MINUTO = 10
COMANDOS = ("/pausa", "/reanudar", "/cerrarbot", "/stopmanual", "/tpmanual", "/aplicarconfig", "/laboratorio", "/investigacion",
            "/revisarparada")
# Arreglos del Taller (18/11/2026): reinicio ordenado y lanzar laboratorio o investigación. Solo desde ESTE equipo (nunca
# por el túnel, ni con clave): no tocan dinero, límites ni modo, pero son acciones y no deben estar al alcance de fuera.
# F1-02 (A3-U-025): también dar por revisada la parada experimental, con la confirmación escrita.
COMANDOS_TALLER = ("/aplicarconfig", "/laboratorio", "/investigacion", "/revisarparada")
CONFIRMACION_CIERRE = "CERRAR-BOT"
ANTIGUEDAD_MAX_DATOS = 600          # s: más viejo que esto -> «sin señales». F5-01 (A3-U-004): antes 120, y el panel
                                    # no podía decir nunca «retrasado» (de 120 a 600 s); ahora el cliente lo distingue.


def ruta(nombre):
    return os.path.join(AQUI, nombre)


# ================================================================ frontend nuevo (panel_web/, sin compilar)
# El panel son archivos estáticos (HTML + módulos JS + CSS) en panel_web/. P09-T02: el panel clásico (panel.html,
# /clasico) está retirado; sigue en la historia de git. Solo se sirven estos tipos, desde esa carpeta, con nombres sencillos (sin '..').
DIR_WEB = "panel_web"
TIPOS_WEB = {".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".svg": "image/svg+xml"}
# /assets/v-<versión>/...: la página pide los assets con la versión de los archivos en la ruta, así ninguna caché
# (navegador del móvil, Cloudflare) puede servir un JS viejo tras un cambio; los imports relativos la heredan.
RE_ASSET = re.compile(r"^/assets/(?:v-[0-9a-f]{1,16}/)?((?:[a-z0-9_-]+/)*[a-z0-9_.-]+\.(?:js|css|svg))$")


def version_web():
    """Huella corta de los assets del panel (nombres, tamaños y fechas): cambia en cuanto se toca un archivo."""
    import hashlib
    hs = hashlib.sha1()
    for raiz, _, nombres in sorted(os.walk(os.path.join(AQUI, DIR_WEB, "assets"))):
        for n in sorted(nombres):
            st = os.stat(os.path.join(raiz, n))
            hs.update(f"{os.path.relpath(os.path.join(raiz, n), AQUI)}:{st.st_size}:{st.st_mtime_ns};".encode())
    return hs.hexdigest()[:12]
# El panel nuevo no usa scripts ni estilos en línea: su política es más estricta que la del antiguo.
CSP_WEB = ("default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; "
           "frame-ancestors 'none'; base-uri 'none'; form-action 'none'; object-src 'none'")


def asset_web(ruta_url):
    """(ruta en disco, tipo MIME) de un asset permitido de panel_web/assets, o None. Nunca sale de esa carpeta."""
    m = RE_ASSET.match(ruta_url)
    if not m or ".." in m.group(1):
        return None
    base = os.path.realpath(os.path.join(AQUI, DIR_WEB, "assets"))
    destino = os.path.realpath(os.path.join(base, *m.group(1).split("/")))
    if not destino.startswith(base + os.sep) or not os.path.isfile(destino):
        return None
    return destino, TIPOS_WEB[os.path.splitext(destino)[1]]


def leer_json(nombre, defecto):
    """Suelta el archivo antes de interpretarlo (compat.leer_json): así el bot puede reemplazarlo en Windows."""
    try:
        return compat_leer_json(ruta(nombre))
    except (OSError, ValueError):  # no existe o se está escribiendo justo ahora
        return defecto


def limpio(obj):
    """Lo que sale del panel nunca lleva secretos ni direcciones completas (0x + 40 hex se enmascaran)."""
    from feed import _limpiar
    return _limpiar(json.loads(json.dumps(sin_secretos(obj), default=str, ensure_ascii=False)))


# ================================================================ glosario (ayuda ⓘ)
GLOSARIO = {
    "modo": ("Modo de funcionamiento",
             "SIMULADO: dinero ficticio con precios reales. SHADOW: solo observa y apunta lo que habría hecho; no puede "
             "enviar órdenes. REAL: dinero real en una subcuenta dedicada, con estrategias aprobadas por una persona."),
    "equity": ("Valor de la cuenta (equity)",
               "Saldo más el resultado de las posiciones abiertas. En real se limita al capital del piloto para "
               "calcular tamaños. La hora indica cuándo se leyó."),
    "riesgo_abierto": ("Riesgo abierto",
                       "Lo que se perdería, en % del valor de la cuenta, si saltaran a la vez todos los stops de las "
                       "posiciones del bot (incluye comisiones y un margen por deslizamiento)."),
    "exposicion_bruta": ("Exposición bruta", "Suma del tamaño en USD de todas las posiciones (bot y externas), sin "
                                              "importar el lado, en % del valor de la cuenta."),
    "exposicion_neta": ("Exposición neta", "Largos menos cortos, en % del valor de la cuenta. Cerca de 0 = cubierto."),
    "externa": ("Posición externa",
                "Posición o orden que el bot no puede atribuirse (no está en su registro). Se muestra y cuenta como "
                "riesgo, pero el bot NUNCA la cierra, ni le pone stop, ni cancela sus órdenes."),
    "stop_verificado": ("Stop verificado",
                        "El bot comprueba en cada ciclo que el stop existe en el exchange con el tamaño, el lado y el "
                        "precio correctos. Si no, alerta, bloquea entradas nuevas y lo repone."),
    "stop_mark": ("Stop y precio de marca",
                  "Los stops de Hyperliquid se activan con el precio de marca (mark) y se ejecutan a mercado: el "
                  "precio real de salida puede ser peor que el del stop (deslizamiento)."),
    "liquidacion": ("Precio de liquidación",
                    "Si el precio llega aquí, el exchange cierra la posición. El bot exige que esté bastante más lejos "
                    "que el stop (distancia mínima configurable)."),
    "r": ("R (unidades de riesgo)",
          "Resultado dividido por lo que se arriesgaba al entrar (distancia al stop inicial × tamaño). +1 R = se ganó "
          "lo mismo que se arriesgaba. R bruto: antes de comisiones y funding; R neto: después."),
    "pnl_neto": ("Resultado neto", "PnL de los fills (closedPnl) menos comisiones más/menos funding. Los depósitos, "
                                   "retiradas y transferencias NO cuentan como resultado."),
    "funding": ("Funding", "Pago horario entre largos y cortos. Solo se asigna a una operación cuando no hay ambigüedad; "
                           "si no, queda como 'sin asignar'."),
    "deslizamiento": ("Deslizamiento", "Diferencia entre el precio de referencia de la señal y el precio medio real de "
                                       "entrada, en %. Positivo = entrada peor de lo previsto."),
    "congelado": ("Mercado congelado",
                  "El bot no está seguro del estado de ese mercado (respuesta ambigua del exchange o la cuenta no cuadra "
                  "con el registro). No abre nada ahí hasta que la conciliación lo aclare."),
    "conciliacion": ("Conciliación", "Comparación en cada ciclo entre el registro del bot y lo que hay de verdad en la "
                                     "cuenta (posiciones, órdenes y stops)."),
    "bloqueos": ("Entradas bloqueadas", "Motivos por los que ahora mismo no se abren operaciones nuevas. Las abiertas "
                                        "siguen gestionándose y protegidas."),
    "limite_diario": ("Pérdida diaria / semanal / caída", "Límites duros en hora UTC. Al alcanzarlos se bloquean las "
                                                          "entradas hasta el día o semana siguiente."),
    "etapa": ("Etapa de promoción",
              "investigación → laboratorio → shadow → paper → apta para revisión → real habilitado. Solo una persona "
              "aprueba las dos últimas (promocion.py). Cualquier cambio de código, parámetros, costes o universo la "
              "invalida."),
    "huella": ("Huella", "Resumen de la definición exacta de la estrategia, de toda la configuración que decide o "
                         "arriesga (riesgo, órdenes, salidas, costes, universo, filtros, límites del piloto...) y del "
                         "código. Si cambia algo, la aprobación anterior deja de valer; si no se puede calcular, nada "
                         "está autorizado."),
    "feed": ("Señales en vivo",
             "Flujo persistente de eventos (registro/feed.jsonl): señales, decisiones con sus motivos, órdenes y su estado, "
             "protección, entradas, salidas y cierres, y lo observado del mercado y de las ballenas. Cada evento lleva su "
             "procedencia, hora del exchange (si existe), hora de recepción y de proceso y frescura. 'Inferido' = deducido, "
             "no confirmado: un cambio de posición de una ballena entre dos fotos NO es un fill, una operación pública grande "
             "NO revela la posición neta de nadie y una 'posible liquidación' es una inferencia por precio e interés abierto. "
             "Se actualiza por push (SSE) y, si no es posible, por sondeo cada 3 s; al reconectar continúa desde el último "
             "evento recibido, sin perder ni repetir. No es una fuente de predicciones."),
    "investigacion": ("Departamento de investigación",
                      "Cada noche el bot genera ideas nuevas combinando disparadores, filtros y salidas, y las somete al "
                      "laboratorio completo (validación fuera de muestra, holdout, comparación con azar y costes al doble). "
                      "Como probar muchas ideas hace que alguna salga bien por suerte, la t exigida sube con el total probado. "
                      "Las que pasan se siguen en vivo sin operar durante 30 operaciones; si fallan, al cementerio (no se "
                      "vuelven a probar); si aguantan, quedan pendientes de tu revisión. Nunca se activa nada solo."),
    "vigilancia": ("Vigilancia de estrategias",
                   "Cada hora, con las operaciones cerradas de los últimos 60 días (al menos 30), se calcula una cota "
                   "superior del R medio con bootstrap por bloques al 95 % corregido por las estrategias vigiladas. Si "
                   "incluso esa cota es negativa: tamaño ×0,5, se retira la autorización para real si la tenía y avisa. "
                   "Recupera poco a poco: ×0,5 al dejar de estar degradada, ×0,75 tras 7 días sana y normal tras otros 7. "
                   "Nunca por encima del tamaño autorizado; la autorización solo la devuelves tú."),
    "filtro_aprendizaje": ("Evaluación del filtro de aprendizaje",
                           "El bot apunta, para CADA señal, si el aprendizaje la habría aceptado o rechazado, y sigue su "
                           "resultado (operada o en papel). Si las aceptadas no salen claramente mejor que las rechazadas, "
                           "el filtro no aporta y conviene desactivarlo (aprendizaje.activo = false). Lo decides tú."),
    "laboratorio": ("Laboratorio", "Prueba con datos históricos usando walk-forward, holdout final, purga y embargo. "
                                   "Superarlo es evidencia, no permiso para operar con dinero real."),
    "shadow": ("Resultados shadow", "Lo que habría pasado según precios reales y costes SUPUESTOS. Son estimaciones "
                                    "modeladas, no ejecuciones."),
    "ballena_etiqueta": ("Observación / inferencia / validada",
                         "Observación: lo que una ballena tiene o ha movido. Inferencia: una puntuación calculada sobre "
                         "su historial. Validada: superó la prueba fuera de muestra del laboratorio. Ninguna es por sí "
                         "sola una recomendación."),
    "latido": ("Latido", "Última vez que el bucle principal completó un ciclo. Si es viejo, el bot puede estar parado o "
                         "bloqueado."),
    "estado_componente": ("Estados de un componente",
                          "correcto · degradado (funciona con problemas) · fallido · sin datos (aún no informó) · "
                          "desactualizado (su último dato es viejo) · desactivado (apagado en config)."),
    "incidente": ("Incidente", "Problema técnico agrupado: se cuenta cuántas veces se repite y desde cuándo. Puedes "
                               "marcarlo como reconocido; se resuelve solo cuando el componente vuelve a estar bien."),
    "traza": ("Traza", "Identificador de un ciclo del bot. Filtra los registros por traza para ver todo lo que pasó en "
                       "ese ciclo."),
    "ciclo_p95": ("Duración del ciclo", "Mediana y percentil 95 de lo que tarda un ciclo. Si crece mucho, el bot "
                                        "reacciona más tarde."),
    "contadores": ("Contadores", "429: respuestas 'demasiadas peticiones' de Hyperliquid. Esperas: pausas del limitador "
                                 "para no llegar a ese límite. Reconexiones del websocket. Errores de la API."),
}


# ================================================================ aprendizaje (igual que antes)
def resumen(lista):
    if not lista:
        return {"n": 0, "ganan": 0, "media": 0, "total": 0}
    n = len(lista)
    return {"n": n, "ganan": round(sum(1 for x in lista if x > 0) / n * 100),
            "media": round(sum(lista) / n, 3), "total": round(sum(lista), 2)}


_CACHE_FILTRO = {"firma": None, "datos": None}


def evaluacion_filtro(regs):
    """Veredicto sobre el filtro de aprendizaje (se recalcula solo si aprendizaje.json cambia)."""
    from aprendizaje import evaluar_filtro
    try:
        firma = os.path.getmtime(ruta("aprendizaje.json"))
    except OSError:
        firma = None
    if firma != _CACHE_FILTRO["firma"]:
        _CACHE_FILTRO.update(firma=firma, datos=evaluar_filtro(regs))
    return _CACHE_FILTRO["datos"]


def datos_aprendizaje():
    regs = [r for r in leer_json("aprendizaje.json", {"registros": []})["registros"] if r["tipo"] != "backtest"]
    lab = leer_json("aprendizaje_lab.json", {"registros": []})["registros"]
    cerrados = [r for r in regs + lab if r.get("resultado_r") is not None]
    por_tipo = {t: resumen([r["resultado_r"] for r in cerrados if r["tipo"] == t])
                for t in ("real", "sombra", "shadow", "backtest")}
    filtro = defaultdict(list)
    estrategia_todo = defaultdict(lambda: defaultdict(list))
    for r in cerrados:
        if r["tipo"] == "sombra":
            for m in r.get("motivos_descarte") or []:
                filtro[re.sub(r"\s+", " ", re.sub(r"[-+]?\d[\d.,]*(\s*%)?", "N", m.split(":")[0])).strip()[:60]].append(
                    r["resultado_r"])
        estrategia_todo[r.get("modulo") or "ballenas (versión antigua)"][r["tipo"]].append(r["resultado_r"])
    sombras = sorted([r for r in regs if r["tipo"] == "sombra"], key=lambda r: r["ts"], reverse=True)[:100]
    campos = ("id", "tipo", "moneda", "lado", "ts", "cierre_ts", "resultado_r", "cierre", "motivos_descarte", "modulo",
              "trade_id")
    return {"por_tipo": por_tipo, "por_filtro": {k: resumen(v) for k, v in filtro.items()},
            "evaluacion_filtro": evaluacion_filtro(regs),
            "por_estrategia": {k: {t: resumen(x) for t, x in v.items()} for k, v in estrategia_todo.items()},
            "descartes": [{k: r.get(k) for k in campos} for r in sombras],
            "nota": "real = ejecutadas por el bot (en simulado: ficticias) · sombra = descartadas, seguidas en papel · "
                    "shadow = intenciones del modo shadow (modeladas) · backtest = laboratorio"}


# ================================================================ ledger (operaciones)
class CacheLedger:
    """Reconstruye las operaciones solo cuando el ledger cambia."""

    def __init__(self):
        self.ledger = Ledger(ruta("registro"))
        self.firma, self.ops, self.problemas = None, {}, []
        self.bloqueo = threading.Lock()

    def obtener(self):
        try:
            st = os.stat(self.ledger.ruta)
            firma = (st.st_mtime, st.st_size)
        except OSError:
            firma = None
        with self.bloqueo:
            if firma != self.firma:
                self.ops, self.problemas = self.ledger.operaciones()
                self.firma = firma
            return self.ops, self.problemas


CACHE = CacheLedger()
COLUMNAS_CSV = ("trade_id", "origen", "estado", "moneda", "lado", "estrategia", "version", "abierta_ts", "cerrada_ts",
                "precio_medio_entrada", "precio_medio_salida", "tam", "comisiones", "funding_total", "pnl_bruto",
                "pnl_neto", "r_bruto", "r_neto", "riesgo_inicial_usd", "deslizamiento_entrada_pct", "causa_salida",
                "motivo")


def a_epoch(v):
    if v is None or isinstance(v, (int, float)):
        return v
    try:
        return datetime.fromisoformat(str(v).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


NO_EJECUTADAS = ("senal", "aprobada", "rechazada", "shadow", "shadow_cerrada")


def fila_operacion(op):
    f = {k: op.get(k) for k in COLUMNAS_CSV}
    f["abierta_ts"] = a_epoch(op.get("abierta_ts")) or a_epoch((op.get("eventos") or [{}])[0].get("ts"))
    f["cerrada_ts"] = a_epoch(op.get("cerrada_ts"))
    f["r_modelado"] = op.get("r_modelado")
    f["tam"] = op.get("tam_entrada") or op.get("tam")
    f["motivos_descarte"] = (op.get("decision") or {}).get("motivos") if op.get("estado") == "rechazada" else None
    if f["motivos_descarte"] is not None or op.get("estado") == "rechazada":     # F1-05 (A3-U-022): motivo corto en la lista
        grupo, frases = clasificar_descarte(f["motivos_descarte"])
        f["descarte"] = {"grupo": grupo, "motivos": frases}
    f["n_alertas"] = len(op.get("alertas") or [])
    f["comisiones_estimadas"] = op.get("comisiones_estimadas")
    plan = (op.get("decision") or {}).get("plan") or {}
    f["apalancamiento"] = plan.get("apalancamiento")
    pe, te = op.get("precio_medio_entrada"), op.get("tam_entrada")
    f["notional_entrada"] = pe * te if pe and te else None
    f["ampliada"] = bool(op.get("ampliacion") or op.get("fills_ampliacion"))
    f["via"] = op.get("via")
    # F1-06 (A3-U-008): el precio de la entrada ORIGINAL (la ampliación entra en otro momento y a otro precio).
    f["precio_entrada_original"] = op.get("precio_entrada_original")
    f["tam_entrada"], f["naturaleza"], f["cuenta"] = op.get("tam_entrada"), op.get("naturaleza"), op.get("cuenta")
    # F1-06 (A3-U-007): estado para la vista. Una posición con la entrada completada sigue ABIERTA; una «cerrada» sin
    # fills de entrada nunca se ejecutó (y no cuenta en los KPIs).
    est = op.get("estado")
    f["estado_vista"] = ("abierta" if est in ("completada", "parcial")
                         else "no_ejecutada" if est == "cerrada" and not op.get("tam_entrada") else est)
    return f


def _ultima_puesta_a_cero():
    try:
        marcas = [datetime.strptime(n, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc).timestamp()
                  for n in os.listdir(ruta("archivo_reinicios")) if re.fullmatch(r"\d{8}T\d{6}Z", n)]
        return max(marcas, default=0.0)
    except OSError:
        return 0.0


def _estadistica(filas):
    """n, neto, R medio, t y % de ganadoras (F1-06: la misma cuenta que ledger.estadistica_cerradas). Un resultado
    desconocido no cuenta como 0: va en n y en «desconocidas»."""
    return estadistica_cerradas(filas)


def resumen_vias(modo):
    """Resultado de las operaciones cerradas SEPARADO por la vía que decidió abrirlas (ledger.via_decision) y, dentro
    de cada vía, por estrategia. Desde ADR-001 (30/11/2026) la vía es el estado de la estrategia (configuración, liga o
    promoción); antes, el cerebro, la exploración amplia, la cartera de funding o la memoria. Mezclarlas escondía qué
    funciona. En simulado cuenta desde la última puesta a cero, como el saldo. Solo describe; no decide ni cambia nada."""
    desde = _ultima_puesta_a_cero() if modo == "simulado" else 0.0
    ops, _ = CACHE.obtener()
    filas, _, _ = seleccion_cuenta(ops.values(), modo, desde)          # F1-06: la misma regla que Inicio e informe
    vias = {}
    for o in filas:
        # 12/12/2026: lo abierto fuera de los mercados del piloto va en su propio grupo (no se mezcla con su vía).
        vias.setdefault("fuera_piloto" if o.get("fuera_piloto") else (o.get("via") or "desconocida"), []).append(o)
    salida = []
    for v, lista in vias.items():
        por_est = {}
        for o in lista:
            por_est.setdefault(o.get("estrategia") or "—", []).append(o)
        salida.append(dict(_estadistica(lista), via=v, nombre=VIAS.get(v, "desconocida (sin decisión de entrada)"),
                           estrategias=sorted(({"estrategia": k, **_estadistica(x)} for k, x in por_est.items()),
                                              key=lambda e: -(e["n"] or 0))))
    salida.sort(key=lambda x: -(x["n"] or 0))
    return {"modo": modo, "desde": desde or None, "total": resumen_cuenta(ops.values(), modo, desde), "vias": salida}


def resumen_piloto():
    """Vista «Piloto real» (29/11/2026): de las operaciones del simulado, las que habría podido abrir el piloto real
    (sus mercados, sus límites y sus vías). Solo mide (replica_piloto.py). Las promovidas salen de panel_datos.json,
    donde el bot ya calculó la etapa vigente con la huella actual."""
    import configuracion as conf
    import replica_piloto
    from riesgo import TECHOS_REAL
    pd = leer_json("panel_datos.json", {})
    try:
        c, _ = conf.migrar(conf.cargar(ruta("config.json")))
        piloto = c.get("piloto_real") or {}
    except Exception:  # noqa: BLE001  (sin config legible no hay límites que replicar)
        return {"error": "no se pudo leer config.json"}
    promovidas = [e["clave"] for e in pd.get("estrategias") or []
                  if e.get("etapa") == "real_habilitado" and not e.get("invalidada")]
    ops, _ = CACHE.obtener()
    datos = replica_piloto.calcular(list(ops.values()), piloto, TECHOS_REAL, promovidas, _ultima_puesta_a_cero(),
                                    cfg=c)
    datos["modo"] = pd.get("modo") or "simulado"
    return datos


def datos_liga():
    """P13: tabla de la liga guardada por el bot (liga_estado.json + registro/liga_eventos.jsonl). Solo lectura."""
    import liga
    import manual
    try:
        # Con los valores por defecto aplicados (la política de la liga vive en DEFECTOS, no en config.json).
        c = manual.cargar(ruta("config.json"))
    except Exception:  # noqa: BLE001
        c = {}
    try:
        import veredicto
        t = liga.tabla_guardada(AQUI, c)
        t["informe"] = veredicto.informe_liga(t)
    except Exception as e:  # noqa: BLE001
        return {"error": f"no se pudo leer la liga: {type(e).__name__}", "filas": []}
    try:
        anotar_operativa(t, estrategias_operativas())
    except Exception:  # noqa: BLE001  # la tabla se enseña igual; solo falta la columna «¿opera?»
        pass
    return t


def situacion_operativa(fila_op):
    """Una palabra para lo que hace HOY una estrategia (03/12/2026, a petición de Roberto: la liga enseñaba «Sombra» a
    ruptura y fuerza aunque operan en simulado por SU decisión). Sale de estrategias_operativas (las reglas del bot)."""
    import estados_estrategia as ee
    est, motivo = fila_op.get("estado"), fila_op.get("motivo") or ""
    if fila_op.get("opera"):
        return "opera_liga" if est in ee.NIVELES_SIMULADOS else "opera_decision"
    if motivo.startswith("archivada"):
        return "archivada"
    if motivo.startswith("solo observación"):
        return "observacion"
    if not fila_op.get("activa"):
        return "apagada"
    return "sombra"


def anotar_operativa(tabla_liga, operativas):
    """Añade a cada fila de la liga «operativa» = {opera, situacion, estado, motivo}: el estado de la liga es su escalera
    de EVIDENCIA; si la estrategia abre posiciones lo decide la configuración (estados_estrategia.estado_efectivo). Solo
    informa: no cambia la liga ni lo que se opera."""
    por_clave = {f["clave"]: f for f in (operativas or {}).get("filas") or []}
    for f in tabla_liga.get("filas") or []:
        op = por_clave.get(f.get("clave_operativa") or f.get("id"))
        if not op or f.get("familia") not in (None, "direccional"):
            continue
        f["operativa"] = {"opera": bool(op.get("opera")), "situacion": situacion_operativa(op),
                          "estado": op.get("estado"), "motivo": op.get("motivo")}
        if op.get("opera"):
            f["cuenta"] = "principal (simulada)"
    return tabla_liga


def datos_carry():
    """carry_estado.json (lo escribe el motor en cada pasada) + el estado del hilo dentro del bot (panel_datos.carry,
    con «vivo»: RA-09). Si el hilo murió, carry_estado.json se queda con la última pasada; «hilo» lo dice."""
    d = leer_json("carry_estado.json", {}) or {}
    hilo = (leer_json("panel_datos.json", {}) or {}).get("carry")
    if isinstance(hilo, dict):
        d = dict(d, hilo={k: hilo.get(k) for k in ("en_bot", "vivo", "estado", "motivo", "ts")})
    # F2-05 (A1-Q-010): lo que dice el laboratorio de ESTA regla (criterio neto y 14 días), por día de calendario.
    ro = (((leer_json("estrategia_elegida.json", {}) or {}).get("investigacion") or {}).get("carry_realista")
          or {}).get("regla_operada")
    if isinstance(ro, dict):
        d = dict(d, laboratorio={k: ro.get(k) for k in ("estado", "motivo", "criterio", "fuera_de_muestra", "holdout",
                                                         "descartes_entrada", "no_reproduce", "error")})
    return d


def _stats_r(rs):
    """n, R medio, acierto, R total y t (media / error típico) de una lista de R. Sin casos, solo n = 0."""
    rs = [float(r) for r in rs if r is not None]
    n = len(rs)
    if not n:
        return {"n": 0}
    m = sum(rs) / n
    sd = (sum((r - m) ** 2 for r in rs) / (n - 1)) ** 0.5 if n > 1 else None
    return {"n": n, "r_media": round(m, 4), "r_total": round(sum(rs), 3), "acierto_pct": round(sum(r > 0 for r in rs) / n * 100, 1),
            "t": round(m / (sd / n ** 0.5), 2) if sd else None}


def _motivo_descarte(texto):
    """Agrupa los motivos de descarte de la agresiva en familias legibles (el texto completo sigue en cada fila)."""
    t = str(texto or "")
    if t.startswith("sin hueco"):
        return "sin hueco"
    if t.startswith("regla archivada"):
        return "regla archivada"
    if "stop" in t and "<" in t:
        return "stop corto"
    if t.startswith("patrón perdedor"):
        return "patrón perdedor"
    return t.split(":")[0][:60] or "otro"


def datos_tmi():
    """The Mathematical Indicator (tmi_15m) dentro de la agresiva: tmi_estado.json, lo escribe su motor. SOLO LECTURA."""
    t = leer_json("tmi_estado.json", None)
    if not isinstance(t, dict):
        return None
    t = dict(t)
    t["paquetes"] = (t.get("paquetes") or [])[:25]
    return t


def datos_agresiva():
    """/api/agresiva: agresiva_estado.json (lo escribe su motor) + «sombra», SOLO LECTURA (rediseño, fase 3):
    · referencias abiertas (papel_agresiva.json → referencias) y cerradas (registro: referencia_cerrada): la regla base
      ruptura_15m SIN filtros, medida en R con 1 000 $ ficticios a 1x (A-03). Con «pasa_filtros» se separa lo que la
      versión actual habría operado de lo que sus filtros quitan;
    · señales descartadas (registro: senal_descartada), agrupadas por motivo. Éstas no tienen resultado: no se siguen.
    No cambia nada del motor ni de la cuenta."""
    d = leer_json("agresiva_estado.json", {}) or {}
    if not isinstance(d, dict):
        return d
    papel = leer_json("papel_agresiva.json", {}) or {}
    abiertas = []
    for x in (papel.get("referencias") or {}).values():
        if x.get("control"):
            continue                                       # F2-06: los controles van aparte (controles_agresiva)
        p = x.get("p") or {}
        abiertas.append({"id": x.get("id"), "coin": x.get("coin"), "regla": x.get("regla"), "lado": x.get("lado"),
                         "t_senal": x.get("t_senal"), "stop_pct": x.get("stop_pct"), "pasa_filtros": x.get("pasa_filtros"),
                         "filtro": x.get("filtro"), "entrada": p.get("entrada"), "stop": p.get("stop"),
                         "objetivos": p.get("objetivos"), "toc": p.get("toc")})
    abiertas.sort(key=lambda x: x.get("t_senal") or 0, reverse=True)
    cerradas, descartes, version_desde, controles = [], [], None, []
    try:
        with open(ruta(os.path.join("registro", "agresiva.jsonl")), encoding="utf-8") as fh:
            for linea in fh:
                try:
                    e = json.loads(linea)
                except ValueError:
                    continue
                tipo = e.get("tipo")
                if tipo == "referencia_cerrada":
                    cerradas.append({k: e.get(k) for k in ("id", "coin", "regla", "lado", "t_senal", "stop_pct", "pasa_filtros",
                                                            "filtro", "r", "salida", "cerrada_ms")})
                elif tipo == "control_cerrado":
                    controles.append({k: e.get(k) for k in ("id", "coin", "control", "base_id", "t_senal", "r")})
                elif tipo == "senal_descartada":
                    descartes.append({"ts": e.get("ts"), "coin": e.get("coin"), "regla": e.get("regla"), "lado": e.get("lado"),
                                      "precio": e.get("precio"), "t": e.get("t"), "motivo": e.get("motivo"),
                                      "grupo": _motivo_descarte(e.get("motivo"))})
                elif tipo == "cambio_reglas":
                    version_desde = e.get("ts")
    except OSError:
        pass
    con_r = [c for c in cerradas if c.get("r") is not None]
    grupos = {"pasa": _stats_r([c["r"] for c in con_r if c.get("pasa_filtros")]),
              "filtradas": _stats_r([c["r"] for c in con_r if not c.get("pasa_filtros")])}
    por_filtro = {}
    for c in con_r:
        if not c.get("pasa_filtros"):
            por_filtro.setdefault(c.get("filtro") or "otro", []).append(c["r"])
    por_lado = {str(l): _stats_r([c["r"] for c in con_r if c.get("lado") == l]) for l in (1, -1)}
    motivos = {}
    for x in descartes:
        motivos[x["grupo"]] = motivos.get(x["grupo"], 0) + 1
    # Comparación oficial de la agresiva (A-03, decisión de Roberto del 02/12/2026; antes, la gemela): la versión actual
    # frente a su REGLA BASE SIN FILTROS, señal a señal y solo con las señales de la versión vigente. Política = R si
    # pasa los filtros, 0 si no; referencia = R de todas. Uplift = media de la diferencia (como la liga).
    desde_v = a_epoch(version_desde) if version_desde is not None else None
    actuales = [c for c in con_r if not desde_v or (c.get("t_senal") or 0) / 1000 >= desde_v]
    pol = [c["r"] if c.get("pasa_filtros") else 0.0 for c in actuales]
    base = [c["r"] for c in actuales]
    difs = [a - b for a, b in zip(pol, base)]
    comp = {"n": len(actuales), "desde": desde_v, "politica": _stats_r(pol), "base": _stats_r(base), "uplift": _stats_r(difs),
            "operadas": sum(1 for c in actuales if c.get("pasa_filtros"))}
    if len(difs) > 1:
        m = sum(difs) / len(difs)
        sd = (sum((x - m) ** 2 for x in difs) / (len(difs) - 1)) ** 0.5
        comp["ic90"] = [round(m - 1.645 * sd / len(difs) ** 0.5, 4), round(m + 1.645 * sd / len(difs) ** 0.5, 4)]
    d = dict(d)
    d["tmi"] = datos_tmi()
    d["referencia"] = comp
    d["controles"] = controles_agresiva(cerradas, controles)
    d["sombra"] = {
        "referencias_abiertas": abiertas[:120], "n_referencias_abiertas": len(abiertas),
        "referencias_cerradas": cerradas[-150:][::-1], "n_referencias_cerradas": len(cerradas),
        "sin_resultado": len(cerradas) - len(con_r),
        "total": _stats_r([c["r"] for c in con_r]), "grupos": grupos,
        "por_filtro": {k: _stats_r(v) for k, v in por_filtro.items()}, "por_lado": por_lado,
        "descartes": descartes[-60:][::-1], "n_descartes": len(descartes),
        "descartes_por_motivo": dict(sorted(motivos.items(), key=lambda kv: -kv[1])),
        "version_desde": version_desde,
        "motor_mide_referencias": "referencias" in papel,
    }
    return d


def controles_agresiva(referencias, controles):
    """F2-06 (A1-G-107): la señal que la versión actual opera frente a sus dos controles (solo miden, 1x, mismo stop y
    salidas): el lado contrario en la misma moneda y el mismo lado en una moneda al azar. Emparejado por señal; la
    diferencia lleva su IC90 por días (los cierres de un mismo día no son independientes). Si la señal no les gana con
    claridad, no aporta ni dirección ni elección de moneda."""
    from validacion import dia_utc, ic_por_bloques
    senal = {c["id"]: c for c in referencias if c.get("pasa_filtros") and c.get("r") is not None}
    out = {"senal": _stats_r([c["r"] for c in senal.values()])}
    for tipo in ("contrario", "azar"):
        pares = [(senal[x["base_id"]], x) for x in controles
                 if x.get("control") == tipo and x.get("r") is not None and x.get("base_id") in senal]
        difs = [b["r"] - x["r"] for b, x in pares]
        out[tipo] = _stats_r([x["r"] for _, x in pares])
        out[f"senal_menos_{tipo}"] = dict(_stats_r(difs), ic_dias=ic_por_bloques(
            difs, [dia_utc((b.get("t_senal") or 0) / 1000) for b, _ in pares]))
    out["nota"] = ("diferencia > 0 = la señal gana a su control; «concluyente» solo con 30 días distintos o más. "
                   "Solo mide: no cambia nada de la cuenta")
    return out


def estrategias_operativas():
    """Rediseño, fase 4: qué estrategias pueden ABRIR posiciones ahora (en el modo del bot) y cuáles solo se miden en
    sombra, con el motivo. Mismas reglas que bot.procesar_candidatas: archivadas, módulos solo de observación,
    apagadas, estados_estrategia.estado_efectivo (con los niveles simulados de la liga) y puede_operar. Solo informa:
    no cambia ningún estado ni promociona nada."""
    import estados_estrategia as ee
    import liga
    import manual
    try:
        c = manual.cargar(ruta("config.json"))
    except Exception:  # noqa: BLE001
        c = {}
    bot = leer_json("panel_datos.json", {}) or {}
    modo = bot.get("modo") or c.get("modo") or "simulado"
    try:
        niveles = liga.Liga(AQUI, c).estados_operativos() if modo != "real" else {}
    except Exception:  # noqa: BLE001
        niveles = {}
    riesgo_niveles = (c.get("liga") or {}).get("riesgo_niveles") or {}
    filas = []
    for e in bot.get("estrategias") or []:
        clave = e.get("clave")
        if not clave:
            continue
        modulo = clave.rsplit("_", 1)[0]
        est = ee.estado_efectivo(c, clave, modo, autorizada_real=False, liga=niveles)
        if clave in ee.ARCHIVADAS:
            opera, motivo = False, "archivada: no superó el laboratorio (sigue midiéndose en sombra)"
        elif modulo in ee.MODULOS_SOLO_OBSERVACION:
            opera, motivo = False, "solo observación hasta que una prueba demuestre que aporta"
        elif not e.get("activa"):
            opera, motivo = False, "apagada en la configuración (sigue midiéndose en sombra)"
        elif modo == "real":
            opera, motivo = False, "en real solo operan las estrategias promovidas por Roberto"
        elif ee.puede_operar(est, modo):
            r = (riesgo_niveles.get(est) or {}).get("riesgo_por_operacion_pct")
            opera, motivo = True, (f"nivel {est} de la liga: {r} % por operación" if r is not None
                                   else "la pusiste tú a operar (configuración): abre posiciones en la cuenta simulada "
                                        "con los límites de la cuenta" if est == ee.SIMULADO_VALIDACION
                                   else f"{est}: opera en {modo} con el riesgo normal")
        else:
            opera, motivo = False, f"{est}: solo sombra (no opera ni consume capital)"
        filas.append({"clave": clave, "estado": est, "opera": opera, "motivo": motivo, "activa": bool(e.get("activa"))})
    sim = c.get("simulado") or {}
    mercados = ((c.get("piloto_real") or {}).get("mercados") or None) if sim.get("solo_mercados_piloto") else None
    reg = (c.get("filtros_entrada") or {}).get("regimen_btc") or {}
    return {"modo": modo, "filas": filas, "mercados": mercados, "regimen_btc": bool(reg.get("activo")),
            # 12/12/2026 (Roberto): estrategias fuera del filtro de régimen y qué se hace fuera del piloto.
            "regimen_excluidas": list(reg.get("excluir_estrategias") or []),
            "regimen_validacion": validacion_regimen(),
            "fuera_del_piloto": sim.get("fuera_del_piloto", "sombra") if mercados else None}


def validacion_regimen(ruta=None):
    """F2-03 (A1-Q-016): ¿está validado el filtro de régimen de BTC o es de criterio? Solo con el estudio
    (`python investigacion.py --estudio-regimen`) que da un IC por bloques de días por encima de 0."""
    ruta = ruta or os.path.join(AQUI, "registro", "estudio_regimen_btc.json")
    est = leer_json(ruta, None) if os.path.exists(ruta) else None
    if not isinstance(est, dict):
        return {"estado": "criterio", "texto": "de criterio: no hay estudio del filtro"}
    ic = est.get("ic_diferencia_dias")
    f = str(est.get("fecha") or "")[:10]
    fecha_est = f"{f[8:10]}/{f[5:7]}/{f[:4]}" if len(f) == 10 else (f or "?")
    if ic and est.get("validado"):
        return {"estado": "validado", "fecha": fecha_est, "ic": ic,
                "texto": f"validado por el estudio del {fecha_est} (IC por días por encima de 0)"}
    if ic:
        return {"estado": "criterio", "fecha": fecha_est, "ic": ic,
                "texto": f"de criterio: en el estudio del {fecha_est} el IC por días no queda por encima de 0"}
    return {"estado": "criterio", "fecha": fecha_est,
            "texto": f"de criterio: el estudio del {fecha_est} solo tiene una prueba de signos sobre pares que no son "
                     "independientes; hace falta repetirlo (python investigacion.py --estudio-regimen)"}


def resumen_ampliaciones():
    """Prueba de «ampliar ganadoras» (SOLO simulado): cada operación ampliada con su resultado CON y SIN la parte
    añadida (estimado al cerrar, gestor._separar_ampliacion) y el total. Las abiertas ampliadas, aparte."""
    ops, _ = CACHE.obtener()
    cerradas = []
    for o in ops.values():
        a = o.get("ampliacion")
        if o.get("estado") != "cerrada" or not isinstance(a, dict):
            continue
        cerradas.append({"trade_id": o.get("trade_id"), "moneda": o.get("moneda"), "lado": o.get("lado"),
                         "estrategia": o.get("estrategia"), "cerrada_ts": a_epoch(o.get("cerrada_ts")),
                         "tam": a.get("tam"), "precio": a.get("precio"),
                         "pnl_con": o.get("pnl_neto"), "r_con": o.get("r_neto"),
                         "pnl_sin": a.get("pnl_sin_ampliacion"), "r_sin": a.get("r_sin_ampliacion"),
                         "pnl_ampliacion": a.get("pnl_ampliacion"), "r_ampliacion": a.get("r_ampliacion")})
    cerradas.sort(key=lambda x: x.get("cerrada_ts") or 0, reverse=True)
    validas = [x for x in cerradas if x["pnl_con"] is not None and x["pnl_sin"] is not None]

    def suma(k):
        v = [x[k] for x in validas if x.get(k) is not None]
        return round(sum(v), 4) if v else None

    def media(k):
        v = [x[k] for x in validas if x.get(k) is not None]
        return round(sum(v) / len(v), 3) if v else None
    bot = leer_json("panel_datos.json", {})
    abiertas = [{"trade_id": p.get("trade_id"), "moneda": p.get("moneda"), "lado": p.get("lado"),
                 "estrategia": p.get("estrategia"), **(p.get("ampliacion") or {})}
                for p in bot.get("posiciones") or [] if p.get("ampliacion")]
    cfg = leer_json("config.json", {}).get("piramide") or {}
    return {"activa": bool(cfg.get("activa")) and bot.get("modo") == "simulado", "config": cfg,
            "n": len(validas), "pnl_con": suma("pnl_con"), "pnl_sin": suma("pnl_sin"),
            "aporte": suma("pnl_ampliacion"), "r_con_medio": media("r_con"), "r_sin_medio": media("r_sin"),
            "ayudo": sum(1 for x in validas if (x.get("pnl_ampliacion") or 0) > 0),
            "cerradas": cerradas[:100], "abiertas": abiertas}


def _f(params, k, defecto=""):
    return (params.get(k) or [defecto])[0]


def filtrar_operaciones(params):
    ops, problemas = CACHE.obtener()
    filas = [fila_operacion(o) for o in ops.values()]
    for campo in ("estado", "moneda", "lado", "estrategia", "origen"):
        v = _f(params, campo)
        if campo == "estado" and v in ("abierta", "no_ejecutada"):          # F1-06: estados de la vista
            filas = [x for x in filas if x.get("estado_vista") == v]
        elif v:
            filas = [x for x in filas if str(x.get(campo) or "") == v]
    if _f(params, "ambito") == "puesta":        # F1-06 (A3-U-001): desde la última puesta a cero, como el saldo
        cero = _ultima_puesta_a_cero()
        filas = [x for x in filas if x.get("estado_vista") in ("abierta", "cerrando")
                 or ((x.get("cerrada_ts") if x.get("estado") == "cerrada" else x.get("abierta_ts")) or 0) >= cero]
    if _f(params, "solo_ejecutadas") == "1":
        filas = [x for x in filas if x["estado"] not in NO_EJECUTADAS]
    grupo = _f(params, "descarte")              # F1-05: «operable» (rechazos de verdad) o «sombra» (por diseño)
    if grupo in ("operable", "sombra"):
        filas = [x for x in filas if (x.get("descarte") or {}).get("grupo") == grupo]
    texto = _f(params, "q").lower()
    if texto:
        filas = [x for x in filas if texto in json.dumps(x, default=str, ensure_ascii=False).lower()]
    desde, hasta = float(_f(params, "desde", 0) or 0), float(_f(params, "hasta", 0) or 0)

    def ts_de(x):
        return x.get("abierta_ts") or x.get("cerrada_ts") or 0
    if desde:
        filas = [x for x in filas if (ts_de(x) or 0) >= desde]
    if hasta:
        filas = [x for x in filas if (ts_de(x) or 0) <= hasta]
    # Filtro de lectura para el enlace «Últimas 24 h» de Inicio. Usa la hora de cierre,
    # no la de apertura: una posición antigua puede haberse cerrado hoy.
    cerrada_desde = float(_f(params, "cerrada_desde", 0) or 0)
    if cerrada_desde:
        filas = [x for x in filas if x.get("estado") == "cerrada" and (x.get("cerrada_ts") or 0) >= cerrada_desde]
    orden = _f(params, "orden", "reciente")
    filas.sort(key=lambda x: (x.get("abierta_ts") or 0, x["trade_id"]), reverse=orden != "antigua")
    return filas, problemas


def pagina_operaciones(params):
    filas, problemas = filtrar_operaciones(params)
    por = max(1, min(int(_f(params, "por_pagina", 50) or 50), 500))
    pagina = max(1, int(_f(params, "pagina", 1) or 1))
    total = len(filas)
    # F1-06 (A3-U-001): los KPIs con la misma regla que Inicio, «Por vía» e informe (ledger.seleccion_cuenta).
    modo = _f(params, "origen") or (leer_json("panel_datos.json", {}) or {}).get("modo") or "simulado"
    cuentan, no_ejec, hipo = seleccion_cuenta(filas, modo)
    est = estadistica_cerradas(cuentan)
    return {"total": total, "pagina": pagina, "por_pagina": por, "paginas": max(1, -(-total // por)),
            "filas": filas[(pagina - 1) * por: pagina * por],
            "resumen": {"cerradas": est["n"], "pnl_neto": est["pnl"] if est["n"] else None,
                        "r_neto_medio": est["r_medio"], "ganadoras_pct": est["ganan_pct"],
                        "desconocidas": est["desconocidas"], "no_ejecutadas": len(no_ejec), "hipoteticas": len(hipo),
                        "desde": _ultima_puesta_a_cero() if _f(params, "ambito") == "puesta" else None},
            "problemas_ledger": problemas[:20],
            "valores": {k: sorted({str(x.get(k)) for x in filas if x.get(k)}) for k in ("moneda", "estrategia", "origen")}}


def celda_csv(v):
    """Un texto que empieza por = + - @ (o tabulador/retorno) se abre en Excel como FÓRMULA: se antepone un
    apóstrofo para que se lea como texto. Los números se dejan como números."""
    if isinstance(v, (list, dict)):
        v = json.dumps(v, ensure_ascii=False)
    if isinstance(v, str) and v[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + v
    return v


def csv_operaciones(params):
    filas, _ = filtrar_operaciones(params)
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(COLUMNAS_CSV), extrasaction="ignore")
    w.writeheader()
    from feed import _limpiar
    for f in filas:
        f = _limpiar(dict(f))           # exportación ordinaria: sin secretos ni direcciones completas
        for k in ("abierta_ts", "cerrada_ts"):
            if f.get(k):
                f[k] = datetime.fromtimestamp(f[k], timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        w.writerow({k: celda_csv(v) for k, v in f.items()})
    return "﻿" + buf.getvalue()     # BOM: Excel en español abre bien los acentos


def detalle_operacion(trade_id):
    ops, _ = CACHE.obtener()
    op = ops.get(trade_id)
    if op is None:
        return None
    mem = next((r for r in leer_json("aprendizaje.json", {"registros": []})["registros"]
                if r.get("trade_id") == trade_id), None)
    import revision_proceso
    # P01-T06: el escéptico de IA está retirado; ya no se lee su opinión.
    return dict(op, aprendizaje=mem, proceso=revision_proceso.nota(op), esceptico=None)


def resumen_proceso(modo):
    """Nota de proceso (cómo se hizo, no cuánto se ganó) de las cerradas: total desde la última puesta a cero y
    últimos 7 días. Solo describe (revision_proceso.py)."""
    import revision_proceso
    desde = _ultima_puesta_a_cero() if modo == "simulado" else 0.0
    ops, _ = CACHE.obtener()
    lista = [o for o in ops.values() if o.get("origen") == modo]
    return {"modo": modo, "desde": desde or None, "total": revision_proceso.resumen(lista, desde),
            "semana": revision_proceso.resumen(lista, max(desde, time.time() - 7 * 86400))}


# Velas para el gráfico de precio de una operación: las CERRADAS que el bot ya archiva (datos_archivo/velas/), sin
# ninguna petición al exchange. Más el último precio de marca que el bot dejó en panel_datos.json.
RE_MONEDA = re.compile(r"^[A-Za-z0-9]{1,24}$")
MAX_VELAS = 600


def velas_moneda(q):
    from archivo import leer_velas
    moneda, iv = _f(q, "moneda"), _f(q, "iv", "1h")
    if not RE_MONEDA.match(moneda) or iv not in ("1h", "4h"):
        return None
    try:
        desde, hasta = float(_f(q, "desde", "0") or 0), float(_f(q, "hasta", "0") or 0) or time.time()
    except ValueError:
        return None
    velas = [[int(v["t"]) / 1000, float(v["o"]), float(v["h"]), float(v["l"]), float(v["c"])]
             for v in leer_velas(ruta("datos_archivo"), moneda, iv)
             if desde * 1000 <= int(v["t"]) <= hasta * 1000 and all(v.get(k) is not None for k in "ohlc")]
    pos = next((p for p in leer_json("panel_datos.json", {}).get("posiciones") or [] if p.get("moneda") == moneda), None)
    marca = {"px": pos.get("precio_mark"), "ts": pos.get("precio_mark_ts")} if pos and pos.get("precio_mark") else None
    return {"moneda": moneda, "iv": iv, "velas": velas[-MAX_VELAS:], "marca": marca}


# ================================================================ detalle: estrategias, laboratorio, casos
def _sin_direcciones(obj):
    from feed import _limpiar
    return _limpiar(limpio(obj))


def detalle_estrategia(clave):
    """Todo lo que se sabe de una estrategia: laboratorio (fuera de muestra, holdout, líneas base, estrés, por
    moneda, por régimen...), su etapa y evidencia, lo aprendido y sus últimas operaciones."""
    lab = leer_json("estrategia_elegida.json", {})
    res = dict((lab.get("resultados") or {}).get(clave) or {})
    res.pop("elecciones_por_tramo", None)
    panel = leer_json("panel_datos.json", {})
    est = next((e for e in panel.get("estrategias") or [] if e.get("clave") == clave), None)
    if not res and est is None:
        return None
    regs = [r for r in leer_json("aprendizaje.json", {"registros": []})["registros"]
            if r.get("modulo") == clave and r.get("resultado_r") is not None]
    por_tipo = {t: resumen([r["resultado_r"] for r in regs if r["tipo"] == t]) for t in ("real", "sombra", "shadow")}
    ops, _ = CACHE.obtener()
    filas = sorted((fila_operacion(o) for o in ops.values() if o.get("estrategia") == clave),
                   key=lambda x: x.get("abierta_ts") or 0, reverse=True)[:30]
    return _sin_direcciones({"clave": clave, "laboratorio": res, "lab_generado": lab.get("generado"),
                             "lab_run_id": lab.get("run_id"), "estado": est,
                             "vigilancia": (panel.get("vigilancia") or {}).get(clave),
                             "factor": (panel.get("factor_estrategia") or {}).get(clave),
                             "aprendizaje": por_tipo, "operaciones": filas})


def resumen_laboratorio():
    lab = leer_json("estrategia_elegida.json", {})
    filas = []
    for k, r in (lab.get("resultados") or {}).items():
        oos, ho = r.get("fuera_de_muestra") or r.get("validacion") or {}, r.get("holdout") or {}
        pts = ((r.get("curva") or {}).get("puntos") or [])
        paso = max(1, len(pts) // 30)
        filas.append({"clave": k, "estado": r.get("estado_evaluacion") or ("supera" if r.get("supera") else "no_supera"),
                      "motivo": (r.get("veredicto") or {}).get("motivo"), "oos_n": oos.get("n"),
                      "oos_r": oos.get("r_medio"), "oos_t": oos.get("t"), "oos_fb": oos.get("factor_beneficio"),
                      "oos_caida": oos.get("caida_max_r"), "oos_ganan": oos.get("ganan_pct"),
                      "holdout_n": ho.get("n"), "holdout_r": ho.get("r_medio"),
                      "variantes": r.get("variantes"),
                      # Minigráfico de la curva de capital fuera de muestra (desde el laboratorio del 22/11/2026).
                      "mini": [p[1] for p in pts[::paso]] + ([pts[-1][1]] if pts and (len(pts) - 1) % paso else [])})
    return {"generado": lab.get("generado"), "run_id": lab.get("run_id"), "elegidos": lab.get("elegidos"),
            "preregistro": lab.get("preregistro"),
            "filas": sorted(filas, key=lambda x: -(x["oos_r"] if x["oos_r"] is not None else -9))}


def detalle_caso(caso_id):
    for nombre in ("aprendizaje.json", "aprendizaje_lab.json"):
        for r in leer_json(nombre, {"registros": []})["registros"]:
            if str(r.get("id")) == str(caso_id):
                return _sin_direcciones(r)
    return None


def esquema_config():
    cfg = leer_json("config.json", {})
    panel = leer_json("panel_datos.json", {})
    claves = [e["clave"] for e in panel.get("estrategias") or [] if e.get("clave")]
    if not claves:
        claves = sorted((leer_json("estrategia_elegida.json", {}).get("resultados") or {}).keys())
    conocidas = list(panel.get("mercados_disponibles") or []) or list((panel.get("motor") or {}).get("monedas") or [])
    return config_panel.esquema(cfg, claves, conocidas), claves


# ================================================================ observabilidad (solo sistema)
def datos_observabilidad(params):
    estado = leer_json("estado_sistema.json", {})
    incidentes = leer_json("incidentes.json", {"incidentes": []})["incidentes"]
    logs = leer_logs_estructurados(AQUI)
    nivel = _f(params, "nivel").upper()
    comp = _f(params, "componente")
    traza = _f(params, "traza")
    texto = _f(params, "q").lower()
    limite = max(1, min(int(_f(params, "limite", 300) or 300), 2000))
    orden = {"DEBUG": 0, "INFO": 1, "WARNING": 2, "ERROR": 3, "CRITICAL": 4}
    minimo = orden.get(nivel, 0)
    out = []
    for e in reversed(logs):
        if orden.get(e.get("nivel"), 1) < minimo:
            continue
        if comp and e.get("componente") != comp:
            continue
        if traza and e.get("traza") != traza:
            continue
        if texto and texto not in json.dumps(e, ensure_ascii=False).lower():
            continue
        out.append(e)
        if len(out) >= limite:
            break
    latido = estado.get("latido_ts")
    return {"ahora": time.time(), "sistema": estado, "incidentes": sorted(incidentes, key=lambda i: i["ultimo_ts"], reverse=True),
            "logs": out, "componentes_conocidos": COMPONENTES,
            "latido_antiguedad_seg": (time.time() - latido) if latido else None,
            "componentes_log": sorted({e.get("componente") for e in logs if e.get("componente")})}


def revision_taller():
    """Revisión del Taller (taller.py) con la carpeta actual y la validación real de config.json (sin tocar nada)."""
    import taller

    def validar():
        try:
            import configuracion as conf
            c, _ = conf.migrar(conf.cargar(ruta("config.json")))
            conf.validar(c, entorno={})
            return True, "config.json cumple todas las reglas."
        except Exception as e:  # noqa: BLE001
            return False, f"no es válida: {ocultar_secretos(str(e))[:160]}"
    # Problemas de lectura del registro contable: solo se cuentan.
    try:
        _, problemas = CACHE.obtener()
        n = len(problemas or [])
    except Exception:  # noqa: BLE001
        n = None
    registro = taller.c("registro", "almacen", "Registro contable legible",
                        "desconocido" if n is None else "ok" if n == 0 else "aviso",
                        "No se pudo leer." if n is None else "Sin líneas dañadas." if n == 0 else f"{n} línea(s) ilegibles.",
                        "El registro contable (ledger) es la verdad de cada operación. Una línea dañada se salta, pero conviene saberlo.")
    extras = [registro]
    return taller.revisar(AQUI, time.time(), validar, extras)


def diagnostico():
    """Exportación para pedir ayuda: estado del sistema, incidentes y los últimos registros técnicos.
    Sin saldo, posiciones, operaciones ni secretos."""
    estado = leer_json("estado_sistema.json", {})
    return limpio({"generado": datetime.now(timezone.utc).isoformat(timespec="seconds"), "sistema": estado,
                   "incidentes": leer_json("incidentes.json", {"incidentes": []})["incidentes"][-100:],
                   "logs": leer_logs_estructurados(AQUI, max_lineas=500),
                   "python": sys.version.split()[0], "plataforma": sys.platform})


# ================================================================ resumen
def resumen_cerradas(modo):
    """Resultado neto de las operaciones cerradas por periodo (mismos periodos que el gráfico del saldo). En simulado,
    «Todo» empieza en la última puesta a cero: lo anterior no está en el saldo actual. F1-06 (A3-U-001): la misma regla
    que Historial, «Por vía» e informe (ledger.resumen_cuenta). Un resultado desconocido no se suma como 0."""
    desde = _ultima_puesta_a_cero() if modo == "simulado" else 0.0
    ahora = time.time()
    ops, _ = CACHE.obtener()
    out = {}
    for periodo, ventana in (("1D", 86400), ("1S", 7 * 86400), ("Todo", None)):
        out[periodo] = resumen_cuenta(ops.values(), modo, max(desde, ahora - ventana) if ventana else desde)
    return out


# F1-05 (A3-U-003, A3-U-022): «¿por qué no está operando?». Motivos de descarte agrupados en frases cortas. Solo
# presentación: no cambia ninguna regla (no subas sl_max por esto: A1-Q-022, el tramo de stops del 10-12 % es el peor).
MOTIVOS_SOMBRA = (      # rechazos POR DISEÑO: la estrategia no opera (apagada, archivada, solo observación o investigación)
    (r"estrategia apagada", "estrategia apagada"),
    (r"^estado \S+ en modo \S+: solo sombra", "estrategia solo en sombra"),
    (r"solo observación", "módulo solo de observación"),
    (r"solo investigación", "hipótesis de investigación"),
    (r"archivada", "estrategia archivada"),
)
MOTIVOS_OPERABLES = (   # rechazos de propuestas de estrategias que sí pueden operar
    (r"stop .* fuera de límites", "stop más lejos de lo permitido (el límite validado, funcionando)"),
    (r"contra el régimen de BTC", "contra el régimen de BTC"),
    (r"no está en los mercados del piloto", "fuera de los mercados del piloto"),
    (r"funding .* en contra", "funding en contra"),
    (r"el precio ya avanzó", "el precio ya se había movido"),
    (r"volatilidad extrema", "volatilidad extrema"),
    (r"horquilla .* demasiado ancha", "horquilla demasiado ancha"),
    (r"máximo de posiciones|riesgo abierto total|ya hay una posición|correlada|enfriamiento|sin hueco|desplome",
     "sin hueco: posiciones o riesgo al máximo"),
    (r"tamaño mínimo excede riesgo", "la orden mínima arriesgaría demasiado"),
    (r"costes esperados", "costes demasiado altos para el stop"),
    (r"parada experimental", "parada experimental"),
    (r"^entradas bloqueadas", "entradas bloqueadas"),
    (r"modelo de .* no supera|sin modelo del cerebro|cerebro en exploración|cerebro", "el cerebro no la aprueba"),
    (r"veto de ballenas", "veto de ballenas"),
    (r"cartera de funding", "cartera de funding sin pareja o sin hueco"),
)
DIAS_SIN_ENTRADAS_AVISO = 3     # días sin entradas, con entradas permitidas, para el aviso ámbar de la portada


def motivo_corto(texto):
    """(grupo, frase corta) de un motivo de descarte: «sombra» (por diseño) u «operable» (rechazo de verdad)."""
    t = str(texto or "")
    if "posiciones heredadas" in t:
        # F2-07 (A1-Q-008): el hueco lo ocupan posiciones de vías o estrategias que hoy ya no abrirían. Va antes de los
        # patrones de sombra: su texto nombra «archivada», pero la propuesta descartada SÍ podía operar.
        return "operable", "sin hueco: ocupado por posiciones heredadas"
    for patron, frase in MOTIVOS_SOMBRA:
        if re.search(patron, t, re.I):
            return "sombra", frase
    for patron, frase in MOTIVOS_OPERABLES:
        if re.search(patron, t, re.I):
            return "operable", frase
    return "operable", re.sub(r"[\d.,\-+]+\s*%?", "N", t)[:80] or "sin motivo"


def clasificar_descarte(motivos):
    """Una propuesta rechazada es «sombra» si CUALQUIERA de sus motivos es por diseño; si no, es un rechazo de una
    estrategia operable, con sus frases cortas (sin repetir)."""
    pares = [motivo_corto(m) for m in (motivos or [])]
    if any(g == "sombra" for g, _ in pares):
        return "sombra", sorted({f for g, f in pares if g == "sombra"})
    return "operable", list(dict.fromkeys(f for _, f in pares)) or ["sin motivo"]


def por_que_no_opera(modo, ops=None, ahora=None, operando=None, vivo=True):
    """Última entrada, propuestas y rechazos de las últimas 24 h y 7 días, con los motivos más frecuentes de las
    propuestas de estrategias OPERABLES (las de sombra por diseño, aparte). Solo lee el ledger."""
    ahora = time.time() if ahora is None else ahora
    if ops is None:
        ops, _ = CACHE.obtener()
    entradas = [a_epoch(o.get("abierta_ts")) for o in ops.values()
                if o.get("origen") == modo and o.get("estado") not in NO_EJECUTADAS and o.get("estado") != "cancelada"]
    entradas = [t for t in entradas if t]
    ultima = max(entradas, default=None)
    ventanas = {}
    for nombre, seg in (("24h", 86400), ("7d", 7 * 86400)):
        desde = ahora - seg
        cuenta, sombra, n_ent, n_rech, n_sombra = {}, {}, 0, 0, 0
        for o in ops.values():
            if o.get("origen") not in (None, modo):
                continue
            t = a_epoch(o.get("abierta_ts")) or a_epoch((o.get("eventos") or [{}])[0].get("ts"))
            if not t or t < desde:
                continue
            if o.get("estado") == "rechazada":
                dec = o.get("decision") or {}
                grupo, frases = clasificar_descarte(dec.get("motivos"))
                if grupo == "operable" and isinstance(dec.get("regla"), int) and frases:
                    # Simplificación, fase 3: la decisión dice qué regla simple la paró (riesgo.REGLAS_SIMPLES).
                    frases = [f"regla {dec['regla']} · {frases[0]}"] + frases[1:]
                destino = sombra if grupo == "sombra" else cuenta
                if grupo == "operable":
                    n_rech += 1
                else:
                    n_sombra += 1
                for f in frases:
                    destino[f] = destino.get(f, 0) + 1
            elif o.get("estado") not in NO_EJECUTADAS and o.get("estado") != "cancelada":
                n_ent += 1
        orden = lambda d: [[k, v] for k, v in sorted(d.items(), key=lambda kv: (-kv[1], kv[0]))]  # noqa: E731
        ventanas[nombre] = {"entradas": n_ent, "rechazadas_operables": n_rech, "propuestas_operables": n_ent + n_rech,
                            "motivos": orden(cuenta), "sombra": n_sombra, "motivos_sombra": orden(sombra)}
    dias = (ahora - ultima) / 86400 if ultima else None
    aviso = bool(vivo and operando and (ultima is None or dias > DIAS_SIN_ENTRADAS_AVISO))
    return {"modo": modo, "ultima_entrada_ts": ultima, "dias_sin_entradas": round(dias, 1) if dias is not None else None,
            "aviso": aviso, "dias_aviso": DIAS_SIN_ENTRADAS_AVISO, "ventanas": ventanas,
            "nota": "Solo describe por qué se descartó cada propuesta; no cambia ninguna regla."}


def filas_cerradas(modo):
    ops, _ = CACHE.obtener()
    filas = [{"moneda": o.get("moneda"), "lado": o.get("lado"), "estrategia": o.get("estrategia"), "causa": o.get("causa_salida"),
              "cerrada_ts": a_epoch(o.get("cerrada_ts")), "pnl_neto": o.get("pnl_neto"), "r_neto": o.get("r_neto"),
              "pnl_bruto": o.get("pnl_bruto"), "comisiones": o.get("comisiones")}
             for o in ops.values() if o.get("estado") == "cerrada" and o.get("origen") == modo
             # P02-T01: en simulado/real solo cuenta lo que se puede sumar al principal (nunca lo hipotético).
             and (modo == "shadow" or sumable_al_principal(o))]
    return [f for f in filas if f["cerrada_ts"]]


def filas_informe(modo, desde=None):
    """F1-06: las cerradas que cuentan para el informe del día, con ledger.seleccion_cuenta (como Inicio y «Por vía»)."""
    ops, _ = CACHE.obtener()
    cuentan, _, _ = seleccion_cuenta(ops.values(), modo or "simulado", desde)
    return [{"moneda": o.get("moneda"), "lado": o.get("lado"), "estrategia": o.get("estrategia"),
             "causa": o.get("causa_salida"), "cerrada_ts": a_epoch(o.get("cerrada_ts")), "pnl_neto": o.get("pnl_neto"),
             "r_neto": o.get("r_neto"), "pnl_bruto": o.get("pnl_bruto"), "comisiones": o.get("comisiones")}
            for o in cuentan]


def datos_veredicto():
    bot = leer_json("panel_datos.json", {})
    pos = bot.get("posiciones") or []
    latente = None if any(p.get("pnl_no_realizado") is None for p in pos) else sum(p["pnl_no_realizado"] for p in pos)
    # Cada periodo se juzga con SU laboratorio: el vigente o uno ya guardado (veredicto.elegir_lab).
    lab = veredicto.elegir_lab(veredicto.periodo_de(time.time()), leer_json("estrategia_elegida.json", {}),
                               veredicto.historial_labs(AQUI))
    return bot, veredicto.evaluar(lab, filas_cerradas(bot.get("modo")), latente, bot.get("saldo"))


def bucle_veredicto():
    """P01-T06: el analista de IA está retirado del runtime (cero consultas a modelos de lenguaje). Solo queda lo
    determinista: al terminar un periodo del veredicto, su resultado final se archiva (nunca se reescribe)."""
    while True:
        try:
            bot, _ = datos_veredicto()
            if bot:
                veredicto.archivar(AQUI, leer_json("estrategia_elegida.json", {}), filas_cerradas(bot.get("modo")))
        except Exception as e:  # noqa: BLE001
            print(f"Veredicto: {ocultar_secretos(str(e))}", file=sys.stderr)
        time.sleep(600)

def _config_noticias():
    import manual
    try:
        c = manual.cargar(ruta("config.json"))
    except Exception:  # noqa: BLE001        config.json no válida: se lee tal cual, con los defectos de «noticias»
        from configuracion import DEFECTOS
        c = leer_json("config.json", {}) or {}
        c = dict(c, noticias=dict(DEFECTOS["noticias"], **(c.get("noticias") or {})))
    return c


def _monedas_seguidas(c):
    """Monedas del bot (posiciones abiertas), de la agresiva (abiertas) y del piloto: para marcar las noticias «tuyas»."""
    bot = leer_json("panel_datos.json", {}) or {}
    propias = {str(p.get("moneda")) for p in bot.get("posiciones") or [] if p.get("moneda")}
    ag = leer_json("agresiva_estado.json", {}) or {}
    abiertas = ag.get("abiertas") or {}
    filas = abiertas.values() if isinstance(abiertas, dict) else abiertas
    agresiva = {str(x.get("coin")) for x in filas if isinstance(x, dict) and x.get("coin")}
    piloto = {str(m) for m in (c.get("piloto_real") or {}).get("mercados") or [] if m and m != "*"}
    quitar_k = lambda xs: {x[1:] if x.startswith("k") and x[1:].isupper() else x for x in xs}  # kPEPE -> PEPE
    return {"posiciones": quitar_k(propias), "agresiva": quitar_k(agresiva), "piloto": quitar_k(piloto)}


def _cfg_inteligencia(cfg):
    """noticias.inteligencia con los defectos fusionados (también si config.json trae el bloque a medias)."""
    from configuracion import DEFECTOS
    base = DEFECTOS["noticias"]["inteligencia"]
    dado = (cfg or {}).get("inteligencia") or {}
    out = dict(base, **{k: v for k, v in dado.items() if not isinstance(v, dict)})
    for k in ("anomalias", "stablecoins", "alertas"):
        out[k] = dict(base[k], **(dado.get(k) or {}))
    return out


def _posiciones_bot():
    bot = leer_json("panel_datos.json", {}) or {}
    return [{"moneda": p.get("moneda"), "lado": p.get("lado")} for p in bot.get("posiciones") or [] if p.get("moneda")]


def pasada_noticias(c, ahora=None, dormir=time.sleep):
    """Una pasada del centro de inteligencia (05/12/2026). Orden: descubrir (RSS por cadencia) -> agrupar y puntuar
    (inteligencia, sin IA) -> IA ligera solo para lo relevante -> análisis profundo de lo que lo pide -> volver a puntuar
    -> evaluación cada evaluar_cada_min. Todo escribe en registro/noticias/; nada del bot lo lee para decidir."""
    import liga
    import noticias
    import noticias_ia
    import inteligencia
    cfg = c.get("noticias") or {}
    ci = _cfg_inteligencia(cfg)
    seg = _monedas_seguidas(c)
    seguidas = sorted(set().union(*seg.values()))
    noticias.actualizar(AQUI, universo=seguidas, apagadas=tuple(cfg.get("fuentes_apagadas") or ()),
                        respetar_cadencia=True)
    if not ci.get("activa", True):
        noticias_ia.analizar(AQUI, noticias.leer_estado(AQUI).get("noticias") or [], cfg.get("ia") or {},
                             prioridad=seguidas, precios=liga.PreciosArchivo(os.path.join(AQUI, "datos_archivo")))
        return {"inteligencia": "apagada"}
    horas = liga.PreciosArchivo(os.path.join(AQUI, "datos_archivo"))
    datos = inteligencia.DatosGrabados(os.path.join(AQUI, "datos_mercado"))
    r = inteligencia.procesar(AQUI, ahora, ci, horas, datos, seguidas, _posiciones_bot())
    ia_cfg = dict((cfg.get("ia") or {}))
    hubo = noticias_ia.analizar(AQUI, noticias.leer_estado(AQUI).get("noticias") or [], ia_cfg, prioridad=seguidas,
                                precios=horas, relevantes=r["relevantes"], dormir=dormir)
    paquetes = [p for p in (inteligencia.para_informe(AQUI, i, ahora, horas, datos)
                            for i in r["pide_informe"][:int(ia_cfg.get("informes_por_pasada", 1))]) if p]
    if paquetes:
        noticias_ia.informar(AQUI, paquetes, ia_cfg, ahora, dormir=dormir,
                             pausa_inicial=bool((hubo or {}).get("consultas")))
        inteligencia.procesar(AQUI, ahora, ci, horas, datos, seguidas, _posiciones_bot(), red=False)
    ahora_ = time.time() if ahora is None else ahora
    ev = inteligencia.leer_json(AQUI, inteligencia.EVALUACION, {})
    if ahora_ - (ev.get("ts") or 0) >= float(ci.get("evaluar_cada_min", 30)) * 60:
        est_ia = noticias_ia.leer_estado(AQUI)
        inteligencia._guardar(AQUI, inteligencia.EVALUACION,
                              inteligencia.evaluar(AQUI, horas, datos, ahora_, est_ia.get("consumo_dias") or []))
    return r


def bucle_noticias():
    """Noticias (03/12/2026) y centro de inteligencia (05/12/2026): cada noticias.intervalo_min (5 por defecto) una
    pasada (pasada_noticias). Solo escribe registro/noticias/; nada del bot lo lee para decidir. Un fallo se anota y se
    sigue."""
    time.sleep(10)
    while True:
        espera = 300
        try:
            c = _config_noticias()
            cfg = c.get("noticias") or {}
            espera = max(300, int(float(cfg.get("intervalo_min", 5)) * 60))
            if cfg.get("activa", True):
                pasada_noticias(c)
        except Exception as e:  # noqa: BLE001
            print(f"Noticias: {ocultar_secretos(str(e))[:200]}", file=sys.stderr)
        time.sleep(espera)


def datos_noticias():
    """/api/noticias: las últimas noticias guardadas (registro/noticias/estado.json), con las monedas «tuyas» marcadas y
    lo que hizo el precio antes y después (velas de 1 h archivadas). Solo lectura."""
    import liga
    import noticias
    import noticias_ia
    c = _config_noticias()
    cfg = c.get("noticias") or {}
    est = noticias.leer_estado(AQUI)
    est_ia = noticias_ia.leer_estado(AQUI)
    analisis = est_ia.get("analisis") or {}
    seg = _monedas_seguidas(c)
    precios = liga.PreciosArchivo(os.path.join(AQUI, "datos_archivo"))
    ahora = time.time()
    filas = []
    # F3-03 (A3-I-010): ninguna fuente pasa del 40 % de lo que se enseña.
    vistas, reparto = noticias.equilibrar([n for n in (est.get("noticias") or []) if isinstance(n, dict)], 150)
    for n in vistas:
        m = set(n.get("monedas") or [])
        try:
            reac = noticias.reaccion(n, precios, ahora)
        except Exception:  # noqa: BLE001
            reac = None
        ia = analisis.get(n.get("id"))
        filas.append(dict(n, reaccion=reac, ia=ia if ia and not ia.get("sin_respuesta") else None,
                          en_posicion=sorted(m & seg["posiciones"]),
                          en_agresiva=sorted(m & seg["agresiva"]), en_piloto=sorted(m & seg["piloto"])))
    return {"ts": est.get("ts"), "ahora": ahora, "activa": bool(cfg.get("activa", True)),
            "intervalo_min": cfg.get("intervalo_min", 15), "noticias": filas,
            "fuentes": est.get("fuentes") or {}, "reparto": reparto,
            "lista_fuentes": [{"id": f["id"], "nombre": f["nombre"], "idioma": f["idioma"]} for f in noticias.FUENTES],
            "seguidas": {k: sorted(v) for k, v in seg.items()},
            "ia_estado": noticias_ia.resumen(AQUI, cfg.get("ia") or {}, ahora),
            "marcador_ia": _marcador_ia(est_ia, precios, ahora),
            "nota": "Las noticias son de fuentes públicas y se muestran tal cual. «Lo que hizo el precio» es lo que se "
                    "movió, no la prueba de que la noticia lo causara. El análisis de la IA (también su postura de compra, "
                    "venta o esperar) es una opinión: puede equivocarse, su acierto se mide en «Marcador» y nada de esto "
                    "decide operaciones."}


def datos_inteligencia(max_eventos=200):
    """/api/inteligencia (05/12/2026): acontecimientos con sus fuentes, puntuaciones, estado e historial, el análisis
    profundo (todas sus versiones), las alertas, el calendario, el contexto de riesgo en sombra y la evaluación. Solo
    lectura de registro/noticias/ (lo escribe bucle_noticias)."""
    import inteligencia as intel
    import noticias
    import noticias_ia
    ahora = time.time()
    c = _config_noticias()
    cfg = c.get("noticias") or {}
    est = intel.leer_json(AQUI, intel.ESTADO, {})
    est_ia = noticias_ia.leer_estado(AQUI)
    informes = est_ia.get("informes") or {}
    analisis = est_ia.get("analisis") or {}
    seg = _monedas_seguidas(c)
    tuyas = seg["posiciones"] | seg["agresiva"]
    orden = {"critico": 4, "alto": 3, "moderado": 2, "bajo": 1, "irrelevante": 0}
    eventos = list((est.get("eventos") or {}).values())
    eventos.sort(key=lambda e: (e.get("estado") not in ("resuelto", "archivado"), orden.get(e.get("nivel_impacto"), 0),
                                max((e.get("puntuaciones") or {}).get("impacto", 0),
                                    (e.get("puntuaciones") or {}).get("sistemico", 0)),
                                e.get("actualizado_ts") or 0), reverse=True)
    filas = []
    for e in eventos[:max_eventos]:
        versiones = informes.get(e["id"]) or []
        fs = sorted(e.get("fuentes") or (), key=lambda f: ((f.get("nivel") or 3), f.get("publicada_ts") or 0))
        filas.append({
            **{k: e.get(k) for k in ("id", "origen", "titulo", "titulo_es", "resumen_es", "categoria", "categorias",
                                     "monedas", "entidades", "tipo_hecho", "estado", "puntuaciones", "nivel_impacto",
                                     "verificacion", "primera_publicacion_ts", "deteccion_ts", "actualizado_ts",
                                     "programado", "relacionados", "reaccion", "direcciones", "horizonte", "anomalia",
                                     "depeg", "lectura", "pide_informe", "transferencia_exchange", "usd")},
            "categoria_nombre": intel.CATEGORIAS.get(e.get("categoria")),
            "historial": (e.get("historial") or [])[-20:],
            "fuentes": [dict(f, enlace=noticias.enlace_seguro(f.get("enlace"))) for f in fs[:12]],
            "n_fuentes": len(fs),
            "informe": versiones[-1] if versiones else None,
            "versiones": [{"version": v.get("version"), "ts": v.get("ts"), "motivo": v.get("motivo"),
                           "conclusion": (v.get("conclusion") or {}).get("texto"), "confianza": v.get("confianza")}
                          for v in versiones],
            "ia_ligera": intel.ia_ligera(e, analisis),
            "en_posicion": sorted(set(e.get("monedas") or ()) & tuyas),
        })
    alertas = intel._leer_jsonl(intel._ruta(AQUI, intel.ALERTAS))[-60:][::-1]
    ctx = intel.leer_json(AQUI, intel.CONTEXTO, {})
    estados = {}
    for e in eventos:
        estados[e.get("estado")] = estados.get(e.get("estado"), 0) + 1
    return {"ts": est.get("ts"), "ahora": ahora, "activa": bool((cfg.get("inteligencia") or {}).get("activa", True)),
            "acontecimientos": filas, "total": len(eventos), "por_estado": estados,
            "contexto": ctx, "alertas": alertas, "catalizadores": intel.catalizadores(ahora, 45),
            "calendario_cobertura": intel.cobertura_calendario(ahora, 45),
            "stablecoins": est.get("stablecoins") or {},
            "evaluacion": intel.leer_json(AQUI, intel.EVALUACION, {}),
            "ia_estado": noticias_ia.resumen(AQUI, cfg.get("ia") or {}, ahora),
            "criterios": intel.CRITERIOS, "categorias": intel.CATEGORIAS,
            "fuentes_info": [{"id": f["id"], "nombre": f["nombre"], "nivel": f.get("nivel"), "tipo": f.get("tipo"),
                              "cada_min": f.get("cada_min"), "idioma": f["idioma"]} for f in noticias.FUENTES]
            + [{"id": "datos_bot", "nombre": "Datos medidos por el bot (precio, interés abierto, funding, operaciones "
                                             "grandes)", "nivel": 1, "tipo": "dato", "cada_min": 5, "idioma": "—"},
               {"id": "defillama", "nombre": "DefiLlama · precio de las stablecoins", "nivel": 2, "tipo": "dato",
                "cada_min": (_cfg_inteligencia(cfg).get("stablecoins") or {}).get("cada_min", 15), "idioma": "—"},
               {"id": "calendario", "nombre": "Calendario FOMC e IPC (federalreserve.gov, bls.gov)", "nivel": 1,
                "tipo": "calendario", "cada_min": None, "idioma": "—"}],
            "nota": "Centro de inteligencia en MODO OBSERVACIÓN: clasifica, contrasta y mide; no decide operaciones. "
                    "Las puntuaciones siguen reglas escritas (ⓘ) que aún no están calibradas: la pestaña Evaluación "
                    "dice si sirven. Coincidir en el tiempo no prueba causa."}


def _marcador_ia(est_ia, precios, ahora):
    import noticias_ia
    try:
        return noticias_ia.marcador(est_ia.get("posturas") or [], precios, ahora)
    except Exception:  # noqa: BLE001
        return None


def tunel_sin_clave_efectivo(cfg_panel, clave):
    """CP-E14: panel.tunel_sin_clave (temporal) deja de valer en cuanto hay PANEL_PASSWORD: con contraseña, por el túnel
    siempre se pide (401), aunque la opción siga en config.json. Así poner la contraseña basta para cerrarlo."""
    return bool((cfg_panel or {}).get("tunel_sin_clave", False)) and not (clave or "").strip()


_PQN = {"clave": None, "valor": None}


def _por_que_no_cache(bot, vivo):
    """por_que_no_opera, recalculado como mucho una vez por minuto o cuando cambia el ledger (/api/datos se sondea)."""
    try:
        ops, _ = CACHE.obtener()
        clave = (CACHE.firma, bot.get("modo"), bool(bot.get("operando")), vivo, int(time.time() // 60))
        if clave != _PQN["clave"]:
            _PQN["valor"] = por_que_no_opera(bot.get("modo") or "simulado", ops, operando=bool(bot.get("operando")),
                                             vivo=vivo)
            _PQN["clave"] = clave
        return _PQN["valor"]
    except Exception:  # noqa: BLE001  (solo presentación: un fallo aquí no tumba /api/datos)
        return None


_LIM = {"clave": None, "valor": {}}


def limites_vigentes(modo):
    """F5-01 (A3-U-009): límites que rigen AHORA en el modo del bot (riesgo.limites_efectivos con la config y sus
    valores por defecto): en simulado con «piloto», 3 posiciones y 3 % de riesgo abierto. Para la tira de la cabecera
    («abiertas n/3 · riesgo x/3 %»). Solo informa; se relee como mucho una vez por minuto."""
    clave = (modo, int(time.time() // 60))
    if clave == _LIM["clave"]:
        return _LIM["valor"]
    try:
        import manual
        from riesgo import limites_efectivos
        c = manual.cargar(ruta("config.json"))
        if modo:
            c = dict(c, modo=modo)
        r = limites_efectivos(c)
        valor = {"max_posiciones": r.get("max_posiciones_abiertas"), "riesgo_abierto_max_pct": r.get("riesgo_abierto_max_pct"),
                 "riesgo_por_operacion_pct": r.get("riesgo_por_operacion_pct")}
    except Exception:  # noqa: BLE001  (solo presentación)
        valor = {}
    _LIM.update(clave=clave, valor=valor)
    return valor


def todos_los_datos():
    bot = leer_json("panel_datos.json", {})
    sistema = leer_json("estado_sistema.json", {})
    edad = time.time() - bot.get("ts", 0) if bot else None
    if bot.get("ballenas"):
        for b in bot["ballenas"]:
            b.pop("direccion_completa", None)      # en pantalla, enmascarada
            b["direccion"] = enmascarar_direccion(b.get("direccion", ""))
    return limpio({
        "ahora": time.time(),
        "bot": bot,
        "edad_datos_seg": edad,
        "bot_vivo": edad is not None and edad < ANTIGUEDAD_MAX_DATOS,
        "sistema_resumen": {"estado": (sistema.get("proceso") or {}).get("estado"), "latido_ts": sistema.get("latido_ts"),
                            "incidentes_activos": sistema.get("incidentes_activos")},
        "aprendizaje": datos_aprendizaje(),
        "cerradas": resumen_cerradas(bot.get("modo")),
        "por_que_no": _por_que_no_cache(bot, edad is not None and edad < ANTIGUEDAD_MAX_DATOS),
        "limites_vigentes": limites_vigentes(bot.get("modo")),
        "resultados_comandos": leer_json("comandos_resultado.json", {}),
        "cuentas": resumen_cuentas(bot, edad is not None and edad < ANTIGUEDAD_MAX_DATOS),
    })


def cuenta_completa(id_, pd=None, vivo=None):
    """Simplificación (18/12/2026): una cuenta con el modelo común de cuentas_panel (principal, agresiva o TMI).
    Cada cuenta es SEPARADA: nunca se suman sus saldos. Solo lectura."""
    import cuentas_panel
    if id_ == "agresiva":
        return cuentas_panel.agresiva(datos_agresiva())
    if id_ == "tmi":
        return cuentas_panel.tmi(leer_json("tmi_estado.json", {}))
    pd = leer_json("panel_datos.json", {}) if pd is None else pd
    if vivo is None:
        vivo = bool(pd.get("ts")) and time.time() - pd["ts"] < ANTIGUEDAD_MAX_DATOS
    modo = pd.get("modo") or "simulado"
    ops, _ = CACHE.obtener()
    desde = _ultima_puesta_a_cero() if modo == "simulado" else 0.0
    cerradas, _, _ = seleccion_cuenta(ops.values(), modo, desde)
    pd = dict(pd, limites_vigentes=limites_vigentes(modo))
    diaria = []
    try:
        with open(ruta(os.path.join("registro", "curva_valor.jsonl")), encoding="utf-8") as fh:
            for linea in fh:
                try:
                    diaria.append(json.loads(linea))
                except ValueError:
                    continue
    except OSError:
        pass
    return cuentas_panel.principal(pd, cerradas, _por_que_no_cache(pd, vivo), leer_json("config.json", {}),
                                   bot_vivo=vivo, curva_diaria=diaria)


def resumen_cuentas(pd=None, vivo=None):
    """Las tres tarjetas de la portada (sin la historia completa). Una cuenta que falla no tumba las otras."""
    import cuentas_panel
    salida = []
    for id_ in ("principal", "agresiva", "tmi"):
        try:
            if id_ == "agresiva":           # la portada no necesita la sombra (registro): basta el estado del motor
                c = cuentas_panel.agresiva(leer_json("agresiva_estado.json", {}))
            else:
                c = cuenta_completa(id_, pd, vivo)
            salida.append(cuentas_panel.resumen(c))
        except Exception as e:  # noqa: BLE001
            salida.append({"id": id_, "nombre": cuentas_panel.NOMBRES[id_][0], "error": str(e)[:200]})
    return salida


# ================================================================ feed «Señales en vivo»
LECTOR_FEED = LectorFeed(os.path.join(AQUI, "registro"))
SSE_DURACION_MAX = 300          # s: cada conexión SSE se cierra a los 5 min (el navegador reconecta solo, sin perder nada)
SSE_INTERVALO = 1.0             # s entre comprobaciones de eventos nuevos
SSE_LATIDO = 15                 # s entre comentarios de vida (para proxies/túneles)


def datos_feed(q):
    """Página incremental del feed. desde=<seq> -> eventos con seq mayor (orden creciente, sin duplicados).
    Sin 'desde' -> los últimos 'limite' (carga inicial). Incluye la frescura del bot para mostrar 'obsoleto'."""
    try:
        desde = int(_f(q, "desde", "-1"))
    except ValueError:
        desde = -1
    try:
        limite = max(1, min(1000, int(_f(q, "limite", "200"))))
    except ValueError:
        limite = 200
    evs, ultimo, primero, hay_mas = LECTOR_FEED.consulta(desde, limite, filtro_desde_parametros(q))
    panel = leer_json("panel_datos.json", {})
    return {"eventos": evs, "ultimo_seq": ultimo, "primer_seq_disponible": primero, "hay_mas": hay_mas,
            "perdidos": bool(desde >= 0 and primero and desde < primero - 1),
            "servidor_ts": time.time(), "bot_ts": panel.get("ts"),
            "bot_antiguedad_seg": round(time.time() - panel["ts"], 1) if panel.get("ts") else None,
            "obsoleto": not panel.get("ts") or time.time() - panel["ts"] > ANTIGUEDAD_MAX_DATOS}


# ================================================================ servidor
REGISTRO_ACCESO = None


def configurar_registro_acceso():
    global REGISTRO_ACCESO
    import logging
    from logging.handlers import RotatingFileHandler
    os.makedirs(ruta("logs"), exist_ok=True)
    lg = logging.getLogger("panel.acceso")
    lg.propagate = False
    if not lg.handlers:
        h = RotatingFileHandler(ruta(os.path.join("logs", "panel_acceso.log")), maxBytes=2_000_000, backupCount=3,
                                encoding="utf-8")
        h.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
        lg.addHandler(h)
    lg.setLevel(logging.INFO)
    REGISTRO_ACCESO = lg


def latido_panel():
    """Señal de vida del panel para que el bot (y comprobar.py) lo vigilen como proceso aparte."""
    while True:
        try:
            _escribir("panel_latido.json", {"ts": time.time(), "pid": os.getpid(), "peticiones": Manejador.peticiones,
                                            "errores": Manejador.errores})
        except OSError:
            pass
        time.sleep(30)


class Limite:
    def __init__(self, n, ventana):
        self.n, self.ventana, self.eventos = n, ventana, defaultdict(deque)
        self.bloqueo = threading.Lock()

    def permitir(self, clave):
        ahora = time.time()
        with self.bloqueo:
            q = self.eventos[clave]
            while q and ahora - q[0] > self.ventana:
                q.popleft()
            if len(q) >= self.n:
                return False
            q.append(ahora)
            return True


# F4-02 (A2-S-005): como mucho estas conexiones a la vez; las demás se cierran al llegar (no se crea un hilo por cada una).
MAX_CONEXIONES = 64


class ServidorPanel(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, *a, max_conexiones=MAX_CONEXIONES, **k):
        self._cupo = threading.BoundedSemaphore(max_conexiones)
        self.rechazadas = 0
        super().__init__(*a, **k)

    def process_request(self, request, client_address):
        if not self._cupo.acquire(blocking=False):
            self.rechazadas += 1
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except Exception:
            self._cupo.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._cupo.release()


class Manejador(BaseHTTPRequestHandler):
    # F4-02 (A2-S-005): una conexión que no manda nada (o se queda a medias) se cierra a los 30 s y suelta su hilo.
    timeout = 30
    clave = ""
    token = secrets.token_urlsafe(24)
    comandos_habilitados = True
    comandos_remotos = False
    tunel_sin_clave = False
    limite =Limite(MAX_POST_MINUTO, 60)
    server_version = "panel"
    sys_version = ""

    peticiones = 0
    errores = 0
    # F0-02 (auditoría integral 12/2026, A2-S-004): contraseñas incorrectas por ORIGEN, no por IP de conexión. Por el
    # túnel todas las peticiones llegan desde 127.0.0.1: con un solo contador, un ataque desde internet bloqueaba a
    # Roberto en su propio PC. Claves: "local" (este equipo, sin cabeceras de túnel), "tunel:<Cf-Connecting-Ip>" y la
    # IP para la red local.
    fallos_auth = {}
    # F0-04 (A2-S-001): nombres públicos admitidos en la cabecera Host (panel.hosts_permitidos), además de
    # 127.0.0.1 / localhost / [::1] con el puerto del panel. Frena el DNS rebinding.
    hosts_permitidos = ()

    def log_message(self, formato, *args):
        """Registro de accesos y errores (logs/panel_acceso.log). Sin cabeceras (ni credenciales ni token) y con
        secretos y direcciones ocultos."""
        Manejador.peticiones += 1
        try:
            texto = formato % args
        except (TypeError, ValueError):
            texto = str(formato)
        if " 5" in texto[-12:] or " 4" in texto[-12:]:
            Manejador.errores += 1
        if REGISTRO_ACCESO is not None:
            from feed import _limpiar
            REGISTRO_ACCESO.info("%s %s", self.client_address[0], _limpiar(texto))

    # ---------------------------------------------------- utilidades
    def es_local(self):
        ip = self.client_address[0]
        por_tunel = any(self.headers.get(h) for h in ("X-Forwarded-For", "Cf-Connecting-Ip", "X-Real-Ip", "Forwarded"))
        return ip in ("127.0.0.1", "::1") and not por_tunel

    def via_tunel(self):
        """La petición llega por el túnel de Cloudflare: desde este equipo y con Cf-Ray y Cf-Connecting-Ip."""
        return (self.client_address[0] in ("127.0.0.1", "::1") and bool(self.headers.get("Cf-Ray"))
                and bool(self.headers.get("Cf-Connecting-Ip")))

    def clave_freno(self):
        """F0-02: de quién son los intentos fallidos. El local tiene su propio cupo; el túnel se cuenta por la IP real
        que da Cloudflare (solo se cree si la petición viene del túnel); lo demás, por la IP de conexión."""
        if self.es_local():
            return "local"
        if self.via_tunel():
            return "tunel:" + self.headers.get("Cf-Connecting-Ip", "").strip()[:64]
        if self.client_address[0] in ("127.0.0.1", "::1"):
            return "proxy"                  # cabeceras de proxy sin las de Cloudflare: un cupo común, nunca el local
        return self.client_address[0]

    def host_valido(self):
        """F0-04: la cabecera Host tiene que ser este equipo (con el puerto del panel), un nombre de
        panel.hosts_permitidos o, con el panel en la red local, su IP. Por el túnel ya enruta Cloudflare por nombre:
        y una petición con cabeceras de túnel nunca es «local» (solo lectura sin contraseña)."""
        if self.via_tunel():
            return True
        host = (self.headers.get("Host") or "").strip().lower()
        puerto = self.server.server_address[1] if getattr(self, "server", None) else 8080
        validos = {f"{n}:{puerto}" for n in ("127.0.0.1", "localhost", "[::1]")}
        if puerto == 80:
            validos |= {"127.0.0.1", "localhost", "[::1]"}
        for n in self.hosts_permitidos or ():
            n = str(n).strip().lower()
            if n:
                validos |= {n, f"{n}:{puerto}"} if ":" not in n else {n}
        return host in validos

    def _rechazar_host(self):
        self._enviar(400, json.dumps({"error": "Host no permitido. Entra por http://localhost:<puerto> o añade el "
                                               "nombre a panel.hosts_permitidos en config.json."}),
                     "application/json; charset=utf-8")

    def _autorizado(self):
        if not self.clave:
            # Sin contraseña solo se admite este mismo equipo y SIN cabeceras de proxy/túnel. Que el servidor escuche
            # en 127.0.0.1 no basta: un túnel (Cloudflare, ngrok, proxy inverso) entrega peticiones de fuera como si
            # fueran locales, y tener túnel NO implica tener Cloudflare Access. Esas cabeceras no se pueden verificar
            # aquí (cualquiera puede enviarlas), así que con ellas y sin PANEL_PASSWORD se rechaza.
            # Excepción TEMPORAL y explícita (panel.tunel_sin_clave = true en config.json): se admite el túnel sin
            # contraseña, como antes de la auditoría, pero en SOLO LECTURA (puede_mandar exige equipo local o clave).
            if self.es_local() or self.tunel_sin_clave:
                return True
            self._json(403, {"error": "Acceso remoto sin PANEL_PASSWORD: rechazado. Pon PANEL_PASSWORD en .env (y usa "
                                      "un túnel cifrado o VPN)."})
            return False
        ip = self.clave_freno()
        fallos = [t for t in Manejador.fallos_auth.get(ip, []) if time.time() - t < 300]
        if len(fallos) >= 10:
            # Demasiados intentos fallidos desde esa IP en 5 min: se frena (Basic no tiene bloqueo propio).
            self._enviar(429, json.dumps({"error": "Demasiados intentos. Espera unos minutos."}),
                         "application/json; charset=utf-8", {"Retry-After": "300"})
            return False
        cab = self.headers.get("Authorization", "")
        if cab.startswith("Basic "):
            try:
                _, pw = base64.b64decode(cab[6:]).decode().split(":", 1)
                if hmac.compare_digest(pw.encode(), self.clave.encode()):
                    return True
            except Exception:  # noqa: BLE001
                pass
            Manejador.fallos_auth[ip] = (fallos + [time.time()])[-20:]
        self.send_response(401)
        self.send_header("WWW-Authenticate", 'Basic realm="Panel del bot", charset="UTF-8"')
        self.send_header("Content-Length", "0")
        self.end_headers()
        return False

    def _enviar(self, codigo, cuerpo, tipo, extra=None, csp=CSP_WEB, cache="no-store"):
        datos = cuerpo.encode("utf-8") if isinstance(cuerpo, str) else cuerpo
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(datos)))
        # Datos y páginas: no-store. Assets estáticos del panel nuevo: no-cache (se revalidan; no son privados).
        self.send_header("Cache-Control", cache)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", csp)
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(datos)

    def _json(self, codigo, obj):
        self._enviar(codigo, json.dumps(obj, default=str, ensure_ascii=False), "application/json; charset=utf-8")

    # ---------------------------------------------------- GET
    def pagina_permitida(self):
        """F0-04: la página que lleva el token solo se entrega a una navegación o a una petición del mismo origen
        (nunca a un fetch de otra web). Sin cabeceras Sec-Fetch (navegadores antiguos, curl) se admite."""
        origen = self.headers.get("Origin")
        if origen is not None and not self._origen_valido():
            return False
        sitio, modo = self.headers.get("Sec-Fetch-Site"), self.headers.get("Sec-Fetch-Mode")
        return sitio in (None, "none", "same-origin") or modo == "navigate"

    def do_GET(self):
        if not self.host_valido():
            return self._rechazar_host()
        if not self._autorizado():
            return
        url = urlparse(self.path)
        q = parse_qs(url.query)
        try:
            nuevo = os.path.join(DIR_WEB, "index.html")
            if url.path == "/" and not self.pagina_permitida():
                return self._enviar(403, "Petición de otro origen: abre el panel directamente.",
                                    "text/plain; charset=utf-8")
            if url.path == "/":
                if not os.path.isfile(ruta(nuevo)):
                    return self._enviar(503, "Falta panel_web/index.html: el panel no está instalado.",
                                        "text/plain; charset=utf-8")
                with open(ruta(nuevo), encoding="utf-8") as f:
                    html = f.read().replace("{{TOKEN}}", self.token)
                    html = html.replace("{{SOLO_LECTURA}}", "0" if self.puede_mandar() else "1")
                    html = html.replace('"/assets/', f'"/assets/v-{version_web()}/')
                self._enviar(200, html, "text/html; charset=utf-8", csp=CSP_WEB)
            elif url.path.startswith("/assets/"):
                a = asset_web(url.path)
                if a is None:
                    return self._enviar(404, "No encontrado", "text/plain; charset=utf-8")
                with open(a[0], "rb") as f:
                    self._enviar(200, f.read(), a[1], csp=CSP_WEB, cache="no-cache")
            elif url.path == "/api/datos":
                self._json(200, todos_los_datos())
            elif url.path == "/api/operaciones":
                if _f(q, "formato") == "csv":
                    nombre = f"operaciones-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M')}.csv"
                    self._enviar(200, csv_operaciones(q), "text/csv; charset=utf-8",
                                 {"Content-Disposition": f'attachment; filename="{nombre}"'})
                else:
                    self._json(200, limpio(pagina_operaciones(q)))
            elif url.path == "/api/operacion":
                d = detalle_operacion(_f(q, "id"))
                self._json(200 if d else 404, limpio(d) if d else {"error": "operación no encontrada"})
            elif url.path == "/api/objetivo":
                bot, ver = datos_veredicto()
                # P01-T06: resumen calculado por código (sin IA), con su fuente.
                desde = _ultima_puesta_a_cero() if bot.get("modo") == "simulado" else None
                filas = filas_informe(bot.get("modo"), desde)                 # F1-06: la misma regla que Inicio
                resumen = {"alarmas_activas": [], "revisiones": [], "marcador": None, "consumo": None,
                           "max_consultas_dia": None, "esceptico": None}
                pos = bot.get("posiciones") or []
                latente = None if any(p.get("pnl_no_realizado") is None for p in pos) else sum(p["pnl_no_realizado"] for p in pos)
                self._json(200, limpio(dict(resumen, veredicto=ver,
                                            analista=veredicto.resumen_determinista(filas, desde=desde),
                                            periodos=veredicto.historial(AQUI),
                                            semanas=veredicto.semanas_desde(filas_cerradas(bot.get("modo")), latente))))
            elif url.path == "/api/ampliaciones":
                self._json(200, limpio(resumen_ampliaciones()))
            elif url.path == "/api/proceso":
                self._json(200, limpio(resumen_proceso(leer_json("panel_datos.json", {}).get("modo") or "simulado")))
            elif url.path == "/api/vias":
                self._json(200, limpio(resumen_vias(leer_json("panel_datos.json", {}).get("modo") or "simulado")))
            elif url.path == "/api/piloto":
                self._json(200, limpio(resumen_piloto()))
            elif url.path == "/api/cuenta":      # 18/12/2026: una cuenta completa (principal, agresiva o tmi); solo lectura
                id_ = _f(q, "id", "principal")
                if id_ not in ("principal", "agresiva", "tmi"):
                    self._json(404, {"error": "cuenta desconocida"})
                else:
                    self._json(200, limpio(cuenta_completa(id_)))
            elif url.path == "/api/agresiva":    # lo escribe el motor de la cuenta agresiva (proceso aparte); aquí solo se lee
                self._json(200, limpio(datos_agresiva()))
            elif url.path == "/api/noticias":    # RSS públicos que descarga este proceso (bucle_noticias); solo lectura
                self._json(200, limpio(datos_noticias()))
            elif url.path == "/api/inteligencia":   # acontecimientos, alertas, contexto en sombra y evaluación; solo lectura
                self._json(200, limpio(datos_inteligencia()))
            elif url.path == "/api/liga":        # P13: la escribe el bot; aquí solo se lee (ningún comando)
                self._json(200, limpio(datos_liga()))
            elif url.path == "/api/carry":       # lo escribe el motor del carry; aquí solo se lee
                self._json(200, limpio(datos_carry()))
            elif url.path == "/api/velas":
                d = velas_moneda(q)
                self._json(200 if d else 400, d if d else {"error": "moneda o intervalo no válidos"})
            elif url.path == "/api/observabilidad":
                self._json(200, limpio(datos_observabilidad(q)))
            elif url.path == "/api/taller":
                self._json(200, limpio(revision_taller()))
            elif url.path == "/api/diagnostico":
                self._enviar(200, json.dumps(diagnostico(), indent=1, ensure_ascii=False, default=str),
                             "application/json; charset=utf-8",
                             {"Content-Disposition": 'attachment; filename="diagnostico-bot.json"'})
            elif url.path == "/api/feed":
                self._json(200, datos_feed(q))
            elif url.path == "/api/feed/tipos":
                self._json(200, TIPOS_FEED)
            elif url.path == "/api/feed/stream":
                self._sse(q)
            elif url.path == "/api/config":
                esq, _ = esquema_config()
                esq["puede_editar"] = self.puede_mandar()
                self._json(200, esq)
            elif url.path == "/api/config/historial":
                self._json(200, {"cambios": config_panel.historial(AQUI)})
            elif url.path == "/api/estrategia":
                d = detalle_estrategia(_f(q, "clave"))
                self._json(200, d) if d else self._json(404, {"error": "estrategia desconocida"})
            elif url.path == "/api/laboratorio":
                self._json(200, dict(resumen_laboratorio(), operativas=limpio(estrategias_operativas())))
            elif url.path == "/api/caso":
                d = detalle_caso(_f(q, "id"))
                self._json(200, d) if d else self._json(404, {"error": "caso no encontrado"})
            elif url.path == "/api/glosario":
                self._json(200, {k: {"titulo": t, "texto": x} for k, (t, x) in GLOSARIO.items()})
            elif url.path == "/api/resultado":
                self._json(200, leer_json("comandos_resultado.json", {}).get(_f(q, "id"), {"pendiente": True}))
            else:
                self._enviar(404, "No encontrado", "text/plain; charset=utf-8")
        except Exception as e:  # noqa: BLE001
            self._json(500, {"error": ocultar_secretos(str(e))})

    sse_activas = 0
    sse_max = 8
    sse_bloqueo = threading.Lock()

    def _sse(self, q):
        with Manejador.sse_bloqueo:
            if Manejador.sse_activas >= Manejador.sse_max:
                return self._json(503, {"error": "demasiadas conexiones en vivo; usa el sondeo"})
            Manejador.sse_activas += 1
        try:
            return self._sse_bucle(q)
        finally:
            with Manejador.sse_bloqueo:
                Manejador.sse_activas -= 1

    def _sse_bucle(self, q):
        """Server-Sent Events: empuja los eventos nuevos en cuanto el bot los escribe (comprueba cada segundo).
        Reanuda desde el cursor (?desde= o la cabecera Last-Event-ID) sin perder ni repetir eventos."""
        try:
            desde = int(self.headers.get("Last-Event-ID") or _f(q, "desde", "0"))
        except ValueError:
            desde = 0
        filtro = filtro_desde_parametros(q)
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Accel-Buffering", "no")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        inicio = latido = time.time()
        try:
            self.wfile.write(b"retry: 3000\n\n")
            self.wfile.flush()
            while time.time() - inicio < SSE_DURACION_MAX:
                evs, ultimo, _, _ = LECTOR_FEED.consulta(desde, 500, filtro)
                for ev in evs:
                    datos = json.dumps(ev, ensure_ascii=False, default=str)
                    self.wfile.write(f"id: {ev['seq']}\nevent: evento\ndata: {datos}\n\n".encode("utf-8"))
                    desde = ev["seq"]
                if not evs and ultimo > desde:
                    desde = ultimo           # hay eventos nuevos que no pasan el filtro: el cursor avanza igual
                if evs:
                    self.wfile.flush()
                if time.time() - latido >= SSE_LATIDO:
                    panel = leer_json("panel_datos.json", {})
                    estado = {"servidor_ts": time.time(), "bot_ts": panel.get("ts"), "ultimo_seq": ultimo}
                    self.wfile.write(f"event: estado\ndata: {json.dumps(estado)}\n\n".encode("utf-8"))
                    self.wfile.flush()
                    latido = time.time()
                time.sleep(SSE_INTERVALO)
        except (BrokenPipeError, ConnectionResetError, OSError):
            return

    # ---------------------------------------------------- POST
    def puede_mandar(self):
        # Desde fuera solo con contraseña: sin ella (túnel sin clave) el panel remoto nunca manda comandos.
        return self.comandos_habilitados and (self.es_local() or (self.comandos_remotos and bool(self.clave)))

    def _origen_valido(self):
        origen = self.headers.get("Origin")
        host = self.headers.get("Host", "")
        if origen is None:
            return self.headers.get("Sec-Fetch-Site") in (None, "same-origin")
        return origen in (f"http://{host}", f"https://{host}")

    def do_POST(self):
        if not self.host_valido():
            return self._rechazar_host()
        if not self._autorizado():
            return
        url = urlparse(self.path)
        if url.path not in ("/api/comando", "/api/incidente", "/api/config", "/api/config/restaurar"):
            return self._enviar(404, "No encontrado", "text/plain; charset=utf-8")
        if not hmac.compare_digest(self.headers.get("X-Panel-Token", ""), self.token):
            return self._json(403, {"ok": False, "error": "falta el token del panel (recarga la página)"})
        if not self._origen_valido():
            return self._json(403, {"ok": False, "error": "origen no permitido"})
        if not self.headers.get("Content-Type", "").startswith("application/json"):
            return self._json(415, {"ok": False, "error": "se esperaba JSON"})
        if not self.limite.permitir(self.client_address[0]):
            return self._json(429, {"ok": False, "error": "demasiadas acciones seguidas; espera un minuto"})
        try:
            largo = int(self.headers.get("Content-Length", 0))
        except ValueError:
            largo = -1
        maximo = MAX_CUERPO_CONFIG if url.path.startswith("/api/config") else MAX_CUERPO
        if largo < 0 or largo > maximo:
            return self._json(413, {"ok": False, "error": "petición demasiado grande"})
        try:
            cuerpo = json.loads(self.rfile.read(largo) or b"{}")
            if not isinstance(cuerpo, dict):
                raise ValueError
        except ValueError:
            return self._json(400, {"ok": False, "error": "JSON no válido"})
        if url.path == "/api/incidente":
            return self._reconocer(cuerpo)
        if not self.puede_mandar():
            return self._json(403, {"ok": False, "error": "panel en solo lectura desde fuera de este equipo "
                                                          "(panel.comandos_remotos = false)"})
        if url.path == "/api/config":
            return self._config(cuerpo)
        if url.path == "/api/config/restaurar":
            return self._restaurar(cuerpo)
        return self._comando(cuerpo)

    def _pedir_aplicar(self):
        orden = {"cmd": "/aplicarconfig", "id": secrets.token_hex(8), "ts": time.time()}
        pendientes = leer_json("comandos_panel.json", [])
        if not isinstance(pendientes, list):
            pendientes = []
        pendientes.append(orden)
        _escribir("comandos_panel.json", pendientes[-20:])
        return orden["id"]

    def _origen_txt(self):
        return "panel (este equipo)" if self.es_local() else "panel (remoto)"

    def _config(self, cuerpo):
        """Dos pasos: 'previsualizar' devuelve qué cambiaría (y si sube el riesgo) sin guardar; después se guarda
        con 'confirmar': true. Todo pasa por la lista blanca y la validación completa."""
        _, claves = esquema_config()
        try:
            actual = config_panel.conf.cargar(ruta("config.json"))
            nuevo, lista = config_panel.aplicar_cambios(actual, cuerpo.get("cambios"), claves)
        except config_panel.ErrorCambio as e:
            return self._json(400, {"ok": False, "errores": e.errores, "error": "; ".join(e.errores)})
        except config_panel.conf.ErrorConfig as e:
            return self._json(400, {"ok": False, "error": str(e)})
        if not cuerpo.get("confirmar"):
            return self._json(200, {"ok": True, "previsualizacion": True, "cambios": lista,
                                    "sube_riesgo": any(x.get("sube_riesgo") for x in lista)})
        copia = config_panel.guardar(AQUI, nuevo, lista, self._origen_txt())
        cid = self._pedir_aplicar()
        return self._json(202, {"ok": True, "id": cid, "cambios": lista, "copia_anterior": copia,
                                "mensaje": "Guardado. El bot lo valida y se reinicia para aplicarlo."})

    def _restaurar(self, cuerpo):
        _, claves = esquema_config()
        try:
            copia, lista, omitidas = config_panel.restaurar(AQUI, str(cuerpo.get("copia", ""))[:64], self._origen_txt(), claves)
        except config_panel.ErrorCambio as e:
            return self._json(400, {"ok": False, "error": "; ".join(e.errores)})
        cid = self._pedir_aplicar()
        # F1-08 (A2-S-003): solo la lista blanca; lo demás en que difería la copia se dice, no se aplica.
        aviso = (f" No se restauraron {len(omitidas)} ajuste(s) fuera de lo que el panel puede cambiar: "
                 + ", ".join(omitidas[:8]) + ("…" if len(omitidas) > 8 else "") + "." if omitidas else "")
        return self._json(202, {"ok": True, "id": cid, "cambios": lista, "copia_anterior": copia,
                                "no_restauradas": omitidas,
                                "mensaje": "Copia restaurada (solo lo que el panel puede cambiar). El bot la valida y se "
                                           "reinicia para aplicarla." + aviso})

    def _reconocer(self, cuerpo):
        if not self.puede_mandar():
            return self._json(403, {"ok": False, "error": "solo lectura"})
        inc_id = str(cuerpo.get("id", ""))[:64]
        datos = leer_json("incidentes.json", {"incidentes": []})
        ok = False
        for inc in datos["incidentes"]:
            if inc["id"] == inc_id and inc["estado"] == "activo":
                inc["estado"], ok = "reconocido", True
        if ok:
            pendientes = leer_json("incidentes_reconocidos.json", [])
            pendientes.append(inc_id)
            _escribir("incidentes_reconocidos.json", pendientes[-200:])
        return self._json(200 if ok else 404, {"ok": ok})

    def _comando(self, cuerpo):
        cmd = cuerpo.get("cmd")
        if cmd not in COMANDOS:
            return self._json(400, {"ok": False, "error": "comando no permitido"})
        datos = leer_json("panel_datos.json", {})
        orden = {"cmd": cmd, "id": secrets.token_hex(8), "ts": time.time()}
        if cmd in COMANDOS_TALLER and not self.es_local():
            return self._json(403, {"ok": False, "error": "los arreglos del taller solo se piden desde este equipo"})
        if cmd == "/cerrarbot":
            if datos.get("modo") == "shadow":
                return self._json(409, {"ok": False, "error": "SHADOW: órdenes deshabilitadas. Este modo no tiene "
                                                              "posiciones que cerrar."})
            alcance = sorted(p["moneda"] for p in datos.get("posiciones", []))
            pedido = cuerpo.get("alcance")
            if cuerpo.get("confirmacion") != CONFIRMACION_CIERRE:
                return self._json(400, {"ok": False, "error": f"escribe {CONFIRMACION_CIERRE} para confirmar",
                                        "alcance": alcance})
            if not isinstance(pedido, list) or sorted(str(x) for x in pedido) != alcance:
                return self._json(409, {"ok": False, "error": "las posiciones del bot han cambiado: revisa el alcance",
                                        "alcance": alcance})
            orden.update(confirmacion=CONFIRMACION_CIERRE, alcance=alcance)
        if cmd == "/revisarparada":
            # El bot vuelve a exigir la confirmación y comprueba que haya una parada activa.
            if cuerpo.get("confirmacion") != parada_experimental.CONFIRMACION:
                return self._json(400, {"ok": False, "error": f"escribe {parada_experimental.CONFIRMACION} para confirmar"})
            orden.update(args=[parada_experimental.CONFIRMACION])
        if cmd in ("/stopmanual", "/tpmanual"):
            # Stop u objetivo a mano de UNA posición del bot (solo simulado: lo vuelve a comprobar el bot, que además
            # valida el lado del precio y que el stop no sea más lejano que el inicial). El panel solo filtra la forma.
            if datos.get("modo") != "simulado":
                return self._json(409, {"ok": False, "error": "los ajustes manuales solo existen en modo SIMULADO"})
            moneda = str(cuerpo.get("moneda", ""))[:24]
            if moneda not in [p.get("moneda") for p in datos.get("posiciones", [])]:
                return self._json(409, {"ok": False, "error": f"{moneda or '?'}: no hay posición abierta del bot en esa moneda"})
            precio = cuerpo.get("precio")
            if precio is None and cmd == "/stopmanual":
                return self._json(400, {"ok": False, "error": "indica el precio del stop"})
            if precio is not None:
                try:
                    valido = not isinstance(precio, bool) and 0 < float(precio) < 1e12
                except (TypeError, ValueError):
                    valido = False
                if not valido:
                    return self._json(400, {"ok": False, "error": "el precio debe ser un número positivo"})
                precio = float(precio)
            orden.update(moneda=moneda, precio=precio)
        pendientes = leer_json("comandos_panel.json", [])
        if not isinstance(pendientes, list):
            pendientes = []
        pendientes.append(orden)
        _escribir("comandos_panel.json", pendientes[-20:])
        return self._json(202, {"ok": True, "id": orden["id"], "mensaje": "enviado al bot; espera su confirmación"})


def _escribir(nombre, datos):
    tmp = ruta(nombre + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(datos, f)
    reemplazar(tmp, ruta(nombre))


def ip_local():
    """IP del equipo en la red de casa (no envía nada por internet)."""
    import socket
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sk:
            sk.connect(("8.8.8.8", 80))
            return sk.getsockname()[0]
    except OSError:
        return None


def main():
    consola_utf8()
    try:
        from dotenv import load_dotenv
        load_dotenv(ruta(".env"))
    except ImportError:
        pass
    import cerrojo_real
    cerrojo_real.limpiar_credenciales(os.environ)      # P09-T03/P08-T05: el panel nunca necesita la wallet
    cfg = leer_json("config.json", {}).get("panel", {})
    host, puerto = cfg.get("host", "127.0.0.1"), int(cfg.get("puerto", 8080))
    Manejador.clave = os.getenv("PANEL_PASSWORD", "").strip()
    Manejador.comandos_habilitados = bool(cfg.get("comandos_habilitados", True))
    Manejador.comandos_remotos = bool(cfg.get("comandos_remotos", False))
    Manejador.tunel_sin_clave = tunel_sin_clave_efectivo(cfg, Manejador.clave)
    Manejador.hosts_permitidos = tuple(str(x) for x in (cfg.get("hosts_permitidos") or []))
    if host == "0.0.0.0" and ip_local():
        Manejador.hosts_permitidos += (ip_local(),)           # el panel en la wifi de casa: su IP también vale
    if Manejador.tunel_sin_clave:
        print("AVISO: panel.tunel_sin_clave = true -> por el túnel se entra SIN contraseña (solo lectura). "
              "Pon PANEL_PASSWORD en .env y quita esa opción en cuanto puedas.")
    if host not in ("127.0.0.1", "localhost", "::1"):
        # Fuera de este equipo el panel iría por HTTP SIN cifrar: la contraseña (Basic) viajaría legible.
        # Lo seguro es dejarlo en 127.0.0.1 y entrar por un túnel cifrado (Cloudflare Tunnel, ver la guía).
        if not Manejador.clave:
            raise SystemExit("El panel escucha fuera de tu equipo: pon PANEL_PASSWORD=... en .env antes de arrancarlo.")
        if not cfg.get("permitir_http_red", False):
            raise SystemExit("El panel solo admite 127.0.0.1 salvo que pongas panel.permitir_http_red = true en "
                             "config.json. Mejor: déjalo en 127.0.0.1 y usa un túnel cifrado (Cloudflare Tunnel). "
                             "Por HTTP directo la contraseña viaja SIN cifrar y no es seguro.")
        print("AVISO: panel por HTTP sin cifrar en la red local. La contraseña viaja legible; úsalo solo en tu red de "
              "confianza y nunca abras el puerto en el router.")
    configurar_registro_acceso()
    threading.Thread(target=latido_panel, daemon=True).start()
    threading.Thread(target=bucle_veredicto, daemon=True).start()
    threading.Thread(target=bucle_noticias, daemon=True).start()
    servidor = ServidorPanel((host, puerto), Manejador)
    if "--abrir" in sys.argv:
        import webbrowser
        threading.Timer(1.0, webbrowser.open, [f"http://localhost:{puerto}"]).start()
    print(f"Panel en http://localhost:{puerto}  (Ctrl+C para cerrar)")
    if host == "0.0.0.0":
        ip = ip_local()
        if ip:
            print(f"Desde otro equipo de tu wifi: http://{ip}:{puerto}  (pide PANEL_PASSWORD; solo lectura salvo "
                  f"panel.comandos_remotos)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
