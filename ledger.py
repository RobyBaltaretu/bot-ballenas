"""
Registro (ledger) de operaciones: archivo JSONL, una línea por evento, solo se añade (nunca se reescribe).

Es la fuente CANÓNICA de lo que ha hecho el bot con cada operación. El log (bot.log) es diagnóstico.

  - Cada operación tiene un id estable (trade_id). Cada evento lleva: id propio, versión del esquema,
    hora UTC ISO-8601, tipo, trade_id, origen (real / simulado / shadow / backtest), mercado,
    estrategia y versión, y los datos del evento (órdenes con oid/cloid, fills, comisiones, stops...).
  - Escritura segura: se añade la línea completa y se fuerza a disco (fsync) bajo un candado.
  - Rotación: al pasar de 'max_bytes' el archivo se archiva como ledger-AAAAMMDDTHHMMSSZ.jsonl y se empieza
    uno nuevo. Al leer se recorren todos (archivados + actual) en orden.
  - Recuperación: una línea corrupta (p. ej. corte de luz a mitad de escritura) se salta, se cuenta y se
    informa; nunca se inventa su contenido.
  - Lo que no se sabe se guarda como None ("desconocido"), nunca se deduce desde el log.

Los valores modelados (fills hipotéticos de shadow, comisiones estimadas) llevan "estimado": true.

P02-T01 (esquema v2): separación LÓGICA de cuentas y naturalezas, sin tocar los archivos existentes. Cada evento lleva:
  - cuenta:      "principal" (la cuenta del bot, simulada o real), "carry" (su cuenta ficticia propia) o "sombra"
                 (lo que se habría hecho: modo shadow);
  - experimento: la estrategia o experimento al que pertenece (o None);
  - naturaleza:  "FILL_REALISTA" (ejecución contra la cuenta: simulada con precios reales o real),
                 "HIPOTETICO" (modelado: shadow, backtest, estimados) o "INFORMATIVO" (señales, decisiones, errores,
                 conciliaciones: no mueven dinero).
Los eventos v1 se migran al leer con la misma regla (migración reproducible, sin reescribir nada). Solo lo que es
FILL_REALISTA de la cuenta principal puede sumarse al efectivo o al PnL principal (sumable_al_principal).
"""

import json
import logging
import os
import re
import threading
import time
import uuid
from datetime import datetime, timezone

from compat import reemplazar

log = logging.getLogger("bot")

VERSION_ESQUEMA = 2
ORIGENES = ("real", "simulado", "shadow", "backtest")
CUENTAS = ("principal", "carry", "sombra")
NATURALEZAS = ("FILL_REALISTA", "HIPOTETICO", "INFORMATIVO")
TIPOS_INFORMATIVOS = ("senal", "decision", "error", "conciliacion", "externa", "alerta", "carry_alerta")


def cuenta_de(tipo, origen, datos=None):
    datos = datos or {}
    if datos.get("cuenta") in CUENTAS:
        return datos["cuenta"]
    if str(tipo).startswith("carry_"):
        return "carry"
    if origen in ("shadow", "backtest") or str(tipo).startswith("shadow_"):
        return "sombra"
    return "principal"


def naturaleza_de(tipo, origen, datos=None):
    datos = datos or {}
    if tipo in TIPOS_INFORMATIVOS:
        return "INFORMATIVO"
    modelado = datos.get("estimado") is True or datos.get("hipotetico") is True
    if origen in ("shadow", "backtest") or str(tipo).startswith("shadow_") or modelado:
        return "HIPOTETICO"
    if origen in ("simulado", "real"):
        return "FILL_REALISTA"
    return "HIPOTETICO"                 # sin origen conocido: nunca se trata como dinero de la cuenta


def sumable_al_principal(ev_u_op):
    """¿Se puede sumar este evento u operación al efectivo o al PnL principal? Solo FILL_REALISTA de la principal."""
    return ev_u_op.get("cuenta") == "principal" and ev_u_op.get("naturaleza") == "FILL_REALISTA"


def pnl_principal(ops):
    """Suma de pnl_neto de las operaciones cerradas que pueden sumarse al principal. Lo hipotético nunca entra."""
    return sum(o["pnl_neto"] for o in ops if o.get("estado") == "cerrada" and o.get("pnl_neto") is not None
               and sumable_al_principal(o))


def _epoch(v):
    if v is None or isinstance(v, (int, float)):
        return v
    try:
        return datetime.fromisoformat(str(v).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def estadistica_cerradas(ops):
    """n, neto, R medio, t y % de ganadoras de unas operaciones cerradas. Un resultado desconocido no cuenta como 0:
    está en n y en «desconocidas», pero no en el neto ni en el R medio."""
    conocidas = [o for o in ops if o.get("pnl_neto") is not None]
    rs = [o["r_neto"] for o in conocidas if o.get("r_neto") is not None]
    media = sum(rs) / len(rs) if rs else None
    t = None
    if len(rs) >= 3:
        var = sum((r - media) ** 2 for r in rs) / (len(rs) - 1)
        t = round(media / (var / len(rs)) ** 0.5, 2) if var > 0 else None
    return {"n": len(ops), "desconocidas": len(ops) - len(conocidas),
            "pnl": round(sum(o["pnl_neto"] for o in conocidas), 4) if conocidas else 0.0,
            "r_medio": round(media, 3) if media is not None else None, "con_r": len(rs), "t": t,
            "ganan_pct": round(100 * sum(1 for o in conocidas if o["pnl_neto"] > 0) / len(conocidas), 1) if conocidas else None}


def seleccion_cuenta(ops, modo, desde=None, hasta=None):
    """F1-06 (A3-U-001): QUÉ operaciones cuentan para «cuántas y cuánto». Una sola regla para Inicio, Historial,
    «Por vía» e informe: cerradas del modo, con cierre en [desde, hasta], que llegaron a ejecutarse (fills de entrada)
    y, en simulado y real, sumables al principal (P02-T01: lo hipotético va aparte, nunca en la cifra principal).
    Devuelve (cuentan, no_ejecutadas, hipoteticas)."""
    cuentan, no_ejec, hipo = [], [], []
    for o in ops:
        if o.get("estado") != "cerrada" or o.get("origen") != modo:
            continue
        t = _epoch(o.get("cerrada_ts"))
        if t is None or (desde and t < desde) or (hasta and t > hasta):
            continue
        if not o.get("tam_entrada"):
            no_ejec.append(o)
        elif modo != "shadow" and not sumable_al_principal(o):
            hipo.append(o)
        else:
            cuentan.append(o)
    return cuentan, no_ejec, hipo


def resumen_cuenta(ops, modo, desde=None, hasta=None):
    """F1-06: «cuántas operaciones y cuánto ha ganado» la cuenta, con su ámbito escrito (desde)."""
    cuentan, no_ejec, hipo = seleccion_cuenta(ops, modo, desde, hasta)
    out = estadistica_cerradas(cuentan)
    out.update({"modo": modo, "desde": desde or None, "hasta": hasta, "no_ejecutadas": len(no_ejec),
                "hipoteticas": len(hipo),
                "pnl_hipotetico": round(sum(o["pnl_neto"] for o in hipo if o.get("pnl_neto") is not None), 4)})
    return out


def resumen_por_cuenta(eventos):
    """Conciliación por cuenta y global: {(cuenta, naturaleza): n eventos}."""
    out = {}
    for ev in eventos:
        k = (ev.get("cuenta"), ev.get("naturaleza"))
        out[k] = out.get(k, 0) + 1
    return out

TIPOS = {
    "senal": "señal detectada por una estrategia",
    "decision": "aprobada o rechazada, con motivos y parámetros efectivos",
    "orden_enviada": "orden enviada al exchange (antes de conocer la respuesta)",
    "orden_estado": "cambio de estado de una orden",
    "fill": "ejecución (total o parcial) de una orden",
    "riesgo_post_fill": "riesgo recalculado con lo ejecutado frente al riesgo del plan",
    "proteccion": "stop o take profit: colocado, verificado, ausente, fallo",
    "trailing": "movimiento del stop (sin pérdidas o dinámico)",
    "funding": "pago o cobro de funding atribuido a la operación",
    "salida_solicitada": "el bot pide cerrar (tiempo, emergencia, manual...)",
    "cierre": "operación cerrada, con resultado",
    "error": "error al operar",
    "conciliacion": "comparación del registro con el exchange",
    "externa": "posición u orden que el bot no puede atribuirse",
    "alerta": "alerta operativa ligada a la operación",
    "shadow_intencion": "lo que el bot HABRÍA hecho (modo shadow, sin órdenes)",
    "shadow_resultado": "resultado MODELADO de una intención shadow",
    # Carry de funding (dos patas, SOLO simulado; dentro del bot desde el 29/11/2026). Van sin trade_id: no son
    # operaciones de las estrategias y ledger.operaciones() las ignora.
    "carry_apertura": "carry: abiertas las dos patas (corto en perpetuo + contado)",
    "carry_funding": "carry: funding cobrado (o pagado) por el corto",
    "carry_cierre": "carry: cerradas las dos patas, con resultado",
    "carry_alerta": "carry: algo no salió como debía (no abrió, desequilibrio, sin datos...)",
}

ESTADOS_ORDEN = ("creada", "enviada", "abierta", "parcial", "completada", "cancelacion_solicitada", "cancelada",
                 "rechazada", "disparada", "desconocida", "no_confirmada")


def ahora_iso():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def iso_ms(ms):
    """Milisegundos epoch -> ISO-8601 UTC como el resto del ledger (None si no hay hora)."""
    if ms is None:
        return None
    try:
        return datetime.fromtimestamp(int(ms) / 1000, timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    except (TypeError, ValueError, OverflowError, OSError):
        return None


def iso_a_epoch(v):
    """ISO-8601 del ledger -> segundos epoch (None si no se puede)."""
    if not isinstance(v, str):
        return None
    try:
        return datetime.fromisoformat(v.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def nuevo_trade_id():
    return "op-" + datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S") + "-" + uuid.uuid4().hex[:6]


class ErrorLedger(Exception):
    pass


class Ledger:
    def __init__(self, carpeta, max_bytes=20_000_000, nombre="ledger.jsonl"):
        self.carpeta = carpeta
        os.makedirs(carpeta, exist_ok=True)
        self.ruta = os.path.join(carpeta, nombre)
        self.max_bytes = max_bytes
        self.bloqueo = threading.Lock()
        self.ultimo_error = None
        self.observador = None          # función(evento) opcional (feed del panel). Nunca rompe el ledger.
        self._aviso_rotacion = 0.0

    # ------------------------------------------------------------ escritura
    def registrar(self, tipo, trade_id=None, origen=None, /, **datos):
        if tipo not in TIPOS:
            raise ErrorLedger(f"tipo de evento desconocido: {tipo}")
        if origen is not None and origen not in ORIGENES:
            raise ErrorLedger(f"origen desconocido: {origen}")
        evento = {"v": VERSION_ESQUEMA, "id": uuid.uuid4().hex[:12], "ts": ahora_iso(), "tipo": tipo,
                  "trade_id": trade_id, "origen": origen}
        cuenta = datos.pop("cuenta", None)
        if cuenta is not None and cuenta not in CUENTAS:
            raise ErrorLedger(f"cuenta desconocida: {cuenta}")
        for k, v in datos.items():
            if k in evento or k in ("naturaleza", "experimento_ledger"):
                raise ErrorLedger(f"campo reservado: {k}")
            evento[k] = v
        evento["cuenta"] = cuenta_de(tipo, origen, {"cuenta": cuenta})
        evento["naturaleza"] = naturaleza_de(tipo, origen, datos)
        evento.setdefault("experimento", datos.get("estrategia"))
        linea = json.dumps(evento, ensure_ascii=False, separators=(",", ":"), default=str)
        if "\n" in linea:
            raise ErrorLedger("un evento no puede contener saltos de línea sin escapar")
        with self.bloqueo:
            self._rotar_si_hace_falta()
            self._reparar_final()
            with open(self.ruta, "a", encoding="utf-8") as fh:
                fh.write(linea + "\n")
                fh.flush()
                try:
                    os.fsync(fh.fileno())
                except OSError:
                    pass
        if self.observador is not None:
            try:
                self.observador(evento)
            except Exception as e:  # noqa: BLE001  (el feed es secundario: el ledger es lo canónico)
                self.ultimo_error = f"observador: {e}"
        return evento

    def _reparar_final(self):
        """F1-03 (A2-E-004): si la última línea quedó cortada (un corte a mitad de escritura), se cierra con un salto de
        línea antes de escribir; si no, el evento siguiente se pegaba a ella y también se perdía. La línea cortada
        sigue siendo ilegible (leer() la anota en «problemas»), pero ya no arrastra a la siguiente."""
        try:
            with open(self.ruta, "rb") as fh:
                fh.seek(0, os.SEEK_END)
                if fh.tell() == 0:
                    return
                fh.seek(-1, os.SEEK_END)
                ultimo = fh.read(1)
        except OSError:
            return
        if ultimo != b"\n":
            with open(self.ruta, "ab") as fh:
                fh.write(b"\n")
            self.ultimo_error = "la última línea del ledger estaba cortada: se cierra y se sigue escribiendo"
            log.warning("Ledger %s: la última línea estaba cortada; la cierro y sigo.", self.ruta)

    def _rotar_si_hace_falta(self):
        try:
            if os.path.getsize(self.ruta) < self.max_bytes:
                return
        except OSError:
            return
        # F1-03 (A2-E-005): en Windows os.replace falla si el panel tiene el ledger abierto. Se reintenta un poco
        # (compat.reemplazar, ~1,5 s como mucho: estamos en el flujo de órdenes) y, si sigue sin poder, se APLAZA la
        # rotación con un aviso: el evento se escribe igual en el archivo actual y se vuelve a probar en el siguiente.
        try:
            reemplazar(self.ruta, destino_libre(self.carpeta, "ledger"), intentos=6)
        except OSError as e:
            self.ultimo_error = f"rotación del ledger aplazada: {e}"
            ahora = time.time()
            if ahora - self._aviso_rotacion > 3600:
                self._aviso_rotacion = ahora
                log.warning("No pude rotar el ledger (%s); lo aplazo y sigo escribiendo en el actual.", e)

    # ------------------------------------------------------------ lectura
    def archivos(self):
        archivados = sorted(f for f in os.listdir(self.carpeta) if f.startswith("ledger-") and f.endswith(".jsonl"))
        out = [os.path.join(self.carpeta, f) for f in archivados]
        if os.path.exists(self.ruta):
            out.append(self.ruta)
        return out

    def leer(self, desde_iso=None):
        """Devuelve (eventos, problemas). problemas = [{"archivo", "linea", "motivo"}] de líneas ilegibles."""
        eventos, problemas = [], []
        for ruta in self.archivos():
            try:
                with open(ruta, encoding="utf-8", errors="replace") as fh:
                    for n, linea in enumerate(fh, 1):
                        linea = linea.strip()
                        if not linea:
                            continue
                        try:
                            ev = json.loads(linea)
                        except ValueError:
                            problemas.append({"archivo": os.path.basename(ruta), "linea": n, "motivo": "JSON corrupto"})
                            continue
                        if not isinstance(ev, dict) or "tipo" not in ev or "ts" not in ev:
                            problemas.append({"archivo": os.path.basename(ruta), "linea": n, "motivo": "evento incompleto"})
                            continue
                        ev = migrar_evento(ev)
                        if desde_iso and ev["ts"] < desde_iso:
                            continue
                        eventos.append(ev)
            except OSError as e:
                problemas.append({"archivo": os.path.basename(ruta), "linea": None, "motivo": str(e)})
        eventos.sort(key=lambda e: e["ts"])   # orden temporal aunque haya varios archivos
        return eventos, problemas

    def operaciones(self):
        """{trade_id: resumen} reconstruido SOLO a partir de los eventos registrados."""
        eventos, problemas = self.leer()
        ops = {}
        for ev in eventos:
            tid = ev.get("trade_id")
            if not tid:
                continue
            op = ops.setdefault(tid, nueva_operacion(tid))
            aplicar(op, ev)
        for op in ops.values():
            op.pop("_ids", None)
            cerrar_resumen(op)
        return ops, problemas


def migrar_evento(ev):
    """Eventos de versiones anteriores del esquema -> versión actual, en memoria (el archivo no se reescribe).
    v1 -> v2: se añaden cuenta, naturaleza y experimento con la MISMA regla que al escribir (reproducible)."""
    ev.setdefault("v", 1)
    ev.setdefault("origen", None)
    if "cuenta" not in ev:
        ev["cuenta"] = cuenta_de(ev.get("tipo"), ev.get("origen"), ev)
    if "naturaleza" not in ev:
        ev["naturaleza"] = naturaleza_de(ev.get("tipo"), ev.get("origen"), ev)
    ev.setdefault("experimento", ev.get("estrategia"))
    return ev


def destino_libre(carpeta, prefijo):
    """Nombre para archivar un .jsonl rotado que NUNCA pisa uno existente. Con la hora en microsegundos no basta:
    en Windows el reloj de algunas versiones de Python avanza cada ~16 ms y dos rotaciones seguidas daban el mismo
    nombre (os.replace sobrescribía el archivo anterior: se perdían eventos). Mantiene el orden alfabético = temporal."""
    marca = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    ruta = os.path.join(carpeta, f"{prefijo}-{marca}.jsonl")
    n = 0
    while os.path.exists(ruta):
        n += 1
        ruta = os.path.join(carpeta, f"{prefijo}-{marca}{n:04d}.jsonl")
    return ruta


# ============================================================ reconstrucción de una operación
VIAS = {
        # F1-07 (A3-U-002, A1-Q-012): desde ADR-001 (30/11/2026) el cerebro solo mide y lo que abre lo decide el estado de
        # la estrategia: la configuración (SIMULADO_VALIDACION, decisión de Roberto), un nivel simulado de la liga o, en
        # real, la promoción (PILOTO_REAL). Las vías del cerebro quedan para las operaciones anteriores.
        "configuracion": "configuración (estrategia en validación simulada)",
        "liga": "liga (nivel simulado ganado por evidencia)",
        "promocion": "promoción a real (aprobada por Roberto)",
        "cerebro": "cerebro (modelo aprobado)",
        "cerebro_exploracion": "cerebro en exploración",
        "exploracion_amplia": "exploración amplia (riesgo reducido)",
        "cartera_funding": "cartera de funding",
        "memoria": "sin cerebro (memoria)",
        # 12/12/2026: no es una vía de decisión, sino el grupo aparte de lo abierto fuera de los mercados del piloto.
        "fuera_piloto": "fuera de los mercados del piloto (experimento aparte)"}


def via_decision(decision):
    """Por qué vía entró una operación aprobada (None si se rechazó). Cada vía es una evidencia distinta y no se
    deben mezclar al juzgar si algo funciona.

    F1-07 (A3-U-002, A1-Q-012): desde ADR-001 (30/11/2026) lo que abre lo decide el ESTADO de la estrategia y el
    cerebro solo mide. Las decisiones de entonces llevan plan.estado_estrategia (entró en el mismo cambio que
    plan.cerebro.solo_mide): con él, la vía es «liga» (nivel simulado), «promocion» (PILOTO_REAL) o «configuracion»
    (SIMULADO_VALIDACION), aunque el bloque del cerebro diga «exploración». La opinión del cerebro va aparte
    (opinion_cerebro). Antes de ADR-001: el cerebro aprobado, el cerebro en exploración (decidía aunque su modelo no
    superase), la exploración amplia (lo que el cerebro NO quería, a riesgo pequeño), la cartera de funding y, sin
    cerebro decidiendo, la memoria por vecinos. Para registros sin bloque «cerebro» se deduce del plan."""
    if not decision or not decision.get("aprobada"):
        return None
    plan = decision.get("plan") or {}
    cer = decision.get("cerebro") or {}
    estado = plan.get("estado_estrategia")
    if estado:
        if plan.get("nivel_liga") or (str(estado).startswith("SIMULADO_") and estado != "SIMULADO_VALIDACION"):
            return "liga"
        return "promocion" if estado == "PILOTO_REAL" else "configuracion"
    if plan.get("cartera_funding"):
        return "cartera_funding"
    if plan.get("exploracion_amplia"):
        return "exploracion_amplia"
    if cer.get("exploracion"):
        return "cerebro_exploracion"
    if cer.get("prediccion") is not None and not cer.get("abstencion"):
        return "cerebro"
    if not cer and plan.get("explorando"):
        return "cerebro_exploracion"          # registros antiguos sin bloque del cerebro
    return "memoria"


def opinion_cerebro(decision):
    """F1-07: lo que el cerebro HABRÍA dicho de una entrada que no decidió él (desde ADR-001 solo mide): «entraría»,
    «no entraría», «se abstuvo» o None si no hay dato. Solo informa (ficha de la operación y comparación aceptadas /
    rechazadas); nunca se usa para decidir."""
    if not decision:
        return None
    cer = decision.get("cerebro") or {}
    if not ((decision.get("plan") or {}).get("estado_estrategia") or cer.get("solo_mide")):
        return None                            # antes de ADR-001 el cerebro sí decidía: su opinión es la vía
    if cer.get("abrir") is not None:
        return "entraría" if cer["abrir"] else ("se abstuvo" if cer.get("abstencion") else "no entraría")
    texto = str(decision.get("aprendizaje") or "")
    m = re.search(r"cerebro \(solo mide\): (no entraría|entraría)", texto)
    if m:
        return m.group(1)
    return "se abstuvo" if cer.get("abstencion") else None


def nueva_operacion(tid):
    return {"trade_id": tid, "origen": None, "moneda": None, "lado": None, "estrategia": None, "version": None,
            "estado": "senal", "eventos": [], "ordenes": {}, "fills_entrada": [], "fills_salida": [],
            "funding": [], "comisiones": 0.0, "comisiones_estimadas": False, "pnl_bruto": None,
            "funding_total": 0.0, "causa_salida": None, "abierta_ts": None, "cerrada_ts": None,
            "riesgo_inicial_usd": None, "stop_inicial": None, "stop_actual": None, "tp_inicial": None,
            "trailing": [], "motivo": None, "contexto": None, "parametros": None, "decision": None,
            "alertas": [], "precio_referencia": None, "via": None, "cuenta": None, "naturaleza": None,
            "fuera_piloto": False}


def _repetido(op, ev):
    """Idempotencia al reconstruir: un fill, un pago de funding o un cierre con el mismo id (registrado dos veces,
    p. ej. por una caída a mitad del cierre) solo cuenta una vez para comisiones, PnL y funding."""
    for campo in ("fill_id", "funding_id", "cierre_id"):
        v = ev.get(campo)
        if v:
            vistos = op.setdefault("_ids", set())
            if (campo, v) in vistos:
                return True
            vistos.add((campo, v))
    return False


def cierres_unicos(eventos):
    """F1-03 (A1-Q-021, A2-E-006): los eventos «cierre» con la MISMA regla que operaciones(): de cada cierre_id cuenta
    el PRIMERO (tras un corte a mitad del cierre podía quedar otro). Los antiguos sin cierre_id se dejan todos. La
    usan trazabilidad, revision_proceso, curva_valor y el feed, para que todas las lecturas coincidan."""
    vistos, out = set(), []
    for e in eventos or []:
        if e.get("tipo") != "cierre":
            continue
        cid = e.get("cierre_id")
        if cid:
            if cid in vistos:
                continue
            vistos.add(cid)
        out.append(e)
    return out


def primer_cierre(eventos):
    """El cierre que cuenta de los eventos de UNA operación (el primero), o None."""
    u = cierres_unicos(eventos)
    return u[0] if u else None


def aplicar(op, ev):
    t = ev["tipo"]
    if _repetido(op, ev):
        op.setdefault("eventos_repetidos", 0)
        op["eventos_repetidos"] += 1
        return
    op["eventos"].append(ev)
    for k in ("origen", "moneda", "lado", "estrategia", "version", "cuenta"):
        if ev.get(k) is not None and op.get(k) is None:
            op[k] = ev[k]
    # P02-T01: una operación es FILL_REALISTA solo si todo lo que mueve dinero lo es; un solo evento hipotético la
    # convierte en HIPOTETICO (nunca al revés).
    nat = ev.get("naturaleza")
    if nat == "HIPOTETICO":
        op["naturaleza"] = "HIPOTETICO"
    elif nat == "FILL_REALISTA" and op.get("naturaleza") is None:
        op["naturaleza"] = "FILL_REALISTA"
    if t == "senal":
        op["motivo"] = ev.get("motivo")
        op["contexto"] = ev.get("contexto")
        op["precio_referencia"] = ev.get("precio")
    elif t == "decision" and ev.get("ampliacion"):
        # Una ampliación descartada sobre una operación YA abierta: no es la decisión de entrada (antes la
        # sobrescribía y la operación perdía su plan y su vía, y quedaba «rechazada» hasta el siguiente evento).
        op.setdefault("decisiones_ampliacion", []).append({"ts": ev.get("ts"), "aprobada": ev.get("aprobada"),
                                                          "motivos": ev.get("motivos")})
    elif t == "decision":
        op["decision"] = {"aprobada": ev.get("aprobada"), "motivos": ev.get("motivos"), "plan": ev.get("plan"),
                          "cerebro": ev.get("cerebro"), "aprendizaje": ev.get("aprendizaje"),
                          "regla": ev.get("regla")}          # fase 3: qué regla simple la paró (o None)
        op["parametros"] = ev.get("parametros")
        op["estado"] = "aprobada" if ev.get("aprobada") else "rechazada"
        op["via"] = via_decision(op["decision"])
        op["cerebro_habria"] = opinion_cerebro(op["decision"])      # F1-07: su opinión, aparte de quién decidió
        op["fuera_piloto"] = bool((ev.get("plan") or {}).get("fuera_piloto"))   # 12/12/2026: contado aparte
    elif t == "orden_enviada":
        clave = ev.get("cloid") or str(ev.get("oid"))
        op["ordenes"][clave] = {"cloid": ev.get("cloid"), "oid": ev.get("oid"), "rol": ev.get("rol"),
                                "estado": "enviada", "sz": ev.get("sz"), "px": ev.get("px"),
                                "trigger": ev.get("trigger"), "tipo_orden": ev.get("tipo_orden"),
                                "reduce_only": ev.get("reduce_only"), "historial": [(ev["ts"], "enviada", None)]}
        if ev.get("rol") == "entrada" and op["estado"] in ("senal", "aprobada"):
            op["estado"] = "enviada"
    elif t == "orden_estado":
        clave = ev.get("cloid") or str(ev.get("oid"))
        o = op["ordenes"].setdefault(clave, {"cloid": ev.get("cloid"), "oid": ev.get("oid"), "rol": ev.get("rol"),
                                             "historial": []})
        o["estado"] = ev.get("estado")
        if ev.get("oid") is not None:
            o["oid"] = ev["oid"]
        o["historial"].append((ev["ts"], ev.get("estado"), ev.get("detalle")))
    elif t == "fill":
        f = {"ts": ev["ts"], "px": ev.get("px"), "sz": ev.get("sz"), "comision": ev.get("comision"),
             "pnl_cerrado": ev.get("pnl_cerrado"), "oid": ev.get("oid"), "cloid": ev.get("cloid"),
             "rol": ev.get("rol"), "estimado": bool(ev.get("estimado"))}
        # Una ampliación (piramidar) es una entrada más: cuenta en el tamaño y en el precio medio de entrada.
        (op["fills_entrada"] if ev.get("rol") in ("entrada", "ampliacion") else op["fills_salida"]).append(f)
        if ev.get("rol") == "ampliacion":
            op.setdefault("fills_ampliacion", []).append(f)
        if ev.get("comision") is not None:
            op["comisiones"] += float(ev["comision"])
        if f["estimado"]:
            op["comisiones_estimadas"] = True
        if ev.get("rol") == "entrada":
            op["estado"] = "parcial" if ev.get("parcial") else "completada"
            op["abierta_ts"] = op["abierta_ts"] or ev["ts"]
    elif t == "proteccion":
        if ev.get("clase") == "stop" and ev.get("accion") in ("colocado", "verificado"):
            op["stop_actual"] = ev.get("trigger")
            if op["stop_inicial"] is None:
                op["stop_inicial"] = ev.get("trigger")
        if ev.get("clase") == "tp" and ev.get("accion") == "colocado" and op["tp_inicial"] is None:
            op["tp_inicial"] = ev.get("px")
        if ev.get("riesgo_usd") is not None and op["riesgo_inicial_usd"] is None:
            op["riesgo_inicial_usd"] = ev.get("riesgo_usd")
    elif t == "trailing":
        op["trailing"].append({"ts": ev["ts"], "de": ev.get("de"), "a": ev.get("a"), "motivo": ev.get("motivo")})
        op["stop_actual"] = ev.get("a")
    elif t == "funding":
        # «ts» del evento = cuándo se registró (al cerrar); «ts_pago» = cuándo se cobró de verdad (eventos nuevos).
        op["funding"].append({"ts": ev.get("ts_pago") or ev["ts"], "usd": ev.get("usd"), "tasa": ev.get("tasa"),
                              "estimado": bool(ev.get("estimado"))})
        if ev.get("usd") is not None:
            op["funding_total"] += float(ev["usd"])
    elif t == "salida_solicitada":
        op["estado"] = "cerrando"
        op["causa_salida"] = ev.get("causa")
    elif t == "cierre":
        op["estado"] = "cerrada"
        op["cerrada_ts"] = ev["ts"]
        op["causa_salida"] = ev.get("causa") or op["causa_salida"]
        for k in ("pnl_bruto", "riesgo_inicial_usd", "ampliacion"):
            if ev.get(k) is not None:
                op[k] = ev[k]
        if ev.get("contabilidad") == "incompleta" or ev.get("datos_fills") == "incompletos":
            op["contabilidad"] = "incompleta"          # resultado DESCONOCIDO: el resumen no lo recalcula con fills
    elif t == "error":
        op["alertas"].append({"ts": ev["ts"], "severidad": "error", "mensaje": ev.get("mensaje")})
        if ev.get("estado"):
            op["estado"] = ev["estado"]
    elif t == "alerta":
        op["alertas"].append({"ts": ev["ts"], "severidad": ev.get("severidad", "aviso"), "mensaje": ev.get("mensaje")})
    elif t == "shadow_intencion":
        op["estado"] = "shadow"
        op["motivo"] = ev.get("motivo")
        op["contexto"] = ev.get("contexto")
    elif t == "shadow_resultado":
        op["estado"] = "shadow_cerrada"
        op["causa_salida"] = ev.get("causa")
        op["r_modelado"] = ev.get("r")


def _media(fills):
    tot = sum(float(f["sz"]) for f in fills if f.get("sz") is not None and f.get("px") is not None)
    if not tot:
        return None, 0.0
    return sum(float(f["px"]) * float(f["sz"]) for f in fills if f.get("sz") is not None and f.get("px") is not None) / tot, tot


def cerrar_resumen(op):
    """Métricas derivadas de los eventos. Lo que no se pueda calcular queda en None (desconocido).
    Fórmulas:
      pnl_bruto   = suma de 'pnl_cerrado' de los fills de salida (si el exchange lo da) o
                    (precio medio salida − precio medio entrada) × tamaño × dirección
      pnl_neto    = pnl_bruto − comisiones + funding (funding con su signo: positivo = cobrado)
      R bruto     = pnl_bruto / riesgo_inicial_usd ;  R neto = pnl_neto / riesgo_inicial_usd
      riesgo_inicial_usd = |entrada − stop inicial| × tamaño ejecutado (sin costes)"""
    pe, te = _media(op["fills_entrada"])
    ps, ts_ = _media(op["fills_salida"])
    op["precio_medio_entrada"], op["tam_entrada"] = pe, te
    # F1-06 (A1-Q-007, A3-U-008): la entrada ORIGINAL, sin la ampliación (que llega en otro momento y a otro precio).
    # El PnL sigue con la media de todo lo que entró; el deslizamiento y el precio «de entrada» de la lista, con esta.
    pe0, te0 = _media([f for f in op["fills_entrada"] if f.get("rol") != "ampliacion"])
    op["precio_entrada_original"], op["tam_entrada_original"] = pe0, te0
    op["precio_medio_salida"], op["tam_salida"] = ps, ts_
    op["tam_restante"] = round(te - ts_, 12) if te else None
    if op.get("contabilidad") == "incompleta":
        # El gestor no pudo atribuir con certeza todos los fills: no se inventa un resultado con los que hay.
        op["pnl_neto"] = op["r_bruto"] = op["r_neto"] = None
        op["deslizamiento_entrada_pct"] = None
        return op
    if op["pnl_bruto"] is None and op["fills_salida"]:
        cerr = [f.get("pnl_cerrado") for f in op["fills_salida"]]
        if all(x is not None for x in cerr):
            op["pnl_bruto"] = sum(float(x) for x in cerr)
        elif pe is not None and ps is not None and op["lado"]:
            s = 1 if op["lado"] == "L" else -1
            op["pnl_bruto"] = (ps - pe) * ts_ * s
    if op["riesgo_inicial_usd"] is None and pe is not None and op["stop_inicial"] is not None and te:
        op["riesgo_inicial_usd"] = abs(pe - float(op["stop_inicial"])) * te
    op["pnl_neto"] = None if op["pnl_bruto"] is None else op["pnl_bruto"] - op["comisiones"] + op["funding_total"]
    rr = op["riesgo_inicial_usd"]
    op["r_bruto"] = op["pnl_bruto"] / rr if rr and op["pnl_bruto"] is not None else None
    op["r_neto"] = op["pnl_neto"] / rr if rr and op["pnl_neto"] is not None else None
    if pe0 is not None and op.get("precio_referencia") and op["lado"]:
        s = 1 if op["lado"] == "L" else -1
        op["deslizamiento_entrada_pct"] = s * (pe0 - float(op["precio_referencia"])) / float(op["precio_referencia"]) * 100
    else:
        op["deslizamiento_entrada_pct"] = None
    return op
