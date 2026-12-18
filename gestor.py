"""
Gestión de las operaciones DEL BOT: propiedad, conciliación con el exchange, apertura, protección (stop y
objetivos), gestión (sin pérdidas, stop dinámico, tiempo máximo) y cierre.

PROPIEDAD
  Una posición es del bot si y solo si está en su registro (estado["posiciones"], respaldado por el ledger)
  con su trade_id y los CLOID/oid de sus órdenes, y coincide con lo que hay en la cuenta. Todo lo demás es
  EXTERNO: se muestra y cuenta como riesgo, pero el bot NUNCA lo cierra, ni le pone stops, ni cancela sus
  órdenes. Si la cuenta no coincide con el registro (tamaño mayor, lado distinto, órdenes desconocidas en la
  misma moneda) el mercado se CONGELA y se alerta: el bot no sigue operando a ciegas.

  (Separar el bot en una subcuenta dedicada es lo que de verdad evita la ambigüedad: Hyperliquid compensa
  todas las posiciones de una moneda en una sola por cuenta, así que el registro y los CLOID sirven para
  auditar, pero no separan una posición manual de la del bot en la misma cuenta.)

PROTECCIÓN
  - El stop es una orden trigger de mercado, reduce-only, del tamaño de la posición. Se verifica que existe,
    con su tamaño, lado y precio de activación, en CADA ciclo (con la lista de órdenes abiertas, sin
    consultas extra). Si falta o no cuadra: alerta, bloqueo de entradas y la política configurada
    (ordenes.politica_sin_stop: "reponer_y_alertar" o "cerrar").
  - Mover un stop: primero se pone el NUEVO y se verifica; solo después se cancela el viejo (y se verifica).
    Si el viejo no se puede cancelar queda como "sobrante" (también reduce-only, no puede abrir nada) y se
    reintenta. La posición nunca queda sin stop durante el cambio.
  - Tras una salida parcial se rehace el stop con el tamaño que queda.
  - Antes de poner (o reintentar) un stop se mira en la cuenta si ya hay uno del bot que valga: un envío con
    respuesta ambigua nunca acaba en dos stops. Si aun así hay varios, se conserva el correcto y los demás se
    cancelan (verificado).

ENTRADA
  - Orden límite post-only (ALO). Si no se llena en 'espera_limite_seg' se cancela y se CONFIRMA con el exchange
    que está cancelada (o completada). Solo entonces, y solo por lo que falte según la POSICIÓN REAL y los fills,
    se completa con una IOC. Si la cancelación no se confirma (sigue abierta, parcial o desconocida), NO se envía
    nada más: el mercado se congela, se protege el tamaño real y la conciliación lo resuelve.
  - F4-02 (A2-E-013): el ciclo no espera. Con la orden en el libro la operación queda en «entrada_pendiente» y cada
    conciliación la consulta UNA vez; se resuelve al llenarse (del todo o en parte) o al vencer la espera. Un llenado
    parcial queda sin stop hasta el ciclo siguiente (~segundos_entre_ciclos) en vez de ~2 s. Con
    ordenes.entrada_sin_bloqueo = false se vuelve a la espera dentro del ciclo.
  - El trigger del exchange usa el precio de MARCA (mark). El stop dinámico local usa el precio configurado
    (salida.precio_trailing: "mid" o "mark"). Un stop se dispara a un precio y se ejecuta a otro (deslizamiento).
"""

import time

from contabilidad import atribuir_funding, resultado, resumen_fills
from ejecucion import ACTIVOS, FINALES, INCIERTOS, cambiar_estado, id_fill
from estrategia import redondear_precio
from ledger import iso_a_epoch, iso_ms
from riesgo import (NOTIONAL_MINIMO_HL, analisis_salida_stop, comparar_con_plan, redondear_tamano_abajo,
                    riesgo_tras_fill)

TOLERANCIA_TAM = 0.002          # 0,2 % de diferencia de tamaño se considera igual (redondeos)


def nombre_op(lado, moneda):
    return f"{'LARGO' if lado == 'L' else 'CORTO'} {moneda}"


def intervalos_funding(op, fin_ms, ventana_incierta_ms):
    """Un intervalo por cada tamaño que tuvo la posición. Un cambio de tamaño con hora INCIERTA ([ts, tam,
    "incierto"]: detectado localmente, sin fill del exchange) recorta el tramo anterior en 'ventana_incierta_ms':
    el funding de ese hueco no se asigna a nadie (queda sin asignar y visible)."""
    tramos = op.get("tramos_tam") or [[int(op["abierta_ts"] * 1000), op.get("tam_inicial")]]
    out = []
    for k, tr in enumerate(tramos):
        sig = tramos[k + 1] if k + 1 < len(tramos) else None
        hasta = fin_ms if sig is None else (sig[0] - (ventana_incierta_ms if len(sig) > 2 else 0) - 1)
        out.append({"trade_id": op["trade_id"], "moneda": op["moneda"], "lado": op["lado"], "desde_ms": tr[0],
                    "hasta_ms": hasta, "tam": tr[1]})
    return out


SEG_INTERVALO = {"15m": 900, "1h": 3600, "4h": 14400, "1d": 86400}


def intervalo_op(op):
    """Intervalo de velas de la estrategia de la operación (sufijo de la clave: momentum_4h -> 4h); por defecto 4h."""
    iv = op.get("intervalo") or str(op.get("estrategia") or "").rsplit("_", 1)[-1]
    return iv if iv in SEG_INTERVALO else "4h"


def trailing_activo(op, cs):
    """¿Persigue ya el stop al precio? Estado EXPLÍCITO, independiente de cómo se llegó:
      - con objetivo parcial: tras cobrarlo (tp1_hecho) y con el stop en sin pérdidas;
      - sin parcial (fuerza, momentum, o parcial desactivado/imposible por tamaño): solo si
        salida.trailing_sin_parcial = true, una vez en sin pérdidas (avance ≥ breakeven_tras_r).
    Nunca se finge un TP1 ejecutado para activarlo. Mismo criterio que estrategia.SimSalida (laboratorio)."""
    if not op.get("en_breakeven"):
        return False
    if op.get("tp1_hecho"):
        return True
    return bool(cs.get("trailing_sin_parcial")) and not op.get("parcial")


# ============================================================ lectura de la cuenta
def salida_atascada(op, limite_ts, ahora, ciclo_s, tope=5):
    """F1-01 / A3-U-023: ¿hay que avisar de que la salida de esta operación está pendiente? Devuelve
    {"gravedad", "motivo"} o None. «mal» si lleva en «cerrando» más de 2 ciclos (o ha fallado 2 veces) o si ha pasado
    su tiempo máximo y sigue abierta. Solo describe: no decide nada."""
    margen = max(2 * (ciclo_s or 15), 60)
    if op.get("estado") == "cerrando":
        desde = op.get("cerrando_desde_ts")
        n = int(op.get("cierre_intentos") or 0)
        if n >= 2 or (desde and ahora - desde > margen):
            motivo = (f"la salida ({op.get('causa_pendiente') or 'sin causa'}) sigue pendiente"
                      + (f" desde hace {(ahora - desde) / 60:.0f} min" if desde else "")
                      + (f"; {n} intento(s) fallido(s)" if n else "")
                      + (f"; último fallo: {op['cierre_ultimo_fallo']}" if op.get("cierre_ultimo_fallo") else "")
                      + ("; mercado congelado (tope de intentos)" if n >= tope else ""))
            return {"gravedad": "mal", "motivo": motivo}
        return None
    if op.get("estado") in ("abierta", "parcial") and limite_ts and ahora > limite_ts + margen:
        return {"gravedad": "mal", "motivo": f"pasó su tiempo máximo hace {(ahora - limite_ts) / 60:.0f} min y sigue abierta"}
    return None


def leer_cuenta(info, cuenta):
    """Foto de la cuenta. Lanza excepción si no se puede leer (quien llama decide)."""
    st = info.user_state(cuenta)
    posiciones = {}
    for p in st.get("assetPositions", []):
        pos = p["position"]
        szi = float(pos["szi"])
        if szi == 0:
            continue
        liq = pos.get("liquidationPx")
        lev = pos.get("leverage") or {}
        posiciones[pos["coin"]] = {
            "szi": szi, "tam": abs(szi), "lado": "L" if szi > 0 else "S",
            "entrada": float(pos.get("entryPx") or 0), "notional": abs(float(pos.get("positionValue") or 0)),
            "pnl": float(pos.get("unrealizedPnl") or 0), "liq": float(liq) if liq not in (None, "", "null") else None,
            "margen": float(pos["marginUsed"]) if pos.get("marginUsed") not in (None, "") else None,
            "apal": lev.get("value"), "tipo_margen": lev.get("type"),
        }
    ms = st.get("marginSummary") or {}
    ordenes = []
    for o in info.frontend_open_orders(cuenta):
        ordenes.append({"moneda": o["coin"], "oid": o.get("oid"), "cloid": o.get("cloid"),
                        "trigger": bool(o.get("isTrigger")), "trigger_px": float(o.get("triggerPx") or 0),
                        "px": float(o.get("limitPx") or 0), "sz": float(o.get("sz") or 0),
                        "compra": o.get("side") == "B", "reduce_only": bool(o.get("reduceOnly")),
                        "tipo": o.get("orderType")})
    mant = st.get("crossMaintenanceMarginUsed")
    return {"ts": time.time(), "posiciones": posiciones, "ordenes": ordenes,
            "equity": float(ms.get("accountValue") or 0), "libre": float(st.get("withdrawable") or 0),
            "margen_usado": float(ms.get("totalMarginUsed") or 0) if ms.get("totalMarginUsed") is not None else None,
            "mantenimiento": float(mant) if mant not in (None, "") else None}


# ============================================================ conciliación (pura: no cambia nada)
def conciliar(ops, cuenta):
    """Compara el registro del bot (ops: moneda -> operación) con la cuenta. No modifica nada."""
    inf = {"propias": [], "cerradas": [], "tam_menor": [], "tam_mayor": [], "lado_distinto": [], "externas": [],
           "ordenes_bot": [], "ordenes_externas": [], "sin_stop": [], "stop_incorrecto": [], "stops_extra": []}
    por_cloid, por_oid = {}, {}
    for moneda, op in ops.items():
        for cl, o in op.get("ordenes", {}).items():
            por_cloid[cl] = (moneda, o.get("rol"))
            if o.get("oid") is not None:
                por_oid[o["oid"]] = (moneda, o.get("rol"))
    for o in cuenta["ordenes"]:
        if (o.get("cloid") and o["cloid"] in por_cloid) or (o.get("oid") in por_oid):
            inf["ordenes_bot"].append(o)
        else:
            inf["ordenes_externas"].append(o)
    for moneda, p in cuenta["posiciones"].items():
        if moneda not in ops:
            inf["externas"].append(dict(p, moneda=moneda))
    for moneda, op in ops.items():
        p = cuenta["posiciones"].get(moneda)
        if not p:
            inf["cerradas"].append(moneda)
            continue
        if p["lado"] != op["lado"]:
            inf["lado_distinto"].append({"moneda": moneda, "local": op["lado"], "cuenta": p["lado"]})
            continue
        tol = TOLERANCIA_TAM * max(op["tam"], 1e-12)
        if p["tam"] < op["tam"] - tol:
            inf["tam_menor"].append({"moneda": moneda, "local": op["tam"], "cuenta": p["tam"]})
        elif p["tam"] > op["tam"] + tol:
            inf["tam_mayor"].append({"moneda": moneda, "local": op["tam"], "cuenta": p["tam"]})
        else:
            inf["propias"].append(moneda)
        # ¿Stop activo y correcto?
        stop = next((o for o in inf["ordenes_bot"] if o["moneda"] == moneda and o["trigger"]
                     and (o.get("cloid") == op.get("stop_cloid") or o.get("oid") == op.get("stop_oid"))), None)
        extra = [o for o in inf["ordenes_bot"] if o["moneda"] == moneda and o["trigger"] and o is not stop]
        if extra:
            inf["stops_extra"].append({"moneda": moneda, "ordenes": extra})
        if stop is None:
            inf["sin_stop"].append(moneda)
            continue
        problemas = []
        if stop["compra"] == (op["lado"] == "L"):
            problemas.append("lado del stop invertido")
        if not stop["reduce_only"]:
            problemas.append("el stop no es reduce-only")
        tam_ref = min(p["tam"], op["tam"])
        if abs(stop["sz"] - tam_ref) > max(TOLERANCIA_TAM * tam_ref, 1e-9):
            problemas.append(f"tamaño del stop {stop['sz']} ≠ posición {tam_ref}")
        if op.get("sl") and abs(stop["trigger_px"] - op["sl"]) > 1e-6 * max(op["sl"], 1):
            problemas.append(f"trigger {stop['trigger_px']} ≠ stop calculado {op['sl']}")
        if problemas:
            inf["stop_incorrecto"].append({"moneda": moneda, "problemas": problemas})
    return inf


# ============================================================ gestor
class Gestor:
    def __init__(self, cfg, ejecutor, info, cuenta, ledger, estado, meta, log, origen, avisar, guardar,
                 memoria=None, esperar=time.sleep):
        self.c, self.ej, self.info, self.cuenta = cfg, ejecutor, info, cuenta
        self.ledger, self.estado, self.meta, self.log = ledger, estado, meta, log
        self.origen, self.avisar, self.guardar, self.memoria = origen, avisar, guardar, memoria
        self.esperar = esperar
        self.ultima_cuenta = None
        self.funding_actual = {}         # moneda -> % por hora (lo pone el bot en cada ciclo; CP-A08)
        self.arranque, self.ciclo = time.time(), 0          # identifican el ciclo de conciliación (CP-E06)
        self.externas_vistas = set()
        self.sin_stop = {}               # moneda -> motivo (bloquea entradas mientras no se resuelva)
        self.ultimo_informe = None
        self.al_abrir = None             # F4-02: función(op) al abrirse una entrada límite que esperaba en el libro
        self.al_cerrar = None            # función(op, resultado) opcional: el bot la usa para registrar evidencia
        self.riesgo_liquidacion = {}     # moneda -> motivo (bloquea entradas): liquidación demasiado cerca o desconocida
        self.margen = {}                 # foto de margen/mantenimiento (para el panel y los bloqueos)
        estado.setdefault("posiciones", {})

    @property
    def ops(self):
        return self.estado["posiciones"]

    # ------------------------------------------------------------ utilidades
    def _ev(self, tipo_evento, op, /, **datos):
        return self.ledger.registrar(tipo_evento, op["trade_id"], self.origen, moneda=op["moneda"], lado=op["lado"],
                                     estrategia=op.get("estrategia"), version=op.get("version"), **datos)

    def _dec(self, moneda):
        return self.meta[moneda]["szDecimals"]

    def leer(self):
        try:
            self.ultima_cuenta = leer_cuenta(self.info, self.cuenta)
        except Exception as e:  # noqa: BLE001
            self.ej._fallo(f"lectura de la cuenta: {e}")
            self.log.warning("No pude leer la cuenta: %s", e)
            return None
        self.ej._exito_lectura()   # sin esto, tras un corte el estado degradado no se levantaba nunca (bloqueaba entradas)
        return self.ultima_cuenta

    def _registrar_orden(self, op, rol, res, sz, px=None, trigger=None):
        op.setdefault("ordenes", {})[res["cloid"]] = {"rol": rol, "oid": res.get("oid"), "estado": res["estado"],
                                                      "sz": sz, "px": px, "trigger": trigger, "ts": time.time()}
        if res.get("cloid"):
            reg = self.estado.setdefault("cloids_propios", {})
            reg[res["cloid"]] = {"trade_id": op["trade_id"], "moneda": op["moneda"], "rol": rol, "ts": time.time()}
            if len(reg) > 2000:                                # se guardan las más recientes
                for cl in sorted(reg, key=lambda k: reg[k].get("ts", 0))[:len(reg) - 2000]:
                    reg.pop(cl, None)

    def _orden_propia(self, cloid):
        """¿Este CLOID lo creó ESTE bot? Primero el registro persistente; si no está, el ledger (una vez)."""
        if not cloid:
            return None
        reg = self.estado.setdefault("cloids_propios", {})
        if cloid in reg:
            return reg[cloid]
        # F1-03: si no está, se relee el ledger como mucho una vez por minuto (una orden enviada en esta sesión, o
        # justo antes de un corte, también es propia).
        if getattr(self, "_cloids_ledger", None) is None or (
                cloid not in self._cloids_ledger and time.time() - getattr(self, "_cloids_ledger_ts", 0) > 60):
            self._cloids_ledger = {}
            self._cloids_ledger_ts = time.time()
            try:
                eventos, _ = self.ledger.leer()
                for ev in eventos:
                    if ev.get("tipo") == "orden_enviada" and ev.get("cloid") and ev.get("origen") == self.origen:
                        self._cloids_ledger[ev["cloid"]] = {"trade_id": ev.get("trade_id"), "moneda": ev.get("moneda"),
                                                            "rol": ev.get("rol")}
            except Exception as e:  # noqa: BLE001
                self.log.warning("No pude leer el ledger para reconocer órdenes propias: %s", e)
        return self._cloids_ledger.get(cloid)

    def _adoptar_ordenes_propias(self, cuenta):
        """F1-03 (A2-E-002): una orden abierta en la cuenta cuyo CLOID consta en el ledger (orden_enviada) para una
        operación ABIERTA de esa moneda es del bot, aunque el estado guardado no la tenga (el proceso se cortó entre
        enviarla y guardar). Se adopta con su rol; si es un stop y la operación no tiene un stop vivo, pasa a ser SU
        stop. Antes se tomaba por «otra instancia»: congelaba el mercado y se ponía un segundo stop."""
        conocidos = {cl for op in self.ops.values() for cl in op.get("ordenes", {})}
        vivos = {o.get("cloid") for o in cuenta["ordenes"] if o.get("cloid")}
        for o in cuenta["ordenes"]:
            cl = o.get("cloid")
            if not cl or cl in conocidos:
                continue
            op = self.ops.get(o["moneda"])
            if not op or op.get("estado") not in ("abierta", "parcial", "cerrando"):
                continue
            propia = self._orden_propia(cl)
            if not propia or propia.get("trade_id") != op["trade_id"]:
                continue
            rol = propia.get("rol") or ("stop" if o.get("trigger") else "desconocido")
            op.setdefault("ordenes", {})[cl] = {"rol": rol, "oid": o.get("oid"), "estado": "abierta", "sz": o.get("sz"),
                                                "px": o.get("px"), "trigger": o.get("trigger_px") if o.get("trigger") else None,
                                                "ts": time.time(), "adoptada": True}
            self.estado.setdefault("cloids_propios", {})[cl] = {"trade_id": op["trade_id"], "moneda": op["moneda"],
                                                                "rol": rol, "ts": time.time()}
            como = "orden del bot recuperada tras un corte"
            if rol == "stop" and o.get("trigger") and (not op.get("stop_cloid") or op["stop_cloid"] not in vivos):
                op["stop_cloid"], op["stop_oid"] = cl, o.get("oid")
                if o.get("trigger_px"):
                    op["sl"] = o["trigger_px"]
                como = "stop del bot recuperado tras un corte"
            self._ev("conciliacion", op, accion=como, cloid=cl, oid=o.get("oid"), rol=rol)
            self.log.warning("%s: %s (%s, cloid %s).", op["moneda"], como, rol, cl)
            conocidos.add(cl)

    def _adoptar_ampliacion(self, op, tam_cuenta):
        """F1-03 (A2-E-002): la posición es MAYOR que el registro y la diferencia la explican los fills de una orden de
        AMPLIACIÓN de esta operación que consta en el ledger (el proceso se cortó tras enviarla). Se completa la
        ampliación como si hubiera respondido: tamaño, tramos, riesgo y stop del tamaño nuevo."""
        if not op.get("ampliacion_intentada") or op.get("ampliacion"):
            return False
        try:
            eventos, _ = self.ledger.leer()
        except Exception:  # noqa: BLE001
            return False
        envios = [e for e in eventos if e.get("tipo") == "orden_enviada" and e.get("trade_id") == op["trade_id"]
                  and e.get("rol") == "ampliacion" and e.get("cloid") and e["cloid"] not in op.get("ordenes", {})]
        if not envios:
            return False
        cloids = [e["cloid"] for e in envios]
        fills = self.ej.fills(cloids=cloids, desde_ms=int(op["abierta_ts"] * 1000))
        if not fills:
            return False
        añadido = tam_cuenta - op["tam"]
        suma = sum(float(f["sz"]) for f in fills)
        if abs(suma - añadido) > TOLERANCIA_TAM * max(tam_cuenta, 1e-12):
            return False
        for e in envios:
            op.setdefault("ordenes", {})[e["cloid"]] = {"rol": "ampliacion", "oid": None, "estado": "completada",
                                                        "sz": e.get("sz"), "px": e.get("px"), "trigger": None,
                                                        "ts": time.time(), "adoptada": True}
        self._aplicar_ampliacion(op, op["tam"], tam_cuenta, fills, "recuperada tras un corte")
        return True

    def _cancelar_huerfanas(self, ordenes):
        """Órdenes que creó ESTE bot (reduce-only, o entradas) para una operación que ya no está abierta (p. ej. dos entradas en
        la misma moneda que se fusionaron): se cancelan. Son reduce-only, así que cancelarlas nunca abre nada.
        Devuelve las que NO se han podido tratar como propias."""
        abiertas = {o.get("trade_id") for o in self.ops.values()}
        resto = []
        for o in ordenes:
            propia = self._orden_propia(o.get("cloid"))
            if not propia or propia.get("trade_id") in abiertas or \
                    (not o.get("reduce_only") and propia.get("rol") != "entrada"):
                resto.append(o)
                continue
            try:
                estado = self.ej.cancelar(propia.get("trade_id"), "huerfana", o["moneda"], o.get("oid"), o.get("cloid"))
            except Exception as e:  # noqa: BLE001
                estado = f"error: {e}"
            self.ledger.registrar("conciliacion", propia.get("trade_id"), self.origen, moneda=o["moneda"],
                                  accion="orden propia huérfana cancelada", cloid=o.get("cloid"), oid=o.get("oid"),
                                  resultado=estado)
            self.log.warning("Orden propia huérfana en %s (operación %s ya no abierta): cancelada -> %s",
                             o["moneda"], propia.get("trade_id"), estado)
            if estado not in ("cancelada", "completada"):
                resto.append(o)
        return resto

    # ------------------------------------------------------------ conciliación con efectos
    def conciliar(self, mids):
        """Lee la cuenta, la compara con el registro y aplica SOLO acciones seguras sobre posiciones del bot.
        Devuelve el informe (o None si no se pudo leer la cuenta: en ese caso no se hace nada)."""
        self.ciclo += 1                                     # CP-E06: lo cobrado en ESTE ciclo no se recompra en él
        cuenta = self.leer()
        if cuenta is None:
            return None
        # F4-02: entradas límite que esperan en el libro (una consulta cada una; nunca se espera aquí).
        if self._avanzar_entradas_pendientes():
            cuenta = self.leer()
            if cuenta is None:
                return None
        # Entradas a medias o inciertas (el proceso cayó, o la orden de entrada no se pudo confirmar): la cuenta
        # y el estado CONFIRMADO de las órdenes deciden qué se ejecutó. Nunca se reenvía nada.
        for op in [o for o in list(self.ops.values()) if o.get("estado") in ("enviada", "desconocido")]:
            if not self._resolver_entradas(op, cuenta):
                continue
            self._ev("conciliacion", op, accion="entrada incompleta: se reconstruye desde la cuenta")
            op.pop("entrada_incierta", None)
            self._despues_de_entrada(op, {"tam": op.get("tam_plan") or 0.0}, sin_reserva=True)
            cuenta = self.leer()
            if cuenta is None:
                return None
        pendientes = {m: o for m, o in self.ops.items() if o.get("estado") in ("enviada", "desconocido",
                                                                              "entrada_pendiente")}
        # Órdenes de entrada que siguen vivas en una operación ya abierta (p. ej. tras una entrada incierta): son
        # del bot y se cancelan (verificado) para que la posición no siga creciendo sin protección.
        for op in [o for o in self.ops.values() if o.get("estado") == "abierta"]:
            self._cancelar_entradas_vivas(op, cuenta)
        self._adoptar_ordenes_propias(cuenta)
        inf = conciliar({m: o for m, o in self.ops.items() if m not in pendientes}, cuenta)
        # F4-02: la orden límite de una entrada pendiente es del bot (no una orden «desconocida» que congele).
        de_pendientes = {cl for o in pendientes.values() if o.get("estado") == "entrada_pendiente"
                         for cl in o.get("ordenes", {})}
        oids_pend = {x.get("oid") for o in pendientes.values() if o.get("estado") == "entrada_pendiente"
                     for x in o.get("ordenes", {}).values() if x.get("oid") is not None}
        suyas = [o for o in inf["ordenes_externas"] if o.get("cloid") in de_pendientes or o.get("oid") in oids_pend]
        inf["externas"] = [p for p in inf["externas"] if pendientes.get(p["moneda"], {}).get("estado") != "entrada_pendiente"]
        if suyas:
            inf["ordenes_bot"] += suyas
            inf["ordenes_externas"] = [o for o in inf["ordenes_externas"] if o not in suyas]
        self.ultimo_informe = inf
        for moneda in inf["cerradas"]:
            op = self.ops.get(moneda)
            if op:
                self.procesar_cierre(op, None)
        # Primero se averigua qué pasó con las órdenes del bot que ya no están abiertas (p. ej. un objetivo
        # cobrado): así una reducción de tamaño se puede explicar.
        self._ordenes_desaparecidas(cuenta)
        reducidas = set()
        for d in inf["tam_menor"]:
            self._reduccion(self.ops[d["moneda"]], d["cuenta"])
            reducidas.add(d["moneda"])
        adoptadas = set()
        for d in inf["tam_mayor"]:
            op = self.ops[d["moneda"]]
            if self._adoptar_tamano_de_entrada(op, d["cuenta"]) or self._adoptar_ampliacion(op, d["cuenta"]):
                adoptadas.add(d["moneda"])
            else:
                self.ej.congelar(d["moneda"], f"la cuenta no coincide con el registro del bot ({d})", "divergencia",
                                 op["trade_id"])
        for d in inf["lado_distinto"]:
            self.ej.congelar(d["moneda"], f"la cuenta no coincide con el registro del bot ({d})", "divergencia",
                             self.ops[d["moneda"]]["trade_id"])
        for p in inf["externas"]:
            if p["moneda"] not in self.externas_vistas:
                self.externas_vistas.add(p["moneda"])
                self.ledger.registrar("externa", None, self.origen, moneda=p["moneda"], lado=p["lado"], tam=p["tam"],
                                      mensaje="posición que el bot no puede atribuirse: NO la toca")
                self.avisar(f"Posición externa en {p['moneda']} ({nombre_op(p['lado'], p['moneda'])}). "
                            f"El bot no la cierra ni la protege.", "aviso")
        for m in list(self.externas_vistas):
            if m not in cuenta["posiciones"]:
                self.externas_vistas.discard(m)
        inf["ordenes_externas"] = self._cancelar_huerfanas(inf["ordenes_externas"])
        avisos = self.__dict__.setdefault("_avisos_cloid", {})
        for o in inf["ordenes_externas"]:
            if o["moneda"] in self.ops:
                self.ej.congelar(o["moneda"], "hay órdenes desconocidas en un mercado con posición del bot",
                                 "divergencia", self.ops[o["moneda"]]["trade_id"])
            if o.get("cloid") and time.time() - avisos.get(o["moneda"], 0) > 3600:   # como mucho 1 aviso/hora/moneda
                avisos[o["moneda"]] = time.time()
                # Una orden con CLOID que no está en el registro en una cuenta dedicada al bot suele indicar OTRA
                # instancia del bot operando la misma cuenta.
                self.avisar(f"Orden con CLOID desconocido en {o['moneda']}: ¿hay otra instancia del bot usando esta "
                            f"cuenta? No la toco.", "error")
        self.sin_stop = {}
        for moneda in inf["sin_stop"]:
            if moneda in self.ops and moneda not in inf["cerradas"] and moneda not in reducidas | adoptadas:
                self._recuperar_stop(self.ops[moneda], "no hay stop activo")
        for d in inf["stop_incorrecto"]:
            op = self.ops.get(d["moneda"])
            if op and d["moneda"] not in reducidas | adoptadas:   # tras una reducción el stop ya se rehízo
                self._recuperar_stop(op, "; ".join(d["problemas"]))
        # El stop se ha vuelto a comprobar en la cuenta: la fecha de verificación es esta, no la de cuando se colocó.
        malos = set(inf["sin_stop"]) | {d["moneda"] for d in inf["stop_incorrecto"]} | set(self.sin_stop)
        for moneda, op in self.ops.items():
            if op.get("estado") in ("abierta", "parcial") and moneda not in malos and moneda not in inf["cerradas"]:
                op["stop_verificado_ts"] = time.time()
        # Stops del bot que sobran (p. ej. un envío ambiguo que al final sí llegó): se cancelan. Son reduce-only
        # (no pueden abrir nada) y se conserva siempre el stop registrado.
        for d in inf["stops_extra"]:
            op = self.ops.get(d["moneda"])
            if not op:
                continue
            for o in d["ordenes"]:
                cl = o.get("cloid") or self._cloid_por_oid(op, o.get("oid"))
                if cl and cl not in (op.get("stop_cloid"),) and cl not in op.setdefault("sobrantes", []):
                    op["sobrantes"].append(cl)
                    self._ev("proteccion", op, clase="stop", accion="duplicado", cloid=cl, oid=o.get("oid"),
                             motivo="stop del bot de más: se cancela (se conserva el registrado)")
        for op in list(self.ops.values()):
            self._limpiar_sobrantes(op)
        for moneda, op in list(self.ops.items()):
            if moneda not in inf["cerradas"] and moneda not in reducidas | adoptadas and op.get("estado") == "abierta":
                self._reconciliar_tps(op, cuenta)
        self.vigilar_liquidacion(cuenta)
        # Un congelado por orden ambigua se levanta cuando la cuenta vuelve a cuadrar con el registro
        divergentes = {d["moneda"] for d in inf["tam_mayor"] + inf["lado_distinto"] if d["moneda"] not in adoptadas} | \
                      {o["moneda"] for o in inf["ordenes_externas"] if o["moneda"] in self.ops} | set(pendientes)
        for moneda, cg in list(self.ej.congelados.items()):
            op = self.ops.get(moneda)
            incierta = bool(op and (op.get("entrada_incierta") or any(
                o["estado"] in INCIERTOS for o in op.get("ordenes", {}).values())))
            if cg["tipo"] == "ambigua" and time.time() - cg["ts"] > 60 and moneda not in divergentes and not incierta \
                    and moneda not in self.sin_stop:
                self.ej.descongelar(moneda, "la conciliación confirma que la cuenta cuadra con el registro")
            if cg["tipo"] == "divergencia" and moneda not in divergentes and moneda not in self.ops:
                self.ej.descongelar(moneda, "ya no hay divergencia")
        self.guardar()
        return inf

    def vigilar_liquidacion(self, cuenta):
        """Con los datos REALES de la cuenta (liquidationPx, margen de mantenimiento, margen usado, equity) tras abrir
        y durante toda la vida de la operación. La fórmula aproximada solo filtra al entrar; aquí manda el exchange.
          - Liquidación más cerca que el stop (el stop no protegería): alerta y cierre reduce-only de la posición
            del bot.
          - Liquidación demasiado cerca (menos de distancia_liquidacion_min_multiplo_stop × la distancia al stop):
            alerta y bloqueo de entradas nuevas.
          - Liquidación desconocida (posición del bot o externa): incertidumbre visible; con
            politica_riesgo_desconocido = "bloquear", bloquea entradas.
          - Margen de mantenimiento usado demasiado alto frente al valor de cuenta: bloquea entradas."""
        r = self.c["riesgo"]
        antes = dict(self.riesgo_liquidacion)
        self.riesgo_liquidacion = {}
        for moneda, p in cuenta["posiciones"].items():
            op = self.ops.get(moneda)
            marca = p["notional"] / p["tam"] if p.get("tam") else None      # positionValue usa el precio de marca
            liq = p.get("liq")
            if liq is None:
                if r.get("politica_riesgo_desconocido", "bloquear") == "bloquear" and self.origen == "real":
                    self.riesgo_liquidacion[moneda] = "precio de liquidación desconocido (el exchange no lo da)"
                continue
            # F1-01: también vigila las operaciones en «cerrando» (antes solo las abiertas).
            if not op or op.get("estado") not in ("abierta", "cerrando") or not op.get("sl") or not marca:
                continue
            s = 1 if op["lado"] == "L" else -1
            dist_stop = s * (marca - op["sl"])
            dist_liq = s * (marca - liq)
            if s * (liq - op["sl"]) >= 0:
                motivo = f"la liquidación ({liq}) llega ANTES que el stop ({op['sl']})"
                self.riesgo_liquidacion[moneda] = motivo
                if op.get("estado") == "cerrando":
                    # Ya se está intentando cerrar (gestionar lo reintenta): sin esperas tras el tope y, si es la
                    # primera vez que se ve, alerta.
                    op["cierre_proximo_ts"] = 0
                    if moneda not in antes:
                        self._ev("alerta", op, severidad="error", mensaje=motivo, precio_referencia="mark", marca=marca, liq=liq)
                        self.avisar(f"🛑 {moneda}: {motivo} y la salida sigue pendiente; la reintento.", "error")
                    continue
                self._ev("alerta", op, severidad="error", mensaje=motivo, precio_referencia="mark", marca=marca, liq=liq)
                self.avisar(f"🛑 {moneda}: {motivo}. Cierro la posición del bot (reduce-only).", "error")
                self.cerrar(op, "liquidación más cerca que el stop")
            elif dist_stop > 0 and dist_liq < dist_stop * r["distancia_liquidacion_min_multiplo_stop"]:
                motivo = (f"liquidación a {dist_liq / marca * 100:.1f}% y stop a {dist_stop / marca * 100:.1f}% de la "
                          f"marca (mínimo {r['distancia_liquidacion_min_multiplo_stop']}×)")
                self.riesgo_liquidacion[moneda] = motivo
                if moneda not in antes:
                    self._ev("alerta", op, severidad="aviso", mensaje=motivo, precio_referencia="mark", marca=marca, liq=liq)
                    self.avisar(f"⚠️ {moneda}: {motivo}. Bloqueo entradas nuevas.", "aviso")
        eq, mant = cuenta.get("equity"), cuenta.get("mantenimiento")
        self.margen = {"equity": eq, "mantenimiento": mant, "margen_usado": cuenta.get("margen_usado"),
                       "fraccion_mantenimiento": (mant / eq) if mant is not None and eq else None, "ts": cuenta.get("ts")}
        frac = self.margen["fraccion_mantenimiento"]
        if frac is not None and frac > r.get("mantenimiento_max_fraccion_equity", 0.5):
            self.riesgo_liquidacion["_cuenta"] = (f"margen de mantenimiento {frac * 100:.0f}% del valor de la cuenta "
                                                  f"(máximo {r.get('mantenimiento_max_fraccion_equity', 0.5) * 100:.0f}%)")

    @staticmethod
    def _cloid_por_oid(op, oid):
        if oid is None:
            return None
        return next((cl for cl, o in op.get("ordenes", {}).items() if o.get("oid") == oid), None)

    def _resolver_entradas(self, op, cuenta):
        """¿Están TODAS las órdenes de entrada de 'op' en un estado final confirmado? Si alguna sigue viva se
        intenta cancelar (es del bot) y se confirma. Devuelve True si ya se puede reconstruir desde la cuenta."""
        vivas = {o.get("cloid") for o in cuenta["ordenes"]} | {o.get("oid") for o in cuenta["ordenes"]}
        listo = True
        for cl, o in op.get("ordenes", {}).items():
            if o["rol"] != "entrada" or o["estado"] in FINALES:
                continue
            if cl in vivas or (o.get("oid") is not None and o["oid"] in vivas):
                can = self.ej.cancelar_confirmada(op["trade_id"], "entrada", op["moneda"], o.get("oid"), cl)
                cambiar_estado(o, can["estado"], self.log)
                if not can["confirmado"]:
                    listo = False
                continue
            n = self.ej.consultar(cloid=cl)
            if n is None:
                listo = False
            elif n["estado"] == "no_consta":
                # Ni abierta en la cuenta ni conocida por el exchange: no llegó a existir.
                cambiar_estado(o, "cancelada", self.log) if o.get("oid") is None else None
                listo = listo and o.get("oid") is None
            elif n["estado"] in FINALES:
                cambiar_estado(o, n["estado"], self.log)
            else:
                listo = False
        if not listo:
            self.ej.congelar(op["moneda"], "orden de entrada del bot sin estado final confirmado", "ambigua",
                             op["trade_id"])
        return listo

    def _cancelar_entradas_vivas(self, op, cuenta):
        vivas = {o.get("cloid") for o in cuenta["ordenes"]} | {o.get("oid") for o in cuenta["ordenes"]}
        for cl, o in op.get("ordenes", {}).items():
            if o["rol"] == "entrada" and (cl in vivas or (o.get("oid") is not None and o["oid"] in vivas)):
                can = self.ej.cancelar_confirmada(op["trade_id"], "entrada", op["moneda"], o.get("oid"), cl)
                cambiar_estado(o, can["estado"], self.log)

    def _fills_entrada(self, op):
        oids = [o["oid"] for o in op.get("ordenes", {}).values() if o["rol"] == "entrada" and o.get("oid") is not None]
        cloids = [cl for cl, o in op.get("ordenes", {}).items() if o["rol"] == "entrada"]
        return self.ej.fills(oids=oids, cloids=cloids, desde_ms=int(op["abierta_ts"] * 1000) - 60_000)

    def _adoptar_tamano_de_entrada(self, op, tam_cuenta):
        """La posición es MAYOR que el registro. Si la diferencia la explican fills de las órdenes de ENTRADA del
        propio bot (una entrada incierta que acabó llenándose), el tamaño real es del bot: se adopta y se protege
        con un stop del tamaño real. Si no se puede demostrar, no se adopta (divergencia)."""
        if len(op.get("tramos_tam") or []) > 1:
            return False                # ya hubo salidas parciales: no se puede atribuir con certeza
        fills = self._fills_entrada(op)
        if fills is None:
            return False
        suma = sum(float(f["sz"]) for f in fills)
        if abs(suma - tam_cuenta) > TOLERANCIA_TAM * max(tam_cuenta, 1e-12):
            return False
        entrada = sum(float(f["px"]) * float(f["sz"]) for f in fills) / suma if suma else op["entrada"]
        anterior = op["tam"]
        self._registrar_fills(op, fills, "entrada")
        op.update(tam=tam_cuenta, tam_inicial=tam_cuenta, entrada=entrada,
                  tramos_tam=[[int(op["abierta_ts"] * 1000), tam_cuenta]])
        op["riesgo_usd"] = riesgo_tras_fill(tam_cuenta, entrada, op.get("sl") or op.get("sl_inicial"), self.c)
        self._ev("conciliacion", op, accion="tamaño adoptado: lo explican fills de la entrada del propio bot",
                 de=anterior, a=tam_cuenta)
        self.avisar(f"{op['moneda']}: la entrada del bot acabó llenando {tam_cuenta} (registro: {anterior}). "
                    f"Protejo el tamaño real.", "aviso")
        self._recuperar_stop(op, f"tamaño real {tam_cuenta} distinto del registrado {anterior}")
        return True

    def _registrar_fills(self, op, fills, rol, **extra):
        """Registra en el ledger SOLO los fills que no se habían registrado (idempotente)."""
        vistos = set(op.get("fills_vistos") or [])
        for f in fills:
            fid = id_fill(f)
            if fid in vistos:
                continue
            vistos.add(fid)
            self._ev("fill", op, rol=rol, px=float(f["px"]), sz=float(f["sz"]), comision=float(f.get("fee") or 0),
                     pnl_cerrado=float(f.get("closedPnl") or 0) if rol != "entrada" else None, oid=f.get("oid"),
                     cloid=f.get("cloid"), fill_id=fid, ts_exchange=f.get("time"), estimado=False,
                     maker=None if f.get("crossed") is None else not f.get("crossed"), **extra)
        op["fills_vistos"] = sorted(vistos)

    def _ordenes_desaparecidas(self, cuenta):
        """Órdenes del bot que el registro cree abiertas y ya no lo están: se consulta qué pasó."""
        abiertas = {o.get("cloid") for o in cuenta["ordenes"]} | {o.get("oid") for o in cuenta["ordenes"]}
        for op in list(self.ops.values()):
            for cl, o in list(op.get("ordenes", {}).items()):
                if o["estado"] not in ("abierta", "parcial", "desconocida", "no_confirmada", "disparada"):
                    continue
                if cl in abiertas or o.get("oid") in abiertas:
                    continue
                n = self.ej.consultar(cloid=cl)
                if n is None:
                    continue
                nuevo = n["estado"]
                if nuevo == "no_consta":
                    if o.get("oid") is not None:
                        continue                 # se conocía y ahora no consta: no se inventa; se reintenta luego
                    nuevo = "cancelada"
                if cambiar_estado(o, nuevo, self.log):
                    self._ev("orden_estado", op, rol=o["rol"], cloid=cl, oid=n.get("oid") or o.get("oid"),
                             estado=o["estado"], ejecutado=n.get("ejecutado"), px_medio=n.get("px_medio"),
                             detalle="detectado en conciliación")

    def _reduccion(self, op, tam_cuenta):
        """La posición del bot es MÁS PEQUEÑA que en el registro: objetivo parcial cobrado (lo normal) o algo
        externo. Se actualiza el tamaño y se rehace el stop con lo que queda."""
        tps = [o for o in op.get("ordenes", {}).values() if o["rol"] in ("tp1", "tpf")]
        llenado_tp = sum(o["sz"] for o in tps if o["estado"] == "completada")
        diferencia = op["tam"] - tam_cuenta
        reducido = op["tam_inicial"] - tam_cuenta
        tol = TOLERANCIA_TAM * op["tam_inicial"] + 1e-9
        explicado = llenado_tp and abs(llenado_tp - reducido) <= tol
        ts_fill = None
        # El estado de la orden puede ir por detrás de la posición: se miran los FILLS de los objetivos del bot.
        # Solo cuenta si su suma explica exactamente la reducción (atribución única); si no, no se adivina.
        tp_cl = [cl for cl, o in op.get("ordenes", {}).items() if o["rol"] in ("tp1", "tpf")]
        tp_oids = [o.get("oid") for o in tps if o.get("oid") is not None]
        fills_tp = self.ej.fills(oids=tp_oids, cloids=tp_cl, desde_ms=int(op["abierta_ts"] * 1000)) if tp_cl else []
        if fills_tp:
            suma = sum(float(f["sz"]) for f in fills_tp)
            if abs(suma - reducido) <= tol:
                explicado = True
                self._registrar_fills(op, fills_tp, "tp")
                ts_fill = max(int(f.get("time") or 0) for f in fills_tp) or None
        # Stop DISPARADO que no se llenó entero (libro fino: lo que no cabe dentro de la tolerancia se cancela, como
        # en Hyperliquid). Si los fills del stop (más los de objetivos) explican la reducción, el resto se cierra YA:
        # reponer un stop con el precio ya al otro lado no es posible y la posición quedaría sin protección.
        stop_disparado = False
        if not explicado:
            st_cl = [cl for cl, o in op.get("ordenes", {}).items() if o["rol"] == "stop"]
            st_oids = [o.get("oid") for o in op.get("ordenes", {}).values() if o["rol"] == "stop" and o.get("oid") is not None]
            fills_st = self.ej.fills(oids=st_oids, cloids=st_cl, desde_ms=int(op["abierta_ts"] * 1000)) if st_cl else []
            if fills_st:
                suma = sum(float(f["sz"]) for f in fills_st) + sum(float(f["sz"]) for f in fills_tp or [])
                if abs(suma - reducido) <= tol:
                    explicado = stop_disparado = True
                    self._registrar_fills(op, fills_tp or [], "tp")
                    self._registrar_fills(op, fills_st, "stop")
                    ts_fill = max(int(f.get("time") or 0) for f in list(fills_st) + list(fills_tp or [])) or None
        if not explicado:
            # Reducción sin atribución única (¿manual, externa, liquidación parcial?): resultado desconocido, mercado
            # congelado y alerta. Se sigue protegiendo lo que queda.
            op["contabilidad_incompleta"] = True
            self.ej.congelar(op["moneda"], f"reducción no explicada {op['tam']} -> {tam_cuenta}", "divergencia",
                             op["trade_id"])
            self.avisar(f"{op['moneda']}: la posición del bot ha bajado de {op['tam']} a {tam_cuenta} sin que conste "
                        f"un objetivo cobrado. Congelo el mercado, actualizo el registro y el stop.", "aviso")
            self._ev("alerta", op, severidad="aviso", mensaje=f"reducción no explicada {op['tam']} -> {tam_cuenta}",
                     estado="unknown")
        else:
            if op.get("parcial") and not op.get("tp1_hecho"):
                op["tp1_hecho"] = True
                op["tp1_ts"] = time.time()                  # CP-E06: cuándo y en qué ciclo se cobró
                op["tp1_ciclo"] = [self.arranque, self.ciclo]
                self.avisar(f"💰 {nombre_op(op['lado'], op['moneda'])}: primer objetivo cobrado.", "info")
        op["tam"] = tam_cuenta
        # Hora del cambio de tamaño: la del FILL en el exchange si se conoce; si no, la de detección marcada como
        # incierta (el funding cercano a ese instante no se asigna por aproximación).
        if ts_fill:
            op.setdefault("tramos_tam", []).append([ts_fill, tam_cuenta])
        else:
            op.setdefault("tramos_tam", []).append([int(time.time() * 1000), tam_cuenta, "incierto"])
        op["riesgo_usd"] = riesgo_tras_fill(tam_cuenta, op["entrada"], op["sl"], self.c)
        self._ev("conciliacion", op, accion="tamaño actualizado", diferencia=diferencia, tam=tam_cuenta)
        if stop_disparado:
            self._ev("proteccion", op, clase="stop", accion="disparado_parcial", tam_restante=tam_cuenta,
                     motivo="el stop se disparó y el libro no cubrió todo: se cierra el resto a mercado (reduce-only)")
            self.avisar(f"⚠️ {op['moneda']}: el stop se disparó pero el libro no cubrió todo; cierro el resto "
                        f"({tam_cuenta}) a mercado.", "aviso")
            self.cerrar(op, "stop-loss (resto tras stop sin llenar del todo)")
            return
        if not self.reemplazar_stop(op, op["sl"], tam_cuenta, "tamaño actualizado tras salida parcial"):
            self.sin_stop[op["moneda"]] = "no se pudo rehacer el stop tras la reducción"

    def cerrar_huerfanas_ledger(self, cuenta=None, min_edad_s=600, ahora=None):
        """Operaciones que el LEDGER sigue viendo abiertas pero que ya no son del bot (auditoría 19/11, R-08; caso
        kPEPE del 23/10: doble entrada, sus órdenes se cancelaron como huérfanas y nadie cerró el registro).
        Se cierran en el ledger como «contabilidad incompleta» (resultado DESCONOCIDO: no se inventa PnL) solo si:
          - son de este origen y su último evento tiene más de 'min_edad_s' (nunca una que se esté abriendo ahora);
          - su trade_id no está entre las operaciones vivas del gestor;
          - y en la cuenta no hay posición en esa moneda, o la que hay es de OTRA operación del bot.
        Una posición sin dueño en esa moneda se deja a la conciliación (externa). Devuelve los trade_id cerrados."""
        if self.ledger is None:
            return []
        cuenta = cuenta or self.leer()
        if cuenta is None:
            return []
        ahora = ahora or time.time()
        vivas = {o["trade_id"] for o in self.ops.values()}
        try:
            ops, _ = self.ledger.operaciones()
        except Exception as e:  # noqa: BLE001
            self.log.warning("No pude leer el ledger para buscar operaciones huérfanas: %s", e)
            return []
        cerradas = []
        for tid, o in ops.items():
            if o.get("origen") != self.origen or o.get("estado") not in ("enviada", "parcial", "completada", "cerrando"):
                continue
            if tid in vivas or not o.get("moneda"):
                continue
            ultimo = iso_a_epoch((o.get("eventos") or [{}])[-1].get("ts"))
            if ultimo is None or ahora - ultimo < min_edad_s:
                continue
            moneda = o["moneda"]
            if moneda in cuenta["posiciones"] and moneda not in self.ops:
                continue                                   # posición sin dueño: la trata la conciliación
            self.ledger.registrar("cierre", tid, self.origen, moneda=moneda, lado=o.get("lado"), estrategia=o.get("estrategia"),
                                  version=o.get("version"), causa="registro huérfano: la operación ya no existe en el bot "
                                  "(sus órdenes se cancelaron sin cierre)", pnl_bruto=None, pnl_neto=None, r_neto=None,
                                  r_bruto=None, datos_fills="incompletos", contabilidad="incompleta", huerfana=True,
                                  cierre_id=f"{tid}:cierre")
            self.log.warning("%s: operación %s cerrada en el registro como huérfana (resultado desconocido).", moneda, tid)
            cerradas.append(tid)
        return cerradas

    def _ultima_tp(self, op, rol):
        # Empate de hora (reloj de baja resolución: el objetivo nuevo puesto en el mismo instante en que se canceló el
        # viejo) -> gana el creado DESPUÉS (orden de inserción). Antes ganaba el viejo, ya cancelado, y la conciliación
        # reponía otro: objetivo duplicado.
        tps = [(i, cl, o) for i, (cl, o) in enumerate(op.get("ordenes", {}).items()) if o["rol"] == rol]
        if not tps:
            return None, None
        _, cl, o = max(tps, key=lambda x: (x[2].get("ts", 0), x[0]))
        return cl, o

    def _reconciliar_tps(self, op, cuenta):
        """Los objetivos del bot (TP1/TP final) deben seguir abiertos y con tamaños coherentes con la posición.
          - Suma de objetivos vivos > posición: incoherente. Si todo está confirmado se cancela el final (verificado)
            y se repone con el tamaño correcto; si algún estado es incierto, se congela el mercado (no se adivina).
          - Objetivo final sin orden viva y con estado FINAL confirmado distinto de «completada» (cancelado,
            rechazado): se repone, tras releer posición y órdenes. Estado incierto: no se repone a ciegas.
          - Nunca se supone que un objetivo «tocado» quedó lleno: eso lo dicen los fills y la posición."""
        if op.get("salida", {}).get("sin_objetivo") or op.get("tpf") is None:
            return
        moneda = op["moneda"]
        p = cuenta["posiciones"].get(moneda)
        if not p or p["lado"] != op["lado"]:
            return
        vivas = {o.get("cloid"): o for o in cuenta["ordenes"] if o["moneda"] == moneda and not o["trigger"]}
        vivas_oid = {o.get("oid"): o for o in cuenta["ordenes"] if o["moneda"] == moneda and not o["trigger"]}

        def viva(cl, o):
            return vivas.get(cl) or (vivas_oid.get(o.get("oid")) if o.get("oid") is not None else None)
        estado = {}
        for rol in ("tp1", "tpf"):
            cl, o = self._ultima_tp(op, rol)
            estado[rol] = (cl, o, viva(cl, o) if o else None)
        inciertos = [rol for rol, (_, o, v) in estado.items() if o and v is None and o["estado"] in INCIERTOS + ACTIVOS]
        suma_vivas = sum(v["sz"] for _, _, v in estado.values() if v)
        tol = max(TOLERANCIA_TAM * p["tam"], 1e-9)
        if suma_vivas > p["tam"] + tol:
            if inciertos:
                self.ej.congelar(moneda, "objetivos del bot mayores que la posición y con estado incierto", "ambigua",
                                 op["trade_id"])
                return
            cl, o, v = estado["tpf"]
            if not v:
                return
            self._ev("proteccion", op, clase="tp", accion="incoherente", rol="tpf", sz=v["sz"], posicion=p["tam"],
                     motivo="la suma de objetivos supera la posición: se rehace el final")
            can = self.ej.cancelar_confirmada(op["trade_id"], "tpf", moneda, o.get("oid"), cl)
            cambiar_estado(o, can["estado"], self.log)
            if not can["confirmado"] or can["estado"] != "cancelada":
                return
            estado["tpf"] = (cl, o, None)
        cl, o, v = estado["tpf"]
        if v is not None or "tpf" in inciertos or (o and o["estado"] == "completada"):
            return
        if o and o["estado"] not in ("cancelada", "rechazada"):
            return
        # Antes de reponer: se relee la cuenta (posición y órdenes vigentes) y se recalcula el tamaño.
        cuenta = self.leer()
        if cuenta is None:
            return
        p = cuenta["posiciones"].get(moneda)
        if not p or p["lado"] != op["lado"]:
            return
        _, o1, _ = estado["tp1"]
        tp1_vivo = next((x for x in cuenta["ordenes"] if o1 and not x["trigger"] and x["moneda"] == moneda and
                         (x.get("cloid") == self._ultima_tp(op, "tp1")[0] or
                          (o1.get("oid") is not None and x.get("oid") == o1.get("oid")))), None)
        tam = redondear_tamano_abajo(p["tam"] - (tp1_vivo["sz"] if tp1_vivo else 0.0), self._dec(moneda))
        if tam * op["tpf"] < NOTIONAL_MINIMO_HL:
            return
        self._ev("proteccion", op, clase="tp", accion="reponer", rol="tpf", sz=tam,
                 motivo=f"objetivo final {o['estado'] if o else 'ausente'}: se repone")
        self.poner_tp(op, "tpf", tam, op["tpf"])

    def _recuperar_stop(self, op, motivo):
        moneda = op["moneda"]
        self.sin_stop[moneda] = motivo
        if op.get("sl") is None:
            op["sl"] = op.get("sl_inicial")
        if op.get("sl") is None and op.get("entrada"):
            s = 1 if op["lado"] == "L" else -1
            op["sl"] = redondear_precio(op["entrada"] * (1 - s * op["sl_pct"] / 100), self._dec(moneda))
        self._ev("proteccion", op, clase="stop", accion="ausente_o_incorrecto", motivo=motivo)
        politica = self.c["ordenes"]["politica_sin_stop"]
        self.avisar(f"⚠️ {moneda}: stop no verificado ({motivo}). Bloqueo entradas nuevas y aplico la política "
                    f"'{politica}'.", "error")
        if politica == "cerrar" or op.get("sl") is None:
            self.cerrar(op, f"stop no verificado: {motivo}")
            return
        # Si el precio ya está al otro lado del stop (p. ej. se disparó y no se llenó entero), reponerlo es imposible
        # (se rechazaría o saltaría al instante): la posición quedaría sin protección. Se cierra el resto.
        cruzado = self._trigger_invalido(op, op["sl"])
        if cruzado:
            self._ev("proteccion", op, clase="stop", accion="cruzado", motivo=cruzado)
            self.cerrar(op, f"stop-loss (precio ya al otro lado del stop: {cruzado})")
            return
        if self.reemplazar_stop(op, op["sl"], op["tam"], "reponer stop"):
            self.sin_stop.pop(moneda, None)

    # ------------------------------------------------------------ protección
    def poner_stop(self, op, trigger, tam):
        """Stop trigger de mercado reduce-only. Devuelve el resultado si queda VERIFICADO como abierto.
        Si la respuesta es ambigua NO se reintenta aquí: asegurar_stop mira antes la cuenta."""
        moneda, larga = op["moneda"], op["lado"] == "L"
        trigger = redondear_precio(trigger, self._dec(moneda))
        # Precio límite de la orden hija tras el disparo (tolerancia configurada y versionada, la misma que usa
        # riesgo.escenarios_stop para dimensionar). Es un tope de precio, NO una pérdida máxima.
        tol = self.c["ordenes"].get("tolerancia_stop_pct", 10.0) / 100
        limite = redondear_precio(trigger * ((1 - tol) if larga else (1 + tol)), self._dec(moneda))
        tipo = {"trigger": {"triggerPx": trigger, "isMarket": True, "tpsl": "sl"}}
        res = self.ej.enviar(op["trade_id"], "stop", moneda, not larga, tam, limite, tipo, reduce_only=True)
        self._registrar_orden(op, "stop", res, tam, limite, trigger)
        if res["estado"] not in ("abierta",):
            self._ev("proteccion", op, clase="stop", accion="fallo", trigger=trigger, cloid=res["cloid"],
                     motivo=res.get("error") or res["estado"])
            return None
        n = self.ej.consultar(cloid=res["cloid"])
        if not n or n["estado"] not in ("abierta",):
            self._ev("proteccion", op, clase="stop", accion="no_verificado", trigger=trigger, cloid=res["cloid"],
                     motivo=(n or {}).get("estado", "consulta fallida"))
            return None
        self._ev("proteccion", op, clase="stop", accion="verificado", trigger=trigger, cloid=res["cloid"],
                 oid=res.get("oid"), sz=tam, tipo_orden="trigger de mercado (precio de marca)",
                 precio_referencia="mark", riesgo_usd=op.get("riesgo_usd"))
        return res

    def _stops_en_cuenta(self, op, cuenta):
        """Órdenes trigger del BOT (por cloid/oid registrados) en la moneda de 'op'."""
        mios = {cl for cl, o in op.get("ordenes", {}).items() if o["rol"] in ("stop", "stop_sobrante")}
        oids = {o.get("oid") for o in op.get("ordenes", {}).values()
                if o["rol"] in ("stop", "stop_sobrante") and o.get("oid") is not None}
        return [o for o in cuenta["ordenes"] if o["moneda"] == op["moneda"] and o["trigger"]
                and ((o.get("cloid") and o["cloid"] in mios) or (o.get("oid") is not None and o["oid"] in oids))]

    def _stop_correcto(self, op, o, trigger, tam):
        return (o["compra"] == (op["lado"] == "S") and o["reduce_only"]
                and abs(o["sz"] - tam) <= max(TOLERANCIA_TAM * tam, 1e-9)
                and abs(o["trigger_px"] - trigger) <= 1e-6 * max(trigger, 1))

    def asegurar_stop(self, op, trigger, tam, intentos=2):
        """Deja UN stop del bot verificado de 'tam' a 'trigger'. Antes de enviar —y antes de cada reintento— mira
        en la cuenta si ya existe uno del bot que valga (p. ej. de un envío cuya respuesta fue ambigua): así un
        reintento nunca duplica stops. Devuelve el resultado o None."""
        trigger = redondear_precio(trigger, self._dec(op["moneda"]))
        for _ in range(intentos):
            cuenta = self.leer()
            if cuenta is None:
                return None
            existentes = self._stops_en_cuenta(op, cuenta)
            valido = next((o for o in existentes if self._stop_correcto(op, o, trigger, tam)), None)
            if valido is not None:
                cl = valido.get("cloid") or self._cloid_por_oid(op, valido.get("oid"))
                if cl in op.get("ordenes", {}):
                    cambiar_estado(op["ordenes"][cl], "abierta", self.log)
                self._ev("proteccion", op, clase="stop", accion="verificado", trigger=trigger, cloid=cl,
                         oid=valido.get("oid"), sz=tam, detalle="ya existía en el exchange: se adopta (sin reenviar)",
                         precio_referencia="mark")
                return {"cloid": cl, "oid": valido.get("oid"), "estado": "abierta"}
            res = self.poner_stop(op, trigger, tam)
            if res:
                return res
        return None

    def poner_tp(self, op, rol, tam, px):
        moneda, larga = op["moneda"], op["lado"] == "L"
        px = redondear_precio(px, self._dec(moneda))
        res = self.ej.enviar(op["trade_id"], rol, moneda, not larga, tam, px, {"limit": {"tif": "Gtc"}}, reduce_only=True)
        self._registrar_orden(op, rol, res, tam, px)
        ok = res["estado"] in ("abierta", "completada")
        self._ev("proteccion", op, clase="tp", accion="colocado" if ok else "fallo", px=px, sz=tam, cloid=res["cloid"],
                 rol=rol, tipo_orden="límite reduce-only (puede quedar sin llenar si el precio solo la toca)",
                 motivo=res.get("error"))
        return ok

    def reemplazar_stop(self, op, nuevo, tam, motivo):
        """Nuevo stop primero (verificado); después se cancela el viejo (verificado). Antes de enviar se valida el
        lado del trigger frente al precio más reciente (mid y, si se conoce, mark): el exchange dispara por mark,
        pero acepta la orden según su propia regla; validar contra uno no sustituye al otro."""
        viejo_cloid, viejo_trigger = op.get("stop_cloid"), op.get("sl")
        invalido = self._trigger_invalido(op, nuevo)
        if invalido:
            self._ev("proteccion", op, clase="stop", accion="no_enviado", trigger=nuevo, motivo=invalido)
            self._proteccion_anterior_viva(op, motivo)
            return False
        res = self.asegurar_stop(op, nuevo, tam)
        if not res:
            self.log.warning("%s: no pude poner el stop nuevo (%s); compruebo que el anterior sigue protegiendo.",
                             op["moneda"], motivo)
            self._proteccion_anterior_viva(op, motivo)
            return False
        op["stop_cloid"], op["stop_oid"] = res["cloid"], res.get("oid")
        op["sl"] = redondear_precio(nuevo, self._dec(op["moneda"]))
        op["stop_verificado_ts"] = time.time()
        if viejo_cloid and viejo_cloid != res["cloid"] and viejo_cloid not in op.setdefault("sobrantes", []):
            op["sobrantes"].append(viejo_cloid)
        self._limpiar_sobrantes(op)
        if viejo_trigger is not None and viejo_trigger != op["sl"]:
            self._ev("trailing", op, de=viejo_trigger, a=op["sl"], motivo=motivo, precio_referencia="mark")
        self.guardar()
        return True

    def ajustar_manual(self, op, tipo, precio):
        """Ajuste manual de UNA operación abierta del bot, pedido por Roberto desde el panel (solo simulado). Solo toca
        el stop o el objetivo final; nunca abre ni aumenta posición ni cambia los límites de riesgo:
          - stop: del lado de la pérdida respecto al precio (no se dispara al instante) y nunca más lejos que el stop
            inicial de la operación (no se puede ampliar el riesgo aprobado). Pasa por reemplazar_stop: el nuevo se
            verifica antes de cancelar el viejo.
          - tp: del lado de la ganancia respecto a la entrada y al precio. precio=None lo quita.
        Devuelve (ok, mensaje). Cada ajuste queda en op['ajustes_manuales'] y en el registro (trailing / proteccion)."""
        moneda = op["moneda"]
        if op.get("estado") not in ("abierta", "parcial") or op.get("entrada") is None:
            return False, f"{moneda}: la operación no está abierta"
        if moneda in self.ej.congelados:
            return False, f"{moneda}: mercado congelado por una incoherencia; no se toca hasta resolverla"
        s, dec = (1 if op["lado"] == "L" else -1), self._dec(moneda)
        try:
            mid = float(self.info.all_mids()[moneda])
        except Exception:  # noqa: BLE001
            mid = None
        nota = {"ts": time.time(), "tipo": tipo, "precio": precio}
        if tipo == "stop":
            if precio is None:
                return False, "indica el precio del nuevo stop"
            nuevo = redondear_precio(float(precio), dec)
            inicial = op.get("sl_inicial") or op["sl"]
            if s * (nuevo - inicial) < 0:
                return False, f"{moneda}: el stop no puede quedar más lejos que el inicial ({inicial}): no se amplía el riesgo"
            if nuevo == op["sl"]:
                return False, f"{moneda}: ya tiene ese stop"
            invalido = self._trigger_invalido(op, nuevo)
            if invalido:
                return False, f"{moneda}: {invalido}. Un stop debe quedar al lado de la pérdida del precio actual"
            anterior = op["sl"]
            if not self.reemplazar_stop(op, nuevo, op["tam"], "ajuste manual"):
                return False, f"{moneda}: no pude mover el stop; el anterior ({anterior}) sigue protegiendo"
            if s * (op["sl"] - op["entrada"]) >= 0:
                op["en_breakeven"] = True                    # ya protege la entrada: la gestión automática sigue desde ahí
            nota.update(de=anterior, a=op["sl"])
            op.setdefault("ajustes_manuales", []).append(nota)
            self.guardar()
            return True, f"{moneda}: stop movido de {anterior} a {op['sl']}"
        if tipo != "tp":
            return False, "ajuste desconocido"
        # Primero se valida TODO; solo entonces se cancela el objetivo anterior (un ajuste inválido no puede dejar la
        # operación sin el objetivo que ya tenía).
        nuevo = tam = None
        if precio is not None:
            nuevo = redondear_precio(float(precio), dec)
            if s * (nuevo - op["entrada"]) <= 0 or (mid is not None and s * (nuevo - mid) <= 0):
                return False, (f"{moneda}: el objetivo debe quedar del lado de la ganancia, más allá de la entrada "
                               f"({op['entrada']}) y del precio actual ({mid})")
            tp1_vivo = sum(o.get("sz", 0.0) for o in op.get("ordenes", {}).values()
                           if o["rol"] == "tp1" and o["estado"] in ACTIVOS)
            tam = redondear_tamano_abajo(op["tam"] - tp1_vivo, dec)
            if tam * nuevo < NOTIONAL_MINIMO_HL:
                return False, f"{moneda}: tamaño demasiado pequeño para una orden de objetivo"
        cl, viejo = self._ultima_tp(op, "tpf")
        if viejo and viejo["estado"] in ACTIVOS + INCIERTOS:
            can = self.ej.cancelar_confirmada(op["trade_id"], "tpf", moneda, viejo.get("oid"), cl)
            cambiar_estado(viejo, can["estado"], self.log)
            if not can["confirmado"] or can["estado"] != "cancelada":
                return False, f"{moneda}: no pude confirmar la cancelación del objetivo anterior; no se cambia nada más"
        if precio is None:
            op["tpf"] = None
            nota.update(a=None)
            op.setdefault("ajustes_manuales", []).append(nota)
            self.guardar()
            return True, f"{moneda}: objetivo quitado"
        if not self.poner_tp(op, "tpf", tam, nuevo):
            return False, f"{moneda}: el exchange no aceptó el objetivo {nuevo}"
        op["tpf"] = nuevo
        op["salida"] = dict(op.get("salida") or {}, sin_objetivo=False)
        nota.update(a=nuevo)
        op.setdefault("ajustes_manuales", []).append(nota)
        self.guardar()
        return True, f"{moneda}: objetivo puesto en {nuevo}"

    def _trigger_invalido(self, op, trigger):
        """Motivo si el trigger quedaría al otro lado del precio actual (se dispararía al instante o el exchange lo
        rechazaría), o None. Sin precio de referencia no se bloquea: decide el exchange y se verifica después."""
        s = 1 if op["lado"] == "L" else -1
        refs = {}
        try:
            refs["mid"] = float(self.info.all_mids()[op["moneda"]])
        except Exception:  # noqa: BLE001
            pass
        if getattr(self, "marcas", None) and self.marcas.get(op["moneda"]):
            refs["mark"] = float(self.marcas[op["moneda"]])
        for nombre, px in refs.items():
            if px and s * (px - trigger) <= 0:
                return f"trigger {trigger} al otro lado del {nombre} actual ({px})"
        return None

    def _proteccion_anterior_viva(self, op, motivo):
        """Tras un rechazo al mover el stop: ¿sigue vivo el anterior? Si no (o no se sabe), bloqueo de entradas y
        política de 'sin stop' en la conciliación."""
        cuenta = self.leer()
        viejo = None if cuenta is None else next(
            (o for o in self._stops_en_cuenta(op, cuenta)
             if o.get("cloid") == op.get("stop_cloid") or (op.get("stop_oid") is not None and o.get("oid") == op.get("stop_oid"))),
            None)
        if viejo is None:
            self.sin_stop[op["moneda"]] = f"no se pudo mover el stop ({motivo}) y el anterior no consta"
            self.ej.congelar(op["moneda"], "protección no verificada tras rechazo al mover el stop", "ambigua",
                             op["trade_id"])
            return False
        return True

    def _limpiar_sobrantes(self, op):
        quedan = []
        for cl in op.get("sobrantes", []):
            if cl == op.get("stop_cloid"):
                continue                         # nunca se cancela el stop vigente
            o = op["ordenes"].get(cl, {})
            if o.get("estado") in FINALES:
                continue
            estado = self.ej.cancelar(op["trade_id"], "stop_sobrante", op["moneda"], o.get("oid"), cl)
            if cl in op["ordenes"]:
                cambiar_estado(op["ordenes"][cl], estado, self.log)
            if estado not in ("cancelada", "completada"):
                quedan.append(cl)
        op["sobrantes"] = quedan

    # ------------------------------------------------------------ apertura
    def abrir(self, plan):
        """plan: trade_id, moneda, lado, tam, apalancamiento, sl_pct, salida, duracion_min, estrategia, version,
        precio_ref, riesgo_usd, motivo, id_mem, explorando. Devuelve la operación o None."""
        moneda, lado = plan["moneda"], plan["lado"]
        comprar, dec = lado == "L", self._dec(moneda)
        tid = plan["trade_id"]
        # Reserva por moneda: UNA operación por mercado. Si ya hay una del bot (aunque esté «enviada» o incierta)
        # o la cuenta ya tiene posición ahí, no se envía nada: el exchange netea por mercado y dos operaciones
        # acabarían mezcladas en una sola posición sin dueño claro.
        previa = self.ops.get(moneda)
        cuenta = self.leer() if previa is None else None          # lectura fresca: nada de fotos viejas
        en_cuenta = ((cuenta or {}).get("posiciones") or {}).get(moneda)
        if previa is not None or cuenta is None or en_cuenta:
            motivo = (f"ya hay una operación del bot en {moneda} ({previa.get('trade_id')})" if previa is not None
                      else "no pude leer la cuenta antes de entrar" if cuenta is None
                      else f"la cuenta ya tiene posición en {moneda}")
            self.ledger.registrar("decision", tid, self.origen, moneda=moneda, lado=lado, estrategia=plan.get("estrategia"),
                                  aprobada=False, motivos=[motivo + ": no se abre otra"])
            self.log.warning("%s: %s; no se abre otra.", moneda, motivo)
            return None
        ok, err = self.ej.apalancamiento(moneda, plan["apalancamiento"])
        if not ok:
            self.ledger.registrar("error", tid, self.origen, moneda=moneda, mensaje=f"no se pudo fijar el apalancamiento: {err}",
                                  estado="error")
            return None
        op = {"trade_id": tid, "origen": self.origen, "moneda": moneda, "lado": lado, "estrategia": plan["estrategia"],
              "version": plan.get("version"), "motivo": plan.get("motivo"), "estado": "enviada", "tam": 0.0,
              "tam_inicial": 0.0, "entrada": None, "precio_ref": plan["precio_ref"], "sl": None, "sl_pct": plan["sl_pct"],
              "salida": plan["salida"], "duracion_min": plan["duracion_min"], "abierta_ts": time.time(),
              "ordenes": {}, "sobrantes": [], "id_mem": plan.get("id_mem"), "explorando": plan.get("explorando", False),
              "fuera_piloto": bool(plan.get("fuera_piloto")),
              "riesgo_plan_usd": plan.get("riesgo_usd"), "tam_plan": plan["tam"], "parcial": False, "tp1_hecho": False,
              "exploracion_amplia": bool(plan.get("exploracion_amplia")),
              "cartera_funding": bool(plan.get("cartera_funding")),
              "en_breakeven": False, "huella": plan.get("huella"),
              # P13: nivel simulado de la liga con el que se abrió (cupos y riesgo agregado por nivel).
              "estado_estrategia": plan.get("estado_estrategia"), "nivel_liga": plan.get("nivel_liga")}
        # Se registra ANTES de enviar nada: si el proceso cae a mitad, la posición tiene dueño conocido.
        self.ops[moneda] = op
        self.guardar()
        cfg = self.c["ordenes"]
        if cfg["entrada_limite"]:
            try:
                libro = self.info.l2_snapshot(moneda)["levels"]
                px = float(libro[0][0]["px"]) if comprar else float(libro[1][0]["px"])
            except Exception:  # noqa: BLE001
                px = plan["precio_ref"]
            px = redondear_precio(px, dec)
            res = self.ej.enviar(tid, "entrada", moneda, comprar, plan["tam"], px, {"limit": {"tif": "Alo"}})
            self._registrar_orden(op, "entrada", res, plan["tam"], px)
            if res["estado"] in INCIERTOS:
                return self._entrada_incierta(op, plan, "no se sabe si la orden límite de entrada llegó al exchange")
            if res["estado"] in ("abierta", "parcial") and cfg.get("entrada_sin_bloqueo", True):
                # F4-02 (A2-E-013): el ciclo no espera a que la orden límite se llene. La operación queda en
                # «entrada_pendiente» y conciliar() la consulta en cada ciclo hasta que se llene, se llene en parte o
                # venza la espera; entonces se cancela lo que quede y se protege lo ejecutado (_terminar_entrada).
                return self._dejar_pendiente(op, plan, res, px)
            final = None
            if res["estado"] in ("abierta", "parcial"):
                for _ in range(max(1, int(cfg["espera_limite_seg"] // 2))):     # una consulta cada 2 s
                    self.esperar(2)
                    n = self.ej.consultar(cloid=res["cloid"])
                    if n and (n["estado"] in FINALES or n["estado"] == "parcial"):
                        # Al primer llenado parcial se deja de esperar: se cancela el resto y se protege YA lo
                        # ejecutado (la ventana sin stop queda en ~2 s en vez de toda la espera).
                        final = n["estado"]
                        break
            else:
                final = res["estado"]
            return self._terminar_entrada(op, plan, res["cloid"], res.get("oid"), final,
                                          esperaba=res["estado"] in ("abierta", "parcial"))
        return self._reserva_a_mercado(op, plan, 0.0)

    def _dejar_pendiente(self, op, plan, res, px):
        """F4-02: la orden límite de entrada sigue en el libro; se anota y se vuelve al ciclo sin esperar. Mientras
        tanto la operación cuenta con el riesgo y el stop DEL PLAN (nunca como riesgo desconocido)."""
        s = 1 if op["lado"] == "L" else -1
        ahora = time.time()
        op.update(estado="entrada_pendiente",
                  entrada_pendiente={"cloid": res["cloid"], "oid": res.get("oid"), "px": px, "desde": ahora,
                                     "hasta": ahora + float(self.c["ordenes"]["espera_limite_seg"])},
                  plan_entrada={"tam": plan["tam"], "precio_ref": plan["precio_ref"], "riesgo_usd": plan.get("riesgo_usd")},
                  riesgo_usd=plan.get("riesgo_usd"), sl_plan=plan["precio_ref"] * (1 - s * plan["sl_pct"] / 100))
        self.log.info("%s: orden límite de entrada en el libro a %s; se resuelve en los próximos ciclos.", op["moneda"], px)
        self.guardar()
        return op

    def _avanzar_entradas_pendientes(self):
        """F4-02: una consulta por entrada límite pendiente y ciclo. Se resuelve al llenarse (del todo o en parte) o
        al vencer la espera; si no, se deja para el ciclo siguiente. Devuelve True si resolvió alguna."""
        hecho = False
        for op in [o for o in list(self.ops.values()) if o.get("estado") == "entrada_pendiente"]:
            pend = op.get("entrada_pendiente") or {}
            n = self.ej.consultar(cloid=pend.get("cloid"))
            final = n["estado"] if n and (n["estado"] in FINALES or n["estado"] == "parcial") else None
            if final is None and time.time() < float(pend.get("hasta") or 0):
                continue
            plan = dict(op.pop("plan_entrada", None) or {"tam": op.get("tam_plan") or 0.0,
                                                          "precio_ref": op.get("precio_ref"),
                                                          "riesgo_usd": op.get("riesgo_plan_usd")})
            op.pop("entrada_pendiente", None)
            op.pop("sl_plan", None)
            op["estado"] = "enviada"
            op["entrada_espera_s"] = round(time.time() - float(pend.get("desde") or time.time()), 1)
            res = self._terminar_entrada(op, plan, pend.get("cloid"), pend.get("oid"), final, esperaba=True)
            hecho = True
            if res is not None and callable(getattr(self, "al_abrir", None)):
                try:
                    self.al_abrir(res)
                except Exception as e:  # noqa: BLE001
                    self.log.warning("aviso de apertura fallido: %s", e)
        return hecho

    def _terminar_entrada(self, op, plan, cloid, oid, final, esperaba):
        """Cierra el ciclo de una entrada límite: cancela y CONFIRMA lo que quede, mide lo ejecutado de verdad y, si
        procede, completa a mercado (reserva IOC) y protege."""
        tid, moneda = op["trade_id"], op["moneda"]
        orden = op["ordenes"][cloid]
        if esperaba:
            if final != "completada":
                # Cancelar y CONFIRMAR con el exchange. Un ACK no basta: se re-consulta el estado.
                can = self.ej.cancelar_confirmada(tid, "entrada", moneda, oid, cloid)
                cambiar_estado(orden, can["estado"], self.log)
                if not can["confirmado"]:
                    return self._entrada_incierta(
                        op, plan, f"la orden límite de entrada no se pudo confirmar cancelada (estado: {can['estado']})")
            else:
                cambiar_estado(orden, "completada", self.log)
        # La orden de entrada está en un estado FINAL confirmado. Lo ejecutado lo dicen la POSICIÓN REAL y los
        # fills (y deben coincidir): así un parcial nunca se cuenta dos veces ni se completa de más.
        ejecutado = self._ejecutado_confirmado(op)
        if ejecutado is None:
            return self._entrada_incierta(op, plan, "lo ejecutado según la cuenta y según los fills no coincide "
                                                    "(o no se pudo leer)")
        return self._reserva_a_mercado(op, plan, ejecutado)

    def _reserva_a_mercado(self, op, plan, ejecutado):
        cfg = self.c["ordenes"]
        tid, moneda = op["trade_id"], op["moneda"]
        comprar, dec = op["lado"] == "L", self._dec(moneda)
        falta = redondear_tamano_abajo(plan["tam"] - ejecutado, dec)
        if falta > 0 and falta * plan["precio_ref"] >= NOTIONAL_MINIMO_HL and (cfg["reserva_a_mercado"] or not cfg["entrada_limite"]):
            try:
                mid = float(self.info.all_mids()[moneda])
            except Exception:  # noqa: BLE001
                mid = None
            s = 1 if comprar else -1
            if mid is None:
                self.log.warning("%s: sin precio actual, no completo a mercado.", moneda)
            elif s * (mid - plan["precio_ref"]) / plan["precio_ref"] * 100 > cfg["persecucion_max_pct"]:
                self._ev("decision", op, aprobada=False, motivos=["el precio se escapó: no completo a mercado"])
            else:
                lim = redondear_precio(mid * (1 + s * cfg["deslizamiento_max"]), dec)
                res = self.ej.enviar(tid, "entrada", moneda, comprar, falta, lim, {"limit": {"tif": "Ioc"}},
                                     extra={"nota": "reserva a mercado (IOC) tras confirmar la orden límite"})
                self._registrar_orden(op, "entrada", res, falta, lim)
                if res["estado"] in INCIERTOS:
                    return self._entrada_incierta(op, plan, "respuesta ambigua de la orden IOC de reserva")
        return self._despues_de_entrada(op, plan)

    def _ejecutado_confirmado(self, op):
        """Tamaño ejecutado de verdad tras una entrada con estado final confirmado, o None si no se puede asegurar:
        posición real de la cuenta (debe ser del lado esperado) y, si hay fills, deben sumar lo mismo; y ninguna
        orden de entrada del bot puede seguir abierta en la cuenta."""
        cuenta = self.leer()
        if cuenta is None:
            return None
        vivas = {o.get("cloid") for o in cuenta["ordenes"]} | {o.get("oid") for o in cuenta["ordenes"]}
        if any(o["rol"] == "entrada" and (cl in vivas or (o.get("oid") is not None and o["oid"] in vivas))
               for cl, o in op["ordenes"].items()):
            return None
        p = cuenta["posiciones"].get(op["moneda"])
        if p and p["lado"] != op["lado"]:
            return None
        real = p["tam"] if p else 0.0
        fills = self._fills_entrada(op)
        if fills is not None:
            suma = sum(float(f["sz"]) for f in fills)
            if abs(suma - real) > max(TOLERANCIA_TAM * max(op["tam_plan"], real), 1e-9):
                return None
        return real

    def _entrada_incierta(self, op, plan, motivo):
        """No se sabe con certeza qué ha pasado con la entrada: NO se completa nada más ni se reenvía. Se congela el
        mercado (bloquea entradas nuevas en él) y se protege lo que de verdad haya en la cuenta."""
        op["entrada_incierta"] = motivo
        self.ej.congelar(op["moneda"], f"entrada incierta: {motivo}", "ambigua", op["trade_id"])
        self._ev("alerta", op, severidad="error", mensaje=f"entrada incierta: {motivo}. No se completa a mercado; "
                                                           f"se protege el tamaño real y se concilia.")
        self.avisar(f"⚠️ {op['moneda']}: entrada incierta ({motivo}). Congelo el mercado y protejo lo que haya.", "error")
        return self._despues_de_entrada(op, plan, sin_reserva=True)

    def _despues_de_entrada(self, op, plan, sin_reserva=False):
        """La verdad es la cuenta: se mira cuánto se ejecutó de verdad y se protege ESE tamaño (aunque difiera
        del plan)."""
        moneda = op["moneda"]
        cuenta = self.leer()
        if cuenta is None:
            self.ej.congelar(moneda, "no pude leer la cuenta tras la entrada", "ambigua", op["trade_id"])
            op["estado"] = "desconocido"
            self.guardar()
            return op
        p = cuenta["posiciones"].get(moneda)
        if not p:
            if op.get("entrada_incierta") or any(o["rol"] == "entrada" and o["estado"] not in FINALES
                                                  for o in op["ordenes"].values()):
                # Aún no hay posición, pero la entrada no está resuelta: se mantiene el registro (dueño conocido)
                # y el mercado congelado; la conciliación decidirá cuando el exchange confirme el estado final.
                op["estado"] = "desconocido"
                self.guardar()
                return op
            self.ops.pop(moneda, None)
            self._ev("cierre", op, causa="entrada sin ejecutar", pnl_bruto=0.0, sin_ejecucion=True,
                     cierre_id=f"{op['trade_id']}:cierre")
            self.guardar()
            self.log.info("%s: la entrada no se llenó.", moneda)
            return None
        if p["lado"] != op["lado"]:
            self.ej.congelar(moneda, "posición en sentido contrario al esperado tras la entrada", "divergencia", op["trade_id"])
            return op
        fills = self._fills_entrada(op) or []
        self._registrar_fills(op, fills, "entrada", parcial=len(fills) > 1)
        tam = p["tam"]
        te = sum(float(f["sz"]) for f in fills)
        if fills and abs(te - tam) <= max(TOLERANCIA_TAM * tam, 1e-9):
            entrada = sum(float(f["px"]) * float(f["sz"]) for f in fills) / te
        else:
            entrada = p["entrada"]
            if fills:
                self._ev("alerta", op, severidad="aviso", mensaje=f"los fills de entrada ({te}) no suman la posición "
                                                                   f"({tam}): uso el precio medio de la cuenta")
        s = 1 if op["lado"] == "L" else -1
        cs = op["salida"]
        dec = self._dec(moneda)
        r_dist = entrada * op["sl_pct"] / 100
        op.update(estado="abierta", tam=tam, tam_inicial=tam, entrada=entrada, r_dist=r_dist, mejor=entrada,
                  r_usd=tam * r_dist, tramos_tam=[[int(op["abierta_ts"] * 1000), tam]])
        if tam < plan["tam"] * (1 - TOLERANCIA_TAM):
            self._ev("alerta", op, severidad="info",
                     mensaje=f"entrada parcial: {tam} de {plan['tam']} (se protege y gestiona lo ejecutado)")
        elif tam > plan["tam"] * (1 + TOLERANCIA_TAM):
            self._ev("alerta", op, severidad="aviso",
                     mensaje=f"ejecutado {tam} > plan {plan['tam']}: se protege el tamaño REAL")
        sl = entrada - s * r_dist
        op["sl_inicial"] = redondear_precio(sl, dec)
        # Riesgo recalculado con lo ejecutado de verdad (tamaño y precio medio reales) y comparado con el plan.
        op.setdefault("riesgo_plan_usd", plan.get("riesgo_usd") or op.get("riesgo_usd"))
        op["riesgo_usd"] = riesgo_tras_fill(tam, entrada, op["sl_inicial"], self.c)
        cmp_plan = comparar_con_plan(op.get("riesgo_plan_usd"), op["riesgo_usd"])
        if cmp_plan:
            op["riesgo_post_fill"] = cmp_plan
            self._ev("riesgo_post_fill", op, **cmp_plan, tam=tam, precio_medio=entrada, stop=op["sl_inicial"])
        if self.memoria is not None and op.get("id_mem"):
            for r in self.memoria.datos["registros"]:
                if r["id"] == op["id_mem"]:
                    r["entrada"] = entrada
        self.guardar()
        res = self.asegurar_stop(op, sl, tam)
        if not res:
            self.avisar(f"No pude poner ni verificar el stop de {moneda}: cierro la posición del bot.", "error")
            self.sin_stop[moneda] = "no se pudo poner el stop tras la entrada"
            if self.cerrar(op, "no se pudo poner el stop"):
                self.sin_stop.pop(moneda, None)
                return None
            # Ni stop ni cierre: queda registrada, sin_stop bloquea entradas y el siguiente ciclo lo reintenta.
            return op
        op.update(stop_cloid=res["cloid"], stop_oid=res.get("oid"), sl=op["sl_inicial"], stop_verificado_ts=time.time())
        if cs.get("sin_objetivo"):
            op["tpf"] = None
        else:
            tpf = entrada + s * cs["tp_final_r"] * r_dist
            tp1 = entrada + s * cs["tp1_r"] * r_dist
            tam1 = redondear_tamano_abajo(tam * cs["parcial_pct"] / 100, dec)
            parcial = bool(cs["parcial_activo"] and tam1 * entrada >= NOTIONAL_MINIMO_HL
                           and (tam - tam1) * entrada >= NOTIONAL_MINIMO_HL)
            op.update(parcial=parcial, tam_tp1=tam1 if parcial else 0.0, tp1=redondear_precio(tp1, dec) if parcial else None,
                      tpf=redondear_precio(tpf, dec))
            # Cada objetivo se pone y se registra POR SEPARADO: un fallo del primero no deja sin poner el final.
            fallidos = []
            if parcial and not self.poner_tp(op, "tp1", tam1, tp1):
                fallidos.append("primer objetivo")
            if not self.poner_tp(op, "tpf", redondear_tamano_abajo(tam - tam1, dec) if parcial else tam, tpf):
                fallidos.append("objetivo final")
            if fallidos:
                self.avisar(f"No pude poner {' ni '.join(fallidos)} de {moneda}; queda protegida por el stop y la "
                            f"conciliación lo repondrá si su estado queda confirmado.", "aviso")
        self.guardar()
        return op

    # ------------------------------------------------------------ gestión
    def precio_breakeven(self, op):
        s = 1 if op["lado"] == "L" else -1
        com = self.c["comisiones"]
        return op["entrada"] + s * op["entrada"] * (com["taker_pct"] * 2 / 100) * 1.2

    def duracion_efectiva_min(self, op):
        return min(op.get("duracion_min") or 1e12, self.c["riesgo"]["duracion_max_global_h"] * 60)

    def gestionar(self, op, px, ahora=None):
        """Tiempo máximo, sin pérdidas y stop dinámico. 'px' es el precio elegido para el trailing."""
        ahora = ahora or time.time()
        if op.get("estado") == "cerrando":
            # F1-01: una salida que falló se vuelve a intentar en cada ciclo (antes nadie la reintentaba).
            self.reintentar_cierre(op, ahora)
            return
        if op.get("estado") not in ("abierta", "parcial") or op.get("entrada") is None:
            return
        dur = self.duracion_efectiva_min(op)
        if ahora - op["abierta_ts"] >= dur * 60:
            self.cerrar(op, f"tiempo máximo ({dur / 60:.0f} h)")
            return
        if self._funding_extremo(op, ahora):
            return
        if px is None or op["moneda"] in self.ej.congelados:
            return
        cs, s = op["salida"], 1 if op["lado"] == "L" else -1
        if s * (px - op["mejor"]) > 0:
            op["mejor"] = px
        # CP-M04: el stop dinámico se mueve como en el laboratorio (SimSalida): solo al CERRAR una vela del intervalo de
        # la estrategia, con el extremo favorable de las velas cerradas desde la entrada («mejor_vela»), y vale desde la
        # vela siguiente. Antes se movía cada ~15 s con el precio medio.
        vela_nueva = self._velas_trailing(op, ahora) if (cs.get("parcial_activo") or cs.get("trailing_sin_parcial")) else False
        mejor = op["mejor"]
        if op.get("mejor_vela") is not None and s * (op["mejor_vela"] - mejor) > 0:
            mejor = op["mejor_vela"]
        avance_r = s * (mejor - op["entrada"]) / op["r_dist"] if op.get("r_dist") else 0
        if (op.get("tp1_hecho") or avance_r >= cs["breakeven_tras_r"]) and not op.get("en_breakeven"):
            if self.reemplazar_stop(op, self.precio_breakeven(op), op["tam"], "sin pérdidas"):
                op["en_breakeven"] = True
        if trailing_activo(op, cs):
            op["trailing_activo"] = True
            if vela_nueva and op.get("mejor_vela") is not None:
                nuevo = op["mejor_vela"] - s * cs["trailing_r"] * op["r_dist"]
                if s * (nuevo - op["sl"]) >= cs.get("mover_stop_min_r", 0.25) * op["r_dist"]:
                    self.reemplazar_stop(op, nuevo, op["tam"], "stop dinámico")

    def _funding_extremo(self, op, ahora):
        """CP-A08: si el funding EN CONTRA de la posición supera riesgo.salida_funding_extremo_pct_h durante
        salida_funding_extremo_horas seguidas, se cierra (a mercado, como el tiempo máximo). Antes solo se miraba al
        entrar. Devuelve True si la ha cerrado."""
        r = self.c["riesgo"]
        umbral, horas = r.get("salida_funding_extremo_pct_h", 0), r.get("salida_funding_extremo_horas", 0)
        tasa = (getattr(self, "funding_actual", None) or {}).get(op["moneda"])
        if not umbral or not horas or tasa is None:
            return False
        contra = (1 if op["lado"] == "L" else -1) * tasa          # > 0 = la posición paga
        if contra < umbral:
            op.pop("funding_extremo_desde", None)
            return False
        desde = op.setdefault("funding_extremo_desde", ahora)
        if ahora - desde < horas * 3600:
            return False
        self.cerrar(op, f"funding extremo en contra ({contra:.3f} %/h durante {horas:g} h; umbral {umbral:g} %/h)")
        return True

    def _velas_trailing(self, op, ahora):
        """CP-M04: lee las velas CERRADAS del intervalo de la estrategia que aún no se han visto y actualiza
        op["mejor_vela"] (máximo en largos, mínimo en cortos). Una petición por operación y cierre de vela; si falla, se
        reintenta como mucho cada minuto (el stop puesto sigue vivo). Devuelve True si entró alguna vela nueva.
        La primera vela que cuenta es la que empezó como mucho un cuarto de vela (≤ 15 min) antes de la entrada: en el
        laboratorio se entra a la apertura de la vela siguiente a la señal."""
        iv = intervalo_op(op)
        seg = SEG_INTERVALO[iv]
        ultima = (ahora // seg - 1) * seg                     # inicio de la última vela ya cerrada
        hasta = op.get("trailing_vela")
        if hasta is None:
            ab = op.get("abierta_ts") or ahora
            hasta = -(-(ab - min(900, seg / 4)) // seg) * seg - seg   # la anterior a la primera que cuenta
        if hasta >= ultima or ahora - (op.get("trailing_intento") or 0) < 60:
            return False
        op["trailing_intento"] = ahora
        try:
            velas = self.info.candles_snapshot(op["moneda"], iv, int((hasta + seg) * 1000), int(ahora * 1000)) or []
        except Exception as e:  # noqa: BLE001
            self.log.warning("Stop dinámico de %s: no pude leer las velas de %s (%s); se reintenta.", op["moneda"], iv, e)
            return False
        s = 1 if op["lado"] == "L" else -1
        nueva = False
        for v in sorted(velas, key=lambda x: int(x.get("t", 0))):
            try:
                t, fav = int(v["t"]) / 1000, float(v["h"] if s == 1 else v["l"])
            except (KeyError, TypeError, ValueError):
                continue
            if t <= hasta or t + seg > ahora:
                continue
            base = op.get("mejor_vela", op["entrada"])
            op["mejor_vela"] = fav if s * (fav - base) > 0 else base
            op["trailing_vela"], nueva = t, True
        if not nueva and op.get("trailing_vela") is None:
            op["trailing_vela"] = hasta
        return nueva

    # ------------------------------------------------------------ ampliación de ganadoras (piramidar)
    @staticmethod
    def _separar_ampliacion(op, res, ent, ent_add, sal):
        """Con ampliación: la R se mide contra el riesgo de la ENTRADA ORIGINAL (1 R = lo que se arriesgó al abrir) y
        se estima qué aportó la parte añadida, para poder comparar «con» y «sin» ampliación.
          aportación = dirección × tamaño añadido × (precio medio de las salidas POSTERIORES a la ampliación − precio
          de la ampliación) − su comisión de entrada − su parte proporcional de las comisiones de salida.
        Es una ESTIMACIÓN (el funding de la parte añadida no se separa). Devuelve (res corregido, resumen)."""
        add = op["ampliacion"]
        orig = [f for f in ent if f not in ent_add]
        te, pe, _, _ = resumen_fills(orig)
        s = 1 if op["lado"] == "L" else -1
        riesgo = abs(pe - op["sl_inicial"]) * te if pe is not None and op.get("sl_inicial") is not None and te else None
        tam_add, _, fee_add, _ = resumen_fills(ent_add)
        px_add = sum(float(f["px"]) * float(f["sz"]) for f in ent_add) / tam_add if tam_add else add.get("precio")
        posteriores = [f for f in sal if int(f.get("time") or 0) >= int(add.get("ts_ms") or 0)] or sal
        tam_post, ps_post, _, _ = resumen_fills(posteriores)
        ts_all, _, fee_sal, _ = resumen_fills(sal)
        aporte = None
        if ps_post is not None and tam_add:
            aporte = s * tam_add * (ps_post - px_add) - fee_add - (fee_sal * tam_add / ts_all if ts_all else 0.0)
        res = dict(res, riesgo_inicial_usd=riesgo)
        for k, base in (("r_bruto", "pnl_bruto"), ("r_neto", "pnl_neto")):
            res[k] = res[base] / riesgo if riesgo and res.get(base) is not None else None
        sin = None if aporte is None or res.get("pnl_neto") is None else res["pnl_neto"] - aporte
        resumen = {"tam": tam_add, "precio": px_add, "ts_ms": add.get("ts_ms"), "estimado": True,
                   "pnl_ampliacion": round(aporte, 6) if aporte is not None else None,
                   "r_ampliacion": round(aporte / riesgo, 4) if aporte is not None and riesgo else None,
                   "pnl_sin_ampliacion": round(sin, 6) if sin is not None else None,
                   "r_sin_ampliacion": round(sin / riesgo, 4) if sin is not None and riesgo else None}
        return res, resumen

    def ampliable(self, op, px=None):
        """¿Se puede ampliar ya? Una sola vez, posición abierta y propia, con el stop YA en la entrada o mejor (la parte
        original no puede perder), stop verificado y mercado no congelado. Devuelve el motivo si no, o None.
        CP-E06 (auditoría 26/11): si la operación tenía objetivo parcial y ya lo cobró, no se recompra lo recién
        vendido: nunca en el mismo ciclo del cobro y solo cuando el precio 'px' ha avanzado al menos
        'piramide.avance_tras_tp1_r' R más allá del TP1."""
        if op.get("ampliacion") or op.get("ampliacion_intentada"):
            return "ya ampliada (o intentada) una vez"
        if op.get("estado") != "abierta" or op.get("entrada") is None or op.get("sl") is None:
            return "no está abierta"
        if op.get("cartera_funding"):
            return "cartera de funding (dos patas): no se amplía"
        if not op.get("en_breakeven"):
            return "el stop aún no está en la entrada"
        s = 1 if op["lado"] == "L" else -1
        if s * (op["sl"] - op["entrada"]) < 0:
            return "el stop sigue por debajo de la entrada"
        if op["moneda"] in self.ej.congelados or op["moneda"] in self.sin_stop:
            return "mercado congelado o stop sin verificar"
        if op.get("tp1_hecho"):
            if op.get("tp1_ciclo") == [self.arranque, self.ciclo]:
                return "objetivo parcial cobrado en este mismo ciclo"
            avance = (self.c.get("piramide") or {}).get("avance_tras_tp1_r", 1.0)
            if px is None or not op.get("tp1") or not op.get("r_dist"):
                return "objetivo parcial cobrado: sin precio para medir el avance desde el TP1"
            if s * (px - op["tp1"]) < avance * op["r_dist"]:
                return f"objetivo parcial cobrado: el precio aún no ha avanzado {avance:g} R más allá del TP1"
        return None

    def ampliar(self, op, tam, motivo):
        """Añade 'tam' a la posición del bot (IOC en el mismo sentido, NO reduce-only) y deja todo coherente: tamaño,
        tramos para el funding, stop del tamaño nuevo (verificado) y objetivo final rehecho. Solo se llama en simulado
        (lo decide bot._ampliar_ganadoras). Si lo ejecutado no se puede confirmar con la cuenta Y los fills, se congela
        el mercado y la conciliación lo resuelve (nunca se adivina). Devuelve lo añadido (0 si nada)."""
        moneda, comprar = op["moneda"], op["lado"] == "L"
        dec = self._dec(moneda)
        tam = redondear_tamano_abajo(tam, dec)
        op["ampliacion_intentada"] = True                    # una sola vez, pase lo que pase
        try:
            mid = float(self.info.all_mids()[moneda])
        except Exception:  # noqa: BLE001
            self.guardar()
            return 0.0
        if tam <= 0 or tam * mid < NOTIONAL_MINIMO_HL:
            self._ev("decision", op, aprobada=False, motivos=[f"ampliación demasiado pequeña ({tam})"], ampliacion=True)
            self.guardar()
            return 0.0
        s = 1 if comprar else -1
        antes = op["tam"]
        lim = redondear_precio(mid * (1 + s * self.c["ordenes"]["deslizamiento_max"]), dec)
        self.guardar()             # F1-03: «ampliacion_intentada» queda en disco ANTES de enviar (por si hay un corte)
        res = self.ej.enviar(op["trade_id"], "ampliacion", moneda, comprar, tam, lim, {"limit": {"tif": "Ioc"}},
                             extra={"nota": f"ampliación de ganadora: {motivo}"})
        self._registrar_orden(op, "ampliacion", res, tam, lim)
        cuenta = self.leer()
        p = (cuenta or {}).get("posiciones", {}).get(moneda)
        if cuenta is None or not p or p["lado"] != op["lado"]:
            self.ej.congelar(moneda, "no pude confirmar la posición tras ampliar", "ambigua", op["trade_id"])
            self.guardar()
            return 0.0
        añadido = p["tam"] - antes
        tol = TOLERANCIA_TAM * max(p["tam"], 1e-12)
        if añadido <= tol:
            self._ev("decision", op, aprobada=False, motivos=["la ampliación no se ejecutó (IOC sin contrapartida)"],
                     ampliacion=True)
            self.guardar()
            return 0.0
        fills = self.ej.fills(oids=[res.get("oid")], cloids=[res["cloid"]], desde_ms=int((time.time() - 600) * 1000))
        suma = sum(float(f["sz"]) for f in fills or [])
        if fills is None or abs(suma - añadido) > tol:
            # La cuenta creció pero los fills de NUESTRA orden no lo explican: no se adopta a ciegas.
            self.ej.congelar(moneda, f"ampliación sin atribución clara ({añadido} en cuenta, {suma} en fills)",
                             "divergencia", op["trade_id"])
            self.avisar(f"⚠️ {moneda}: la ampliación no cuadra con los fills. Congelo el mercado.", "error")
            self.guardar()
            return 0.0
        self._aplicar_ampliacion(op, antes, p["tam"], fills, motivo)
        return añadido

    def _aplicar_ampliacion(self, op, antes, tam_cuenta, fills, motivo):
        """Lo que queda coherente tras una ampliación confirmada por la cuenta y por sus fills (ampliar, o su
        recuperación tras un corte): tamaño, tramos, riesgo, stop del tamaño nuevo y objetivo final rehecho."""
        moneda = op["moneda"]
        p = {"tam": tam_cuenta}
        añadido = tam_cuenta - antes
        suma = sum(float(f["sz"]) for f in fills)
        self._registrar_fills(op, fills, "ampliacion")
        px_add = sum(float(f["px"]) * float(f["sz"]) for f in fills) / suma
        ts_fill = max(int(f.get("time") or 0) for f in fills) or int(time.time() * 1000)
        op["tam"] = p["tam"]
        op["tam_inicial"] = (op.get("tam_inicial") or antes) + añadido     # todo lo que ENTRÓ (para cuadrar salidas)
        op.setdefault("tramos_tam", [[int(op["abierta_ts"] * 1000), op.get("tam_inicial")]]).append([ts_fill, p["tam"]])
        riesgo_add = riesgo_tras_fill(añadido, px_add, op["sl"], self.c) or 0.0
        op["riesgo_usd"] = (riesgo_tras_fill(antes, op["entrada"], op["sl"], self.c) or 0.0) + riesgo_add
        op["ampliacion"] = {"tam": añadido, "precio": px_add, "ts_ms": ts_fill, "riesgo_usd": round(riesgo_add, 6),
                            "tam_antes": antes, "motivo": motivo}
        self._ev("conciliacion", op, accion="ampliación de ganadora", tam_antes=antes, tam=p["tam"], añadido=añadido,
                 precio=px_add, riesgo_ampliacion_usd=riesgo_add)
        self.avisar(f"➕ {nombre_op(op['lado'], moneda)}: amplío {añadido} a {px_add} (el stop ya protege la entrada).", "info")
        if not self.reemplazar_stop(op, op["sl"], p["tam"], "ampliación: stop del tamaño nuevo"):
            self.sin_stop[moneda] = "no se pudo rehacer el stop tras ampliar"
        # El objetivo final se rehace con el tamaño nuevo: se cancela (confirmado) y la conciliación lo repone bien.
        cl, o = self._ultima_tp(op, "tpf")
        if o and o["estado"] in ("abierta", "parcial") and not op.get("salida", {}).get("sin_objetivo"):
            can = self.ej.cancelar_confirmada(op["trade_id"], "tpf", moneda, o.get("oid"), cl)
            cambiar_estado(o, can["estado"], self.log)
            if can["confirmado"] and can["estado"] == "cancelada":
                cta = self.leer()
                if cta is not None:
                    self._reconciliar_tps(op, cta)
        self.guardar()

    # ------------------------------------------------------------ cierre
    def reintentar_cierre(self, op, ahora=None):
        """F1-01: vuelve a intentar la salida de una operación en «cerrando» con su causa original. Hasta
        ordenes.cierre_intentos_max fallos, en cada ciclo; después, como mucho una vez cada
        ordenes.cierre_reintento_tras_tope_seg (no se martillea un exchange que rechaza). Devuelve True si cerró."""
        ahora = ahora or time.time()
        tope = int(self.c["ordenes"].get("cierre_intentos_max", 5))
        if op.get("cierre_intentos", 0) >= tope and ahora < op.get("cierre_proximo_ts", 0):
            return False
        return self.cerrar(op, op.get("causa_pendiente") or "salida pendiente", ahora=ahora)

    def _fallo_cierre(self, op, causa, motivo, ahora):
        """Un intento de cierre que no ha dejado la posición cerrada: se cuenta, se avisa y, al llegar al tope, se
        congela el mercado (tipo «cierre»: lo levanta el cierre de la operación) con alerta de error. El stop sigue."""
        moneda = op["moneda"]
        o = self.c["ordenes"]
        tope = int(o.get("cierre_intentos_max", 5))
        n = op["cierre_intentos"] = int(op.get("cierre_intentos", 0)) + 1
        op["cierre_ultimo_fallo"], op["cierre_ultimo_fallo_ts"] = motivo, ahora
        if n == 1:
            self.avisar(f"No pude cerrar {moneda} ({causa}): {motivo}. Mantiene su stop; lo reintento en cada ciclo "
                        f"(hasta {tope} veces).", "error")
        if n >= tope:
            op["cierre_proximo_ts"] = ahora + float(o.get("cierre_reintento_tras_tope_seg", 600))
        if n == tope:
            texto = (f"salida atascada: {n} intentos de cierre fallidos ({causa}; último: {motivo}). Sigue con su stop "
                     f"y se reintenta cada {float(o.get('cierre_reintento_tras_tope_seg', 600)) / 60:.0f} min")
            self.ej.congelar(moneda, texto, "cierre", op["trade_id"])
            self._ev("alerta", op, severidad="error", mensaje=texto, clase="salida_atascada")
            self.avisar(f"🛑 {moneda}: {texto}. Revisa la cuenta.", "error")
        self.guardar()
        return False

    def cerrar(self, op, causa, ahora=None):
        """Cierra SOLO el tamaño del bot con órdenes IOC reduce-only y verifica en la cuenta.
        Mantiene el stop hasta confirmar el cierre. Devuelve True si quedó cerrada; si no, queda en «cerrando» y
        gestionar() lo reintenta (F1-01)."""
        ahora = ahora or time.time()
        moneda = op["moneda"]
        nueva = op.get("estado") != "cerrando"
        if nueva:
            self._ev("salida_solicitada", op, causa=causa)
            op["cerrando_desde_ts"] = ahora
            op["cierre_intentos"] = 0
        op["estado"], op["causa_pendiente"] = "cerrando", causa
        if nueva:
            self.guardar()         # F1-03 (A2-E-006): si hay un corte tras la orden de cierre, la causa no se pierde
        # F1-01: primero se comprueba que la cuenta se puede leer; los objetivos se cancelan DESPUÉS (antes se
        # cancelaban y, si la lectura fallaba, la posición se quedaba sin objetivos y sin nadie que la cerrase).
        cuenta = self.leer()
        if cuenta is None:
            return self._fallo_cierre(op, causa, "no pude leer la cuenta", ahora)
        for cl, o in list(op.get("ordenes", {}).items()):
            if o["rol"] in ("tp1", "tpf") and o["estado"] in ("abierta", "parcial"):
                cambiar_estado(o, self.ej.cancelar(op["trade_id"], o["rol"], moneda, o.get("oid"), cl), self.log)
        p = cuenta["posiciones"].get(moneda)
        if p and p["lado"] == op["lado"]:
            tam = min(p["tam"], op["tam"]) if op["tam"] else p["tam"]
            dec = self._dec(moneda)
            for desl in (self.c["ordenes"]["deslizamiento_max"], 0.02, 0.05):
                try:
                    mid = float(self.info.all_mids()[moneda])
                except Exception:  # noqa: BLE001
                    break
                s = 1 if op["lado"] == "L" else -1
                lim = redondear_precio(mid * (1 - s * desl), dec)
                res = self.ej.enviar(op["trade_id"], "cierre", moneda, op["lado"] == "S", tam, lim,
                                     {"limit": {"tif": "Ioc"}}, reduce_only=True, extra={"causa": causa})
                self._registrar_orden(op, "cierre", res, tam, lim)
                cuenta = self.leer()
                if cuenta is None:
                    return self._fallo_cierre(op, causa, "no pude leer la cuenta tras la orden de cierre", ahora)
                p = cuenta["posiciones"].get(moneda)
                if not p or p["lado"] != op["lado"] or p["tam"] <= TOLERANCIA_TAM * tam:
                    break
                tam = min(p["tam"], tam)    # lo que queda por cerrar (nunca más de lo que era del bot)
        if p and p["lado"] == op["lado"] and p["tam"] > TOLERANCIA_TAM * max(op["tam"], 1e-12):
            return self._fallo_cierre(op, causa, "las órdenes de cierre no cerraron la posición", ahora)
        self.procesar_cierre(op, causa)
        return True

    def _cierre_en_ledger(self, op):
        """El evento «cierre» de esta operación si ya está en el ledger (un corte entre escribirlo y guardar)."""
        try:
            eventos, _ = self.ledger.leer()
        except Exception:  # noqa: BLE001
            return None
        cid = f"{op['trade_id']}:cierre"
        return next((e for e in eventos if e.get("tipo") == "cierre" and e.get("cierre_id") == cid), None)

    def procesar_cierre(self, op, causa):
        """La posición del bot ya no está en la cuenta: se cancelan sus órdenes restantes (verificado), se
        calcula el resultado con fills y comisiones reales, se atribuye el funding y se registra."""
        moneda = op["moneda"]
        if (self.ej.congelados.get(moneda) or {}).get("tipo") == "cierre":
            self.ej.descongelar(moneda, "la salida atascada ya se ha completado")
        repetido = bool(op.get("cierre_en_curso"))
        if not repetido:
            op["cierre_en_curso"] = True        # si el proceso cae a mitad, al repetir no se duplica nada
            self.guardar()
        for cl, o in list(op.get("ordenes", {}).items()):
            if o["estado"] in ("abierta", "parcial", "desconocida", "no_confirmada", "disparada") and o["rol"] != "entrada":
                cambiar_estado(o, self.ej.cancelar(op["trade_id"], o["rol"], moneda, o.get("oid"), cl), self.log)
        # Verificación en la CUENTA: ninguna orden del bot de esta operación puede seguir abierta.
        cuenta = self.leer()
        oids_op = {o.get("oid") for o in op.get("ordenes", {}).values() if o.get("oid") is not None}
        def restantes(cta):
            return [o for o in cta["ordenes"] if o["moneda"] == moneda and (
                (o.get("cloid") and o["cloid"] in op.get("ordenes", {})) or o.get("oid") in oids_op)]
        if cuenta is None:
            pendientes = ["no se pudo leer la cuenta para verificar las órdenes restantes"]
        else:
            for o in restantes(cuenta):
                cl = o.get("cloid") or self._cloid_por_oid(op, o.get("oid"))
                rol = op["ordenes"].get(cl, {}).get("rol", "stop_sobrante")
                estado = self.ej.cancelar(op["trade_id"], rol, moneda, o.get("oid"), cl)
                if cl in op["ordenes"]:
                    cambiar_estado(op["ordenes"][cl], estado, self.log)
            # La lista de órdenes abiertas manda: si siguen ahí, no están canceladas digan lo que digan.
            cuenta = self.leer() if restantes(cuenta) else cuenta
            pendientes = (["no se pudo leer la cuenta para verificar las órdenes restantes"] if cuenta is None else
                          [o.get("cloid") or str(o.get("oid")) for o in restantes(cuenta)])
        desde = int(op["abierta_ts"] * 1000) - 60_000
        oids = [o.get("oid") for o in op.get("ordenes", {}).values()]
        fills = self.ej.fills(oids=oids, cloids=list(op.get("ordenes", {})), desde_ms=desde)
        roles = {}
        for cl, o in op.get("ordenes", {}).items():
            roles[cl] = o["rol"]
            if o.get("oid") is not None:
                roles[o["oid"]] = o["rol"]
        ent, sal, ent_add = [], [], []
        sal_stop = []                                       # CP-M05: solo los fills del stop miden su deslizamiento
        for f in fills or []:
            rol = roles.get(f.get("cloid")) or roles.get(f.get("oid")) or "salida"
            (ent if rol in ("entrada", "ampliacion") else sal).append(f)
            if rol in ("stop", "stop_sobrante"):
                sal_stop.append(f)
            if rol == "ampliacion":
                ent_add.append(f)
            elif rol != "entrada":
                self._registrar_fills(op, [f], rol)
        # Un stop disparado puede ejecutarse con otro oid (la orden hija). Si las salidas conocidas no suman lo que
        # entró —tanto si no hay ninguna como si ya hay un TP1— se buscan los fills de cierre que FALTAN en la moneda
        # durante la vida de la operación (deduplicados por id). Si hubo actividad externa en esa moneda no se
        # adivina de quién es cada fill: contabilidad incompleta, mercado congelado y alerta.
        tam_entrada = op.get("tam_inicial") or op.get("tam") or 0.0
        tol = TOLERANCIA_TAM * max(tam_entrada, 1e-12)
        faltante = tam_entrada - sum(float(f["sz"]) for f in sal)
        contabilidad_incompleta = bool(op.get("contabilidad_incompleta"))
        if fills is not None and faltante > tol:
            externa = moneda in self.externas_vistas or any(
                o["moneda"] == moneda for o in (self.ultimo_informe or {}).get("ordenes_externas", []))
            if externa:
                contabilidad_incompleta = True
            else:
                try:
                    todos = self.info.user_fills(self.cuenta)
                except Exception:  # noqa: BLE001
                    todos = []
                ya = {id_fill(f) for f in ent + sal}
                candidatos = sorted((f for f in todos if f.get("coin") == moneda and f.get("time", 0) >= desde and
                                     str(f.get("dir", "Close")).startswith("Close") and id_fill(f) not in ya),
                                    key=lambda f: f.get("time", 0))
                for f in candidatos:
                    if faltante <= tol:
                        break
                    sal.append(f)
                    sal_stop.append(f)                      # stop disparado u orden hija (ver arriba)
                    faltante -= float(f["sz"])
                    self._registrar_fills(op, [f], "salida", atribucion="por moneda y tiempo (stop disparado u orden hija)")
            if faltante > tol:
                contabilidad_incompleta = True
        if contabilidad_incompleta:
            # Tipo 'contabilidad': la conciliación NO lo levanta sola (hace falta revisión; se limpia al reiniciar).
            previo = self.ej.congelados.pop(moneda, None)
            self.ej.congelar(moneda, "contabilidad incompleta: no se pueden atribuir con certeza todos los fills"
                             + (f" (antes: {previo['motivo']})" if previo else ""), "contabilidad", op["trade_id"])
            self.avisar(f"⚠️ {moneda}: no puedo atribuir con certeza todos los fills de la operación. Resultado "
                        f"desconocido; mercado congelado.", "error")
        fin = int(time.time() * 1000)
        regs = self.ej.funding(int(op["abierta_ts"] * 1000), fin)
        # Un intervalo por cada tamaño que tuvo la posición (tras un cobro parcial el tamaño baja). Si la hora de un
        # cambio de tamaño es INCIERTA (detección local, no fill del exchange), el funding cobrado en la ventana en que
        # pudo ocurrir no se asigna a ningún tramo: queda «sin asignar» y visible.
        ventana = int(max(120, 2 * self.c.get("segundos_entre_ciclos", 60)) * 1000)
        por_trade, sin_asignar = atribuir_funding(regs or [], intervalos_funding(op, fin, ventana))
        for pago in por_trade.get(op["trade_id"], []):
            # El evento se escribe al cerrar, pero cada pago lleva SU hora (la del cobro en el exchange).
            self._ev("funding", op, usd=pago["usd"], tasa=pago["tasa"], estimado=False, simulado=pago["simulado"],
                     ts_pago=iso_ms(pago.get("time")),
                     funding_id=f"{op['trade_id']}:{pago.get('ts', pago.get('time'))}:{pago['usd']}")
        if sin_asignar and regs:
            mios = [p for p in sin_asignar if p["moneda"] == moneda]
            if mios:
                self._ev("alerta", op, severidad="info", mensaje=f"{len(mios)} pagos de funding de {moneda} sin asignar "
                                                                  f"(no coinciden con la posición del bot)")
        res = resultado(ent, sal, por_trade.get(op["trade_id"]), op["lado"], op.get("sl_inicial"), op.get("precio_ref"))
        ampliacion = None
        if op.get("ampliacion") and ent_add:
            res, ampliacion = self._separar_ampliacion(op, res, ent, ent_add, sal)
        if contabilidad_incompleta:
            # No se inventa PnL: con atribución dudosa el resultado es DESCONOCIDO (no cuenta como evidencia).
            res = dict(res, pnl_neto=None, r_neto=None, r_bruto=None, pnl_bruto=None, contabilidad="incompleta")
        # F1-03 (A2-E-006): al repetir un cierre cortado, la causa es la que ya quedó en el ledger; en una operación
        # que estaba saliendo («cerrando»), la de esa salida. Solo si no hay ninguna se deduce de los fills.
        previo = self._cierre_en_ledger(op) if repetido else None
        if previo and previo.get("causa"):
            causa = previo["causa"]
        if causa is None and op.get("estado") == "cerrando" and op.get("causa_pendiente"):
            causa = op["causa_pendiente"]
        if causa is None:
            r = res["r_bruto"]
            causa = ("desconocida (sin fills de salida)" if r is None else
                     "objetivo o stop dinámico" if r >= 0.5 else
                     "stop sin pérdidas" if r > -0.5 and op.get("en_breakeven") else "stop-loss")
        datos_fills = ("incompletos" if contabilidad_incompleta else "reales") if fills is not None else "no disponibles"
        # Cola del stop: pérdida realizada frente al riesgo planificado y fill peor que el trigger (si lo hubo).
        # CP-M05 (auditoría 26/11, Q-06): el fill se mide con los fills DEL STOP, no con la media de todas las
        # salidas (con un TP1 previo la media quedaba «mejor que el trigger»: SKY 0,0 % registrado, −2,0 % real).
        sz_stop = sum(float(f["sz"]) for f in sal_stop)
        px_stop = sum(float(f["px"]) * float(f["sz"]) for f in sal_stop) / sz_stop if sz_stop > 0 else None
        cola = analisis_salida_stop(op["lado"], op.get("sl"), px_stop,
                                    op.get("riesgo_plan_usd") or res["riesgo_inicial_usd"], res["pnl_neto"])
        cola["precio_medio_stop"] = round(px_stop, 10) if px_stop else None
        if (cola["peor_que_trigger_pct"] or 0) > 0 and str(causa).startswith("stop"):
            self._ev("alerta", op, severidad="aviso", precio_referencia="fill",
                     mensaje=f"salida por stop {cola['peor_que_trigger_pct']:.3f}% peor que el trigger")
        if previo:
            self.log.warning("%s: el cierre de %s ya estaba en el ledger (corte a mitad); no lo repito.", moneda,
                             op["trade_id"])
        else:
            self._ev("cierre", op, causa=causa, riesgo_plan_usd=op.get("riesgo_plan_usd"), **cola,
                     pnl_bruto=res["pnl_bruto"], comisiones=res["comisiones"], funding=res["funding"],
                     pnl_neto=res["pnl_neto"], r_bruto=res["r_bruto"], r_neto=res["r_neto"],
                     riesgo_inicial_usd=res["riesgo_inicial_usd"], precio_medio_entrada=res["precio_medio_entrada"],
                     precio_medio_salida=res["precio_medio_salida"],
                     deslizamiento_entrada_pct=res["deslizamiento_entrada_pct"],
                     datos_fills=datos_fills, ordenes_sin_confirmar=pendientes, cierre_id=f"{op['trade_id']}:cierre",
                     **({"ampliacion": ampliacion} if ampliacion and not contabilidad_incompleta else {}))
        if pendientes:
            self.ej.congelar(moneda, "quedan órdenes del bot sin confirmar tras cerrar", "ambigua", op["trade_id"])
            self.avisar(f"⚠️ {moneda}: tras cerrar quedan órdenes del bot sin cancelación confirmada ({len(pendientes)}). "
                        f"Mercado congelado; revisa el incidente.", "error")
        self.ops.pop(moneda, None)
        self.estado.setdefault("enfriamiento", {})[moneda] = time.time() + self.c["enfriamiento_min"] * 60
        self.estado.setdefault("cerradas_recientes", []).append({"trade_id": op["trade_id"], "pnl_neto": res["pnl_neto"],
                                                                 "r_neto": res["r_neto"], "ts": time.time()})
        del self.estado["cerradas_recientes"][:-50]
        if self.memoria is not None and op.get("id_mem") and res["r_neto"] is not None:
            # La memoria aprende de la SEÑAL: con ampliación se le pasa el resultado sin ella (comparable con el resto).
            sin = (ampliacion or {}).get("r_sin_ampliacion")
            import preregistro                 # solo el cálculo de costes en R (no decide nada)
            self.memoria.cerrar_real(op["id_mem"], sin if sin is not None else res["r_neto"], causa,
                                     pnl_usd=(ampliacion or {}).get("pnl_sin_ampliacion", res["pnl_neto"]),
                                     costes_r=preregistro.costes_r(res.get("comisiones"), res.get("funding"),
                                                                   res.get("riesgo_inicial_usd")))
            self.memoria.guardar()
        if self.al_cerrar:
            try:
                self.al_cerrar(op, dict(res, datos_fills=datos_fills, ordenes_sin_confirmar=pendientes))
            except Exception as e:  # noqa: BLE001
                self.log.warning("al_cerrar: %s", e)
        pnl = res["pnl_neto"]
        texto = (f"{nombre_op(op['lado'], moneda)}: " +
                 (f"{pnl:+.2f} USD netos ({res['r_neto']:+.2f} R)" if pnl is not None and res["r_neto"] is not None
                  else "resultado desconocido") + f" · {causa}")
        self.log.info("RESULTADO %s", texto)
        self.avisar((("✅ " if (pnl or 0) > 0 else "🔴 ") + "CERRADA " + texto), "info")
        r = self.c["riesgo"]
        if pnl is not None and pnl < 0:
            self.estado["perdidas_seguidas"] = self.estado.get("perdidas_seguidas", 0) + 1
            n = r["pausa_tras_perdidas_seguidas"]
            if n and self.estado["perdidas_seguidas"] >= n:
                self.estado["pausa_hasta"] = time.time() + r["minutos_pausa_tras_racha"] * 60
                self.estado["perdidas_seguidas"] = 0
                self.avisar(f"{n} pérdidas seguidas: pausa de {r['minutos_pausa_tras_racha']} min.", "aviso")
        elif pnl is not None:
            self.estado["perdidas_seguidas"] = 0
        self.guardar()
        return res
