"""Genera auditor1/hallazgos_1B.jsonl (se va ampliando por partes)."""
import json

OUT = "/home/user/bot-ballenas/auditoria_integral_2026-12/auditor1/hallazgos_1B.jsonl"
S = "auditoria_integral_2026-12/auditor1/"
PINE = "roan-maverick/tradingview-mathematical-indicator@8a53719:mathematical-indicator.pine"
G_SES = "https://www.tradingview.com/pine-script-docs/concepts/sessions/ (vía resultado de búsqueda; el dominio no era accesible desde la sesión)"
G_REP = "https://www.tradingview.com/pine-script-docs/concepts/repainting/ (vía resultado de búsqueda)"
G_HL = "https://hyperliquid.gitbook.io/hyperliquid-docs/trading/liquidations (vía resultado de búsqueda; el dominio no era accesible desde la sesión)"

H = []


def h(**k):
    base = {"auditor": "A1", "confianza": "alta", "complejidad": "baja", "urgencia": "cuando_se_pueda",
            "efectos_secundarios": "ninguno conocido", "dependencias": "ninguna", "fuentes": [],
            "impacto_operativo": "ninguno inmediato (simulado)", "alternativas": "—"}
    base.update(k)
    orden = ["id", "titulo", "auditor", "categoria", "severidad", "confianza", "verificacion", "componente", "ubicacion",
             "descripcion", "evidencia", "reproduccion", "esperado", "observado", "causa_raiz", "impacto_tecnico",
             "impacto_financiero", "impacto_operativo", "solucion", "alternativas", "efectos_secundarios", "dependencias",
             "complejidad", "urgencia", "pruebas_necesarias", "criterios_aceptacion", "fuentes"]
    H.append({c: base.get(c, "") for c in orden})


h(id="A1-G-101",
  titulo="El TMI (Pine y capa A) decide al cierre de la vela si la mecha llegó antes que la rotura: la mitad de las ejecuciones reales serían operaciones que el indicador no registra",
  categoria="estrategia", severidad="P2", verificacion="evidencia_parcial",
  componente="agresiva/tmi/indicador.py (capa A) y ejecucion.py (capa B); Pine líneas 965-1044",
  ubicacion=[PINE + ":965-1044", "agresiva/tmi/indicador.py:425-470", "agresiva/tmi/ejecucion.py:178-300"],
  descripcion="dipFirst = wickSeen or (wickNow and open<trig) se evalúa con la vela ya cerrada: si en una misma vela hay mecha de 'rubber band' y rotura del disparo, el Pine supone que la mecha fue primero. Una orden stop real se llena durante la vela, antes de saber si el Pine la anulará por 'nipple wick'. La capa A reproduce esto fielmente (es la definición del Pine), así que su R (−0,129) usa información posterior al llenado; la capa B lo ejecuta de verdad y la mitad de sus operaciones son 'divergentes'.",
  evidencia="tmi_historia.json completo (scratchpad/tmi): capa B al_armar 2 769 operaciones, 1 381 divergentes (1 171 'cierre_divergente'), −0,49 R; tras_mecha 150 operaciones −0,318 R (IC95 −0,48..−0,15); capa A −0,129 R. Mi implementación independiente reproduce la capa A operación a operación (resultados/1B_paridad_tmi_190.json).",
  reproduccion="python scripts/1B_comparar_paridad.py <tmi_historia.json> <velas bn> salida.json nuevo <monedas>; leer cerradas_b de tmi_historia.json (campo divergente).",
  esperado="Que las cifras 'del indicador' que se muestran sean ejecutables o estén etiquetadas como teóricas con look-ahead dentro de la vela.",
  observado="La capa A/registro del Pine sobrestima lo ejecutable (−0,13 R teórico frente a −0,49 R ejecutable).",
  causa_raiz="Semántica del Pine: la condición de entrada depende del orden intrabar, que no se conoce hasta el cierre.",
  impacto_tecnico="Sesgo optimista de la capa A frente a la capa B.",
  impacto_financiero="Ninguno real (paper). En el backtest del bot, la diferencia A−B es ≈ 0,36 R por operación (cifras del bot).",
  solucion="Mantener la capa B como la única medida de rentabilidad; etiquetar la capa A como 'teórica, mira dentro de la vela' en panel e informes. Cualquier variante (p. ej. tras_mecha) debe ir como experimento SEPARADO, sin tocar el preset ORIGINAL.",
  pruebas_necesarias="Prueba que compruebe que el panel nunca presenta la R de la capa A como resultado operable.",
  criterios_aceptacion="Panel e informe distinguen capa A (teórica) y B (ejecutable).",
  fuentes=[PINE, G_REP])

h(id="A1-G-102",
  titulo="Capa B del TMI: la comprobación de liquidación (0,8/apal) ignora el margen de mantenimiento y no se simula la liquidación; hoy sin efecto",
  categoria="riesgo", severidad="P3", verificacion="reproducido",
  componente="agresiva/tmi/ejecucion.py:_tamano",
  ubicacion=["agresiva/tmi/ejecucion.py:152-172"],
  descripcion="El bucle 'while apal > 1 and 1/apal*0.8 <= stop_frac' supone que la liquidación está a ~1/apal del precio. En Hyperliquid, con margen aislado, está a (1/apal − mmr)/(1 − mmr·lado) con mmr = 1/(2·apal_max). Además CuentaTMI no tiene precio de liquidación.",
  evidencia="En las 2 769 operaciones de la capa B (tmi_historia.json), en el peor caso mmr = 1/(2·apal): 0 operaciones con el stop más allá de la liquidación; la distancia al stop tiene p50 0,56 %, p99 2,5 % y máximo 6,8 %, frente al 5 % de 10× con apal_max 10.",
  reproduccion="Script en línea del informe (apartado 2.6): stop_frac = riesgo_usd/(sz0·entrada) frente a 1/(2·apal).",
  esperado="Comprobación con la fórmula de Hyperliquid (como agresiva/logica.precio_liquidacion).",
  observado="Aproximación sin mmr; comentario engañoso.",
  causa_raiz="Simplificación al escribir la capa B.",
  impacto_tecnico="Ninguno con los stops actuales (stops de vela de 15 min, cortos).",
  impacto_financiero="Ninguno medido.",
  solucion="Usar logica.precio_liquidacion con apal_max de la moneda y exigir liq más allá del stop con margen; o simular la liquidación en CuentaTMI.",
  pruebas_necesarias="Prueba con una moneda de 3× y un stop del 6 %.",
  criterios_aceptacion="Ninguna orden con la liquidación antes del stop.",
  fuentes=[G_HL])

h(id="A1-G-103",
  titulo="tmi_historia: caida_max_pct de la capa B (182,8 %) se calcula sobre la curva acumulada con reinicios tras quiebra",
  categoria="observabilidad", severidad="P3", verificacion="analisis_estatico",
  componente="agresiva/tmi/historia.py:informe_b",
  ubicacion=["agresiva/tmi/historia.py:182-214"],
  descripcion="Tras una quiebra la cuenta se reinicia y la curva sigue acumulando: la caída máxima resultante pasa del 100 % y no se puede leer como caída de una cuenta.",
  evidencia="tmi_historia.json (raíz): capa_b.caida_max_pct = 182,84 con 2 quiebras.",
  reproduccion="Leer tmi_historia.json → capa_b.",
  esperado="Caída máxima por etapa (entre reinicios) y número de quiebras por separado.",
  observado="Una sola cifra > 100 %.",
  causa_raiz="La curva no se parte por etapas.",
  impacto_tecnico="Métrica engañosa en el panel/informe.",
  impacto_financiero="Ninguno.",
  solucion="Calcular la caída por etapa y mostrar el número de quiebras aparte.",
  pruebas_necesarias="Prueba con dos etapas sintéticas.",
  criterios_aceptacion="caida_max_pct ≤ 100 % por etapa.")

h(id="A1-G-104",
  titulo="Analista del TMI: rr_objetivo se mide desde el cierre y con el techo siguiente, no desde la entrada/1R como el Pine; parte de las 'divergencias' son un artefacto",
  categoria="observabilidad", severidad="P3", verificacion="analisis_estatico",
  componente="agresiva/tmi/analista.py",
  ubicacion=["agresiva/tmi/analista.py"],
  descripcion="El analista determinista anota divergencias cuando el RR al objetivo es bajo; lo calcula con el precio de cierre de la vela y next_ceiling desde ahí, mientras que el Pine fija el objetivo como el primer nivel más allá de 1R − 0,02R desde el precio de llenado. Las dos medidas no son comparables.",
  evidencia="Lectura de analista.py (rr_objetivo) frente al Pine 994-1007.",
  reproduccion="Lectura de código.",
  esperado="Medir el RR con la misma definición que el Pine (entrada, stop y tgt del paquete).",
  observado="Medida distinta; las divergencias no indican un fallo del indicador.",
  causa_raiz="Diseño del analista.",
  impacto_tecnico="Ruido en registro/tmi_analista.jsonl.",
  impacto_financiero="Ninguno (no veta).",
  solucion="Usar trade.entry, trade.stop y trade.target del paquete.",
  pruebas_necesarias="Prueba con un paquete conocido.",
  criterios_aceptacion="Sin divergencias por RR cuando el paquete cumple el Pine.",
  fuentes=[PINE])

if __name__ == "__main__":
    with open(OUT, "w") as fh:
        for x in H:
            fh.write(json.dumps(x, ensure_ascii=False) + "\n")
    print(len(H), "hallazgos")
