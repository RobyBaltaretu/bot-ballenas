# 01 — Auditoría de trading cuantitativo (auditor 1)

Auditoría integral independiente del bot «bot-ballenas» (Hyperliquid, futuros perpetuos). Diciembre de 2026.

| Elemento | Valor |
|---|---|
| Código auditado | commit `8c7a665`. La carpeta `agresiva/` del HEAD de trabajo es idéntica a la de ese commit |
| Datos del repositorio | foto del 29/11/2026 (`registro/ledger.jsonl` hasta el 26/11, `registro/agresiva.jsonl` del 25 al 29/11) |
| Datos en vivo | `evidencias/vivo_20261209T1050Z/` y GET de solo lectura a `https://bot.kreatyalabs.com/api/...` del 09 y 10/12 |
| Partes | **1A**: estrategias de la cuenta principal, operaciones, backtest, validación, riesgo, ballenas y carry. **1B**: cuenta agresiva y The Mathematical Indicator (TMI). Las dos las hizo el auditor 1 en dos instancias |
| Detalle | `auditor1/informe_1A.md`, `auditor1/informe_1B.md`, `auditor1/hallazgos_A1.jsonl` (34 hallazgos), `auditor1/cobertura_A1.tsv`, `auditor1/scripts/`, `auditor1/resultados/` |

**Cómo se clasifica cada afirmación:**

- **[R] reproducido:** lo ejecuté yo; el script está en `auditor1/scripts/` y la salida en `auditor1/resultados/`.
- **[E] análisis estático:** sale de leer el código del commit auditado.
- **[P] evidencia parcial:** datos en vivo del panel, datos de terceros o cifras del repositorio que no rehíce.
- **[H] hipótesis:** nunca se presenta como error confirmado.

Todas las cifras de rentabilidad son de simulación, con los supuestos que se indican. Ninguna es una promesa.

**Seguridad.**

- No he enviado ninguna orden, ni real ni de testnet. No he llamado a `/exchange`.
- En Hyperliquid solo he usado `POST /info` público (velas, meta). Desde aquí Binance devolvía «restricted location»,
  así que solo he usado las cachés del repositorio.
- Del panel en vivo, solo GET a `/api/...`.
- El código del bot solo se ejecutó en copias privadas. No he leído `.env` ni ningún secreto.
- No he modificado nada fuera de `auditoria_integral_2026-12/auditor1/` y este informe.
- No he leído los trabajos de los auditores 2 y 3.

---

## 1. Resumen ejecutivo

**Veredicto del auditor 1:**

- **Ninguna estrategia que el bot opera o ha operado tiene ventaja neta demostrada.** Varias tienen resultados
  negativos significativos:
  - la cuenta agresiva v5 (backtest);
  - la regla TMI;
  - las rupturas de 15 min sin filtros;
  - las variantes de ruptura de 4 h con stop a 1,5 ATR.
- **El sistema de validación está bien pensado**: holdout sellado con cadena de accesos, t por días, Bonferroni por
  familias, DSR, PBO, preregistro y liga con puertas. Pero **no puede llegar a conclusiones útiles tal como está
  configurado**:
  - el laboratorio está caído desde el 30/11;
  - valida otra población de operaciones;
  - las muestras que exigen las puertas son inalcanzables con el ritmo actual.
- Todo es simulado: el impacto es de información y de tiempo, no de dinero. **Nada de esto debe acercarse a real.**

**Conclusiones de la parte 1A** (cuenta principal), tal cual:

1. **Ni ruptura_4h ni fuerza_4h tienen ventaja demostrada** [R] (A1-Q-006, P2). Backtest propio, 3,9 años, velas de
   Binance:
   - **ruptura_4h como se opera:** +0,017 R (n 586, IC95 por bloques de días −0,11..+0,14).
   - **ruptura_4h como la valida el laboratorio:** −0,012 R (n 2 901, IC −0,11..+0,08).
   - **fuerza_4h como se opera:** +0,34 R, pero n 37 en 3,8 años (IC −0,26..+0,98).
   - Tras Holm, ninguna R > 0 es significativa.
   - **Cartera conjunta del piloto:** +5,7 % en 3,8 años (CAGR 1,5 %, caída 24,8 %, Sharpe 0,17). Mantener BTC dio
     +148 %.
2. **El laboratorio valida una población distinta de la que se opera** [R][E] (A1-Q-002, P1).
   - No simula estos filtros, que dejan pasar ~20 % de las señales: régimen de BTC, funding, volatilidad extrema,
     10 mercados, persecución, horquilla, profundidad y límites de cartera.
   - Con 3 huecos, la cartera toma operaciones peores que la media: en ruptura, −0,085 R las tomadas frente a +0,024 R
     las rechazadas.
3. **El laboratorio semanal falla desde el 30/11 sin avisar** [R] (A1-Q-001, P1): `con_aprendizaje` llama a
   `Memoria.valorar`, que se retiró. Los veredictos vigentes son del 29/11 y ninguna hipótesis prerregistrada avanza.
4. **El supuesto intrabar «peor» con velas de 4 h** penaliza las salidas con sin pérdidas y cobro parcial [R]
   (A1-Q-005, P2).
   - Con velas de 15 min, ruptura pasa de −0,012 a +0,063 R.
   - La ventaja de «solo stop + tiempo» que el laboratorio daba por significativa baja de +0,14 R (t 3,6) a +0,064 R
     (t 1,9, IC −0,01..+0,15).
5. **fuerza_4h no puede acumular evidencia** [R] (A1-Q-003 y A1-Q-004, P2).
   - Da ~9,5 operaciones al año y 0 señales desde el 03/12.
   - El régimen de BTC la convierte en una apuesta direccional (0 % de rebalanceos con los dos lados).
   - Su R depende de la fase arbitraria del rebalanceo: −0,12..+0,26 según la fase.
6. **El carry en vivo no prueba el carry validado** [R][E] (A1-Q-010, P2).
   - Para entrar exige un funding de ≥ 124 %/año (no del 20 %) y cierra a los 14 días.
   - El +12,7 %/año del laboratorio está anualizado sobre los días con posición abierta.
   - 0 operaciones.
   - El estudio C del propio proyecto da +0,15 %/año sobre el capital reservado en 2026, frente al 4 % del efectivo.
7. **Riesgo:** tamaño y riesgo abierto bien implementados [R][E]. Pero (A1-Q-009, P3):
   - el simulado «confirmatorio» no aplica la pérdida diaria del 3 % ni el tope de 46 $ del real;
   - el control de desplome conjunto solo cubre llenados dentro del 10 % de tolerancia. Con stops del 1,5 %, un salto
     del 20 % costaría ~35 % de la cuenta.
8. **Estadística incoherente entre componentes** [R][E] (A1-Q-011, A1-Q-014):
   - la liga promociona con un IC i.i.d. por operación, la mitad de ancho que el IC por bloques;
   - hay tres implementaciones del DSR con N distintos.
9. **Filtros activados sin validar y herramientas de control a medias** (P3):
   - el filtro de régimen de BTC se activó con una prueba de signos sobre pares dependientes (A1-Q-016);
   - el manifiesto de datos dará avisos falsos de historia reescrita [R] (A1-Q-017);
   - la paridad simulado ↔ laboratorio es aceptable en media, pero los stops en vivo pierden 0,075 R más [R]
     (A1-Q-019);
   - la única regla de los estudios aparte que superó sus criterios (factor de funding, estudio B) no es la que se
     operó (A1-Q-018).

**Conclusiones de la parte 1B** (agresiva y TMI), tal cual:

1. **Ni la agresiva v5 ni el TMI tienen ventaja después de costes** [R].
   - **Agresiva v5:** −0,033 R (n 14 710, IC por días −0,054..−0,013), negativa en 2025 y 2026. Bruto +0,032 R frente a
     ≈ 0,065 R de costes (A1-G-105, P2).
   - **En el universo que de verdad se opera** (9 monedas de Hyperliquid): −0,055 R y ni siquiera ventaja bruta
     (A1-G-106).
   - **El lado contrario da lo mismo que la señal:** la ruptura aporta momento de movimiento, no dirección (A1-G-107).
2. **El riesgo del 5 % lleva a la quiebra casi segura en meses** [R] (A1-G-113, P3, antes de real).
   - Monte Carlo: 43 % a 90 días y 98,7 % a 365.
   - Con R = 0 exacto, 69 % a 365 días.
   - La cuenta histórica quiebra en 2024, 2025 y 2026, en 110-189 días.
3. **El TMI decide con la vela cerrada si la mecha fue antes que la rotura** [R][P] (A1-G-101, P2).
   - Capa A teórica: −0,13 R (t −5,1), no ejecutable.
   - Capa B ejecutable: −0,49 R, la mitad de las operaciones divergentes y 2 quiebras.
   - La réplica en Python es fiel al Pine: 10 267 de 10 267 operaciones idénticas con mi implementación independiente.
   - **La paridad con TradingView no está demostrada** (A1-G-114).
4. **En vivo** (125 señales, 25/11-08/12): agresiva +13,66 $ y gemela +30,83 $, inconcluyente.
   - Las comisiones son el 80 % del bruto.
   - 35 de 45 pérdidas son rupturas que no siguieron.
   - TMI en vivo: 0 operaciones.
5. **Las reglas v3, v4 y v5 se eligieron mirando todo el periodo y con n < 30 en vivo** (A1-G-109). El walk-forward no
   da un resultado positivo en ningún año.
6. **Lo que está bien:** la fórmula de liquidación y el rescate como en la documentación de Hyperliquid, el funding
   real, la entrada con libro real y un universo del backtest sin mirar el futuro. Además, el repositorio no exagera
   («pierde menos, NO gana»).

**Hallazgos del auditor 1:** 34 (`auditor1/hallazgos_A1.jsonl`).

- **Por severidad:** 0 P0, **2 P1** (A1-Q-001 y A1-Q-002), **7 P2** y 25 P3.
- **Por verificación:** 19 reproducidos, 7 de análisis estático, 7 de evidencia parcial y 1 hipótesis.
- No hay P0 porque no hay cuenta real ni camino a real en lo auditado por mí.

---

## 2. Métricas por estrategia y cuenta

R = resultado en múltiplos del riesgo inicial, neto de comisiones, deslizamiento y funding salvo indicación. «IC» es el
IC95 por bootstrap de bloques de días, salvo indicación. «Inconcluyente» = el IC cruza 0 o n < 30.

### 2.1 Backtests propios (independientes del bot)

| Estrategia / población | Periodo | n | R medio | IC95 | Lectura | Fuente |
|---|---|---|---|---|---|---|
| ruptura_4h «prod» (10 mercados y filtros de producción) | 2023-01 → 2026-12 | 586 | +0,017 | −0,106..+0,143 | inconcluyente | [R] 1A §3.3 |
| ruptura_4h «prod», salidas con 15 min | ídem | 586 | +0,088 | −0,059..+0,224 | inconcluyente | [R] |
| ruptura_4h «lab» (universo amplio) | ídem | 2 901 | −0,012 | −0,110..+0,081 | inconcluyente | [R] |
| ruptura_4h «lab», salidas con 15 min | ídem | 2 901 | +0,063 | −0,053..+0,171 | inconcluyente | [R] |
| ruptura_4h, variantes con stop a 1,5 ATR (8) | ídem | — | −0,20..−0,22 | t −6,5..−10 | **negativa** | [R] |
| ruptura_4h, walk-forward OOS (lab / prod) | ídem | 2 070 / 518 | −0,010 / −0,051 | — | sin ventaja | [R] |
| fuerza_4h «prod» | ídem | 37 | +0,338 | −0,262..+0,976 | inconcluyente (n 37 en 3,8 años) | [R] |
| fuerza_4h «lab» | ídem | 260 | +0,128 | −0,089..+0,369 | inconcluyente | [R] |
| fuerza_4h, 12 fases de rebalanceo | ídem | — | −0,123..+0,258 | — | frágil | [R] |
| Cartera del piloto (1 %, 3 posiciones) | ídem | 439 | +5,7 % en total (CAGR 1,5 %) | caída 24,8 %, Sharpe 0,17 | peor que BTC (+148 %) | [R] |
| Agresiva v5 (largos, stop ≥ 2 %), universo de Binance | 2023-01 → 2026-12 | 14 710 | −0,033 | −0,054..−0,013 | **negativa** | [R] 1B §5.3 |
| Agresiva v5, bruto (sin costes) | ídem | 14 710 | +0,032 | +0,012..+0,052 | positiva sin costes | [R] |
| Agresiva v5, universo de Hyperliquid | ídem | 5 300 | −0,055 | −0,086..−0,025 | **negativa** | [R] |
| Rupturas de 15 min sin filtros | ídem | 186 058 | −0,134 | −0,147..−0,122 | **negativa** | [R] |
| Agresiva, walk-forward de los filtros (2024 / 2025 / 2026) | ídem | — | +0,006 / −0,043 / −0,023 | 2025 negativa; los demás inconcluyentes | sin ventaja | [R] |
| TMI capa A (teórica, preset ORIGINAL) | 2023-03 → 2026-12 | 1 546 | −0,129 | t −5,1 | **negativa** (además, no ejecutable) | [P] cifras del bot; capa A [R] idéntica a mi implementación |
| TMI capa B (ejecutable) | ídem | 2 769 | −0,49 | — | **negativa**, 2 quiebras | [P] |
| TMI capa B «tras mecha» | ídem | 150 | −0,318 | −0,48..−0,15 | **negativa** | [P] |

### 2.2 En vivo (simulado)

| Cuenta / estrategia | Periodo | n | Resultado | IC / t | Lectura |
|---|---|---|---|---|---|
| Cuenta principal, todo | 23/10-07/12 | 49 con R | +26,88 $; −0,027 R | t −0,17 | inconcluyente; el beneficio sale de 2 cortos de una estrategia ya archivada [P] |
| ruptura_4h (toda su historia) | ídem | 15 | +0,26 R | t 0,9 | inconcluyente [P] |
| ruptura_4h con la configuración vigente (desde el 03/12) | 03/12-09/12 | **1** | +0,017 R | — | inconcluyente [P] |
| fuerza_4h | toda | 1 | +1,10 R | — | inconcluyente; 0 señales operables desde el 03/12 [P] |
| Vía «memoria» (retirada) | — | 16 | −0,81 R | t −5,9 | negativa; justifica su retirada [P] |
| Carry (cuenta de 200 $) | 19/11-10/12 | 0 | — | — | no evaluable [P] |
| Agresiva (pierna del 5 %) | 25/11-08/12 | 113 | +13,66 $; +0,042 R | −0,13..+0,22 (t) | inconcluyente [R] |
| Agresiva v5 | 01/12-08/12 | 42 | +0,026 R | −0,26..+0,31 | inconcluyente [R] |
| Gemela (2 %, ≤ 5×) | 25/11-08/12 | 125 | +30,83 $; +0,058 R | −0,11..+0,23 (t) | inconcluyente [R] |
| TMI en vivo | desde el 09/12 ≈ 10:44 UTC | 0 | — | — | no evaluable [P] |
| Paridad simulado ↔ laboratorio (diferencia A − vivo) | 23/10-26/11 | 37 | +0,008 R | −0,053..+0,069 (IC t) | aceptable en media; los stops, 0,075 R peor en vivo [R] |

### 2.3 Estudios del propio proyecto (cifras guardadas el 13/11; no los he vuelto a ejecutar) [P]

| Estudio | Resultado | Lectura del auditor |
|---|---|---|
| A. Tendencia lenta (Donchian, solo largos) | Sharpe neto 0,51, t 1,15, holdout −0,46, PBO 0,54 | no supera; de acuerdo |
| B. Factor de funding (terciles, neutral en $) | Sharpe 1,21, t 2,91, holdout 1,92 (t 1,79), DSR 0,98 | supera sus criterios, pero lo operado fue otra regla (A1-Q-018) |
| C. Carry por periodos | 2026, umbral del 20 %: +0,15 %/año sobre el capital reservado, frente al 4 % sin riesgo | no supera; corrobora A1-Q-010 |
| Régimen de BTC | 19 de 20 pares mejoran, +0,044 R, «p = 0,000» | pares dependientes: evidencia sobrestimada (A1-Q-016) |

---

## 4. Estrategias (cuenta principal)

> Los apartados 4 a 10 siguen la numeración del encargo. El 3 no se usa.

### 4.1 Qué puede abrir posiciones hoy

- En simulado solo pueden abrir **ruptura_4h** y **fuerza_4h** (`config.json → estados_estrategia`:
  `SIMULADO_VALIDACION`, en vigor el 03/12 a las 07:42 UTC).
- Límites del piloto: 1 % por operación, 3 % de riesgo abierto, 3 posiciones y 2×.
- Solo en los 10 mercados del piloto.
- El resto se mide en sombra o está archivado.
- Los parámetros vigentes los eligió el laboratorio el 29/11, con veredicto **no_supera** para las dos.

### 4.2 ruptura_4h

- **Hipótesis:** breakout de Donchian de 20 velas de 4 h, a favor de la EMA100 y con la volatilidad despertando.
- **Salida:**
  - stop a 2,5 ATR;
  - sin pérdidas a 1 R;
  - cobro del 50 % a 1,5 R y stop dinámico a 1,5 R;
  - objetivo a 4 R y 30 velas como máximo.

Clasificación de las reglas [R] salvo indicación (detalle en 1A §2.1):

| Regla | Clasificación |
|---|---|
| Ruptura de 20 velas | Sin evidencia: R ≈ 0 en todas las poblaciones. Supera al lado al azar (−0,10 R, p < 0,01): la dirección tiene algo de información que los costes y la salida se comen |
| Stop a 2,5 ATR | Sin evidencia. Las 8 variantes con 1,5 ATR son **perjudiciales** (−0,20..−0,22 R, t −6,5..−10) |
| `sl_max` 12 % (global) | Correcta con evidencia parcial (sin ella, −0,047 R). Del 03 al 09/12 descartó 53 de 94 señales, BTC y ETH incluidos |
| Sin pérdidas a 1 R | Sin evidencia; probablemente perjudicial. Viene del bloque `salida` global, no de la estrategia |
| Régimen de BTC | Sin evidencia en el laboratorio: no lo aplica. +0,032 R en mi ablación, no significativo. Activado con un estudio de evidencia sobrestimada (A1-Q-016) |
| Volatilidad extrema | Sin evidencia; quizá perjudicial (sin el filtro, +0,029 frente a +0,017) |
| Funding en contra | Sin evidencia (+0,02 R) |
| Persecución, horquilla y profundidad | Correctas como protección [E]; no reproducibles sin libro histórico |
| Solo 10 mercados | Excesivamente restrictiva para acumular evidencia: ~150 operaciones al año frente a ~740 |
| 3 posiciones y 1 % | Correcta como control de riesgo; **sesga la muestra** (A1-Q-002) |
| Largos frente a cortos | Asimetría no validada: cortos +0,16 R (t 2,3) y largos −0,12 (t −2,4) dentro de muestra |

### 4.3 fuerza_4h

- **Hipótesis:** momentum transversal de 7 días (lookback de 42 velas). Top/bottom 2, con rebalanceo cada 84 velas
  anclado al epoch.
- **Clasificación de las reglas** [R]:
  - la regla base no tiene evidencia (laboratorio +0,072 R con t 0,45; mío +0,128 con t 1,1);
  - la fase del rebalanceo es frágil (A1-Q-004);
  - el régimen de BTC es **contradictorio con la hipótesis**, que es larga-corta: con él, 0 % de los rebalanceos
    tienen los dos lados, y el R baja de +0,128 a +0,051;
  - los 10 mercados la dejan en ~9,5 operaciones al año (A1-Q-003).
- **Diferencia de universo:** el laboratorio rankea las 37 monedas de hoy (supervivencia); el vivo, unas 45 del
  momento [E].

### 4.4 Otras estrategias y vías

- **Archivadas o apagadas:** retroceso_4h, reversion_4h, funding_4h, momentum_4h, las de 1 h y liquidaciones.
- **Cartera de funding** (archivada el 30/11): sus patas TRUMP y PONS siguieron abiertas hasta el 07/12 y bloquearon
  13 señales del experimento (A1-Q-008).
- **Cerebro, memoria y exploración:** solo miden (ADR-001). Aun así, la vía «cerebro_exploracion» se sigue asignando
  (A1-Q-012).
- **Estudio B, factor de funding:** la única regla de los estudios aparte que superó sus criterios.
  - Terciles de unas 30 monedas, neutral en dólares, sin stops.
  - Nunca se operó tal cual: la cartera de 2 + 2 monedas con stops era otra regla, sin validar, y perdió (estudio V02
    del proyecto; A1-Q-018).
- **Carry:** apartado 8.4.

---

## 5. Cuenta agresiva

Reglas v5 (`agresiva/logica.py`, `cuenta.VERSION` = 5):

- solo `ruptura_15m` en largo y con stop ≥ 2 %;
- stop a 1,5 × ATR14 entre el 0,8 y el 3 %;
- cinco objetivos (0,5 / 1 / 1,5 / 2 / 3 R) al 20 % cada uno y stop a la entrada tras el primero;
- cierre a las 48 h;
- riesgo del 5 % y apalancamiento de hasta 20× (lo recorta el máximo de la moneda);
- gemela con las mismas señales a riesgo 2 % y ≤ 5×;
- piernas de referencia: rupturas sin filtros a 1×.

Clasificación de las 18 reglas: 1B §3.2. Lo esencial:

| Regla | Clasificación | Evidencia |
|---|---|---|
| Señal `ruptura_15m` | **Sin evidencia de ventaja neta; perjudicial con costes** | v5 −0,033 R (IC −0,054..−0,013); bruto +0,032 [R] |
| Excluir cortos | Correcta en la historia (−0,097 R) | Elegida viendo todo el periodo (A1-G-109) [R] |
| Stop ≥ 2 % | Correcta como reductor de costes; no crea ventaja | Bandas monótonas; ninguna positiva [R] |
| Techo del stop en el 3 % frente a stop ≥ 2 % | **Contradictoria** | 30 de 42 operaciones v5 con el stop recortado (A1-G-110) [P] |
| 5 objetivos y stop a la entrada | La mejor de las salidas probadas | Sin stop a la entrada −0,068; solo stop + 48 h −0,139 [R] |
| 48 h | Redundante | 0 cierres por tiempo [R] |
| Riesgo del 5 % | **Perjudicial para la cuenta** (legítimo como experimento) | Ruina casi segura (A1-G-113) [R] |
| Apalancamiento 20× sin comprobar la liquidación frente al stop | Permisiva | Con `maxLeverage` 20 la liquidación (≈ 2,56 %) llega antes que un stop del 2,56-3 % (A1-G-111) [R] |
| Gemela | Redundante como control de la señal: misma R por señal; solo controla el tamaño | A1-G-107 [R] |
| Piernas de referencia | Control correcto de los filtros, pero incompleto (falta control de dirección y de momento) | A1-G-107 [R] |
| `vela_disparo` (el extremo menos adverso entre HL y Binance) | Pendiente | A1-G-112 [H] |
| Liquidación, rescate y funding | Correctos con evidencia | Documentación de Hyperliquid (G4) [E] |
| Universo (9 monedas de HL) frente al backtest (20-25 de Binance) | Contradictorio con el backtest | A1-G-106 [R] |

**Controles propios** [R] (1B §5.3), sobre las mismas señales:

| Control | R |
|---|---|
| Lado contrario | −0,018 |
| Lado al azar | −0,023 |
| Entrada al azar sin condicionar | −0,096 (IC −0,115..−0,077) |
| v5 | −0,033 |

- Elegir el momento de la ruptura aporta ≈ +0,06 R frente a entrar en cualquier momento.
- La dirección no aporta nada.
- Ninguna de las dos cosas cubre los costes.
- Dos controles anteriores míos estaban sesgados («mismo día» y «7 días previos»): quedan documentados como error de
  diseño y no se usan.

**Regímenes** [R]: ningún régimen de BTC (por EMA200 o por terciles de volatilidad) da un R positivo.

**Frente a los backtests del repositorio** [R][E]:

- Mis cifras coinciden en signo y orden de magnitud con el estudio 2021-2026 y con `agresiva_historia.json`.
- Su conclusión («pierde menos, NO gana») es correcta y prudente.

---

## 6. The Mathematical Indicator (TMI)

### 6.1 Paridad

- **Pine ↔ Python del bot** [R]: mi implementación independiente desde el Pine (commit `8a53719`, 1 444 líneas) no
  importa `agresiva/tmi`.
  - Coincide con la capa A del bot en **10 267 de 10 267 operaciones** (190 monedas, 2023-2026), en horas, precios, R y
    motivo.
  - Las mutaciones (`zoneMove`, `proxAtr`, `mergeAtr` y horario de verano) producen diferencias: la comprobación tiene
    poder.
  - El respaldo `ZonaFija` coincide con `zoneinfo` en 1 462 días.
- **Paridad con TradingView: NO demostrada** (A1-G-114).
  - `agresiva/tmi/paridad.py` nunca se ha ejecutado contra un export.
  - Quedan sin medir el calentamiento (el backtest empieza en 2023 y TradingView tiene toda la historia), las velas de
    marcos superiores agregadas frente a las nativas y el empate de pivotes, que no está documentado.

### 6.2 Semántica intrabar (A1-G-101, P2) [R][E]

- El Pine decide al cierre de la vela si la mecha llegó antes que la rotura del disparo (`dipFirst`, línea 970). Una
  orden stop real se llena durante la vela, sin saberlo.
- La R «del indicador» (−0,13 R, t −5,1) no es ejecutable.
- Capa B ejecutable: −0,49 R. De 2 769 ejecuciones, 1 381 son operaciones que el indicador habría cancelado.
- Variante «tras mecha»: −0,318 R (IC −0,48..−0,15).
- El problema es del indicador, no de la réplica.

### 6.3 Otros puntos

- La capa B no simula la liquidación: 0 de 2 769 casos con la liquidación antes del stop, así que hoy no tiene efecto
  (A1-G-102).
- `caida_max_pct` llega a 182,8 % por los reinicios tras quiebra (A1-G-103).
- El analista determinista mide el RR desde el cierre (A1-G-104).
- En vivo, la historia es corta: niveles de 15 min y 1 h desde unos 50 días (A1-G-115).
- **TMI en vivo: 0 operaciones** (arrancó el 09/12 a las 10:44 UTC). Inconcluyente.
- Por año (capa A): 2023 −0,160, 2024 −0,052 (IC con 0) y 2025 −0,125. Pierde en las tres sesiones y en los dos lados.

---

## 7. Ballenas

**Cómo funcionan** [E] (`ballenas.py`, `seleccion.py` y `laboratorio.py:893-1040`, leídos enteros):

- **Selección:**
  - se analizan 60 candidatas de la tabla de líderes y se siguen 15;
  - cada una con ≥ 500 k$ de cuenta, PnL histórico ≥ 500 k$, PnL del mes > 0 y ROI mensual ≤ 100 %;
  - fuera los creadores de mercado y las de más de 300 órdenes al día.
- **Señal:** flujo neto fuerte y mayoritario en una ventana.
- **Hoy solo observan** (P01-T03). La variante «solo aperturas» (CP-A15) va en sombra.

**Problemas:**

1. **Supervivencia y selección por resultado** (A1-Q-015, P3) [E]. El laboratorio elige las candidatas con la tabla
   de líderes de HOY (PnL del mes > 0 y PnL histórico ≥ 500 k$) y mide sus cargas pasadas. Cualquier resultado
   positivo está inflado. El rasgo `flujo_ballenas` del cerebro hereda el sesgo.
2. **Vivo y laboratorio miden cosas distintas** [E]:
   - en vivo, 15 cuentas con fotos periódicas de posición;
   - en el laboratorio, un grupo mayor reconstruido con los fills.
3. **Coberturas:** hasta CP-A15, cubrir un corto contaba como compra. La señal operada sigue con el flujo neto.

**Evidencia en vivo** [P]: 2 operaciones de `ballenas_1h` (+1,93 R de media) y 22 descartes «correlada».
**Ventaja neta medida: ninguna. No evaluable.**

No he hecho un backtest propio de las ballenas. Mido latencia solo en la agresiva; la de ballenas no la he medido.

---

## 8. Operaciones reales y simuladas

### 8.1 Operaciones reales

**No existe ninguna cuenta real operando** (inventario y configuración). No hay operaciones reales que auditar.
`replica_piloto.py` estima qué habría hecho el piloto real sobre lo simulado:

- reproduce bien el dimensionado y los frenos sobre lo realizado;
- su nivel 3 depende de una etiqueta de vía errónea (A1-Q-012);
- la distancia del stop se contamina con la ampliación (A1-Q-007).

### 8.2 Cuenta principal (simulada) [P]

- **Fuente:** `GET /api/operaciones` del 09/12. 52 cerradas, 49 con R, del 23/10 al 07/12.
- **Resultado:** neto +26,88 $; R medio −0,027 (t −0,17); 38,8 % ganadoras.
- **El beneficio** sale de 2 cortos de momentum_4h (archivada) del 12/11: +22,7 $ de los 26,9 $.
- **Por lado:** cortos +0,43 R (28, t 1,9) y largos −0,64 R (21, t −4,2). La dirección del mercado de noviembre
  explica más que las reglas [P].
- **Con la configuración vigente:** **1 operación** (HYPE corta, +0,017 R), con el riesgo a la mitad (0,5 %) por el
  modo defensa heredado del historial anterior.
- **Causas de las pérdidas:**
  - 21 stops completos (−32,50 $; 8 por debajo de −1,05 R);
  - 16 de la vía «memoria», ya retirada (−14,87 $);
  - 6 salidas a sin pérdidas que se comen las comisiones.
- **Paso de señal a entrada:** mediana de 4 min (máximo 16,5). El laboratorio supone 0 min. Es poco para 4 h.
- **Anomalías:**
  - el deslizamiento de entrada de XMR (3,68 %) mezcla la ampliación (A1-Q-007);
  - las posiciones de la cartera de funding archivada bloquearon 13 señales de ruptura del 03 al 05/12 (A1-Q-008);
  - la huérfana kPEPE (contabilidad incompleta) es de la parte 2.
- **Descartes desde el 03/12** (98 señales): 55 por stop fuera de 0,25-12 %, 22 fuera del piloto, 14 por régimen, 13 por
  máximo de posiciones, 7 por funding, 6 por horquilla.
- **Sombras:** los criterios S1-S3 se fijaron antes de mirar. S1 no se puede calcular con los datos accesibles; los
  agregados por motivo son inconcluyentes.

### 8.3 Cuenta agresiva y gemela (simuladas) [R]

Fuentes:

- `registro/agresiva.jsonl` del repositorio y `api_agresiva` de las evidencias: 125 señales cerradas en la unión.
- Velas públicas de 15 min de Hyperliquid.

| | Agresiva | Gemela |
|---|---|---|
| Piernas | 113 | 125 |
| Neto | +13,66 $ | +30,83 $ |
| Comisiones | 57,35 $ (80 % del bruto) | 29,64 $ |
| R medio | +0,042 (IC −0,13..+0,22) | +0,058 (IC −0,11..+0,23) |
| Caída máxima | −30,4 % | −14,8 % |

- **Latencia:** ≈ 6 s.
- **Deslizamiento:** +0,012 R frente a la señal y +0,013 R frente a la apertura que supone el backtest. No explica nada.
- **Pérdidas:** 35 de 45 son rupturas que no siguieron (MFE < 0,5 R).
- **Decisiones con n < 30:** la v5 (apagar `retroceso_15m`) se decidió con 24 operaciones.
- **Ratios:** Sharpe, Sortino y Calmar con 15 días no significan nada (error típico del Sharpe ≈ 4,9).

### 8.4 Carry (cuenta de 200 $) [P][R]

- **0 operaciones** desde el 19/11, con el hilo vivo.
- **Lo que exige para entrar:** con `CRITERIO_NETO`, un funding de ≥ **124,1 %/año** [R]. El funding actual es del
  1-9 %/año.
- **Lo que validan el laboratorio y el preregistro es otra regla:** entrada con ≥ 20 %, salida a la mitad y sin tiempo
  máximo (A1-Q-010).
- **No se espera evidencia:** con este umbral es esperable [H] que no entre en meses y se archive.

### 8.5 Paridad simulado ↔ laboratorio [R]

- `estudios_ext/paridad.py`, vuelto a ejecutar sobre el ledger hasta el 26/11: 37 comparables.
- **Diferencia media** entre la reproducción con entrada real y lo vivo: +0,008 R (IC −0,053..+0,069). Aceptable con
  el criterio fijado.
- **Stops:** los 18 de la muestra dan −1,099 R en vivo frente a −1,024 en la reproducción. El laboratorio no modela
  ese deslizamiento.
- **Métrica de «misma causa»:** compara textos (59,5 %; 35 de 37 al normalizar).
- **Ejecución:** la herramienta no se corre de forma automática.
- Véase A1-Q-019.

---

## 9. Backtesting y validación estadística

### 9.1 Lo que está bien [E][R]

- **Walk-forward** con purga y embargo, bootstrap por bloques, t por días y líneas base emparejadas por día.
- **Holdout acumulativo** sellado con una cadena de accesos con hash: es un buen diseño.
- **Bonferroni por familias** (27), DSR, PBO por CSCV y meseta.
- **Preregistro** con muestra fijada de antemano.
- **Puertas de la liga** versionadas y congeladas al nacer cada versión.
- **Sin mirada al futuro**:
  - prueba propia del proyecto (`tests/test_lookahead.py`);
  - mis lecturas del laboratorio, de la agresiva, del TMI capa B y de `estudios_ext`.
- **Costes realistas:** comisiones de nivel 0 de Hyperliquid comprobadas con la documentación; en el laboratorio,
  entrada tomadora más deslizamiento.
- **Prudencia en la simulación:** el simulado y `SimSalida` solo llenan los objetivos por cruce, más prudente que el
  valor por defecto de NautilusTrader.

### 9.2 Lo que invalida o debilita las conclusiones

| Problema | Hallazgo | Sev. |
|---|---|---|
| El laboratorio semanal se cae desde el 30/11 sin aviso: no hay veredictos nuevos ni avanza el preregistro | A1-Q-001 | P1 |
| El laboratorio valida otra población (sin filtros de producción ni límites de cartera); la cartera elige operaciones peores | A1-Q-002 | P1 |
| Con velas de 4 h, el supuesto «peor» sesga en ≈ 0,075 R las salidas con gestión dentro de la vela | A1-Q-005 | P2 |
| fuerza_4h depende de la fase del rebalanceo; ni el laboratorio ni la liga la prueban | A1-Q-004 | P2 |
| Muestras inalcanzables: fuerza da ~9,5 operaciones al año frente a 60 de la liga; el preregistro de ruptura solo detecta ventajas ≥ 0,72 R con n 30 y necesita n ≈ 394 para 0,2 R | A1-Q-003, A1-Q-013 | P2 / P3 |
| DSR con N y varianzas incoherentes en tres implementaciones; PBO de 0 con rejillas heterogéneas | A1-Q-011 | P3 |
| La liga usa un IC i.i.d. por operación, la mitad de ancho que por bloques en ruptura | A1-Q-014 | P3 |
| Filtro de régimen activado con una prueba de signos sobre pares dependientes | A1-Q-016 | P3 |
| Ballenas elegidas con la tabla de líderes de hoy | A1-Q-015 | P3 |
| Manifiesto de datos con avisos falsos de historia reescrita | A1-Q-017 | P3 |
| Paridad simulado ↔ laboratorio manual; deslizamiento de stops sin modelar | A1-Q-019 | P3 |
| Agresiva: backtest en otro universo; reglas elegidas mirando todo el periodo; controles que no miden la señal | A1-G-106, A1-G-109, A1-G-107 | P3 |
| TMI: la R del indicador no es ejecutable; paridad con TradingView sin demostrar | A1-G-101, A1-G-114 | P2 / P3 |

### 9.3 Supervivencia y datos

- **Cuenta principal:** mi backtest usa las 214 monedas que Binance tiene hoy (sesgo de supervivencia residual).
- **Laboratorio:** fuerza se rankea con las 37 monedas del pool de hoy.
- **TMI:** 190 monedas con retiradas, menos sesgo.
- **Agresiva:** usa Hyperliquid (con retiradas) ∩ el `exchangeInfo` actual de Binance.
- **Precios y funding:** todos los backtests son de Binance, no de Hyperliquid. Para la agresiva medí también el
  universo de Hyperliquid con sus velas diarias.

---

## 10. Riesgo financiero

### 10.1 Cuenta principal [E][R]

- **Tamaño:** riesgo por operación del 1 %, con tres presupuestos (base, severo y límite). Riesgo abierto 3 %,
  3 posiciones y 2×.
- **Riesgo desconocido:** bloquea (no cuenta como 0).
- **Gestión de capital:** solo reduce. Todo correcto.
- **Salto del 20 % con 3 posiciones del mismo lado** (`scripts/1A_escenarios_riesgo.py`, con el dimensionado del bot):
  - stops del 0,5 %: pérdida del 42 % (lo frena `comprobar_salto` en la tercera);
  - stops del 1,5 %: **35 %, sin freno**;
  - stops del 3 %: 19 %;
  - stops del 6-12 %: 5-10 %.
- **Con las estrategias vigentes** (stops del 5-12 %), el peor caso realista está entre el 5 y el 10 %.
- **Paridad de frenos incompleta:** en simulado no rigen la pérdida diaria del 3 % ni el tope de 46 $ del real
  (A1-Q-009).
- **Racha de 10 pérdidas:**
  - −6,1 % al 1 % con gestión de capital;
  - −13,8 % al 3 % nominal.

  Con el ritmo de producción (159 operaciones al año), la probabilidad de una racha así en un año es del 37 %.
- **Funding extremo:** en el tope de Hyperliquid (0,5 %/h), las 3 h hasta el cierre cuestan ≈ 0,5 R con stop del 3 %.
- **Correlación:**
  - `bot.correlada` rechaza las del mismo lado con ρ > 0,8 (79 descartes);
  - no cubre la subida de correlaciones en un desplome [H];
  - con régimen y correlación por debajo de 0,8, el 3 % abierto es en la práctica una sola apuesta direccional ligada
    a BTC.
- **Monte Carlo** (un año con el ritmo observado):
  - cartera del piloto: P(perder en el año) 39 %, caída p95 del 24 %;
  - ruptura «lab» al 3 %: P(perder) 77 %, caída p95 del 91 %.

### 10.2 Cuenta agresiva [R]

- **Exposición:** nocional de 1,6-2,4 veces el saldo por operación y hasta ≈ 7 veces con 3 abiertas.
- **Ruina** (bootstrap de días de la v5):

  | Riesgo | 90 días | 180 días | 365 días |
  |---|---|---|---|
  | 5 % | 43 % | 84 % | 98,7 % |
  | 2 % | 0,2 % | 12,7 % | 64,8 % |
  | 5 % con R = 0 exacto | 14,8 % | — | 69,4 % |

  Los bloques de 5 días dan lo mismo.
- **Cuenta histórica con cupo y frenos:** quiebra en 2024 (110 días), 2025 (120) y 2026 (189).
- **Liquidación antes del stop:** posible con `maxLeverage` 20 (SOL, XRP) y stop del 2,56-3 %. Pérdida de todo el margen,
  ≈ 1,6-2,4 R. 0 casos en vivo (A1-G-111).
- **Frenos:** 15 % diario, pausa al −50 % y quiebra al < 10 %. Solo impiden entradas y retrasan la quiebra sin evitarla.
- **Peor salto simultáneo:** ≈ 15 % con 3 abiertas, y hasta ≈ 36 % si las tres fueran SOL o XRP liquidadas.
- **Gemela (2 %, ≤ 5×):** la liquidación está a ≥ 11 %; nunca llega antes que el stop.

### 10.3 TMI y carry

- **TMI capa B** (0,5 %, ≤ 10×): 0 casos con la liquidación antes del stop en el peor caso.
- **Carry:** el tamaño y la puerta por oportunidad son prudentes [E]. No ha operado.

---

## 11. Fuentes externas consultadas

Consultadas el 10/12/2026 con WebSearch/WebFetch. Solo cito lo que leí en la página, o lo indico.

| Fuente (URL / autor / fecha) | Qué dice | Aplicación al bot | Límites |
|---|---|---|---|
| Hyperliquid, Funding — hyperliquid.gitbook.io/hyperliquid-docs/trading/funding | Funding cada hora, tope del 0,5 %/h | El escenario de funding extremo (10.1) usa este tope | — |
| Hyperliquid, Fees — …/trading/fees | Nivel 0: perpetuos 0,045 % / 0,015 %; contado 0,070 % / 0,040 % | Coinciden con `config.json` y `carry.logica` | Niveles superiores no aplican a la cuenta |
| Hyperliquid, TP/SL — …/trading/take-profit-and-stop-loss-orders-tp-sl | Disparo por el precio de marca; los TP/SL de mercado tienen un 10 % de tolerancia de deslizamiento | Confirma el supuesto de `riesgo_salto`; un salto mayor puede dejar el stop sin llenar (A1-Q-009) | — |
| Hyperliquid, Liquidations — …/trading/liquidations (G4) | Mantenimiento = la mitad del margen inicial al apalancamiento máximo; fórmula del precio de liquidación; rescate por debajo de 2/3 del mantenimiento; precio de marca | `agresiva.logica.precio_liquidacion` y `_rescate` coinciden | La marca mezcla precios de CEX (A1-G-112) |
| TradingView, Pine v6: Sessions, Repainting y Execution model (G1-G3) | Sesión sin días = todos los días; `request.security(…[1], lookahead_on)` solo da valores confirmados; en histórico, una ejecución por barra al cierre | Respaldan la réplica del TMI y explican por qué «mira dentro de la vela» (A1-G-101) | No documentan el empate de pivotes (G9) |
| Bailey y López de Prado (2014), «The Deflated Sharpe Ratio», JPM 40(5), SSRN 2460551 | DSR corregido por pruebas múltiples y no normalidad | La fórmula de `validacion` es la del artículo; el problema es el N y la varianza (A1-Q-011) | — |
| Bailey, Borwein, López de Prado y Zhu, «The Probability of Backtest Overfitting», SSRN 2326253 | PBO por CSCV | `validacion.pbo` y `estudios_ext.metricas.pbo_cscv` implementan CSCV | Un PBO bajo no implica ventaja |
| Harvey, Liu y Zhu (2016), RFS 29(1) | Con minería de datos, listón de t ≈ 3 | El laboratorio (t ≥ 3,02) está en ese orden; la liga (IC90 i.i.d.), por debajo | — |
| White (2000), Econometrica 68(5); Hansen (2005), JBES | Reality Check y SPA | El laboratorio no los usa; Bonferroni + DSR es una alternativa más conservadora | No lo cuento como defecto |
| Moskowitz, Ooi y Pedersen (2012), JFE 104(2) | Momentum de serie temporal a 1-12 meses | ruptura_4h mantiene ~5 días: otro horizonte, sin la misma evidencia | — |
| Liu, Tsyvinski y Wu (2022), JF 77(2) | Momentum transversal de 1-4 semanas en cripto, poco robusto fuera de las grandes | Apoya la idea de fuerza_4h como larga-corta; el bot la opera como direccional (A1-Q-003) | — |
| He, Manela, Ross y von Wachter, arXiv 2212.06888 | Precio sin arbitraje del perpetuo; diferencial medio del 60-100 %/año | El carry existe, pero no es libre de riesgo | Periodo de alta financiación |
| Begušić y Kostanjčar (2019), arXiv 1904.00890 (G5) | Momentum fuerte en las cripto más líquidas, a días o semanas | No es la ruptura de 15 min de la agresiva | No trata costes |
| Freqtrade, Backtesting «Assumptions» — www.freqtrade.io/en/stable/backtesting/ | Dentro de la vela, stop antes que ROI; stops sin deslizamiento; la simulación intrabar «will always be biased» | El «peor» del laboratorio es la misma convención, con deslizamiento (más prudente) | — |
| NautilusTrader, Bar execution — nautilustrader.io/docs/latest/concepts/backtesting/bar-execution/ | Por defecto, «Open -> High -> Low -> Close»; el orden adaptativo es «a deterministic heuristic, not a reconstruction»; las barras no dicen si el máximo fue antes que el mínimo | Mismo problema que A1-Q-005 y A1-G-101 | — |
| NautilusTrader, Fill models — …/backtesting/fill-models/ | `prob_fill_on_limit` = 1,0 por defecto (llena al tocar); «a touch is not a cross»; el valor por defecto «can be optimistic» | El simulado (MODELO 3) y `SimSalida` son más prudentes | — |
| Jia, Moallemi, Wang y Zeng, «Who Loses and Why?», AFT 2026, SSRN 7270041 (G6) | En Hyperliquid la riqueza pasa de los lentos a los rápidos, también por comisiones | Coherente con el 80 % de comisiones de la agresiva | **Solo por resultado de búsqueda**; no lo uso como prueba |
| Shen, Urquhart y Wang (2022) y literatura de pump-and-dump (arXiv 1811.10109, 2309.06608) (G7, G8) | Momentum intradía en BTC; los canales de señales coordinan subidas | Contexto del «estilo de los canales» | **Solo por resultado de búsqueda** |

**No consultado:**

- **Hummingbot:** `docs.hummingbot.org` redirige a `hummingbot.org`, que la red de la sesión no permite.
- **El artículo de CMU sobre el carry:** solo aparece en el buscador.

---

## 12. Validación experimental: qué se ejecutó

| Experimento | Script → resultado | Etiqueta |
|---|---|---|
| Backtest propio de ruptura_4h y fuerza_4h (poblaciones, ablaciones, walk-forward, rejilla, fases, cartera, Monte Carlo); criterios H1-H5 fijados antes | `1A_prep_datos.py`, `1A_backtest.py` → `1A_backtest_resumen.json` y `1A_bt_*.csv` | [R] |
| Salidas con velas de 15 min (sesgo intrabar) | `1A_salidas_15m.py` → `1A_salidas_15m_{lab,prod}.json` | [R] |
| MAE/MFE de las operaciones en vivo con velas de 1 h de HL | `1A_mae_mfe_vivo.py` → `1A_mae_mfe_vivo.csv` | [R] sobre datos [P] |
| Escenarios de riesgo con el dimensionado del bot | `1A_escenarios_riesgo.py` → `1A_escenarios_riesgo.json` | [R] |
| Caída del laboratorio (A1-Q-001), umbral real del carry (124,1 %/año), potencia del preregistro (n 394 / 0,72 R), IC i.i.d. frente a bloques (A1-Q-014) | Ejecutados en la copia privada (detalle en `informe_1A.md`) | [R] |
| Falso aviso del manifiesto de datos | `1A_manifiesto_falso_positivo.py` → `1A_manifiesto_falso_positivo.txt` | [R] |
| Paridad simulado ↔ laboratorio, repetida | `estudios_ext/paridad.py` en la copia → `1A_paridad_rerun.json` | [R] |
| Implementación independiente del TMI y paridad con el bot (190 monedas) | `1B_tmi_independiente.py`, `1B_comparar_paridad.py` → `1B_paridad_tmi_190.json` | [R] |
| Mutaciones de control de la paridad; empate de pivotes; `ZonaFija` frente a `zoneinfo` | `1B_mutaciones_paridad.py`, `1B_zonafija_vs_zoneinfo.py` → `1B_paridad_mutaciones.json`, `1B_paridad_tmi_empate_estricto.json` | [R] |
| Backtest independiente de la agresiva (costes, salidas, controles, regímenes, bandas de stop, universo de HL, walk-forward, cuenta y Monte Carlo) | `1B_backtest_agresiva.py`, `1B_analisis_backtest_agresiva.py`, `1B_bajar_hl1d.py` → `1B_backtest_agresiva.json` | [R] |
| Control de entrada al azar sin condicionar | `1B_control_incondicional.py` → `1B_control_incondicional.json` | [R] |
| Reconstrucción de las operaciones en vivo de la agresiva (latencia, deslizamiento, MAE/MFE y causas) | `1B_vivo_agresiva.py`, `1B_bajar_hl15.py` → `1B_vivo_agresiva.json` | [R] sobre datos [P] |
| Cifras del TMI capas B y C, estudios A, B y C del proyecto, estudio de régimen y operaciones de la cuenta principal | Leídas de los JSON del bot y del panel | [P] |

---

## 13. Causas raíz

1. **No hay ventaja de fondo** [R].
   - Con datos independientes, ni ruptura_4h, ni fuerza_4h, ni la ruptura de 15 min de la agresiva, ni el TMI tienen
     R > 0 significativo después de costes.
   - En la agresiva, la ventaja bruta (+0,03 R) es la mitad de los costes (≈ 0,065 R), y la dirección no aporta.
   - El resto de causas no oculta una estrategia ganadora: hace que el sistema mida mal estrategias que, en el mejor
     caso, están cerca de 0.
2. **Validar una cosa y operar otra** [R][E]. Afecta a A1-Q-002, 003, 010, 018, A1-G-106 y, en parte, A1-Q-008.
   - Se añaden filtros, límites, universos y umbrales sin llevarlos al laboratorio ni al preregistro: régimen,
     10 mercados, `CRITERIO_NETO`, 3 huecos.
   - La cartera de funding no era el estudio B.
   - La agresiva se prueba en Binance y opera en 9 monedas de Hyperliquid.
3. **Simulación con velas gruesas o con información del cierre**: el «peor» con 4 h (A1-Q-005) y la mecha del TMI
   (A1-G-101).
4. **Unidades estadísticas distintas según el componente**:
   - días y bloques en el laboratorio;
   - operaciones i.i.d. en la liga y la investigación;
   - pares dependientes en los estudios;
   - tres DSR distintos.

   Afecta a A1-Q-011, 014 y 016.
5. **Decisiones con muestras pequeñas o mirando todo el periodo**:
   - las reglas v3, v4 y v5 de la agresiva (A1-G-109);
   - el filtro de régimen (A1-Q-016);
   - el archivado de `retroceso_15m` con n = 24.
6. **Cambios de gobierno sin actualizar a quien los consume**: el laboratorio roto al retirar `Memoria.valorar`
   (A1-Q-001), la vía «cerebro_exploracion» tras ADR-001 (A1-Q-012), la ampliación sin separar (A1-Q-007) y la
   transición del 03/12 sin plan (A1-Q-008).
7. **Muestras inalcanzables**: puertas y preregistros bien diseñados, pero con fuerza a ~9,5 operaciones al año y el
   carry a 0 no llegan a ninguna conclusión en un plazo útil (A1-Q-003, 010, 013).
8. **Tamaño frente a varianza en la agresiva**: un 5 % por operación con ≈ 6 operaciones al día da una volatilidad
   diaria del saldo de ≈ 15 %. Con R = 0 ya es ruina en un año (A1-G-113). Es el objeto del experimento, y los datos
   responden que el estilo no es viable.

---

## 14. Hallazgos del auditor 1

34 hallazgos en `auditor1/hallazgos_A1.jsonl`, con el formato de `FORMATO_HALLAZGO.md` y estos campos añadidos:

- `parte` (1A o 1B);
- `relacionados`;
- `fusiona`: vacío en todos, porque entre 1A y 1B no hay duplicados. Los temas comunes (intrabar, ventaja, riesgo de
  salto, selección de reglas y paridad) se enlazan en `relacionados`.

Verificación: R = reproducido, E = análisis estático, P = evidencia parcial, H = hipótesis. Orden: severidad e id.

| Id | Sev. | Verif. | Confianza | Urgencia | Título | Relacionados |
|---|---|---|---|---|---|---|
| A1-Q-001 | P1 | R | alta | inmediata | El laboratorio semanal se cae desde el 30/11: con_aprendizaje llama a Memoria.valorar, que P01-T08 retiró | A1-Q-002 |
| A1-Q-002 | P1 | R | alta | antes_de_real | El laboratorio valida una población de operaciones distinta de la que se opera: no simula los filtros de producción ni los 3 huecos de cartera | A1-G-106, A1-Q-001, A1-Q-013, A1-Q-016 |
| A1-G-101 | P2 | P | alta | cuando_se_pueda | El TMI (Pine y capa A) decide al cierre de la vela si la mecha llegó antes que la rotura: la mitad de las ejecuciones reales serían operaciones que el indicador no registra | A1-Q-005 |
| A1-G-105 | P2 | R | alta | antes_de_real | Agresiva v5: la señal ruptura_15m (largos, stop ≥ 2 %) no tiene ventaja neta de costes; negativa en 2025 y 2026 | A1-G-107, A1-G-113, A1-Q-006 |
| A1-Q-003 | P2 | R | alta | proxima_fase | fuerza_4h tal como se opera no puede acumular evidencia: ~9,5 operaciones al año y el régimen de BTC la convierte en direccional | A1-Q-004, A1-Q-006 |
| A1-Q-004 | P2 | R | alta | proxima_fase | El resultado de fuerza_4h depende de la fase arbitraria del rebalanceo (anclada al epoch): R medio entre −0,12 y +0,26 según la vela | A1-Q-003 |
| A1-Q-005 | P2 | R | media | proxima_fase | El supuesto intrabar «peor» con velas de 4 h penaliza ~0,075 R por operación las salidas con sin pérdidas y cobro parcial; el estudio de salidas del laboratorio exagera la ventaja de «solo stop + tiempo» | A1-G-101, A1-Q-019 |
| A1-Q-006 | P2 | R | alta | antes_de_real | Ni ruptura_4h ni fuerza_4h tienen ventaja demostrada en un backtest independiente de 3,9 años; la cartera del piloto rinde un 1,5 % anual con un 25 % de caída | A1-G-105, A1-Q-003 |
| A1-Q-010 | P2 | R | alta | proxima_fase | El carry en vivo no prueba el carry validado: exige un funding de ≥ 124 %/año (no del 20 %) y cierra a los 14 días; el +12,7 %/año del laboratorio está anualizado sobre los días invertidos | A1-Q-018 |
| A1-G-102 | P3 | R | alta | cuando_se_pueda | Capa B del TMI: la comprobación de liquidación (0,8/apal) ignora el margen de mantenimiento y no se simula la liquidación; hoy sin efecto | — |
| A1-G-103 | P3 | E | alta | cuando_se_pueda | tmi_historia: caida_max_pct de la capa B (182,8 %) se calcula sobre la curva acumulada con reinicios tras quiebra | — |
| A1-G-104 | P3 | E | alta | cuando_se_pueda | Analista del TMI: rr_objetivo se mide desde el cierre y con el techo siguiente, no desde la entrada/1R como el Pine; parte de las 'divergencias' son un artefacto | — |
| A1-G-106 | P3 | R | alta | cuando_se_pueda | Agresiva: los backtests miden un universo distinto del que se opera (20-25 monedas por volumen de Binance frente a 9 de Hyperliquid); en el universo real la v5 es peor (−0,055 R) y no tiene ni ventaja bruta | A1-Q-002 |
| A1-G-107 | P3 | R | alta | cuando_se_pueda | Agresiva: los controles no miden la señal: la gemela solo separa el tamaño y las piernas de referencia solo los filtros; falta control de dirección y de entrada al azar (mis controles: el lado contrario rinde igual que la señal) | A1-G-105 |
| A1-G-109 | P3 | R | alta | cuando_se_pueda | Reglas v3/v4/v5 elegidas mirando todo el periodo y con muestras en vivo pequeñas (retroceso n = 24): sesgo de selección; el método de filtrar no mejora fuera de muestra | A1-Q-016 |
| A1-G-110 | P3 | P | alta | cuando_se_pueda | Stop: el filtro 'stop ≥ 2 %' y el techo del 3 % se contradicen; en vivo 30 de 42 operaciones v5 llevan el stop recortado a 3 % (dentro de 1,5 ATR) | A1-G-111 |
| A1-G-111 | P3 | R | alta | cuando_se_pueda | Agresiva: el apalancamiento no se comprueba contra el stop; con maxLeverage 20 (SOL, XRP) la liquidación (≈ 2,56 %) llega antes que un stop de 2,56-3 % | A1-G-110, A1-Q-009 |
| A1-G-112 | P3 | H | alta | cuando_se_pueda | vela_disparo toma el extremo MENOS adverso entre Hyperliquid y Binance: con diferencia de base persistente, los stops de un lado se disparan de menos (hipótesis) | — |
| A1-G-113 | P3 | R | alta | antes_de_real | Riesgo del 5 % por operación con R ≤ 0: quiebra casi segura en meses (Monte Carlo 43 % a 90 días y 98,7 % a 365 días); incluso con R = 0 exacto, 69 % a 365 días | A1-G-105, A1-Q-009 |
| A1-G-114 | P3 | R | alta | cuando_se_pueda | TMI: la paridad con TradingView no está demostrada; la réplica en Python sí coincide con una implementación independiente (10 267 de 10 267 operaciones) | A1-Q-019 |
| A1-G-115 | P3 | E | alta | cuando_se_pueda | TMI en vivo con historia corta: niveles de 15 min/1 h solo desde ~50 días y escalera semanal hecha con diarias de Hyperliquid; el vivo no reproduce el backtest | — |
| A1-Q-007 | P3 | P | alta | proxima_fase | Deslizamiento de entrada y nota de proceso contaminados por la ampliación: la media de entrada mezcla la compra original con la piramidación | A1-Q-019 |
| A1-Q-008 | P3 | P | alta | proxima_fase | Posiciones abiertas por una vía ya archivada (cartera de funding) ocupan los 3 huecos del experimento: 13 señales de ruptura_4h descartadas en 36 h | — |
| A1-Q-009 | P3 | R | alta | antes_de_real | La cuenta simulada 'confirmatoria' no replica dos frenos del real (pérdida diaria 3 % y tope de 46 $) y el control de desplome deja sin cubrir los saltos más allá del 10 % del stop | A1-G-111, A1-G-113 |
| A1-Q-011 | P3 | E | alta | cuando_se_pueda | Deflated Sharpe incoherente: el laboratorio usa N = 1 098 variantes con la varianza de una rejilla de 16-24, y la liga N = 27 familias; un PBO de 0 no implica ventaja | A1-Q-014 |
| A1-Q-012 | P3 | P | alta | proxima_fase | La vía de cada operación se etiqueta 'cerebro_exploracion' aunque desde el 30/11 el cerebro solo mide: el desglose 'Por vía' del panel atribuye mal las operaciones | — |
| A1-Q-013 | P3 | E | alta | cuando_se_pueda | El preregistro formal de ruptura_4h_regimen describe una salida que no es la del módulo y solo tiene potencia para ventajas ≥ 0,73 R; además no avanza mientras el laboratorio esté caído | A1-Q-002 |
| A1-Q-014 | P3 | R | alta | cuando_se_pueda | Las puertas de la liga usan un IC bootstrap i.i.d. por operación: con operaciones agrupadas (mismo día y mismo lado) el intervalo es demasiado estrecho y la puerta, más permisiva que el laboratorio | A1-Q-011 |
| A1-Q-015 | P3 | E | alta | cuando_se_pueda | El laboratorio elige las ballenas candidatas con la tabla de líderes de hoy (PnL del mes > 0 y PnL histórico ≥ 500 k$) y mide su pasado: sesgo de supervivencia y de selección por resultado | — |
| A1-Q-016 | P3 | P | alta | cuando_se_pueda | El filtro de régimen de BTC se activó en producción el 13/11 con un estudio cuya prueba de signos trata como independientes 20 pares que comparten datos, periodo y efecto de mercado (p = 0,000 sobrestima la evidencia), y sin el examen que el propio estudio exigía | A1-G-109, A1-Q-002 |
| A1-Q-017 | P3 | R | alta | cuando_se_pueda | manifiesto_datos marca «HISTORIA CAMBIADA» sin que cambie ningún dato: con la ventana móvil del laboratorio el primer mes parcial y el último mes del manifiesto anterior cambian de hash cada semana o cada cambio de mes | — |
| A1-Q-018 | P3 | P | media | cuando_se_pueda | El único estudio aparte que superó sus criterios (B, factor de funding: Sharpe neto 1,21, t 2,91, holdout +) no se llevó a la práctica: lo que se operó (cartera_funding) es otra regla, no validada, que perdió | A1-Q-010 |
| A1-Q-019 | P3 | R | media | proxima_fase | La paridad simulado ↔ laboratorio se mide a mano (último informe 13/11, 27 ops). Repetida: media aceptable (+0,008 R, IC95 −0,053..+0,069), pero los stops en vivo pierden 0,075 R más que en la reproducción y la «misma causa» se infravalora (59,5 % por comparar textos; 35/37 al normalizar) | A1-G-114, A1-Q-005, A1-Q-007 |
| A1-Q-020 | P3 | E | alta | cuando_se_pueda | Desajustes menores en investigación y documentación del método: docstring «costes ×1,5» frente a costes ×2 en el código; la ronda marca cada noche el holdout de investigación como visto aunque no haya ideas; las ideas del analista se borran antes de descartarse por la congelación; la ficha del laboratorio dice «holdout de un solo uso» aunque se consulta cada semana | — |

**Prioridad sugerida:**

1. Arreglar el laboratorio (A1-Q-001). Hasta entonces no hay veredictos ni avanza el preregistro.
2. Llevar los filtros y límites de producción al laboratorio, o validar la población que se opera (A1-Q-002).
3. Corregir el sesgo intrabar con velas de 15 min o de 1 h (A1-Q-005) antes de decidir sobre las salidas.
4. Antes de cualquier paso a real: A1-Q-006, A1-Q-009, A1-G-105 y A1-G-113.

---

## 15. Lo NO verificado y las limitaciones de acceso

**Limitaciones de acceso:**

- Sin acceso al PC de producción. No he visto `.env`, `liga_estado.json`, `agresiva_config.json`, `bot.log` ni los
  `papel*.json` actuales. Lo posterior al 29/11 solo se ve por la API del panel (GET).
- Binance devolvía «restricted location» desde la nube. Los backtests usan las cachés de velas de Binance del
  repositorio y del inventario, y velas públicas de Hyperliquid.
- `hummingbot.org` no está permitido en la red de la sesión.
- No hay export de TradingView: la paridad del TMI con TradingView no se puede medir desde aquí.
- No hay cuenta real ni testnet con claves, a propósito.

**No verificado:**

- **Liga en vivo:** métricas sin verificar, porque `liga_estado.json` no está en el repositorio y no hay un GET
  equivalente probado.
- **Sombras de ruptura_4h desde el 03/12 con R modelado** (criterio S1): no accesibles. Los 13 descartes por máximo de
  posiciones y los 182 «sin hueco» de la agresiva no se han simulado.
- **Ventaja de las ballenas:** sin backtest propio y sin latencia medida.
- **Estudios A, B y C del proyecto** y estudio de régimen: leo los resultados guardados del 13/11; no los he vuelto a
  ejecutar.
- **Scripts del estudio 2021-2026 de la agresiva:** no re-ejecutados (no hay caché en el clon); comparo con sus cifras
  publicadas.
- **`vela_disparo` y la base entre Hyperliquid y Binance:** no medidas (A1-G-112 es una hipótesis).
- **Recuperación de huecos de la agresiva tras un parón de más de 3,5 días:** solo por lectura.
- **Simulador en vivo** (`papel.py`, `gestor.py`), procesos y escritura de estado de `agresiva/motor.py`, y pruebas
  (`tests/test_tmi.py` y las de la agresiva): son de la parte 2 o quedan fuera de mis filas. Uso el ledger tal cual.
- **Paridad repetida:** cubre el ledger del repositorio hasta el 26/11, no las operaciones posteriores.
- **Precios de los backtests:** son de Binance. Las cifras absolutas son aproximadas; las comparaciones entre
  variantes sobre la misma base son más fiables que el nivel.
- **Mis parámetros no son fuera de muestra:** el laboratorio eligió los vigentes con una historia que incluye mi
  periodo. Solo los walk-forward son fuera de muestra dentro de mi muestra.

**Cobertura** (`auditor1/cobertura_A1.tsv`, 54 filas):

- **Parte 1A:** todos sus archivos línea a línea al 100 %, incluidos `investigacion.py`, `manifiesto_datos.py` y
  `estudios_ext/*`.
- **Parte 1B:** `agresiva/` y `agresiva/tmi/` al 100 %, salvo `agresiva/motor.py`, ≈ 70 % (la parte cuantitativa entera;
  la de procesos es de la parte 2B).
- **Pine:** las 1 444 líneas.
- **No revisados:** `tests/test_tmi.py` y las pruebas de la agresiva (0 %).

---

## 16. Archivos

- Este informe: `auditoria_integral_2026-12/01_AUDITORIA_TRADING_CUANTITATIVO.md`.
- Hallazgos unidos: `auditor1/hallazgos_A1.jsonl` (34). Por partes: `hallazgos_1A.jsonl` (20) y `hallazgos_1B.jsonl` (14).
- Cobertura unida: `auditor1/cobertura_A1.tsv`. Por partes: `cobertura_1A.tsv` y `cobertura_1B.tsv`.
- Informes parciales con todo el detalle: `auditor1/informe_1A.md` y `auditor1/informe_1B.md`.
- Scripts: `auditor1/scripts/1A_*` y `1B_*`. Resultados: `auditor1/resultados/1A_*` y `1B_*`.
