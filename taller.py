"""
TALLER (18/11/2026): revisión completa del sistema en un solo paso, en lenguaje llano.

Cada comprobación devuelve un estado (ok / aviso / mal / pendiente / desconocido), una frase corta, una explicación
para el botón ⓘ y, si procede, un ARREGLO SEGURO. Los arreglos son siempre cosas que el bot ya sabe hacer y que no
tocan dinero, límites ni el modo: reanudar entradas, reiniciar de forma ordenada, lanzar el laboratorio o la
investigación. Lo demás (poner una clave en .env, abrir INICIAR.bat) se explica paso a paso, porque debe hacerlo una
persona. Nada de aquí cambia la configuración, aprueba estrategias ni pasa a real.

Solo LEE archivos de la carpeta del bot y no hace peticiones de red. De .env solo se mira si una variable tiene valor
(sí/no): nunca se lee ni se devuelve su contenido.

Un dato que no se puede comprobar es «desconocido», nunca «ok».
"""

import os
import shutil
import time

from compat import leer_json, num_es

AQUI = os.path.dirname(os.path.abspath(__file__))

ORDEN = {"mal": 0, "aviso": 1, "desconocido": 2, "pendiente": 3, "ok": 4}
GRUPOS = (
    ("motor", "Motor", "El bot: que esté vivo y trabajando a buen ritmo"),
    ("datos", "Datos", "Lo que el bot mira: precios, ballenas y fuentes externas"),
    ("proteccion", "Protección", "Que cada posición tenga su stop y la cuenta cuadre"),
    ("cerebro", "Cerebro", "Laboratorio, investigación y hipótesis en curso"),
    ("almacen", "Almacén", "Disco, registros, configuración y avisos"),
)

REINICIAR = {"tipo": "comando", "cmd": "/aplicarconfig", "etiqueta": "Reiniciar el bot de forma ordenada",
             "confirma": "El bot valida su configuración y se reinicia en unos segundos. Las posiciones abiertas "
                         "conservan su stop en el exchange."}


def _json(carpeta, nombre, defecto=None):
    """F1-04 (A3-U-006): compat.leer_json suelta el archivo antes de interpretarlo; con json.load(fh) el Taller tenía
    abiertos cada 30 s archivos que el bot reescribe (riesgo del «WinError 5» del 05/12)."""
    try:
        return leer_json(os.path.join(carpeta, nombre))
    except (OSError, ValueError):
        return defecto


def _config(carpeta):
    """config.json con los valores por defecto fusionados (lo que de verdad rige)."""
    dado = _json(carpeta, "config.json", {}) or {}
    try:
        from configuracion import DEFECTOS, _fusionar
        return _fusionar(DEFECTOS, dado)
    except Exception:  # noqa: BLE001  (sin configuracion.py el Taller sigue con lo que hay)
        return dado


def _edad_archivo(carpeta, nombre, ahora):
    try:
        return ahora - os.path.getmtime(os.path.join(carpeta, nombre))
    except OSError:
        return None


def _env_con_valor(carpeta):
    """Nombres de variables de .env que tienen valor. NUNCA devuelve los valores."""
    out = set()
    try:
        with open(os.path.join(carpeta, ".env"), encoding="utf-8", errors="replace") as fh:
            for linea in fh:
                linea = linea.strip()
                if not linea or linea.startswith("#") or "=" not in linea:
                    continue
                k, v = linea.split("=", 1)
                if v.strip().strip("'\""):
                    out.add(k.strip())
    except OSError:
        pass
    return out


def humano(seg):
    if seg is None:
        return "—"
    seg = max(0, seg)
    if seg < 90:
        return f"{round(seg)} s"
    if seg < 5400:
        return f"{round(seg / 60)} min"
    if seg < 172800:
        return f"{num_es(seg / 3600, 1)} h"           # F5-01 (A3-U-021): «10,9 días», no «10.9 días»
    return f"{num_es(seg / 86400, 1)} días"


def c(id_, grupo, titulo, estado, resumen, detalle, arreglo=None, pasos=None):
    """Una comprobación. pasos: instrucciones para quien tiene que arreglarlo a mano."""
    return {"id": id_, "grupo": grupo, "titulo": titulo, "estado": estado, "resumen": resumen, "detalle": detalle,
            "arreglo": arreglo, "pasos": pasos or []}


# ------------------------------------------------------------------------------------------------ motor
def _agresiva(carpeta, ahora):
    """H9 (revisión de P13): la cuenta agresiva es un proceso aparte. Si deja de escribir su estado, avisa."""
    est = _json(carpeta, "agresiva_estado.json", None)
    det = ("La cuenta agresiva (experimento simulado aparte) escribe su estado cada minuto. Si deja de hacerlo, su proceso "
           "se ha caído: el vigilante del lanzador lo vuelve a arrancar en un minuto.")
    if not isinstance(est, dict) or not est.get("ts"):
        return [c("agresiva", "motor", "La cuenta agresiva está viva", "pendiente", "Aún no ha escrito su estado.", det,
                  pasos=["Abre INICIAR.bat: arranca la cuenta agresiva y su vigilante."])]
    edad = ahora - float(est["ts"])
    if est.get("estado") in ("apagado", "parado"):
        # F1-04 (A3-U-005): solo es «a propósito» si agresiva_config.json dice activo = false (el estado «apagado» solo
        # lo escribe la agresiva en ese caso); «parado» por otra causa es un aviso.
        if est.get("estado") == "apagado" or _agresiva_apagada(carpeta):
            return [c("agresiva", "motor", "La cuenta agresiva está viva", "ok",
                      f"Apagada a propósito ({est.get('motivo') or est.get('estado')}).", det)]
        return [c("agresiva", "motor", "La cuenta agresiva está viva", "aviso",
                  f"Parada: {est.get('motivo') or est.get('estado')}.", det,
                  pasos=["Si la paraste tú, pon «activo»: false en agresiva_config.json para que conste.",
                         "Si no, revisa el motivo: la agresiva solo funciona con config.json en modo simulado."])]
    if edad <= 300:
        return [c("agresiva", "motor", "La cuenta agresiva está viva", "ok", f"Última pasada hace {humano(edad)}.", det)]
    return [c("agresiva", "motor", "La cuenta agresiva está viva", "aviso" if edad <= 900 else "mal",
              f"Sin pasadas desde hace {humano(edad)}.", det,
              pasos=["Espera un minuto: el vigilante del lanzador la vuelve a arrancar.",
                     "Si sigue igual, cierra la ventana del bot y abre INICIAR.bat."])]


def _agresiva_apagada(carpeta):
    return (_json(carpeta, "agresiva_config.json", {}) or {}).get("activo") is False


def _tmi(carpeta, ahora):
    """F1-04 (A3-U-005): The Mathematical Indicator escribe tmi_estado.json en cada pasada de la agresiva."""
    det = ("The Mathematical Indicator (estrategia simulada aparte dentro del proceso de la agresiva) escribe su estado en "
           "cada pasada de la agresiva. Si deja de hacerlo, su pasada falla o el proceso se ha caído.")
    tit = "Mathematical Indicator vivo"
    ac = _json(carpeta, "agresiva_config.json", {}) or {}
    if (ac.get("tmi") or {}).get("activo") is False or ac.get("activo") is False:
        return [c("tmi", "motor", tit, "ok", "Apagado a propósito (agresiva_config.json).", det)]
    est = _json(carpeta, "tmi_estado.json", None)
    if not isinstance(est, dict) or not est.get("ts"):
        return [c("tmi", "motor", tit, "pendiente", "Aún no ha escrito su estado.", det,
                  pasos=["Abre INICIAR.bat: arranca la cuenta agresiva, que lleva dentro el indicador."])]
    try:
        intervalo = float(ac.get("intervalo_s") or 60)
    except (TypeError, ValueError):
        intervalo = 60.0
    limite = max(300.0, 3 * intervalo)
    edad = ahora - float(est["ts"])
    if edad > limite:
        return [c("tmi", "motor", tit, "aviso", f"Sin pasadas desde hace {humano(edad)}.", det,
                  pasos=["Mira las alertas de la pestaña «Mathematical Indicator» en la agresiva.",
                         "Si la agresiva también está parada, cierra la ventana del bot y abre INICIAR.bat."])]
    if est.get("estado") != "activo":
        return [c("tmi", "motor", tit, "aviso", f"Parado: {est.get('motivo') or est.get('estado')}.", det,
                  pasos=["Si lo paraste tú, pon \"tmi\": {\"activo\": false} en agresiva_config.json para que conste."])]
    return [c("tmi", "motor", tit, "ok", f"Última pasada hace {humano(edad)}.", det)]


def _carry(bot, cfg, ahora):
    """F1-04 (A3-U-005, RA-09): el hilo del carry dentro del bot. Vivo y con una pasada en los últimos 3 intervalos."""
    det = ("El carry de funding (simulado, dos patas) corre en un hilo del bot cada carry.intervalo_s. Si el hilo muere o "
           "deja de pasar, el carry deja de acreditar funding y de cerrar.")
    tit = "Carry de funding en marcha"
    cc = cfg.get("carry") or {}
    if not cc.get("activa"):
        return [c("carry", "motor", tit, "ok", "Apagado a propósito (carry.activa = false).", det)]
    if (cfg.get("modo") or "simulado") != "simulado":
        return [c("carry", "motor", tit, "ok", "Solo funciona en simulado.", det)]
    res = bot.get("carry")
    if not isinstance(res, dict):
        return [c("carry", "motor", tit, "desconocido", "El bot no publica el estado del carry.", det)]
    if not res.get("en_bot"):
        if not cc.get("en_bot"):
            return [c("carry", "motor", tit, "ok", "Corre fuera del bot (carry.en_bot = false).", det)]
        return [c("carry", "motor", tit, "aviso", f"No arrancó: {res.get('motivo') or 'sin motivo'}.", det,
                  arreglo=REINICIAR)]
    if not res.get("vivo"):
        return [c("carry", "motor", tit, "aviso", "El hilo del carry está parado.", det, arreglo=REINICIAR)]
    intervalo = float(cc.get("intervalo_s") or 600)
    ts = res.get("ts")
    if not ts:
        return [c("carry", "motor", tit, "pendiente", "Aún sin ninguna pasada.", det)]
    edad = ahora - float(ts)
    if edad > 3 * intervalo:
        return [c("carry", "motor", tit, "aviso", f"Sin pasadas desde hace {humano(edad)}.", det, arreglo=REINICIAR)]
    if res.get("estado") in ("fallo", "otro_proceso"):
        return [c("carry", "motor", tit, "aviso", str(res.get("motivo") or res.get("estado"))[:200], det)]
    return [c("carry", "motor", tit, "ok", f"Última pasada hace {humano(edad)} ({res.get('estado') or '?'}).", det)]


def _motor(sis, ahora):
    out = []
    lat = sis.get("latido_ts")
    edad = ahora - lat if lat else None
    det = ("El bot escribe un «latido» en cada ciclo (cada ~6 segundos). Si el último es muy viejo, el bot está parado, "
           "bloqueado o el PC se durmió.")
    if edad is None:
        out.append(c("latido", "motor", "El bot está vivo", "desconocido", "Sin latido registrado.", det,
                     pasos=["Abre INICIAR.bat para arrancar el bot.", "Si ya está abierto, espera un minuto y vuelve a revisar."]))
    elif edad <= 180:
        out.append(c("latido", "motor", "El bot está vivo", "ok", f"Último latido hace {humano(edad)}.", det))
    elif edad <= 600:
        out.append(c("latido", "motor", "El bot está vivo", "aviso", f"Último latido hace {humano(edad)}: va con retraso.", det,
                     arreglo=REINICIAR))
    else:
        out.append(c("latido", "motor", "El bot está vivo", "mal", f"Sin latido desde hace {humano(edad)}: parece parado.", det,
                     pasos=["Abre INICIAR.bat (o reinicia el lanzador) para arrancar el bot.",
                            "Sus posiciones abiertas conservan su stop en el exchange mientras tanto.",
                            "Cuando arranque, pulsa «Revisar de nuevo»."]))
    ciclos, fall = sis.get("ciclos") or 0, sis.get("ciclos_fallidos") or 0
    med, p95 = sis.get("ciclo_mediana_seg"), sis.get("ciclo_p95_seg")
    det = "Cada ciclo es una vuelta del bot: leer precios, vigilar posiciones y decidir. Un ciclo lento retrasa sus reacciones."
    if med is None:
        out.append(c("ciclo", "motor", "Ritmo de trabajo", "desconocido", "Aún sin medidas de ciclo.", det))
    else:
        mal = fall / ciclos > 0.05 if ciclos else False
        lento = p95 is not None and p95 > 30
        est = "mal" if mal else "aviso" if lento or med > 15 else "ok"
        out.append(c("ciclo", "motor", "Ritmo de trabajo", est,
                     f"Ciclo típico {num_es(med, 1)} s (peor 5 %: {'—' if p95 is None else f'{num_es(p95, 1)} s'}) · {fall} fallidos de {ciclos}.", det,
                     arreglo=REINICIAR if est != "ok" else None))
    return out


# ------------------------------------------------------------------------------------------------ datos
def _datos(sis, bot, ahora):
    out = []
    ts = bot.get("precios_ts")
    edad = ahora - ts if ts else None
    det = "Sin precios frescos el bot no abre operaciones nuevas. Los precios llegan de Hyperliquid cada pocos segundos."
    if edad is None:
        out.append(c("precios", "datos", "Precios al día", "desconocido", "Sin hora del último precio.", det))
    elif edad <= 60 and bot.get("datos_frescos") is not False:
        out.append(c("precios", "datos", "Precios al día", "ok", f"Último precio hace {humano(edad)}.", det))
    else:
        out.append(c("precios", "datos", "Precios al día", "mal" if edad > 300 else "aviso",
                     f"Último precio hace {humano(edad)}: el bot no abre nada nuevo hasta que se recupere.", det, arreglo=REINICIAR))
    comp = sis.get("componentes") or {}
    ws = comp.get("websocket") or {}
    out.append(c("websocket", "datos", "Conexión en tiempo real",
                 "ok" if ws.get("estado") == "correcto" else "aviso" if ws else "desconocido",
                 ws.get("detalle") or "Sin información.",
                 "Conexión continua con Hyperliquid para seguir a las ballenas y recibir precios al instante. Si cae, el bot "
                 "usa sondeos más lentos y se reconecta solo.", arreglo=REINICIAR if ws.get("estado") not in (None, "correcto", "desactivado") else None))
    cob = bot.get("cobertura_ballenas") or {}
    el, fr = cob.get("elegidas"), cob.get("frescas")
    det = "El bot sigue a cuentas grandes de Hyperliquid. «Frescas» son las que se han leído hace poco."
    if not el:
        out.append(c("ballenas", "datos", "Ballenas seguidas", "aviso", "No sigue ninguna cuenta ahora mismo.", det))
    else:
        out.append(c("ballenas", "datos", "Ballenas seguidas", "ok" if fr is not None and fr / el >= 0.5 else "aviso",
                     f"{fr if fr is not None else '?'} de {el} con datos frescos.", det))
    ext = (bot.get("contexto_externo") or {}).get("fuentes") or {}
    det = "Binance y Bybit se usan solo para leer datos públicos de mercado. El bot nunca opera allí."
    if (bot.get("contexto_externo") or {}).get("activo") is False:
        out.append(c("externas", "datos", "Binance y Bybit (solo lectura)", "pendiente", "Desactivado en la configuración.", det))
    elif not ext:
        out.append(c("externas", "datos", "Binance y Bybit (solo lectura)", "desconocido", "Sin información de las fuentes.", det))
    else:
        malas = [k for k, v in ext.items() if v.get("estado") != "correcto"]
        out.append(c("externas", "datos", "Binance y Bybit (solo lectura)", "ok" if not malas else "aviso",
                     "Las dos fuentes responden." if not malas else f"Con problemas: {', '.join(malas)}.", det))
    return out


# ------------------------------------------------------------------------------------------------ protección
def _proteccion(sis, bot, ahora):
    out = []
    conc = bot.get("conciliacion_ts")
    det = "Cada pocos segundos el bot compara lo que cree tener con lo que dice la cuenta. Si no cuadra, algo falla."
    if bot.get("conciliacion_ok") is False:
        out.append(c("conciliacion", "proteccion", "La cuenta cuadra con el registro", "mal", "NO cuadra: revisa el sistema.", det,
                     arreglo=REINICIAR, pasos=["Mira la pestaña «Registros» por errores recientes.", "Si persiste, descarga el diagnóstico."]))
    elif not conc or ahora - conc > 300:
        out.append(c("conciliacion", "proteccion", "La cuenta cuadra con el registro", "desconocido",
                     f"Última comprobación hace {humano(ahora - conc) if conc else '—'}.", det, arreglo=REINICIAR))
    else:
        out.append(c("conciliacion", "proteccion", "La cuenta cuadra con el registro", "ok", f"Comprobado hace {humano(ahora - conc)}.", det))
    pos = bot.get("posiciones") or []
    sin = bot.get("sin_stop") or {}
    det = "Cada posición debe tener su stop colocado y verificado en el exchange: es lo que limita la pérdida si algo falla."
    sin_ok = [p.get("moneda") for p in pos if not p.get("stop_verificado")]
    if sin:
        out.append(c("stops", "proteccion", "Todas las posiciones tienen su stop", "mal", f"Stop NO confirmado: {', '.join(sin)}.", det,
                     pasos=["El bot lo está reintentando solo. Si dura más de unos minutos, cierra esa posición desde Control."]))
    elif not pos:
        out.append(c("stops", "proteccion", "Todas las posiciones tienen su stop", "ok", "No hay posiciones abiertas.", det))
    elif sin_ok:
        out.append(c("stops", "proteccion", "Todas las posiciones tienen su stop", "aviso", f"Sin verificar aún: {', '.join(sin_ok)}.", det))
    else:
        out.append(c("stops", "proteccion", "Todas las posiciones tienen su stop", "ok", f"{len(pos)} de {len(pos)} verificados.", det))
    # F1-01 / A3-U-023: una salida que no se completa (cierre fallido o tiempo máximo vencido) ya no pasa inadvertida.
    det = ("Cuando el bot decide salir (tiempo máximo, funding, liquidación…) la posición pasa a «cerrando» hasta que la "
           "cuenta confirma el cierre. Si falla, lo reintenta en cada ciclo; si sigue fallando, congela el mercado y abre "
           "un incidente. Mientras tanto la posición mantiene su stop.")
    atascadas = [p for p in pos if p.get("salida_atascada")]
    en_curso = [p.get("moneda") for p in pos if p.get("estado") == "cerrando" and not p.get("salida_atascada")]
    if atascadas:
        out.append(c("salidas", "proteccion", "Salidas pendientes", "mal",
                     "; ".join(f"{p.get('moneda')}: {(p.get('salida_atascada') or {}).get('motivo')}" for p in atascadas)[:200], det,
                     pasos=["El bot la sigue reintentando y la posición conserva su stop.",
                            "Mira la posición en la cuenta; si el exchange rechaza las órdenes, puede hacer falta cerrarla a mano."]))
    elif en_curso:
        out.append(c("salidas", "proteccion", "Salidas pendientes", "aviso", f"Cerrándose ahora: {', '.join(en_curso)}.", det))
    else:
        out.append(c("salidas", "proteccion", "Salidas pendientes", "ok", "Ninguna salida pendiente.", det))
    liq = bot.get("riesgo_liquidacion") or {}
    frac = (bot.get("margen") or {}).get("fraccion_mantenimiento")
    det = "Si el precio llegara a la liquidación antes que al stop, se perdería la posición entera. El bot exige que quede lejos."
    if liq:
        out.append(c("liquidacion", "proteccion", "Lejos de la liquidación", "mal", "; ".join(f"{m}: {x}" for m, x in liq.items())[:160], det))
    else:
        out.append(c("liquidacion", "proteccion", "Lejos de la liquidación", "ok" if frac is None or frac < 0.5 else "aviso",
                     "Ninguna posición cerca." if frac is None else f"Margen de mantenimiento al {num_es(frac * 100, 1)} % del valor.", det))
    # F1-02 (A3-U-025): la parada experimental, con sus motivos, si siguen presentes y cómo revisarla desde este equipo.
    par = bot.get("parada") or {}
    det = ("Si se pasa un límite de pérdida (o, en real, la ejecución falla de forma persistente), todo vuelve a sombra y "
           "se queda así hasta que una persona lo revise. No se levanta sola, ni al reiniciar.")
    if par.get("activa"):
        mot = par.get("motivos") or {}
        actuales = par.get("actuales") or {}
        siguen = [k for k in mot if k in actuales]
        texto = "; ".join(mot.values()) or "sin motivo registrado"
        texto += (" · Ya no se cumple ninguno de esos motivos." if not siguen else
                  f" · Siguen presentes: {', '.join(siguen)}.")
        out.append(c("parada", "proteccion", "Sin parada experimental", "mal", texto[:300], det,
                     arreglo={"tipo": "comando", "cmd": "/revisarparada", "etiqueta": "Dar por revisada",
                              "confirma": "Las entradas vuelven a abrirse si lo permiten las demás reglas. Un motivo ya "
                                          "revisado no vuelve a parar mientras siga; uno nuevo, sí.",
                              "escribir": par.get("confirmacion") or "CONFIRMAR-REVISION"},
                     pasos=["Lee los motivos y comprueba la cuenta antes de darla por revisada."]))
    elif "parada" in bot:
        out.append(c("parada", "proteccion", "Sin parada experimental", "ok", "No hay ninguna parada activa.", det))
    else:                                       # F1-04: sin el dato, nunca «ok» (un bot anterior a F1-02 no lo publica)
        out.append(c("parada", "proteccion", "Sin parada experimental", "desconocido",
                     "El bot no publica el estado de la parada.", det, arreglo=REINICIAR))
    bloq = bot.get("bloqueos") or []
    pausa = "pausa manual" in bloq
    det = "Un bloqueo impide abrir operaciones nuevas (pérdida diaria, caída máxima, datos viejos, pausa…). Las abiertas siguen protegidas."
    if pausa:
        out.append(c("bloqueos", "proteccion", "Entradas permitidas", "aviso", "Pausaste las entradas nuevas.", det,
                     arreglo={"tipo": "comando", "cmd": "/reanudar", "etiqueta": "Reanudar entradas",
                              "confirma": "El bot vuelve a abrir operaciones si se cumplen sus reglas."}))
    elif bloq:
        out.append(c("bloqueos", "proteccion", "Entradas permitidas", "aviso", "; ".join(bloq)[:200], det,
                     pasos=["Es una protección del bot, no un fallo: se levanta sola cuando la causa desaparece."]))
    else:
        out.append(c("bloqueos", "proteccion", "Entradas permitidas", "ok", "Sin bloqueos.", det))
    desc = (bot.get("exposicion") or {}).get("riesgo_desconocido") or []
    out.append(c("riesgo_conocido", "proteccion", "Riesgo de cada posición conocido", "ok" if not desc else "mal",
                 "Todo el riesgo está contado." if not desc else f"No se sabe cuánto arriesga: {', '.join(desc)}.",
                 "Un riesgo desconocido nunca cuenta como cero: si falta, el bot no abre nada nuevo hasta saberlo."))
    return out


# ------------------------------------------------------------------------------------------------ cerebro
def _cerebro(carpeta, bot, ahora):
    out = []
    lock_lab = _edad_archivo(carpeta, "laboratorio_semanal.lock", ahora)
    lock_inv = _edad_archivo(carpeta, "investigacion.lock", ahora)
    en_marcha = (lock_lab is not None and lock_lab < 12 * 3600) or (lock_inv is not None and lock_inv < 12 * 3600)
    edad = _edad_archivo(carpeta, "estrategia_elegida.json", ahora)
    det = "El laboratorio prueba las estrategias con años de datos cada domingo. Sin laboratorio reciente, el veredicto de cada una envejece."
    import laboratorio_semanal
    fila = laboratorio_semanal.ultima_ejecucion(carpeta)       # F0-01: el código de salida del último laboratorio
    lanzar = {"tipo": "comando", "cmd": "/laboratorio", "etiqueta": "Lanzar el laboratorio ahora",
              "confirma": "Tarda varias horas y trabaja en segundo plano. El bot sigue operando con normalidad."}
    if lock_lab is not None and lock_lab < 12 * 3600:
        out.append(c("laboratorio", "cerebro", "Laboratorio semanal", "ok", f"En marcha desde hace {humano(lock_lab)}.", det))
    elif fila and fila.get("codigo") != 0:
        out.append(c("laboratorio", "cerebro", "Laboratorio semanal", "mal",
                     f"El último laboratorio FALLÓ (código de salida {fila.get('codigo')}, {fila.get('ts', '—')}).",
                     det + f" Su salida completa está en registro/{fila.get('log', 'laboratorio_semanal_*.log')}. La agenda "
                     "lo repite al día siguiente.", arreglo=None if en_marcha else lanzar))
    elif edad is None:
        out.append(c("laboratorio", "cerebro", "Laboratorio semanal", "desconocido", "Sin resultados guardados.", det,
                     arreglo={"tipo": "comando", "cmd": "/laboratorio", "etiqueta": "Lanzar el laboratorio ahora",
                              "confirma": "Tarda varias horas y trabaja en segundo plano. El bot sigue operando con normalidad."}))
    elif edad <= 9 * 86400:
        out.append(c("laboratorio", "cerebro", "Laboratorio semanal", "ok", f"Último resultado hace {humano(edad)}"
                     + (f" (código de salida {fila.get('codigo')})." if fila else "."), det))
    else:
        out.append(c("laboratorio", "cerebro", "Laboratorio semanal", "aviso" if edad <= 15 * 86400 else "mal",
                     f"Último resultado hace {humano(edad)}: toca uno nuevo.", det,
                     arreglo=None if en_marcha else {"tipo": "comando", "cmd": "/laboratorio", "etiqueta": "Lanzar el laboratorio ahora",
                                                    "confirma": "Tarda varias horas y trabaja en segundo plano. El bot sigue operando con normalidad."}))
    edad = _edad_archivo(carpeta, "registro/investigacion_informe.json", ahora)
    det = "Cada noche el departamento de investigación examina ideas nuevas (hoy congelado) y vigila las que están en seguimiento."
    if lock_inv is not None and lock_inv < 12 * 3600:
        out.append(c("investigacion", "cerebro", "Investigación nocturna", "ok", f"En marcha desde hace {humano(lock_inv)}.", det))
    elif edad is None:
        out.append(c("investigacion", "cerebro", "Investigación nocturna", "desconocido", "Sin informe guardado.", det))
    elif edad <= 2 * 86400:
        out.append(c("investigacion", "cerebro", "Investigación nocturna", "ok", f"Último informe hace {humano(edad)}.", det))
    else:
        out.append(c("investigacion", "cerebro", "Investigación nocturna", "aviso", f"Último informe hace {humano(edad)}.", det,
                     arreglo=None if en_marcha else {"tipo": "comando", "cmd": "/investigacion", "etiqueta": "Lanzar la investigación ahora",
                                                    "confirma": "Dura hasta 90 minutos en segundo plano."}))
    cer = bot.get("cerebro") or {}
    # F1-07 (A3-U-002): desde ADR-001 (30/11/2026) el cerebro solo mide (ESTADO_ACTUAL.md).
    det = ("El cerebro es un modelo que opina sobre cada propuesta; desde el 30/11 solo mide (no abre, no veta ni cambia "
           "tamaños). Sin modelo válido se pierde esa medición, no las entradas.")
    if cer.get("error"):
        out.append(c("cerebro", "cerebro", "Modelo del cerebro", "mal", str(cer["error"])[:160], det))
    elif cer.get("version"):
        out.append(c("cerebro", "cerebro", "Modelo del cerebro", "ok", f"Cargado: {str(cer['version']).replace('cerebro-lab-', '')}.", det))
    else:
        out.append(c("cerebro", "cerebro", "Modelo del cerebro", "aviso", "Sin modelo cargado.", det))
    pre = _json(carpeta, "preregistro_estado.json")
    det = "Las hipótesis prerregistradas se juzgan una sola vez con datos nuevos. Este archivo guarda su veredicto definitivo."
    out.append(c("preregistro", "cerebro", "Hipótesis prerregistradas", "ok" if pre is not None else "pendiente",
                 "Estado guardado." if pre is not None else "Se crea tras el primer laboratorio con datos posteriores al 17/11.", det))
    return out


def _noticias(carpeta, cfg, ahora):
    """F1-04 (A3-U-005): noticias e inteligencia corren en el proceso del panel. Frescura y fuentes que fallan."""
    out = []
    nc = cfg.get("noticias") or {}
    det = ("Las noticias (RSS públicos) se leen en el proceso del panel cada noticias.intervalo_min. Solo informan: "
           "nada del bot las usa para decidir.")
    tit = "Noticias al día"
    if not nc.get("activa", True):
        return [c("noticias", "datos", tit, "ok", "Apagadas a propósito (noticias.activa = false).", det)]
    est = _json(carpeta, os.path.join("registro", "noticias", "estado.json"), None)
    if not isinstance(est, dict) or not est.get("ts"):
        out.append(c("noticias", "datos", tit, "pendiente", "Aún no se ha leído ninguna noticia.", det,
                     pasos=["Las lee el panel unos segundos después de arrancar; si no aparecen, reinicia el panel."]))
    else:
        try:
            intervalo = max(300.0, float(nc.get("intervalo_min") or 5) * 60)
        except (TypeError, ValueError):
            intervalo = 300.0
        edad = ahora - float(est["ts"])
        fuentes = est.get("fuentes") or {}
        malas = sorted((f.get("nombre") or k) for k, f in fuentes.items() if isinstance(f, dict) and f.get("estado") == "error")
        # F3-03 (A3-I-010): una fuente que lleva más de 24 h fallando sin parar es un fallo permanente.
        permanentes = sorted((f.get("nombre") or k) for k, f in fuentes.items()
                             if isinstance(f, dict) and f.get("estado") == "error"
                             and ahora - float(f.get("error_desde_ts") or f.get("ts") or ahora) > 24 * 3600)
        if edad > 3 * intervalo:
            out.append(c("noticias", "datos", tit, "aviso", f"Sin leer desde hace {humano(edad)}.", det,
                         pasos=["El lector de noticias vive en el proceso del panel: reinicia el panel (o abre INICIAR.bat)."]))
        elif permanentes:
            out.append(c("noticias", "datos", tit, "aviso",
                         f"{len(permanentes)} fuente(s) llevan más de 24 h fallando sin parar: {', '.join(permanentes[:5])}"
                         + ("…" if len(permanentes) > 5 else "") + ".", det,
                         pasos=["Mira el error de cada una en Noticias → Fuentes.",
                                "Una fuente que no vuelve se apaga con su id en noticias.fuentes_apagadas (o se retira "
                                "del código con su motivo en noticias.FUENTES_RETIRADAS)."]))
        elif malas:
            out.append(c("noticias", "datos", tit, "aviso",
                         f"{len(malas)} de {len(fuentes)} fuentes fallan: {', '.join(malas[:5])}"
                         + ("…" if len(malas) > 5 else "") + ".", det,
                         pasos=["Mira el error de cada una en Noticias → Fuentes.",
                                "Si una falla siempre, apágala con su id en noticias.fuentes_apagadas."]))
        else:
            out.append(c("noticias", "datos", tit, "ok", f"Leídas hace {humano(edad)}; {len(fuentes)} fuentes sin error.", det))
    ci = nc.get("inteligencia") or {}
    det = ("El centro de inteligencia evalúa sus análisis cada inteligencia.evaluar_cada_min con los precios posteriores. "
           "Solo informa.")
    tit = "Inteligencia de mercado al día"
    if not ci.get("activa", True):
        out.append(c("inteligencia", "datos", tit, "ok", "Apagada a propósito (noticias.inteligencia.activa = false).", det))
        return out
    ev = _json(carpeta, os.path.join("registro", "noticias", "evaluacion.json"), None)
    if not isinstance(ev, dict) or not ev.get("ts"):
        out.append(c("inteligencia", "datos", tit, "pendiente", "Aún sin ninguna evaluación.", det))
        return out
    try:
        cada = float(ci.get("evaluar_cada_min") or 30) * 60
    except (TypeError, ValueError):
        cada = 1800.0
    edad = ahora - float(ev["ts"])
    out.append(c("inteligencia", "datos", tit, "aviso" if edad > 3 * cada else "ok",
                 f"Última evaluación hace {humano(edad)}.", det,
                 pasos=[] if edad <= 3 * cada else ["Corre en el proceso del panel: reinicia el panel (o abre INICIAR.bat)."]))
    return out


def _liga(carpeta, cfg, ahora):
    """F1-04 (A3-U-005): participantes de la liga BLOQUEADAS (fallo de integridad) o CADUCADAS."""
    det = ("La liga de sombras mide cada estrategia por versiones. BLOQUEADA = fallo de integridad, contabilidad o "
           "seguridad; CADUCADA = la versión pasó su fecha y vuelve a sombra tras el enfriamiento.")
    tit = "Liga sin bloqueos ni caducadas"
    if not (cfg.get("liga") or {}).get("activa", True):
        return [c("liga", "cerebro", tit, "ok", "Liga apagada (liga.activa = false).", det)]
    est = _json(carpeta, "liga_estado.json", None)
    if not isinstance(est, dict):
        return [c("liga", "cerebro", tit, "pendiente", "Aún sin evaluar.", det)]
    malas = {"BLOQUEADA": [], "CADUCADA": []}
    for pid, reg in sorted((est.get("participantes") or {}).items()):
        ver = ((reg or {}).get("versiones") or {}).get((reg or {}).get("version_activa") or "") or {}
        if ver.get("estado") in malas:
            malas[ver["estado"]].append(pid)
    if not any(malas.values()):
        ult = est.get("ultima_evaluacion_ts")
        return [c("liga", "cerebro", tit, "ok",
                  f"{len(est.get('participantes') or {})} participantes; última evaluación hace {humano(ahora - ult)}."
                  if ult else f"{len(est.get('participantes') or {})} participantes.", det)]
    partes = [f"{k.lower()}s: {', '.join(v[:4])}" + ("…" if len(v) > 4 else "") for k, v in malas.items() if v]
    return [c("liga", "cerebro", tit, "aviso", "; ".join(partes)[:300], det,
              pasos=["Abre la Liga en el panel: cada participante dice su motivo."])]


# ------------------------------------------------------------------------------------------------ almacén
def _almacen(carpeta, sis, bot, env, ahora, validar_config):
    out = []
    disco = sis.get("disco") or {}
    try:
        libre = shutil.disk_usage(carpeta).free / 1e9
    except OSError:
        libre = disco.get("libre_gb")
    det = "El bot guarda velas, el libro de órdenes y registros. Con el disco lleno dejaría de guardar y podría fallar."
    if libre is None:
        out.append(c("disco", "almacen", "Espacio en disco", "desconocido", "No se pudo medir.", det))
    else:
        out.append(c("disco", "almacen", "Espacio en disco", "ok" if libre >= 10 else "aviso" if libre >= 3 else "mal",
                     f"{libre:.0f} GB libres.", det,
                     pasos=[] if libre >= 10 else ["Libera espacio en el disco (no borres datos_mercado ni datos_archivo)."]))
    inc = sis.get("incidentes_activos")
    det = "Los incidentes son fallos técnicos que el bot ha detectado y registra. «Reconocer» no los arregla: solo dice que los has visto."
    out.append(c("incidentes", "almacen", "Incidentes técnicos", "ok" if inc == 0 else "desconocido" if inc is None else "aviso",
                 "Ninguno activo." if inc == 0 else "Sin datos." if inc is None else f"{inc} activo(s).", det,
                 pasos=[] if inc in (0, None) else ["Abre la pestaña «Incidentes» para verlos y reconocerlos."]))
    if validar_config is not None:
        ok, msg = validar_config()
        out.append(c("config", "almacen", "Configuración válida", "ok" if ok else "mal", msg[:200],
                     "config.json se valida con las mismas reglas que al arrancar. Si no es válida, el bot se niega a reiniciar.",
                     pasos=[] if ok else ["Restaura la configuración anterior en Configuración → Historial y restaurar."]))
    tg = {"TELEGRAM_TOKEN", "TELEGRAM_CHAT_ID"} <= env
    out.append(c("telegram", "almacen", "Avisos por Telegram", "ok" if tg else "pendiente",
                 "Configurado." if tg else "Sin configurar: no recibes avisos en el móvil.",
                 "Con Telegram el bot te avisa de stops, errores y cierres, y puedes pausarlo desde el móvil.",
                 pasos=[] if tg else ["En Telegram, habla con @BotFather → /newbot y copia el token.",
                                      "Escribe algo a tu bot y ejecuta «python notificaciones.py» para ver tu chat_id.",
                                      "Pon TELEGRAM_TOKEN y TELEGRAM_CHAT_ID en el archivo .env (lo haces tú; nunca me los pases).",
                                      "Después usa «Reiniciar el bot de forma ordenada»."]))
    cfg = _json(carpeta, "config.json", {}).get("panel", {})
    clave = "PANEL_PASSWORD" in env
    sin_clave = bool(cfg.get("tunel_sin_clave")) and not clave
    out.append(c("panel_clave", "almacen", "Contraseña del panel", "ok" if clave else "aviso" if sin_clave else "pendiente",
                 "Puesta." if clave else "El túnel entra SIN contraseña (solo lectura)." if sin_clave else "Sin contraseña (solo se usa en este equipo).",
                 "La contraseña protege el panel si lo abres desde fuera. Sin ella, el acceso remoto es solo de lectura.",
                 pasos=[] if clave else ["Pon PANEL_PASSWORD en .env (lo haces tú) y quita «tunel_sin_clave» de config.json."]))
    ap = (bot.get("modo") == "real")
    out.append(c("modo", "almacen", "Modo de funcionamiento", "aviso" if ap else "ok",
                 "REAL: dinero real." if ap else f"{(bot.get('modo') or '?').capitalize()}: dinero ficticio.",
                 "El panel nunca cambia el modo. Pasar a real exige promocion.py y tu aprobación expresa."))
    return out


def revisar(carpeta=AQUI, ahora=None, validar_config=None, extras=None):
    """Revisión completa. validar_config: función sin argumentos -> (ok, mensaje), o None para omitirla.
    extras: comprobaciones adicionales que aporta quien llama (p. ej. el panel, que conoce el registro contable)."""
    ahora = time.time() if ahora is None else ahora
    sis = _json(carpeta, "estado_sistema.json", {}) or {}
    bot = _json(carpeta, "panel_datos.json", {}) or {}
    env = _env_con_valor(carpeta)
    cfg = _config(carpeta)
    checks = (_motor(sis, ahora) + _agresiva(carpeta, ahora) + _tmi(carpeta, ahora) + _carry(bot, cfg, ahora)
              + _datos(sis, bot, ahora) + _noticias(carpeta, cfg, ahora) + _proteccion(sis, bot, ahora)
              + _cerebro(carpeta, bot, ahora) + _liga(carpeta, cfg, ahora)
              + _almacen(carpeta, sis, bot, env, ahora, validar_config) + list(extras or []))
    cuenta = {k: sum(1 for x in checks if x["estado"] == k) for k in ORDEN}
    peor = min(checks, key=lambda x: ORDEN[x["estado"]])["estado"] if checks else "desconocido"
    # El estado global ignora lo «pendiente» (cosas tuyas por hacer): no es un fallo.
    global_ = "ok" if peor in ("ok", "pendiente") else peor
    trabajos = sorted((x for x in checks if x["estado"] in ("mal", "aviso", "desconocido")), key=lambda x: ORDEN[x["estado"]])
    return {"ts": ahora, "estado": global_, "cuenta": cuenta, "total": len(checks),
            "grupos": [{"id": g, "titulo": t, "texto": tx, "checks": [x for x in checks if x["grupo"] == g]} for g, t, tx in GRUPOS],
            "trabajos": [x["id"] for x in trabajos], "pendientes": [x["id"] for x in checks if x["estado"] == "pendiente"]}
