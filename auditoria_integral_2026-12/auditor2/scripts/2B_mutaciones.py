"""Auditoría 2B: mutaciones complementarias a tests/mutaciones.py (barreras de seguridad del panel, promoción, carry...).

SOLO en una copia privada. Uso:  nice python 2B_mutaciones.py <copia_del_repo> <python_del_venv>
Cada mutación cambia UNA línea, ejecuta las pruebas que importan ese módulo y restaura el archivo pase lo que pase.
'detectada' = alguna prueba falla; 'sobrevive' = nada falla (falta una prueba).
"""
import glob
import hashlib
import os
import re
import shutil
import subprocess
import sys
import time

REPO, PY = os.path.abspath(sys.argv[1]), sys.argv[2]

M = [
    ("panel: es_local ignora las cabeceras de túnel", "panel.py",
     'return ip in ("127.0.0.1", "::1") and not por_tunel', 'return ip in ("127.0.0.1", "::1")', "panel"),
    ("panel: Origin siempre válido", "panel.py",
     'return origen in (f"http://{host}", f"https://{host}")', 'return True', "panel"),
    ("panel: sin Origin y Sec-Fetch-Site cross-site aceptado", "panel.py",
     'return self.headers.get("Sec-Fetch-Site") in (None, "same-origin")', 'return True', "panel"),
    ("panel: POST sin comprobar el token", "panel.py",
     'if not hmac.compare_digest(self.headers.get("X-Panel-Token", ""), self.token):', 'if False:', "panel"),
    ("panel: cualquier contraseña Basic vale", "panel.py",
     'if hmac.compare_digest(pw.encode(), self.clave.encode()):', 'if True:', "panel"),
    ("panel: sin freno de fuerza bruta", "panel.py", 'if len(fallos) >= 10:', 'if False:', "panel"),
    ("panel: túnel sin clave también con contraseña", "panel.py",
     'if self.es_local() or self.tunel_sin_clave:', 'if True:', "panel"),
    ("estados: autorizada_real basta con ser verdadero", "estados_estrategia.py",
     'return PILOTO_REAL if autorizada_real is True else SOMBRA', 'return PILOTO_REAL if autorizada_real else SOMBRA',
     "estados_estrategia"),
    ("estados: transición manual a real sin aprobación", "estados_estrategia.py",
     'if destino in CON_APROBACION and aprobacion_humana is not True:', 'if False:', "estados_estrategia"),
    ("promoción: registro corrupto autoriza", "promocion.py",
     'return not self.corrupto and huella_bien_formada(huella_actual) and \\', 'return huella_bien_formada(huella_actual) and \\',
     "promocion"),
    ("promoción: real_habilitado sin apta_revision", "promocion.py",
     'if etapa == "real_habilitado" and actual != "apta_revision":', 'if False:', "promocion"),
    ("promoción: el carry puede autorizarse para real", "promocion.py",
     'if clave == "carry":            # nunca: no hay código de órdenes reales para el carry', 'if False:', "promocion"),
    ("config_panel: rutas prohibidas aceptadas (primer filtro)", "config_panel.py",
     'if not isinstance(ruta, str) or ruta.split(".")[0] in PROHIBIDOS or ruta not in permitidos:',
     'if not isinstance(ruta, str) or ruta not in permitidos:', "config_panel"),
    ("config_panel: sin defensa extra de prohibidos", "config_panel.py",
     'if cfg.get(k) != nuevo.get(k):', 'if False:', "config_panel"),
    ("config_panel: restaurar no comprueba prohibidos", "config_panel.py",
     'if actual.get(k) != copia.get(k):', 'if False:', "config_panel"),
    ("telegram: comandos de cualquier chat", "notificaciones.py",
     'if str(msg.get("chat", {}).get("id")) != self.chat_id:', 'if False:', "notificaciones"),
    ("carry: corre fuera de simulado", "carry/motor.py",
     'return (_leer_json(os.path.join(self.raiz, "config.json"), {}) or {}).get("modo") == "simulado"', 'return True',
     "carry"),
    ("agresiva: corre fuera de simulado", "agresiva/motor.py",
     'return (_leer_json(os.path.join(self.raiz, "config.json"), {}) or {}).get("modo") == "simulado"', 'return True',
     "agresiva"),
    ("cerrojo: el investigador recibe credenciales", "cerrojo_real.py",
     'return {k: v for k, v in dict(entorno).items() if not es_credencial(k)}', 'return dict(entorno)', "cerrojo_real"),
    ("observabilidad: tokens de Telegram sin ocultar", "observabilidad.py",
     r"\d{6,12}:[A-Za-z0-9_-]{30,}", r"\d{6,12}:NOMATCH[A-Za-z0-9_-]{30,}", "observabilidad"),
    ("configuración: real sin BOT_REAL_CONFIRMADO", "configuracion.py",
     'BOT_REAL_CONFIRMADO', 'BOT_REAL_CONFIRMADO_X', "configuracion"),
]


def pruebas_de(modulo):
    pat = re.compile(rf"(import\s+{re.escape(modulo)}\b|from\s+{re.escape(modulo)}\b|{re.escape(modulo)}\.)")
    out = []
    for f in sorted(glob.glob(os.path.join(REPO, "tests", "test_*.py"))):
        with open(f, encoding="utf-8", errors="replace") as fh:
            if pat.search(fh.read()):
                out.append("tests." + os.path.basename(f)[:-3])
    return out


def limpiar_cache():
    for d in glob.glob(os.path.join(REPO, "**", "__pycache__"), recursive=True):
        shutil.rmtree(d, ignore_errors=True)


res = []
for nombre, archivo, buscar, poner, modulo in M:
    ruta = os.path.join(REPO, archivo)
    original = open(ruta, encoding="utf-8").read()
    h0 = hashlib.sha256(original.encode()).hexdigest()
    n = original.count(buscar)
    if n == 0:
        print(f"[NO_APLICA] {nombre}: no encuentro el texto en {archivo}")
        res.append((nombre, "no_aplica", 0, []))
        continue
    pruebas = pruebas_de(modulo.replace("/", "."))
    try:
        with open(ruta, "w", encoding="utf-8") as fh:
            fh.write(original.replace(buscar, poner))
        limpiar_cache()
        t0 = time.time()
        p = subprocess.run([PY, "-B", "-m", "unittest", "-q"] + pruebas, cwd=REPO, capture_output=True, text=True,
                           timeout=1200, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        estado = "detectada" if p.returncode != 0 else "SOBREVIVE"
        ult = (p.stderr.strip().splitlines() or [""])[-1]
        print(f"[{estado}] {nombre} ({n} sustitución/es; {len(pruebas)} módulos de prueba; {time.time() - t0:.0f} s) :: {ult}")
        res.append((nombre, estado, len(pruebas), pruebas))
    finally:
        with open(ruta, "w", encoding="utf-8") as fh:
            fh.write(original)
        assert hashlib.sha256(open(ruta, encoding="utf-8").read().encode()).hexdigest() == h0
limpiar_cache()
print("RESUMEN", {k: sum(1 for r in res if r[1] == k) for k in ("detectada", "SOBREVIVE", "no_aplica")})
