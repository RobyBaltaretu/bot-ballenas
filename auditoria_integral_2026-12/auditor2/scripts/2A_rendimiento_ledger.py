"""2A (auditor 2): cuánto tarda leer el ledger entero (Ledger.leer y Ledger.operaciones), que el bot hace en el hilo
principal (liga cada hora: dos lecturas; huérfanas cada 6 h; cloids propios una vez por proceso).
Mide con el ledger del repositorio (copia) y con 4 copias concatenadas (~ tamaño de rotación, 20 MB).
Uso: python 2A_rendimiento_ledger.py <ruta_copia_repo>"""
import json
import os
import shutil
import sys
import tempfile
import time

REPO = os.path.abspath(sys.argv[1])
sys.path.insert(0, REPO)
from ledger import Ledger  # noqa: E402

src = os.path.join(REPO, "registro", "ledger.jsonl")
out = {"tam_mb_repo": round(os.path.getsize(src) / 1e6, 2)}
for veces in (1, 4):
    d = tempfile.mkdtemp(prefix="aud2a-ledger-")
    try:
        os.makedirs(os.path.join(d, "registro"))
        with open(os.path.join(d, "registro", "ledger.jsonl"), "w", encoding="utf-8") as fh:
            txt = open(src, encoding="utf-8").read()
            for _ in range(veces):
                fh.write(txt)
        led = Ledger(os.path.join(d, "registro"))
        t = time.perf_counter(); ev, prob = led.leer(); t1 = time.perf_counter() - t
        t = time.perf_counter(); ops, _ = led.operaciones(); t2 = time.perf_counter() - t
        out[f"x{veces}"] = {"mb": round(os.path.getsize(led.ruta) / 1e6, 2), "eventos": len(ev), "problemas": len(prob),
                            "leer_s": round(t1, 3), "operaciones_s": round(t2, 3), "operaciones": len(ops)}
    finally:
        shutil.rmtree(d, ignore_errors=True)
print(json.dumps(out, indent=1))
