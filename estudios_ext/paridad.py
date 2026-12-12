"""PARIDAD simulado ↔ laboratorio, a mano. SOLO LECTURA del ledger y de las velas archivadas por el bot.

Desde F2-08 (auditoría integral de diciembre de 2026, A1-Q-019) la lógica vive en `paridad_lab.py` («sin efecto») y el
laboratorio la ejecuta al final de cada ejecución (bloque `paridad` de estrategia_elegida.json). Este módulo la deja a
mano: `python -m estudios_ext.paridad`."""

import argparse
import json
import os

from paridad_lab import (DIFERENCIA_MAX_R, MIN_OPS, SALIDA, causa_normal, informe, informe_laboratorio,  # noqa: F401
                         leer_ledger, operaciones, reproducir, resumen)

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    ap = argparse.ArgumentParser(description="Paridad simulado↔laboratorio (solo lectura)")
    ap.add_argument("--salida", default=SALIDA)
    args = ap.parse_args()
    with open(os.path.join(AQUI, "config.json"), encoding="utf-8") as fh:
        cfg = json.load(fh)
    from configuracion import DEFECTOS
    base = json.loads(json.dumps(DEFECTOS))
    for k in ("salida", "comisiones", "riesgo"):
        base[k] = dict(base.get(k) or {}, **(cfg.get(k) or {}))
    res = informe_laboratorio(os.path.join(AQUI, "registro", "ledger.jsonl"), base, os.path.join(AQUI, "datos_archivo"),
                              args.salida)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    print("Guardado en", args.salida)


if __name__ == "__main__":
    main()
