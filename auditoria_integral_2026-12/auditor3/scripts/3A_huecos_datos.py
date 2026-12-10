"""3A: huecos y marcas de tiempo de datos_mercado (ctx, flujo, externo) y del libro de datos_archivo. Solo lectura.
Uso: python 3A_huecos_datos.py <raiz_repo>"""
import glob, json, os, sys
raiz = sys.argv[1] if len(sys.argv) > 1 else "."
res = {}
for patron, carpeta in (("ctx_", "datos_mercado"), ("flujo_", "datos_mercado"), ("externo_", "datos_mercado"), ("libro_", "datos_archivo")):
    filas = []
    for f in sorted(glob.glob(os.path.join(raiz, carpeta, patron + "*.jsonl"))):
        ts, malas, desordenadas = [], 0, 0
        with open(f, encoding="utf-8", errors="replace") as fh:
            for l in fh:
                try:
                    d = json.loads(l); t = d.get("t", d.get("ts"))
                except ValueError:
                    malas += 1
                    continue
                if isinstance(t, (int, float)):
                    if ts and t < ts[-1]:
                        desordenadas += 1
                    ts.append(t)
        gaps = sorted(b - a for a, b in zip(ts, ts[1:]))
        filas.append({"archivo": os.path.basename(f), "n": len(ts), "malas": malas, "desordenadas": desordenadas,
                      "paso_mediano_s": gaps[len(gaps) // 2] if gaps else None, "hueco_max_s": gaps[-1] if gaps else None,
                      "huecos_>10min": sum(1 for g in gaps if g > 600)})
    res[patron.rstrip("_")] = {"archivos": len(filas),
                               "dias_con_hueco_>1h": [x["archivo"] for x in filas if (x["hueco_max_s"] or 0) > 3600],
                               "lineas_malas": sum(x["malas"] for x in filas),
                               "desordenadas": sum(x["desordenadas"] for x in filas),
                               "paso_mediano_s": (lambda v: v[len(v) // 2] if v else None)(sorted(x["paso_mediano_s"] for x in filas if x["paso_mediano_s"])),
                               "detalle": filas}
print(json.dumps(res, ensure_ascii=False, indent=1))
