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

---

## P01-T03 — Ballenas y contexto externo, solo observación

**Resumen.**
- Las ballenas ya no vetan entradas de otras estrategias, ni con `ballenas.usar_como_veto = true` (el `config.json`
  actual lo tiene). En cada decisión se guarda si **habrían** vetado (`decision.observado.veto_ballenas_hipotetico`)
  para poder medirlo.
- Las señales del módulo de ballenas no operan ni aunque se declaren `SIMULADO_VALIDACION`
  (`estados_estrategia.MODULOS_SOLO_OBSERVACION`), hasta que una ablación demuestre que aportan.
- Binance/Bybit y el resto del contexto externo solo alimentaban al cerebro, que desde P01-T02 solo mide.
- Cada señal registra ahora la disponibilidad y la antigüedad de los datos externos (`senal.contexto.externos`).

**Archivos.**
- `bot.py`: veto convertido en rasgo observado, bloqueo del módulo de ballenas y `_telemetria_externos`.
- `estados_estrategia.py`: `MODULOS_SOLO_OBSERVACION`.
- `config_panel.py`: se retira el interruptor «Usar ballenas como veto».
- `promocion.py`: `ballenas.usar_como_veto` pasa a `CONFIG_SIN_EFECTO`.

**Pruebas** (en `tests/test_bot.py`).
- `test_datos_externos_opuestos_dan_la_misma_orden_base` (A/B): en A, las ballenas cargan en contra con el veto
  heredado activo; en B no hay datos externos. La decisión, el tamaño y el riesgo son idénticos, y la telemetría
  distingue los dos casos. Con el veto antiguo, A quedaría rechazada y la prueba fallaría.
- `test_ballenas_solo_observan_aunque_su_estado_sea_validacion`.
- Batería: `Ran 1028 tests` → `OK`.

**Límites.** La ablación que podría devolver efecto a las ballenas y al contexto externo es P07-T04.

---

## P01-T06 — Analista IA fuera del runtime

**Resumen.** El analista de IA (Groq) ya no corre. El hilo del panel que lo lanzaba cada 10 minutos solo archiva el
veredicto de cada periodo, que es determinista. El panel ya no muestra texto de IA. «Objetivo → Resumen» y el
«Informe del día» de la portada enseñan cifras calculadas por código (`veredicto.resumen_determinista`, con la
fuente indicada), incluida la media sin las dos mejores operaciones. Se retiran del panel las pestañas «Operaciones
revisadas» y «Escéptico», el marcador de la IA, la comprobación de consumo de IA del Taller y la opinión del escéptico
en el detalle de cada operación. No se ha leído ni tocado `GROQ_API_KEY`.

`analista_ia.py` queda **archivado** en el repositorio, sin que nada del runtime lo importe. Sus pruebas siguen,
siempre con Groq simulado, por si se quiere consultar la historia de `registro/analista/`. Ninguna decisión dependía de
su texto.

**Archivos.**
- `panel.py`: sin `import analista_ia`; `bucle_analista` pasa a `bucle_veredicto`; `/api/objetivo` usa el resumen
  determinista; se elimina `contexto_investigacion`, que ya no se usaba.
- `veredicto.py`: `resumen_determinista`.
- `panel_web/assets/js/vistas/objetivo.js` e `inicio.js`.

**Pruebas.** `tests/test_sin_analista_ia.py`:
- ningún módulo del runtime importa el analista ni contiene la URL o la clave de Groq;
- el panel no arranca el hilo del analista;
- el resumen da cifras conocidas a mano, respeta la puesta a cero y es determinista.

Batería: `Ran 1033 tests` → `OK`.

**Límites.** `investigacion.py` sigue leyendo `registro/analista/ideas_pendientes.jsonl` si existe. Ya no se generan
ideas nuevas, así que la lista solo puede vaciarse.

---

## P01-T07 — Macro, CoinGlass y liquidaciones fuera del runtime

**Resumen.**
- El bot ya no genera candidatas inferidas de liquidaciones. Antes las seguía en sombra; las cifras eran +0,006 R en
  sombra y −0,039 R en laboratorio.
- El panel ya no tiene la vista «Parte del mar» (calendario macro) ni su `/api/macro`. El efecto medido de macro era
  −0,006 R con p = 0,94.
- El diagnóstico ya no consulta CoinGlass, que estaba inactivo.
- Se conservan los estudios: `calendario_macro.py` e `investigacion.estudio_macro`, `mercado.senales_liquidaciones` y
  `coinglass.py` (archivado), con sus pruebas.

**Archivos.**
- `bot.py`, `panel.py` y `diagnostico.py`.
- `panel_web/assets/js/app.js`, `vistas/mas.js` e `index.html`.
- `panel_web/assets/js/vistas/macro.js` se elimina; sigue en la historia de git.

**Pruebas.**
- `tests/test_sin_macro_coinglass_liquidaciones.py`: no hay candidatas de liquidaciones, el panel no sirve macro,
  ningún módulo del runtime importa CoinGlass, el diagnóstico sin claves no falla y los estudios siguen.
- De paso se corrige la expresión regular de `tests/test_sin_analista_ia.py` (P01-T06): no buscaba por líneas.
  Comprobado: si se añade `import analista_ia` a `panel.py`, la prueba falla.
- Batería: `Ran 1038 tests` → `OK`.

**Límites.** El bot sigue grabando interés abierto y precio (`mercado.py`). Es barato y lo necesita el estudio. Los
estilos CSS de «Parte del mar» siguen en `app.css` y se limpiarán en P09-T01.

---

## P01-T08 — Memoria reducida al probador mínimo

**Resumen.** La memoria ya solo guarda cada señal (real, sombra, shadow o aspirante) con su resultado y el veredicto
medido del cerebro, para que el probador compare las aceptadas con las rechazadas. Se retiran:
- los vecinos más cercanos (`valorar`). La vía memoria daba n = 7 y −0,822 R;
- el veto de ballenas por reputación (`vetada`). La reputación se sigue mostrando en el panel, pero ya no salta
  ninguna ballena;
- la lectura de `aprendizaje_lab.json`, que solo usaban los vecinos. El laboratorio puede seguir escribiéndolo.

**Esquema versionado y migración no destructiva.**
- `aprendizaje.json` lleva `version_esquema: 2` y un historial de migraciones.
- Los registros antiguos se conservan con todos sus campos, aunque los de `CAMPOS_OBSOLETOS` ya no se leen.
- Ya no se eliminan al cargar los casos `backtest`, como hacía la versión anterior; solo se excluyen de los cierres.
- Lo que excede `MAX_REGISTROS` se añade a `aprendizaje_archivo.jsonl` en vez de borrarse.

**Archivos.**
- `aprendizaje.py`.
- `bot.py`: sin juicio de memoria ni veto de ballenas.
- `config_panel.py`: se retira la sección «Aprendizaje».
- `promocion.py`: el bloque `aprendizaje` pasa a `CONFIG_SIN_EFECTO`.

**Pruebas.**
- `tests/test_memoria_minima.py`: fixture en formato v1 con campos obsoletos y backtest; la migración lo conserva
  todo; el backtest no cuenta como cerrado; el probador compara; lo que sobra se archiva y no se pierde nada.
- Pruebas de `test_bot`, `test_sin_relajacion`, `test_investigacion` y `test_validacion_promocion` adaptadas: la
  memoria no se consulta y `aprendizaje` ya no entra en la huella.
- Batería: `Ran 1041 tests` → `OK`.

**Límites.** `evaluar_filtro` queda como función de análisis offline sobre registros antiguos. El campo `aprendizaje`
de cada decisión del ledger ahora contiene el texto de la decisión (estado de la estrategia y lo que diría el cerebro).

---

## P08-T05 — Modo real inaccesible durante la investigación

**Resumen.** Nuevo cerrojo `cerrojo_real.INVESTIGACION = True`:
- El bot se niega a arrancar en real **antes de leer ninguna clave** o crear ningún cliente.
- Los procesos de investigación (laboratorio e investigación) arrancan sin variables `HL_*` ni ninguna que contenga
  `WALLET`, `PRIVATE`, `SECRET`, `MNEMONIC` o `SEED`. `laboratorio_semanal.py` carga `.env` solo para Telegram y
  quita esas variables al momento.

Rutas comprobadas: el panel no puede cambiar `modo`, `real`, `piloto_real` ni `red`; ningún comando cambia el modo; el
carry solo funciona con `modo = simulado`. Para levantar el cerrojo hay que editar `cerrojo_real.py` a mano, lo que
cambia la huella. Además hacen falta `promocion.py` y tu aprobación expresa.

**Archivos.**
- `cerrojo_real.py` (nuevo, en `ARCHIVOS_CODIGO`).
- `bot.py`: `crear_cliente` y `_lanzar_aparte`.
- `laboratorio_semanal.py`.

**Pruebas.**
- `tests/test_cerrojo_real.py`:
  - el arranque en real falla sin leer claves (un entorno que revienta si se lee) y no crea ningún `Exchange`;
  - simulado y shadow siguen arrancando;
  - la investigación se lanza sin credenciales;
  - el filtro de entorno funciona;
  - panel, comandos y carry no abren ninguna vía hacia real.
- Las dos pruebas de `CrearCliente` que comprueban las barreras de la subcuenta levantan el cerrojo solo dentro de la
  prueba, para que sigan probando algo real.
- Mutación: sin la llamada al cerrojo, `test_real_no_arranca_ni_lee_claves` falla.
- Batería: `Ran 1050 tests` → `OK`.

**Límites.** El proceso del panel sigue cargando `.env`, porque necesita `PANEL_PASSWORD`, aunque nunca crea clientes
de órdenes. Si se quiere, quitar también allí las `HL_*` es un cambio de una línea en `panel.py`.

---

## P09-T03 — Panel remoto endurecido (sin quitar el túnel sin clave, ADR-004)

**Resumen.** Tal como decidiste, `tunel_sin_clave` se queda y no se exige contraseña. Lo que se ha hecho es demostrar
con una matriz de pruebas que esa vía solo sirve para mirar. Se prueban seis variantes de cabeceras de túnel o proxy,
incluidas una en minúsculas y otra que dice ser `127.0.0.1`. En todas se ve el panel, pero las cuatro rutas de escritura
(comando, incidente, configuración y restaurar) responden 403, aunque `comandos_remotos` esté activado. Desde el propio
equipo también se rechaza: sin token, con otro origen, con `Sec-Fetch-Site: cross-site` o con otro tipo de contenido.
Desde el propio equipo, la configuración no puede tocar el modo, `piloto_real`, el propio túnel ni los estados de
estrategia. Además, el proceso del panel quita de su entorno las credenciales de Hyperliquid al arrancar; nunca las
necesitó.

**Archivos.** `panel.py` (limpieza de credenciales al arrancar).

**Pruebas.**
- `tests/test_panel_bypass.py` (4 pruebas con decenas de casos). Usa `load_tests` para no repetir las heredadas.
- Mutación: si se permite mandar por el túnel sin clave, fallan 25 casos.
- Batería: `Ran 1054 tests` → `OK`.

**Límites.** No se ha encontrado ninguna ruta de escritura sin protección. Lo que sigue expuesto sin contraseña por el
túnel es la **lectura**: saldo, posiciones, operaciones y registros. Es la consecuencia aceptada de ADR-004.

---

## P10-T03 — Finales de línea fijos en el repositorio

**Resumen.** Nuevo `.gitattributes`: LF para el código (`.py`, `.js`, `.html`, `.css`, `.sh` y unidades de systemd) y
CRLF para los `.bat`. No reescribe ningún archivo: el índice ya estaba así, y los `.json` de datos no se tocan.
Comprobado a mano con un clon `core.autocrlf=true`: sin el archivo, `bot.py` salía con 2451 líneas CRLF; con él,
ninguna.

**Archivos.** `.gitattributes` y `tests/test_codificacion.py`.

**Pruebas.** `test_gitattributes_fija_lf_en_codigo_y_crlf_en_bat`. Batería: `Ran 1055 tests` → `OK`.

---

## P10-T04 — Sin `ResourceWarning` en la batería

**Resumen.**
- `tests/test_panel_web.py:161` abre `inicio.js` con un gestor de contexto.
- Los ayudantes `get` y `post` de `tests/test_panel_observabilidad.py` cierran las respuestas `HTTPError`, que eran el
  origen de los otros siete avisos.
- No se silencia ningún aviso globalmente.

**Pruebas.**
- Las cuatro suites del panel pasan con `-W error::ResourceWarning`.
- Batería: `Ran 1055 tests` → `OK`, con **0** `ResourceWarning` en la salida. Antes había 8.

---

## P10-T05 — Sin dependencias del reloj real

**Resumen.**
- El arreglo de fecha de la revisión estaba en `tests/test_cartera_regimen.py`. Aquella prueba se sustituyó en
  P01-T04, al archivar la cartera.
- Para buscar casos parecidos he creado `tests/reloj_desplazado.py`, que pasa la batería entera con el reloj desplazado
  N días, moviendo a la vez `time.time`, `datetime.now`/`utcnow` y `date.today`.
- Con +365 días solo fallaba `test_un_archivo_muy_antiguo_sigue_ahi`: calculaba el nombre del archivo con
  `time.gmtime()` y además podía fallar al cruzar la medianoche UTC. Ahora usa un reloj fijo, inyectado con
  `mock.patch("mercado.time.time")`.

**Pruebas.**
- La batería pasa con desfases de −400, +365 y +1500 días.
- Batería normal: `Ran 1055 tests` → `OK`.

**Límites.** El desplazamiento no cubre el `mtime` de los archivos. Las pruebas que comparan `os.path.getmtime` con el
reloj no se pueden comprobar así; con el reloj real pasan.

---

## P02-T01 — Ledgers principal, sombra y carry separados

**Resumen.** El ledger pasa al esquema v2, con separación **lógica** y sin tocar los archivos existentes. Cada evento
lleva:
- `cuenta`: `principal`, `carry` o `sombra`;
- `experimento`: la estrategia o experimento;
- `naturaleza`: `FILL_REALISTA` (ejecución contra la cuenta, simulada con precios reales o real), `HIPOTETICO` (shadow,
  backtest, estimados) o `INFORMATIVO` (señales, decisiones, errores; no mueven dinero).

La naturaleza no se puede forzar al escribir ni se admiten cuentas inventadas. Los eventos v1 se migran al leer con la
misma regla: es reproducible y el archivo no se reescribe. Una operación con un solo evento hipotético queda
`HIPOTETICO`. `pnl_principal()` y `sumable_al_principal()` son el invariante: solo lo `FILL_REALISTA` de la principal
suma al PnL. El panel, en simulado o real, ya solo cuenta las cerradas que cumplen ese invariante.
`resumen_por_cuenta()` da el recuento para conciliar por cuenta y en global.

**Desviación respecto al plan.** El plan pedía dos naturalezas. He añadido `INFORMATIVO` para los eventos que no mueven
dinero (señal, decisión, error…), porque llamarlos «hipotéticos» o «fills» confundiría.

**Archivos.** `ledger.py`, `panel.py` (`filas_cerradas`) y `tests/test_contabilidad_ledger.py` (versión 2).

**Pruebas.**
- `tests/test_ledger_cuentas.py`: campos de cada evento, rechazo de naturaleza forzada y de cuentas inventadas, lo
  hipotético no suma (ni con un fill estimado dentro de una operación simulada), migración v1 reproducible sin
  reescribir, y el panel excluye lo hipotético.
- Batería: `Ran 1060 tests` → `OK`.

**Límites.**
- La separación es lógica: los eventos siguen en un único `ledger.jsonl`.
- La cuenta agresiva no escribe en este ledger; tiene su propio `papel_agresiva.json`.
- Las sombras de la memoria viven en `aprendizaje.json`, no en el ledger.

---

## P02-T02 — Trazabilidad por señal

**Resumen.** `trazabilidad.py` reconstruye **offline**, solo a partir del ledger, una ficha por señal con esquema
versionado (`ESQUEMA`, v1). Contiene:
- identidad: id, estrategia, versión y huella de la definición, cuenta, naturaleza y estado de la estrategia;
- tiempos: de la información (cierre de vela), de la señal, de la ejecución y del cierre;
- mercado: lado, régimen de BTC, rasgos y disponibilidad de datos externos;
- ejecución: precio teórico y ejecutado, deslizamiento, comisiones, funding y base;
- decisión: aprobada o no, motivos y lo que habría hecho el cerebro;
- resultado: causa de salida, USD, riesgo y R.

Lo que no consta queda en `None`. Un cierre sin riesgo deja R en `None` y la ficha `incompleta`; no se inventa nada.
Los eventos repetidos (misma `id`) cuentan una sola vez. Los campos desconocidos se conservan en `extra`. El bot ahora
guarda en cada señal la huella de la definición de la estrategia (`huella_estrategia`).

**Archivos.**
- `trazabilidad.py` (nuevo, sin efecto).
- `bot.py`: `huella_estrategia` en el evento `senal`.
- `promocion.py`: clasificación del nuevo archivo.

**Pruebas.**
- `tests/test_trazabilidad.py`: reconstrucción de todas las cifras de una operación, calculadas a mano; todo el ledger
  duplicado sin cambiar el resultado; cierre incompleto; misma ficha tras «reiniciar»; validación de tipos y campos.
- Batería: `Ran 1065 tests` → `OK`.

**Límites.**
- Las señales de antes de este cambio no tienen huella (`None`).
- La base solo aparece si la estrategia la tenía entre sus rasgos.

---

## P02-T03 — Tres referencias obligatorias

**Resumen.** `referencias.py` compara cualquier política con tres referencias:
- **no operar**;
- **todas las señales válidas**;
- **regla simple**: solo las señales a favor del régimen de BTC, sin cerebro ni contexto.

Las cuatro se calculan sobre el mismo conjunto de señales y con el mismo R por señal. Para cada referencia da el exceso
emparejado (total y medio), un IC95 bootstrap con semilla fija y la caída máxima. Para que la regla simple tenga datos
a partir de ahora, el bot guarda en los rasgos de cada señal el régimen de BTC (`btc_alcista`); solo se registra.

**Cifras con la instantánea de git** (`aprendizaje.json` del 29/11, SHA-256 `59cbca9c…`;
comando: `python referencias.py aprendizaje.json`).

| | n | R total | Exceso frente a todas las válidas (n = 905) | IC95 del exceso medio |
|---|---|---|---|---|
| Lo operado | 41 | −4,98 R | −61,4 R | [−0,135; +0,000] R |
| Lo que el cerebro aceptaría | 36 | +11,06 R | −45,4 R | [−0,118; +0,018] R |

37 señales sin resultado no se cuentan. La regla simple no tiene datos históricos: el régimen no se guardaba (n = 0).
**Ojo:** en esta instantánea, el R de lo no operado sale de la simulación de la sombra y el de lo operado, de fills
simulados. No es todavía «la misma ejecución». Por eso estas cifras **no son concluyentes** y no deben usarse para
decidir nada. La comparación homogénea es P02-T04.

**Archivos.**
- `referencias.py` (nuevo, sin efecto, con `main`).
- `bot.py`: `rasgos.btc_alcista`.
- `promocion.py`: clasificación del nuevo archivo.

**Pruebas.**
- `tests/test_referencias.py`: excesos conocidos de antemano (+3 frente a no operar, +2 frente a todas, 0 frente a la
  regla simple), caída máxima, IC reproducible, señales sin R y conversión desde la memoria.
- Batería: `Ran 1070 tests` → `OK`.

---

## P02-T04 — Comparación homogénea de aceptadas y rechazadas

**Resumen.** `referencias.comparar_cerebro` reproduce la cifra bruta del probador y la descompone.

**Bruta** (instantánea de git del 29/11, `aprendizaje.json` `59cbca9c…`): aceptadas n = 36, +0,307 R; rechazadas
n = 103, +0,617 R; diferencia **−0,310 R**. Coincide con la auditoría.

**Confusores encontrados:**
- **Ejecución distinta:** 17 de las 36 aceptadas son fills (se operaron); 101 de las 103 rechazadas son sombras
  modeladas.
- **Mezcla de estrategias:** el 62 % de las rechazadas son `momentum_4h` (64); entre las aceptadas domina
  `ruptura_4h` (24).

**Homogénea:** solo sombras (la misma ejecución modelada), por estrategia (solo los estratos que tienen las dos ramas),
en la ventana temporal común, ponderada e IC bootstrap estratificado. Resultado: n = 109, diferencia **−0,011 R**,
IC95 **[−0,525; +0,513]**. Por estrato:
- `ruptura_4h`: +0,56 (11 frente a 21);
- `momentum_4h`: −1,27 (4 frente a 64);
- `funding_4h`: +0,69 (1 frente a 8).

Excluidas: 19 por ejecución distinta, 3 fuera de la ventana y 8 de estrategias sin pareja.

**Lectura honesta:** el −0,31 bruto venía sobre todo de los confusores. Ajustado, **no hay evidencia ni de que el
cerebro filtre bien ni de que filtre mal**: el intervalo incluye de sobra tanto 0 como ±0,5 R. Es una correlación, no
causalidad, y hay muy pocos casos por estrato.

**Pruebas.**
- `tests/test_referencias.py`, clase `AceptadasRechazadas`: un caso de la paradoja de Simpson en el que la bruta da
  < −1 R y la homogénea, 0 exacto, contando cada exclusión; sin pareja no se fuerza; misma cifra bruta que el probador.
- Batería: `Ran 1073 tests` → `OK`.

**Comando:** `python referencias.py aprendizaje.json` (línea `cerebro_aceptadas_rechazadas`).

---

## P02-T05 — Informes de concentración

**Resumen.** `referencias.concentracion` muestra de qué depende un resultado:
- reparto por lado, régimen, moneda, estrategia y mes;
- la suma de las 1, 2 y 5 mejores operaciones, y el total sin ellas;
- el índice Herfindahl sobre la contribución absoluta y el n efectivo (1/HHI);
- el aviso `depende_de_una` si el resultado es positivo pero sin la mejor operación sería ≤ 0.

El resumen determinista del panel (P01-T06) lo incluye y lo dice en texto, así que todo informe de rendimiento del
panel muestra ya la concentración.

**Pruebas.**
- `tests/test_referencias.py` (`Concentracion`): una ganancia de +1 R que depende de una sola operación de +10 R, con
  HHI = 109/361 calculado a mano, y un caso repartido con n efectivo de 10.
- `tests/test_sin_analista_ia.py`: el resumen lo avisa.
- Batería: `Ran 1076 tests` → `OK`.

---

## P02-T06 — Invariantes contables y cierre incompleto

**Resumen.** Pruebas de propiedades sobre la cuenta simulada: seis secuencias aleatorias de 40 pasos, con órdenes y
movimientos de precio y semilla fija, para que sean reproducibles. Después de cada paso se comprueba:
1. patrimonio = efectivo + resultado no realizado;
2. **sin doble conteo**: variación del efectivo = PnL cerrado − comisiones + funding de los fills;
3. cada posición sale de la suma de sus fills;
4. al reiniciar (releer `papel.json`), efectivo y posiciones son idénticos y los invariantes se siguen cumpliendo.

Una prueba de control comprueba que el invariante **detecta** un PnL sumado dos veces. Un cierre marcado como
contabilidad incompleta deja PnL y R en `None` aunque haya fills: no se inventa.

La conciliación entre panel y ledger con tolerancia ya existía (CP-A14, `conciliacion_pnl.py`, 5 USD) y tiene sus
pruebas. No se ha tocado.

**Archivos.** `tests/test_invariantes_contables.py` (nuevo). No hacía falta cambiar código: los invariantes ya se
cumplían.

**Pruebas.** Batería: `Ran 1079 tests` → `OK`.

**Límites.** El funding casi no aparece en estas secuencias porque transcurren dentro de una misma hora. El invariante
lo incluye, pero su cobertura de verdad está en las pruebas de funding que ya existen.

---

## P03-T01 — Modelo único de costes

**Resumen.** `modelo_costes.py` (versión 1) pasa a ser la única fuente de costes. Tiene tres escenarios:
- **optimista**: entrada maker y mitad del deslizamiento;
- **central**: lo que ya suponía el bot;
- **adverso**: todo taker, el doble de deslizamiento y deslizamiento severo si se sale por stop.

Los costes se calculan por tamaño y mercado: el impacto sale del libro (`riesgo.impacto_pct`) o, si no hay libro, de
una ley de raíz cuadrada sobre la profundidad; si no hay ningún dato, queda marcado `impacto_conocido: false`. El
funding solo cuenta si va en contra. Ningún componente puede ser negativo: un coste nunca mejora el resultado.

Ahora usan este modelo `estrategia.costes` (cuenta simulada y sombras), `riesgo.coste_esperado_pct` y las comisiones y
el deslizamiento mínimo del laboratorio. **No cambia ninguna cifra**, y hay una prueba que lo exige.

**Archivos.**
- `modelo_costes.py` (nuevo, en `ARCHIVOS_CODIGO`).
- `estrategia.py`, `riesgo.py` y `laboratorio.py`.

**Pruebas.**
- `tests/test_modelo_costes.py`: unidades calculadas a mano, escenarios ordenados, monotonía por tamaño (libro y raíz
  cuadrada, infinito si el libro no alcanza), signo (el funding y la horquilla a favor no restan), coste en R y mismas
  cifras que antes en todos los consumidores.
- Batería: `Ran 1085 tests` → `OK`.

**Límites.** Los escenarios optimista y adverso todavía no se publican en los informes del laboratorio; su
`escenarios_estres` ya duplicaba los costes. Usarlos de forma sistemática y calibrarlos con datos es P03-T02/T03.

---

## P03-T04 — Gaps, marca, mechas y stops

**Política conservadora** (vigente, cada regla con su prueba):
- Si en la misma vela se tocan el stop y el objetivo, cuenta el stop.
- Si el precio abre más allá del stop (hueco), la salida se ejecuta a la apertura, que es peor.
- Una mecha de 1 minuto que cruza el stop y vuelve lo cierra.
- Los TP y SL se activan con el **precio de marca**, no con el mid.
- El stop se ejecuta contra el libro, peor que el trigger.
- La liquidación estimada va antes que el stop.
- Sin historia de precios, no se inventa nada.

**Lo nuevo.**
- `tests/test_escenarios_stop.py` registra esas reglas con la ruta exacta de la prueba de cada una (si alguna se
  borra o se renombra, falla).
- Pruebas metamórficas de causalidad: cambiar las velas futuras no altera el estado después de la vela k, y la vela
  aún abierta no se usa.
- Falta de precio: una sombra sin mid ni velas no avanza ni se cierra.

**Pruebas.** Batería: `Ran 1089 tests` → `OK`. No hacía falta cambiar código.

---

## P03-T02 — Precio ejecutable público junto al fill simulado

**Resumen.**
- Cada decisión guarda una foto **pública** del libro (`plan.libro_publico`: bid, ask, profundidad de 5 niveles, hora
  del libro y hora local). Es el mismo libro que el bot ya leía para decidir, así que no añade llamadas.
- `ejecucion_publica.py` (offline, solo lee el ledger) cruza esa foto con el primer fill de entrada y mide el error del
  simulador: positivo si el simulado llenó **peor** que el libro, negativo si llenó **mejor**, lo que sería optimista.
- Da los percentiles 50, 90 y 99 y rechaza las fotos de más de 60 s antes del fill y las operaciones sin fill.
- No aplica ningún multiplicador: eso es P03-T03, cuando haya muestra.

Sin wallet, sin `/exchange` y sin red nueva.

**Archivos.**
- `bot.py` (`evaluar` y el plan de la decisión).
- `ejecucion_publica.py` (nuevo, sin efecto).
- `promocion.py`.

**Pruebas.**
- `tests/test_ejecucion_publica.py`: signo y percentiles con fills calculados a mano (peor, igual, mejor), fotos
  caducadas y sin fill, y que el módulo no contiene red ni exchange.
- `tests/test_bot.py`: la decisión aprobada lleva la foto y el resumen empareja la operación.
- Batería: `Ran 1092 tests` → `OK`.

**Límites.** Hoy, con todo en `SOMBRA` (ADR-001), no habrá fills simulados de las estrategias, así que no se acumulará
muestra para P03-T03 hasta que alguna estrategia pase a `SIMULADO_VALIDACION`. Las sombras no tienen fill que comparar.

---

## P04-T01 — Universo point-in-time

**Resumen.** El laboratorio ya elegía el universo «en el momento»: las de más volumen en los 30 días anteriores, con el
volumen mínimo de entonces. Lo nuevo:
- Sin datos de volumen ya no vale todo (antes fallaba abierto); ahora no vale nada.
- `validacion.cobertura_universo` (versión 1) publica, para cada intervalo:
  - cuándo entra cada moneda por primera vez;
  - cuántas monedas hay por día (mínimo y máximo);
  - las que nunca entraron;
  - una huella reproducible de todo el universo.
- El laboratorio lo imprime y lo guarda en su resultado (`cobertura_universo`).
- Se mantiene el aviso honesto: las monedas retiradas no están en los datos de Hyperliquid (sesgo de supervivencia).

**Archivos.** `validacion.py` y `laboratorio.py`.

**Pruebas.**
- `tests/test_universo_pit.py`: una moneda que nace el día 50 y luego es la de más volumen no aparece ningún día
  anterior; sin datos no hay universo; cobertura publicada; huella reproducible que cambia si cambian los datos.
- Batería: `Ran 1095 tests` → `OK`.

**Límites.** La disponibilidad de contado (para el carry) sigue en `carry/terreno.py`; no está en este universo.

---

## P04-T02 — Sellado irreversible del holdout

**Resumen.** El holdout de un solo uso ya existía: `visto_hasta`, y la parte nueva queda sellada hasta que reúne
muestra. Lo nuevo:
- **Manifiesto** (`validacion.manifiesto`): huella de los datos, el código (laboratorio, validación, señales y
  estrategia), la configuración y la hipótesis (clave y parámetros). Cambiar cualquiera de las cuatro partes es otro
  experimento.
- **Cadena de accesos con hash** en `laboratorio_holdout.json → accesos`: cada apertura deja qué clave, hasta dónde,
  cuándo, con qué manifiesto, si fue independiente (solo la primera vez que se abre ese tramo) y si cambió el manifiesto
  respecto a la vez anterior.
- **Manipulación = fallo cerrado:** si un acceso se altera, se borra o se reordena, el registro no carga
  (`ErrorRegistro`).
- El laboratorio pasa el manifiesto al marcar un holdout abierto.
- El registro actual, que no tiene accesos, sigue cargando.

**Archivos.** `validacion.py` y `laboratorio.py`.

**Pruebas.**
- `tests/test_holdout_sellado.py`: el manifiesto cambia con cada parte y no depende del orden; una sola apertura
  independiente por tramo; un cambio de configuración queda anotado y nunca es independiente sobre datos ya vistos;
  tres manipulaciones distintas se detectan; compatibilidad con el archivo actual.
- Batería: `Ran 1100 tests` → `OK`.
- **No se ha abierto ningún holdout real.**

**Límites.** `evaluar_cerebro` marca su holdout sin manifiesto (`manifiesto: null`), aunque el acceso sí queda en la
cadena. Si alguien borra el archivo entero, se pierde la historia. Las copias `.bak` y las copias a R2 mitigan ese
riesgo, pero no lo eliminan.

---

## P04-T03 — Control de comparaciones múltiples

**Resumen.** El laboratorio ya registraba automáticamente todas las variantes y familias (`RegistroVariantes`) y
calculaba el Deflated Sharpe, el PBO y la meseta. Pero `veredicto()` solo los comprobaba **si se le pasaban**: quien
lo llamara sin ellos podía obtener «supera». Ahora hay una puerta, `validacion.exigir_ajuste_multiple`. Si faltan el
número de variantes, el Deflated Sharpe o la comprobación de meseta, «supera» baja a «exploratorio» y se dice qué
falta. Todo veredicto deja constancia en `comparaciones_multiples`: variantes, familias, DSR, PBO, meseta y lo que
falta. La pasan los tres veredictos que existen: estrategias del laboratorio, cerebro e investigación.

**Efecto.**
- Las estrategias del laboratorio ya pasaban el DSR y la meseta: sin cambios.
- El cerebro y las ideas de investigación ya no pueden publicarse como «supera» sin ese ajuste. Hoy ninguno lo lograba.

**Pruebas.**
- `tests/test_comparaciones_multiples.py`: un veredicto «crudo» que superaría baja sin DSR ni meseta; con todo, sigue
  superando; sin número de variantes, no se publica; la puerta nunca sube un estado; y cada `vd.veredicto(` del
  laboratorio y de la investigación tiene su puerta.
- Batería: `Ran 1105 tests` → `OK`.

**Límites.** Las decisiones humanas sobre experimentos quedan en `registro_desarrollo/DECISIONES.md` y en el Brain, no
en el laboratorio.

---

## P04-T04 — Prerregistro y potencia obligatorios

**Resumen.** `preregistro.py` incorpora el esquema obligatorio (`CAMPOS_OBLIGATORIOS`) para todo experimento nuevo:
- hipótesis, métrica principal, ventaja mínima, desviación supuesta, α y potencia;
- días mínimos, escenario de costes del modelo único y stop;
- criterio de éxito, **criterio de abandono** y de dónde salen los supuestos.

`validar_prerregistro` rechaza lo que falte (sin criterio de abandono no se admite), los tipos erróneos, un escenario
de costes desconocido y un `n_requerido` menor que el que exige la potencia. `n_para_potencia` y
`ventaja_minima_detectable` usan la aproximación normal de una cola, con la fórmula a la vista. `id_prerregistro`
cambia con cualquier campo: cambiar algo es otro experimento.

**Comprobación cruzada con la auditoría.** Con σ ≈ 1,336 R:
- detectar +0,10 R exige **≈ 1.103** operaciones;
- con 32 operaciones, el efecto mínimo detectable es **≈ 0,587 R**.

Son las dos cifras de la auditoría, así que el cálculo es coherente con ella.

**Pruebas.**
- `tests/test_prerregistro_potencia.py`: cifras de la auditoría, monotonía, esquema completo, rechazo sin abandono,
  un cambio da otro ID, muestra insuficiente, costes desconocidos y tipos.
- Batería: `Ran 1111 tests` → `OK`.

**Límites.** Las tres hipótesis del 17/11 y del 29/11 se registraron antes de este esquema y no se reescriben, porque
eso sería cambiar un prerregistro. La de ruptura se formaliza con el esquema nuevo en P05-T02, como experimento nuevo.

---

## P04-T05 — Pruebas automáticas de causalidad temporal

**Resumen.** `tests/test_lookahead.py` ya cortaba la historia y comprobaba señales de todos los módulos, rasgos del
aprendizaje y del cerebro, el ranking de fuerza y el régimen de BTC. Lo nuevo, en
`tests/test_causalidad_metamorfica.py`: se **altera el futuro** desde la vela K (mismas horas, otro camino de precio y
otros volúmenes) y se comparan las huellas SHA-256 de lo anterior:
- las operaciones simuladas del laboratorio que ya habían cerrado antes de K (todos los módulos que se pueden simular
  solos, con varios parámetros de cada rejilla);
- el universo point-in-time de los días anteriores;
- las particiones.

Una prueba de control demuestra que la comparación detecta una fuga sembrada a propósito (un rasgo que mira la vela
siguiente).

**Pruebas.** Batería: `Ran 1114 tests` → `OK`. No hacía falta cambiar código.

**Límites.**
- La normalización y el ajuste del cerebro contra fugas se comprueban en P07-T05.
- Las particiones dependen del inicio y del final del periodo: **ampliar** los datos las desplaza. Es así por diseño y
  lo compensa el holdout acumulativo con `visto_hasta`.

**Nota sobre P04-T05.** La primera batería tras ese commit dio 1 error transitorio de Windows: un `PermissionError` al
hacer `os.replace` de un temporal en `test_veredicto_analista`, que prueba el módulo archivado `analista_ia`. Esa prueba
sola pasa, y la batería entera repetida con el mismo código dio `Ran 1114 tests` → `OK`. El script de batería ahora
devuelve el código de salida real para que ningún commit vuelva a hacerse con un fallo.

---

## P04-T06 — Paquetes de datos reproducibles

**Resumen.** El manifiesto de datos del laboratorio ya daba cobertura, huecos, funding y detección de historia
reescrita, y `versiones_datos` ya permitía repetir una ejecución verificando el hash. Lo nuevo (manifiesto v2):
- **procedencia** de cada serie (Hyperliquid y, si se amplió, qué fuente externa y cuántas velas);
- zona horaria (UTC), **esquema** de la vela y **cómo regenerarlo** (`--desde-version`);
- **licencia**: los datos públicos no se redistribuyen;
- `verificar()`, que recalcula el hash y exige esos campos.

Una prueba comprueba que `datos_backtest/` y `datos_lab_versiones/` siguen fuera de git.

**Archivos.** `manifiesto_datos.py` y `laboratorio.py` (pasa la procedencia).

**Pruebas.**
- `tests/test_paquetes_datos.py`: campos declarados, procedencia, hash que detecta un cambio y un campo ausente, huecos
  y funding incompleto informados, `.gitignore`.
- Batería: `Ran 1118 tests` → `OK`.

**Límites.** No se descarga ni se redistribuye ningún dato.

---

## P11-T01 — Ficha obligatoria por experimento

**Resumen.** `experimentos.py` define la ficha de cada experimento: hipótesis económica, datos, costes, parámetros,
variantes, n, métrica, éxito, abandono, holdout y decisión. Lo que no se sabe se escribe `DESCONOCIDO`. Ni la agenda
ni el comando a mano lanzan un experimento sin ficha completa y no congelada. He migrado las dos fichas vigentes:
- **Laboratorio semanal**: completa. Se sigue agendando porque vuelve a pasar la misma rejilla (no añade familias) y
  alimenta la hipótesis prerregistrada `ruptura_4h_regimen`.
- **Investigación nocturna**: le faltan la hipótesis económica y el criterio de abandono, porque genera ideas al azar
  y no tenía criterio de abandono. Además queda **congelada por ADR-002**: genera unas 60 variantes nuevas por noche y
  no ha aprobado ninguna de 840.

**Efecto al fusionar:** la ronda nocturna de investigación **deja de lanzarse**, tanto desde la agenda como con
`/investigacion`. El laboratorio de los domingos sigue.

**Archivos.**
- `experimentos.py` (nuevo, sin efecto).
- `bot.py`: agenda, `lanzar_laboratorio` y `lanzar_investigacion`.
- `promocion.py`.

**Pruebas.**
- `tests/test_experimentos.py`.
- `tests/test_bot.py`: la investigación no se agenda ni se lanza y el laboratorio sí. La prueba de la mecánica del
  calendario usa una ficha completa simulada.
- Batería: `Ran 1122 tests` → `OK`.

---

## P11-T02 — Cementerio de hipótesis

**Resumen.** `experimentos.importar_cementerio` lee, **sin modificarlos**, `investigacion.json` y
`estrategia_elegida.json` y devuelve una lápida por cada hipótesis rechazada, con id, nombre, origen, familia fina,
versión, datos, resultado, motivo y condición de reapertura. La reapertura solo se admite con una hipótesis
materialmente nueva; otros umbrales de la misma idea no cuentan. `similares` y `aviso_duplicado` avisan si una idea nueva
es de la misma familia fina que una enterrada, o si su nombre se parece mucho (Jaccard ≥ 0,6).

Con la instantánea de git hay **846 lápidas**:
- 840 ideas de investigación;
- 6 estrategias del laboratorio con veredicto `no_supera`: fuerza, funding, momentum, retroceso, reversión y
  ruptura (4 h).

**Pruebas.**
- `tests/test_cementerio.py`: importa sin tocar los registros; detecta una idea con otros umbrales como duplicada y una
  idea nueva como no duplicada; búsqueda por nombre; funciona con los registros reales de git.
- Batería: `Ran 1125 tests` → `OK`.

**Límites.**
- Las lápidas se calculan al momento; no se guardan en git, porque serían datos generados.
- `ruptura_4h` está enterrada con su definición original. La hipótesis `ruptura_4h_regimen` es distinta (añade el
  filtro de régimen) y sigue su prerregistro.

---

## P05-T01 — Estrategias negativas archivadas

**Resumen.** `estados_estrategia.ARCHIVADAS` incluye:
- de 4 h: retroceso, reversión, funding, fuerza y momentum;
- todas las de 1 h: ruptura, retroceso, reversión, funding y fuerza;
- `liquidaciones_1h`.

Son `RECHAZADO` diga lo que diga `config.json`, y la configuración no puede declararlas en otro estado (error al
validar). El bot ya no las registra ni las sigue en sombra: solo las cuenta en `metricas.archivadas`. Su evidencia
queda en el cementerio (P11-T02) y en sus registros históricos. `ruptura_4h` sigue en `SOMBRA`, porque su variante con
régimen es la hipótesis prerregistrada activa.

**Archivos.** `estados_estrategia.py`, `configuracion.py` y `bot.py`.

**Pruebas.**
- `tests/test_estados_estrategia.py` (`Archivadas`): rechazadas en cualquier modo, incluso con promoción; la
  configuración no puede reactivarlas; están en el cementerio.
- `tests/test_bot.py`: la candidata de las pruebas de mecánica pasa de `ruptura_1h`, ahora archivada, a `ruptura_4h`.
  Una estrategia rechazada no deja ni decisión ni sombra.
- Batería: `Ran 1128 tests` → `OK`.

**Límites.** El laboratorio semanal sigue simulando toda la rejilla, incluidas las archivadas. Eso solo informa y
mantiene comparables las ejecuciones. Para reabrir una estrategia hay que editar `ARCHIVADAS` con una hipótesis nueva.

---

## P05-T02 — Prerregistro formal de `ruptura_4h_regimen`

**Resumen.** `preregistro.PRERREGISTRO_RUPTURA_REGIMEN` formaliza con el esquema de P04-T04 la hipótesis registrada el
29/11. **No cambia ninguna regla:**
- la definición sigue con la misma huella, `5271f5bf4aff`, que la guardada en `preregistro_estado.json`;
- la muestra fija sigue en 30 operaciones y 20 días;
- la prueba sigue en α 5 %/3.

Lo que añade por escrito: activos (universo point-in-time), régimen, entrada y salida, costes (escenario central),
referencias, criterio de éxito, **criterio de abandono** (si falla, se rechaza y va al cementerio, sin ampliar la
muestra ni tocar parámetros; si en 3 meses no reúne la muestra, se archiva) y **supuestos de potencia**.

**Lo importante, dicho claro:** con σ ≈ 1,336 R, las 30 operaciones solo permiten detectar, con potencia 0,8, una
ventaja **≥ 0,73 R**. Un resultado negativo **no** demostrará que no exista una ventaja menor; solo que no es enorme.
Nada de esto la saca de la sombra.

**Pruebas.**
- `tests/test_prerregistro_ruptura.py`: valida el esquema (la potencia cuadra con n = 30), la huella y las reglas no
  han cambiado, y sigue en `SOMBRA`.
- Batería: `Ran 1131 tests` → `OK`.

---

## P06-T01 — Cada oportunidad y cada rechazo del carry, instrumentados

**Resumen.** `carry/logica.evaluar_moneda` termina siempre en un código: `OPORTUNIDAD`, `YA_ABIERTA`, `FUNDING_BAJO`,
`FUNDING_INESTABLE`, `AMORTIZACION_LENTA`, `BASE_FUERA`, `SIN_DATOS_FUNDING` o `SIN_DATOS_BASE`. Cada código pertenece
a una categoría: «oportunidad», «abierta», «sin oportunidad» o «datos inválidos». La evaluación guarda el funding
previsto, el porcentaje de horas positivas, las horas de datos, la base, los **cuatro costes** por pata y sentido, las
horas de amortización y el umbral. `oportunidades()` devuelve además todas las evaluaciones y su recuento. El motor lo
guarda en `carry_estado.json` y el panel lo resume: «N oportunidades, M sin oportunidad, K con datos inválidos».
**No se ha bajado ningún umbral**: el funding mínimo sigue en el 20 %/año.

**Archivos.** `carry/logica.py`, `carry/motor.py` y `panel_web/assets/js/vistas/carry.js`.

**Pruebas.**
- `tests/test_carry_evaluacion.py`: cada código con su categoría; con cero entradas queda el recuento; la evaluación
  coincide con la decisión de entrar; el umbral sigue intacto.
- Batería: `Ran 1134 tests` → `OK`.

**Límites.**
- El bid/ask y la profundidad de las dos patas solo se leen de las monedas candidatas, al abrir o cerrar; no de todas
  en cada pasada, para no multiplicar las llamadas públicas.
- El funding realizado de lo abierto ya se registraba (`carry_funding`).

---

## P06-T02 — Fórmula, signo, unidad y sincronía de la base

**Hallazgo (fallo real corregido).** El motor del carry calculaba la base con el precio de contado del **archivo de
terreno**, que se regenera como mucho cada 24 h, frente a la marca del perpetuo **de ahora**. Así comparaba dos
momentos distintos: si el precio se había movido un 1,5 % desde el terreno, salía una base falsa de ±1,5 %. Encaja con
las bases de −1,32 % a −1,63 % que vio la auditoría. Ese error bloqueaba entradas (umbral de ±0,5 %) y podía forzar
salidas de posiciones abiertas (±1 %).

**Arreglo.**
- En cada pasada se lee el contado **de ahora** con `spotMetaAndAssetCtxs`: una llamada pública de solo lectura.
- La base se calcula solo con precios del mismo momento.
- Si no hay contado de ahora, no hay base: la evaluación queda en «datos inválidos» y nunca se inventa. El precio del
  terreno solo se usa para valorar la cartera.
- `logica.base_pct` define la base con un signo fijo: `(spot / perp − 1) × 100`. Es negativa con el perpetuo por
  encima del contado y se expresa en %.

**Archivos.** `carry/logica.py`, `carry/motor.py` y `tests/test_carry_motor.py` (la API falsa responde al contado).

**Pruebas.**
- `tests/test_carry_base.py`: los dos signos y la unidad con precios conocidos; precios inválidos devuelven `None`;
  con un terreno de hace 20 h a 98.000 y un contado actual de 100.020, la base sale +0,02 % y no −2 %; sin contado de
  ahora, no hay base ni se abre nada.
- Batería: `Ran 1138 tests` → `OK`.

**Límites.**
- La base usa el mid del contado frente a la marca del perpetuo, y aún no el bid/ask ejecutable de cada pata. El coste
  de cruzar la horquilla ya se cuenta en los costes del carry.
- No he comprobado contra Hyperliquid en vivo que las bases reales salgan ahora cerca de 0, porque eso exige red. El
  script de terreno (`python -m carry.terreno`) es de solo lectura y sirve para comprobarlo.

---

## P06-T03 — Umbral derivado del beneficio neto

**Resumen.** El umbral de 20 %/año no garantizaba ganar: con unos costes de ida y vuelta de 0,31 % (0,62 % en el
escenario adverso) y 72 h de funding que se puedan dar por seguras, un 20 %/año aporta +0,16 % y **pierde**. Nuevo
criterio, prerregistrado en `carry.logica.CRITERIO_NETO` (`carry-neto-v1`): además de los filtros que ya había, el
beneficio neto en el escenario **adverso** a 72 h tiene que ser positivo:

    funding × 72 h − costes × 2 − 0,3 % de base adversa − 0,1 % de margen > 0

Eso exige un funding de ≈ **124 %/año**. Solo **añade** exigencia: hay una prueba con 300 casos aleatorios que lo
comprueba. Es el código `NETO_ADVERSO_NEGATIVO`, en la categoría «sin oportunidad». Cada evaluación muestra el neto
adverso y el central.

**Efecto:** con los fundings que vio la auditoría (0,29–7,56 %/año), el carry seguirá sin entrar, ahora con un motivo
cuantificado. Criterio de abandono: si en 3 meses no hay ninguna entrada válida, se archiva (P06-T06).

**Archivos.** `carry/logica.py`. Las pruebas de mecánica del carry pasan a usar un funding de 0,02 %/h (≈ 175 %/año)
para seguir probando que abre y cierra.

**Pruebas.**
- `tests/test_carry_evaluacion.py` (`CriterioNeto`): cifras calculadas a mano; lo que solo pasaba el umbral viejo ya
  no entra; nunca es menos exigente; criterio prerregistrado.
- Batería: `Ran 1142 tests` → `OK`.

**Límites.** El horizonte de 72 h es una elección prudente, no una medida: no hay evidencia de cuánto persiste el
funding alto. Cambiarlo es otro criterio (`carry-neto-v2`) y debe decidirse antes de mirar datos.

---

## P06-T04 — Atomicidad de las dos patas (solo papel)

**Resumen.** El carry ya abría primero el contado y luego el corto, deshacía si fallaba el corto, igualaba los rellenos
parciales y congelaba la moneda si quedaba desequilibrado. Lo nuevo:
- Una **máquina de estados** explícita: `SIN_PATAS` → `DOS_PATAS` → `CERRADO`, y `DESEQUILIBRIO` sin salida automática;
  solo lo resuelve una persona.
- Cada resultado de `abrir_par` y `cerrar_par` dice su estado y la **exposición desnuda** en USD (lo que una pata tiene
  de más que la otra, a precio de ahora).
- El motor guarda la exposición de las monedas congeladas en la cartera (persiste tras reiniciar) y el estado la
  muestra (`exposicion_desnuda_usd`).

**Pruebas.**
- `tests/test_carry_atomicidad.py`: se inyecta un fallo en cada transición. Al abrir: el contado no compra; falla el
  corto y se deshace; falla el corto y no se deshace; relleno parcial igualado y no igualado; todo bien. Al cerrar: el
  corto no cierra; el contado no vende; todo bien; emergencia. En todos los casos el estado final es legal, la
  exposición coincide con la diferencia real entre las patas, y un desequilibrio siempre avisa como grave y congela.
- Batería: `Ran 1145 tests` → `OK`.

**Límites.**
- La latencia entre patas no se simula: en papel las dos se ejecutan en el mismo instante.
- El rebalanceo de patas abiertas no existe en el carry actual: no rebalancea.
- La reanudación tras reiniciar con un desequilibrio no se ha probado de punta a punta con el motor; se cubre con la
  persistencia de la cartera, que ya tenía su prueba.

---

## P06-T05 — Viabilidad del carry con 200–230 USD

**Resumen.** `carry.logica.viabilidad` calcula, con el capital disponible, los dólares netos al mes en el escenario
central y en el adverso, el capital inmovilizado y el coste humano. Los supuestos están a la vista en
`VIABILIDAD`:
- 2 h al mes de atención (estimación, no medida);
- 10 USD por hora como valor **supuesto** para poder comparar;
- 4 rotaciones al mes;
- carry abierto la mitad del tiempo.

**Criterio explícito: no compensa** si el neto central no supera el coste humano mensual, o si el adverso es negativo.

Comando: `python -m carry.logica`.

| Capital | Funding/año | Neto central | Neto adverso | ¿Compensa? |
|---|---|---|---|---|
| 232 $ | 0,29 % | −0,95 $/mes | −2,84 $/mes | no |
| 232 $ | 7,56 % | −0,72 $/mes | −2,60 $/mes | no |
| 232 $ | 20 % | −0,31 $/mes | −2,20 $/mes | no |
| 232 $ | 124 % | +3,04 $/mes | +1,15 $/mes | no (coste humano: 20 $/mes) |
| 232 $ | 200 % | +5,49 $/mes | +3,60 $/mes | no |

**Lectura:** con 200–230 USD, el carry **no compensa ni con un funding del 200 %/año**. Para empatar con 20 USD al mes
de coste humano harían falta unos **1.526 USD** con un funding del 124 %/año, o unos **845 USD** con un 200 %/año. Con
los fundings que se han observado (0,29–7,56 %/año) pierde dinero aunque el tiempo de Roberto no valga nada.

**Pruebas.**
- `tests/test_carry_viabilidad.py`: con los fundings observados pierde; monotonía; el criterio usa el coste humano;
  capital mínimo para compensar.
- Batería: `Ran 1149 tests` → `OK`.

**Límites.** Las horas y el valor por hora son supuestos para comparar, no medidas. Roberto puede cambiarlos, pero
cambiar el criterio es una decisión suya, no del código.

---

## P07-T01 — Frontera permanente de sombra del cerebro

**Resumen.** Prueba A/B en `tests/test_cerebro_sombra.py`: el mismo mercado y la misma candidata, con cinco cerebros
distintos (sí con predicción 2,5; no con −3; sí con 0; abstención; y uno con error). La orden resultante (aprobada,
tamaño, riesgo y factor) es **idéntica** en los cinco, y la opinión de cada cerebro queda registrada. En real sigue
fallando cerrado: el estado `PILOTO_REAL` necesita promoción y el cerrojo de P08-T05 bloquea el arranque.

**Mutaciones comprobadas a mano:**
1. volver a dejar que el cerebro vete;
2. dimensionar con su predicción.

Con cualquiera de las dos, la prueba falla. Sin ellas, pasa.

**Pruebas.** Batería: `Ran 1150 tests` → `OK`. No hacía falta cambiar código: la frontera la había creado P01-T02 y
esta tarea la fija con una prueba.

---

## P07-T02 — Modelos base triviales para el cerebro

**Resumen.** `validacion.bases_triviales` construye, sobre **las mismas candidatas**, sin mirar el futuro y con la misma
salida y los mismos costes, dos referencias más:
- **Media por estrategia:** entra si la media de su estrategia, con lo cerrado antes de la señal, es > 0 (mínimo 5
  casos).
- **Regla de régimen:** entra si va a favor de la tendencia de la propia moneda.

«Aceptar todo» ya existía. «No operar» equivale a la regla media > 0. El laboratorio las añade a las líneas base del
veredicto del cerebro con el **mismo** tratamiento estadístico: el cerebro tiene que superar cada una. Las que no tienen
muestra comparable no se usan, pero quedan anotadas en `veredicto.bases_triviales`.

**Pruebas.**
- `tests/test_bases_triviales.py`: la media por estrategia es causal (cambiar un resultado futuro no altera las
  anteriores); regla de régimen; si una regla trivial es mejor, el «cerebro» pasa a `no_supera`; el laboratorio las usa.
- Batería: `Ran 1154 tests` → `OK`.

**Límites.** No he ejecutado el laboratorio (tarda ~1,5 h y abriría holdouts). El efecto en el veredicto real del
cerebro se verá en la próxima ejecución programada. Hoy ya es `no_supera`.

---

## P07-T03 — Métrica económica de uplift del cerebro

**Resumen.** `referencias.uplift_cerebro` mide el filtro del cerebro por valor económico incremental **emparejado**
frente a «operar todas», sobre las mismas señales. Da:
- R incremental total y medio, con IC95 bootstrap;
- USD incremental, si hay riesgo en USD;
- la caída máxima del cerebro y la de operar todas;
- cobertura, falsos positivos y falsos negativos, y calibración por bandas de predicción.

La exactitud no es la métrica principal. Se lanza con `python referencias.py aprendizaje.json` (línea
`cerebro_uplift`).

**Cifras con la instantánea de git del 29/11:**
- Todas las juzgadas (n = 139): uplift **−0,457 R por señal**, IC95 **[−0,637; −0,275]**, cobertura 26 %,
  16 falsos positivos y 73 falsos negativos. Esta cifra mezcla fills y sombras, igual que en P02-T04.
- Solo sombras, con la misma ejecución modelada (n = 120): **−0,527 R por señal**, IC95 **[−0,723; −0,334]**.
- Calibración: no hay relación monótona entre lo que predice y lo que pasa. Predicciones cerca de 0 dan +0,46…+0,72 R;
  la banda alta (n = 3) da −0,67 R.

**Lectura honesta:** en la medición en sombra, filtrar con el cerebro **resta** valor frente a operar todas las
señales: deja fuera muchas que, en sombra, salieron bien. Dentro de cada estrategia (P02-T04) la diferencia era ≈ 0, así
que la pérdida viene sobre todo de qué estrategias rechaza, por ejemplo `momentum_4h`. Las sombras son una simulación
OHLC, no fills; aun así, nada aquí apoya devolverle autoridad al cerebro.

**Pruebas.**
- `tests/test_referencias.py` (`UpliftCerebro`): cifras conocidas y un filtro que quita lo bueno da uplift negativo con
  el IC por debajo de 0.
- Batería: `Ran 1156 tests` → `OK`.

---

## P07-T04 — Ablaciones de fuentes del cerebro

**Resumen.** `cerebro.ablaciones` quita una familia de rasgos cada vez y luego todas las externas juntas, y repite el
**mismo** walk-forward: mismos tramos, mismo embargo y un modelo ridge determinista. Da la media de R fuera de muestra
de lo elegido y la contribución de cada familia (completo − sin ella). Las familias son:
- Binance/Bybit: diferencia de funding, flujos y base;
- funding de Hyperliquid;
- precio de Hyperliquid;
- ballenas, macro, liquidaciones, memoria y texto de IA. Estas ya **no forman parte del cerebro** (se retiraron en
  P01), así que su contribución es 0 por construcción, y se dice explícitamente.

El laboratorio publica las ablaciones en el informe del cerebro.

**Pruebas.**
- `tests/test_ablaciones.py`: con datos sintéticos, quitar el rasgo que de verdad predice empeora mucho y quitar el
  ruido apenas cambia nada; las familias ausentes se marcan; el resultado es determinista.
- Batería: `Ran 1158 tests` → `OK`.

**Pendiente: ejecutarlas con datos reales.** Hace falta el laboratorio, que tarda ~1,5 h, descarga datos y toca el
registro del holdout. No lo he lanzado. Las cifras saldrán en el próximo laboratorio programado. Hasta entonces no hay
conclusión sobre qué fuente aporta.

---

## P07-T05 — Fugas, caducidad y vuelta atrás del cerebro

**Resumen.**
- **Caducidad:** un modelo caduca 14 días después de `generado`. El laboratorio lo rehace cada domingo. Un modelo
  caducado, sin fecha o con una fecha ilegible no se carga: el cerebro se abstiene y lo dice. Se comprueba también
  mientras el bot corre, aunque el archivo no cambie.
- **Vuelta atrás segura:** a «sin cerebro», nunca a un modelo viejo. Como el cerebro solo mide (P01-T02), sin modelo no
  cambia ninguna orden; solo se pierde la medición.
- **Manifiesto** (`CerebroVivo.manifiesto()`): fecha, caducidad, versión, huella y, por intervalo, rasgos, estado del
  laboratorio, «entrenado hasta» e identidad.
- **Fugas:** la normalización y el ajuste usan solo lo que cerró antes de cada tramo. Prueba metamórfica: cambiar
  radicalmente los rasgos y los resultados de los tramos futuros no altera ninguna predicción del tramo anterior.

**Archivos.**
- `cerebro_vivo.py`.
- Las fixtures de `tests/test_cerebro_vivo.py` y `tests/test_integridad_modelo.py` añaden `generado`.

**Pruebas.**
- `tests/test_cerebro_caducidad.py`.
- Batería: `Ran 1162 tests` → `OK`.

**Efecto al fusionar:** el modelo de la instantánea de git es del 29/11. Si el laboratorio no lo renueva antes del
13/12, el cerebro dejará de medir hasta el siguiente laboratorio. No afecta a ninguna orden.

---

## P08-T01 — Cuenta simulada confirmatoria con los límites del piloto

**Resumen.** Nueva clave `simulado.limites`:
- `"piloto"`, por defecto: la cuenta simulada usa los límites de `piloto_real` (el más prudente de cada par). Con el
  `config.json` actual pasa de **3 %/9 %/5x y 6 posiciones** a **1 %/3 %/2x y 3 posiciones**: lo mismo que se usaría en
  real.
- `"estres"`: conserva el bloque `riesgo` y queda rotulado como prueba de estrés, que nunca cuenta como evidencia.

`--validar-config` muestra la fuente de cada límite (`piloto_real (simulado confirmatorio, P08-T01)`). **No toca
`TECHOS_REAL`, las promociones ni el modo real.**

**Aviso para Roberto:** es la decisión 5 del informe de la auditoría («igualar el paper confirmatorio al piloto»), que
no estaba entre las ADR-001…004 que contestaste. La he aplicado porque pediste seguir con todo el plan. Hoy no tiene
efecto práctico, porque con ADR-001 todo está en `SOMBRA`. Si prefieres los límites de antes, basta con poner
`"simulado": {"limites": "estres"}` en `config.json`.

**Archivos.**
- `riesgo.py` (`limites_efectivos`) y `configuracion.py` (`DEFECTOS`, validación y `efectiva`).
- `tests/comunes.py`: la mecánica se sigue probando con `estres`.

**Pruebas.**
- `tests/test_simulado_confirmatorio.py`: con el `config.json` real salen 1/3/2x y 3 posiciones; `estres` conserva
  3/9/5x; un valor desconocido no se admite; `TECHOS_REAL` intactos.
- Batería: `Ran 1166 tests` → `OK`.

---

## P08-T02 — Riesgo conjunto y correlación

**Resumen.** `tests/test_riesgo_conjunto.py` monta un escenario multiactivo por cada barrera agregada de
`riesgo.comprobar_agregados`, de forma que **solo esa barrera** bloquee:
- máximo de posiciones y misma dirección;
- riesgo desconocido y riesgo abierto total;
- exposición por mercado (con posiciones externas), bruta y neta;
- exposición a BTC ponderada por beta, con largos y cortos que se compensan.

Si alguien elimina una barrera, su escenario deja pasar la entrada y la prueba falla. Además: sin ninguna barrera
tocada se puede entrar; con la cuenta desconocida se bloquea (falla cerrado); `SaltoConjunto` (gaps simultáneos) sigue
probado en `tests/test_riesgo_desconocido.py`.

**Mutaciones comprobadas:** quitar la barrera de máximo de posiciones, la de exposición neta o la de beta hace fallar
la prueba en los tres casos.

**Pruebas.** Batería: `Ran 1170 tests` → `OK`. No hacía falta cambiar código.

---

## P08-T03 — Límites y parada experimental

**Resumen.** `parada_experimental.py` salta con cualquiera de estos motivos:
- pérdida del día, de la semana o caída desde el máximo por encima de su límite;
- error operativo (ejecución degradada);
- divergencia de la conciliación del PnL.

Al saltar, **todo vuelve a sombra**: ninguna estrategia opera. Además lo registra en el **ledger** como evento
`alerta` con `parada_experimental = activada` y abre un incidente.

**No se reinicia sola.** Su estado es el último evento del ledger, así que no le afecta reiniciar, borrar
`estado.json`, cambiar de día o de semana ni cambiar la hora. Solo se levanta con `/revisarparada CONFIRMAR-REVISION`
desde el propio equipo (vía `comandos_panel.json`; no está en Telegram). La revisión deja constancia de quién y de qué
motivos dio por vistos. Esos motivos no vuelven a parar mientras sigan presentes, pero **uno nuevo sí**.

**Archivos.**
- `parada_experimental.py` (nuevo, en `ARCHIVOS_CODIGO`).
- `bot.py`: `_parada_experimental`, la barrera en `procesar_candidatas` y el comando.
- `promocion.py`.

**Pruebas.**
- `tests/test_parada_experimental.py`: motivos por clave; estado leído del ledger desde otro proceso; en el bot, salta
  y no abre nada; sigue activa tras reiniciar, con el estado borrado y la hora cambiada; sin confirmación no se
  levanta; con ella, sí, y sigue revisada tras reiniciar; un motivo nuevo vuelve a parar.
- Batería: `Ran 1174 tests` → `OK`.

**Límites.** Si un motivo revisado desaparece y vuelve a aparecer **después de reiniciar**, la lista de reconocidos
puede seguir conteniéndolo hasta que desaparezca una vez con el bot en marcha.

---

## P08-T04 — Campaña de recuperación ante fallos

**Resumen.** `tests/test_recuperacion.py` registra 15 escenarios, cada uno con la ruta de la prueba que demuestra el
**estado final seguro**:
- parada entre la orden y el stop, reinicio con posición abierta;
- orden duplicada, respuesta ambigua, fill parcial y cierre repetido;
- lock abandonado y precio obsoleto;
- stop rechazado, stop ausente y orden huérfana;
- línea corrupta del ledger y registro del laboratorio corrupto;
- `estado.json` dañado y reloj desfasado.

Si una prueba se borra o se renombra, el registro falla.

**Escenario nuevo que faltaba:** `estado.json` dañado. Antes, un `estado.json` cortado a mitad hacía que el bot
reventara al arrancar con una traza. Ahora:
- cada guardado conserva la versión anterior válida como `estado.json.bak`;
- si el estado está dañado, se usa la copia y el dañado se guarda aparte (`.danado-<fecha>`);
- si tampoco hay copia válida, **no arranca a ciegas** y lo explica. Arrancar sin estado haría que sus posiciones
  pasaran por externas y quedaran sin gestionar.

También se añade la prueba de que un reloj desfasado bloquea entradas. La guía para Roberto está en
`OPERACION_Y_RECUPERACION.md`.

**Archivos.**
- `bot.py`: `cargar_estado_seguro` y `guardar_estado_json`.
- `OPERACION_Y_RECUPERACION.md` (nuevo).
- `tests/test_recuperacion.py`.

**Pruebas.** Batería: `Ran 1179 tests` → `OK`.

**Límites.** `reiniciar_simulado` todavía lee `estado.json` sin la copia de seguridad. Solo actúa en una puesta a cero
pedida a mano.

---

## P08-T06 — Confirmación local del hash del piloto (solo diseño; real sigue bloqueado)

**Resumen.** Aunque algún día se levantara el cerrojo de investigación, el modo real exigirá además
`confirmacion_piloto.json`. Lo escribe Roberto en **este equipo**:
- solo con `python cerrojo_real.py --confirmar-piloto`, en una consola interactiva y tecleando una frase exacta;
- ni el panel, ni Telegram, ni la agenda, ni el laboratorio pueden generarla.

La confirmación va atada a la huella del código que decide y de los bloques `piloto_real`, `real`, `riesgo`,
`estados_estrategia`, `ordenes` y `comisiones`: cualquier cambio en ellos la invalida. **No existe por defecto**, está
fuera de git y **no levanta el cerrojo**. `crear_cliente` la comprueba después del cerrojo.

**Archivos.**
- `cerrojo_real.py`: `huella_piloto`, `confirmacion_valida`, `confirmar_en_consola` y `main`.
- `bot.py` y `.gitignore`.
- `tests/test_bot.py`: las dos pruebas de barreras de la subcuenta simulan, solo dentro de la prueba, una confirmación
  válida.

**Pruebas.**
- `tests/test_confirmacion_piloto.py`: ausente por defecto; sin consola o con otra frase no se escribe; un cambio de
  config o de código la invalida; no levanta el cerrojo; fuera de git.
- Batería: `Ran 1184 tests` → `OK`.

---

## P09-T01 — Panel mínimo de cuatro vistas (etapa 1)

**Resumen.** La navegación principal pasa a tener **cuatro vistas**:
- **Cuenta**: la portada.
- **Operaciones**: operaciones y actividad.
- **Evidencia**: estrategias, objetivo, aprendizaje, ballenas y cuenta agresiva.
- **Salud**: sistema y configuración.

El menú lateral se agrupa igual. Se retira la decoración que no afecta a ninguna decisión:
- el núcleo 3D y la pestaña «Mesa» de la portada;
- «Ceto» en la vista de objetivo (el veredicto pasa a ser una sección normal, con las mismas cifras);
- el «Sónar de sombras». Macro ya se había retirado en P01-T07.

Se borran `ceto.js`, `nucleo.js`, `vistas/mesa.js` y `vistas/sombras.js`; siguen en la historia de git.

**Pruebas.**
- `tests/test_panel_cuatro_vistas.py`: la navegación tiene exactamente Cuenta, Operaciones, Evidencia y Salud, y no
  queda rastro de la decoración.
- Siguen pasando las pruebas del panel: imports que resuelven, sin `innerHTML`, sin recursos externos.
- Batería: `Ran 1186 tests` → `OK`.

**Sin comprobar en el navegador.** No he arrancado el panel para verlo, porque compartiría el puerto 8080 con el bot
en marcha.

**Etapas siguientes.** Las cifras con enlace a su fuente en cada vista quedan para una etapa siguiente. Los endpoints
del servidor de Mesa y Sónar (`/api/mesa`, `/api/sombras`) se retiran junto con el panel clásico (P09-T02).

---

## P09-T02 — Panel clásico retirado

**Matriz de paridad.** Los 17 endpoints que usaba `panel.html` y si el panel nuevo los usa:
- comando, config, config/historial, config/restaurar, datos, diagnóstico, estrategia, feed, feed/stream, glosario,
  incidente, laboratorio, observabilidad, operación, operaciones y resultado: **los usa**.
- `/api/caso`: solo lo usaba el clásico. Su contenido (el registro de memoria de una operación) ya sale en el detalle
  de la operación (`/api/operacion`). Se conserva el endpoint, que es de solo lectura.

**Retirado:**
- `panel.html` y la ruta `/clasico` (ahora 404);
- la política CSP con `unsafe-inline`: todas las respuestas usan ya la estricta;
- la vuelta atrás automática al clásico: si falta `panel_web/`, el servidor responde 503 y lo explica;
- `/api/mesa` y `/api/sombras`, que ya no tenían vista (P09-T01), junto con `mesa.py`, `sombras.py` y sus pruebas.

Todo sigue en la historia de git. No se ha borrado ningún dato.

**Pruebas.**
- `tests/test_panel_web.py`: el clásico está retirado (404 y ninguna CSP con `unsafe-inline`); sin `panel_web/`, 503.
- Batería: `Ran 1173 tests` → `OK`. Hay menos pruebas porque se retiran las de Mesa y Sónar.

**Pendiente de documentación.** `LEEME.md`, `CLAUDE.md` y `PANEL_REDISENO.md` todavía mencionan `/clasico`; se
corrige en P09-T06.

---

## P09-T04 — Un supervisor y el mapa de hilos

**Resumen.** `supervisor.py` (sin efecto) es el mapa explícito de los **12 hilos** y de los procesos aparte. Por cada
hilo dice dueño, frecuencia, candado, cómo se para y dónde se ve su salud. Los procesos aparte son el laboratorio, la
investigación (congelada), la cuenta agresiva y el panel. También documenta que el PC y el VPS no deben correr a la
vez: el candado de instancia protege la misma carpeta y la misma cuenta, no máquinas distintas.

`tests/test_supervisor.py`:
- recorre el código y exige que **cada** `threading.Thread(` esté en el mapa, así que un hilo nuevo no puede aparecer
  sin registrarse;
- comprueba que cada entrada tenga sus seis campos;
- comprueba que ningún módulo archivado (cartera de funding, analista de IA, CoinGlass, macro) arranque hilos ni
  procesos;
- registra dónde se prueban la doble instancia, el candado de un proceso muerto y la salida ante un ciclo colgado.

**Pruebas.** Batería: `Ran 1177 tests` → `OK`.

**Límites.** El mapa es descriptivo: no sustituye la agenda ni crea un hilo «supervisor» nuevo, que sería más
complejidad. La consolidación real consistió en retirar los hilos de lo archivado (P01).

---

## P09-T05 — Alertas únicamente accionables

**Resumen.** `alertas.py` (sin efecto) define un **catálogo** de alertas que piden una acción a Roberto: datos caducados,
descuadre, stop ausente, huérfana, límite, error persistente, hash, divergencia y parada experimental. Cada una lleva
su gravedad y **qué hacer**. Lo que no está en el catálogo no se envía; se cuenta. El `Alertador`:
- **deduplica**: la misma alerta y clave no se repite dentro de una hora;
- **escala** a grave si se repite tres veces;
- recuerda la alerta fuera de la ventana;
- envía un único aviso de **resuelta** cuando deja de estar activa.

El sumidero es una función: Telegram si está configurado; si no, el log. **No he configurado Telegram.** El bot ya lo
usa para la parada experimental (P08-T03).

**Pruebas.**
- `tests/test_alertas.py`, con un sumidero falso: lo no accionable no se envía; el catálogo dice qué hacer;
  deduplicación, escalado, recordatorio y recuperación.
- `tests/test_parada_experimental.py`: la parada avisa una sola vez y como error.
- Batería: `Ran 1181 tests` → `OK`.

**Límites.** El resto de avisos del bot (Telegram y los incidentes del Sistema) siguen sus caminos de siempre. Pasarlos
todos por el catálogo es un cambio de comportamiento visible que conviene revisar con Telegram ya configurado.

---

## P09-T06 — Manual vigente breve e historial separado

**Resumen.** El manual vigente son cinco documentos cortos para Roberto, cada uno de menos de 120 líneas:
- `ESTADO_ACTUAL.md`: qué es verdad hoy;
- `CONFIGURACION_EFECTIVA.md`: **generado** con `python manual.py` a partir de `config.json` y del validador; no se
  edita a mano;
- `EXPERIMENTOS.md`;
- `OPERACION_Y_RECUPERACION.md` (de P08-T04);
- `CRITERIOS_DE_PROMOCION.md`.

`LEEME.md` y `CLAUDE.md` llevan arriba un aviso: son la referencia **histórica** y, donde no coincidan, manda el
manual.

**Contradicciones de la auditoría corregidas:**
1. El riesgo de «1 % por defecto» del LEEME ahora remite a la configuración efectiva.
2. El «Estado actual» de CLAUDE.md se rotula como histórico (19/11).
3. Binance/Bybit: «no cambia ninguna decisión» ahora es cierto, porque el cerebro solo mide, y se explica.
4. El párrafo antiguo del carry modelado se rotula como histórico.
5. «El carry corre como proceso aparte» se rotula como histórico; desde el 29/11 corre dentro del bot.
6. Además: el LEEME y `PANEL_REDISENO.md` ya no ofrecen `/clasico`.

**Comprobación automática.** `tests/test_manual_vigente.py`:
- `CONFIGURACION_EFECTIVA.md` coincide con lo que genera el código; si cambia `config.json`, falla hasta regenerarlo;
- los valores citados en `ESTADO_ACTUAL.md` y `EXPERIMENTOS.md` coinciden con el código: SOMBRA por defecto, cerrojo,
  ≈ 124 %/año del carry, ≥ 0,73 R de la ruptura y ≈ 1.104 operaciones;
- los históricos están rotulados.

**Pruebas.** `tests/test_carry.py` admite que `manual.py` lea las constantes del carry, porque es solo un informe.
Batería: `Ran 1185 tests` → `OK`.

**Límites.**
- `LEEME.md` (más de 400 líneas) y `CLAUDE.md` (más de 700) no se han reescrito: se han rotulado y se han corregido las
  frases falsas.
- `CLAUDE.md` en la carpeta `Documents` (fuera del repositorio) sigue diciendo 2 %/4 %: no es de este repositorio y no
  lo he tocado.

---

## P10-T01 — Mutaciones selectivas de las barreras críticas

**Resumen.** `tests/mutaciones.py` es una campaña que se lanza a mano: `python tests/mutaciones.py`. Rompe **una**
barrera cada vez, ejecuta solo las pruebas que deberían detectarlo y restaura el archivo pase lo que pase. No pretende
mutar todo el proyecto. Cubre:
- la sombra;
- el modo real (cerrojo y confirmación local);
- la autenticación del panel;
- la antigüedad de los precios;
- el holdout (frescura y cadena de accesos);
- los costes;
- los stops (reduce-only y límites);
- la conciliación (hipotético frente a principal);
- el riesgo conjunto;
- la parada experimental;
- el archivo de estrategias.

**Resultado (01/12/2026): 14 de 14 mutaciones detectadas; ningún mutante sobrevive.** En la primera pasada, la
mutación de la parada no aplicaba porque el código había cambiado. Se actualizó y quedó detectada.
`tests/test_mutaciones_aplicables.py` comprueba en cada batería que cada barrera mutada sigue existiendo tal cual, para
que la campaña no se quede obsoleta en silencio.

**Pruebas.** Batería: `Ran 1187 tests` → `OK`. Los archivos mutados quedan restaurados (`git status` limpio salvo los
archivos nuevos).

---

## P10-T02 — Fixtures sintéticos conocidos

**Resumen.** `tests/fixtures_sinteticos.py` es un paquete pequeño y determinista, sin red ni reloj real (todo parte de
`T0`), con estos escenarios: tendencia, rango, gap, funding constante, base, fill parcial, datos ausentes, camino de
liquidación y series correlacionadas. `tests/test_fixtures_sinteticos.py` los usa en las cuatro áreas, con resultados
calculados a mano:
- **Laboratorio:** la tendencia llega al objetivo en exactamente 2,5 R; el gap sale a la apertura, −5 R y no −1; el
  rango tiene media 100 y extremos 101/99; el manifiesto cuenta 2 velas ausentes.
- **Carry:** base −1 %; 0,01 %/h durante 100 h suman 1 %; 0,01 %/h equivalen a 87,6 %/año.
- **Paper:** fill parcial; la liquidación cruza el umbral a 5x.
- **Riesgo:** correlación 1 y beta 2 exactas.

**Pruebas.** Batería: `Ran 1195 tests` → `OK`.

---

## P11-T03 — Presupuesto de investigación

**Resumen.** `experimentos.PRESUPUESTO` es una política **propuesta**; los valores los fija Roberto:
- 3 experimentos a la vez;
- 240 minutos de laboratorio a la semana;
- 4 h de atención de Roberto al mes;
- 0 USD de capital real.

`medir_presupuesto` compara el consumo **medido** con esos límites y marca lo que no se mide como «no medido», sin
inventarlo. Exceder un límite no para nada: pide una decisión.

**Medición con la instantánea de git:**

| Recurso | Límite propuesto | Consumo | Estado |
|---|---|---|---|
| Experimentos activos | 3 | **4** (laboratorio, `carry_realista`, `ruptura_4h_regimen`, carry en vivo) | **excedido: decide Roberto** |
| Laboratorio, min/semana | 240 | **355** (último, 29/11) | **excedido: decide Roberto** |
| Horas de Roberto/mes | 4 | — | no medido |
| Capital real | 0 USD | 0 | dentro |

**Dato útil:** el laboratorio no tarda ~1,5 h, como dice la documentación antigua, sino **5–6 h** (316,9 y 355,1 min
en las dos últimas ejecuciones).

**Pruebas.**
- `tests/test_experimentos.py` (`Presupuesto`).
- Batería: `Ran 1197 tests` → `OK`.

---

## P11-T04 — Revisiones prefijadas

**Resumen.** `revisiones.py` (sin efecto) define tres revisiones. Las dos primeras las lanza la agenda del bot y
**solo escriben un informe** en `registro/`:
- **Semanal**, los lunes: integridad. Líneas ilegibles del ledger, cadena de accesos del holdout, manifiesto de datos,
  `CONFIGURACION_EFECTIVA.md` al día y copia buena de `estado.json`.
- **Mensual**, el día 1: evidencia sin cambiar reglas. Referencias de lo operado, uplift del cerebro, concentración y
  presupuesto.
- **Final** de cada hipótesis: la sigue haciendo el laboratorio con su prerregistro, una sola vez.

Ninguna revisión cambia la configuración, los estados, las promociones, los prerregistros, el holdout ni el modelo.

**Pruebas.**
- `tests/test_revisiones.py`: tras las dos revisiones, las huellas de los 7 archivos protegidos son idénticas y los
  informes existen; calendario de cuándo toca; el código no escribe archivos protegidos.
- Batería: `Ran 1200 tests` → `OK`.

---

## P11-T05 — Cuadro mensual mínimo

**Resumen.** `revisiones.cuadro_mensual` (incluido en la revisión mensual) calcula offline, **cada cifra con su fuente
y sin ninguna puntuación compuesta**, para que nada negativo quede escondido:
- operaciones cerradas, PnL neto, R medio con IC, caída máxima y costes frente al bruto;
- n efectivo y si el resultado depende de una sola operación;
- error de ejecución frente al libro público;
- uplift del cerebro con IC;
- evaluaciones y cierres del carry;
- incidentes activos;
- horas de Roberto («no medido»);
- componentes retirados y presupuesto.

**Con la instantánea de git (todo el historial, `desde = 0`):**
- 44 operaciones cerradas de la cuenta principal, **+18,17 USD**, pero **R medio −0,117** con IC95 **[−0,459; +0,236]**.
  El dinero sale positivo y el R negativo por los distintos tamaños de cada operación: ni lo uno ni lo otro es
  evidencia.
- n efectivo 31,6; no depende de una sola operación.
- Uplift del cerebro: −0,46 R por señal [−0,64; −0,27].
- Error de ejecución: sin datos todavía, porque las fotos del libro empezaron en P03-T02.
- Carry: 0 cierres.

**Pruebas.**
- `tests/test_revisiones.py` (`CuadroMensual`): todas las cifras llevan fuente, no hay puntuación, el PnL negativo
  aparece tal cual y lo no medido es `None`.
- Batería: `Ran 1201 tests` → `OK`.
