"""Consolidación de la auditoría integral 2026-12 (coordinador).

Lee los hallazgos de los tres auditores (fase 1 + nuevos de la revisión cruzada), los veredictos de la revisión
cruzada, los grupos de duplicados y las decisiones del coordinador, y escribe:
  - consolidacion/registro_consolidado.jsonl  (un hallazgo consolidado por línea)
  - consolidacion/consenso.json               (recuentos)
  - consolidacion/matriz_cobertura.tsv        (archivo de producción × auditor)
No modifica nada de las carpetas de los auditores. Sin red.
"""
import csv
import fnmatch
import glob
import json
import os
import re
import sys
from collections import Counter, defaultdict

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "consolidacion")
SEV = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}


def leer_jsonl(ruta):
    if not os.path.exists(ruta):
        return []
    filas = []
    for n, linea in enumerate(open(ruta, encoding="utf-8"), 1):
        linea = linea.strip()
        if not linea:
            continue
        try:
            filas.append(json.loads(linea))
        except json.JSONDecodeError as e:
            print(f"AVISO {ruta}:{n} no es JSON: {e}", file=sys.stderr)
    return filas


def norm_veredicto(v):
    v = (v or "").strip().lower()
    for k in ("autocorreccion", "confirma", "refuta", "discute", "pendiente"):
        if v.startswith(k[:6]):
            return k
    return "pendiente" if not v else v


def cargar():
    hall = {}
    for a in (1, 2, 3):
        for h in leer_jsonl(os.path.join(BASE, f"auditor{a}", f"hallazgos_A{a}.jsonl")):
            h.setdefault("origen", "fase1")
            hall[h["id"]] = h
        for h in leer_jsonl(os.path.join(BASE, f"auditor{a}", f"hallazgos_nuevos_A{a}.jsonl")):
            h["origen"] = "revision_cruzada"
            hall[h["id"]] = h
    revs = defaultdict(list)
    for a in (1, 2, 3):
        for r in leer_jsonl(os.path.join(BASE, f"auditor{a}", f"revision_cruzada_A{a}.jsonl")):
            r["revisor"] = f"A{a}"
            r["veredicto"] = norm_veredicto(r.get("veredicto"))
            revs[r.get("id")].append(r)
    grupos = json.load(open(os.path.join(OUT, "grupos.json"), encoding="utf-8")) \
        if os.path.exists(os.path.join(OUT, "grupos.json")) else []
    decis = json.load(open(os.path.join(OUT, "decisiones.json"), encoding="utf-8")) \
        if os.path.exists(os.path.join(OUT, "decisiones.json")) else {}
    return hall, revs, grupos, decis


def consenso(h, rs):
    """Clasificación de la sección 30 a partir de los veredictos de los OTROS auditores."""
    autor = h.get("auditor")
    otros = [r for r in rs if r["revisor"] != autor]
    auto = [r for r in rs if r["revisor"] == autor and r["veredicto"] == "autocorreccion"]
    c = Counter(r["veredicto"] for r in otros)
    conf, ref, dis = c["confirma"], c["refuta"], c["discute"]
    fuerte = h.get("verificacion") == "reproducido" and h.get("confianza") in ("alta", "media")
    if auto and any("refut" in (r.get("comentario", "") + r.get("evidencia", "")).lower() for r in auto):
        return "refutado", otros, auto
    if conf >= 2:
        return "confirmado_3", otros, auto
    if conf == 1 and ref == 0:
        return "confirmado_2", otros, auto
    if ref >= 2 or (ref == 1 and conf == 0 and dis == 0 and len(otros) == 1):
        return "refutado", otros, auto
    if ref >= 1 or dis >= 1:
        return "discutido", otros, auto
    if fuerte:
        return "confirmado_1_evidencia", otros, auto
    return "pendiente", otros, auto


def main():
    hall, revs, grupos, decis = cargar()
    miembro = {}
    for g in grupos:
        for i in g["ids"]:
            miembro[i] = g
    salida = []
    for i, h in sorted(hall.items()):
        estado, otros, auto = consenso(h, revs.get(i, []))
        props = [r.get("severidad_propuesta") for r in otros if r["veredicto"] == "confirma" and r.get("severidad_propuesta") in SEV]
        sev = h.get("severidad")
        if props and all(p == props[0] for p in props) and len(props) == len(otros) and props[0] != sev:
            sev_cons = props[0]
        else:
            sev_cons = sev
        d = decis.get(i, {})
        if "estado" in d:
            estado = d["estado"]
        if "severidad" in d:
            sev_cons = d["severidad"]
        g = miembro.get(i)
        salida.append({
            **h,
            "consenso": estado,
            "severidad_original": h.get("severidad"),
            "severidad_consolidada": sev_cons,
            "revisiones": [{k: r.get(k) for k in ("revisor", "veredicto", "severidad_propuesta", "confianza", "reproducido", "comentario", "evidencia")} for r in otros],
            "autocorrecciones": [r.get("comentario") or r.get("evidencia") for r in auto],
            "grupo": g["grupo"] if g else None,
            "principal_del_grupo": (g["ids"][0] == i) if g else True,
            "decision_coordinador": d.get("motivo"),
        })
    with open(os.path.join(OUT, "registro_consolidado.jsonl"), "w", encoding="utf-8") as f:
        for s in salida:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")
    cnt = Counter(s["consenso"] for s in salida)
    sevc = Counter(s["severidad_consolidada"] for s in salida if s["principal_del_grupo"] and s["consenso"] != "refutado")
    json.dump({"total": len(salida), "consenso": cnt, "severidad_unicos_no_refutados": sevc,
               "por_auditor": Counter(s["auditor"] for s in salida),
               "revisiones": sum(len(v) for v in revs.values())},
              open(os.path.join(OUT, "consenso.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps({"total": len(salida), "consenso": cnt, "sev": sevc}, ensure_ascii=False))
    cobertura()


def patrones(nombre):
    nombre = re.sub(r"\(.*?\)", "", nombre)
    toks = [t.strip() for t in re.split(r"[,\s]+", nombre) if t.strip()]
    pats, base = [], ""
    for t in toks:
        if "/" in t:
            base = t.rsplit("/", 1)[0] + "/" if not t.endswith("/") else t
        if "*" in t:
            pats.append(t if "/" in t else base + t)
        elif t.endswith("/"):
            pats.append(t + "*")
        else:
            pats.append(t)
    return pats


def cobertura():
    inv = list(csv.DictReader(open(os.path.join(BASE, "inventario", "archivos.tsv"), encoding="utf-8"), delimiter="\t"))
    filas_aud = defaultdict(list)
    for a in (1, 2, 3):
        ruta = os.path.join(BASE, f"auditor{a}", f"cobertura_A{a}.tsv")
        for r in csv.DictReader(open(ruta, encoding="utf-8"), delimiter="\t"):
            nombre = r.get("archivo", "")
            cob = r.get("cobertura") or r.get("cobertura_revision") or ""
            nivel = r.get("nivel_revision", "")
            for p in patrones(nombre):
                for f in inv:
                    if fnmatch.fnmatch(f["archivo"], p) or f["archivo"] == p:
                        filas_aud[f["archivo"]].append((f"A{a}", cob.strip(), nivel.strip()))
    with open(os.path.join(OUT, "matriz_cobertura.tsv"), "w", encoding="utf-8") as fo:
        fo.write("archivo\tlineas\tasignado\trevisado_por\tcobertura\tnivel\testado\n")
        for f in inv:
            rs = filas_aud.get(f["archivo"], [])
            quien = ",".join(sorted({q for q, _, _ in rs}))
            cobs = "; ".join(f"{q}:{c}" for q, c, _ in rs)
            niv = " | ".join(f"{q}: {n}" for q, _, n in rs)[:300]
            asign = f["auditor"]
            if not rs:
                estado = "NO REVISADO"
            elif any(c.replace(" ", "").startswith("100") or
                     (n.lower().startswith(("leído entero", "leido entero", "línea a línea", "linea a linea")) and "parcial" not in n.lower())
                     for _, c, n in rs):
                estado = "completo"
            else:
                estado = "parcial"
            fo.write(f"{f['archivo']}\t{f['lineas']}\t{asign}\t{quien}\t{cobs}\t{niv}\t{estado}\n")


if __name__ == "__main__":
    main()
