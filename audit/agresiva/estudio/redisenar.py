"""Rediseño de la cuenta agresiva con filtros elegidos con 2021-2023 (descubrimiento) y comprobados en 2024-2026 y en
vivo. OJO (RA-04, 30/11/2026): las reglas candidatas se inspiraron en todo el periodo, así que 2024-2026 NO es fuera de
muestra (por eso aquí se llama «comprobación», no validación). Selección hacia delante: en cada paso se quita el
grupo (rasgo × tramo) que más sube el R medio de descubrimiento, siempre que queden al menos MIN_FRAC de sus señales.
Uso: python redisenar.py <estudio.json>"""
import importlib.util
import json
import math
import statistics as st
import sys

spec = importlib.util.spec_from_file_location("al", sys.argv[0].replace("redisenar.py", "analisis_largo.py"))
d = json.load(open(sys.argv[1], encoding="utf-8"))
sys.argv = [sys.argv[0], sys.argv[1], sys.argv[1] + ".inf.json"]
G = None
src = open(spec.origin, encoding="utf-8").read()
ns = {}
exec(src.split("informe = {")[0], ns)            # reutiliza G, est y cubo del análisis (sin ejecutar el informe)
G, est = ns["G"], ns["est"]
F = [f for f in d["filas"] if f["r"] is not None and f["rasgos"]]
D = [f for f in F if f["fuente"] == "historia" and f["anio"] <= 2023]
V = [f for f in F if f["fuente"] == "historia" and f["anio"] >= 2024]
VIVO = [f for f in F if f["fuente"] == "vivo"]
MIN_FRAC, PASOS = 0.25, 6


def grupo(f, nombre):
    try:
        return G[nombre](f)
    except (TypeError, KeyError):
        return None


fuera = []                       # [(rasgo, tramo)]


def queda(f):
    return all(grupo(f, r) != t for r, t in fuera)


print(f"inicio      descubrimiento {est(D)} · comprobación {est(V)} · vivo {est(VIVO)}")
for paso in range(PASOS):
    base = [f for f in D if queda(f)]
    mejor = None
    for nombre in G:
        tramos = {grupo(f, nombre) for f in base} - {None, "sin dato", "None"}
        for t in tramos:
            resto = [f for f in base if grupo(f, nombre) != t]
            if len(resto) < MIN_FRAC * len(D) or len(resto) == len(base):
                continue
            m = st.mean(f["r"] for f in resto)
            if mejor is None or m > mejor[0]:
                mejor = (m, nombre, t)
    if not mejor or mejor[0] <= st.mean(f["r"] for f in base) + 0.005:
        break
    fuera.append((mejor[1], mejor[2]))
    d_, v_, vi = [f for f in D if queda(f)], [f for f in V if queda(f)], [f for f in VIVO if queda(f)]
    print(f"paso {paso + 1}: fuera «{mejor[1]} = {mejor[2]}»\n"
          f"            descubrimiento {est(d_)} · comprobación {est(v_)} · vivo {est(vi)}")
print("\ncomprobación por año con todos los filtros:",
      {a: est([f for f in V if queda(f) and f['anio'] == a]) for a in sorted({f['anio'] for f in V})})
json.dump({"fuera": fuera}, open(sys.argv[1] + ".rediseno.json", "w", encoding="utf-8"), ensure_ascii=False)
