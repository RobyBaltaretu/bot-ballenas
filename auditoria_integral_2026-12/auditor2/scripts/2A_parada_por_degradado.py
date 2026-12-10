"""2A (auditor 2): 5 lecturas fallidas seguidas (p. ej. ~1 min sin internet) -> ejecución degradada -> parada
experimental PERSISTENTE de las entradas en simulado, que sigue aunque la ejecución se recupere.

Uso (sobre una COPIA privada): python 2A_parada_por_degradado.py <ruta_copia_repo>
Reproduce la lógica de bot._parada_experimental con las funciones reales de parada_experimental.py.
"""
import json
import os
import shutil
import sys
import tempfile

REPO = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
sys.path.insert(0, REPO)
os.chdir(REPO)
import tests  # noqa: E402,F401
import parada_experimental as pe  # noqa: E402
from ejecucion import Ejecutor  # noqa: E402
from gestor import Gestor  # noqa: E402
from ledger import Ledger  # noqa: E402
from riesgo import limites_efectivos  # noqa: E402
from tests.comunes import LOG, MercadoFalso, config, nuevo_papel  # noqa: E402

d = tempfile.mkdtemp(prefix="aud2a-parada-")
try:
    c = config()
    m = MercadoFalso()
    papel, info = nuevo_papel(d, m)
    led = Ledger(os.path.join(d, "registro"))
    ej = Ejecutor(papel, info, "simulado", led, "simulado", LOG, c["ordenes"], esperar=lambda s: None)
    g = Gestor(c, ej, info, "simulado", led, {"posiciones": {}}, {a["name"]: a for a in m.meta()["universe"]}, LOG,
               "simulado", lambda *a, **k: None, lambda: None, None, esperar=lambda s: None)
    bueno = g.info

    class Caida:
        def __getattr__(self, _):
            raise ConnectionError("502 Bad Gateway (simulado)")
    g.info = Caida()
    for _ in range(ej.umbral):
        g.leer()
    out = {"umbral": ej.umbral, "degradado_tras_fallos": ej.degradado}
    estado = {"saldo_inicio_dia": 1000, "saldo_inicio_semana": 1000, "saldo_maximo": 1000}
    m1 = pe.motivos(estado, 1000, c, limites_efectivos(c), ej.degradado, {})
    par = pe.estado_parada(led.leer()[0])
    nuevos = pe.nuevos(m1, par["reconocidos"])
    if nuevos:
        pe.activar(led, "simulado", {k: m1[k] for k in nuevos})
    g.info = bueno
    for _ in range(3):
        g.leer()
    out["degradado_tras_3_lecturas_buenas"] = ej.degradado
    par2 = pe.estado_parada(led.leer()[0])
    out["parada_activa_tras_recuperarse"] = par2["activa"]
    out["motivos"] = par2["motivos"]
    out["modo"] = c["modo"]
    out["nota"] = ("En bot.procesar_candidatas (bot.py:1003) parada['activa'] añade un fallo a TODA candidata, también en "
                   "simulado; solo /revisarparada CONFIRMAR-REVISION la levanta.")
    print(json.dumps(out, ensure_ascii=False, indent=1))
finally:
    shutil.rmtree(d, ignore_errors=True)
