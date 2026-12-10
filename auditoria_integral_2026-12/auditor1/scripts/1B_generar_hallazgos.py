"""Genera auditor1/hallazgos_1B.jsonl (se va ampliando por partes)."""
import json

OUT = "/home/user/bot-ballenas/auditoria_integral_2026-12/auditor1/hallazgos_1B.jsonl"
S = "auditoria_integral_2026-12/auditor1/"
PINE = "roan-maverick/tradingview-mathematical-indicator@8a53719:mathematical-indicator.pine"
G_SES = "https://www.tradingview.com/pine-script-docs/concepts/sessions/ (leída directamente el 10/12/2026)"
G_REP = "https://www.tradingview.com/pine-script-docs/concepts/repainting/ (leída directamente el 10/12/2026)"
G_EXE = "https://www.tradingview.com/pine-script-docs/language/execution-model/ (leída directamente el 10/12/2026)"
G_HL = "https://hyperliquid.gitbook.io/hyperliquid-docs/trading/liquidations (leída directamente el 10/12/2026)"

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
  fuentes=[PINE, G_REP, G_EXE])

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

h(id="A1-G-105",
  titulo="Agresiva v5: la señal ruptura_15m (largos, stop ≥ 2 %) no tiene ventaja neta de costes; negativa en 2025 y 2026",
  categoria="estrategia", severidad="P2", verificacion="reproducido",
  componente="agresiva/logica.py (_ruptura, detectar_en, plan, avanzar)",
  ubicacion=["agresiva/logica.py:56-84", "agresiva/logica.py:142-153", "agresiva/logica.py:186-209", "agresiva/logica.py:486-530"],
  descripcion="Backtest independiente (sin importar agresiva/), 214 monedas de Binance 15 min 2023-01-01..2026-12-05, universo diario de las 25 de más volumen de los 7 días previos con ≥ 20 M$/día, entrada a la apertura siguiente + 0,05 %, comisiones 0,045/0,015 %, mismos objetivos y stop a la entrada. v5 = 14 710 señales: −0,033 R (IC95 bootstrap por días −0,054..−0,013); antes de costes +0,032 R (IC +0,012..+0,052). Por año: 2023 +0,008 (inconcluyente), 2024 −0,023 (inconcluyente), 2025 −0,057 y 2026 −0,059 (negativas). Sin filtros: −0,134 R (186 058). Con costes ×2: −0,100 R.",
  evidencia="resultados/1B_backtest_agresiva.json (claves v5, v5_por_anio, v5_costes, sin_filtros); scripts/1B_backtest_agresiva.py y 1B_analisis_backtest_agresiva.py. En vivo v5: +0,026 R en 42 operaciones (IC −0,26..+0,31, 7 días), compatible con el backtest.",
  reproduccion="python scripts/1B_backtest_agresiva.py <velas bn> bt.json 1 && python scripts/1B_analisis_backtest_agresiva.py bt.json salida.json <dir_hl1d>",
  esperado="Una regla operada con riesgo del 5 % debería tener R neto > 0 con IC por encima de 0 fuera de muestra.",
  observado="R neto < 0 con IC por debajo de 0 en el total y en los dos últimos años; la ventaja bruta (≈ 0,03 R) es la mitad de los costes (≈ 0,065 R).",
  causa_raiz="Señal de momento a 15 min con ventaja bruta mínima; los costes de ida y vuelta (≈ 0,13 % del nocional) son ≈ 0,05–0,07 R con stops de 2–3 %.",
  impacto_tecnico="El experimento mide un estilo sin ventaja.",
  impacto_financiero="Simulado: pérdida esperada ≈ 0,033 R × 5 % ≈ 0,17 % de la cuenta por operación (estimado). En real sería pérdida segura a medio plazo.",
  impacto_operativo="Quiebras y reinicios manuales esperables (ver A1-G-113).",
  solucion="No llevar a real. Si se quiere seguir midiendo, hacerlo con riesgo pequeño y comparar siempre con los controles (A1-G-107). Cualquier nueva regla, prerregistrada y validada fuera de muestra.",
  alternativas="Apagar la cuenta agresiva o dejarla solo en modo referencia (sin cuenta).",
  urgencia="antes_de_real", complejidad="baja",
  pruebas_necesarias="Repetir el backtest con datos de Hyperliquid y el universo de vivo (A1-G-106).",
  criterios_aceptacion="Ninguna regla de la agresiva pasa a real sin R neto > 0 con IC > 0 fuera de muestra y prerregistro.",
  fuentes=["audit/agresiva/ESTUDIO_2021_2026.md (llega a la misma conclusión: 'pierde menos, NO gana')"])

h(id="A1-G-109",
  titulo="Reglas v3/v4/v5 elegidas mirando todo el periodo y con muestras en vivo pequeñas (retroceso n = 24): sesgo de selección; el método de filtrar no mejora fuera de muestra",
  categoria="validacion", severidad="P3", verificacion="reproducido",
  componente="agresiva/logica.py (excluir_regla_lado, stop_min_operar_pct, reglas_archivadas); audit/agresiva/estudio/",
  ubicacion=["agresiva/logica.py:56-84", "agresiva/cuenta.py:CAMBIOS_V3..V5"],
  descripcion="Los filtros v4 se eligieron con 2021-2026 (el propio informe lo reconoce, RA-04). La v5 archivó retroceso_15m con 24 operaciones en vivo (−0,184 R, inconcluyente). Mi walk-forward del procedimiento 'elegir lado y stop mínimo con los años anteriores' da fuera de muestra: 2024 elige largos con stop ≥ 2,4 % (+0,006 R, inconcluyente); 2025 y 2026 ver resultados/1B_backtest_agresiva.json (walk_forward).",
  evidencia="resultados/1B_backtest_agresiva.json → walk_forward; resultados/1B_vivo_agresiva.json → por_regla_lado.",
  reproduccion="scripts/1B_analisis_backtest_agresiva.py",
  esperado="Reglas fijadas antes de ver los datos de prueba; decisiones en vivo con n suficiente.",
  observado="Filtros elegidos con todo el periodo; decisión de v5 con n = 24.",
  causa_raiz="Iteración rápida sobre la misma historia y sobre pocos días en vivo.",
  impacto_tecnico="Las cifras 'v4/v5 pierden poco' son optimistas.",
  impacto_financiero="Ninguno directo (simulado).",
  solucion="Prerregistrar cualquier cambio de reglas de la agresiva (como preregistro.py) y juzgarlo con datos posteriores.",
  pruebas_necesarias="—", criterios_aceptacion="Cada versión de reglas con fecha de registro y juicio solo con datos posteriores.")

h(id="A1-G-110",
  titulo="Stop: el filtro 'stop ≥ 2 %' y el techo del 3 % se contradicen; en vivo 30 de 42 operaciones v5 llevan el stop recortado a 3 % (dentro de 1,5 ATR)",
  categoria="estrategia", severidad="P3", verificacion="evidencia_parcial",
  componente="agresiva/logica.py:plan, detectar_en",
  ubicacion=["agresiva/logica.py:260-263", "agresiva/logica.py:186-209"],
  descripcion="stop_pct = clamp(1,5·ATR/precio, 0,8, 3). El filtro v4 selecciona monedas con ATR alto (stop ≥ 2 %) y el techo de 3 % estrecha el stop de las más volátiles por debajo de 1,5 ATR, justo donde el ruido es mayor. En el backtest la banda 2,5-3 % es la menos mala (−0,014 R frente a −0,056 R en 2-2,5 %), así que no hay daño medido.",
  evidencia="resultados/1B_vivo_agresiva.json (stop_pct = 3,0 en 30/42 v5); resultados/1B_backtest_agresiva.json → por_lado_banda_anio.",
  reproduccion="Contar stop_pct == 3.0 en las filas v5.",
  esperado="Una definición de stop coherente (o el techo explícitamente justificado).",
  observado="Dos reglas que tiran en sentidos opuestos.",
  causa_raiz="El techo del 3 % viene de la v1 (estilo de los canales); el filtro de 2 % se añadió en la v4.",
  impacto_tecnico="Bajo; la banda recortada no rinde peor en la historia.",
  impacto_financiero="No medido aparte.",
  solucion="Documentar el techo o medir en el backtest la variante sin techo (stop = 1,5 ATR) con las mismas entradas.",
  pruebas_necesarias="Backtest de la variante sin techo.", criterios_aceptacion="Decisión documentada con cifras.")

h(id="A1-G-111",
  titulo="Agresiva: el apalancamiento no se comprueba contra el stop; con maxLeverage 20 (SOL, XRP) la liquidación (≈ 2,56 %) llega antes que un stop de 2,56-3 %",
  categoria="riesgo", severidad="P3", verificacion="reproducido",
  componente="agresiva/logica.py:apal_tramos, tamano_agresiva, precio_liquidacion",
  ubicacion=["agresiva/logica.py:271-303", "agresiva/logica.py:319-332"],
  descripcion="apal = min(20, maxLeverage, tramo) sin mirar la distancia al stop. Con mmr = 1/(2·maxLev) = 2,5 % y apal 20, liq = e·(1 − 0,025/0,975) ≈ −2,56 % (largo). Un stop del 2,6-3 % queda detrás. La liquidación por el libro conserva el margen sobrante (pérdida parecida a la del stop), pero corta operaciones que podrían recuperarse. Fórmula comprobada algebraicamente frente a la de la documentación de Hyperliquid.",
  evidencia="meta pública de Hyperliquid (09-10/12/2026): maxLeverage 20 = SOL y XRP, 25 = ETH, 40 = BTC. En vivo: 22 piernas con apal 20 (todas v1-v2 con stop 0,8 % salvo SOL v5 con stop 2,03 %); 0 liquidaciones; distancia mínima a liq 2,43 %.",
  reproduccion="precio_liquidacion(1, e, 20, 20) frente a plan(...)['stop'] con ATR alto.",
  esperado="Bajar el apalancamiento hasta que la liquidación quede más allá del stop (como hace la capa B del TMI, aunque esa con una aproximación).",
  observado="Sin comprobación.",
  causa_raiz="Diseño 'copiar el apalancamiento de los canales'.",
  impacto_tecnico="Operaciones cortadas por liquidación en monedas de 20×.",
  impacto_financiero="Bajo (0 casos en vivo).",
  solucion="En tamano_agresiva, reducir apal mientras |liq − e| ≤ distancia al stop × 1,1.",
  pruebas_necesarias="Prueba con SOL (maxLev 20) y stop 2,9 %.", criterios_aceptacion="Ninguna pierna con liq antes del stop.",
  fuentes=[G_HL])

h(id="A1-G-112",
  titulo="vela_disparo toma el extremo MENOS adverso entre Hyperliquid y Binance: con diferencia de base persistente, los stops de un lado se disparan de menos (hipótesis)",
  categoria="ejecucion", severidad="P3", verificacion="hipotesis",
  componente="agresiva/logica.py:vela_disparo; agresiva/motor.py:_gestionar",
  ubicacion=["agresiva/logica.py:362-375", "agresiva/motor.py:287-305"],
  descripcion="Para un largo, l = min(max(l_HL, l_Binance), o, c). Si Binance cotiza sistemáticamente por encima de Hyperliquid, el mínimo de Binance casi nunca llega al stop y el stop solo salta cuando también lo hace en Binance. El precio de marca de Hyperliquid combina oráculo, libro propio y bolsas externas, así que la aproximación es razonable, pero el sesgo depende de la base de cada moneda y no está medido.",
  evidencia="Lectura de código. No medible desde esta sesión: Binance devuelve 'restricted location'.",
  reproduccion="En el PC del bot: comparar, para cada stop en vivo, la vela 1 min de HL, la de Binance y el markPx histórico.",
  esperado="Estimación medida del sesgo.", observado="Sin medir.",
  causa_raiz="Aproximación del precio de marca.", impacto_tecnico="Posible optimismo del simulado en stops.",
  impacto_financiero="Desconocido; probablemente pequeño.",
  solucion="Registrar markPx de Hyperliquid (metaAndAssetCtxs) en cada pasada y comparar con vela_disparo.",
  pruebas_necesarias="Comparación sobre 1 semana de datos.", criterios_aceptacion="Sesgo medido < 0,02 R por operación.",
  fuentes=[G_HL])

h(id="A1-G-113",
  titulo="Riesgo del 5 % por operación con R ≤ 0: quiebra casi segura en meses (Monte Carlo 43 % a 90 días y 98,7 % a 365 días); incluso con R = 0 exacto, 69 % a 365 días",
  categoria="riesgo", severidad="P3", verificacion="reproducido", urgencia="antes_de_real",
  componente="agresiva/logica.py:CFG_DEFECTO (riesgo_pct 5, apalancamiento 20); agresiva/cuenta.py (frenos)",
  ubicacion=["agresiva/logica.py:56-84", "agresiva/cuenta.py:110-147"],
  descripcion="Cuenta simulada con las operaciones v5 del backtest, cupo de 3, riesgo sobre el saldo realizado y los frenos del bot (15 % diario, pausa al −50 %, quiebra < 10 %). Monte Carlo remuestreando días (bloques de 1 y de 5 días, 2 000 réplicas). Con riesgo 5 %: P(quiebra) 0,7 % a 30 días, 43 % a 90, 84 % a 180 y 98,7 % a 365; mediana final a 90 días 0,16 × el saldo. Con 2 %: 0,2 % a 90 días y 65 % a 365. La historia real 2024, 2025 y 2026 quiebra a los 110-190 días con 5 %.",
  evidencia="resultados/1B_backtest_agresiva.json → monte_carlo_v5, monte_carlo_v5_centrado_en_0, cuenta_v5_por_anio. El backtest del bot (agresiva_historia.json, 120 días, v4) da 29,9 % de quiebra en 121 días: mismo orden.",
  reproduccion="scripts/1B_analisis_backtest_agresiva.py",
  esperado="Si el objetivo es 'ver si el estilo es viable', saber de antemano que la quiebra es lo esperable.",
  observado="La agresiva lleva −30 % de caída máxima en 15 días (panel 09/12).",
  causa_raiz="Riesgo alto, varias operaciones al día y R ≤ 0: la varianza y la deriva negativa se componen.",
  impacto_tecnico="Quiebras y reinicios manuales.",
  impacto_financiero="Ninguno (simulado). En real: pérdida casi segura del capital asignado.",
  impacto_operativo="La cuenta pasará a 'quebrada' y exigirá --reiniciar.",
  solucion="Mantenerla solo en simulado y no llevarla nunca a real; si se reduce el riesgo, documentarlo como versión nueva.",
  pruebas_necesarias="—", criterios_aceptacion="Ninguna versión con riesgo ≥ 2 % y R ≤ 0 pasa a real.")

h(id="A1-G-114",
  titulo="TMI: la paridad con TradingView no está demostrada; la réplica en Python sí coincide con una implementación independiente (10 267 de 10 267 operaciones)",
  categoria="validacion", severidad="P3", verificacion="reproducido",
  componente="agresiva/tmi/indicador.py, pine.py, paridad.py",
  ubicacion=["agresiva/tmi/paridad.py", "agresiva/tmi/indicador.py:292-560", "audit/agresiva/tmi/PARIDAD.md"],
  descripcion="Mi implementación propia desde el Pine (sin importar agresiva/tmi) reproduce operación a operación las 10 267 operaciones de la capa A en 190 monedas (horas, precios, R y motivo). El criterio de empate de pivotes no cambia nada en 20 monedas; ZonaFija = zoneinfo en 2023-2026. Queda sin medir contra TradingView: datos de marcos superiores nativos frente a agregados, historia/calentamiento (TradingView ve toda la historia; el backtest desde 2023-01-01 y el vivo ~400 días de diarias y ~50 días de 15 min).",
  evidencia="resultados/1B_paridad_tmi_190.json, 1B_paridad_tmi_empate_estricto.json, 1B_paridad_mutaciones.json.",
  reproduccion="scripts/1B_comparar_paridad.py, 1B_mutaciones_paridad.py, 1B_zonafija_vs_zoneinfo.py",
  esperado="Comparación con un export de TradingView (paridad.py --csv).",
  observado="paridad.py nunca ejecutado contra TradingView.",
  causa_raiz="Falta el export.", impacto_tecnico="Riesgo residual bajo-medio en la equivalencia con el indicador original.",
  impacto_financiero="Ninguno (paper).",
  solucion="Exportar desde TradingView 2-3 meses de BINANCE:XXXUSDT.P en 15 min con los plots del indicador y ejecutar paridad.py.",
  pruebas_necesarias="paridad.py con el CSV.", criterios_aceptacion="≥ 99 % de velas con el mismo sesgo/estado y mismas operaciones.",
  fuentes=[PINE, G_SES, G_REP])

h(id="A1-G-115",
  titulo="TMI en vivo con historia corta: niveles de 15 min/1 h solo desde ~50 días y escalera semanal hecha con diarias de Hyperliquid; el vivo no reproduce el backtest",
  categoria="datos", severidad="P3", verificacion="analisis_estatico",
  componente="agresiva/tmi/vivo.py",
  ubicacion=["agresiva/tmi/vivo.py"],
  descripcion="MotorTMI siembra D/W/4H/1H y repasa 15 min desde un lunes dentro de las últimas 4 800 velas. Como los niveles persisten hasta romperse (y se guardan 3 por marco y lado), un nivel anterior al repaso que siga vivo en el backtest no existe en vivo, y las sesiones de los primeros días pueden diferir. No he medido cuánto (haría falta correr el indicador con historia completa y con historia cortada sobre las mismas velas).",
  evidencia="Lectura de vivo.py (inicio_repaso, VELAS_D/H/O, semanas()).",
  reproduccion="—", esperado="Medir la divergencia historia completa/cortada.", observado="Sin medir.",
  causa_raiz="Límite de 5 000 velas de candleSnapshot.", impacto_tecnico="Diferencias vivo/backtest.",
  impacto_financiero="Ninguno (paper, 0 operaciones).",
  solucion="Prueba: correr Indicador con la historia completa de Binance y con la cortada a 50 días y contar operaciones distintas en las semanas siguientes.",
  pruebas_necesarias="La descrita.", criterios_aceptacion="Divergencia medida y documentada.")

h(id="A1-G-106",
  titulo="Agresiva: los backtests miden un universo distinto del que se opera (20-25 monedas por volumen de Binance frente a 9 de Hyperliquid); en el universo real la v5 es peor (−0,055 R) y no tiene ni ventaja bruta",
  categoria="validacion", severidad="P3", verificacion="reproducido",
  componente="agresiva/historia.py (universo_por_dia) frente a agresiva/motor.py (_leer_mercado, volumen_min_usd con dayNtlVlm)",
  ubicacion=["agresiva/historia.py:88-180", "agresiva/motor.py:213-231", "agresiva/logica.py:56-84"],
  descripcion="historia.py elige cada día las --monedas (20) de más volumen de BINANCE de los 7 días anteriores; el motor en vivo usa el volumen nocional de HYPERLIQUID (dayNtlVlm) con el mínimo de 20 M$, que hoy deja 9 monedas (BTC, ETH, HYPE, ZEC, SOL, ENA, NEAR, XRP, STRK). Las cifras del backtest (y las de la decisión v4/v5) no corresponden al universo operado.",
  evidencia="resultados/1B_backtest_agresiva.json: con el universo de HL rehecho con velas diarias públicas de HL (top 25 con notional del día anterior ≥ 20 M$; media 8,9 monedas/día) la v5 da −0,055 R (n 5 300, 707 días, IC95 por días −0,086..−0,025), bruto +0,011 (IC −0,020..+0,040, inconcluyente); por año 2024 −0,001, 2025 −0,085, 2026 −0,063. Con el universo de Binance (25): −0,033 R, bruto +0,032 (IC +0,012..+0,052). En vivo: latencia media 6,0 s por el barrido de 9 monedas (resultados/1B_vivo_agresiva.json).",
  reproduccion="python scripts/1B_bajar_hl1d.py <dir>; python scripts/1B_analisis_backtest_agresiva.py bt_agresiva.json salida.json <dir_hl1d>",
  esperado="Que el backtest use la misma regla de universo que el vivo (volumen de Hyperliquid) o que lo declare y lo mida aparte.",
  observado="Universo de Binance en historia.py y en el estudio 2021-2026.",
  causa_raiz="Historia larga de velas solo en Binance; el universo de HL no se reconstruyó.",
  impacto_tecnico="Sobreestimación de la señal en el backtest (≈ 0,02 R por operación según mi reproducción).",
  impacto_financiero="Ninguno real (simulado).",
  solucion="Añadir a historia.py la opción de universo por volumen de Hyperliquid (candleSnapshot 1d, público) y mostrar ambas cifras en el panel.",
  pruebas_necesarias="Prueba de universo_por_dia con volúmenes de HL sintéticos.",
  criterios_aceptacion="agresiva_historia.json indica el universo usado y da la cifra con el universo de HL.",
  fuentes=[])

h(id="A1-G-107",
  titulo="Agresiva: los controles no miden la señal: la gemela solo separa el tamaño y las piernas de referencia solo los filtros; falta control de dirección y de entrada al azar (mis controles: el lado contrario rinde igual que la señal)",
  categoria="validacion", severidad="P3", verificacion="reproducido",
  componente="agresiva/cuenta.py (gemela, referencias), agresiva/logica.py (detectar_referencia)",
  ubicacion=["agresiva/cuenta.py:152-263", "agresiva/logica.py:186-209"],
  descripcion="La gemela usa las mismas entradas, stops y objetivos: su R por señal es idéntica a la de la agresiva (v5 en vivo: +0,026 en las dos), así que no dice nada de la calidad de la señal. Las piernas de referencia (ruptura sin filtros) miden lo que aportan los filtros, no la ruptura. No hay control de dirección (lado contrario o al azar) ni de momento (entrada al azar).",
  evidencia="resultados/1B_backtest_agresiva.json (v5, 14 710 señales): señal −0,033 R; lado contrario −0,018 (IC −0,037..+0,001); lado al azar −0,023; resultados/1B_control_incondicional.json: entrada al azar sin condicionar (cualquier vela de la misma moneda en el universo, mismo stop) −0,096 (IC −0,115..−0,077). Lectura: el momento de la ruptura aporta ≈ +0,06 R frente al azar, pero la dirección no aporta nada; nada cubre los costes. Aviso: mis controles 'mismo día' (+0,102) y '7 días previos' (+0,039) están sesgados al alza (condicionados a la ruptura) y no se usan.",
  reproduccion="python scripts/1B_backtest_agresiva.py <velas> bt.json; python scripts/1B_control_incondicional.py <velas> bt.json salida.json",
  esperado="Una pierna de referencia con el lado contrario (o al azar) y otra con entrada en una vela al azar, con la misma salida, para medir en vivo si la señal predice la dirección.",
  observado="Solo gemela (tamaño) y referencia sin filtros.",
  causa_raiz="Diseño del experimento centrado en el apalancamiento.",
  impacto_tecnico="El experimento no puede distinguir 'señal' de 'volatilidad + salida'.",
  impacto_financiero="Ninguno (simulado).",
  solucion="Añadir piernas de referencia 'lado contrario' y 'entrada al azar' (solo miden, 1×), como experimento aparte que no cambie las reglas v5.",
  pruebas_necesarias="Prueba de que las referencias nuevas no abren piernas operadas ni cambian la huella.",
  criterios_aceptacion="El panel muestra señal frente a lado contrario y frente a azar con IC.",
  fuentes=[])

if __name__ == "__main__":
    H.sort(key=lambda x: x["id"])
    with open(OUT, "w") as fh:
        for x in H:
            fh.write(json.dumps(x, ensure_ascii=False) + "\n")
    print(len(H), "hallazgos")
