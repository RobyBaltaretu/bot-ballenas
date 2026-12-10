# Informe 1B: cuenta agresiva y The Mathematical Indicator (auditor 1)

Auditoría integral de diciembre de 2026. Repositorio `bot-ballenas`, commit auditado `8c7a665` (en el HEAD de trabajo,
`5424e6e`, la carpeta `agresiva/` es idéntica: comprobado con `git diff 8c7a665 HEAD -- agresiva/`, sin salida). Pine de
referencia: `roan-maverick/tradingview-mathematical-indicator`, commit `8a53719`, `mathematical-indicator.pine` (1 444
líneas).

Todo es SIMULADO. No se ha enviado ninguna orden. La única red usada ha sido `POST /info` público de Hyperliquid
(velas de 15 min) y búsquedas web; Binance devolvió «restricted location» y no se usó en vivo. El código del bot solo se
ejecutó desde copias privadas o con scripts propios que leen archivos.

Etiquetas de evidencia: **[R]** reproducido por mí con un script, **[E]** análisis estático (lectura de código),
**[P]** evidencia parcial, **[H]** hipótesis.


---

## 1. Resumen ejecutivo

**Veredicto: ni la agresiva v5 ni el TMI tienen ventaja después de costes. El riesgo del 5 % de la agresiva lleva a la
quiebra casi segura en meses. Todo es simulado: el impacto es de información, no de dinero. Ninguno de los dos debe
acercarse a real.**

1. **Paridad del TMI Pine ↔ Python** [R].
   - Mi implementación independiente, escrita desde el Pine sin importar `agresiva/tmi`, coincide con la capa A del bot
     en **10 267 de 10 267 operaciones** (190 monedas, 2023–2026): horas, precios, R y motivo.
   - Las mutaciones (cambiar `zoneMove`, `proxAtr`, `mergeAtr` o el horario de verano) sí producen diferencias: la
     comprobación tiene poder.
   - **La paridad con TradingView no está demostrada** (A1-G-114): falta un export. `paridad.py` nunca se ha ejecutado.
2. **El TMI decide con la vela cerrada si la mecha fue antes que la rotura** (A1-G-101, P2).
   - La R «del indicador», −0,13 (t −5,1), no es ejecutable.
   - La capa B ejecutable da −0,49 R, con la mitad de las operaciones divergentes y 2 quiebras.
   - La réplica es fiel: el problema es del indicador.
3. **Agresiva v5: sin ventaja neta** (A1-G-105, P2) [R]. Mi backtest independiente (14 710 señales v5, 2023–2026):
   - neto −0,033 R (IC por días −0,054 … −0,013);
   - bruto +0,032 R, que no cubre ≈ 0,065 R de costes;
   - negativa en 2025 y 2026;
   - en el universo que se opera de verdad (9 monedas de Hyperliquid), −0,055 R y ni siquiera ventaja bruta
     (A1-G-106).
   - El lado contrario da lo mismo que la señal: la ruptura aporta momento de movimiento, no dirección.
   - La salida actual es la mejor de las probadas.
   - Los filtros v4/v5 reducen la pérdida unas 4 veces, pero el walk-forward no da resultado positivo en ningún año
     (A1-G-109).
4. **En vivo** (125 señales, 25/11–08/12) [R]:
   - agresiva +13,66 $ y gemela +30,83 $, todo inconcluyente (IC del R medio entre −0,13 y +0,22);
   - las comisiones son el 80 % del bruto de la agresiva;
   - la latencia (≈ 6 s) y el deslizamiento (+0,013 R) no explican nada;
   - 35 de 45 pérdidas son rupturas que no siguieron;
   - la v5 tiene 42 operaciones, +0,026 R (inconcluyente). El TMI en vivo, 0 operaciones.
5. **Riesgo** (A1-G-113, P3, urgencia antes de real):
   - con un 5 % por operación, el Monte Carlo da 43 % de quiebra a 90 días y 98,7 % a 365;
   - incluso con R = 0, 69 % a un año;
   - mi cuenta histórica quiebra en 2024, 2025 y 2026 en 110–189 días;
   - con `maxLeverage` 20 (SOL, XRP), la liquidación (≈ 2,56 %) puede llegar antes que un stop del 2,56–3 %
     (A1-G-111, P3; 0 casos en vivo).
6. **Controles**: la gemela solo controla el tamaño y las piernas de referencia los filtros. Falta un control de
   dirección y de entrada al azar sin condicionar, que he hecho yo (A1-G-107).
7. **Lo que está bien**:
   - fórmula de liquidación y rescate como la documentación de Hyperliquid;
   - funding real;
   - entrada con libro real;
   - universo del backtest sin mirar el futuro;
   - el repositorio no exagera («pierde menos, NO gana»).

**Avisos de método sobre mi propio trabajo**:

- Dos de mis controles de entrada aleatoria estaban sesgados («mismo día» y «7 días previos»). Los dejo documentados y
  uso uno limpio.
- Mi primer walk-forward elegía los filtros por separado. Lo rehice eligiéndolos juntos.
- Atribuí por error a arXiv 1904.00890 una conclusión sobre costes. Corregido en el apartado 7.

---

## 2. The Mathematical Indicator: paridad Pine ↔ Python

### 2.1 Método

1. He leído el Pine entero (líneas 1–1 444) y los nueve módulos de `agresiva/tmi/` (`__init__`, `preset`, `pine`,
   `indicador`, `ejecucion`, `vivo`, `analista`, `historia`, `paridad`) línea a línea [E].
2. He escrito **mi propia implementación de la capa teórica** (`scripts/1B_tmi_independiente.py`, ≈ 450 líneas). La
   escribí desde el Pine, sin importar ni copiar `agresiva/tmi`, y con otra estructura:
   - marcos superiores precalculados por grupos UTC;
   - `f_clean` en un vector aparte;
   - sesiones con `zoneinfo`.
3. La he ejecutado sobre **las 190 monedas** del backtest del bot (velas de 15 min de Binance, 2023-01-01 → 2026-12-05,
   las mismas del backtest) y he comparado operación a operación con `ops_a` del backtest completo
   (`scratchpad/tmi/tmi_historia.json`). Compara: clave (hora de la vela de ruptura, lado), hora de entrada y de
   salida, precios de entrada, stop y salida, R y motivo. Script: `scripts/1B_comparar_paridad.py`.
4. Control de que la comparación tiene poder (`scripts/1B_mutaciones_paridad.py`): altero a propósito una regla en MI
   implementación y compruebo que deja de coincidir.
5. Sensibilidad a lo que la documentación de TradingView no fija:
   - empates de `ta.pivothigh/low`;
   - horario de verano;
   - respaldo `ZonaFija` del bot para Windows sin `tzdata`.

### 2.2 Resultado de la comprobación independiente [R]

| Prueba | Resultado |
|---|---|
| 190 monedas, toda la historia (`resultados/1B_paridad_tmi_190.json`) | **10 267 de 10 267** operaciones idénticas; 0 solo en el bot, 0 solo en mi implementación, 0 con algún campo distinto (horas, precios, R, motivo) |
| Empate de pivote «estricto» en lugar de «gana el más nuevo», 20 monedas (`1B_paridad_tmi_empate_estricto.json`) | 1 746 de 1 746 idénticas: la regla de empate no cambia ninguna operación en estos datos |
| Mutación `zoneMove = 1,4` (4 monedas) | 315 de 319 coinciden: el comparador detecta el cambio |
| Mutación `proxAtr = 0,30` | 301 de 319 |
| Mutación `mergeAtr = 0,10` | 312 de 319 |
| Mutación «sesiones en UTC fijo, sin horario de verano» | 195 de 319: el horario de verano importa mucho, y el bot lo aplica igual que `zoneinfo` |
| Mutación `maxWait = 5` | 319 de 319: en estas 4 monedas ninguna orden se llenó justo en la 6.ª vela (no es un fallo del comparador) |
| `ZonaFija` (respaldo de `pine.py`) frente a `zoneinfo`, 1 462 días 2023–2026, 3 sesiones (`1B_zonafija_vs_zoneinfo.py`) | 0 ventanas distintas |

**Conclusión:** la capa A del bot es una transliteración fiel del Pine **tal y como lo leo yo**, de forma independiente
y sobre datos reales. Las dos implementaciones salen del mismo texto, así que esto **no demuestra la paridad con
TradingView**. Lo que queda sin demostrar está en el apartado 2.4.

### 2.3 Matriz de paridad propia (Pine → bot → mi comprobación)

Estado: **OK-R** = idéntico en la prueba independiente de 10 267 operaciones; **OK-E** = coincide en lectura (no afecta a
las operaciones o no se puede medir con velas); **DIF** = diferencia.

| Bloque del Pine (líneas) | Semántica | Bot (`agresiva/tmi/…`) | Mi implementación | Estado |
|---|---|---|---|---|
| Entradas y preset (87–164) | Valores ORIGINAL literales; `bufTicks` 0, `exitPlan` EX_LEVEL, `tieMode` TIE_STORY | `preset.py` | dict `P` copiado del .pine | OK-E (sin diferencias) |
| `f_inSess` (429–430), sesiones (730–736) | `time(tf, "HHMM-HHMM", tz)`; sin días = los 7 días en v5/v6 (fuente G1); Asia > Lon > NY > NYSE > Pow; NY y Pow apagadas | `pine.Sesiones`, `ZonaFija` | `en_sesion` con `zoneinfo` | OK-R |
| `f_isNew` (434–435) y `f_htf` con `request.security(…[1], lookahead_on)` (373–379, 454–458) | Vela HTF CERRADA anterior; «nuevo» en la primera vela del periodo | `indicador.serie_nueva`, `alimentar`, `_cerrar` | `HTF.prev`, `HTF.nuevo` | OK-R |
| `wStair` (458), `f_stairPrev` | Escalera de la semana cerrada anterior (lunes 00:00 UTC) | `pine.inicio_tf` | `grupo("W")` | OK-R |
| `ta.atr` (441) y `f_htf.a` | `rma(tr)` con semilla SMA de 14 | `pine.atr_paso` | `atr_series` | OK-R |
| `f_bodyPiv` (334–350) | Giro de cuerpos de n velas a cada lado, incluida la vela actual | `pine.giro_cuerpo` | `body_piv` | OK-R |
| `f_stair` + `ta.pivothigh/low` (353–367) | Empate no documentado | `pine.pivote_alto/bajo` («gana el más nuevo») | `pivot(..., empate)` | OK-R con los dos criterios de empate (20 monedas) |
| `f_clean` (383–420) y `f_cleanPrev` (422–427), `zTf` = gráfico (459–460) | Zona de la vela j añadida en j+1 | `_limpia_paso` | vector `zclean[i-1]` | OK-R |
| Niveles: `f_trimLevels`, `f_checkLevels`, `f_addLevel`, `f_messZones`, `f_feed` (515–615) | Orden D(0) → 4H(1) → 1H(2) → [15 omitido en gráfico de 15] → gráfico(4); `messZones` solo con tfc 1–3 | `Indicador._trim/_check/_add/_mess/_feed` | `trim/check/add/feed` | OK-R |
| Zonas (666–685), `f_inZone` sin dirección | 8 zonas, incluidas las inactivas | `paso`, `in_zone` | `zones`, `in_zone` | OK-R |
| STORY: `dDir/hDir`, `f_dailyMap`, `f_resolve` (690–722) | Techos diarios también por debajo del precio (`px >= price − prox`) | `_daily_map`, `_resolve` | bloque «story» | OK-R |
| `preRan` (725–727), `sMode` (763–774) | PULLBACK si el 4H previo ya corrió a favor | `paso` | ídem | OK-R |
| Bloqueo techo/suelo diario (759–790) | Hasta el día UTC siguiente | `paso` | ídem | OK-R |
| STRAT: `f_findRange` (799–820), `strongC` (840) | Gana el rango válido más ancho; `break` si la altura > 4 ATR | `_find_range` | `find_range` | OK-R |
| `f_liqGrab` (823–834) | Solo informativo | `_liq_grab` | no implementado (no cambia operaciones) | OK-E |
| Armado (908–962): `sizeOk`, `pbOk`, `blkOk`, `zOk` | Disparo = máximo/mínimo de la vela de ruptura | `paso` | ídem | OK-R |
| Orden stop (965–1044): rubber band, nipple wick, vuelta dentro del rango, caducidad de 6 velas, llenado `max(open, trig)`, stop a la vela de ruptura, objetivo (`f_nextLevel` más allá de 1R − 0,02R, tope 3R), `preLvl`, cierre más allá del stop en la misma vela | — | `paso` | ídem | OK-R |
| Cancelación (1046–1049) | — | `paso` | ídem | OK-R |
| Gestión (1068–1109): stop/BE con `min(open, sP)`, parcial 50 % en 1R, BE por nivel previo, objetivo, «too fast», tiempo `time_close − eT ≥ 240 min` | — | `paso` | ídem | OK-R |
| `exitR` (1121–1139) | `parcial + resto × (salida − entrada) × lado / riesgo` | `paso` | ídem | OK-R |
| Paquete JSON (1194–1247) | Esquema del paquete | `Indicador.paquete` | no comprobado byte a byte | OK-E (lectura; no influye en operaciones) |
| Panel y dibujos (1249–1444) | Solo presentación | panel del bot | — | fuera de alcance de operaciones |
| `barstate.isconfirmed` (443) | En histórico siempre true; en tiempo real solo al cierre | velas CERRADAS (`vivo.py`) | velas cerradas | OK-E |
| Datos de marcos superiores | TradingView usa velas D/4H/1H/W nativas de la bolsa y TODA su historia | agregadas de las de 15 min; historia desde 2023-01-01 (backtest) o ~400 días (vivo) | ídem | **DIF [E/H]**: ver 2.4 |

### 2.4 Lo que la comprobación NO demuestra (paridad con TradingView)

1. **No hay ninguna comparación con TradingView** [E]. `agresiva/tmi/paridad.py` está escrito, pero nunca se ha
   ejecutado contra un export real (no hay CSV en el repositorio). `audit/agresiva/tmi/PARIDAD.md` lo reconoce.
   Mi prueba compara dos lecturas en Python del mismo Pine.
2. **Calentamiento e historia** [E/H]:
   - el backtest empieza los datos el 2023-01-01 y opera desde el 2023-03-01;
   - la escalera semanal necesita dos pivotes altos y dos bajos de 2 velas (≈ 10–20 semanas), así que en los primeros
     meses `wStair` es `na` y el STORY usa la escalera diaria;
   - TradingView tendría toda la historia de la moneda;
   - en vivo (`vivo.py`) la siembra es de ~400 velas diarias de Hyperliquid y el repaso de 15 min empieza un lunes
     dentro de las últimas 4 800 velas (~50 días): los niveles de 15 min/1 h anteriores no existen.

   El efecto se limita porque `f_trimLevels` solo guarda 3 niveles no rotos por marco y lado, pero no está medido
   contra TradingView.
3. **Velas de marcos superiores agregadas** [H]: con velas de 15 min completas, D/4H/1H agregadas deberían coincidir con
   las nativas (cortes en 00:00 UTC). Si faltan velas de 15 min, no coinciden. No lo he medido.
4. **Empates de pivote** [R parcial]: no he encontrado la regla documentada (fuente G9). En 20 monedas los dos
   criterios dan las mismas operaciones; el riesgo es bajo.

### 2.5 Semántica temporal e intrabar: el Pine «mira dentro de la vela» [R][E]

- El Pine decide al **cierre** de la vela (`cf`) si la mecha de «rubber band» llegó ANTES de romper el disparo
  (`dipFirst = wickSeen or (wickNow and open < trig)`, línea 970). Con una sola vela que tiene mecha y rotura, da por
  hecho que la mecha fue primero.
- Una orden stop real se llena durante la vela, antes de saber si la vela acabará siendo «nipple wick»
  (rotura sin mecha previa → el Pine cancela).
- Por tanto, el registro del propio indicador (y la capa A del bot) cuenta operaciones con información que no existía
  al llenarse la orden. No es un fallo de la réplica: es la definición del Pine.

Cuantificación con el backtest del bot (`tmi_historia.json`, sin rehacer) [P]:

| Medida | Valor |
|---|---|
| Capa A (teórica) | 1 546 operaciones en el universo, −0,129 R (t −5,1) |
| Capa B «al_armar»: operaciones | 2 769 |
| … de ellas divergentes (llenadas por la orden y canceladas después por el Pine; se cierran a mercado) | **1 381** (1 171 cerradas a mercado como `cierre_divergente`) |
| Capa B | −0,49 R, −420 $, 2 quiebras |
| Capa B «tras_mecha» (la orden solo se pone tras ver la mecha) | 150 operaciones, −0,318 R (IC95 −0,48 … −0,15) |

La mitad de las ejecuciones de la capa B son operaciones que el indicador nunca habría registrado. Las cifras del
panel del Pine sobrestiman lo que se puede ejecutar. Hallazgo **A1-G-101**.

### 2.6 Otras observaciones del TMI

- **Capa B sin liquidación** [R]: `ejecucion._tamano` baja el apalancamiento mientras `0,8/apal ≤ distancia al stop` e
  ignora el margen de mantenimiento de Hyperliquid. Lo he medido en las 2 769 operaciones de la capa B, en el peor caso
  (máximo de la moneda = apalancamiento usado, mmr = 1/(2·apal)): **0** con el stop más allá de la liquidación (la
  distancia del stop tiene p99 2,5 % y máximo 6,8 %, frente al 5 % a 10×). El comentario del código engaña, pero hoy
  no tiene efecto. Hallazgo **A1-G-102** (P3).
- **Métrica `caida_max_pct` de 182,8 %** [E]: `informe_b` la calcula sobre la curva acumulada con reinicios tras quiebra,
  así que pasa del 100 %. Es engañosa (P3). Hallazgo **A1-G-103**.
- **Analista determinista** [E]: `rr_objetivo` mide el RR desde el cierre con el techo siguiente, no desde 1R. Las
  «divergencias» del analista son en parte un artefacto de esa medida (P3). Hallazgo **A1-G-104**.
- **TMI en vivo** [P]: arrancó el 09/12/2026 ≈ 10:44 UTC, minutos antes de la captura de las evidencias. Llevaba
  **0 operaciones** (los «registros» por moneda del panel son del repaso, que no opera). **Inconcluyente.**
- **Rentabilidad del TMI** [P, datos del bot] y [R, la capa A coincide con mi implementación]:
  - capa A, preset ORIGINAL: −0,129 R (t −5,1) en 2023-03 → 2026-12;
  - por año: 2023 −0,160, 2024 −0,052 (el IC incluye 0), 2025 −0,125;
  - largos −0,188, cortos −0,080;
  - Asia −0,137, Londres −0,103, NYSE −0,164.

  Incluso en la versión teórica, que mira dentro de la vela, el indicador pierde.

---

## 3. Cuenta agresiva: reglas v5

### 3.1 Qué hay hoy (commit `8c7a665`)

- `agresiva/logica.py` (`CFG_DEFECTO`), `cuenta.py` y `motor.py`; `cuenta.VERSION` = 5.
- Solo se opera `ruptura_15m` en **largo** y con **stop ≥ 2 %**.
- `retroceso_15m` está archivada: se detecta y se anota como descartada.
- `giro_15m` está fuera desde la v4.
- Las cifras del backtest citadas aquí son de MI backtest independiente (apartado 5) **[R]**; las de vivo, del
  apartado 4 **[R]**.

### 3.2 Tabla de reglas

Clasificaciones: correcta con evidencia / sin evidencia / redundante / contradictoria / excesivamente restrictiva /
permisiva / incorrecta / perjudicial / pendiente.

| # | Regla (código) | Fórmula | Fundamento declarado | Evidencia propia | Clasificación |
|---|---|---|---|---|---|
| 1 | Señal `ruptura_15m` (`logica._ruptura`, logica.py:142–153) | Cierre > máximo de los altos de las 20 velas previas, volumen ≥ 1,5 × su media, EMA50[i] > EMA50[i−4] (corto simétrico) | Ruptura con volumen a favor de la media (estilo de los canales de señales) | Sin filtros, −0,134 R (186 058 señales, IC por días −0,147 … −0,122). v5 **antes de costes +0,032 R** (IC +0,012 … +0,052) y **después de costes −0,033 R** (IC −0,054 … −0,013). La ventaja bruta (≈ 0,03 R) es menor que los costes (≈ 0,065 R) | **Sin evidencia** de ventaja neta; **perjudicial** con costes |
| 2 | Excluir cortos de ruptura (`excluir_regla_lado`, v4) | `(ruptura_15m, −1)` no se opera | Estudio 2021–2026 del repositorio: cortos −0,10 R | Cortos con stop ≥ 2 %: −0,097 R, negativos 2023–2025 (2026 −0,066, inconcluyente). En vivo +0,10 R (15) y referencias +0,065 R (220): inconcluyente | **Correcta con evidencia** en la historia (reproducida); elegida viendo todo el periodo (sesgo de selección, apartado 5.4) |
| 3 | Stop mínimo para operar 2 % (`stop_min_operar_pct`, v4) | `stop_pct < 2` → descartada | Las comisiones pesan más cuanto más corto es el stop | Largos por banda de stop: < 1,2 % −0,19; 1,2–2 % −0,12; 2–2,5 % −0,056; 2,5–3 % −0,014. Monótono y estable por años. Coste ≈ 0,13 % del nocional ÷ stop % | **Correcta con evidencia** como reductor de costes; **no crea ventaja** (≥ 2,5 % sigue < 0) |
| 4 | Stop 1,5 × ATR14 recortado a [0,8 %, 3 %] (`logica.plan`) | `stop_pct = clamp(1,5·ATR/entrada·100, 0,8, 3)` | Stop por volatilidad con límites | Con la regla 3, el stop real queda entre 2 % y 3 %; en vivo, **30 de 42** operaciones v5 tienen stop = 3,0 (recortado): en la mayoría el stop está **dentro** de 1,5 ATR. El filtro escoge monedas volátiles y el techo les estrecha el stop | **Contradictoria** (regla 3 frente a techo del 3 %); efecto en R no medido aparte [P] |
| 5 | Cinco objetivos 0,5/1/1,5/2/3 R al 20 % y stop a la entrada tras el primero (`logica.avanzar`, `_objetivo`) | Límite a su precio solo si se cruza; stop a la entrada al tocar el objetivo 1 | Estilo de los canales; proteger pronto | Variantes con las mismas entradas (v5): actual −0,033; sin stop a la entrada −0,068; stop a la entrada tras el objetivo 2 −0,066; solo stop y 48 h −0,139. **La salida actual es la mejor de las probadas**. En vivo, el 53 % acaba en `stop_entrada` y 9 de 45 pérdidas son «objetivo 1 cobrado y comisiones mayores que lo cobrado» | **Correcta con evidencia** (frente a las alternativas probadas); no convierte la señal en ganadora |
| 6 | Cierre a las 48 h (`horas_max`) | Cierre a mercado | Limitar el tiempo | 0 cierres por tiempo en vivo; con 5 objetivos y el stop en la entrada casi nunca se llega | **Redundante** en la práctica |
| 7 | Riesgo fijo 5 % hasta el stop (`riesgo_pct`, `tamano_agresiva`) | Nocional = 5 % del saldo / (stop % + 2 × 0,045 %); el apalancamiento solo decide el margen | Ver con números si el estilo de los canales es viable | Con R medio −0,033 y ≈ 6–7 operaciones al día (backtest: 11,7 señales v5 al día y 6,6 operaciones al día con el cupo de 3; vivo: ≈ 6), la ruina es casi segura: Monte Carlo por días 43 % de quiebra a 90 días y 98,7 % a 365 (apartado 6); incluso con R = 0 exacto, 69 % a 365 días | **Perjudicial** para la cuenta (es el objeto del experimento: medirlo es legítimo en simulado) |
| 8 | Apalancamiento 20 recortado al máximo de la moneda y a sus tramos (`apal_tramos`) | `min(20, maxLeverage, tramo)` | Copiar el estilo | Solo importa para el margen y la liquidación. Con `maxLeverage` 20 (SOL, XRP), la liquidación queda a ≈ 2,56 % y un stop entre 2,56 % y 3 % llega después: **liquidación antes que el stop** posible. En vivo, 0 casos (los stops v5 de SOL fueron ≈ 2,0 %) | **Permisiva** (no comprueba liq frente al stop), impacto bajo; P3 |
| 9 | Margen ≤ 30 % por operación y ≤ 90 % en total; máximo 3 abiertas (`cuenta.abrir`) | Recorta el tamaño si no cabe | Limitar la exposición | 182 señales descartadas por «sin hueco» desde la v5; el cupo elige por orden de llegada (orden del universo por volumen), no por calidad | **Correcta** como límite; sin evidencia de efecto sobre R |
| 10 | Frenos: 15 % diario, pausa de 24 h al −50 % (una vez), quiebra < 10 % (`cuenta.frenos`) | Solo impiden entradas nuevas | Cortar rachas | El estudio del repositorio y mi análisis no ven que las operaciones tras varios stops rindan peor; con R < 0 los frenos solo retrasan la quiebra. En vivo, 2 frenos diarios y 12 señales sin pierna agresiva | **Sin evidencia** de que mejoren R; correctos como protección operativa |
| 11 | Universo: 25 monedas con `dayNtlVlm` de Hyperliquid ≥ 20 M$, cada 6 h (`motor._leer_mercado`) | — | Liquidez | En vivo **9 monedas**. El backtest del repositorio usa las 20 de más volumen de **Binance**, y el mío por defecto las 25 de Binance; con el universo de Hyperliquid ver el apartado 5.3 | **Contradictoria con el backtest** (no mide el mismo universo) → hallazgo A1-G-106 |
| 12 | Entrada (`cuenta.abrir` + `motor.barrer`) | Barrido del libro L2 de Hyperliquid ≈ 3–12 s tras el cierre | — | Deslizamiento medio +0,012 R frente a la señal y +0,013 R frente a la apertura siguiente; backtest: apertura + 0,05 % | **Correcta**: el supuesto del backtest es razonable |
| 13 | Vela de disparo (`logica.vela_disparo`) | Extremo en contra = el MENOS extremo de la vela de 1 min de Hyperliquid y la de Binance | Aproximar el precio de marca | Si hay diferencia de base persistente entre las dos bolsas, los stops de un lado se disparan de menos. No medible desde aquí (Binance bloqueado) | **Pendiente** [H] |
| 14 | Liquidación por el libro con margen sobrante y rescate < 2/3 del mantenimiento (`_liquidar`, `_rescate`, `precio_liquidacion`) | Fórmula de Hyperliquid | Documentación de Hyperliquid | Fórmula comprobada algebraicamente (apartado 6) y contra la documentación (fuente G4) | **Correcta con evidencia** |
| 15 | Funding cada hora dentro del margen aislado (`aplicar_funding`) | Mueve la liquidación | Como Hyperliquid | −0,43 $ en 113 piernas: inmaterial | **Correcta** |
| 16 | Gemela 2 % y ≤ 5× (control) | Mismas señales | Separar señal de apalancamiento | Mismas entradas, stops y objetivos: la R por señal es idéntica (v5: +0,026 en las dos). Solo separa el efecto del tamaño y de los frenos, no la calidad de la señal | **Redundante** como control de la señal; útil solo para el tamaño |
| 17 | Piernas de referencia (ruptura sin filtros, 1×, 1 000 $) | Solo miden | Medir lo que aportan los filtros | 350 casos desde la v5: mejora +0,017 R (t 0,38). Es el control adecuado para los filtros. **No hay control de dirección ni de momento** (dirección al azar, entrada al azar) | **Correcta**, pero incompleta como control (A1-G-107) |
| 18 | `retroceso_15m` archivada (v5) | Detectada y descartada | 24 operaciones en vivo con −40,5 $ | Decisión con n = 24 (inconcluyente); el estudio del repositorio ya la daba por perdedora en largos | Decisión **sin evidencia estadística** en vivo; inocua (solo apaga) |

### 3.3 Lectura de conjunto

- Las reglas v5 son una cadena de filtros sobre una señal que **no tiene ventaja neta de costes**:
  - +0,03 R antes de costes;
  - −0,03 R después;
  - negativa en 2025 y 2026 con IC por días por debajo de 0.
- Los filtros (stop ≥ 2 %, solo largos) reducen la pérdida unas 4 veces, pero no la convierten en ganancia.
- La salida actual es la mejor de las que he probado.
- Con un riesgo del 5 %, el experimento acaba en quiebra con probabilidad muy alta en meses (apartado 6). Coincide con
  la conclusión del propio estudio del repositorio («pierde menos, NO gana»).

---

## 4. Operaciones en vivo (simulado): agresiva, gemela y TMI

### 4.1 Fuentes y reconstrucción [R]

- `registro/agresiva.jsonl` del repositorio cubre del 25/11 al 29/11/2026 y tiene 71 `senal_cerrada`.
- `evidencias/vivo_20261209T1050Z/api_agresiva.json.gz` tiene las 100 últimas cerradas (del 26/11 al 08/12).
- Las dos fuentes se solapan en 46, así que la unión da **125 señales cerradas**: 113 piernas agresivas (12 abrieron
  solo la gemela) y 125 gemelas.
- He descargado velas públicas de 15 min de Hyperliquid (`scripts/1B_bajar_hl15.py`) para medir latencia, MAE y MFE.
- Script: `scripts/1B_vivo_agresiva.py`. Resultado fila a fila: `resultados/1B_vivo_agresiva.json`.
- Los criterios se escribieron en el docstring del script antes de calcular.

### 4.2 Resultados por cuenta [R]

| | Agresiva | Gemela |
|---|---|---|
| Piernas | 113 | 125 |
| Neto | +13,66 $ (+5,9 %) | +30,83 $ (+13,3 %) |
| Bruto (sin comisiones ni funding) | +71,44 $ | +61,14 $ |
| Comisiones | 57,35 $ (80 % del bruto) | 29,64 $ |
| R medio neto (IC95 t) | +0,042 (−0,13 … +0,22) | +0,058 (−0,11 … +0,23) |
| IC95 bootstrap por días (15 días) | −0,20 … +0,23 | −0,12 … +0,23 |
| R medio bruto | +0,094 | +0,112 |
| Coste medio | 0,052 R por operación | 0,053 R |
| Acierto / PF | 60,2 % / 1,12 | 61,6 % / 1,17 |
| Racha perdedora máxima | 7 | 5 |
| Pico y caída máxima (panel) | 330,19 $ y −30,4 % | 293,95 $ y −14,8 % |
| Desviación del rendimiento diario | ≈ 15 % al día | ≈ 6 % al día |
| Sharpe / Sortino / Calmar anualizados (15 días) | 1,8 / 3,4 / 13,6 | 3,1 / 6,4 / 238 |
| **Lectura** | **inconcluyente** | **inconcluyente** |

- Con 15 días, el error típico del Sharpe anualizado es de ≈ √(365/15) ≈ 4,9. Las tres ratios no significan nada:
  las doy solo porque el encargo las pide.
- La agresiva gana menos que la gemela con 2,5 veces más riesgo, por tres motivos:
  - 12 señales sin pierna agresiva, por los dos frenos diarios del 15 %;
  - un camino peor por el interés compuesto con caídas;
  - comisiones el doble de grandes.

### 4.3 Por versión de las reglas y por regla y lado [R]

R medio por pierna. Todas las celdas son **inconcluyentes** (IC95 que cruza 0 o n < 30).

| Grupo | n agresiva | R agresiva | n gemela | R gemela |
|---|---|---|---|---|
| v1 (antes del 25/11 17:30) | 3 | +1,16 | 3 | +1,16 |
| v2 | 57 | −0,011 | 66 | +0,021 |
| v3 (2,5 h) | 0 | — | 2 | −0,53 |
| v4 | 11 | +0,073 | 12 | +0,195 |
| **v5 (vigente: rupturas largas, stop ≥ 2 %)** | **42** | **+0,026 (IC −0,26 … +0,31; 7 días)** | 42 | +0,026 |
| `ruptura_15m` largo | 61 | +0,118 | 62 | +0,141 |
| `ruptura_15m` corto (excluido desde v4) | 15 | +0,103 | 19 | +0,083 |
| `retroceso_15m` largo | 8 | −0,532 (t −2,3) | 9 | −0,472 |
| `retroceso_15m` corto (archivado en v5) | 16 | −0,011 | 20 | −0,046 |
| `giro_15m` (fuera desde v4) | 13 | +0,034 | 15 | +0,137 |

- La v5 se decidió (apagar `retroceso_15m`) con **24 operaciones en vivo** de esa regla.
- En vivo, los cortos de ruptura, que la v4 excluye, iban +0,10 R (15).
- Ninguna de las dos decisiones tiene apoyo estadístico en vivo.
- Las piernas de referencia del motor desde la v5 (350 rupturas sin filtros, panel → `sombra`) dicen lo mismo:
  - base −0,029 R (t −0,62);
  - las que pasan los filtros v5, −0,109 R (40, t −0,8);
  - «lado excluido» (cortos), **+0,065 R** (220, t 1,1);
  - «stop corto», −0,222 R (90, t −2,4);
  - mejora de la política frente a la base, +0,017 R (t 0,38; IC90 −0,056 … +0,089).

  Es decir, en vivo el filtro de stop corto parece acertar y el de excluir cortos parece ir en contra; nada es
  concluyente.

### 4.4 Latencia, deslizamiento y salidas [R]

- **Latencia** (de la hora de apertura de la pierna al cierre de la vela de la señal): media 6,0 s, entre 2,7 y 11,8 s.
  El universo real tiene solo **9 monedas**, porque `volumen_min_usd` 20 M$ se mide con el volumen de Hyperliquid
  (`dayNtlVlm`). Con 3 s entre monedas, el barrido tarda ≈ 27 s.
- **Precio de la señal** = cierre de la vela de 15 min de Hyperliquid en 125 de 125 casos.
- **Deslizamiento de entrada** frente a esa señal:
  - media +0,012 R (IC −0,02 … +0,05), mediana ≈ 0;
  - p90 0,17 R y máximo 0,67 R (ZEC +1,6 % y STRK +0,8 %, con el precio moviéndose en los primeros segundos de la
    vela).

  Frente a la apertura de la vela siguiente (lo que supone el backtest): +0,013 R. **La latencia no explica el
  resultado.**
- **Llenados imposibles**: 1 de 125 entradas queda fuera del rango de la vela de Hyperliquid (WLFI, un 0,02 % por
  debajo del mínimo, dentro del deslizamiento modelado). No es material.
- **Salidas de la agresiva**: 60 `stop_entrada` (53 %), 36 `stop`, 17 con los cinco objetivos. 0 liquidaciones,
  0 cierres por tiempo.

### 4.5 Causas de las pérdidas (45 piernas agresivas con R < 0) [R]

| Clase (fijada antes de mirar) | Piernas |
|---|---|
| Stop sin llegar al objetivo 1 y con MFE < 0,5 R: **la señal no avanzó** | 35 |
| Stop en la entrada tras el objetivo 1: las comisiones superan el 20 % cobrado a 0,5 R | 9 |
| Stop sin objetivo 1 con MFE ≥ 0,5 R en la vela de 15 min de Hyperliquid (la vela de disparo o el orden de los minutos lo explican) | 1 |
| Entrada tardía decisiva (deslizamiento > 0,25 R y sin él la pierna habría acabado ≥ 0) | 0 |

La pérdida típica es una ruptura que no sigue. No es un problema de ejecución.

- La estructura de salida (stop a la entrada tras 0,5 R) convierte en ≈ 0 R la mitad de las operaciones.
- El 20 % cobrado en el objetivo 1 vale +0,1 R bruto. Las comisiones de ida y vuelta, ≈ 0,05 R por operación, se
  llevan la mitad.

### 4.6 Señales descartadas

| Fuente | Motivo | Señales |
|---|---|---|
| Registro del repositorio (25–29/11) | sin hueco (3 abiertas) | 178 |
| Registro del repositorio (25–29/11) | patrón perdedor | 17 |
| Panel (09/12, desde la v5) | regla archivada | 422 |
| Panel (09/12, desde la v5) | stop corto | 210 |
| Panel (09/12, desde la v5) | sin hueco | 182 |

- El cupo de 3 descarta por orden de llegada (orden del universo por volumen), no por calidad.
- El resultado de las descartadas por filtro lo miden las piernas de referencia (apartado 4.3).
- No he podido simular aparte las 182 «sin hueco»: el panel solo guarda las 20 últimas descartadas con detalle.

### 4.7 TMI en vivo

- **0 operaciones**: el motor TMI arrancó el 09/12 ≈ 10:44 UTC, minutos antes de la foto.
- Los registros por moneda del panel (BTC 1 operación −1 R, ETH 4 operaciones −0,99 R, …) son del **repaso**, que no
  opera.
- **Inconcluyente.**

---

## 5. Auditoría de los backtests

### 5.1 Qué se ha auditado

| Backtest | Código | Resultado | Periodo | Reglas |
|---|---|---|---|---|
| Agresiva «historia» | `agresiva/historia.py` (leído entero) | `agresiva_historia.json` (29/11/2026) | 120 días (01/08–29/11/2026), 20 monedas al día | v4 (ruptura y retroceso) |
| Estudio 2021–2026 | `audit/agresiva/estudio/*.py` (no re-ejecutado) | `audit/agresiva/ESTUDIO_2021_2026.md` | 01/01/2021 → 29/11/2026 | base de la v4 |
| TMI capas A, B y C | `agresiva/tmi/historia.py` (leído entero) | `tmi_historia.json` (raíz) y completo en el scratchpad | 2023-03-01 → 2026-12-05, 190 monedas | preset ORIGINAL |

### 5.2 Revisión estática de supuestos [E]

| Riesgo | Agresiva (`historia.py`) | TMI (`tmi/historia.py`) |
|---|---|---|
| Mirar el futuro | No he encontrado ninguno. La señal sale al cierre de la vela t (`detectar_en` con indicadores causales) y la entrada es a la apertura de t+15 min (`simular`, `pendientes`). El universo usa los 7 días ANTERIORES (`universo_por_dia`) | Capa A: mira dentro de la vela por definición del Pine (apartado 2.5). Capa B: ninguno (la orden se pone al cierre de la vela de armado y se ejecuta con las velas siguientes) |
| Supervivencia | Candidatas = universo de Hyperliquid (incluye retiradas) ∩ `exchangeInfo` ACTUAL de Binance: faltan las retiradas de Binance (lo reconoce el estudio) | 190 monedas con retiradas (FTM, MATIC, RNDR, MKR…): menos sesgo |
| Recorrido dentro de la vela | Alcista o→l→h→c, bajista o→h→l→c; objetivos solo si se cruzan; hueco → apertura. Para largos en velas alcistas es pesimista (el mínimo va antes) | Capa B con la vela de 15 min como vela de ejecución (en vivo, 1 min) |
| Llenados imposibles | Entrada a la apertura + 0,05 %. En vivo, el deslizamiento medido es +0,013 R frente a esa apertura (apartado 4.4): supuesto realista | Llenado a `max(open, trig)` + deslizamiento; parcial en 1R límite |
| Costes | 0,045 % tomadora y 0,015 % creadora (nivel 0 de Hyperliquid) y 0,05 % de deslizamiento en stops y cierres a mercado | Los mismos |
| Funding | Binance cada 8 h (en vivo, Hyperliquid cada hora), redondeado a la vela | Binance, a la apertura |
| Liquidación | Misma lógica que en vivo, con el `maxLeverage` de HOY para toda la historia | No hay (ver A1-G-102; sin efecto hoy) |
| Universo frente al vivo | **Las 20 de más volumen de Binance**; en vivo, las de `dayNtlVlm` de Hyperliquid ≥ 20 M$ (**9**) | 20 de más volumen de Binance; en vivo ≤ 20 del universo de la agresiva |
| Monte Carlo | Días independientes con reposición: subestima rachas si hay autocorrelación. Mi versión con bloques de 5 días da lo mismo (apartado 6) | — |
| Muestra | 120 días: mucha incertidumbre (el estudio de 2021–2026 es la base real) | 3,8 años |
| Métricas | `prob_quiebra` con reinicio automático: correcta | `caida_max_pct` > 100 % (A1-G-103) |

### 5.3 Reproducción independiente del backtest de la agresiva [R]

**Método.** `scripts/1B_backtest_agresiva.py` reescribe a mano las reglas de `agresiva/logica.py`, sin importar
`agresiva/`. Su docstring recoge las simplificaciones: sin funding, sin liquidación y ATR de Wilder.

- Velas de 15 min de Binance de 214 monedas, del 01/01/2023 al 05/12/2026. Incluyen monedas ya retiradas.
- Universo diario: las 25 de más volumen medio de los 7 días ANTERIORES, con al menos 20 M$ al día.
- Hay 186 058 señales de ruptura en total.
- El análisis está en `scripts/1B_analisis_backtest_agresiva.py` y el resultado en
  `resultados/1B_backtest_agresiva.json`.
- Todos los intervalos de confianza son **IC95 por bootstrap de días**: se remuestrean días enteros, porque las
  operaciones de un mismo día están correlacionadas.
- La «lectura» es positiva o negativa solo si el IC no cruza 0 y n ≥ 30.

**Resultado global y por año (v5: largos con stop ≥ 2 %)**

| Muestra | n | Días | R medio | IC95 por días | Acierto | PF | Lectura |
|---|---|---|---|---|---|---|---|
| Rupturas sin filtros | 186 058 | 1 428 | −0,134 | −0,147 … −0,122 | 46,2 % | 0,68 | negativa |
| **v5** | **14 710** | **1 257** | **−0,033** | **−0,054 … −0,013** | 65,8 % | 0,91 | **negativa** |
| v5 2023 | 2 765 | 282 | +0,008 | −0,042 … +0,056 | 67,5 % | 1,02 | inconcluyente |
| v5 2024 | 5 135 | 345 | −0,023 | −0,060 … +0,014 | 65,9 % | 0,94 | inconcluyente |
| v5 2025 | 4 498 | 351 | −0,057 | −0,093 … −0,022 | 65,5 % | 0,84 | negativa |
| v5 2026 | 2 312 | 279 | −0,059 | −0,104 … −0,016 | 64,4 % | 0,84 | negativa |

El acierto del 66 % es engañoso: el stop a la entrada tras el objetivo 1 convierte muchas operaciones en «ganadoras» de
+0,1 R brutos, que luego se comen las comisiones.

**Costes (mismas entradas)**

| Costes | R medio | IC95 por días | Lectura |
|---|---|---|---|
| Sin comisiones ni deslizamiento (bruto) | +0,032 | +0,012 … +0,052 | positiva |
| Costes actuales (0,045 % tomadora, 0,015 % creadora y 0,05 % de deslizamiento) | −0,033 | −0,054 … −0,013 | negativa |
| Costes ×2 | −0,100 | −0,121 … −0,079 | negativa |
| Costes ×3 | −0,168 | −0,189 … −0,147 | negativa |

- Hay una ventaja bruta pequeña, de ≈ +0,03 R, y los costes cuestan ≈ 0,065 R por operación: **la ventaja bruta es
  la mitad de los costes**.
- Sería positiva sin costes, cosa que ningún exchange ofrece.

**Variantes de salida (mismas entradas)**

| Salida | R medio | IC95 |
|---|---|---|
| Actual (5 objetivos y stop a la entrada tras el objetivo 1) | **−0,033** | −0,054 … −0,013 |
| Sin stop a la entrada | −0,068 | −0,097 … −0,039 |
| Stop a la entrada tras el objetivo 2 | −0,066 | −0,091 … −0,040 |
| Solo stop y 48 h | −0,139 | −0,248 … −0,014 |

**Controles**

| Control | R medio | IC95 | Comentario |
|---|---|---|---|
| Mismas señales con el lado contrario | −0,018 | −0,037 … +0,001 | Indistinguible de la señal: **la dirección no aporta** |
| Lado al azar | −0,023 | −0,038 … −0,008 | Igual que la señal |
| Entrada al azar el mismo día (**sesgado**: el día se eligió porque hubo ruptura) | +0,102 | +0,082 … +0,121 | Se conserva solo como aviso de diseño |
| Entrada al azar en los 7 días previos (**también sesgado**, ver debajo) | +0,039 | +0,018 … +0,060 | Diferencia frente a v5: −0,072 (IC −0,101 … −0,043) |
| **Entrada al azar sin condicionar** (cualquier vela de la misma moneda mientras estaba en el universo, mismo stop %) | **−0,096** | **−0,115 … −0,077** (n = 14 710, 1 427 días) | Control limpio (`scripts/1B_control_incondicional.py`, `resultados/1B_control_incondicional.json`) |

- El control de los 7 días previos tampoco es limpio:
  - la vela elegida está, por construcción, por debajo del máximo que la señal rompe después;
  - la operación simulada puede atravesar esa subida.

  Lo dejo documentado como un error de diseño mío. No saco conclusiones de él.
- El control limpio es el de la última fila. **Lectura**:

- Elegir el MOMENTO de la ruptura mejora ≈ +0,06 R frente a comprar en cualquier momento con la misma salida
  (−0,033 frente a −0,096). En un universo que cayó un 80 %, comprar al azar pierde por la deriva.
- Pero en ese mismo momento el lado CONTRARIO da lo mismo que la señal (−0,018 frente a −0,033).
- Lo que aporta la ruptura es, sobre todo, entrar en un momento de movimiento (volatilidad), que esta salida aprovecha
  en cualquiera de los dos lados. No es una predicción de la dirección. Interpretación **[H]**; las cifras son **[R]**.
- Ni el momento ni la dirección cubren los costes.

**Regímenes (v5)**

| Régimen | n | R medio | IC95 | Lectura |
|---|---|---|---|---|
| BTC > EMA200 diaria | 11 317 | −0,037 | −0,062 … −0,013 | negativa |
| BTC < EMA200 diaria | 3 393 | −0,020 | −0,057 … +0,015 | inconcluyente |
| Volatilidad de BTC a 30 días, tercil bajo | 3 605 | −0,043 | −0,083 … −0,003 | negativa |
| Tercil medio | 5 329 | −0,051 | −0,082 … −0,019 | negativa |
| Tercil alto | 5 776 | −0,011 | −0,046 … +0,023 | inconcluyente |

**Ningún régimen es positivo.** Es coherente con el estudio del repositorio, para el que los días buenos son días de
noticias con dirección.

**Cortos con stop ≥ 2 % (excluidos desde la v4)**

- En conjunto: −0,097 R (n = 13 501, IC −0,129 … −0,065).
- Por año: 2023 −0,174, 2024 −0,115 y 2025 −0,058, todos negativos; 2026 −0,066, inconcluyente.
- La exclusión está respaldada.

**Bandas de stop (todos los años y por año, en `resultados/1B_backtest_agresiva.json`)**

| Lado | < 1,2 % | 1,2–2 % | 2–2,5 % | 2,5–3 % |
|---|---|---|---|---|
| Largo | −0,190 | −0,123 | −0,056 | −0,014 |
| Corto | −0,139 | −0,103 | −0,091 | −0,104 |

En los largos, el R mejora monótonamente con el stop (los costes pesan menos), pero ninguna banda es positiva.

**Universo de Hyperliquid (el que usa el vivo)**

Rehecho con las velas diarias públicas de Hyperliquid (`scripts/1B_bajar_hl1d.py`): top 25 por volumen nocional del
día anterior, con al menos 20 M$.

- Sale una media de **8,9 monedas al día**, como en vivo (9).
- Con ese universo, la v5 da **−0,055 R** (n = 5 300, 707 días, IC −0,086 … −0,025; negativa).
- Por año: 2023 +0,023 (93 operaciones), 2024 −0,001, 2025 −0,085 (negativa) y 2026 −0,063 (negativa).
- Bruto: +0,011 (IC −0,020 … +0,040; inconcluyente). Con costes ×2: −0,121.

**En el universo que de verdad se opera, la señal no tiene ni siquiera ventaja bruta.**

**Comprar y mantener (referencia)**

- Universo diario a partes iguales, rebalanceo diario, del 01/01/2023 al 05/12/2026: ×0,192.
- BTC en el mismo periodo: ×2,592.

Ninguna de las dos es comparable en riesgo. Sirven de contexto: el universo de altcoins líquidas perdió ≈ 80 % en el
periodo, y aun así las rupturas largas no ganan.

### 5.4 Walk-forward [R]

Dos diseños, los dos documentados en el docstring de `1B_analisis_backtest_agresiva.py`:

1. **Primera versión (descartada).** Elegía el lado con todas las bandas de stop mezcladas y después el stop mínimo.
   Resultado: 2024 +0,006, 2025 −0,058, 2026 −0,121.
2. **Versión corregida.** El lado y el stop mínimo se eligen JUNTOS, con todos los años anteriores al de prueba como
   entrenamiento. El lado se elige entre largo, corto o ambos y el stop mínimo en {0,8; 1,2; 1,6; 2,0; 2,4; 2,8}.

| Año de prueba | Elección en entrenamiento | R en entrenamiento | R fuera de muestra (IC95) | v5 fija en el mismo año |
|---|---|---|---|---|
| 2024 | largos, stop ≥ 2,4 % | +0,020 | +0,006 (−0,042 … +0,054), inconcluyente | −0,023 |
| 2025 | largos, stop ≥ 2,4 % | +0,011 | −0,043 (−0,083 … −0,003), negativa | −0,057 |
| 2026 | largos, stop ≥ 2,4 % | −0,010 | −0,023 (−0,077 … +0,029), inconcluyente | −0,059 |

- El procedimiento de elegir filtros mirando el pasado **no produce un resultado positivo fuera de muestra** en
  ningún año.
- Coincide en dirección con la v5 (largos, stop alto). La v5, elegida mirando todo el periodo, no aporta ventaja que el
  walk-forward no vea.
- **Sesgo de selección**: las reglas v3, v4 y v5 se eligieron con datos de 2021–2026 y de vivo que incluyen los años
  de «prueba» del propio estudio (RA-04 ya lo advertía). Ver A1-G-109.

### 5.5 Comparación con los backtests del repositorio [R][E]

| Medida | Repositorio | Mi reproducción | ¿Coincide? |
|---|---|---|---|
| Rupturas sin filtros (estudio 2021–2026) | ≈ −0,12 R por señal | −0,134 R (2023–2026) | Sí |
| Antes de costes | +0,01 … +0,05 R | +0,032 R (v5) | Sí |
| Comisiones pesan más con stop corto | Sí | Monótono por bandas | Sí |
| v4 por mitades | −0,013 (2021–23) / −0,028 (2024–26) | v5: +0,008 (2023), −0,023 (2024), −0,057 (2025), −0,059 (2026) | Signo y orden de magnitud sí; la v5 empeora en los últimos años |
| `agresiva_historia.json` (v4, 120 días) | −192 $; Monte Carlo 29,9 % de quiebra en 121 días | Mi Monte Carlo v5: 43 % a 90 días y 84 % a 180 (riesgo 5 %) | Coherente: los dos dicen que la cuenta tiende a la quiebra |

- No he re-ejecutado los scripts de `audit/agresiva/estudio/`: sus velas en caché no están en este clon. La
  coincidencia es con las cifras que publican.
- Las conclusiones del repositorio («pierde menos, NO gana») son **correctas y prudentes**.
- El panel y el CLAUDE.md no exageran el resultado.

### 5.6 Diferencias entre el backtest y el vivo [E][R]

| Aspecto | Backtest (repositorio y mío) | Vivo | Efecto |
|---|---|---|---|
| Universo | 20–25 monedas por volumen de **Binance** | `dayNtlVlm` de Hyperliquid ≥ 20 M$: **9** monedas | Con el universo de HL, −0,055 R en vez de −0,033 (A1-G-106) |
| Velas de ejecución | 15 min (recorrido supuesto dentro de la vela) | 1 min de HL y `vela_disparo` (el menos extremo entre HL y Binance) | No medible sin Binance; ver A1-G-112 |
| Funding | Binance cada 8 h (repositorio); ninguno (mío) | HL cada hora | −0,43 $ en 113 piernas: inmaterial |
| `maxLeverage` | El de HOY para toda la historia | El vigente | Solo afecta al margen y la liquidación |
| Entrada | Apertura de la vela siguiente + 0,05 % | Barrido del libro a los ≈ 6 s | +0,013 R frente a la apertura: el supuesto es razonable |
| Cupo de 3 | Repositorio: sí, por orden; mío: solo en la simulación de cuenta | Por orden del universo | En mi cuenta histórica se operó el 71 % de las señales v5 (3 045 de 4 291 hasta la quiebra) |
| Frenos | Sí (repositorio y mi cuenta) | Sí | Retrasan la quiebra, no la evitan |

---

## 6. Riesgo [R][E]

### 6.1 Tamaño, margen y liquidación de la agresiva

- Tamaño: nocional = 5 % del saldo ÷ (stop % + 2 × 0,045 %).
- Con stop entre 2 % y 3 %, el nocional es **1,6–2,4 veces el saldo** por operación. Con 3 abiertas, hasta ≈ 7 veces
  el saldo.
- El margen aislado por operación es nocional ÷ apalancamiento.

Fórmula de liquidación de Hyperliquid, verificada contra la documentación (fuente G4) y algebraicamente con
`logica.precio_liquidacion`:

- largo: L = (e − m/sz)/(1 − l);
- corto: (e + m/sz)/(1 + l);
- con l = 1/(2·maxLeverage).

| `maxLeverage` de la moneda | Apalancamiento usado | Mantenimiento | Liquidación (largo) | Margen (% del saldo) con stop del 2 % / 3 % |
|---|---|---|---|---|
| 40 (BTC) | 20 | 1,25 % | −3,80 % | 12,0 / 8,1 |
| 25 (ETH) | 20 | 2,00 % | −3,06 % | 12,0 / 8,1 |
| **20 (SOL, XRP)** | **20** | **2,50 %** | **−2,56 %** | 12,0 / 8,1 |
| 10 (resto) | 10 | 5,00 % | −5,26 % | 23,9 / 16,2 |
| 5 | 5 | 10,0 % | −11,1 % | 47,8 / 32,4 (choca con el tope del 30 %: se recorta) |
| 3 | 3 | 16,7 % | −20,0 % | 79,7 / 53,9 (se recorta) |

- **Con `maxLeverage` 20, un stop entre 2,56 % y 3 % queda por detrás de la liquidación.**
  - El motor no comprueba la liquidación frente al stop (A1-G-111).
  - En ese caso la pérdida es todo el margen aislado: 8–12 % del saldo, ≈ 1,6–2,4 R, en lugar de 1 R.
  - En vivo, 0 casos: los stops v5 de SOL fueron ≈ 2,0 %.
  - En el backtest: con el stop recortado al 3 % en la mayoría de las operaciones v5 (30 de 42 en vivo), SOL y XRP
    estarían expuestas siempre que entren.
- Gemela (2 %, ≤ 5×): la liquidación está a ≥ 11 % y nunca llega antes que el stop.
- TMI (capa B, 0,5 %, ≤ 10×): 0 de 2 769 operaciones con la liquidación antes del stop en el peor caso
  (A1-G-102, P3).

### 6.2 Frenos

| Freno | Regla | Evidencia |
|---|---|---|
| Diario | Sin entradas el resto del día UTC al perder el 15 % | 2 activaciones en vivo; 12 señales sin pierna agresiva |
| Pausa | 24 h al perder el 50 % (una vez por etapa) | No se ha activado en vivo |
| Quiebra | Cierra y para con < 10 % del inicial | En mi cuenta histórica, se alcanza en 2024, 2025 y 2026 |

- Los frenos **solo impiden entradas**: no cierran lo abierto.
- Con 3 abiertas a 5 % cada una, el peor salto simultáneo (los tres stops disparan a la vez) es ≈ 15 % más el
  deslizamiento.
- Con liquidación antes del stop (`maxLeverage` 20), el peor salto es de hasta ≈ 36 %, si las tres fueran SOL o XRP.
  Es improbable, porque el universo es de 9 monedas.

### 6.3 Cuenta histórica con cupo y frenos (v5, 232 $, mi backtest)

| Periodo | Riesgo 5 %: operaciones / final / caída máx. / quiebra | Riesgo 2 % |
|---|---|---|
| 2023–2026 seguido | 3 045 / 22,54 $ / −95,2 % / **quiebra a los 459 días** | 7 666 / 22,98 $ / −94,9 % / quiebra a los 917 días |
| 2023 | 2 003 / 121,59 $ / −84,7 % / no | 2 196 / 277,13 $ / −49,1 % / no |
| 2024 | 1 112 / 23,00 $ / −94,1 % / quiebra a los 110 días | 3 616 / 47,51 $ / −88,9 % / no |
| 2025 | 1 124 / 22,84 $ / −93,1 % / quiebra a los 120 días | 2 237 / 22,93 $ / −91,9 % / quiebra a los 242 días |
| 2026 | 1 039 / 23,12 $ / −91,9 % / quiebra a los 189 días | 1 843 / 22,92 $ / −90,9 % / quiebra a los 301 días |

La «quiebra» es la regla del motor: menos del 10 % del inicial.

### 6.4 Monte Carlo de ruina (bootstrap de días de la v5, 2 000 réplicas, bloques de 1 y 5 días)

| Riesgo | 30 días | 90 días | 180 días | 365 días |
|---|---|---|---|---|
| 5 % (quiebra) | 0,7 % | **43,0 %** | **84,0 %** | **98,7 %** |
| 5 %, mediana del final | ×0,54 | ×0,16 | ×0,10 | ×0,10 |
| 2 % (quiebra) | 0,0 % | 0,2 % | 12,7 % | 64,8 % |
| 5 % con R centrado en 0 (quiebra) | — | 14,8 % | — | 69,4 % |

- Los bloques de 5 días dan lo mismo (±2 puntos): la autocorrelación diaria no cambia el resultado.
- **Incluso con una señal de R = 0 exacto, un riesgo del 5 % con la varianza observada lleva a la quiebra el 69 % de
  las veces en un año.** Es el efecto de la volatilidad sobre el interés compuesto: con ≈ 6 operaciones al día al 5 %,
  la desviación diaria del saldo es de ≈ 15 %.

### 6.5 Escenarios adversos (análisis)

- **Hueco o latigazo**: si una vela abre más allá del stop, se llena a la apertura (`logica.avanzar`, adverso con
  hueco). Si abre más allá de la liquidación, se liquida y, por debajo de 2/3 del mantenimiento, hay rescate y se
  pierde todo el margen (8–24 % del saldo).
- **Proceso parado o API caída**: al volver, `motor._graficos` pide las velas de 1 min desde `ultimo_min_ms` de cada
  señal (motor.py:246) y las pasa en orden por `cuenta.avanzar`. Los stops del hueco se recuperan **[E]**. El límite
  es `candleSnapshot`, de ≈ 5 000 velas (≈ 3,5 días); no lo he probado con un parón real.
- **Diferencia de base entre Hyperliquid y Binance**: `vela_disparo` toma el extremo menos adverso (A1-G-112,
  hipótesis).

---

## 7. Fuentes externas

Consultadas el 10/12/2026. Las marcadas «directa» se leyeron en la página original. En la sesión anterior estos
dominios no resolvían y se usaron resultados de búsqueda. Hoy los he vuelto a abrir: TradingView, Hyperliquid y arXiv.

| Id | Fuente | Autor / fecha | Qué dice (lo pertinente) | Aplicabilidad | Límites |
|---|---|---|---|---|---|
| G1 | https://www.tradingview.com/pine-script-docs/concepts/sessions/ (directa) | TradingView, documentación de Pine v6 | «If unspecified, the session applies every day»; `"0000-0000"` equivale a `"0000-0000:1234567"` | Confirma que las sesiones sin días del TMI cuentan los 7 días, como hace `pine.py` | La página es de v6; el Pine es `//@version=6` |
| G2 | https://www.tradingview.com/pine-script-docs/concepts/repainting/ (directa) | TradingView | `request.security(sym, tf, expr[1], lookahead = barmerge.lookahead_on)` devuelve solo valores confirmados y «behaves the same on realtime and historical bars»; avisa de que las señales salen más tarde | Respalda la semántica de marcos superiores replicada en `indicador.py` (zona de la vela j disponible en j+1) | No trata el orden dentro de la vela (A1-G-101) |
| G3 | https://www.tradingview.com/pine-script-docs/language/execution-model/ (directa) | TradingView | En barras históricas el script se ejecuta una vez por barra (al cierre); en tiempo real, repetidamente; `barstate.isconfirmed` identifica la barra cerrada | Explica por qué el Pine «mira dentro de la vela» en historia: decide con el OHLC completo | — |
| G4 | https://hyperliquid.gitbook.io/hyperliquid-docs/trading/liquidations (directa) | Hyperliquid, documentación | Mantenimiento = mitad del margen inicial al apalancamiento máximo (1,25 %–16,7 %); `liq_price = price − side·margin_available/position_size/(1 − l·side)`, con l = 1/MAINTENANCE_LEVERAGE; rescate (backstop) si el capital cae por debajo de 2/3 del mantenimiento; se usa el precio de MARCA | `logica.precio_liquidacion` y `_rescate` coinciden con la fórmula | La marca mezcla precios de CEX: `vela_disparo` es una aproximación (A1-G-112) |
| G5 | https://arxiv.org/abs/1904.00890 (directa) | Begušić y Kostanjčar, 01/04/2019 | «A strong momentum effect in the most liquid cryptocurrencies», atribuido a comportamiento gregario; carteras largas de ganadoras líquidas | Momento de sección cruzada a días o semanas: **no es** la ruptura de 15 min de la agresiva | El resumen no trata costes de transacción. En la sesión anterior se lo atribuí por error; corregido aquí |
| G6 | Jia, Moallemi, Wang y Zeng, «Who Loses and Why? Market Microstructure of Perpetual Futures», AFT 2026 (LIPIcs.AFT.2026.36; SSRN 7270041). **Solo vía resultado de búsqueda** | 2026 | En Hyperliquid, la riqueza pasa de los operadores lentos a los rápidos, por salidas forzadas y por comisiones | Coherente con lo medido: las comisiones son el 80 % del bruto de la agresiva en vivo y el 45 % de la pérdida en la historia | No leído entero; no lo uso como prueba |
| G7 | Shen, Urquhart y Wang (2022), *Financial Review*, momento intradía de bitcoin. **Solo vía resultado de búsqueda** | 2022 | Momento intradía en BTC (la primera media hora predice la última) | Indica que el momento intradía existe en BTC, pero es otro patrón (por horas) | No aplicable directamente |
| G8 | Literatura de pump-and-dump en Telegram (Xu y Livshits, arXiv 1811.10109; Hu et al., arXiv 2309.06608). **Solo vía resultado de búsqueda** | 2018–2023 | Los canales de señales coordinan subidas en monedas ilíquidas; ganan los organizadores | Contexto del «estilo de los canales»: el experimento de Roberto copia la forma (stop corto, 5 objetivos, apalancamiento), no la manipulación | Universo distinto (monedas ilíquidas de spot) |
| G9 | Regla de empate de `ta.pivothigh` | — | **No documentada** en las páginas consultadas | Probé los dos criterios: sin diferencias en 20 monedas | Sigue sin confirmar contra TradingView |

---

## 8. Causas raíz

1. **No hay ventaja que cubra los costes (causa principal de las pérdidas)** [R].
   - Las rupturas de 15 min tienen, como mucho, +0,03 R brutos en el universo de Binance y +0,01 en el de Hyperliquid.
   - Los costes de ida y vuelta con stops del 2–3 % son ≈ 0,065 R.
   - La dirección no aporta: el lado contrario y el lado al azar dan lo mismo que la señal.
   - En vivo, 35 de 45 pérdidas son «la ruptura no siguió».
2. **El tamaño convierte una pérdida pequeña por operación en ruina** [R].
   - 5 % por operación y ≈ 6 operaciones al día dan una volatilidad diaria del saldo de ≈ 15 %.
   - Con R = 0 la quiebra a un año ya es del 69 %; con R = −0,033, del 98,7 %.
   - Es el objeto del experimento (medir si el estilo es viable): la respuesta de los datos es que no.
3. **Selección de reglas mirando todo el periodo y con muestras pequeñas** [R][E].
   - v3, v4 y v5 reducen la pérdida histórica, pero el walk-forward muestra que el procedimiento no genera resultado
     positivo fuera de muestra.
   - En vivo, cada decisión se tomó con n < 30.
4. **El backtest no mide el universo que se opera** [R]: 20–25 monedas de Binance frente a 9 de Hyperliquid. En el de
   Hyperliquid la v5 es peor (−0,055 R).
5. **TMI: la cifra «del indicador» no es ejecutable** [R][E]. El Pine decide con la vela cerrada si la mecha fue antes
   que la rotura. Una orden real no puede saberlo: −0,13 R teórico frente a −0,49 R ejecutable. La réplica en Python es
   fiel al Pine, así que el problema es del indicador, no de la réplica.
6. **Controles incompletos** [E].
   - La gemela solo controla el tamaño.
   - Las piernas de referencia controlan los filtros.
   - No hay control de dirección ni de entrada al azar sin condicionar (A1-G-107).

---

## 9. Lo que NO he verificado (alcance exacto)

- **Paridad con TradingView**: no hay export de TradingView. `paridad.py` nunca se ha ejecutado contra datos reales
  del indicador. Lo demostrado es Pine (leído) ↔ Python del bot ↔ mi Python independiente.
- **Scripts del estudio 2021–2026** (`audit/agresiva/estudio/*.py`): leídos por encima, no re-ejecutados (no hay caché
  de velas en el clon). Comparo con sus cifras publicadas.
- **`vela_disparo` y la base entre Hyperliquid y Binance**: no medidos (Binance devuelve «restricted location» desde
  aquí).
- **`tests/test_tmi.py` y las pruebas de la agresiva**: no revisados línea a línea (fuera de mis archivos asignados;
  ver la cobertura).
- **`agresiva/motor.py`**: revisado entero en la lógica de trading (señales, barrido, velas, universo, funding, TMI). La
  parte de procesos (bloqueos, reintentos, escritura de estado) solo por encima: corresponde a 2B.
- **Recuperación de huecos de la agresiva**: existe por lectura (motor.py:246), pero no la he probado con un parón
  real de más de 3,5 días.
- **Las 182 señales descartadas «sin hueco»**: no simuladas (el panel no guarda su detalle).
- **TMI en vivo**: 0 operaciones; nada que auditar todavía.
- **Carry**: fuera de mi alcance (1B).
- **Fuentes G6–G8**: vistas solo por resultado de búsqueda, no leídas enteras.

---

## 10. Índice de hallazgos (`hallazgos_1B.jsonl`)

| Id | Sev. | Verificación | Urgencia | Título |
|---|---|---|---|---|
| A1-G-101 | P2 | evidencia_parcial | cuando_se_pueda | El TMI (Pine y capa A) decide al cierre de la vela si la mecha llegó antes que la rotura: la mitad de las ejecuciones reales serían operaciones que el indicador no registra |
| A1-G-102 | P3 | reproducido | cuando_se_pueda | Capa B del TMI: la comprobación de liquidación (0,8/apal) ignora el margen de mantenimiento y no se simula la liquidación; hoy sin efecto |
| A1-G-103 | P3 | analisis_estatico | cuando_se_pueda | tmi_historia: caida_max_pct de la capa B (182,8 %) se calcula sobre la curva acumulada con reinicios tras quiebra |
| A1-G-104 | P3 | analisis_estatico | cuando_se_pueda | Analista del TMI: rr_objetivo se mide desde el cierre y con el techo siguiente, no desde la entrada/1R como el Pine; parte de las 'divergencias' son un artefacto |
| A1-G-105 | P2 | reproducido | antes_de_real | Agresiva v5: la señal ruptura_15m (largos, stop ≥ 2 %) no tiene ventaja neta de costes; negativa en 2025 y 2026 |
| A1-G-106 | P3 | reproducido | cuando_se_pueda | Agresiva: los backtests miden un universo distinto del que se opera (20-25 monedas por volumen de Binance frente a 9 de Hyperliquid); en el universo real la v5 es peor (−0,055 R) y no tiene ni ventaja bruta |
| A1-G-107 | P3 | reproducido | cuando_se_pueda | Agresiva: los controles no miden la señal: la gemela solo separa el tamaño y las piernas de referencia solo los filtros; falta control de dirección y de entrada al azar (mis controles: el lado contrario rinde igual que la señal) |
| A1-G-109 | P3 | reproducido | cuando_se_pueda | Reglas v3/v4/v5 elegidas mirando todo el periodo y con muestras en vivo pequeñas (retroceso n = 24): sesgo de selección; el método de filtrar no mejora fuera de muestra |
| A1-G-110 | P3 | evidencia_parcial | cuando_se_pueda | Stop: el filtro 'stop ≥ 2 %' y el techo del 3 % se contradicen; en vivo 30 de 42 operaciones v5 llevan el stop recortado a 3 % (dentro de 1,5 ATR) |
| A1-G-111 | P3 | reproducido | cuando_se_pueda | Agresiva: el apalancamiento no se comprueba contra el stop; con maxLeverage 20 (SOL, XRP) la liquidación (≈ 2,56 %) llega antes que un stop de 2,56-3 % |
| A1-G-112 | P3 | hipotesis | cuando_se_pueda | vela_disparo toma el extremo MENOS adverso entre Hyperliquid y Binance: con diferencia de base persistente, los stops de un lado se disparan de menos (hipótesis) |
| A1-G-113 | P3 | reproducido | antes_de_real | Riesgo del 5 % por operación con R ≤ 0: quiebra casi segura en meses (Monte Carlo 43 % a 90 días y 98,7 % a 365 días); incluso con R = 0 exacto, 69 % a 365 días |
| A1-G-114 | P3 | reproducido | cuando_se_pueda | TMI: la paridad con TradingView no está demostrada; la réplica en Python sí coincide con una implementación independiente (10 267 de 10 267 operaciones) |
| A1-G-115 | P3 | analisis_estatico | cuando_se_pueda | TMI en vivo con historia corta: niveles de 15 min/1 h solo desde ~50 días y escalera semanal hecha con diarias de Hyperliquid; el vivo no reproduce el backtest |

No hay P0 ni P1: todo es simulado y nada de lo encontrado puede mover dinero real ni saltarse un gate. El id A1-G-108 no se usa.

Scripts: `scripts/1B_*`. Resultados: `resultados/1B_*`. Cobertura: `cobertura_1B.tsv`.
