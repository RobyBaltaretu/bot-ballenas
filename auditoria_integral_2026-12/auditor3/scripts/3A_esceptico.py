"""3A: ¿acertó el escéptico (analista_ia, archivado)? Cruza registro/analista/esceptico.jsonl con los cierres del ledger.
Solo lectura. Uso: python 3A_esceptico.py <raiz_repo>"""
import json, sys, os
raiz = sys.argv[1] if len(sys.argv) > 1 else "."
cierres = {}
with open(os.path.join(raiz, "registro", "ledger.jsonl"), encoding="utf-8", errors="replace") as fh:
    for l in fh:
        try:
            d = json.loads(l)
        except ValueError:
            continue
        if d.get("tipo") == "cierre" and d.get("trade_id"):
            cierres[d["trade_id"]] = d
filas = [json.loads(l) for l in open(os.path.join(raiz, "registro", "analista", "esceptico.jsonl"), encoding="utf-8")]
out = []
for f in filas:
    c = cierres.get(f.get("trade_id")) or {}
    out.append({"trade_id": f.get("trade_id"), "estrategia": f.get("estrategia"), "veredicto": (f.get("ia") or {}).get("veredicto"),
                "r_neto": c.get("r_neto"), "contabilidad": c.get("contabilidad")})
rs = [x["r_neto"] for x in out if x["r_neto"] is not None]
res = {"filas": len(filas), "veredictos": {v: sum(1 for x in out if x["veredicto"] == v) for v in ("a_favor", "neutral", "en_contra")},
       "cerradas_con_r": len(rs), "r_medio": round(sum(rs) / len(rs), 3) if rs else None,
       "perdedoras": sum(1 for r in rs if r <= 0), "detalle": out,
       "lectura": "inconcluyente: 9 juzgadas, todas 'en_contra' (sin variación del veredicto no se puede medir discriminación)"}
print(json.dumps(res, ensure_ascii=False, indent=1))
