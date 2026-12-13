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
| F0-01 | A1-Q-001, A3-I-001 | hecha | 8201e55 | cambia (laboratorio.py, motor.py, bot.py, laboratorio_semanal.py) |
| 0.3 | A1-Q-022 (decisión), A1-Q-003 (parte), A3-U-003 (parte) | hecha | d0f16bb | cambia (config: riesgo, filtros_entrada; bot.py, ledger.py, gestor.py) |

| F0-02 + F0-04 | A2-S-004, A3-U-017, A2-S-001 | hecha (un solo commit: tocan las mismas líneas de `panel.py`) | 8c4ba31 | no (panel.py y panel.hosts_permitidos son «sin efecto») |
| F1-01 | A2-E-001, A3-U-023 | hecha | 68737fb | cambia (gestor.py, bot.py, config `ordenes`) |
| F1-02 | A2-E-008, A2-E-014, A3-U-025, A2-S-007 | hecha | 33db0b0 | cambia (bot.py, parada_experimental.py; panel.py, taller.py y alertas.py son «sin efecto») |
| F1-03 | A2-E-002, A2-E-003, A2-E-004, A2-E-005, A2-E-006, A2-E-007, A1-Q-021 | hecha | cbbe47d | cambia (gestor.py, ledger.py, bot.py, papel.py) |
| F1-04 | A3-U-005, A3-U-006, A3-U-015 | hecha | 9204cb9 | no (taller.py, veredicto.py y el panel son «sin efecto») |
| F1-05 | A3-U-003, A3-U-022 (G05 con A1-Q-022) | hecha | 10da4d4 | no (panel.py y el frontal son «sin efecto») |
| F1-06 | A3-U-001, A1-Q-007, A3-U-008, A3-U-019, A3-U-007 | hecha | c863c3b | cambia (ledger.py: precio y deslizamiento de entrada sin la ampliación) |
| F5-01 | A3-U-009, A3-U-004, A3-U-014, A3-U-021 | hecha | 40aab67 | no (panel.py, compat.py, taller.py, veredicto.py y el frontal son «sin efecto») |
| F1-07 | A3-U-002, A1-Q-012, A3-U-010 (y A3-I-011) | hecha | 6059e0d | cambia (ledger.py: vías nuevas; bot.py: opinión del cerebro y sin marca «explorando»; replica_piloto.py es «sin efecto») |
| F1-08 | A2-S-003, A2-S-008 | hecha | 8246e79 | no (config_panel.py, panel.py y el frontal son «sin efecto») |
| F2-03 | A1-Q-011, A1-Q-014, A1-Q-016, A3-I-004 (parte estadística) | hecha (el estudio de régimen hay que repetirlo en el PC) | 4846cd8 | cambia (validacion, laboratorio, liga, liga_metricas, liga_politica v2) |
| F3-02 | A3-I-004 (presentación), A3-U-013, A3-I-005, A3-I-016, A3-I-017 | hecha (sin probar contra Groq desde la nube) | c45c9be | cambia solo por `configuracion.py` (default y validación de `noticias.ia.franjas`); noticias_ia, inteligencia y el frontal son «sin efecto» |
| F2-01 | A1-Q-002 (y deja medible A1-Q-006) | hecha (la cifra frente a 1A_backtest.py no se pudo comparar en la nube: faltan sus datos) | 06461a8 | cambia (laboratorio.py, validacion.py, promocion.py) |
| F2-02 | A1-Q-005 (la parte del breakeven de ruptura queda para Roberto) | hecha | 1e42f93 | cambia (estrategia.py, laboratorio.py) |
| F2-04 | A1-Q-004 (A1-Q-003 ya en 0.3) y el resto de A1-Q-005 (estudio del sin pérdidas de ruptura) | hecha | a2caa01 | cambia (senales.py, motor.py, laboratorio.py, bot.py, liga.py, configuracion.py; `fuerza_escalonada` es config «sin efecto») |
| F2-05 | A1-Q-010, A3-U-024 (parte del carry) | hecha (opción a de Roberto) | 30757e1 | cambia (laboratorio.py, veredicto.py); carry/motor.py tiene su propia huella; panel y frontal «sin efecto» |
| F2-06 | A1-G-101, A1-G-102, A1-G-103, A1-G-104, A1-G-106, A1-G-107, A1-G-109, A1-G-110, A1-G-111, A1-G-112, A1-G-115, A2-S-011 (A1-G-105, A1-G-113 y A1-G-114 quedan para Roberto) | hecha (las cifras de A1-G-106 y A1-G-110 se sacan en el PC) | b83d9d2 | no (la agresiva y el TMI no están en la huella; su liga abre la versión 6 con muestra cero) |
| F3-01 | A3-I-002, A3-I-003, A3-I-014 | hecha (el juicio real sale del próximo laboratorio) | a20f0e8 | cambia (cerebro.py, cerebro_vivo.py, mercado_unificado.py con VERSION_RASGOS 2, laboratorio.py): el modelo vigente deja de cargarse hasta el laboratorio; la liga de las direccionales empieza versión nueva (todas en Sombra: no quita entradas) |
| F2-07 | A1-Q-009 (réplica), A1-Q-008 | hecha (el control de salto fijo en el bot real queda para Roberto) | e6270e9 | cambia (bot.py: solo el texto del descarte y `huecos_heredados`); replica_piloto.py, panel y frontal «sin efecto» |
| F2-08 | A2-E-010, A2-E-012, A1-Q-019, A3-I-018 | hecha (sin meter el deslizamiento de los stops en el laboratorio) | 2aeef51 | cambia (papel.py → MODELO 7, laboratorio.py); paridad_lab.py «sin efecto» |
| F2-09 | A1-Q-013, A1-Q-015, A1-Q-017, A1-Q-018, A1-Q-020, A1-Q-022 | hecha (el prerregistro no se edita: fe de erratas; la elección point-in-time de ballenas espera a tener fotos del ranking) | 55b52b6 | cambia (preregistro.py, seleccion.py, laboratorio.py, validacion.py, manifiesto_datos.py, bot.py: solo guarda la foto del ranking); experimentos.py, investigacion.py, panel y frontal «sin efecto» |
| F3-03 | A3-I-006, A3-I-007, A3-I-008, A3-I-009, A3-I-010, A3-I-012, A3-I-013, A3-I-015 | hecha (las fechas de 2027 del calendario macro quedan para Roberto: no se pudieron descargar de las fuentes oficiales) | cb913b1 | cambia solo por `contexto_externo.py` (quitar la marca de precio que no cuadra, solo informa); noticias, noticias_ia, inteligencia, calendario_macro, taller, panel y frontal «sin efecto» |
| F4-01 | A2-S-017, A2-S-018, A2-S-019, A2-S-020, A2-S-021, A2-S-022, A2-S-023 | hecha (sin probar en una máquina Linux real; la regla de bloqueo del cubo de R2 la pone Roberto) | c7e020c | cambia (investigacion.py, laboratorio_semanal.py: comprueban su ficha); el resto son scripts de despliegue |
| F4-02 | A2-E-013, A2-S-005, A2-S-010, A2-S-012, A2-S-013, A2-S-014, A2-S-015 | hecha | fb40309 | cambia (gestor, riesgo, bot, liga, configuracion: entrada límite sin bloqueo y liga acotada); panel, observabilidad y carry no entran en la huella |
| F4-03 | A2-E-009, A2-E-011, A2-S-006, A2-S-009, A2-S-024 | hecha (sin probar contra Hyperliquid ni Telegram reales) | 1e65a81 | cambia (bot, ejecucion, papel, promocion: la huella incluye ahora las versiones de requirements-bloqueado.txt) |
| F4-04 | A2-S-016 | hecha | 829f687 | no (solo pruebas) |
| F5-02 | A3-U-011, A3-U-012, A3-U-016, A3-U-018 | hecha | bf46031, ad916e6 | no (solo el frontal, «sin efecto») |
| F6-02 | (plan: prerregistro de la candidata) | preparada, SIN REGISTRAR (registrar: Roberto) | (pendiente) | sí (preregistro, laboratorio) |
| F0-03 | A2-S-002 y relacionados | fuera del encargo (contraseña, Cloudflare Access, HSTS: Roberto) | — | — |

## Paso 0.1 · Diagnóstico en vivo (12/12/2026 09:33 UTC, GET a la API del panel)

- **Última entrada de la cuenta principal:** 03/12 08:14 UTC (HYPE corto, `ruptura_4h`, vía `cerebro_exploracion`,
  +0,02 R). Nueve días sin entradas. Saldo 268,98 $ (inicial 232 $). Sin posiciones abiertas: 0 de 3 huecos ocupados,
  ninguna en «cerrando».
- **Propuestas en 7 días (05/12 10:02 – 12/12 09:33):** 621, todas descartadas:
  - 363 de estrategias de 1 h apagadas (`ruptura_1h` 153, `funding_1h` 142, `retroceso_1h` 64, `fuerza_1h` 4);
  - 172 de ballenas (`ballenas_1h` 111 y `ballenas_aperturas_1h` 61): solo observación (P01-T03);
  - 67 de estrategias de 4 h archivadas (`retroceso_4h` 38, `momentum_4h` 24, `reversion_4h` 5): solo sombra;
  - 19 de `ruptura_4h`, la única de 4 h que opera y propuso: 8 por stop > 12 %, 7 por stop > 12 % y contra el régimen
    de BTC, 2 contra el régimen y 2 de PAXG (fuera de los 10 del piloto). Stops pedidos: 12,9–24,7 %. Tres (ETH y NEAR
    cortos el 05/12 16:04, ZEC corto el 07/12 20:02) eran del piloto, a favor del régimen y solo los frenaba `sl_max`.
  - `fuerza_4h`: ninguna señal desde el 03/12.
- **Parada experimental:** no se puede saber desde aquí (es el defecto A2-E-008: el panel no la enseña). Indicio: alerta
  del 12/12 08:04 UTC «Ejecución DEGRADADA: bloqueo entradas nuevas. 5 errores seguidos con el exchange: lectura de la
  cuenta: (502…)». `bloqueos` vacío, 0 incidentes activos y ningún descarte con «parada experimental» en 7 días (pero el
  motivo de la parada solo se pinta si no hay otro antes, `bot.py:1004`).
- **Huecos heredados (A1-Q-008):** hoy ninguno. Del 30/11 al 03/12 hubo 3 posiciones de `cartera_funding` (WLFI, TRUMP,
  PONS) ya cerradas.
- **Taller en vivo:** «aviso» en el laboratorio (último resultado hace 13 días, 29/11 08:53 UTC), Telegram pendiente y el
  túnel sin contraseña.
- **Respuesta corta:** no opera porque la única estrategia de 4 h activa que da señales (`ruptura_4h`) pide stops del
  13–25 % y `sl_max` es 12 %; el resto va contra el régimen de BTC o es de mercados fuera del piloto, y `fuerza_4h` no
  da señales.

## Decisiones de Roberto

| Pregunta | Respuesta |
|---|---|
| `sl_max` 12 % (ruptura_4h) | **Subirlo para todos** (12/12; desaconsejado por A1-Q-022). Valor: **25 %**. |
| Régimen de BTC | **Sacar `fuerza_4h`** del filtro (`filtros_entrada.regimen_btc.excluir_estrategias`). |
| Solo los 10 mercados del piloto | **Abrir fuera, marcado aparte** (`simulado.fuera_del_piloto: "marcado"`). |
| `fuerza_4h` | **Medirla en sombra en todo el universo** (opción a de F2-04: sigue operando; rebalanceo escalonado en F2-04). |
| Carry (F2-05) | **Llevar el criterio neto al laboratorio** (12/12): el laboratorio valida la regla que opera la cuenta ficticia (neto a 72 h, salida a 336 h), no la del 20 %/año. |
| Agresiva y TMI (F2-06) | **Seguir midiendo las dos** con los controles de la auditoría (riesgo del 5 % sin tocar). |
| Cerebro (F3-01) | **Rediseñarlo y juzgarlo**: sin indicadores de «falta», sin funding duplicado, holdout fuera del ajuste final y veredicto por estrategia; si no supera, se archiva. |
| Sin pérdidas de ruptura (resto de F2-02) | **Medirlo en el estudio de salidas** (1 R frente a 1,5 R con las mismas entradas); en vivo no cambia. |

## En curso

- Fase 1 cerrada (F1-01 a F1-08 y F5-01). Fase 2 cerrada (F2-01 a F2-09). Fase 3 cerrada (F3-01 a F3-03). Fase 4 cerrada
  (F4-01 a F4-04). F5-02 hecha. F6-02 preparada sin registrar. F6-01 y F6-03 las hacen otros (pendientes). Sigue la entrega.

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

### F0-02 + F0-04 · Panel

- Antes (`2B_seguridad_panel.py` contra una copia): con Host ajeno, la página daba el token (200), `/api/datos` 200, la
  previsualización de config 200 y `/pausa` 202. Después: 400 en las cuatro; el resto de comprobaciones sigue en OK.
- Freno: 11 fallos por el túnel (`Cf-Ray` + `Cf-Connecting-Ip`) → 429 para esa IP; el acceso local con la clave buena
  sigue dando 200 y otra IP del túnel también. Probado con una contraseña inventada solo para la copia.
- `config.json → panel.hosts_permitidos: ["bot.kreatyalabs.com"]`. Por el túnel no se exige el Host (Cloudflare ya
  enruta por nombre y una petición con cabeceras de túnel nunca es «local»: solo lectura sin contraseña).
- **Ojo al aplicarlo:** el panel es otro proceso; hay que reiniciarlo (o `INICIAR.bat`). Si se entra por la IP de la
  wifi, el panel tiene que escuchar en 0.0.0.0 (su IP se añade sola) o añadir esa IP a `hosts_permitidos`.

### F1-01 · Salidas que fallan

- Antes (`2A_cerrando_sin_reintento.py` en la copia, `scratchpad/F1-01_antes.txt`): en los dos escenarios (una lectura
  502 dentro de `cerrar`; tres IOC rechazadas) la operación seguía en «cerrando» 2,5 h después del vencimiento, con
  +2,99 R, el stop sin mover, sin objetivos y 0 órdenes de cierre nuevas.
- Después (`F1-01_despues.txt`): las dos posiciones se cierran en el ciclo siguiente, con causa «tiempo máximo (1 h)»;
  en el escenario A los objetivos siguen puestos tras la lectura fallida (se cancelan solo después de leer la cuenta).
- `gestor.gestionar` reintenta `cerrar(op, causa_pendiente)` en cada ciclo. Tras `ordenes.cierre_intentos_max` (5)
  fallos: mercado congelado con tipo «cierre» (lo levanta el cierre de la operación), alerta en el ledger
  (`clase: salida_atascada`), aviso de error y, en el bot, incidente `ejecucion / salida_atascada:<moneda>` que se
  resuelve solo; después se sigue intentando como mucho cada `cierre_reintento_tras_tope_seg` (600 s), o enseguida si
  la liquidación queda más cerca que el stop.
- `vigilar_liquidacion` también mira las operaciones en «cerrando».
- `gestor.salida_atascada` (en `panel_datos.posiciones[].salida_atascada`): «mal» con más de 2 ciclos en «cerrando»,
  2 intentos fallidos o el tiempo máximo vencido. Portada: «<moneda>: salida pendiente». Taller (Protección):
  «Salidas pendientes».
- No reduce entradas: solo congela la moneda cuya salida lleva 5 fallos (ya tiene posición: no se podría abrir otra).
- Pruebas: `tests/test_salidas_pendientes.py` (7; 4 fallan con la lógica anterior). Batería: 1564 OK.

### F1-02 · Parada experimental

- Antes (`F1-02_antes.txt`): `2A_parada_por_degradado.py` → `parada_activa_tras_recuperarse: true` en simulado (5
  lecturas 502 bastaban). `A2_rc_parada_invisible.py` → `panel_operando: true`, `panel_bloqueos: []`, sin clave
  `parada`. Ojo: ese script lee `./panel_datos.json` (la copia vieja del repositorio), no el que escribe el bot de la
  prueba; se pasó también una variante que lee `bot.RUTA_PANEL` (`scratchpad/A2_rc_parada_invisible_ruta.py`): antes
  `operando: true` y sin `parada`; después `operando: false`, el bloqueo la nombra y hay `parada`.
- Después (`F1-02_despues.txt`): `parada_activa_tras_recuperarse: false`, `motivos: {}`.
- `parada_experimental.motivos(..., modo=)`: el motivo «error» (ejecución degradada) solo cuenta en REAL. En simulado
  la ejecución degradada sigue bloqueando entradas mientras dura (`bloqueos_entrada`), pero ya no deja una parada
  persistente. En real, igual que antes. Las pruebas antiguas que usaban «error» en simulado se cambiaron: una pide
  `modo="real"` y otra usa la pérdida del día como motivo nuevo.
- `bot.bloqueos` (lo publicado) incluye «parada experimental activa (revisión pendiente): … Revísala en el Taller»
  (antes el panel decía «operando» y «sin bloqueos»). Las candidatas se rechazan exactamente igual que antes.
  `panel_datos.parada` = {activa, desde, motivos, actuales, confirmacion}.
- `/revisarparada` en `panel.COMANDOS` y `COMANDOS_TALLER` (solo desde este equipo; el panel exige
  `confirmacion: CONFIRMAR-REVISION` y la pasa al bot, que la vuelve a comprobar). Taller → Protección → «Sin parada
  experimental» con los motivos, si siguen presentes y el botón «Dar por revisada» (hay que escribir la palabra).
- Alertador (A2-S-007): el sumidero escribe SIEMPRE en el log, en las alertas del panel y en el feed (`alerta`,
  fuente `alertador`), además de Telegram si está configurado. `bot._vigilar_alertas` (cada ciclo) da a cada tipo del
  catálogo su condición (`_condiciones_alerta`): 60 s de gracia, como mucho una vez cada 10 min y un «resuelta» al
  desaparecer. «hash» sale del catálogo: esa comprobación es de arranque en real (`cerrojo_real`) y el bot no llega a
  arrancar. Prueba que recorre el catálogo.
- No reduce entradas: quita una parada injustificada; lo demás solo informa.
- Pruebas: `tests/test_parada_visible.py` (6, todas fallan con el código anterior). `test_panel_web` amplía su lista
  cerrada de comandos con `/revisarparada`. Batería: 1570 OK.

### F1-03 · Persistencia y recuperación tras un corte

- Antes (`F1-03_antes.txt`, `F1-03_antes_extra.txt`; `2A_reinicios.py` y escenarios extra en la copia):
  - R4 (stop puesto y corte antes de guardar): dos stops en la cuenta y mercado congelado; R4b, congelado y sin
    breakeven;
  - R5c (ampliación enviada y corte): congelado, el stop solo cubre el tamaño original;
  - R6 (corte dentro del cierre): la causa pasa a «stop-loss»; R6b (cierre escrito y corte): DOS eventos de cierre;
  - R7d (estado dañado, segundo arranque): arranca con el estado vacío;
  - R8 (`papel.json` dañado): JSONDecodeError al arrancar;
  - R9 (línea del ledger cortada): la línea siguiente también se pierde;
  - R10 (rotación del ledger con el archivo abierto en Windows): PermissionError en el registro.
- Después (`F1-03_despues.txt`): R4 y R4b adoptan el stop (uno solo, sin congelar, `en_breakeven` true); R5c completa
  la ampliación y el stop cubre el tamaño nuevo; R6 y R6b conservan la causa original con un solo cierre; R7d no
  arranca a ciegas (`EstadoDanado`, con instrucciones); R8 recupera de `papel.json.bak` (y, sin copia, no arranca:
  `ErrorArranque`, salida 3); R9 solo se pierde la línea cortada; R10 aplaza la rotación y el evento se escribe.
- Cambios:
  - `gestor._adoptar_ordenes_propias`: antes de conciliar, las órdenes de la cuenta cuyo cloid consta en el ledger
    para la operación abierta de esa moneda se adoptan (un stop pasa a ser el stop de la operación si no tenía uno
    vivo). `_orden_propia` relee la caché del ledger si el cloid no está (como mucho cada 60 s).
  - `gestor._adoptar_ampliacion`: si la cuenta creció y la ampliación consta enviada en el ledger con fills que lo
    explican, se completa (`_aplicar_ampliacion`, compartida con `ampliar`). `ampliar` y `cerrar` guardan el estado
    antes de enviar.
  - `gestor.procesar_cierre`: si el cierre ya consta en el ledger (`cierre_en_curso` + `_cierre_en_ledger`), usa su
    causa y no lo escribe otra vez; una operación en «cerrando» usa `causa_pendiente`.
  - `ledger`: repara el final de línea antes de escribir (`_reparar_final`), rotación con reintentos y aplazada si
    Windows la bloquea (aviso como mucho una vez por hora, `ultimo_error`); `cierres_unicos` / `primer_cierre`, que
    usan `curva_valor`, `trazabilidad`, `revision_proceso` y `feed` (todos cuentan el mismo cierre una vez).
  - `bot.cargar_estado_seguro`: si ya hay un `estado.json.danado-*` y no hay estado, no arranca con el estado vacío
    (`EstadoDanado`) salvo que haya `.bak` válida; `.bak` escrita con copia + reemplazo; `guardar_json` con fsync.
  - `papel.cargar_papel`: JSON dañado → copia `.danado-<marca>` y carga `.bak`; sin `.bak`, `PapelDanado` →
    `ErrorArranque`. `papel.json.bak` se renueva como mucho cada 60 s (puede tener hasta 60 s menos de historia).
- R5 (ampliación sin ninguna orden en el ledger) sigue congelando a propósito: no hay forma de saber de quién es la
  diferencia, y no está en el criterio de la ficha.
- No reduce entradas: adopta lo que antes congelaba.
- Pruebas: `tests/test_persistencia_cortes.py` (9; con el código anterior fallan las 9). Batería: 1579 OK.

### F1-04 · Que el Taller vigile lo que dice vigilar

- Antes: el Taller no tenía comprobación del carry, del TMI, de noticias e inteligencia ni de la liga; la agresiva
  «parada» salía en verde («Parada a propósito») por cualquier motivo; sin el dato de la parada no decía nada; leía los
  JSON con `json.load(fh)`. En la portada, con la foto del 29/11 servida el 12/12 (panel de prueba con la copia, sin
  bot), «Entradas: Permitidas» y «Hoy +0,65 $» sin rotular, y el informe fechado con la hora del cálculo.
- Comprobaciones nuevas (`taller.py`):
  - **carry** (Motor): hilo vivo (`panel_datos.carry.vivo`), última pasada ≤ 3 × `carry.intervalo_s`, sin «fallo»;
    sin el dato, «desconocido»; apagado en la config, ok;
  - **tmi** (Motor): `tmi_estado.ts` ≤ máx(300 s, 3 × intervalo de la agresiva) y estado «activo»; apagado en
    `agresiva_config.json`, ok;
  - **noticias** y **inteligencia** (Datos): `registro/noticias/estado.json` ≤ 3 × intervalo y fuentes en error
    (las nombra); `evaluacion.json` ≤ 3 × `evaluar_cada_min`;
  - **liga** (Cerebro): participantes cuya versión activa está BLOQUEADA o CADUCADA;
  - **parada**: sin el dato, «desconocido» (antes no aparecía).
  - La parada y el código de salida del laboratorio ya estaban (F1-02 y F0-01).
- Agresiva: «parado» es aviso salvo `activo: false` en `agresiva_config.json` («apagado» solo lo escribe ella en ese
  caso, así que sigue siendo ok).
- `taller._json` usa `compat.leer_json` (A3-U-006); `taller._config` fusiona los valores por defecto.
- Portada (`inicio.js`): con el bot sin señales, el resumen se atenúa (`.resumen.obsoleto`), lleva la nota «Sin datos
  recientes: cifras de la última foto del bot (…)» y la tarjeta Entradas dice «Sin datos recientes» con «Permitidas a
  las <hora>» debajo. El informe del día enlaza con «datos hasta <último cierre>» (`veredicto.resumen_determinista`
  → `datos_ts`) y con el bot sin señales añade la nota. Comprobado con Playwright en el panel de prueba (sin errores de
  consola); el Taller de ese panel da agresiva «mal», carry y parada «desconocido» con la foto vieja.
- Criterio «parar el hilo del carry o el TMI pone el Taller en aviso en ≤ 2 revisiones»: el hilo parado da aviso en la
  primera revisión; el TMI, en cuanto su estado pasa del límite (5 min con el intervalo de 60 s), es decir, en la
  primera revisión tras ese límite.
- No reduce entradas: solo informa.
- Pruebas: `tests/test_taller_vigila.py` (15; con el código anterior fallan las 15). `tests/test_taller.py`: el dato
  «sano» incluye ahora carry y parada. Batería: 1607 OK.

### F1-05 · «¿Por qué no está operando?»

- Antes: la portada decía «✓ Todo en orden» con 9 días sin entradas; Descartes mezclaba 15 por página de miles de
  propuestas de estrategias apagadas con los pocos rechazos de verdad, sin el motivo en la lista.
- `panel.por_que_no_opera` (en `/api/datos → por_que_no`, recalculado como mucho cada minuto o al cambiar el ledger):
  última entrada, y en 24 h y 7 días las propuestas operables (entradas + rechazadas) con sus motivos agrupados en
  frases cortas (`panel.motivo_corto`). `clasificar_descarte`: una propuesta es «sombra» si cualquiera de sus motivos
  es por diseño (estrategia apagada, solo sombra, solo observación, investigación, archivada); si no, es un rechazo de
  una estrategia operable. Aviso si hay más de `DIAS_SIN_ENTRADAS_AVISO` (3) días sin entradas con las entradas
  permitidas y el bot vivo.
- Portada (pestaña que se abre por defecto): «¿Por qué opera o no?» con la última entrada, propuestas operables en
  24 h y los 3 motivos principales (de 24 h o, si no hay, de 7 días); el aviso ámbar sale además en «Requiere tu
  atención».
- Descartes: cabecera con 24 h y 7 días (operables rechazadas y por qué, y cuántas en sombra), selector «Estrategias
  que operan» (por defecto) / «Solo en sombra» / «Todos» (`/api/operaciones?descarte=operable|sombra`) y el motivo
  corto en cada fila (`fila_operacion → descarte`); en modo experto, columna «Motivo».
- Comprobado con Playwright en el panel de prueba con 3 488 descartes reales de la muestra del 0.1 (registro
  sintético, sin errores de consola): en 7 días, 19 operables rechazadas por stop más lejos de lo permitido (15),
  régimen de BTC (9), funding en contra (3), fuera del piloto (2); 601 en sombra. Coincide con el diagnóstico 0.1.
- Solo presentación: no cambia ninguna regla (no se toca `sl_max`; A1-Q-022: el tramo de stops del 10-12 % es el peor).
- Pruebas: `tests/test_por_que_no_opera.py` (5, con descartes sintéticos; con el código anterior fallan las 5).
  Batería: 1612 OK.

### F1-06 · Una sola cifra de resultado, y el precio de entrada sin la ampliación

- Antes (E26, panel en vivo del 10/12): Inicio 43 cerradas (1 sin resultado) +36,98 $; «Por vía» 42 (+1 sin
  resultado) +36,98 $; informe 40; Historial 52 cerradas +26,88 $ (sin puesta a cero y con entradas sin ejecutar
  contadas como «cerrada · 0,00 $»). XMR enseñaba como entrada 437,73 (media con la ampliación).
- **Una sola regla** (`ledger.seleccion_cuenta` / `resumen_cuenta` / `estadistica_cerradas`): cerradas del modo,
  con cierre desde la última puesta a cero, que llegaron a ejecutarse (fills de entrada) y, en simulado y real,
  sumables al principal (P02-T01). El resultado desconocido está en n y en «desconocidas», no en el neto. Aparte, con
  su recuento: «sin ejecutar» y «con resultado estimado» (hipotéticas, P02-T01: nunca en la cifra principal; si el
  saldo simulado las recogió, `pnl + pnl_hipotetico` = saldo − inicial).
  - Inicio (`resumen_cerradas`), «Por vía» (`resumen_vias`), informe (`filas_informe` → `resumen_determinista`, que
    ahora dice «Operaciones cerradas: N (M con R, K sin resultado)») e Historial (KPIs de `pagina_operaciones`).
  - Historial: por defecto desde la puesta a cero (`ambito=puesta`), con el selector «Todo el registro»; el ámbito va
    escrito junto a la cifra (fecha de la puesta a cero, sin resultado, sin ejecutar, estimadas).
- **Entrada original** (A1-Q-007, A3-U-008): `ledger.cerrar_resumen` añade `precio_entrada_original` /
  `tam_entrada_original` (sin los fills de rol «ampliacion»); el deslizamiento de entrada se mide con ella (la nota de
  proceso y su calibración heredan el arreglo); `replica_piloto._distancia_stop` también. El PnL sigue con la media de
  todo lo que entró. En la lista: «entrada a 453,35 (media con la ampliación 437,73)».
- **Estados** (A3-U-007): `estado_vista` — una entrada completada o parcial es «abierta»; una «cerrada» sin fills de
  entrada es «no ejecutada» (filtro propio, fuera de los KPIs).
- **Gráfico del saldo** (A3-U-019): el saldo vivo se redondea a céntimos como el historial; rango mínimo del eje
  (±1 $ o ±0,5 % del saldo, `graficoLinea(rangoMin)`); `formato.resultado` y la variación tratan lo que redondea a
  cero como 0,00 sin flecha ni color.
- Las cifras históricas del panel cambian (Historial: de «todo el registro» a «desde la puesta a cero»; las entradas
  sin ejecutar ya no cuentan como cerradas; el deslizamiento de las ampliadas baja). Comprobado con Playwright en el
  panel de prueba (Historial, selector de ámbito e Inicio, sin errores de consola).
- No reduce entradas: solo cuentas y presentación. Cambia la huella (ledger.py).
- Pruebas: `tests/test_una_sola_cifra.py` (6: las cuatro vistas con el mismo n y neto y cuadre con el saldo; «Todo el
  registro»; XMR ≈ 24 pb y su entrada original; estados; otro modo; gráfico). Con el código anterior fallan 5 de 6
  (la que queda comprueba que otro modo no se mezcla). Batería: 1588 OK.
- **Corrección del recuento de pruebas:** `tests/test_panel_host_freno.py` (F0-02) y `tests/test_taller_vigila.py`
  (F1-04) heredaban y volvían a ejecutar las pruebas de sus clases base (30 duplicadas). Ahora cargan solo las suyas
  (`load_tests`). Por eso la batería baja de 1612 + 6 a 1588. Las cifras anteriores de este registro (1557, 1564,
  1570, 1579, 1607 y 1612) incluían esas duplicadas: 17 desde F0-02 y 13 más desde F1-04.

### F5-01 · La portada contesta lo básico

- Antes (auditoría 3B): la pestaña por defecto no enseñaba saldo, posiciones ni resultado; la cabecera gastaba su
  espacio en «Variantes 1098» y «Listón t» (en esta rama, además, la tira de contadores estaba oculta por CSS); el
  embudo contaba como «En simulado» las estrategias con `activa`, no las que pueden abrir; «Retrasado» no podía salir
  nunca (`bot_vivo` < 120 s y `frescura()` llama «retrasado» a 120-600 s); la cinta latía en verde aunque su último
  evento fuera de hace días; horas en hora local sin zona (historial agrupado por día local de apertura, noticias,
  inteligencia, gráficos, liga) junto a otras en UTC; y textos del servidor con punto decimal y «USD» («Media +0.145 R;
  resultado neto +36.98 USD», «hace 10.9 días», «Ciclo típico 7.5 s», «(-0.0406%/h)» en la cinta).
- **Tira fija en la cabecera** (`marco.js → tira`, todas las vistas, también en el móvil con desplazamiento lateral):
  Saldo · Resultado desde la puesta a cero (la cifra única de F1-06, `cerradas.Todo`) · Abiertas n/máx · Riesgo
  x %/límite · Última entrada (hace X, en ámbar con el aviso de F1-05) · Problemas n (la misma lista que Inicio, en
  rojo si hay algo grave) · Dato del bot (al día / retrasado / obsoleto). Los que llevan a una vista son enlaces.
  `panel.limites_vigentes` da el máximo de posiciones y el riesgo que rigen ahora (`riesgo.limites_efectivos` con la
  config: en simulado con «piloto», 3 y 3 %), sin tocar `bot.py`.
- `atenciones` pasa a su propio módulo (`atenciones.js`) para que la cabecera cuente con la misma lista que Inicio, y
  añade «Datos del bot retrasados» (aviso) entre 2 y 10 minutos.
- **Embudo y variantes, a Estrategias** (`estrategias.js → embudo`): «Operan en simulado» cuenta las que pueden abrir
  según las reglas del bot (`operativas.filas[].opera`, 2 hoy), con el listón de t bajo «Variantes». En Inicio no queda.
- **«Retrasado» alcanzable** (A3-U-004): `panel.ANTIGUEDAD_MAX_DATOS` 600 s. De 2 a 10 min la franja dice «Dato del
  bot retrasado» (ámbar); a partir de 10, «Sin señales». La etiqueta de la cinta refleja la edad de su último evento
  («Eventos · obsoleto (hace 12,9 d)», sin latido). Los subsistemas (agresiva, TMI, carry, noticias, inteligencia,
  liga) ya los vigila el Taller desde F1-04.
- **Una sola zona horaria** (A3-U-014): UTC, la del bot y sus límites diarios. `formato.js` fija `timeZone: "UTC"` en
  todos sus formateadores y escribe la zona («11/12, 23:30:00 UTC»); `nombreDia` da «Hoy (UTC)» / «Ayer (UTC)» / «Lunes,
  7 de diciembre (UTC)». El historial agrupa por día UTC de CIERRE (las abiertas, por su apertura). Noticias,
  inteligencia, gráficos de velas y la liga usan los mismos formateadores. Ningún `toLocale*` ni `getHours/getDate`
  locales quedan en el frontal (prueba).
- **Un solo formato numérico** (A3-U-021): `compat.num_es` (coma decimal, punto de miles desde 10 000 y «−», como
  `Intl` es-ES) en los textos de `veredicto.py` (informe del día, «¿Bot o mercado?»; «USD» → «$») y `taller.py`
  («10,9 días», «Ciclo típico 7,5 s», margen de mantenimiento). Lo que el bot escribe en su registro (motivos, detalle
  del feed) no se toca en el bot (cambiaría la huella): `numeros_es.js` pasa cada texto que se pinta por
  `formato.textoES`, que solo cambia un número suelto con un punto (no versiones «1.2.3», IP ni «v1.2»). Las noticias se
  citan tal cual (`data-literal`: «Bitcoin Core 28.1» es una versión).
- Comprobado con Playwright en el panel de prueba con la foto del bot a 300 s: franja «Dato del bot retrasado», tira
  visible en escritorio (1440 × 900) y móvil (390 × 844), cinta «Eventos · obsoleto (hace 12,9 d)», embudo en
  Estrategias, y ningún número con punto decimal ni hora sin zona en Inicio, Historial, Estrategias, Sistema, Objetivo,
  Liga, Actividad y Agresiva; sin errores de consola. Queda «531k USD de flujo» (unidad de un dato de ballenas, no un
  formato decimal).
- **Las 10 preguntas** (apartado 25, tras F1-04, F1-05, F1-06 y F5-01):

  | # | Pregunta | Ahora | Por qué |
  |---|---|---|---|
  | 1 | ¿Qué está haciendo ahora el bot? | Sí, sin pulsar | Franja (activo / retrasado / sin señales), tira (última entrada, problemas) y «¿Por qué opera o no?» en la pestaña por defecto |
  | 2 | ¿Por qué está operando? | Parcial | La etiqueta «el cerebro decide» sigue donde el cerebro no decide: F1-07 |
  | 3 | ¿Por qué no está operando? | Sí | F1-05: motivos de 24 h y 7 días, aviso tras 3 días sin entradas, filtro en Descartes |
  | 4 | ¿Qué estrategia generó cada señal? | Parcial | La estrategia sí; la vía aún puede salir mal atribuida: F1-07 |
  | 5 | ¿Qué está analizando la IA? | Parcial | Posturas sin su marcador y «riesgo crítico» sin críticos (A3-U-013, A2-I-005): fases siguientes |
  | 6 | ¿Qué posiciones tiene abiertas? | Sí, sin pulsar | Tira «Abiertas n/3» y la lista en la pestaña por defecto |
  | 7 | ¿Cuánto riesgo asume? | Sí, sin pulsar | Tira «Riesgo x %/3 %» (no suma la agresiva ni el TMI, que son cuentas aparte y se dicen aparte) |
  | 8 | ¿Cuánto gana o pierde de verdad? | Sí, sin pulsar | Una sola cifra (F1-06) en la tira, con su ámbito, y el saldo |
  | 9 | ¿Qué estrategias funcionan mejor? | Parcial | El laboratorio es del 29/11 hasta que corra el próximo (F0-01) y las muestras siguen < 30 |
  | 10 | ¿Qué problemas existen ahora? | Parcial | Tira «Problemas n» y Taller completo (F1-04); el contador cuenta la lista de Inicio, no las órdenes del Taller |

- Solo presentación: no cambia reglas, límites ni entradas. No cambia la huella.
- Pruebas: `tests/test_portada_basica.py` (10: «retrasado» con 300 s, límites vigentes, `num_es`, textos del Taller y
  del informe sin punto ni «USD», una sola zona en el frontal, tira y embudo, normalizador conectado y, con Node,
  `fecha`/`nombreDia` en UTC con el reloj en Madrid y `textoES`). Con el código anterior fallan las 10. Se actualizan
  `tests/test_taller.py` («2,0 h») y `tests/test_por_que_no_opera.py` (el aviso vive en `atenciones.js`) y la prueba
  manual del navegador `tests/web/pruebas_estados.js` (umbral 600 s y caso «retrasado»). Batería: 1598 OK.

### F1-07 · Quitar la etiqueta «cerebro» donde el cerebro no decide

- Antes: la HYPE del 03/12 (`op-20261203081359-2671de`, `ruptura_4h`, abierta por su estado SIMULADO_VALIDACION)
  salía en el panel en vivo con la vía `cerebro_exploracion`; Taller, Inicio y Estrategias decían que el cerebro
  «decide qué propuestas se operan»; las posiciones abiertas se rotulaban «exploración» porque `bot.py` marcaba
  `plan["explorando"]` cuando el cerebro en exploración diría «entrar».
- **Vías nuevas** (`ledger.via_decision`): con `plan.estado_estrategia` (entró en el mismo commit que
  `plan.cerebro.solo_mide`, así que marca justo las decisiones posteriores a ADR-001) la vía es «liga» (nivel simulado),
  «promocion» (PILOTO_REAL) o «configuracion» (SIMULADO_VALIDACION), por delante del bloque del cerebro. Lo anterior a
  ADR-001 conserva su vía de entonces.
- **Opinión del cerebro aparte**: `ledger.opinion_cerebro` → `op["cerebro_habria"]` («entraría» / «no entraría» / «se
  abstuvo»), del nuevo campo `cerebro.abrir` que guarda `bot.py` o, en registros anteriores, del texto «cerebro (solo
  mide): …». La ficha dice «Quién decidió: configuración (estado …)» y «El cerebro habría dicho: …»; el registro de la
  decisión, «cerebro (solo mide)».
- `bot.py` ya no marca `explorando` (solo se usaba para rotular); las posiciones exportan `estado_estrategia` y
  `nivel_liga`, y la portada no rotula «explora» lo que abrió el estado. No cambia qué se abre ni con qué tamaño.
- `replica_piloto.VIAS_REAL` admite «configuracion» y «promocion» (en real abre la estrategia promovida por su estado);
  la liga no existe en real.
- **Textos** (A3-U-002): Taller, Inicio («Cerebro: solo mide (no abre, no veta ni cambia tamaños)», columna «Decide: no:
  solo mide»), Estrategias, «Por vía» y el comentario de `bot.py`. `python bot.py --validar-config` avisa de las claves
  sin efecto (A3-I-011: `cerebro.decide`, `cerebro.exploracion_simulado`, `exploracion_amplia.activa`, `aprendizaje.*`);
  no se borra ninguna de `config.json`.
- **Textos obsoletos** (A3-U-010): carry (corre en un hilo del bot: reinicio ordenado, no `python -m carry.motor`);
  «tras el laboratorio del 22/11» → «cuando el laboratorio la guarde»; hipótesis prerregistradas con su número real;
  agresiva con las reglas v5 (sin «Giro») y «hasta N monedas; hoy M»; ballenas (solo observación) y liquidaciones
  (apagada) en las explicaciones; «Noticias e inteligencia», «Objetivo» (sin analista) y «Taller» en el menú. En «Más»
  faltaban los iconos «actividad» y «estrategias» (2 errores de consola, ya existían): añadidos.
- Comprobado con el recorrido de la auditoría (Más, Inicio, Estrategias, Operaciones, Objetivo, Sistema): sin errores de
  consola ni de página.
- Pruebas: `tests/test_quien_decide.py` (9: la HYPE como «configuracion» con «entraría», liga y promoción, lo anterior a
  ADR-001 sin cambios, opinión con `abrir`, réplica, el bot guarda `abrir` y no marca `explorando`, avisos de
  `--validar-config`, grep de textos prohibidos e iconos de «Más»). Con el código anterior fallan 8 de 9. Batería:
  1607 OK.
- Cambia la huella (ledger.py, bot.py).

### F1-08 · Restaurar la configuración solo dentro de la lista blanca

- Antes (`f108_antes.txt` en el scratchpad): `piramide` y `simulado.solo_mercados_piloto` no están en la lista blanca
  del panel. Restaurar una copia con `universo.max_monedas` 33 y `piramide.activa` distinta devolvía solo
  `universo.max_monedas`, pero escribía la copia ENTERA: `piramide.activa` pasaba de False a True sin aparecer ni en la
  respuesta ni en `registro/cambios_config.jsonl`. El error de validación salía troceado letra a letra («C; o; n; f; …»):
  se unía con «; » el texto de la excepción, no su lista de errores.
- `config_panel.restaurar` parte de la config ACTUAL y aplica solo los campos de la lista blanca en que difiere la copia
  (si la copia no tiene el campo, se deja el actual). `config_panel.diferencias` saca todas las hojas que difieren; las que
  no cuelgan de un campo de la lista blanca son `no_restauradas`: se devuelven, van en la fila del registro
  (`guardar(..., extra=)`) y el historial del panel las enseña. Si la copia solo difiere fuera de la lista blanca, se
  rechaza diciendo en qué. Lo prohibido (modo, real, panel…) sigue rechazándose antes.
- `_mensaje_error` usa `ErrorConfig.errores` (la lista): el mensaje es el de `configuracion.validar`, sin trocear. También
  en `aplicar_cambios`, que antes devolvía el texto entero con «Configuración no válida:» delante.
- `panel._restaurar` devuelve `no_restauradas` y lo dice en el mensaje; el diálogo explica que solo se restaura lo que el
  panel puede cambiar.
- Pruebas: `tests/test_restaurar_lista_blanca.py` (5; con el código anterior fallan las 5) y
  `test_config_panel.ApiConfig.test_restaurar_dice_lo_no_restaurado`. Batería: 1613 OK.
- No cambia la huella. No cambia ninguna entrada del simulado.

### F2-03 · Una sola utilidad estadística: IC por bloques de días y un solo DSR

- Antes (`F2-03_antes.txt` en el scratchpad): con 60 operaciones en 6 días (racimos del mismo día) el IC90 de la liga
  (`referencias.ic_bootstrap`, i.i.d. por operación) era [0,247; 0,437]; el laboratorio calculaba el DSR con
  `reg_var.total()` = 1 098 pruebas y la liga con 27 familias y R por OPERACIÓN; `inteligencia._resumen` daba
  «concluyente» con 30 casos aunque fueran de un día; el marcador de noticias no decía nada de días (el panel lo daba por
  concluyente con 30); el estudio de régimen solo tenía una prueba de signos sobre 20 pares que no son independientes.
- **Utilidad común** (`validacion`): `dia_utc`, `bootstrap_dias` (remuestrea días enteros, en bloques de días seguidos
  si se pide) e `ic_por_bloques(valores, dias)` → {inferior, superior, media, n, dias, unidad, concluyente}; concluyente
  solo con `MIN_DIAS_CONCLUYENTE` = 30 días distintos. `dsr_por_dias(observaciones, n_pruebas, var_sr)`: R sumado por
  día y N = familias, con «unidad» y «varianza_origen».
- **Liga**: `liga_metricas._ic(xs, dias, nivel)` usa `ic_por_bloques` (R neto y uplift, también los de la base sin filtro
  y la agresiva en `liga.py`); publica `ic_unidad` e `ic_dias`; el DSR es `dsr_por_dias` con las familias. Con los
  datos del ejemplo el IC90 pasa a [0,095; 0,626]. Política de puertas v2 (`liga_politica.VERSION_POLITICA` 2, vigente
  desde el 12/12, `unidad_ic: dia_utc`): los umbrales no cambian; las puertas tardarán más en abrirse.
  **Diferencia con el plan:** el plan dice que las participantes empiezan una versión nueva. No lo hago: las operaciones
  medidas no cambian, solo cómo se juzgan, y la huella de las participantes (`liga.CODIGO_*`) no incluye el evaluador.
  Las versiones vivas guardan la copia v1 de la política (mismos umbrales) y se juzgan ya con el IC por días.
- **Laboratorio**: el DSR usa `n_variantes` (familias, el mismo N que la liga: 27) en vez de `reg_var.total()` (1 098).
  Con menos pruebas el umbral de Sharpe baja (lo decidió Roberto el 02/12 para la liga, A-04; la auditoría pide el mismo N
  en los dos sitios). El PBO dice qué combinaciones de la rejilla gana dentro de muestra (`elegidos`) y que un PBO bajo no
  es ventaja. El bootstrap por bloques de 10 operaciones del veredicto del laboratorio no se toca (no es i.i.d.).
- **Referencias y revisiones**: `referencias.ic_bootstrap(difs, dias, …)` delega en `ic_por_bloques` (sin generador
  propio); `comparar`, `uplift_cerebro` y la comparación homogénea del cerebro remuestrean días; `revisiones` pasa el día
  de cierre. `estudios_ext.metricas.sharpe_deflactado` delega en `validacion.deflated_sharpe` (era una tercera fórmula).
- **Marcadores de la IA**: `inteligencia._resumen` y `noticias_ia.marcador` dan días, acontecimientos, IC por días del
  acierto, la diferencia frente a «siempre alcista / siempre compra» con su IC y «concluyente» solo con 30 días. El panel
  enseña «N casos en D días: no concluyente» y, con 30 días, «mejor / peor / no se distingue» según el IC de la
  diferencia.
- **Estudio de régimen** (`investigacion.ic_regimen`): IC por días de la diferencia agregada, remuestreando los mismos
  días en los 20 pares; `validado` solo si el extremo inferior es > 0. La salida pasa a la de producción (config
  `salida`, 30 velas; el estudio macro sigue con «sin_objetivo»). La ficha de Estrategias dice si el filtro está
  validado o es de criterio (`panel.validacion_regimen`). **Hoy: de criterio**, porque el estudio del 13/11 solo tenía la
  prueba de signos. Repetirlo necesita los datos del laboratorio, que no están en la nube: lo lanza Roberto con
  `python investigacion.py --estudio-regimen` (o lo dejo para la entrega). No se toca el filtro.
- Pruebas: `tests/test_ic_por_dias.py` (10; con el código anterior fallan las 10). Actualizadas: `test_referencias`
  (las señales llevan su día), `test_inteligencia` (39 días distintos para ser concluyente), `test_noticias` (el marcador
  lleva días; `noticias_ia` puede importar `validacion`, que solo es estadística), `test_veredicto_analista` (la prueba
  de signos sola ya no valida). `CONFIGURACION_EFECTIVA.md` regenerado (política v2). Batería: 1623 OK.
- No reduce entradas del simulado: hoy ninguna estrategia opera por un nivel de la liga (ruptura y fuerza operan por
  configuración). Cambia la huella.

### F3-02 · IA de noticias e inteligencia: medirlas bien y no enseñar «COMPRA»

- Antes (`F3-02_antes.txt` en el scratchpad): 200 acontecimientos moderados daban `riesgo_informativo` 70 («alto») con
  0 críticos (1 − ∏(1 − peso) de los 10 mayores); el nivel «crítico» salía solo de la puntuación; `validar` aceptaba el
  ticker inventado FAKECOIN (y una postura de «compra» sobre él) y cifras sin cotejar; la petición a Groq usaba
  `json_object`; con el tope de 300 consultas se podía gastar el día entero a las 00:30 UTC; el panel enseñaba
  «▲ COMPRA» sin el acierto al lado.
- **Índice de riesgo** (`inteligencia.contexto_riesgo`): 0,6 × el acontecimiento de más peso + 0,25 × el segundo +
  0,15 × el tercero, frente al peso máximo posible (uno máximo solo = 60, tres = 100; 200 moderados = 14). Lleva
  `calibrado: false` y la fórmula; en el panel es «puntuación heurística (sin calibrar)», en gris.
- **«Crítico» verificado** (`inteligencia.nivel_verificado`): con impacto de crítico hace falta 2 fuentes independientes
  (N1/N2), una oficial o un dato medido (anomalía o stablecoin); si no, «alto». Las alertas siguen ese nivel.
- **Cotejo** (A3-I-016): `noticias_ia.validar` recibe los tickers permitidos de cada noticia (`permitidos_de`: los que
  detectó el código, los escritos o nombrados en el titular y el resumen enviados, los del contexto de mercado y BTC) y
  descarta los demás (`tickers_descartados`); una postura sobre una moneda descartada se quita. Las claves con cifras que
  no están en el texto ni en los precios enviados van a `claves_sin_verificar` (tolerancia 1 % o 0,05; los enteros de
  una cifra no cuentan). En el informe (`validar_informe(…, cotejo_informe(paquete))`) cada hecho lleva `verificado` y
  sus cifras sin respaldo en las fuentes que cita, y los activos que no salen en las fuentes se descartan (p. ej. BNB por
  un hackeo de «Binance»: el exchange no es el token).
- **Esquema estricto** (A3-I-016): `_esquema_noticias` y `_esquema_informe` (todos los campos en `required`,
  `additionalProperties: false`, opcionales como unión con null) se envían como `json_schema` con `strict: true` a los
  modelos que lo admiten según la documentación de Groq leída el 12/12 (`MODELOS_ESTRICTOS`: gpt-oss-20b y -120b). Si
  Groq responde 400, se repite con `json_object` y ese modelo no lo vuelve a pedir en 24 h. **Sin probar contra Groq**
  (desde la nube no hay clave ni red): si el PC muestra errores 400, el panel seguirá funcionando con `json_object`.
- **Cupo por franjas** (A3-I-017): `noticias.ia.franjas` (4 por defecto, 1–24): en la franja k del día UTC solo se puede
  llevar gastado (k + 1)/franjas del tope de consultas, de unidades y de informes (300 → 75 hasta las 06:00 UTC, 150
  hasta las 12:00…).
- **Por modelo** (A3-I-017): las posturas y las predicciones guardan el modelo; `noticias_ia.marcador` y
  `inteligencia.evaluar` dan `por_modelo` (pestaña Evaluación → «Por modelo de IA»).
- **Panel** (A3-U-013): la postura dice «opinión alcista/bajista de la IA (sin evidencia)» u «opinión de la IA: esperar»,
  con el acierto medido a 24 h al lado (X % en N casos y D días frente a «decir siempre compra», y si es concluyente); va
  atenuada salvo que el marcador sea concluyente y el IC de la diferencia quede por encima de 0. Las claves sin cotejar
  llevan «(sin verificar)». En Inteligencia, la conclusión del análisis va rotulada «Opinión de la IA (sin evidencia de
  que acierte)» con el acierto de la evaluación, y los hechos con cifras sin respaldo, «(cifra sin verificar)».
- Después (`F3-02_despues.txt`): riesgo 14 con 200 moderados; impacto 90 con una fuente → «alto»; FAKECOIN descartado
  y la postura fuera; esquemas estrictos; cupo 75 / 150 / 300 a las 00:30 / 07:00 / 23:00; sin «▲ COMPRA».
- Pruebas: `tests/test_ia_medida.py` (17; con el código anterior fallan las 17). Actualizadas: `test_noticias` (ETH ya
  no sale si la noticia no lo nombra; el marcador lleva `por_modelo`; `noticias_ia` puede importar `math`) y
  `test_inteligencia` (BNB por «Binance» se descarta). Batería: 1640 OK.
- Ninguna entrada cambia: la IA no decide nada y ningún módulo de decisión lee sus archivos.

### F2-01 · El laboratorio valida la población que se opera

- Antes: `laboratorio.simular` solo aplicaba `sl_min`/`sl_max` y el filtro de costes. El veredicto, el IC que usaba
  `promocion.requisitos_apta` y el exceso de mercado eran de la regla SIN los filtros del bot ni su cartera.
- **Filtro de producción** (`laboratorio.FiltroProduccion`, misma regla que `bot.procesar_candidatas`): mercados del
  piloto real; régimen de BTC con su media (las estrategias de `excluir_estrategias` no pasan; sin dato de BTC, no
  entra); funding en contra de las 8 h anteriores ≤ `funding_max_en_contra_pct`; volatilidad extrema (la última vela de
  1 h cerrada > `volatilidad_extrema_atr` ATR, con las velas de 1 h que ya descarga el laboratorio). `simular(…,
  filtro=)` descarta la señal ANTES de simularla, sin ocupar la moneda (como en vivo).
- **Población** (`laboratorio.poblacion_produccion`): los MISMOS parámetros por tramo del walk-forward (y los finales en
  el holdout, respetando lo sellado), con el filtro, y luego la cartera del piloto (`riesgo.limites_efectivos` en modo
  real: 3 huecos, 1 % por operación, 3 % abierto, uno por moneda, mismo lado, por día y frenos con lo realizado). El
  veredicto usa las reglas de siempre (sin líneas base, que son de la regla sin filtros), la cartera, el exceso de
  mercado, el DSR por días, la meseta de los parámetros elegidos y la misma puerta de comparaciones múltiples. Queda en
  `estrategia_elegida.json → resultados.<clave>.poblacion_produccion`, con descartes por filtro, IC por días y la lista de
  lo que NO reproduce (horquilla, libro, persecución, enfriamiento y monedas ocupadas por otras estrategias, margen…).
- **Orden dentro de la vela** (A3): `validacion.cartera_produccion(…, semilla=)`: a igualdad de vela y fuerza, orden al
  azar reproducible (semilla del laboratorio) y horquilla del R medio con 20 órdenes al azar (`orden_en_la_vela`). Sin
  semilla, el orden de siempre.
- **Promoción**: `registrar_evidencias` guarda `poblacion_produccion` (estado, n, días, R, IC, exceso) y
  `requisitos_apta` exige «población como se opera … SUPERADA», y contrasta el R en vivo con SU IC y SU exceso de
  mercado. Una evidencia de un laboratorio anterior no lo trae: no cumple (falla cerrado).
- Panel: ficha de cada estrategia → «Cómo se opera» (veredicto, operaciones y días frente a la regla sin filtros, R, IC
  por días, horquilla por el orden y descartes).
- Con los datos sintéticos de la prueba de humo: ruptura 47 operaciones fuera de muestra → 27 como se opera (descartes
  por régimen), sin errores informativos. Con datos reales lo dirá el laboratorio del domingo.
- **No comprobado:** el criterio «coincide con `1A_backtest.py` (población prod) dentro de ±0,02 R» necesita las velas de
  15 min de Binance agregadas por el auditor, que no están en la nube. Los dos cálculos no son idénticos de todos modos
  (el auditor usa velas y funding de Binance; el laboratorio, Hyperliquid y su historia externa).
- Pruebas: `tests/test_poblacion_produccion.py` (6; con el código anterior fallan las 6), casos nuevos en
  `test_validacion_promocion` (la población no supera o falta → no apta) y la prueba de humo exige el bloque en cada
  estrategia. Batería: 1646 OK.
- No cambia ninguna entrada del simulado (el filtro solo se usa en esta medición; la promoción no abre nada). Cambia la
  huella (laboratorio, validacion, promocion).

### F2-02 · Salidas con resolución de 1 h

- Antes (`F2-02_medida.txt` en el scratchpad; datos sintéticos de 1 h agregados a 4 h, 6 monedas): con la vela de 4 h
  entera, «favorable − peor» del R medio era +0,050 R en ruptura y +0,075 R en retroceso (la auditoría estimó ~0,075 R).
  Con «peor», si en una vela se pasaba a sin pérdidas (o se cobraba el objetivo 1) y el precio había bajado ANTES, se
  contaba el stop recién movido.
- `SimSalida` separa los sucesos de una vela (`_sucesos`: stop, objetivos, sin pérdidas) del cierre de la vela
  (`_fin_vela`: stop dinámico y tiempo máximo); `paso()` hace lo mismo que antes. `paso_fino(finas, …)` recorre la vela
  gruesa con sus velas finas: los sucesos, vela fina a vela fina («peor» solo dentro de cada una); el stop dinámico, al
  cierre de la vela de 4 h, como el bot (CP-M04). `toca_algo` dice si la vela llega a algún umbral: si no, recorrerla
  por dentro da exactamente lo mismo y no se hace (ahorra cómputo).
- Laboratorio: `VELAS_FINAS` (las velas de 1 h que ya descarga) y `finas_de`: las cuatro velas de 1 h de cada vela de
  4 h, solo si están todas y reproducen su máximo, mínimo y apertura (tolerancia 0,05 %); si no, la vela entera, contada
  en `USO_FINAS`. Llega a los procesos en paralelo. Se aplica a todo lo que simula entradas de 4 h: variantes, walk-
  forward, líneas base, población de producción y estudio de salidas.
- `estudio_salidas` añade `sensibilidad_intrabar`: R con «peor» y con «favorable», su diferencia, la resolución
  efectiva y cuántas velas se recorrieron con 1 h o enteras.
- Después: «favorable − peor» = 0,000 R (ruptura) y 0,001 R (retroceso) con las velas de 1 h (< 0,02 R, criterio de
  aceptación); momentum no cambia (sin objetivo ni sin pérdidas antes de 1,5 R en esa muestra).
- **Queda para Roberto** (segunda parte de A1-Q-005): `ruptura` hereda `breakeven_tras_r` 1,0 del bloque global y su
  objetivo 1 está a 1,5 R. Cambiarlo cambia cómo se gestionan las operaciones en vivo: no se toca sin su decisión.
- Pruebas: `tests/test_salidas_1h.py` (7; con el código anterior fallan las 7): orden conocido dentro de la vela (baja y
  luego sube: no es stop; sube y luego baja: stop en la hora en que ocurrió), stop dinámico solo al cierre de 4 h,
  `paso_fino` sin velas = `paso`, `finas_de` (incompletas o que no casan: None) y la diferencia < 0,02 R con datos
  sintéticos. La prueba de humo exige `sensibilidad_intrabar`. Batería: 1653 OK.
- No cambia ninguna entrada (solo el laboratorio). Cambia la huella (estrategia.py, laboratorio.py). Los veredictos del
  próximo laboratorio serán algo menos negativos para las salidas con objetivo 1 o sin pérdidas.

### F2-04 · fuerza_4h con rebalanceo escalonado (opción a de Roberto) y sin pérdidas de ruptura

- Reproducido (datos sintéticos de `tests/test_salidas_1h.mercados`, 7 monedas, paseo aleatorio): con los mismos
  parámetros, el R medio de fuerza va de −0,331 a +0,754 según la fase del rebalanceo; las 6 fases juntas, +0,098 R en
  158 operaciones. La auditoría, con datos reales: −0,12 a +0,26.
- `senales.m_fuerza` admite `fase` (0 por defecto: la estrategia que opera no cambia) y `senales.fases_escalonadas`.
- En vivo (`motor._fuerza_escalonada`): las fases 14, 28, 42, 56 y 70 van SOLO en sombra como `fuerza_fase<N>_4h`
  (`solo_investigacion`, descarte «fase N del rebalanceo de fuerza: solo se mide en sombra»). La liga no las cuenta
  (`liga.catalogo` las salta). Config `fuerza_escalonada {activa, fases: 6}`, en `CONFIG_SIN_EFECTO`.
- Laboratorio: `estudio_fases` (solo fuerza, fuera de muestra): R por fase, rango y la cartera escalonada con su IC por
  días. Solo informa.
- Resto de F2-02 (Roberto: medirlo): `estudio_salidas → breakeven_en_tp1` cuando el sin pérdidas va antes del TP1
  (ruptura: 1 R frente a 1,5 R), emparejado por entrada y con IC. En los datos sintéticos, +0,067 R en 151 entradas
  (no significa nada: es un paseo aleatorio). En vivo no cambia nada.
- Panel: ficha de la estrategia → «Ritmo y estudios» (ritmo esperado sin filtros y como se opera, fases y sin pérdidas
  en el TP1). `ESTADO_ACTUAL.md` lleva la decisión.
- No reduce entradas: la fase 0 sigue igual y las fases nuevas nunca operan.
- Pruebas: `tests/test_fuerza_escalonada.py` (8; fallan en `1e42f93`). Batería: 1661 OK.

### F2-05 · Carry: una sola definición (opción a de Roberto)

- Antes: el laboratorio validaba «funding ≥ 20 %/año, sin tiempo máximo» y anualizaba por día invertido; la cuenta
  ficticia exige además neto adverso a 72 h > 0 (`logica.funding_minimo_neto_anual_pct` = 124,1 %/año) y sale a 336 h.
  El veredicto usaba la cifra por día invertido y el panel pintaba el listón del 20 %.
- `laboratorio.carry_regla_operada`: la regla de `carry/logica.py` (mismas funciones: `funding_esperado`,
  `horas_amortizacion`, `neto_esperado_pct`, salidas de `evaluar_salida` salvo la horquilla del contado) sobre la misma
  historia que `carry_realista`, cada 8 h, con los costes de `logica` (0,31 %). Fuera de muestra = los tramos del
  walk-forward (no hay parámetros), y holdout. Estado supera / no_supera / no_evaluable (< 10 ciclos), con IC y
  descartes de entrada por motivo. Va en `investigacion.carry_realista.regla_operada`.
- `resumen_carry` añade `rentab_anual_calendario_pct` (por día de calendario del tramo) a todos los bloques del carry.
- `veredicto._carry` juzga la regla operada con la rentabilidad por calendario (y el capital necesario sale de ella);
  sin ese bloque no juzga con la otra regla. `resumen_lab` la guarda.
- La regla del 20 %/año sigue solo como hipótesis prerregistrada (`preregistro.py`, sin tocar su huella): dos
  definiciones declaradas.
- Panel: el motor publica `criterios.funding_minimo_neto_anual_pct`; el radar lo usa como listón (el 20 % queda como
  marca gris), y la vista del carry añade «Lo que dice el laboratorio». `/api/carry → laboratorio`.
- `tests/test_carry.py`: `laboratorio.py` puede importar `carry.logica` (funciones puras, para validar la misma regla).
- Pruebas: `tests/test_carry_regla_operada.py` (9; 8 fallan en `a2caa01`). Batería: 1670 OK.
- En el PC: el próximo laboratorio dará la cifra real. Con los funding de hoy (≈ 2–9 %/año) lo esperable es «no_evaluable»:
  0 ciclos.

### F2-06 · Agresiva y TMI: seguir midiendo, con controles (decisión de Roberto)

- **A1-G-111** `logica.apal_con_stop` / `tamano_agresiva(lado=)`: el apalancamiento baja hasta que la liquidación (con el
  mantenimiento de Hyperliquid) queda al menos un 10 % más lejos que el stop. En una moneda de 20x máximo, con 20x y un
  stop del 2,6–3 %, la liquidación (≈ 2,56 %) llegaba antes. El riesgo del 5 % no cambia: solo el margen. Cuenta
  versión 6 (`cuenta.CAMBIOS_V6`; la liga abre versión nueva con muestra cero).
- **A1-G-102** el TMI usa la misma función (antes 0,8/apal sin mantenimiento).
- **A2-S-011** `motor._info` y `velas_binance_1m`: un corte de red o una respuesta que no es JSON son `ErrorApi` (se salta
  esa moneda; la pasada sigue).
- **A1-G-107** controles por cada señal que la versión actual operaría (solo miden, 1x, mismo stop en % y mismas
  salidas): el lado contrario en la misma moneda (`CTR-…`) y el mismo lado en otra moneda del universo con su vela recién
  cerrada, elegida al azar con semilla fija por señal (`AZA-…`). Eventos `control_cerrado` (la liga no los cuenta como
  referencias). Panel → Agresiva → «¿Aporta la señal?» (`panel.controles_agresiva`): diferencia emparejada con IC90
  por días. `MAX_REFERENCIAS` 300 → 600.
- **A1-G-112** `motor._sesgo_disparo`: en cada pasada, por posición abierta, (marca − cierre de Hyperliquid) y (Binance −
  Hyperliquid) del último minuto cerrado, en R y con el signo del lado; en el estado (`sesgo_disparo`). Solo mide.
- **A1-G-106** `agresiva.historia --universo hl`: universo diario por volumen de Hyperliquid (velas diarias públicas de
  `/info`, con el mínimo `volumen_min_usd` de 20 M$ como en vivo) en `agresiva_historia_hl.json`. El informe dice el
  universo (`fuente_universo`, limitaciones) y el panel enseña las variantes juntas («Variantes de la prueba»).
- **A1-G-110** `--sin-techo-stop`: la misma historia sin el techo del 3 % (stop = 1,5 × ATR), en su propio archivo
  (`agresiva_historia_sin_techo.json` / `_hl_sin_techo.json`).
- **A1-G-109** `motor.por_version`: cada versión de reglas con su fecha de registro y solo las operaciones abiertas
  después (y antes de la siguiente). Panel → Agresiva → Reglas del juego → «Por versión de reglas».
- **A1-G-103** caída de la capa B del TMI por etapa (≤ 100 %; antes 182,8 %). **A1-G-104** R:R con el objetivo del
  indicador; nivel antes de 1R = 1:1. **A1-G-101** capa A rotulada «teórica (mira dentro de la vela)».
- **A1-G-115, medido aquí** (`agresiva/tmi/divergencia.py`, `audit/agresiva/tmi/divergencia_2026-12-12.json`): BTC, ETH,
  SOL, XRP y DOGE; 6 cortes entre 02/2025 y 07/2026 y 4 semanas después de cada uno. Con historia completa y cortada, 43 y
  43 operaciones; coinciden todas (0 % distintas). Límites: la siembra se hizo con velas agregadas de las mismas de
  15 min (en vivo vienen de Hyperliquid) y la muestra es corta. Detalle en `audit/agresiva/tmi/INFORME.md`, sección 17.
- **Para Roberto:** A1-G-105 (la v5 no tiene ventaja: los controles lo medirán), A1-G-113 (riesgo del 5 %: solo
  simulado, nunca real; sin cambios por su decisión) y A1-G-114 (exportar el CSV de TradingView y pasar `paridad.py`).
- **En el PC (Binance devuelve 451 desde la nube):** `python -m agresiva.historia --universo hl` y
  `python -m agresiva.historia --sin-techo-stop`. Sus cifras completan A1-G-106 y A1-G-110.
- Pruebas: `tests/test_agresiva_controles.py` (24; las 24 fallan en `30757e1`). `tests/test_agresiva.py`: la migración
  llega ya a la versión 6. Batería: 1694 OK.

### F3-01 · Cerebro: rediseñado y juzgado (decisión de Roberto)

- **A3-I-014** `mercado_unificado`: fuera `dif_funding8h` (compartía la media de funding de Hyperliquid con `funding8h`:
  el funding entraba dos veces). `VERSION_RASGOS` 2. `cerebro.correlaciones` informa en cada laboratorio de la
  correlación entre cada par de rasgos (`cerebro.<iv>.correlaciones`, límite 0,7); la cifra con datos reales sale del
  próximo laboratorio.
- **A3-I-003** `cerebro.Modelo` sin indicadores de «falta»: un rasgo sin dato vale 0 tras tipificar (antes, faltar los
  cuatro externos sumaba +0,28 R). Un modelo guardado con el formato viejo no carga. El modelo que se despliega se entrena
  solo con candidatas cerradas antes del holdout menos el embargo (`holdout_excluido`, `holdout_desde`); antes se
  reentrenaba con todo.
- **A3-I-002 / A1** `cerebro.por_estrategia`: por estrategia, mejora = R medio de lo que elige − R medio de todas sus
  propuestas fuera de muestra, con IC90 por bloques de días (`vd.ic_por_bloques`); «aporta» solo con IC inferior > 0 y
  30 días o más. `cerebro.juicio`, regla fijada de antemano y aplicada por el laboratorio sin intervención:
  - vigente: supera y aporta en alguna estrategia;
  - archivado: no supera, o supera y no aporta en ninguna;
  - no_evaluable: sin días suficientes.

  Archivado = el modelo se guarda con `archivado` y `juicio`; su opinión se sigue registrando en sombra y en real nunca
  decide (`cerebro_vivo` lo rechaza aunque diga «supera»). Panel → Estrategias → Cerebro: columna «Juicio» y desplegable
  por estrategia.
- Efecto al desplegar: el `cerebro_modelo.json` vigente (versión de rasgos 1) deja de cargarse; el cerebro se abstiene
  hasta el laboratorio del domingo, que genera el nuevo. Solo se pierde su medición en sombra esos días: no decide nada
  (ADR-001). La liga de las direccionales abre versión nueva (todas en Sombra; ruptura y fuerza operan por decisión de
  configuración: no quita entradas).
- La separación de operaciones reales y sombras modeladas del probador en vivo (resto de A3-I-002) no se ha tocado: el
  juicio es del laboratorio.
- Pruebas: `tests/test_cerebro_rediseno.py` (9; las 9 fallan en `b83d9d2`); `tests/test_cerebro.py` y
  `tests/test_ablaciones.py` sin `dif_funding8h`.

### F2-07 · Frenos del real en la réplica y huecos heredados

- **A1-Q-009** La réplica del piloto (nivel 2) ya aplicaba desde RA-03 la pérdida diaria (el más prudente entre
  `piloto_real` y `TECHOS_REAL`, 3 %) y la parada por `perdida_max_usd` (46 $); se comprueba en la prueba nueva. Nuevo:
  `replica_piloto.SALTO_FIJO_PCT` (20 %) mide, en cada apertura aceptada, cuánto se perdería si el precio saltara un 20 %
  en contra de todas las posiciones del mismo lado (`con_limites.salto_fijo` y `reglas_real.salto_fijo`: peor pérdida,
  límite y aperturas por encima). Solo mide: no descarta nada. Panel → Operaciones → Piloto real → «Si el precio saltara
  un 20 %».
- **Para Roberto:** llevar ese escenario al control `riesgo.comprobar_salto` del bot (en real o también en simulado) es
  una decisión suya. En simulado reduciría entradas; no se ha hecho.
- **A1-Q-008** (opción b del hallazgo, la que no reduce entradas): `bot._heredadas` identifica las posiciones abiertas
  que hoy ya no podrían abrirse (cartera de funding archivada, exploración amplia, estrategia archivada o cuyo estado no
  opera; en real no se evalúa el estado). Si una propuesta se descarta por «máximo de posiciones» y hay heredadas, el
  motivo dice «hueco ocupado por posiciones heredadas: TRUMP (cartera de funding archivada), …» y la decisión del ledger
  lleva `huecos_heredados`. `panel.motivo_corto` lo agrupa aparte («sin hueco: ocupado por posiciones heredadas») antes
  de los patrones de sombra (su texto dice «archivada»). No cambia qué se descarta.
- Pruebas: `tests/test_frenos_replica_heredadas.py` (6; 5 fallan en `a20f0e8`, la sexta comprueba los frenos de RA-03).

### F2-08 · Realismo del simulado y paridad automática

- **A2-E-010** `papel._velas_1m` pide las velas de 1 min por páginas: Hyperliquid devuelve como mucho 5 000 y son las
  MÁS RECIENTES del rango, así que si el lote viene lleno y empieza después del inicio se pide el tramo anterior (hasta
  `MAX_PAGINAS_1M` 4, ~13,9 días). Si aun así falta el principio (Hyperliquid solo guarda las 5 000 últimas, o la
  petición falla), `_recuperar_hueco` lo anota en `huecos_recuperados` como `tramo_incompleto` (desde, hasta, minutos)
  y en el log: lo que pasara ahí no se repasa ni se inventa. Holgura de 5 min (`HOLGURA_INICIO_1M`) para minutos sin
  operaciones. Un hueco de 6 días con todas las velas disponibles se cubre entero (prueba).
- **A2-E-012** `papel._funding` paga la hora que TERMINA con la tasa pagada de `fundingHistory` (la misma vía que las
  horas perdidas de CP-M15: `_tasas_pagadas` + `_aplicar_funding`), con el oráculo de ahora. Si Hyperliquid aún no la ha
  publicado, espera hasta `ESPERA_FUNDING_S` (600 s) consultando cada 30 s; pasado el plazo, paga con la predicha del
  contexto marcada `estimada` (`fuente` en cada evento). Prueba de diferencia nula frente a `fundingHistory` en una
  muestra de horas. `papel.MODELO` 7 (entra en la huella).
- **A1-Q-019** La paridad pasa a `paridad_lab.py` («sin efecto»; `estudios_ext/paridad.py` queda como envoltorio para
  ejecutarla a mano): causa de cierre normalizada (texto antes del paréntesis), salida y duración GUARDADAS en el plan de
  cada operación (si no constan, las de la configuración; `con_salida_de_la_operacion`), operaciones ampliadas aparte
  (comparadas con su resultado sin ampliación, estimado), desglose por causa con IC al 95 % y diferencia global con IC.
  El laboratorio la ejecuta al final de cada ejecución (`informativo("paridad", …)`): bloque `paridad` en
  `estrategia_elegida.json` y el detalle con las filas en `registro/estudio_paridad.json`. No se añade el deslizamiento
  de los stops a los costes del laboratorio (instrucción del encargo): el desglose por causa solo informa de cuánto
  peor salen los stops en vivo.
- **A3-I-018** `paridad_lab.equivalencia`: en cada laboratorio, por moneda, velas de 1 h de Hyperliquid archivadas por el
  bot frente a la serie externa aceptada (la que ya tiene en memoria el ampliador, sin descargas nuevas): p95 y mediana
  de la diferencia de cierre en pb y correlación de la rentabilidad de 4 h. Marca las monedas con p95 > 15 pb o
  correlación < 0,999 (bloque `equivalencia_mercados`). Solo informa: no cambia qué datos usa el laboratorio.
- Pruebas: `tests/test_paridad_simulado.py` (14; en `e6270e9`, con `paridad_lab.py` copiado, fallan 7: las 6 de papel y la
  del laboratorio; las demás prueban el módulo nuevo); `tests/test_simulacion_riesgo.py` adaptada (la hora actual ya no
  se paga con la predicha salvo pasado el plazo, marcada «estimada»).

### F2-09 · Preregistro, ballenas, manifiesto, docstrings y tramos de stop

- **A1-Q-013** El prerregistro formal de `ruptura_4h_regimen` NO se edita (cambiaría su ID `pre-2132d40c36e5`; la
  huella de la hipótesis, 5271f5bf4aff, no incluye la salida). Se publica junto a su estado una fe de erratas
  (`preregistro.FE_DE_ERRATAS`, `publicacion_formal`): el texto original, la salida REAL generada desde
  `senales.MODULOS["ruptura"]` sobre el bloque «salida» del laboratorio (`salida_real`: TP1 1,5 R con el 50 %,
  objetivo 4 R, sin pérdidas a 1 R, trailing 1,5 R, 30 velas) y la ventaja mínima detectable (0,72 R con 30
  operaciones) con la nota de que un «rechazada» no basta para archivar la estrategia. Panel → Estrategias → En vivo →
  Hipótesis prerregistradas.
- **A1-Q-015** `seleccion.guardar_ranking`: una foto al día (UTC) del ranking de cuentas (≥ 100 k$, solo los campos que
  usa la selección) en `datos_archivo/ranking_ballenas/AAAA-MM-DD.json.gz`, desde el bot (`_seleccionar`, cada vez que
  refresca) y desde el laboratorio. El veredicto de ballenas del laboratorio lleva `universo` (cómo se eligió, sesgado
  por supervivencia, desde qué fecha habrá fotos) y `sesgado: true`; sigue sin `supera` (no reactiva nada). Elegir el
  grupo de cada periodo con el ranking de su fecha queda para cuando haya historia (`historia_suficiente`).
- **A1-Q-017** `manifiesto_datos.construir` compara solo los meses COMPLETOS en los dos manifiestos (`_meses_completos`:
  sin el último y sin el primero si la serie no empieza en su primer instante). El caso de la auditoría (ventana
  29/11/2022–29/11/2026 y una semana después) da `[]` y una alteración deliberada en un mes intermedio se detecta.
- **A1-Q-018** `experimentos.FICHAS`: ficha `cartera_funding` (la regla operada, archivada, y en qué se diferencia del
  estudio B) y ficha `estudio_b_factor_funding_hl` (B con datos de Hyperliquid, congelada hasta que Roberto la
  prerregistre; con 232 $ no cabe: 20 patas a 10 $). Nada se agenda.
- **A1-Q-020** Docstring de investigación «costes ×2» (era ×1,5); el holdout de investigación solo se marca como visto
  si esa noche se examinó alguna idea (`marcar_holdout_visto`); con la búsqueda congelada las ideas del analista no se
  leen ni se borran (`pendientes_del_analista`); fichas y docstrings del holdout dicen «acumulativo con cadena de
  accesos» (antes «de un solo uso»).
- **A1-Q-022** `laboratorio.estudio_tramos_stop` (informativo, por estrategia: `resultados.<clave>.tramos_stop`): R fuera
  de muestra por tramo de distancia del stop (0-4, 4-6, …, 20-25 %) y las señales que descarta `sl_max` medidas
  quitando el límite en el mismo tramo (aproximado; el holdout no se toca). `laboratorio.SL_MIN_PCT/SL_MAX_PCT` ya no
  arrancan en un 8 fijo «como el bot» (desfasado): salen de `configuracion.DEFECTOS` y `configurar_globales` pone los
  de config.json. En «¿por qué no opera?» el motivo dice «stop más lejos de lo permitido (el límite validado,
  funcionando)». No cambia ni la selección ni el límite (sl_max 25 % por decisión de Roberto, 0.3).
- Pruebas: `tests/test_metodo_estudios.py` (16; en `2aeef51` fallan 15, la otra protege que el prerregistro no cambie);
  `tests/test_por_que_no_opera.py` con el texto nuevo del motivo.

### F3-03 · Defensas de las noticias

- **A3-I-007** `noticias._prologo_peligroso` recorre TODO el documento saltando comentarios, CDATA e instrucciones de
  proceso: un `<!DOCTYPE`/`<!ENTITY` en cualquier otro sitio se rechaza (también un comentario o CDATA sin cerrar). El
  caso `<!-- <x --><!DOCTYPE …>` de la auditoría se rechaza; un CDATA que cita «<!DOCTYPE html>» sigue entrando.
- **A3-I-008** `noticias.id_noticia` incluye la query sin los parámetros de seguimiento (`utm*`, `fbclid`, `gclid`,
  `mc_cid`…), ordenada: `?p=1` y `?p=2` dan ids distintos; con o sin `utm_source`, el mismo. Sin query el id no cambia
  (el archivo existente sigue valiendo).
- **A3-I-009** `NOMBRES_AMBIGUOS` (stellar, avalanche, pepe, sui): solo cuentan con una palabra cripto pegada (3
  palabras antes o 2 después) o con el ticker en mayúsculas; `NEAR` en un texto todo en mayúsculas necesita `$` o
  contexto. Los 5 casos de la auditoría dan lo esperado (ninguna moneda falsa).
- **A3-I-010** Retiradas `cointelegraph_es` (HTTP 410), `bitcoinmagazine` y `google_seguridad` (redirigen fuera de la
  lista blanca), en `noticias.FUENTES_RETIRADAS` con su motivo y su nivel (las noticias ya archivadas lo conservan); su
  error desaparece del estado. Cada fuente guarda `error_desde_ts` y el Taller avisa aparte de las que llevan más de
  24 h fallando sin parar. `noticias.equilibrar`: ninguna fuente pasa del 40 % de las noticias del estado (las que se
  ven y procesa la inteligencia) ni de las 150 del panel; se quedan las más recientes de cada fuente y el archivo
  guarda todas (`reparto` en el estado y en `/api/noticias`). Medido en vivo el 12/12 (GET): diariobitcoin era 128 de
  150 (85 %). Con menos de 3 fuentes no se puede cumplir y no se recorta («sin_equilibrio»).
- **A3-I-006** `noticias.sospechosa` normaliza (NFKC, letras cirílicas/griegas que imitan a las latinas, invisibles) y
  amplía la expresión: marca las 8 frases del corpus del auditor (antes 2) y ninguno de los 300 textos de las noticias
  en vivo del 12/12. `noticias_ia.externo`: titular y resumen van entre `<dato_externo>` (con «<» y «>» cambiados) en
  la lectura rápida y en el análisis profundo, y la lectura rápida recibe la marca `sospechosa`. `inteligencia`: la
  verificación cuenta aparte las fuentes sin texto sospechoso (`independientes_limpias`, `oficial_limpia`,
  `solo_sospechosas`); «crítico» exige verificación con fuentes limpias y un acontecimiento solo de textos sospechosos
  no da alertas.
- **A3-I-012** `contexto_externo._leer`: si el precio de una fuente vuelve a cuadrar, se quita su marca `no_coincide`.
- **A3-I-013** `tests/test_sin_analista_ia.buscar_groq` recorre todo el repositorio con `os.walk` (exclusiones
  explícitas: pruebas, entorno, `.git`; autorizados `noticias_ia.py` y el archivado `analista_ia.py`) y busca también
  `import groq`; una llamada plantada en `agresiva/tmi/` o `carry/` hace fallar la prueba.
- **A3-I-015** `inteligencia.cobertura_calendario`: si `calendario_macro.json` no cubre los próximos 45 días, el panel
  avisa «Calendario sin datos…» con la última fecha copiada de cada cita (hoy: FOMC 09/12/2026, IPC 13/01/2027). Las
  fechas de 2027 NO se añaden: federalreserve.gov y bls.gov no se pueden descargar desde la nube y no se inventan
  (queda para Roberto). Docstring de `calendario_macro` y comentario de `supervisor.ARCHIVADOS` corregidos (es una
  librería de datos del proceso del panel; no arranca hilos).
- Pruebas: `tests/test_noticias_defensas.py` (20) y
  `tests/test_sin_analista_ia.py` ampliada; `tests/test_noticias.py` adaptada (marca `sospechosa` enviada, etiquetas
  en el resumen, `?utm=1`). En `697eb5d`, de las 28 pruebas de los dos archivos fallan o dan error 24.

### F4-01 · Despliegue y VPS

- **A2-S-017** `investigacion.py` (la ronda) y `laboratorio_semanal.py` comprueban `experimentos.puede_agendarse` al
  empezar: lanzados por el temporizador de systemd salen con 0 y el motivo (hoy la investigación nocturna está
  congelada, ADR-002). Los estudios a mano (`--estudio-*`) no cambian.
- **A2-S-018** `cloudflare_linux.sh` instala cloudflared desde el repositorio firmado de Cloudflare (`pkg.cloudflare.com`,
  apt comprueba la firma; `CLOUDFLARED_VERSION` lo fija y lo retiene) en vez del `.deb` «latest» con `dpkg -i`;
  `cloudflare_windows.ps1` lee el token con `-AsSecureString`. No se ha podido ejecutar (sin Linux con red a Cloudflare).
- **A2-S-019** Unidades endurecidas: `ProtectSystem=strict` + `ReadWritePaths=/opt/bot-ballenas`, `ProtectHome=read-only`,
  `PrivateDevices`, `ProtectKernel*`, `ProtectControlGroups`, `ProtectClock`, `ProtectHostname`, `RestrictAddressFamilies`,
  `RestrictNamespaces`, `CapabilityBoundingSet=` vacío…; `MemoryMax=1G` en panel y agresiva. La copia sin `ProtectHome`.
  `systemd-analyze security --offline`: 8,5–8,7 «EXPOSED» → 3,1–3,3 «OK» en las seis. `instalar_vps.sh` ya no copia
  `bot-ballenas-carry.service`. El usuario aparte para el panel queda «a medio plazo», como dice la ficha.
- **A2-S-020** `iniciar_windows.ps1` instala `requirements-bloqueado.txt` (si falla en Windows, `requirements.txt` con un
  aviso, para que el bot arranque) y la marca de reinstalación mira los dos archivos; compara `pip freeze` con el
  bloqueado y avisa si difiere. Sin hashes (`--require-hashes`): habría que generarlos con pip-compile en el PC. Se aplica
  en el próximo arranque manual con `INICIAR.bat`.
- **A2-S-021** `actualizar_vps.sh` decide el proveedor como `instalar_vps.sh`: recordatorio solo en Oracle (si no, lo
  desactiva); no copia el servicio del carry; copia y activa también las unidades `.path`. `restaurar.sh` ya no manda
  arrancar `bot-ballenas-carry`.
- **A2-S-022** `copia_seguridad.sh`: no sincroniza si el ledger (actual + archivados) es más pequeño que en la última copia
  buena (avisa) y deja una foto semanal `semanales/AAAA-Wnn` que nunca borra; `restaurar.sh --semana AAAA-Wnn`. Que
  tampoco la pueda borrar el token exige una regla de bloqueo del cubo en Cloudflare (Roberto; `ACCIONES_ROBERTO.md` §3).
- **A2-S-023** `herramientas/probar-avisos.bat`: tres bytes BEL cambiados por «\a»; `tests/test_codificacion.py` prohíbe
  caracteres de control en .bat/.ps1/.sh/unidades.
- Pruebas: `tests/test_despliegue.py` (clase `DespliegueF401`, 6) y `tests/test_codificacion.py` (1). En `e518386`
  fallan 13 de las de esos dos archivos.

### F4-02 · Robustez de procesos e hilos

- **A2-E-013** La entrada con orden límite ya no bloquea el ciclo (antes, hasta 10 esperas de 2 s por entrada dentro de
  `gestor.abrir`). Con la orden en el libro la operación queda en `entrada_pendiente` (`gestor._dejar_pendiente`) y cada
  `conciliar()` hace UNA consulta (`_avanzar_entradas_pendientes`): al llenarse (del todo o en parte) o al vencer
  `espera_limite_seg`, `_terminar_entrada` cancela y confirma lo que quede, mide lo ejecutado y completa a mercado como
  antes. Mientras espera cuenta con el riesgo, el tamaño y el stop DEL PLAN (`riesgo.riesgo_salto`, `bot._resumen_riesgo`),
  nunca como riesgo desconocido (eso bloquearía entradas); su orden es del bot (no congela) y su posición parcial no es
  «externa». El aviso «ABIERTA» y el contador del día llegan al abrirse (`gestor.al_abrir` → `bot._al_abrir`).
  Coste: un llenado parcial queda sin stop hasta el ciclo siguiente (~`segundos_entre_ciclos`) en vez de ~2 s.
  `ordenes.entrada_sin_bloqueo: false` vuelve a la espera dentro del ciclo. No cambia cuántas entradas se intentan.
  `test_ordenes_seguras` y `campana_testnet.py` resuelven la entrada pendiente como el ciclo siguiente (los 10 escenarios
  siguen pasando en la cuenta simulada).
- **A2-S-005** Panel: `Manejador.timeout = 30` (una conexión a medias se cierra a los 30 s) y `panel.ServidorPanel` con
  como mucho 64 conexiones a la vez (las demás se cierran al llegar; contador `rechazadas`).
- **A2-S-010** `observabilidad.PATRONES_SECRETOS` enmascara `gsk_…` (Groq) y `usuario:clave@` dentro de una URL: los 7
  casos de la prueba 2B.
- **A2-S-012** `HiloCarry.detener(30)` para el hilo y espera a que termine la pasada en curso; `Bot.apagar` lo llama antes
  de nada (aviso en el log si no termina).
- **A2-S-013** Carry: cada pago de funding de más de 30 min se valora con la apertura de la vela de 1 h de su hora
  (`MotorCarry._precios_funding`, `candleSnapshot` en la lista blanca de lectura; si falla, la marca, como antes); la
  comisión de la venta/compra de igualación de patas entra en `comisiones_apertura`.
- **A2-S-014** `supervisor.HILOS`: `carry.lock`, la espera del apagado y noticias cada 5 min por defecto.
- **A2-S-015** Liga: `eventos_aplicados` se queda en los 2 000 más recientes; lo podado pasa a una marca de agua
  (`eventos_marca_ts`) y la recuperación no reaplica nada anterior; `_ya_aplicado` usa un conjunto en caché.
- Pruebas: `tests/test_robustez_f402.py` (13). En `cc0fde0` fallan o dan error 12 (la 13.ª es el modo con espera, que
  ya existía).

### F4-03 · Lo que solo importa en real

- **A2-E-009** `bot.crear_exchange`: el cliente firmante del modo real se crea con `timeout=TIMEOUT_API_SEG` (20 s; el SDK
  0.24.0 lo admite en `Exchange.__init__`). Antes, sin timeout, un envío colgado paraba el bucle hasta que el vigilante
  mataba el proceso a los 20 min.
- **A2-E-011** `Ejecutor.funding` pagina `userFunding` (500 por respuesta, desde el último pago recibido, sin duplicar,
  como mucho 50 páginas); la cuenta simulada devuelve como mucho 500, como la API, para que las pruebas lo ejerciten.
  Con menos de 500 pagos en la operación (todo el simulado de hoy) el resultado es el mismo.
- **A2-S-006** Telegram: `_llamar` lanza `ErrorTelegram` si la respuesta es HTTP ≥ 400 u «ok»: false (descripción
  enmascarada, nunca el token); un 429 espera `retry_after` (máx. 60 s) y reintenta; otro rechazo no se reintenta.
  Cada fallo queda en `bot.log`, en `Telegram.fallos` / `ultimo_fallo` y el componente «notificaciones» del sistema pasa
  a «degradado» (antes, «correcto» solo por haber token) hasta que salga otro aviso. `despliegue/avisos.py` imprime el código.
- **A2-S-009** `promocion.hash_codigo` incluye `requirements-bloqueado.txt` normalizado (`dependencias_normalizadas`:
  sin comentarios, ordenado, nombres en minúsculas): cambiar la versión del SDK o de eth-account invalida aprobaciones y la
  confirmación local del piloto; reordenar o comentar, no. Si falta el archivo, `ErrorHuella`.
- **A2-S-024** Pruebas de `Telegram.comandos()` con chat propio y ajeno, y mutaciones nuevas en `tests/mutaciones.py`
  (filtro de chat y timeout del cliente firmante).
- Pruebas: `tests/test_camino_real_f403.py` (15); las copias del código de cinco pruebas (también la de humo del
  laboratorio) incluyen ahora
  `ARCHIVOS_DEPENDENCIAS`. En `9a76518` fallan o dan error 12; las otras 3 describen lo que ya hacía bien (el filtro de
  chat y el funding sin tope).

### F4-04 · Huecos de pruebas

- **A2-S-016** Pruebas nuevas para lo que ninguna recorría:
  - `tests/test_informe_comprobar.py` (12): `informe.py` pasa del 0 % al 97 % y `comprobar.py` del 16 % al 80 %;
  - `tests/test_datos_api.py` (13): `datos.py`, del 38 % al 96 %;
  - `tests/test_investigacion_examen.py` (8): todos los disparadores y filtros de la gramática, sin mirar al futuro,
    `simular_idea`, `examinar` e informe; la investigación pasa del 41 % al 59 %;
  - `tests/test_tmi_historia.py` (4): las capas A, B y C del backtest del TMI, del 15 % al 71 %;
  - `tests/test_estudios_ext.py` (+3): el informe y el `main` del estudio B (46 % → 99 %) y el `main` de paridad
    (35 % → 95 %);
  - `tests/test_modulos_main.py` (3): en una COPIA y con la red cortada, importa los 99 módulos y ejecuta los `main()` de
    informe, comprobar, cerrojo_real, diagnostico, liga, referencias, promocion, `bot.py --validar-config` y la ayuda de
    bot, laboratorio, investigacion y laboratorio_semanal.
- Cobertura (coverage.py 7.18, `concurrency=thread`, sin las pruebas): 79 % → 82 % en total. Ningún módulo por debajo del
  50 %: el más bajo, `agresiva/tmi/paridad.py` y `mercado.py` (54 %). `laboratorio.py` da el 40 % medido solo en el proceso
  de las pruebas, porque la prueba de humo lo ejecuta en un proceso aparte; sumando las dos mediciones, al menos el 66 %.
- `tests/mutaciones.py` en una copia: **32 de 32 detectadas** (las 30 de antes y las dos de F4-03).
- La notificación por Telegram ya se cubrió en F4-03 (`tests/test_camino_real_f403.py`).

### F5-02 · Accesibilidad del panel

- **A3-U-011** contraste y tamaño:
  - «Cerrar todas las posiciones» (`button.peligro-btn`) lleva texto oscuro en el tema oscuro (7,18:1 sobre `#ff6b5e`;
    antes, blanco, 2,79:1) y blanco en el claro (5,56:1 sobre `#c42f22`, `--peligro-texto`);
  - los ⓘ miden 24×24 (borde transparente; el círculo visible sigue de 18 px y de 15 px en los KPI);
  - «Robustez por meses»: sin opacidad en el texto; cada casilla escribe su R («+0,3 R») con contraste pleno y la
    intensidad es una barra decorativa debajo (`--k`). Antes el resultado solo se leía por color o en un `title`;
  - estrategias apagadas (`.regleta-fila.apagada`): color `--texto-2` en vez de opacidad ,8 (la línea discontinua sigue).
- **A3-U-012** la cinta ya tenía un botón «Pausar» (no dependía del ratón): ahora se recuerda (`localStorage`
  «panel.cinta», comodidad visual, en la lista blanca de `tests/test_panel_web.py`). Las pestañas de
  `dom.pestanasVista` ya seguían el patrón APG desde F5-01 (role tab, `aria-controls`, `aria-selected`, tabindex
  itinerante, ← → Inicio Fin) y ninguna lleva `aria-pressed`; los grupos de filtros con `aria-pressed` no son pestañas.
- **A3-U-016** reproducido con `auditor3/scripts/3B_recorrido.js` (perfil iPhone 13) contra la copia local con datos
  del 29/11: 398 px en Sistema → Componentes y 413 px en Agresiva, igual que la auditoría. Un primer recorrido propio
  (viewport de 390 px sin el perfil del iPhone) no lo veía: en el emulador móvil el viewport de diseño se ensancha para
  encajar el contenido. Causas, encontradas ocultando elementos uno a uno:
  - un chip sin salto de línea («obsoleto (hace 13,8 d)», 184 px) dentro de una tarjeta de 175 px de la rejilla de dos
    columnas: en el móvil los chips de tarjetas, tablas y tiras pueden partirse (`white-space: normal`, `max-width: 100%`);
  - la etiqueta «sin datos» (58 px) de las columnas vacías del gráfico de barras, centrada sobre columnas de 6 px: va en
    vertical y la zona del gráfico recorta en horizontal (`.col-zona { overflow-x: clip }`).
  Además, `main` parte palabras largas y las celdas de `table.resp` usan `overflow-wrap: anywhere` en el móvil. Después:
  todas las vistas y pestañas del recorrido miden 390 px.
- **A3-U-011 (y 2)** el mismo recorrido marcaba los ⓘ y las cifras de la portada a 2,49:1 con datos viejos:
  `.resumen.obsoleto` ponía la tarjeta entera a opacidad ,55. Ahora la marca un borde ámbar discontinuo (con la nota que
  ya tenía) y no baja el contraste. Lo que el guion sigue marcando no son fallos de controles activos: botones
  deshabilitados (opacidad ,42; exentos) y `button.primario`, cuyo fondo es un degradado que el guion no lee (texto
  `#03121a` sobre `#6fd6ff`).
- **A3-U-018** `dom.reemplazar` conserva el estado de los `<details>` al repintar (los abiertos siguen abiertos y los
  plegados, plegados). Clave: `data-clave` o el texto del resumen sin cifras (los recuentos cambian) y su orden. No se
  aplica al cambiar de vista (`<main>`). Las fichas de las cerradas de la agresiva llevan `data-clave` con su id.
  Comprobado en el navegador con la liga: con el código de antes, «Condiciones de la siguiente puerta…» se pliega al
  repintar; ahora sigue abierta. Vale para la agresiva, la liga, el carry y cualquier vista que repinte con `reemplazar`.
- Pruebas: `tests/test_accesibilidad_f502.py` (11; en el commit anterior a F5-02 fallan 8 de las 9 primeras, la de
  pestañas APG ya pasaba; las dos del complemento fallan en `6a7169e`).
  `node --check` de los módulos tocados.

### F6-02 · Prerregistro de la próxima candidata (preparado, sin registrar)

- Detalle, motivo de la elección, alternativa y pasos para registrarlo: `registro_desarrollo/PRERREGISTRO_F6-02.md`.
- `preregistro.BORRADORES["ruptura_4h_produccion"]`: ruptura de 4 h con los parámetros del 22/11 (los de
  `ruptura_4h_regimen`), juzgada con la **población de producción** (filtros de entrada reproducibles, mercados y cartera
  del piloto, vacía en la fecha de registro) y con un cuarto criterio: IC inferior por días > 0 con costes al doble
  (`criterio: "ic_dias_costes_x2"`). El laboratorio solo recorre `HIPOTESIS`: el borrador no se evalúa ni cuenta.
- Preparado en el código: `preregistro.definicion_para_registrar` (no registra nada), el criterio nuevo en `juzgar` (las
  tres hipótesis registradas no lo llevan: huellas y comprobaciones iguales), `laboratorio.hipotesis_produccion` y
  `operaciones_prereg_produccion` (bloque informativo).
- **No registrado:** exige la aprobación expresa de Roberto (fecha de registro y corrección, por defecto α/4).
- F6-01 (revisión independiente) y F6-03 (campaña en testnet con `HL_TESTNET_*`) quedan pendientes: las hacen otras
  personas o Roberto.
- Pruebas: `tests/test_prerregistro_f602.py` (10).
