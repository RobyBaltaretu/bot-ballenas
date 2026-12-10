"""A3: actualiza las fuentes de los hallazgos 3A y 3B con lo descargado de verdad el 10/12/2026, registra esas descargas
y une los hallazgos en hallazgos_A3.jsonl (sin duplicados: los que son el mismo se fusionan y se marcan).
Ejecutar DESPUÉS de 3A_hallazgos_fuente.py y 3B_hallazgos.py:  python A3_unir.py [carpeta_descargas]
No usa red: solo lee las páginas ya descargadas (para el hash)."""
import hashlib
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
A3 = os.path.dirname(AQUI)
DESC = sys.argv[1] if len(sys.argv) > 1 else ""

# ---------------------------------------------------------------- fuentes descargadas (10/12/2026, curl por el proxy)
F = {
    "OWASP01": ("https://genai.owasp.org/llmrisk/llm01-prompt-injection/", "owasp_llm01",
                "OWASP GenAI Security Project, LLM01:2025 Prompt Injection (descargada 10/12/2026). «it is unclear if there are "
                "fool-proof methods of prevention»; mitigaciones: 2) «use deterministic code to validate adherence to these "
                "formats», 4) mínimo privilegio, 6) «Separate and clearly denote untrusted content», 7) pruebas adversarias; "
                "escenario 9: ataques multilingües u ofuscados que evitan filtros"),
    "OWASP09": ("https://genai.owasp.org/llmrisk/llm092025-misinformation/", "owasp_llm09",
                "OWASP LLM09:2025 Misinformation (descargada 10/12/2026). Mitigaciones: validación automática de las salidas "
                "clave, comunicación del riesgo, y diseño de interfaz que rotule claramente el contenido generado por IA e "
                "informe de sus límites de fiabilidad; riesgo de exceso de confianza"),
    "OWASPTOP": ("https://genai.owasp.org/llm-top-10/", "owasp_top10",
                 "OWASP Top 10 for LLM Applications 2025 (lista; el menú ya anuncia una edición 2026 que no se consultó)"),
    "GROQRL": ("https://console.groq.com/docs/rate-limits.md", "groq_rate_md",
               "Groq, Rate Limits (descargada 10/12/2026): openai/gpt-oss-120b y gpt-oss-20b 30 RPM, 1K RPD, 8K TPM, 200K TPD, "
               "presentados como «base limits for the Developer plan»; límites por organización; el límite exacto solo en la "
               "página de límites de la cuenta; retry-after solo con 429; la tabla incluye meta-llama/llama-prompt-guard-2 "
               "(clasificador de inyección)"),
    "GROQ120": ("https://console.groq.com/docs/model/openai/gpt-oss-120b.md", "groq_120b_md",
                "Groq, ficha de gpt-oss-120b (descargada 10/12/2026): contexto 131 072, salida máx. 65 536, JSON Object y JSON "
                "Schema Mode, niveles de razonamiento low/medium/high"),
    "GROQSO": ("https://console.groq.com/docs/structured-outputs.md", "groq_structured_md",
               "Groq, Structured Outputs (descargada 10/12/2026): json_schema con strict:true usa decodificación restringida "
               "(«100% schema adherence») y está disponible para gpt-oss-20b y 120b; JSON Object Mode da JSON válido «though it "
               "may not match your schema»; recomiendan strict en producción"),
    "GPTOSS": ("https://arxiv.org/pdf/2508.10925", "pdf_gptoss",
               "OpenAI, gpt-oss-120b & gpt-oss-20b Model Card, arXiv 2508.10925 (08/08/2025), tabla 9: tasa de alucinación "
               "SimpleQA 0,782 (120b) y 0,914 (20b); PersonQA 0,491 y 0,532; peor que o4-mini; navegar reduce la alucinación"),
    "LOPEZLIRA": ("https://arxiv.org/abs/2304.07619", "arxiv_lopezlira",
                  "A. Lopez-Lira y Y. Tang, arXiv 2304.07619 v6 (28/10/2025): GPT-4 capta la reacción inicial «non-tradable» "
                  "(~90 % de aciertos cartera-día) y predice la deriva posterior, sobre todo en acciones pequeñas y malas "
                  "noticias; «Strategy returns decline as LLM adoption rises». Acciones, no cripto"),
    "IDER": ("https://arxiv.org/abs/2204.05781", "arxiv_ider",
             "D. Ider y S. Lessmann, arXiv 2204.05781 v3 (19/03/2023): el ajuste con etiquetas débiles mejora el valor "
             "predictivo de los rasgos de texto para rendimientos de criptomonedas (solo leído el resumen)"),
    "KAPOOR": ("https://arxiv.org/pdf/2207.07048", "pdf_leakage",
               "S. Kapoor y A. Narayanan, arXiv 2207.07048 (14/07/2022): taxonomía de fugas; [L1] falta de separación limpia "
               "entre entrenamiento y prueba; [L3.1] fuga temporal; [L3.2] falta de independencia entre muestras de "
               "entrenamiento y prueba, con validación por bloques como remedio"),
    "WCAG22": ("https://www.w3.org/TR/WCAG22/", "wcag22",
               "W3C, WCAG 2.2, W3C Recommendation 12 December 2024 (descargada 10/12/2026), texto normativo"),
    "APGTABS": ("https://www.w3.org/WAI/ARIA/apg/patterns/tabs/", "apg_tabs",
                "W3C WAI-ARIA APG, Tabs Pattern (descargada 10/12/2026): flechas entre pestañas; cada tab con aria-controls"),
}
INACCESIBLES = [
    {"url": "https://papers.ssrn.com/sol3/papers.cfm?abstract_id=3104816", "resultado": "HTTP 403 (antibots de SSRN) el "
     "10/12/2026, también tras reintentar a los 30 s; no se usa. En su lugar, arXiv 2207.07048"},
]


def f(k, extra=""):
    url, _, txt = F[k]
    return f"{url} — {txt}" + (f". {extra}" if extra else "")


NUEVAS = {  # id -> fuentes que se AÑADEN (las anteriores se conservan si no eran resúmenes sustituidos)
    "A3-I-002": [f("KAPOOR", "Aplica: bootstrap por días (no independencia)")],
    "A3-I-003": [f("KAPOOR", "Aplica: [L1] el modelo desplegado se ajusta con el holdout")],
    "A3-I-004": [f("KAPOOR", "Aplica: [L3.2] predicciones del mismo día/acontecimiento no independientes"),
                 f("LOPEZLIRA"), f("IDER")],
    "A3-I-005": [f("OWASP09", "Aplica: comunicar el riesgo; no presentar heurísticas como alarma")],
    "A3-I-006": [f("OWASP01"), f("GROQRL", "Alternativa: clasificador llama-prompt-guard-2 en lugar de la regex")],
    "A3-I-016": [f("OWASP09"), f("GPTOSS"), f("GROQSO", "Alternativa: json_schema strict con enums (tickers del universo)")],
    "A3-I-017": [f("GROQRL")],
    "A3-U-011": [f("WCAG22", "SC 1.4.3 (AA): 4,5:1, inactivos exentos; SC 1.4.1 (A) uso del color; SC 2.5.8 (AA): 24×24 "
                   "salvo excepciones de espaciado, equivalente, en línea… (las excepciones no se evaluaron caso a caso)")],
    "A3-U-012": [f("WCAG22", "SC 2.2.2 (nivel A): lo que se mueve > 5 s en paralelo con otro contenido necesita pausa"),
                 f("APGTABS")],
    "A3-U-013": [f("OWASP09", "Aplica: rotular el contenido de IA e informar de su fiabilidad donde se lee")],
    "A3-U-016": [f("WCAG22", "SC 1.4.10 Reflow (AA) se mide a 320 px CSS y EXCLUYE las tablas de datos: el desbordamiento "
                   "de las tablas Componentes y Cerradas es un problema de usabilidad, no un incumplimiento WCAG")],
    "A3-U-020": [f("OWASP09")],
}
# Citas que antes eran solo «resumen del buscador» y ahora están descargadas: se sustituyen.
SUSTITUIR = {
    "https://genai.owasp.org/llmrisk/llm01-prompt-injection/ (OWASP LLM01:2025; página NO descargada": None,
    "https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html": "https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html (Understanding, comprobada accesible el 10/12/2026; la norma citada es WCAG 2.2 de 12/12/2024)",
    "https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum": "https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum (HTTP 200 el 10/12/2026)",
    "https://www.w3.org/WAI/WCAG22/Understanding/pause-stop-hide": "https://www.w3.org/WAI/WCAG22/Understanding/pause-stop-hide (HTTP 200 el 10/12/2026)",
    "https://www.w3.org/WAI/ARIA/apg/patterns/tabs/": None,  # sustituida por APGTABS
    "https://arxiv.org/pdf/2508.10925 (OpenAI": None,          # sustituida por GPTOSS descargada
    "https://arxiv.org/abs/2304.07619 (Lopez-Lira": None,
    "https://en.wikipedia.org/wiki/Purged_cross-validation": "https://en.wikipedia.org/wiki/Purged_cross-validation (resumen del buscador, NO descargada; López de Prado 2018 cap. 7; SSRN inaccesible por 403)",
}


def actualizar(h):
    fu = []
    for x in h.get("fuentes") or []:
        cambio = next((k for k in SUSTITUIR if x.startswith(k)), None)
        if cambio is None:
            fu.append(x)
        elif SUSTITUIR[cambio]:
            fu.append(SUSTITUIR[cambio])
    for x in NUEVAS.get(h["id"], []):
        if x not in fu:
            fu.append(x)
    h["fuentes"] = fu
    return h


def leer(nombre):
    return [json.loads(l) for l in open(os.path.join(A3, nombre), encoding="utf-8") if l.strip()]


def escribir(nombre, filas):
    with open(os.path.join(A3, nombre), "w", encoding="utf-8") as fh:
        for x in filas:
            fh.write(json.dumps(x, ensure_ascii=False) + "\n")


a = [actualizar(h) for h in leer("hallazgos_3A.jsonl")]
b = [actualizar(h) for h in leer("hallazgos_3B.jsonl")]
escribir("hallazgos_3A.jsonl", a)
escribir("hallazgos_3B.jsonl", b)

# ---------------------------------------------------------------- fusión
por_id = {h["id"]: dict(h) for h in a + b}
FUSION = {  # principal: absorbidos
    "A3-I-005": ["A3-U-020"],   # el mismo índice noisy-OR «crítico» sin críticos (09/12: 85; 10/12: 81)
    "A3-U-002": ["A3-I-011"],   # el panel, la documentación y la configuración dicen que el cerebro decide
}
RELACIONADOS = {
    "A3-I-004": ["A3-U-013"], "A3-U-013": ["A3-I-004"],      # medición de la IA / presentación de sus posturas
    "A3-U-002": ["A3-U-010"], "A3-U-010": ["A3-U-002"],      # textos obsoletos
    "A3-I-015": ["A3-U-010"],
    "A3-I-001": ["A3-U-015"],                                # laboratorio viejo mostrado como sano
    "A3-I-010": ["A3-U-005"],                                # fuentes rotas sin vigilancia del Taller
    "A3-I-002": ["A3-U-002"],
}
ORDEN_SEV = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}
absorbidos = {x for v in FUSION.values() for x in v}
union = []
for h in a + b:
    if h["id"] in absorbidos:
        continue
    h = dict(h)
    if h["id"] in FUSION:
        otros = [por_id[x] for x in FUSION[h["id"]]]
        h["fusiona"] = FUSION[h["id"]]
        h["severidad"] = min([h["severidad"]] + [o["severidad"] for o in otros], key=ORDEN_SEV.get)
        for o in otros:
            h["ubicacion"] = h["ubicacion"] + [u for u in o["ubicacion"] if u not in h["ubicacion"]]
            h["evidencia"] += f" || Del hallazgo fusionado {o['id']} ({o['titulo']}): {o['evidencia']}"
            h["descripcion"] += f" || {o['id']}: {o['descripcion']}"
            h["solucion"] += f" || {o['id']}: {o['solucion']}"
            h["fuentes"] = h["fuentes"] + [x for x in o["fuentes"] if x not in h["fuentes"]]
        h["dependencias"] = (h.get("dependencias") or "") + f" Fusiona {', '.join(FUSION[h['id']])} (mismo problema visto en 3A y 3B)."
    if h["id"] in RELACIONADOS:
        h["relacionados"] = RELACIONADOS[h["id"]]
    union.append(h)
escribir("hallazgos_A3.jsonl", union)

# ---------------------------------------------------------------- registro de fuentes consultadas
reg = []
for k, (url, carpeta, txt) in F.items():
    ruta = os.path.join(DESC, carpeta, "pagina") if DESC else ""
    sha = hashlib.sha256(open(ruta, "rb").read()).hexdigest() if ruta and os.path.exists(ruta) else None
    reg.append({"clave": k, "url": url, "http": 200, "fecha": "2026-12-10", "sha256": sha, "resumen_usado": txt})
json.dump({"descargadas": reg, "inaccesibles": INACCESIBLES,
           "solo_resumen_buscador": ["grafana.com", "playwright.dev", "gitcode.com (FreqUI)", "docs.python.org", "pypi.org/defusedxml",
                                     "apps.dtic.mil (Gneiting y Raftery 2007)", "hackerone.com", "cloudsecurityalliance.org",
                                     "link.springer.com", "en.wikipedia.org", "interactivebrokers.com"]},
          open(os.path.join(A3, "resultados", "A3_fuentes_consultadas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"3A {len(a)} · 3B {len(b)} · unión {len(union)} (fusionados {sorted(absorbidos)})")
