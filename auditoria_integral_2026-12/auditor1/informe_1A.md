# Informe 1A — Auditor 1 (trading cuantitativo)

Auditoría integral independiente del bot «bot-ballenas», parte 1A: estrategias, operaciones simuladas, backtest y
validación, y riesgo. El código auditado es el commit `8c7a665`. HEAD `6f45f48` solo añade los archivos de la fase 0.

> **Estado del documento:** cerrado el 10/12/2026; ampliado ese mismo día con el apartado 10 (revisión complementaria).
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

## 1. Resumen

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
6. **El carry en vivo no prueba el carry validado** [R][E] (A1-Q-010, P2).
   - Para entrar exige un funding esperado de ≥ 124 %/año, no del 20 %, y cierra a los 14 días.
   - El +12,7 %/año del laboratorio está anualizado sobre los días con posición abierta.
   - 0 operaciones desde el 19/11.
7. **Riesgo** [R][E] (A1-Q-009, P3): el tamaño y el riesgo abierto están bien implementados. Pero:
   - el simulado «confirmatorio» no aplica la pérdida diaria del 3 % ni el tope de 46 $ del real;
   - el control de desplome conjunto solo cubre llenados dentro del 10 % del stop, la tolerancia documentada por
     Hyperliquid. Con stops estrechos, un salto del 20 % costaría ~35 % de la cuenta.
8. **Estadística incoherente entre componentes** [R][E] (A1-Q-011, A1-Q-014):
   - la liga promociona con un IC i.i.d. por operación, la mitad de ancho que el IC por bloques en ruptura;
   - el DSR usa N distintos en el laboratorio (1 098) y en la liga (27).
9. **Observabilidad y operativa** (P3):
   - la vía «cerebro_exploracion» se asigna a operaciones que decide el estado (A1-Q-012);
   - la ampliación contamina el deslizamiento (A1-Q-007);
   - posiciones de una vía archivada bloquearon 13 señales del experimento (A1-Q-008);
   - el preregistro describe mal la salida y tiene potencia solo para ventajas de 0,72 R o más (A1-Q-013);
   - el laboratorio elige las ballenas con la tabla de líderes de hoy: sesgo de supervivencia (A1-Q-015).
10. **Revisión complementaria (apartado 10): investigación, estudios y `estudios_ext/`** (P3):
    - el filtro de régimen de BTC se activó el 13/11 con una prueba de signos sobre 20 pares dependientes
      (p = 0,000 sobrestimado) y sin el examen que el propio estudio pedía (A1-Q-016);
    - `manifiesto_datos` dará avisos falsos de «historia cambiada» en cada laboratorio [R] (A1-Q-017);
    - el único estudio aparte que superó sus criterios (factor de funding, B) no se llevó a la práctica: la cartera
      operada era otra regla y perdió (A1-Q-018);
    - la paridad simulado ↔ laboratorio, repetida, es aceptable en media (+0,008 R, IC95 −0,053..+0,069), pero los
      stops en vivo pierden 0,075 R más que en la reproducción [R] (A1-Q-019);
    - desajustes menores entre documentación y código en la investigación (A1-Q-020).

**Hallazgos:** 20 en `hallazgos_1A.jsonl`: 2 P1, 5 P2 y 13 P3. Ninguno es P0, porque todo es simulado.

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
- **El carry** tiene su propio hilo y cuenta ficticia: apartados 4.6 y 6.3.

Las reglas de los módulos están en `senales.py:153-232`; el resto va en el apartado 6.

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

---

## 4. Operaciones simuladas de la cuenta principal (terminado; [P] datos en vivo por GET)

**Fuentes:**

- GET `https://bot.kreatyalabs.com/api/operaciones`, con todos los estados (09/12 a las 19:10 UTC):
  - 52 cerradas, 3 266 rechazadas y 0 abiertas;
  - privado: `aud/1A/vivo/`.
- GET `/api/operacion?id=…` para el detalle de HYPE del 03/12 y XMR del 26/11.
- Velas públicas de 1 h de Hyperliquid (`POST /info candleSnapshot`) de las 12 monedas en que operaron ruptura_4h y
  fuerza_4h.
- El `registro/ledger.jsonl` del repositorio llega solo hasta el 29/11. El panel lee el mismo ledger del PC y más
  reciente, así que uso el panel como fuente principal.

### 4.1 Lo que hay y lo que significa

- **52 operaciones cerradas** del 23/10 al 07/12. De ellas, 49 tienen R:
  - 1 está cerrada como huérfana (kPEPE, `contabilidad: incompleta`, resultado desconocido);
  - 2 son entradas que no se llegaron a ejecutar.
- **Resultado:** neto +26,88 $; R medio **−0,027** (t −0,17); 38,8 % ganadoras.
- **Casi toda la muestra es de reglas que ya no operan.** Desde la configuración vigente (03/12, 07:42 UTC) solo hay
  **1 operación**: HYPE corta de ruptura_4h, +0,017 R. La muestra de lo que se opera hoy es **n = 1: inconcluyente**.
- **El beneficio viene de pocas operaciones y del lado corto en un mercado bajista:**
  - 2 cortos de momentum_4h del 12/11 (ENA +12,80 $ y UNI +9,88 $) aportan 22,7 $ de los 26,9 $. Arriesgaban
    6,49 $ cada uno, un 2,8 % de la cuenta, cuando el riesgo era del 3 %.
  - Cortos: +0,43 R (28, t 1,9); largos: −0,64 R (21, t −4,2).
  - Es lo que da «¿Bot o mercado?» con un mercado que bajó en noviembre: [P] la dirección del mercado explica más que
    las reglas.

**Por estrategia** (R medio · n · neto):

| Estrategia | R medio | n | Neto | Notas |
|---|---|---|---|---|
| ruptura_4h | **+0,26** | 15 | +14,98 $ | t 0,9 |
| momentum_4h (archivada) | +0,99 | 5 | +25,30 $ | |
| ruptura_1h | −0,79 | 8 | | |
| fuerza_1h | −1,07 | 4 | | |
| retroceso_4h | −1,02 | 3 | | |
| retroceso_1h | −0,35 | 4 | | |
| cartera_funding | +0,02 | 5 | | |
| ballenas_1h | +1,93 | 2 | | |
| funding_1h | −0,10 | 2 | | |
| fuerza_4h | +1,10 | 1 | | |

**Por vía de decisión** (todas ya retiradas o solo miden):

| Vía | R medio | n | Notas |
|---|---|---|---|
| memoria | **−0,81** | 16 | t −5,9; confirma su retirada en P01-T08 |
| cerebro_exploracion | +0,39 | 19 | |
| exploracion_amplia | +0,45 | 9 | |
| cartera_funding | +0,02 | 5 | |

### 4.2 Por operación (ruptura_4h y fuerza_4h)

MAE/MFE en R con velas de 1 h de HL: `resultados/1A_mae_mfe_vivo.csv`, generado con `scripts/1A_mae_mfe_vivo.py`.

- **Stop-loss completo:** 5 de 15. En todas, la MFE fue < 0,7 R. Son rupturas que no siguieron, no errores de gestión.
- **Salida a sin pérdidas tras > 1 R a favor:** TRX 31/10 (MFE 1,41 R, salió a −0,03) y HYPE 03/12 (MFE 1,18, salió a
  +0,02). Con «solo stop + tiempo» habrían dado ≈ +0,26 y +0,40 R. Es lo que muestra A1-Q-005, aunque con n = 2 no
  prueba nada.
- **Cierre por tiempo (120 h):** 7 de 15, con +1,07 R de media. Explica casi todo el resultado positivo de ruptura_4h
  en vivo.
- **«Solo stop + tiempo», aproximado con las mismas entradas** (sin costes de salida ni funding): +0,12 R de media
  frente a +0,26 real. La XMR ampliada sale −1 en la aproximación por cómo cuento la entrada media (ver la anomalía 1
  de 4.4). n 15: inconcluyente.

**Ejemplo completo: HYPE corta del 03/12** [P]:

- **Señal:** vela de 4 h que abrió a las 04:00 UTC y cerró a las 08:00. Señal registrada a las **08:13:59**: 14 min de
  retraso, el primer ciclo tras el reinicio de las 07:42.
- **Entrada:** orden ALO a 61,313 frente a 61,349 de la señal (5,9 pb peor), ejecutada a las 08:14:12.
- **Stop:** 67,022 (9,31 %), verificado 1 s después. Objetivo final a 38,476 (4 R).
- **Tamaño:** riesgo planificado 1,33 $ con **factor 0,5** (modo defensa de `gestion_capital`), es decir, un 0,5 % y no
  el 1 %. Notional 13,49 $, apalancamiento 1.
- **Gestión:** el 05/12 a las 10:33 el stop pasó a sin pérdidas (61,247) tras avanzar 1 R. Salió el 06/12 a las 03:09
  por ese stop, 0,05 % peor que el disparo.
- **Resultado:** +0,0078 $ bruto, +0,022 $ de funding cobrado (corto con funding positivo), −0,008 $ de comisiones;
  **+0,017 R**. MFE 1,18 R y MAE −0,99 R: el máximo de una vela de 1 h llegó a 0,01 R del stop inicial.

**Retraso desde el cierre de la vela de 4 h** [P]: mediana de 4,0 min desde el 03/12 y 2,9 min antes. El máximo es de
16,5 min. El laboratorio supone 0 min (apertura de la vela siguiente). Es poco para 4 h, y el filtro de persecución
(0,3 R) lo cubre.

### 4.3 Causas de las pérdidas (las 49 con R)

| Causa | Operaciones | Neto | Comentario |
|---|---|---|---|
| Señal fallida: stop-loss completo | 21 | −32,50 $ | R medio −1,087. 8 de 21 por debajo de −1,05 R: el stop sale peor que el disparo (deslizamiento del modelo y comisiones). Se concentran en 1 h y en largos. |
| Salida a sin pérdidas que se come las comisiones | 6 | −0,55 $ | R medio −0,08. |
| Vía «memoria» (ya retirada) | 16 | −14,87 $ | 15 de 16 perdedoras. |
| Contabilidad incompleta (huérfana) y entradas sin ejecutar | 3 | — | Sin resultado. |
| Funding | — | +0,13 $ | Irrelevante a este tamaño. |
| Comisiones | — | 1,02 $ | Total de las 49. |

### 4.4 Anomalías

1. **El «deslizamiento de entrada» y la nota de proceso mezclan el llenado de la piramidación con el de la entrada**
   (XMR 26/11) [R sobre datos del panel]. Véase A1-Q-007.
   - `deslizamiento_entrada_pct` = 3,68 % y la nota de proceso dice «Entrada 367,9 pb peor que la señal»: fallo, nota B.
   - El llenado de entrada real fue 453,354 frente a 454,45 de la señal: 0,24 % peor (un corto que vende más barato).
   - La cifra sale de la media de la entrada (453,35 × 0,081) y la ampliación (406,10 × 0,04).
2. **Posiciones de una estrategia archivada ocupan los huecos de las que validan.**
   - Del 03/12 a las 12:04 al 05/12 a las 00:03 se descartaron **13 señales de ruptura_4h en mercados del piloto**
     (BTC, ETH, SOL y XRP, cortas) solo por «máximo de posiciones abiertas (3)».
   - Las otras dos plazas las ocupaban las patas TRUMP y PONS de la cartera de funding, **archivada el 30/11**, que
     siguieron abiertas hasta el 07/12 a la 01:00. PONS ni siquiera está entre los mercados del piloto.
   - Véase A1-Q-008.
3. **Huérfana kPEPE** (ruptura_4h, del 23/10 al 19/11): cerrada con resultado desconocido. Es un caso de
   ejecución (parte 2).

**Descartes de las dos estrategias activas desde el 03/12 a las 07:42 (98 señales):**

| Motivo | Señales | Comentario |
|---|---|---|
| Stop fuera de 0,25-12 % | 55 | BTC 13,05 % y ETH 12,93 % el 04/12, con una vela de 4 h de BTC del 16 %. |
| Fuera del piloto | 22 | |
| Régimen de BTC | 14 | |
| Máximo de posiciones | 13 | |
| Funding en contra | 7 | |
| Horquilla | 6 | |
| Moneda ocupada | 1 | |

Una señal puede tener varios motivos. fuerza_4h tuvo 4 señales, todas descartadas.

### 4.5 Sombras y descartes: criterios fijados antes de mirar

Escritos aquí antes de calcular nada sobre las sombras:

- **S1.** Para ruptura_4h desde el 03/12, el R modelado medio de las señales descartadas **solo** por «stop fuera de
  límites», **solo** por «máximo de posiciones» y **solo** por «fuera del piloto», cada grupo por separado.
- **S2.** Un filtro «acierta» si sus descartes tienen R medio < 0 con t ≤ −2 y n ≥ 30. «Se equivoca» si R > 0 con
  t ≥ 2 y n ≥ 30. En cualquier otro caso, inconcluyente.
- **S3.** No se proponen cambios de reglas con S1/S2 si la n es < 30.

**Resultado de S1-S3:**

- **S1 no se puede calcular con los datos accesibles.**
  - El panel solo publica agregados por motivo (`/api/datos → aprendizaje.por_filtro`, todas las estrategias, toda la
    historia) y las 100 últimas sombras, de las que solo 2 son de ruptura_4h.
  - `/api/operaciones` no trae `r_modelado` en las rechazadas.
  - El `aprendizaje.json` del repositorio es del 29/11, anterior a la configuración vigente.
- **S2, sobre los agregados (otra población, todas las estrategias):** como el panel no publica la dispersión, no se
  puede calcular t.
  - El que más se acerca es «contra el régimen de BTC (bajista)»: n 103, −0,155 R. Con una desviación de 0,8 R o más,
    |t| < 2: **inconcluyente**.
  - «Stop fuera de límites» (110, −0,03), «volatilidad extrema» (64, −0,03) y «funding en contra» (71, +0,01) son
    neutros.
  - «Riesgo abierto total» (23, +1,58) y «máximo del mismo lado» (25, +1,51) tienen n < 30. Son de octubre y noviembre,
    con tendencias muy correlacionadas: inconcluyentes.
- **ruptura_4h en sombra, toda la historia:** n 99, **+0,104 R**. En vivo: n 15, +0,235.
  `evaluacion_filtro` (cerebro, aceptadas frente a rechazadas): «no_se_distingue», con IC90 de la diferencia
  −0,05..+0,57.

### 4.6 Carry (cuenta propia de 200 $)

GET `/api/carry`, 10/12 [P]:

- **0 operaciones** desde que existe: proceso aparte desde el 19/11 y dentro del bot desde el 29/11.
- **Hilo:** vivo, estado «activo».
- **Funding anualizado ahora:**
  - BTC 4,6 %, ETH 2,1 %, HYPE 8,6 %, SOL 1,1 % y ZEC 7,5 %;
  - listón: 20 %;
  - coste de ida y vuelta: 0,31 %.
- **Requisito de promoción:** 30 cierres y 20 días (`promocion.REQUISITOS_CARRY`). Con el funding de este régimen no
  se acercará.
- **Lo que exige de verdad para entrar [R]:** no basta con el 20 % de `funding_min_anual_pct`.
  - `CRITERIO_NETO` (P06-T03) pide además beneficio neto positivo a 72 h en el escenario adverso: costes ×2, base en
    contra del 0,3 % y margen del 0,1 %. Eso equivale a un funding esperado de **≥ 124,1 %/año**
    (`logica.funding_minimo_neto_anual_pct`, calculado con la copia).
  - Además cierra a las 336 h.
- **Lo que valida el laboratorio y el preregistro es otra regla** (`carry_realista`, `laboratorio.py:569-640`): entra
  con ≥ 20 %/año, sale al bajar de la mitad y no tiene tiempo máximo.
- **El +12,7 %/año del laboratorio** se calcula sobre los días con posición abierta (`rentab_anual_capital_pct`), no
  sobre el calendario.
- **Consecuencias:**
  - el carry en vivo no mide la estrategia validada;
  - con este umbral es esperable [H] que no entre en 3 meses y se archive por `CRITERIO_NETO.abandono`;
  - véase **A1-Q-010** (P2).

---

## 5. Riesgo (terminado; [E] código leído entero y [R] escenarios con el dimensionado del bot)

Script: `scripts/1A_escenarios_riesgo.py`. Resultado: `resultados/1A_escenarios_riesgo.json`. Usa `riesgo.dimensionar`,
`limites_efectivos`, `riesgo_salto`, `comprobar_salto` y `estrategia.factor_capital` de la copia, con la config
vigente y 232 $.

### 5.1 Mecanismos (riesgo.py y estrategia.py)

| Mecanismo | Dónde | Simulado hoy | Real | Valoración |
|---|---|---|---|---|
| Riesgo por operación | `dimensionar` `:121-181` | 1 % (mínimo entre `riesgo` 3 % y `piloto_real` 1 %) | 1 % (techo) | Correcto. Usa tres presupuestos (base, severo ×2 y «límite» 15 % del valor de la cuenta) y toma el menor. |
| Riesgo abierto, posiciones y apalancamiento | `limites_efectivos` `:537-557`, `comprobar_agregados` `:373-411` | 3 %, 3 posiciones, 2× | igual | Correcto. |
| Margen por operación | `:149-152` | 35 % × apalancamiento 2 = 70 % del valor de la cuenta en notional | igual | Con stops de 0,5-1,5 %, cada posición puede llegar al 70 % de la cuenta. |
| Exposición bruta, neta, por mercado y beta | `:396-410` | 250 %, 150 %, 100 % y 200 % | igual | Holgados: no limitan con 3 posiciones. |
| Desplome conjunto | `riesgo_salto` `:320-338`, `comprobar_salto` `:341-370` | ≤ 20 % del valor de la cuenta si saltan todos los stops de un lado y llenan en su precio límite (disparo ± 10 %) | igual | **Supone el llenado dentro del 10 % de tolerancia.** Un salto mayor deja la pérdida sin tope; el propio código lo dice en `SIN_TOPE`. |
| Frenos de día, semana y caída | `bloqueos_duros` `:495-513` | 6 %, 12 % y 25 % | **3 %** (techo), 12 % y 25 % | Paridad incompleta: el día en simulado es el doble que en real. |
| Suelo de emergencia | `suelo_emergencia` `:516-530` | 50 % del inicial | 50 % o **46 $** (piloto) | Paridad incompleta: en simulado no se aplica `perdida_max_usd`. |
| Gestión de capital | `estrategia.factor_capital` `:72-112` | Reduce por caída (5/10/20 % → ×0,75/0,5/0,3), modo defensa (últimas 8 < −0,25 R → ×0,5) y pérdida de día o semana | igual | Solo reduce. En la HYPE del 03/12 el factor era 0,5: el riesgo real fue del **0,5 %, no del 1 %**. |
| Pausa tras racha | `bloqueos_duros` | 4 pérdidas seguidas → 120 min | igual | Corta para 4 h: dos horas son media vela. |
| Funding extremo | `gestor._funding_extremo` (CP-A08) | cierre si > 0,05 %/h en contra durante 3 h | igual | Coste acotado a ~0,05 R con stops del 3 %. |
| Riesgo desconocido | `riesgo_posicion` `:299-317` | bloquea | igual | Correcto (no cuenta como 0). |
| Correlación | `bot.correlada` `bot.py:796-810` | rechaza las del mismo lado con ρ(1 h, 60 h) > 0,8 | igual | Funciona en régimen normal; véase 5.2. |

### 5.2 Escenarios adversos

**Dimensionado del bot hoy** (232 $, límites del piloto). Notional por posición según la distancia del stop:

| Stop | Notional | Apalancamiento | Limita |
|---|---|---|---|
| 0,5 % | 162 $ (70 %) | 2× | escenario severo |
| 1,5 % | 133 $ (57 %) | 2× | base |
| 3 % | 72 $ (31 %) | 1× | base |
| 6 % | 37 $ (16 %) | — | base |
| 12 % | 19 $ (8 %) | — | base |

**Salto del 20 % con 3 posiciones del mismo lado (correlación 1).** Pérdida en % del valor de la cuenta:

| Stop de cada posición | Stops llenados en el disparo | Stops llenados en el límite (+10 %) | Salto del 20 % | ¿Lo frena `comprobar_salto`? |
|---|---|---|---|---|
| 0,5 % | 1,6 % | 22,0 % | **42,1 %** | sí, la tercera (22 % > 20 %) |
| 1,5 % | 3,0 % | 19,6 % | **34,6 %** | **no** |
| 3 % | 3,0 % | 11,8 % | 18,6 % | no |
| 6 % | 3,0 % | 7,4 % | 9,6 % | no |
| 9 % | 3,0 % | 5,9 % | 6,5 % | no |
| 12 % | 3,0 % | 5,1 % | 4,9 % | no |

Con las estrategias vigentes (stops de 2,5 ATR de 4 h, del 5 al 12 % en las monedas del piloto) el peor caso realista
está entre el 5 y el 10 %. El límite del 20 % solo actúa con stops estrechos, que hoy ninguna estrategia activa
produce. **Si se activara una estrategia de 1 h con stops del 1-1,5 %, un salto del 20 % costaría ~35 % de la
cuenta** sin que ningún control lo impida.

**Racha de 10 pérdidas** (R medio por stop observado en el simulado: −1,087):

| Riesgo | Con gestión de capital | Sin ella |
|---|---|---|
| 1 % | −6,1 % | −10,4 % |
| 3 % (nominal de `config.json`) | −13,8 % | −28,2 % |

Con el ritmo observado en el backtest de producción (159 operaciones al año), la probabilidad de una racha de 10 en un
año es del 37 % (Monte Carlo, apartado 3.5).

**Stops sin llenar.** El modelo (`escenarios_stop`) y el simulador suponen llenado dentro de la tolerancia. Si el stop
salta pero no llena, la recuperación es de ejecución (`gestor._recuperar_stop`, parte 2). Aquí solo constato que el
dimensionado no reserva nada para ese caso.

**Funding extremo:**

- con la regla de salida, cuesta 0,10 / 0,05 / 0,025 R con stops del 1,5 / 3 / 6 %;
- el tope de Hyperliquid es 0,5 %/h (documentación oficial, apartado 7): en el peor caso, 3 h de funding en el tope cuestan 1,5 % del notional, ≈ 0,5 R con stop del 3 % y ≈ 1 R con stop del 1,5 %.

**Correlación 1 con 3 posiciones.**

- **Qué limita la correlación:**
  - `max_mismo_lado` es 4, así que con 3 posiciones nunca actúa;
  - sí actúa `bot.correlada` (`bot.py:796-810`, aplicado en `:1129`): rechaza una entrada del mismo lado cuyos
    rendimientos de 1 h de las últimas 60 h tengan una correlación > `correlacion_max` (0,8) con una posición abierta.
- **Funciona [P]:** en la historia de `/api/operaciones` hay 79 descartes «correlada», 23 de ruptura_4h. Por ejemplo,
  el 30/10 descartó BTC, ETH y XRP cortos con correlación 0,93-0,94 frente a SOL.
- **Qué no cubre:**
  - mide la correlación en un régimen normal, y en un desplome las correlaciones suben hacia 1 [H];
  - no compara con las posiciones de otro lado;
  - deja pasar pares por debajo de 0,8 que se mueven juntos en un salto (p. ej. ZEC o XMR con BTC).

  El caso de 3 posiciones del mismo lado con correlación efectiva 1 en el salto es posible, y la tabla de arriba da
  su pérdida.
- **Lo que pasó del 03 al 05/12:** las 13 señales cortas de BTC, ETH, SOL y XRP las paró el máximo de posiciones
  (apartado 4.4). En dos de ellas, SOL y ETH el 03/12 a las 12:04, también saltó la correlación: 0,81 y 0,80 frente al
  corto de HYPE abierto. En las otras 11 la correlación con las abiertas quedaba por debajo de 0,8, o las abiertas
  eran del otro lado.

### 5.3 Conclusión de riesgo

- **Tamaño por operación y riesgo abierto:** prudentes y bien implementados. Con stops de 2,5 ATR de 4 h, el peor
  salto conjunto realista cuesta entre el 5 y el 10 % de la cuenta.
- **Los puntos débiles son de diseño, no de código:**
  1. el simulado «confirmatorio» no aplica dos frenos del real;
  2. el desplome conjunto solo está acotado mientras los stops sean anchos;
  3. el 3 % de riesgo abierto es en la práctica una sola apuesta direccional ligada a BTC (régimen + correlación por
     debajo de 0,8).

  Véase **A1-Q-009**.
- **Gestión de capital:** solo reduce. En la única operación de ruptura del periodo vigente, el riesgo efectivo fue la
  mitad del nominal por el modo defensa, que arrastra el historial anterior a la puesta a cero de la configuración.

---

## 6. Otras estrategias, ballenas y piezas de validación (terminado con la cobertura indicada; [E] salvo indicación)

### 6.1 Ballenas (B)

**Cómo funciona** (`ballenas.py`, `seleccion.py`, leídos enteros; `laboratorio.py:893-1040`):

- **Selección en vivo:** a partir de la tabla de líderes pública se analizan 60 candidatas y se siguen 15.
  - Cada una necesita una cuenta de ≥ 500 k$, un PnL histórico de ≥ 500 k$, el PnL del mes > 0 y un ROI mensual ≤ 100 %.
  - Se descartan la rotación alta (creadores de mercado) y más de 300 órdenes al día.
- **La señal** es un aumento fuerte y mayoritario del flujo neto en una ventana.
- **CP-A15:** existe una variante que solo cuenta lo que ABRE posición; va siempre en sombra.

**Problemas metodológicos:**

1. **Sesgo de supervivencia y de selección por resultado.**
   - El laboratorio elige el grupo AMPLIO de candidatas con la tabla de líderes de HOY: PnL del mes > 0 y PnL
     histórico ≥ 500 k$ (`descargar_ballenas`, `laboratorio.py:898-915`).
   - Después mide sus cargas PASADAS.
   - Las cuentas que perdieron y desaparecieron, o que hoy no están en positivo, no entran nunca: el grupo está
     elegido por cómo le fue.
   - `probar_ballenas` sí separa la mitad de entrenamiento para puntuar, pero el universo de partida ya está sesgado.
   - `predictivas_finales` se puntúa con todo el periodo.
   - El rasgo `flujo_ballenas` del cerebro (`laboratorio.py:204`) hereda el mismo sesgo.
   - Véase **A1-Q-015** (P3: hoy las ballenas solo observan).
2. **Vivo y laboratorio miden cosas distintas.**
   - En vivo hay 15 cuentas, vistas con fotos periódicas de posición (`FlujoBallenas.foto`).
   - En el laboratorio, un grupo mayor (`ballenas_candidatas`), reconstruido con los fills.
   - La resolución temporal y el universo no coinciden. Esto es [E]; no lo he medido.
3. **Coberturas:** hasta CP-A15, cubrir un corto contaba como «compra». La señal operada `ballenas_1h` sigue con el
   flujo neto.
4. **Evidencia [P]:** en vivo hay 22 descartes «correlada» de `ballenas_1h` (apartado 5.2) y ninguna operación desde
   que es solo observación. En el apartado 4 no hay muestra suficiente para juzgarla.

### 6.2 Estrategias en sombra o archivadas

- Las reglas (`senales.py`, revisado línea a línea) son coherentes con su descripción.
- **El laboratorio del 29/11** las da todas por `no_supera`.
- **Los veredictos negativos** de retroceso_4h, reversion_4h y funding_4h (CLAUDE.md, 23/11) son consistentes con
  `estrategia_elegida.json`.
- **momentum_4h** comparte con fuerza la regla de rebalanceo por módulo del tiempo, así que también depende de la fase
  (A1-Q-004).
- **No he hecho backtests propios** de estas estrategias: no estaba en el núcleo pedido.
- **Cartera de funding** (`cartera_funding.py`, leída entera): archivada. El propio docstring declara 5 diferencias
  con el estudio que la justificaba.
  - El estudio V02 de la auditoría anterior la da por perdedora (−0,036 R por pata).
  - Sus posiciones vivas ocuparon los huecos del experimento actual hasta el 07/12 (A1-Q-008).

### 6.3 Validación: resto de piezas revisadas

**`validacion.py` (entero):**

- **Correcto:**
  - walk-forward con purga y embargo;
  - bootstrap por bloques;
  - t por días;
  - líneas base emparejadas por día;
  - exceso frente al mercado;
  - holdout acumulativo sellado con cadena de accesos con hash. Este diseño de holdout es bueno: no se «gasta» al
    mirarlo semana a semana.
- **Debilidades:**
  - **Meseta permisiva:** la regla de meseta da por buena la «pendiente» (`veredicto`, comprobación
    `!= "pico"`). Con un 5 % de tolerancia, ruptura pasó con la mitad de los vecinos peores.
  - **DSR y PBO:** A1-Q-011.
  - **Holdout:** se consulta en cada laboratorio. `holdout_independiente` lo dice, y el veredicto queda en
    «exploratorio» si no hay operaciones frescas.

**`modelo_costes.py`:** los costes nunca son negativos y hay tres escenarios.

- El escenario central supone entrada como creador (maker) si la orden es límite.
- El laboratorio usa tomador (taker) + 0,02 % + 5 % del ATR: es más prudente.
- En vivo, la entrada es una orden límite con reserva IOC (eventos de XMR). La proporción real de entradas como
  creador no está calibrada (pendiente 5 del proyecto).

**`referencias.py` y `liga_metricas.py`:** las referencias se emparejan por señal, lo que es correcto. Pero el IC es
i.i.d. por operación: **A1-Q-014**, reproducido. Con ruptura, el IC i.i.d. tiene la mitad de ancho que el IC por
bloques.

**`liga_politica.py`:** las puertas direccionales piden:

- 60 operaciones, 45 días y n efectivo de 30;
- R ≥ +0,10, IC90 inferior > 0 y uplift;
- 2 de 3 subperiodos positivos y concentración de las 5 mejores ≤ 50 %;
- DSR ≥ 0,95 y calidad de datos.

Son exigentes y bien versionadas: se congelan al nacer cada versión. Al ritmo de fuerza_4h (9,5 operaciones al año),
60 operaciones son unos 6 años.

**`veredicto.py`:**

- Mide el «claramente peor» con σ = 1 R fijo; el σ observado es 1,34 R, así que el contraste es algo más estricto de
  lo que parece.
- El carry «aguanta» con la rentabilidad del holdout por día invertido (A1-Q-010).

**`replica_piloto.py`:** reproduce bien el dimensionado y los frenos del real sobre lo realizado, pero:

- el nivel 3 depende de la etiqueta de vía (A1-Q-012);
- la distancia del stop se contamina con la ampliación (A1-Q-007);
- el docstring sigue diciendo «hoy BTC, ETH y SOL».

**`preregistro.py` (entero):** A1-Q-013. El carry prerregistrado se juzga con operaciones que genera el laboratorio:
como el laboratorio falla desde el 30/11 (A1-Q-001), ninguna de las tres hipótesis avanza.

**`investigacion.py` (en esta ronda, líneas 278-414; el resto, en el apartado 10):**

- **Lo leído:** el examen de ideas (`simular_idea`, `examinar`, `juzgar_aspirantes`).
- **Etapa 1:** usa la t por operación con el listón de familias finas, sin la t por días.
- **Las aspirantes en vivo** se juzgan con la t i.i.d. de 30 sombras. Es el mismo problema de racimos que A1-Q-014,
  con menos peso: la búsqueda está congelada.

**`carry/logica.py` y `carry/politica.py` (enteros):**

- El cálculo de base, costes, amortización y tamaño es correcto.
- La puerta por oportunidad (sincronía, frescura, profundidad 3×, neto adverso) es prudente.
- El problema es de coherencia con lo validado: A1-Q-010.

**`coinglass.py` (entero):** solo lectura, apagado por defecto, la clave se enmascara y ningún módulo de decisión lo
importa (lo comprueba una prueba). Sin hallazgos.

---

## 7. Fuentes externas consultadas (H)

Consultadas el 10/12/2026 con WebSearch/WebFetch. Solo cito lo que leí en la página o en el resumen del buscador.

| Fuente | Qué dice | Relación con el bot |
|---|---|---|
| Documentación de Hyperliquid, Funding (hyperliquid.gitbook.io/hyperliquid-docs/trading/funding) | Funding cada hora (1/8 de la tasa de 8 h), **tope del 0,5 %/h**, interés 0,00125 %/h, prima muestreada cada 5 s, pago con el precio del oráculo | El umbral de salida del bot (0,05 %/h durante 3 h) está 10 veces por debajo del tope. El escenario de 1 %/h de 5.2 está por encima del tope: el peor caso real es 0,5 %/h, ≈ 0,5 R en 3 h con stop del 3 %. |
| Hyperliquid, Fees (…/trading/fees) | Nivel 0: perpetuos 0,045 % tomador y 0,015 % creador; contado 0,070 % / 0,040 % | Coinciden con `config.json → comisiones` y `carry.logica.CFG_DEFECTO`. |
| Hyperliquid, TP/SL (…/trading/take-profit-and-stop-loss-orders-tp-sl) | «The mark price is used to trigger TP/SL orders»; «TP/SL market orders have a slippage tolerance of 10%» | Confirma el supuesto de `riesgo.riesgo_salto` (stop llenado dentro del 10 %) y que un salto mayor puede dejar el stop sin llenar (A1-Q-009). |
| Bailey y López de Prado (2014), «The Deflated Sharpe Ratio», JPM 40(5):94-107, SSRN 2460551 | El DSR corrige el sesgo de selección por pruebas múltiples y la no normalidad | La fórmula de `validacion.deflated_sharpe` es la del artículo. La incoherencia está en el N y la varianza que se le pasan (A1-Q-011). |
| Bailey, Borwein, López de Prado y Zhu, «The Probability of Backtest Overfitting», J. Computational Finance, SSRN 2326253 | El PBO se estima con CSCV, no paramétrico | `validacion.pbo` implementa CSCV. Un PBO bajo con una rejilla heterogénea no implica ventaja (A1-Q-011). |
| Harvey, Liu y Zhu (2016), «…and the Cross-Section of Expected Returns», RFS 29(1):5-68 | Con minería de datos, el listón razonable para un factor nuevo es t ≈ 3,0, no 2,0 | El listón del laboratorio por 27 familias (t ≥ 2,9-3,0) está en ese orden. El de la liga (IC90 i.i.d.) es más bajo. |
| White (2000), «A Reality Check for Data Snooping», Econometrica 68(5); Hansen (2005), «A Test for Superior Predictive Ability», JBES | Contraste del mejor de una búsqueda frente a una referencia; SPA es más potente | El laboratorio no aplica ni RC ni SPA. Bonferroni por familias + DSR es una alternativa más conservadora y simple. No lo cuento como defecto. |
| Moskowitz, Ooi y Pedersen (2012), «Time Series Momentum», JFE 104(2):228-250 | Persistencia de 1 a 12 meses en futuros de varias clases de activo | La base económica de «ruptura»/momentum está en horizontes de meses. ruptura_4h mantiene ~5 días (30 velas), un horizonte distinto, sin la misma evidencia. |
| Liu, Tsyvinski y Wu (2022), «Common Risk Factors in Cryptocurrency», JF 77(2):1133-1177 | Momentum transversal de 1 a 4 semanas en cripto (≈ 3 %/semana), poco robusto fuera de las grandes (no significativo en las pequeñas) | Apoya la idea de fuerza_4h (ranking de 7 días, rebalanceo de 14) como larga-corta. El bot la opera como direccional en 10 grandes (A1-Q-003). |
| He, Manela, Ross y von Wachter, «Fundamentals of Perpetual Futures», arXiv 2212.06888 | Precio sin arbitraje del perpetuo y cotas con costes; diferencial futuro-contado medio del 60-100 %/año | El carry existe pero no es libre de riesgo (sin vencimiento). Coherente con que el bot exija neto positivo en el escenario adverso. |
| Freqtrade, Backtesting, «Assumptions» (www.freqtrade.io/en/stable/backtesting/) | Stop antes que ROI dentro de la vela; «low happens before high for stoploss»; stops llenados al precio exacto sin deslizamiento | El «peor» del laboratorio es la misma convención y además añade deslizamiento: más prudente que Freqtrade. El sesgo de A1-Q-005 es propio de cualquier simulador con velas gruesas; Freqtrade también avisa de que la simulación dentro de la vela «will always be biased». |

| NautilusTrader, Bar execution (nautilustrader.io/docs/latest/concepts/backtesting/bar-execution/) | Cada barra se convierte en 4 puntos; por defecto «Open -> High -> Low -> Close»; el orden adaptativo «is a deterministic heuristic, not a reconstruction of the actual trade sequence»; las barras no registran «whether the high preceded the low» | Mismo problema que A1-Q-005: con stop y objetivo en la misma vela, el orden supuesto decide. El laboratorio elige «peor» (prudente); NautilusTrader por defecto no. |
| NautilusTrader, Fill models (…/backtesting/fill-models/) | `prob_fill_on_limit` (por defecto 1,0) decide si una límite se llena cuando el precio solo la toca; «a touch is not a cross»; el valor por defecto «can be optimistic»; los modelos de llenado son supuestos, no resultados observados | El simulado (MODELO 3: llena solo con contrapartida real o cruce) y `SimSalida` (objetivos solo por cruce, CP-M22) son más prudentes que el valor por defecto de NautilusTrader. |

**No consultado:** Hummingbot: `docs.hummingbot.org` redirige a `hummingbot.org`, que la red de la sesión no permite
(habría que añadir ese host); el artículo de CMU sobre el carry, que solo aparece en el
buscador; y la afirmación de un resumen de que el carry «se ha comprimido desde 2024»: no la encontré en la página
que lo citaba, así que no la uso.

---

## 8. Causas raíz (I)

1. **Validar la regla y operar otra cosa.**
   - Los filtros, los límites y las restricciones se añaden al bot (régimen, mercados del piloto, CRITERIO_NETO del
     carry, 3 huecos) sin llevarlos al laboratorio ni al preregistro.
   - Es el origen de A1-Q-002, 003, 010 y, en parte, 008.
   - Cada capa es prudente por separado; juntas hacen que lo medido en vivo no se pueda comparar con lo validado.
2. **Simulación con velas gruesas y supuestos asimétricos.**
   - Con 4 h y la convención «peor», el laboratorio castiga las salidas con gestión dentro de la vela (A1-Q-005).
   - Los veredictos de salida del laboratorio no son fiables.
3. **Unidades estadísticas distintas según el componente:**
   - el laboratorio usa días y bloques;
   - la liga y la investigación en vivo, operaciones i.i.d.;
   - el DSR usa N distintos.

   Es el origen de A1-Q-011 y A1-Q-014.
4. **Cambios de gobierno sin actualizar los consumidores.**
   - ADR-001 («el cerebro solo mide») no actualizó `via_decision` ni `VIAS_REAL` (A1-Q-012).
   - La piramidación no separó el deslizamiento (A1-Q-007).
   - El cambio de configuración del 03/12 no tuvo plan de transición (A1-Q-008).
   - El laboratorio dejó de funcionar al retirar `Memoria.valorar` (A1-Q-001).
5. **Muestras inalcanzables.**
   - Las puertas y preregistros exigen 30-60 operaciones y 20-30 días, pero las estrategias activas producen pocas:
     fuerza ~9,5 al año y el carry 0.
   - El sistema está bien diseñado para no engañarse, pero tal como está configurado no puede llegar a ninguna
     conclusión en un plazo útil (A1-Q-003, 010, 013).
6. **Ausencia de ventaja de fondo** [R].
   - Con datos independientes, ni ruptura_4h ni fuerza_4h tienen R > 0 significativo (A1-Q-006).
   - Lo anterior no oculta una estrategia ganadora: hace que el sistema mida mal estrategias que, en el mejor caso,
     están cerca de 0.

---

## 9. No verificado y límites de este informe

- **Paridad con el simulador en vivo** (`papel.py`, `gestor.py`): no son mis archivos (parte 2). Uso sus
  resultados del ledger tal cual.
- **No hay sombras de ruptura_4h desde el 03/12 con R modelado** accesibles por GET, así que S1 no se ha calculado.
  `aprendizaje.json` local es del 29/11.
- **Liga en vivo:** `liga_estado.json` no está en el repositorio con datos actuales y no hay GET equivalente
  probado, así que las métricas de la liga no se han verificado.
- **Los 13 descartes de ruptura del 03 al 05/12:** no sé qué habrían dado; no traen R modelado.
- **Backtest:**
  - usa velas de Binance (no de Hyperliquid) y funding de Binance;
  - toma el universo PIT de las 40 de más volumen de Binance, no el de Hyperliquid;
  - no modela el libro ni la profundidad;
  - las cifras absolutas son aproximadas. La comparación entre variantes (misma base) es más fiable que el nivel.
- **Archivos:** desde la revisión complementaria (apartado 10), los 34 archivos de `cobertura_1A.tsv` están
  revisados línea a línea al 100 %, incluidos `investigacion.py` (813/813), `estudios.py`, `experimentos.py`,
  `manifiesto_datos.py` y `estudios_ext/*` (1 120 líneas).
- **Estudios externos A, B y C:** leo sus resultados guardados del 13/11 (`registro/estudio_*.json`); no los he
  vuelto a ejecutar (necesitan la caché `datos_backtest/externo/`, que no he comprobado si está completa).
- **Paridad repetida** sobre el ledger del repositorio, que llega al 26/11: no incluye las operaciones posteriores.
- **Fuentes:** Hummingbot sin consultar (host no permitido); NautilusTrader consultado (apartado 7).

---

## 10. Revisión complementaria: investigación, estudios y `estudios_ext/` (10/12/2026)

Leídos línea a línea: `investigacion.py` (813), `estudios.py`, `experimentos.py`, `manifiesto_datos.py` (134) y
`estudios_ext/*` (1 120). Ninguno de estos archivos decide operaciones: `estudios_ext` no lo importa ningún módulo
del bot [E] (solo se ejecuta a mano) y `manifiesto_datos`, `estudios` y `experimentos` solo informan.

### 10.1 investigacion.py

- **Estudio de régimen de BTC** (A1-Q-016) [E][P]: 19 de 20 pares mejoran (+0,044 R, p de signos 0,000), pero los 20
  pares (10 disparadores × 2 intervalos) comparten monedas, periodo y el mismo efecto de mercado, así que no son
  independientes. La salida usada («sin_objetivo») se eligió con el estudio de salidas sobre los mismos datos. El
  filtro se activó en producción el mismo 13/11, aunque el docstring dice que una hipótesis «pasará después el examen
  normal». Mi ablación (3.4) y el V05 del proyecto le dan algo de razón en ruptura; la evidencia existe, pero es
  mucho más débil que «p = 0,000».
- **Estudio macro**: hipótesis fijada de antemano, pares por disparador y sin filtrar nada en vivo. Correcto [E].
- **Ronda nocturna** (A1-Q-020) [E]:
  - con la búsqueda congelada no examina nada, pero marca el holdout de investigación como visto cada noche;
  - las ideas del analista se borran antes de descartarse;
  - el docstring dice «costes ×1,5» y el código usa ×2.
- El núcleo de examen (líneas 278-414) ya estaba revisado (A1-Q-014).

### 10.2 estudios.py y experimentos.py

- `estudios.py`: descriptivo (aportación, solapamiento y correlación entre estrategias); lo usa
  `laboratorio.py:1653-1666`. Sin hallazgos [E].
- `experimentos.py`:
  - las fichas son coherentes con ADR-002 (investigación congelada; abandono «DESCONOCIDO»);
  - la ficha del laboratorio describe el holdout como «de un solo uso», pero se mira cada semana (A1-Q-020);
  - la del laboratorio semanal está completa, pero el laboratorio se cae (A1-Q-001).

### 10.3 manifiesto_datos.py (A1-Q-017) [R]

El cálculo de huecos y cobertura de funding es correcto [E]. La comparación de hashes por mes da avisos falsos: la
misma serie sintética con la ventana desplazada una semana marca «HISTORIA CAMBIADA» en `2022-12` (primer mes
parcial) y `2026-11` (último mes del manifiesto anterior)
(`scripts/1A_manifiesto_falso_positivo.py`, `resultados/1A_manifiesto_falso_positivo.txt`). El manifiesto real del
29/11 aún no tenía anterior, así que el primer aviso falso saldrá en el próximo laboratorio que funcione.

### 10.4 estudios_ext/ (estudios A, B, C, paridad y rasgos)

| Estudio | Diseño (fijado de antemano) | Resultado guardado (13/11) | Lectura de la auditoría |
|---|---|---|---|
| A. Tendencia lenta (Donchian 5-360 días, solo largos, 15 monedas) | Sin mirada al futuro [E]: decisión al cierre del día y rinde desde el día siguiente; máximos móviles sin el día actual; universo mensual con datos previos | Sharpe neto 0,51, t 1,15, holdout −0,46, PBO 0,54, años negativos 2022, 2025 y 2026. **No supera** | De acuerdo. El PBO entre ventanas no aplica a un conjunto sin selección (inofensivo). |
| B. Factor de funding (terciles, neutral en $, semanal) | Correcto [E]: señal hasta el cierre del domingo y pesos que rinden desde el día siguiente; controles invertida, aleatoria y retrasada | Sharpe 1,21, t 2,91, holdout 1,92 (t 1,79), invertida −1,62, aleatoria máx. 0,28, DSR 0,98. **Supera** | Es la única evidencia positiva del proyecto fuera del carry, y procede del precio (apiñamiento), no del cobro de funding. Sesgo de supervivencia declarado. Lo operado no es esto (A1-Q-018). |
| C. Carry por periodos (HL funding, base de Binance) | Mismo bucle que `carry_realista`; rentabilidad sobre el capital de las dos patas, también sin posición | 2026: 10 % → −0,42 %, 20 % → +0,15 %, 40 % → −0,05 % anual, frente a 4 % del tipo sin riesgo. **No supera** | Corrobora A1-Q-010: el +12,7 %/año del laboratorio es por día invertido. Sobre el capital reservado, el carry de 2026 no bate al efectivo ni siquiera con el umbral del 20 %. Limitación: mezcla el funding de HL con la base de Binance. |
| Paridad simulado ↔ laboratorio | Criterio: ≥ 30 operaciones y diferencia media A < 0,10 R | 13/11: 27 operaciones, sin muestra | Repetida [R] (37 comparables): +0,008 R, IC95 −0,053..+0,069, «aceptable». Los stops en vivo, −1,099 R frente a −1,024 (18 casos). La métrica de causa compara textos (59,5 %; 35/37 real). Ver A1-Q-019. |
| Rasgos del cerebro | Criterio: \|Δmedia\| > 0,5 desviaciones o dispersión fuera de 0,5×-2× | 4 h, 105 decisiones: desplazados `funding8h`, `dif_funding8h` y `base_pct`; aprobadas 7,6 % | El cerebro de 4 h veía en vivo un funding distinto del de entrenamiento. Hoy el cerebro solo mide (ADR-001), así que no afecta a las entradas; vuelve a importar si algún día decide. |

`estudios_ext/metricas.py` [E]:

- La varianza del Sharpe sigue la fórmula de Bailey y López de Prado, con la curtosis sin restar 3.
- El SR0 se calcula con la desviación de estimación del propio Sharpe. El artículo usa la dispersión de los Sharpe
  entre pruebas.
- Es una tercera implementación del DSR, distinta de las de `validacion` y la liga; se añade a A1-Q-011.
- El PBO por CSCV es correcto: rango (i+1)/(N+1) y logit.

`estudios_ext/datos.py` [E]:

- Solo usa días completos (6 velas).
- Asigna el funding al día del periodo que cubre.
- Los máximos y mínimos móviles excluyen el día actual.

Sin hallazgos en ninguno de los dos.

### 10.5 Hallazgos nuevos

| id | sev. | título corto |
|---|---|---|
| A1-Q-016 | P3 | Filtro de régimen activado con una prueba de signos sobre pares dependientes |
| A1-Q-017 | P3 | Manifiesto de datos: avisos falsos de historia cambiada [R] |
| A1-Q-018 | P3 | El estudio B superó sus criterios, pero lo operado fue otra regla |
| A1-Q-019 | P3 | Paridad manual; los stops en vivo, 0,075 R peor; métrica de causa rota [R] |
| A1-Q-020 | P3 | Desajustes de documentación y del flujo en la investigación |
