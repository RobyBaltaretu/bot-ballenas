# Plan de simplificación del bot (17/12/2026)

Pedido por Roberto el 17/12/2026: quitar complejidad para que el bot opere bien y con seguridad, **sin eliminar ni
archivar la cuenta agresiva ni The Mathematical Indicator (TMI)**. Las tres cuentas, principal, agresiva y TMI,
operan **a la vez**, cada una en su cuenta simulada separada y con sus reglas. Además se evalúan **todas** las
estrategias para decidir cuáles se quedan.

Este documento es una propuesta. **No se ha cambiado nada del bot.** Cada fase empieza solo con el visto bueno de
Roberto.

Datos usados, todos leídos en solo lectura el 17/12/2026:
- el laboratorio del 14/12 (`estrategia_elegida.json`, run `lab-20261214T155723Z`);
- el registro contable (`registro/ledger.jsonl`, 2 990 decisiones desde el 19/11);
- el probador en vivo (`panel_datos.probador`, desde el 23/10);
- la liga (`liga_estado.json`);
- la agresiva (`registro/agresiva.jsonl`, `agresiva_historia.json`, `audit/agresiva/ESTUDIO_2021_2026.md`);
- el TMI (`tmi_estado.json`, `registro/tmi.jsonl`, `tmi_historia.json`);
- el carry (`carry_estado.json` y el laboratorio).

---

## 1. Diagnóstico en cinco cifras

| Medida | Valor |
|---|---|
| Código | ≈ 72 000 líneas: 33 000 en la raíz (72 .py), 5 000 la agresiva y el TMI, 1 500 el carry, 6 700 el panel, 25 000 las pruebas (1 349) |
| Configuración | 401 ajustes en 43 bloques |
| Decisiones aprobadas | 21 de 2 990 desde el 19/11 (**0,7 %**) |
| Por qué se rechazan | El 85 % de las señales vienen de estrategias que **por diseño no pueden operar** (apagadas, archivadas, en sombra o solo de observación) |
| Jueces de una estrategia | 4 que se solapan (laboratorio, prerregistro, liga con 18 condiciones y `promocion.py`), y `config.json` puede saltárselos |

**La complejidad resta resultado; no es solo un problema de mantenimiento.** En el laboratorio, fuera de muestra y con
las mismas entradas comparadas una a una:

- **ruptura_4h:** la salida actual da **+0,027 R** por operación y salir solo por stop o por tiempo da **+0,155 R**.
  - Diferencia: −0,13 R, con un IC90 entre −0,16 y −0,08.
  - La salida actual combina cobro parcial, stop a la entrada, stop que persigue al precio y objetivo final.
  - El resultado se repite en los laboratorios del 29/11 y del 14/12.
- **retroceso_4h:** −0,02 R con la salida actual frente a +0,14 R con la simple.
- **Stops de ruptura_4h:** los de 0–6 % dan +0,10 a +0,17 R; los de más del 10 % salen negativos. Subir el máximo al
  25 % solo añadió el tramo peor.
- **Agresiva:** 4 versiones en 2 semanas (de la v3 a la v6). La versión actual con filtros hace −0,13 R en sombra
  (n = 41), por debajo de su propia regla base sin filtros (−0,075 R, n = 646).
- **Carry:** la puerta que se añadió por prudencia (neto adverso a 72 h, equivalente a 124 %/año) lo deja en
  ~3 entradas al año. La regla del 20 %/año, la que validó el laboratorio, daba 27 %/año fuera de muestra y 15 % en
  el holdout.

**Lo que no se promete:** simplificar no crea ventaja. Ninguna estrategia de 4 h supera el laboratorio del 14/12.
Las mejoras de arriba salen de estudios hechos sobre los mismos datos, así que se **prerregistran antes de arrancar** y
se juzgan con datos nuevos.

---

## 2. Principios del bot simple

1. **Tres cuentas simuladas a la vez, separadas, cada una con sus reglas:** principal, agresiva y TMI. Ninguna puede
   bloquear a otra ni comparte capital, huecos ni frenos.
2. **Pocas estrategias en cada cuenta**, con reglas mecánicas cortas y salidas simples.
3. **Un solo juez por estrategia:** versión congelada, prerregistrada antes de arrancar y juzgada una vez con una
   muestra fijada. Nada de liga, puertas de 18 condiciones ni versiones que se reinician con cada commit.
4. **Pocas salvaguardas de mercado y todas las técnicas.** Se quitan los muros que solo frenan; se quedan los que
   protegen el dinero y la contabilidad (stop verificado, conciliación, datos frescos, frenos de pérdida, cerrojo del
   real).
5. **Congelación del código material durante 3 meses** desde el arranque: solo arreglos de fallos claros. Todo
   cambio en una estrategia crea una versión nueva y se anota.
6. **Nada se borra de golpe.** Primero se apaga con la configuración; después de 4 semanas estables se mueve a una rama
   de archivo.
7. **Real:** como hoy. Bloqueado por `cerrojo_real` y solo con `promocion.py` y la aprobación expresa de Roberto. Este
   plan no lo toca.

---

## 3. Evaluación de todas las estrategias

Criterios, iguales para todas:
- **H**, historia: laboratorio fuera de muestra y holdout; para las de 15 min, el estudio 2021–2026 y el backtest del
  TMI.
- **V**, en vivo: operadas y exploración, con ejecución simulada.
- **S**, sombra: modelada.
- **Coherencia:** ¿H y V dicen lo mismo?
- **Coste:** qué código o datos aparte necesita.
- **Frecuencia:** ¿genera evidencia en meses o en años?

Veredictos posibles:
- **OPERA:** abre en su cuenta simulada, con la versión congelada y prerregistrada.
- **SOMBRA BARATA:** se sigue sin dinero solo si no exige código ni datos aparte.
- **FUERA:** se apaga y, tras la fase 4, su código se archiva.

### 3.1 Cuenta principal (velas de 4 h y 1 h)

| Estrategia | Historia (lab 14/12, OOS) | En vivo y sombra (desde 23/10) | Veredicto | Por qué |
|---|---|---|---|---|
| **ruptura_4h** | +0,019 R (t 0,66, n 1 479), holdout +0,057. **Con salida simple: +0,155 R.** Stops ≤ 6 %: +0,10 a +0,17 R | Operadas 14 a +0,33 R, exploración 8 a +0,09 R, sombra 58 a +0,01 R | **OPERA, versión simple** | La única con señal coherente en las dos fuentes y un estudio robusto de su salida. Nueva versión: salida solo por stop o tiempo, stop ≤ 8 %, régimen de BTC dentro de la regla |
| **momentum_4h** | −0,035 R (t −0,93, n 947), pero **holdout +0,295 R** | **Operadas 5 a +0,99 R, exploración 49 a +1,11 R, sombra 100 a +0,72 R** | **OPERA a prueba, prerregistrada** | La mayor evidencia en vivo de todo el bot, con ejecución simulada. Contradice la historia larga: es una estrategia de tendencia que funciona cuando hay tendencia. Hoy está archivada; reabrirla exige editar `estados_estrategia.ARCHIVADAS` con una hipótesis nueva. Riesgo reducido (0,5 %) hasta juzgarla |
| fuerza_4h | +0,015 R (t 0,11, n 218), holdout +0,071 | Operadas 1, exploración 2, sombra 5 (todas positivas, muestra ínfima) | **FUERA** (pasa a sombra barata) | Sin ventaja en la historia, ~9,5 operaciones al año y un rebalanceo cada 14 días que lo hace frágil (perdió el del 03/12 por horas). Necesita las fases escalonadas y su propia lógica de cartera |
| ruptura_4h_regimen (prerregistro) | — | 1 operación | **Se integra** | Queda dentro de la nueva ruptura_4h simple (el régimen pasa a formar parte de la regla). Se cierra su prerregistro con una nota |
| retroceso_4h | −0,054 R (t −1,1), holdout −0,184 | Operadas 3 a −1,02 R | **FUERA** | Negativa en todas las fuentes. Con salida simple daría +0,14 R, pero es un hallazgo a posteriori: queda solo como idea para un prerregistro futuro |
| reversion_4h | −0,042 R, holdout −0,312 | Exploración 4 a −0,86 R, sombra 8 a −0,88 R | **FUERA** | Negativa en todas |
| funding_4h | −0,242 R (t −2,43) | Sombra 10 a −0,41 R | **FUERA** | Negativa |
| ruptura_1h | — | Operadas 7 a −0,67 R, exploración 41 a −0,47 R, sombra 327 a −0,01 R | **FUERA** | Negativa en vivo |
| retroceso_1h, reversion_1h, fuerza_1h | — | Cerca de 0 o negativas | **FUERA** | Ya archivadas, sin señal |
| funding_1h | Lab antiguo −0,11 R | Sombra 167 a +0,03 R, liga 25 a +0,10 R (IC −0,21 a +0,42) | **FUERA** | Un empate no justifica mantenerla |
| ballenas_1h, ballenas_aperturas_1h | −0,045 R (t −0,83) | Sombra 226 a +0,09 R; aperturas 11 a +0,88 R | **FUERA** | Necesitan websocket, 20 cuentas seguidas y su tabla: mucho coste para un empate |
| liquidaciones_1h | −0,274 R (t −2,97) | Sombra 144 a +0,01 R | **FUERA** | Ya retirada (CP-E09) |
| cartera_funding | Estudio V02: −0,036 R por pata | Operadas 5 a +0,02 R | **FUERA** | Ya archivada. Sus posiciones ocuparon los 3 huecos del 03 al 07/12 |
| Selectores: cerebro, memoria, exploración amplia | El cerebro gana solo con volatilidad alta | Exploración 136 a +0,28 R (IC −0,22 a +0,73) | **FUERA** | No deciden nada (ADR-001) y cuestan un modelo, rasgos externos y laboratorio. La exploración «gana» porque operaba momentum (arriba) |

### 3.2 Cuenta agresiva (15 min)

| Regla | Historia | En vivo y sombra | Veredicto | Por qué |
|---|---|---|---|---|
| **ruptura_15m** (base) | Estudio 2021–2026: sin ventaja antes de costes en ningún año. Historia de 120 días: −0,047 R | Sombra 646 a −0,075 R (t −2,2). Cortos en vivo v2: 18 a +0,149 R. **Cortos en sombra con stop ≥ 2 %: 108 a +0,137 R (t 1,7, acierto 76 %)**. Largos v5: 43 a +0,001 R | **OPERA, v7 prerregistrada** | Para que la cuenta opere: ruptura_15m **en los dos lados con stop ≥ 2 %**, sin el resto de filtros de la v4/v5. Lo positivo de los cortos sale de mirar los datos a posteriori: se prerregistra y se juzga con datos nuevos |
| retroceso_15m | Pierde en las dos mitades | 29 cierres, cortos −0,03 a −0,09 R y largos −0,47 R | **FUERA** (ya archivada) | Negativa |
| giro_15m | Fuera desde la v4 | 15 cierres a +0,09 a +0,16 R | **FUERA** | Muestra mínima; la historia no la sostiene |
| Gemela | — | — | **Se queda como medida** | No opera aparte; dice cuánto suma o resta el apalancamiento |
| Referencias y controles (v6) | — | — | **Se quedan** | Son el juez de la agresiva (regla base sin filtros) |

Se mantienen las reglas de cuenta: riesgo del 5 % hasta el stop, apalancamiento recortado para que la liquidación
quede ≥ 10 % más lejos que el stop, máximo de 3 abiertas, frenos (pausa al 50 %, freno diario del 15 %, quiebra al
10 %) y universo por volumen.

### 3.3 Cuenta TMI (The Mathematical Indicator, 15 min)

| Historia | En vivo (desde el 09/12) | Veredicto | Por qué |
|---|---|---|---|
| Backtest 2023–2026 con el preset ORIGINAL: A −0,13 R (t −5,1, n 1 546); B −0,49 R con 2 quiebras. Paridad con TradingView **no demostrada** | 5 operaciones a +0,40 R (acierto 80 %, t 0,83); 79 descartadas | **OPERA tal cual** | Pedido por Roberto. Preset ORIGINAL sin tocar, riesgo 0,5 % y como mucho 10×, cuenta propia (`papel_tmi.json`). Se juzga con su muestra. Su historia es claramente negativa: la expectativa razonable es que pierda |

**Cambio de estructura:** hoy el TMI corre **dentro** del proceso de la agresiva (`agresiva/motor.py` lo llama al final
de cada pasada). Para que sean tres cuentas de verdad independientes, un fallo o una pausa de la agresiva no debe parar
el TMI. Hoy `_tmi_parado` se dispara si la agresiva está apagada. Fase 2: el TMI pasa a su propio bucle (un hilo o un
proceso con su vigilante), con su estado y sus frenos.

### 3.4 Carry de funding (cuenta propia, dentro del bot)

| Historia | En vivo | Veredicto propuesto | Por qué |
|---|---|---|---|
| Regla del 20 %/año: 27 %/año fuera de muestra y 15 % en el holdout. Regla operada (neto 124 %/año): 9 ciclos en 3 años | **0 operaciones desde el 19/11.** Funding de hoy: 7–11 %/año | **Decide Roberto** (§9): **a)** pausarlo sin borrar nada, o **b)** cuarta cuenta con la regla del 20 % y salida a 14 días | No entra en las tres cuentas que pidió Roberto. Con su puerta actual no producirá datos en años |

### 3.5 Resumen

- **Operan:**
  - **principal:** ruptura_4h simple y momentum_4h a prueba;
  - **agresiva:** ruptura_15m v7;
  - **TMI:** el preset ORIGINAL.
- **Carry:** decisión de Roberto.
- **Sombra barata:** fuerza_4h, solo si no exige mantener su código de fases. Si lo exige, FUERA.
- **Fuera:** las otras 13 de la cuenta principal, los 3 selectores, retroceso_15m y giro_15m.

---

## 4. Reglas de cada cuenta

### 4.1 Principal (simulado, 232 $ de partida, saldo hoy 269 $)

- **Mercados:** las 10 del piloto (BTC, ETH, SOL, HYPE, ZEC, TRUMP, NEAR, XMR, WLFI, XRP), y el universo se reduce a
  esas 10. Se apaga «fuera del piloto, marcado»: añade una población que no cuenta como evidencia.
- **ruptura_4h v2 (simple):**
  - **Entrada:** la de hoy (rompe el máximo o el mínimo de n velas, media a favor, volumen), solo a favor del régimen
    de BTC.
  - **Stop:** 2,5 ATR, y si queda por encima del **8 %**, no se entra.
  - **Salida:** stop o **tiempo máximo**, el que el laboratorio usó en `estudio_salidas`. Sin cobro parcial, sin stop
    a la entrada, sin stop que persigue al precio y sin objetivo.
  - **Riesgo:** 1 % por operación.
- **momentum_4h v3 (a prueba):** la regla v2 tal cual, riesgo **0,5 %**, prerregistrada.
- **Riesgo (7 reglas en vez de unos 50 muros):**
  1. 1 % de riesgo por operación (0,5 % para la estrategia a prueba);
  2. 3 posiciones como máximo;
  3. 3 % de riesgo abierto como máximo;
  4. una posición por moneda;
  5. stop obligatorio, puesto y verificado;
  6. pérdida diaria del 3 % y semanal del 6 %, con pausa; caída máxima del 20 %, con parada y revisión;
  7. datos frescos y horquilla máxima.

### 4.2 Agresiva (simulada, cuenta propia, 234 $ hoy)

- **ruptura_15m v7:** los dos lados, stop ≥ 2 % y el resto de la regla como hoy. Sin `excluir_regla_lado` ni la regla
  archivada.
- Reglas de cuenta sin cambios (§3.2). Gemela, referencias y controles: solo miden.
- El universo por volumen sigue (25 monedas con al menos 20 M$; hoy pasan 12).

### 4.3 TMI (simulada, cuenta propia, 234 $ hoy)

- Preset ORIGINAL sin tocar, riesgo 0,5 % y como mucho 10×, con sus costes y límites. Se independiza de la agresiva
  (§3.3).

---

## 5. Salvaguardas: qué se queda, qué se simplifica y qué se quita

### 5.1 Se quedan (protegen dinero, contabilidad o el real)

- Stop obligatorio y **verificado** en el exchange; las salidas que fallan se reintentan.
- Conciliación de la cuenta y de las órdenes; órdenes huérfanas; operaciones huérfanas del registro.
- Datos de precio frescos y reloj sincronizado con el exchange.
- Frenos de pérdida diaria, semanal y caída máxima, y pausa manual.
- El registro contable (ledger) como única verdad y la persistencia tras un corte.
- **Real:** `cerrojo_real`, `promocion.py` con aprobación de Roberto, `piloto_real` y `TECHOS_REAL`. No se tocan.
- Simulado realista (`papel.py`, modelo 7): libro, comisiones, funding real y stops por mecha.

### 5.2 Se simplifican

| Hoy | Después |
|---|---|
| Exposición bruta, neta, por mercado, beta a BTC, correlación y salto conjunto | Máximo de 3 posiciones, 3 % de riesgo abierto y una por moneda. Con 1 % por operación y 3 huecos, las otras ya no pueden saltar |
| Liquidez, profundidad, impacto y orden mínima | Una sola comprobación: «el libro absorbe la orden» (profundidad × 3), además de la orden mínima de Hyperliquid |
| Parada experimental con 6 motivos y `/revisarparada` | Los frenos de pérdida de la regla 6 |
| Cuatro jueces | Uno por estrategia (§6) |

### 5.3 Se quitan de la decisión de entrada

- **Funding en contra:** 6 % de los rechazos; el laboratorio no lo justifica para estas estrategias.
- **«El precio ya avanzó R desde la señal»:** 4,5 %.
- **Volatilidad extrema:** 2,7 %. El estudio V05 dice que quitaba rupturas ganadoras.
- **Enfriamiento tras cerrar en una moneda.**
- **Veto de ballenas, opinión del cerebro y memoria por vecinos.**
- **Límites de nivel de la liga.**

Todas siguen en el código hasta la fase 4. Si alguna demuestra en el laboratorio que mejora la versión simple, vuelve
**como parte de la regla de la estrategia**, prerregistrada, no como un muro global.

---

## 6. Cómo se juzga cada estrategia

- **Prerregistro antes de arrancar** (`preregistro.py`): definición exacta, huella, muestra fijada y umbral. Uno por
  estrategia que opera: ruptura_4h v2, momentum_4h v3, ruptura_15m v7 y TMI ORIGINAL.
- **Muestra:** 50 operaciones o 6 meses, lo que llegue antes. Con menos no se concluye nada, ni a favor ni en contra.
- **Veredicto, una sola vez:**
  - R medio > 0 con el intervalo de confianza por días por encima de 0;
  - sigue > 0 con costes al doble;
  - mejor que su referencia: el mercado en el mismo lado para la principal; la regla base sin filtros para la
    agresiva; «no operar» para el TMI.
- **Cortacircuitos, el único motivo para parar antes:** si una estrategia cae por debajo del límite inferior del IC de
  su laboratorio con ≥ 30 operaciones, se para y se avisa. No se retoca en caliente.
- **La liga, la autopromoción y las versiones automáticas se apagan.** Las tablas de la liga se conservan como
  histórico.

---

## 7. Lo que se apaga (fase 1) y lo que se archiva (fase 4)

| Pieza | Fase 1 (configuración) | Fase 4 (rama `archivo/complejo`) |
|---|---|---|
| Liga P13 (`liga*.py`, `referencias.py`) | `liga.activa: false` | Se archiva |
| Cerebro, memoria y exploración amplia | Apagados y el laboratorio deja de entrenar el cerebro | Se archivan |
| Ballenas (websocket, selección, flujo) | `ballenas.modo_senal: off` y sin suscripciones | Se archivan |
| Contexto de Binance y Bybit en vivo | Apagado | Se archiva (el laboratorio conserva su historia) |
| Noticias, IA e inteligencia | `noticias.activa: false` | Se archiva, salvo que Roberto quiera la vista |
| Analista de IA y escéptico | Ya retirado | Se archiva |
| Investigación nocturna | Ya congelada | Se archiva; el laboratorio de los domingos sigue, solo con las estrategias que operan |
| Piramidación, réplica del piloto, cartera de funding | Apagadas | Se archivan |
| Estrategias FUERA (§3.5) | `activa: false` y sin sombra | Se archivan |
| Panel | Vistas de lo apagado ocultas | Quedan 6: Cuenta, Operaciones, Estrategias, Agresiva, TMI y Salud (con la configuración) |

Objetivo al final de la fase 4: un núcleo de unas 15 000–20 000 líneas y menos de 100 ajustes de configuración.

---

## 8. Fases

Cada fase va en su rama, con un commit por tarea, la batería completa en verde y la revisión de Roberto antes de la
siguiente. Todo en **simulado**.

| Fase | Qué | Hecha cuando |
|---|---|---|
| **0. Medir** (sin tocar el bot) | El laboratorio con la ruptura_4h simple y momentum en las 10 monedas da frecuencia, R e IC. La sombra de la agresiva da la frecuencia de la v7. Se redactan los 4 prerregistros | Roberto aprueba las 4 definiciones y sus umbrales |
| **1. Apagar** | Interruptores del §7, sin borrar código. Aplicado con un reinicio ordenado | El bot abre solo por las estrategias que operan y el panel lo enseña |
| **2. Tres cuentas** | ruptura_4h v2 y momentum_4h v3 en la principal; ruptura_15m v7 en la agresiva; el TMI en su propio bucle. Prerregistros registrados. Congelación de 3 meses | Las tres abren de forma independiente: un fallo o una pausa de una no para las otras (con prueba) |
| **3. Riesgo simple** | Las 7 reglas del §4.1 y el §5.2 en `riesgo.py` y `bot.py`; los muros del §5.3 fuera de la entrada | Una señal válida llega a la orden con ≤ 12 comprobaciones, y la portada dice cuál la paró |
| **4. Archivar** | Tras 4 semanas estables, lo apagado pasa a `archivo/complejo` y se borra de `main`. Pruebas, docs y `CLAUDE.md` al núcleo | `main` con el núcleo y un `ESTADO_ACTUAL.md` de una página |

Duración orientativa: las fases 0 a 3 en 1–2 semanas de trabajo; la 4, al cumplirse las 4 semanas de funcionamiento
estable.

---

## 9. Decisiones de Roberto antes de empezar

1. **Carry:** a) pausarlo sin borrar nada, o b) cuarta cuenta con la regla del 20 %/año y salida a 14 días.
2. **momentum_4h:** ¿reabrirla a prueba con 0,5 %, o dejarla en sombra barata?
3. **fuerza_4h:** ¿FUERA, o sombra barata?
4. **Agresiva v7:** ¿los dos lados con stop ≥ 2 %, o solo largos (la v5, que hoy no abre)?
5. **Stop máximo de la principal:** ¿8 %, en línea con los tramos del laboratorio, o mantener el 25 %?
6. **Noticias e inteligencia:** ¿se apagan con el resto o se mantiene su vista?
7. **Congelación de 3 meses** del código material tras la fase 2: ¿de acuerdo?

## 10. Riesgos de este plan

- **Las versiones simples salen de mirar los mismos datos.** Por eso se prerregistran y se juzgan solo con datos
  nuevos. Si pierden, el plan habrá servido para saberlo en 6 meses en lugar de nunca.
- **Con menos muros puede haber más pérdidas en simulado.** Los frenos de pérdida, el stop verificado y el 1 % siguen.
- **El TMI y la agresiva tienen historia negativa.** Operan porque Roberto quiere medirlos, no porque se espere que
  ganen.
- **Nada de esto acerca el real.** Pasar a real sigue exigiendo `promocion.py` y la aprobación expresa de Roberto.
