# 03 · Auditoría de IA, datos y producto (Auditor 3)

## 0. Ficha del informe

| Campo | Valor |
|---|---|
| Código auditado | `8c7a665` (el HEAD `6f45f48` solo añade inventario y evidencias) |
| Fechas | 09/12/2026 a 10/12/2026 |
| Partes | **3A**: IA, cerebro de decisión, fuentes de datos y noticias. **3B**: producto, UX/UI y recorridos de punta a punta |
| Fuentes de detalle | `auditor3/informe_3A.md` e `informe_3B.md`. Este documento las une sin suavizar sus conclusiones |
| Hallazgos | `auditor3/hallazgos_A3.jsonl`: **37** (17 de 3A + 22 de 3B − 2 fusionados): **0 P0 · 1 P1 · 10 P2 · 26 P3** |
| Cobertura | `auditor3/cobertura_A3.tsv` (58 filas) |
| Datos | Repositorio, foto del 29/11/2026. Panel en vivo `https://bot.kreatyalabs.com`, solo GET, los días 09/12 (10:50 UTC) y 10/12 (06:21–12:43 UTC) |
| Hyperliquid | Solo `POST /info` público |

**Independencia:**

- `inteligencia.py`, `noticias_ia.py` y el analista del TMI los escribió el mismo asistente que coordina la auditoría.
- Por eso se revisaron con más escepticismo, y nada de `inteligencia_mercado/INFORME.md` se dio por bueno sin comprobarlo
  en el código o en los datos.
- No se leyó nada de `auditor1/` ni de `auditor2/`.

**Seguridad durante la auditoría:**

- Sin órdenes, sin llamadas a Groq ni a ningún otro LLM, sin secretos y sin tocar git ni el código.
- En el panel en vivo, todo lo que no fuera GET se abortó con `page.route`: 0 peticiones abortadas y ningún botón pulsado.

**Tipos de evidencia** (sección 9): **R** = reproducido, **E** = análisis estático, **P** = evidencia parcial,
**H** = hipótesis.

---

## 1. Resumen ejecutivo

1. **Ninguna IA ni ningún modelo decide hoy operaciones (E).**
   - El cerebro ridge, la memoria por vecinos y las ballenas solo miden (ADR-001, P01-T03 y P01-T08).
   - La IA de noticias (Groq) y la inteligencia de mercado corren en el proceso del panel y nadie las lee para decidir.
   - `analista_ia.py` está archivado y nadie lo importa.
   - El analista del TMI es determinista y solo anota.
   - Lo que decide es determinista: estado de la estrategia (configuración), liga, régimen de BTC, mercados del piloto,
     bloqueos, dimensionado y límites agregados.
   - Ningún filtro de noticias toca las estrategias ni el TMI.
2. **Lo más grave (P1, R): el laboratorio semanal está roto.**
   - `laboratorio.con_aprendizaje` llama a `Memoria.valorar`, que P01-T08 retiró (30/11), y aborta con `AttributeError`.
   - En vivo no hay laboratorio desde el 29/11.
   - El modelo del cerebro **caduca el 13/12/2026 a las 08:53 UTC**; desde entonces se abstendrá en todo.
   - La agenda no reintenta y ninguna prueba cubre ese camino (A3-I-001).
3. **El cerebro no ha demostrado valor (P).**
   - En vivo rinde más lo que rechaza que lo que acepta: +0,465 R (n=140) frente a +0,111 R (n=49).
   - Su predicción no ordena los resultados (Spearman −0,01, n=139) y su error cuadrático es peor que predecir la media.
   - El laboratorio lo da por `no_supera`.
   - El modelo desplegado se reentrena con el holdout incluido (A3-I-002 y A3-I-003).
4. **La IA de noticias y la inteligencia rinden peor que la línea base ingenua**, pero el panel:
   - las marca como «concluyentes» con 30 predicciones correlacionadas de 4–5 días (A3-I-004);
   - y pinta sus posturas como «▲ COMPRA» con consejos imperativos en negrita (A3-U-013).

   | Medida | Fecha | IA | Línea base ingenua |
   |---|---|---|---|
   | Posturas a 24 h | 09/12 | 45,7 % (n=35) | 51,4 % |
   | Posturas a 24 h | 10/12 | 40,9 % (n=44) | 59,1 % |
   | Inteligencia a 24 h | — | 39 % (n=77) | 70,1 % |

5. **Puntuaciones sin calibrar pintadas como «crítico»** (A3-I-005, que fusiona A3-U-020): un índice de riesgo informativo
   de 85 (09/12) u 81 (10/12) en rojo, con 0 acontecimientos críticos, y una alerta crítica por un titular de opinión con
   una sola fuente.
6. **Como producto, el panel no contesta bien lo que importa.** De las 10 preguntas del apartado 25:
   - **4 Sí:** preguntas 4, 5, 6 y 7;
   - **3 Parcial:** 1, 9 y 10;
   - **3 No:** 2, 3 y 8.
7. **Los fallos de producto concretos:**
   - «¿Cuánto gana?» tiene cuatro respuestas: 43, 42, 40 y 52 operaciones; +36,98 $ frente a +26,88 $ (A3-U-001).
   - El gráfico del saldo enseña una caída que no existe (A3-U-019).
   - Lleva 7 días sin entradas y la portada dice «Todo en orden · entradas permitidas» (A3-U-003).
   - El panel atribuye las entradas al «cerebro en exploración» (A3-U-002).
   - El Taller da por sanos subsistemas que no vigila (A3-U-005).
8. **Técnicamente, el panel es sólido (R):**
   - 0 errores de consola y 0 peticiones fallidas en 244 pantallas;
   - CSP estricta;
   - las velas coinciden al 100 % con Hyperliquid;
   - 11 de 12 precios caen dentro de su vela real.
9. **Seguridad de la IA (P3):**
   - las defensas de entrada contra la inyección de prompts son débiles: 6 de 8 frases pasan la regex (R);
   - el filtro de DOCTYPE en el XML se puede saltar (R);
   - la salida se valida solo en la forma.

   El aislamiento contiene el daño: lo peor que puede hacer una inyección es cambiar textos y alertas, nunca operaciones.

---

## 2. Analista de IA (apartado 20)

| Punto | Estado | ¿Puede decidir? | Evidencia |
|---|---|---|---|
| `analista_ia.py`: informe diario, revisor, vigilante, marcador y **escéptico** | **Archivado.** Lo incluye `supervisor.ARCHIVADOS`. No lo importa ningún `.py` (grep en todo el repositorio) | No | E (750 líneas leídas) |
| Escéptico (`registro/analista/esceptico.jsonl`) | 9 juicios, **los 9 «en contra»**. De las 6 cerradas, 5 perdieron (R medio −0,571) | No (archivado) | R (`resultados/3A_esceptico.json`); **inconcluyente:** sin variación del veredicto no se puede medir si discrimina |
| Analista del TMI (`agresiva/tmi/analista.py`) | **Determinista**, sin LLM. Explica cada paquete y anota las divergencias en `registro/tmi_analista.jsonl` | **No:** `vivo._paquetes` solo anota; un fallo del analista no detiene la señal | E (236 líneas leídas y vivo.py:330-360). Su utilidad no se ha medido |
| IA de noticias (`noticias_ia.py`, Groq `openai/gpt-oss-120b`, reserva `gpt-oss-20b`) | Activa en el proceso del panel. Temperature 0,2; `json_object`; `reasoning_effort: low`; topes por día UTC y modelo (300 consultas, 180 000 unidades, 40 informes) | **No.** Ningún módulo de decisión lee `registro/noticias/` (prueba y grep) | E |
| Inteligencia (`inteligencia.py`) | Reglas y 7 puntuaciones heurísticas; usa la intensidad del LLM | **No** («propuestas» en sombra, solo texto) | E |

**Barreras:**

- `tests/test_sin_analista_ia.py` comprueba solo los `.py` de la raíz. No mira `agresiva/` ni `carry/`, que también corren
  en producción (A3-I-013, E).
- Hoy no hay ninguna llamada a Groq fuera de `noticias_ia.py` (grep).

**Uso de Groq frente a su documentación** (consultada el 10/12/2026):

- Para gpt-oss-120b y gpt-oss-20b, Groq da 30 RPM, 1 000 RPD, 8 000 TPM y 200 000 TPD cada uno, que presenta como «base
  limits for the Developer plan». Los límites van por organización y el exacto solo se ve en la cuenta.
  - El tope interno de 180 000 unidades al día por modelo queda por debajo de esos 200 000.
  - El 09/12 a las 10:50 UTC el modelo 120b iba por 177 714 unidades y los 40 informes del día ya estaban gastados
    (A3-I-017, P).
- Groq recomienda `json_schema` con `strict: true`, que usa decodificación restringida y existe para gpt-oss. El código usa
  `json_object`, que solo garantiza JSON válido. Es una alternativa para A3-I-016.
- La tarjeta del modelo (tabla 9) da tasas de alucinación de 0,782 en SimpleQA y 0,491 en PersonQA para el 120b, y de 0,914 y
  0,532 para el 20b de reserva. Son medidas sin contexto: el bot sí envía contexto, pero no comprueba las cifras que
  devuelve el modelo (A3-I-016).

---

## 3. Valor cuantitativo de la IA (apartado 21)

| Condición | Datos que existen | Resultado | Lectura |
|---|---|---|---|
| **Sin IA** (estrategias deterministas) | Es lo que opera hoy | Lo juzga el auditor 1 | Línea base |
| **IA actual** (cerebro midiendo; noticias e inteligencia informando) | Probador, `marcador_ia` y `evaluacion.json` | Ver detalle debajo de la tabla | **Por debajo de la línea base.** Nada es independiente (pocos días) |
| **IA solo explicativa** | Analista del TMI e informes de noticias | Sin métrica de utilidad | **No medible** con los datos actuales |
| **IA como filtro experimental** | Escéptico archivado | 9 de 9 «en contra» | **Inconcluyente** (n=9, sin variación) |

Resultados de la IA actual:

- **Cerebro:** aceptadas peor que rechazadas.
  - Foto del 29/11: −0,31 R, IC95 [−0,75, +0,13], 27 días (R; `3A_cerebro_vivo.json`).
  - En vivo el 09/12: −0,35 R (P).
- **Posturas de la IA**, frente a «siempre compra»:
  - 09/12, a 24 h: 45,7 % frente a 51,4 % (n=35).
  - 10/12, a 24 h: 40,9 % frente a 59,1 % (n=44).
  - 10/12, a 72 h: 16,7 % frente a 91,7 % (n=12).
  - Con confianza alta: 50 % frente a 80 %.
- **Inteligencia:** 45,5 % frente a 54,5 % en su horizonte (n=101); a 24 h, 39 % frente a 70,1 % (n=77).
- **Anomalías de los datos del bot:** 31,2 %.

**Por qué el panel exagera la conclusión** (A3-I-004):

- `inteligencia.evaluar` y el marcador dan «concluyente» con n ≥ 30 predicciones. Pero salen de 4–5 días y de los mismos
  acontecimientos: no son independientes.
- Es la falta de independencia entre muestras que Kapoor y Narayanan (arXiv 2207.07048) clasifican como fuga **[L3.2]**, y
  cuyo remedio es validar por bloques.
- No se calcula el Brier: es correcto, porque ni la IA ni la inteligencia dan probabilidades.

**Evaluación prospectiva en sombra**, prerregistrada (detalle en `informe_3A.md` §5.1):

- **Unidad:** el día UTC. Bootstrap por días, estratificado por estrategia, y operaciones reales separadas de las sombras
  modeladas.
- **H1, el cerebro como filtro:** la diferencia de R entre aceptadas y rechazadas, dentro de cada estrategia, tiene un IC95
  inferior > 0.
- **H2 y H3, posturas e inteligencia:** el acierto a 24 h, ajustado por BTC, supera a «siempre compra» o «siempre alcista».
  La unidad es el acontecimiento.
- **Mínimos antes de mirar:**
  - H1: 60 días con propuestas en los dos grupos.
  - H2 y H3: 30 días y 150 acontecimientos.
  - Son cálculos aproximados de potencia, **no cifras medidas**.
- **Mirar una sola vez,** más una mirada de futilidad a mitad.
- **Si no supera:** se retira el componente.
- **Cualquier cambio** de modelo, prompt o umbral reinicia la muestra.

**Contexto de la literatura** (consultada):

- Lopez-Lira y Tang (arXiv 2304.07619 v6, 28/10/2025): en acciones, GPT-4 capta sobre todo la reacción inicial, que «no se
  puede operar», y el rendimiento de la estrategia «baja a medida que aumenta la adopción de los LLM».
- Ider y Lessmann (arXiv 2204.05781 v3): los rasgos de texto mejoran el pronóstico de los rendimientos de las cripto. Solo
  se leyó el resumen.
- Ninguna de las dos prueba que un sistema así deje ventaja tras costes en perpetuos de Hyperliquid. Los datos del bot,
  por ahora, dicen que no.

---

## 4. Calidad y cobertura de la información (apartado 22)

| Fuente | Origen | Calidad observada | ¿Entra en decisiones? |
|---|---|---|---|
| Velas de HL (1 m, 15 m, 1 h, 4 h) | `candleSnapshot` | En vivo solo velas cerradas (E). `/api/velas` coincide 48 de 48 con HL (R, 3B) | **Sí** (señales, régimen de BTC y simulador) |
| Contexto de activos de HL (OI, precio, funding por hora) | `metaAndAssetCtxs`; se graba en `datos_mercado/ctx_*` | Paso mediano 68 s; huecos > 1 h solo el 22/10 y el 06-07/11; 0 líneas corruptas (R, `3A_huecos_datos.json`). Funding en fracción por hora, umbral bien convertido | **Sí** (salida por funding extremo; dimensionado) |
| Historia de funding de HL | `fundingHistory` | Caché en disco | **Sí** (filtro de funding en contra; carry) |
| Operaciones grandes y flujo | Websocket `trades` | Paso de 60 s; mismos huecos | No (medición y sombra) |
| Libro L2 | `l2Book`; se graba en `datos_archivo/libro_*` | 219 líneas fuera de orden entre monedas (inocuo) | Solo el simulador |
| Ballenas (15 cuentas) | `clearinghouseState` / `userFills` | — | No (P01-T03) |
| Binance y Bybit públicos | `premiumIndex` (`lastFundingRate` es la tasa **estimada**), `openInterest`, velas | Funding en **%/h**, otra unidad pero bien tratada; `no_coincide` nunca se limpia (A3-I-012) | No (rasgos del cerebro, que solo mide) |
| Historia externa para el laboratorio | `fapi.binance.com`, `api.binance.com`, `api.bybit.com` | Caché en `datos_backtest/` | Validación |
| CoinGlass y liquidaciones | — | Desactivados (P01-T07, CP-E09) | No |
| Noticias RSS (23 fuentes) | Lista blanca | 3 fuentes rotas; el 73 % de lo recibido viene de diariobitcoin, que es N3 (A3-I-010) | No |
| Stablecoins | DefiLlama | — | No |
| Calendario macro | JSON estático | **Agotado:** último FOMC el 09/12/2026 y último CPI el 13/01/2027, sin aviso (A3-I-015) | No |
| On-chain y sentimiento | No hay fuente propia. El sentimiento es la lectura del LLM | — | No |

**Contraste con las API públicas:**

- Lo hizo 3B para las velas, el universo de la agresiva, el BTC a 24 h y el radar del carry: todo coincide o la diferencia
  se explica.
- El radar del carry enseña una media reciente, pero su etiqueta no lo dice.
- No se contrastaron OI, funding ni libro en vivo.

---

## 5. Noticias (apartado 23)

**Descarga:**

- Lista blanca de hosts con https, redirecciones solo a hosts permitidos (como mucho 3), tope de 3 MB y User-Agent
  genérico. No se vio SSRF (E).
- El filtro de DOCTYPE y ENTITY del prólogo se esquiva con un comentario que contiene `<x`, y una entidad de una letra se
  expande (R, A3-I-007).
- Lo contienen expat 2.9.0 (que corta la expansión exponencial) y ElementTree (que no resuelve entidades externas).
- Solución: defusedxml. Su recomendación sale de resúmenes del buscador; `docs.python.org` no estaba en la red permitida.

**Fechas:** `_fecha` normaliza a UTC (RFC 822 o ISO 8601) (E).

**Duplicados:**

- `id_noticia` ignora la query, así que dos noticias distintas colisionan (R con URL sintéticas, A3-I-008). No se midió con
  qué frecuencia pasa en las fuentes reales.
- La agrupación en acontecimientos es heurística y no está medida.

**Rumor frente a hecho:**

- Los niveles N1/N2/N3 están bien planteados («una N3 sola nunca confirma»).
- Pero el 73 % de lo recibido viene de una N3.
- Y se ha visto una alerta crítica por un titular de opinión con una sola fuente (A3-I-005).

**Monedas:** falsos positivos reproducidos: stellar, avalanche, Pepe, «sui generis» y NEAR (A3-I-009).

**Inyección de prompts:**

- A Groq va el texto público: título y 450 caracteres de resumen; en el informe, también el contexto de mercado. No van
  datos de la cuenta ni secretos.
- La regex `sospechosa` deja pasar 6 de 8 frases de inyección, incluida una con homoglifos (R).
- La lectura rápida no envía esa marca, aunque el comentario del código dice que sí.
- OWASP LLM01:2025 dice que «no está claro que haya métodos infalibles». Pide separar y marcar el contenido no fiable,
  validar la salida con código determinista y hacer pruebas adversarias, y cita los ataques multilingües u ofuscados que
  esquivan filtros.
- El bot cumple el mínimo privilegio: sin herramientas y con una salida solo informativa.
- Le falta lo demás, y la intensidad del LLM puede subir alertas (A3-I-006 y A3-I-005).
- Groq ofrece `llama-prompt-guard-2` como clasificador alternativo.

**Salida:**

- Se valida solo la forma. Los tickers aceptan cualquier valor y las cifras y los «hechos» no se cotejan (A3-I-016).
- OWASP LLM09:2025 pide validación automática de las salidas clave y una interfaz que rotule el contenido generado por IA y
  diga sus límites. El panel hace lo contrario con las posturas (A3-U-013).

**Aislamiento:** ningún filtro de noticias afecta a las estrategias deterministas ni al TMI (E: grep en `agresiva/` y en
los módulos de decisión).

---

## 6. Cerebro de decisiones (apartado 24)

**Jerarquía real** (`bot.procesar_candidatas`, bot.py:912-1150, E):

1. Estado formal de la estrategia y liga.
2. Filtros: régimen de BTC, funding en contra y mercados del piloto.
3. Bloqueos duros.
4. Dimensionado, agregados y salto.

El cerebro y la memoria se guardan en `plan` con `solo_mide=True`.

- No hay entradas tardías ni bloqueos por el cerebro.
- `contexto_externo.series_cerebro` usa solo velas cerradas y funding hasta ahora: no hay fuga de futuro en vivo (E).

**Modelo vigente** (`cerebro_modelo.json`):

- 4 h, n=5 600, `no_supera`, entrenado hasta el 28/11 y caduca el 13/12.
- Los indicadores de «falta» de los rasgos externos pesan **+0,0694** cada uno (+0,278 R si faltan los cuatro): aprende la
  ausencia de datos como señal favorable, seguramente por un efecto de periodo (A3-I-003).
- El modelo favorece sobre todo la identidad de la estrategia: momentum +0,100 y funding_4h −0,139.

**Laboratorio del 29/11:**

| Variante | Fuera de muestra | Holdout |
|---|---|---|
| Todas las candidatas | −0,02 R (n=3 833) | — |
| cerebro_con_todo | +0,05 R (t 1,33, n=1 017) | +0,093 R (t 1,9, n=567) |

- La t es por operación con operaciones solapadas, así que sobrestima.
- El walk-forward hace purga y embargo bien.
- El modelo final se reentrena con todo, holdout incluido (laboratorio.py:847). Es la falta de separación limpia
  **[L1]** de Kapoor y Narayanan: los coeficientes desplegados no tienen evaluación fuera de muestra propia.

**En vivo:** ver la sección 3. Sin capacidad de separar resultados; **inconcluyente** con 27 días.

**Evidencia contada dos veces:** el funding entra en el filtro y en dos rasgos colineales del cerebro (A3-I-014). Sin
efecto hoy.

**Lenguaje:**

- El panel, el Taller, CLAUDE.md, bot.py:307 y claves de configuración como `cerebro.decide: true` siguen diciendo que el
  cerebro decide.
- La vía de cada operación se deduce del bloque del cerebro: HYPE, abierta el 03/12 por configuración, figura como
  «cerebro_exploracion».
- Es A3-U-002, que fusiona A3-I-011 (P2).

---

## 7. UX/UI: las 10 preguntas (apartado 25)

**Cómo se midió:**

- Tiempos de carga **medidos** en vivo: primera vista en 4,4 s (móvil) y 5,9 s (escritorio).
- Clics y lectura **estimados** (unos 3 s por clic y 3–5 s por bloque), para una persona que ya conoce el panel. No hubo
  pruebas con usuarios.

| # | Pregunta | ¿< 30 s y sin ambigüedad? | Por qué | Hallazgos |
|---|---|---|---|---|
| 1 | ¿Qué está haciendo ahora el bot? | **Parcial** | Dice «vivo y sin posiciones», pero no que vigila 10 mercados con 2 estrategias ni que no entra desde hace 7 días | U-003, U-004, U-009 |
| 2 | ¿Por qué está operando? | **No (ambigua)** | Bien solo en Estrategias → «Qué se opera». En el resto, «el cerebro decide» | U-002 |
| 3 | ¿Por qué no está operando? | **No** | «Todo en orden · entradas permitidas». El motivo real (stops del 12,8–20,9 % > 12 % desde el 05/12; 3 de 3 posiciones del 03/12 al 05/12; régimen de BTC) solo está en el ledger | U-003, U-022 |
| 4 | ¿Qué estrategia generó cada señal? | **Sí** | Pero la vía está mal atribuida | U-002 |
| 5 | ¿Qué está analizando la IA? | **Sí, con reparos** | Posturas «COMPRA» sin su marcador y «riesgo crítico» sin críticos | U-013, I-005 |
| 6 | ¿Qué posiciones tiene abiertas? | **Sí** | 0, coherente con la API | — |
| 7 | ¿Cuánto riesgo asume? | **Sí** | 0 % de 3 %. No hay suma entre cuentas | — |
| 8 | ¿Cuánto gana o pierde de verdad? | **No (ambigua)** | Cuatro cifras distintas y una caída falsa en el gráfico | U-001, U-019 |
| 9 | ¿Qué estrategias funcionan mejor? | **Parcial** | «Ninguna supera» es correcto, pero el laboratorio es del 29/11 y las muestras son < 30 | U-001, U-002, I-001 |
| 10 | ¿Qué problemas existen ahora? | **Parcial** | El Taller no vigila carry, TMI, noticias ni liga, ni la falta de entradas; Inicio dice «Todo en orden» | U-005, U-015 |

**Accesibilidad**, contrastada con el texto normativo de **WCAG 2.2** (W3C Recommendation de 12/12/2024, descargada el
10/12/2026):

- **SC 1.4.3, contraste:** 4,5:1, con los controles inactivos exentos. El botón de emergencia `.peligro-btn` da 2,79:1 y
  falla (R).
- **SC 1.4.1, uso del color:** los meses y la R de las fichas se distinguen solo por el color (R).
- **SC 2.5.8, tamaño de los objetivos:** hay 366 objetivos de menos de 24 px, casi todos `info-btn` de 18×18. Es un
  **posible** incumplimiento: las excepciones de espaciado y «en línea» no se evaluaron caso a caso.
- **SC 2.2.2, pausar, detener u ocultar (nivel A):** la cinta no se puede pausar en el móvil (E, A3-U-012).
- **APG Tabs:** faltan las flechas y `aria-controls`.
- **SC 1.4.10, reflujo:** se mide a 320 px CSS y **excluye las tablas de datos**. Por eso el desbordamiento de las tablas
  Componentes y Cerradas (A3-U-016) es un problema de usabilidad, **no** un incumplimiento de WCAG. Corrige el matiz de
  `informe_3B.md`.
- **Lo que está bien (R):** foco visible, 0 controles sin nombre, `lang="es"` y «reducir movimiento» respetado.

---

## 8. Recorridos de punta a punta (apartado 26)

**Método** (`scripts/3B_recorrido.js`, Playwright con Chromium):

- 15 vistas y 61 pantallas en cada uno de 4 recorridos: local o en vivo, escritorio o móvil.
- El móvil es un «iPhone 13» emulado en Chromium; sin WebKit.
- Resultado: 0 errores y 0 peticiones fallidas (R).

**Funciones verificadas frente a la API y el exchange:**

- Velas, posiciones (vacías), universo de la agresiva, frescura y los precios de las fichas (11 de 12 dentro de su vela).
- XMR mezcla la ampliación en el precio de entrada (A3-U-008).

**Discrepancias reproducidas:**

- Resultado: cuatro cifras distintas. Concilian así: 52 = 43 + 9 operaciones anteriores a la puesta a cero; 43 = 40 + 2 no
  ejecutadas + 1 incompleta (A3-U-001).
- Gráfico del saldo: 277 puntos en 268,9832 frente a un saldo vivo de 268,98317…, con autoescala (A3-U-019).
- «Todo en orden» en la portada frente a «Hay cosas que revisar» en el Taller.
- Embudo «En simulado: 4» frente a «Qué se opera: 2» (A3-U-009).
- Vías heredadas (A3-U-002).
- Los repintados pliegan los desplegables (A3-U-018).

**No verificado** (no se pulsó ningún comando, por regla):

- pausar, reanudar y cerrar todas;
- los botones de arreglo del Taller;
- que la configuración «se aplique»;
- la exportación CSV y los filtros del historial.

**No se vieron datos simulados presentados como reales** (R).

---

## 9. Validación experimental: cada afirmación y su tipo de evidencia

| Afirmación | Tipo | Script → resultado |
|---|---|---|
| El laboratorio aborta por `Memoria.valorar` | **R** | `scripts/3A_lab_con_aprendizaje.py` → `resultados/3A_lab_con_aprendizaje.txt` |
| En vivo no hay laboratorio desde el 29/11 por esa causa | **P** (el log del 06/12 no se ha visto) | GET `/api/laboratorio` y `/api/taller` |
| El cerebro no separa ganadoras de perdedoras | **R** (foto del 29/11) y **P** (en vivo el 09/12) | `scripts/3A_cerebro_vivo.py` → `resultados/3A_cerebro_vivo.json` |
| El modelo desplegado incluye el holdout | **E** | laboratorio.py:843-850 |
| Ninguna IA decide; Groq solo desde noticias_ia | **E** | grep y lectura de bot.py:912-1150 |
| IA e inteligencia por debajo de la línea base | **P** (cifras del panel; sin las filas para calcular un IC) | GET `/api/noticias` y `/api/inteligencia` |
| Las defensas de inyección y de XML se pueden saltar; id y monedas fallan | **R** | `scripts/3A_defensas_noticias.py` → `resultados/3A_defensas_noticias.json` |
| Escéptico inconcluyente | **R** | `scripts/3A_esceptico.py` → `resultados/3A_esceptico.json` |
| Huecos y formato de los datos grabados | **R** | `scripts/3A_huecos_datos.py` → `resultados/3A_huecos_datos.json` |
| Las cuatro cifras del resultado; la caída falsa del gráfico | **R** | `scripts/3B_vivo_comparar.py` → `resultados/3B_comparacion_vivo.json` |
| ¿Por qué no opera?: motivos agregados del ledger | **R** | `scripts/3B_motivos_rechazo.py` → `resultados/3B_motivos_rechazo_vivo.json` |
| 0 errores; contraste; objetivos táctiles; desbordamiento | **R** | `scripts/3B_recorrido.js` → `resultados/3B_recorrido_*.json` y `resultados/capturas/` |
| Los repintados pliegan los desplegables | **R** | `scripts/3B_desplegables.js` → `resultados/3B_desplegables_vivo.json` |
| `fuerza_4h` salió «solo sombra» el 03/12 por el momento en que se aplicó la configuración | **H** | Para el auditor 1 o el 2 |
| Mínimos de muestra para la evaluación en sombra | **H** (cálculo aproximado) | `informe_3A.md` §5.1 |

---

## 10. Fuentes externas

### 10.1 Descargadas de verdad el 10/12/2026

Se descargaron con curl a través del proxy. Las URL, los códigos HTTP y el SHA-256 de cada copia están en
`auditor3/resultados/A3_fuentes_consultadas.json`.

| Fuente | Autor y fecha | Qué dice (lo usado) | Aplica a | Límites |
|---|---|---|---|---|
| https://genai.owasp.org/llmrisk/llm01-prompt-injection/ | OWASP GenAI Security Project, LLM01:2025 | No hay métodos infalibles. Medidas: validar con código determinista, mínimo privilegio, separar y marcar el contenido externo y pruebas adversarias. Los ataques multilingües y ofuscados esquivan los filtros | A3-I-006 | El menú anuncia una edición 2026 de la lista que **no se consultó** |
| https://genai.owasp.org/llmrisk/llm092025-misinformation/ | OWASP, LLM09:2025 | Validación automática de las salidas clave; comunicar el riesgo; interfaz que rotule el contenido de IA y diga sus límites | A3-I-016, A3-U-013, A3-I-005 | — |
| https://console.groq.com/docs/rate-limits.md | Groq | gpt-oss-120b y 20b: 30 RPM, 1K RPD, 8K TPM y 200K TPD («base limits for the Developer plan»); límites por organización; `retry-after` solo con 429; `llama-prompt-guard-2` disponible | A3-I-017, A3-I-006 | Lo que rige para la cuenta de Roberto solo se ve en su consola (sin acceso) |
| https://console.groq.com/docs/structured-outputs.md y https://console.groq.com/docs/model/openai/gpt-oss-120b.md | Groq | `json_schema` estricto con decodificación restringida, disponible para gpt-oss. Contexto de 131 072 tokens | A3-I-016 | — |
| https://arxiv.org/pdf/2508.10925 | OpenAI, 08/08/2025 | Tabla 9, tasa de alucinación: SimpleQA 0,782 (120b) y 0,914 (20b); PersonQA 0,491 y 0,532 | A3-I-016 | Mide conocimiento sin contexto, no resúmenes con contexto |
| https://arxiv.org/abs/2304.07619 (v6, 28/10/2025) | A. Lopez-Lira y Y. Tang | Reacción inicial que no se puede operar; la ventaja baja con la adopción de los LLM | A3-I-004, sección 3 | Acciones de EE. UU., no cripto |
| https://arxiv.org/abs/2204.05781 (v3, 19/03/2023) | D. Ider y S. Lessmann | Los rasgos de texto con ajuste débil mejoran el pronóstico de los rendimientos de las cripto | A3-I-004, sección 3 | Solo se leyó el resumen |
| https://arxiv.org/pdf/2207.07048 (14/07/2022) | S. Kapoor y A. Narayanan | Taxonomía de fugas: [L1] separación no limpia, [L3.1] temporal, [L3.2] falta de independencia (validar por bloques) | A3-I-002, A3-I-003, A3-I-004 | No es específico de finanzas |
| https://www.w3.org/TR/WCAG22/ | W3C, Recomendación de 12/12/2024 | SC 1.4.1, 1.4.3, 1.4.10, 2.2.2, 2.4.7, 2.5.8 y 4.1.2 (texto normativo) | A3-U-011, A3-U-012, A3-U-016 | — |
| https://www.w3.org/WAI/ARIA/apg/patterns/tabs/ | W3C WAI APG | Flechas entre pestañas; `aria-controls` | A3-U-012 | Es una guía, no una norma |

### 10.2 Solo por resúmenes del buscador (no descargadas: fuera de la red permitida)

- Grafana, buenas prácticas de dashboards.
- Playwright (Emulation y Route).
- FreqUI, en un espejo de gitcode.
- `docs.python.org` y `pypi.org/defusedxml`.
- Gneiting y Raftery (2007), en `apps.dtic.mil`.
- Wikipedia y Interactive Brokers sobre la validación cruzada purgada.
- HackerOne y CSA sobre OWASP.
- Springer.

Sus afirmaciones se usan solo como criterio general y están marcadas así en cada hallazgo.

### 10.3 Inaccesible

- `papers.ssrn.com` (López de Prado, abstract_id=3104816): **HTTP 403** del antibots de SSRN el 10/12/2026, también tras
  reintentar a los 30 s.
- Se sustituyó por arXiv 2207.07048 como fuente primaria sobre las fugas.

---

## 11. Causas raíz (3A + 3B)

1. **Las decisiones de gobierno no se propagaron.**
   - ADR-001, P01-T03, T07 y T08 y P13-F cambiaron quién decide y qué está archivado.
   - No se buscaron todos los que llamaban a lo retirado (`Memoria.valorar` en el laboratorio) ni los textos, las vías y
     las claves de configuración que describen el diseño anterior.
   - Las pruebas de barrera miran textos en archivos concretos, no el grafo real de importaciones.
   - Produce A3-I-001, A3-U-002, A3-U-010, A3-I-013 y A3-I-015.
2. **Partes críticas que corren poco y sin prueba de humo.**
   - El laboratorio corre una vez por semana y ninguna prueba lo ejecuta de punta a punta.
   - P09-T01 se cerró «sin comprobar en el navegador» y no hay prueba de extremo a extremo de la interfaz.
   - Produce A3-I-001, A3-U-016, A3-U-018 y A3-U-019.
3. **Métricas que cuentan predicciones y no unidades independientes.** El probador, el marcador y la evaluación
   confunden n ≥ 30 con «concluyente». Produce A3-I-002 y A3-I-004.
4. **Heurísticas presentadas con lenguaje de certeza.**
   - «Crítico», «COMPRA» y consejos imperativos, sobre escalas sin calibrar y una IA que no supera la línea base.
   - Produce A3-I-005, A3-U-013 y A3-U-019.
5. **No hay una capa común de «hechos de la cuenta».** Cada vista cuenta, fecha y formatea a su manera. Produce A3-U-001,
   A3-U-014 y A3-U-021.
6. **La salud se mide por componente vivo, no por objetivo cumplido.** No se vigila si el bot consigue operar ni los
   subsistemas añadidos después (carry, TMI, inteligencia, liga). Produce A3-U-003, A3-U-005 y A3-U-015.
7. **Defensas por lista de patrones y datos sin caducidad.**
   - Regex contra la inyección y búsqueda de texto para el DOCTYPE.
   - Calendario macro y lista de fuentes copiados a mano.
   - Produce A3-I-006, A3-I-007, A3-I-010 y A3-I-015.

---

## 12. Tabla de hallazgos

Detalle completo en `auditor3/hallazgos_A3.jsonl`.

**Fusiones (el mismo problema visto en 3A y en 3B):**

- **A3-I-005 fusiona A3-U-020:** el índice de riesgo informativo «crítico» sin críticos.
- **A3-U-002 fusiona A3-I-011:** el panel, la documentación y la configuración dicen que el cerebro decide.

En cada fusión se queda la severidad mayor. Los relacionados, que no son el mismo problema, llevan el campo `relacionados`.

| Id | Sev. | Evid. | Categoría | Urgencia | Título | Fusiona / relacionados |
|---|---|---|---|---|---|---|
| A3-I-001 | P1 | R | validacion | inmediata | El laboratorio semanal falla con AttributeError (Memoria.valorar retirado) y el modelo del cerebro caduca el 13/12/2026 sin relevo | A3-U-015 |
| A3-I-002 | P2 | P | ia | proxima fase | El cerebro no tiene valor demostrado: en vivo las propuestas que rechaza rinden más que las que acepta y su predicción no ordena resultados | A3-U-002 |
| A3-I-004 | P2 | P | observabilidad | proxima fase | La evaluación de inteligencia y el marcador de la IA de noticias se declaran 'concluyentes' con 30 casos correlacionados, y ambos rinden por debajo de la línea base ingenua | A3-U-013 |
| A3-I-005 | P2 | P | ia | proxima fase | Puntuaciones heurísticas sin calibrar se presentan como 'crítico': riesgo informativo saturado en 85 y alerta crítica por un titular de opinión con una sola fuente | fusiona A3-U-020 |
| A3-U-001 | P2 | R | producto | proxima fase | Cuatro cifras distintas para «cuántas operaciones y cuánto ha ganado» la cuenta principal | — |
| A3-U-002 | P2 | P | producto | proxima fase | El panel sigue diciendo que el cerebro (o la exploración) decide qué se opera, y etiqueta así operaciones abiertas por configuración | fusiona A3-I-011, A3-U-010 |
| A3-U-003 | P2 | R | producto | proxima fase | Nadie responde «¿por qué no está operando?»: 7 días sin entradas y el panel solo dice «Todo en orden» | — |
| A3-U-005 | P2 | E | observabilidad | proxima fase | El Taller da por sanos subsistemas que no vigila (carry, TMI, noticias e inteligencia, liga, parada experimental) y una agresiva parada sale en verde | — |
| A3-U-009 | P2 | R | producto | proxima fase | La portada no contesta lo básico: la pestaña por defecto no enseña saldo, posiciones ni resultado, y la cabecera gasta su espacio en «Variantes 1098» y «Listón t» | — |
| A3-U-013 | P2 | R | producto | proxima fase | Las posturas «▲ COMPRA / ▼ VENTA» de la IA se muestran en grande en cada noticia aunque su acierto medido es peor que «decir siempre compra» | A3-I-004 |
| A3-U-019 | P2 | R | producto | proxima fase | El gráfico del saldo dibuja una caída vertical y «▼ −0,00 $» en rojo cuando el saldo no ha cambiado | — |
| A3-I-003 | P3 | E | validacion | cuando se pueda | El modelo del cerebro que se despliega se reentrena con todo, holdout incluido, y aprende que 'faltan datos' equivale a +0,28 R | — |
| A3-I-006 | P3 | R | seguridad | cuando se pueda | Defensa contra inyección de prompts débil en la entrada: la marca 'sospechosa' no detecta 6 de 8 frases típicas y la lectura rápida no la envía a la IA | — |
| A3-I-007 | P3 | R | seguridad | cuando se pueda | El filtro del prólogo XML (DOCTYPE/ENTITY) se esquiva con un comentario que contiene '<x' | — |
| A3-I-008 | P3 | R | datos | cuando se pueda | id_noticia ignora la query: dos noticias distintas con la misma ruta se toman por duplicadas | — |
| A3-I-009 | P3 | R | datos | cuando se pueda | Falsos positivos en la detección de monedas de los titulares (stellar, avalanche, Pepe, 'sui generis', NEAR) | — |
| A3-I-010 | P3 | P | datos | cuando se pueda | Tres fuentes de noticias no funcionan en vivo (dos de ellas nunca han funcionado) y el 73 % de lo recibido viene de una sola fuente de nivel 3 | A3-U-005 |
| A3-I-012 | P3 | E | observabilidad | cuando se pueda | contexto_externo.no_coincide nunca se limpia: una discrepancia de precio puntual queda marcada hasta reiniciar | — |
| A3-I-013 | P3 | E | pruebas | cuando se pueda | La prueba 'solo noticias_ia habla con Groq' no mira los subpaquetes ni el proceso de la agresiva | — |
| A3-I-014 | P3 | E | ia | cuando se pueda | El funding entra dos veces en los rasgos del cerebro (funding8h y dif_funding8h comparten la misma media de HL) | — |
| A3-I-015 | P3 | R | datos | cuando se pueda | calendario_macro está 'archivado' pero lo usa inteligencia en el proceso del panel, y sus datos se agotan (último FOMC el 09/12/2026) sin aviso | A3-U-010 |
| A3-I-016 | P3 | E | ia | cuando se pueda | La salida del LLM de noticias se valida solo en la forma: las cifras, los tickers y los 'hechos' de los informes no se cotejan | — |
| A3-I-017 | P3 | P | ia | cuando se pueda | Los topes diarios de la IA se agotan a media mañana (UTC): a partir de entonces no hay análisis profundos | — |
| A3-U-004 | P3 | E | observabilidad | cuando se pueda | «Retrasado» nunca aparece y la franja «En vivo»/«LIVE» solo mira el latido del bot principal | — |
| A3-U-006 | P3 | E | persistencia | cuando se pueda | taller._json abre los JSON con json.load(fh) (riesgo del «WinError 5» del 05/12) | — |
| A3-U-007 | P3 | R | producto | cuando se pueda | Historial: posiciones abiertas con la etiqueta «completada» y entradas que nunca se ejecutaron contadas como «cerrada · 0,00 $» | — |
| A3-U-008 | P3 | R | producto | cuando se pueda | El «precio de entrada» de la lista mezcla la ampliación: XMR enseña 437,73, un precio que no cotizó en la hora de entrada | — |
| A3-U-010 | P3 | E | documentacion | cuando se pueda | Textos e instrucciones obsoletos en el panel (carry como proceso aparte, «tras el laboratorio del 22/11», «Dos hipótesis», regla «Giro», «las 25 monedas»…) | A3-U-002 |
| A3-U-011 | P3 | R | producto | cuando se pueda | Accesibilidad: contraste insuficiente en el botón de emergencia y en textos pequeños, información solo por color y objetivos táctiles de 18 px | — |
| A3-U-012 | P3 | E | producto | cuando se pueda | Accesibilidad: la cinta de eventos se mueve sin control de pausa en el móvil y las pestañas no siguen el patrón ARIA | — |
| A3-U-014 | P3 | E | producto | cuando se pueda | Horas mezcladas: cabecera y cinta en UTC, «Hoy (UTC)» en Inicio, pero historial, noticias y fichas agrupados y fechados en hora local sin decirlo | — |
| A3-U-015 | P3 | R | observabilidad | cuando se pueda | Con datos viejos, las tarjetas siguen diciendo «Entradas: Permitidas», «Hoy +0,65 $» y el informe se fecha hoy | — |
| A3-U-016 | P3 | R | producto | cuando se pueda | Desbordamiento horizontal en el móvil en Sistema → Componentes y Agresiva → Cerradas | — |
| A3-U-017 | P3 | E | seguridad | antes de real | (Seguridad, para A2) El freno de contraseñas cuenta por IP y detrás del túnel todas las peticiones son 127.0.0.1: 10 fallos de cualquiera bloquean a todos | — |
| A3-U-018 | P3 | R | producto | cuando se pueda | Las vistas que se repintan solas (agresiva 15/30 s, liga 60 s, carry 30 s) cierran lo que el usuario había desplegado | — |
| A3-U-021 | P3 | R | producto | cuando se pueda | Formato numérico mezclado: decimales con punto y «USD» en unos textos, con coma y «$» en otros | — |
| A3-U-022 | P3 | R | producto | proxima fase | Descartes: 3 329 «operaciones» rechazadas sin el motivo en la lista; las de estrategias apagadas se mezclan con los rechazos de verdad | — |

Total: 37 hallazgos: 0 P0 · 1 P1 · 10 P2 · 26 P3.

Corrección de recuento: `informe_3B.md` dice «8 P2 y 14 P3», pero `hallazgos_3B.jsonl` tiene **7 P2 y 15 P3** (A3-U-020 es P3). Manda el JSONL.

---

## 13. Correcciones priorizadas

1. **Antes del 13/12 (inmediata): A3-I-001.**
   - Arreglar o retirar `con_aprendizaje`.
   - Proteger los bloques informativos para que un fallo en ellos no aborte el laboratorio.
   - Hacer que la agenda reintente cuando el código de salida no sea 0.
   - Añadir una prueba de humo del laboratorio.
   - Relanzarlo.
2. **Lote «que el panel no mienta»** (P2, complejidad baja):
   - A3-U-019: el gráfico del saldo.
   - A3-U-001: una sola cifra de resultado.
   - A3-U-002: vía «configuración» y textos del cerebro corregidos.
   - A3-U-013 y A3-I-004: el marcador junto a cada postura, «no concluyente» por días y sin consejos imperativos.
   - A3-I-005: un índice que no sature y que no diga «crítico» sin fuentes independientes.
   - A3-U-005: el Taller vigila carry, TMI, noticias, inteligencia y liga.
3. **«¿Por qué no opera?» y portada** (P2, complejidad media):
   - A3-U-003 y A3-U-022: tarjeta de motivos agregados del ledger.
   - A3-U-009: tira con saldo, resultado, abiertas, riesgo, última entrada y problemas.
4. **Cerebro (A3-I-002 y A3-I-003):** mantenerlo solo midiendo, con la evaluación prerregistrada de la sección 3. Retirarlo si
   no la supera. No reajustar con el holdout.
5. **Seguridad de la IA** (P3):
   - A3-I-006: separar el contenido externo, prueba adversaria y quizá `llama-prompt-guard-2`.
   - A3-I-007: defusedxml.
   - A3-I-016: `json_schema` estricto con tickers del universo y cotejo de cifras.
   - A3-I-013: una prueba de Groq que recorra todo el repositorio.
6. **Datos y fuentes** (P3):
   - A3-I-010 y A3-I-015: fuentes rotas y calendario agotado, con aviso.
   - A3-I-008 y A3-I-009: id de las noticias y monedas.
   - A3-I-012 y A3-I-014.
7. **Accesibilidad y textos** (P3): A3-U-011, U-012, U-016, U-010, U-014, U-021, U-018, U-004, U-007, U-008 y U-006. A3-U-017
   es para el auditor 2.
8. **Para que no vuelva a pasar:**
   - una prueba de humo con Playwright en el repositorio;
   - una prueba que compare los textos del panel con `estados_estrategia`;
   - una prueba que recorra el grafo de importaciones en todo el repositorio.

---

## 14. Lo NO verificado

- **El log del laboratorio del 06/12:** sin él, la causa en vivo de A3-I-001 es muy probable, pero no está confirmada.
- **Cifras inventadas en los informes de la IA:** no se ha medido cuántas hay. Exigiría las fuentes completas.
- **Llamadas a Groq:** ninguna, por regla. Los límites salen de la documentación, no de la consola de la cuenta.
- **Funcionamiento de las 23 fuentes RSS desde la nube:** su estado se tomó de la pestaña Fuentes del panel en vivo.
- **Lógica interna de `ballenas.py`, `mercado.py`, `archivo.py` y `coinglass.py`:** solo leída por encima. La juzgan otros
  auditores.
- **OI, funding y libro en vivo:** no contrastados con las API públicas.
- **Utilidad del analista del TMI:** no hay métrica.
- **Colisiones reales de `id_noticia`:** no medidas.
- **Interfaz:**
  - Safari o WebKit real;
  - panel con contraseña;
  - comandos y configuración;
  - posiciones abiertas en vivo (no había ninguna);
  - filtros y CSV;
  - tema claro, solo con análisis estático;
  - lector de pantalla real;
  - tiempos de las 10 preguntas: los clics y la lectura son estimados.
- **Excepciones de WCAG 2.5.8** (espaciado, en línea): no evaluadas caso a caso.
- **La edición 2026 del OWASP LLM Top 10:** no consultada; se usó la de 2025.

## 15. Limitaciones de acceso

- Sin acceso al PC de producción: ni `.env`, ni `bot.log`, ni `liga_estado.json`, ni `agresiva_config.json`, ni registros
  posteriores al 29/11.
- Lo posterior al 29/11 se vio solo a través de la API del panel (GET).
- Sin acceso a las cuentas de Groq, Cloudflare ni Telegram.
- No se envía ninguna orden, ni real ni de testnet.
- **Red de la sesión:**
  - **Hasta el 10/12** no resolvían `genai.owasp.org`, `console.groq.com` ni `w3.org`; esas fuentes se tomaron primero de
    resúmenes del buscador.
  - **El 10/12** se descargaron de verdad (sección 10.1) y se actualizaron los hallazgos afectados.
  - Siguen fuera de la red `grafana.com`, `playwright.dev`, `freqtrade.io`, `docs.python.org` y `apps.dtic.mil`.
  - SSRN da 403.
- En el entorno no hay WebKit: el móvil se emuló en Chromium.

## 16. Archivos (carpeta `auditoria_integral_2026-12/auditor3/`)

| Grupo | Archivos |
|---|---|
| Informes parciales | `informe_3A.md`, `informe_3B.md` |
| Hallazgos | `hallazgos_3A.jsonl`, `hallazgos_3B.jsonl`, unidos en `hallazgos_A3.jsonl` |
| Cobertura | `cobertura_3A.tsv`, `cobertura_3B.tsv`, unidas en `cobertura_A3.tsv` |
| Scripts de 3A | `scripts/3A_*.py` |
| Scripts de 3B | `scripts/3B_*` |
| Scripts de la unión | `scripts/A3_unir.py` (fuentes y unión de hallazgos), `scripts/A3_unir_cobertura.py`, `scripts/A3_extraer_texto.py` |
| Resultados | `resultados/3A_*`, `resultados/3B_*`, `resultados/A3_fuentes_consultadas.json`, `resultados/capturas/` (18 PNG) |

**Orden para regenerar:**

1. `3A_hallazgos_fuente.py`
2. `3B_hallazgos.py`
3. `A3_unir.py <carpeta de descargas>`
4. `A3_unir_cobertura.py`
