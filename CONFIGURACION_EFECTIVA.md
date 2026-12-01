# Configuración efectiva

Generado por `python manual.py` a partir de `config.json` y del validador del bot. **No se edita a mano**: una prueba lo regenera y falla si no coincide.

- Modo: **simulado**
- Límites de la cuenta simulada: **piloto** (los del piloto real)
- Cerrojo del modo real durante la investigación: **puesto**
- Estado por defecto de las estrategias: **SOMBRA**
- Estrategias archivadas (siempre RECHAZADO): fuerza_1h, fuerza_4h, funding_1h, funding_4h, liquidaciones_1h, momentum_4h, retroceso_1h, retroceso_4h, reversion_1h, reversion_4h, ruptura_1h
- Módulos que solo observan: ballenas

## Riesgo que se aplica de verdad

| Límite | Valor | De dónde sale |
|---|---|---|
| riesgo_por_operacion_pct | 1.0 | piloto_real (simulado confirmatorio, P08-T01) |
| riesgo_abierto_max_pct | 3.0 | piloto_real (simulado confirmatorio, P08-T01) |
| max_posiciones_abiertas | 3 | piloto_real (simulado confirmatorio, P08-T01) |
| max_mismo_lado | 4 | riesgo |
| apalancamiento_max | 2 | piloto_real (simulado confirmatorio, P08-T01) |
| perdida_diaria_max_pct | 6 | riesgo |
| perdida_semanal_max_pct | 12 | riesgo |
| drawdown_max_pct | 25 | riesgo |
| duracion_max_global_h | 336 | riesgo |

## Techos del dinero real (fijos en el código)

- apalancamiento_max: 2
- max_posiciones_abiertas: 3
- perdida_diaria_max_pct: 3.0
- riesgo_abierto_max_pct: 3.0
- riesgo_por_operacion_pct: 1.0

## Carry (cuenta simulada propia)

- Activo en config.json: True
- Funding mínimo para entrar: 20.0 %/año y, además, beneficio neto adverso positivo a 72 h (≈ 124 %/año)

## Liga de estrategias (P13: solo niveles simulados)

- Activa: True · autopromoción: True · evaluación: runtime cada 60 min
- Política: liga-puertas v1 desde 2026-12-01 (hash 9679249228127fd2)
- Caducidad de una versión: 365 días · enfriamiento tras un cambio: 7 días · confianza IC90
- Nunca promociona a testnet ni a real (estados_estrategia.TRANSICIONES_AUTOMATICAS)

| Nivel | Riesgo por operación | Posiciones por estrategia | Riesgo agregado | Apalancamiento |
|---|---|---|---|---|
| SIMULADO_PROBATORIO | 0.25 % | 1 | 0.5 % | 2x |
| SIMULADO_CONFIRMATORIO | 0.5 % | 2 | 1.5 % | 2x |
| SIMULADO_APROBADO | 1.0 % | 2 | 3.0 % | 2x |

| Familia | Promocionable | Puertas |
|---|---|---|
| agresiva | sí | SIMULADO_CONFIRMATORIO: caida_max_pct=50.0, calidad_datos_min=0.9, costes_completos=True, costes_max_frac_bruto=0.6, ic_inferior_min=0.0, meses_positivos_min_frac=0.66, min_dias_naturales=60, min_n_efectivo=30, min_ops=200, r_neto_estricto=True, r_neto_min=0.0, top5_max_frac=0.5, uplift_ic=no_claramente_negativo, uplift_min=0.0 |
| carry | sí | SIMULADO_CONFIRMATORIO: adverso_positivo=True, desequilibrios_max=0, funding_realizado_min_frac=0.5, min_ciclos=30, min_dias_observacion=30, min_fechas_distintas=20, pnl_neto_min_usd=0.0 |
| direccional | sí | SIMULADO_PROBATORIO: caida_max_r=20.0, calidad_datos_min=0.9, costes_completos=True, dsr_min=0.95, ic_inferior_min=0.0, min_dias_naturales=45, min_n_efectivo=30, min_ops=60, pbo_max=0.5, r_neto_min=0.1, subperiodos=3, subperiodos_positivos_min=2, top5_max_frac=0.5, uplift_ic=no_claramente_negativo, uplift_min=0.0; SIMULADO_CONFIRMATORIO: caida_max_r=20.0, calidad_datos_min=0.9, costes_completos=True, dsr_min=0.95, ic_inferior_min=0.0, min_dias_naturales=45, min_n_efectivo=30, min_ops=60, pbo_max=0.5, r_neto_min=0.1, subperiodos=3, subperiodos_positivos_min=2, top5_max_frac=0.5, uplift_ic=favorable, uplift_min=0.0; SIMULADO_APROBADO: caida_max_r=20.0, calidad_datos_min=0.9, costes_completos=True, dsr_min=0.95, ic_inferior_min=0.0, min_dias_naturales=45, min_n_efectivo=30, min_ops=60, pbo_max=0.5, r_neto_min=0.1, subperiodos=3, subperiodos_positivos_min=2, top5_max_frac=0.5, uplift_ic=favorable, uplift_min=0.0 |
| selector | no | un selector promovido volvería a decidir qué se opera (ADR-001): lo decide Roberto |
