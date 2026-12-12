# The Mathematical Indicator en Bot Ballenas: informe de implementación

Rama `desarrollo/mathematical-indicator`, 09/12/2026. Modo **PAPER** (cuenta simulada propia). Sin dinero real, sin
órdenes y sin TradingView en producción.

**En resumen:**
- La réplica corre en Python, vela a vela, con la semántica del Pine. Para escribirla, leí el código del repositorio
  original entero.
- **La paridad con TradingView no está demostrada** (sección 3). La herramienta para demostrarla está hecha; falta
  exportar datos de TradingView.
- Con el preset ORIGINAL, sin tocar nada, el indicador **pierde** en todos los cortes:
  - capa A, R teórica: −0,13 R por operación (t −5,1) en 1 546 operaciones de 2023 a 2026. Es **teórica**: decide al
    cierre de la vela si la mecha llegó antes que la rotura, cosa que una orden real no sabe al llenarse (auditoría de
    diciembre, A1-G-101). La única medida de rentabilidad es la capa B;
  - capa B, ejecución con costes: −0,49 R por operación y dos quiebras de la cuenta de 232 $.

  No se ha optimizado nada.

---

## 1. Commit de referencia

| | |
|---|---|
| Repositorio | https://github.com/roan-maverick/tradingview-mathematical-indicator |
| Commit | `8a537190d1e3ed9f59835ed5e6c7f6f87d1cb65d` (21/11/2026) |
| Fuente de verdad | `mathematical-indicator.pine` (1 444 líneas, Pine Script v6) |
| Licencia | MIT (c) 2026 roan-maverick |

El texto de la licencia MIT y la referencia al commit van en la cabecera de `agresiva/tmi/__init__.py`; una prueba lo
exige (`test_licencia_mit_y_referencia`). Del repositorio original se copiaron solo `examples/sample_packet.json` y
`sample_signal.json` (en `audit/agresiva/tmi/`), con la misma licencia.

## 2. Reglas implementadas

Todas las del Pine, en el orden de evaluación del Pine y con el preset ORIGINAL sin cambios:

1. **Niveles** (suelos y techos sobre cuerpos de vela) de D, W, 4 h, 1 h y del propio gráfico:
   - fusión con tolerancia `mergeAtr` 0,15;
   - rotura con el cierre;
   - tres por marco y dirección (`keepLvl`).
2. **Zonas limpias** (`f_clean`, zoneRun 3 y zoneMove 1,5 ATR, máximo 8). Se estropean con niveles nuevos de 4 h y 1 h.
3. **Story**: dos velas, la diaria y la semanal (o la de 4 h), con resolución en techo o suelo diario y escalera
   semanal o diaria (`f_resolve`).
4. **Sesiones**: solo la primera hora de Asia, Londres y NYSE, con su zona horaria y el cambio de hora (zoneinfo).
   Sesgo de la sesión y bloqueo en techo o suelo diario.
5. **Rango**:
   - de 3 a 20 velas, con al menos 2 contrarias;
   - entre 0,5 y 4 ATR;
   - barrido de liquidez.
6. **Vela de ruptura**:
   - cuerpo de al menos el 50 %;
   - no más del 50 % del rango;
   - dentro de una zona limpia;
   - orden de descartes literal del Pine.
7. **Orden stop** en el extremo de la vela de ruptura:
   - exige la mecha del «rubber band» (0,10 ATR o el 20 %) antes de romper;
   - cancela por «pezón» (rotura sin mecha previa), por cierre de vuelta dentro del rango y por `maxWait` 6.
8. **Operación**:
   - se mira primero el stop, con salida a la apertura si hay hueco;
   - a 1 R cobra el 50 % y pone el stop en la entrada;
   - objetivo = primer nivel ≥ 1 R, como mucho 3 R;
   - «demasiado rápido» = 1,5 R en 3 velas;
   - salida por tiempo a los 240 min, con la fórmula del código (sección 6);
   - como mucho 2 operaciones por sesión.
9. **Paquete JSON** (PACKET_SCHEMA) por evento: SESSION_BIAS, STOP_ORDER_PLACED, ORDER_CANCELLED, ENTRY, PARTIAL, EXIT.
   Con `botMode` PK_EVENTS, como en el ORIGINAL, no hay paquete BAR_CLOSE.

## 3. Matriz de paridad

La tabla completa (línea del Pine → función de Python → prueba) está en `audit/agresiva/tmi/PARIDAD.md`.

| Tipo de comprobación | Filas |
|---|---|
| Prueba hecha a mano | 35 (una también con prueba de propiedad) |
| Solo prueba de propiedad (sin mirar el futuro) | 1 |
| Solo indirecta (la regla corre dentro de otra prueba) | 11 |
| Sin equivalente (solo dibujo) | 2 |

**No declaro equivalencia con TradingView.** Las pruebas las escribí yo leyendo el Pine. Que coincidan con mi
implementación no demuestra que coincidan con TradingView.

La demostración externa la da `python -m agresiva.tmi.paridad`:
1. se exporta de TradingView el gráfico de 15 min con el indicador (preset ORIGINAL, hora UNIX);
2. el script lo compara vela a vela con los plots «Session bias», «State» y «Trade side» y, si los hay, con los paquetes
   de las alertas.

Hasta que alguien lo ejecute con datos de TradingView, la paridad externa sigue **sin verificar**.

## 4. Archivos

**Nuevos:**

| Archivo | Líneas | Qué hace |
|---|---|---|
| `agresiva/tmi/__init__.py` | 15 | Licencia MIT y referencia |
| `agresiva/tmi/preset.py` | 93 | Preset ORIGINAL literal; `cfg()` y `diferencias()` |
| `agresiva/tmi/pine.py` | 204 | Primitivas de Pine: ATR/RMA, pivotes, escalera, giro de cuerpos, sesiones, marcos |
| `agresiva/tmi/indicador.py` | 667 | Capa A: el indicador vela a vela, estado JSON y paquetes |
| `agresiva/tmi/ejecucion.py` | 511 | Capa B: órdenes simuladas con velas de 1 min, costes, funding, límites, `CuentaTMI` |
| `agresiva/tmi/historia.py` | 383 | Backtests A, B y C; `python -m agresiva.tmi.historia` |
| `agresiva/tmi/vivo.py` | 403 | `MotorTMI`: siembra, repaso, ejecución, diario idempotente, estado del panel |
| `agresiva/tmi/analista.py` | 236 | Analista determinista según `agent/AGENT_PROMPT.md`; sin veto |
| `agresiva/tmi/paridad.py` | 145 | Comparación con una exportación de TradingView |
| `panel_web/assets/js/vistas/agresiva_tmi.js` | 192 | Pestaña «Mathematical Indicator» en `#/agresiva` |
| `tests/test_tmi.py` | 755 | 63 pruebas |
| `audit/agresiva/tmi/` | — | Este informe, `PARIDAD.md` y los dos ejemplos del repositorio original |
| `tmi_historia.json` | — | Resumen de los backtests (sin listas por operación), lo lee el panel |

**Modificados (solo enganche):**
- `agresiva/motor.py`: crea `MotorTMI` y lo llama al final de cada pasada, dentro de try; un fallo de la TMI nunca para
  la agresiva.
- `panel.py`: `datos_tmi()` y `d["tmi"]` en `/api/agresiva`.
- `panel_web/assets/js/vistas/agresiva.js`: la pestaña nueva.

**Archivos que escribe en marcha:**
- `papel_tmi.json` (cuenta y gráficos);
- `tmi_estado.json` (lo que enseña el panel);
- `registro/tmi.jsonl` (eventos, señales, órdenes y cierres);
- `registro/tmi_analista.jsonl` (análisis y divergencias).

No toca:
- el bot ni la cuenta principal, ni `promocion.py` (la huella no cambia);
- las reglas de la agresiva ni su cuenta (`papel_agresiva.json`).

## 5. Configuración

Indicador: preset ORIGINAL sin cambios. La prueba `test_preset_original_sin_cambios` compara cada valor con el Pine.

Ejecución (`ejecucion.CFG_B`; se puede cambiar en `agresiva_config.json → "tmi"`):

| Clave | Valor | Origen |
|---|---|---|
| `cuenta_inicial_usd` | 232 | Igual que la agresiva |
| `riesgo_pct` | 0,5 % | El único número de riesgo del repositorio original (AGENT_PROMPT) |
| `apalancamiento` | 10× | Recortado al máximo de la moneda y bajado si la liquidación quedara antes que el stop |
| `max_abiertas`, `margen_total_max_pct`, `min_orden_usd`, comisiones, deslizamiento, frenos y quiebra | Los de `agresiva.logica.CFG_DEFECTO` | Protecciones de la agresiva, sin quitar ninguna |
| `politica_orden` | `al_armar` | La orden se deja al llegar STOP_ORDER_PLACED, como dice el paquete (`order.active`) |

En vivo (`vivo.CFG_VIVO`):
- `activo` true;
- `max_monedas` 20, dentro del universo de la agresiva;
- `semillas_por_pasada` 1.

## 6. Diferencias inevitables

**Datos:**
- **Las velas.** El backtest usa velas de 15 min y 1 min de Binance (las de Hyperliquid solo llegan 5 000 velas atrás).
  En vivo se usan las de Hyperliquid. TradingView usaría las de su proveedor. Los precios no son idénticos entre
  mercados, así que las señales tampoco lo serán del todo.
- **Historia de los marcos superiores.** TradingView calcula D, W, 4 h y 1 h con toda su historia. En vivo se siembran:
  - 400 velas D;
  - las semanas completas que salen de esas velas;
  - 200 velas de 4 h y 200 de 1 h;
  - y se repasan las de 15 min desde el primer lunes que cabe en las 4 800 últimas.

  Comparé el calentamiento con la historia completa en BTC, ETH, SOL, XRP y DOGE, con 10 cortes por moneda y 60 días
  después de cada corte. Los 844 eventos son iguales y no hubo ninguno solo en una de las dos.

**Dentro de la vela:**
- **Recorrido.** El Pine supone un recorrido dentro de la vela (líneas 29-30). La capa B usa velas de 1 min con el mismo
  supuesto dentro de cada minuto:
  - vela alcista: apertura → mínimo → máximo → cierre;
  - vela bajista: apertura → máximo → mínimo → cierre.
- **Sin entradas retroactivas.** Una orden solo puede llenarse con velas posteriores a su creación (`subvela` ignora las
  anteriores). Con `al_armar`, la orden ya está en el libro cuando llega la mecha. El indicador, en cambio, cancela
  cuando la rotura llega sin mecha previa (pezón). Esa entrada la cuenta sí la llena: cierra a mercado al cierre de la
  vela y queda como `ejecutada_divergente`. Es la causa principal de la diferencia entre A y B (sección 10).

**Documentación frente a código.** Se reproduce el código (detalle en `PARIDAD.md`):
1. Un nivel de 15 min no estropea zonas en un gráfico de 15 min (en el código, `f_messZones` solo corre para tfc 1-3).
2. La salida por tiempo cuenta desde la apertura de la vela de entrada (`time_close − eT`), no desde la entrada.
3. El objetivo tiene una tolerancia de 0,02 R y el nivel previo exige 0,05 R. Ninguna de las dos está documentada.
4. En un gráfico de 15 min no hay niveles de 15 min de `request.security` (qOk es falso).
5. El paquete ENTRY lleva campos nulos si la operación entra y sale en la misma vela.

**Zonas horarias en Windows.** En Windows sin el paquete `tzdata`, `zoneinfo` no encuentra ninguna zona; por eso
`calendario_macro.py` no la usa. `pine.zona` usa zoneinfo si existe y, si no, `pine.ZonaFija`: las tres zonas del preset
con la regla vigente (Japón sin cambio; Reino Unido desde 1996; Nueva York desde 2007). Una prueba comprueba que da las
mismas ventanas que zoneinfo, día a día, de 2010 a 2030. Una zona sin regla no se inventa: da error.

**El analista.** El repositorio original describe un agente LLM (`agent/AGENT_PROMPT.md`). Por la regla del proyecto
(`analista_ia.py` archivado; solo `noticias_ia.py` habla con Groq; lo exige `tests/test_sin_analista_ia.py`), el
analista es **determinista**:
- sigue las reglas del prompt: checklist, R:R hasta el primer nivel ≥ 1 R con tope de 3 R, confianza, TAKE / WAIT /
  SKIP / MANAGE y el texto STORY / ZONE / STRAT / EXIT;
- no veta nada;
- si su decisión no coincide con la del indicador, la anota como divergencia en `registro/tmi_analista.jsonl`.

## 7. Pruebas

63 pruebas en `tests/test_tmi.py`, todas en verde, sin red y con una API falsa para el motor en vivo:

| Bloque | Qué comprueba |
|---|---|
| Primitivas | ATR como RMA con semilla SMA, pivotes como `ta.pivothigh`, lunes UTC |
| Sesiones | Londres y NYSE en invierno y verano; las semanas en que solo ha cambiado la hora de EE. UU.; fin de sesión excluido; respaldo sin base de zonas igual a zoneinfo durante 21 años |
| Marcos superiores | La vela diaria anterior se mantiene toda la vela y cambia en la primera vela del día |
| Orden stop | Pezón, mecha y rotura en velas distintas y en la misma, cierre de vuelta, `maxWait` |
| Operación | Stop primero, hueco, 1 R con parcial y BE, objetivo, demasiado rápido, tiempo |
| Reglas a mano | Etiquetas, qOk/oOk, giro, escalera, niveles, zonas, story, rango, barrido, orden de los descartes al armar |
| Lookahead y reinicio | Sin mirar el futuro (corte de la historia); reinicio con estado JSON; vela repetida; orden duplicada; diario tras un corte |
| Capa B | Sin llenado retroactivo, hueco, límite por cruce, divergentes, salida a mercado, `tras_mecha`, límites globales, tamaño y liquidación |
| Analista | Ejemplo del repositorio original, no toca el paquete, nunca TAKE contra el sesgo, esquema desconocido, analista caído |
| Motor en vivo | Calentamiento sin operar, reanudar tras reinicio, apagado y fuera de simulado, semanas completas |
| Aislamiento | Preset intacto, licencia, sin órdenes, sin IA y sin TradingView; nada de la raíz lo importa |
| Paridad | CSV idéntico da el 100 %; una diferencia se detecta |

Pedidas y cubiertas:
- lookahead, horario de verano y límites de sesión;
- huecos, reinicios, duplicados;
- IA no disponible y conflictos (divergencias).

Batería completa del proyecto: ver la sección 13.

## 8. Backtest A (R teórica del indicador)

**Cómo se hizo:**
- **Datos:** 190 monedas, velas de 15 min de Binance, del 01/03/2023 al 05/12/2026.
- **Universo:** cada día, las 20 de más volumen de los 7 días anteriores.
- **Configuración:** preset ORIGINAL; nada optimizado.
- **Comando:** `python -m agresiva.tmi.historia`.

**Resultado global (1 546 operaciones):**

| | |
|---|---|
| R medio | **−0,129** (t −5,09; IC 95 % −0,179 a −0,079) |
| Ganadoras | 38,2 % |
| A cero (BE) | 7,1 % |
| Perdedoras | 54,7 % |
| Caída máxima | 206,6 R |
| Stop mediano | 0,645 % |
| Cobro parcial a 1 R | 583 operaciones |

**Por grupo:**

| Grupo | Operaciones | R medio |
|---|---|---|
| Cortos | 836 | −0,080 |
| Largos | 710 | −0,188 |
| Asia | 538 | −0,137 |
| Londres | 644 | −0,103 |
| NYSE | 364 | −0,164 |
| 2023 | 317 | −0,160 |
| 2024 | 404 | −0,052 (IC con el 0) |
| 2025 | 430 | −0,125 |
| 2026 | 395 | −0,19 |

**Salidas:**

| Tipo | Operaciones |
|---|---|
| Stop | 776 |
| Objetivo | 264 |
| Resto a la entrada tras el parcial | 251 |
| Entrada (BE) | 166 |
| Demasiado rápido | 46 |
| Tiempo | 43 |

Ningún grupo es positivo con un intervalo que excluya el cero.

## 9. Backtest B (ejecución realista en una cuenta de 232 $)

**Cómo se hizo:** mismas señales; velas de 1 min, comisiones, deslizamiento del 0,05 %, funding, orden mínima y límites
de la agresiva; política `al_armar`.

**Resultado:**

| | |
|---|---|
| Operaciones | 2 769 |
| R medio | **−0,488** (t −14,9) |
| Resultado | −420,41 $ |
| Comisiones | 197,63 $ (0,24 R por operación) |
| Funding | −0,01 $ |
| Quiebras | **2**: 04/04/2025 y 23/11/2026, tras etapas de 765 y 598 días |
| Caída máxima | 183 % del inicial, acumulando etapas |

**Recorrido de las señales:**

| | |
|---|---|
| Señales descartadas | 1 101 |
| Válidas | 3 657 |
| Rechazadas por límites globales | 365 |
| No ejecutadas | 523 |
| Ejecutadas iguales al indicador | 1 388 |
| Divergentes | 1 381 |
| Señales de monedas fuera del universo (no se arman) | 22 425 |

**Salidas:**

| Tipo | Operaciones |
|---|---|
| Cierre divergente | 1 171 |
| Stop | 908 |
| Stop en la entrada | 387 |
| Objetivo | 221 |
| Cierre por el indicador | 82 |

**Sensibilidad.** No es optimización: solo mide cuánto pesa cada supuesto de ejecución.

| Variante | Operaciones | R medio | Resultado | Quiebras | Caída máx. |
|---|---|---|---|---|---|
| `al_armar`, deslizamiento 0,05 % (base) | 2 769 | −0,488 | −420,41 $ | 2 | 183 % |
| `tras_mecha` (orden solo tras una mecha cerrada) | 150 | −0,318 | −42,44 $ | 0 | 19 % |
| Deslizamiento 0,01 % | 2 839 | −0,272 | −280,23 $ | 1 | 122 % |
| `tras_mecha` + deslizamiento 0,01 % | 150 | −0,201 | −28,46 $ | 0 | 13 % |

`tras_mecha` ejecuta muy pocas: en el indicador, la mecha y la rotura casi siempre caen en la misma vela. Solo 10 de 208
entradas de una muestra tenían una mecha cerrada antes.

## 10. Comparación

**A frente a B (mismas entradas, 1 388 operaciones no divergentes):**
- en A dan −0,131 R; en B, −0,521 R;
- la diferencia sale de los costes (comisión tomadora en entrada y salida, deslizamiento) con stops medianos del 0,65 %;
- las 1 381 divergentes (−0,456 R) son entradas que el indicador cancela por pezón y que una orden real ya habría llenado.

**C: TMI junto a la agresiva vigente (01/12/2025 a 06/12/2026, 370 días, 102 monedas):**

| | Operaciones | Resultado | Caída máx. |
|---|---|---|---|
| Agresiva (reglas vigentes, `ruptura_15m`) | 1 288 | −390,40 $ (1 quiebra) | 430,4 $ (186 %) |
| TMI (capa B) | 788 | −82,69 $ | 85,7 $ (37 %) |
| Las dos (464 $) | — | −473,10 $ | 509,9 $ (110 %) |

- **Correlación diaria:** −0,13. Hubo 100 días en que perdieron las dos.
- **Matiz:** la agresiva se simuló con `agresiva.logica.CFG_DEFECTO`. Si el PC tiene ajustes en `agresiva_config.json`,
  aquí no se ven.

## 11. Impacto en el sistema

- **Bot y cuenta principal:** ninguno. No se importa desde la raíz (prueba) y la huella de promoción no cambia.
- **Agresiva:** la TMI corre al final de cada pasada, dentro de try.
  - Reutiliza las velas de 15 min que ya descarga la agresiva cuando cubren el tramo.
  - Añade:
    - velas de 1 min de las monedas con orden u operación;
    - el funding de cada hora;
    - al sembrar, 4 consultas por moneda (una moneda por pasada), con la misma pausa de 3 s entre peticiones.
  - Si la API limita, la TMI deja esa pasada y avisa; la agresiva sigue.
- **Límites de la agresiva:** la TMI tiene cuenta y límites propios. No ocupa huecos de la agresiva ni cambia sus reglas.
- **Disco:** `registro/tmi.jsonl` crece con cada señal y orden. A ojo, unos pocos MB al mes; no lo he medido en marcha.

## 12. Limitaciones

1. **Paridad externa sin demostrar** (sección 3).
2. **Analista sin LLM:** es determinista, por la regla del proyecto (sección 6).
3. **Datos de backtest de Binance**, no de Hyperliquid: el precio y el volumen difieren.
4. **Recorrido dentro de la vela supuesto** (1 min). Un stop y un objetivo en el mismo minuto se resuelven con ese supuesto.
5. **El backtest C** usa la agresiva por defecto, no la configuración del PC.
6. **Universo:** el backtest usa las 20 monedas de más volumen de Binance cada día; en vivo, el universo de la agresiva
   (≤ 20).
7. **Funding del backtest:** el de Binance, cuando está en caché. El efecto medido es casi cero porque las operaciones
   duran poco.
8. **El motor en vivo** se probó con una API falsa y con una pasada de humo contra la API pública de Hyperliquid, solo
   lectura. No ha corrido días seguidos.

## 13. Estado de integración

- Código, pruebas, panel y backtests: **hechos** en la rama `desarrollo/mathematical-indicator`, sin fusionar a `main`.
- Panel: pestaña «Mathematical Indicator» en `#/agresiva`. Muestra:
  - un aviso de paridad no demostrada;
  - cifras, gráficos con órdenes y operaciones;
  - cerradas (R de B frente a R de A);
  - señales, analista y paquetes;
  - historia A/B/C y reglas.

  Comprobado en un navegador sin cabeza, sin errores de consola.
- Batería completa del proyecto: ver el mensaje del commit.
- Paridad con TradingView: **sin verificar**.
- Analista LLM: **no implementado** (determinista en su lugar).

## 14. Activación en paper

Por defecto está **activa** al arrancar el proceso de la agresiva (solo simulado; se niega si `config.json` no está en
`simulado`). Pasos:
1. Fusionar la rama.
2. Reiniciar el proceso de la agresiva (`INICIAR.bat`, o `bot-ballenas-agresiva.service` en el VPS) y el panel.
3. Durante las primeras pasadas siembra una moneda por pasada y repasa su historia sin operar. Las órdenes empiezan
   cuando una moneda está lista.

Para cambiar algo de la ejecución, `agresiva_config.json`:

```json
{"tmi": {"activo": true, "max_monedas": 20, "riesgo_pct": 0.5, "politica_orden": "al_armar"}}
```

El indicador no admite cambios: siempre el preset ORIGINAL.

## 15. Desactivación y marcha atrás

- **Apagar:** `agresiva_config.json → {"tmi": {"activo": false}}` y reiniciar la agresiva. El panel la marca «apagado»;
  la cuenta queda congelada en `papel_tmi.json`.
- **Quitar del todo:** revertir el commit de la rama, o no fusionarla. Se pueden borrar `papel_tmi.json`,
  `tmi_estado.json`, `tmi_historia.json`, `registro/tmi.jsonl` y `registro/tmi_analista.jsonl`; nada más los lee.
- **Real:** no existe. No hay código de órdenes en `agresiva/` (prueba) y nada de esto pasa por `promocion.py`.

## 16. Lo que queda sin verificar o sin hacer

| Requisito | Estado |
|---|---|
| Paridad con TradingView | **Sin verificar.** Herramienta lista (`paridad.py`); faltan datos exportados de TradingView (A1-G-114, en manos de Roberto) |
| Analista de IA (LLM) | **No hecho como LLM.** Determinista con las reglas del prompt, por la regla del proyecto. Activarlo con Groq exigiría que Roberto cambie esa regla |
| Funcionamiento en vivo durante días | **Sin verificar** (solo pruebas y una pasada de humo) |
| Tamaño del registro en marcha | **Sin medir** |

## 17. Auditoría integral de diciembre (F2-06, 12/12/2026)

Roberto decidió seguir midiendo el TMI y la agresiva. Cambios en la ejecución y en las medidas; el preset ORIGINAL no se
toca.

- **A1-G-102** `ejecucion.CuentaTMI._tamano`: el apalancamiento baja hasta que la liquidación (con el margen de
  mantenimiento de Hyperliquid, `agresiva.logica.apal_con_stop`) queda al menos un 10 % más lejos que el stop. Antes se
  usaba 0,8/apal sin mantenimiento, y con stops largos la liquidación podía caer dentro del stop. El riesgo del 0,5 % no
  cambia.
- **A1-G-103** `historia.caidas_por_etapa`: la caída máxima de la capa B se mide por etapa (≤ 100 %). Antes salía
  182,8 % porque se medía sobre el resultado acumulado de todas las etapas, incluidos los reinicios tras quiebra.
- **A1-G-104** `analista.rr_objetivo`: con la operación abierta usa el objetivo del indicador (`trade.target`). Con un
  nivel antes de 1R, el R:R es 1:1 (el Pine lo salta) y ya no «sin dato».
- **A1-G-101** la capa A se rotula «teórica (mira dentro de la vela)» en el panel y en el resumen de arriba.
- **A1-G-115, medida hecha** (`agresiva/tmi/divergencia.py`, resultado en `divergencia_2026-12-12.json`):
  - Datos: velas de 15 min de Binance (data.binance.vision, públicas) de BTC, ETH, SOL, XRP y DOGE, del 01/01/2024 al
    30/11/2026.
  - Cortes: 6 por moneda, entre el 04/02/2025 y el 19/07/2026, con las 4 semanas siguientes a cada corte.
  - Método: el indicador con TODA la historia frente al mismo indicador sembrado como en vivo (D/W/4 h/1 h con velas ya
    cerradas y repaso de ~4 800 velas de 15 min).
  - Resultado: 43 operaciones con historia completa y 43 con la cortada; las 43 coinciden en entrada, lado, salida y R
    (**0 % distintas**).
  - Límites:
    - la siembra se hizo con velas agregadas de las mismas de 15 min, mientras que en vivo vienen de Hyperliquid;
    - mide la sensibilidad a la historia corta, NO la paridad con TradingView (A1-G-114 sigue pendiente del CSV);
    - 43 operaciones son pocas: muestran que el corte no cambia nada en estas monedas y fechas, no que no pueda cambiar
      nunca.
