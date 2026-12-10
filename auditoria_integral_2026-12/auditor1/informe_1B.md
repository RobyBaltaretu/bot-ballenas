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

> Este informe se ha escrito por apartados. El resumen ejecutivo y las causas raíz están al final, en los apartados 1
> y 8.

---

## 1. Resumen ejecutivo

(Se completa al final: ver el apartado 1 al cierre del documento.)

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
| `f_inSess` (429–430), sesiones (730–736) | `time(tf, "HHMM-HHMM", tz)`; sin días = los 7 días en v5/v6 (fuente G2); Asia > Lon > NY > NYSE > Pow; NY y Pow apagadas | `pine.Sesiones`, `ZonaFija` | `en_sesion` con `zoneinfo` | OK-R |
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
4. **Empates de pivote** [R parcial]: no he encontrado la regla documentada (búsqueda G3). En 20 monedas los dos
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

(En curso.)
