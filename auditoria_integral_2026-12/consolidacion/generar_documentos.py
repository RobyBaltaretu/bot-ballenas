"""Genera 05_MATRIZ_COBERTURA.md, 06_REGISTRO_HALLAZGOS.md y el índice de 07_EVIDENCIAS_Y_PRUEBAS.md.

Lee lo que deja consolidar.py (registro_consolidado.jsonl, consenso.json, matriz_cobertura.tsv) y las carpetas
scripts/ y resultados/ de cada auditor. No toca nada fuera de auditoria_integral_2026-12/.
Uso: python3 auditoria_integral_2026-12/consolidacion/generar_documentos.py
"""
import ast
import csv
import json
import os
from collections import Counter, defaultdict

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "consolidacion")
ORDEN = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}
CONS = {
    "confirmado_3": "confirmado por 3",
    "confirmado_2": "confirmado por 2",
    "confirmado_1_evidencia": "confirmado por 1 con evidencia suficiente",
    "discutido": "discutido",
    "refutado": "refutado",
    "pendiente": "pendiente",
}


def celda(x, n=None):
    if isinstance(x, list):
        x = "; ".join(str(i) for i in x)
    s = str(x if x is not None else "—").replace("|", "\\|").replace("\n", " ")
    return s if n is None or len(s) <= n else s[: n - 1] + "…"


def registro():
    hs = [json.loads(l) for l in open(os.path.join(OUT, "registro_consolidado.jsonl"), encoding="utf-8")]
    hs.sort(key=lambda h: (ORDEN.get(h["severidad_consolidada"], 9), h["id"]))
    cons = json.load(open(os.path.join(OUT, "consenso.json"), encoding="utf-8"))
    L = ["# 06 — Registro consolidado de hallazgos", "",
         "Generado por `consolidacion/generar_documentos.py` a partir de `consolidacion/registro_consolidado.jsonl`",
         "(que escribe `consolidar.py` con los hallazgos de los tres auditores, sus revisiones cruzadas, los grupos de",
         "duplicados `grupos.json` y las decisiones del coordinador `decisiones.json`). Commit auditado: `8c7a665`.", "",
         "## Cómo leerlo", "",
         "- **Severidad consolidada:** la del autor, salvo que los otros dos auditores propusieran la misma otra severidad o",
         "  que el coordinador decidiera (motivo escrito en la ficha). P0 = pérdida de dinero real o camino a real sin",
         "  aprobación; P1 = defecto que invalida una función o una conclusión importante; P2 = defecto relevante con",
         "  impacto acotado; P3 = menor o de mejora (definiciones completas en `FORMATO_HALLAZGO.md`).",
         "- **Consenso** (sección 30): confirmado por 3 (autor + los otros dos), por 2 (autor + uno, sin refutación), por 1",
         "  con evidencia suficiente (reproducido o verificado por el coordinador), discutido, refutado o pendiente.",
         "- **Grupo:** hallazgos duplicados o con la misma raíz. El primero es el principal y es el que cuenta en los",
         "  totales; los demás se conservan con su ficha.",
         "- **Verificación:** reproducido / analisis_estatico / evidencia_parcial / hipotesis (la del autor).", "",
         "## Totales", "",
         f"- Hallazgos registrados: **{cons['total']}** (A1 {cons['por_auditor'].get('A1')}, A2 {cons['por_auditor'].get('A2')},"
         f" A3 {cons['por_auditor'].get('A3')}), incluidos los nuevos de la revisión cruzada.",
         f"- Revisiones cruzadas: **{cons['revisiones']}** líneas (216 veredictos sobre hallazgos de otros auditores y 3 autocorrecciones).",
         "- Consenso: " + ", ".join(f"{CONS.get(k, k)} {v}" for k, v in sorted(cons["consenso"].items())) + ". **Ninguno refutado.**",
         "- Únicos (principal de cada grupo) no refutados por severidad: "
         + ", ".join(f"{k} {v}" for k, v in sorted(cons["severidad_unicos_no_refutados"].items(), key=lambda kv: ORDEN[kv[0]]))
         + ". **P0: 0.**", ""]
    grupos = defaultdict(list)
    for h in hs:
        if h.get("grupo"):
            grupos[h["grupo"]].append(h["id"])
    if grupos:
        L += ["## Grupos de duplicados", "", "| Grupo | Hallazgos (el primero es el principal) |", "|---|---|"]
        g_json = json.load(open(os.path.join(OUT, "grupos.json"), encoding="utf-8"))
        for g in g_json:
            L.append(f"| {celda(g['grupo'])} | {', '.join(g['ids'])} |")
        L.append("")
    L += ["## Tabla resumen", "",
          "| Id | Sev. | Sev. autor | Consenso | Verif. | Componente | Título | Grupo |", "|---|---|---|---|---|---|---|---|"]
    for h in hs:
        g = (h.get("grupo") or "")[:3]
        if g and not h["principal_del_grupo"]:
            g += " (sec.)"
        L.append(f"| {h['id']} | {h['severidad_consolidada']} | {h['severidad_original']} | {CONS.get(h['consenso'], h['consenso'])}"
                 f" | {celda(h.get('verificacion'))} | {celda(h.get('componente'), 40)} | {celda(h['titulo'], 160)} | {g or '—'} |")
    L += ["", "## Fichas", ""]
    campos = [("descripcion", "Descripción"), ("ubicacion", "Ubicación"), ("evidencia", "Evidencia"),
              ("reproduccion", "Reproducción"), ("esperado", "Esperado"), ("observado", "Observado"),
              ("causa_raiz", "Causa raíz"), ("impacto_tecnico", "Impacto técnico"),
              ("impacto_financiero", "Impacto financiero"), ("impacto_operativo", "Impacto operativo"),
              ("solucion", "Solución"), ("alternativas", "Alternativas"), ("efectos_secundarios", "Efectos secundarios"),
              ("dependencias", "Dependencias"), ("complejidad", "Complejidad"), ("urgencia", "Urgencia"),
              ("pruebas_necesarias", "Pruebas necesarias"), ("criterios_aceptacion", "Criterios de aceptación"),
              ("fuentes", "Fuentes")]
    for h in hs:
        L += [f"### {h['id']} · {h['severidad_consolidada']} · {h['titulo']}", "",
              f"- **Auditor:** {h['auditor']} · **categoría:** {celda(h.get('categoria'))} · **componente:** {celda(h.get('componente'))}",
              f"- **Severidad:** autor {h['severidad_original']} → consolidada **{h['severidad_consolidada']}** · "
              f"**confianza:** {celda(h.get('confianza'))} · **verificación:** {celda(h.get('verificacion'))}",
              f"- **Consenso:** {CONS.get(h['consenso'], h['consenso'])}"
              + (f" · **grupo:** {h['grupo']}{'' if h['principal_del_grupo'] else ' (secundario)'}" if h.get("grupo") else "")]
        if h.get("origen"):
            L.append(f"- **Origen:** {h['origen']}")
        if h.get("decision_coordinador"):
            L.append(f"- **Decisión del coordinador:** {h['decision_coordinador']}")
        for k, t in campos:
            v = h.get(k)
            if v not in (None, "", []):
                L.append(f"- **{t}:** {celda(v)}")
        if h["revisiones"]:
            L.append("- **Revisión cruzada:**")
            for r in h["revisiones"]:
                sp = f", propone {r['severidad_propuesta']}" if r.get("severidad_propuesta") else ""
                L.append(f"  - {r['revisor']}: **{r['veredicto']}**{sp} (confianza {r.get('confianza') or '—'},"
                         f" reproducido: {r.get('reproducido')}). {celda(r.get('comentario'), 700)}")
        for a in h.get("autocorrecciones") or []:
            L.append(f"- **Autocorrección del autor:** {celda(a, 700)}")
        L.append("")
    open(os.path.join(BASE, "06_REGISTRO_HALLAZGOS.md"), "w", encoding="utf-8").write("\n".join(L))


def matriz():
    filas = list(csv.DictReader(open(os.path.join(OUT, "matriz_cobertura.tsv"), encoding="utf-8"), delimiter="\t"))
    est = Counter(f["estado"] for f in filas)
    lineas = sum(int(f["lineas"] or 0) for f in filas)
    por_n = Counter(len([q for q in f["revisado_por"].split(",") if q]) for f in filas)
    L = ["# 05 — Matriz de cobertura", "",
         "Generada por `consolidacion/generar_documentos.py` a partir de `consolidacion/matriz_cobertura.tsv`, que cruza",
         "el inventario objetivo de la fase 0 (`inventario/archivos.tsv`: 180 archivos de producción, 45 303 líneas en el",
         "commit `8c7a665`) con lo que cada auditor declaró en su `cobertura_AN.tsv`.", "",
         "## Resumen", "",
         f"- Archivos del inventario: **{len(filas)}** ({lineas} líneas).",
         "- Estado: " + ", ".join(f"{k} {v}" for k, v in sorted(est.items())) + ".",
         "- Archivos revisados por 1, 2 y 3 auditores: " + ", ".join(f"{k} auditor(es) → {v}" for k, v in sorted(por_n.items())) + ".",
         "- «completo» = al menos un auditor lo leyó entero (cobertura 100 % o nivel «leído entero» / «línea a línea» sin",
         "  «parcial»). «parcial» = solo lecturas parciales. «NO REVISADO» = nadie lo declaró.", "",
         "## Qué NO cubre esta matriz (dicho expresamente)", "",
         "- **Pruebas (`tests/`, 1 511 pruebas):** no se revisaron línea a línea. Se evaluaron por ejecución (1 511 OK, red",
         "  cortada), cobertura de líneas (77 %, coverage.py), mutaciones (2B: 21 mutaciones, 17 detectadas; 1B: mutaciones",
         "  de la paridad del TMI) y lectura dirigida de las pruebas de las barreras. Ver 02 §19 y A2-S-016.",
         "- **Datos de ejecución** (`registro/`, `datos_*`, `*.json` de estado): se analizaron como datos, no como código.",
         "- **Archivos solo del PC** (`.env`, `bot.log`, `liga_estado.json`, `agresiva_config.json`): sin acceso (ver 08 §5).",
         "- **El Pine original del TMI** solo lo leyó el auditor 1 (1B); A3 no lo revisó (revisión cruzada).", "",
         "## Matriz completa", "",
         "| Archivo | Líneas | Asignado | Revisado por | Cobertura declarada | Estado |", "|---|---|---|---|---|---|"]
    for f in filas:
        L.append(f"| `{f['archivo']}` | {f['lineas']} | {f['asignado']} | {f['revisado_por'] or '—'} | {celda(f['cobertura'], 90)} | {f['estado']} |")
    open(os.path.join(BASE, "05_MATRIZ_COBERTURA.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")


def descripcion_script(ruta):
    try:
        src = open(ruta, encoding="utf-8", errors="replace").read()
    except OSError:
        return "—"
    if ruta.endswith(".py"):
        try:
            doc = ast.get_docstring(ast.parse(src))
            if doc:
                return doc.strip().splitlines()[0]
        except SyntaxError:
            pass
    for l in src.splitlines()[:15]:
        l = l.strip()
        if l.startswith(("#", "//")) and len(l) > 4 and not l.startswith("#!"):
            return l.lstrip("#/ ").strip()
    return "—"


def evidencias():
    L = ["## Anexo A — Índice de scripts (generado)", "",
         "Todos se ejecutaron en copias privadas del repositorio, con la red del bot cortada cuando ejecutaban su código,",
         "sin órdenes y sin LLM. La primera línea es la descripción que lleva el propio script.", ""]
    for a in (1, 2, 3):
        d = os.path.join(BASE, f"auditor{a}", "scripts")
        L += [f"### Auditor {a} (`auditor{a}/scripts/`)", "", "| Script | Qué hace |", "|---|---|"]
        for n in sorted(os.listdir(d)):
            if n.startswith(".") or n == "__pycache__":
                continue
            L.append(f"| `{n}` | {celda(descripcion_script(os.path.join(d, n)), 200)} |")
        L.append("")
    L += ["## Anexo B — Índice de resultados (generado)", ""]
    for a in (1, 2, 3):
        d = os.path.join(BASE, f"auditor{a}", "resultados")
        L += [f"### Auditor {a} (`auditor{a}/resultados/`)", "", "| Archivo | Tamaño |", "|---|---|"]
        for raiz, _, archivos in os.walk(d):
            for n in sorted(archivos):
                p = os.path.join(raiz, n)
                L.append(f"| `{os.path.relpath(p, d)}` | {os.path.getsize(p) / 1024:.0f} KB |")
        L.append("")
    hs = [json.loads(l) for l in open(os.path.join(OUT, "registro_consolidado.jsonl"), encoding="utf-8")]
    hs.sort(key=lambda h: (ORDEN.get(h["severidad_consolidada"], 9), h["id"]))
    rep = Counter(h.get("verificacion") for h in hs)
    L += ["## Anexo C — Nivel de evidencia de cada hallazgo (generado)", "",
          "Totales por verificación del autor: " + ", ".join(f"{k} {v}" for k, v in rep.most_common()) + ".", "",
          "| Id | Sev. | Verificación | Reproducido también por | Cómo reproducirlo |", "|---|---|---|---|---|"]
    for h in hs:
        otros = [r["revisor"] for r in h["revisiones"] if r.get("reproducido") in (True, "si", "sí", "true")]
        L.append(f"| {h['id']} | {h['severidad_consolidada']} | {celda(h.get('verificacion'))} | {', '.join(otros) or '—'}"
                 f" | {celda(h.get('reproduccion'), 220)} |")
    open(os.path.join(OUT, "07_anexos_generados.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")


if __name__ == "__main__":
    registro()
    matriz()
    evidencias()
    print("ok")
