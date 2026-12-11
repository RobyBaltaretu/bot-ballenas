"""A3_rc_anadir.py — añade líneas a un jsonl de la revisión cruzada sin duplicar ids (la última versión gana).
Uso: python A3_rc_anadir.py <destino.jsonl> < lista_json   (stdin: lista JSON de objetos con 'id')"""
import json, sys
dest = sys.argv[1]
nuevas = json.load(sys.stdin)
try:
    viejas = [json.loads(l) for l in open(dest, encoding="utf-8") if l.strip()]
except FileNotFoundError:
    viejas = []
ids = {n["id"] + "|" + n.get("veredicto", "") for n in nuevas}
viejas = [v for v in viejas if v["id"] + "|" + v.get("veredicto", "") not in ids]
with open(dest, "w", encoding="utf-8") as f:
    for o in viejas + nuevas:
        f.write(json.dumps(o, ensure_ascii=False) + "\n")
print(dest, len(viejas) + len(nuevas))
