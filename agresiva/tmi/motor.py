"""The Mathematical Indicator (tmi_15m) en su PROPIO proceso, SIMULADO (17/12/2026, simplificación pedida por Roberto:
las tres cuentas operan a la vez y separadas, y un fallo o una pausa de una no para a las otras).

Hasta el 17/12 lo llamaba agresiva/motor.py al final de cada pasada: si la agresiva estaba apagada o se caía, el TMI se
paraba con ella. Ahora corre aparte (`python -m agresiva.tmi.motor`) con su bloqueo `tmi.lock`, lee el mercado él mismo
(solo /info público, la misma lista blanca de la agresiva) y lo relanza su vigilante (despliegue/vigilar_tmi.ps1; en VPS,
bot-ballenas-tmi.service). Cuenta, registros y estado siguen siendo los suyos (agresiva/tmi/vivo.MotorTMI):
papel_tmi.json, tmi_estado.json, registro/tmi.jsonl y registro/tmi_analista.jsonl.

Solo depende de dos cosas: `agresiva_config.json → "tmi"` (activo y ajustes de la cuenta) y que config.json esté en modo
simulado. Que la agresiva esté apagada, pausada o caída NO lo para. No envía órdenes, no firma y no usa claves.
"""

import os
import sys
import time

import requests

from agresiva import logica
from agresiva.motor import PAUSA_PETICION_S, TTL_UNIVERSO_S, _info, _leer_json, leer_mercado, universo_por_volumen
from agresiva.tmi.vivo import MotorTMI

AQUI = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
INTERVALO_S = 60


class ProcesoTMI:
    """Una pasada = leer el mercado (una consulta), refrescar el universo cada 6 h y dar la pasada del indicador."""

    def __init__(self, raiz=AQUI, post=requests.post, reloj=time.time, esperar=time.sleep):
        self.raiz, self.post, self.reloj, self.esperar = raiz, post, reloj, esperar
        self.tmi = MotorTMI(raiz, info=lambda carga: _info(carga, self.post), esperar=esperar, reloj=reloj)
        self.universo, self.universo_ts = [], 0.0

    def _ajustes(self):
        """Universo y pausa entre consultas: los mismos de la agresiva (agresiva_config.json), para que el indicador mire
        las mismas monedas que antes. Su activo/inactivo NO cuenta aquí: el TMI tiene el suyo (tmi.activo)."""
        propia = _leer_json(os.path.join(self.raiz, "agresiva_config.json"), {}) or {}
        pausa = float(propia.pop("pausa_peticion_s", PAUSA_PETICION_S))
        for k in ("intervalo_s", "activo", "tmi"):
            propia.pop(k, None)
        return logica.cfg(**propia), pausa

    def pasada(self):
        ahora = self.reloj()
        c, pausa = self._ajustes()
        self.tmi.recargar_config()
        if not self.tmi.cv["activo"]:            # sin leer el mercado: apagado no consulta nada
            return self.tmi.pasada(ahora, {}, {}, [])
        if (_leer_json(os.path.join(self.raiz, "config.json"), {}) or {}).get("modo") != "simulado":
            return self.tmi.parado(ahora, "el bot no está en modo simulado: el indicador solo opera en PAPER")
        mercado = leer_mercado(self.post)
        if not self.universo or ahora - self.universo_ts > TTL_UNIVERSO_S:
            self.universo = universo_por_volumen(mercado, c)
            self.universo_ts = ahora
        marcas = {k: v["marca"] for k, v in mercado.items()}
        return self.tmi.pasada(self.reloj(), mercado, marcas, self.universo, None, pausa)


def bucle(raiz=AQUI):
    from instancia import InstanciaDuplicada, _Bloqueo
    bloqueo = _Bloqueo(os.path.join(raiz, "tmi.lock"))
    try:
        bloqueo.tomar()
    except InstanciaDuplicada:
        print("Ya hay un proceso del Mathematical Indicator en marcha.")
        return 1
    proceso = ProcesoTMI(raiz)
    print("The Mathematical Indicator SIMULADO en marcha (dinero ficticio, solo lectura de la API pública). Ctrl+C para "
          "parar.")
    while True:
        try:
            r = proceso.pasada() or {}
            print(time.strftime("%H:%M:%S"), r.get("estado"), flush=True)
        except KeyboardInterrupt:
            return 0
        except Exception as e:                                   # un fallo de red o de datos no debe parar el proceso
            proceso.tmi._alerta(f"fallo en la pasada: {type(e).__name__}: {e}")
            print("fallo en la pasada:", type(e).__name__, e, flush=True)
        try:
            time.sleep(max(5, INTERVALO_S - (time.time() % INTERVALO_S) + 2))     # justo tras cada minuto
        except KeyboardInterrupt:
            return 0


if __name__ == "__main__":
    sys.exit(bucle())
