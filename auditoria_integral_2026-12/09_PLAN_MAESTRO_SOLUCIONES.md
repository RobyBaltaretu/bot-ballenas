# 09 — Plan maestro de soluciones

Plan del comité para los 104 hallazgos únicos no refutados de `06_REGISTRO_HALLAZGOS.md`: 2 P1, 21 P2 y 81 P3. Sigue
la sección 34 del encargo (fases 0 a 6) y la sección 35 (mantener, eliminar, mejorar, añadir y propuestas
descartadas).

**Esto es un plan, no una implementación.** La auditoría no ha cambiado código, configuración ni datos.

## Reglas que el plan respeta

1. **Las reglas de seguridad de `CLAUDE.md` no se tocan.** Ninguna tarea:
   - envía órdenes reales;
   - conecta una wallet;
   - toca `piloto_real` sin un arranque manual de Roberto;
   - convierte el simulado en real.
2. **Regla de Roberto vigente desde el plan de la auditoría independiente: «el bot tiene que seguir operando».**
   - Las tareas **obligatorias** no impiden, ni pausan, ni reducen las entradas del simulado.
   - Una tarea que reduciría la operativa está marcada como **«decide Roberto»** y no se ejecuta sin su aprobación
     expresa.
3. **Ninguna tarea promete más rentabilidad.** Las tareas de estrategia son **experimentos**: su resultado puede ser
   negativo, y entonces la acción correcta es archivar.
4. **Ramas y huella.** Cada fase va en su propia rama (`desarrollo/auditoria-integral-fase-N`), con un commit por tarea
   y su ID. Ninguna se fusiona sin que Roberto la revise. Cambiar archivos de `promocion.ARCHIVOS_CODIGO` cambia la
   huella y reinicia la evidencia: es lo esperado, y hay que decirlo en cada entrega.
5. **Pruebas.** La batería completa tiene que pasar antes de dar una tarea por terminada:
   `python -m unittest discover -s tests -t .`, hoy con 1 511 pruebas y sin red.

## Leyenda de cada tarea

| Campo | Qué dice |
|---|---|
| **Tipo** | OBLIGATORIA (arregla un defecto) o EXPERIMENTAL (mejora con resultado incierto) |
| **Hallazgos** | Los IDs que cierra |
| **Archivos** | Los principales; el detalle de líneas está en la ficha de cada hallazgo, en el 06 |
| **Prioridad** | P1 / P2 / P3, la del hallazgo más grave que cierra |
| **Complejidad** | baja (< 1 día), media (1-3 días) o alta (> 3 días) |
| **Beneficio** | Qué mejora, sin cifras de rentabilidad |

Cada tarea dice también qué hace y por qué, de qué depende, con qué evidencia, qué riesgos tiene, qué pruebas hacen
falta y cuáles son sus criterios de aceptación.

---

## Fase 0 — Críticas (inmediato; la primera, antes del domingo 13/12/2026 a las 08:53 UTC)

### F0-01 · Reparar el laboratorio semanal

| Campo | Valor |
|---|---|
| Tipo | OBLIGATORIA |
| Hallazgos | G01: A1-Q-001 y A3-I-001 |
| Archivos | `laboratorio.py` (`con_aprendizaje`, en las líneas 876-890, y su llamada en las 1554-1567); `laboratorio_semanal.py`; `taller.py`; una prueba nueva en `tests/` |
| Prioridad | **P1** |
| Complejidad | baja |
| Dependencias | ninguna |
| Beneficio | Vuelven los veredictos semanales, el modelo del cerebro se renueva y los periodos del veredicto vuelven a tener laboratorio |
| Evidencia | E1, reproducido por los tres auditores: `AttributeError` en `laboratorio.py:888` |

**Qué:**

1. Quitar `con_aprendizaje` y el campo `validacion_con_aprendizaje`. La memoria ya no decide nada desde el 30/11.
   Otra opción es que devuelva una lista vacía y lo anote.
2. Envolver cada bloque **informativo** del laboratorio para que, si falla, lo registre y siga. Los bloques que deciden
   tienen que seguir fallando en voz alta.
3. Añadir una prueba de humo que ejecute `laboratorio.main()` de principio a fin con datos sintéticos mínimos
   (`--desde-version` con una versión pequeña) y que falle ante cualquier excepción.
4. Hacer que la agenda reintente al día siguiente si el último código de salida no es 0, y que el Taller marque «mal»
   si `laboratorio_semanal.jsonl` tiene un código distinto de 0.
5. Lanzar un laboratorio a mano (`/laboratorio`) en cuanto esté desplegado.

**Por qué:**

- Lleva caído desde el 30/11 sin que nadie lo vea.
- El modelo del cerebro caduca el 13/12 a las 08:53 UTC. Hoy el cerebro solo mide, así que su caducidad **no reduce
  entradas**, pero deja de medir.
- Ninguna hipótesis prerregistrada avanza.

**Riesgos:**

- Cambia la huella (`laboratorio.py` está en `ARCHIVOS_CODIGO`). Es esperado: hoy no hay nada promovible.
- El laboratorio tarda ~1,5 h y escribe ~80 MB en `datos_lab_versiones/`.

**Pruebas:** la prueba de humo nueva, la batería completa y un laboratorio real en el PC.

**Criterios de aceptación:**

- Un laboratorio completo termina con código 0.
- `estrategia_elegida.json` y `cerebro_modelo.json` llevan una fecha posterior al 09/12.
- El Taller enseña el código de salida del último laboratorio.
- Si a la prueba de humo se le mete un `AttributeError`, la prueba falla.

### F0-02 · Freno de contraseñas separado para el acceso local y el túnel

| Campo | Valor |
|---|---|
| Tipo | OBLIGATORIA |
| Hallazgos | G04: A2-S-004 y A3-U-017 |
| Archivos | `panel.py` (`_autorizado`, `_fallos`) |
| Prioridad | P2 |
| Complejidad | baja |
| Dependencias | **Va antes de F0-03.** Si se pone la contraseña sin esto, un ataque desde internet bloquea a Roberto en su propio PC. |
| Beneficio | Roberto no queda bloqueado en su PC por un ataque desde internet |
| Evidencia | E15, reproducido |

**Qué:**

- Llevar contadores de fallos separados:
  - el acceso local (sin las cabeceras de Cloudflare) queda exento o con un cupo propio;
  - el túnel se cuenta por `Cf-Connecting-Ip`.
- Otra opción es delegar el freno en Cloudflare Access o en su WAF.

**Riesgos:** confiar en una cabecera que el atacante pueda falsificar. Solo es válida si la petición viene del túnel,
es decir, de 127.0.0.1 con `Cf-Ray`.

**Pruebas:** una prueba que haga 10 fallos con `Cf-Connecting-Ip` y después un acceso local con la clave correcta.

**Criterios de aceptación:**

- El acceso local con la clave correcta sigue funcionando tras un ataque remoto de fuerza bruta.
- El remoto queda frenado.

### F0-03 · Cerrar el panel público (contraseña y/o Cloudflare Access, más HSTS)

| Campo | Valor |
|---|---|
| Tipo | OBLIGATORIA |
| Hallazgos | A2-S-002 (y el pendiente 0 de `CLAUDE.md`) |
| Archivos | `.env` (lo edita **Roberto**, nunca el agente); `config.json` (`panel.tunel_sin_clave`); `panel.py`; la configuración de Cloudflare |
| Prioridad | P2 |
| Complejidad | baja |
| Dependencias | F0-02 |
| Beneficio | Nadie de fuera lee el estado ni la configuración del bot |
| Evidencia | E15. A3 obtuvo un 200 sin credenciales en `/api/datos`, `/api/taller` y `/api/carry`, aunque sin secretos en la respuesta |

**Qué:**

1. **Roberto** pone `PANEL_PASSWORD` en `.env`. El código ya desactiva `tunel_sin_clave` cuando hay contraseña (CP-A16).
2. Si lo prefiere, además una aplicación de Cloudflare Access delante del nombre público.
3. Activar HSTS en Cloudflare.
4. Después, quitar `tunel_sin_clave` del código y de `config.json`.

**Riesgos:** si Roberto olvida la contraseña, pierde el acceso remoto; el acceso local con F0-02 lo evita. Esta tarea
la decide Roberto (CP-A16, `ACCIONES_ROBERTO.md`).

**Pruebas:** las 4 rutas sin credenciales devuelven 401 o la página de Access; la batería del panel.

**Criterios de aceptación:**

- `curl` sin credenciales a `/api/datos` desde fuera devuelve 401 o 302 a Access.
- La respuesta lleva HSTS.

### F0-04 · Validar la cabecera Host (DNS rebinding)

| Campo | Valor |
|---|---|
| Tipo | OBLIGATORIA |
| Hallazgos | A2-S-001 |
| Archivos | `panel.py` (`_autorizado`, `do_GET`, `do_POST`); `config.json` (`panel.hosts_permitidos`, nuevo) |
| Prioridad | P2 |
| Complejidad | baja |
| Dependencias | ninguna |
| Beneficio | Una página maliciosa abierta en el PC no puede mandar comandos al panel |
| Evidencia | E15, reproducido |

**Qué:**

- Rechazar con 400 cualquier Host que no esté en {127.0.0.1:puerto, localhost:puerto, [::1]:puerto} más los nombres
  públicos configurados.
- Exigir `Origin` o `Sec-Fetch-Site: same-origin` también en el GET de la página que lleva el token.

**Riesgos:** dejar fuera un nombre legítimo. Por eso los nombres públicos se configuran.

**Pruebas:** Host ajeno → 400 sin token; POST rechazado; las pruebas actuales siguen pasando.

**Criterios de aceptación:** las 3 rutas de ataque del script `2B_seguridad_panel.py` quedan bloqueadas.

---

## Fase 1 — Funcionamiento (que el bot haga lo que dice y lo diga)

### F1-01 · Reintentar los cierres y avisar de una salida atascada

| Campo | Valor |
|---|---|
| Tipo | OBLIGATORIA |
| Hallazgos | G02: A2-E-001 (P1) y A3-U-023 |
| Archivos | `gestor.py` (`gestionar`, `cerrar`, `vigilar_liquidacion`); `bot.py`; `panel_web/assets/js/vistas/inicio.js`; `taller.py` |
| Prioridad | **P1** |
| Complejidad | media |
| Dependencias | ninguna |
| Beneficio | Ninguna operación queda sin gestión (tiempo máximo, trailing, sin pérdidas, liquidación) |
| Evidencia | E11, reproducido por A2, A1 y A3 |

**Qué:**

1. En cada ciclo, si `op["estado"] == "cerrando"`, volver a llamar a `cerrar(op, op["causa_pendiente"])` con un
   contador de intentos.
2. A partir de N fallos, congelar esa moneda y lanzar un incidente.
3. Cancelar los objetivos solo **después** de confirmar que la lectura de la cuenta funciona.
4. Avisar también cuando `leer()` devuelve `None` dentro de `cerrar()`.
5. Permitir que `vigilar_liquidacion` vigile también las operaciones en «cerrando».
6. En el panel, un aviso «mal» si una posición está en «cerrando» durante más de 2 ciclos o si se ha pasado su
   `limite_ts`. En el Taller, una comprobación «salidas pendientes».

**Riesgos:**

- Un reintento en bucle contra un exchange que rechaza: lo evita el tope de N intentos.
- Cambia la huella (`gestor.py`).

**Pruebas:**

- `2A_cerrando_sin_reintento.py` termina con la posición cerrada en los dos escenarios.
- Prueba unitaria del contador y del incidente.

**Criterios de aceptación:**

- Ninguna operación sigue en «cerrando» más de N ciclos sin un incidente visible.
- La causa final es «tiempo máximo» cuando corresponde.

### F1-02 · La parada experimental: proporcionada, visible y con salida desde el panel

| Campo | Valor |
|---|---|
| Tipo | OBLIGATORIA |
| Hallazgos | G03: A2-E-008, A2-E-014, A3-U-025 y A2-S-007 |
| Archivos | `parada_experimental.py`, `bot.py` (`_parada_experimental`, `bloqueos_entrada`, `panel_datos`), `panel.py` (`COMANDOS_TALLER`), `taller.py`, `alertas.py` |
| Prioridad | P2 |
| Complejidad | media |
| Dependencias | ninguna |
| Beneficio | Un corte de red breve ya no para todas las entradas sin que nadie lo vea, y se puede revisar desde el propio PC. **No reduce entradas: evita una parada injustificada.** |
| Evidencia | E12, reproducido |

**Qué:**

1. Para el motivo «error de ejecución», exigir que dure (por ejemplo, degradado más de 15 min) o que se repita, o
   limitarlo al modo real.
2. Cuando la parada está activa, añadirla a `self.bloqueos` y publicar `panel_datos.parada` con {activa, desde,
   motivos}.
3. Añadir `/revisarparada` a `COMANDOS_TALLER`, solo desde el propio equipo y con un campo de confirmación.
4. Enviar las alertas del Alertador también al panel y al feed, no solo a Telegram.

**Riesgos:** relajar una protección que en real debe saltar enseguida. Se mantiene igual en real.

**Pruebas:**

- `2A_parada_por_degradado.py`: en simulado, la parada no sigue activa tras recuperarse la red.
- `A2_rc_parada_invisible.py`: con la parada activa, `operando` es false.

**Criterios de aceptación:**

- Con una parada activa, la portada no dice «Todo en orden».
- La parada se revisa desde el Taller.
- Al revisarla, todo vuelve a «ok».

### F1-03 · Persistencia y recuperación tras un corte

| Campo | Valor |
|---|---|
| Tipo | OBLIGATORIA |
| Hallazgos | A2-E-002, A2-E-003, A2-E-004, A2-E-005, A2-E-006, A2-E-007 y A1-Q-021 |
| Archivos | `gestor.py` (`_cancelar_huerfanas`, `conciliar`, `tam_mayor`); `bot.py` (`cargar_estado_seguro`); `ledger.py` (`registrar`, `_rotar_si_hace_falta`); `papel.py` (`__init__`, guardado); `trazabilidad.py`, `revision_proceso.py`, `feed.py`, `curva_valor.py` |
| Prioridad | P2 |
| Complejidad | alta |
| Dependencias | ninguna; mejor después de F1-01 |
| Beneficio | Un corte o un reinicio no congelan mercados, no duplican stops y no pierden eventos contables |
| Evidencia | E13, reproducido; A1 repitió R4, R6b y R7-R11 |

**Qué:**

1. **A2-E-002:** adoptar como propia la orden cuyo cloid conste en el ledger para una operación abierta. Si es un
   stop, adoptarla como stop. Antes de congelar, explicar el exceso con los fills de la ampliación. Guardar
   `ampliacion_intentada` antes de enviar la ampliación.
2. **A2-E-003:** si hay un `estado.json.danado-*` más reciente que el último estado válido, no arrancar. Escribir con
   `fsync` antes de `os.replace`.
3. **A2-E-004:** si el ledger no acaba en `\n`, escribir un `\n` antes del siguiente evento.
4. **A2-E-005:** usar `compat.reemplazar` en la rotación y, si aun así falla, aplazar la rotación con un aviso.
5. **A2-E-006 y A1-Q-021:** una sola función de deduplicación de cierres en `ledger.py`, que usen todos los lectores.
   No reinventar la causa del cierre.
6. **A2-E-007:** copia `.bak` y escritura atómica de `papel.json`. Si está dañado, no entrar en un bucle de
   reinicios.

**Riesgos:** son cambios en el núcleo contable; cambian la huella.

**Pruebas:**

- Los escenarios R4, R4b, R5c, R7d, R9 y R10 de `2A_reinicios.py` dan el resultado esperado de su ficha.
- Una prueba de que `trazabilidad`, `feed` y `curva_valor` dan el mismo cierre que `ledger.operaciones`.

**Criterios de aceptación:** los criterios de cada ficha (06).

### F1-04 · Que el Taller vigile lo que dice vigilar

| Campo | Valor |
|---|---|
| Tipo | OBLIGATORIA |
| Hallazgos | A3-U-005, A3-U-006 y A3-U-015 |
| Archivos | `taller.py`, `panel_web/assets/js/vistas/inicio.js` |
| Prioridad | P2 |
| Complejidad | media |
| Dependencias | F0-01 (código del laboratorio) y F1-02 (parada) |
| Beneficio | Lo que se dice sano está comprobado |
| Evidencia | A3, captura en vivo del Taller: 20 «ok» con el laboratorio caído |

**Qué:**

- Comprobaciones nuevas:
  - carry: hilo vivo y `ts` ≤ 3 × intervalo;
  - TMI: `tmi_estado.ts`;
  - noticias e inteligencia: `ts` y fuentes en error;
  - liga: bloqueadas o caducadas;
  - parada experimental;
  - código de salida del laboratorio.
- Si la agresiva está parada, «aviso», salvo que se apagara a propósito.
- Leer los JSON con `compat.leer_json`.
- Con datos viejos, las tarjetas dicen «sin datos recientes» en vez de «Permitidas».

**Riesgos:** más avisos al principio, porque aparecen los problemas reales.

**Pruebas:** parar el hilo del carry o el TMI pone el Taller en «aviso» en 2 revisiones como máximo; prueba unitaria
por cada comprobación.

**Criterios de aceptación:** ningún subsistema sin vigilar sale en verde.

### F1-05 · Contestar «¿por qué no está operando?»

| Campo | Valor |
|---|---|
| Tipo | OBLIGATORIA |
| Hallazgos | G05: A3-U-003 y A1-Q-022; A3-U-022 |
| Archivos | `panel.py` (agregado de motivos de descarte), `panel_web/assets/js/vistas/inicio.js`, `operaciones.js` |
| Prioridad | P2 |
| Complejidad | media |
| Dependencias | F1-02 (que la parada aparezca como un motivo) |
| Beneficio | Roberto ve en segundos por qué no entra nada. Hoy los motivos son: stops por encima de `sl_max`, régimen de BTC, mercado fuera del piloto y huecos llenos. **Solo presentación: no cambia ninguna regla.** |
| Evidencia | E23 (A3 y A1, mismo desglose) |

**Qué:**

- En Inicio, una línea «Última entrada hace X · propuestas en 24 h: N · descartadas por: …» con los 3 motivos
  principales.
- Un aviso ámbar si pasan más de K días sin entradas cuando las entradas están permitidas.
- En Descartes, el motivo en la lista y las estrategias apagadas separadas.

**Riesgos:** la tentación de «arreglar» el silencio subiendo `sl_max`. **No hacerlo**: A1-Q-022 muestra que el tramo
de stops del 10-12 % es el peor (−0,141 R, n 507).

**Pruebas:** una prueba del agregado con descartes sintéticos.

**Criterios de aceptación:** desde Inicio se lee en menos de 30 s cuánto hace de la última entrada y sus 3 motivos.

### F1-06 · Una sola cifra de resultado, y el precio de entrada sin la ampliación

| Campo | Valor |
|---|---|
| Tipo | OBLIGATORIA |
| Hallazgos | A3-U-001, G06 (A1-Q-007 y A3-U-008), A3-U-019 y A3-U-007 |
| Archivos | `ledger.py` (`operaciones`, nuevo `resumen_cuenta(desde=)`), `panel.py`, `revision_proceso.py`, `operaciones.js`, `inicio.js` |
| Prioridad | P2 |
| Complejidad | media |
| Dependencias | F1-03.5 (deduplicación única) |
| Beneficio | «¿Cuánto gana?» tiene una sola respuesta, y coincide con el saldo |
| Evidencia | E26; la autocorrección de A1 se debió a este defecto |

**Qué:**

1. Un único cálculo, que usen Inicio, Historial, «Por vía» e informe.
2. El Historial muestra por defecto desde la última puesta a cero, con un selector «Todo el registro».
3. El ámbito, escrito junto a cada cifra.
4. El precio y el deslizamiento de entrada, calculados solo con los fills de la entrada original; la ampliación,
   aparte.
5. El gráfico del saldo sin caídas falsas.
6. Los estados del Historial, correctos: una posición abierta no es «completada».

**Riesgos:** las cifras históricas del panel cambian. Hay que explicarlo en la entrega.

**Pruebas:** una prueba que compare las cuatro vistas con saldo − saldo inicial.

**Criterios de aceptación:**

- Las cuatro vistas dan el mismo n y el mismo neto para el mismo ámbito.
- XMR enseña su precio de entrada real.

### F1-07 · Quitar la etiqueta «cerebro» donde el cerebro no decide

| Campo | Valor |
|---|---|
| Tipo | OBLIGATORIA |
| Hallazgos | G07 (A3-U-002 y A1-Q-012) y A3-U-010 |
| Archivos | `ledger.py` (`via_decision`), `taller.py`, `inicio.js`, `estrategias.js`, `operaciones.js`, `carry.js` |
| Prioridad | P2 |
| Complejidad | baja |
| Dependencias | ninguna |
| Beneficio | El panel dice quién decide de verdad |
| Evidencia | A1 y A3, por separado |

**Qué:**

- Vías «configuracion» (`SIMULADO_VALIDACION`) y «liga», por delante del cerebro cuando este solo mide.
- La opinión del cerebro se guarda aparte («habría dicho…»).
- Reescribir los textos obsoletos (A3-U-010).

**Riesgos:** cambia la huella (`ledger.py`).

**Pruebas:** la HYPE del 03/12 sale como «configuración»; un grep de textos.

**Criterios de aceptación:** ningún texto dice que el cerebro decide mientras `ESTADO_ACTUAL.md` diga que solo mide.

### F1-08 · Restaurar la configuración solo dentro de la lista blanca

| Campo | Valor |
|---|---|
| Tipo | OBLIGATORIA |
| Hallazgos | A2-S-003 y A2-S-008 |
| Archivos | `config_panel.py` (`restaurar`) |
| Prioridad | P2 |
| Complejidad | baja |
| Dependencias | ninguna |
| Beneficio | Restaurar desde el panel no cambia en silencio claves protegidas |
| Evidencia | reproducido (2B) |

**Qué:**

- Calcular la diferencia completa.
- Rechazar los cambios fuera de la lista blanca, o restaurar solo la lista blanca.
- Anotar todas las rutas cambiadas.
- Arreglar el mensaje de error, que hoy sale troceado letra a letra.

**Riesgos:** ninguno relevante.

**Pruebas:** una restauración con una clave fuera de la lista blanca se rechaza y queda anotada.

**Criterios de aceptación:** los de la ficha de A2-S-003.

---

## Fase 2 — Estrategias, validación y riesgo

Las tareas F2-01 a F2-03 son OBLIGATORIAS **antes de cualquier promoción**: arreglan el instrumento de medida. Las
demás son EXPERIMENTALES o las decide Roberto.

### F2-01 · El laboratorio valida la población que se opera

| Campo | Valor |
|---|---|
| Tipo | OBLIGATORIA antes de promocionar |
| Hallazgos | A1-Q-002 (P2 hoy; **P1 antes de promocionar**). También deja medible A1-Q-006 (ni ruptura_4h ni fuerza_4h tienen ventaja demostrada): esa conclusión no se «arregla», se vuelve a medir con la población correcta |
| Archivos | `laboratorio.py` (`simular`), `validacion.py`, `promocion.py` (`requisitos_apta`) |
| Prioridad | P2 → P1 |
| Complejidad | alta |
| Dependencias | F0-01 |
| Beneficio | El veredicto habla de lo que de verdad se opera |
| Evidencia | E2 (A1). A2 no encontró fugas; A3 lo confirma |

**Qué:**

- Simular, como opción, los filtros que se pueden reproducir con datos históricos:
  - régimen de BTC;
  - `funding_contra`;
  - volatilidad extrema de 1 h;
  - los 10 mercados del piloto;
  - la cartera de 3 huecos.
- Publicar en `estrategia_elegida.json` un bloque `poblacion_produccion` con n, R, IC y veredicto, junto al de la
  regla sin filtros.
- `promocion.requisitos_apta` exige el primero.
- El orden de recorrido dentro de una vela, documentado y aleatorizado con una semilla (A3).

**Riesgos:**

- Las muestras serán menores: es más difícil llegar a «supera». Es lo correcto.
- La horquilla y la profundidad del libro no se pueden reproducir: hay que declararlo.

**Pruebas:** reproducir con `1A_backtest.py` (población «prod») y que coincida dentro de ±0,02 R.

**Criterios de aceptación:** cada estrategia operada tiene su `poblacion_produccion` y la promoción la usa.

### F2-02 · Salidas con resolución de 1 h o menos

| Campo | Valor |
|---|---|
| Tipo | OBLIGATORIA antes de promocionar |
| Hallazgos | A1-Q-005 |
| Archivos | `estrategia.py` (`SimSalida`), `laboratorio.py` (`estudio_salidas`) |
| Prioridad | P2 |
| Complejidad | media |
| Dependencias | F0-01 |
| Beneficio | Sin la penalización artificial de ~0,075 R a las salidas con sin pérdidas y cobro parcial |
| Evidencia | E3 |

**Qué:** simular cada vela de 4 h con sus velas de 1 h (que ya están en el laboratorio) y mantener «peor» solo dentro
de la vela fina.

**Riesgos:** más tiempo de cómputo.

**Pruebas:** la diferencia entre «peor» y «favorable» baja de 0,02 R.

**Criterios de aceptación:** `estudio_salidas` y el veredicto se calculan con una resolución de 1 h o menos.

### F2-03 · Una sola utilidad estadística: IC por bloques de días y un solo DSR

| Campo | Valor |
|---|---|
| Tipo | OBLIGATORIA antes de promocionar |
| Hallazgos | A1-Q-011, A1-Q-014, A1-Q-016 y A3-I-004 (la parte estadística) |
| Archivos | `validacion.py`, `referencias.py`, `liga_metricas.py`, `investigacion.py`, `inteligencia.py`, `noticias_ia.py` |
| Prioridad | P2 |
| Complejidad | media |
| Dependencias | ninguna |
| Beneficio | Las puertas y los marcadores no confunden 30 observaciones de 5 días con 30 independientes |
| Evidencia | patrón transversal confirmado por A1 y A3 |

**Qué:**

- `validacion.ic_por_bloques(dias)` como única utilidad, y un solo `deflated_sharpe(N, varianza)` con N y varianza
  coherentes.
- La liga, el estudio de régimen y los marcadores de la IA la usan.
- «Concluyente» solo con 30 **días** distintos o más.

**Riesgos:**

- Cambia la huella de la liga: las participantes empiezan una versión nueva.
- Las puertas tardarán más en abrirse. Es lo correcto.

**Pruebas:** las pruebas actuales de la liga y una nueva con observaciones agrupadas.

**Criterios de aceptación:** ningún módulo calcula su propio IC i.i.d. por operación.

### F2-04 · fuerza_4h: decidir

| Campo | Valor |
|---|---|
| Tipo | EXPERIMENTAL. **Decide Roberto** |
| Hallazgos | A1-Q-003 y A1-Q-004 |
| Archivos | `senales.py` (`m_fuerza`), `motor.py`, `config.json` |
| Prioridad | P2 |
| Complejidad | media |
| Dependencias | F2-01 |
| Beneficio | Que la estrategia pueda acumular evidencia, o que deje de ocupar sitio |
| Evidencia | E2: ~9,5 operaciones al año; su resultado depende de la fase del rebalanceo |

**Qué:** Roberto elige una de dos.

- **(a)** Sacarla del filtro de régimen de BTC y medirla en sombra en todo el universo, con rebalanceo escalonado en
  varias fases.
- **(b)** Archivarla.

**Riesgos:**

- La (a) puede **aumentar** las entradas en simulado.
- La (b) las reduce, así que requiere la aprobación de Roberto.

**Pruebas:** backtest con fases escalonadas.

**Criterios de aceptación:** la decisión queda escrita en `ESTADO_ACTUAL.md` y el panel muestra el ritmo esperado.

### F2-05 · Carry: una sola definición

| Campo | Valor |
|---|---|
| Tipo | EXPERIMENTAL. **Decide Roberto** |
| Hallazgos | G09 (A1-Q-010 y A3-U-024) |
| Archivos | `carry/logica.py`, `laboratorio.py` (`carry_realista`), `veredicto.py`, `panel.py` (`datos_carry`), `carry.js` |
| Prioridad | P2 |
| Complejidad | media |
| Dependencias | F0-01 |
| Beneficio | Lo que se mide en vivo es lo que se validó, y el panel enseña el listón real |
| Evidencia | E (A1): ≈ 124 %/año efectivo y 0 operaciones |

**Qué:**

- Roberto elige:
  - **(a)** llevar `CRITERIO_NETO` y `horas_max` al laboratorio;
  - **(b)** medir en vivo, en sombra, la regla del laboratorio.
- En los dos casos:
  - la rentabilidad, sobre días de calendario;
  - en el radar, el listón efectivo (`funding_minimo_neto_anual_pct`).

**Riesgos:** ninguno para las entradas de las estrategias (el carry va aparte).

**Pruebas:** el listón del radar coincide con el que abre o cierra la puerta.

**Criterios de aceptación:** una sola definición, o dos declaradas, con su veredicto.

### F2-06 · Cuenta agresiva y TMI

| Campo | Valor |
|---|---|
| Tipo | EXPERIMENTAL. **Decide Roberto** |
| Hallazgos | A1-G-105, A1-G-106, A1-G-107, A1-G-109, A1-G-110, A1-G-111, A1-G-112, A1-G-113, A2-S-011, A1-G-101, A1-G-102, A1-G-103, A1-G-104, A1-G-114 y A1-G-115 |
| Archivos | `agresiva/logica.py`, `agresiva/cuenta.py`, `agresiva/historia.py`, `agresiva/motor.py`, `agresiva/tmi/*` |
| Prioridad | P2 (A1-G-105); el resto, P3 |
| Complejidad | media |
| Dependencias | F2-03 |
| Beneficio | El experimento mide lo que dice medir |
| Evidencia | E4-E7 |

**Qué:**

1. Reconocer el resultado: la agresiva v5 y el TMI son negativos después de costes. Roberto decide si archivarlos o
   seguir midiendo.
2. Si siguen:
   - un control que mida la señal: entrada aleatoria con el mismo stop (A1-G-107);
   - backtest con el universo de Hyperliquid (A1-G-106);
   - resolver la contradicción entre el filtro «stop ≥ 2 %» y el techo del 3 % (A1-G-110);
   - comprobar el apalancamiento contra el stop (A1-G-111);
   - `vela_disparo` con el extremo más adverso, o solo el de Hyperliquid (A1-G-112);
   - una pasada que no aborte por un error de red (A2-S-011).
3. TMI:
   - corregir la caída máxima (A1-G-103) y `rr_objetivo` (A1-G-104);
   - comprobar la liquidación con el margen de mantenimiento (A1-G-102);
   - medir la paridad con TradingView cuando Roberto exporte un CSV (A1-G-114).
4. Bajar el riesgo del 5 % (A1-G-113) **solo si Roberto lo decide**: el propósito de la cuenta es justamente probar
   ese estilo.

**Riesgos:** ninguno para la cuenta principal (está aislada).

**Pruebas:** las de `tests/test_tmi.py` y `tests/test_agresiva*.py`, y el backtest con el control.

**Criterios de aceptación:** ninguna regla de la agresiva se considera válida sin un R neto con IC > 0 fuera de muestra
y prerregistro.

### F2-07 · El simulado confirmatorio reproduce los frenos del real

| Campo | Valor |
|---|---|
| Tipo | OBLIGATORIA antes de real |
| Hallazgos | A1-Q-009 y A1-Q-008 |
| Archivos | `riesgo.py` (`limites_efectivos`), `bot.py`, `replica_piloto.py` |
| Prioridad | P3 |
| Complejidad | baja |
| Dependencias | ninguna |
| Beneficio | La «réplica del piloto» enseña la pérdida diaria del 3 %, el tope de 46 $ y los huecos ocupados por vías archivadas |
| Evidencia | E8 |

**Qué:** aplicar esos frenos en la réplica, que solo mide.

**Riesgos:** si se aplicaran a la cuenta simulada en marcha, **reducirían entradas**. Por eso esta tarea los aplica
solo a la réplica, salvo que Roberto decida otra cosa.

**Pruebas:** `tests/test_replica_piloto.py`.

**Criterios de aceptación:** la réplica de nivel 2 aplica los dos frenos.

### F2-08 · Realismo del simulado y paridad automática

| Campo | Valor |
|---|---|
| Tipo | OBLIGATORIA (P3) |
| Hallazgos | A1-Q-019, A2-E-010, A2-E-012 y A3-I-018 |
| Archivos | `papel.py`, `estudios_ext/paridad.py`, `laboratorio_semanal.py` |
| Prioridad | P3 |
| Complejidad | media |
| Dependencias | F0-01 |
| Beneficio | La paridad entre el simulado y el laboratorio se mide cada semana, sin hacerla a mano |
| Evidencia | E9, E24 |

**Qué:**

- La paridad, automática en cada laboratorio.
- Tras un parón de más de 83 h, repasar con velas de 1 h la parte más antigua.
- Funding con la tasa liquidada.
- Comparación sistemática entre Hyperliquid y Binance por moneda.
- **No** meter en el laboratorio el «deslizamiento» de los stops (A3: no es significativo y viene del simulador).

**Riesgos:** cambia `papel.MODELO`.

**Pruebas:** la paridad automática reproduce el +0,008 R de E9.

**Criterios de aceptación:** `estrategia_elegida.json` trae el bloque `paridad`.

### F2-09 · Preregistro, manifiesto, ballenas y estudios

| Campo | Valor |
|---|---|
| Tipo | OBLIGATORIA (P3) |
| Hallazgos | A1-Q-013, A1-Q-015, A1-Q-017, A1-Q-018, A1-Q-020 y A1-Q-022 (lo documenta en el laboratorio) |
| Archivos | `preregistro.py`, `manifiesto_datos.py`, `laboratorio.py` (`descargar_ballenas`), `investigacion.py`, `estudios_ext/*` |
| Prioridad | P3 |
| Complejidad | media |
| Dependencias | F0-01 |
| Beneficio | Métodos coherentes y sin sesgo de selección |
| Evidencia | E10 y las fichas de cada hallazgo |

**Qué:**

- Corregir la salida descrita en el preregistro de `ruptura_4h_regimen` sin tocar su huella; si no se puede,
  invalidarlo.
- Elegir las ballenas por su historial hasta la fecha de cada prueba.
- Manifiesto sin avisos falsos.
- Docstrings coherentes.
- El laboratorio informa del R por tramo de stop y de lo que descarta `sl_max`.

**Riesgos:** el preregistro no se puede cambiar sin invalidarlo; documentarlo en vez de editarlo.

**Pruebas:** las de cada ficha.

**Criterios de aceptación:** las de cada ficha.

---

## Fase 3 — Cerebro e IA

### F3-01 · Cerebro: retirarlo o rediseñarlo

| Campo | Valor |
|---|---|
| Tipo | EXPERIMENTAL. **Decide Roberto** |
| Hallazgos | A3-I-002, A3-I-003 y A3-I-014 |
| Archivos | `cerebro.py`, `cerebro_vivo.py`, `mercado_unificado.py`, `laboratorio.py` |
| Prioridad | P3 |
| Complejidad | media |
| Dependencias | F0-01 y F2-01 |
| Beneficio | Deja de consumir laboratorio y atención sin aportar, o se rediseña con rasgos limpios |
| Evidencia | E19; A1 refuta «rechaza lo que gana» |

**Qué:**

- Si se mantiene:
  - quitar los indicadores «falta» con coeficiente positivo (A3-I-003);
  - no repetir el funding en dos rasgos (A3-I-014, subir `VERSION_RASGOS`);
  - medirlo por estrategia, no en conjunto (A1).
- Si no aporta tras un laboratorio con F2-01, archivarlo.

**Riesgos:** ninguno para las entradas: hoy solo mide.

**Pruebas:** las de `tests/test_cerebro*`.

**Criterios de aceptación:** un veredicto del cerebro por estrategia, con IC por bloques.

### F3-02 · IA de noticias e inteligencia: medirlas bien y no enseñar «COMPRA»

| Campo | Valor |
|---|---|
| Tipo | OBLIGATORIA |
| Hallazgos | G08 (A3-I-004 y A3-U-013), A3-I-005, A3-I-016 y A3-I-017 |
| Archivos | `noticias_ia.py`, `inteligencia.py`, `panel_web/assets/js/vistas/noticias.js`, `inteligencia.js` |
| Prioridad | P2 |
| Complejidad | media |
| Dependencias | F2-03 |
| Beneficio | Ninguna opinión de la IA se presenta con más fiabilidad de la que tiene |
| Evidencia | E (A3): 45,7 % frente al 51,4 %, 40,9 % frente al 59,1 % y 39 % frente al 70,1 % |

**Qué:**

1. Marcador por día y acontecimiento, con IC por bloques.
2. Mientras no mejore a la línea base: «opinión alcista o bajista de la IA (sin evidencia)», atenuada y con su acierto
   al lado. Fuera «▲ COMPRA».
3. Comprobar el contenido de la respuesta:
   - que los tickers y las cifras estén en el texto de entrada;
   - usar `json_schema strict` de Groq, según su documentación (A3).
4. Calibrar o renombrar el índice «crítico» (A3-I-005).
5. Repartir los cupos de la IA a lo largo del día UTC (A3-I-017).

**Riesgos:** ninguno para las entradas: no decide nada. Es la única excepción a P01-T06 que habla con Groq: no añadir
ninguna otra.

**Pruebas:** las de `tests/test_noticias*.py` y `tests/test_inteligencia.py`.

**Criterios de aceptación:** ninguna postura se muestra sin su acierto medido al lado; «concluyente» solo con 30 días
distintos o más.

### F3-03 · Calidad y defensas de las noticias

| Campo | Valor |
|---|---|
| Tipo | OBLIGATORIA (P3) |
| Hallazgos | A3-I-006, A3-I-007, A3-I-008, A3-I-009, A3-I-010, A3-I-012, A3-I-013 y A3-I-015 |
| Archivos | `noticias.py`, `contexto_externo.py`, `calendario_macro.py`, `calendario_macro.json`, `tests/test_sin_analista_ia.py` |
| Prioridad | P3 |
| Complejidad | media |
| Dependencias | ninguna |
| Beneficio | Menos duplicados y falsos positivos; fuentes que funcionan; defensas coherentes |
| Evidencia | E20 y E21 |

**Qué:**

- Filtro de XML con un analizador seguro, o rechazo de cualquier DOCTYPE en todo el documento (A3-I-007; A2 aporta una
  segunda vía).
- `id_noticia` con la query.
- Lista de monedas ambiguas.
- Quitar o arreglar las 3 fuentes rotas y equilibrar los niveles.
- Limpiar `no_coincide`.
- La prueba de Groq, también en los subpaquetes.
- Calendario macro: ampliar las fechas y avisar al agotarse.

**Riesgos:** ninguno.

**Pruebas:** las de cada ficha.

**Criterios de aceptación:** las de cada ficha.

---

## Fase 4 — Infraestructura, seguridad operativa y pruebas

### F4-01 · Despliegue y VPS

| Campo | Valor |
|---|---|
| Tipo | OBLIGATORIA antes del VPS o de real |
| Hallazgos | A2-S-017, A2-S-018, A2-S-019, A2-S-020, A2-S-021, A2-S-022 y A2-S-023 |
| Archivos | `despliegue/*`, `herramientas/probar-avisos.bat` |
| Prioridad | P3 |
| Complejidad | media |
| Dependencias | ninguna |
| Beneficio | El despliegue es reproducible, seguro y con copias que no se pueden borrar |
| Evidencia | 02 §17 y §19 |

**Qué:**

- systemd pasa por `experimentos.puede_agendarse`.
- `cloudflared` con una versión fijada y su suma comprobada.
- Unidades endurecidas.
- `INICIAR.bat` instala `requirements-bloqueado.txt`.
- Los scripts de VPS, coherentes.
- Copias a R2 con versiones o en modo «solo añadir».
- `probar-avisos.bat` sin caracteres BEL.

**Riesgos:** cambiar el arranque del PC exige un arranque manual de Roberto.

**Pruebas:** instalación en una máquina limpia (la guía de Hetzner) y `restaurar.sh --prueba`.

**Criterios de aceptación:** los de cada ficha.

### F4-02 · Robustez y endurecimiento del panel y los hilos

| Campo | Valor |
|---|---|
| Tipo | OBLIGATORIA (P3) |
| Hallazgos | A2-S-005, A2-S-010, A2-S-012, A2-S-013, A2-S-014, A2-S-015 y A2-E-013 |
| Archivos | `panel.py`, `observabilidad.py`, `bot.py`, `carry/*`, `supervisor.py`, `liga.py`, `gestor.py` |
| Prioridad | P3 |
| Complejidad | media |
| Dependencias | ninguna |
| Beneficio | Sin hilos colgados, secretos enmascarados y apagados limpios |
| Evidencia | 02 |

**Qué:**

- Timeout de conexión en el panel.
- Enmascarar `gsk_…` y las credenciales dentro de una URL.
- Que el apagado espere al hilo del carry.
- Funding del carry con la marca de su hora.
- Documentación de hilos al día.
- Tope a `eventos_aplicados`.
- Entrada límite sin bloquear el hilo principal.

**Riesgos:** A2-E-013 toca el flujo de entrada: hay que probarlo bien.

**Pruebas:** las de cada ficha.

**Criterios de aceptación:** los de cada ficha.

### F4-03 · Lo que solo importa en real (no empezar sin decidir antes pasar a testnet)

| Campo | Valor |
|---|---|
| Tipo | OBLIGATORIA antes de testnet o real |
| Hallazgos | A2-E-009, A2-E-011, A2-S-006, A2-S-009 y A2-S-024 |
| Archivos | `bot.py` (`crear_cliente`), `ejecucion.py` (`funding`), `notificaciones.py`, `promocion.py` |
| Prioridad | P3 |
| Complejidad | media |
| Dependencias | F0 y F1 |
| Beneficio | El camino a real no tiene huecos conocidos |
| Evidencia | 02 §12-§17 |

**Qué:**

- Timeout del cliente firmante.
- Paginar `userFunding`.
- Telegram: comprobar la respuesta del envío y tener una prueba del filtro de chat.
- Las versiones de las dependencias, dentro de la huella.

**Riesgos:** ninguno en simulado.

**Pruebas:** `despliegue/campana_testnet.py --simulado` y mutaciones del filtro de chat.

**Criterios de aceptación:** los 10 escenarios de la campaña en simulado y la mutación del filtro de chat detectada.

### F4-04 · Huecos de pruebas

| Campo | Valor |
|---|---|
| Tipo | OBLIGATORIA (P3) |
| Hallazgos | A2-S-016 (y la prueba de humo de F0-01) |
| Archivos | `tests/` |
| Prioridad | P3 |
| Complejidad | media |
| Dependencias | ninguna |
| Beneficio | Que una retirada de código que rompa un camino no probado se detecte |
| Evidencia | E16: `informe.py` al 0 % y `comprobar.py` al 16 % |

**Qué:**

- Pruebas de `informe.py`, `comprobar.py` y `notificaciones.py`.
- Volver a lanzar las 30 de `tests/mutaciones.py` en una copia.
- Una prueba que importe todos los módulos y ejecute sus `main()` con datos mínimos.

**Riesgos:** ninguno.

**Pruebas:** coverage.

**Criterios de aceptación:**

- Ningún módulo de producción por debajo del 50 %.
- Las 30 mutaciones de `tests/mutaciones.py`, detectadas.

---

## Fase 5 — Producto (panel)

### F5-01 · La portada contesta lo básico

| Campo | Valor |
|---|---|
| Tipo | OBLIGATORIA |
| Hallazgos | A3-U-009, A3-U-004, A3-U-014 y A3-U-021 |
| Archivos | `inicio.js`, `marco.js`, `formato.js`, `app.js`, `veredicto.py` |
| Prioridad | P2 |
| Complejidad | media |
| Dependencias | F1-04, F1-05 y F1-06 |
| Beneficio | Las preguntas 1, 6, 7 y 8 del apartado 25 se contestan sin pulsar nada |
| Evidencia | 3B, recorrido con capturas |

**Qué:**

- Una tira fija: «Saldo · resultado desde el 28/10 · abiertas n/3 · riesgo x/3 % · última entrada hace X ·
  problemas n».
- El embudo y las variantes, a Estrategias.
- «Retrasado» que de verdad pueda aparecer.
- Una sola zona horaria declarada.
- Un solo formato numérico.

**Riesgos:** ninguno para el bot.

**Pruebas:** recorrido con Playwright (`3B_recorrido.js`).

**Criterios de aceptación:** las 10 preguntas en «Sí», o en «Parcial» con su motivo.

### F5-02 · Accesibilidad y detalles

| Campo | Valor |
|---|---|
| Tipo | OBLIGATORIA (P3) |
| Hallazgos | A3-U-011, A3-U-012, A3-U-016 y A3-U-018 |
| Archivos | `app.css`, `marco.js`, `dom.js`, `sistema.js`, `agresiva.js`, `liga.js`, `carry.js` |
| Prioridad | P3 |
| Complejidad | media |
| Dependencias | ninguna |
| Beneficio | WCAG 2.2 AA en lo básico y vistas que no se cierran solas |
| Evidencia | 3B, con WCAG 2.2 y APG Tabs consultados |

**Qué:**

- Contraste.
- Que la información no dependa solo del color.
- Pausa de la cinta en el móvil.
- Pestañas según APG (flechas y `aria-controls`).
- Sin desbordamiento horizontal.
- Repintar sin cerrar lo que el usuario abrió.

**Riesgos:** ninguno.

**Pruebas:** recorrido con Playwright y comprobación de contraste.

**Criterios de aceptación:** los de cada ficha.

---

## Fase 6 — Validación (antes de cualquier conversación sobre real)

### F6-01 · Revisión independiente de verdad

| Campo | Valor |
|---|---|
| Tipo | OBLIGATORIA |
| Hallazgos | el límite de independencia (08 §5.3) |
| Prioridad | P2 |
| Complejidad | baja |
| Dependencias | ninguna |
| Beneficio | Una opinión que no comparte el origen del código |

**Qué:** que una persona, u otro modelo, revise los dos P1, la conclusión «sin ventaja» (E2, E4) y la barrera a real
(E14).

**Riesgos:** ninguno.

**Pruebas:** —

**Criterios de aceptación:** un informe escrito por alguien que no sea este modelo.

### F6-02 · Prerregistro de cualquier estrategia candidata

| Campo | Valor |
|---|---|
| Tipo | OBLIGATORIA antes de promocionar |
| Archivos | `preregistro.py` |
| Prioridad | P1 para promocionar |
| Complejidad | baja |
| Dependencias | F2-01, F2-02 y F2-03 |

**Qué:**

- Muestra fijada de antemano y en días distintos.
- Hipótesis cerrada antes de mirar.
- Población de producción.
- Corrección por el número de hipótesis.
- Juicio una sola vez.

**Criterios de aceptación:** IC inferior > 0 con costes al doble y en el holdout.

### F6-03 · Campaña en testnet

| Campo | Valor |
|---|---|
| Tipo | OBLIGATORIA antes de real |
| Archivos | `despliegue/campana_testnet.py` |
| Prioridad | P1 para real |
| Complejidad | media |
| Dependencias | F1-01, F1-03 y F4-03 |

**Qué:** Roberto lanza la campaña de 10 escenarios en la testnet con `HL_TESTNET_*`. Ningún agente toca claves ni
firma órdenes.

**Criterios de aceptación:** los 10 escenarios pasan en testnet y quedan registrados.

### F6-04 · Criterios para hablar de real (todos a la vez)

1. Una estrategia con IC inferior > 0 en la población de producción, fuera de muestra, corregida por pruebas múltiples
   y confirmada en vivo con 30 días o más (F2-01, F2-03 y F6-02).
2. Los P1 cerrados y los P2 de ejecución y seguridad cerrados (Fases 0, 1 y 4).
3. La campaña de testnet superada (F6-03).
4. `promocion.py` en «apta_revision» y la aprobación expresa de Roberto. Ningún laboratorio ni ninguna liga activan
   real.

---

## Sección 35 — Mantener, eliminar, mejorar y añadir

### MANTENER (funciona y está verificado)

| Qué | Por qué | Evidencia |
|---|---|---|
| La barrera a real (`cerrojo_real`, `estados_estrategia.transicion_automatica` y la promoción con aprobación humana) | 34 comprobaciones; de 21 mutaciones se detectan 17; ningún camino del simulado lleva a real | E14 |
| El aislamiento entre cuentas (agresiva, carry, TMI) y entre la IA y las decisiones | Hay pruebas de aislamiento; ninguna IA decide | A2, A3 |
| El ledger como verdad contable, con `fsync` antes del envío | Los cortes antes del envío y con la respuesta perdida se recuperan | E13 (R1-R3 y R11) |
| Los datos de mercado de Hyperliquid (velas cerradas) | 48 de 48 velas coinciden con HL | E22 |
| El método de validación: holdout sellado, t por días, familias, look-ahead, preregistro y meseta | Bien diseñado; su fallo está en la ejecución (F0-01, F2-01) | A1 |
| Pruebas herméticas (red cortada) | 1 511 pruebas OK | E16 |
| `papel.py` en la protección (stop por la marca y por la mecha, libro real) | Fiel o pesimista | 02 §13 |
| La documentación honesta («pierde menos, NO gana») | Coincide con los backtests independientes | A1 |

### ELIMINAR (y cómo comprobar que no hay regresión)

| Qué | Por qué | Cómo comprobar que no se rompe nada |
|---|---|---|
| `laboratorio.con_aprendizaje` y `validacion_con_aprendizaje` | Llaman a código retirado y tumban el laboratorio | Prueba de humo del laboratorio (F0-01) y batería completa |
| Las etiquetas y textos «el cerebro decide» | Son falsas desde el 30/11 | Un grep de textos y la prueba de la vía «configuración» (F1-07) |
| «▲ COMPRA / ▼ VENTA» de la IA, en grande y sin su acierto | Peor que la línea base y engañoso | Revisión visual y un grep en `noticias.js` (F3-02) |
| `panel.tunel_sin_clave` (tras F0-02 y F0-03) | Panel público sin clave | Las 4 rutas devuelven 401 sin credenciales |
| Los indicadores «falta» con coeficiente positivo del cerebro (si se mantiene) | Aprende que «faltan datos» vale +0,28 R | Prueba de rasgos y `VERSION_RASGOS` subida |
| Las 3 fuentes de noticias rotas | Nunca o casi nunca funcionan | La pestaña Fuentes |
| Opcional, **decide Roberto**: la agresiva v5, el TMI y fuerza_4h | Sin ventaja; resultados negativos significativos en la agresiva y el TMI | Las pruebas de aislamiento siguen pasando; nada de la cuenta principal depende de ellos |

### MEJORAR

Están todas las tareas de las Fases 1 a 5. Las de más impacto:

1. el laboratorio con la población que se opera (F2-01);
2. el reintento de cierres (F1-01);
3. la parada visible y proporcionada (F1-02);
4. una sola cifra de resultado (F1-06);
5. un Taller que vigile de verdad (F1-04);
6. la estadística por bloques (F2-03);
7. el marcador de la IA (F3-02).

### AÑADIR

| Qué | Por qué |
|---|---|
| Una prueba de humo de punta a punta del laboratorio y de cada `main()` | El laboratorio cayó y ninguna prueba lo vio |
| El agregado «¿por qué no opera?» en la portada | Pregunta 3 del apartado 25 |
| La comprobación «salidas pendientes» en el Taller | A2-E-001 es invisible |
| `poblacion_produccion` en el veredicto | Validar lo que se opera |
| La paridad automática entre el simulado y el laboratorio en cada laboratorio | Hoy se hace a mano (última, del 13/11) |
| La utilidad común `ic_por_bloques` | Un patrón transversal de muestras dependientes |
| Fuentes de datos que faltan, solo para medir y siempre con datos públicos | (a) La historia propia de velas de 15 min de Hyperliquid, guardada día a día, porque el tope de 5 000 impide rehacerla. (b) El funding liquidado por hora (`fundingHistory`) frente al predicho. (c) Liquidaciones y OI de Hyperliquid propios, si se quiere volver a estudiar esa idea. **On-chain y sentimiento:** no se recomiendan mientras no haya una hipótesis prerregistrada que los necesite. |

### Propuestas DESCARTADAS, con su motivo

| Propuesta | Motivo para descartarla |
|---|---|
| Subir `sl_max` para que ruptura_4h vuelva a operar | En el backtest, el tramo de stops del 10-12 % es el peor (−0,141 R, n 507; A1-Q-022). Bajarlo tampoco está validado. |
| Meter en el laboratorio el «deslizamiento» de los stops del vivo (−0,075 R) | No es significativo (IC −0,157..+0,008) y probablemente viene del propio simulador (A3 sobre A1-Q-019). |
| Bajar el listón del carry al 20 % o dar por buena su rentabilidad del laboratorio | El listón efectivo es otro, y el +12,7 %/año está anualizado sobre días invertidos (A1-Q-010). Primero, una sola definición (F2-05). |
| Que la IA de noticias filtre o decida operaciones | Rinde peor que la línea base, y `CLAUDE.md` exige backtest, simulado, fuera de muestra y la aprobación de Roberto. |
| Enseñar el acierto «40,9 %» junto a cada postura, como único arreglo | A1 lo discute: con días correlacionados ese porcentaje tampoco es fiable. Mejor «sin evidencia (n días)» (F3-02). |
| Reajustar los coeficientes del cerebro para que «acierte» | Sobreajuste. Rediseño o retirada con F2-01 (F3-01). |
| Ampliar las rejillas o añadir variantes para encontrar una estrategia ganadora | Cada variante nueva sube el listón para todas (búsqueda congelada desde el 17/11). Solo tipos de idea nuevos y prerregistrados. |
| Pasar a real «con poco dinero» para calibrar la ejecución | No hay ventaja demostrada: se pagarían costes sin hipótesis que probar. La calibración se hace en testnet (F6-03). |
| Quitar el filtro de régimen de BTC porque «reduce operaciones» | Reduciría el control de riesgo sin validar el efecto. Con F2-01 se mide, y decide Roberto. |
| Aplicar a la cuenta simulada en marcha los frenos del real (pérdida diaria, tope de 46 $) | Reduciría las entradas del simulado, contra la regla de Roberto. Se aplican solo en la réplica (F2-07). |
