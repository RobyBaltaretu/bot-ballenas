"""
Bot de trading para Hyperliquid — motor de señales propio, flujo de ballenas (investigación) y aprendizaje.

MODOS (config.json "modo"; ver configuracion.py):
  simulado  cuenta ficticia local con precios reales (paper). Es el modo por defecto.
  shadow    solo observa y registra lo que HABRÍA hecho. No crea cliente de órdenes ni necesita claves.
  real      dinero real, solo en una SUBCUENTA dedicada, con habilitación explícita en config y entorno,
            estrategias promovidas por una persona (promocion.py) y los límites del piloto (piloto_real).

Cada ciclo:
  1. Concilia el registro del bot con la cuenta (posiciones, órdenes, stops). Lo que no es del bot es
     EXTERNO: se muestra, no se toca. Divergencias -> mercado congelado y alerta.
  2. Límites duros (pérdida diaria/semanal, caída, nº de operaciones), datos frescos, estado degradado...
     Cualquier bloqueo impide entradas nuevas; las abiertas se siguen gestionando.
  3. Gestiona las abiertas: tiempo máximo, sin pérdidas, stop dinámico (nuevo stop verificado antes de
     quitar el viejo).
  4. Señales nuevas -> filtros -> aprendizaje -> promoción (real) -> tamaño por riesgo -> límites agregados
     -> apertura con CLOID y verificación. Todo queda en el ledger (registro/ledger.jsonl).

Uso:
  python bot.py                     arrancar
  python bot.py --validar-config    solo comprobar la configuración (no conecta, no opera)
  python bot.py --migrar-config     pasar config.json al formato actual (con copia de seguridad)
Parar: Ctrl+C (o señal del sistema): deja de abrir, guarda el estado y conserva los stops en el exchange.
"""

import argparse
import json
import logging
import math
import os
import re
import signal
import sys
import threading
import time
from collections import deque
from datetime import datetime, timezone

import requests
from dotenv import load_dotenv

import cartera_funding as cartera
import configuracion as conf
import cerrojo_real
import curva_valor
import estados_estrategia
import alertas
import experimentos
import laboratorio_semanal
import revisiones
import liga as liga_mod
import liga_politica
import parada_experimental
import preregistro
import vigilancia
from aprendizaje import Memoria
from ballenas import FlujoBallenas, moneda_valida
import archivo as archivo_mod
import conciliacion_pnl
from archivo import Archivo
from cerebro_vivo import CerebroVivo
from contexto_externo import ContextoExterno
from compat import consola_sin_seleccion, consola_utf8, evitar_suspension, reemplazar
from ejecucion import Ejecutor, EjecutorShadow, ErrorShadow
from estrategia import correlacion, costes, factor_capital
from feed import Feed
from gestor import Gestor, leer_cuenta, nombre_op, salida_atascada
from instancia import BloqueoInstancia, InstanciaDuplicada
from ledger import Ledger, nuevo_trade_id
from limitador import Limitador
from mercado import Mercado
from motor import Motor
from notificaciones import ControlRuido, Telegram
from observabilidad import Sistema, configurar_logs, ocultar_secretos, traza_actual
from promocion import ErrorHuella, Registro, huella_segura, modelo_decisivo
from riesgo import (
    dimensionar_con_tramos,
    tramos_margen,
    riesgo_posicion,
    funding_adverso_frac,
    rebasar_capital,
    actualizar_ventanas,
    bloqueos_duros,
    beta,
    comprobar_agregados,
    costes_excesivos,
    dimensionar,
    exposicion,
    exposicion_beta,
    impacto_pct,
    limites_efectivos,
    suelo_emergencia,
    costes_fraccion,
    comprobar_salto,
    riesgo_salto,
    regla_de,
)
from seleccion import URL_LEADERBOARD, elegir_ballenas, monedas_liquidas
from senales import btc_alcista_en

AQUI = os.path.dirname(os.path.abspath(__file__))
RUTA_CONFIG = os.path.join(AQUI, "config.json")
RUTA_ESTADO = os.path.join(AQUI, "estado.json")
RUTA_MEMORIA = os.path.join(AQUI, "aprendizaje.json")
RAIZ_LIGA = AQUI          # P13: dónde viven liga_estado.json y registro/liga_eventos.jsonl (las pruebas lo cambian)
RUTA_PANEL = os.path.join(AQUI, "panel_datos.json")
RUTA_COMANDOS_PANEL = os.path.join(AQUI, "comandos_panel.json")
RUTA_RESULTADOS_COMANDOS = os.path.join(AQUI, "comandos_resultado.json")
RUTA_PAPEL = os.path.join(AQUI, "papel.json")
RUTA_BALLENAS = os.path.join(AQUI, "ballenas.json")
RUTA_ELEGIDA = os.path.join(AQUI, "estrategia_elegida.json")
DIR_MERCADO = os.path.join(AQUI, "datos_mercado")
DIR_REGISTRO = os.path.join(AQUI, "registro")
DIR_ARCHIVO = os.path.join(AQUI, "datos_archivo")
DIR_REINICIOS = os.path.join(AQUI, "archivo_reinicios")

log = logging.getLogger("bot")
log_op = logging.getLogger("bot.operaciones")     # trading: NO aparece en Observabilidad
log_sis = logging.getLogger("bot.sistema")
SALIDA_DEFINITIVA = 3      # el servicio NO reinicia el bot con este código (config mala, suelo de emergencia)
TIMEOUT_API_SEG = 20      # la librería de Hyperliquid no pone tiempo máximo: sin él, un corte de red colgó el bot 5 h
CICLO_COLGADO_SEG = 1200  # un ciclo normal tarda segundos y el más largo visto, unos 8 min (primer ciclo con 42 monedas)
PANEL_MUERTO_SEG = 300
SALIDA_REINICIO = 4       # reinicio ordenado pedido (p. ej. para aplicar una configuración nueva): reiniciar ya
COMANDOS_PERMITIDOS = ("/estado", "/pausa", "/reanudar", "/cerrarbot", "/informe", "/ayuda")
CONFIRMACION_CIERRE = "CERRAR-BOT"
ORIGEN_POR_MODO = {"simulado": "simulado", "shadow": "shadow", "real": "real"}
LIMITADOR = None          # limitador de peticiones compartido (lo crea crear_cliente)


class ErrorArranque(Exception):
    """Algo impide arrancar con seguridad (el bot se detiene ANTES de crear el cliente de órdenes)."""


# ================================================================ utilidades
def cargar_json(ruta, defecto):
    try:
        with open(ruta, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return defecto


class EstadoDanado(RuntimeError):
    pass


def cargar_estado_seguro(ruta=None):
    """P08-T04: estado.json dañado (corte de luz a mitad de escritura, disco...) -> se usa la última copia buena
    (.bak) y se conserva el dañado aparte; si tampoco hay copia válida, EstadoDanado: no se arranca a ciegas (las
    posiciones del bot pasarían por externas y quedarían sin gestionar)."""
    ruta = ruta or RUTA_ESTADO
    # F1-03 (A2-E-003): si un arranque anterior ya encontró el estado dañado (queda un «.danado-*») y desde entonces no
    # se ha vuelto a guardar ningún estado, NO se arranca con el estado vacío: antes el segundo arranque lo hacía y las
    # posiciones del bot pasaban por externas. Se usa la copia .bak si es válida; si no, se sigue sin arrancar.
    carpeta, nombre = os.path.split(ruta)
    try:
        danados = [f for f in os.listdir(carpeta or ".") if f.startswith(nombre + ".danado-")]
    except OSError:
        danados = []
    pendiente = bool(danados) and not os.path.exists(ruta)
    if not pendiente:
        try:
            return cargar_json(ruta, {})
        except ValueError:
            pass
    marca = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    if os.path.exists(ruta):
        try:
            os.replace(ruta, f"{ruta}.danado-{marca}")
        except OSError:
            pass
    try:
        e = cargar_json(ruta + ".bak", None)
    except ValueError:
        e = None
    if e is None:
        raise EstadoDanado(f"{os.path.basename(ruta)} está dañado y no hay copia válida (.bak): no arranco a ciegas. "
                           f"El dañado queda como {os.path.basename(ruta)}.danado-*. Para arrancar: restaura un "
                           f"{os.path.basename(ruta)} bueno o, si estás seguro de que el bot no tiene posiciones "
                           f"abiertas, mueve los {os.path.basename(ruta)}.danado-* a otra carpeta.")
    log_sis.warning("%s dañado: uso la última copia buena (.bak); el gestor reconcilia con la cuenta al arrancar.",
                    os.path.basename(ruta))
    return e


def guardar_estado_json(ruta, datos):
    """Como guardar_json, pero antes guarda la versión anterior VÁLIDA como .bak (P08-T04)."""
    import shutil
    try:
        with open(ruta, encoding="utf-8") as fh:
            json.load(fh)
        shutil.copy2(ruta, ruta + ".bak.tmp")          # F1-03: la copia también se escribe de forma atómica
        reemplazar(ruta + ".bak.tmp", ruta + ".bak")
    except (OSError, ValueError):
        pass
    guardar_json(ruta, datos)


def guardar_json(ruta, datos):
    tmp = ruta + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(datos, f, indent=2, default=str)
        f.flush()
        try:
            os.fsync(f.fileno())                        # F1-03: en disco antes de sustituir (corte de luz)
        except OSError:
            pass
    reemplazar(tmp, ruta)


def mercado_en_piloto(c, moneda):
    """¿Puede operar esta moneda el piloto real? "*" en piloto_real.mercados = todo el universo (como en simulado)."""
    mercados = (c.get("piloto_real") or {}).get("mercados") or []
    return "*" in mercados or moneda in mercados


def claves_estrategias(intervalos=("1h", "4h")):
    from senales import MODULOS, usa_intervalo
    return {f"{m}_{iv}" for m in MODULOS for iv in intervalos if usa_intervalo(m, iv)} | {"ballenas_1h", "liquidaciones_1h"}


def cargar_config(entorno=None, migrar_disco=True):
    """Lee config.json, lo migra si es de una versión anterior (con copia de seguridad) y lo valida.
    Cualquier problema -> conf.ErrorConfig (no se arranca)."""
    if migrar_disco:
        cambios = conf.migrar_archivo(RUTA_CONFIG)
        for cmb in cambios:
            log_sis.warning("Configuración migrada: %s", cmb)
    c, _ = conf.migrar(conf.cargar(RUTA_CONFIG))
    return conf.validar(c, entorno, modulos=claves_estrategias(("1h", "4h")))


# ================================================================ arranque seguro del modo real
def verificar_subcuenta(info, cfg, cuenta, agente):
    """El modo real solo puede operar una SUBCUENTA dedicada, con una API wallet (agente) de su cuenta maestra.
    Si la respuesta de Hyperliquid no tiene la forma esperada, se bloquea (falla cerrado)."""
    sub = cfg["real"]["subcuenta"].lower()
    if cuenta.lower() != sub:
        raise ErrorArranque("la cuenta del cliente de ejecución no coincide con real.subcuenta")
    try:
        rol = info.user_role(sub)
    except Exception as e:  # noqa: BLE001
        raise ErrorArranque(f"no pude comprobar el tipo de cuenta en Hyperliquid: {e}") from None
    if not isinstance(rol, dict) or rol.get("role") != "subAccount":
        raise ErrorArranque(f"la cuenta configurada no es una subcuenta (Hyperliquid dice: {str(rol)[:80]}). "
                            f"El modo real solo opera una subcuenta dedicada al bot.")
    maestra = str((rol.get("data") or {}).get("master", "")).lower()
    if not maestra.startswith("0x") or maestra == sub:
        raise ErrorArranque("no se pudo identificar la cuenta maestra de la subcuenta")
    try:
        rol_agente = info.user_role(agente.lower())
    except Exception as e:  # noqa: BLE001
        raise ErrorArranque(f"no pude comprobar la API wallet: {e}") from None
    if not isinstance(rol_agente, dict) or rol_agente.get("role") != "agent":
        raise ErrorArranque("la clave configurada no es una API wallet (agente). Nunca uses la clave de la wallet principal.")
    if str((rol_agente.get("data") or {}).get("user", "")).lower() != maestra:
        raise ErrorArranque("la API wallet no pertenece a la cuenta maestra de esta subcuenta")
    return maestra


def verificar_propiedad_inicial(info, cuenta, estado):
    """Antes de operar en real: todo lo que hay en la cuenta debe ser atribuible al registro del bot."""
    from gestor import conciliar
    snap = leer_cuenta(info, cuenta)
    inf = conciliar(estado.get("posiciones", {}), snap)
    problemas = []
    for p in inf["externas"]:
        problemas.append(f"posición externa en {p['moneda']}")
    for o in inf["ordenes_externas"]:
        problemas.append(f"orden externa {o['moneda']} (oid {o.get('oid')})")
    for d in inf["tam_mayor"] + inf["lado_distinto"]:
        problemas.append(f"posición de {d['moneda']} no coincide con el registro")
    return problemas


def estrategias_promovidas(cfg, promociones, motor, identidades=None):
    """Estrategias con 'real_habilitado' vigente para el código, la configuración y el modelo del cerebro actuales."""
    if identidades is None:
        from promocion import identidades_archivo
        identidades = identidades_archivo(os.path.join(AQUI, "cerebro_modelo.json"))
    out = []
    for e in motor.todas_las_estrategias():
        try:
            h = huella_segura(e, cfg, modelo=modelo_decisivo(cfg, e.get("intervalo"), identidades))
        except ErrorHuella:
            h = None
        if promociones.autorizada_real(e["clave"], h):
            out.append(e["clave"])
    return out


# ================================================================ bot
class Bot:
    def __init__(self, c, info, ejecutor, cuenta, url, tg, ledger, sistema, promociones, avisar_inicio=True):
        self.c = c
        self.modo = c["modo"]
        self.origen = ORIGEN_POR_MODO[self.modo]
        self.info, self.ej, self.cuenta, self.url = info, ejecutor, cuenta, url
        self.tg = tg or Telegram(None, None)
        self.ledger, self.sistema, self.promociones = ledger, sistema, promociones
        self._salidas_atascadas = set()       # F1-01: monedas con incidente «salida_atascada» abierto
        self.cs, self.f = c["salida"], c["filtros_entrada"]
        meta = info.meta()
        universo = meta["universe"]
        self.meta = {a["name"]: a for a in universo if not a.get("isDelisted")}
        self.tramos = tramos_margen(meta)            # apalancamiento máximo por tamaño de posición
        self.memoria = Memoria(RUTA_MEMORIA, c["aprendizaje"], c["salida"], costes(c),
                               desl_mercado=c["riesgo"]["deslizamiento_estimado_pct"] / 100)
        self._velas_sombras = {}                 # CP-M02: velas de 1 h archivadas, releídas una vez por hora y moneda
        self.estado = self._cargar_estado()
        papel = getattr(ejecutor, "ex", None)
        if self.modo == "simulado" and isinstance(getattr(papel, "d", None), dict):
            ajustes = papel.d.get("ajustes_capital") or []
            delta = rebasar_capital(self.estado, papel.d.get("saldo_inicial"), ajustes[-1]["ts"] if ajustes else None)
            if delta:
                log.info("Capital simulado ajustado en %+.2f USD: las referencias de día/semana/máximo se desplazan "
                         "igual (un depósito no es beneficio).", delta)
        self.parar = threading.Event()
        self.ballenas, self.ultima_seleccion = [], 0.0
        self.monedas = []
        self.flujo = FlujoBallenas()
        self.pos_ballenas, self.ballena_leida_ts, self.ballena_alta_ts = {}, {}, {}
        self.motor = Motor(c, logging.getLogger("bot.motor"), RUTA_ELEGIDA)
        self.mercado = Mercado(c, logging.getLogger("bot.mercado"), DIR_MERCADO)
        self.archivo = Archivo(DIR_ARCHIVO, c["archivo"], logging.getLogger("bot.archivo")) if c["archivo"]["activo"] else None
        # Binance y Bybit: SOLO datos públicos de mercado para informe e investigación (nunca opera allí).
        self.ctx_externo = ContextoExterno(c.get("contexto_externo"), DIR_MERCADO, logging.getLogger("bot.externo"))
        # El cerebro: desde ADR-001 (30/11/2026) solo MIDE (opina sobre cada candidata; lo que abre lo decide el estado de
        # la estrategia). F1-07: antes este comentario decía que era el único que decidía.
        self.cerebro = CerebroVivo(c.get("cerebro"), os.path.join(AQUI, "cerebro_modelo.json"), logging.getLogger("bot.cerebro"),
                                   modo=self.modo)
        # P13: liga de estrategias en sombra (liga.py). Su ÚNICO efecto sobre el bot es el nivel SIMULADO de cada
        # estrategia (estados_operativos), con los topes de liga_politica.limites_nivel; en real no cuenta. Si falla,
        # todo sigue en SOMBRA (cerrado por defecto).
        self.liga, self.liga_niveles, self._liga_ts, self.discrepancia_pnl = None, {}, 0.0, None
        self._iniciar_liga()
        self.gestor = None
        if self.modo != "shadow":
            self.gestor = Gestor(c, ejecutor, info, cuenta, ledger, self.estado, self.meta, log_op, self.origen,
                                 self.avisar, self.guardar, self.memoria)
            self.gestor.al_cerrar = self._evidencia_cierre
            self.gestor.al_abrir = self._al_abrir
        self._seleccion_pendiente, self._hilo_seleccion = None, None
        self._ultimo_despertar = 0.0
        self.despertar = threading.Event()
        self.ws_info, self.ws_subs, self.ws_ultimo_msg, self.ws_reintento = None, {}, None, 0.0
        self.ws_espera = 30.0
        self.mids, self.mids_ts, self.marks, self.marks_ts = {}, None, {}, {}
        self.reloj_desfase = None
        self.alertas = []                      # (ts, severidad, mensaje, trade_id) — operativas
        self.bloqueos = []
        self.conciliacion_ok = self.modo == "shadow"
        self.metricas = {"senales": 0, "aprobadas": 0, "abiertas": 0, "rechazadas": 0, "intenciones_shadow": 0}
        self.ultimo_riesgo = (False, ["arrancando"])
        self.latido_url, self.latido_ts, self.latido_hilo = "", 0.0, None
        self.vigilancia, self.vigilancia_ts = {}, 0.0
        # Feed de «Señales en vivo» (persistente, para el panel): recibe lo que el bot hace (vía el ledger) y lo que
        # observa del mercado y de las ballenas.
        self.feed = Feed(DIR_REGISTRO, c.get("feed"))
        if getattr(ledger, "observador", "no") is None:
            ledger.observador = self.feed.desde_ledger
        self.mercado.observador_grandes = self._feed_operacion_grande
        self.fuentes = {}                       # nombre -> True (ok) / False (perdida): para avisar solo en cambios
        self.fills_ballena_vistos = deque(maxlen=5000)
        self.ballena_fallos = {}                # ballena -> fallos de consulta seguidos
        self.ballena_pos_usd = {}               # ballena -> {moneda: tamaño con signo en USD} (posición OBSERVADA)
        self.ws_fills_recibidos = 0
        mi = self.motor.info_lab
        log_sis.info("Modo %s · estrategias: %s · %d con evidencia de laboratorio", self.modo.upper(), mi["fuente"],
                     mi["validadas"])

    # ------------------------------------------------------------ estado
    def _cargar_estado(self):
        e = cargar_estado_seguro(RUTA_ESTADO)
        if e.get("modo") and e["modo"] != self.modo:
            # Cambio de modo: lo del otro modo (saldo, posiciones, límites) no vale aquí. Se ARCHIVA, no se borra.
            marca = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            guardar_json(os.path.join(AQUI, f"estado-{e['modo']}-{marca}.json"), e)
            log_sis.warning("Cambio de modo %s -> %s: archivo el estado anterior y empiezo de cero (la memoria "
                            "de aprendizaje se conserva).", e["modo"], self.modo)
            e = {}
        e["modo"] = self.modo
        for k, v in (("posiciones", {}), ("enfriamiento", {}), ("perdidas_seguidas", 0), ("pausa_hasta", 0),
                     ("pausa_manual", False), ("shadow_abiertas", {})):
            e.setdefault(k, v)
        e.pop("visto", None)
        # Posiciones guardadas por versiones anteriores (sin trade_id ni CLOID): propiedad incierta.
        for m, d in list(e["posiciones"].items()):
            if "trade_id" not in d:
                e.setdefault("posiciones_legado", {})[m] = e["posiciones"].pop(m)
                log_sis.warning("%s: registro antiguo sin identificadores: queda como propiedad INCIERTA (no se toca).", m)
        return e

    def guardar(self):
        guardar_estado_json(RUTA_ESTADO, self.estado)

    def avisar(self, texto, severidad="info", trade_id=None):
        texto = ocultar_secretos(texto)
        if severidad in ("aviso", "error"):
            self.alertas.append((time.time(), severidad, texto, trade_id))
            del self.alertas[:-200]
        (log_op.error if severidad == "error" else log_op.warning if severidad == "aviso" else log_op.info)(texto)
        if severidad == "error":
            self.tg.error(texto[:40], "⚠️ " + texto, cada_min=10)
        else:
            self.tg.enviar(texto, severidad)

    # ------------------------------------------------------------ cuenta y precios
    # ------------------------------------------------------------ feed (panel «Señales en vivo»)
    def _fuente(self, nombre, ok, detalle=""):
        """Publica en el feed SOLO los cambios de estado de una fuente (perdida / recuperada)."""
        antes = self.fuentes.get(nombre)
        if antes == ok:
            return
        self.fuentes[nombre] = ok
        if antes is None and ok:
            return
        try:
            self.feed.publicar("fuente_recuperada" if ok else "fuente_perdida", fuente=nombre,
                               estado="ok" if ok else "perdida", detalle=detalle)
        except Exception:  # noqa: BLE001
            pass

    def _feed_operacion_grande(self, g):
        self.feed.publicar("operacion_grande", ts_exchange=g.get("t"), moneda=g.get("moneda"),
                           lado="compra" if g.get("lado") == "B" else "venta", fuente="websocket trades (público)",
                           precio=float(g["px"]) if g.get("px") else None, tipo_precio="trade", estado="observado",
                           detalle="operación agresiva grande: NO revela la posición neta de ninguna cuenta",
                           datos={"usd": g.get("usd"), "cuentas": [conf.enmascarar_direccion(x) for x in g.get("cuentas") or []]},
                           frescura_seg=round(time.time() - g["t"], 1) if g.get("t") else None)

    def leer_precios(self):
        t0 = time.time()
        try:
            self.mids = {k: float(v) for k, v in self.info.all_mids().items()}
            self.mids_ts = time.time()
            self.sistema.marcar("api_rest", "correcto", "precios leídos", latencia_ms=round((time.time() - t0) * 1000))
            self.sistema.marcar("datos_mercado", "correcto", f"{len(self.mids)} precios", ts_dato=self.mids_ts)
            self.sistema.resolver("api_rest", "precios")
            self._fuente("precios (API REST)", True)
        except Exception as e:  # noqa: BLE001
            self._fuente("precios (API REST)", False, f"no pude leer precios: {type(e).__name__}")
            self.sistema.marcar("api_rest", "fallido", f"no pude leer precios: {type(e).__name__}")
            self.sistema.incidente("api_rest", "precios", "error", f"fallo al leer precios: {e}",
                                   "Sin precios actuales el bot no puede decidir ni proteger bien.",
                                   "Comprueba la conexión a internet y el estado de Hyperliquid.")
            self.sistema.contadores["errores_api"] += 1
        viejos = bool(self.mids_ts) and time.time() - self.mids_ts > self.c["riesgo"]["datos_max_antiguedad_seg"]
        if viejos:
            self.sistema.marcar("datos_mercado", "desactualizado", f"precios de hace {time.time() - self.mids_ts:.0f} s")
        if viejos != getattr(self, "_precios_viejos", False):
            self._precios_viejos = viejos
            if viejos:
                self.feed.publicar("datos_obsoletos", fuente="precios", estado="obsoleto",
                                   frescura_seg=round(time.time() - self.mids_ts, 1),
                                   detalle="precios más viejos que el máximo: no se abren operaciones")

    def datos_frescos(self):
        return self.mids_ts is not None and time.time() - self.mids_ts <= self.c["riesgo"]["datos_max_antiguedad_seg"]

    def equity(self):
        """Valor de cuenta para calcular tamaños. En real se limita al capital del piloto."""
        if self.modo == "shadow":
            return self.c["shadow"]["saldo_teorico_usd"], self.c["shadow"]["saldo_teorico_usd"]
        cta = self.gestor.ultima_cuenta if self.gestor else None
        if cta is None:
            return None, None
        eq, libre = cta["equity"], cta["libre"]
        if self.modo == "real":
            tope = self.c["piloto_real"]["capital_max_usd"]
            eq, libre = min(eq, tope), min(libre, tope)
        return eq, libre

    # ------------------------------------------------------------ ballenas (opcional, aislado)
    def _post(self, cuerpo, peso):
        time.sleep(peso * 60 / 900)
        return self.info.post("/info", cuerpo)

    @staticmethod
    def _leaderboard():
        return requests.get(URL_LEADERBOARD, timeout=30).json().get("leaderboardRows", [])

    def _seleccionar(self):
        monedas = monedas_liquidas(self._post, self.c, log_sis)
        ballenas = elegir_ballenas(self.c, self._post, self._leaderboard, monedas, logging.getLogger("bot.ballenas"),
                                   RUTA_BALLENAS, archivar_en=os.path.join(DIR_ARCHIVO, "ranking_ballenas"))
        return monedas, ballenas

    def _aplicar_seleccion(self, monedas, ballenas):
        if not ballenas:
            self.sistema.marcar("ballenas", "degradado", "la selección no encontró ballenas; mantengo las anteriores")
            return
        self.monedas = [m for m in monedas if m in self.meta]
        ballenas = list(dict.fromkeys(self.motor.info_lab["ballenas_predictivas"] + ballenas))
        for b in ballenas:
            self.ballena_alta_ts.setdefault(b, time.time())
        self.ballenas = ballenas
        self.ultima_seleccion = time.time()
        log_sis.info("Siguiendo %d ballenas.", len(ballenas))
        self.actualizar_websocket()

    def actualizar_ballenas(self):
        cb = self.c["ballenas"]
        if not cb.get("activo", True):
            self.sistema.marcar("ballenas", "desactivado", "desactivado en config")
            return
        try:
            if self._seleccion_pendiente is not None:
                monedas, ballenas = self._seleccion_pendiente
                self._seleccion_pendiente = None
                self._aplicar_seleccion(monedas, ballenas)
            if self.ballenas and time.time() - self.ultima_seleccion < self.c["refrescar_ballenas_horas"] * 3600:
                return
            if self._hilo_seleccion is None or not self._hilo_seleccion.is_alive():
                def tarea():
                    try:
                        self._seleccion_pendiente = self._seleccionar()
                    except Exception as e:  # noqa: BLE001
                        self.sistema.incidente("ballenas", "seleccion", "aviso", f"falló la selección de ballenas: {e}",
                                               "Es una función opcional: el resto del bot sigue.",
                                               "Revisa la conexión; se reintentará sola.")
                self.ultima_seleccion = time.time()
                self._hilo_seleccion = threading.Thread(target=tarea, daemon=True)
                self._hilo_seleccion.start()
        except Exception as e:
            if cb.get("requerido"):
                raise
            self.sistema.marcar("ballenas", "fallido", f"{type(e).__name__}: {e}")

    def leer_ballenas(self):
        if not self.ballenas or not self.mids:
            if self.c["ballenas"].get("activo", True) and not self.ballenas:
                self.sistema.marcar("ballenas", "sin_datos", "todavía no hay ballenas seleccionadas")
            return
        ahora = time.time()
        precios = {m: px for m, px in self.mids.items() if moneda_valida(m)}
        fallos = 0
        for b in self.ballenas:
            # P01-T08: la reputación ya no veta ballenas (solo se describe en el panel).
            try:
                st = self.info.user_state(b)
            except Exception:  # noqa: BLE001
                fallos += 1
                self.ballena_fallos[b] = self.ballena_fallos.get(b, 0) + 1
                continue
            self.ballena_fallos[b] = 0
            pos = {}
            for p in st.get("assetPositions", []):
                szi = float(p["position"]["szi"])
                if szi:
                    pos[p["position"]["coin"]] = szi
            self.pos_ballenas[b] = {m: ("L" if s > 0 else "S") for m, s in pos.items()}
            self.ballena_pos_usd[b] = {m: round(s * precios[m]) for m, s in pos.items() if m in precios}
            minimo = self.c["feed"]["min_cambio_ballena_usd"]
            for m, delta, px in self.flujo.foto(ahora, b, pos, precios):
                if abs(delta) >= minimo:
                    self.feed.publicar("ballena_cambio_inferido", ts_recepcion=ahora, moneda=m,
                                       lado="aumenta largo / reduce corto" if delta > 0 else "aumenta corto / reduce largo",
                                       fuente="foto de posiciones (clearinghouseState)", precio=px, tipo_precio="mid",
                                       estado="inferido",
                                       detalle="cambio INFERIDO por diferencia entre dos fotos de posición; no es un fill",
                                       datos={"delta_usd": round(delta), "cuenta": conf.enmascarar_direccion(b)})
            self.ballena_leida_ts[b] = ahora
        self._fuente("ballenas (posiciones)", fallos < len(self.ballenas),
                     "no se pudo leer ninguna ballena" if fallos == len(self.ballenas) else "")
        if fallos == len(self.ballenas):
            self.sistema.marcar("ballenas", "fallido", "no se pudo leer ninguna ballena")
        elif fallos:
            self.sistema.marcar("ballenas", "degradado", f"{fallos} de {len(self.ballenas)} ballenas sin leer")
        else:
            self.sistema.marcar("ballenas", "correcto", f"{len(self.ballenas)} ballenas leídas", ts_dato=ahora)

    def _telemetria_externos(self):
        """P01-T03: disponibilidad y antigüedad de los datos externos en el momento de la señal (solo se registra)."""
        ahora = time.time()
        ultimas = [self.ballena_leida_ts.get(b, 0) for b in self.ballenas]
        ts_ext = getattr(self.ctx_externo, "ts", None)
        return {"ballenas_frescas": self.ballenas_frescas(), "ballenas_n": len(self.ballenas),
                "ballenas_antiguedad_s": round(ahora - max(ultimas)) if ultimas and max(ultimas) else None,
                "contexto_externo_activo": bool((self.c.get("contexto_externo") or {}).get("activo")),
                "contexto_externo_antiguedad_s": round(ahora - ts_ext) if ts_ext else None,
                "decide": False}

    def ballenas_frescas(self):
        lim = self.c["ballenas"]["datos_max_antiguedad_seg"]
        frescas = [b for b in self.ballenas if time.time() - self.ballena_leida_ts.get(b, 0) <= lim]
        return bool(self.ballenas) and len(frescas) >= max(1, len(self.ballenas) // 2)

    # ------------------------------------------------------------ websocket (opcional, con vigilancia)
    def _al_recibir_fill(self, msg):
        recibido = time.time()
        self.ws_ultimo_msg = recibido
        datos = msg.get("data") or {}
        if datos.get("isSnapshot"):
            return                         # la foto inicial es histórica: no son fills nuevos
        cuenta = conf.enmascarar_direccion(datos.get("user") or "")
        minimo = self.c["feed"]["min_fill_ballena_usd"]
        for f in datos.get("fills", []):
            fid = f.get("tid") or f"{f.get('oid')}-{f.get('time')}-{f.get('sz')}"
            if fid in self.fills_ballena_vistos:
                continue                    # deduplicado (reconexiones, mensajes repetidos)
            self.fills_ballena_vistos.append(fid)
            self.ws_fills_recibidos += 1
            try:
                usd = float(f.get("sz", 0)) * float(f.get("px", 0))
            except (TypeError, ValueError):
                continue
            if usd < minimo:
                continue
            self.feed.publicar("ballena_fill", ts_exchange=(f.get("time") or 0) / 1000 or None, ts_recepcion=recibido,
                               moneda=f.get("coin"), lado="compra" if f.get("side") == "B" else "venta",
                               fuente="websocket userFills", precio=float(f["px"]), tipo_precio="fill",
                               tam=float(f["sz"]), estado="observado",
                               frescura_seg=round(recibido - f["time"] / 1000, 1) if f.get("time") else None,
                               detalle=f.get("dir"), datos={"usd": round(usd), "cuenta": cuenta, "dir": f.get("dir"),
                                                            "crossed": f.get("crossed")})
        notional = sum(float(f.get("sz", 0)) * float(f.get("px", 0)) for f in datos.get("fills", []))
        if notional < self.c["ballenas"]["aumento_min_usd"] / 5 or time.time() - self._ultimo_despertar < 10:
            return
        self._ultimo_despertar = time.time()
        self.despertar.set()

    def _ws(self):
        if not self.c["tiempo_real"]["websocket"] or not self.url:
            return None
        if self.ws_info is None:
            if time.time() < self.ws_reintento:
                return None
            from hyperliquid.info import Info
            self.ws_info = Info(self.url, skip_ws=False, timeout=TIMEOUT_API_SEG)
            self.ws_ultimo_msg = time.time()
        return self.ws_info

    def actualizar_websocket(self):
        cfg = self.c["tiempo_real"]
        if not cfg["websocket"] or not self.url:
            self.sistema.marcar("websocket", "desactivado", "tiempo real desactivado en config")
            return
        try:
            if self._ws() is None:
                return
            objetivo = self.ballenas[: min(10, cfg["max_ballenas_ws"])]     # límite de Hyperliquid: 10 usuarios por IP
            for b in list(self.ws_subs):
                if b not in objetivo:
                    self.ws_info.unsubscribe({"type": "userFills", "user": b}, self.ws_subs.pop(b))
            for b in objetivo:
                if b not in self.ws_subs:
                    self.ws_subs[b] = self.ws_info.subscribe({"type": "userFills", "user": b}, self._al_recibir_fill)
        except Exception as e:  # noqa: BLE001
            self._reconectar_ws(f"no se pudo suscribir: {e}")

    def _reconectar_ws(self, motivo):
        """Cierra el websocket y programa la reconexión con espera creciente (30 s -> 10 min)."""
        try:
            if self.ws_info is not None and hasattr(self.ws_info, "disconnect_websocket"):
                self.ws_info.disconnect_websocket()
        except Exception:  # noqa: BLE001
            pass
        self.ws_info, self.ws_subs = None, {}
        self.mercado.subs = {}
        self.ws_reintento = time.time() + self.ws_espera
        self.ws_espera = min(self.ws_espera * 2, 600)
        self.sistema.contadores["reconexiones_ws"] += 1
        self.sistema.marcar("websocket", "degradado", f"reconectando: {motivo}")
        try:
            self.feed.publicar("reconexion", fuente="websocket", estado="reconectando", detalle=motivo)
        except Exception:  # noqa: BLE001
            pass
        self.sistema.incidente("websocket", "conexion", "aviso", f"websocket perdido: {motivo}",
                               "Sin tiempo real, el bot sigue consultando cada pocos segundos (algo más lento).",
                               "Se reconecta solo; si persiste, revisa la conexión a internet.")

    def vigilar_ws(self):
        if not self.c["tiempo_real"]["websocket"] or not self.url:
            return
        ultimo = max(self.ws_ultimo_msg or 0, getattr(self.mercado, "ultimo_mensaje", 0) or 0)
        if self.ws_info is not None and (self.ws_subs or self.mercado.subs):
            silencio = time.time() - ultimo
            if silencio > self.c["tiempo_real"]["silencio_max_seg"]:
                self._reconectar_ws(f"{silencio:.0f} s sin mensajes")
            else:
                self.ws_espera = 30.0
                self.sistema.marcar("websocket", "correcto", f"{len(self.ws_subs)} ballenas y {len(self.mercado.subs)} "
                                    f"mercados en tiempo real", ts_dato=ultimo)
                self.sistema.resolver("websocket", "conexion")
        elif self.ws_info is None and time.time() >= self.ws_reintento:
            self.actualizar_websocket()

    # ------------------------------------------------------------ bloqueos de entrada
    def _parada_experimental(self, equity):
        """P08-T03: estado de la parada experimental (persistido en el ledger) y, si salta un motivo nuevo, la activa."""
        if getattr(self, "_parada", None) is None:
            eventos, _ = self.ledger.leer()
            self._parada = parada_experimental.estado_parada(eventos)
        cp = getattr(self, "conciliacion_pnl", None) or {}
        m = parada_experimental.motivos(self.estado, equity, self.c, limites_efectivos(self.c), self.ej.degradado,
                                        {"fuera_de_tolerancia": cp.get("estado") == "diferencia",
                                         "diferencia_usd": cp.get("diferencia")}, modo=self.modo)
        self._parada["reconocidos"] = set(self._parada.get("reconocidos") or set()) & set(m)
        if not self._parada["activa"]:
            nuevas = parada_experimental.nuevos(m, self._parada["reconocidos"])
            if nuevas:
                motivos = {k: m[k] for k in nuevas}
                ev = parada_experimental.activar(self.ledger, self.origen, motivos)
                self._parada = {"activa": True, "desde": ev.get("ts"), "motivos": motivos, "reconocidos": set()}
                log_sis.error("PARADA EXPERIMENTAL: %s. Todo vuelve a sombra hasta que se revise.", "; ".join(motivos.values()))
                self._alertador().emitir("parada_experimental", "", "; ".join(motivos.values()))       # P09-T05
                self.sistema.incidente("riesgo", "parada_experimental", "error", "; ".join(motivos.values()),
                                       "No se abre nada nuevo: todo se mide en sombra.",
                                       f"Revisa la causa y envía /revisarparada {parada_experimental.CONFIRMACION}.")
        self._parada["actuales"] = m
        return self._parada

    @staticmethod
    def _bloqueo_parada(parada):
        if not (parada or {}).get("activa"):
            return []
        return [f"parada experimental activa (revisión pendiente): {'; '.join((parada.get('motivos') or {}).values())}. "
                f"Revísala en el Taller (Protección) o con /revisarparada {parada_experimental.CONFIRMACION}"]

    def _parada_panel(self):
        """F1-02: la parada experimental para el panel y el Taller: {activa, desde, motivos, actuales, confirmacion}."""
        p = getattr(self, "_parada", None) or {}
        return {"activa": bool(p.get("activa")), "desde": p.get("desde"), "motivos": dict(p.get("motivos") or {}),
                "actuales": dict(p.get("actuales") or {}), "confirmacion": parada_experimental.CONFIRMACION}

    def _alertador(self):
        """P09-T05: alertas accionables (deduplicadas, con escalado y aviso de resuelta). F1-02 (A2-S-007): además de
        Telegram (si está configurado) van SIEMPRE al log, a las alertas del panel y al feed; antes, sin Telegram, se
        perdían."""
        if getattr(self, "_alertas", None) is None:
            def sumidero(texto, gravedad):
                texto = ocultar_secretos(texto)
                sev = "error" if gravedad == "grave" else "aviso" if gravedad == "aviso" else "info"
                (log_sis.error if sev == "error" else log_sis.warning if sev == "aviso" else log_sis.info)("%s", texto)
                if sev in ("aviso", "error"):
                    self.alertas.append((time.time(), sev, texto, None))
                    del self.alertas[:-200]
                feed = getattr(self, "feed", None)
                if feed is not None:
                    try:
                        feed.publicar("alerta", fuente="alertador", estado=gravedad, detalle=texto[:500])
                    except Exception as e:  # noqa: BLE001
                        log_sis.warning("feed (alertador): %s", e)
                tg = getattr(self, "tg", None)
                if tg is not None:
                    tg.enviar(texto, sev)
            self._alertas = alertas.Alertador(sumidero)
        return self._alertas

    # F1-02 (A2-S-007): cada tipo del catálogo del Alertador tiene aquí su condición. Una condición tiene que durar
    # ALERTA_GRACIA_S para avisar (así un arranque o un ciclo malo no avisan) y se reevalúa como mucho cada
    # ALERTA_CADA_S; cuando desaparece, el Alertador manda UN aviso de «resuelta».
    ALERTA_GRACIA_S, ALERTA_CADA_S = 60, 600

    def _condiciones_alerta(self, eq):
        """{(tipo, clave): texto} de lo que ahora mismo merece una alerta accionable."""
        out = {}
        frescos = self.datos_frescos()
        if not frescos:
            out[("datos_caducados", "")] = "precios del mercado obsoletos o no disponibles"
        if not self.conciliacion_ok:
            out[("descuadre", "")] = "la conciliación con la cuenta está pendiente o ha fallado"
        if self.gestor:
            for m, motivo in self.gestor.sin_stop.items():
                out[("stop_ausente", m)] = f"{m}: stop no verificado ({motivo})"
            inf = self.gestor.ultimo_informe or {}
            for p in inf.get("externas", []):
                out[("huerfana", p.get("moneda", "?"))] = f"posición que el bot no reconoce en {p.get('moneda')}"
            for o in inf.get("ordenes_externas", []):
                out.setdefault(("huerfana", o.get("moneda", "?")), f"orden que el bot no reconoce en {o.get('moneda')}")
        lim = bloqueos_duros(self.estado, eq, self.c, limites_efectivos(self.c), time.time(),
                             simple=self._reglas_simples()) if eq else []
        if lim:
            out[("limite", "")] = "; ".join(lim)
        if self.ej.degradado:
            out[("error_persistente", "")] = f"ejecución degradada: {self.ej.degradado}"
        cp = getattr(self, "conciliacion_pnl", None) or {}
        if cp.get("estado") == "diferencia":
            out[("divergencia", "")] = f"el PnL atribuido no cuadra con la cuenta ({cp.get('diferencia')} USD)"
        par = getattr(self, "_parada", None) or {}
        if par.get("activa"):
            out[("parada_experimental", "")] = "; ".join((par.get("motivos") or {}).values())
        return out

    def _vigilar_alertas(self, eq=None, ahora=None):
        ahora = ahora or time.time()
        if not hasattr(self, "_alerta_cond"):
            self._alerta_cond = {}
        try:
            cond = self._condiciones_alerta(eq if eq is not None else self.equity()[0])
        except Exception as e:  # noqa: BLE001
            log_sis.warning("No pude evaluar las alertas: %s", e)
            return
        al = self._alertador()
        for k, texto in cond.items():
            d = self._alerta_cond.setdefault(k, {"desde": ahora, "ultima": None})
            # La parada ya avisa al activarse (_parada_experimental); aquí solo se repite o se resuelve.
            if k[0] == "parada_experimental" and d["ultima"] is None and k in al.activas:
                d["ultima"] = ahora
            if ahora - d["desde"] >= self.ALERTA_GRACIA_S and (d["ultima"] is None or ahora - d["ultima"] >= self.ALERTA_CADA_S):
                d["ultima"] = ahora
                al.emitir(k[0], k[1], texto)
        for k in list(self._alerta_cond):
            if k not in cond:
                self._alerta_cond.pop(k)
                al.resolver(k[0], k[1])

    def _reglas_simples(self):
        """Simplificación, fase 3 (18/12/2026, Roberto): en simulado/shadow con riesgo.reglas_simples la entrada pasa
        solo las 7 reglas de riesgo.REGLAS_SIMPLES y la regla de la estrategia. En real, NUNCA: siguen todos los
        controles (funding en contra, volatilidad, avance, enfriamiento, exposición, correlación, salto conjunto,
        parada experimental, factor de capital...) hasta que Roberto decida otra cosa con promoción."""
        return self.modo != "real" and bool((self.c.get("riesgo") or {}).get("reglas_simples"))

    def bloqueos_entrada(self, equity):
        motivos = []
        if self.estado.get("pausa_manual"):
            motivos.append("pausa manual")
        if not self.datos_frescos():
            motivos.append("datos de precios obsoletos o no disponibles")
        if self.ej.degradado:
            motivos.append(f"ejecución degradada: {self.ej.degradado}")
        if not self.conciliacion_ok:
            motivos.append("conciliación con el exchange pendiente o fallida")
        if self.gestor and self.gestor.sin_stop:
            motivos.append("posiciones del bot sin stop verificado: " + ", ".join(self.gestor.sin_stop))
        if self.gestor and self.gestor.riesgo_liquidacion:
            motivos.append("riesgo de liquidación/margen: " + "; ".join(f"{m}: {x}" for m, x in
                                                                         self.gestor.riesgo_liquidacion.items()))
        if self.gestor:
            cta = self.gestor.ultima_cuenta
            lim_cta = self.c["riesgo"].get("cuenta_max_antiguedad_seg", 90)
            if cta is None or time.time() - cta.get("ts", 0) > lim_cta:
                motivos.append("la lectura de la cuenta no es reciente: saldo/equity sin reconciliar")
        if self.estado.get("posiciones_legado") and self.modo == "real":
            motivos.append("hay posiciones de una versión anterior con propiedad incierta (revísalas)")
        if self.reloj_desfase is not None and abs(self.reloj_desfase) > 10:
            motivos.append(f"reloj desfasado {self.reloj_desfase:.0f} s respecto al exchange")
        lim = limites_efectivos(self.c)
        motivos += bloqueos_duros(self.estado, equity, self.c, lim, time.time(), simple=self._reglas_simples())
        if self.modo == "real":
            perdida = (self.estado.get("saldo_inicial") or 0) - (equity or 0)
            if perdida >= self.c["piloto_real"]["perdida_max_usd"]:
                motivos.append(f"pérdida del piloto {perdida:.2f} USD ≥ {self.c['piloto_real']['perdida_max_usd']} USD")
        return motivos

    # ------------------------------------------------------------ evaluación de una señal
    def evaluar(self, cand):
        """Filtros de ejecución. Devuelve (fallos, plan, spread)."""
        moneda, lado = cand["moneda"], cand["lado"]
        s = 1 if lado == "L" else -1
        r = self.c["riesgo"]
        precio = self.mids.get(moneda)
        fallos, spread, libro_publico = [], None, None
        sl_pct = cand["sl_pct"]
        if not (r["sl_min_pct"] <= sl_pct <= r["sl_max_pct"]):
            fallos.append(f"stop {sl_pct:.2f}% fuera de límites ({r['sl_min_pct']}–{r['sl_max_pct']}%)")
        simple = self._reglas_simples()
        if precio is None:
            fallos.append("sin precio actual")
        elif not simple:        # fase 3: el avance desde la señal ya no es un muro en simulado
            avance_r = s * (precio - cand["precio_senal"]) / cand["precio_senal"] * 100 / sl_pct
            if avance_r > self.c["motor"]["persecucion_max_r"]:
                fallos.append(f"el precio ya avanzó {avance_r:.2f} R desde la señal")
        try:
            l2 = self.info.l2_snapshot(moneda)
            libro = l2["levels"]
            if l2.get("time"):
                # Desfase del reloj local frente al del exchange (incluye la latencia de la red, pequeña).
                self.reloj_desfase = time.time() - float(l2["time"]) / 1000
            bid, ask = float(libro[0][0]["px"]), float(libro[1][0]["px"])
            spread = (ask - bid) / ((ask + bid) / 2) * 100
            if spread > r["spread_max_pct"]:
                fallos.append(f"horquilla {spread:.3f}% demasiado ancha")
            lado_libro = libro[1] if lado == "L" else libro[0]
            profundidad = sum(float(x["px"]) * float(x["sz"]) for x in lado_libro[:5])
            niveles = [(float(x["px"]), float(x["sz"])) for x in lado_libro]
            # P03-T02: foto PÚBLICA del libro (solo lectura) para calibrar después el fill simulado frente a ella.
            libro_publico = {"bid": bid, "ask": ask, "ts_libro_ms": l2.get("time"), "ts_local": time.time(),
                             "profundidad_5_usd": round(profundidad, 2)}
        except Exception:  # noqa: BLE001
            fallos.append("no pude leer el libro de órdenes")
            profundidad, niveles = None, None
        # Fase 3 de la simplificación (solo simulado, riesgo.reglas_simples): costes frente al riesgo, funding en contra
        # y volatilidad extrema dejan de ser muros (PLAN_SIMPLIFICACION §5.3; los prerregistros ya los excluyen).
        caro = None if simple else costes_excesivos(self.c, sl_pct, spread or 0.0)
        if caro:
            fallos.append(caro)
        if not simple and cand["rasgos"].get("funding_contra", 0) > self.f["funding_max_en_contra_pct"]:
            fallos.append(f"funding {cand['rasgos']['funding_contra']:.4f}%/h en contra")
        ctx = None if simple else self.motor.contextos.get((moneda, "1h"))
        if ctx and ctx[1].atr[-1]:
            c1 = ctx[1]
            rango = (c1.h[-1] - c1.l[-1]) / c1.atr[-1]
            if rango > r.get("volatilidad_extrema_atr", 4):
                fallos.append(f"volatilidad extrema: la última vela midió {rango:.1f} ATR")
        # P01-T03: las ballenas ya no vetan (ni con usar_como_veto = true heredado). Se registra si HABRÍAN vetado,
        # como rasgo observado, para medirlo en una ablación antes de devolverle ningún efecto.
        cb = self.c["ballenas"]
        if cand["modulo"] != "ballenas" and self.ballenas_frescas():
            contra = self.flujo.flujo(moneda, lado, time.time(), cb["ventana_min"] * 60, self.motor.predictivas)
            cand["rasgos"]["veto_ballenas_hipotetico"] = bool(contra <= -cb["veto_usd"])
        dur = min(cand["duracion_min"], r["duracion_max_global_h"] * 60)
        plan = {"moneda": moneda, "lado": lado, "precio": precio, "sl_pct": sl_pct, "duracion_min": dur, "duracion_estrategia_min": cand["duracion_min"],
                "salida": cand["salida"], "estrategia": cand["estrategia"], "modulo": cand["modulo"],
                "version": cand.get("version"), "motivo": cand["motivo"],
                # Fase 3 (simulado): sin el muro del avance, la persecución del gestor (ordenes.persecucion_max_pct) se
                # mide desde el precio de AHORA, no desde el de la señal; así solo protege del deslizamiento al ejecutar.
                "precio_ref": precio if (simple and precio) else cand["precio_senal"], "precio_senal": cand["precio_senal"],
                "origen": self.origen, "profundidad_usd": profundidad, "_niveles": niveles,
                "libro_publico": libro_publico}
        return fallos, plan, spread

    def correlada(self, moneda, lado):
        c_nueva = self.motor.contextos.get((moneda, "1h"))
        if not c_nueva:
            return None
        abiertas = list(self.estado["posiciones"].values()) + list(self.estado["shadow_abiertas"].values())
        for d in abiertas:
            if d["lado"] != lado or d["moneda"] == moneda:
                continue
            c_otra = self.motor.contextos.get((d["moneda"], "1h"))
            if not c_otra:
                continue
            corr = correlacion(c_nueva[1].v, c_otra[1].v)
            if corr is not None and corr > self.c["riesgo"]["correlacion_max"]:
                return f"correlada {corr:.2f} con {d['moneda']} ya abierta"
        return None

    # ------------------------------------------------------------ ciclo
    def ciclo(self):
        traza_actual.set(f"ciclo-{self.sistema.ciclos + 1}")
        self.actualizar_ballenas()
        self.leer_precios()
        if self.gestor:
            inf = self.gestor.conciliar(self.mids)
            self.conciliacion_ok = inf is not None
            if inf is None:
                self.sistema.marcar("conciliacion", "fallido", "no pude leer la cuenta")
            else:
                legado = self.estado.get("posiciones_legado") or {}
                for m in [m for m in legado if m not in self.gestor.ultima_cuenta["posiciones"]]:
                    legado.pop(m)
                    log_sis.info("%s: la posición de la versión anterior ya no existe en la cuenta; deja de bloquear.", m)
                if not legado:
                    self.estado.pop("posiciones_legado", None)
                detalle = (f"{len(inf['propias'])} del bot · {len(inf['externas'])} externas · "
                           f"{len(inf['ordenes_externas'])} órdenes externas")
                malo = inf["tam_mayor"] or inf["lado_distinto"] or self.gestor.sin_stop
                self.sistema.marcar("conciliacion", "degradado" if malo else "correcto", detalle)
                self.sistema.marcar("ejecucion", "degradado" if self.ej.degradado else "correcto",
                                    self.ej.degradado or "sin incidencias")
        eq, _ = self.equity()
        if eq:
            if actualizar_ventanas(self.estado, eq):
                log_op.info("Nuevo día (UTC). Valor de cuenta: %.2f USD", eq)
            if self.gestor and suelo_emergencia(self.estado, eq, self.c):
                self.emergencia()
        self.leer_ballenas()
        self.vigilar_ws()
        # Gestión de las abiertas del bot
        if self.gestor:
            self.gestor.marcas = self.marks          # para validar el lado de un stop nuevo frente al mark
            self.gestor.funding_actual = self.motor.funding_actual     # CP-A08: salida por funding extremo
            for op in list(self.estado["posiciones"].values()):
                px = self.marks.get(op["moneda"]) if self.cs.get("precio_trailing") == "mark" else self.mids.get(op["moneda"])
                try:
                    self.gestor.gestionar(op, px)
                except ErrorShadow:
                    raise
                except Exception as e:
                    log_op.exception("Error gestionando %s: %s", op["moneda"], e)
            try:
                self._ampliar_ganadoras()
            except ErrorShadow:
                raise
            except Exception as e:  # noqa: BLE001
                log_op.exception("Error al ampliar ganadoras: %s", e)
            self._vigilar_salidas()
        self._cerrar_huerfanas()
        self._vigilar_alertas(eq)                 # F1-02 (A2-S-007): alertas accionables al log, panel, feed y Telegram
        self._conciliar_pnl()
        self._evaluar_liga()
        self._vigilar_limite_direccion()
        self.actualizar_shadow()
        self.vigilar_estrategias()
        for r in self.memoria.actualizar_sombras(self.mids, velas=self._velas_1h_sombras):
            if r["tipo"] == "shadow":
                self._cerrar_intencion_shadow(r)
            elif r["tipo"] == "aspirante":
                self._cerrar_aspirante(r)
        self.memoria.guardar()
        self.guardar()
        # Señales nuevas
        if self.motor.recargar_si_cambia():
            log_sis.info("Nuevo resultado del laboratorio (solo evidencia; no autoriza real).")
        self.motor.actualizar_universo(self.info, self.meta)
        self.motor.preparar_funding()
        self.marks = {m: v[-1][2] for m, v in self.mercado.ctx.items() if v}
        self.marks_ts = {m: v[-1][0] for m, v in self.mercado.ctx.items() if v}
        # También las monedas con posición abierta que ya no están en el universo: si no, su mark se queda viejo o vacío.
        self.mercado.foto(self.info, set(self.motor.monedas) | self.monedas_abiertas())
        self.sistema.marcar("grabacion_mercado", "correcto" if self.mercado.ctx else "sin_datos",
                            f"{self.mercado.trades_recibidos} operaciones recibidas")
        try:
            self.mercado.suscribir(self._ws(), self.motor.monedas)
        except Exception as e:  # noqa: BLE001
            self._reconectar_ws(f"suscripción al mercado: {e}")
        candidatas = self.motor.nuevas_senales(self.info, self.flujo if self.ballenas_frescas() else None)
        # P01-T04: la cartera direccional de funding está ARCHIVADA (ya no rebalancea ni propone patas).
        self.archivar()
        self.cerebro.recargar()          # un modelo nuevo del laboratorio se ve en el panel sin esperar a una señal
        try:
            self.agenda()
        except Exception as e:  # noqa: BLE001
            log_sis.warning("Agenda de laboratorio/investigación: %s", e)
        if self.ballenas_frescas():
            candidatas += self.motor.senales_ballenas(self.info, self.flujo)
        # P01-T07: las señales inferidas de liquidaciones están retiradas del runtime (macro −0,006 R; liquidaciones
        # +0,006 R en sombra y −0,039 R en laboratorio). El estudio queda en mercado.senales_liquidaciones e investigacion.
        if candidatas:
            # Descargar las velas de muchas monedas puede tardar minutos: se decide con precios y cuenta de ahora,
            # no con los del principio del ciclo (si no, los bloqueos descartan todas las señales de ese cierre).
            self.leer_precios()
            if self.gestor:
                self.conciliacion_ok = self.gestor.conciliar(self.mids) is not None
            self.motor.refrescar_funding(self.info)
            self.procesar_candidatas(candidatas)
        else:
            eq = self.equity()[0]                                       # el panel no debe quedarse con el último aviso
            self.bloqueos = self.bloqueos_entrada(eq) + self._bloqueo_parada(self._parada_experimental(eq))

    def procesar_candidatas(self, candidatas):
        eq, libre = self.equity()
        bloqueos = self.bloqueos_entrada(eq)
        simple = self._reglas_simples()
        # Fase 3 (simulado): la parada experimental la sustituyen los frenos de pérdida de la regla 6 (bloqueos_duros).
        parada = {"activa": False, "motivos": {}} if simple else self._parada_experimental(eq)   # P08-T03
        # F1-02 (A2-E-014): la parada se publica como bloqueo (antes el panel decía «operando» y «sin bloqueos»). Solo
        # se añade a lo PUBLICADO: las candidatas se rechazan por la parada igual que antes, más abajo.
        self.bloqueos = bloqueos + self._bloqueo_parada(parada)
        lim = limites_efectivos(self.c)
        aprobadas = []
        for cand in candidatas:
            moneda, lado, clave = cand["moneda"], cand["lado"], cand["estrategia"]
            if moneda not in self.meta:
                continue
            if cand.get("aspirante"):
                self._seguir_aspirante(cand)       # solo observación: ni órdenes, ni límites, ni aprendizaje
                continue
            if estados_estrategia.estado_configurado(self.c, clave) == estados_estrategia.RECHAZADO:
                # P05-T01: archivada (cementerio): nunca opera. P13: con la liga activa se sigue en SOMBRA para que
                # genere evidencia comparable (sin capital); sin liga, ni se registra.
                self.metricas["archivadas"] = self.metricas.get("archivadas", 0) + 1
                if not self.liga:
                    continue
            es_cartera = bool(cand.get("cartera_funding"))
            if es_cartera and self.modo != "simulado":
                continue                           # la cartera de funding solo existe en simulado
            self.metricas["senales"] += 1
            tid = nuevo_trade_id()
            # CP-M14: misma definición que el laboratorio (media de 8 h hasta el cierre de la vela de la señal).
            seg_iv = {"15m": 900, "1h": 3600, "4h": 14400}.get(cand.get("intervalo"), 3600)
            t_senal = cand["vela_ts"] + seg_iv if cand.get("vela_ts") else time.time()
            cand["rasgos"]["funding_contra"] = round(self.motor.funding_contra_vivo(moneda, lado, t_senal), 6)
            cand["rasgos"].update(self.mercado.rasgos(moneda, lado))
            regimen = self._regimen_btc(cand)
            cand["rasgos"]["btc_alcista"] = regimen    # P02-T03: para la referencia «regla simple» (solo se registra)
            contexto = {"rasgos": cand["rasgos"], "vela_ts": cand.get("vela_ts"), "intervalo": cand.get("intervalo"),
                        "mid": self.mids.get(moneda), "mark": self.marks.get(moneda), "btc_alcista": regimen,
                        "evidencia_ballenas": cand.get("evidencia_ballenas"), "etiqueta": cand.get("etiqueta"),
                        "externos": self._telemetria_externos()}
            try:                                   # P02-T02: con qué definición exacta se generó (trazabilidad)
                huella_e = self._huella(self.motor.definicion(clave) or {})
            except Exception:  # noqa: BLE001
                huella_e = None
            self.ledger.registrar("senal", tid, self.origen, moneda=moneda, lado=lado, estrategia=clave,
                                  version=cand.get("version"), motivo=cand["motivo"], precio=cand["precio_senal"],
                                  sl_pct=cand["sl_pct"], contexto=contexto, huella_estrategia=huella_e)
            fallos, plan, spread = self.evaluar(cand)
            plan["trade_id"] = tid
            if estados_estrategia.estado_configurado(self.c, clave) == estados_estrategia.RECHAZADO:
                plan["solo_liga"] = True              # H6: archivada; su sombra solo existe para la liga
            sello = self._sello_liga(clave, cand)
            if sello:
                plan["liga"] = sello                  # P13: versión, experimento y tiempos de la propuesta
            val = None
            # P01-T08: la memoria por vecinos está retirada (vía memoria n=7, −0,822 R). La memoria solo guarda cada
            # señal y su resultado para el probador (cerebro aceptadas frente a rechazadas).
            self.cerebro.recargar()
            if self.cerebro.error and self.cerebro.decide:
                # P01-T02: el cerebro ya no decide nada; sin modelo válido solo se pierde su medición en sombra.
                self.sistema.incidente("cerebro", "modelo", "aviso",
                                       self.cerebro.error, "El cerebro no puede medir sus predicciones en sombra.",
                                       "Revisa cerebro_modelo.json o pasa el laboratorio.")
            else:
                self.sistema.resolver("cerebro", "modelo")
            if es_cartera:
                dec = {"abrir": False, "prediccion": None, "abstencion": True,
                       "motivo": "cartera de funding: no pasa por el cerebro"}
            else:
                dec = self.cerebro.decidir(cand, self.motor, self.ctx_externo)
            # hash_modelo + version_rasgos: con qué modelo exacto se decidió (queda en el ledger con la decisión).
            plan["cerebro"] = {k: dec.get(k) for k in ("abrir", "prediccion", "motivo", "version", "rasgos", "exploracion",
                                                       "hash_modelo", "version_rasgos", "abstencion")}
            # F1-07 (A3-U-002): ya no se marca «explorando» cuando el cerebro en exploración diría «entrar»: desde ADR-001
            # solo mide, y la marca hacía que el panel atribuyera al cerebro las entradas que abre el estado de la
            # estrategia. Su opinión queda en plan["cerebro"] (ledger.opinion_cerebro).
            if cand.get("solo_investigacion"):
                fallos = [("estrategia apagada: se sigue en sombra para seguir aprendiendo (no opera)"
                           if cand.get("apagada") else
                           f"fase {cand['escalonada']['fase']} del rebalanceo de fuerza: solo se mide en sombra (no opera)"
                           if cand.get("escalonada") else "solo investigación: hipótesis sin validar (no opera)")] + fallos
            # P01-T01: estado formal de la estrategia. Solo SIMULADO_VALIDACION (en simulado/shadow) y PILOTO_REAL (en
            # real, con promoción vigente) pueden crear órdenes; el resto se mide en sombra. Cerrado por defecto.
            autorizada = False
            if self.modo == "real":
                d_est = self.motor.definicion(clave)
                autorizada = bool(d_est and self.promociones.autorizada_real(clave, self._huella(d_est)))
            estado_e = estados_estrategia.estado_efectivo(self.c, clave, self.modo, autorizada_real=autorizada,
                                                          liga=self.liga_niveles if self.modo != "real" else None)
            plan["estado_estrategia"] = estado_e
            if cand.get("modulo") in estados_estrategia.MODULOS_SOLO_OBSERVACION:
                # P01-T03: las señales de ballenas solo se observan hasta que una ablación demuestre que aportan.
                fallos = [f"módulo {cand['modulo']}: solo observación (P01-T03, sin ablación superada)"] + fallos
            if es_cartera:
                # P01-T04 / ADR-001: archivada. Ninguna configuración antigua puede reactivarla.
                fallos = ["cartera direccional de funding ARCHIVADA (P01-T04): no opera"] + fallos
            elif not estados_estrategia.puede_operar(estado_e, self.modo):
                fallos = [estados_estrategia.motivo_no_opera(estado_e, self.modo)] + fallos
            elif parada["activa"]:
                fallos = ["parada experimental activa (revisión pendiente): " + "; ".join(parada["motivos"].values())] + fallos
            elif self.modo != "real" and (corta := preregistro.cortacircuitos_principal(
                    self.memoria.datos["registros"], clave, time.time())):
                fallos = [corta] + fallos          # 17/12/2026: la única parada antes de tiempo del prerregistro
            elif estado_e in estados_estrategia.NIVELES_SIMULADOS:
                fallos = self._limites_liga(clave, estado_e, eq) + fallos
            # Régimen de BTC: solo a favor de su tendencia. Va antes del cerebro y la exploración amplia NO lo salta.
            # Sin dato de BTC falla cerrado. La cartera de funding (un largo por cada corto) queda fuera del filtro.
            reg = self.f.get("regimen_btc") or {}
            # 12/12/2026 (Roberto): las estrategias de regimen_btc.excluir_estrategias no pasan por el filtro.
            if reg.get("activo") and not es_cartera and not cand.get("solo_investigacion") \
                    and clave not in (reg.get("excluir_estrategias") or []):
                if regimen is None:
                    fallos = ["régimen de BTC desconocido: no entra"] + fallos
                elif (lado == "L") != regimen:
                    fallos = [f"contra el régimen de BTC ({'alcista' if regimen else 'bajista'} frente a su media de "
                              f"{reg.get('media', 200)} velas)"] + fallos
            # P01-T02 / ADR-001 (aprobada por Roberto el 30/11/2026): el cerebro, la memoria y la exploración amplia
            # SOLO MIDEN. Su veredicto queda en plan["cerebro"] (ledger y sombra) para comparar aceptadas y
            # rechazadas, pero no abre, ni veta, ni cambia el tamaño, ni ocupa cupos. La exploración amplia ya no
            # existe como vía operada: lo que no opera se sigue en sombra como cualquier otra señal.
            plan["cerebro"]["solo_mide"] = True
            if not fallos and val is None:
                val = {"abrir": True, "factor": 1.0,
                       "texto": f"estrategia {plan.get('estado_estrategia')}; cerebro (solo mide): "
                                f"{'entraría' if dec.get('abrir') else 'no entraría'}"}
            if not fallos and self.modo == "real":
                d = self.motor.definicion(clave)
                if not d or not self.promociones.autorizada_real(clave, self._huella(d)):
                    fallos = ["sin promoción vigente para real (promocion.py)"]
                elif not mercado_en_piloto(self.c, moneda):
                    fallos = [f"{moneda} no está en los mercados del piloto real"]
            elif not fallos and (self.c.get("simulado") or {}).get("solo_mercados_piloto") and \
                    not mercado_en_piloto(self.c, moneda):
                if (self.c.get("simulado") or {}).get("fuera_del_piloto") == "marcado":
                    # 12/12/2026 (Roberto): en simulado también se abre fuera del piloto, MARCADO y contado aparte: no es
                    # evidencia de promoción ni entra en la réplica del piloto (solo sus 10 mercados).
                    plan["fuera_piloto"] = True
                else:
                    # 02/12/2026 (Roberto): en simulado solo se opera donde operará el real. La señal sigue en sombra.
                    fallos = [f"{moneda} no está en los mercados del piloto: en simulado solo se opera donde operará el real"]
            ocupada = moneda in self.estado["posiciones"] or any(
                d["moneda"] == moneda for d in self.estado["shadow_abiertas"].values()) or (
                self.gestor and self.gestor.ultima_cuenta and moneda in self.gestor.ultima_cuenta["posiciones"])
            if not fallos:
                if bloqueos:
                    fallos = ["entradas bloqueadas: " + "; ".join(bloqueos)]
                elif moneda in self.ej.congelados:
                    fallos = [f"{moneda} congelado: {self.ej.congelados[moneda]['motivo']}"]
                elif ocupada:
                    fallos = ["ya hay una posición en esa moneda"]
                elif not simple and time.time() < self.estado["enfriamiento"].get(moneda, 0):
                    fallos = ["enfriamiento tras cerrar en esa moneda"]   # fase 3: fuera en simulado
            dim = None
            lim_op = lim
            if not fallos and estado_e in estados_estrategia.NIVELES_SIMULADOS:
                # P13: topes del nivel simulado de la liga (nunca más que liga_politica.TOPES_NIVEL).
                ln = liga_politica.limites_nivel(self.c, estado_e)
                lim_op = dict(lim, riesgo_por_operacion_pct=min(lim["riesgo_por_operacion_pct"],
                                                                 ln["riesgo_por_operacion_pct"]),
                              apalancamiento_max=min(lim["apalancamiento_max"], ln["apalancamiento_max"]))
                plan["nivel_liga"] = estado_e
            tope_e = ((self.c.get("estados_estrategia") or {}).get("riesgo_max_pct") or {}).get(clave)
            if not fallos and tope_e:
                # 17/12/2026 (simplificación, Roberto): tope de riesgo propio de la estrategia; solo reduce.
                lim_op = dict(lim_op, riesgo_por_operacion_pct=min(lim_op["riesgo_por_operacion_pct"], float(tope_e)))
                plan["riesgo_max_estrategia_pct"] = float(tope_e)
            if not fallos:
                if simple:
                    # Fase 3 (regla 1): riesgo fijo por operación; sin factores de caída, defensa ni vigilancia.
                    f_cap, motivos_cap, factor = 1.0, [], 1.0
                else:
                    f_cap, motivos_cap = self.factor_capital(eq)
                    factor = min(1.0, (val or {}).get("factor", 1.0) * f_cap)
                    factor *= self.estado.get("factor_estrategia", {}).get(clave, 1.0)   # vigilancia: solo reduce
                fund = funding_adverso_frac((cand.get("rasgos") or {}).get("funding_contra"),
                                            cand.get("duracion_min") or plan.get("duracion_min"))
                plan["funding_previsto_pct"] = round(fund * 100, 4)
                dim = dimensionar_con_tramos(self.tramos.get(moneda), eq, libre, plan["precio"], plan["sl_pct"],
                                             self.meta[moneda]["szDecimals"], self.meta[moneda].get("maxLeverage", 1),
                                             self.c, spread or 0.0, factor, limites=lim_op, funding_frac=fund)
                if not dim["ok"]:
                    fallos = [dim["motivo"]]
                elif plan.get("profundidad_usd") is not None and plan["profundidad_usd"] < 3 * dim["notional"]:
                    fallos = [f"liquidez insuficiente: {plan['profundidad_usd']:.0f} USD en el libro"]
                elif simple:
                    pass        # fase 3 (§5.2): «el libro absorbe la orden» (profundidad × 3) es la única de liquidez
                else:
                    # Impacto real del tamaño en el libro (entrada) y el mismo supuesto a la salida: entra en los
                    # costes del tamaño. Si el libro no cubre el tamaño, no se entra.
                    imp = impacto_pct(plan.get("_niveles") or [], dim["notional"])
                    if imp is None:
                        fallos = ["el libro no tiene profundidad suficiente para ese tamaño"]
                    elif imp > self.c["riesgo"].get("impacto_max_pct", 0.15):
                        fallos = [f"impacto estimado {imp:.3f}% > {self.c['riesgo'].get('impacto_max_pct', 0.15)}%"]
                    else:
                        plan["impacto_pct"] = round(imp, 4)
                        dim = dimensionar_con_tramos(self.tramos.get(moneda), eq, libre, plan["precio"], plan["sl_pct"],
                                                     self.meta[moneda]["szDecimals"], self.meta[moneda].get("maxLeverage", 1),
                                                     self.c, (spread or 0.0) + 2 * imp, factor, limites=lim_op, funding_frac=fund)
                        if not dim["ok"]:
                            fallos = [dim["motivo"]]
                if not fallos:
                    plan.update(tam=dim["tam"], apalancamiento=dim["apalancamiento"], riesgo_usd=dim["riesgo_usd"],
                                notional=dim["notional"], factor=factor, motivos_capital=motivos_cap)
            plan.pop("_niveles", None)
            decision = {"aprobada": not fallos, "motivos": fallos, "parametros": cand.get("parametros"),
                        "plan": {k: plan.get(k) for k in ("tam", "apalancamiento", "riesgo_usd", "notional", "sl_pct",
                                                          "duracion_min", "duracion_estrategia_min", "factor",
                                                          "impacto_pct", "exploracion_amplia", "explorando",
                                                          "cartera_funding", "estado_estrategia", "libro_publico",
                                                          "nivel_liga", "fuera_piloto", "riesgo_max_estrategia_pct")},
                        "aprendizaje": (val or {}).get("texto"), "tamano": dim,
                        # Fase 3: qué regla simple la paró (riesgo.REGLAS_SIMPLES); None fuera del modo simple.
                        "reglas_simples": simple, "regla": regla_de(fallos[0]) if (simple and fallos) else None,
                        # P01-T03: lo que las ballenas HABRÍAN hecho (no cambia nada; para la ablación).
                        "observado": {"veto_ballenas_hipotetico": bool(cand["rasgos"].get("veto_ballenas_hipotetico"))},
                        # F1-07: «abrir» es lo que el cerebro HABRÍA hecho (solo mide desde ADR-001); quién decidió es
                        # el estado de la estrategia (ledger.via_decision), y su opinión va aparte (opinion_cerebro).
                        "cerebro": {k: dec.get(k) for k in ("hash_modelo", "version_rasgos", "version", "prediccion",
                                                            "exploracion", "rasgos", "faltan", "abstencion", "abrir")}}
            if fallos:
                self.metricas["rechazadas"] += 1
                self.ledger.registrar("decision", tid, self.origen, moneda=moneda, lado=lado, estrategia=clave, **decision)
                log_op.info("SEÑAL %s [%s]: %s -> DESCARTADA: %s", nombre_op(lado, moneda), clave, cand["motivo"],
                            "; ".join(fallos))
                if plan.get("precio"):
                    self.memoria.abrir_sombra(moneda, lado, cand["rasgos"], cand.get("ballenas", []), plan, fallos)
                continue
            aprobadas.append((val.get("factor", 1.0), val.get("r_esperado") or 0, cand["fuerza"], cand, plan, decision))
        self.memoria.guardar()

        aprobadas.sort(key=lambda x: x[:3], reverse=True)
        aprobadas = self._equilibrar_cartera(aprobadas)
        for _, _, _, cand, plan, decision in aprobadas:
            moneda, lado, tid = cand["moneda"], cand["lado"], plan["trade_id"]
            # Las de exploración amplia no ocupan los huecos de riesgo del cerebro (las suyas sí ven todo).
            abiertas = [self._resumen_riesgo(d) for d in self.estado["posiciones"].values()
                        if plan.get("exploracion_amplia") or not d.get("exploracion_amplia")] + \
                       [self._resumen_riesgo(d) for d in self.estado["shadow_abiertas"].values()]
            externas = [{"moneda": p["moneda"], "lado": p["lado"], "notional": p["notional"]}
                        for p in (self.gestor.ultimo_informe or {}).get("externas", [])] if self.gestor else []
            betas = self.betas([moneda] + [a["moneda"] for a in abiertas + externas])
            motivos = comprobar_agregados({"moneda": moneda, "lado": lado, "notional": plan["notional"],
                                           "riesgo_usd": plan["riesgo_usd"]}, abiertas, externas, eq, self.c, lim, betas,
                                          simple=simple)
            if not simple:
                # Desplome conjunto: TODAS las posiciones de ese lado (también las de exploración) + la nueva.
                # Fase 3 (simulado): con 3 huecos al 1 % ya no puede saltar (PLAN_SIMPLIFICACION §5.2); tampoco la
                # correlación.
                s = 1 if lado == "L" else -1
                salto_nueva = riesgo_salto({"tam": plan.get("tam"), "entrada": plan.get("precio"), "lado": lado,
                                            "sl": (plan.get("precio") or 0) * (1 - s * (plan.get("sl_pct") or 0) / 100)},
                                           self.c)
                motivos += self._motivos_salto(lado, salto_nueva, eq, lim)
                corr = self.correlada(moneda, lado)
                if corr:
                    motivos.append(corr)
            if moneda in self.estado["posiciones"] or \
                    any(d.get("moneda") == moneda for d in self.estado["shadow_abiertas"].values()):
                # Dos estrategias pueden proponer la misma moneda en el mismo ciclo: solo entra la primera (la mejor).
                motivos.append("ya hay una posición en esa moneda (este ciclo)")
            if motivos:
                self.metricas["rechazadas"] += 1
                # F2-07 (A1-Q-008): si el hueco lo ocupan posiciones que hoy ya no podrían abrirse (vías o estrategias
                # archivadas, heredadas de antes de un cambio de configuración), se dice y se anota aparte. Solo texto:
                # no cambia qué se descarta.
                heredadas = self._heredadas() if any(m.startswith("máximo de posiciones") for m in motivos) else []
                if heredadas:
                    motivos = [m + " · hueco ocupado por posiciones heredadas: " + ", ".join(
                        f"{x['moneda']} ({x['motivo']})" for x in heredadas) if m.startswith("máximo de posiciones") else m
                        for m in motivos]
                    decision["huecos_heredados"] = heredadas
                decision.update(aprobada=False, motivos=motivos, regla=regla_de(motivos[0]) if simple else None)
                self.ledger.registrar("decision", tid, self.origen, moneda=moneda, lado=lado, estrategia=plan["estrategia"],
                                      **decision)
                log_op.info("DESCARTADA %s [%s]: %s", nombre_op(lado, moneda), plan["estrategia"], "; ".join(motivos))
                self.memoria.abrir_sombra(moneda, lado, cand["rasgos"], cand.get("ballenas", []), plan, motivos)
                continue
            self.ledger.registrar("decision", tid, self.origen, moneda=moneda, lado=lado, estrategia=plan["estrategia"],
                                  **decision)
            self.metricas["aprobadas"] += 1
            if self.modo == "shadow":
                self._intencion_shadow(cand, plan)
                continue
            plan["id_mem"] = self.memoria.registrar_real(moneda, lado, cand["rasgos"], cand.get("ballenas", []), plan)
            self.memoria.guardar()
            log_op.info("SEÑAL APROBADA %s [%s] tamaño %s (%.2f USD de riesgo)", nombre_op(lado, moneda),
                        plan["estrategia"], plan["tam"], plan["riesgo_usd"])
            try:
                op = self.gestor.abrir(plan)
            except ErrorShadow:
                raise
            except Exception as e:
                log_op.exception("Error abriendo %s: %s", moneda, e)
                self.ledger.registrar("error", tid, self.origen, moneda=moneda, mensaje=f"error al abrir: {e}",
                                      estado="error")
                self.ej.congelar(moneda, f"error inesperado al abrir: {e}", "ambigua", tid)
                continue
            if op and op.get("estado") == "entrada_pendiente":
                # F4-02: la orden límite espera en el libro; se cuenta y se avisa cuando se llene (gestor.al_abrir).
                log_op.info("ENTRADA LÍMITE EN EL LIBRO %s [%s]: se resuelve en los próximos ciclos",
                            nombre_op(lado, moneda), plan["estrategia"])
            elif op:
                self._al_abrir(op)
            self.guardar()

    def _cobertura_ballenas(self, ahora):
        """Qué se ve de las ballenas y con qué frescura: elegidas, suscritas en tiempo real (Hyperliquid admite como
        mucho 10 usuarios por IP en suscripciones de usuario), frescura y fallos por cuenta (enmascarada), posición
        OBSERVADA y flujo agregado de la última hora por moneda (INFERIDO de fotos de posición)."""
        lim = self.c["ballenas"]["datos_max_antiguedad_seg"]
        cuentas = []
        for b in self.ballenas:
            leida = self.ballena_leida_ts.get(b)
            cuentas.append({"cuenta": conf.enmascarar_direccion(b), "tiempo_real": b in self.ws_subs,
                            "leida_ts": leida, "frescura_seg": round(ahora - leida, 1) if leida else None,
                            "fresca": bool(leida and ahora - leida <= lim), "fallos_seguidos": self.ballena_fallos.get(b, 0),
                            "posicion_observada_usd": dict(sorted(self.ballena_pos_usd.get(b, {}).items(),
                                                                  key=lambda x: -abs(x[1]))[:6])})
        flujo = {}
        for m in list(self.flujo.eventos):
            neto = sum(d for _, _, d, _ in self.flujo._ventana(m, ahora, 3600))
            if abs(neto) >= 1000:
                flujo[m] = round(neto)
        return {"elegidas": len(self.ballenas), "suscritas_tiempo_real": len(self.ws_subs),
                "limite_tiempo_real": min(10, self.c["tiempo_real"]["max_ballenas_ws"]),
                "frescas": sum(1 for x in cuentas if x["fresca"]), "fills_ws_recibidos": self.ws_fills_recibidos,
                "cuentas": cuentas, "flujo_1h_usd": dict(sorted(flujo.items(), key=lambda x: -abs(x[1]))[:15]),
                "nota": "posición observada = última foto; flujo = cambios INFERIDOS entre fotos (no fills)."}

    def _exposicion_beta(self, abiertas, externas, eq):
        todas = abiertas + [{"moneda": x["moneda"], "lado": x["lado"], "notional": x.get("notional") or 0} for x in externas]
        if not todas:
            return {"usd": 0.0, "pct": 0.0, "sin_beta": [], "limite_pct": self.c["riesgo"].get("exposicion_beta_btc_max_pct")}
        total, sin = exposicion_beta(todas, self.betas([x["moneda"] for x in todas]),
                                     self.c["riesgo"].get("beta_desconocida", 1.5))
        return {"usd": round(total, 2), "pct": round(total / eq * 100, 1) if eq else None, "sin_beta": sin,
                "limite_pct": self.c["riesgo"].get("exposicion_beta_btc_max_pct"),
                "nota": "lado × tamaño × beta frente a BTC (30 días de velas de 1 h); incluye externas. No es una medida "
                        "completa del riesgo: las betas cambian y no captan saltos."}

    def betas(self, monedas):
        """Beta de cada moneda frente a BTC con las velas de 1 h que ya tiene el motor (sin peticiones extra).
        Las que no se pueden calcular no aparecen (riesgo.beta_desconocida se aplica en comprobar_agregados)."""
        btc = self.motor.contextos.get(("BTC", "1h"))
        if not btc:
            return {}
        cb = dict(zip(btc[1].t, btc[1].c))
        cache = getattr(self, "_betas_cache", {})
        out = {}
        for m in set(monedas):
            if m == "BTC":
                out[m] = 1.0
                continue
            ctx = self.motor.contextos.get((m, "1h"))
            if not ctx:
                continue
            clave = (m, ctx[0], btc[0])
            if clave not in cache:
                cache[clave] = beta(dict(zip(ctx[1].t, ctx[1].c)), cb)
            if cache[clave] is not None:
                out[m] = cache[clave]
        self._betas_cache = {k: v for k, v in cache.items() if k[0] in out or len(cache) < 500}
        return out

    # ------------------------------------------------------------ régimen de BTC y cartera de funding
    def _regimen_btc(self, cand):
        """True si BTC está en tendencia alcista en la vela de la señal, False si bajista, None si no se sabe."""
        if "btc_alcista" in cand:
            return cand["btc_alcista"]
        media = int((self.f.get("regimen_btc") or {}).get("media", 200))
        ctx = (self.motor.contextos.get(("BTC", cand.get("intervalo") or "1h")) or (None, None))[1]
        return btc_alcista_en(ctx, cand.get("vela_ts") or time.time(), media)

    def _patas_cartera(self):
        return [d for d in self.estado["posiciones"].values() if d.get("cartera_funding")]

    def _candidatas_cartera_funding(self, ahora=None):
        """P01-T04 (ADR-001, 30/11/2026): la cartera direccional de funding está ARCHIVADA. Su estudio (V02) fue negativo y
        su única operación cerró en -1,005 R. No rebalancea ni propone patas aunque config.json diga activa=true. Las
        patas que sigan abiertas se gestionan y cierran como cualquier posición; su historia queda en el ledger."""
        return []

    def _equilibrar_cartera(self, aprobadas):
        """Si a la cartera de funding le ha caído una pata en los filtros, descarta la sobrante del otro lado:
        mismos largos que cortos o nada."""
        idx = [k for k, a in enumerate(aprobadas) if a[4].get("cartera_funding")]
        if not idx:
            return aprobadas
        patas = [d for d in self._patas_cartera() if not d.get("cartera_salir")]
        al = [k for k in idx if aprobadas[k][3]["lado"] == "L"]
        as_ = [k for k in idx if aprobadas[k][3]["lado"] == "S"]
        nl, ns = cartera.equilibrar(len(al), len(as_), sum(1 for d in patas if d["lado"] == "L"),
                                    sum(1 for d in patas if d["lado"] == "S"))
        fuera = set(al[nl:] + as_[ns:])
        for k in sorted(fuera):
            _, _, _, cand, plan, decision = aprobadas[k]
            motivos = ["cartera de funding: su pareja no pudo entrar"]
            self.metricas["rechazadas"] += 1
            decision.update(aprobada=False, motivos=motivos)
            self.ledger.registrar("decision", plan["trade_id"], self.origen, moneda=cand["moneda"], lado=cand["lado"],
                                  estrategia=plan["estrategia"], **decision)
            log_op.info("DESCARTADA %s [%s]: %s", nombre_op(cand["lado"], cand["moneda"]), plan["estrategia"], motivos[0])
            self.memoria.abrir_sombra(cand["moneda"], cand["lado"], cand["rasgos"], [], plan, motivos)
        return [a for k, a in enumerate(aprobadas) if k not in fuera]

    def _ampliar_ganadoras(self):
        """Piramidar (SOLO simulado, prueba pedida por Roberto el 19/11/2026): cuando una operación ya tiene el stop en
        la entrada o mejor, se le añade UNA vez 'piramide.fraccion' de su tamaño inicial. La parte añadida arriesga como
        mucho 'piramide.riesgo_max_frac_original' × el riesgo planificado al abrir (con el stop actual), y siempre dentro
        del riesgo abierto máximo y de las posiciones/margen. Al cerrar se guarda el resultado con y sin ampliación."""
        cfg = self.c.get("piramide") or {}
        if self.modo != "simulado" or not cfg.get("activa") or not self.gestor:
            return
        cta = self.gestor.ultima_cuenta
        eq = (cta or {}).get("equity")
        if not eq:
            return
        lim = limites_efectivos(self.c)
        candidatas = [op for op in self.estado["posiciones"].values()
                      if not self.gestor.ampliable(op, self.mids.get(op["moneda"]))]
        if not candidatas:
            return
        # Auditoría 19/11 (R-01): una ampliación es una ENTRADA más y pasa los mismos controles. Antes se saltaba la
        # pausa manual, los límites de pérdida, los datos viejos, la conciliación y la exposición.
        bloqueos = self.bloqueos_entrada(eq)
        if bloqueos:
            self.ampliacion_bloqueada = bloqueos
            return
        self.ampliacion_bloqueada = []
        externas = [{"moneda": p["moneda"], "lado": p["lado"], "notional": p["notional"]}
                    for p in (self.gestor.ultimo_informe or {}).get("externas", [])]
        for op in candidatas:
            px = self.mids.get(op["moneda"])
            if not px or not op.get("tam_inicial"):
                continue
            dist = abs(px - op["sl"])
            if dist <= 0:
                continue
            coste = px * costes_fraccion(self.c)[0]
            tope_riesgo = (op.get("riesgo_plan_usd") or 0) * cfg.get("riesgo_max_frac_original", 1.0)
            tam = op["tam_inicial"] * cfg.get("fraccion", 0.5)
            if tope_riesgo > 0:
                tam = min(tam, tope_riesgo / (dist + coste))
            riesgo_add = tam * (dist + coste)
            # La posición AMPLIADA se comprueba como si fuera nueva frente a todas las demás (riesgo abierto, exposición
            # por mercado, bruta, neta y beta) y en el desplome conjunto de su lado.
            ampliada = {"moneda": op["moneda"], "lado": op["lado"], "notional": (op["tam"] + tam) * px,
                        "riesgo_usd": (riesgo_posicion(op) or 0) + riesgo_add}
            otras = [self._resumen_riesgo(d) for d in self.estado["posiciones"].values() if d["trade_id"] != op["trade_id"]]
            motivos = comprobar_agregados(ampliada, otras, externas, eq, self.c, lim,
                                          self.betas([op["moneda"]] + [a["moneda"] for a in otras + externas]))
            entrada_media = (op["entrada"] * op["tam"] + px * tam) / (op["tam"] + tam)
            salto = riesgo_salto({"tam": op["tam"] + tam, "entrada": entrada_media, "sl": op["sl"], "lado": op["lado"]},
                                 self.c)
            motivos += self._motivos_salto(op["lado"], salto, eq, lim, excluir=op["trade_id"])
            try:                                            # misma horquilla máxima que una entrada
                niveles = self.info.l2_snapshot(op["moneda"])["levels"]
                bid, ask = float(niveles[0][0]["px"]), float(niveles[1][0]["px"])
                if (ask - bid) / ((ask + bid) / 2) * 100 > lim["spread_max_pct"]:
                    motivos.append("horquilla demasiado ancha")
            except Exception:  # noqa: BLE001
                motivos.append("no pude leer el libro de órdenes")
            if motivos:
                op["ampliacion_esperando"] = motivos[0]   # visible en el estado: por qué aún no se amplía
                continue                                    # se reintenta en otro ciclo
            apal = (cta.get("posiciones", {}).get(op["moneda"]) or {}).get("apal") or 1
            if tam * px / max(float(apal), 1) > (cta.get("libre") or 0) * 0.9:
                continue                                    # sin margen libre suficiente
            añadido = self.gestor.ampliar(op, tam, f"stop en {op['sl']} (entrada {op['entrada']}); riesgo añadido "
                                                   f"≈ {riesgo_add:.2f} USD")
            if añadido:
                log_op.info("AMPLIACIÓN %s %s: +%s", op["moneda"], op.get("estrategia"), añadido)

    def _puede_explorar(self, cand, moneda):
        """P01-T02: la exploración amplia ya no opera (ADR-001). Se conserva el nombre para que ninguna llamada o
        configuración heredada (exploracion_amplia.activa = true) pueda reactivarla: siempre responde que no."""
        return False

    def _motivos_salto(self, lado, salto_nueva, eq, lim, excluir=None):
        """Motivos de bloqueo por desplome conjunto (riesgo.comprobar_salto) con todas las posiciones del bot."""
        posiciones = [d for d in self.estado["posiciones"].values() if d.get("trade_id") != excluir] + \
                     list(self.estado["shadow_abiertas"].values())
        return comprobar_salto({"lado": lado, "riesgo_salto_usd": salto_nueva}, posiciones, eq, self.c, lim)

    def _heredadas(self):
        """F2-07 (A1-Q-008): posiciones abiertas del bot que hoy ya NO podrían abrirse: cartera de funding (archivada),
        exploración amplia (solo mide desde ADR-001) o una estrategia cuyo estado actual no opera en este modo. Siguen
        hasta su salida y ocupan hueco; aquí solo se identifican."""
        out = []
        for d in self.estado["posiciones"].values():
            clave = d.get("estrategia") or ""
            if d.get("cartera_funding") or clave.startswith("cartera_funding"):
                motivo = "cartera de funding archivada"
            elif d.get("exploracion_amplia"):
                motivo = "exploración amplia: solo mide"
            elif clave in estados_estrategia.ARCHIVADAS:
                motivo = "estrategia archivada"
            elif clave and self.modo != "real" and not estados_estrategia.puede_operar(estados_estrategia.estado_efectivo(
                    self.c, clave, self.modo, liga=self.liga_niveles if self.modo != "real" else None), self.modo):
                motivo = "su estrategia ya no opera"
            else:
                continue
            out.append({"moneda": d.get("moneda"), "estrategia": clave or None, "motivo": motivo})
        return out

    def _al_abrir(self, op):
        """Una entrada del bot quedó abierta (al momento o, F4-02, al llenarse una orden límite que esperaba)."""
        self.metricas["abiertas"] += 1
        self.estado["ops_hoy"] = self.estado.get("ops_hoy", 0) + 1
        self.avisar(f"🟢 ABIERTA {nombre_op(op['lado'], op['moneda'])} {op['tam']} a {op['entrada']} · stop {op.get('sl')} · "
                    f"{op.get('estrategia')} · riesgo ≈ {op.get('riesgo_usd') or 0:.2f} USD", "info", op.get("trade_id"))

    @staticmethod
    def _resumen_riesgo(d):
        notional = (d.get("tam") or 0) * (d.get("entrada") or d.get("precio") or 0)
        if d.get("estado") == "entrada_pendiente":          # F4-02: aún en el libro, cuenta lo del plan
            notional = (d.get("tam_plan") or 0) * (d.get("precio_ref") or 0)
        return {"moneda": d["moneda"], "lado": d["lado"], "notional": notional, "riesgo_usd": riesgo_posicion(d)}

    # ------------------------------------------------------------ shadow (sin órdenes)
    def _intencion_shadow(self, cand, plan):
        """Registra lo que el bot HABRÍA hecho. Separa lo observado de lo modelado."""
        moneda, lado = cand["moneda"], cand["lado"]
        s = 1 if lado == "L" else -1
        com = self.c["comisiones"]
        try:
            libro = self.info.l2_snapshot(moneda)["levels"]
            bid, ask = float(libro[0][0]["px"]), float(libro[1][0]["px"])
        except Exception:  # noqa: BLE001
            bid = ask = None
        desl = self.c["riesgo"]["deslizamiento_estimado_pct"] / 100
        ref = (ask if lado == "L" else bid) or self.mids.get(moneda)
        fill = ref * (1 + s * desl) if ref else None
        sl = fill * (1 - s * plan["sl_pct"] / 100) if fill else None
        observado = {"mid": self.mids.get(moneda), "mark": self.marks.get(moneda), "bid": bid, "ask": ask,
                     "funding_h": self.motor.funding_actual.get(moneda), "ts": time.time()}
        modelado = {"fill": fill, "tam": plan["tam"], "stop": sl, "comision_entrada_supuesta": com["taker_pct"],
                    "deslizamiento_supuesto_pct": desl * 100, "riesgo_usd": plan["riesgo_usd"], "estimado": True}
        self.ledger.registrar("shadow_intencion", plan["trade_id"], "shadow", moneda=moneda, lado=lado,
                              estrategia=plan["estrategia"], version=plan.get("version"), motivo=plan["motivo"],
                              observado=observado, modelado=modelado, version_config=conf.VERSION_CONFIG,
                              contexto={"rasgos": cand["rasgos"]})
        self.metricas["intenciones_shadow"] += 1
        self.estado["ops_hoy"] = self.estado.get("ops_hoy", 0) + 1     # mismos límites que una operación real
        plan_m = dict(plan, precio=fill or plan["precio"], fuente="shadow", origen="shadow")
        r = self.memoria.abrir_sombra(moneda, lado, cand["rasgos"], cand.get("ballenas", []), plan_m, [], tipo="shadow")
        if r:
            r["trade_id"] = plan["trade_id"]
        self.estado["shadow_abiertas"][plan["trade_id"]] = {"trade_id": plan["trade_id"], "moneda": moneda, "lado": lado,
                                                             "tam": plan["tam"], "entrada": fill, "sl": sl,
                                                             "riesgo_usd": plan["riesgo_usd"],
                                                             "estrategia": plan["estrategia"], "ts": time.time(),
                                                             "id_mem": r["id"] if r else None}
        log_op.info("SHADOW: habría abierto %s [%s] (sin órdenes)", nombre_op(lado, moneda), plan["estrategia"])

    def vigilar_estrategias(self, cada_seg=3600):
        """Cada hora: ¿alguna estrategia rinde claramente mal? (bootstrap por bloques, corregido por el número de
        estrategias vigiladas). Solo reduce: ×0,5 al degradarse y recuperación GRADUAL con persistencia (×0,75 y
        luego normal). Si tenía autorización para real, se le retira y NO se devuelve sola (ver vigilancia.py)."""
        if time.time() - self.vigilancia_ts < cada_seg:
            return
        self.vigilancia_ts = time.time()
        esperado = {d["clave"]: (d.get("validacion") or {}).get("r_medio") for d in self.motor.todas_las_estrategias()}
        self.vigilancia = vigilancia.evaluar(self.memoria.datos["registros"], esperado)
        # Compatibilidad: el formato anterior guardaba {clave: 0.5}; se migra a fases (reversible: mismo factor).
        previas = self.estado.get("vigilancia_fases")
        if previas is None:
            previas = {k: {"fase": "degradada", "desde": time.time()} for k in self.estado.get("factor_estrategia", {})}
        nuevas, cambios = vigilancia.fases(previas, self.vigilancia)
        self.estado["vigilancia_fases"] = nuevas
        self.estado["factor_estrategia"] = {k: v["factor"] for k, v in nuevas.items()}     # solo factores ≤ 1
        for clave, de, a, texto in cambios:
            if a == "degradada":
                d_def = self.motor.definicion(clave)
                if d_def and self.promociones.autorizada_real(clave, self._huella(d_def)):
                    self.promociones.revocar(clave, "vigilancia automática (rendimiento claramente negativo)")
                    self.promociones.guardar()
                    self.avisar(f"🛑 {clave}: rendimiento claramente negativo. Le he RETIRADO la autorización para dinero "
                                f"real ({texto}). Volver a darla es decisión tuya.", "error")
                self.avisar(f"📉 {clave} rinde claramente mal ({texto}): opera a la mitad de tamaño.", "aviso")
            elif a == "recuperacion":
                self.avisar(f"↗️ {clave} ya no está degradada ({texto}). Sigue a la mitad de tamaño: recupera poco a poco "
                            f"si aguanta 7 días.", "info")
            elif a == "recuperacion_avanzada":
                self.avisar(f"↗️ {clave}: 7 días sin degradarse: pasa a ×0,75 de tamaño.", "info")
            elif a == "normal":
                self.avisar(f"📈 {clave}: recuperada del todo: vuelve a su tamaño normal (nunca por encima del autorizado).",
                            "info")
        self._desviacion_laboratorio()
        self.guardar()

    def _vigilar_salidas(self):
        """F1-01: una operación cuya salida ha fallado ordenes.cierre_intentos_max veces abre un incidente visible
        (componente «ejecucion», clave «salida_atascada:<moneda>»); se resuelve solo cuando la salida se completa. Solo
        informa: el reintento lo hace el gestor."""
        tope = int(self.c["ordenes"].get("cierre_intentos_max", 5))
        atascadas = {}
        for op in self.estado["posiciones"].values():
            if op.get("estado") == "cerrando" and int(op.get("cierre_intentos") or 0) >= tope:
                atascadas[op["moneda"]] = op
        for moneda, op in atascadas.items():
            self.sistema.incidente(
                "ejecucion", f"salida_atascada:{moneda}", "error",
                f"{moneda}: la salida ({op.get('causa_pendiente')}) ha fallado {op.get('cierre_intentos')} veces; "
                f"último fallo: {op.get('cierre_ultimo_fallo') or 'desconocido'}",
                "La posición sigue con su stop, pero la salida pedida no se ha completado. El bot la reintenta cada "
                f"{float(self.c['ordenes'].get('cierre_reintento_tras_tope_seg', 600)) / 60:.0f} min y el mercado está "
                "congelado (sin entradas nuevas en esa moneda).",
                "Revisa la posición en la cuenta; si el exchange rechaza las órdenes, puede hacer falta cerrarla a mano.")
        for moneda in self._salidas_atascadas - set(atascadas):
            self.sistema.resolver("ejecucion", f"salida_atascada:{moneda}")
        self._salidas_atascadas = set(atascadas)

    def _prerregistros_vivos(self):
        """Estado de los prerregistros en vivo de la cuenta principal (17/12/2026). Solo informa."""
        try:
            regs = self.memoria.datos["registros"]
            precios = liga_mod.PreciosArchivo(DIR_ARCHIVO)       # solo se lee al llegar a la muestra
            ref = preregistro.referencia_mercado(precios, precios.monedas())
            return {k: preregistro.estado_vivo(k, preregistro.ops_principal(regs, k), time.time(), referencia_fn=ref)
                    for k, p in preregistro.PRERREGISTROS_VIVOS.items() if p["cuenta"] == "principal"}
        except Exception as e:  # noqa: BLE001  (solo informa)
            return {"error": f"{type(e).__name__}: {e}"}

    def _desviacion_laboratorio(self):
        """CP-A07: si las últimas 30 operaciones de una estrategia quedan por debajo del IC del laboratorio, incidente y
        aviso (una vez). Sin pausa ni reducción de tamaño: solo informa. Se resuelve solo cuando deja de estarlo."""
        try:
            ic = vigilancia.ic_laboratorio(cargar_json(RUTA_ELEGIDA, {}))
            res = vigilancia.desviacion_laboratorio(self.memoria.datos["registros"], ic)
        except Exception as e:  # noqa: BLE001  (solo informa: un fallo aquí no puede tocar la operativa)
            log_sis.warning("No pude comparar las estrategias con el laboratorio: %s", e)
            return
        avisadas = self.estado.setdefault("desviaciones_lab", {})
        self.desviaciones_lab = res
        for clave, d in res.items():
            if d["desviada"]:
                texto = (f"{clave}: sus últimas {d['n']} operaciones van {d['r_medio']:+.2f} R de media, por debajo del "
                         f"límite inferior del IC del laboratorio ({d['ic_inferior']:+.2f} R).")
                self.sistema.incidente("estrategias", f"desviacion_lab:{clave}", "aviso", texto,
                                       "En vivo rinde peor de lo que el laboratorio daba como plausible.",
                                       "Solo es un aviso: el bot sigue operándola igual. Revisa la estrategia.")
                if clave not in avisadas:
                    avisadas[clave] = time.time()
                    self.avisar("⚠️ " + texto + " Sigue operando igual (solo aviso).", "aviso")
            elif clave in avisadas:
                avisadas.pop(clave)
                self.sistema.resolver("estrategias", f"desviacion_lab:{clave}")

    def _seguir_aspirante(self, cand):
        """Idea del departamento de investigación: se sigue en papel con precios reales, SIN órdenes ni dinero.
        No ocupa huecos, no cuenta para los límites ni para el aprendizaje del bot."""
        moneda, lado = cand["moneda"], cand["lado"]
        r = self.c["riesgo"]
        if not r["sl_min_pct"] <= cand["sl_pct"] <= r["sl_max_pct"] or costes_excesivos(self.c, cand["sl_pct"]):
            return       # el examen tampoco las cuenta
        precio = self.mids.get(moneda) or cand["precio_senal"]
        tid = nuevo_trade_id()
        plan = {"precio": precio, "sl_pct": cand["sl_pct"], "salida": cand["salida"], "duracion_min": cand["duracion_min"],
                "estrategia": cand["estrategia"], "version": "inv", "origen": "shadow", "fuente": "aspirante",
                "trade_id": tid}
        reg = self.memoria.abrir_sombra(moneda, lado, {}, [], plan, [], tipo="aspirante")
        if reg is None:
            return
        self.ledger.registrar("shadow_intencion", tid, "shadow", moneda=moneda, lado=lado, estrategia=cand["estrategia"],
                              version="inv", motivo=cand["motivo"], aspirante=cand["aspirante"],
                              observado={"mid": self.mids.get(moneda), "ts": time.time()},
                              modelado={"fill": precio, "estimado": True, "sl_pct": cand["sl_pct"]},
                              version_config=conf.VERSION_CONFIG)

    def _cerrar_aspirante(self, r):
        clave = r.get("modulo") or ""
        self.ledger.registrar("shadow_resultado", r.get("trade_id"), "shadow", moneda=r["moneda"], lado=r["lado"],
                              estrategia=clave, r=r["resultado_r"], causa=r["cierre"], estimado=True,
                              nota="aspirante del departamento de investigación: resultado MODELADO, sin órdenes")
        self.promociones.registrar_evidencia(clave, "shadow", clave.split(":", 1)[-1], r.get("trade_id"),
                                             {"r_modelado": r["resultado_r"]})
        self.promociones.guardar()

    def _cerrar_intencion_shadow(self, r):
        for tid, d in list(self.estado["shadow_abiertas"].items()):
            if d.get("id_mem") == r["id"]:
                self.estado["shadow_abiertas"].pop(tid, None)
                self.ledger.registrar("shadow_resultado", tid, "shadow", moneda=d["moneda"], lado=d["lado"],
                                      estrategia=d["estrategia"], r=r["resultado_r"], causa=r["cierre"], estimado=True,
                                      nota="resultado MODELADO con precios reales; no es una ejecución")
                dd = self.motor.definicion(d["estrategia"])
                if dd:
                    self.promociones.registrar_evidencia(d["estrategia"], "shadow", self._huella(dd), tid,
                                                         {"r_modelado": r["resultado_r"]})
                    self.promociones.guardar()

    def _evidencia_cierre(self, op, res):
        """Una operación simulada cerrada es evidencia 'paper' para la promoción (nunca cambia la etapa)."""
        if self.origen != "simulado":
            return
        if op.get("fuera_piloto"):
            # 12/12/2026: abierta fuera de los mercados del piloto (experimento aparte): no cuenta para la promoción.
            return
        d = self.motor.definicion(op.get("estrategia"))
        if d:
            self.promociones.registrar_evidencia(op["estrategia"], "paper", self._huella(d), op["trade_id"], {
                "r_neto": res.get("r_neto"), "r_bruto": res.get("r_bruto"), "pnl_neto": res.get("pnl_neto"),
                "datos_fills": res.get("datos_fills", "reales"), "ordenes_sin_confirmar": bool(res.get("ordenes_sin_confirmar")),
                "conciliacion_ok": not op.get("entrada_incierta") and op["moneda"] not in self.ej.congelados})
            self.promociones.guardar()

    def actualizar_shadow(self):
        if self.modo != "shadow":
            return
        # Las intenciones sin registro de memoria (p. ej. tras borrarla) se cierran como desconocidas.
        vivos = {r["id"] for r in self.memoria.datos["registros"] if r["tipo"] == "shadow" and r["resultado_r"] is None}
        for tid, d in list(self.estado["shadow_abiertas"].items()):
            if d.get("id_mem") is None and time.time() - d["ts"] > 60:
                # Ya había otra intención igual en seguimiento: esta no se modela por separado.
                self.estado["shadow_abiertas"].pop(tid, None)
                self.ledger.registrar("shadow_resultado", tid, "shadow", moneda=d["moneda"], lado=d["lado"],
                                      estrategia=d["estrategia"], r=None, causa="sin seguimiento propio",
                                      estimado=True, nota="duplicada de otra intención abierta en la misma moneda y lado")
            elif d.get("id_mem") not in vivos and time.time() - d["ts"] > 60 and d.get("id_mem") is not None:
                cerrados = {r["id"] for r in self.memoria.datos["registros"] if r["tipo"] == "shadow"}
                if d["id_mem"] not in cerrados:
                    self.estado["shadow_abiertas"].pop(tid, None)

    # ------------------------------------------------------------ emergencia y comandos
    def emergencia(self):
        """Suelo de emergencia: cierra SOLO las posiciones del bot y se apaga. Nunca toca lo externo."""
        tope = (f"−{self.c['riesgo']['perdida_max_total_pct']}%" + (f" o −{self.c['piloto_real']['perdida_max_usd']} USD del piloto"
                                                                    if self.modo == "real" else ""))
        texto = (f"SUELO DE EMERGENCIA ({tope}): cierro las posiciones DEL BOT "
                 f"y me apago. Las posiciones externas no se tocan.")
        self.avisar("🛑 " + texto, "error")
        if self.cerrar_posiciones_bot("suelo de emergencia"):
            raise SystemExit(SALIDA_DEFINITIVA)

    def cerrar_posiciones_bot(self, causa):
        if not self.gestor:
            return True
        ok = True
        for op in list(self.estado["posiciones"].values()):
            ok &= bool(self.gestor.cerrar(op, causa))
        return ok

    def leer_comandos_panel(self):
        try:
            with open(RUTA_COMANDOS_PANEL, encoding="utf-8") as fh:
                cmds = json.load(fh)
            os.remove(RUTA_COMANDOS_PANEL)
        except (OSError, ValueError):
            return []
        out = []
        for c in cmds if isinstance(cmds, list) else []:
            if isinstance(c, str):
                c = {"cmd": c, "id": None}
            if isinstance(c, dict) and c.get("cmd") in COMANDOS_PERMITIDOS + ("/cerrartodo", "/aplicarconfig", "/laboratorio", "/investigacion",
                                                                              "/stopmanual", "/tpmanual", "/revisarparada"):
                c["origen"] = "panel"
                out.append(c)
        return out

    def _resultado_comando(self, cid, ok, mensaje):
        if not cid:
            return
        res = cargar_json(RUTA_RESULTADOS_COMANDOS, {})
        res[cid] = {"ok": ok, "mensaje": mensaje, "ts": time.time()}
        if len(res) > 50:
            for k in sorted(res, key=lambda k: res[k]["ts"])[:-50]:
                res.pop(k)
        guardar_json(RUTA_RESULTADOS_COMANDOS, res)

    def atender_comandos(self):
        try:
            with open(os.path.join(AQUI, "incidentes_reconocidos.json"), encoding="utf-8") as fh:
                for inc_id in json.load(fh):
                    self.sistema.reconocer(str(inc_id))
            os.remove(os.path.join(AQUI, "incidentes_reconocidos.json"))
        except (OSError, ValueError, TypeError):
            pass
        pendientes = [{"cmd": t.split()[0], "args": t.split()[1:], "origen": "telegram", "id": None}
                      for t in self.tg.comandos()] + self.leer_comandos_panel()
        for c in pendientes:
            cmd, cid = c["cmd"], c.get("id")
            try:
                ok, msg = self.ejecutar_comando(c)
            except ErrorShadow as e:
                ok, msg = False, str(e)
            except SystemExit:
                raise
            except Exception as e:  # noqa: BLE001
                ok, msg = False, f"error con {cmd}: {e}"
            log_sis.info("Comando %s desde %s: %s", cmd, c.get("origen"), "ok" if ok else msg)
            self._resultado_comando(cid, ok, msg)
            if c.get("origen") == "telegram":
                self.tg.enviar(msg, "respuesta")

    def ejecutar_comando(self, c):
        cmd = c["cmd"]
        if cmd == "/estado":
            eq, _ = self.equity()
            lineas = [(f"Modo {self.modo.upper()} · valor {eq if eq is not None else 'desconocido'} USD · "
                       f"{self.estado.get('ops_hoy', 0)} operaciones hoy"),
                      "Entradas permitidas" if not self.bloqueos else "Entradas bloqueadas: " + "; ".join(self.bloqueos)]
            for m, d in self.estado["posiciones"].items():
                lineas.append(f"• {nombre_op(d['lado'], m)} {d.get('tam')} desde {d.get('entrada')} · stop {d.get('sl')}")
            return True, "\n".join(lineas)
        if cmd == "/revisarparada":
            # P08-T03: solo desde el propio equipo (comandos_panel.json) y con confirmación expresa.
            if parada_experimental.CONFIRMACION not in (c.get("args") or []):
                return False, f"Para dar por revisada la parada experimental envía /revisarparada {parada_experimental.CONFIRMACION}."
            p = self._parada_experimental(self.equity()[0])
            if not p["activa"]:
                return False, "No hay ninguna parada experimental activa."
            parada_experimental.revisar(self.ledger, self.origen, c.get("origen") or "panel", p.get("actuales") or {})
            self._parada = dict(activa=False, desde=None, motivos={}, reconocidos=set(p.get("actuales") or {}),
                                actuales=p.get("actuales") or {})
            return True, "Parada experimental revisada. Vuelve a operar solo lo que permitan los estados de estrategia."
        if cmd == "/pausa":
            self.estado["pausa_manual"] = True
            self.guardar()
            return True, "Pausado: no abriré operaciones nuevas. Las abiertas siguen gestionándose."
        if cmd == "/reanudar":
            self.estado["pausa_manual"] = False
            self.estado["pausa_hasta"] = 0
            self.guardar()
            return True, "Reanudado."
        if cmd in ("/cerrarbot", "/cerrartodo"):
            if self.modo == "shadow":
                return False, "SHADOW: este modo no tiene órdenes; no hay posiciones que cerrar."
            alcance = sorted(self.estado["posiciones"])
            confirmado = (c.get("confirmacion") == CONFIRMACION_CIERRE or CONFIRMACION_CIERRE in (c.get("args") or [])
                          or "CONFIRMAR" in (c.get("args") or []))
            if not confirmado:
                return False, (f"Para cerrar SOLO las posiciones del bot ({', '.join(alcance) or 'ninguna'}) envía "
                               f"/cerrarbot CONFIRMAR. Las posiciones externas no se tocan nunca.")
            if c.get("alcance") is not None and sorted(c["alcance"]) != alcance:
                return False, "las posiciones del bot han cambiado desde que confirmaste: vuelve a revisarlas"
            self.estado["pausa_manual"] = True
            ok = self.cerrar_posiciones_bot("orden manual")
            self.guardar()
            return ok, ("Cerradas las posiciones del bot y bot en pausa." if ok else
                        "No se pudo cerrar alguna posición del bot: mantiene su stop. Lo reintento.")
        if cmd in ("/stopmanual", "/tpmanual"):
            return self.ajuste_manual(c)
        if cmd == "/aplicarconfig":
            return self.aplicar_config_nueva()
        if cmd == "/laboratorio":
            return self.lanzar_laboratorio()
        if cmd == "/investigacion":
            return self.lanzar_investigacion()
        if cmd == "/informe":
            partes = []
            for tipo, nombre in (("real", "Operaciones del bot"), ("sombra", "Descartadas (papel)"),
                                 ("shadow", "Shadow (modelado)"), ("backtest", "Laboratorio")):
                n, gan, media = self.memoria.resumen(tipo)
                if n:
                    partes.append(f"{nombre}: {n} · {gan:.0f}% ganadoras · {media:+.2f} R de media")
            return True, "\n".join(partes) or "Todavía no hay resultados."
        return True, "Comandos: /estado /pausa /reanudar /cerrarbot CONFIRMAR /informe"

    def ajuste_manual(self, c):
        """Stop u objetivo de una posición del bot, a mano desde el panel. SOLO simulado, SOLO desde el panel (nunca por
        Telegram) y solo sobre posiciones del propio bot. Las reglas de seguridad están en gestor.ajustar_manual."""
        if c.get("origen") != "panel":
            return False, "Los ajustes manuales solo se piden desde el panel de este equipo."
        if self.modo != "simulado" or not self.gestor:
            return False, "Los ajustes manuales están disponibles solo en modo SIMULADO."
        moneda = str(c.get("moneda") or "")
        op = self.estado["posiciones"].get(moneda)
        if not op:
            return False, f"{moneda or '?'}: no hay una posición abierta del bot en esa moneda"
        precio = c.get("precio")
        if precio is not None:
            try:
                precio = float(precio)
            except (TypeError, ValueError):
                return False, "el precio no es un número"
            if isinstance(c.get("precio"), bool) or not math.isfinite(precio) or precio <= 0:
                return False, "el precio debe ser un número positivo"
        ok, msg = self.gestor.ajustar_manual(op, "stop" if c["cmd"] == "/stopmanual" else "tp", precio)
        log_op.info("Ajuste manual %s %s -> %s: %s", c["cmd"], moneda, precio, msg)
        self.guardar()
        return ok, msg

    @staticmethod
    def _en_marcha():
        """¿Hay un laboratorio o una ronda de investigación en marcha? (bloqueos de menos de 12 h: la misma vigencia que
        usa investigacion.py; con 6 h aquí una ronda larga se daba por terminada mientras seguía corriendo)"""
        for nombre, que in (("laboratorio_semanal.lock", "un laboratorio"), ("investigacion.lock", "una ronda de investigación")):
            try:
                if time.time() - os.path.getmtime(os.path.join(AQUI, nombre)) < 12 * 3600:
                    return que
            except OSError:
                pass
        return None

    def _lanzar_aparte(self, args, que):
        """Proceso APARTE que sigue aunque el bot se reinicie. Solo añade evidencia: nunca activa nada."""
        import subprocess
        ocupado = self._en_marcha()
        if ocupado:
            return False, f"Ya hay {ocupado} en marcha."
        carpeta = os.path.join(AQUI, "solicitudes")
        if os.name != "nt" and os.environ.get("INVOCATION_ID") and os.path.isdir(carpeta):
            # En el servidor (systemd): se pide con un archivo y systemd lo lanza en SU servicio, con sus propios
            # límites; así un reinicio del bot no lo corta y su memoria no cuenta contra la del bot.
            try:
                with open(os.path.join(carpeta, que), "w", encoding="utf-8") as fh:
                    fh.write(str(time.time()))
            except OSError as e:
                return False, f"No pude pedir {que}: {e}"
            self.estado.setdefault("agenda", {})[que] = time.time()
            log_sis.info("%s solicitado a systemd.", que.capitalize())
            return True, f"{que.capitalize()} solicitado: el servidor lo lanza en su propio servicio."
        flags = 0
        if os.name == "nt":
            flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        try:
            # P08-T05: el proceso de investigación arranca SIN credenciales de Hyperliquid.
            subprocess.Popen([sys.executable] + args, cwd=AQUI, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, creationflags=flags, close_fds=True,
                             env=dict(cerrojo_real.entorno_investigador(os.environ), PYTHONIOENCODING="utf-8"))
        except OSError as e:
            return False, f"No pude lanzar {que}: {e}"
        self.estado.setdefault("agenda", {})[que] = time.time()
        log_sis.info("%s lanzado en segundo plano.", que.capitalize())
        return True, f"{que.capitalize()} lanzado en segundo plano. El resultado queda en registro/ y en el panel."

    def lanzar_laboratorio(self):
        """Lanza el laboratorio (laboratorio_semanal.py: registro, bloqueo contra duplicados y aviso)."""
        ok, motivo = experimentos.puede_agendarse("laboratorio_semanal")      # P11-T01: sin ficha no se lanza
        if not ok:
            return False, motivo
        return self._lanzar_aparte([os.path.join(AQUI, "laboratorio_semanal.py"), "--presupuesto", "600"], "laboratorio")

    def lanzar_investigacion(self):
        """Ronda del departamento de investigación (ideas nuevas con el rigor del laboratorio)."""
        ok, motivo = experimentos.puede_agendarse("investigacion_nocturna")   # P11-T01 / ADR-002: congelada
        if not ok:
            return False, motivo
        return self._lanzar_aparte([os.path.join(AQUI, "investigacion.py"), "--ideas", "60", "--minutos", "90",
                                    "--presupuesto", "300"], "investigacion")

    def agenda(self, ahora=None):
        """Calendario propio (no depende de las tareas de Windows ni de que el PC estuviera encendido a la hora):
        laboratorio el domingo desde las 04:00 y ronda de investigación de lunes a sábado desde las 02:30 (hora
        local); si se perdió una por tener el PC apagado, se recupera en cuanto se puede. Nunca dos a la vez."""
        cfg = dict({"activa": True}, **(self.c.get("agenda") or {}))
        ahora = time.time() if ahora is None else ahora
        if not cfg["activa"] or ahora - getattr(self, "_agenda_ts", 0) < 600 or self._en_marcha():
            return None
        self._agenda_ts = ahora
        hecho = self.estado.setdefault("agenda", {})
        # P11-T04: revisiones prefijadas (solo escriben informes en registro/; nunca cambian reglas ni parámetros).
        for tipo, funcion in (("semanal", revisiones.revision_semanal), ("mensual", revisiones.revision_mensual)):
            if revisiones.toca(hecho.get(f"revision_{tipo}"), ahora, tipo):
                try:
                    funcion(AQUI, ahora)
                    hecho[f"revision_{tipo}"] = ahora
                except Exception as e:  # noqa: BLE001  (un informe que falla no toca la operativa)
                    log_sis.warning("Revisión %s: %s", tipo, e)

        def ultima(que, archivo):
            try:
                return max(hecho.get(que, 0), os.path.getmtime(os.path.join(AQUI, archivo)))
            except OSError:
                return hecho.get(que, 0)
        t = time.localtime(ahora)
        inicio_dia = ahora - (t.tm_hour * 3600 + t.tm_min * 60 + t.tm_sec)
        lab = ultima("laboratorio", os.path.join("registro", "laboratorio_semanal.jsonl"))
        inv = ultima("investigacion", os.path.join("registro", "investigacion_informe.json"))
        if (t.tm_wday == 6 and t.tm_hour >= 4 and lab < inicio_dia + 4 * 3600) or ahora - lab > 8 * 86400:
            return self.lanzar_laboratorio()
        # F0-01 (auditoría integral 12/2026): si el último laboratorio terminó con error, se repite al día siguiente
        # (antes el registro del fallo contaba como «hecho» y no se volvía a intentar hasta el domingo siguiente).
        if laboratorio_semanal.toca_reintento(laboratorio_semanal.ultima_ejecucion(AQUI), lab, ahora):
            log_sis.warning("El último laboratorio terminó con error: se repite.")
            return self.lanzar_laboratorio()
        toca_inv = (t.tm_wday != 6 and (t.tm_hour, t.tm_min) >= (2, 30) and inv < inicio_dia + 2.5 * 3600) \
            or ahora - inv > 36 * 3600
        if toca_inv and experimentos.puede_agendarse("investigacion_nocturna")[0]:
            return self.lanzar_investigacion()
        return None

    def aplicar_config_nueva(self):
        """El panel ha guardado un config.json nuevo. Se valida OTRA VEZ aquí (con las mismas reglas que al arrancar)
        y, si es válido y no cambia el modo, el bot se reinicia de forma ordenada para aplicarlo. Si no es válido, se
        sigue con la configuración actual."""
        try:
            nueva = cargar_config(dict(os.environ))
        except conf.ErrorConfig as e:
            return False, f"La configuración guardada NO es válida; sigo con la actual. Motivo: {e}"
        for k in ("modo", "red", "real", "piloto_real"):
            if nueva.get(k) != self.c.get(k):
                return False, f"La configuración nueva cambia «{k}»: eso no se aplica desde el panel. Sigo con la actual."
        self.reinicio_pedido = True
        self.parar.set()
        self.despertar.set()
        log_sis.info("Configuración nueva válida: reinicio ordenado para aplicarla.")
        return True, "Configuración válida. Me reinicio de forma ordenada para aplicarla (unos segundos)."

    # ------------------------------------------------------------ métricas para el panel
    def monedas_abiertas(self):
        return {op["moneda"] for op in self.estado["posiciones"].values()}

    def inicio_cuenta_simulada(self):
        """Momento de la última puesta a cero de la cuenta simulada (0 si no hubo o no es simulado). La puesta a cero
        exige reiniciar, así que basta leerlo una vez."""
        if not hasattr(self, "_inicio_simulada"):
            self._inicio_simulada = 0.0
            if self.modo == "simulado":
                try:
                    marcas = [datetime.strptime(n, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc).timestamp()
                              for n in os.listdir(DIR_REINICIOS) if re.fullmatch(r"\d{8}T\d{6}Z", n)]
                    self._inicio_simulada = max(marcas, default=0.0)
                except OSError:
                    pass
        return self._inicio_simulada

    def factor_capital(self, saldo):
        # El modo defensa mira solo las operaciones de la cuenta actual: lo anterior a una puesta a cero no cuenta.
        desde = self.inicio_cuenta_simulada()
        ultimos = [r["resultado_r"] for r in sorted(self.memoria.cerrados(con_lab=False), key=lambda x: x["cierre_ts"])
                   if r["tipo"] == "real" and r["cierre_ts"] >= desde]
        e = self.estado
        return factor_capital(saldo or 0, e.get("saldo_maximo"), ultimos, self.c["gestion_capital"],
                              e.get("saldo_inicio_dia"), e.get("saldo_inicio_semana"))

    def _curva_valor(self, eq, hist):
        """CP-M17 (auditoría 26/11, T-13): un punto por día UTC en registro/curva_valor.jsonl, sin recortar. Al crearlo
        rellena los días desde la puesta a cero (historial_saldo o, si no hay, saldo inicial + cierres del ledger)."""
        ahora = time.time()
        hoy = curva_valor.dia_utc(ahora)
        if getattr(self, "_curva_dia", None) == hoy:
            return
        papel = getattr(self.ej, "ex", None)
        saldo_inicial = papel.d.get("saldo_inicial") if isinstance(getattr(papel, "d", None), dict) else None
        try:
            curva_valor.registrar(os.path.join(DIR_REGISTRO, curva_valor.ARCHIVO), ahora, eq,
                                  self.inicio_cuenta_simulada(), saldo_inicial, lambda: self.ledger.leer()[0], hist)
            self._curva_dia = hoy
        except Exception as e:  # noqa: BLE001  (un informe: nunca para el bot)
            log_sis.warning("No pude escribir la curva de valor diaria: %s", e)

    def escribir_panel(self):
        """Foto del estado de TRADING para el panel (la del sistema va en estado_sistema.json)."""
        try:
            e = self.estado
            eq, libre = self.equity()
            cta = self.gestor.ultima_cuenta if self.gestor else None
            hist = e.setdefault("historial_saldo", [])
            if eq is not None and (not hist or time.time() - hist[-1][0] >= 300):
                hist.append([int(time.time()), round(eq, 4)])
                del hist[:-3000]                    # solo para el gráfico; la curva completa va en curva_valor.jsonl
            if eq is not None:
                self._curva_valor(eq, hist)
            inf = (self.gestor.ultimo_informe if self.gestor else None) or {}
            posiciones = []
            for m, d in e["posiciones"].items():
                p = (cta or {}).get("posiciones", {}).get(m, {})
                px = self.mids.get(m)
                liq = p.get("liq")
                mark = self.marks.get(m) or ((p.get("notional") or 0) / p["tam"] if p.get("tam") else None)
                mark_ts = self.marks_ts.get(m) or ((cta or {}).get("ts") if p.get("tam") else None)
                posiciones.append({
                    "trade_id": d["trade_id"], "moneda": m, "lado": d["lado"], "estado": d.get("estado"),
                    "entrada": d.get("entrada"), "precio_mid": px, "precio_mark": self.marks.get(m), "tam": d.get("tam"),
                    "pnl_no_realizado": p.get("pnl"), "sl": d.get("sl"), "sl_inicial": d.get("sl_inicial"),
                    "tp1": d.get("tp1"), "tpf": d.get("tpf"), "tp1_hecho": d.get("tp1_hecho"),
                    "en_breakeven": d.get("en_breakeven"), "stop_verificado": m not in (self.gestor.sin_stop if self.gestor else {}),
                    "stop_verificado_ts": d.get("stop_verificado_ts"), "abierta_ts": d.get("abierta_ts"),
                    "limite_ts": (d.get("abierta_ts") or 0) + (self.gestor.duracion_efectiva_min(d) * 60 if self.gestor else 0),
                    "duracion_estrategia_min": d.get("duracion_min"), "r_usd": d.get("r_usd"), "riesgo_usd": d.get("riesgo_usd"),
                    "notional": p.get("notional"), "margen": p.get("margen"), "apalancamiento": p.get("apal"),
                    "liquidacion": liq, "liquidacion_estimada": self.modo != "real",
                    # Referencias de precio EXPLÍCITAS: el stop del exchange se activa con la MARCA; el stop dinámico
                    # local usa salida.precio_trailing. Distancias medidas desde la marca (la que activa el stop).
                    "referencia_stop": "mark", "referencia_trailing": self.cs.get("precio_trailing", "mid"),
                    "precio_mark_ts": mark_ts, "precio_mid_ts": self.mids_ts,
                    "divergencia_mark_mid_pct": (abs(mark - px) / px * 100) if mark and px else None,
                    "distancia_liquidacion_pct": (abs(mark - liq) / mark * 100) if liq and mark else None,
                    "distancia_stop_pct": (abs(mark - d["sl"]) / mark * 100) if mark and d.get("sl") else None,
                    "riesgo_liquidacion": (self.gestor.riesgo_liquidacion.get(m) if self.gestor else None),
                    "estrategia": d.get("estrategia"), "version": d.get("version"), "motivo": d.get("motivo"),
                    "explorando": d.get("explorando", False), "exploracion_amplia": d.get("exploracion_amplia", False),
                    # F1-07: quién la abrió (estado de la estrategia o nivel de la liga), para la portada.
                    "estado_estrategia": d.get("estado_estrategia"), "nivel_liga": d.get("nivel_liga"),
                    "fuera_piloto": bool(d.get("fuera_piloto")),
                    "cartera_funding": d.get("cartera_funding", False),
                    "congelada": m in self.ej.congelados,
                    # F1-01 / A3-U-023: salida pendiente o atascada (lo pintan la portada y el Taller).
                    "causa_pendiente": d.get("causa_pendiente"), "cerrando_desde_ts": d.get("cerrando_desde_ts"),
                    "cierre_intentos": d.get("cierre_intentos"), "cierre_ultimo_fallo": d.get("cierre_ultimo_fallo"),
                    "salida_atascada": salida_atascada(
                        d, (d.get("abierta_ts") or 0) + (self.gestor.duracion_efectiva_min(d) * 60 if self.gestor else 0),
                        time.time(), self.c.get("segundos_entre_ciclos", 15),
                        int(self.c["ordenes"].get("cierre_intentos_max", 5))) if d.get("abierta_ts") else None,
                    "precio_ref": d.get("precio_ref"), "tam_inicial": d.get("tam_inicial"),
                    "riesgo_plan_usd": d.get("riesgo_plan_usd"), "ampliacion": d.get("ampliacion"),
                    "entrada_cuenta": p.get("entrada"),       # precio medio de la cuenta (incluye una ampliación)
                })
            externas = [dict(x, moneda=x["moneda"]) for x in inf.get("externas", [])]
            abiertas = [{"moneda": x["moneda"], "lado": x["lado"], "notional": x.get("notional") or 0,
                         "riesgo_usd": riesgo_posicion(x)} for x in posiciones]
            expo = exposicion(abiertas, [{"moneda": x["moneda"], "lado": x["lado"], "notional": x["notional"]}
                                         for x in externas], eq)
            lim = limites_efectivos(self.c)
            ini_d, ini_s, mx = e.get("saldo_inicio_dia"), e.get("saldo_inicio_semana"), e.get("saldo_maximo")
            limites = {
                "dia": {"valor_pct": (eq / ini_d - 1) * 100 if eq and ini_d else None, "limite_pct": -lim["perdida_diaria_max_pct"]},
                "semana": {"valor_pct": (eq / ini_s - 1) * 100 if eq and ini_s else None, "limite_pct": -lim["perdida_semanal_max_pct"]},
                "caida": {"valor_pct": -(1 - eq / mx) * 100 if eq and mx else None, "limite_pct": -lim["drawdown_max_pct"]},
                # Fase 3: con reglas simples (simulado) el máximo de operaciones del día ya no se aplica: no se enseña.
                **({} if self._reglas_simples() else
                   {"operaciones_hoy": {"valor": e.get("ops_hoy", 0), "limite": lim["max_operaciones_dia"]}}),
                "riesgo_abierto": {"valor_pct": expo["riesgo_abierto_pct"], "limite_pct": lim["riesgo_abierto_max_pct"]},
            }
            estrategias = []
            for d in self.motor.todas_las_estrategias():
                v = self.promociones.vigente(d["clave"], self._huella(d))
                estrategias.append({"clave": d["clave"], "version": d.get("version"), "activa": d["activa"],
                                    "etapa": v["etapa"], "invalidada": v["invalidada"], "motivo": v["motivo"],
                                    "aprobado_por": v.get("aprobado_por"), "aprobado_ts": v.get("aprobado_ts"),
                                    "informe": v.get("informe"), "laboratorio_superado": d.get("validada"),
                                    "validacion": d.get("validacion"), "params": d.get("params"),
                                    "duracion_min": d.get("duracion_min"),
                                    "duracion_efectiva_min": min(d.get("duracion_min") or 1e12, lim["duracion_max_global_h"] * 60),
                                    "progreso": self.promociones.progreso(d["clave"], self._huella(d))})
            ahora = time.time()
            ballenas = []
            for b in self.ballenas:
                n, media = self.memoria.reputacion(b)
                pt = self.motor.info_lab["puntuacion_ballenas"].get(b) or {}
                cambios = []
                for m in set(self.flujo.eventos):
                    neto = sum(d for t, bb, d, _ in self.flujo._ventana(m, ahora, 3600) if bb == b)
                    if abs(neto) >= 1000:
                        cambios.append({"moneda": m, "neto_1h_usd": round(neto)})
                ballenas.append({
                    "direccion": conf.enmascarar_direccion(b),
                    "regla": "predictiva según el laboratorio" if b in self.motor.info_lab["ballenas_predictivas"]
                             else ("manual" if b in [x.lower() for x in self.c.get("ballenas_manuales", [])]
                                   else "ranking de Hyperliquid (filtros de selección)"),
                    "alta_ts": self.ballena_alta_ts.get(b), "actualizada_ts": self.ballena_leida_ts.get(b),
                    "fresca": ahora - self.ballena_leida_ts.get(b, 0) <= self.c["ballenas"]["datos_max_antiguedad_seg"],
                    "casos": n, "r_medio": round(media, 3) if n else None, "vetada": False,
                    "puntuacion": pt, "etiqueta": ("validada fuera de muestra" if b in self.motor.info_lab["ballenas_predictivas"]
                                                   and self.motor.info_lab["ballenas_validada"] else
                                                   "inferencia" if pt else "observación"),
                    "tiempo_real": b in self.ws_subs, "abiertas": sorted(f"{m}:{lado}" for m, lado in self.pos_ballenas.get(b, {}).items()),
                    "cambios_1h": sorted(cambios, key=lambda x: -abs(x["neto_1h_usd"]))[:8]})
            alertas = [{"ts": t, "severidad": s, "mensaje": m, "trade_id": tid}
                       for t, s, m, tid in (self.alertas + list(self.ej.alertas))[-100:]]
            alertas.sort(key=lambda x: x["ts"], reverse=True)
            datos = {
                "ts": ahora, "modo": self.modo, "origen": self.origen, "red": self.c["red"],
                "cuenta": conf.enmascarar_direccion(self.cuenta) if self.modo == "real" else self.modo,
                "conciliacion_ok": self.conciliacion_ok, "conciliacion_ts": (cta or {}).get("ts"),
                "saldo": eq, "libre": libre, "saldo_ts": (cta or {}).get("ts") if self.modo != "shadow" else None,
                "margen_usado": (cta or {}).get("margen_usado"), "margen_mantenimiento": (cta or {}).get("mantenimiento"),
                "saldo_inicial": e.get("saldo_inicial", eq), "saldo_inicio_dia": ini_d, "saldo_maximo": mx,
                "ops_hoy": e.get("ops_hoy", 0), "operando": not self.bloqueos, "bloqueos": self.bloqueos,
                "parada": self._parada_panel(),
                "posiciones": posiciones, "externas": externas, "posiciones_legado": list(e.get("posiciones_legado", {})),
                "ordenes_externas": inf.get("ordenes_externas", []), "sin_stop": dict(self.gestor.sin_stop) if self.gestor else {},
                "congelados": self.ej.congelados, "exposicion": expo, "limites": limites, "alertas": alertas,
                "shadow_abiertas": list(e["shadow_abiertas"].values()), "intentos_shadow": len(getattr(self.ej, "intentos", [])),
                "historial_saldo": hist, "estrategias": estrategias, "ballenas": ballenas,
                "config": conf.sin_secretos(self.c), "efectiva": conf.efectiva(self.c, self.motor.todas_las_estrategias()),
                "motor": self.motor.resumen(), "mercado": self.mercado.resumen(self.motor.monedas),
                "probador": self.memoria.probador(),
                "mercados_disponibles": sorted(self.meta)[:1000],
                "datos_acumulados": self.datos_acumulados(),
                "cobertura_ballenas": self._cobertura_ballenas(ahora),
                "feed": {"ultimo_seq": self.feed.seq, "escritos": self.feed.escritos, "activo": self.feed.activo,
                         "fuentes": dict(self.fuentes)},
                "riesgo_liquidacion": dict(self.gestor.riesgo_liquidacion) if self.gestor else {},
                "margen": dict(self.gestor.margen) if self.gestor else {},
                "exposicion_beta": self._exposicion_beta(abiertas, externas, eq),
                "comisiones": dict(self.c["comisiones"], nota=(
                    "leídas de la cuenta al arrancar" if self.c["comisiones"].get("fuente") == "cuenta" else
                    "ESTIMACIÓN: tarifa manual de config.json (nivel 0 de Hyperliquid sin descuentos); "
                    "la real depende del volumen de 14 días y del HYPE en staking")),
                "vigilancia": self.vigilancia, "factor_estrategia": self.estado.get("factor_estrategia", {}),
                "prerregistros": self._prerregistros_vivos(),
                "vigilancia_fases": self.estado.get("vigilancia_fases", {}),
                "investigacion": self.resumen_investigacion(),
                "contexto_externo": self.ctx_externo.resumen(),
                "cerebro": self.cerebro.resumen(),
                "cartera_funding": dict(self.estado.get("cartera_funding") or {}, activa=False, archivada=True),
                "carry": self.resumen_carry(),
                "regimen_btc": dict(self.f.get("regimen_btc") or {},
                                    alcista=self._regimen_btc({"intervalo": "4h"})),
                "metricas": self.metricas, "datos_frescos": self.datos_frescos(), "precios_ts": self.mids_ts,
                "gestion": dict(zip(("factor", "motivos"), self.factor_capital(eq))),
                "conciliacion_pnl": getattr(self, "conciliacion_pnl", None),      # CP-A14 (solo informa)
                "aviso_stops": "Un stop se activa con el precio de marca (mark) y se ejecuta a mercado: el precio real "
                               "de salida puede ser peor que el del stop (deslizamiento), sobre todo con movimientos bruscos.",
            }
            guardar_json(RUTA_PANEL, datos)
            self.sistema.marcar("almacenamiento", "correcto", "estado y panel guardados")
        except Exception as ex:
            self.sistema.marcar("almacenamiento", "degradado", f"no pude escribir los datos del panel: {ex}")
            log_sis.debug("panel: %s", ex, exc_info=True)

    def archivar(self):
        """Guarda las velas cerradas que el motor ya tiene (sin peticiones extra) y, cada pocos minutos, el libro.
        Un fallo aquí nunca afecta a la operativa."""
        if self.archivo is None:
            try:
                self.ctx_externo.actualizar(self.motor.monedas, self.mids, self.motor.funding_actual, self.motor.volumen)
            except Exception as e:  # noqa: BLE001
                log_sis.warning("Contexto externo: %s", e)
            return
        try:
            # Una posición abierta en una moneda que salió del universo sigue archivando velas (gráfico del panel).
            # Una petición por vela nueva como mucho: el motor reutiliza el contexto hasta que cierra otra.
            for moneda in self.monedas_abiertas() - set(self.motor.monedas):
                for iv in self.c["motor"]["intervalos"]:
                    self.motor.contexto(self.info, moneda, iv)
            for (moneda, iv), (_, ctx) in list(self.motor.contextos.items()):
                self.archivo.guardar_velas(moneda, iv, ctx.v)
            self.archivo.foto_libro(self.info, self.motor.monedas)
        except Exception as e:  # noqa: BLE001
            log_sis.warning("Archivo de datos: %s", e)
        try:
            self.ctx_externo.actualizar(self.motor.monedas, self.mids, self.motor.funding_actual, self.motor.volumen)
        except Exception as e:  # noqa: BLE001
            log_sis.warning("Contexto externo: %s", e)

    def resumen_investigacion(self):
        """Para el panel: aspirantes en observación con su progreso en vivo, y el último informe (cada 5 min)."""
        cache = getattr(self, "_cache_inv", None)
        if cache and time.time() - cache[0] < 300:
            return cache[1]
        datos = self._resumen_investigacion()
        self._cache_inv = (time.time(), datos)
        return datos

    def _resumen_investigacion(self):
        import investigacion as inv
        reg = inv.cargar_registro(os.path.join(AQUI, "investigacion.json"))
        regs = self.memoria.datos["registros"]
        asp = [{"id": k, "descripcion": v.get("descripcion"), "estado": v["estado"], "fecha": v.get("fecha"),
                "t_lab": (v.get("metricas") or {}).get("t"), "r_lab": (v.get("metricas") or {}).get("r_medio"),
                "vivo": inv.resultados_shadow(regs, "inv:" + k), "objetivo": inv.OPS_JUICIO_SHADOW}
               for k, v in inv.aspirantes(reg).items()]
        informe = cargar_json(os.path.join(DIR_REGISTRO, "investigacion_informe.json"), {})
        cementerio = sorted(((v.get("fecha", ""), v.get("descripcion"), v.get("motivo"))
                             for v in reg["ideas"].values() if v["estado"] == "cementerio"), reverse=True)[:20]
        import validacion as vd
        rv = vd.RegistroVariantes(os.path.join(AQUI, "laboratorio_variantes.json"))
        n_var = max(1, rv.total(), reg["probadas_total"])
        return {"probadas_total": reg["probadas_total"], "variantes_totales": n_var, "familias": rv.efectivas(),
                "t_requerido": round(vd.t_requerido(rv.efectivas(), n_ops=60), 2),
                # CP-M20: el listón propio de las ideas de investigación (familias finas).
                "familias_investigacion": rv.efectivas(fina=True),
                "t_requerido_investigacion": round(vd.t_requerido(rv.efectivas(fina=True), n_ops=60), 2),
                "aspirantes": asp, "en_cementerio": sum(1 for v in reg["ideas"].values() if v["estado"] == "cementerio"),
                "ultimo_informe": {k: informe.get(k) for k in ("fecha", "probadas_hoy", "minutos", "cambios")},
                "cementerio_reciente": [{"fecha": f, "descripcion": dsc, "motivo": m} for f, dsc, m in cementerio],
                "en_revision": [{"id": k, "descripcion": v.get("descripcion"), "fecha": v.get("fecha"), "motivo": v.get("motivo")}
                                for k, v in reg["ideas"].items() if v["estado"] == "lista_revision"]}

    def datos_acumulados(self):
        """Cuántos datos propios lleva acumulados el bot (lo que permite evaluar estrategias nuevas)."""
        def dias(prefijo, carpeta):
            try:
                return len({f.rsplit("_", 1)[1][:10] for f in os.listdir(carpeta) if f.startswith(prefijo + "_")})
            except OSError:
                return 0
        out = {"dias_mercado": dias("ctx", DIR_MERCADO), "min_dias_mercado": 14}
        if getattr(self, "archivo", None) is not None:
            out.update(self.archivo.resumen())
        return out

    # ------------------------------------------------------------ bucle
    def _velas_1h_sombras(self, moneda):
        """CP-M02: velas de 1 h CERRADAS de la moneda para simular las sombras con OHLC. Son las que el bot ya archiva
        (datos_archivo/velas/1h): no añade peticiones. Se releen cuando falta la última vela cerrada (como mucho una vez por
        minuto y moneda). Si el archivo no está al día (la última vela acabó hace más de 2 h, p. ej. la moneda salió del
        universo), None: la sombra sigue con el precio."""
        ahora = time.time()
        guardado = self._velas_sombras.get(moneda)
        if guardado:
            leido, vs = guardado
            al_dia = vs and vs[-1][0] + 3600 >= (ahora // 3600) * 3600
            if al_dia or ahora - leido < 60:
                return vs
        vs = None
        if self.archivo:
            try:
                filas = archivo_mod.leer_velas(DIR_ARCHIVO, moneda, "1h")[-400:]
                vs = [(int(v["t"]) / 1000, float(v["o"]), float(v["h"]), float(v["l"]), float(v["c"])) for v in filas]
            except (OSError, ValueError, KeyError, TypeError):
                vs = None
            if not vs or vs[-1][0] + 3 * 3600 < ahora:
                vs = None
        self._velas_sombras[moneda] = (ahora, vs)
        return vs

    MARGEN_LIMITE_DIRECCION = 0.15      # aviso cuando queda menos del 15 % de las peticiones que admite la dirección

    def _vigilar_limite_direccion(self, cada_seg=3600, ahora=None):
        """CP-A09: SOLO en real. Hyperliquid limita las acciones por dirección (userRateLimit: peticiones usadas frente al
        cupo, que crece con el volumen operado). Cada hora se lee y, si queda poco margen, incidente y aviso: sin margen
        el exchange rechazaría las órdenes, también las de proteger o cerrar. No cambia nada del simulado."""
        ahora = ahora or time.time()
        if self.modo != "real" or ahora - getattr(self, "_limite_dir_ts", 0) < cada_seg:
            return
        self._limite_dir_ts = ahora
        try:
            r = self.info.user_rate_limit(self.cuenta)
            usadas, cupo = int(r.get("nRequestsUsed") or 0), int(r.get("nRequestsCap") or 0)
        except Exception as e:  # noqa: BLE001  (solo vigila: un fallo aquí no puede tocar la operativa)
            log_sis.warning("No pude leer el límite de peticiones de la dirección: %s", ocultar_secretos(str(e)))
            return
        quedan = cupo - usadas
        self.limite_direccion = {"ts": ahora, "usadas": usadas, "cupo": cupo, "quedan": quedan}
        if cupo and quedan < cupo * self.MARGEN_LIMITE_DIRECCION:
            texto = (f"quedan {quedan} de {cupo} peticiones por dirección en Hyperliquid ({usadas} usadas); sin margen "
                     f"rechazaría las órdenes, también las de proteger o cerrar")
            self.sistema.incidente("ejecucion", "limite_direccion", "error", "Límite por dirección casi agotado: " + texto,
                                   "El cupo crece con el volumen operado (1 petición por cada dólar).",
                                   "Reduce la frecuencia de órdenes o espera; no hagas cancelaciones en bucle.")
            if ahora - self.estado.get("limite_dir_aviso_ts", 0) >= 6 * 3600:
                self.estado["limite_dir_aviso_ts"] = ahora
                self.avisar("⚠️ Límite por dirección casi agotado: " + texto + ".", "error")
        elif cupo:
            self.sistema.resolver("ejecucion", "limite_direccion")

    def _conciliar_pnl(self, cada_seg=3600, ahora=None):
        """CP-A14: cada hora, foto del valor de la cuenta y del PnL no realizado; con la de hace ~24 h se compara el
        cambio del valor con lo que el ledger atribuye (fills, funding y no realizado). Si no cuadra: incidente y aviso
        (una vez al día). Nunca pausa ni bloquea entradas (conciliacion_pnl.py)."""
        ahora = ahora or time.time()
        if self.modo == "shadow" or not self.gestor or ahora - getattr(self, "_pnl_foto_ts", 0) < cada_seg:
            return
        cta = self.gestor.ultima_cuenta
        if not cta:
            return
        self._pnl_foto_ts = ahora
        try:
            fotos = self.estado.setdefault("pnl_fotos", [])
            fotos.append({"ts": ahora, "valor": cta["equity"],
                          "upnl": sum(p.get("pnl") or 0.0 for p in (cta.get("posiciones") or {}).values())})
            del fotos[:-60]
            f0 = conciliacion_pnl.elegir_foto(fotos[:-1], ahora)
            if not f0:
                return
            eventos, _ = self.ledger.leer(desde_iso=datetime.fromtimestamp(f0["ts"] - 3600, timezone.utc).isoformat())
            ajustes = [a.get("ts") or 0 for a in ((getattr(self.ej, "ex", None) and getattr(self.ej.ex, "d", {}) or {})
                                                   .get("ajustes_capital") or [])]
            res = conciliacion_pnl.comprobar(f0, fotos[-1], eventos, ajustes)
        except Exception as e:  # noqa: BLE001  (solo informa: un fallo aquí no puede tocar la operativa)
            log_sis.warning("No pude conciliar el PnL de 24 h: %s", e)
            return
        self.conciliacion_pnl = res
        if res["estado"] == "diferencia":
            self.discrepancia_pnl = res["texto"]            # P13: bloquea de inmediato los niveles de la liga
            self.sistema.incidente("conciliacion", "pnl_24h", "aviso", "El PnL atribuido no cuadra con la cuenta: " + res["texto"],
                                   "Algo movió la cuenta sin quedar en el ledger (un fill sin atribuir, una operación a "
                                   "mano, un ajuste...).", "Solo es un aviso: el bot sigue operando. Revisa el ledger.")
            if ahora - self.estado.get("pnl_aviso_ts", 0) >= 86400:
                self.estado["pnl_aviso_ts"] = ahora
                self.avisar("⚠️ Conciliación de 24 h: " + res["texto"] + ". Sigue operando igual (solo aviso).", "aviso")
        elif res["estado"] == "ok":
            self.discrepancia_pnl = None
            self.sistema.resolver("conciliacion", "pnl_24h")

    # ------------------------------------------------------------ P13: liga de estrategias
    def _iniciar_liga(self):
        lgc = self.c.get("liga") or {}
        if not lgc.get("activa") or lgc.get("evaluacion") != "runtime":
            return
        try:
            self.liga = liga_mod.Liga(RAIZ_LIGA, self.c)
            self._registrar_liga()
            self.liga.guardar()
            self.liga_niveles = self.liga.estados_operativos()
        except Exception as e:  # noqa: BLE001  (sin liga, todo sigue en sombra: cerrado por defecto)
            log.warning("Liga de estrategias no disponible (todo sigue en SOMBRA): %s", e)
            self.liga, self.liga_niveles = None, {}

    def _registrar_liga(self, ahora=None):
        import validacion as vd
        defs = {e["clave"]: e for e in self.motor.todas_las_estrategias()}
        vistas = {r.get("modulo") for r in self.memoria.datos["registros"] if r.get("modulo")}
        try:                       # A-04 (Roberto, 02/12/2026): el mismo listón por FAMILIAS que el laboratorio
            n_var = max(1, vd.RegistroVariantes(os.path.join(AQUI, "laboratorio_variantes.json")).efectivas())
        except Exception:  # noqa: BLE001
            n_var = None
        return self.liga.registrar(liga_mod.catalogo(
            self.c, defs, vistas, identidad_cerebro=dict(getattr(self.cerebro, "identidades", None) or {}),
            carpeta=AQUI, n_variantes={k: n_var for k in defs} if n_var else None), ahora)

    def _sello_liga(self, clave, cand, ahora=None):
        """P13: campos comunes de la propuesta (versión, experimento, tiempos, antigüedad de datos)."""
        if not self.liga:
            return None
        ahora = ahora or time.time()
        iv = cand.get("intervalo")
        seg = {"15m": 900, "1h": 3600, "4h": 14400}.get(iv, 3600)
        t_senal = cand["vela_ts"] + seg if cand.get("vela_ts") else ahora
        return {"version": self.liga.version_activa(clave),
                "selector": self.liga.version_activa(f"cerebro_{iv}") if iv else None,
                "experimento": liga_mod.EXPERIMENTO, "ts_info": t_senal, "ts_senal": t_senal,
                "entrada_teorica": self.mids.get(cand["moneda"]),
                "edad_datos_s": round(ahora - self.mids_ts, 1) if self.mids_ts else None,
                "funding_contra_pct_h": (cand.get("rasgos") or {}).get("funding_contra")}

    def _limites_liga(self, clave, nivel, eq):
        """P13: cupos del nivel simulado. Posiciones de ESTA estrategia y riesgo agregado del nivel (y de toda la
        liga para el aprobado). Devuelve la lista de motivos (vacía = cabe)."""
        ln = liga_politica.limites_nivel(self.c, nivel)
        if not ln or not eq:
            return [f"nivel {nivel}: sin límites o sin valor de cuenta"]
        posiciones = list(self.estado["posiciones"].values())
        propias = [d for d in posiciones if d.get("estrategia") == clave]
        if len(propias) >= ln["max_posiciones_por_estrategia"]:
            return [f"nivel {nivel}: {clave} ya tiene {len(propias)} posición(es) (máx. "
                    f"{ln['max_posiciones_por_estrategia']})"]
        del_nivel = sum(riesgo_posicion(d) or 0 for d in posiciones if d.get("nivel_liga") == nivel)
        nueva = eq * ln["riesgo_por_operacion_pct"] / 100
        if (del_nivel + nueva) / eq * 100 > ln["riesgo_agregado_pct"] + 1e-9:
            return [f"nivel {nivel}: riesgo agregado {del_nivel / eq * 100:.2f} % + nueva > {ln['riesgo_agregado_pct']} %"]
        tope_total = liga_politica.limites_nivel(self.c, "SIMULADO_APROBADO")["riesgo_agregado_pct"]
        total_liga = sum(riesgo_posicion(d) or 0 for d in posiciones if d.get("nivel_liga"))
        if (total_liga + nueva) / eq * 100 > tope_total + 1e-9:
            return [f"liga: riesgo agregado de todas las promovidas > {tope_total} %"]
        return []

    def _evaluar_liga(self, ahora=None, forzar=False):
        """P13: cada liga.frecuencia_min, registra versiones y evalúa puertas. Nunca toca órdenes ni capital."""
        if not self.liga:
            return None
        ahora = ahora or time.time()
        if not forzar and ahora - self._liga_ts < float((self.c.get("liga") or {}).get("frecuencia_min", 60)) * 60:
            return None
        self._liga_ts = ahora
        try:
            self._registrar_liga(ahora)
            eventos, _ = self.ledger.leer()
            ops, _ = self.ledger.operaciones()
            # A-11: también lo que aprendizaje archivó. A-01: la hora del mercado (última vela del exchange).
            registros = liga_mod.registros_completos(self.memoria.datos["registros"], getattr(self.memoria, "ruta", None))
            res = self.liga.evaluar({"registros": registros, "ops": ops, "eventos": eventos,
                                     "agresiva": liga_mod.datos_agresiva(AQUI), "carry": liga_mod.datos_carry(AQUI),
                                     "discrepancia_global": self.discrepancia_pnl,
                                     "reloj_mercado": getattr(self.motor, "reloj_mercado", None),
                                     # A-02: precios archivados para la referencia de mercado
                                     "precios": liga_mod.PreciosArchivo(DIR_ARCHIVO)}, ahora)
            self.liga_niveles = self.liga.estados_operativos() if self.modo != "real" else {}
            for cmb in res.get("cambios") or ():
                log.info("LIGA %s: %s -> %s", cmb["participante"], cmb["de"], cmb["a"])
                self.avisar(f"🏟️ Liga: {cmb['participante']} pasa de {cmb['de']} a {cmb['a']} (solo simulado).", "info")
            return res
        except Exception as e:  # noqa: BLE001  (la liga solo mide: un fallo no puede tocar la operativa)
            log.warning("No pude evaluar la liga de estrategias: %s", e)
            return None

    def _cerrar_huerfanas(self, cada_seg=6 * 3600):
        """Cierra en el ledger las operaciones que ya no existen en el bot (gestor.cerrar_huerfanas_ledger): al arrancar
        y después cada 6 h (leer el ledger entero no es gratis)."""
        if not self.gestor or time.time() - getattr(self, "_huerfanas_ts", 0) < cada_seg:
            return []
        self._huerfanas_ts = time.time()
        try:
            cerradas = self.gestor.cerrar_huerfanas_ledger()
        except Exception as e:  # noqa: BLE001
            log_sis.warning("Operaciones huérfanas del registro: %s", e)
            return []
        if cerradas:
            self.avisar(f"Registro: {len(cerradas)} operación(es) sin cierre que ya no existían se han cerrado como "
                        f"huérfanas (resultado desconocido).", "aviso")
        return cerradas

    def conciliacion_inicial(self):
        """Al arrancar: conciliar ANTES de abrir nada. Si algo no cuadra, se queda en modo seguro."""
        if not self.gestor:
            return True
        inf = self.gestor.conciliar(self.mids)
        if inf is None:
            self.avisar("No pude conciliar al arrancar: no abro nada hasta poder leer la cuenta.", "error")
            return False
        problemas = inf["tam_mayor"] + inf["lado_distinto"]
        if problemas:
            self.avisar(f"Al arrancar, la cuenta no cuadra con el registro ({problemas}): modo seguro.", "error")
        self._cerrar_huerfanas()
        self.ledger.registrar("conciliacion", None, self.origen, accion="arranque", resultado={
            k: (len(v) if isinstance(v, list) else v) for k, v in inf.items()})
        return not problemas

    def ejecutar(self):
        self.leer_precios()
        self.conciliacion_ok = self.conciliacion_inicial()
        eq, _ = self.equity()
        banner = {"simulado": "SIMULADO (dinero ficticio)", "shadow": "SHADOW · órdenes deshabilitadas",
                  "real": f"REAL ({self.c['red']}) · subcuenta {conf.enmascarar_direccion(self.cuenta)}"}[self.modo]
        log_sis.info("Bot en marcha · %s · valor %s USD", banner, f"{eq:.2f}" if eq else "desconocido")
        self.tg.enviar(f"🤖 Bot en marcha · {banner}. /ayuda para ver comandos.")
        self.ultimo_ciclo_ts = time.time()
        threading.Thread(target=self._vigilar_cuelgue, daemon=True).start()
        self.iniciar_carry()
        while not self.parar.is_set():
            inicio = self.ultimo_ciclo_ts = time.time()
            ok = True
            try:
                self.atender_comandos()
                if not self.parar.is_set():          # p. ej. reinicio pedido para aplicar configuración
                    self.ciclo()
            except SystemExit:
                raise
            except ErrorShadow as e:
                ok = False
                self.sistema.incidente("ejecucion", "shadow", "error", str(e),
                                       "Algo intentó enviar órdenes en modo shadow y fue bloqueado.",
                                       "Es un fallo del bot: avisa y revisa el registro.")
            except Exception as e:
                ok = False
                log_sis.exception("Error en el ciclo (sigo en el siguiente): %s", e)
                self.sistema.incidente("ciclo", type(e).__name__, "error", f"error en el ciclo: {e}",
                                       "Un ciclo falló; el siguiente lo reintenta. Las posiciones mantienen su stop.",
                                       "Si se repite, revisa el registro de Observabilidad con su traza.")
                if "429" in str(e)[:20]:
                    self.sistema.contadores["reintentos_429"] += 1
            if LIMITADOR is not None:
                self.sistema.contadores["reintentos_429"] = LIMITADOR.reintentos_429
                self.sistema.contadores["esperas_limite"] = LIMITADOR.esperas
                self.sistema.contadores["peso_por_tipo"] = dict(LIMITADOR.por_tipo)
            self.sistema.ciclo(time.time() - inicio, ok)
            if ok:
                self.sistema.resolver("ciclo", "PermissionError")
                self.latido_externo()
            self.sistema.marcar("ciclo", "correcto" if ok else "degradado", f"último ciclo {time.time() - inicio:.1f} s")
            self.sistema.marcar("proceso", "correcto", "en marcha")
            self.vigilar_panel()
            # F4-03 (A2-S-006): un rechazo de Telegram sale como «degradado» (antes, «correcto» solo por haber token).
            est_tg = self.tg.estado() if hasattr(self.tg, "estado") else (
                ("correcto", "Telegram activo") if getattr(self.tg, "activo", False) else ("desactivado", "Telegram no configurado"))
            self.sistema.marcar("notificaciones", *est_tg)
            self.escribir_panel()
            self.sistema.escribir({"modo": self.modo, "version_config": conf.VERSION_CONFIG,
                                   "version_codigo": self._version_codigo()})
            if self.despertar.wait(timeout=self.c["segundos_entre_ciclos"]):
                time.sleep(max(0.0, 5 - (time.time() - inicio)))
            self.despertar.clear()
        self.apagar()

    def iniciar_carry(self):
        """Carry de funding de dos patas dentro del bot (29/11/2026, decisión de Roberto: «intégralo»). SOLO en simulado,
        en su propio hilo, con su cuenta ficticia (papel_carry.json) y su bloqueo carry.lock: no usa papel.py, el
        riesgo ni los huecos de las estrategias, y un fallo suyo no para el ciclo. En real o shadow no arranca."""
        cc = self.c.get("carry") or {}
        self.carry = None
        if self.modo != "simulado":
            self.carry_motivo = "el carry solo funciona en simulado"
        elif not cc.get("activa"):
            self.carry_motivo = "carry.activa = false"
        elif not cc.get("en_bot"):
            self.carry_motivo = "carry.en_bot = false (si quieres, corre aparte con python -m carry.motor)"
        else:
            try:
                from carry.motor import HiloCarry
                from promocion import estado_carry, huella_carry_segura
                huella = huella_carry_segura(self.c)
                self.carry = HiloCarry(AQUI, ledger=self.ledger, parar=self.parar, huella=huella,
                                       evaluar=lambda cerradas: estado_carry(huella, cerradas)).iniciar()
                self.carry_motivo = None
                log_sis.info("Carry de funding SIMULADO en marcha dentro del bot (hilo propio, cuenta ficticia aparte).")
            except Exception as e:  # noqa: BLE001
                self.carry_motivo = f"no pude arrancar el carry: {type(e).__name__}: {e}"
                log_sis.warning("Carry: %s", self.carry_motivo)
        return self.carry

    def resumen_carry(self):
        c = getattr(self, "carry", None)
        if c is None:
            return {"en_bot": False, "motivo": getattr(self, "carry_motivo", "sin arrancar")}
        return c.resumen()

    def _huella(self, d):
        """Huella de la estrategia con el código que está EJECUTANDO este proceso (calculado una vez).
        None si no se puede calcular: entonces nada está autorizado para real. Incluye la identidad del modelo del
        cerebro QUE ESTÁ CARGADO para el intervalo de la estrategia: otro modelo (un coeficiente distinto, otra
        versión de rasgos, un modelo que no carga) -> otra huella o None -> la aprobación no vale."""
        codigo = self._version_codigo()
        if not codigo:
            return None
        try:
            ids = {} if getattr(self.cerebro, "error", None) else (getattr(self.cerebro, "identidades", None) or {})
            modelo = modelo_decisivo(self.c, d.get("intervalo"), ids)
        except ErrorHuella:
            return None
        return huella_segura(d, self.c, codigo=codigo, modelo=modelo)

    def relanzar_panel(self, ahora=None):
        """En Windows nadie más vuelve a arrancar el panel si muere (el 05/11 estuvo así 33 h, y con él el vigilante).
        Como mucho un intento cada 10 min. En el servidor lo hace systemd: aquí no se toca."""
        ahora = ahora or time.time()
        if os.environ.get("INVOCATION_ID") or ahora - getattr(self, "_panel_relanzado", 0) < 600:
            return False
        self._panel_relanzado = ahora
        import subprocess
        exe = os.path.join(os.path.dirname(sys.executable), "pythonw.exe" if os.name == "nt" else "python")
        try:
            subprocess.Popen([exe if os.path.exists(exe) else sys.executable, os.path.join(AQUI, "panel.py")], cwd=AQUI,
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             creationflags=getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))
            log_sis.warning("El panel no daba señales: lo arranco de nuevo.")
            return True
        except OSError as e:
            log_sis.warning("No pude arrancar el panel: %s", e)
            return False

    def comprobar_cuelgue(self, ahora=None):
        """Lo llama un hilo aparte. Si un ciclo no termina en CICLO_COLGADO_SEG (p. ej. una conexión que se queda a medias
        tras un corte de red), sale con código 1 y el lanzador lo rearranca: el estado ya está guardado."""
        ahora = ahora or time.time()
        if self.parar.is_set() or ahora - getattr(self, "ultimo_ciclo_ts", ahora) <= CICLO_COLGADO_SEG:
            return False
        log_sis.critical("El ciclo lleva %.0f min sin terminar: salgo para que el lanzador me reinicie.",
                         (ahora - self.ultimo_ciclo_ts) / 60)
        _salir(1)
        return True

    def _vigilar_cuelgue(self):
        while not self.parar.wait(60):
            self.comprobar_cuelgue()

    def vigilar_panel(self, max_seg=120):
        """El panel es OTRO proceso: se vigila por su latido (panel_latido.json, lo escribe cada 30 s)."""
        lat = cargar_json(os.path.join(AQUI, "panel_latido.json"), {})
        if not lat.get("ts"):
            self.sistema.marcar("panel", "sin_datos", "el panel no ha dado señales (¿está arrancado?)")
            return
        edad = time.time() - lat["ts"]
        if edad > max_seg:
            self.sistema.marcar("panel", "fallido", f"el panel no da señales desde hace {edad:.0f} s")
            self.sistema.incidente("panel", "latido", "aviso", "el panel no responde",
                                   "El bot sigue operando; solo deja de verse el panel.",
                                   "Reinicia el panel (servidor: sudo systemctl restart bot-ballenas-panel).")
            if edad > PANEL_MUERTO_SEG:
                self.relanzar_panel()
        else:
            self.sistema.marcar("panel", "correcto", f"latido hace {edad:.0f} s · {lat.get('peticiones', 0)} peticiones · "
                                f"{lat.get('errores', 0)} errores", ts_dato=lat["ts"])
            self.sistema.resolver("panel", "latido")

    def latido_externo(self, cada_seg=300):
        """Señal de vida a un vigilante externo (Healthchecks.io u otro que reciba un GET). Si el servidor o el
        bot se caen, la señal deja de llegar y ESE servicio avisa: el bot no puede avisar de su propia caída."""
        if not self.latido_url:
            self.sistema.marcar("latido_externo", "desactivado", "HEALTHCHECK_URL no configurada en .env")
            return
        if time.time() - self.latido_ts < cada_seg or (self.latido_hilo and self.latido_hilo.is_alive()):
            return
        self.latido_ts = time.time()

        def enviar():
            try:
                r = requests.get(self.latido_url, timeout=10)
                r.raise_for_status()
                self.sistema.marcar("latido_externo", "correcto", "señal enviada", ts_dato=time.time())
            except Exception as e:  # noqa: BLE001
                self.sistema.marcar("latido_externo", "degradado", f"no se pudo enviar la señal: {type(e).__name__}")
        self.latido_hilo = threading.Thread(target=enviar, daemon=True)
        self.latido_hilo.start()

    def _version_codigo(self):
        if not hasattr(self, "_vc"):
            from promocion import hash_codigo
            try:
                self._vc = hash_codigo()
            except ErrorHuella as e:
                log_sis.error("No puedo calcular la huella del código (%s): ninguna estrategia queda autorizada.", e)
                self._vc = None
        return self._vc

    def apagar(self):
        """Apagado ordenado: no se abren más operaciones, se guarda todo, se intenta conciliar una última vez
        y se CONSERVAN los stops y objetivos en el exchange (no se cancela nada)."""
        log_sis.info("Apagando: dejo de abrir, guardo el estado y conservo stops y objetivos en el exchange.")
        # F4-02 (A2-S-012): el carry termina su pasada antes de salir (os._exit no la corta a medias).
        carry = getattr(self, "carry", None)
        if carry is not None:
            try:
                if not carry.detener(30.0):
                    log_sis.warning("El hilo del carry no terminó en 30 s: su última pasada puede quedar a medias.")
            except Exception as e:  # noqa: BLE001
                log_sis.warning("No pude parar el hilo del carry: %s", e)
        try:
            if self.gestor:
                self.gestor.conciliar(self.mids)
        except Exception as e:  # noqa: BLE001
            log_sis.warning("Conciliación final fallida: %s", e)
        self.guardar()
        self.memoria.guardar()
        self.ledger.registrar("conciliacion", None, self.origen, accion="apagado",
                              posiciones_bot=sorted(self.estado["posiciones"]))
        self.sistema.marcar("proceso", "fallido", "detenido")
        self.sistema.escribir()
        self.tg.enviar("⏹️ Bot detenido. Las posiciones del bot conservan su stop y objetivos en el exchange.", "aviso")
        # El websocket de la librería de Hyperliquid usa hilos que no son 'daemon': si no se cierra, el proceso
        # no termina y un reinicio ordenado se queda colgado.
        try:
            if self.ws_info is not None and hasattr(self.ws_info, "disconnect_websocket"):
                self.ws_info.disconnect_websocket()
        except Exception:  # noqa: BLE001
            pass


# ====================================================================== main
def crear_exchange(agente, url, cuenta, clase=None):
    """Cliente firmante del modo real. F4-03 (A2-E-009): con timeout FINITO (sin él, requests puede esperar para
    siempre y el bucle de un solo hilo se queda sin gestionar stops hasta que el vigilante mata el proceso)."""
    if clase is None:
        from hyperliquid.exchange import Exchange as clase
    return clase(agente, url, vault_address=cuenta, timeout=TIMEOUT_API_SEG)


def crear_cliente(c, entorno, estado):
    """Crea los clientes según el modo. En shadow NO se crea ningún cliente de órdenes."""
    from hyperliquid.info import Info
    from hyperliquid.utils import constants
    url = constants.TESTNET_API_URL if c["red"] == "testnet" else constants.MAINNET_API_URL
    global LIMITADOR
    lim = LIMITADOR = Limitador(log=log_sis)
    import limitador
    limitador.COMPARTIDO = lim          # datos.Api (funding en vivo) comparte el MISMO presupuesto
    if c["modo"] == "shadow":
        info = lim.envolver(Info(url, skip_ws=True, timeout=TIMEOUT_API_SEG))
        return info, EjecutorShadow(log_op), None, url
    ledger = Ledger(DIR_REGISTRO)
    if c["modo"] == "simulado":
        from papel import CuentaPapel, InfoConPapel, PapelDanado
        info_real = lim.envolver(Info(constants.MAINNET_API_URL, skip_ws=True, timeout=TIMEOUT_API_SEG))
        cuenta = "simulado"
        try:
            papel = CuentaPapel(info_real, RUTA_PAPEL, c["saldo_simulado_usd"], c["comisiones"]["maker_pct"] / 100,
                                c["comisiones"]["taker_pct"] / 100, log_op)
        except PapelDanado as e:                         # F1-03 (A2-E-007): sin bucle de reinicios
            raise ErrorArranque(str(e)) from None
        info = InfoConPapel(info_real, papel, cuenta)
        ej = Ejecutor(papel, info, cuenta, ledger, "simulado", log_op, c["ordenes"], c["riesgo"]["errores_seguidos_para_degradar"])
        return info, ej, cuenta, constants.MAINNET_API_URL
    # ----- REAL: todas las comprobaciones ANTES de crear el cliente firmante
    try:
        cerrojo_real.comprobar_arranque(c["modo"])        # P08-T05: antes de leer ninguna clave
    except cerrojo_real.RealBloqueado as e:
        raise ErrorArranque(str(e)) from None
    ok, motivo = cerrojo_real.confirmacion_valida(c, AQUI)   # P08-T06: confirmación local atada a la huella
    if not ok:
        raise ErrorArranque(f"modo real sin confirmación local del piloto: {motivo}")
    import eth_account
    cuenta = entorno["HL_DIRECCION_CUENTA"].strip().lower()
    info = lim.envolver(Info(url, skip_ws=True, timeout=TIMEOUT_API_SEG))
    agente = eth_account.Account.from_key(entorno["HL_API_WALLET_KEY"].strip())
    verificar_subcuenta(info, c, cuenta, agente.address)
    problemas = verificar_propiedad_inicial(info, cuenta, estado)
    if problemas:
        raise ErrorArranque("la subcuenta tiene posiciones u órdenes que el bot no puede atribuirse: " +
                            "; ".join(problemas) + ". Ciérralas a mano o usa otra subcuenta.")
    if c["comisiones"]["fuente"] == "cuenta":
        try:
            fees = info.user_fees(cuenta)
            c["comisiones"].update(maker_pct=float(fees["userAddRate"]) * 100, taker_pct=float(fees["userCrossRate"]) * 100)
        except Exception as e:  # noqa: BLE001
            raise ErrorArranque(f"no pude leer las comisiones de la cuenta: {e}") from None
    exchange = crear_exchange(agente, url, cuenta)      # se crea el ÚLTIMO, tras todas las comprobaciones
    return info, Ejecutor(exchange, info, cuenta, ledger, "real", log_op, c["ordenes"],
                          c["riesgo"]["errores_seguidos_para_degradar"]), cuenta, url


RUTA_REINICIO_SIMULADO = os.path.join(AQUI, "reiniciar_simulado.json")
# Lo que se conserva del estado al poner a cero la cuenta simulada (no tiene que ver con saldos ni resultados).
CONSERVAR_AL_REINICIAR = ("agenda", "cloids_propios")


def reiniciar_simulado(c):
    """Puesta a cero de la cuenta SIMULADA, a petición (archivo reiniciar_simulado.json). Solo en modo simulado y
    al arrancar (antes de cargar nada). Archiva papel.json y estado.json en archivo_reinicios/<fecha>/ y empieza
    con el saldo inicial (saldo_simulado_usd), sin posiciones ni pérdidas acumuladas (día, semana, máximo, rachas).
    NO toca el ledger (registro/ledger.jsonl: la verdad contable conserva toda la historia) ni el aprendizaje.
    Se niega si la cuenta simulada tiene posiciones u órdenes abiertas. Devuelve True si se aplicó."""
    if not os.path.exists(RUTA_REINICIO_SIMULADO):
        return False
    if c["modo"] != "simulado":
        log_sis.warning("Puesta a cero ignorada: solo existe para el modo simulado (modo actual: %s).", c["modo"])
        return False
    papel = cargar_json(RUTA_PAPEL, {})
    if papel.get("posiciones") or papel.get("ordenes"):
        log_sis.warning("Puesta a cero NO aplicada: la cuenta simulada tiene posiciones u órdenes abiertas. Ciérralas "
                        "antes; la petición se mantiene.")
        return False
    marca = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    destino = os.path.join(DIR_REINICIOS, marca)
    os.makedirs(destino, exist_ok=True)
    import shutil
    for ruta in (RUTA_PAPEL, RUTA_ESTADO, RUTA_REINICIO_SIMULADO):
        if os.path.exists(ruta):
            shutil.copy2(ruta, os.path.join(destino, os.path.basename(ruta)))
    estado = cargar_json(RUTA_ESTADO, {})
    nuevo = {k: estado[k] for k in CONSERVAR_AL_REINICIAR if k in estado}
    nuevo["modo"] = "simulado"
    guardar_json(RUTA_ESTADO, nuevo)
    if os.path.exists(RUTA_PAPEL):
        os.remove(RUTA_PAPEL)              # (copiado en el archivo) la cuenta simulada se crea de nuevo con el saldo inicial
    os.remove(RUTA_REINICIO_SIMULADO)
    log_sis.warning("Cuenta SIMULADA puesta a cero: saldo inicial %s USD, sin posiciones ni pérdidas acumuladas. "
                    "Copia de lo anterior en %s. El ledger conserva toda la historia.", c["saldo_simulado_usd"], destino)
    return True


def claves_sin_efecto(c):
    """F1-07 (A3-I-011): claves de config.json que sugieren que el cerebro, la exploración o la memoria deciden, cuando
    desde ADR-001 (30/11/2026) solo miden. No cambian nada; --validar-config las señala para no confundir."""
    avisos = []
    cer, ea = c.get("cerebro") or {}, c.get("exploracion_amplia") or {}
    if cer.get("decide"):
        avisos.append("cerebro.decide = true no tiene efecto: el cerebro solo mide (ADR-001).")
    if cer.get("exploracion_simulado"):
        avisos.append(f"cerebro.exploracion_simulado = {cer['exploracion_simulado']} no tiene efecto: el cerebro solo mide (ADR-001).")
    if ea.get("activa"):
        avisos.append("exploracion_amplia.activa = true no tiene efecto: la exploración amplia ya no es una vía operada (P01-T02).")
    if (c.get("aprendizaje") or {}).get("activo"):
        avisos.append("aprendizaje.* (memoria por vecinos) solo mide: no cambia tamaños ni veta (CP-E04, ADR-001).")
    return avisos


def main(argv=None):
    ap = argparse.ArgumentParser(description="Bot de Hyperliquid")
    ap.add_argument("--validar-config", action="store_true", help="solo valida la configuración y sale")
    ap.add_argument("--migrar-config", action="store_true", help="migra config.json (con copia de seguridad) y sale")
    args = ap.parse_args(argv)
    consola_utf8()
    configurar_logs(AQUI)
    load_dotenv(os.path.join(AQUI, ".env"))
    entorno = dict(os.environ)
    if args.migrar_config:
        cambios = conf.migrar_archivo(RUTA_CONFIG)
        print("\n".join(cambios) if cambios else "La configuración ya está en el formato actual.")
        return 0
    try:
        c = cargar_config(entorno)
    except conf.ErrorConfig as e:
        log_sis.error("%s", e)
        raise SystemExit(SALIDA_DEFINITIVA) from None
    if args.validar_config:
        ef = conf.efectiva(c)
        print(f"Configuración válida. Modo: {c['modo']}.")
        for k, v in ef["riesgo"].items():
            print(f"  riesgo.{k} = {v}  (fuente: {ef['fuente'][k]})")
        lgc = c.get("liga") or {}
        print(f"  liga.activa = {lgc.get('activa')}  liga.autopromocion = {lgc.get('autopromocion')}  "
              f"(P13: solo niveles SIMULADOS; nunca testnet ni real)")
        print(f"  liga.politica = {lgc.get('politica', {}).get('id')} v{lgc.get('politica', {}).get('version')} "
              f"desde {lgc.get('politica', {}).get('vigente_desde')} hash {liga_politica.hash_politica(lgc.get('politica') or {})}")
        for nivel in liga_politica.ORDEN_NIVELES:
            print(f"  liga.riesgo_niveles.{nivel} = {liga_politica.limites_nivel(c, nivel)}")
        print(f"  liga.evaluacion = {lgc.get('evaluacion')} cada {lgc.get('frecuencia_min')} min · caducidad "
              f"{lgc.get('caducidad_dias')} d · enfriamiento {lgc.get('enfriamiento_dias')} d · IC{int(lgc.get('nivel_confianza', 0.9) * 100)}")
        ee = c["estados_estrategia"]
        print(f"  estados_estrategia.por_defecto = {ee['por_defecto']}  (P01-T01: solo SIMULADO_VALIDACION opera en simulado)")
        for k, v in sorted(ee["estrategias"].items()):
            print(f"  estados_estrategia.{k} = {v}")
        for aviso in claves_sin_efecto(c):
            print(f"  AVISO: {aviso}")
        return 0
    # Una sola instancia por carpeta y por cuenta (bloqueo del sistema operativo; se libera solo si el proceso muere).
    clave_cuenta = (entorno.get("HL_DIRECCION_CUENTA", "").strip().lower() if c["modo"] == "real"
                    else f"{c['modo']}:{AQUI}")
    try:
        bloqueo = BloqueoInstancia(AQUI, clave_cuenta).tomar()
    except InstanciaDuplicada as e:
        log_sis.error("NO ARRANCO: %s. Nunca deben operar dos bots la misma cuenta.", e)
        raise SystemExit(SALIDA_DEFINITIVA) from None
    from observabilidad import OBLIGATORIOS_BASE
    obligatorios = OBLIGATORIOS_BASE + (() if c["modo"] == "shadow" else ("ejecucion", "conciliacion"))
    sistema = Sistema(AQUI, umbrales={"datos_mercado": c["riesgo"]["datos_max_antiguedad_seg"] * 2,
                                      "ballenas": c["ballenas"]["datos_max_antiguedad_seg"] * 2,
                                      "ciclo": c["segundos_entre_ciclos"] * 6},
                      obligatorios=obligatorios)
    reiniciar_simulado(c)
    try:
        estado = cargar_estado_seguro(RUTA_ESTADO)
    except EstadoDanado as e:
        log_sis.error("NO ARRANCO: %s", e)
        raise SystemExit(SALIDA_DEFINITIVA) from None
    if estado.get("modo") and estado["modo"] != c["modo"]:
        estado = {}
    try:
        info, ej, cuenta, url = crear_cliente(c, entorno, estado)
    except ErrorArranque as e:
        log_sis.error("NO ARRANCO: %s", e)
        sistema.incidente("proceso", "arranque", "error", f"arranque bloqueado: {e}",
                          "El bot se ha negado a arrancar para no operar en condiciones inseguras.",
                          "Lee el motivo y corrige la configuración o la cuenta.")
        sistema.escribir()
        raise SystemExit(SALIDA_DEFINITIVA) from None
    ledger = ej.ledger if isinstance(ej, Ejecutor) else Ledger(DIR_REGISTRO)
    av = c.get("avisos") or {}
    tg = Telegram(entorno.get("TELEGRAM_TOKEN"), entorno.get("TELEGRAM_CHAT_ID"), logging.getLogger("bot.notificaciones"),
                  ruido=ControlRuido(av.get("dedup_min", 10), av.get("silencio", ""), av.get("zona")))
    promociones = Registro()
    if promociones.corrupto:
        sistema.incidente("promocion", "registro", "error", promociones.corrupto,
                          "Ninguna estrategia queda autorizada para real mientras no se revise.",
                          "Revisa promociones.json (se guarda una copia del original al escribir).")
    if promociones.migrado:
        log_sis.warning("Aprobaciones sin identidad del modelo pasadas a pendiente de revisión: %s",
                        ", ".join(promociones.migrado))
        promociones.guardar()
    bot = Bot(c, info, ej, cuenta, url, tg, ledger, sistema, promociones)
    latido = entorno.get("HEALTHCHECK_URL", "").strip()
    if latido and not latido.startswith("https://"):
        log_sis.warning("HEALTHCHECK_URL debe empezar por https:// ; no se usará.")
        latido = ""
    bot.latido_url = latido
    if c["modo"] == "real":
        promovidas = estrategias_promovidas(c, promociones, bot.motor, bot.cerebro.identidades)
        if not promovidas:
            log_sis.error("NO ARRANCO EN REAL: ninguna estrategia tiene una promoción 'real_habilitado' vigente "
                          "(python promocion.py estado). El laboratorio no autoriza nada por sí solo.")
            raise SystemExit(SALIDA_DEFINITIVA)
        log_sis.warning("*** MODO REAL *** subcuenta %s · estrategias autorizadas: %s · límites del piloto: %s",
                        conf.enmascarar_direccion(cuenta), ", ".join(promovidas), c["piloto_real"])

    def detener(signum, frame):
        log_sis.info("Señal %s recibida: apagado ordenado.", signum)
        bot.parar.set()
        bot.despertar.set()
    for nombre in ("SIGTERM", "SIGINT", "SIGBREAK"):
        if hasattr(signal, nombre):
            try:
                signal.signal(getattr(signal, nombre), detener)
            except (ValueError, OSError):
                pass
    evitar_suspension(log_sis)
    if consola_sin_seleccion(log_sis):
        log_sis.info("Consola protegida: un clic en la ventana ya no puede dejar parado al bot.")
    try:
        bot.ejecutar()
    finally:
        bloqueo.soltar()
    if getattr(bot, "reinicio_pedido", False):
        return SALIDA_REINICIO
    return 0


def _salir(codigo):
    """Sale SIEMPRE, aunque quede algún hilo ajeno vivo (p. ej. el ping del websocket de la librería): el estado ya
    está guardado y el lanzador decide si reinicia según el código."""
    logging.shutdown()
    try:
        sys.stdout.flush()
        sys.stderr.flush()
    except Exception:  # noqa: BLE001
        pass
    os._exit(codigo)


if __name__ == "__main__":
    try:
        _codigo = main() or 0
    except SystemExit as e:
        _codigo = e.code
        if isinstance(_codigo, str):
            print(ocultar_secretos(_codigo), file=sys.stderr)
            _codigo = SALIDA_DEFINITIVA
    except KeyboardInterrupt:
        _codigo = 0
    except BaseException:  # noqa: BLE001  (fallo inesperado: se muestra y se sale con 1 para que el lanzador reinicie)
        import traceback
        print(ocultar_secretos(traceback.format_exc()), file=sys.stderr)
        _codigo = 1
    _salir(_codigo if isinstance(_codigo, int) else 0)
