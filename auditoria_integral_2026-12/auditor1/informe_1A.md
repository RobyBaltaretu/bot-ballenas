# Informe 1A — Auditor 1 (trading cuantitativo)

Auditoría integral independiente del bot «bot-ballenas», parte 1A: estrategias, operaciones simuladas, backtest y
validación, y riesgo. El código auditado es el commit `8c7a665`. HEAD `6f45f48` solo añade los archivos de la fase 0.

> **Estado del documento:** se escribe por fases (lo pidió el coordinador). Cada apartado dice si está terminado.
> Lo que no llegué a revisar está en el apartado 9 («No verificado») y en `cobertura_1A.tsv`.

**Cómo se clasifica cada afirmación:**

- **[R] reproducido:** ejecutado por mí; el script está en `scripts/` y la salida en `resultados/`.
- **[E] análisis estático:** sale de leer el código.
- **[P] evidencia parcial:** datos en vivo o de terceros que no puedo comprobar del todo.
- **[H] hipótesis.**

Ninguna cifra de rentabilidad de este informe es una promesa. Todas son de simulación con supuestos que se indican.

**Seguridad.** No he enviado órdenes ni he llamado a `/exchange`. Fuera de mis carpetas solo he hecho:

- `POST /info` público de Hyperliquid (velas);
- GET de solo lectura a `https://bot.kreatyalabs.com/api/...`.

He ejecutado código del bot solo en una copia privada. No he leído secretos. No he modificado el repositorio fuera de
`auditoria_integral_2026-12/auditor1/`.

---

## 1. Resumen (provisional; se cierra al final)

1. **Ninguna de las dos estrategias que operan hoy en simulado tiene ventaja demostrada** [R].
   - **ruptura_4h** con la configuración actual, en 3,9 años (2023-01 a 2026-12) de velas de 15 min de Binance
     reagrupadas a 4 h: R medio **+0,017** (n 586, IC 95 % por bloques de días −0,11..+0,14).
   - La misma regla como la valida el laboratorio da **−0,012 R** (n 2 901, IC −0,11..+0,08).
   - **fuerza_4h** como se opera hoy: **+0,34 R**, pero **n 37 en 3,8 años**, IC −0,26..+0,98. Es inconcluyente.
   - En la población del laboratorio, fuerza_4h da +0,13 R (n 260, IC −0,09..+0,37).
   - Tras corregir por las cinco hipótesis fijadas de antemano (Holm), ninguna R > 0 es significativa.
   - La cartera conjunta del piloto (1 % por operación y 3 posiciones) gana +5,7 % en 3,8 años: CAGR 1,5 %, caída
     máxima 24,8 %, Sharpe 0,17. Mantener BTC dio +148 % (CAGR 26 %, caída 66 %).
2. **El laboratorio valida una población distinta de la que se opera** [R][E].
   - No simula ninguno de estos filtros, que en producción dejan pasar ~20 % de las señales del laboratorio:
     régimen de BTC, funding en contra, volatilidad extrema, solo 10 mercados, persecución, horquilla, profundidad y
     límites de cartera.
   - Con 3 huecos, la cartera toma operaciones peores que la media: en ruptura, −0,085 R las tomadas frente a +0,024 R
     las rechazadas.
3. **El supuesto intrabar «peor» con velas de 4 h penaliza las salidas con sin pérdidas y cobro parcial** [R].
   - Con velas de 15 min y la gestión del bot en vivo, la salida actual de ruptura pasa de −0,012 R a +0,063 R.
   - Así, la ventaja de «solo stop + tiempo», que el laboratorio del 29/11 da por significativa, baja de +0,14 R
     (t 3,6) a **+0,064 R (t 1,9; IC −0,01..+0,15)**.
4. **fuerza_4h, tal como está configurada, no puede acumular evidencia** [R].
   - Da unas 9,5 operaciones al año y ha tenido 0 señales desde el 03/12.
   - El filtro de régimen la convierte en una apuesta direccional: 0 % de rebalanceos con largos y cortos a la vez.
   - Su resultado depende de la fase arbitraria del rebalanceo: con las 12 fases probadas, R medio entre −0,12 y +0,26.
5. **El laboratorio semanal falla desde el 30/11 sin avisar** [R] (A1-Q-001, P1). Los veredictos vigentes son del 29/11.

---

## 2. Las estrategias que operan hoy: reglas y clasificación (terminado)

En simulado solo `ruptura_4h` y `fuerza_4h` pueden abrir posiciones: `config.json → estados_estrategia`
(`SIMULADO_VALIDACION` desde el 02/12, en vigor el 03/12 a las 07:42 UTC). El resto se mide en sombra o está archivado.

Los parámetros vigentes son los que eligió el laboratorio el 29/11 (`estrategia_elegida.json`). Los dos veredictos son
**no_supera**.

### 2.1 ruptura_4h (`senales.m_ruptura`, `senales.py:137-150`)

**Hipótesis.** Una moneda que rompe su rango de 20 velas de 4 h a favor de la tendencia, con la volatilidad
despertando, sigue moviéndose: es el «breakout» de Donchian y una forma de momentum de serie temporal.

**Fórmulas** (vela `i` cerrada; `c`, `h` y `l` son cierre, máximo y mínimo):

- **Largo:** `c[i] > max(h[i-n..i-1])`, `c[i] > EMA_ema[i]` y `EMA[i] > EMA[i-3]`.
- **Corto:** lo simétrico.
- **Volatilidad mínima:** `ATR14[i] ≥ vol_min × media(ATR14, 50)[i]`.
- **Stop:** `sl_pct = sl_atr × ATR14[i] / c[i] × 100`.
- **Fuerza:** `(c − máx) / ATR`. Solo ordena candidatas; no cambia el tamaño.
- **Parámetros elegidos:** `n=20, ema=100, vol_min=1.1, sl_atr=2.5`.
- **Rejilla:** n {20, 40} × ema {50, 100} × vol_min {0,8, 1,1} × sl_atr {1,5, 2,5}, es decir, 16 variantes.

**Salida** (`estrategia.SimSalida`, `estrategia.py:116-262`; en vivo, `gestor.py`):

- stop a 1 R;
- sin pérdidas al avanzar 1 R (`salida.breakeven_tras_r` del bloque global);
- objetivo 1 a 1,5 R con cobro del 50 % y stop a sin pérdidas;
- stop dinámico a 1,5 R tras el objetivo 1; en vivo solo se mueve al cerrar la vela de 4 h (CP-M04);
- objetivo final a 4 R;
- cierre por tiempo a las 30 velas (5 días).

**Entrada en vivo.** Orden con el precio del cierre de la vela (`motor.py:455-500`, `bot.procesar_candidatas`).
Tamaño por riesgo:

- 1 % del valor de la cuenta (límites del piloto en simulado, `simulado.limites: "piloto"`);
- apalancamiento máximo 2;
- como mucho 3 posiciones y 3 % de riesgo abierto.

**Clasificación de cada regla:**

| Regla | Dónde | Clasificación | Por qué |
|---|---|---|---|
| Romper el máximo o mínimo de 20 velas | `senales.py:144-149` | **sin evidencia** [R] | El laboratorio da +0,03 R fuera de muestra (t 1,0) y −0,001 en el holdout. Mi backtest da −0,012 R (4 h) o +0,063 R (15 min); en ningún caso significativo. Sí supera al lado al azar: con las mismas entradas y lado aleatorio, −0,10 R, p < 0,01. La dirección tiene algo de información, pero los costes y la salida se la comen. |
| Filtro de tendencia EMA100 y pendiente de 3 velas | `:146` | sin evidencia [R] | EMA 50 frente a 100 apenas cambia el resultado (rejilla: −0,011 frente a −0,012). |
| `vol_min` 1,1 | `:142-143` | sin evidencia; **redundante con el stop ancho** [R] | Con `sl_atr` 2,5, vol_min 0,8 da −0,06 R y 1,1 da −0,01 R. El efecto es de cantidad (menos operaciones y menos coste total), no de ventaja. |
| Stop a 2,5 ATR | `:134` | sin evidencia; **las 8 variantes con 1,5 ATR son perjudiciales** [R] | Con 1,5 ATR, todas pierden −0,20..−0,22 R (t −6,5..−10): los costes en R son mayores y el stop salta por ruido. |
| `sl_max` 12 % (filtro global) | `bot.py:744`, `laboratorio.py:183` | **correcta con evidencia parcial, pero deja la estrategia inoperante en volatilidad alta** [R][P] | Sin ese tope, el laboratorio empeora: −0,047 R frente a −0,012. Pero del 03/12 al 09/12 descartó 53 de 94 señales, BTC y ETH incluidos (stops del 12,9-13,1 %). |
| `sl_min` 0,25 % y costes ≤ 20 % del riesgo | `riesgo.py:100-110` | correcta (aritmética) [E] | Con 4 h casi nunca actúa. |
| Sin pérdidas a 1 R, antes del objetivo 1 (1,5 R) | `config.json → salida.breakeven_tras_r` | **sin evidencia; probablemente perjudicial** [R] | Con 4 h y el criterio «peor»: «stop sin pérdidas» = 608 de 2 901 cierres y la salida resta 0,14 R frente a solo stop + tiempo (IC +0,05..+0,24). Con 15 min la diferencia baja a +0,064 R (IC −0,01..+0,15). Además viene del bloque `salida` global, no de la estrategia: la regla de ruptura hereda un valor pensado para otras. |
| Cobro del 50 % a 1,5 R, stop dinámico a 1,5 R y objetivo a 4 R | `senales.py:276` | sin evidencia [R] | Mismo estudio. Los cierres por «objetivo final» son 113 de 2 901 (+2,73 R de media). |
| Tiempo máximo de 30 velas | `senales.py:277` | sin evidencia [E] | No se ha probado otra duración: no hay rejilla. |
| Régimen de BTC (solo a favor de BTC > EMA200 de 4 h) | `bot.py:1003-1010`; se calcula en `motor.py:494` | **sin evidencia en el laboratorio; contradice la validación** [R] | El laboratorio no lo aplica. En mi backtest sube el R de −0,012 a +0,020 (no significativo). El estudio de la fase 5 (V05) le daba −0,17 R evitados en ruptura (t −2,2). Elimina el 13 % de las señales del piloto. |
| Funding en contra ≤ 0,005 %/h | `bot.py:774-775` | sin evidencia [R] | +0,02 R en producción (no significativo). Quita el 4 % de las señales. |
| Volatilidad extrema (última vela de 1 h > 4 ATR) | `bot.py:776-781` | **sin evidencia; quizá perjudicial** [R] | Sin él: +0,029 R frente a +0,017 en producción. En el laboratorio: −0,022 con él y −0,012 sin él. Coincide con V05 (quita rupturas que ganan). |
| Persecución ≤ 0,3 R desde el precio de la señal | `bot.py:748-751` | correcta (protege) [E] | No se puede reproducir sin los precios de los segundos posteriores al cierre. |
| Horquilla ≤ 0,15 %, profundidad e impacto | `bot.py:752-770` | correctas (protegen) [E] | No reproducibles sin libro histórico. |
| Solo los 10 mercados del piloto | `bot.py:1031-1034` | **excesivamente restrictiva para acumular evidencia** [R] | Deja ~150 operaciones al año frente a ~740 en el universo del laboratorio. Es coherente con el real futuro, pero la evidencia se acumula 5 veces más despacio. |
| 3 posiciones y 1 % por operación | `riesgo.limites_efectivos` | correcta como control de riesgo; **sesga la muestra** [R] | La cartera toma, por orden de llegada, las operaciones peores (−0,085 R frente a +0,024 de las rechazadas en el laboratorio). El R por operación del laboratorio no es lo que gana la cartera. |
| Largos frente a cortos | — | **asimetría no explotada; pendiente** [R] | En el laboratorio (29/11): cortos +0,155 R (524) y largos −0,054 (781). En mi backtest: cortos +0,163 (t 2,3) y largos −0,123 (t −2,4). Es dentro de muestra y con dos pruebas mirando; no es una regla validada. |

### 2.2 fuerza_4h (`senales.m_fuerza`, `senales.py:193-210`; ranking en `rangos_fuerza`, `:242-267`)

**Hipótesis.** Momentum transversal: las monedas que más han subido en ~7 días (medido en ATR) siguen subiendo en las
dos semanas siguientes, y las que más han bajado siguen bajando. Es una cartera larga-corta que se rebalancea.

**Fórmulas.**

- Puntos = `(c[i] − c[i−lookback]) / ATR14[i]` (`puntos_fuerza`).
- En cada vela se ordena el universo; solo hay ranking si hay ≥ 6 monedas.
- Solo hay señal si `int(t_apertura // 4h) % rebalanceo == 0`, es decir, cada 84 velas = 14 días, con la fase anclada
  al 01/01/1970.
- Largo si el puesto desde arriba es < `top` y los puntos > 0; corto si el puesto desde abajo es < `top` y los
  puntos < 0.
- Stop de seguridad a 2,5 ATR, sin objetivo; cierre a las `rebalanceo − 1` = 83 velas.
- **Parámetros:** `lookback=42, rebalanceo=84, top=2, sl_atr=2.5`. Rejilla de 24 variantes.

**Ranking en vivo** (`motor.py:463-470`): entre las monedas del universo de ese momento. Son las 40 de más volumen de
Hyperliquid con ≥ 3 M$, más `incluir_siempre`, unas 45. **Ranking en el laboratorio:** las 37 monedas del pool que
existen HOY, y luego se descartan las operaciones fuera del universo de su fecha.

| Regla | Clasificación | Por qué |
|---|---|---|
| Momentum transversal de 7 días, top/bottom 2 | **sin evidencia** [R] | Laboratorio (29/11): +0,072 R fuera de muestra (t 0,45), holdout +0,175 (50), PBO 0,557, DSR 0,04. Mi backtest, población del laboratorio: +0,128 R (t 1,1; IC −0,09..+0,37). Frente al lado al azar, p 0,053. |
| Fase del rebalanceo anclada al epoch | **sin evidencia; fragilidad** [R] | Misma regla con las 12 fases (0, 7, …, 77 velas): R medio −0,123..+0,258; la media de las fases ≈ +0,06. La fase elegida queda en la parte alta. Ni el laboratorio ni la liga prueban la fase. |
| Stop de seguridad a 2,5 ATR | sin evidencia [R] | Con 3,5 ATR: +0,098 frente a +0,128. Convierte la cartera en operaciones sueltas que salen a destiempo. |
| Régimen de BTC aplicado a fuerza | **contradictoria con la hipótesis y perjudicial en la muestra** [R] | Una cartera larga-corta necesita los dos lados. Con el filtro, en producción, 0 % de los rebalanceos tienen largos y cortos (81 % largos). En el laboratorio, el filtro baja el R de +0,128 a +0,051 y la n de 260 a 139. |
| Solo los 10 mercados del piloto | **excesivamente restrictiva** [R] | Para operar, una de las 10 tiene que quedar entre las 2 primeras o las 2 últimas de ~40: **~9,5 operaciones al año** (37 en 3,8 años). Para las 60 de la liga hacen falta ~6 años; para 30 fechas distintas (promoción), ~3. 0 señales desde el 03/12. |
| Universo del ranking: laboratorio (37 de hoy) frente a vivo (~45 de ahora) | **diferencia backtest-producción** [E] | El laboratorio rankea un universo fijo elegido hoy (sesgo de supervivencia); el vivo, el del momento. Mi backtest usa las 40 de más volumen de Binance en cada día. |

### 2.3 Otras estrategias y vías (resumen)

Están en sombra o archivadas, así que no abren posiciones.

- **Archivadas o apagadas:** retroceso_4h, reversion_4h, funding_4h, momentum_4h y todas las de 1 h.
- **Ballenas:** solo observación (P01-T03).
- **Liquidaciones:** apagada (CP-E09).
- **Cartera de funding:** archivada (P01-T04).
- **Cerebro, memoria y exploración amplia:** solo miden (P01-T02 / ADR-001).
- **El carry** tiene su propio hilo y cuenta ficticia: apartado 6.

Las reglas de los módulos están en `senales.py:153-232`; su detalle va en el apartado 6, cuando lo complete.

---

## 3. Backtest propio de ruptura_4h y fuerza_4h (terminado; [R])

### 3.1 Criterios fijados ANTES de mirar resultados

Están copiados de la cabecera de `scripts/1A_backtest.py`, escrita antes de ejecutarlo.

- **H1:** ruptura_4h como se opera hoy en simulado (parámetros del 29/11, 10 mercados del piloto y filtros de
  producción reproducibles) tiene R medio neto > 0.
- **H2:** lo mismo para fuerza_4h.
- **H3:** ruptura_4h como la valida el laboratorio (universo amplio, sin filtros de producción) tiene R > 0.
- **H4:** lo mismo para fuerza_4h.
- **H5:** la salida actual de ruptura rinde lo mismo que «solo stop + tiempo» con las mismas entradas (bilateral).

**Cómo se contrasta:**

- una cola, α = 0,05, corrección de Holm sobre H1..H5;
- la unidad independiente es el día de entrada (t por días);
- IC 95 % del R por operación con bootstrap de bloques móviles de 10 días de calendario (2 000 remuestreos,
  semilla 20261210);
- con < 30 operaciones o < 20 días, «inconcluyente».

### 3.2 Datos y método

- **Velas:** de 15 min de Binance USDT-M de 214 monedas, del 01/01/2023 al 05/12/2026. Se reagrupan a 4 h sin tocar
  los originales (`scripts/1A_prep_datos.py`). También se calcula el rango de la última vela de 1 h frente al ATR14 de
  1 h, para el filtro de volatilidad extrema.
- **Funding:** de Binance (registros de 8 h), pasado a %/h según el intervalo de cada registro.
- **Código del bot:** importado de una copia privada en `8c7a665`: `senales.m_ruptura`, `m_fuerza`, `puntos_fuerza`,
  `btc_alcista_en`, `estrategia.SimSalida`, `riesgo.costes_excesivos`, `validacion.universo_en_el_tiempo` y
  `cartera_produccion`.
- **Entrada:** como `laboratorio.simular_entrada`. Apertura de la vela siguiente con deslizamiento de 0,02 % + 5 % del
  ATR relativo; comisión tomadora del 0,045 % y creadora del 0,015 % en los objetivos; funding sumado.
- **Ocupación:** una operación por moneda a la vez.
- **Universo:** las 40 monedas de más volumen de los 30 días anteriores, cada día (point-in-time, entre las 214).
  Siguen las limitaciones del apartado 3.6.
- **Poblaciones:**
  - «lab»: universo amplio, filtros de stop y costes;
  - «prod»: 10 mercados del piloto, más régimen de BTC, funding en contra y volatilidad extrema;
  - ablaciones de cada filtro.
- Resumen completo en `resultados/1A_backtest_resumen.json`. Operaciones en
  `resultados/1A_bt_{ruptura,fuerza}_{lab,prod}.csv`. Salidas con 15 min en `resultados/1A_salidas_15m_*.json`.

### 3.3 Resultados principales

| Población | n | Días | R medio | IC 95 % (bloques de días) | t por días | Acierto | PF | Caída máx. (R) | Peor racha |
|---|---|---|---|---|---|---|---|---|---|
| ruptura «lab» (4 h, «peor») | 2 901 | 816 | −0,012 | −0,110..+0,081 | −0,27 | 37,2 % | 0,97 | 121 | 35 |
| ruptura «lab», salidas con 15 min | 2 901 | 816 | +0,063 | −0,053..+0,171 | 1,38 | — | — | — | — |
| ruptura «prod» (4 h) | 586 | 332 | +0,017 | −0,106..+0,143 | 0,29 | 38,6 % | 1,04 | 30 | 11 |
| ruptura «prod», salidas con 15 min | 586 | 332 | +0,088 | −0,059..+0,224 | 1,37 | — | — | — | — |
| fuerza «lab» | 260 | 99 | +0,128 | −0,089..+0,369 | 1,11 | 36,9 % | 1,21 | 24 | 12 |
| fuerza «prod» | 37 | 33 | +0,338 | −0,262..+0,976 | 1,07 | 35,1 % | 1,59 | 6 | 5 |

**Referencias:**

- **Lado al azar** con las mismas entradas, stop, salida y costes (1 000 sorteos):
  - ruptura «lab»: −0,100 R (percentiles 5-95: −0,128..−0,072);
  - ruptura «prod»: −0,093;
  - fuerza «lab»: −0,023 (p 0,053);
  - fuerza «prod»: +0,121 (p 0,17).
- **Regla sin filtros:** es la población «lab».
- **Mantener BTC** en el mismo periodo: +148 %, CAGR 26,2 %, caída máxima 66 %.
- **«BTC > EMA200»** (`validacion.cartera_tendencia_btc`): +155 %, caída 33 %.

**Contrastes** (p de una cola por días; Holm entre paréntesis):

- H1: 0,387 (0,77). H2: 0,147 (0,54). H3: 0,608 (0,77). H4: 0,134 (0,54).
- **H5: 0,0003 (0,0015) con velas de 4 h**. Con 15 min, t 1,93, es decir, p bilateral ≈ 0,054 (no significativo).
- Variantes probadas en total: 128. Con Bonferroni sobre todas, el listón sube a t ≈ 3,5.

### 3.4 Ablación de los filtros de producción (ruptura, 4 h)

Las diferencias no son significativas: los IC se solapan del todo.

| Población | n | R medio |
|---|---|---|
| prod | 586 | +0,017 |
| prod sin régimen | 696 | +0,003 |
| prod sin funding | 617 | −0,003 |
| prod sin volatilidad extrema | 595 | **+0,029** |
| prod sin `sl_max` 12 % | 628 | +0,008 |
| prod en el universo amplio | 2 259 | +0,013 |
| lab + régimen | 2 429 | +0,020 |
| lab + volatilidad extrema | 2 832 | −0,022 |
| lab sin `sl_max` | 3 706 | **−0,047** |

### 3.5 Robustez

- **ruptura, por año** (lab): 2023 −0,075 · 2024 +0,033 · 2025 −0,055 · 2026 +0,053. El signo cambia cada año.
  - prod: +0,019 · +0,132 · −0,124 · +0,069.
- **ruptura, por lado** (lab): largos −0,123 R (1 772; t −2,4) y cortos +0,163 (1 129; t 2,3).
- **ruptura, por régimen de BTC al entrar** (lab): alcista −0,076 (1 753) y bajista +0,097 (1 122).
- **ruptura, walk-forward:** cada semestre elige la mejor de las 16 variantes con los 365 días anteriores y la prueba en
  los 182 siguientes. OOS concatenado: lab −0,010 (n 2 070) y prod −0,051 (n 518). Las variantes elegidas cambian de
  un semestre a otro.
- **ruptura, rejilla:** las 8 variantes con `sl_atr` 1,5 pierden entre −0,20 y −0,22 R (t −6,5 a −10). Las 8 con 2,5
  quedan entre −0,07 y −0,01. No hay meseta positiva: el «mejor» es el menos malo.
- **ruptura, costes ×2** (comisiones y deslizamiento): lab −0,064 y prod −0,040.
- **ruptura, criterio intrabar «favorable»:** lab +0,068 y prod +0,073. El supuesto intrabar mueve el resultado
  0,08 R; con 15 min queda entre los dos extremos.
- **fuerza, fase:** apartado 2.2.
- **fuerza, rejilla:** lookback 84 da +0,29..+0,37 R (t hasta 2,6), lookback 180 ≈ 0 y el elegido (42, 84, 2, 2,5)
  +0,13. Con 24 variantes × 12 fases, t 2,6 no supera el listón de Bonferroni (≈ 3,1).
- **fuerza, por año** (lab): +0,29 · +0,17 · −0,06 · +0,07.
- **fuerza, costes ×2:** lab +0,062.
- **Cartera** (1 % por operación, 3 posiciones, una por moneda; solo resultados realizados):

  | Cartera | Operaciones | Rentabilidad | Caída máx. | Sharpe |
  |---|---|---|---|---|
  | prod conjunta | 439 | +5,7 % | 24,8 % | 0,17 |
  | ruptura «lab» | 956 | −62,7 % | 63,9 % | — |
  | fuerza «lab» | 245 | +35,4 % | 25,2 % | 0,54 |

  `validacion.cartera_produccion` con los límites del piloto da +3,2 % y 24,8 % de caída: coincide.
- **Monte Carlo** (remuestreo de operaciones; un año con el ritmo observado):

  | Escenario | Operaciones al año | Riesgo | P(perder en el año) | Caída p95 | P(racha de 10 pérdidas) |
  |---|---|---|---|---|---|
  | prod conjunta | 159 | 1 % | 39 % | 24 % | 37 % |
  | ruptura «lab» | 743 | 1 % | 67 % | — | 93 % |
  | ruptura «lab» | 743 | 3 % | 77 % | 91 % | 93 % |

  En el escenario de 3 %, la caída mediana es del 72 %. Ese 3 % es el riesgo nominal de `config.json`, que en simulado
  no rige porque hoy se aplican los límites del piloto.

### 3.6 Qué no se puede reproducir y limitaciones

- **Precios:** son de Binance, no de Hyperliquid. Solo hay 321 velas de 4 h de HL descargadas para BTC y ETH. El
  funding de Binance no es el de HL (HL lo paga cada hora y con otro tope).
- **Universo:** son las 214 monedas que Binance tiene HOY. Las retiradas antes no están, así que queda sesgo de
  supervivencia, aunque el universo diario se elige por volumen pasado. HYPE (desde 05/2025), TRUMP (01/2025) y WLFI
  (08/2025) entran tarde.
- **Filtros sin historia:** horquilla, profundidad, impacto y persecución no se pueden reproducir. La entrada ALO
  creadora del bot tampoco: se supone tomadora, como en el laboratorio.
- **Gestión de capital:** no se modelan los factores de `gestion_capital` (reducciones por caída, modo defensa),
  `factor_estrategia` ni el enfriamiento.
- **Fase de rebalanceo:** la anclada en `m_fuerza` (epoch) es la misma que usa el bot, así que la fase 0 reproduce el
  vivo.
- **Solapamiento con el laboratorio:** los parámetros se eligieron el 29/11 con 6 años de historia que incluyen mi
  periodo. Por eso mis cifras con los parámetros elegidos **no son fuera de muestra**. El walk-forward sí lo es dentro
  de mi muestra.
- **Salidas con 15 min:** mi simulador (`scripts/1A_salidas_15m.py`) replica la lógica del gestor:
  - sin pérdidas inmediato;
  - objetivos solo por cruce;
  - stop dinámico solo al cierre de las velas de 4 h.

  No es el código del bot. Lo validé frente a `SimSalida` en los casos sin ambigüedad (las cifras de «solo stop +
  tiempo» coinciden: lab +0,121 con 4 h y +0,128 con 15 min).
