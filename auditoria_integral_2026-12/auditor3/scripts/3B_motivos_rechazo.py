"""Auditoría 3B: agrega los motivos de rechazo de ruptura_4h y fuerza_4h desde una fecha (respuesta a «¿por qué no opera?»).

Entrada: JSON de GET /api/operaciones?estado=rechazada&estrategia=<e>&por_pagina=200 (panel en vivo, solo lectura).
Uso: python -I 3B_motivos_rechazo.py <desde_epoch> <salida.json> <json_ruptura> <json_fuerza>
"""
import collections
import json
import re
import sys

PILOTO = {"BTC", "ETH", "SOL", "HYPE", "ZEC", "TRUMP", "NEAR", "XMR", "WLFI", "XRP"}


def agrega(ruta, desde):
    filas = json.load(open(ruta, encoding="utf-8")).get("filas", [])
    rec = [x for x in filas if (x.get("abierta_ts") or 0) >= desde]
    todos, piloto = collections.Counter(), collections.Counter()
    for x in rec:
        for m in x.get("motivos_descarte") or []:
            k = re.sub(r"[\d.\-]+%?", "N", str(m))[:110]
            todos[k] += 1
            if x.get("moneda") in PILOTO:
                piloto[k] += 1
    return {"propuestas": len(rec), "en_piloto": sum(1 for x in rec if x.get("moneda") in PILOTO),
            "motivos": todos.most_common(), "motivos_piloto": piloto.most_common()}


if __name__ == "__main__":
    desde = float(sys.argv[1])
    out = {"desde": desde, "ruptura_4h": agrega(sys.argv[3], desde), "fuerza_4h": agrega(sys.argv[4], desde)}
    json.dump(out, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: (v["propuestas"], v["en_piloto"]) for k, v in out.items() if k != "desde"}))
