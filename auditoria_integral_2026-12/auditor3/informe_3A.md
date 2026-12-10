# Auditoría integral 2026-12 · Auditor 3 · Parte 3A: IA, cerebro de decisión, fuentes de datos y noticias

- **Repositorio:** `/home/user/bot-ballenas`, commit `8c7a665`. Panel en vivo consultado solo con GET (09/12/2026).
- **Auditor:** A3, parte 3A. No he leído informes de otros auditores.
- **Independencia:** `inteligencia.py`, `noticias_ia.py` y el analista del TMI los escribió el mismo asistente que coordina esta
  auditoría. Los he tratado con escepticismo adicional y no he dado por buena ninguna afirmación de
  `inteligencia_mercado/INFORME.md` sin comprobarla en el código o en los datos.
- **Evidencia:** cada afirmación lleva su tipo: **reproducido**, **análisis estático**, **evidencia parcial** o **hipótesis**.
  Donde no hay casos suficientes escribo «inconcluyente» con el número de casos.
- No he llamado a Groq ni a ningún LLM, no he enviado órdenes y no he modificado nada fuera de `auditor3/` (prefijo 3A) y de
  mi carpeta privada.

---

## 1. Resumen

1. **Ningún punto de IA o modelo decide hoy operaciones** (análisis estático, con pruebas existentes que lo respaldan).
   - El cerebro ridge, la memoria por vecinos y las ballenas **solo miden** desde P01-T02, P01-T08 y P01-T03.
   - La IA de noticias y la inteligencia de mercado corren en el proceso del panel y escriben solo en `registro/noticias/`. Ningún
     módulo de decisión las importa ni lee sus archivos.
   - El analista de IA (`analista_ia.py`) está archivado: no lo importa nadie.
   - El analista del TMI es determinista y nunca toca la señal.
   - Lo que decide si se abre una operación es determinista: estado formal de la estrategia, liga, régimen de BTC, mercados del
     piloto, bloqueos, dimensionado, agregados y salto.
2. **Lo más grave: A3-I-001, P1, reproducido.**
   - El laboratorio semanal aborta con `AttributeError: 'Memoria' object has no attribute 'valorar'`. P01-T08 retiró
     `Memoria.valorar`, pero `laboratorio.con_aprendizaje` la sigue llamando, sin protección.
   - En vivo no hay laboratorio desde el 29/11 (Taller: «hace 10,1 días»).
   - `cerebro_modelo.json` caduca el **13/12/2026 a las 08:53 UTC**. Desde entonces el cerebro se abstendrá en todo y se perderá su
     medición en sombra.
   - Tampoco se renuevan los veredictos (lo juzga 1A). La agenda no reintenta hasta el domingo siguiente.
3. **El cerebro no tiene valor demostrado** (A3-I-002, evidencia parcial).
   - En vivo, las propuestas que rechaza rinden más que las que acepta: +0,465 R (n=140) frente a +0,111 R (n=49).
   - Su predicción no ordena los resultados (Spearman −0,01, n=139).
   - Su error cuadrático es peor que el de predecir la media.
   - El laboratorio lo da por `no_supera`.
   - El modelo que se despliega se reentrena con el holdout incluido (A3-I-003).
4. **La IA de noticias y la inteligencia rinden por debajo de la línea base ingenua**, y el panel ya las marca «concluyentes»
   con 30 predicciones correlacionadas de 4-5 días (A3-I-004, P2).
   - Posturas de la IA a 24 h: 45,7 % de aciertos frente a 51,4 % de «siempre compra» (n=35).
   - Inteligencia a 24 h: 39 % frente a 70,1 % de «siempre alcista» (n=77).
5. **Las puntuaciones heurísticas se presentan como «crítico»** (A3-I-005, P2): riesgo informativo de 85 con 1 224
   acontecimientos activos y ninguno crítico, y una alerta crítica para un titular de opinión con una sola fuente.
6. **Las defensas de entrada contra la inyección de prompts son débiles**, pero el aislamiento funciona: el daño posible se
   limita a textos y alertas (A3-I-006, A3-I-007 y A3-I-016, todos P3).
7. **Fuentes de noticias:** tres no funcionan y el 73 % de lo recibido viene de una sola fuente de nivel N3 (A3-I-010).

Total: 17 hallazgos (`hallazgos_3A.jsonl`): 1 P1, 3 P2 y 13 P3.

---

## 2. Inventario de puntos de IA o modelo y su capacidad de decidir

| # | Punto | Tipo | Dónde corre | ¿Puede modificar decisiones de trading hoy? | Evidencia | ¿Aporta valor? |
|---|---|---|---|---|---|---|
| 1 | **Cerebro ridge** (`cerebro.py`, `cerebro_vivo.py`, `mercado_unificado.py`) | Regresión ridge lineal (LAMBDA 10), 8 rasgos, indicadores de falta y variable por estrategia | Proceso del bot | **No.** `procesar_candidatas` guarda `plan["cerebro"]` con `solo_mide=True` (bot.py:1016 y siguientes, P01-T02 / ADR-001). La liga lo trata como «selector» no promocionable. La configuración `cerebro.decide: true` no tiene efecto. | Análisis estático de bot.py:912-1150 | **No demostrado** (§4) |
| 2 | **Memoria por vecinos** (`aprendizaje.py`) | k vecinos sobre rasgos | Proceso del bot | **No.** Reducida al probador (P01-T08); `valorar` retirado. Su resto roto en el laboratorio provoca A3-I-001. | Análisis estático y reproducido (A3-I-001) | Solo medición (probador) |
| 3 | **Ballenas** (`ballenas.py`, `ballenas_1h`) | Reglas sobre el flujo de grandes cuentas | Proceso del bot | **No.** `MODULOS_SOLO_OBSERVACION` (P01-T03); van en sombra. | Análisis estático | Inconcluyente (lo mide 1A) |
| 4 | **IA de noticias** (`noticias_ia.py`, Groq `openai/gpt-oss-120b`, reserva `openai/gpt-oss-20b`) | LLM: lectura rápida (sesgo, importancia, postura) e informe profundo de 14 apartados | Proceso del **panel** (`panel.pasada_noticias`) | **No.** Solo escribe `registro/noticias/ia.jsonl`, `ia_estado.json` e `informes.jsonl`. Ningún módulo de decisión los lee (prueba `tests/test_noticias.py` y mi grep). | Análisis estático y grep | **Peor que la línea base** en las posturas (§5) |
| 5 | **Inteligencia de mercado** (`inteligencia.py`) | Reglas y puntuaciones heurísticas; usa la intensidad del LLM | Proceso del panel | **No.** Solo escribe en `registro/noticias/`. Las «propuestas» y los choques con posiciones son texto (prueba `test_inteligencia.SinEfecto`). | Análisis estático | **Peor que la línea base** (§5); alertas descalibradas (A3-I-005) |
| 6 | **Analista de IA** (`analista_ia.py`) y su **escéptico** | LLM (Groq) | **Nada:** archivado | **No.** No lo importa ningún módulo (grep en todo el repositorio). `supervisor.ARCHIVADOS` lo incluye. Prueba `test_sin_analista_ia`, que solo mira la raíz (A3-I-013). | Grep y lectura completa | Escéptico: 9 juicios, todos «en contra» → inconcluyente (§5) |
| 7 | **Analista del TMI** (`agresiva/tmi/analista.py`) | **Determinista** (reglas del prompt original como código); sin LLM | Proceso de la agresiva | **No.** `vivo._paquetes` solo anota en `registro/tmi_analista.jsonl`; la divergencia no cambia la orden y un fallo no detiene la señal. | Lectura completa y vivo.py:330-360 | Explicativo; no se ha medido |
| 8 | **Calendario macro** (`calendario_macro.py`) | Datos estáticos | Proceso del panel (vía inteligencia) | **No.** Lo leen investigación e inteligencia. Archivado en teoría (A3-I-015). | Grep | Informativo; datos agotados (último FOMC el 09/12/2026) |

**Comprobación de aislamiento de Groq** (análisis estático): `grep -rniE "groq|api.groq.com|GROQ_API_KEY"` sobre todos los `.py`.
Solo aparecen `noticias_ia.py`, `analista_ia.py` (archivado, no importado), un docstring de `agresiva/tmi/analista.py` y las
claves de `configuracion.py`. **Las noticias no filtran estrategias deterministas ni el TMI:** ningún archivo de
`agresiva/` importa `noticias`, `inteligencia` ni `noticias_ia`, ni lee `ia_estado`.

---

## 3. Diseño de la decisión (alcance E)

El recorrido de `bot.procesar_candidatas` (bot.py:912-1150) va en este orden:

1. **Estado formal** de la estrategia (`estados_estrategia.estado_efectivo`, con la configuración `SIMULADO_VALIDACION`) y nivel de
   la liga.
2. **Filtros** de entrada: régimen de BTC, funding en contra y mercados del piloto (`simulado.solo_mercados_piloto`).
3. **Bloqueos duros**: pausa, límites de pérdida, datos y conciliación.
4. **Dimensionado** (`riesgo.dimensionar` con `limites_efectivos`), **agregados** (`comprobar_agregados`) y **salto**
   (`comprobar_salto`).
5. El **cerebro** y la **memoria** se calculan y se guardan en `plan` sin efecto.

Observaciones:

- **Evidencia contada dos veces:**
  - El funding entra en el filtro `funding_max_en_contra_pct` y, a la vez, como dos rasgos colineales del cerebro (A3-I-014, sin
    efecto hoy).
  - La liga y el probador usan las mismas sombras, pero esto es medición: no hay un doble filtro.
- **Puntuaciones presentadas como probabilidades:** el cerebro predice R, no probabilidades, y el panel no lo presenta como
  probabilidad.
  - En la inteligencia sí hay escalas 0-100 con «crítico» y una OR probabilística (1 − ∏(1 − w)) sobre pesos que no son
    probabilidades (A3-I-005).
  - Ni el bot ni la IA de noticias calculan un Brier. Correcto: no hay probabilidades que puntuar (lo dice el propio
    `inteligencia.evaluar`).
- **Entradas tardías o bloqueos por el cerebro:** desde P01-T02 no existen.
  - El cerebro se abstiene si faltan rasgos externos (`cerebro_vivo.py:185-187`), pero la abstención no bloquea nada.
  - `contexto_externo.series_cerebro` filtra bien las velas cerradas (`v["t"] + dur <= min(ahora, ts)*1000`) y el funding ≤
    ahora: no hay fuga de futuro en vivo (análisis estático).
- **Independencia:** las ballenas, el cerebro y la memoria quedaron fuera de la decisión por ADR. El riesgo residual es documental:
  textos y configuración que dicen lo contrario (A3-I-011).

---

## 4. El cerebro: validación en el laboratorio y en vivo

### 4.1 Modelo vigente (análisis estático de `cerebro_modelo.json`)

- **Datos generales:** 4 h, n=5 600, variante `cerebro_con_todo`, `estado_laboratorio: no_supera`, entrenado hasta el
  2026-11-28 12:00 y generado el 2026-11-29T08:53:33. **Caduca el 13/12/2026** (`MAX_DIAS_MODELO` 14).
- **Pesos de los rasgos:** bias −0,037; tendencia 0,0049; impulso 0,0603; volatilidad 0,0261; funding8h 0,0862; dif_funding8h −0,0103;
  flujo1 0,0552; flujo6 0,0348; base −0,0223.
- **Indicadores de «falta»** de los 4 rasgos externos: **+0,0694 cada uno** (+0,278 R si faltan todos). Por eso `cerebro_vivo` tiene
  que abstenerse cuando faltan; con toda probabilidad es un efecto de periodo (A3-I-003).
- **Por estrategia:** momentum +0,100, reversión +0,070, fuerza +0,020, ruptura −0,024, retroceso −0,028 y funding_4h −0,139. Gran
  parte de lo que «decide» es la identidad de la estrategia.

### 4.2 Laboratorio del 29/11 (evidencia parcial: `estrategia_elegida.json`)

| Variante | Fuera de muestra | Holdout | Veredicto |
|---|---|---|---|
| Todas las candidatas (sin cerebro) | −0,02 R (n=3 833) | −0,01 R | — |
| cerebro_con_todo | +0,05 R (t 1,33, n=1 017) | +0,093 R (t 1,9, n=567) | no_supera |
| cerebro_solo_hyperliquid | +0,036 R | +0,006 R | no_supera |

Límites de estas cifras:

- La t es **por operación**, con operaciones solapadas en el tiempo: sobrestima la evidencia.
- El walk-forward entrena con `cierre_ts < ini − embargo` (purga y embargo correctos).
- El modelo final se reentrena con todo, holdout incluido (laboratorio.py:847), así que **los coeficientes desplegados nunca se
  evaluaron fuera de muestra** (A3-I-003).

### 4.3 En vivo (evidencia parcial: probador del panel)

Script `scripts/3A_cerebro_vivo.py` → `resultados/3A_cerebro_vivo.json`.

| Fuente | Aceptadas | Rechazadas | Abstenciones | Diferencia (acept. − rech.) |
|---|---|---|---|---|
| aprendizaje.json del repositorio (29/11) | n=36, +0,307 R | n=103, +0,617 R | — | −0,31 R, IC95 bootstrap [−0,75, +0,13] |
| Panel en vivo (09/12) | n=49, +0,111 R (49 % ganan) | n=140, +0,465 R (66,4 %) | n=7, −0,327 R | −0,35 R (sin IC: el panel no da las filas) |

Con los datos del repositorio:

- Spearman(predicción, R) = **−0,0145** (n=139).
- MSE de la predicción **1,82**, frente a **1,43** de predecir la media.
- 27 días distintos.

**Lectura:** no hay evidencia de que el cerebro separe ganadoras de perdedoras; el signo es incluso contrario, aunque el IC incluye
el 0 (**inconcluyente** con 27 días). La comparación está **confundida**: mezcla estrategias (el modelo favorece momentum) y mezcla
operaciones reales con sombras modeladas.

---

## 5. Comparación controlada (alcance B)

Las cuatro condiciones pedidas, con los datos que existen:

| Condición | Qué hay | Resultado | Lectura |
|---|---|---|---|
| **Sin IA** (estrategias deterministas solas) | Es lo que opera hoy | Lo juzga 1A | Línea base |
| **IA actual** (cerebro midiendo; IA de noticias e inteligencia informando) | Probador, marcador y evaluación | Cerebro: aceptadas peor que rechazadas (§4.3). IA de noticias: 45,7 % frente a 51,4 % de «siempre compra» a 24 h (n=35). A 72 h, 0 % (n=6, inconcluyente). Inteligencia: 45,5 % frente a 54,5 % en su horizonte (n=101); a 24 h, 39 % frente a 70,1 % (n=77) | Por debajo de la línea base ingenua; ninguna cifra es independiente (pocos días) |
| **IA solo explicativa** | Analista del TMI (determinista), informes de noticias | Sin métrica de utilidad | No medible con los datos actuales |
| **IA como filtro experimental** | Escéptico archivado (`registro/analista/esceptico.jsonl`) | 9 juicios, **9 «en contra»**; 6 cerradas, 5 perdedoras, R medio −0,571 (`resultados/3A_esceptico.json`) | **Inconcluyente:** sin variación en el veredicto no se puede medir si discrimina |

Los datos existentes **no bastan** para una comparación controlada. Diseño de una evaluación prospectiva en sombra:

### 5.1 Evaluación prospectiva en sombra (prerregistrada)

- **Unidad:** el día UTC. Las propuestas de un mismo día están correlacionadas, así que el bootstrap se hace **por días** y se
  estratifica por estrategia.
- **H1 (cerebro como filtro):** dentro de cada estrategia, el R medio de las propuestas con predicción > umbral supera al de las
  demás. La métrica es la diferencia media ponderada por estrategia.
  - **H0:** diferencia ≤ 0.
  - **Criterio:** IC95 inferior > 0 con bootstrap por días **y** que lo mismo se cumpla en las operaciones reales (no en las sombras
    modeladas).
- **H2 (postura de la IA de noticias):** el acierto de dirección a 24 h de las posturas de confianza alta supera a «siempre compra»
  en el mismo conjunto de casos, tras ajustar por BTC.
  - Unidad: el acontecimiento (la primera postura de cada uno) dentro del día.
  - Métrica: diferencia de acierto, con IC por días.
- **H3 (inteligencia):** lo mismo, con «siempre alcista» como línea base.
  - Los «choques» con posiciones abiertas se miden por el R posterior de la posición frente a las posiciones sin choque del mismo
    día.
- **Tamaño de muestra:**
  - Para detectar una diferencia de 0,15 R con una desviación por operación de ~1,2 R y unas 3 propuestas efectivas al día, harían
    falta del orden de 250 días de propuestas. Es un cálculo aproximado (n ≈ (2,8·1,2/0,15)² / 2 en días con agregación), **no una
    cifra medida**.
  - Mínimo práctico: **60 días distintos** con al menos 1 propuesta en cada grupo antes de mirar.
  - Para H2/H3 (proporciones), detectar 10 puntos frente a una base del 55 % con potencia 0,8 exige unos 390 acontecimientos
    independientes. Mínimo práctico: **30 días** y **150 acontecimientos**.
- **Parada:** una sola mirada al llegar al mínimo, más una mirada de seguridad a mitad que solo para si la diferencia es < 0 con
  IC95 superior < 0 (futilidad).
  - Si no supera, se retira el componente del runtime y no se ajusta y vuelve a probar con los mismos datos.
  - Cualquier cambio del modelo, de los prompts o de los umbrales reinicia la muestra (huella, como en `preregistro.py`).
- **Registro:** para hacerlo sin tocar el bot, basta un script fuera de la huella que lea el probador, `ia_estado.json`
  y `evaluacion.json`.

---

## 6. Noticias e inteligencia (alcance D)

**Archivos leídos enteros:** `noticias.py` (468 líneas), `noticias_ia.py` (815) e `inteligencia.py` (1 686).

### 6.1 Seguridad de la descarga y del XML

- **Lista blanca y redirecciones** (análisis estático): lista blanca de hosts con https, redirecciones manuales solo a hosts
  permitidos (como mucho 3), `MAX_BYTES` de 3 MB y User-Agent genérico. No he visto SSRF: el host sale siempre de la lista fija y
  no de datos del feed.
- **XML:**
  - Se rechazan DOCTYPE y ENTITY en el prólogo, pero el filtro **se esquiva** con un comentario que contiene `<x`
    (reproducido, A3-I-007).
  - Mitigaciones: expat 2.9.0 corta la expansión exponencial, ElementTree no resuelve entidades externas y
    `_entidades_html` neutraliza nombres de 2 o más letras.
  - Riesgo residual bajo.

### 6.2 Fechas, duplicados, rumores y monedas

- **Fechas y zonas horarias:** `parsear` normaliza a UTC (RFC 822 / ISO 8601), y `max_dias` y `horas_max` descartan lo antiguo.
  `calendario_macro.desfase_ny` aplica la regla de horario de verano de EE. UU. vigente desde 2007 sin zoneinfo. Es correcta para
  las fechas de FOMC/IPC, que nunca caen en domingo.
- **Duplicados:** `id_noticia` = sha256(host + path **sin query**), con colisiones reproducidas (A3-I-008). La agrupación en
  acontecimientos (Jaccard de tokens, cifra en $ y entidades) es heurística y no está medida.
- **Rumor frente a hecho:** los niveles N1/N2/N3 están bien planteados («una N3 sola nunca confirma»). Pero:
  - el 73 % de lo recibido viene de diariobitcoin (N3) (A3-I-010);
  - se ha visto una alerta crítica con una sola fuente sobre un titular de opinión (A3-I-005).
- **Monedas:** falsos positivos reproducidos (A3-I-009).

### 6.3 Inyección de prompts y lo que se envía a Groq

- **Qué se envía** (análisis estático):
  - Lectura rápida: `id`, `fuente`, `idioma`, `titulo` y `resumen[:450]`.
  - Informe: además, el contexto público de mercado y la marca `sospechosa`.
  - No se envían datos de la cuenta, posiciones ni secretos. La clave se lee de `.env` en cada consulta y no se guarda.
  - Los errores guardan solo el código de Groq.
- **Defensa de entrada:** la regex `sospechosa` deja pasar 6 de 8 frases de inyección probadas (reproducido, A3-I-006).
- **Defensa de salida:**
  - Listas cerradas para los enumerados.
  - **Sin herramientas** y sin acceso a órdenes ni a configuración.
  - Salida solo informativa.
  - No se cotejan cifras, tickers ni «hechos» (A3-I-016).
- **Daño máximo de una inyección:** textos, posturas e intensidad, y a través de la intensidad, alertas. Nunca operaciones.
- **Modelo, parámetros, reintentos y topes:**
  - temperature 0,2; `response_format: json_object`; `reasoning_effort: low`.
  - `max_tokens` 800 + 450·n (≤ 4 400) en la lectura rápida y 2 600 en el informe.
  - Ante un 429: espera de hasta 45 s y un reintento. Ante el tope diario (`LimiteDiario`): modelo de reserva. Tras otro error: 30
    minutos de espera.
  - Topes por día UTC y modelo: 300 consultas y 180 000 unidades, y 40 informes al día.
  - El 09/12 a las 10:50 UTC los informes estaban agotados y el modelo 120b iba por 177 714/180 000 unidades (A3-I-017).

### 6.4 Valor medido

Ver §5. Por debajo de las líneas base ingenuas, y con «concluyente» calculado mal (A3-I-004).

---

## 7. Fuentes de datos (alcance C)

**Qué he leído:** `contexto_externo.py` entero. De `ballenas.py`, `mercado.py`, `archivo.py` y `coinglass.py` solo el docstring y
las llamadas a la API (por encima: su lógica la juzgan otros).

**Calidad de lo grabado:** script `scripts/3A_huecos_datos.py` → `resultados/3A_huecos_datos.json`, sobre la copia de
`datos_mercado/` y `datos_archivo/` del repositorio (del 22/10 al 29/11).

| Fuente | Origen y llamada | Calidad y latencia observadas | Coste | ¿Entra en decisiones? | Valor |
|---|---|---|---|---|---|
| Velas OHLCV de HL (1 m, 15 m, 1 h, 4 h) | POST /info `candleSnapshot` (motor.py:225, papel.py:312); se archivan en `datos_archivo/velas/` | Solo velas cerradas en vivo (`series_cerebro`, `PreciosArchivo`: cierre ≤ ts, None si tiene más de 2 h); HL da como mucho 5 000 velas por intervalo | Gratis (peso de la API) | **Sí:** señales deterministas, régimen de BTC y simulador | Base del sistema |
| Contexto de activos de HL (OI en $, precio, funding/h) | POST /info `metaAndAssetCtxs` (mercado.py:63, motor.py:181); `datos_mercado/ctx_*` | Paso mediano 68 s; huecos > 1 h solo el 22/10 (arranque) y el 06-07/11 (bot parado); 0 líneas corruptas; funding en **fracción por hora** | Gratis (peso 20; caché de 10 s) | **Sí:** funding actual para la salida por funding extremo (CP-A08) y el dimensionado; el OI es medición | Alto |
| Historia de funding de HL | POST /info `fundingHistory` (papel.py:274, motor) | Caché en disco (`funding_vivo_cache.json`) | Gratis | **Sí:** filtro `funding_max_en_contra_pct` (media de 8 h) y carry | Medio |
| Operaciones grandes (≥ 50 000 $) y flujo por minuto | Websocket `trades` (mercado.py:145); `datos_mercado/flujo_*` y `grandes_*` (guarda direcciones de cuentas) | Paso mediano 60 s; huecos > 1 h el 22/10 y el 06/11 | Gratis | No (medición, ballenas en sombra y anomalías de inteligencia) | Sin demostrar |
| Libro L2 | POST /info `l2Book` (archivo.py:148, papel.py:153, bot.py:753); `datos_archivo/libro_*` | 219 líneas fuera de orden temporal entre monedas (inocuo para el uso por moneda); huecos el 22/10 y el 06-07/11 | Gratis | **Simulador:** llenados de papel.py (equivalencia simulado-real); no en las señales | Alto para la simulación |
| Ballenas (15 cuentas seguidas) | POST /info `clearinghouseState` / `userFills` (bot.py:518-589) | — | Gratis | **No** (`MODULOS_SOLO_OBSERVACION`, P01-T03) | Sin demostrar (lo mide 1A) |
| Binance y Bybit públicos (precio, funding, OI, volumen) | GET `premiumIndex` (`lastFundingRate` = tasa **estimada** del periodo en curso), `openInterest` y velas (contexto_externo.py:62-75); `datos_mercado/externo_*` | Se descarta si el precio se desvía de HL (`no_coincide`, que nunca se limpia: A3-I-012); funding en **%/h** (unidad distinta de `ctx`, bien convertida); un GET de OI por símbolo | Gratis | **No:** rasgos del cerebro (que solo mide) e informe | Bajo (§4) |
| Historia externa para el laboratorio | GET fapi.binance.com, api.binance.com y api.bybit.com (historia_externa.py:81-155) | Caché en `datos_backtest/` | Gratis | Validación (laboratorio) | Medio |
| CoinGlass | GET open-api-v4.coinglass.com (con clave) | Desactivada (sin clave; P01-T07) | De pago | No | — |
| Liquidaciones (deducidas del OI) | mercado.py | `mercado.liquidaciones.activo: false` (CP-E09) | — | No | Negativo en el laboratorio (−0,039 R según CLAUDE.md) |
| Noticias RSS (23 fuentes) | `noticias.FUENTES`, proceso del panel | 3 fuentes rotas; el 73 % de lo recibido es de una N3 (A3-I-010) | Gratis | **No** | Por debajo de la línea base (§5) |
| IA de noticias | Groq gpt-oss-120b / 20b | Topes agotados a las 10:50 UTC (A3-I-017) | Plan gratuito | **No** | Por debajo de la línea base (§5) |
| Stablecoins | GET stablecoins.llama.fi (DefiLlama) | — | Gratis | No | Informativo |
| Calendario macro | `calendario_macro.json`, estático | Último FOMC el 09/12/2026 y último CPI el 13/01/2027 (A3-I-015) | Gratis | No | Informativo; agotado |
| On-chain | **No hay** fuente on-chain propia (solo las direcciones de las operaciones grandes de HL y DefiLlama) | — | — | No | — |
| Sentimiento | Solo la lectura del LLM sobre titulares | — | — | No | Por debajo de la línea base |
| Correlaciones | Régimen de BTC (EMA200) en decisión; ajuste por BTC en la evaluación de inteligencia | — | — | **Sí** (régimen de BTC) | Lo juzga 1A |

**Contraste con las API públicas:** no lo he hecho (no he enviado peticiones a HL, Binance ni Bybit). Las comprobaciones son del
código y de los datos grabados.

---

## 8. Fuentes externas consultadas (alcance F)

**Límite de método:**

- WebFetch no pudo descargar páginas: `genai.owasp.org` y `console.groq.com` dan `ENOTFOUND` porque están fuera de la red
  permitida de la sesión, y por eso no lo intenté con más hosts.
- Todo lo de abajo viene de **resúmenes del buscador (WebSearch, 10/12/2026)**, no de leer la página completa. Las cifras citadas
  deben comprobarse en la fuente original antes de basar en ellas una decisión.
- No he usado ningún LLM externo para analizar el código.

| # | Fuente (URL) | Autor y fecha | Hallazgo relevante | Aplicabilidad aquí | Límites |
|---|---|---|---|---|---|
| F1 | https://genai.owasp.org/llmrisk/llm01-prompt-injection/ (página no descargada); resúmenes en https://www.hackerone.com/blog/owasp-top-10-llms-2025-how-genai-risks-are-evolving y https://cloudsecurityalliance.org/blog/2025/05/09/the-owasp-top-10-for-llms-csa-s-strategic-defense-playbook | OWASP GenAI Security Project, 2025; HackerOne; CSA (05/2025) | La inyección indirecta (contenido externo con instrucciones) es el riesgo n.º 1. Medidas: control de privilegios, separar el contenido externo del prompt, aprobación humana y defensa en profundidad. **Pedir al modelo en el prompt que «ignore instrucciones» no es fiable.** | `noticias_ia` cumple lo esencial: sin privilegios, sin herramientas, salida informativa y enumerados cerrados. Falla en confiar en la regex y en la frase del prompt (A3-I-006), y en dejar que la intensidad del LLM mueva alertas (A3-I-005) | Fuente secundaria; la página oficial no se pudo leer |
| F2 | https://console.groq.com/docs/rate-limits (resumen del buscador) | Groq (página fechada por el buscador hace unos 678 días) | gpt-oss-120b en el plan Developer: 30 RPM, 1 000 RPD, 8 000 TPM y 200 000 TPD. La página de modelos da otras cifras (250 000 TPM). El límite real está en la consola de cada cuenta. | Coincide con lo que dice CLAUDE.md («fuentes de terceros, sin comprobar en la consola»). El tope interno de 180 000 unidades al día por modelo está por debajo de 200 000 TPD. | Cifras contradictorias y antiguas; no son del plan gratuito concreto de la cuenta |
| F3 | https://arxiv.org/pdf/2508.10925 (tarjeta del modelo gpt-oss-120b y gpt-oss-20b) | OpenAI, 05/08/2025 | Alucinación en SimpleQA de 0,782 y en PersonQA de 0,491 (sin navegación), más que o4-mini. Los modelos pequeños saben menos del mundo. | Apoya A3-I-016: los informes de 14 apartados con cifras y la reserva de 20b necesitan cotejo de contenido; no basta validar el formato JSON | Benchmarks de conocimiento factual, no de resumen con contexto; el contexto que se envía reduce el riesgo, pero no lo elimina |
| F4 | https://arxiv.org/abs/2304.07619 | A. Lopez-Lira y Y. Tang, 2023 (varias versiones; v6) | Las puntuaciones de titulares hechas por un LLM predicen rendimientos diarios de acciones fuera de muestra. La v6 dice que el rendimiento de la estrategia **baja a medida que se adoptan los LLM** y que la reacción inicial no se puede operar. | Hay base para esperar *algo* de señal en las noticias, pero en acciones, con un universo amplio y sin costes de perpetuos. El resultado en vivo del bot (por debajo de la línea base) no lo contradice: puede no haber ventaja que operar. | Mercado distinto (acciones de EE. UU.); preprint |
| F5 | https://arxiv.org/abs/2204.05781 y https://link.springer.com/article/10.1007/s10690-024-09510-6 (resúmenes) | Ider y Lessmann (preprint, 2022); artículo en Springer (2024) | Hay asociación entre el sentimiento de las noticias y los rendimientos o la volatilidad del bitcoin, con evidencia **mixta**; el volumen de noticias pesa más que el sentimiento (tesis de Helsinki); Polasik et al. (2015), citado por Ider y Lessmann | La evaluación del bot debería controlar el **volumen de noticias** y la volatilidad, no solo la dirección | Solo se vieron extractos |
| F6 | https://en.wikipedia.org/wiki/Purged_cross-validation y https://www.interactivebrokers.com/campus/ibkr-quant-news/cross-validation-in-finance-purging-embargoing-combination/ | Basado en M. López de Prado, *Advances in Financial Machine Learning* (2018), cap. 7 | Purga de las filas de entrenamiento cuyo intervalo se solapa con la prueba, más un embargo posterior | `cerebro.walk_forward` entrena con `cierre_ts < ini − embargo` (correcto). Pero el reajuste final con el holdout (A3-I-003) y las t por operación con operaciones solapadas (§4.2) no tienen en cuenta el solapamiento. | Fuentes secundarias; libro no consultado |
| F7 | https://apps.dtic.mil/sti/pdfs/ADA459827.pdf (Gneiting y Raftery, *JASA* 102(477):359-378, 2007) | T. Gneiting y A. Raftery, 2007 | Las reglas de puntuación estrictamente propias (Brier para eventos binarios, Brier 1950) incentivan pronósticos honestos | Ni la IA ni la inteligencia dan probabilidades, así que el Brier no se puede calcular (correcto que no lo hagan). Si se quiere evaluar calibración, la IA debería dar una probabilidad numérica y puntuarla con Brier o log score. | No se leyó el texto sobre calibración y precisión |
| F8 | https://docs.python.org/3.12/library/xml.html y https://pypi.org/project/defusedxml/ | Python Software Foundation; C. Heimes (defusedxml) | Expat ≥ 2.4.1 no es vulnerable a billion laughs ni a quadratic blowup; para XML no fiable en servidor se recomienda defusedxml | Coherente con lo reproducido (expat 2.9.0 bloquea la expansión exponencial); la solución de A3-I-007 es defusedxml | — |

---

## 9. Análisis de causa raíz (alcance G)

1. **Cambios de arquitectura por ADR sin barrido de dependientes** (A3-I-001, A3-I-011 y A3-I-015).
   - P01-T02, P01-T03, P01-T07 y P01-T08 cambiaron quién decide y qué está archivado, pero no se buscaron todos los llamantes
     (`Memoria.valorar` en el laboratorio) ni los textos y claves que describen el diseño antiguo.
   - Las pruebas de «barrera» comprueban textos concretos en archivos concretos (`panel.py`, la raíz), no el grafo real de
     importaciones.
2. **Partes críticas que solo se ejecutan una vez por semana y sin prueba de humo** (A3-I-001). El laboratorio corre los domingos,
   tarda horas y ninguna prueba lo ejecuta de punta a punta. Además, la agenda da por hecha la ejecución aunque fracase.
3. **Métricas de evaluación que cuentan predicciones y no unidades independientes** (A3-I-002 y A3-I-004). Se repite en el
   probador del cerebro, en el marcador de la IA de noticias y en la evaluación de inteligencia: n ≥ 30 predicciones se toma como
   suficiente aunque salgan de pocos días.
4. **Heurísticas presentadas con lenguaje de certeza** (A3-I-005). Escalas 0-100 con «crítico» y una agregación pseudoprobabilística
   sin calibrar. El propio INFORME.md reconoce que no están calibradas, pero la interfaz no lo transmite.
5. **Defensas por lista de patrones** (A3-I-006 y A3-I-007): regex para la inyección y búsqueda de texto para el DOCTYPE, en vez de
   herramientas estructurales (defusedxml, delimitación y considerar todo el texto externo como no fiable).
6. **Datos copiados a mano sin caducidad** (A3-I-015): calendario macro y lista de fuentes comprobada solo con búsquedas.

---

## 10. Hallazgos (detalle en `hallazgos_3A.jsonl`)

| Id | Sev. | Verificación | Título breve |
|---|---|---|---|
| A3-I-001 | P1 | reproducido | El laboratorio semanal falla (Memoria.valorar) y el cerebro caduca el 13/12 |
| A3-I-002 | P2 | evidencia parcial | El cerebro no tiene valor demostrado (en vivo y en el laboratorio) |
| A3-I-003 | P3 | análisis estático | Modelo desplegado reentrenado con el holdout; «falta» = +0,28 R |
| A3-I-004 | P2 | evidencia parcial | «Concluyente» con 30 casos correlacionados; IA e inteligencia por debajo de la línea base |
| A3-I-005 | P2 | evidencia parcial | Puntuaciones sin calibrar presentadas como «crítico» |
| A3-I-006 | P3 | reproducido | Defensa de inyección de entrada débil |
| A3-I-007 | P3 | reproducido | Bypass del filtro DOCTYPE del prólogo |
| A3-I-008 | P3 | reproducido | id_noticia ignora la query |
| A3-I-009 | P3 | reproducido | Falsos positivos de monedas |
| A3-I-010 | P3 | evidencia parcial | 3 fuentes rotas; 73 % de una fuente N3 |
| A3-I-011 | P3 | análisis estático | Textos y configuración dicen que el cerebro decide |
| A3-I-012 | P3 | análisis estático | no_coincide nunca se limpia |
| A3-I-013 | P3 | análisis estático | La prueba de Groq solo mira la raíz |
| A3-I-014 | P3 | análisis estático | El funding entra dos veces en los rasgos |
| A3-I-015 | P3 | reproducido | calendario_macro «archivado» pero usado; datos agotados |
| A3-I-016 | P3 | análisis estático | Salida del LLM validada solo en la forma |
| A3-I-017 | P3 | evidencia parcial | Topes de la IA agotados a media mañana UTC |

---

## 11. Lo NO verificado

- **Log del laboratorio del 06/12:** no está ni en el repositorio ni en el panel. Que en vivo falle por A3-I-001 es muy probable
  (mismo código y misma configuración), pero no está confirmado con el log.
- **Tasa de cifras alucinadas en los informes de la IA:** no medida. Exigiría contrastar cada informe con sus fuentes, que no
  están archivadas completas.
- **Llamadas reales a Groq:** no hechas, por regla. Los límites del plan gratuito vienen de la documentación pública (§8), no de la
  consola de la cuenta.
- **Funcionamiento de las 23 fuentes RSS desde aquí:** no descargadas. Su estado sale de la pestaña Fuentes del panel en vivo.
- **Utilidad del analista del TMI:** no hay métrica.
- **Frecuencia real de colisiones de `id_noticia`** en las fuentes reales.
- **Contraste con las API públicas** (HL /info, Binance y Bybit): no lo he hecho. La calidad de los datos se ha medido sobre lo grabado
  en el repositorio (22/10-29/11), no sobre el PC en vivo.
- **Fuentes externas (§8):** leídas solo a través de resúmenes del buscador. La página oficial de OWASP y la documentación de Groq
  no se pudieron descargar.
- Lógica interna de `ballenas.py`, `mercado.py`, `archivo.py` y `coinglass.py`: solo por encima (la juzgan otros auditores).

---

## 12. Archivos de esta parte

Todos en `/home/user/bot-ballenas/auditoria_integral_2026-12/auditor3/`:

- `informe_3A.md` (este informe), `hallazgos_3A.jsonl` (17 hallazgos) y `cobertura_3A.tsv`.
- **Scripts:**
  - `scripts/3A_lab_con_aprendizaje.py`
  - `scripts/3A_cerebro_vivo.py`
  - `scripts/3A_defensas_noticias.py`
  - `scripts/3A_esceptico.py`
  - `scripts/3A_huecos_datos.py`
  - `scripts/3A_hallazgos_fuente.py`, que genera el JSONL.
- **Resultados:**
  - `resultados/3A_lab_con_aprendizaje.txt`
  - `resultados/3A_cerebro_vivo.json`
  - `resultados/3A_defensas_noticias.json`
  - `resultados/3A_esceptico.json`
  - `resultados/3A_huecos_datos.json`

Los archivos `scripts/3B_*` de esta carpeta son de la parte 3B, no de esta.

---

## Anexo (10/12/2026): fuentes descargadas de verdad

- **Qué cambió:** la red de la sesión permitió `genai.owasp.org`, `console.groq.com`, `www.w3.org` y `arxiv.org`, y las
  fuentes de §8 se descargaron con curl a través del proxy. Las URL, los códigos HTTP y el SHA-256 están en
  `resultados/A3_fuentes_consultadas.json`.
- **Hallazgos actualizados** (campo `fuentes`): A3-I-002, I-003, I-004, I-005, I-006, I-016 e I-017. Ninguno cambia de tipo de
  verificación.
- **Datos confirmados en la fuente original:**
  - Límites de Groq para gpt-oss-120b y 20b: 30 RPM, 1K RPD, 8K TPM y 200K TPD («base limits for the Developer plan»).
  - Tabla 9 de la tarjeta de gpt-oss: tasa de alucinación del 20b de reserva de 0,914 en SimpleQA y 0,532 en PersonQA.
  - Mitigaciones de OWASP LLM01 y LLM09.
- **Inaccesible:** SSRN (403). Se sustituyó por arXiv 2207.07048 (Kapoor y Narayanan) sobre fugas.
- **El informe unido del auditor 3** es `../03_AUDITORIA_IA_DATOS_PRODUCTO.md`.
