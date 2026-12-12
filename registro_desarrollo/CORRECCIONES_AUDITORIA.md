# Correcciones de la auditoría integral de diciembre de 2026

Progreso del encargo de `auditoria_integral_2026-12/13_PROMPT_CLAUDE_CODE.md` (rama de la auditoría
`claude/audit-algo-trading-bot-nua1pw`). Si la sesión se corta, se continúa desde aquí.

## Dónde se trabaja

- **Caso B** (contenedor en la nube): sin `bot.log`; `panel_datos.json` y `registro/ledger.jsonl` del repositorio son
  copias antiguas, no el estado en vivo. El estado en vivo se lee solo con GET a la API del panel.
- **Rama:** el entorno solo deja subir a `claude/awesome-heisenberg-0gfa2a`, así que todas las fases van en esa rama,
  con un commit por tarea (no en `desarrollo/correcciones-auditoria-fase-N`).
- **Partida:** `main` en `ac8d0b9` (el código auditado es `8c7a665`; `ac8d0b9` solo cambia el panel).
- **Pruebas al empezar:** 1518 (todas pasan).

## Tareas

| Tarea | Hallazgos | Estado | Commit | Huella |
|---|---|---|---|---|
| F0-01 | A1-Q-001, A3-I-001 | hecha | (ver git log: «F0-01») | cambia (laboratorio.py, motor.py, bot.py, laboratorio_semanal.py) |

## Decisiones de Roberto

| Pregunta | Respuesta |
|---|---|
| (pendientes: paso 0.3) | — |

## En curso

- Siguiente: paso 0.1 (diagnóstico en vivo) y paso 0.3 (preguntas).

## Notas por tarea

### F0-01 · Laboratorio

- Antes: `auditor3/scripts/3A_lab_con_aprendizaje.py` → `AttributeError: 'Memoria' object has no attribute 'valorar'`
  (laboratorio.py:888). Reproducido también de punta a punta con datos sintéticos.
- Arreglo: fuera `con_aprendizaje` y `validacion_con_aprendizaje` (nadie más la leía; `motor.py` tenía una rama muerta
  con `supera_solo_con_aprendizaje`, que tampoco existe ya). La memoria solo se simula con `--guardar-memoria`.
- Bloques informativos envueltos con `laboratorio.informativo` (régimen, libro, Binance/Bybit, preregistro, CSV) y
  anotados en `estrategia_elegida.json → errores_informativos`. Lo que decide sigue fallando en voz alta.
- `laboratorio_semanal.ultima_ejecucion` / `toca_reintento`: la agenda repite un laboratorio fallido ≥ 20 h después.
- Taller: «mal» si el último laboratorio terminó con código ≠ 0; enseña el código de salida.
- `tests/test_laboratorio_humo.py`: `laboratorio.main()` completo con `--desde-version` en una copia temporal sin red;
  un `AttributeError` inyectado en lo que decide hace fallar la prueba. Falla con el código de `main`, pasa con el arreglo.
- Pendiente en el PC (Roberto): fusionar, `/aplicarconfig` y `/laboratorio` (o esperar a la agenda del domingo).
