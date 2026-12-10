"""Auditoría 2B: pruebas de seguridad contra una COPIA LOCAL del panel (127.0.0.1, puerto propio).

NUNCA contra el panel en vivo. Uso:
    python 2B_seguridad_panel.py <puerto> [con_clave]      (con_clave: el panel se arrancó con PANEL_PASSWORD de prueba)

El token del panel se extrae de la página y NO se imprime (solo su longitud). La contraseña de prueba es inventada.
"""
import base64
import http.client
import json
import re
import socket
import sys
import time

PUERTO = int(sys.argv[1])
CON_CLAVE = len(sys.argv) > 2 and sys.argv[2] == "con_clave"
CLAVE_PRUEBA = "clave-de-prueba-auditoria"          # inventada; solo vale para la copia local
res = []


def anota(nombre, estado, detalle=""):
    res.append({"prueba": nombre, "estado": estado, "detalle": detalle})
    print(f"[{estado}] {nombre}" + (f" :: {detalle}" if detalle else ""))


def pedir(metodo, ruta, cabeceras=None, cuerpo=None, host=None, auth=True):
    c = http.client.HTTPConnection("127.0.0.1", PUERTO, timeout=15)
    c.putrequest(metodo, ruta, skip_host=True, skip_accept_encoding=True)
    cab = {"Host": host or f"127.0.0.1:{PUERTO}"}
    if CON_CLAVE and auth:
        cab["Authorization"] = "Basic " + base64.b64encode(f"x:{CLAVE_PRUEBA}".encode()).decode()
    cab.update(cabeceras or {})
    datos = cuerpo.encode() if isinstance(cuerpo, str) else cuerpo
    if datos is not None:
        cab["Content-Length"] = str(len(datos))
    for k, v in cab.items():
        c.putheader(k, v)
    c.endheaders(datos)
    r = c.getresponse()
    body = r.read()
    hdrs = {k.lower(): v for k, v in r.getheaders()}
    c.close()
    return r.status, hdrs, body


def token_de(html):
    m = re.search(rb'name="panel-token" content="([A-Za-z0-9_\-]{20,})"', html) or re.search(rb'"token"\s*:\s*"([A-Za-z0-9_\-]{20,})"', html)
    if m:
        return m.group(1).decode()
    m = re.search(rb'([A-Za-z0-9_\-]{32})', html)
    return m.group(1).decode() if m else None


# ---------------------------------------------------------------- 0. base
st, h, body = pedir("GET", "/")
tok = token_de(body)
anota("GET / local", "INFO", f"HTTP {st}; token en la página: {'sí' if tok else 'no'} (longitud {len(tok) if tok else 0})")
cab_seg = {k: h.get(k) for k in ("content-security-policy", "x-frame-options", "x-content-type-options", "referrer-policy",
                                 "strict-transport-security", "cache-control", "permissions-policy",
                                 "cross-origin-opener-policy", "cross-origin-resource-policy")}
anota("cabeceras de seguridad en /", "INFO", json.dumps({k: (v[:60] if v else None) for k, v in cab_seg.items()}))
st2, h2, _ = pedir("GET", "/api/datos")
anota("cabeceras en /api/datos", "INFO", json.dumps({k: h2.get(k) for k in ("cache-control", "x-content-type-options",
                                                                          "access-control-allow-origin", "content-type")}))

# ---------------------------------------------------------------- 1. DNS rebinding (Host ajeno)
HOST_MALO = f"atacante.example:{PUERTO}"
st, h, body = pedir("GET", "/", host=HOST_MALO)
tok_malo = token_de(body) if st == 200 else None
anota("Host ajeno: GET / (página con token)", "HALLAZGO" if st == 200 and tok_malo else "OK",
      f"HTTP {st}; token obtenido con Host ajeno: {'sí' if tok_malo else 'no'}")
st, h, body = pedir("GET", "/api/datos", host=HOST_MALO)
anota("Host ajeno: GET /api/datos (lectura de datos)", "HALLAZGO" if st == 200 else "OK", f"HTTP {st}, {len(body)} bytes")
if tok_malo:
    # previsualización de config (no guarda nada) con Origin = Host ajeno, como haría el navegador tras el rebinding
    cuerpo = json.dumps({"cambios": {"riesgo.riesgo_por_operacion_pct": 1.5}})
    st, h, body = pedir("POST", "/api/config", host=HOST_MALO, cuerpo=cuerpo, cabeceras={
        "Origin": f"http://{HOST_MALO}", "X-Panel-Token": tok_malo, "Content-Type": "application/json",
        "Sec-Fetch-Site": "same-origin"})
    anota("Host ajeno: POST /api/config (solo previsualizar) con token y Origin del atacante",
          "HALLAZGO" if st == 200 else "OK", f"HTTP {st}: {body[:140].decode('utf-8', 'replace')}")
    # comando /pausa (en la copia no hay bot: solo se escribe comandos_panel.json de la copia)
    st, h, body = pedir("POST", "/api/comando", host=HOST_MALO, cuerpo=json.dumps({"cmd": "/pausa"}), cabeceras={
        "Origin": f"http://{HOST_MALO}", "X-Panel-Token": tok_malo, "Content-Type": "application/json"})
    anota("Host ajeno: POST /api/comando /pausa con token y Origin del atacante", "HALLAZGO" if st in (200, 202) else "OK",
          f"HTTP {st}: {body[:120].decode('utf-8', 'replace')}")

# ---------------------------------------------------------------- 2. CSRF con el Host correcto
base = {"Content-Type": "application/json"}
cuerpo = json.dumps({"cmd": "/pausa"})
st, _, b = pedir("POST", "/api/comando", cuerpo=cuerpo, cabeceras=dict(base))
anota("POST sin token", "OK" if st == 403 else "FALLO", f"HTTP {st}")
st, _, b = pedir("POST", "/api/comando", cuerpo=cuerpo, cabeceras=dict(base, **{"X-Panel-Token": "x" * 32}))
anota("POST con token falso", "OK" if st == 403 else "FALLO", f"HTTP {st}")
if tok:
    st, _, b = pedir("POST", "/api/comando", cuerpo=cuerpo, cabeceras=dict(base, **{"X-Panel-Token": tok, "Origin": "http://evil.example"}))
    anota("POST con token y Origin ajeno", "OK" if st == 403 else "FALLO", f"HTTP {st}")
    st, _, b = pedir("POST", "/api/comando", cuerpo=cuerpo, cabeceras=dict(base, **{"X-Panel-Token": tok, "Sec-Fetch-Site": "cross-site"}))
    anota("POST con token, sin Origin y Sec-Fetch-Site cross-site", "OK" if st == 403 else "FALLO", f"HTTP {st}")
    st, _, b = pedir("POST", "/api/comando", cuerpo=cuerpo, cabeceras={"X-Panel-Token": tok, "Content-Type": "text/plain"})
    anota("POST con token y Content-Type text/plain", "OK" if st == 415 else "FALLO", f"HTTP {st}")
    st, _, b = pedir("POST", "/api/comando", cuerpo="x" * 5000, cabeceras=dict(base, **{"X-Panel-Token": tok}))
    anota("POST con cuerpo > 4096", "OK" if st == 413 else "FALLO", f"HTTP {st}")
    st, _, b = pedir("POST", "/api/comando", cuerpo=json.dumps({"cmd": "/cerrartodo"}), cabeceras=dict(base, **{"X-Panel-Token": tok}))
    anota("POST comando fuera de la lista (/cerrartodo)", "OK" if st >= 400 else "FALLO", f"HTTP {st}: {b[:80].decode('utf-8','replace')}")

# ---------------------------------------------------------------- 3. túnel (cabeceras de Cloudflare)
tunel = {"Cf-Connecting-Ip": "203.0.113.7", "X-Forwarded-For": "203.0.113.7"}
st, _, b = pedir("GET", "/api/datos", cabeceras=tunel, auth=False)
anota("túnel sin credenciales: GET /api/datos", "INFO" if not CON_CLAVE else ("OK" if st == 401 else "FALLO"),
      f"HTTP {st} ({'tunel_sin_clave en vigor' if st == 200 else 'pide clave'})")
st, _, b = pedir("GET", "/", cabeceras=tunel, auth=False)
tok_tunel = token_de(b) if st == 200 else None
anota("túnel sin credenciales: la página entrega el token", "INFO", f"HTTP {st}; token: {'sí' if tok_tunel else 'no'}")
if tok_tunel:
    st, _, b = pedir("POST", "/api/comando", cuerpo=cuerpo, cabeceras=dict(base, **tunel, **{"X-Panel-Token": tok_tunel,
                                                                                           "Origin": f"http://127.0.0.1:{PUERTO}"}), auth=False)
    anota("túnel: POST /api/comando con el token público", "OK" if st == 403 else "FALLO", f"HTTP {st}: {b[:90].decode('utf-8','replace')}")
    st, _, b = pedir("POST", "/api/incidente", cuerpo=json.dumps({"id": "x"}), cabeceras=dict(base, **tunel, **{"X-Panel-Token": tok_tunel,
                                                                                           "Origin": f"http://127.0.0.1:{PUERTO}"}), auth=False)
    anota("túnel: POST /api/incidente con el token público", "OK" if st == 403 else "FALLO", f"HTTP {st}")
# cabeceras de túnel vacías: ¿se cuelan como locales?
st, _, b = pedir("GET", "/", cabeceras={"Cf-Connecting-Ip": ""}, auth=False)
anota("Cf-Connecting-Ip vacía cuenta como local", "INFO", f"HTTP {st}")

# ---------------------------------------------------------------- 4. recorridos de ruta y parámetros
for ruta in ("/assets/../config.json", "/assets/%2e%2e/config.json", "/assets/..%2f..%2fconfig.json",
             "/assets/js/../../../config.json", "/assets/v-1/../../.env.example", "/assets//etc/passwd",
             "/assets/v-x/%2e%2e%2f%2e%2e%2fpanel.py", "/api/velas?moneda=../../etc/passwd", "/api/velas?moneda=BTC%00",
             "/api/operacion?id=../../config", "/api/estrategia?clave=../../config", "/api/caso?id=%2e%2e%2fconfig"):
    st, h, b = pedir("GET", ruta)
    fuga = b"\"modo\"" in b or b"root:" in b or b"import " in b or b"PANEL_PASSWORD" in b
    anota(f"ruta {ruta}", "HALLAZGO" if fuga else "OK", f"HTTP {st}, {len(b)} bytes")

# ---------------------------------------------------------------- 5. métodos y CORS
for metodo in ("OPTIONS", "PUT", "DELETE", "TRACE"):
    st, h, b = pedir(metodo, "/api/comando", cabeceras={"Origin": "http://evil.example", "Access-Control-Request-Method": "POST"})
    anota(f"{metodo} /api/comando", "OK" if st in (405, 501) and "access-control-allow-origin" not in h else "REVISAR",
          f"HTTP {st}; ACAO={h.get('access-control-allow-origin')}")
st, h, b = pedir("GET", "/api/datos", cabeceras={"Origin": "http://evil.example"})
anota("GET /api/datos con Origin ajeno: sin Access-Control-Allow-Origin", "OK" if "access-control-allow-origin" not in h else "FALLO",
      f"ACAO={h.get('access-control-allow-origin')}")

# ---------------------------------------------------------------- 6. secretos en las respuestas de la API
PATRONES = {"clave_0x64": rb"0x[0-9a-fA-F]{64}", "token_telegram": rb"\d{6,12}:[A-Za-z0-9_-]{30,}", "groq": rb"gsk_[A-Za-z0-9]{20,}",
            "nombre_var": rb"(PANEL_PASSWORD|GROQ_API_KEY|HL_API_WALLET_KEY|TELEGRAM_TOKEN)\W{1,3}[=:]\W{0,3}[^\s\"',}]{4,}",
            "direccion_0x40": rb"0x[0-9a-fA-F]{40}(?![0-9a-fA-F])"}
RUTAS = ["/api/datos", "/api/diagnostico", "/api/observabilidad", "/api/taller", "/api/config", "/api/config/historial",
         "/api/feed", "/api/feed/tipos", "/api/laboratorio", "/api/liga", "/api/carry", "/api/agresiva", "/api/objetivo",
         "/api/operaciones", "/api/vias", "/api/piloto", "/api/proceso", "/api/ampliaciones", "/api/glosario",
         "/api/noticias", "/api/inteligencia", "/api/resultado?id=x", "/api/velas?moneda=BTC", "/api/datos?formato=csv"]
for ruta in RUTAS:
    try:
        st, h, b = pedir("GET", ruta)
    except Exception as e:  # noqa: BLE001
        anota(f"secretos en {ruta}", "ERROR", f"{type(e).__name__}: {e}")
        continue
    hallados = {k: len(re.findall(p, b)) for k, p in PATRONES.items() if re.search(p, b)}
    estado = "HALLAZGO" if {k for k in hallados if k != "direccion_0x40"} else ("REVISAR" if hallados else "OK")
    anota(f"secretos en {ruta}", estado, f"HTTP {st}, {len(b)} bytes, coincidencias {hallados}")

# ---------------------------------------------------------------- 7. conexiones colgadas (sin timeout)
s = socket.create_connection(("127.0.0.1", PUERTO), timeout=5)
s.sendall(b"GET / HTTP/1.1\r\nHost: 127.0.0.1\r\n")      # petición a medias
time.sleep(8)
try:
    s.settimeout(1)
    dato = s.recv(10)
    abierta = dato != b""
except socket.timeout:
    abierta = True
except OSError:
    abierta = False
s.close()
anota("petición a medias: ¿el servidor la corta en 8 s?", "HALLAZGO" if abierta else "OK",
      "sigue abierta (cada conexión colgada retiene un hilo; sin timeout)" if abierta else "cerrada")

# ---------------------------------------------------------------- 8. fuerza bruta (solo con clave)
if CON_CLAVE:
    for i in range(11):
        st, _, _ = pedir("GET", "/api/datos", cabeceras=dict(tunel, Authorization="Basic " + base64.b64encode(b"x:mala").decode()), auth=False)
    anota("11 intentos fallidos por el túnel", "INFO", f"último HTTP {st}")
    st, _, _ = pedir("GET", "/api/datos", cabeceras=tunel)
    anota("tras los fallos: clave BUENA por el túnel desde OTRA IP de cliente", "HALLAZGO" if st == 429 or st == 401 else "OK", f"HTTP {st}")
    st, _, _ = pedir("GET", "/api/datos")
    anota("tras los fallos: clave BUENA desde este equipo (local)", "HALLAZGO" if st in (401, 429) else "OK", f"HTTP {st}")

resumen = {k: sum(1 for r in res if r["estado"] == k) for k in ("OK", "FALLO", "HALLAZGO", "REVISAR", "INFO", "ERROR")}
print("RESUMEN", json.dumps(resumen))
