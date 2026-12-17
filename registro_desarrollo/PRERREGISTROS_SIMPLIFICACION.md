# Prerregistros de la simplificación (aprobados el 17/12/2026, registrados en la fase 2)

> **Aprobados por Roberto el 17/12/2026** («Apruebo los prerregistros y 8 % para las dos»), junto con los dos momentos
> de juicio y los umbrales del cortacircuitos. **Registrados** en `preregistro.PRERREGISTROS_VIVOS` con fecha
> **18/12/2026 00:00 UTC** (claves `ruptura_4h_v2`, `momentum_4h_v3`, `agresiva_v7` y `tmi_original`): solo cuentan
> las operaciones abiertas desde entonces; la agresiva, además, desde su paso a la v7. El texto de abajo es el
> aprobado y no se edita: un cambio sería otra hipótesis.

Son las cuatro estrategias que operarán en las tres cuentas según el plan (`PLAN_SIMPLIFICACION.md`). Cuando se
escribió este borrador, **ninguno estaba registrado.** Cuando Roberto apruebe cada definición y sus umbrales, la fase 2 los copia a `preregistro.HIPOTESIS` (las
dos de la principal) o a un registro equivalente de la agresiva y del TMI, con la fecha del registro. Desde esa fecha
solo cuentan las operaciones nuevas, y cualquier cambio en la definición crea una hipótesis nueva: la anterior queda
«invalidada», no se retoca.

Lo que es común a las cuatro:

- **Cuenta:** simulada, como hoy. Nada de esto acerca el real.
- **Unidad:** R por operación (resultado ÷ riesgo planificado), con comisiones, funding y deslizamiento del simulado
  (`papel.py`, modelo 7, o la cuenta propia de la agresiva y del TMI).
- **Juicio:** una sola vez, cuando se llega a la muestra fijada. Hasta entonces, «acumulando».
- **Veredicto «funciona»**, si se cumplen las tres:
  1. R medio > 0, con el límite inferior del IC al 90 % por días por encima de 0;
  2. sigue > 0 con los costes al doble;
  3. mejor que su referencia (abajo).
- **Cortacircuitos**, la única parada antes de tiempo: con ≥ 30 operaciones cerradas, si el R medio cae por debajo
  del límite inferior que se fija abajo, se para esa estrategia y se avisa. No se retoca en caliente.

## Aviso sobre el tamaño de la muestra (cambia el §6 del plan)

El plan decía «50 operaciones o 6 meses». Con lo que dispersa el R de estas estrategias (desviación de 1,2 a 1,6 R por
operación), **50 operaciones solo pueden confirmar una ventaja de unos +0,45 R o más**
(`preregistro.ventaja_minima_detectable`, α 5 %, potencia 80 %). Para la ruptura simple, que en la fase 0 da del orden
de +0,17 R, harían falta unas 300 operaciones: a unas 7 al mes, más de 3 años.

Por eso se proponen **dos momentos**:

- **Revisión a las 50 operaciones o 6 meses:** ¿va en la dirección esperada, o ha saltado el cortacircuitos? Sirve
  para seguir o parar, no para dar la estrategia por buena.
- **Veredicto a la muestra de potencia**, la que puede detectar la ventaja esperada. Antes de eso, un resultado
  positivo se lee como «prometedor», nunca como «funciona».

## 1. ruptura_4h v2 (cuenta principal)

| Campo | Definición |
|---|---|
| Regla de entrada | La de hoy (`senales.MODULOS["ruptura"]`) con parámetros fijos `n` 20, `ema` 100, `vol_min` 1,1, `sl_atr` 2,5 (los finales del laboratorio, los mismos del borrador F6-02). Solo a favor del régimen de BTC (cierre de 4 h frente a su media exponencial de 200) |
| Stop | 2,5 ATR. Si queda por encima del **8 %** del precio (decisión 5) o por debajo de `sl_min_pct`, no se entra |
| Salida | **Solo stop o tiempo máximo: 30 velas de 4 h (5 días).** Sin cobro parcial, sin stop a la entrada, sin stop que persigue al precio y sin objetivo |
| Mercados y cartera | Las 10 del piloto; 1 % de riesgo; 3 posiciones compartidas con momentum; 3 % de riesgo abierto; una por moneda |
| Filtros que ya no se aplican | Funding en contra, volatilidad extrema, avance desde la señal, enfriamiento, cerebro, memoria, ballenas y liga |
| Referencia | El mercado en el mismo lado en las mismas fechas (`validacion.exceso_mercado`) |
| Esperable (fase 0) | ~7 operaciones al mes; +0,165 R fuera de muestra (IC90 −0,01 a +0,35) y +0,33 R en el holdout |
| Cortacircuitos | R medio < **−0,01 R** con ≥ 30 operaciones (el límite inferior de la fase 0) |
| Muestra de veredicto | **300 operaciones** (potencia para +0,17 R con desviación 1,3 R) |

## 2. momentum_4h v3 (cuenta principal, a prueba)

| Campo | Definición |
|---|---|
| Regla de entrada | La v2 de hoy (`senales.MODULOS["momentum"]`) con los parámetros finales del laboratorio: `lookback` 180, `rebalanceo` 42, `umbral_atr` 6, `eficiencia_min` 0,1, `sl_atr` 3. Solo a favor del régimen de BTC |
| Stop | 3 ATR. Si queda por encima del **8 %**, no se entra |
| Salida | La de la v2: sin objetivo, a sin pérdidas a 1,5 R y desde ahí stop que persigue a 1,5 R; cierre antes del siguiente rebalanceo. En la fase 0 esta salida rinde algo más que la simple en momentum (+0,07 R frente a +0,04 R), así que se mantiene |
| Mercados y cartera | Las 10 del piloto; **0,5 %** de riesgo; huecos compartidos con ruptura |
| Referencia | El mercado en el mismo lado en las mismas fechas |
| Esperable (fase 0) | ~4–5 operaciones al mes; **+0,07 R fuera de muestra con un IC90 de −0,15 a +0,31**, y +0,42 R en el holdout. Fuera de muestra, empate |
| Cortacircuitos | R medio < **−0,15 R** con ≥ 30 operaciones |
| Muestra de veredicto | **300 operaciones** (a este ritmo, unos 5 años). Mientras tanto, solo la revisión de las 50 |

## 3. ruptura_15m v7 (cuenta agresiva)

| Campo | Definición |
|---|---|
| Regla | `ruptura_15m` como hoy, **en los dos lados**, con `stop_min_operar_pct` 2 %. Fuera `excluir_regla_lado` y las reglas archivadas (retroceso_15m y giro_15m no operan) |
| Stop y objetivos | Como hoy: stop de 1,5 ATR entre 0,8 % y 3 % (con el mínimo del 2 %, de hecho entre 2 % y 3 %); objetivos a 0,5/1/1,5/2/3 R con 20 % cada uno, stop a la entrada tras el primero; cierre a 48 h |
| Cuenta | Riesgo del 5 % hasta el stop; apalancamiento recortado para que la liquidación quede ≥ 10 % más lejos que el stop; 3 abiertas como máximo; frenos de la cuenta sin cambios |
| Referencia | La regla base sin filtros (las referencias `REF-` que ya mide la v6) y la gemela |
| Esperable (sombra del 03/12 al 17/12) | 149 señales con stop ≥ 2 % a +0,063 R (t por días 0,55, 10 días): cortos +0,137 R (108) y largos −0,132 R (41). **Llegan a golpes:** 114 de las 149 fueron del 03 al 05/12; del 10 al 17/12, solo 4. Con 3 huecos abrirá bastantes menos |
| Cortacircuitos | Los frenos de la cuenta (pausa al 50 %, freno diario del 15 %, quiebra al 10 %) y R medio < **−0,15 R** con ≥ 30 operaciones |
| Muestra de veredicto | **200 operaciones** (potencia para +0,17 R con desviación 1 R), con al menos 30 días distintos |

## 4. TMI ORIGINAL (cuenta TMI)

| Campo | Definición |
|---|---|
| Regla | The Mathematical Indicator, preset ORIGINAL literal (`agresiva/tmi/preset.py`, Pine del commit `8a53719`), sin tocar |
| Cuenta | `papel_tmi.json`, riesgo 0,5 %, como mucho 10×, costes y límites de la agresiva |
| Cambio de estructura (fase 2) | Bucle propio, independiente de la agresiva. Es un cambio de cómo se ejecuta, no de la regla: la hipótesis no cambia |
| Referencia | No operar (R = 0) |
| Esperable | El backtest de 2023–2026 da −0,13 R (t −5,1, 1 546 operaciones). En vivo, 5 operaciones a +0,40 R. **Lo esperable es que pierda** |
| Cortacircuitos | Los frenos de su cuenta. Con historia negativa, un R medio por debajo de −0,13 R con ≥ 30 operaciones confirmaría el backtest |
| Muestra de veredicto | **150 operaciones** (potencia para ±0,2 R con desviación 1 R) |

## Qué tiene que aprobar Roberto

1. Las cuatro definiciones de arriba.
2. Los dos momentos de juicio (revisión a las 50 / 6 meses y veredicto a la muestra de potencia) en lugar del «50 o 6
   meses» del plan.
3. Los umbrales del cortacircuitos.
