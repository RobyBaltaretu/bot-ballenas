# Notas de cada tarea del plan

Una entrada por tarea terminada, con lo que pide el §10 del plan: resumen para Roberto, archivos tocados, la prueba que
demuestra el problema y la que demuestra la solución, el resultado de la batería y lo que queda sin comprobar. El estado
de todas las tareas está en `TAREAS.md`.

---

## P01-T01 — Estados formales de estrategia

**Resumen.** Cada estrategia tiene ahora un único estado: `INVESTIGACION`, `SOMBRA`, `SIMULADO_VALIDACION`,
`CANDIDATO_TESTNET`, `PILOTO_REAL` o `RECHAZADO`. Solo dos pueden crear órdenes: `SIMULADO_VALIDACION`, en simulado, y
`PILOTO_REAL`, en real. Por defecto todo es `SOMBRA` (ADR-001, aprobada por ti). **Efecto práctico:** cuando se fusione,
la cuenta simulada deja de abrir operaciones nuevas. Cada señal queda en el ledger como decisión rechazada («estado
SOMBRA…») y se sigue como sombra. Para que una estrategia vuelva a operar en simulado hay que escribirlo a mano en
`config.json` (`estados_estrategia.estrategias.<clave> = "SIMULADO_VALIDACION"`).

**Archivos.**
- `estados_estrategia.py` (nuevo, en `promocion.ARCHIVOS_CODIGO`): estados, transiciones cerradas y quién opera dónde.
- `configuracion.py`: `DEFECTOS["estados_estrategia"]` y su validación. `CANDIDATO_TESTNET` y `PILOTO_REAL` no se
  pueden escribir en la configuración.
- `bot.py`, en `procesar_candidatas`: aplica el estado antes del cerebro. `--validar-config` muestra los estados.
- `config_panel.py`: `estados_estrategia` añadido a `PROHIBIDOS`, así que el panel no lo puede cambiar.
- `tests/comunes.py`: las pruebas de mecánica usan `SIMULADO_VALIDACION`; las de estados usan el valor de producción.

**Pruebas.**
- `tests/test_estados_estrategia.py`: las 36 transiciones posibles, la aprobación humana, quién opera en cada modo, la
  configuración y el panel.
- `tests/test_bot.py` (`test_estado_*`): con el valor de producción, una señal no cambia nada de `papel.json` y solo
  abre una sombra. `RECHAZADO` no opera y `SIMULADO_VALIDACION` sí. En real, sin promoción, no opera aunque la
  configuración diga validación.
- Mutación: quitando la barrera del estado en `bot.py`, las 6 ejecuciones de `test_estado_*` fallan; restaurada,
  pasan.
- Batería: `Ran 1024 tests` → `OK`.

**Límites.**
- La cartera direccional de funding sigue fuera de esta barrera hasta P01-T04, que la archiva.
- La transición entre estados es una función con pruebas. Todavía no hay ningún comando que la ejecute, a propósito:
  el estado se cambia editando `config.json` a mano.
