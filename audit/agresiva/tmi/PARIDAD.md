# The Mathematical Indicator: matriz de paridad Pine → Python → prueba

Fuente de verdad: `mathematical-indicator.pine` (1444 líneas) del repositorio
https://github.com/roan-maverick/tradingview-mathematical-indicator, commit
`8a537190d1e3ed9f59835ed5e6c7f6f87d1cb65d` (21/11/2026), licencia MIT (c) 2026 roan-maverick.

> **La paridad con TradingView NO está demostrada.** Todas las pruebas de esta tabla las escribí yo leyendo el Pine
> y la especificación. Comprueban que el Python hace lo que yo entiendo que hace el Pine, no que dé lo mismo que el
> indicador corriendo en TradingView. No hubo acceso a TradingView desde la nube. Cómo demostrarlo: ver «Prueba
> externa» al final.

Leyenda de la columna «Prueba»:
- **mano**: caso derivado a mano del Pine o de la especificación (entrada y salida esperada fijadas antes de ejecutar).
- **propiedad**: invariante (sin mirar el futuro, idempotencia, reinicio) que no depende de mi lectura de una regla.
- **indirecta**: la regla se ejercita dentro de otra prueba, pero no tiene un caso propio.
- **sin prueba**: solo revisión de código.

Las pruebas están en `tests/test_tmi.py` (clase · prueba).

| Líneas del Pine | Qué hace | Python | Prueba |
|---|---|---|---|
| 29-30 | Hipótesis dentro de la vela y alertas con la vela cerrada | `indicador.Indicador.paso` (solo velas cerradas) | propiedad: LookaheadReinicioDuplicados · test_sin_lookahead |
| 68-185 | Entradas del preset ORIGINAL | `preset.ORIGINAL`, `preset.cfg`, `preset.diferencias` | mano: PresetYAislamiento · test_preset_original_sin_cambios |
| 87-103 | Sesiones (Asia, Londres, NY, NYSE, Power) con su zona horaria | `pine.Sesiones` (zoneinfo o, sin base de zonas, `pine.ZonaFija`; ventana [inicio, fin)) | mano: SesionesYHorarioDeVerano (6 pruebas, cambio de hora de EE. UU. y UE, respaldo frente a zoneinfo 2010-2030) |
| 272 | Recorte de efectos | sin equivalente (solo dibujo) | — |
| 290 | f_tfLabel | `pine.tf_label` | mano: ReglasAMano · test_etiquetas_de_marco |
| 334-351 | f_bodyPiv (giro de cuerpos) | `pine.giro_cuerpo` | mano: ReglasAMano · test_giro_de_cuerpos |
| 353-372 | f_stair / f_stairPrev (escalera) | `pine.escalera_nueva`, `pine.escalera_paso` | mano: ReglasAMano · test_escalera_dos_maximos_y_dos_minimos_crecientes (solo subida) |
| 374-379 | f_htf (dirección y cuerpo de la vela del marco superior) | `indicador._cerrar` | mano: MarcosSuperiores · test_vela_diaria_anterior_constante_y_nueva_en_la_primera_vela |
| 383-423 | f_clean (zona limpia) | `indicador._limpia_paso` | mano: ReglasAMano · test_zona_limpia_tres_verdes_y_dos_rojas |
| 425 | f_cleanPrev | `_limpia_paso` con la vela anterior de la serie | indirecta |
| 429-430 | f_inSess | `pine.Sesiones.indice` | mano: SesionesYHorarioDeVerano · test_limites_de_sesion_fin_excluido |
| 432-433 | f_tfOk (marco estrictamente mayor que el gráfico) | `pine.tf_ok` | mano: ReglasAMano · test_en_un_grafico_de_15_min_no_se_pide_el_marco_de_15 |
| 435 | f_isNew | `indicador.alimentar` (vela nueva del marco) | indirecta |
| 441 | ta.atr(14) = RMA con semilla SMA | `pine.atr_nuevo`, `pine.atr_paso` | mano: Primitivas · test_atr_es_rma_con_semilla_sma |
| 444 | timeframe.change("D") | `pine.dia_utc` | indirecta (MarcosSuperiores) |
| 445-446 | Rango y cuerpo de la vela | `paso` | indirecta |
| 454-460 | request.security(..., expr[1], lookahead_on) | `indicador.alimentar` / `_cerrar` (el valor de la vela anterior del marco, fijo toda la vela) | mano: MarcosSuperiores; propiedad: test_sin_lookahead |
| 463 | Giro de cuerpos del gráfico (pivLtf) | `paso` → `pine.giro_cuerpo` | indirecta |
| ta.pivothigh / ta.pivotlow | Pivotes de los marcos superiores | `pine.pivote_alto`, `pine.pivote_bajo` | mano: Primitivas · test_pivotes_como_ta_pivothigh |
| 498-513 | f_breakLevel | `Indicador._check` | mano: ReglasAMano · test_niveles_fusion_rotura_y_tope |
| 515-534 | f_trimLevels (keepLvl por marco y dirección) | `Indicador._trim` | mano: ReglasAMano · test_niveles_fusion_rotura_y_tope |
| 536-552 | f_checkLevels (rotura con el cierre) | `Indicador._check` | mano: ReglasAMano · test_niveles_fusion_rotura_y_tope |
| 554 | f_closeZone | marca de zona estropeada | indirecta |
| 567-575 | f_messZones (solo niveles de 4 h, 1 h y 15 min de security: tfc 1-3) | `Indicador._mess` | mano: ReglasAMano · test_zonas_las_estropea_un_nivel_de_1h_no_uno_del_grafico |
| 577-595 | f_addLevel (fusión con tolerancia mergeAtr) | `Indicador._add` | mano: ReglasAMano · test_niveles_fusion_rotura_y_tope |
| 597-623 | f_feed | `Indicador._feed` | mano: ReglasAMano · test_niveles_fusion_rotura_y_tope |
| 625-646 | f_dailyMap (techo y suelo diarios cercanos, proxAtr) | `Indicador._daily_map` | indirecta (bloqueo en ReglasAMano · test_bloqueo_diario_va_primero, puesto a mano) |
| 648-661 | f_nextLevel (objetivo: primer nivel ≥ 1 R) | `Indicador.next_level` | indirecta (Operacion · test_objetivo_tras_el_parcial usa un objetivo fijado a mano) |
| 666-675 | Zona nueva y tope keepZones | `paso` | indirecta |
| 677-685 | f_inZone | `Indicador.in_zone` | mano: ReglasAMano · test_con_zona_limpia_arma_la_orden_en_el_maximo |
| 690-722 | Story: dos velas (D y W/H), f_resolve | `Indicador._resolve` | mano: ReglasAMano · test_story |
| 725-727 | Rango previo (preRan / preDir) | `paso` | indirecta |
| 730-736 | Índice de sesión y comienzo de sesión | `paso` + `pine.Sesiones` | mano: SesionesYHorarioDeVerano |
| 738-792 | Sesgo de la sesión (newDay, sessStart, blockCeil) | `paso` | mano: ReglasAMano · _preparar (SESSION_BIAS al empezar Londres) y test_bloqueo_diario_va_primero |
| 799-821 | f_findRange | `Indicador._find_range` | mano: ReglasAMano · test_rango_necesita_dos_velas_contrarias |
| 823-840 | f_liqGrab | `Indicador._liq_grab` | mano: ReglasAMano · test_barrido_de_liquidez |
| 899 | f_skip | evento interno `_DESCARTE` con el motivo literal del Pine | mano: ReglasAMano (tres pruebas de descarte) |
| 908-962 | Vela de ruptura → orden stop (orden de los descartes) | `paso` | mano: ReglasAMano · test_sin_zona_limpia_se_descarta, test_con_zona_limpia_arma_la_orden_en_el_maximo, test_vela_de_ruptura_demasiado_grande_va_antes_que_la_zona, test_bloqueo_diario_va_primero |
| 965-1044 | Orden en marcha: mecha (wick), rotura, cancelación por pezón, maxWait | `paso` | mano: OrdenStop (5 pruebas) |
| 1026 | Cierre de vuelta dentro del rango | `paso` | mano: OrdenStop · test_cierre_de_vuelta_dentro_del_rango |
| 1046-1049 | Cancelación | `paso` (doCancel) | mano: OrdenStop · test_rotura_sin_mecha_previa_se_cancela, test_caduca_tras_max_wait |
| 1068-1099 | En la operación: stop primero, 1 R → parcial y BE, objetivo | `paso` | mano: Operacion · test_el_stop_se_mira_primero, test_hueco_por_debajo_del_stop_sale_a_la_apertura, test_1r_parcial_y_resto_en_la_entrada, test_objetivo_tras_el_parcial |
| 1100-1105 | Demasiado rápido (fastR en fastBars) | `paso` | mano: Operacion · test_demasiado_rapido |
| 1106-1109 | Salida por tiempo `time_close − eT ≥ maxHoldMin` | `paso` | mano: Operacion · test_salida_por_tiempo_a_los_240_minutos |
| 1121-1139 | Cierre de la operación y R final | `paso` (doExit) | mano: Operacion |
| 1149-1180 | Panel de TradingView y colores | sin equivalente (solo dibujo); el panel propio es `agresiva_tmi.js` | — |
| 1183-1185 | Plots «Session bias», «State», «Trade side» | `paridad.leer_csv` los compara | mano: Paridad · test_csv_identico_da_100, test_detecta_una_diferencia |
| 1194-1228 | Paquete JSON (PACKET_SCHEMA) | `Indicador.paquete` | mano: Analista · test_ejemplo_del_repositorio_original (paquete de ejemplo del repositorio) |
| 1230-1444 | Alertas | eventos de `paso` en el orden del Pine | indirecta |

Fuera del Pine, en las capas que añade el bot:

| Pieza | Python | Prueba |
|---|---|---|
| Capa B: ninguna vela anterior a la orden la llena | `ejecucion.subvela` (t < t_desde se ignora) | CapaB · test_una_vela_anterior_a_la_orden_no_la_llena |
| Hueco a favor: se llena a la apertura | `ejecucion` | CapaB · test_hueco_a_favor_de_la_orden_se_llena_a_la_apertura |
| Límite solo si el precio la cruza | `ejecucion` | CapaB · test_limite_solo_si_el_precio_la_cruza |
| Llenada en la cuenta y cancelada por el indicador | `ejecucion` (ejecutada_divergente) | CapaB · test_orden_llenada_y_cancelada_por_el_indicador_se_cierra_divergente |
| Límites de la agresiva, tamaño por riesgo y liquidación | `ejecucion.CuentaTMI` | CapaB · test_limites_globales_de_la_agresiva, test_tamano_por_riesgo_y_liquidacion_mas_alla_del_stop |
| Reinicio y duplicados | `indicador` (estado JSON), `vivo.Diario` | LookaheadReinicioDuplicados (5 pruebas) |
| En vivo: calentamiento sin operar, reanudar, apagado | `vivo.MotorTMI` | MotorEnVivo (4 pruebas, API falsa) |
| Analista sin veto | `analista.analizar`, `analista.divergencia` | Analista (5 pruebas) |
| Aislamiento: sin órdenes, sin IA, sin TradingView | — | PresetYAislamiento · test_sin_codigo_de_ordenes_ni_ia_ni_tradingview, test_nada_de_la_raiz_importa_el_indicador |

## Calentamiento en vivo frente a historia completa

En vivo, el motor siembra las velas D, W, 4 h y 1 h y repasa las de 15 min desde el primer lunes que cabe en las 4800 últimas
(Hyperliquid sirve 5000 por marco). Comparé los eventos de las dos formas en BTC, ETH, SOL, XRP y DOGE, con 10 cortes por
moneda y los 60 días posteriores a cada corte. Resultado: 844 eventos iguales, 0 solo en una de las dos. Script en el
scratchpad de la sesión (`calentamiento.py`), no en el repositorio.

## Diferencias entre la documentación y el código

Donde la documentación y el código no coinciden, se reproduce el **código**, sin corregirlo:

1. **Zonas estropeadas.** SPECIFICATION dice que un nivel de 15 min estropea una zona. En el código, `f_messZones` solo
   corre para tfc 1-3: los niveles de 4 h, 1 h y 15 min que vienen de `request.security`. En un gráfico de 15 min, qOk
   es falso (15 no es mayor que 15), así que los niveles de 15 min salen del propio gráfico (tfc 4) y no estropean zonas.
2. **Salida por tiempo.** La especificación dice «240 min tras la entrada». El código hace `time_close − eT ≥ maxHoldMin`
   con eT = hora de APERTURA de la vela de entrada, así que sale al cierre de la vela 16 contada desde la de entrada,
   incluida esta.
3. **Objetivo.** No está en la documentación: es el primer nivel a ≥ 1 R con una tolerancia de 0,02 R, y el nivel previo
   (`pre_level`) exige al menos 0,05 R de distancia.
4. **Niveles de 15 min.** La tabla de la especificación los lista como un marco más. En un gráfico de 15 min solo existen
   como niveles del gráfico (tfc 4).
5. **Paquete ENTRY con salida en la misma vela.** Si la operación entra y sale en la misma vela, el paquete de entrada
   lleva campos nulos (los del estado ya cerrado). Se reproduce tal cual.

## Prueba externa (lo que falta para declarar paridad)

1. En TradingView, abrir el indicador original (commit de arriba, preset ORIGINAL) en un gráfico de 15 min de un perpetuo,
   con al menos 60 días visibles.
2. Exportar los datos del gráfico (Export chart data, hora UNIX). Incluye los plots «Session bias», «State» y «Trade side».
3. Opcional: capturar las alertas JSON (paquetes) en un archivo JSONL.
4. Ejecutar `python -m agresiva.tmi.paridad --csv <exportación.csv> [--paquetes <alertas.jsonl>] --ignorar-dias 30`. El
   script recalcula con las velas del propio CSV, descarta los 30 primeros días (calentamiento) y da la coincidencia vela
   a vela de los tres plots y de los paquetes.

Si hay diferencias, la herramienta da la primera vela distinta. Hasta tener ese resultado, la equivalencia con TradingView
queda **sin verificar**.
