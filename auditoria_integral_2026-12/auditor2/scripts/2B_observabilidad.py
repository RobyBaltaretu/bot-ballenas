"""Auditoría 2B: avisos y observabilidad (Telegram, Alertador, máscara de secretos). Sin red: requests.post se sustituye.

Uso: nice python 2B_observabilidad.py <copia_del_repo>
Los tokens de esta prueba son INVENTADOS (no son de nadie).
"""
import io
import json
import logging
import os
import sys
import time

REPO = os.path.abspath(sys.argv[1])
sys.path.insert(0, REPO)
os.chdir(REPO)
import notificaciones  # noqa: E402
import alertas  # noqa: E402
import observabilidad  # noqa: E402

res = []


def anota(nombre, estado, detalle=""):
    res.append({"prueba": nombre, "estado": estado, "detalle": detalle})
    print(f"[{estado}] {nombre}" + (f" :: {detalle}" if detalle else ""))


class Resp:
    def __init__(self, cuerpo, codigo):
        self.cuerpo, self.status_code = cuerpo, codigo

    def json(self):
        return self.cuerpo


llamadas = []


def post_falso(url, json=None, timeout=None):  # noqa: A002
    llamadas.append(url.rsplit("/", 1)[-1])
    return Resp({"ok": False, "error_code": 401, "description": "Unauthorized"}, 401)


notificaciones.requests.post = post_falso
buf = io.StringIO()
log = logging.getLogger("auditoria.tg")
log.setLevel(logging.DEBUG)
log.addHandler(logging.StreamHandler(buf))
TOKEN_FALSO = "123456789:" + "A" * 35       # inventado
tg = notificaciones.Telegram(TOKEN_FALSO, "42", log)
tg.enviar("prueba de aviso", "aviso")
time.sleep(1.5)
anota("Telegram responde 401 ok:false: ¿queda algún rastro (log, contador, estado)?",
      "HALLAZGO" if not buf.getvalue().strip() else "OK",
      f"llamadas={llamadas}; log='{buf.getvalue().strip()[:80]}'; activo={tg.activo}")

# comandos(): con ok:false no hay 'result' -> lista vacía sin aviso
cmds = tg.comandos()
anota("getUpdates con ok:false devuelve [] sin aviso", "INFO", f"comandos={cmds}; log='{buf.getvalue().strip()[:60]}'")

# ---------------------------------------------------------------- Alertador con Telegram sin configurar
enviados = []
tg_inactivo = notificaciones.Telegram(None, None)
bot_log = io.StringIO()
lsis = logging.getLogger("auditoria.sistema")
lsis.addHandler(logging.StreamHandler(bot_log))


def sumidero(texto, gravedad):          # copia literal de bot._alertador (bot.py:694-699)
    tg_ = tg_inactivo
    if tg_ is not None:
        tg_.enviar(texto, "error" if gravedad == "grave" else "aviso" if gravedad == "aviso" else "info")
    else:
        lsis.warning("%s", texto)


al = alertas.Alertador(sumidero)
al.emitir("parada_experimental", "", "motivo de prueba")
anota("Alertador con Telegram sin configurar: ¿la alerta llega a algún sitio?",
      "HALLAZGO" if not bot_log.getvalue().strip() else "OK",
      f"tg.activo={tg_inactivo.activo}; log='{bot_log.getvalue().strip()[:60]}'; cola={tg_inactivo.cola.qsize()}")
catalogo = sorted(getattr(alertas, "CATALOGO", {}).keys())
anota("tipos del catálogo de alertas", "INFO", str(catalogo))

# ---------------------------------------------------------------- máscara de secretos
casos = {
    "token telegram en URL de excepción": f"HTTPSConnectionPool(host='api.telegram.org', port=443): Max retries exceeded with url: /bot{TOKEN_FALSO}/sendMessage",
    "clave privada 0x64": "clave 0x" + "ab" * 32,
    "Authorization Bearer": "Authorization: Bearer abcdefghijklmnopqrstuvwxyz0123456789",
    "GROQ gsk_": "error con gsk_" + "Z" * 48,
    "PANEL_PASSWORD=": "PANEL_PASSWORD=supersecreta123",
    "basic auth en URL": "https://usuario:contrasena123@example.com/x",
    "hc-ping": "https://hc-ping.com/12345678-1234-1234-1234-123456789abc",
}
for nombre, texto in casos.items():
    salida = observabilidad.ocultar_secretos(texto)
    filtrado = salida != texto
    anota(f"ocultar_secretos: {nombre}", "OK" if filtrado else "HALLAZGO", salida[:110])

print("RESUMEN", json.dumps({k: sum(1 for r in res if r["estado"] == k) for k in ("OK", "HALLAZGO", "INFO")}))
