"""Auditoría 3B: arranca panel.py de una COPIA privada (sin .git ni .env) en 127.0.0.1:<puerto>, sin el bot.

Neutraliza los hilos que harían red o escribirían derivados (bucle_noticias: RSS/DefiLlama/Groq; bucle_veredicto:
archiva veredictos). Uso:  python 3B_lanzar_panel_local.py <carpeta_copia> [puerto]
Solo se ejecuta dentro de la copia; nunca contra el repositorio vivo.
"""
import json
import os
import sys

copia = os.path.abspath(sys.argv[1])
puerto = int(sys.argv[2]) if len(sys.argv) > 2 else 8791
if os.path.exists(os.path.join(copia, ".git")) or os.path.exists(os.path.join(copia, ".env")):
    raise SystemExit("La copia no debe tener .git ni .env")
cfg_ruta = os.path.join(copia, "config.json")
cfg = json.load(open(cfg_ruta, encoding="utf-8"))
cfg.setdefault("panel", {})["puerto"] = puerto
cfg["panel"]["host"] = "127.0.0.1"
json.dump(cfg, open(cfg_ruta, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
os.chdir(copia)
sys.path.insert(0, copia)
import panel  # noqa: E402

panel.bucle_noticias = lambda *a, **k: None
panel.bucle_veredicto = lambda *a, **k: None
panel.main()
