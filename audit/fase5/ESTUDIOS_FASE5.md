# Estudios de la fase 5: V01, V02 y V05 (29/11/2026)

Pedidos por Roberto («sigue con la fase 5»). Los tres solo informan: **no se ha cambiado nada en el bot**.

## Cómo se ha hecho

- Datos exactos del laboratorio del 29/11: `datos_lab_versiones/lab-20261129T030001Z.json.gz` (hash `4fe65b532507a912`).
- Solo el tramo **fuera de muestra** anterior al holdout, del 13/12/2022 al 31/12/2025. El holdout sellado no se ha mirado.
- Misma simulación que el laboratorio (`laboratorio.simular_entrada`):
  - comisiones de tomador;
  - deslizamiento por vela;
  - funding real de Hyperliquid cobrado o pagado;
  - límites de stop del bot.
- No se ha escrito nada en los registros del bot.
- Script: `audit/fase5/estudios_fase5.py`. Resultados completos: `audit/fase5/resultados_2026-11-29.json`.
- Para repetirlo: `python audit/fase5/estudios_fase5.py . salida.json`, unos 25 min.
- Los IC son al 95 % por bootstrap, con semilla fija.
- «R» es el resultado en múltiplos del riesgo de cada operación o pata.

## V02 · Cartera de funding tal como se opera

**Reglas** (`cartera_funding.py`):
- cada lunes a las 00:00 UTC se toman las 30 monedas de más volumen;
- largo en las 2 con el funding medio de 7 días más bajo, corto en las 2 con el más alto;
- stop de 3 volatilidades diarias;
- las patas se cierran el lunes siguiente.

| Variante | Semanas | R por pata | t | IC 95 % | Largos | Cortos | Caída máx. |
|---|---|---|---|---|---|---|---|
| **Como se opera (2 por lado)** | 158 | **−0,036** | −0,8 | −0,12 … +0,05 | +0,049 | **−0,122** (t −2,2) | 42 R |
| Tercio entero (como el estudio B) | 158 | −0,048 | −2,05 | −0,09 … −0,002 | −0,063 | −0,032 | 106 R |

- **Frente al azar** (las mismas semanas y la misma regla de stop, con las monedas elegidas al azar, 200 repeticiones):
  - la cartera suma −23 R;
  - el azar suma −12,8 R de media;
  - el 65 % de las repeticiones al azar lo hace igual o mejor.
- **Lectura:**
  - Tal como se opera, la cartera **no tiene ventaja** y pierde algo más que elegir al azar.
  - Los cortos en las monedas de funding alto pierden con claridad (t −2,2): esas monedas siguen subiendo.
  - El funding que cobra (+9,8 R en total) no compensa.
  - Hoy está activa en simulado (`cartera_funding.activa: true`). **Decide Roberto** si se apaga.
  - La regla que él fijó para E09 («si va perdiendo y no aporta, sí») encajaría aquí, pero no se ha tocado.

## V01 · Cartera neutral de fuerza

**Reglas:**
- cada lunes, largo en las k monedas más fuertes y corto en las k más débiles;
- la fuerza es la subida o bajada en ATR durante `lookback` velas de 4 h;
- siempre se abren las dos patas;
- stop de 3 ATR;
- hasta el lunes siguiente.

La definición principal se fijó **antes de mirar** (lookback 42, k 2). El resto de combinaciones es solo sensibilidad.

| Variante | R por pata | t | IC 95 % | Caída máx. |
|---|---|---|---|---|
| **lookback 42 · k 2 (principal)** | **+0,035** | 0,58 | −0,08 … +0,16 | 39 R |
| lookback 42 · k 1 / k 3 | −0,013 / +0,014 | −0,2 / 0,3 | ambos cruzan 0 | 31 / 41 R |
| lookback 84 · k 1 / 2 / 3 | +0,030 / +0,030 / +0,034 | 0,4 / 0,5 / 0,7 | todos cruzan 0 | 26–63 R |
| lookback 180 · k 1 / 2 / 3 | −0,021 / +0,039 / +0,043 | −0,3 / 0,6 / 0,9 | todos cruzan 0 | 23–29 R |

- **Frente al azar:**
  - la cartera principal suma +22,3 R;
  - el azar suma +5,3 R de media;
  - el 26 % de las repeticiones al azar lo hace igual o mejor.
- **Lectura:**
  - Ligeramente positiva en 7 de 9 combinaciones, pero **ninguna se distingue de 0**.
  - Cuadra con la auditoría anterior: +0,06 R, t 0,68.
  - No justifica una estrategia nueva.
  - El prerregistro de `fuerza_4h` sigue como estaba. Es lo que decide, y está fijado de antemano.

## V05 · Ablación de los filtros de entrada

**Qué se mide:**
- Estrategias activas de 4 h, con los parámetros que elige el walk-forward:
  - momentum: lookback 63, rebalanceo 42, umbral 3 ATR, stop 3 ATR;
  - ruptura: n 20, EMA 100, volumen mínimo 1,1, stop 2,5 ATR;
  - fuerza: lookback 42, rebalanceo 84, top 2, stop 2,5 ATR.
- Para cada filtro se compara:
  - «con todos los filtros» frente a «con todos menos este»;
  - el resultado de lo que ese filtro quita.
- Persecución (≤ 0,3 R desde la señal): no se puede simular, porque el laboratorio entra a la apertura de la vela siguiente.
- Volatilidad extrema: es una **aproximación**. El laboratorio mira el rango de la vela de 4 h de la señal > 4 ATR; el bot mira la última vela de 1 h.

| | Operaciones | R medio | t | IC 95 % |
|---|---|---|---|---|
| Sin filtros | 2554 | +0,013 | 0,5 | −0,04 … +0,06 |
| **Con todos los filtros** | 1753 | **+0,022** | 0,7 | −0,03 … +0,08 |

| Filtro | Lo que quita | R de lo que quita | t | IC 95 % | Lectura |
|---|---|---|---|---|---|
| Régimen de BTC (EMA200) | 463 | −0,089 | −1,5 | −0,20 … +0,03 | ayuda, sin llegar a ser concluyente |
| · solo en ruptura | 179 | **−0,168** | −2,2 | −0,32 … −0,01 | **acierta** en ruptura |
| · en momentum / fuerza | 209 / 75 | −0,090 / +0,102 | −1,1 / 0,5 | cruzan 0 | neutro |
| Funding en contra (> 0,005 %/h) | 178 | −0,054 | −0,6 | −0,21 … +0,12 | neutro |
| Volatilidad extrema (> 4 ATR) | 63 (todas de ruptura) | **+0,447** | 3,4 | +0,20 … +0,70 | **se equivoca**: lo que quita gana |
| Enfriamiento (60 min por moneda) | 41 | +0,178 | 1,1 | −0,14 … +0,51 | neutro (pocos casos) |

**Lectura:**
- Con todos los filtros el conjunto sigue **sin ventaja** (+0,022 R, IC que cruza 0). Los filtros no convierten estas
  estrategias en ganadoras.
- El **régimen de BTC** es el único que se gana el sitio, y sobre todo en ruptura. Coincide con la auditoría (ruptura
  +0,05 frente a −0,18) y con la hipótesis prerregistrada `ruptura_4h_regimen`, que sigue acumulando.
- El filtro de **volatilidad extrema** quita en ruptura justo las rupturas más violentas, que en la historia ganan
  (+0,45 R en 63 casos, en 35 días). Hay que tomarlo con cautela:
  1. es una aproximación con velas de 4 h, y el bot mira la de 1 h;
  2. se han probado 4 filtros y 3 módulos, y sin corregir por comparaciones múltiples un t 3,4 sigue siendo fuerte, pero
     no definitivo;
  3. son pocos días distintos (35).

  En las sombras en vivo (auditoría 05) ese filtro descartó 12 casos con −0,30 R, también pocos. **Propuesta para
  Roberto:** no tocarlo todavía, y prerregistrar «ruptura sin filtro de volatilidad extrema» para juzgarlo con datos
  nuevos.
- Funding en contra y enfriamiento: neutros. Ni ayudan ni perjudican de forma medible, porque quitan pocas operaciones.

## Resumen para decidir

| Estudio | Resultado | Propuesta (decide Roberto) |
|---|---|---|
| V02 cartera de funding | pierde, peor que el azar | apagarla en simulado («si va perdiendo y no aporta») |
| V01 fuerza neutral | +0,035 R, no se distingue de 0 | no hacer nada; seguir con el prerregistro de fuerza_4h |
| V05 régimen de BTC | acierta en ruptura | mantenerlo |
| V05 volatilidad extrema | quita rupturas que ganan (aproximación) | prerregistrar antes de tocarlo |
| V05 funding y enfriamiento | neutros | mantenerlos (cuestan poco) |
