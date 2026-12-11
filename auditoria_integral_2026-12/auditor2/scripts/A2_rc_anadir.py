"""Revisión cruzada del auditor 2: añade líneas a revision_cruzada_A2.jsonl de forma incremental.

Lee una lista JSON por la entrada estándar, comprueba los campos obligatorios y los valores permitidos y añade
una línea por elemento. Rechaza un id repetido (no sobrescribe nada ya escrito).
Uso: python A2_rc_anadir.py < lote.json
"""
import json
import os
import sys

RUTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "revision_cruzada_A2.jsonl")
CAMPOS = ("id", "veredicto", "severidad_propuesta", "confianza", "reproducido", "evidencia",
          "causa_raiz_alternativa", "solucion_alternativa", "efectos_secundarios", "comentario")
VEREDICTOS = {"confirma", "refuta", "discute", "pendiente", "autocorreccion"}


def main():
    lote = json.load(sys.stdin)
    ya = set()
    if os.path.exists(RUTA):
        with open(RUTA, encoding="utf-8") as fh:
            ya = {json.loads(l)["id"] + "|" + json.loads(l)["veredicto"] for l in fh if l.strip()}
    nuevas = []
    for x in lote:
        faltan = [c for c in CAMPOS if c not in x]
        assert not faltan, (x.get("id"), faltan)
        assert x["veredicto"] in VEREDICTOS, x["id"]
        assert x["severidad_propuesta"] in ("P0", "P1", "P2", "P3"), x["id"]
        assert x["confianza"] in ("alta", "media", "baja"), x["id"]
        assert x["reproducido"] in ("sí", "no", "no_aplica"), x["id"]
        clave = x["id"] + "|" + x["veredicto"]
        assert clave not in ya, f"repetido: {clave}"
        ya.add(clave)
        nuevas.append({c: x[c] for c in CAMPOS} | {k: v for k, v in x.items() if k not in CAMPOS})
    with open(RUTA, "a", encoding="utf-8", newline="\n") as fh:
        for x in nuevas:
            fh.write(json.dumps(x, ensure_ascii=False) + "\n")
    print(f"añadidas {len(nuevas)}; total {len(ya)}")


if __name__ == "__main__":
    main()
