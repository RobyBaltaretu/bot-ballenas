"""
Detalles para que el bot funcione igual en Windows, macOS y Linux.
"""

import json
import os
import subprocess
import sys
import time

ESPERA_MAX_REEMPLAZO = 0.5        # s entre intentos (empieza en 0,05 y se dobla hasta aquí)


def reemplazar(origen, destino, intentos=25, dormir=time.sleep):
    """os.replace con reintentos: en Windows falla («[WinError 5] Acceso denegado») si otro proceso (el panel, el
    antivirus, una copia de seguridad) tiene el archivo abierto en ese mismo instante. Antes esperaba 20 × 0,1 s = 2 s
    y un archivo grande (aprendizaje.json) leído por varias vistas del panel a la vez podía superar eso (05/12/2026):
    ahora espera cada vez más (0,05 → 0,5 s), unos 10 s en total, antes de rendirse."""
    espera = 0.05
    for i in range(intentos):
        try:
            os.replace(origen, destino)
            return
        except PermissionError:
            if i == intentos - 1:
                raise
            dormir(espera)
            espera = min(ESPERA_MAX_REEMPLAZO, espera * 2)


def leer_json(ruta):
    """Lee un JSON soltando el archivo ANTES de interpretarlo. Con json.load(fh) el archivo sigue abierto mientras se
    interpreta (en uno de varios MB, más de un segundo) y en Windows eso impide que el bot lo reemplace (reemplazar).
    Lanza OSError o ValueError como json.load."""
    with open(ruta, "rb") as fh:
        datos = fh.read()
    return json.loads(datos.decode("utf-8-sig"))


def consola_utf8():
    """Evita errores al mostrar acentos, emojis o símbolos en la consola de Windows."""
    for flujo in (sys.stdout, sys.stderr):
        try:
            flujo.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def consola_sin_seleccion(log=None):
    """Desactiva la «edición rápida» de la consola de Windows. Con ella, un clic en la ventana la pone en modo
    «Seleccionar»: toda escritura en la consola se bloquea y el bot entero se queda parado sin dar ningún error."""
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        k32 = ctypes.windll.kernel32
        k32.GetStdHandle.restype = ctypes.c_void_p
        entrada = k32.GetStdHandle(-10)
        modo = ctypes.c_uint32()
        if not k32.GetConsoleMode(ctypes.c_void_p(entrada), ctypes.byref(modo)):
            return False               # sin consola (servicio, pythonw, entrada redirigida): nada que proteger
        nuevo = (modo.value & ~0x0040) | 0x0080      # sin ENABLE_QUICK_EDIT_MODE, con ENABLE_EXTENDED_FLAGS
        return bool(k32.SetConsoleMode(ctypes.c_void_p(entrada), nuevo))
    except Exception as e:  # noqa: BLE001
        if log:
            log.debug("No pude ajustar la consola: %s", e)
        return False


def evitar_suspension(log=None):
    """Impide que el ordenador se duerma por inactividad mientras el bot está en marcha.
    No evita que se duerma si cierras la tapa del portátil o se queda sin batería."""
    try:
        if sys.platform == "win32":
            import ctypes
            ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001
            ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)
        elif sys.platform == "darwin":
            subprocess.Popen(["caffeinate", "-is", "-w", str(os.getpid())])
        else:
            return
        if log:
            log.info("El ordenador no se dormirá mientras el bot esté en marcha.")
    except Exception as e:  # noqa: BLE001
        if log:
            log.warning("No pude evitar que el ordenador se duerma (%s).", e)


def num_es(v, dec=2, signo=False, miles=True):
    """F5-01 (A3-U-021): número en formato español para los textos que el servidor manda ya escritos al panel (coma
    decimal, punto de miles y «−» como el panel: formato.js). Así «+36.98 USD» pasa a «+36,98 $» en todos los textos.
    None -> «—» (un dato ausente nunca es 0)."""
    if v is None:
        return "—"
    try:
        x = float(v)
    except (TypeError, ValueError):
        return str(v)
    if x != x or x in (float("inf"), float("-inf")):
        return "—"
    x = round(x, dec)
    if x == 0:
        x = 0.0                                   # nunca «−0,00»
    cuerpo = f"{abs(x):,.{dec}f}" if miles else f"{abs(x):.{dec}f}"
    cuerpo = cuerpo.replace(",", "\x00").replace(".", ",").replace("\x00", ".")
    if miles and abs(x) < 10000 and "." in cuerpo:  # como Intl es-ES: sin separador de miles por debajo de 10 000
        cuerpo = cuerpo.replace(".", "", 1) if cuerpo.count(".") == 1 else cuerpo
    s = "+" if signo and x > 0 else ""
    return f"{'−' if x < 0 else s}{cuerpo}"
