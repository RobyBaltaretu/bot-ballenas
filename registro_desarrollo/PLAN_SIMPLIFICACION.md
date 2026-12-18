# Plan de simplificación del bot (17/12/2026)

Pedido por Roberto el 17/12/2026: quitar complejidad para que el bot opere bien y con seguridad, **sin eliminar ni
archivar la cuenta agresiva ni The Mathematical Indicator (TMI)**. Las tres cuentas, principal, agresiva y TMI,
operan **a la vez**, cada una en su cuenta simulada separada y con sus reglas. Además se evalúan **todas** las
estrategias para decidir cuáles se quedan.

Roberto aprobó el plan el 17/12/2026 con sus decisiones del §9. **El bot en marcha no se ha tocado.** Cada fase
empieza solo con el visto bueno de Roberto. La fase 0 está en el §11.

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
5. **Congelación del código material durante 3 meses**, en el backlog (decisión 7 del §9): se aplicará cuando el
   desarrollo esté terminado. Mientras tanto, todo cambio en una estrategia crea una versión nueva y se anota.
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
| fuerza_4h | +0,015 R (t 0,11, n 218), holdout +0,071 | Operadas 1, exploración 2, sombra 5 (todas positivas, muestra ínfima) | **FUERA** (decisión 3) | Sin ventaja en la historia, ~9,5 operaciones al año y un rebalanceo cada 14 días que lo hace frágil (perdió el del 03/12 por horas). Necesita las fases escalonadas y su propia lógica de cartera |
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
| Regla del 20 %/año: 27 %/año fuera de muestra y 15 % en el holdout. Regla operada (neto 124 %/año): 9 ciclos en 3 años | **0 operaciones desde el 19/11.** Funding de hoy: 7–11 %/año | **Pausado** (decisión 1 del §9): sin borrar nada | No entra en las tres cuentas que pidió Roberto. Con su puerta actual no producirá datos en años |

### 3.5 Resumen

- **Operan:**
  - **principal:** ruptura_4h simple y momentum_4h a prueba;
  - **agresiva:** ruptura_15m v7;
  - **TMI:** el preset ORIGINAL.
- **Carry:** pausado (decisión 1).
- **Fuera:** fuerza_4h (decisión 3), las otras 12 de la cuenta principal, los 3 selectores, retroceso_15m y giro_15m.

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
- **Muestra:** revisión a las 50 operaciones o 6 meses, para seguir o parar. El veredicto llega con la muestra que
  tiene potencia para la ventaja esperada: 300 operaciones en la principal, 200 en la agresiva y 150 en el TMI. Lo
  explica el §11 y está pendiente de que Roberto lo apruebe.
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
| Noticias, IA e inteligencia | **Se quedan** (decisión 6 de Roberto) | **Se quedan**, con su vista. No deciden nada |
| Analista de IA y escéptico | Ya retirado | Se archiva |
| Investigación nocturna | Ya congelada | Se archiva; el laboratorio de los domingos sigue, solo con las estrategias que operan |
| Piramidación, réplica del piloto, cartera de funding | Apagadas | Se archivan |
| Estrategias FUERA (§3.5) | `activa: false` y sin sombra | Se archivan |
| Carry de funding | `carry.activa: false` (decisión 1: pausado) | No se archiva: queda parado con su cuenta y su historia |
| fuerza_4h | `activa: false` y sin sombra (decisión 3) | Se archiva |
| Panel | Vistas de lo apagado ocultas | Quedan 7: Cuenta, Operaciones, Estrategias, Agresiva, TMI, Noticias e inteligencia, y Salud (con la configuración) |

Objetivo al final de la fase 4: un núcleo de unas 15 000–20 000 líneas y menos de 100 ajustes de configuración.

---

## 8. Fases

Cada fase va en su rama, con un commit por tarea, la batería completa en verde y la revisión de Roberto antes de la
siguiente. Todo en **simulado**.

| Fase | Qué | Hecha cuando |
|---|---|---|
| **0. Medir** (sin tocar el bot) | El laboratorio con la ruptura_4h simple y momentum en las 10 monedas da frecuencia, R e IC. La sombra de la agresiva da la frecuencia de la v7. Se redactan los 4 prerregistros | Roberto aprueba las 4 definiciones y sus umbrales |
| **1. Apagar** | Interruptores del §7, sin borrar código. Aplicado con un reinicio ordenado | El bot abre solo por las estrategias que operan y el panel lo enseña |
| **2. Tres cuentas** | ruptura_4h v2 y momentum_4h v3 en la principal; ruptura_15m v7 en la agresiva; el TMI en su propio bucle. Prerregistros registrados (la congelación queda en el backlog, §9) | Las tres abren de forma independiente: un fallo o una pausa de una no para las otras (con prueba) |
| **3. Riesgo simple** | Las 7 reglas del §4.1 y el §5.2 en `riesgo.py` y `bot.py`; los muros del §5.3 fuera de la entrada | Una señal válida llega a la orden con ≤ 12 comprobaciones, y la portada dice cuál la paró |
| **4. Archivar** | Tras 4 semanas estables, lo apagado pasa a `archivo/complejo` y se borra de `main`. Pruebas, docs y `CLAUDE.md` al núcleo | `main` con el núcleo y un `ESTADO_ACTUAL.md` de una página |

Duración orientativa: las fases 0 a 3 en 1–2 semanas de trabajo; la 4, al cumplirse las 4 semanas de funcionamiento
estable.

---

## 9. Decisiones de Roberto (17/12/2026)

Roberto aceptó las recomendaciones salvo la 6 y aplazó la 7:

| # | Pregunta | Decisión |
|---|---|---|
| 1 | Carry | **Pausado sin borrar nada** (`carry.activa: false` en la fase 1). Su código, su cuenta y su historia se quedan |
| 2 | momentum_4h | **A prueba con 0,5 %**, prerregistrada (ver el aviso de la fase 0 en el §11) |
| 3 | fuerza_4h | **FUERA** |
| 4 | Agresiva v7 | **Los dos lados con stop ≥ 2 %** |
| 5 | Stop máximo de la principal | **8 %** |
| 6 | Noticias e inteligencia | **Se quedan**, con su vista en el panel: son información personal de Roberto. Ya corren en el proceso del panel y ningún módulo de decisión los lee, así que no añaden muros al bot |
| 7 | Congelación de 3 meses | **Al backlog.** De acuerdo en el fondo, pero se aplicará cuando el desarrollo esté terminado al 100 %, no al acabar la fase 2 |

Preguntas originales:

1. **Carry:** a) pausarlo sin borrar nada, o b) cuarta cuenta con la regla del 20 %/año y salida a 14 días.
2. **momentum_4h:** ¿reabrirla a prueba con 0,5 %, o dejarla en sombra barata?
3. **fuerza_4h:** ¿FUERA, o sombra barata?
4. **Agresiva v7:** ¿los dos lados con stop ≥ 2 %, o solo largos (la v5, que hoy no abre)?
5. **Stop máximo de la principal:** ¿8 %, en línea con los tramos del laboratorio, o mantener el 25 %?
6. **Noticias e inteligencia:** ¿se apagan con el resto o se mantiene su vista?
7. **Congelación de 3 meses** del código material tras la fase 2: ¿de acuerdo?

### Backlog

- **Congelación del código material durante 3 meses** (decisión 7). Se activa cuando Roberto dé el desarrollo por
  terminado. Hasta entonces, cada cambio en una estrategia sigue creando una versión nueva y se anota, y el
  prerregistro de cada estrategia sigue siendo el juez.

## 10. Riesgos de este plan

- **Las versiones simples salen de mirar los mismos datos.** Por eso se prerregistran y se juzgan solo con datos
  nuevos. Si pierden, el plan habrá servido para saberlo en 6 meses en lugar de nunca.
- **Con menos muros puede haber más pérdidas en simulado.** Los frenos de pérdida, el stop verificado y el 1 % siguen.
- **El TMI y la agresiva tienen historia negativa.** Operan porque Roberto quiere medirlos, no porque se espere que
  ganen.
- **Nada de esto acerca el real.** Pasar a real sigue exigiendo `promocion.py` y la aprobación expresa de Roberto.

---

## 11. Fase 0: resultados (17/12/2026)

Script: `audit/simplificacion/fase0.py`; cifras completas en `audit/simplificacion/fase0_resultados.json`.

- **Datos:** los exactos del laboratorio del 14/12 (`datos_lab_versiones/lab-20261214T155723Z.json.gz`, hash
  `0b4b525afa8e0107`).
- **Población:** las 10 monedas del piloto, con la cartera del piloto (1 %, 3 posiciones, 3 % abierto). Cada
  estrategia se mide sola.
- **Fuera de muestra:** del 29/12/2022 al 19/01/2026, con los parámetros que eligió el walk-forward en cada tramo.
- **Holdout:** del 19/01/2026 al 14/12/2026, con los parámetros finales.
- **Variantes**, con las mismas señales:
  - «hoy»: salida actual, stop ≤ 25 % y los filtros de hoy;
  - «simple»: solo stop o tiempo, stop ≤ 8 % y solo el régimen;
  - y dos intermedias para separar efectos.

**Ojo:** las ideas simples salen de estudios hechos con estos mismos datos. Esto orienta sobre qué cabe esperar y con
qué frecuencia; no valida nada.

### ruptura_4h

| Variante | Ops/mes | R medio fuera de muestra (IC90 por días) | Cartera fuera de muestra | Caída máx. | R medio holdout | Cartera holdout |
|---|---|---|---|---|---|---|
| Hoy | 9,3 | +0,041 (−0,07 a +0,15) | +9,6 % | 17,0 % | +0,051 | +5,0 % |
| Hoy con stop ≤ 8 % | 7,3 | +0,103 (−0,02 a +0,23) | +25,9 % | 10,9 % | +0,099 | +5,1 % |
| Salida simple, stop ≤ 25 % | 8,6 | **+0,172 (+0,02 a +0,32)** | **+54,4 %** | 10,0 % | +0,322 | +33,7 % |
| **Simple (lo del plan), stop ≤ 8 %** | 7,0 | +0,165 (−0,01 a +0,35) | +36,6 % | 15,1 % | +0,326 | +26,8 % |

- **La salida simple es lo que más suma:** de +0,04 a +0,17 R, y se repite en el holdout.
- **Con la salida simple, el tope del 8 % no mejora el R:** +0,165 frente a +0,172. Solo quita operaciones, de 8,6
  a 7,0 al mes, y con ellas resultado de cartera. El estudio de tramos que lo justificaba se hizo con la salida actual.
  Vuelve a Roberto como decisión 5 bis (§12).

### momentum_4h

| Variante | Ops/mes | R medio fuera de muestra (IC90 por días) | Cartera fuera de muestra | Caída máx. | R medio holdout | Cartera holdout |
|---|---|---|---|---|---|---|
| Hoy | 5,9 | −0,024 (−0,19 a +0,16) | −6,6 % | 25,5 % | +0,304 | +14,9 % |
| **Hoy con stop ≤ 8 % (lo del prerregistro)** | 4,4 | +0,072 (−0,15 a +0,31) | +11,9 % | 14,9 % | +0,417 | +17,2 % |
| Salida simple, stop ≤ 25 % | 5,5 | −0,029 (−0,21 a +0,17) | −7,4 % | 25,3 % | +0,307 | +18,3 % |
| Salida simple, stop ≤ 8 % | 4,7 | +0,044 (−0,17 a +0,26) | +7,3 % | 17,9 % | +0,421 | +21,0 % |

- **En las 10 monedas del piloto, momentum empata fuera de muestra.** Lo bueno está en el holdout (2026) y en vivo,
  que es el mismo periodo: un buen año de tendencia, no una ventaja demostrada.
- El tope del 8 % sí le ayuda (de −0,02 a +0,07 R y la mitad de caída).
- Sigue a prueba con 0,5 % (decisión 2), sabiendo que lo esperable fuera de 2026 es un empate.

### Agresiva v7: frecuencia en la sombra

Datos: referencias de `ruptura_15m` en `registro/agresiva.jsonl`, del 03/12 al 17/12 (14,5 días).

| Grupo | Señales | R medio | t por días | Días con señal |
|---|---|---|---|---|
| Todas (regla base) | 649 | −0,078 | −1,41 | 15 |
| **v7: stop ≥ 2 %, dos lados** | 149 | +0,063 | +0,55 | 10 |
| Cortos con stop ≥ 2 % | 108 | +0,137 | +0,79 | 10 |
| Largos con stop ≥ 2 % | 41 | −0,132 | −1,25 | 7 |
| Stop < 2 % (lo que se deja fuera) | 500 | −0,120 | −1,99 | 15 |

- **Las señales llegan a golpes:** 114 de las 149 fueron del 03 al 05/12; del 10 al 17/12, solo 4. Con 3 huecos, la
  v7 abrirá mucho en días violentos y casi nada en días tranquilos.
- **Por días, nada es concluyente:** solo hay 10 días con señal.

### Prerregistros

Redactados en `registro_desarrollo/PRERREGISTROS_SIMPLIFICACION.md`, sin registrar.

**Hallazgo que cambia el §6:** con la dispersión de estas estrategias, 50 operaciones solo confirman ventajas de unos
+0,45 R. Se proponen dos momentos:
- una revisión a las 50 operaciones o 6 meses, para seguir o parar;
- un veredicto con la muestra que tiene potencia para la ventaja esperada: 300 operaciones en la principal, 200 en la
  agresiva y 150 en el TMI.

## 12. Pendiente de Roberto para cerrar la fase 0

1. Aprobar los cuatro prerregistros, los dos momentos de juicio y los cortacircuitos.
2. **Decisión 5 bis**, el stop máximo de la ruptura con la salida simple:
   - **a)** el 8 % para las dos estrategias, una sola regla: menos operaciones con el mismo R;
   - **b)** el 8 % solo para momentum y el 25 % para la ruptura. Más operaciones, pero es un ajuste hecho mirando
     estos datos.

**Respuesta de Roberto (17/12/2026):** aprueba los cuatro prerregistros, con los dos momentos de juicio y los
cortacircuitos, y elige **el 8 % para las dos** (5 bis, opción a). **La fase 0 queda cerrada.**

---

## 13. Fase 1: apagar con la configuración (preparada el 17/12/2026, sin aplicar)

Todo está en `config.json` de la rama; no se borra código. `python bot.py --validar-config` la da por buena.

| Pieza | Cambio | Efecto real |
|---|---|---|
| Liga P13 | `liga.activa: false` | Sin autopromoción ni niveles. Las archivadas dejan de registrarse en sombra (antes eran la mayor parte de las 2 990 decisiones) |
| fuerza_4h | Sale de `estados_estrategia` (pasa a SOMBRA) y de `regimen_btc.excluir_estrategias` | Deja de abrir. Decisión 3 |
| Ballenas | `ballenas.activo: false`, `modo_senal: investigacion`, `usar_como_veto: false`, `ballenas_1h.activa: false` | Sin selección, sin seguimiento de cuentas y sin veto. El universo de monedas del motor no depende de esto (comprobado en `motor.actualizar_universo`) |
| Contexto de Binance y Bybit en vivo | `contexto_externo.activo: false` | Ya solo era telemetría. El laboratorio conserva su historia externa |
| Carry | `carry.activa: false` | El hilo no arranca. Sin posiciones abiertas. Decisión 1 |
| Piramidación | `piramide.activa: false` | No amplía ganadoras |
| Stop máximo | `riesgo.sl_max_pct: 8` | Para todas las entradas de la principal y para el laboratorio del domingo (lee el mismo valor). Decisiones 5 y 5 bis |
| Fuera del piloto | `simulado.fuera_del_piloto: sombra` | Fuera de las 10 monedas ya no se abre; se sigue en sombra |
| Cerebro, exploración amplia, cartera de funding | `decide: false`, `exploracion_simulado: []`, `activa: false` | Ya no tenían efecto (ADR-001, P01-T02 y P01-T04). Se ponen a false para que la configuración diga la verdad |

**Se quedan:** noticias e inteligencia (decisión 6), la agresiva y el TMI tal cual hasta la fase 2, y la memoria por
vecinos, que solo mide y alimenta las sombras del panel. Los filtros del §5.3 (funding en contra y demás) salen en la
fase 3.

**Lo que operará tras aplicarla:** en la principal, solo ruptura_4h con su salida actual (la v2 simple llega en la
fase 2) y stop ≤ 8 %. La agresiva (v6) y el TMI no cambian.

**Al aplicar:**
- **Reinicio ordenado con `/aplicarconfig`.** `piloto_real` no cambia, así que no hace falta `INICIAR.bat`.
- **Cambia la huella**, y la evidencia para promoción empieza de nuevo; hoy no había nada promovible.
- **Posiciones de fuerza:** las 3 abiertas hoy (NEAR corto, LIT largo, LTC largo, abiertas el 17/12) no se cierran
  solas. Seguirían hasta su salida, como mucho hasta el siguiente rebalanceo (14 días), y ocuparían los 3 huecos de la
  principal. Roberto decide si se cierran al aplicar.

**Aplicada el 17/12/2026 a las 21:45 UTC** (Roberto: «Sí, hazlo. Ciérralas»):
1. `/cerrarbot CONFIRMAR` cerró las 3 posiciones de fuerza_4h: NEAR −0,01 $, LIT −0,40 $ y LTC +1,24 $.
2. La carpeta del bot avanzó por fast-forward a esta rama (solo cambia la configuración, las pruebas y los
   documentos; no hay código nuevo).
3. `/reanudar` y `/aplicarconfig`: reinicio ordenado.

El bot arrancó en simulado con un valor de 269,81 $, sin pausa ni bloqueos y con el carry parado. El panel y la
agresiva con el TMI siguen siendo los procesos del 13/12, porque no cambian en esta fase.

Con el reinicio se cargaron también los 3 commits del 14/12 que ya estaban en `main` y aún no corrían.

## 14. Fase 2: reglas nuevas, cuentas separadas y prerregistros (preparada el 17/12/2026, aplicada el 18/12/2026)

Rama `desarrollo/simplificacion-fase2`. Roberto: «Sigue con la fase 2».

| Cuenta | Qué cambia | Dónde |
|---|---|---|
| Principal | **ruptura_4h v2:** salida solo por stop o tiempo máximo (30 velas de 4 h), igual que `laboratorio.SALIDA_SOLO_TIEMPO`, y sin objetivo en vivo. Módulo `ruptura` versión 2 | `senales.MODULOS` |
| Principal | En vivo mandan los **parámetros del prerregistro**, no los que elija cada laboratorio. Su salida es siempre la del módulo | `senales.PARAMS_FIJADOS`, `motor._cargar_estrategias` |
| Principal | **momentum_4h v3:** sale del archivo, opera en `SIMULADO_VALIDACION` con **0,5 %** de riesgo, con su salida de la v2 y los parámetros finales del laboratorio | `estados_estrategia.ARCHIVADAS`, `config.json` |
| Principal | **fuerza_4h vuelve al archivo** (decisión 3) | `estados_estrategia.ARCHIVADAS` |
| Principal | Tope de riesgo **por estrategia**, que solo reduce: `estados_estrategia.riesgo_max_pct` | `configuracion`, `bot.procesar_candidatas` |
| Agresiva | **v7:** `ruptura_15m` en los dos lados con stop ≥ 2 %; fuera `excluir_regla_lado` y las reglas archivadas. Evento `cambio_reglas` versión 7 | `agresiva/logica.py`, `agresiva/cuenta.py` |
| TMI | **Proceso propio** `python -m agresiva.tmi.motor`, con bloqueo `tmi.lock`. Lee el mercado él mismo y ya no depende de que la agresiva esté encendida o viva | `agresiva/tmi/motor.py` |
| TMI | Vigilante `despliegue/vigilar_tmi.ps1`, que arranca el lanzador; en VPS, `bot-ballenas-tmi.service` | `iniciar_windows.ps1`, `parar_windows.ps1`, scripts de VPS |
| Las tres | **Prerregistros en vivo** con fecha 18/12/2026 00:00 UTC | `preregistro.PRERREGISTROS_VIVOS` |

**Cortacircuitos.** Las tres cuentas llevan los prerregistros aprobados (`PRERREGISTROS_SIMPLIFICACION.md`). En la
principal y en la agresiva el cortacircuitos **para** la estrategia: el bot descarta sus entradas y la agresiva anota
la señal como descartada. Con ≥ 30 operaciones, si el R medio de las k primeras baja del límite, salta y se queda
saltado. El TMI no tiene cortacircuitos propio; sus frenos de cuenta ya existen.

**Dónde se ve el estado.** El estado de cada prerregistro va en `panel_datos.json → prerregistros`, en
`agresiva_estado.json → prerregistro` y en `tmi_estado.json → prerregistro`. Dice:
- «acumulando», sin enseñar el resultado;
- «revisión» a las 50 operaciones o a los 6 meses, que solo da la dirección;
- veredicto a la muestra fijada.

**Qué no se ha hecho:**
- **El veredicto no calcula aún dos de sus criterios:** los costes al doble y la referencia de la principal y de la
  agresiva. Sin ellos sale «incompleto», nunca «funciona». Hay tiempo: faltan cientos de operaciones.
- **El panel no tiene vista nueva:** los estados están en los JSON. La vista llegará cuando haya algo que mirar, a la
  revisión de las 50.
- **ruptura_4h_regimen** (la hipótesis del laboratorio del 29/11) se juzgaba con la ruptura v1. Al pasar el módulo a
  la versión 2, el laboratorio dejará de generar operaciones v1 y quedará «no evaluable». La sustituye `ruptura_4h_v2`.

**Al aplicar** (necesita el permiso de Roberto):
1. **Fusión a la carpeta del bot** y `/aplicarconfig`. `piloto_real` no cambia.
2. **Reiniciar la agresiva**, para que cargue la v7 y deje de llevar el TMI dentro. Su vigilante la relanza al pararla.
3. **Arrancar el vigilante del TMI.** El lanzador en marcha es del 13/12 y no lo conoce: hay que arrancarlo a mano o
   con `INICIAR.bat`.
4. **Reiniciar el panel**, para el estado de los prerregistros.

Cambia la huella (senales, motor, bot, estados_estrategia, configuracion, preregistro y config): la evidencia para
promoción empieza de nuevo.

**Aplicada el 18/12/2026** (Roberto: «Si, aplícala»), entre las 06:25 y las 06:31 UTC:
1. La carpeta del bot avanzó a `99f4e29` (avance directo, sin cambios locales en los archivos tocados).
2. **El primer `/aplicarconfig` fue rechazado:** el bot en marcha validó la configuración nueva con su código viejo, en el
   que `momentum_4h` seguía archivada. No cambió nada. Se hizo en dos pasos, los dos válidos: `config.json` sin
   momentum → `/aplicarconfig` (el bot arrancó con el código nuevo a las 06:26) → `config.json` devuelto a la versión
   del commit → `/aplicarconfig` (06:27). Momentum estuvo un minuto en sombra. Lección: cuando una fase cambia a la vez
   el código que valida y la configuración, el reinicio necesita estos dos pasos (o `INICIAR.bat`).
3. Agresiva parada justo después de una pasada; su vigilante la relanzó a las 06:29 con la v7 (evento `cambio_reglas`
   versión 7) y sin el TMI.
4. Vigilante del TMI arrancado a mano (`vigilar_tmi.ps1`, oculto). Al no ser hijo del lanzador del 13/12, cerrar la
   ventana del bot no lo para: se para con `herramientas\parar-para-migrar.bat` o con el siguiente `INICIAR.bat`.
5. Panel reiniciado (`panel.py`, responde 200).

Comprobado: `panel_datos.json → prerregistros` (ruptura_4h_v2 y momentum_4h_v3, 0/300, «acumulando»),
`agresiva_estado.json → prerregistro` (agresiva_v7 desde las 06:29, 0/200) y `tmi_estado.json` (activo,
tmi_original 1/150). `config.json` queda igual que en el commit.

## 15. Fase 3: riesgo simple (preparada y aplicada el 18/12/2026)

Roberto: «Sigue y fusiona a main». Interruptor `riesgo.reglas_simples` (por defecto `false`; `true` en `config.json`).
**Solo en simulado y shadow** (`bot._reglas_simples`): en real no tiene efecto y siguen todos los controles de siempre,
porque el real solo cambia con promoción y la aprobación de Roberto. El código de los muros sigue ahí hasta la fase 4.

**Las 7 reglas** (`riesgo.REGLAS_SIMPLES`, con la 0 para la regla de la estrategia):

| # | Regla | Qué la aplica |
|---|---|---|
| 0 | Regla de la estrategia: estado, cortacircuitos del prerregistro, régimen de BTC, mercados del piloto | `bot.procesar_candidatas` (sin cambios) |
| 1 | Riesgo por operación fijo: 1 % (0,5 % momentum) y orden mínima | `riesgo.dimensionar`, sin factores de capital, defensa ni vigilancia |
| 2 | Máximo de 3 posiciones | `riesgo.comprobar_agregados(simple=True)` |
| 3 | Riesgo abierto máximo del 3 % (el riesgo desconocido bloquea) | ídem |
| 4 | Una posición por moneda (y moneda congelada) | `bot.procesar_candidatas` |
| 5 | Stop obligatorio: dentro de 0,25–8 %, puesto y verificado | `bot.evaluar`, `bot.bloqueos_entrada` |
| 6 | Frenos: día −3 % y semana −6 % (pausa hasta la siguiente), caída del 20 % desde el máximo (parada hasta revisarla), y la pausa manual | `riesgo.bloqueos_duros(simple=True)`, valores en `config.json` |
| 7 | Datos frescos, cuenta conciliada, reloj, horquilla máxima y libro que absorbe la orden (profundidad × 3) | `bot.bloqueos_entrada`, `bot.evaluar` |

Una señal válida pasa estas comprobaciones, una vez cada una: estado, cortacircuitos, régimen, piloto, stop, cuenta en
orden (reglas 5–7, un solo bloque), moneda libre, libro y horquilla, tamaño, profundidad × 3, posiciones y riesgo
abierto. Son 12.

**Fuera de la decisión en simulado:**
- funding en contra, volatilidad extrema, «el precio ya avanzó R desde la señal», enfriamiento tras cerrar en una moneda
  y costes frente al riesgo (`bot.evaluar`);
- misma dirección, exposición por mercado, bruta, neta y beta (`riesgo.comprobar_agregados`), correlación y desplome
  conjunto;
- parada experimental (la sustituye la regla 6), máximo de operaciones al día y pausa por racha;
- factor de capital (caída, modo defensa, pérdida del día o la semana) y factor de vigilancia: el tamaño es siempre el
  1 % (o el 0,5 %);
- el impacto en el libro: queda solo la profundidad × 3.

**Otros cambios:**
- **Referencia del precio:** en simulado, la persecución del gestor (`ordenes.persecucion_max_pct`, 0,5 %) se mide
  desde el precio de la decisión y no desde el de la señal. Si no, el muro del avance seguía escondido en la ejecución.
  El plan guarda también `precio_senal`. El deslizamiento de entrada del ledger sigue midiéndose frente a la señal.
- **Qué regla paró cada propuesta:** la decisión del ledger lleva `reglas_simples` y `regla` (`riesgo.regla_de`). La
  portada («¿Por qué no entra nada?») lo enseña como «regla N · motivo».
- **Laboratorio:** `laboratorio.FiltroProduccion` sigue al bot: con `reglas_simples` no filtra por funding ni por
  volatilidad. El régimen y el piloto siguen.
- **Lo que no cambia:** el cálculo del tamaño sigue contando el funding previsto dentro del 1 % (no es un muro: no
  bloquea).

**Qué cabe esperar:** más entradas que hoy, las que antes paraban los muros: unas 6 % por funding, 4,5 % por avance,
2,7 % por volatilidad, más el enfriamiento y la exposición. También más pérdidas posibles en simulado; los frenos de la
regla 6 las acotan. Es lo que ya decían los prerregistros de la fase 2 («Filtros que ya no se aplican»): hasta aplicar
la fase 3, el bot en marcha seguía aplicándolos.

**Al aplicar** (necesita el permiso de Roberto): fast-forward de la carpeta del bot y `/aplicarconfig`. Esta vez el
código viejo acepta la configuración nueva (`reglas_simples` es una clave nueva de `riesgo`, y lo comprueba la prueba de
validación). No toca la agresiva, el TMI ni el panel; el panel solo hay que reiniciarlo para ver «regla N».
Cambia la huella (bot, riesgo, ledger, laboratorio, configuracion y config): la evidencia para promoción empieza de
nuevo. Los prerregistros no cambian de huella (`preregistro.huella_vivo` solo mira su propia definición).

**Aplicada el 18/12/2026** (Roberto: «Si hazlo»), a las 07:35 UTC, sin posiciones abiertas: la carpeta del bot avanzó
a `bda21ea` y `/aplicarconfig` reinició el bot a la primera (el código viejo aceptó la configuración). Panel reiniciado
(responde 200). Comprobado en `panel_datos.json`: simulado, sin bloqueos ni parada, y frenos −3 % día, −6 % semana y
−20 % caída. La agresiva y el TMI siguieron en marcha sin tocarlos.
Queda por ver: ninguna propuesta ha pasado aún por las reglas nuevas (la primera llegará en un cierre de 4 h). Detalle
pendiente: la portada sigue enseñando el «máximo de operaciones del día (12)» en los límites vigentes, aunque en
simulado ya no se aplica.

## 16. Panel de tres cuentas y veredicto completo de los prerregistros (preparado el 18/12/2026, sin aplicar)

Rama `desarrollo/simplificacion-panel`. Roberto: «sigue con los desarrollos que queden y además adapta el front al
nuevo funcionamiento del bot. Desmonta lo que no aporta valor, muestra solo la información que verdaderamente aporte
valor ver en pantalla y separa las cuentas para verlas completas por separado, puedes inspirarte en internet para hacer
un restyling completo».

### Panel

**Qué hay ahora.** Cinco destinos (barra inferior en el móvil y menú lateral en escritorio):

| Destino | Qué enseña |
|---|---|
| **Resumen** (`#/inicio`) | La «carrera»: el % de cada cuenta desde su dinero inicial en un mismo gráfico (compara, no suma). Debajo, una columna por cuenta (valor, resultado, hoy, abiertas, cerradas, R medio, caída, barra de su prerregistro, frenos en aviso) y «Requiere atención» |
| **Principal / Agresiva / TMI** (`#/cuenta/<id>`) | La cuenta completa y con el mismo orden en las tres: valor y estado, índice fijo, evolución con la caída «bajo el agua», frenos (lo que falta para que deje de abrir), abiertas (carril stop · entrada · objetivo y, en agresiva y TMI, velas), historial (25 por página), estrategias con su prerregistro, por qué no entra (7 días), en sombra, reglas y, solo en la principal, los controles de siempre (pausar, reanudar, cerrar todo) |
| **Noticias** | Sin cambios (`noticias.js` / `inteligencia.js`) |
| Salud del sistema, Configuración | Sin cambios; en el lateral y al pie del resumen |

La ficha de una operación (`#/operacion/<id>`) y el historial con filtros de la principal (`#/operaciones/historial`)
siguen como estaban.

**Qué se ha desmontado** (vistas borradas; sus rutas redirigen para que un marcador antiguo no quede en blanco):
Actividad, Agresiva y su pestaña TMI (ahora páginas de cuenta), Aprendizaje, Ballenas, Carry, Estrategias y ficha de
estrategia (ahora dentro de cada cuenta), Liga (apagada desde la fase 2), Más, Objetivo y analista, la cinta de eventos
de la cabecera y la tira de contadores. También `modelo_cuenta.js`. Las API siguen (solo lectura); lo que no se ve ya
no se pinta.

**Datos.** `cuentas_panel.py` («sin efecto», en `promocion.ARCHIVOS_SIN_EFECTO`) reúne las tres cuentas en un mismo
modelo; `GET /api/cuenta?id=principal|agresiva|tmi` devuelve una completa y `/api/datos` añade `cuentas` (el resumen de
las tres). Solo lee `panel_datos.json`, el ledger, `registro/curva_valor.jsonl`, `agresiva_estado.json` y
`tmi_estado.json`. La curva de la principal empieza en la curva diaria (CP-M17) y sigue con `historial_saldo`; las
curvas se reducen por tiempo, no por número de puntos, y terminan en la misma cifra que se enseña. En «Por qué no
entra», los rechazos de antes de la fase 3 se juntan con los nuevos del mismo motivo («regla N · …»).

**Estilo.** Fuentes: https://adminlte.io/blog/trading-dashboard-design-examples/,
https://lollypop.design/blog/2026/may/investment-dashboard-ux-design-guide/ y paneles de bots de cripto publicados. Se
tomó lo común: oscuro por defecto, el color solo con significado, la curva con su caída como pieza central, cifras
compactas y las posiciones abiertas con su resultado. Cada cuenta tiene una bandera de color que la identifica en todo
el panel (principal cobalto, agresiva fucsia, TMI lavanda); verde gana, rojo pierde, ámbar avisa, y lo hipotético
(sombra) va en gris con trazo discontinuo. Cifras y títulos en Bahnschrift (viene con Windows), texto en la sans del
sistema. Tema claro con el botón del sol. Sin recursos externos (CSP).

**Backend que cambia para el panel:**
- `bot.py`: en simulado con `reglas_simples`, `panel_datos.limites` ya no lleva `operaciones_hoy` (no se aplica y la
  portada lo enseñaba).
- `panel.py`: `cuenta_completa`, `resumen_cuentas` y la ruta `/api/cuenta`.

### Veredicto de los prerregistros (lo que faltaba de la fase 2)

`preregistro.estado_vivo` ya calcula las dos comprobaciones que quedaban sin dato:
- **> 0 con costes al doble:** cada operación guarda sus costes en R al cerrarse (`preregistro.costes_r`: comisiones +
  funding PAGADO, sobre 1 R; el cobrado no cuenta). Principal: `gestor` → `Memoria.cerrar_real(costes_r=)`. Agresiva:
  la fila cerrada guarda `riesgo_usd`. TMI: ya tenía comisiones, funding y riesgo.
- **Mejor que su referencia:** principal, el mercado en el mismo lado y fechas con los mismos costes
  (`preregistro.referencia_mercado` → `liga.referencia_mercado_r`, velas de 1 h archivadas); agresiva, el R medio de
  las señales de la regla base sin filtros (eventos `referencia_cerrada`) abiertas en la ventana de la muestra (≥ 30);
  TMI, no operar (R = 0).
Las referencias solo se leen al completar la muestra. Si a una operación le falta el dato, esa comprobación queda sin
decidir y el veredicto es «incompleto» (nunca «funciona»). Las operaciones cerradas antes de este cambio no tienen
`costes_r`: hoy no hay ninguna en la muestra (empezó el 18/12 a las 00:00 UTC).

**Al aplicar** (necesita el permiso de Roberto): fusión a la carpeta del bot, `/aplicarconfig` (cambia `bot.py`,
`gestor.py` y `aprendizaje.py`; no hay cambios de configuración), reiniciar la agresiva y el TMI (cambian
`agresiva/cuenta.py`, `agresiva/motor.py` y `agresiva/tmi/vivo.py`; sus vigilantes los relanzan) y reiniciar el panel.
Cambia la huella de código (bot, gestor, aprendizaje, preregistro): la evidencia para promoción empieza de nuevo. Los
prerregistros no cambian de huella. La liga está apagada, así que tocar la agresiva no reinicia ninguna muestra.

**Aplicado el 18/12/2026** (Roberto: «Si hazlo»), entre las 09:05 y las 09:08 UTC, sin posiciones abiertas en ninguna
cuenta: la carpeta del bot avanzó a `1e6e646` (avance directo; ningún archivo local tocado por la fusión);
`/aplicarconfig` reinició el bot a la primera (09:05); los motores de la agresiva y del TMI se pararon y sus vigilantes
los relanzaron (09:07); panel reiniciado (09:07, responde 200 en `/` y en `/api/cuenta` de las tres). Comprobado:
simulado y sin bloqueos, `limites` ya sin `operaciones_hoy`, los cuatro prerregistros «acumulando» (TMI 2/150) y el
resumen nuevo con datos en vivo.

## 17. Fase 4, primera parte: lo que ya no usa nadie (18/12/2026, rama `desarrollo/fase4-limpieza`)

Roberto: «Deja pausado el carry pero sigue con lo demás que me has dicho». El carry no se toca.

La fase 4 tiene dos partes de riesgo muy distinto:

- **Primera parte, hecha ahora:** quitar lo que ya no usa ninguna pantalla ni ningún proceso. No cambia ninguna
  decisión del bot (solo `panel.py`, el frontal, `promocion.py` y archivos que nadie importaba). Como `promocion.py`
  está en la huella (solo cambia su lista de archivos «sin efecto»), la huella de código cambia una vez más; hoy no
  hay nada promovible. Pruebas: 1842 OK.
  - **Panel:** fuera 12 rutas de la API que no llamaba ninguna pantalla tras el panel de tres cuentas (`/api/objetivo`,
    `/api/ampliaciones`, `/api/vias`, `/api/piloto`, `/api/agresiva`, `/api/liga`, `/api/carry`, `/api/feed`,
    `/api/feed/tipos`, `/api/feed/stream` (SSE), `/api/laboratorio` y `/api/caso`) y las funciones que solo servían a
    ellas. Menos superficie expuesta por el túnel.
  - **Operaciones:** la pestaña «Diagnóstico» (por vía, ampliaciones, réplica del piloto, proceso) pasa a una sola,
    «Ejecución» (la nota de proceso: deslizamiento, stop verificado, costes en R). Las vías ya son todas
    «configuración», la piramidación está apagada y el real queda lejos.
  - **Módulos borrados** (siguen en la historia de git): `replica_piloto.py`, `analista_ia.py` (archivado desde P01),
    `coinglass.py` (no lo importaba nadie) y la carpeta `copias/` (código de antes de la auditoría del 28/10).
    Con sus pruebas.
- **Segunda parte, al cumplirse las 4 semanas estables (hacia el 15/01/2027):** archivar en `archivo/complejo` lo que
  está apagado pero sigue cableado en el código que decide: liga (`liga*.py`, `referencias.py`), cerebro y memoria
  (`cerebro*.py`, `mercado_unificado.py`), ballenas (`ballenas.py`, `seleccion.py`), contexto de Binance y Bybit
  (`contexto_externo.py`), investigación nocturna, cartera de funding y piramidación. Son ~4 400 líneas de módulos más
  sus ramas en `bot.py`, `gestor.py`, `laboratorio.py` y `promocion.py`. Cambia la huella de código y toca el bucle del
  bot, así que se hace cuando haya 4 semanas de funcionamiento estable que comparar, como dice el §8.

**Al aplicar** (necesita el permiso de Roberto): fusión a la carpeta del bot, `/aplicarconfig` (por `promocion.py`) y
reiniciar el panel. La agresiva y el TMI no cambian.

**Aplicada el 18/12/2026** (Roberto: «Si»): con 0 posiciones abiertas en las tres cuentas, avance rápido de `main` a
`7e77a97`, `/aplicarconfig` a las 13:50 UTC (el bot volvió a las 13:51, en simulado y sin bloqueos) y panel
reiniciado. Comprobado: `/`, `/api/cuenta` de las tres cuentas y `/api/proceso` responden 200; `/api/piloto` y
`/api/liga` dan 404; la pestaña «Ejecución» de Operaciones carga con datos y sin errores en la consola; agresiva y TMI
siguen escribiendo su estado; ningún error nuevo en `bot.log`.
