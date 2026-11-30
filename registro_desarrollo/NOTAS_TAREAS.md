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

---

## P01-T02 — Cerebro, memoria y exploración amplia a sombra

**Resumen.** El cerebro ya no abre, veta ni dimensiona nada. Sigue prediciendo, y su veredicto se guarda en el ledger
(`decision.cerebro`, con `solo_mide: true` en el plan) y en la sombra, así el probador puede seguir comparando las
señales que habría aceptado con las que habría rechazado. La memoria ya solo medía (CP-E04); se mantiene así. La
exploración amplia deja de operar: `_puede_explorar` responde siempre que no, aunque `config.json` conserve
`exploracion_amplia.activa = true`. Qué opera lo decide el estado de la estrategia (P01-T01), y hoy todo está en
`SOMBRA`.

**Archivos.**
- `bot.py`: se quitan la puerta del cerebro y la vía de exploración amplia.
- `cerebro_vivo.py`: docstring.
- `configuracion.py`: `exploracion_amplia.activa = false` por defecto, con comentarios.
- `promocion.py`: `exploracion_amplia` y `cerebro.exploracion_simulado` pasan a `CONFIG_SIN_EFECTO`.

**Pruebas.** Cuatro pruebas de `tests/test_bot.py` comprobaban lo contrario (que el cerebro vetaba o que la exploración
operaba). Se han sustituido por:
- `test_el_cerebro_solo_mide_su_no_no_veta`;
- `test_el_si_del_cerebro_no_abre_una_estrategia_en_sombra`;
- `test_exploracion_amplia_heredada_no_reactiva_nada`;
- `test_exploracion_nunca_puede_operar_con_ningun_umbral`;
- `test_el_ledger_guarda_el_veredicto_del_cerebro_que_solo_mide`.

Batería: `Ran 1026 tests` → `OK`.

**Límites.** Las posiciones de exploración que ya estén abiertas cuando se fusione se gestionan y se cierran como
siempre; no se abren nuevas. El panel todavía describe el cerebro como «el que decide»: se corrige en P09-T01/T06.

---

## P01-T04 — Cartera direccional de funding archivada

**Resumen.** La cartera direccional de funding ya no rebalancea los lunes ni propone patas, aunque `config.json` diga
`activa: true` (el `config.json` actual lo dice). Si alguna candidata marcada como suya llegara, se rechaza con
«ARCHIVADA» en el ledger. El panel la muestra como archivada. No se borra nada: `cartera_funding.py` sigue en el
repositorio y su historia sigue en el ledger. Las patas que estén abiertas cuando se fusione se gestionan y cierran
como cualquier posición. **El carry cubierto (`carry/`) no se toca.**

**Archivos.**
- `bot.py`: se quita la llamada del ciclo, `_candidatas_cartera_funding` devuelve siempre `[]`, rechazo explícito en
  `procesar_candidatas` y `cartera_funding.archivada = true` en `panel_datos.json`.
- `panel_web/assets/js/vistas/estrategias.js`: tarjeta «Archivada».
- `configuracion.py`: comentario.
- `promocion.py`: `cartera_funding.py` pasa a los archivos sin efecto y `cartera_funding` a `CONFIG_SIN_EFECTO`.

**Pruebas.**
- En `tests/test_cartera_regimen.py`, cuatro pruebas exigían que la cartera abriera o rebalanceara. Se han sustituido
  por `test_cartera_archivada_no_propone_ni_opera_aunque_config_la_active` (no cambia nada en `papel.json`) y
  `test_panel_marca_la_cartera_como_archivada`.
- Siguen las pruebas puras de `cartera_funding.py` (selección y equilibrio), por si se estudia como historia.
- Batería: `Ran 1024 tests` → `OK`.

**Límites.** El estado guardado de la cartera (`estado.json → cartera_funding`) se conserva tal cual: solo se lee
para el panel.
