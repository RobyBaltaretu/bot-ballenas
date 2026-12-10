"""A3: une cobertura_3A.tsv y cobertura_3B.tsv en cobertura_A3.tsv. Si un archivo aparece en las dos, se queda el nivel
más completo y se suman pruebas y hallazgos (con la parte de cada una). Traduce los ids fusionados."""
import os
A3 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FUS = {"A3-I-011": "A3-U-002", "A3-U-020": "A3-I-005"}
filas, cab = {}, None
for parte in ("3A", "3B"):
    lineas = open(os.path.join(A3, f"cobertura_{parte}.tsv"), encoding="utf-8").read().splitlines()
    cab = lineas[0].split("\t")
    for l in lineas[1:]:
        c = l.split("\t")
        c[6] = ";".join(dict.fromkeys(FUS.get(x, x) for x in c[6].split(";") if x))
        if c[0] in filas:
            p = filas[c[0]]
            entero = lambda s: s.startswith("leído entero") or s.startswith("leido entero")
            if entero(c[2]) and not entero(p[2]):
                p[2], p[4], p[7] = c[2], c[4], c[7]
            p[1] = f"{p[1]} + {c[1]}"
            p[5] = f"{p[5]} | {parte}: {c[5]}"
            p[6] = ";".join(dict.fromkeys([x for x in (p[6] + ";" + c[6]).split(";") if x and x != "-"])) or "-"
        else:
            if parte == "3A" and not c[1].endswith("(3A)"):
                c[1] = f"{c[1]} (3A)"
            filas[c[0]] = c
with open(os.path.join(A3, "cobertura_A3.tsv"), "w", encoding="utf-8") as fh:
    fh.write("\t".join(cab) + "\n")
    for c in filas.values():
        fh.write("\t".join(c) + "\n")
print(len(filas), "filas")
