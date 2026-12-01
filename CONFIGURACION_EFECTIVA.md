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
