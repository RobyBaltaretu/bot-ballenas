# Bot de ballenas — guía para Claude Code

Bot de trading para **Hyperliquid** (futuros perpetuos de cripto), escrito en Python. Propietario: Roberto.
Toda la interfaz, la documentación y los mensajes del bot están **en español**: mantenlo así.
Lee `LEEME.md` para el detalle completo (es la documentación de referencia del proyecto).

## Reglas de seguridad (obligatorias, sin excepciones)

- **No envíes órdenes reales, no conectes una wallet para operar, no solicites ni muestres secretos** y no
  imprimas `.env`, claves privadas, tokens ni credenciales. Enmascara secretos en logs, informes y salidas.
- **No hagas llamadas que puedan modificar una cuenta de Hyperliquid.** Para pruebas de integración usa mocks o
  fixtures. Todo test de órdenes debe probar el adaptador simulado (`papel.py`).
- **No cambies el bot a modo real** ni lo inicies contra una cuenta real. No crees ni transfieras fondos a subcuentas.
- Ningún botón, endpoint ni comando puede saltarse los gates ni convertir shadow/simulado en real.
- Ningún resultado del laboratorio puede elevar límites ni activar real automáticamente. Pasar a real exige
  `promocion.py` + aprobación humana expresa de Roberto.
- **Binance y Bybit: solo datos públicos de lectura.** Nunca se opera allí.
- No ocultes cambios no implementados ni inventes resultados de rentabilidad o porcentajes de acierto.
- Si algo es irreversible o dudoso, pregunta antes.

## Estado a 19/11/2026 (HISTÓRICO: el vigente está en `ESTADO_ACTUAL.md`)

> **Manual vigente:** `ESTADO_ACTUAL.md`, `CONFIGURACION_EFECTIVA.md`, `EXPERIMENTOS.md`, `OPERACION_Y_RECUPERACION.md` y `CRITERIOS_DE_PROMOCION.md`. Este documento es la referencia **histórica** y técnica: donde no coincida con el manual vigente, manda el manual (P09-T06).

- **Modo SIMULADO** (dinero ficticio con precios reales). Cuenta simulada ≈ 230 USD (`saldo_simulado_usd: 232` ≈ 200 €).
- Riesgo por operación **3 %** (`riesgo.riesgo_por_operacion_pct`), riesgo abierto máx. **9 %**, 6 posiciones,
  apalancamiento máx. 5 y universo desde 3 M$ de volumen con memecoins (04/11/2026, a petición de Roberto). Es el
  riesgo bueno (confirmado por Roberto el 19/11/2026). **Piloto real = simulado** (Roberto, 19/11): en `config.json`
  `piloto_real` tiene 3 % / 9 % / 6 posiciones, `mercados: ["*"]` (todo el universo, `bot.mercado_en_piloto`),
  `apalancamiento_max: 5` (nuevo; por defecto 3) y `perdida_max_usd: 116` (50 % de 232, como `perdida_max_total_pct`).
  `/aplicarconfig` rechaza cambios de `piloto_real` (barrera: debe aplicarlos un arranque manual con `INICIAR.bat`).
  **Incidencia 19/11:** al reiniciar con el piloto devuelto un momento a sus valores antiguos, Claude lo restauró antes
  de que el lanzador releyera `config.json` (≈ 44 s después de aceptar el comando), así que el bot cargó el piloto nuevo
  a las 13:22 UTC sin arranque manual. Sin efecto en simulado; Roberto lo había pedido expresamente. Lección: no usar ese
  truco; para cambios de `piloto_real`, arranque manual. Lo que NO es igual en real
  ni debe serlo (reglas de seguridad): solo operan estrategias promovidas (`promocion.py` + Roberto), el cerebro solo
  decide con un modelo que supera, y la exploración (cerebro y amplia), la cartera de funding y las ballenas en
  `modo_senal: simulado` no existen en real.
- Sin datos externos frescos el cerebro no decide (`cerebro_vivo`): su ausencia inflaba la predicción en vivo.
- **Cerebro** (`cerebro_vivo.py`): único que decide qué propuestas se operan. Modelo actual del laboratorio con la
  validación endurecida: **4 h = no_supera** (falla t por días 2,8 < 3,6 y holdout ≈ 0); **1 h = sin modelo**.
  - `cerebro.exploracion_simulado: ["4h"]`: en simulado el cerebro de 4 h decide aunque no apruebe (marcado
    «exploración»). En real no tiene efecto.
- **Exploración amplia** (`exploracion_amplia`): en simulado, lo que el cerebro no opera se opera con riesgo 0,5 %
  y como máximo 4 abiertas (03/11/2026, para aprender más rápido; `riesgo.max_posiciones_abiertas` 6 y `max_mismo_lado` 4,
  que en real siguen limitados por `piloto_real`), sin ocupar los huecos del cerebro. Desde el 19/11 explora TODO,
  también lo que el laboratorio da por negativo (igual que la exploración del cerebro); `t_min_laboratorio` es un
  filtro opcional (vacío por defecto). Marcado `exploracion_amplia` en ledger/panel.
- **Modo defensa**: en simulado solo cuenta las operaciones posteriores a la última puesta a cero (`archivo_reinicios/`).
- **Probador en vivo** (`aprendizaje.Memoria.probador`): resultados por estrategia (operadas + sombra) y cerebro
  aceptadas vs rechazadas. Panel → Estrategias y tarjeta del cerebro en la portada.
- **Agenda propia** (`bot.agenda`): laboratorio domingos ≥ 04:00 y investigación lun–sáb ≥ 02:30 (hora local),
  con recuperación si se perdieron y nunca dos a la vez (bloqueos `*.lock`).
- Ninguna estrategia individual ha superado el laboratorio. Lo más sólido en investigación: **carry de funding
  realista** (~12 %/año en pruebas, ~7 % en holdout); desde el 19/11 corre en SIMULADO con dos patas (`carry/motor.py`).

## Cambios del 19/11/2026 tras el estudio (`ESTUDIO_BOT_2026-11-19.md`, pedidos por Roberto)

- **Funding con su hora** (`gestor.procesar_cierre`): cada evento `funding` lleva `ts_pago` (hora real del cobro;
  `ledger.iso_ms`); `ledger.operaciones()` la usa. Los eventos antiguos siguen con la hora del cierre.
- **Stop disparado sin llenar del todo** (`gestor._reduccion` y `_recuperar_stop`): si los fills del stop explican la
  reducción, o el precio ya está al otro lado del stop, el resto se cierra al momento (reduce-only) en vez de quedar sin
  protección y congelado. Evento `proteccion` `disparado_parcial` / `cruzado`.
- **Simulador MODELO 3** (`papel.py`): una orden límite en reposo se llena solo si hay contrapartida real a su precio en
  el libro o una operación real se imprimió PEOR (velas de 1 min posteriores a la orden). Antes bastaba con que el precio
  MEDIO la cruzara (con el diferencial abierto llenaba sin que nadie operase a ese precio). IOC y stops siguen con el libro
  AGREGADO (`nSigFigs` 3 y 2) si los 20 niveles visibles no bastan. Foto del libro cacheada con los mids.
- **Memoria por vecinos aplica** (`bot.procesar_candidatas`): también sobre lo que acepta el cerebro o la exploración
  amplia (factor 0,5–1; en contra: tamaño × `factor_exploracion` en simulado, veto en real). Así todos los parámetros
  de `aprendizaje` vuelven a tener efecto. Deshace el cambio del 13/11.
- **Estrategias apagadas en sombra** (`motor.nuevas_senales`): se evalúan igual y sus señales van como
  `solo_investigacion` + `apagada` (nunca operan; probador y memoria siguen aprendiendo). Las de 1 h siguen apagadas.
- **Ballenas operan en simulado y vetan** (`config.json`): `ballenas.modo_senal: "simulado"`, `usar_como_veto: true`,
  `estrategias.ballenas_1h.activa: true`. Como el cerebro de 1 h no tiene modelo, entran por la exploración amplia.
  En real, nada sin promoción.
- **Código muerto fuera**: `estrategia.redondear_tamano`, `SimSalida.cerrar_ya`, `validacion.en_tramo` y `estres_costes`,
  `Memoria.registrar_cerrado`, `CuentaPapel.market_close`, constantes `PESO_TIPO`, `POR_RUTA`, `ESTADOS_OPERACION`,
  `NO_EJECUTADO`, `ESTADOS_CANCELADA`, `FASES` e imports sin usar. Se conserva a propósito `InfoConPapel.open_orders`
  (sin él, la consulta iría a la API real).
- **Listón de t por familias** (Roberto, 19/11): `validacion.RegistroVariantes` guarda la familia de cada variante
  (laboratorio: módulo × intervalo, `laboratorio.familias_laboratorio`; investigación: disparador × intervalo,
  `validacion.familia_idea`; cerebro: una; registros antiguos sin familia: una por origen). Bonferroni se aplica sobre
  `efectivas()` (27 familias) en vez de `total()` (1 098 variantes): con 60 operaciones el listón pasa de t ≥ 4,2 a
  t ≥ 3,02. Ampliar una rejilla no lo sube; un TIPO de idea nuevo sí. Se lanzó un laboratorio el 19/11 12:14 UTC para
  recalcular los veredictos con el listón nuevo.
- **Ampliar ganadoras / piramidar** (Roberto, 19/11; SOLO simulado, `config.piramide`, por defecto apagado y activo en
  `config.json`): `bot._ampliar_ganadoras` → `gestor.ampliable` / `gestor.ampliar`. Con el stop ya en la entrada o mejor
  (`en_breakeven`), UNA vez por operación se añade `fraccion` (0,5) del tamaño inicial con IOC (rol `ampliacion`, no
  reduce-only); la parte añadida arriesga como mucho `riesgo_max_frac_original` × `riesgo_plan_usd`, dentro del riesgo
  abierto máximo y del margen libre. Tras ampliar: stop del tamaño nuevo (verificado), objetivo final rehecho por
  `_reconciliar_tps`, `tramos_tam` para el funding, `tam_inicial` = todo lo que entró. Si los fills de la orden no explican
  lo que creció la cuenta, congela. Al cerrar (`gestor._separar_ampliacion`): 1 R = riesgo de la entrada ORIGINAL; el
  cierre lleva `ampliacion` {pnl_ampliacion, pnl_sin_ampliacion, r_sin_ampliacion…} (ESTIMADO: el funding de la parte
  añadida no se separa) y la memoria aprende con el resultado SIN ampliación. Ledger: fills `ampliacion` cuentan como
  entrada (`fills_ampliacion` aparte). Panel: Operaciones → pestaña «Ampliaciones» (`GET /api/ampliaciones`, con y sin).
- **Operaciones con más datos** (Roberto, 19/11): tarjetas en vivo con cantidad, entrada, importe, apalancamiento, margen
  y riesgo; historial con cantidad · precio · importe · apalancamiento · salida; ficha «La operación en números»
  (`operaciones.js`, `numerosOperacion`): señal, entrada, importe, apalancamiento y margen, riesgo, stop, objetivo, valor
  y liquidación si está abierta, salida, comisiones, funding, duración, quién decidió y ampliación.
- **Peticiones a Hyperliquid**: `papel._ctx` (metaAndAssetCtxs, peso 20) se cachea 10 s (antes 3 s); `limitador.por_tipo`
  acumula el peso por tipo de petición (`estado_sistema.json` → contadores → `peso_por_tipo`). Tras CADA arranque el bot
  vuelve a bajar 90 días de funding de ~37 monedas (`motor.preparar_funding`, ~8 000 de peso): durante ~10–15 min el
  limitador frena y el ciclo tarda 30–45 s; después vuelve a ~7 s. Es normal; no reiniciar en bucle.
- **Auditoría maestra** (19/11): informes en `audit/ballenas/` (README con matriz de problemas; veredicto PAPER TRADING).
  Arreglos aplicados el mismo día (pedidos por Roberto):
  - **R-01** `bot._ampliar_ganadoras` pasa los mismos controles que una entrada: `bloqueos_entrada` (pausa, límites de
    pérdida, datos, conciliación…), `comprobar_agregados` con la posición AMPLIADA frente a las demás, desplome conjunto y
    horquilla máxima. Si espera, el motivo queda en `op["ampliacion_esperando"]` / `bot.ampliacion_bloqueada`.
  - **R-05** Desplome conjunto: `riesgo.riesgo_salto` (pérdida si el stop salta y llena a su precio límite, tolerancia
    10 %) y `riesgo.comprobar_salto` (suma por LADO de todas las posiciones del bot, también exploración, + la nueva ≤
    `riesgo.riesgo_salto_max_pct`, 20 % por defecto; 0 = desactivado). Se aplica a entradas (`procesar_candidatas`) y
    ampliaciones (`bot._motivos_salto`).
  - **R-08** `gestor.cerrar_huerfanas_ledger` (al arrancar y cada 6 h, `bot._cerrar_huerfanas`): una operación que el
    ledger ve abierta, que el gestor ya no tiene, con > 10 min sin eventos y sin posición sin dueño en esa moneda, se
    cierra como `contabilidad: incompleta` (resultado desconocido). Primer caso: kPEPE 23/10 (`op-20261023120105-55b133`).
    El resumen del ledger ya no recalcula PnL con fills cuando el cierre dice `incompleta`.
- Todo esto cambia la huella. 723 pruebas.

## Cambios del 21/11/2026 (mejoras de la auditoría que no dependían de Roberto, pedidas por él)

- **`retroceso_1h` activa** (Roberto: «la de 1 h que iba ganando»; +0,22 R en 15 operaciones en sombra, nada
  concluyente). Como el cerebro de 1 h no tiene modelo, entra por la exploración amplia o la memoria.
  **Apagada otra vez el 23/11 (decisión de Roberto):** 4 operadas, todas el 23/11 por la exploración amplia
  (−1,39 R, −1,73 $). En el laboratorio, ~700 casos a −0,09 R (t ≈ −2,4; holdout −0,11). En sombra iba +0,48 R
  (27 casos) y se sigue midiendo allí: si pasa de 50 casos en positivo, merece un estudio aparte.
- **R-07 vía de decisión** (`ledger.via_decision`, `op["via"]`): cerebro / cerebro_exploracion / exploracion_amplia /
  cartera_funding / memoria. Panel → Operaciones → «Por vía» (`GET /api/vias`, `panel.resumen_vias`, desde la última
  puesta a cero), y «Quién decidió» en la ficha.
- **R-10**: `op["decision"]` guarda también `cerebro` y `aprendizaje`; la ficha muestra la predicción del cerebro.
- **Fallo arreglado**: una decisión de AMPLIACIÓN descartada (`ampliacion: true`) sobrescribía la decisión de entrada
  (la operación perdía plan, apalancamiento y vía; caso ZEC `op-20261119225043-d76a8e`). Ahora va a
  `op["decisiones_ampliacion"]`.
- **R-09 arranque rápido** (`motor._cargar_funding_disco` / `_guardar_funding_disco`): el funding histórico se guarda
  en `funding_vivo_cache.json`; tras reiniciar solo se baja lo nuevo. Es caché: si falta o está rota, se descarga.
- **R-11**: `bot.log` YA rotaba (5 MB × 3, `observabilidad.configurar_logs`); la auditoría se equivocó.
- **R-14 stops con el bot parado** (`papel._recuperar_hueco`): si `procesar()` no corre en > 3 min
  (`papel.HUECO_MIN_S`), se repasan las velas reales de 1 min del hueco y se ejecutan en orden cronológico los stops y
  objetivos reduce-only que se habrían disparado (stop al disparo o a la apertura si hubo hueco, ESTIMADO). Queda en
  `papel.json` → `huecos_recuperados`. Las velas son de operaciones, no de marca (aproximación).
- **Reloj de baja resolución** (salió al probar con Python 3.12 en Windows): `ledger.destino_libre` (al rotar ledger o
  feed nunca se pisa un archivado con el mismo nombre; antes se perdían eventos) y `gestor._ultima_tp` (empate de hora
  -> gana el objetivo creado después; antes la conciliación duplicaba el objetivo final).
- **Hetzner** (Roberto, 21/11; sustituye a Oracle): `despliegue/GUIA_HETZNER.md`, `herramientas\parar-para-migrar.bat`
  (`despliegue/parar_windows.ps1`). `instalar_vps.sh`: recordatorio mensual solo en Oracle, exige Python ≥ 3.12, reinicio
  automático a las 07:30 (hora de Madrid; antes 04:00 chocaba con el laboratorio). Las pruebas pasan con 3.12 y 3.14;
  el bot aún no se ha ejecutado en Linux (la guía pide pasar las pruebas en el servidor antes de arrancar).
- 734 pruebas (`tests/test_mejoras_auditoria.py`).
- **Preregistro: veredicto falso anulado** (21/11): «fuerza_4h confirmada» (30 ops, +0,40 R, t 10,77) lo escribió el
  17/11 14:08 una prueba de humo de Claude con datos inventados: `cargar_estado`/`guardar_estado` fijaban la ruta al
  definirse y cambiar `pr.RUTA_ESTADO` no la redirigía. Arreglado (ruta al llamar + prueba). Quitado de
  `preregistro_estado.json` (queda `anulado`) y de `estrategia_elegida.json` → «acumulando»; el laboratorio del 22/11
  vuelve a contar. Copias de antes en el scratchpad de la sesión. 735 pruebas.

## Cambios del 22/11/2026 (ideas copiadas de HyperGrok, galleonlabs/hypergrok-trading-desk; pedidas por Roberto)

HyperGrok no trae estrategia: se copiaron solo controles y método. Su código se leyó sin ejecutarlo.
- **Nota de proceso** (`revision_proceso.py`, sin efecto): por operación, cómo se hizo y no cuánto ganó (stop puesto y
  verificado, deslizamiento de entrada y de stop en pb, riesgo real/plan, costes en R, orden de pasos, incidencias).
  Nota A–D y cuadrante proceso × resultado. Ficha de la operación y Operaciones → Proceso (`/api/proceso`), con
  calibración del deslizamiento por tipo de entrada (creadora/tomadora) para el pendiente 5.
- **Escéptico en sombra** (`analista_ia.revisar_aperturas`): la IA da el mejor argumento en contra de cada apertura con
  los datos de la entrada (≤ 4 h después, 2 por pasada, deja 12 consultas al día para lo demás). No decide nada; se mide
  en Objetivo → Escéptico (`registro/analista/esceptico.jsonl`; marcador frente a «decir siempre en contra»).
- **Calendario macro** (`calendario_macro.py` + `calendario_macro.json`, sin efecto): FOMC e IPC 2019–2026 copiados de
  federalreserve.gov y bls.gov; horas de Nueva York calculadas sin zoneinfo. Solo lo usan el escéptico y el estudio
  `python investigacion.py --estudio-macro` (hipótesis fija: no abrir de 12 h antes a 2 h después; resultado en
  `registro/estudio_macro.json`). Filtrar entradas exigiría pasarlo a ARCHIVOS_CODIGO y superar el laboratorio.
  **Resultado del 22/11: NO mejora** (7 de 20 pares, −0,006 R de media, p = 0,94; 158 citas). Las abiertas cerca de una
  cita dieron +0,10 R de media (2906), pero no era la hipótesis fijada: como mucho, una pista. No se activa nada.
  Vista **«Parte del mar»** (`#/macro`, `vistas/macro.js`, `/api/macro`): las citas como tormentas en un horizonte SVG
  animado (olas que crecen cerca de cada cita, lluvia = ventana 12 h/2 h, rayo = Fed), estado del mar con cuenta atrás,
  estelas de las operaciones abiertas que cruzarán una tormenta, boletín, huella real de las últimas citas en BTC (velas
  archivadas; oleaje frente a la mediana de 4 h) y el estudio. Respeta reduced-motion y la CSP (sin estilos en línea).
- **Caducidad de envíos reales** (`ordenes.caducidad_envio_seg`: 15): `Ejecutor.enviar` fija `expiresAfter` solo en ese
  envío (si el exchange lo admite; la cuenta simulada no). Si la respuesta es dudosa y la orden sigue sin constar pasada
  la caducidad, se da por rechazada sin congelar el mercado. Probado solo con exchanges falsos.
- **Manifiesto de datos del laboratorio** (`manifiesto_datos.py`, sin efecto): huecos de velas, cobertura de funding y hash
  por mes; avisa si un mes ya cerrado cambia entre ejecuciones (historia reescrita). `registro/manifiesto_datos.json` y
  bloque `manifiesto_datos` en `estrategia_elegida.json`.
- **Tramos de margen** (`riesgo.tramos_margen` / `dimensionar_con_tramos`): el apalancamiento máximo baja con el tamaño
  según `marginTables` de Hyperliquid. Con 230 $ no cambia nada.
- **Techos duros del real** (`riesgo.TECHOS_REAL`): config y panel no pueden pasarlos. Fijados en lo que ya regía
  (3 % / 9 % / 5× / 6 posiciones / pérdida diaria 10 %): no cambian nada hoy. Roberto decidió (22/11) mantenerlos.
- Cambia la huella de código (ejecucion, riesgo, bot, configuracion, laboratorio, promocion): la evidencia para
  promoción empieza de nuevo (hoy no había nada promovible). 756 pruebas.

## Cambios del 23/11/2026 (pedidos por Roberto)

- **Estrategias apagadas** (`config.json → estrategias`, siguen en sombra): `retroceso_1h`, `retroceso_4h`,
  `funding_4h` y `reversion_4h`. Las tres de 4 h son negativas en todos los laboratorios y también en vivo:
  - `retroceso_4h`: −0,10 R en 1511 casos, t −3,8, holdout −0,17; 3 de 3 perdidas en vivo.
  - `funding_4h`: −0,13 R, holdout −0,11; −0,41 R en 10 en sombra.
  - `reversion_4h`: −0,10 R, holdout −0,62 (11 casos); −0,88 R en 7 en sombra.

  Siguen activas `momentum_4h` (en sombra +1,12 R en 59), `ruptura_4h`, `fuerza_4h`, `ballenas_1h` y la cartera de
  funding. El cerebro de 4 h ya no recibe las apagadas: solo las ve en sombra.
- **Vista «Sónar de sombras»** (`#/sombras`, `vistas/sombras.js`, `GET /api/sombras` → `panel.resumen_sombras` →
  `sombras.py`, «sin efecto»; 6 pruebas en `tests/test_sombras.py`). Lee las sombras de `aprendizaje.json` desde
  la última puesta a cero. La vista tiene cinco partes:
  - **Balanza:** lo que se ahorró (R de las sombras perdedoras) frente a lo que dejó pasar (R de las ganadoras).
  - **Sónar:** ángulo = estrategia, distancia al centro = antigüedad, color = resultado, tamaño = |R|. El barrido las
    ilumina; filtros 7 d / 30 d / todo y ganadoras / perdedoras / abiertas; pulsar un nombre enfoca esa estrategia.
  - **«En el agua ahora»:** las abiertas en un carril que va del stop al objetivo, con su R al último cierre de 1 h
    archivado.
  - **«¿Acertó al descartar?»:** R medio por motivo de descarte, con su lectura (≥ 30 casos y |t| ≥ 2).
  - **Estelas:** R acumulada por estrategia, con un aviso si una apagada gana con claridad (≥ 50 casos y t ≥ 2).

  Los resultados de las sombras son modelados (muestreo puntual). Solo informa.
- **Lo que mostró al estrenarse (650 sombras desde el 28/10):** el conjunto da +0,07 R (t 1,7), un empate.
  - «El cerebro dijo no» acierta: −0,20 R, t −2,5.
  - «Sin hueco o demasiado riesgo» descarta operaciones que luego ganan (+0,48 R, t 3,6). Son límites de riesgo: no
    se tocan por esto.
  - `funding_1h` (apagada) gana en sombra: +0,23 R en 81, t 2,3. En el laboratorio sale −0,11 R, así que, como mucho,
    merece un estudio.
- CSS del panel: ojo con los nombres de clase genéricos. `.viva`, `.carril`, `.motivos` y `.motivo-barra` ya existían;
  la vista usa `en-agua`, `agua-carril`, `descartes` y `desc-*`. 764 pruebas.

## Cambios del 13/11/2026 (pedidos por Roberto, por encima de la congelación)

- **Estrategias de 1 h retiradas** (`config.json` → `estrategias.*_1h.activa: false`). Solo proponen las de 4 h.
- **Filtro de régimen de BTC** (`filtros_entrada.regimen_btc`, activo): solo se entra a favor de la tendencia de BTC
  (cierre frente a su media exponencial de 200 velas, `senales.btc_alcista_en`). Si no se sabe el régimen, no entra.
  La exploración amplia no se lo salta. Reduce el número de operaciones.
- **Cerebro con rasgos recortados a ±3** (`cerebro.RECORTE_Z`, antes ±5). El modelo vigente se entrenó con ±5 y se
  evalúa con ±3 hasta que el laboratorio lo regenere.
- **Cartera del factor de funding** (`cartera_funding.py` + `bot._candidatas_cartera_funding`, SOLO simulado): los
  lunes 00:00 UTC (ventana de 12 h), largo en las 2 monedas de funding medio de 7 días más bajo y corto en las 2 de
  más alto, 1 % de riesgo por pata, las dos patas o ninguna, dentro de los límites de siempre. No pasa por el cerebro,
  va marcada `cartera_funding` y «explorando»; solo toca sus propias posiciones. No es lo mismo que lo medido en el
  estudio B (ver el docstring del módulo) y no está validada como rentable.
- Cada uno de estos cambios reinicia la evidencia en vivo y cambia la huella.

## Cambio del 14/11/2026 (pedido por Roberto)

- **Momentum v2 protege ganancias** (`senales.MODULOS["momentum"]`, versión 2): sigue sin objetivo, pero al avanzar 1,5 R
  el stop sube a sin pérdidas y desde ahí persigue al precio a 1,5 R (`breakeven_tras_r`/`trailing_r` 1,5,
  `trailing_sin_parcial`). Antes (v1) el stop no se movía. Valores de criterio, no optimizados: el laboratorio del
  domingo 15/11 los mide con la misma regla. Sin evidencia en vivo de que mejoren el resultado.
- `motor._cargar_estrategias`: un veredicto del laboratorio hecho con otra **versión** del módulo ya no impone su salida
  (la salida de v1 estaba guardada en `estrategia_elegida.json` y anulaba la v2). Solo afecta hoy a momentum.
- Solo aplica a operaciones **nuevas**: cada posición guarda su propia `salida` al abrirse. La UNI abierta (v1) conserva
  stop 6,9109 y salida a tiempo máximo (19/11 00:04 UTC). Posiciones y saldo no se tocaron. 580 pruebas.
- **Ajuste manual desde el panel** (pedido por Roberto, SOLO simulado): dentro de CADA operación abierta (portada →
  tocar la posición → «Ajustar esta operación», `operaciones.js`); no hay control general. La portada muestra el
  objetivo de cada posición junto a su stop.
  Comandos `/stopmanual` y `/tpmanual` (`panel.COMANDOS`, `bot.ajuste_manual`, `gestor.ajustar_manual`). Reglas: solo
  desde el panel (nunca Telegram), solo posiciones del propio bot, el stop no puede quedar más lejos que el inicial ni
  al otro lado del precio, el objetivo debe estar del lado de la ganancia; todo se valida antes de cancelar nada. El
  panel solo admite estos comandos en local. Quedan en `op["ajustes_manuales"]`. Añadir/quitar monedas ya existía:
  Configuración → Monedas («Incluir siempre» / «Excluir»), con previsualización y reinicio ordenado.
- 14/11 20:46 UTC: stops de ENA y UNI (momentum) movidos a mano con la regla v2: ENA 0,16023 → 0,14239 y UNI
  6,9109 → 5,8867 (breakeven a 1,5 R y trailing 1,5 R tras el mejor precio). Solo cambiaron `sl` y `en_breakeven`.
  604 pruebas.
- `comandos_panel.json` debe escribirse **sin BOM** (con BOM el bot lo ignora).

## Cambio del 17/11/2026 (pedido por Roberto): acelerar el veredicto sin hacer trampas

- **Búsqueda congelada** (`laboratorio.busqueda_congelada: true`): la investigación nocturna ya no prueba ideas nuevas
  (cada una subía el listón de t para todas: 1.098 variantes → t ≥ ~4). Sigue juzgando las aspirantes en vivo. El
  laboratorio avisa si una ejecución añade variantes (cambiar una rejilla o la versión de un módulo las añade).
- **Hipótesis prerregistradas** (`preregistro.py`, solo informe): `fuerza_4h` con los parámetros del 15/11 y
  `carry_realista` con umbral 20 %. Solo cuentan operaciones abiertas desde el 17/11/2026 y ya cerradas; muestra
  fijada de antemano (30 operaciones y 20 días distintos) y juicio UNA vez (media > 0, t por días ≥ ~2 al corregir
  por 2 hipótesis, > 0 con costes al doble). Hasta llegar, «acumulando» sin mostrar resultado. El veredicto queda en
  `preregistro_estado.json` y es definitivo; si cambia la definición, «invalidada». No activa ni autoriza nada.
  Ritmo esperado: fuerza ~5 operaciones/mes (unos 6 meses), carry ~11/mes (unos 3 meses).
- **Laboratorio solo con estrategias de 4 h** (`laboratorio.intervalos_estrategias: ["4h"]`): la simulación de 1 h
  (~50 min) desaparece. Las velas de 1 h se siguen descargando para ballenas, libro y mercado grabado. El cerebro de
  1 h ya no se regenera.
- **Meseta de parámetros** (`validacion.meseta`): los parámetros elegidos no pueden ser un pico aislado; si ningún
  vecino de la rejilla rinde parecido fuera de muestra, el módulo no supera (`resultados.<clave>.meseta`).
- **Prueba de lookahead** (`tests/test_lookahead.py`): señales de todos los módulos con toda su rejilla, rasgos del
  aprendizaje y del cerebro, ranking de fuerza y régimen de BTC calculados con historia completa y cortada: no hay
  fugas. Incluye un control que demuestra que la prueba caza una fuga deliberada.
- Panel: el CSV neutraliza textos que Excel abriría como fórmula (`panel.celda_csv`); las fichas distinguen
  «— sin dato» de «ninguno» (`dom.listaDef`); el título de la pestaña lleva las operaciones abiertas «(4) …».
- **Avisos de Telegram** (`notificaciones.ControlRuido`, config `avisos`): no repite el mismo texto en 10 min y admite
  horas de silencio (vacías por defecto) que solo callan lo informativo; avisos, errores y respuestas pasan siempre.
- Cambia la huella (bot.py, laboratorio.py, validacion.py, configuracion.py) un día antes del fin de la prueba de dos
  semanas: decidido por Roberto. 639 pruebas.

## Cambio del 18/11/2026 (tras analizar day-trader-skill; Roberto eligió A y C)

- **A. Riesgo desconocido nunca cuenta como 0** (`riesgo.riesgo_posicion`): si una posición no tiene `riesgo_usd` se
  estima como tamaño × |entrada − stop|; si tampoco se puede, `comprobar_agregados` bloquea entradas nuevas, la cartera
  de funding no abre patas y la portada avisa («Riesgo desconocido: …»). `exposicion()` devuelve `riesgo_desconocido`.
  Antes se sumaba `riesgo_usd or 0` (mismo defecto que la issue #55 del repo). Hoy no cambia nada: ENA y UNI lo tienen.
- **C. Ficha «Qué cabe esperar»** en el detalle de cada operación (`operaciones.js`, `fichaEsperable`): lectura de la
  estrategia fuera de muestra (a favor / en contra / moneda al aire según el IC del R medio), % de ganadoras, R medio
  e IC, y resultados en vivo. El laboratorio guarda `resultados.<clave>.probabilidades` (`validacion.probabilidades`:
  reparto por tipo de salida, IC de Wilson y bootstrap al 95 %); hasta el laboratorio del 22/11 se usa lo que ya hay
  (IC al 90 % del veredicto) y el reparto de salidas no aparece. Describe el pasado; no predice la operación.
- Descartado por Roberto de momento: **B** (freno si el precio ya se movió en contra desde la señal).
- 650 pruebas.

## Panel «terminal», fase 1 (18/11/2026, pedido por Roberto, inspirado en un vídeo de TikTok)

- Tema oscuro tipo terminal por defecto (`app.css`, tokens en `:root`); tema claro con `html[data-tema="claro"]`
  (Más → Tema claro; `localStorage` «panel.tema», solo comodidad visual).
- Cabecera: marca, estado, contadores (variantes, listón t, abiertas, riesgo) y reloj UTC; **cinta de eventos** en
  vivo bajo la cabecera (`/api/feed`, cada 30 s, se para al pasar el ratón). `marco.js` lo gestiona.
- Escritorio (> 860 px): **menú lateral agrupado** (Resumen · Dinero · Cerebro · Sistema) con insignias; móvil: barra
  inferior de siempre.
- Portada ancha: **embudo** de idea a real (tira deslizable en móvil) y **núcleo 3D** (`nucleo.js`): esfera de
  partículas en canvas propio, halo, órbitas y hilos con pulsos de las fuentes de datos a lo que sale del cerebro.
  Las cifras son reales; la esfera es decoración. ~30 fps, menos partículas en móvil, se para fuera de pantalla, con
  la pestaña oculta y con «reducir movimiento». Sin librerías externas (CSP estricta).
- Fases 2 y 3 (18/11): portada en pestañas (Resumen · Cuenta · Control); en Resumen la tubería de idea a real,
  el núcleo, «Necesita tu decisión» (tarjetas que solo informan y enlazan; nunca aprueban) e «Informe del día».
  Estrategias: lista con minigráfico y barra de evidencia (t frente al listón) y ficha propia `#/estrategia/<clave>`
  con acierto, R:R, esperanza, operaciones, caída máxima, curva de capital, caída «bajo el agua» y robustez por meses.
  El laboratorio guarda `resultados.<clave>.curva` (`validacion.curva_estrategia`, solo informe) y `/api/laboratorio`
  da `mini` y `preregistro`: la curva y los meses aparecen tras el laboratorio del 22/11.
- Sin páginas infinitas: pestañas por vista (`dom.pestanasVista`, barra pegada arriba) en Inicio, Estrategias,
  operación, Objetivo, Sistema, Aprendizaje y Ballenas; Actividad muestra 25 eventos con «Ver más»; Operaciones 15
  por página. Textos cortos en pantalla y explicaciones en diálogos ⓘ (`info.ayuda`, `info.titulo`).
- **Taller** (18/11, antes «Sistema»; `taller.py` + `vistas/taller.js`, `GET /api/taller`): revisión completa en lenguaje
  llano con 22 comprobaciones en 5 bancos (Motor, Datos, Protección, Cerebro, Almacén), anillo de salud, «planta» con una
  luz por banco, órdenes de trabajo por gravedad y libro de la sesión. Estados: ok / aviso / mal / pendiente (cosas tuyas,
  p. ej. Telegram) / desconocido (nunca cuenta como ok). Se revisa al abrir y cada 30 s.
  Arreglos con botón (SOLO estos, desde este equipo; `panel.COMANDOS_TALLER`): `/reanudar`, `/aplicarconfig` (reinicio
  ordenado), `/laboratorio`, `/investigacion`. Tras cada arreglo el taller VUELVE A REVISAR y dice «arreglado y comprobado
  ✓» o «sigue sin quedar en orden». Lo que debe hacer una persona (poner TELEGRAM_TOKEN o PANEL_PASSWORD en .env, abrir
  INICIAR.bat) se explica paso a paso; de `.env` solo se lee si una variable tiene valor, nunca el valor. No cambia
  configuración, límites, modo ni promoción.
- Configuración con ayudas plegadas «¿Qué es?» y barra de cambios fija; Costes: consumo de la IA del analista en el Taller.
- **Mesa** (18/11, portada → pestaña «Mesa»; idea de un vídeo de un «equipo de agentes»; `mesa.py` + `vistas/mesa.js`,
  `GET /api/mesa`): (1) «El equipo»: 8 puestos (Escáner, Cerebro, Riesgo, Tamaño, Ejecución, Guardián, Ballenas,
  Laboratorio) con cifra viva, barra de uso y lo último que hizo cada uno según el feed (la tarjeta se ilumina con cada
  novedad; se refresca cada 12 s); (2) «¿Por qué no entra nada?»: motivos reales de las propuestas del último cierre y
  de las 24 h, agrupados en lenguaje llano (las hipótesis solo de investigación no cuentan); (3) «Cada número que cree el
  bot»: límites vigentes con su valor actual (✓ / ! a partir del 80 % / ✕). Solo lee datos ya registrados; no decide nada.
  El vídeo era promocional (memecoins con enlace de afiliado): no se tomó nada de su operativa, solo ideas de presentación.
- **Animación y vida del panel** (18/11, solo presentación; `js/anim.js`, `nucleo.js`, `marco.js`, `app.css`): el núcleo 3D
  tiene núcleo interior que late, tres anillos giroscópicos con satélites, constelación, polvo con paralaje, tinte por salud
  (rojo/ámbar/verde), entrada animada, interacción (sigue al cursor, se arrastra con inercia, un toque lanza una onda) y
  **reacciona a eventos reales**: `marco.js` sondea el feed cada 12 s y emite cada evento nuevo (máx. 4, no el histórico) por
  el bus `panel:evento`; el núcleo lanza ondas/pulsos de color por tipo y la Mesa añade el evento a la bitácora del puesto.
  Mesa: tarjetas en 2 columnas (1 en móvil) con cifra grande que cuenta (`cifraViva`), minigráfico de las últimas 30 muestras
  y bitácora de 5 eventos. Resto: cifras que cuentan (cabecera, tubería), entrada escalonada al abrir vista o pestaña
  (`.anim-entrada` en `main`, ~1,6 s), micro-interacciones. ~30 fps, pausa fuera de pantalla, y todo se apaga con
  `prefers-reduced-motion`. `dom.h` acepta variables CSS en `estilo`. Sin cambios en bot, riesgo ni órdenes.
- **Operaciones rediseñada** (19/11, `vistas/operaciones.js`, solo presentación): tres pestañas. «En vivo»: cada posición
  abierta es un carril (stop · entrada · objetivos) con el precio de ahora moviéndose entre ellos, resultado abierto, stop
  confirmado/sin confirmar y aviso si está a < 0,6 % del stop (se repinta cada sondeo vía `actualizar`). «Historial»:
  KPIs (cerradas, neto, R medio, anillo de ganadoras), tira de pulso con las últimas 24 cerradas y operaciones agrupadas
  por día con barra de R (±3 R); en modo experto sigue la tabla. «Descartes»: propuestas rechazadas. La ficha de una
  operación abierta muestra el mismo carril. Los ajustes de stop/objetivo siguen solo en la ficha (los valida el bot).
- 682 pruebas.

## Prueba de dos semanas (04/11/2026 a 18/11/2026)

- **Veredicto** (`veredicto.py`, panel → Más → Objetivo y analista; desde el 28/11 por periodos de dos semanas, ver
  fase 2): adelante / cambiar de rumbo / no vale, con criterios
  fijados de antemano y calculados por código. No lo decide ninguna IA y no los cambies a mitad de prueba.
- **Código congelado hasta el 18/11** (ya terminó): en los archivos de `promocion.ARCHIVOS_CODIGO` y en la config que entra en la huella,
  solo fallos claros. Cada cambio reinicia la evidencia de las estrategias. Ideas al azar de investigación en pausa
  (`investigacion.PAUSA_ALEATORIAS_HASTA`): cada una sube el listón de todas.
- **Analista** (`analista_ia.py`): corre en el proceso del panel. Informe diario, revisor de cada operación cerrada,
  vigilante (las alarmas las detecta código; la IA solo las explica) y marcador de aciertos. Sin `GROQ_API_KEY` en `.env`
  sigue lo que no es IA. Modelo `openai/gpt-oss-120b` (tope de 40 consultas al día). Solo lectura: sus ideas pasan por
  `investigacion.py` y sus correcciones son texto. Nunca le des acceso a órdenes, configuración o promoción.
  **Groq (19/11)**: del 13 al 19/11 el informe fallaba con 413 porque petición + `max_tokens` superaba el límite de
  8000 tokens/minuto del plan gratuito (pedía 9485). Ahora `ajustar_a_presupuesto` recorta datos antiguos hasta caber
  (y lo dice en `nota_recorte`), `reasoning_effort: low` evita que el razonamiento corte el JSON (400), y un 429 espera
  `retry-after` y reintenta una vez. El error guardado incluye el código de Groq (nunca el cuerpo).

## Cuenta agresiva: experimento aparte, SIMULADO y en marcha (25/11/2026)

- Pedida por Roberto: señales PROPIAS de 15 min al estilo de los canales de señales (stop corto, cinco objetivos,
  apalancamiento alto) para ver con números si ese estilo es viable. Paquete `agresiva/`, proceso aparte
  `python -m agresiva.motor` (lo arranca `despliegue/iniciar_windows.ps1`; en VPS, `bot-ballenas-agresiva.service`).
- **No toca el bot**: cuenta propia `papel_agresiva.json`, registro `registro/agresiva.jsonl`, estado `agresiva_estado.json`,
  ajustes opcionales `agresiva_config.json` (claves de `agresiva.logica.CFG_DEFECTO` + `intervalo_s`, `pausa_peticion_s`,
  `activo`). Ningún .py de la raíz lo importa (prueba), sin código de órdenes (prueba), solo `/info` público con lista
  blanca y se para si `config.json` no está en simulado. No está en `promocion.py` a propósito: la huella no cambia.
- Panel: sección propia «Agresiva» (barra de arriba y lateral → «Experimento aparte»), `/api/agresiva` solo lectura,
  vista `panel_web/assets/js/vistas/agresiva.js`. Cada señal abierta lleva su gráfico de velas en vivo (1 min de las últimas 6 h o 15 min
  de 30 h, con la vela en formación) con liquidación, stop, entrada, objetivos, precio de ahora y eventos: las velas las
  lee el motor en cada pasada (`MotorAgresiva._graficos`, una consulta por moneda que sirve también para mover stops) y
  van en `agresiva_estado.json`; el panel las pinta con `grafico.graficoVelas` y se refresca cada 15 s. No se mezcla con operaciones, estrategias ni ledger de las ballenas.
- Reglas fijadas con Roberto: 232 $ ficticios; reglas `ruptura_15m`, `retroceso_15m`, `giro_15m`; stop 1,5×ATR entre
  0,8 % y 3 %; objetivos 0,5/1/1,5/2/3 R con 20 % cada uno y stop a la entrada tras el primero; cierre a 48 h; máx. 3
  abiertas; 20× recortado al máximo de la moneda y sus tramos (hasta el 25/11 con margen aislado fijo del 10 %; desde la
  auditoría, riesgo fijo del 5 %, ver abajo); si la liquidación llega antes que el stop, se liquida. **Gemela** con las mismas señales a riesgo 2 % y
  ≤ 5× para separar señal de apalancamiento. Frenos: pausa 24 h al perder 50 % (una vez por etapa), sin entradas el resto
  del día UTC al perder 15 % en el día, quiebra < 10 % del inicial (cierra y para). Reinicio solo a mano:
  `python -m agresiva.motor --reiniciar` (deja `agresiva_reinicio.json`; cada etapa queda contada).
- Universo: las 25 monedas de más volumen (≥ 20 M$/día), refrescado cada 6 h. Peticiones de 15 min espaciadas 3 s para
  no comer el límite de la API que comparte con el bot.
- **Auditoría y arreglos del 25/11/2026** (`audit/agresiva/README.md`, pedidos por Roberto: «arregla todos los errores y
  haz la cuenta agresiva»). Cuenta versión 2 (`cuenta.migrar_estado` anota el cambio en `cambios_reglas` y en el registro;
  las señales ya abiertas conservan su tamaño):
  - **F8 riesgo fijo**: `riesgo_pct` 5 % hasta el stop (con comisiones); el apalancamiento solo decide el margen
    (`margen_max_pct` 30 % por operación, `margen_total_max_pct` 90 %); si no cabe, arriesga menos (`recortada`). Antes,
    margen fijo del 10 % → mediana 1,2 % de riesgo, menos que la gemela.
  - **F1** cada pierna se abre aunque la otra no pueda (`sin_gemela`, contador `solo_agresiva`). En la historia vieja la
    gemela arruinada bloqueó 1 032 entradas de la agresiva.
  - **F2/F6** `min_orden_usd` 10 $ en entradas; `logica.tamanos_objetivos`: parciales redondeados a `szDecimals` y, si no
    llegan a 10 $, juntados con el siguiente (no confirmado si Hyperliquid exime las reduce-only).
  - **F3** liquidación por el libro conserva el margen sobrante; hueco por debajo de 2/3 del mantenimiento = rescate (todo).
  - **F4** stop y liquidación con `logica.vela_disparo`: el extremo en contra es el menos extremo de la vela de 1 min de
    Hyperliquid y la de Binance (`motor.velas_binance_1m`, GET público). Sin perpetuo en Binance → solo Hyperliquid
    (`sin_binance`). La historia sigue con la vela de Binance.
  - **F5** objetivos que una vela ya abre más allá se llenan a su precio (orden límite en reposo).
  - **F7** funding de `fundingHistory` (lista blanca) cada hora, dentro del margen aislado (`margen_extra`), mueve la
    liquidación. Se aplica antes de pasar las velas.
  - **F9/F10 historia**: universo diario = las `--monedas` de más volumen de Binance de los 7 días ANTERIORES entre todas
    las de Hyperliquid (también retiradas) y Binance (`historia.universo_por_dia`, cachés `datos_backtest/agresiva_1d/` y
    `agresiva_funding/`), funding de Binance y Monte Carlo por días (`rendimientos_diarios`).
  - La prueba de aislamiento prohíbe ahora `hyperliquid.xyz/exchange`, `"/exchange"` y rutas de órdenes de Binance (la URL
    pública `exchangeInfo` de Binance es lectura).
  - Historia rehecha tras los arreglos (28/07–25/11/2026, 20 monedas al día, 51 distintas): 2 330 operaciones,
    gemela −0,17 R, agresiva −1 038 $ con riesgo medio 3,4 % y 4 quiebras (32, 20, 19 y 28 días), 0 liquidaciones; ruina
    por días 100 % (mediana 25 días). 816 pruebas (52 de la agresiva).
- `python -m agresiva.historia`: misma lógica sobre 120 días de velas de 15 min de Binance (caché en
  `datos_backtest/agresiva_15m/`) + Monte Carlo → `agresiva_historia.json` (lo muestra el panel). Primera pasada (25/11):
  2805 operaciones, gemela −0,17 R de media y 44,6 % de acierto (negativa en las tres reglas), agresiva −569 $ con
  2 quiebras (≈ 47 y 45 días por etapa) y 0 liquidaciones; las comisiones son ~45 % de la pérdida. Con los máximos de
  Hyperliquid (la mayoría 3–10×) la agresiva arriesga ~1–2 % por operación, poco más que la gemela.

## Carry de funding: fase 3 hecha, SIMULADO y en marcha (19/11/2026)

- (HISTÓRICO: desde el 29/11/2026 el carry corre DENTRO del bot.) **Motor propio** `carry/motor.py` (`python -m carry.motor`): proceso aparte del bot y del panel (lo arranca
  `despliegue/iniciar_windows.ps1`; en VPS, `bot-ballenas-carry.service`). Cada 10 min: acredita el funding real
  (`fundingHistory`), cierra si `logica.evaluar_salida` lo pide, abre la mejor oportunidad con `abrir_par` (libros reales
  de la API pública) y escribe `carry_estado.json` (lo lee el panel: Estrategias → «Carry (2 patas)», `/api/carry`),
  `papel_carry.json` (cartera) y `papel_spot.json` (contado). Registro en `registro/carry.jsonl`. Cuenta ficticia propia
  (200 $, `carry_config.json` opcional: `cuenta_simulada_usd`, `intervalo_s`, `activo` y claves de `logica.CFG_DEFECTO`).
- **No toca el bot**: no usa `papel.py`, ledger ni riesgo, y no hay ninguna importación desde la raíz (prueba). La huella de
  código/config no cambia, así que no reinicia la evidencia de las estrategias. Se niega a correr si `config.json` no tiene
  `modo: simulado`. `papel_perp.py` simula el corto con libro real, comisión 0,045 % y funding real.
- Hoy (19/11) ninguna moneda llega al listón de 20 %/año (BTC 8,9, ETH 5,2, HYPE 10,2, SOL 0,4, ZEC 10,6): el motor espera;
  no se baja el listón (es el del laboratorio y el de la hipótesis prerregistrada). Pendiente: dejar que acumule cierres.
- Paquete `carry/` (no en la raíz, para no tocar la huella): `terreno.py` (fase 0, solo lectura de la API pública),
  `logica.py` (fase 1, funciones puras), `papel_spot.py` y `ejecucion.py` (fase 2, contado simulado y las dos patas con
  deshacer/igualar). Sin órdenes reales ni cuentas.
- Fase 0: contado verificado en Hyperliquid con base < 0,1 % y horquilla < 0,01 %: BTC, ETH, SOL, HYPE y ZEC
  (`datos_mercado/spot_hl.json`, se regenera con `python -m carry.terreno`). En `spotMetaAndAssetCtxs` los pares y sus
  contextos NO van en el mismo orden: emparejar por nombre.
- Fase 3: hecha como proceso aparte (ver arriba). No se clasificó en `promocion.py` ni se llevó al ledger a propósito: así no
  cambia la huella. Si algún día entra en la decisión del bot o en real, habrá que hacerlo con aprobación expresa de Roberto.
- `investigacion.py --estudio-regimen`: ¿ayuda operar a favor de la tendencia de BTC? Estudio con una pregunta fijada de
  antemano; no cuenta como variante. Resultado en `registro/estudio_regimen_btc.json`.
- El veredicto muestra «¿Bot o mercado?» (`veredicto.contra_mercado`): las mismas operaciones todas cortas o todas largas.
  El analista: «retirar» solo con t ≤ −2 o 5+ operaciones negativas en vivo; ideas solo los lunes.

## Auditoría independiente: plan de desarrollo, fase 1 (26/11/2026, pedida por Roberto)

- Plan en `auditoria_independiente/PLAN_DESARROLLO.md` (48 tareas en 5 fases y 13 propuestas excluidas, que no se tocan).
  Regla de Roberto: **el bot tiene que seguir operando**; ninguna tarea puede impedir, pausar ni reducir las entradas en
  simulado. Una rama por fase (`desarrollo/fase-N`), un commit por tarea con su ID; Roberto revisa cada fase antes de la
  siguiente y no se fusiona a `main`. La fase 1 parte de un commit base con la cuenta agresiva, que estaba sin commitear.
- **CP-E06** piramidación: con el TP1 cobrado, `gestor.ampliable(op, px)` no amplía en el mismo ciclo del cobro (contador
  `gestor.ciclo`, `op.tp1_ciclo`) ni hasta que el precio pase el TP1 en `piramide.avance_tras_tp1_r` (1 R). Sigue activa;
  sin TP1 cobrado nada cambia. Las estrategias con `tp_final_r` 2 y TP1 a 1 R casi no ampliarán tras el TP1.
- **CP-M05** `peor_que_trigger_pct` se mide solo con los fills del stop (o los atribuidos al stop disparado); sin ellos,
  `None`. El cierre guarda `precio_medio_stop`.
- **CP-M06** prompt del escéptico: `funding_contra > 0` = el funding juega EN CONTRA del lado (lo paga).
- **CP-M15** `papel._funding_perdido`: al volver de un parón, funding de cada hora perdida (hasta 7 días) con su tasa de
  `fundingHistory` y el precio de apertura de la vela de 1 h; sin historia no se inventa (aviso en el log). `recuperado: true`.
- **CP-M16** `promocion.MODELO_SIMULACION` es `papel.MODELO` (una sola fuente), que sube a 4 por CP-M15.
- **CP-M17** `curva_valor.py` («sin efecto»): `registro/curva_valor.jsonl`, un punto por día UTC (valor al empezar el día)
  que nunca se recorta. Al crearse rellena desde la puesta a cero: `historial_saldo` si hay y, si no, saldo inicial +
  cierres del ledger (`ledger_realizado`, solo lo realizado). Cada punto dice `fuente` y `cuenta_desde`.
- **CP-M18** `instalar_vps.sh` y `actualizar_vps.sh` instalan `requirements-bloqueado.txt` y comparan `pip freeze` con él
  (`entorno_igual_al_bloqueado`): el instalador se detiene si no coincide; el actualizador solo avisa (no para el bot).
- **CP-M19** pruebas herméticas: `tests/__init__.py` corta la red (fuera de 127.0.0.1 lanza `RedProhibida`, que deriva de
  BaseException) y anota como error de la prueba un intento desde un hilo. Para construir un `Bot` en una prueba, llama a
  `tests.comunes.aislar_bot(b)` (tabla de ballenas, Binance/Bybit y funding histórico sin red).
- **CP-M23** `contexto_externo`: los lectores anotan en `.fallos` lo que falla (intervalos de funding, OI, series del
  cerebro), la fuente pasa a `degradado` con el motivo y hay aviso en el log (como mucho uno por hora si no cambia). Solo
  informa: el estado de la fuente no decide nada.
- **CP-M24** sin BOM ni CRLF en los `.py` (`carry/motor.py`, `carry/terreno.py`), `.editorconfig` y
  `tests/test_codificacion.py`.
- **CP-E13** `datos_mercado/` ya no se borra (`mercado._limpiar` eliminado; `mercado.dias_guardar` retirado). ~200 MB/mes.
  Ojo: `archivo.py` sigue borrando el libro de `datos_archivo/` de más de `archivo.dias_guardar_libro` (365) días; no
  está en el plan y no se ha tocado.
- Ninguna tarea cambia cuántas operaciones se abren: sin cambios en estrategias, vías, riesgo ni límites. Cambia la
  huella (esperado). 852 pruebas.

## Auditoría independiente: fase 2 (28/11/2026, rama `desarrollo/fase-2`, pedida por Roberto)

- **CP-M02** sombras (`aprendizaje.sim_sombra` / `avanzar_ohlc`): entrada al mid empeorado 0,05 % con comisión tomadora,
  deslizamiento en salidas a mercado, y avance con las velas de 1 h CERRADAS que el bot ya archiva
  (`bot._velas_1h_sombras`, sin peticiones nuevas). `muestreo`: `ohlc_1h` / `mixto` (sin velas, el precio de ahora).
  Comprobado con el script de la auditoría sobre 767 sombras: mismo resultado fila a fila.
- **CP-M03** `papel._stop_por_mecha` (MODELO 5): un stop también salta si una vela real de 1 min posterior a la orden
  llegó al disparo entre comprobaciones; se llena al disparo (o apertura si hubo hueco) − `DESL_STOP_MECHA` 0,05 %.
  Las órdenes guardan `visto_ms` (solo se piden velas nuevas).
- **CP-M04** stop dinámico como el laboratorio: `gestor.gestionar` solo lo mueve al CERRAR una vela del intervalo de la
  estrategia (`gestor.intervalo_op`), con el extremo favorable de las velas cerradas (`op.mejor_vela`,
  `gestor._velas_trailing`, una petición por operación y cierre). El paso a sin pérdidas sigue siendo inmediato.
- **CP-M12** velas de cada cierre en un hilo (`motor._leer_velas`, hilo `velas-<iv>`, `motor.bloqueo_ctx`): la gestión no
  espera 45–90 s. El lote se evalúa entero al terminar (la fuerza relativa compara todo el cierre). Config
  `motor.descarga_en_segundo_plano` (true; las pruebas lo desactivan en `tests/comunes.config`).
- **CP-M13 hecha de otra forma**: el simulado NO rechaza ni achica por margen (reduciría la operativa). `papel._anotar_margen`
  anota cada apertura que Hyperliquid rechazaría: nota en el fill, `margen_excedido` y `margen_excedido_n` en `papel.json`.
- **CP-M14** `senales.funding_contra` (media de 8 h hasta el cierre de la vela de la señal) en laboratorio y vivo
  (`motor.funding_contra_vivo`; sin historia, la tasa de ahora). En las 1 866 señales desde la puesta a cero, el filtro
  `funding_max_en_contra_pct` vetaba 166 y ahora 92 (26 nuevas, 100 menos).
- **CP-M22** `SimSalida`: objetivos solo por CRUCE (no por toque), como el simulado en vivo.
- **CP-A01** `validacion.exceso_mercado`: exceso por operación frente al universo del mismo lado y frente a «BTC > EMA200»,
  con IC; `veredicto(exceso=)` exige IC inferior > 0 para «supera». Solo en el laboratorio (en el simulado sigue
  «¿Bot o mercado?»).
- **CP-A02** `validacion.n_efectivo` (fechas distintas): el laboratorio no juzga con < 30. `preregistro.py` no se toca
  (su muestra está fijada de antemano).
- **CP-A04** `validacion.cartera_tendencia_btc` → `estrategia_elegida.json → lineas_base_cartera.btc_ema200` (informa).
- **CP-A03** `validacion.deflated_sharpe` (con el número REAL de pruebas, todas las variantes) y `validacion.pbo` (CSCV):
  «supera» exige DSR ≥ 0,95; el PBO informa.
- **CP-M20** `validacion.familia_idea_fina` (disparador × filtros × salida × intervalo) SOLO para el listón de la
  investigación (`efectivas(fina=True)`: 503 familias, t ≥ 3,97); el laboratorio sigue con 27 familias (t ≥ 3,02).
- **CP-M21** `promocion.requisitos_apta`: ≥ 30 fechas distintas (`acumulado.dias`), R en vivo dentro del IC del
  laboratorio y exceso de mercado del laboratorio ≥ 0.
- **Objetivo y analista por periodos** (pedido por Roberto el 28/11, fuera del plan): `veredicto.periodo(n)` /
  `periodo_de`: el periodo 1 es la prueba del 04/11–18/11; desde el 19/11, uno nuevo cada dos semanas, con los mismos
  criterios (laboratorio desde 8 días antes del inicio, nunca uno posterior al final; sin él, `sin_laboratorio`). El
  panel archiva solo el veredicto final de cada periodo en `registro/veredictos.jsonl` (`veredicto.archivar`, pestaña
  «Periodos») y el analista rehace su informe al empezar un periodo (`analista_ia.toca(periodo=)`).
- Ninguna tarea reduce las entradas del simulado. Cambia la huella (esperado). 892 pruebas.
- El panel es otro proceso: `/aplicarconfig` reinicia el bot, no el panel. Para cargar código del panel hay que
  reiniciarlo (o `INICIAR.bat`).
- Ojo: el feed (`registro/feed-*.jsonl`) borra sus archivados de más de `feed.dias_retencion` (14) días; es derivado del
  ledger (la verdad contable), no se ha tocado.

## Auditoría independiente: fase 3 (28/11/2026, rama `desarrollo/fase-3`, pedida por Roberto)

- **Semanas de lunes a domingo** (Roberto, 28/11): `veredicto.semana_de` / `periodo(n)`: semana 1 = lunes 02/11 (UTC) y
  periodos de dos semanas (02/11–15/11, 16/11–29/11, 30/11–13/12…). La prueba original (04/11–18/11) es el periodo 0.
  Cada periodo se juzga con SU laboratorio (`veredicto.elegir_lab`): como cada laboratorio sobrescribe
  `estrategia_elegida.json`, el panel guarda un resumen de cada uno en `registro/laboratorios_veredicto.jsonl`
  (`guardar_lab`); los anteriores se reconstruyeron una vez con `laboratorio_ejecuciones.jsonl` y los registros del
  laboratorio («reconstruido»). Pestaña Semanas: todas las semanas desde el 02/11 (`/api/objetivo → semanas`).
- **CP-A08** `gestor._funding_extremo`: cierra si el funding EN CONTRA pasa de `riesgo.salida_funding_extremo_pct_h`
  (0,05 %/h) durante `salida_funding_extremo_horas` (3) seguidas (el bot pasa `motor.funding_actual` al gestor).
- **CP-A07** `vigilancia.desviacion_laboratorio` + `bot._desviacion_laboratorio`: últimas 30 operaciones bajo el límite
  inferior del IC del laboratorio → incidente `estrategias / desviacion_lab:<clave>` y un aviso. Sin pausa ni reducción.
- **CP-A14** `conciliacion_pnl.py` («sin efecto») + `bot._conciliar_pnl`: cada hora una foto (`estado.pnl_fotos`); a
  24 h, cambio del valor de la cuenta frente a fills + funding + no realizado del ledger. Si no cuadra (máx(1 $, 0,5 %)),
  incidente `conciliacion / pnl_24h` y un aviso al día. `panel_datos.conciliacion_pnl`. Nunca bloquea.
- **CP-A15 hecha de otra forma**: `ballenas.parte_apertura` y `FlujoBallenas.aperturas` (lo que ABRE posición). La señal
  operada `ballenas_1h` no cambia (guarda `aperturas_usd` y el rasgo `flujo_aperturas`); una paralela
  `ballenas_aperturas_1h` (solo aperturas: cubrir un corto no da señal larga) va SIEMPRE en sombra.
- **Sin hacer, pendientes de Roberto** (cada una reduciría la operativa o apaga algo):
  - **CP-E04** quitar la memoria por vecinos de la decisión: en simulado no veta, solo reduce el tamaño (×0,5 sin casos
    parecidos, 0,5–1 con ellos). Quitarla hace las operaciones más grandes y caben menos bajo el 9 % de riesgo abierto.
  - **CP-E05** quitar la relajación tras 24 h sin operar (×0,5 y R mínimo −0,1): mismo efecto (tamaños mayores).
  - **CP-E12** `objetivo_diario_pct` 0 (el plan dice «decide el propietario»): mismo efecto.
  - **CP-E09** apagar `mercado.liquidaciones` (solo sombra, nunca opera): Roberto pidió no apagar estrategias.
- Cambia la huella (esperado). 909 pruebas.

## Auditoría independiente: revisión y fases 4 y 5 (29/11/2026, ramas `desarrollo/fase-4` y `desarrollo/fase-5`)

- **Revisión del código de las fases 1–3** (pedida por Roberto): (1) CP-M12 lanzaba dos hilos de descarga a la vez en los
  cierres de 00/04/08… UTC (1 h y 4 h): ahora `motor._una_descarga` los pone en fila; (2) el analista no rehacía el
  informe al cambiar las fechas del periodo con el mismo número: `analista_ia.clave_periodo` (campo `periodo_id`: el
  panel oculta cualquier campo cuyo nombre contenga «clave»).
- **CP-A09** `bot._vigilar_limite_direccion`: SOLO en real, cada hora `userRateLimit`; < 15 % de margen → incidente
  `ejecucion / limite_direccion` y aviso. En simulado ni se consulta.
- **CP-A16 / CP-E14**: con `PANEL_PASSWORD` en `.env`, el túnel pide contraseña (401) aunque `panel.tunel_sin_clave` siga
  en true (`panel.tunel_sin_clave_efectivo`). Quitar la opción de `config.json` y del código: cuando Roberto lo pida, tras
  poner la contraseña. Guía: `ACCIONES_ROBERTO.md`.
- **CP-A11** `herramientas\probar-avisos.bat` (aviso de prueba por Telegram). Claves y simulacro: Roberto.
- **CP-A12** `copia_seguridad.sh` ahora copia también `papel_*.json`, `carry_*.json`, `agresiva_*.json`,
  `preregistro_estado.json`, `calendario_macro.json`, `archivo_reinicios/` y `datos_lab_versiones/`; cifrado con rclone
  crypt si `.copia.env` tiene `R2_CIFRADO_CLAVE` (la crea `configurar_copias.sh` y se enseña una vez);
  `restaurar.sh --prueba` restaura en una carpeta temporal y comprueba, sin tocar el bot.
- **CP-A10** `despliegue/campana_testnet.py` (`--simulado` / `--testnet`): 10 escenarios con el Ejecutor y el Gestor del
  bot. Solo usa `HL_TESTNET_DIRECCION` y `HL_TESTNET_API_WALLET_KEY` y se niega a otra URL. Pasa los 10 en la cuenta
  simulada (prueba). En la testnet lo lanza Roberto.
- **CP-A13** `versiones_datos.py` («sin efecto»): cada laboratorio guarda sus datos exactos en
  `datos_lab_versiones/<run_id>.json.gz` (~80 MB por ejecución, ~4 GB al año; nunca se borran) y `laboratorio.py --desde-version <archivo>` repite
  con ellos (`laboratorio.completar_datos`). Fills de ballenas y contado del carry no quedan versionados.
- **CP-M08 / CP-M09** (solo real; preaprobados al encargar el plan): `piloto_real` 1 % / 3 % / 3 posiciones / 2× /
  46 $ / BTC, ETH, SOL y `riesgo.TECHOS_REAL` 1 % / 3 % / 2× / −3 % día / 3 posiciones. **Pendiente del arranque manual
  de Roberto con `INICIAR.bat`**: hasta entonces `/aplicarconfig` rechaza los cambios (el bot en marcha aún tiene el
  piloto anterior, que solo importa en real).
- **CP-A05** `preregistro.HIPOTESIS["ruptura_4h_regimen"]` (registrada el 29/11 00:00 UTC): ruptura 4 h con los
  parámetros del 22/11, solo a favor del régimen de BTC. Cada hipótesis guarda su fecha (`registro_ts`) y su corrección
  (`correccion`): las dos del 17/11 siguen con α/2 y sus huellas no cambian; la nueva, α/3.
- **CP-A06** `carry_realista → estudio_funding_hyperliquid` (solo funding de HL, fuera de muestra y holdout, con IC);
  **CP-V03** cerebro por régimen (`por_regimen` en cada variante); **CP-V04** `laboratorio.estudio_salidas` (mismas
  entradas: salida actual frente a solo tiempo + stop, fuera de muestra y emparejado). Todos solo informan y se ven en
  cada laboratorio (`estrategia_elegida.json`).
- **CP-V01, CP-V02 y CP-V05 hechos el 29/11** como estudios aparte (`audit/fase5/ESTUDIOS_FASE5.md`, script
  `audit/fase5/estudios_fase5.py`; datos del laboratorio del 29/11, solo fuera de muestra, holdout sin tocar). Solo informan:
  V02 la cartera de funding como se opera pierde (−0,036 R por pata, 158 semanas; cortos −0,12 R, t −2,2) y lo hace peor
  que el azar; V01 la cartera neutral de fuerza da +0,035 R (t 0,6), sin ventaja; V05 con todos los filtros +0,022 R (sin
  ventaja), el régimen de BTC acierta en ruptura (quita −0,17 R, t −2,2) y la volatilidad extrema quita rupturas que
  ganan (+0,45 R en 63, aproximación con velas de 4 h). Nada aplicado: decide Roberto.
- **Fase 3 aplicada el 29/11** (decisión de Roberto; ver la sección siguiente): CP-E04, CP-E05, CP-E12 y CP-E09.
- 929 pruebas.

## Decisiones de Roberto del 29/11/2026: fase 3 aplicada y carry dentro del bot (fusionado en `main`)

- **CP-E04** (`bot.procesar_candidatas`): la memoria por vecinos ya NO cambia el tamaño ni veta; sigue midiendo
  (`plan["aprendizaje"]`). Sin cerebro decidiendo, la memoria solo mide y la entrada sigue con factor 1.
- **CP-E05**: sin «relajación» tras horas sin operar (`estrategia.factor_capital` devuelve `relajar` False siempre;
  fuera `horas_sin_operar_para_relajar`, `factor_relajado` y `aprendizaje.r_minimo_relajado`).
- **CP-E12**: `gestion_capital.objetivo_diario_pct` 0 (sin freno por «objetivo diario conseguido»).
- **CP-E09**: `mercado.liquidaciones.activo` false («si va perdiendo y no aporta»: sombra +0,006 R en 141,
  laboratorio −0,039 R, auditoría OHLC −0,07 R).
- **Carry dentro del bot** («dedícale más trabajo e intégralo»): `carry.motor.HiloCarry` corre en un hilo del bot
  (`bot.iniciar_carry`, SOLO simulado, si `carry.activa` y `carry.en_bot`) con su cuenta ficticia propia
  (`papel_carry.json`); no usa `papel.py`, el riesgo ni los huecos de las estrategias. Toma `carry.lock`: si sigue un
  `python -m carry.motor` viejo, espera a que se cierre. Config en `config.json → carry` (`configuracion.DEFECTOS`,
  validada; `carry_config.json` solo si falta el bloque). Eventos `carry_apertura` / `carry_funding` / `carry_cierre` /
  `carry_alerta` en el ledger principal con origen simulado y SIN trade_id (`ledger.operaciones()` los ignora).
  Promoción propia (`promocion.huella_carry`, `estado_carry`, `REQUISITOS_CARRY`: 30 cierres, 20 días, 30 días de
  observación, neto > 0 con la MISMA huella): «paper» → «apta_revision»; nunca real (no hay código de órdenes para el
  carry; `Registro.aprobar("carry")` y `autorizada_real("carry")` lo rechazan). `carry` está en `CONFIG_SIN_EFECTO`:
  no cambia la huella de las estrategias. `panel_datos.carry` = resumen del hilo. `iniciar_windows.ps1` y los scripts
  de VPS ya no lanzan el proceso aparte (`bot-ballenas-carry.service` queda sin activar).
- Todo esto entra en vigor con el **arranque manual de Roberto (`INICIAR.bat`)**: `/aplicarconfig` sigue bloqueado por
  el cambio de `piloto_real` (CP-M08). 952 pruebas.
- **Arranque del 29/11 a las 16:51 (hora local)**: lo hizo Claude a petición expresa de Roberto («Arranca tú el
  INICIAR.bat, yo no puedo, no estoy en casa»). Pasos:
  - Ctrl+C a la consola del bot viejo, con apagado ordenado;
  - cierre del lanzador viejo (en marcha desde el 07/11) y del `-m carry.motor` suelto del 19/11, sin posiciones;
  - `INICIAR.bat` en una ventana nueva.

  Desde entonces están en vigor la fase 3, el carry dentro del bot y CP-M08/M09.
- **Réplica del piloto real** (`replica_piloto.py`, «sin efecto»; panel → Operaciones → Piloto real, `/api/piloto`;
  pedida por Roberto el 29/11): de las operaciones del simulado, mide qué habría abierto el piloto real, en 3 niveles:
  1. solo sus mercados (BTC, ETH, SOL);
  2. además, sus límites: posiciones, riesgo abierto y apalancamiento (si el stop es corto, la operación se reduce),
     freno del día y parada por pérdida máxima. El resultado se escala a `capital_max_usd`;
  3. además, solo las vías del real (cerebro aprobado o memoria) y las estrategias promovidas.

  Solo mide: ninguna ruta de decisión la usa (prueba en `tests/test_replica_piloto.py`). Al empezar, de 32 cerradas
  desde la puesta a cero solo 1 era de esos mercados, y el nivel 3 da 0, porque no hay estrategias promovidas.
  968 pruebas. Desde RA-03 (30/11) el nivel 2 dimensiona y frena como el real: ver la sección siguiente.

## Revisión del analista: arreglos del 30/11/2026 (rama `desarrollo/revision-analista`, pedidos por Roberto)

- Informe en `revision_analista/INFORME.md` (rama `revision/analista`, desde `34009ae`): ningún hallazgo crítico ni
  alto; RA-01 (barrera de red con proxy) y RA-02 (pruebas de las barreras del carry) ya venían hechos en esa rama.
  Un commit por ID, sin fusionar a `main`: Roberto revisa la rama.
- **RA-03** `replica_piloto.py`: el nivel 2 calcula el tamaño de cada operación con `riesgo.dimensionar` y
  `limites_efectivos` en modo real (tope de margen por operación 35 % × 2×, margen libre, escenarios severo y límite,
  orden mínima) sobre el valor del piloto en ese momento (como mucho `capital_max_usd`, igual que `bot.equity()`), pasa
  `riesgo.comprobar_agregados` y los frenos de `bloqueos_duros` (día, semana, caída máxima, operaciones por día, pausa
  tras racha) y, al llegar a `perdida_max_usd`, da por cerrado lo abierto en ese momento (resultado desconocido). Los
  frenos usan solo lo REALIZADO (no hay precios de cada instante): lo dicen la nota y la lista «Lo que esta réplica no
  reproduce» de la vista. El panel pasa `config.json` y lo que falta sale de `configuracion.DEFECTOS`. Con los datos
  del 30/11 la única operación (SOL) pasa de 1 % a 0,95 % de riesgo (+1,85 $ en vez de +1,93 $).
- **RA-09** `carry/motor.HiloCarry`: `_tomar` captura cualquier excepción (estado «fallo», reintenta en la siguiente
  vuelta) y `_correr` envuelve cada vuelta: el hilo no muere. `resumen()` lleva `vivo`; `/api/carry`
  (`panel.datos_carry`) añade `hilo` desde `panel_datos.carry` y la vista del carry avisa si está parado o con fallo.
- **RA-08** fuera los restos de CP-E05: `panel_datos.gestion.filtros_relajados`, `bot.horas_sin_operar`, el tercer
  valor de `estrategia.factor_capital` (ahora `(factor, motivos)`), el parámetro `relajado` de
  `aprendizaje.Memoria.valorar` y el ajuste «Explorar en simulado» del panel. `aprendizaje.explorar_en_simulado` y
  `aprendizaje.factor_exploracion` (CP-E04) siguen en `DEFECTOS` para no romper `config.json` antiguos, pero en
  `promocion.CONFIG_SIN_EFECTO`, que ahora admite `bloque.clave` (no entran en la huella).
- **RA-10** CP-M13 como se aprobó: `papel._ajustar_a_margen` redimensiona una apertura que no cabe en el margen libre
  (margen inicial + comisión) a lo que cabe, redondeado a `szDecimals`; el resto no queda en el libro. Si no cabe ni la
  orden mínima de 10 $, se RECHAZA como Hyperliquid (decisión de Roberto, 30/11/2026): IOC → error «Insufficient
  margin…» y orden `rejected`; límite en reposo que se llenaría → `marginCanceled`. Ni fill ni comisión; el bot lo
  trata como una entrada rechazada (sin posición ni stop). `margen_excedido_n` existe desde el arranque (antes `None`)
  y cada caso dice `accion` (redimensionada / rechazada). `papel.MODELO` 6. En la cuenta en marcha no había ningún
  caso desde CP-M13, así que hoy no cambia ninguna entrada.
- **RA-04** `audit/agresiva/ESTUDIO_2021_2026.md` y `redisenar.py`: «diseño 2021–2023, comprobación 2024–2026 con reglas
  inspiradas en todo el periodo»; no es validación fuera de muestra y los días de la v3 no cuentan para la v4.
- **RA-11** `PROMPT_ANALISTA.md`: 3 % de riesgo (lo que dice `config.json`).
- También: `tests/test_cartera_regimen.py` fallaba desde el 30/11 por una fecha fija (las patas se abrían con el reloj
  real y el rebalanceo usaba el lunes 16/11). Solo cambia la prueba.
- **Resueltos después** (02/12/2026, P13-F): RA-05 (`PROMPT_CODEX.md` archivado en `documentos_archivados/`), RA-07
  (`audit/manifiesto_estudios.py`), RA-12/H9 (vigilante de la agresiva). RA-06 ya lo cubría P08-T06
  (`cerrojo_real.confirmacion_valida`: confirmación local atada a la huella, que incluye `piloto_real`).
- Ninguno apaga estrategias o vías ni baja el riesgo. La única entrada que puede bloquearse en simulado es la que
  Hyperliquid también rechazaría por margen (RA-10, decidido por Roberto). Cambia la huella de código (bot,
  aprendizaje, estrategia, promocion, papel → MODELO 6): la evidencia para promoción empieza de nuevo (hoy no había
  nada promovible). Para aplicarlo, tras fusionar: `/aplicarconfig` (no toca `piloto_real`); el panel es otro proceso
  y hay que reiniciarlo aparte para ver RA-03 y RA-09. 1002 pruebas.

## Cuenta agresiva: reglas v5 (01/12/2026, decisión de Roberto)

- `retroceso_15m` (retroceso a la media) **apagada y archivada por no pasar el filtro**: en vivo 24 cierres, cortos
  −0,01 R (16) y largos −0,53 R (8), −40,52 $. Solo opera `ruptura_15m` en largo con stop ≥ 2 %.
- `agresiva.logica.CFG_DEFECTO["reglas_archivadas"]`: la regla se sigue detectando y cada señal se anota como
  `senal_descartada` («regla archivada…»), nunca se opera. `agresiva.cuenta.VERSION` 5 (`CAMBIOS_V5`, evento
  `cambio_reglas`). En la liga nace una versión nueva de la agresiva con muestra cero (la anterior se conserva).

## Cuenta agresiva: estudio 2021-2026 y reglas v4 (29/11/2026, pedido por Roberto)

- Informe: `audit/agresiva/ESTUDIO_2021_2026.md` (scripts en `audit/agresiva/estudio/`; velas en caché en
  `datos_backtest/estudio_agresiva/`). 241 165 señales de 15 min desde el 01/01/2021: antes de costes no hay ventaja
  (+0,01..+0,05 R) y los costes pesan más cuanto más corto es el stop; ningún grupo gana en ningún año. Días malos =
  violentos sin dirección (latigazos); días buenos = una noticia que mueve en un sentido (Musk/Yellen 22/02/2021, Kraken
  09/02/2023, Sichuan 21/06/2021…).
- Reglas v4 (`agresiva/logica.py`): `reglas` ruptura y retroceso (giro fuera), `excluir_regla_lado` largos de retroceso y
  cortos de ruptura, `stop_min_operar_pct` 2,0. Historia: −0,013 R (2021-23) y −0,028 R (2024-26) frente a −0,12 R;
  120 días: −192 $ (antes −1 080 $). Pierde menos, NO gana.

### Antes (v3, 29/11/2026)

- Análisis de los 66 cierres en vivo y de 120 días de historia rehecha (dos mitades): TODO pierde en la historia
  (−0,14 / −0,17 R por señal). Lo que pierde en las tres muestras: largos de `retroceso_15m` y señales con stop < 1,2 %.
  `agresiva/logica.py`: `excluir_regla_lado` y `stop_min_operar_pct` (1,2); la señal filtrada se anota como
  `senal_descartada` («patrón perdedor»). Reglas versión 3. Historia con filtros: −0,08 / −0,04 R y −688 $ en vez de
  −1 080 $: pierde menos, pero no es ganadora. Script del análisis en el scratchpad de la sesión (no en el repositorio).
- Primer laboratorio con los estudios de la fase 5 (29/11): con las mismas entradas, «solo tiempo + stop» rinde MÁS que la
  salida actual en ruptura_4h (+0,18 R, IC −0,23..−0,13 de la diferencia) y retroceso_4h (+0,07 R); el carry solo con
  funding de Hyperliquid da +12,7 %/año fuera de muestra y +6,9 %/año en el holdout, con IC > 0; el cerebro gana con
  volatilidad alta y pierde con volatilidad baja (las dos variantes). Nada de esto se ha aplicado: decide Roberto.

## Arquitectura (archivos clave)

| Archivo | Qué hace |
|---|---|
| `bot.py` | Bucle principal, procesar candidatas, comandos del panel, agenda, panel_datos |
| `motor.py` / `senales.py` / `estrategia.py` | Estrategias (proponen en cada cierre de vela 1 h / 4 h), gestión de capital |
| `cerebro.py` / `cerebro_vivo.py` / `mercado_unificado.py` | Modelo ridge, decisión en vivo, rasgos comunes lab/vivo |
| `riesgo.py` | Tamaño (incluye funding previsto), límites, suelo de emergencia, rebase de capital |
| `gestor.py` / `ejecucion.py` | Una operación por moneda, stops verificados, conciliación, órdenes huérfanas |
| `papel.py` | Cuenta simulada (`papel.json`), registra `ajustes_capital` |
| `curva_valor.py` | Curva de valor diaria completa (`registro/curva_valor.jsonl`), solo informa |
| `conciliacion_pnl.py` | PnL atribuido frente al valor de la cuenta en 24 h (CP-A14), solo avisa |
| `versiones_datos.py` | Datos exactos de cada laboratorio para repetirlo (CP-A13) |
| `laboratorio.py` / `validacion.py` / `historia_externa.py` | Walk-forward, holdout sellado, t por días, cartera, historia Binance/Bybit |
| `investigacion.py` | Ideas nuevas con el rigor del laboratorio |
| `contexto_externo.py` | Datos públicos de Binance/Bybit en vivo (solo velas cerradas) |
| `promocion.py` | Etapas y requisitos para real (huella de código y config) |
| `panel.py` / `panel.html` | Panel web local (127.0.0.1:8080): portada sencilla + modo experto |
| `despliegue/` | Scripts de VPS (Oracle Madrid), systemd, copias a R2 |

## Convenciones

- **Todo .py nuevo** debe clasificarse en `promocion.ARCHIVOS_CODIGO` (afecta a decisiones) o en los «sin efecto»;
  hay una prueba que lo exige. Claves de config sin efecto en decisiones → `promocion.CONFIG_SIN_EFECTO`.
- La huella de aprobación (v3) incluye la identidad del modelo del cerebro (`cerebro_vivo.identidad_modelo`) y
  `contexto_externo`: cambiar un coeficiente o una regla externa invalida cualquier aprobación. Si cambias la
  definición de un rasgo, sube `mercado_unificado.VERSION_RASGOS`. Detalle de la auditoría: `INFORME_AUDITORIA_V12.md`.
- Defaults de configuración en `configuracion.DEFECTOS` (se fusionan con `config.json`). Valida con
  `python bot.py --validar-config`.
- Las pruebas usan `tests/comunes.config()`, que desactiva la agenda y la exploración amplia: actívalas en la
  prueba que las necesite.
- Panel nuevo en `panel_web/` (módulos JS nativos, sin compilar ni Node; detalle en `PANEL_REDISENO.md`): construye el
  DOM con `dom.h()` (textContent, nunca innerHTML) y sin scripts/estilos en línea (CSP estricta). El clásico
  (`panel.html`, en `/clasico`): no uses `onclick` con datos; usa `data-accion`/`data-arg` y `ACCIONES_PERMITIDAS`.
- Dependencias fijadas en `requirements.txt` (y `requirements-bloqueado.txt` con el entorno completo).

## Cómo trabajar

- **Pruebas** (deben pasar todas antes de dar algo por terminado; hoy son 1859 (auditoría integral, fases 5 y 6, 13/12/2026); sin red, ver CP-M19):
  `.venv\Scripts\python -m unittest discover -s tests -t .`
- **Reiniciar el bot** para aplicar código o config: escribir `comandos_panel.json` con
  `[{"cmd": "/aplicarconfig", "id": "<algo>"}]` (o el panel). El bot sale con código 4 y el lanzador lo rearranca.
  Resultado en `comandos_resultado.json`. Arranque manual: `INICIAR.bat`.
- **Laboratorio / investigación a mano**: comandos `/laboratorio` y `/investigacion` (mismo archivo). El laboratorio
  tarda ~1,5 h (menos desde el 17/11: ya no simula estrategias de 1 h); su registro (`registro/laboratorio_semanal_*.log`) se escribe al terminar.
- **Registros**: `bot.log` (horas en UTC), `registro/ledger.jsonl` (verdad contable), `panel_datos.json`,
  `estrategia_elegida.json` (veredictos), `cerebro_modelo.json` (modelo vigente).
- No borres datos (`datos_backtest/` es caché de 534 MB y se regenera; `datos_mercado/` y `datos_archivo/` no).

- **Explicación de estrategias (19/11)**: `panel_web/assets/js/vistas/explicaciones.js` guarda qué hace / cómo funciona /
  qué persigue cada módulo; se ve en la ficha (tarjeta «Qué es») y como resumen en la lista. Al añadir un módulo nuevo, añade su texto allí.
- **Ceto, la ballena-robot (19/11)**: `panel_web/assets/js/ceto.js` (SVG + burbuja que escribe) da el veredicto en
  «Objetivo y analista» (pestañas Veredicto y Analista). Solo pronuncia lo que calculó el código; no decide nada.

## P13 — Liga de sombras con autopromoción solo a simulado (01/12/2026, rama `desarrollo/liga-sombras`)

- Decisión de Roberto (ADR-005/ADR-006 propuestas en el Brain, NO aprobadas aquí). Resumen técnico:
  `registro_desarrollo/RESUMEN_P13.md`. Manual vigente: `ESTADO_ACTUAL.md` y `CRITERIOS_DE_PROMOCION.md`.
- `liga.py` (registro, versiones, motor), `liga_metricas.py` (evaluador común), `liga_politica.py` (puertas
  versionadas, defaults en `configuracion.DEFECTOS["liga"]`), `carry/politica.py` (puerta por oportunidad).
- Estados nuevos en `estados_estrategia.py`; la liga SOLO se mueve por `TRANSICIONES_AUTOMATICAS` y
  `transicion_automatica` rechaza testnet/real aunque se añadan a la tabla. Niveles: 0,25 / 0,5 / 1 %, 2x.
- Cambiar código material (`liga.CODIGO_DIRECCIONAL`: desde P13-F, fragmentos por AST, no archivos enteros) o la
  config material crea versión nueva con muestra cero. Las pruebas desactivan la liga en `tests/comunes.config()`;
  actívala con `liga__activa=True`.
- `python tests/mutaciones.py` (en una COPIA): 30 de 30 detectadas (02/12/2026).

## P13-F: correcciones de la revisión de P13 y decisiones de Roberto (02/12/2026)

Revisión del analista: `revision_p13/INFORME_ANALISTA.md` (A-01..A-15, H1–H11). Todo lo de ese informe está hecho.
- **Decisiones de Roberto:**
  - `ruptura_4h` y `fuerza_4h` operan en **simulado** (`config.json → estados_estrategia`: `SIMULADO_VALIDACION`);
    `fuerza_4h` sale de `estados_estrategia.ARCHIVADAS` (`momentum_4h` sigue archivada). En real nada cambia sin
    promoción (y el cerrojo `cerrojo_real.INVESTIGACION` sigue).
  - Límites del piloto en simulado (`simulado.limites = "piloto"`, ya vigente: 1 % / 3 % / 3 posiciones / 2x).
  - `piloto_real.mercados` = BTC, ETH, SOL, HYPE, ZEC, TRUMP, NEAR, XMR, WLFI, XRP (las 10 de más volumen el 02/12,
    API pública). `simulado.solo_mercados_piloto: true`: en simulado solo se ABREN posiciones en esas 10; la señal se
    sigue en sombra en todo el universo. La agresiva no cambia (su universo por volumen).
  - Referencias: mercado para las direccionales (A-02) y regla base sin filtros para la agresiva (A-03); DSR con las
    27 familias del laboratorio (A-04); huella por estrategia (H7).
- **Liga** (`liga.py`): hora contrastada con la del mercado (`motor.reloj_mercado`, A-01); caducidad confirmada y
  renovable (`CADUCADA → SOMBRA`); incidencias sin estrategia bloquean (A-05); la discrepancia de la principal no
  bloquea agresiva ni carry (A-06); sin puerta = «sin puerta» (A-07); orden con R = 0 (A-08); recuperación de todos
  los eventos (A-09); `registros_completos` lee también `aprendizaje_archivo.jsonl` (A-11); fuera «congelada» (A-15).
  `PreciosArchivo` y `referencia_mercado_r` (velas de 1 h archivadas, sin red).
- **Agresiva:** piernas de REFERENCIA (`logica.detectar_referencia`/`nueva_referencia`, `cuenta.abrir/avanzar/
  caducar_referencias`): solo miden, con las velas de 15 min que ya descarga; evento `referencia_cerrada`.
  `despliegue/vigilar_agresiva.ps1` la relanza si cae (H9); el taller avisa si deja de escribir.
- **Carry:** sin aptas no hay comprable (A-14); aviso sin hora del exchange y `ultima_puerta` en `carry_estado.json` (H4).
- **Sombras «solo_liga»** (H6): las que antes de P13 no existían; el probador y el cerebro no las cuentan.
- **Herramientas:** `tests/mutaciones.py` sin bytecode (A-10: una mutación de igual longitud podía quedarse cargada
  desde `__pycache__`; si alguna vez se ejecutó en la carpeta viva, borrar allí `__pycache__`).
  `audit/manifiesto_estudios.py` (RA-07); la copia a R2 añade `aprendizaje_archivo.jsonl` y `liga_estado.json`.
- **Al desplegar:** cambia la huella de la liga (H7, una sola vez): todas las participantes empiezan una versión nueva
  con muestra cero. `piloto_real` cambia: el reinicio tiene que ser manual (`INICIAR.bat`), no `/aplicarconfig`.
  Pruebas nuevas: `tests/test_decisiones_20261202.py`, `tests/test_liga_p13f.py`, `tests/test_revision_p13.py`.

## Liga en el panel: peldaño frente a «¿opera?» (03/12/2026, a petición de Roberto)

- El peldaño de la liga (Sombra → Probatorio → …) es su EVIDENCIA; si una estrategia abre posiciones lo decide la
  configuración (`estados_estrategia.estado_efectivo`: `SIMULADO_VALIDACION` en `config.json` manda sobre el nivel de la
  liga). Ruptura y fuerza operan por decisión de Roberto aunque su peldaño sea Sombra.
- `panel.anotar_operativa` añade a cada fila de `/api/liga` `operativa` = {opera, situacion, estado, motivo}
  (opera_decision / opera_liga / apagada / archivada / observacion / sombra), con las reglas de
  `panel.estrategias_operativas`. La vista de la liga enseña «Qué opera hoy», la etiqueta en cada ficha y «¿Opera ahora?».
  Solo presentación (`panel.py` no entra en la huella). Pruebas: `tests/test_liga_operativa_panel.py`. 1353 pruebas.

## Noticias cripto (03/12/2026, pedido por Roberto)

- `noticias.py` («sin efecto», en `ARCHIVOS_SIN_EFECTO`; bloque `noticias` en `CONFIG_SIN_EFECTO`): titulares de RSS/Atom
  públicos y gratuitos (`noticias.FUENTES`, lista blanca https: 4 en español y 5 en inglés). Corre en el PROCESO DEL PANEL
  (`panel.bucle_noticias`, cada `noticias.intervalo_min`, 15 por defecto), nunca en el del bot; ningún módulo de decisión
  lo importa (prueba). Guarda `registro/noticias/archivo.jsonl` (cada noticia una vez, no se borra) y `estado.json`
  (últimas 300 y estado de cada fuente). Ya entra en la copia (`registro/**`).
- Seguridad: solo URL de la lista blanca, límite de 3 MB, XML con DOCTYPE/ENTITY en el prólogo rechazado, HTML quitado,
  enlaces solo http(s), User-Agent genérico. El panel lo pinta como texto y abre los enlaces con `noopener noreferrer`.
- Monedas por nombre inequívoco o ticker en MAYÚSCULAS («Trump» por nombre no cuenta; tickers ambiguos fuera). «Lo que
  hizo el precio» (`noticias.reaccion`): 1 h antes, 1 h y 4 h después, con las velas de 1 h archivadas; no prueba causa.
- Panel: `#/noticias` (menú lateral → «Mercado», y Más), `GET /api/noticias`, pestañas Últimas y Fuentes, filtros
  importantes (IA) / tus monedas / piloto / en español. Las URL de los RSS no se pudieron comprobar desde la nube: la
  pestaña Fuentes dice cuál falla en el PC. `noticias.fuentes_apagadas` apaga una por su id.
- **IA de noticias** (`noticias_ia.py`, «sin efecto»; Roberto, 03/12: «prefiero reactivar la IA»). ÚNICA excepción a
  P01-T06: `analista_ia.py` sigue archivado y `tests/test_sin_analista_ia.py` exige que ningún otro módulo hable con
  Groq. Dentro de `panel.bucle_noticias`, tras descargar: titular y resumen en español y veredicto (`sesgo` alcista /
  bajista / neutral / mixto, `importancia` alta / media / baja, `monedas`, `lectura`), validado campo a campo. A Groq
  solo va el texto público (id, fuente, idioma, titular y 450 caracteres del resumen); las monedas «tuyas» solo ordenan
  la cola en local. Clave `GROQ_API_KEY` leída de `.env` en cada consulta, nunca guardada. Config `noticias.ia`
  (04/12/2026, Roberto: «30 al día son muy pocos»): topes por día UTC y POR MODELO, `max_consultas_dia` 300 y
  `max_unidades_dia` 180 000 (tokens de Groq; un fallo cuenta), `noticias_por_consulta` 8 (máx. 8 desde el análisis
  v2), `consultas_por_pasada` 2
  (65 s entre consultas), `horas_max` 24 y `modelos_reserva` [`openai/gpt-oss-20b`]: si el principal agota su cupo o
  Groq responde 429 por límite DIARIO, sigue con el de reserva (sin esperar ni guardar el mensaje de Groq). Unas
  ~250-300 noticias al día por modelo con el análisis v2. Límites del plan gratuito (fuentes de terceros, sin comprobar en la consola):
  gpt-oss-120b 30/min, 1 000/día, 8 000 tokens/min y 200 000 tokens/día. Tras otro error espera 30 min. Guarda `registro/noticias/ia.jsonl` e `ia_estado.json` (en el panel, `ia_estado`
  usa `configurada`, no «clave»: el filtro de secretos ocultaría el campo). Sin probar contra Groq desde la nube.
- **Análisis v2 «analista sénior»** (05/12/2026, Roberto: «el veredicto no determina nada»): además de lo anterior,
  `impacto` {magnitud, plazo}, `descontado`, `analisis` (cómo puede afectar al precio), `postura` compra / venta /
  esperar para 1-3 días con `postura_moneda`, `confianza` y `postura_porque`, `claves` (≤ 4 datos), `riesgo` y
  `vigilar` (`VERSION_ANALISIS` 2). Recibe contexto PÚBLICO de mercado (`contexto_mercado`: precio, variación 24 h /
  7 d / 30 d y posición en el rango de 30 días de BTC y de las monedas nombradas, con las velas de 1 h archivadas,
  `liga.PreciosArchivo` que le pasa `panel.bucle_noticias`). Cada compra o venta guarda `precio_ref` y va a
  `ia_estado.json → posturas` (≤ 4 000); `noticias_ia.marcador` las juzga a 24 h y 72 h (acierto de dirección,
  movimiento medio a favor, solo confianza alta) frente a «decir siempre compra»; panel → Noticias → Marcador
  (`/api/noticias → marcador_ia`), «no concluyente» con < 30 casos. Filtro «Compra o venta (IA)». Es una opinión:
  ningún módulo de decisión lee `ia_estado.json` ni `registro/noticias` (prueba).
- Móvil: el cuarto botón de la barra inferior se llama «Más» (antes «Salud», 04/12/2026); abre `#/mas`.
- También: `.chip.aviso` ya no hereda el relleno del bloque `.aviso` (las fichas ámbar salían deformadas). Hilo en `supervisor.HILOS`. 22 pruebas
  (`tests/test_noticias.py`, 28 con la IA).

## «[WinError 5] Acceso denegado» al guardar aprendizaje.json (05/12/2026)

- El panel avisó «error en el ciclo: [WinError 5] Acceso denegado: '…aprendizaje.json.tmp' -> '…aprendizaje.json'».
  En Windows `os.replace` falla si otro proceso tiene el destino abierto; el panel lo leía con `json.load(fh)`, que deja
  el archivo abierto mientras interpreta varios MB, y `compat.reemplazar` solo esperaba 2 s (20 × 0,1 s).
- Arreglo SIN tocar archivos de la huella: `compat.reemplazar` espera cada vez más (0,05 → 0,5 s, ~10 s en total) y
  `compat.leer_json` lee los bytes y cierra antes de interpretar. Lo usan `panel.leer_json`, `revisiones.py` e
  `investigacion.py`. Si aún fallara, ese ciclo se pierde como antes y el siguiente vuelve a guardar (la memoria está
  en RAM). Pruebas: `tests/test_compat_reemplazar.py`.

## Centro de inteligencia de mercado (05/12/2026, pedido por Roberto; MODO OBSERVACIÓN)

- Informe completo (fuentes elegidas y descartadas con motivo, costes, limitaciones, despliegue y marcha atrás):
  `inteligencia_mercado/INFORME.md`. `inteligencia.py` («sin efecto», en `ARCHIVOS_SIN_EFECTO`) corre en el PROCESO
  DEL PANEL (`panel.pasada_noticias`, cada ≥ 5 min) y escribe solo en `registro/noticias/`. Ningún módulo de decisión
  lo importa ni lee sus archivos (prueba `tests/test_inteligencia.py → SinEfecto`). Las «propuestas» y los choques con
  posiciones son texto: nunca abren, cierran ni bloquean nada. Usarlo para operar exige backtest, simulado, fuera de
  muestra, comparación con el bot sin noticias y aprobación expresa de Roberto.
- `noticias.FUENTES`:
  - nivel N1 oficial o primaria / N2 medio / N3 temprana (una N3 sola nunca confirma), `tipo`, `cada_min` y
    `max_dias`;
  - nuevas Fed (comunicados y discursos), BCE, BLS, CISA, NIST, versiones de Bitcoin Core y geth, blog de la
    Ethereum Foundation, Google Security y Bitcoin Optech;
  - redirecciones solo a hosts de la lista blanca, con https y como mucho 3;
  - `sospechosa` = el texto parece dar órdenes a una IA.
- **Pasada sin IA** (`inteligencia.procesar`), por orden:
  - clasificación por reglas en 8 categorías, con tipo de hecho (amenaza teórica… ataque confirmado; intención…
    operación confirmada; movimiento on-chain sin identificar; una transferencia a un exchange NO es una venta);
  - agrupación en acontecimientos (tokens + `SINONIMOS`, entidad, la misma cifra en $ entre idiomas);
  - anomalías de los datos del bot (`datos_mercado/ctx_*`, `flujo_*`);
  - depeg de stablecoins (DefiLlama, público);
  - calendario FOMC/IPC;
  - 7 puntuaciones con criterio escrito (`CRITERIOS`);
  - estados con historial (resuelto a 72 h, archivado a 14 días);
  - alertas (una por acontecimiento, enfriamiento, tope por hora con resumen; Telegram apagado por defecto);
  - contexto en sombra;
  - predicciones congeladas.
- **IA:** la lectura rápida por noticia (`noticias_ia.analizar`) solo para relevancia ≥ `umbral_ia` y sin ruido ni
  texto sospechoso.
  - El **análisis profundo** (`noticias_ia.informar`, 14 apartados, cinco perspectivas, sin porcentajes) solo para
    impacto o sistémico ≥ `umbral_informe`, o ante un cambio material.
  - Las fuentes se citan como F1..Fn; los enlaces los pone el código.
  - Las versiones se añaden y ninguna se sobrescribe (`informes.jsonl`).
  - Comparte los topes diarios por modelo con la lectura rápida y además tiene `max_informes_dia` (40).
- **Evaluación** (`inteligencia.evaluar`, cada 30 min, en `evaluacion.json`):
  - usa solo precios POSTERIORES al análisis, a 5 min-30 días, comparando con «siempre alcista» y ajustando por BTC;
  - mide falsos positivos y negativos, latencia y coste;
  - no calcula Brier (no hay probabilidades);
  - con < 30 casos, «no concluyente».
- **Panel:** `GET /api/inteligencia`; la vista Noticias pasa a «Noticias e inteligencia» (`vistas/inteligencia.js`),
  con pestañas Resumen · Acontecimientos · Titulares · Calendario · Alertas · Evaluación · Fuentes. Se aplica
  reiniciando el PANEL (no basta `/aplicarconfig`). Se apaga con `noticias.inteligencia.activa: false`.
- Las fuentes nuevas no se pudieron descargar desde la nube (sin red): las URL se comprobaron con búsquedas. La
  pestaña Fuentes dice en el PC cuál falla.
- Las reglas y umbrales son de criterio y no están calibrados.

## The Mathematical Indicator en la agresiva (09/12/2026, pedido por Roberto; SOLO PAPER)

- Réplica en Python de https://github.com/roan-maverick/tradingview-mathematical-indicator (commit `8a53719`, MIT, el
  `.pine` es la fuente de verdad), estrategia de 15 min aparte dentro del proceso de la agresiva. Informe:
  `audit/agresiva/tmi/INFORME.md`; matriz línea del Pine → función → prueba: `audit/agresiva/tmi/PARIDAD.md`.
  **La paridad con TradingView NO está demostrada**: `python -m agresiva.tmi.paridad --csv <export de TradingView>`
  la mide (falta exportar los datos).
- Paquete `agresiva/tmi/`:
  - `preset.py`: preset ORIGINAL literal, no se cambia;
  - `pine.py`: primitivas de Pine;
  - `indicador.py`: capa A, el indicador vela a vela con R teórica y paquetes PACKET_SCHEMA;
  - `ejecucion.py`: capa B, cuenta `CuentaTMI` con velas de 1 min, sin llenados retroactivos, costes y límites de la
    agresiva, riesgo 0,5 %, ≤ 10×; una orden que el indicador cancela tras llenarse se cierra a mercado
    (`ejecutada_divergente`);
  - `vivo.py`: `MotorTMI`, que siembra D/W/4 h/1 h y repasa 15 min sin operar; diario idempotente;
  - `analista.py`: DETERMINISTA, sin LLM por la regla de `analista_ia`; sin veto; las divergencias van a
    `registro/tmi_analista.jsonl`;
  - `historia.py`: backtests A, B y C;
  - `paridad.py`.
- Lo llama `agresiva.motor` al final de cada pasada (dentro de try: un fallo no para la agresiva). Archivos:
  `papel_tmi.json`, `tmi_estado.json`, `registro/tmi.jsonl`, `registro/tmi_analista.jsonl` y `tmi_historia.json`.
  Panel: `#/agresiva` → pestaña «Mathematical Indicator» (`vistas/agresiva_tmi.js`, `panel.datos_tmi`).
  Apagar: `agresiva_config.json → {"tmi": {"activo": false}}`. No toca el bot, la cuenta principal ni la huella.
- Backtest (preset ORIGINAL, 190 monedas de Binance, 01/03/2023–05/12/2026, sin optimizar):
  - A: 1 546 operaciones, −0,13 R (t −5,1);
  - B: −0,49 R, −420 $ y 2 quiebras;
  - C, junto a la agresiva vigente: correlación diaria −0,13.

  No es rentable. 63 pruebas en `tests/test_tmi.py`.

## Auditoría integral de diciembre: fases 0 y 1 (12/12/2026, rama `claude/awesome-heisenberg-0gfa2a`)

Pedida por Roberto: que el bot vuelva a operar y corregir los defectos de la auditoría
(`auditoria_integral_2026-12/`, rama `claude/audit-algo-trading-bot-nua1pw`). Progreso, cifras y decisiones en
`registro_desarrollo/CORRECCIONES_AUDITORIA.md`. Fusionada en `main` el 13/12/2026 a petición de Roberto (avance directo, 1859 pruebas OK); falta desplegarla en el PC.

- **Por qué no operaba** (diagnóstico en vivo del 12/12): última entrada el 03/12; 621 propuestas en 7 días, todas
  descartadas. De `ruptura_4h` (la única de 4 h activa con señales), 19: stops del 13–25 % frente a `sl_max` 12 %,
  régimen de BTC o fuera del piloto. `fuerza_4h`, sin señales.
- **Decisiones de Roberto (12/12), paso 0.3:** `riesgo.sl_max_pct` 25 % para todos (desaconsejado por A1-Q-022),
  `fuerza_4h` en `filtros_entrada.regimen_btc.excluir_estrategias`, `simulado.fuera_del_piloto: "marcado"` (fuera de
  los 10 mercados se abre en simulado con `fuera_piloto` en plan/op/ledger, sin evidencia de promoción). `fuerza_4h`
  también en sombra en todo el universo (F2-04).
- **F0-01** el laboratorio volvía a fallar desde el 30/11 (`Memoria.valorar` retirado): fuera `con_aprendizaje`; los
  bloques informativos fallan sin tumbarlo (`laboratorio.informativo`); la agenda repite al día siguiente un laboratorio
  con error. **El modelo del cerebro caduca el 13/12 a las 08:53 UTC**: hay que fusionar antes del laboratorio del
  domingo.
- **F0-02 + F0-04** panel: fallos de contraseña contados por origen (local / túnel / red local); Host validado
  (`panel.hosts_permitidos`). `PANEL_PASSWORD` sigue en manos de Roberto (F0-03).
- **F1-01** salidas en «cerrando» se reintentan cada ciclo (`ordenes.cierre_intentos_max` 5, luego cada 600 s, con
  incidente `ejecucion/salida_atascada:<moneda>`).
- **F1-02** parada experimental: el motivo «error» solo en real; visible en `panel_datos.parada` y `bot.bloqueos`;
  `/revisarparada` en `COMANDOS_TALLER`; alertas siempre al log, panel y feed.
- **F1-03** persistencia tras un corte: adopta stops/ampliaciones propios por cloid, cierre sin duplicar, línea cortada
  del ledger reparada, rotación aplazada si Windows la bloquea, copias `.bak` del estado y de `papel.json`.
- **F1-04** Taller: carry, TMI, noticias, inteligencia y liga vigilados; «desconocido» sin dato.
- **F1-05** `panel.por_que_no_opera` (portada y Descartes). **F1-06** `ledger.resumen_cuenta`: una sola cifra.
- **F5-01** tira de la cabecera, UTC en todo el frontal (`formato.js → ZONA`), coma decimal (`compat.num_es`,
  `numeros_es.js`), `ANTIGUEDAD_MAX_DATOS` 600 s, embudo en Estrategias, `panel.limites_vigentes`.
- **F1-07** `ledger.via_decision`: «configuracion» / «liga» / «promocion» cuando la decisión trae `estado_estrategia`;
  `op["cerebro_habria"]` (`ledger.opinion_cerebro`); `bot.py` ya no marca `explorando`; `--validar-config` avisa de las
  claves sin efecto; textos obsoletos corregidos (A3-U-010).
- **F1-08** `config_panel.restaurar` solo restaura la lista blanca; lo demás va en `no_restauradas` (respuesta y
  `registro/cambios_config.jsonl`); los errores de validación ya no salen troceados (`ErrorConfig.errores`).
- Ninguna tarea reduce las entradas del simulado. Cambia la huella (laboratorio, motor, bot, gestor, ledger, papel,
  parada_experimental, config). Al desplegar: `/aplicarconfig` (no toca `piloto_real`) y reiniciar el panel. 1613 pruebas.

## Auditoría integral de diciembre: fases 2 y 3 (12/12/2026, misma rama)

Detalle, cifras de antes y después y pruebas de cada tarea en `registro_desarrollo/CORRECCIONES_AUDITORIA.md`. Ninguna
tarea reduce las entradas del simulado. Cambia la huella (laboratorio, validacion, promocion, estrategia, senales, motor,
bot, liga, cerebro, cerebro_vivo, mercado_unificado, papel, preregistro, seleccion, manifiesto_datos, configuracion).

- **F2-03** una utilidad estadística: `validacion.ic_por_bloques` / `bootstrap_dias` (IC por días; «concluyente» con
  ≥ 30 días) y `dsr_por_dias` con las 27 familias en laboratorio y liga (`liga_politica` v2, mismos umbrales). El
  estudio de régimen da IC por días; el filtro de régimen queda «de criterio» hasta repetirlo en el PC.
- **F2-01** `laboratorio.FiltroProduccion` + `poblacion_produccion`: la población que se opera (filtros, piloto, cartera
  de 3 huecos); `promocion.requisitos_apta` la exige. **F2-02** `SimSalida.paso_fino`: las velas de 4 h se recorren con
  las de 1 h (`VELAS_FINAS`, `finas_de`); `estudio_salidas.sensibilidad_intrabar`.
- **F2-04** `fuerza_4h` opera la fase 0; las fases 14…70 solo en sombra (`fuerza_fase<N>_4h`) y en `estudio_fases`;
  `estudio_salidas.breakeven_en_tp1` mide el sin pérdidas de ruptura (decide Roberto). **F2-05** carry: el laboratorio
  juzga la regla operada (`carry_regla_operada`, rentabilidad por día de calendario); la del 20 %/año, solo prerregistro.
- **F2-06** agresiva v6 (`apal_con_stop`: la liquidación nunca antes que el stop), controles `CTR-`/`AZA-`
  (`control_cerrado`), `sesgo_disparo`, `por_version`, `agresiva.historia --universo hl` y `--sin-techo-stop` (cifras
  en el PC); TMI: divergencia medida (0 % en 43 operaciones), caída por etapa, R:R.
- **F3-01** cerebro: rasgos v2 (`VERSION_RASGOS` 2, sin `dif_funding8h` ni indicadores de «falta»), modelo final sin el
  holdout, `por_estrategia` con IC y `juicio` (vigente / archivado / no_evaluable). El modelo vigente deja de cargarse
  hasta el laboratorio; archivado nunca decide en real. **F3-02** IA de noticias: riesgo heurístico, «crítico»
  verificado, cotejo de tickers y cifras, `json_schema` estricto (sin probar contra Groq), cupo por franjas, «opinión de
  la IA (sin evidencia)» con su acierto.
- **F2-07** `replica_piloto.SALTO_FIJO_PCT` (20 %, solo mide; llevarlo al bot lo decide Roberto); `bot._heredadas`: el
  descarte por «máximo de posiciones» dice qué heredadas ocupan el hueco (`huecos_heredados`).
- **F2-08** `papel` MODELO 7: funding de la hora que termina con la tasa pagada (`fundingHistory`; espera 10 min y si no,
  «estimada») y velas de 1 min paginadas (o `tramo_incompleto` en `huecos_recuperados`). `paridad_lab.py` («sin
  efecto»): paridad por causa normalizada con la salida guardada de cada operación y equivalencia Hyperliquid ↔ externo
  por moneda en cada laboratorio (bloques `paridad` y `equivalencia_mercados`). Sin deslizamiento de stops en el lab.
- **F2-09** fe de erratas del prerregistro de ruptura (`preregistro.FE_DE_ERRATAS`, `salida_real`; su ID no cambia),
  foto diaria del ranking de ballenas (`datos_archivo/ranking_ballenas/`) y veredicto de ballenas «sesgado», manifiesto
  sin avisos falsos (`_meses_completos`), fichas `cartera_funding` y `estudio_b_factor_funding_hl`, investigación sin
  marcar el holdout ni borrar ideas cuando no examina nada, `estudio_tramos_stop` (R por tramo de stop y lo que descarta
  `sl_max`); `laboratorio.SL_MAX_PCT` sale de `DEFECTOS`.
- Al desplegar: además de lo de la fase 1, VERSION_RASGOS 2 exige el modelo nuevo del laboratorio. 1739 pruebas.
- **F3-03** noticias: DOCTYPE/ENTITY rechazados en cualquier sitio del XML; `id_noticia` con la query sin seguimiento;
  stellar/avalanche/pepe/sui solo con contexto cripto pegado y NEAR gritado con `$`; `FUENTES_RETIRADAS`
  (cointelegraph_es, bitcoinmagazine, google_seguridad); `noticias.equilibrar` (ninguna fuente > 40 %); Taller avisa a
  las 24 h de fallo; `sospechosa` normalizada y ampliada, texto externo entre `<dato_externo>`, sin «crítico» ni alertas
  solo con textos sospechosos; `contexto_externo` quita `no_coincide` al cuadrar; la prueba de Groq recorre todo el
  repo; `inteligencia.cobertura_calendario` avisa si faltan fechas (las de 2027 las copia Roberto). 1760 pruebas.

## Auditoría integral de diciembre: fase 4 (12/12/2026, misma rama)

Detalle en `registro_desarrollo/CORRECCIONES_AUDITORIA.md`. Ninguna tarea reduce las entradas del simulado.
- **F4-01** despliegue: investigación y laboratorio comprueban su ficha de agenda; cloudflared desde el repositorio
  firmado; unidades systemd endurecidas (8,5 → 3,2 en `systemd-analyze security`); `actualizar_vps.sh` por proveedor y
  con las `.path`; copia que no sincroniza si el ledger encoge y foto semanal (`restaurar.sh --semana`); Windows instala
  `requirements-bloqueado.txt`. La regla de bloqueo del cubo de R2 la pone Roberto.
- **F4-02** `gestor`: la entrada límite queda en `entrada_pendiente` y `conciliar()` la resuelve en ciclos siguientes
  (`_avanzar_entradas_pendientes` → `_terminar_entrada`); cuenta con el riesgo, tamaño y stop del plan
  (`riesgo.riesgo_salto`, `bot._resumen_riesgo`); aviso «ABIERTA» por `gestor.al_abrir`. `ordenes.entrada_sin_bloqueo`
  false vuelve a la espera dentro del ciclo. Panel: timeout 30 s y ≤ 64 conexiones (`panel.ServidorPanel`). Secretos:
  `gsk_` y `usuario:clave@`. Carry: `HiloCarry.detener` al apagar, funding con el precio de su hora, comisión de igualar.
  Liga: `eventos_aplicados` ≤ 2 000 con marca de agua.
- **F4-03** `bot.crear_exchange` con timeout; `Ejecutor.funding` paginado (la cuenta simulada da ≤ 500 por respuesta);
  Telegram: `ErrorTelegram`, `Telegram.estado()` («degradado» si rechaza), 429 con `retry_after`; la huella incluye
  `requirements-bloqueado.txt` normalizado (`promocion.ARCHIVOS_DEPENDENCIAS`; las pruebas que copian el código a una
  carpeta deben copiarlo también).
- **F4-04** pruebas de informe, comprobar, datos, investigación, backtest del TMI, estudios y `tests/test_modulos_main.py`
  (importa todos los módulos y ejecuta los `main()` en una copia). Cobertura 82 %, ninguno bajo el 50 %; mutaciones
  32 de 32.
- Cambia la huella (gestor, riesgo, bot, liga, ejecucion, papel, promocion, configuracion y dependencias). 1838 pruebas.

## Auditoría integral de diciembre: fases 5 y 6 (13/12/2026, misma rama)

Detalle en `registro_desarrollo/CORRECCIONES_AUDITORIA.md`; cobertura de los 104 hallazgos en
`registro_desarrollo/COBERTURA_HALLAZGOS.md` (103 hechos; A2-S-002, la contraseña del panel, es de Roberto).
- **F5-02** accesibilidad del panel (solo el frontal, sin efecto en la huella):
  - botón de peligro con texto oscuro (7,18:1; claro 5,56:1, `--peligro-texto`); ⓘ de 24×24;
  - «Robustez por meses» escribe su R y la intensidad es una barra (`--k`), sin opacidad;
  - `.resumen.obsoleto` y las estrategias apagadas sin opacidad;
  - la pausa de la cinta se recuerda (`localStorage` «panel.cinta»);
  - `dom.reemplazar` conserva los `<details>` abiertos o plegados al repintar (clave `data-clave` o el resumen sin
    cifras), salvo al cambiar de vista;
  - a 390 px (recorrido de `auditor3/scripts/3B_recorrido.js`, perfil iPhone 13): chips que se parten en tarjetas, tablas
    y tiras, y «sin datos» de las columnas vacías en vertical (`.col-zona { overflow-x: clip }`).

  Ojo: un viewport de 390 px sin el perfil del iPhone NO detecta el desbordamiento, porque en el emulador móvil el
  viewport de diseño se ensancha para encajar el contenido.
- **F6-02** `preregistro.BORRADORES["ruptura_4h_produccion"]`: preparado y **SIN registrar** (lo registra Roberto;
  `registro_desarrollo/PRERREGISTRO_F6-02.md`). Para registrarlo se copia `definicion_para_registrar(clave, fecha)` a
  `HIPOTESIS`. El laboratorio juzga las hipótesis registradas con `poblacion: "produccion"` (filtros, mercados y cartera
  del piloto desde la fecha de registro) y `criterio: "ic_dias_costes_x2"`. Las tres registradas no cambian.
- F6-01 (revisión independiente) y F6-03 (testnet) las hacen otros. Cambia la huella (preregistro, laboratorio).
  1859 pruebas.

## Pendientes

- Arbitraje de funding: Roberto decidió (19/11) seguir solo dentro de Hyperliquid (el carry). Nada con Binance.

0. **Panel por túnel sin contraseña (temporal)**: `panel.tunel_sin_clave: true` en `config.json` (solo lectura).
   Cuando Roberto ponga `PANEL_PASSWORD` en `.env`, quitar esa opción.
1. **Telegram**: falta que Roberto ponga `TELEGRAM_TOKEN` y `TELEGRAM_CHAT_ID` en `.env` (él mismo; no los pidas).
2. **Migración a VPS** (Hetzner desde el 21/11; guía `despliegue/GUIA_HETZNER.md`): scripts en `despliegue/` (`instalar_vps.sh`, servicios con
   `.path` para laboratorio/investigación, zona horaria Europe/Madrid). Falta crear la máquina.
3. ~~Carry de funding con dos patas~~ hecho en simulado (19/11). Falta que acumule cierres (hoy el funding no llega a
   20 %/año) y, mucho más adelante, decidir si pasa por `promocion.py`. **Plan detallado por fases en `PLAN_CARRY.md`** (fases 0–2 en archivos nuevos sin
   conectar, compatibles con la congelación hasta el 18/11; la integración, después y con aprobación de Roberto).
4. **Cerebro de 1 h**: ya no se regenera (laboratorio solo con 4 h desde el 17/11). Para recuperarlo, añadir "1h" a
   `laboratorio.intervalos_estrategias`.
5. Calibrar la simulación de ejecución con datos reales (pendiente de operar en real con poco capital).
6. Ir revisando el probador en vivo: con < 30 operaciones cerradas por grupo, nada es concluyente.
