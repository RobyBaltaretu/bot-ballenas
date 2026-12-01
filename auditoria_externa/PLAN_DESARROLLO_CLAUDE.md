# Plan exhaustivo de trabajo posterior a la auditoría

> **Nota posterior (01/12/2026, decisión de Roberto; ADR-005 y ADR-006 propuestas en el Brain):** la cuenta agresiva
> **no se cierra**. Se mantiene como experimento SIMULADO e independiente (su cuenta, su capital, su registro y su
> riesgo), sin sumar al PnL principal y sin ruta a real. Las estrategias se miden en una liga de sombras (P13) que
> puede promocionarlas sola, pero solo a niveles simulados. El texto de esta auditoría se conserva tal cual.

**Fecha:** 30/11/2026  
**Destinatario:** Roberto y Claude Code  
**Fuente de verdad:** `auditoria_externa/INFORME.md` y sus scripts reproducibles  
**Objetivo:** averiguar si el bot puede obtener una ventaja neta, repetible y ejecutable, y desarrollar únicamente lo necesario para demostrarla o descartarla. Esto no es asesoramiento financiero.

## 1. Resultado que se persigue

No se puede convertir en rentable un sistema por acumulación de funciones. El resultado exigido es uno de estos tres:

1. Una estrategia supera un experimento prerregistrado, costes realistas, referencias simples y un holdout intacto; entonces pasa a testnet y, solo tras una nueva decisión de Roberto, a un piloto real mínimo.
2. La evidencia es prometedora pero insuficiente; continúa en sombra hasta el tamaño de muestra fijado de antemano.
3. La evidencia es negativa o la oportunidad no es operable; se archiva sin sustituirla inmediatamente por muchas variantes.

Hasta entonces, el riesgo real autorizado es **cero**.

## 2. Evidencia que obliga a este plan

- 32 cierres desde la puesta a cero: +0,073 R de media, t=0,35, IC95 bootstrap [−0,329; +0,486] y +28,27 USD. Dos operaciones aportan 22,68 USD; sin ellas quedan +5,59 USD.
- Efecto mínimo detectable actual: aproximadamente 0,587 R. Detectar +0,10 R exigiría unas 1.103 operaciones independientes, cerca de 31,7 meses al ritmo observado.
- Ninguna estrategia supera el laboratorio de 1.098 variantes. `ruptura_4h` es la menos débil: +0,030 R OOS y −0,001 R en holdout.
- Cerebro: aceptadas n=36, +0,307 R; rechazadas n=103, +0,617 R. No demuestra uplift.
- Vía memoria: n=7, −0,822 R, IC95 íntegramente negativo y −4,77 USD.
- Carry: cero cierres; funding anual observado 0,29–7,56 %, umbral 20 %, bases −1,32 % a −1,63 %, amortización estimada 359–9.338 horas frente a 336 horas máximas.
- Agresiva histórica: 723 operaciones, −192,52 USD, −0,0381 R y 122,67 USD de comisiones.
- Lo más valioso es defensivo: ledger, conciliación, propiedad de órdenes, CLOID, reduce-only, stops verificados, límites, huellas y gates de promoción.

## 3. Reglas no negociables para Claude

1. Trabajar en una rama nueva basada en la rama que Roberto indique; nunca hacer push a `main` ni fusionar.
2. No leer ni mostrar `.env`, claves, tokens, wallets o contraseñas. No pedirlos. Usar fixtures falsos.
3. No llamar a `/exchange`, no conectar una wallet y no enviar órdenes reales. Los tests no pueden depender de red.
4. No arrancar ni modificar la instancia en marcha, `comandos_panel.json` ni sus datos. Trabajar en clon separado.
5. No activar `modo=REAL`, `piloto_real`, promociones ni aumentar `riesgo.TECHOS_REAL`.
6. No borrar datos históricos. Para retirar algo del runtime, conservar su historia o moverlo a un archivo explícito cuando proceda.
7. Un commit pequeño por tarea. Antes y después: `python -m unittest discover -s tests -t .`.
8. Toda cifra nueva debe salir de un script reproducible o de un archivo citado. No declarar rentabilidad a partir de PnL bruto.
9. No relajar un umbral porque haya pocas operaciones. Cualquier cambio de hipótesis crea un experimento nuevo.
10. WIP máximo: una tarea de código a la vez. No empezar la siguiente si la actual no está probada, documentada y registrada.

## 4. Definición de terminado común

Una tarea solo está terminada si:

- el comportamiento está cubierto por pruebas relevantes, incluida al menos una prueba que habría fallado antes cuando sea posible;
- toda la batería queda verde y se copia su resultado exacto;
- no cambia silenciosamente la configuración efectiva;
- se documentan archivos, decisiones, riesgos y limitaciones;
- se actualiza Brain con commit, pruebas y evidencia, sin aprobar decisiones de Roberto;
- el commit no contiene datos generados, secretos ni cambios ajenos;
- las funciones retiradas no siguen accesibles por panel, Telegram, agenda, hilos o configuración residual.

## 5. Prompt maestro para iniciar a Claude

```text
Trabaja en el proyecto bot-ballenas siguiendo auditoria_externa/PLAN_DESARROLLO_CLAUDE.md y
auditoria_externa/INFORME.md. Recupera primero el proyecto existente bot-ballenas en AI Central Brain; no crees otro.
Lee el contexto y la tarea activa. Trabaja únicamente en una tarea cada vez, respetando dependencias y prioridad.
No uses dinero real, wallets, /exchange, secretos ni la carpeta del bot en marcha. No cambies promociones, modo real o
TECHOS_REAL. Crea una rama de trabajo, ejecuta la batería base, implementa la tarea con pruebas sin red, vuelve a ejecutar
toda la batería y entrega un commit pequeño. Registra progreso y evidencia en Brain, pero no apruebes decisiones. Si la
tarea exige una decisión de Roberto o datos que no existen, no improvises: deja código sin activar, marca el bloqueo y
explica exactamente qué falta. Empieza por P00-T01 y sigue el orden de dependencias, no el orden que resulte más vistoso.
```

## 6. Backlog completo

### P00 — Control, línea base y decisiones

#### P00-T01 — Crear la línea base de desarrollo

**Prioridad:** crítica. **Dependencias:** ninguna.  
**Trabajo:** confirmar commit base, configuración efectiva, 1003 pruebas de la rama auditada y estado limpio; generar `registro_desarrollo/BASELINE.md` sin copiar secretos ni datos vivos. Incluir hashes de la auditoría y diferencias respecto a `main`.  
**Aceptación:** resultado exacto de tests; `git diff` limpio antes de cambiar código; valores efectivos de riesgo obtenidos con el validador; no se arranca el bot.  
**Prompt para Claude:**

```text
Ejecuta P00-T01. Crea una línea base reproducible desde un clon separado: commit, rama, configuración efectiva y batería
completa. No leas .env ni arranques el bot. Documenta cualquier diferencia con auditoria/externa y detente si la base no
contiene los arreglos de desarrollo/revision-analista. Commit solo del documento de línea base.
```

#### P00-T02 — Convertir las cuatro propuestas de auditoría en decisiones de Roberto

**Prioridad:** crítica. **Dependencias:** T01.  
**Trabajo:** presentar, sin aprobar, las decisiones: todo lo no validado a sombra; congelar funciones tres meses; cerrar agresiva; simplificar panel y eliminar túnel sin clave.  
**Aceptación:** cada decisión queda `PROPOSED` o aprobada externamente por Roberto; Claude no la da por aprobada. Las tareas destructivas o de retirada esperan decisión cuando corresponda.  
**Prompt:** `Ejecuta P00-T02: muestra a Roberto las ADR-001..004 del Brain, sus efectos y alternativas. No apruebes ninguna. Registra únicamente la respuesta explícita del propietario.`

#### P00-T03 — Instalar un registro de alcance y WIP

**Prioridad:** alta. **Dependencias:** T02.  
**Trabajo:** crear una lista canónica de tareas con estado, dependencia, commit y evidencia. Bloquear funciones nuevas no incluidas en este plan.  
**Aceptación:** un único tablero; WIP máximo uno; toda excepción exige hipótesis, métrica y decisión.  
**Prompt:** `Ejecuta P00-T03. Crea el registro mínimo de ejecución de este plan y enlázalo con las tareas Brain. No dupliques el informe ni inventes fechas; registra dependencias, estado, commit y pruebas.`

### P01 — Aislar el PnL válido y retirar ruido

#### P01-T01 — Crear estados formales de estrategia

**Prioridad:** crítica. **Dependencias:** P00.  
**Trabajo:** implementar `INVESTIGACION`, `SOMBRA`, `SIMULADO_VALIDACION`, `CANDIDATO_TESTNET`, `PILOTO_REAL` y `RECHAZADO`, con transiciones cerradas por defecto.  
**Aceptación:** una estrategia tiene un único estado; `SOMBRA` y `RECHAZADO` nunca crean órdenes ni consumen capital; no se puede saltar directamente a real; pruebas parametrizadas de todas las transiciones.  
**Prompt:** `Implementa P01-T01 con un modelo pequeño y explícito de estados. Integra sin activar real. Añade pruebas que intenten cada transición ilegal desde panel, configuración y llamada directa.`

#### P01-T02 — Pasar cerebro, memoria y exploración amplia a sombra

**Prioridad:** crítica. **Dependencias:** P01-T01 y decisión ADR-001.  
**Origen:** C-01, A-01; `bot.py:875-914`, `config.json:243-246`.  
**Aceptación:** se siguen generando propuestas y resultados hipotéticos; no cambian efectivo, margen, posiciones, cupos ni PnL principal; reiniciar conserva la separación; pruebas de integración.  
**Prompt:** `Implementa P01-T02. Conserva observación de cerebro, memoria y exploración, pero corta toda ruta hacia papel principal y real. Demuestra con pruebas que una señal aceptada o rechazada solo produce un registro de sombra.`

#### P01-T03 — Pasar ballenas y contexto externo a observación

**Prioridad:** alta. **Dependencias:** T01.  
**Trabajo:** ballenas, Binance, Bybit y demás contexto pueden registrar características, pero no vetar, dimensionar ni abrir operaciones hasta superar una ablación.  
**Aceptación:** ejecutar con datos externos presentes o ausentes produce la misma decisión operativa base; la telemetría identifica disponibilidad y antigüedad.  
**Prompt:** `Implementa P01-T03. Desacopla ballenas y contexto cross-venue de la decisión operativa. Añade pruebas A/B con el mismo mercado y rasgos externos opuestos; la orden base debe ser idéntica.`

#### P01-T04 — Apagar y archivar cartera direccional de funding

**Prioridad:** crítica. **Dependencias:** T01 y ADR-001.  
**Origen:** una operación a −1,005 R; estudio V02 negativo.  
**Aceptación:** no agenda rebalanceos ni abre patas; datos históricos preservados; el carry cubierto permanece como módulo distinto; UI indica “archivada”.  
**Prompt:** `Implementa P01-T04 sin borrar historia. Retira la cartera direccional de funding del runtime, agenda y comandos; no toques el carry cubierto. Prueba que ninguna configuración antigua puede reactivarla silenciosamente.`

#### P01-T05 — Cerrar y archivar la cuenta agresiva

**Prioridad:** crítica. **Dependencias:** ADR-003.  
**Origen:** 723 operaciones, −192,52 USD, −0,0381 R y 122,67 USD de comisiones.  
**Aceptación:** no inicia hilo/proceso, no descarga datos ni abre nuevas señales; el estudio y estado quedan disponibles en modo histórico; la cuenta principal no cambia.  
**Prompt:** `Implementa P01-T05. Archiva la cuenta agresiva sin borrar su evidencia. Elimina inicio, agenda, comandos y consumo de red; deja un lector histórico. Añade pruebas de que no puede abrir una operación.`

#### P01-T06 — Retirar analista IA del runtime

**Prioridad:** alta. **Dependencias:** P00-T02.  
**Trabajo:** sustituir texto LLM por informes deterministas; mantener `analista_ia.py` archivado solo si existe una razón histórica.  
**Aceptación:** cero consultas LLM durante el bot; ninguna decisión depende de texto; panel muestra cifras y fuente; tests no necesitan Groq.  
**Prompt:** `Implementa P01-T06. Elimina el analista IA de inicio, agenda y panel operativo; reemplázalo por un resumen determinista y probado. No leas ni cambies GROQ_API_KEY.`

#### P01-T07 — Retirar Macro, CoinGlass y liquidaciones del runtime

**Prioridad:** alta. **Dependencias:** P00-T02.  
**Origen:** macro −0,006 R, p=0,94; liquidaciones +0,006 R en sombra y −0,039 R en laboratorio; CoinGlass inactivo.  
**Aceptación:** sin hilos, llamadas, tarjetas decisivas ni fallos por claves ausentes; estudios históricos preservados.  
**Prompt:** `Implementa P01-T07. Desconecta Macro, CoinGlass y liquidaciones del runtime y del panel operativo. Preserva estudios en archivo y prueba que su ausencia no degrada el núcleo.`

#### P01-T08 — Simplificar memoria al probador mínimo

**Prioridad:** alta. **Dependencias:** P01-T02.  
**Trabajo:** conservar únicamente el emparejamiento aceptada/rechazada y resultados comparables; retirar vecinos o decisiones no utilizadas.  
**Aceptación:** memoria nunca opera; esquema versionado; resultados auditables; migración no destruye datos anteriores.  
**Prompt:** `Implementa P01-T08. Reduce aprendizaje.py al probador causal mínimo necesario para comparar cohortes. Migra de forma no destructiva, documenta campos obsoletos y añade fixtures de versiones antiguas.`

### P02 — Contabilidad experimental y referencias

#### P02-T01 — Separar ledgers principal, sombra y experimentos

**Prioridad:** crítica. **Dependencias:** P01.  
**Aceptación:** cada evento tiene cuenta, experimento y naturaleza `FILL_REALISTA` o `HIPOTETICO`; el panel no suma sombras al patrimonio; conciliación por cuenta y global; migración reproducible.  
**Prompt:** `Implementa P02-T01. Diseña separación lógica o física de ledger sin perder compatibilidad. Añade invariantes que impidan sumar un resultado hipotético al efectivo o al PnL principal.`

#### P02-T02 — Completar el esquema de trazabilidad por señal

**Prioridad:** crítica. **Dependencias:** T01.  
**Campos:** ID, estrategia/versión/hash, tiempo de información/señal/ejecución, features disponibles, lado, régimen, precio teórico/ejecutable, costes, deslizamiento, funding, base, motivo de aceptación/rechazo, salida, USD y R.  
**Aceptación:** reconstrucción offline de cualquier cifra; validación de esquema; IDs idempotentes.  
**Prompt:** `Implementa P02-T02 con esquema versionado y migración no destructiva. Prueba duplicados, campos desconocidos, cierres incompletos y reconstrucción tras reinicio.`

#### P02-T03 — Crear tres referencias obligatorias

**Prioridad:** crítica. **Dependencias:** T02.  
**Referencias:** no operar; operar todas las señales válidas; regla simple sin cerebro/contexto.  
**Aceptación:** cada informe muestra exceso neto, IC y drawdown frente a las tres bajo la misma ejecución.  
**Prompt:** `Implementa P02-T03. Calcula referencias con las mismas señales, salidas y costes; evita comparar periodos o universos distintos. Añade fixtures donde el exceso esperado sea conocido.`

#### P02-T04 — Arreglar la comparación aceptadas/rechazadas

**Prioridad:** crítica. **Dependencias:** T02-T03.  
**Aceptación:** mismo horizonte, salida, costes y disponibilidad temporal; análisis emparejado si existe pareja; resultado incremental con IC; incompatibles se marcan, no se fuerzan.  
**Prompt:** `Implementa P02-T04. Reproduce el −0,310 R observado, identifica confusores y crea una comparación homogénea. No presentes correlación como causalidad.`

#### P02-T05 — Añadir informes de concentración

**Prioridad:** alta. **Dependencias:** T02.  
**Aceptación:** lado, régimen, moneda, estrategia, periodo, mejores 1/2/5 operaciones, resultado sin ellas, concentración Herfindahl y n efectivo.  
**Prompt:** `Implementa P02-T05. Todo informe de rendimiento debe revelar concentración y sensibilidad a outliers. Prueba con un conjunto cuya ganancia dependa de una sola operación.`

#### P02-T06 — Invariantes contables y cierre incompleto

**Prioridad:** crítica. **Dependencias:** T01-T02.  
**Aceptación:** efectivo + posiciones + costes = patrimonio; no doble conteo; toda posición deriva de fills; reinicio invariante; el cierre sin R queda explícitamente desconocido; panel y ledger concilian con tolerancia definida.  
**Prompt:** `Implementa P02-T06. Añade pruebas de propiedades e integración para los invariantes contables; no “arregles” el cierre incompleto inventando un valor.`

### P03 — Ejecución y costes realistas

#### P03-T01 — Modelo de costes por mercado y tamaño

**Prioridad:** crítica. **Dependencias:** P02.  
**Trabajo:** maker/taker, spread, profundidad, deslizamiento, funding, stops, latencia y spot/perp; escenarios optimista, central y adverso.  
**Aceptación:** configuración versionada; costes nunca mejoran el resultado por error de signo; pruebas de monotonicidad.  
**Prompt:** `Implementa P03-T01. Centraliza el modelo de costes y úsalo igual en laboratorio, sombra y paper. Añade pruebas de unidades, signo y monotonicidad por tamaño.`

#### P03-T02 — Registrar precios ejecutables públicos

**Prioridad:** alta. **Dependencias:** T01.  
**Trabajo:** capturar solo lectura bid/ask, profundidad y antigüedad junto al fill simulado. No operar.  
**Aceptación:** percentiles 50/90/99 del error; datos caducados se rechazan; colector aislado del motor.  
**Prompt:** `Implementa P03-T02 como colector público de solo lectura y grabador offline. No uses wallet ni /exchange. Añade fixtures de libro, latencia y datos obsoletos.`

#### P03-T03 — Calibrar paper frente a ejecución observable

**Prioridad:** alta. **Dependencias:** T02 y muestra suficiente.  
**Aceptación:** sesgo por tipo de orden/tamaño/régimen; intervalo del error; ningún multiplicador se aplica sin evidencia; informe reproducible.  
**Prompt:** `Ejecuta P03-T03 cuando existan snapshots suficientes. Compara paper con precio ejecutable público, no con fills reales aún. Publica distribución del error y limitaciones.`

#### P03-T04 — Cubrir gaps, marca, mechas y stops

**Prioridad:** alta. **Dependencias:** T01.  
**Aceptación:** escenarios deterministas de gap, stop saltado, marca discreta, vela que toca entrada y stop, liquidación y falta de precio; política conservadora documentada.  
**Prompt:** `Implementa P03-T04 con fixtures sintéticos. Ante ambigüedad intravela elige una regla explícita y conservadora; prueba que no usa información posterior.`

### P04 — Laboratorio estadísticamente defendible

#### P04-T01 — Universo point-in-time

**Prioridad:** crítica. **Dependencias:** P00.  
**Aceptación:** cada fecha conoce mercados existentes, liquidez, spot disponible y delistings; no usa la lista actual retrospectivamente; cobertura/ausencias publicadas.  
**Prompt:** `Implementa P04-T01. Versiona un universo point-in-time y añade una prueba donde una moneda futura no pueda aparecer en entrenamiento pasado.`

#### P04-T02 — Sellado irreversible del holdout

**Prioridad:** crítica. **Dependencias:** T01.  
**Aceptación:** hash de datos/código/config/hipótesis antes de abrir; una sola apertura; auditoría de acceso; un holdout usado no vuelve a llamarse independiente.  
**Prompt:** `Implementa P04-T02. Refuerza el sellado con un manifiesto verificable y pruebas de reuso, manipulación y cambio de configuración. No abras ningún holdout real durante el desarrollo.`

#### P04-T03 — Control de comparaciones múltiples

**Prioridad:** crítica. **Dependencias:** T02.  
**Aceptación:** número real de variantes y familias, DSR/PBO/corrección elegida, decisiones humanas registradas, sensibilidad a parámetros vecinos.  
**Prompt:** `Implementa P04-T03. Haz que toda ejecución registre automáticamente cuántas variantes se probaron; impide publicar “mejor estrategia” sin el ajuste y la meseta vecina.`

#### P04-T04 — Prerregistro y potencia obligatorios

**Prioridad:** alta. **Dependencias:** T03.  
**Aceptación:** ventaja mínima, varianza, alfa, potencia, n, duración, métrica principal, costes y stop; cambiar algo crea otro ID.  
**Prompt:** `Implementa P04-T04. Valida el esquema de preregistro y calcula potencia con supuestos visibles. Rechaza experimentos sin criterio de abandono.`

#### P04-T05 — Pruebas automáticas de causalidad temporal

**Prioridad:** crítica. **Dependencias:** T01-T04.  
**Aceptación:** modificar datos futuros no cambia señales, features, universo, normalización, folds ni decisiones anteriores.  
**Prompt:** `Implementa P04-T05. Construye pruebas metamórficas que alteren el futuro y comparen hashes de todas las salidas pasadas.`

#### P04-T06 — Paquetes de datos reproducibles

**Prioridad:** alta. **Dependencias:** T01.  
**Aceptación:** manifiesto, hash, procedencia, cobertura, zona horaria, esquema y script; no subir datos prohibidos o enormes; informe indica lo ausente.  
**Prompt:** `Implementa P04-T06. Crea manifiestos reproducibles de datasets y verifica hashes. No descargues ni redistribuyas datos si su licencia no lo permite.`

### P05 — Experimento direccional único

#### P05-T01 — Archivar estrategias negativas

**Prioridad:** crítica. **Dependencias:** P01 y P04.  
**Incluye:** retroceso, reversión, funding direccional, fuerza/momentum no validados y variantes 1 h antiguas.  
**Aceptación:** no se ejecutan; cementerio conserva hipótesis, cifras y razón; reabrir exige hipótesis materialmente nueva.  
**Prompt:** `Implementa P05-T01. Retira estrategias negativas del runtime sin borrar sus estudios. Añade pruebas que impidan reactivarlas por una configuración heredada.`

#### P05-T02 — Prerregistrar `ruptura_4h_regimen`

**Prioridad:** alta. **Dependencias:** P04 completo.  
**Aceptación:** activos, régimen, entrada/salida, tamaño, costes, n, 20 días mínimos, referencias y criterio de éxito/abandono fijados antes de mirar nuevos resultados.  
**Prompt:** `Ejecuta P05-T02. Redacta y valida un único preregistro de ruptura 4h por régimen. No optimices parámetros usando el nuevo periodo y no la actives fuera de sombra.`

#### P05-T03 — Estabilidad y mesetas

**Prioridad:** alta. **Dependencias:** T02 y muestra.  
**Aceptación:** mapa de parámetros vecinos, walk-forward anidado, periodos/regímenes/activos, resultado sin mejores trades; rechazar máximos aislados.  
**Prompt:** `Ejecuta P05-T03 sin cambiar el preregistro. Mide estabilidad y concentración; un pico aislado es fallo, no una invitación a afinar.`

#### P05-T04 — Decisión de continuidad de ruptura

**Prioridad:** crítica. **Dependencias:** T03 y tamaño fijado.  
**Aceptación:** `CONTINUAR_SOMBRA`, `CANDIDATO_TESTNET` o `RECHAZADO`, con cifras y sin reinterpretar el criterio.  
**Prompt:** `Ejecuta P05-T04 únicamente al cumplirse la condición temporal/muestral. Aplica literalmente el preregistro y propone la decisión; no la apruebes por Roberto.`

### P06 — Carry cubierto ejecutable

#### P06-T01 — Instrumentar cada oportunidad y rechazo

**Prioridad:** crítica. **Dependencias:** P02-P03.  
**Campos:** funding previsto/realizado, bid/ask y profundidad de ambas patas, base entrada/salida, cuatro costes, capital, horas de amortización y razón de rechazo.  
**Aceptación:** cero entradas también produce evidencia útil; panel distingue “sin oportunidad” de “datos inválidos”.  
**Prompt:** `Implementa P06-T01. Instrumenta el carry sin bajar umbrales y sin operar real. Toda evaluación debe terminar en oportunidad o razón de rechazo estructurada.`

#### P06-T02 — Verificar fórmula, signo, unidad y sincronía de base

**Prioridad:** crítica. **Dependencias:** T01.  
**Origen:** bases observadas −1,32 % a −1,63 %.  
**Aceptación:** fixtures de perp sobre/bajo spot, timestamp igual, bid/ask correcto, conversiones y redondeos; script de terreno público de solo lectura.  
**Prompt:** `Implementa P06-T02. Define matemáticamente la base y prueba ambos signos con precios conocidos. El script de terreno será solo lectura, guardará timestamps y no accederá a cuentas.`

#### P06-T03 — Derivar el umbral del beneficio neto

**Prioridad:** alta. **Dependencias:** T01-T02.  
**Aceptación:** funding esperado menos costes, base adversa y margen de seguridad; por moneda/liquidez/duración; el escenario adverso debe ser positivo.  
**Prompt:** `Implementa P06-T03. Sustituye el umbral mágico solo si el nuevo criterio queda prerregistrado y es más exigente en beneficio neto. No calibres para forzar operaciones.`

#### P06-T04 — Simular atomicidad de las dos patas

**Prioridad:** crítica. **Dependencias:** P03 y T02.  
**Aceptación:** fills parciales, una pata ausente, latencia, rebalanceo, funding, salida, cierre de emergencia y reinicio; exposición desnuda limitada y visible.  
**Prompt:** `Implementa P06-T04 en paper únicamente. Añade una máquina de estados de dos patas y pruebas exhaustivas de fallo entre transiciones.`

#### P06-T05 — Evaluar viabilidad con 200–230 USD

**Prioridad:** alta. **Dependencias:** T03-T04 y datos.  
**Aceptación:** beneficio absoluto esperado, costes mínimos, tamaño, capital inmovilizado, horas de Roberto y riesgo operativo; criterio explícito de “no compensa”.  
**Prompt:** `Ejecuta P06-T05 con un script reproducible. No uses solo porcentaje anual: calcula dólares netos y coste humano para el capital disponible.`

#### P06-T06 — Decidir continuidad del carry a 3 meses

**Prioridad:** crítica. **Dependencias:** T01-T05 y plazo.  
**Aceptación:** si continúa con cero oportunidades válidas o economía insuficiente, archivar; si hay evidencia, solo candidato a testnet.  
**Prompt:** `Ejecuta P06-T06 al final del periodo fijado. No bajes filtros retrospectivamente. Propón continuar, testnet o archivar con la descomposición completa.`

### P07 — Cerebro como experimento, no autoridad

#### P07-T01 — Gate permanente de sombra

**Prioridad:** crítica. **Dependencias:** P01-T02.  
**Aceptación:** ningún score modifica orden, tamaño o veto; mutación del gate hace fallar pruebas; real falla cerrado.  
**Prompt:** `Implementa P07-T01. Refuerza la frontera del cerebro con una interfaz de solo observación y mutation test del gate.`

#### P07-T02 — Modelos base triviales

**Prioridad:** alta. **Dependencias:** P02.  
**Incluye:** aceptar todo, nada, media por estrategia y regla sencilla de régimen.  
**Aceptación:** mismo dataset/folds/costes; ridge debe superar referencias, no solo cero.  
**Prompt:** `Implementa P07-T02. Añade baselines simples al mismo pipeline sin darles tratamiento estadístico distinto.`

#### P07-T03 — Métrica económica de uplift

**Prioridad:** crítica. **Dependencias:** T02.  
**Aceptación:** R y USD incrementales netos, drawdown, calibración, cobertura, falsos positivos/negativos e IC; exactitud no es métrica principal.  
**Prompt:** `Implementa P07-T03. Evalúa el cerebro por valor económico incremental emparejado y publica incertidumbre.`

#### P07-T04 — Ablaciones de fuentes

**Prioridad:** alta. **Dependencias:** T02-T03.  
**Familias:** ballenas, Binance/Bybit, macro, liquidaciones, memoria y texto.  
**Aceptación:** misma semilla/folds; contribución incremental y coste; eliminar lo que no sea estable OOS.  
**Prompt:** `Ejecuta P07-T04. Haz ablaciones una familia cada vez y una conjunta; no selecciones solo el periodo favorable.`

#### P07-T05 — Fugas, caducidad y rollback

**Prioridad:** crítica. **Dependencias:** P04-T05.  
**Aceptación:** ajuste solo en train; fecha/modelo/features/régimen/caducidad; rollback a baseline; incompatibilidad falla cerrado.  
**Prompt:** `Implementa P07-T05. Añade manifiesto del modelo, caducidad y rollback seguro. Prueba normalización y selección contra fugas temporales.`

#### P07-T06 — Criterio de promoción del cerebro

**Prioridad:** alta. **Dependencias:** T01-T05 y muestra.  
**Aceptación:** uplift neto con IC por encima de cero, magnitud útil, holdout intacto y estabilidad; promoción requiere decisión de Roberto y nunca habilita real por sí sola.  
**Prompt:** `Implementa P07-T06 como evaluador y propuesta, no como automatismo. Si no supera, permanece en sombra.`

### P08 — Riesgo, seguridad y recuperación

#### P08-T01 — Igualar paper confirmatorio al futuro piloto

**Prioridad:** alta. **Dependencias:** ADR-001.  
**Trabajo:** reemplazar 3 %/9 %/5x en la cuenta confirmatoria por 1 %/3 %/2x o menos; separar cualquier stress test.  
**Aceptación:** validador y documentación coinciden; no aumenta límites reales; migración de configuración probada.  
**Prompt:** `Implementa P08-T01 solo en paper confirmatorio. No toques TECHOS_REAL ni promociones. Conserva stress tests separados y rotulados.`

#### P08-T02 — Ampliar riesgo conjunto y correlación

**Prioridad:** alta. **Dependencias:** P02.  
**Aceptación:** posiciones del mismo lado, factores correlacionados, precio/riesgo desconocido, gaps simultáneos y concentración; se conserva `SaltoConjunto`.  
**Prompt:** `Implementa P08-T02. Añade escenarios multiactivo y mutation tests que eliminen cada barrera agregada.`

#### P08-T03 — Límites y parada experimental

**Prioridad:** crítica. **Dependencias:** P01.  
**Aceptación:** límites diarios/semanales/drawdown/error operativo/divergencia; al exceder, vuelve a sombra y exige revisión; tests de persistencia y reinicio.  
**Prompt:** `Implementa P08-T03. Los límites deben fallar cerrado y no poder reiniciarse borrando estado o cambiando la hora.`

#### P08-T04 — Campaña de recuperación ante fallos

**Prioridad:** crítica. **Dependencias:** P03 y P06-T04.  
**Escenarios:** parada entre orden/stop, reinicio abierto, duplicado, fill parcial, reloj, archivo corrupto, lock abandonado, precio obsoleto, stop rechazado y huérfana.  
**Aceptación:** respuesta segura e idempotente para cada uno; guía operativa.  
**Prompt:** `Implementa P08-T04 con simuladores y fixtures sin red. No marques un escenario como cubierto solo porque lanza una excepción: demuestra el estado final seguro.`

#### P08-T05 — Hacer real físicamente inaccesible durante investigación

**Prioridad:** crítica. **Dependencias:** P00.  
**Aceptación:** sin credenciales en proceso investigador; panel/Telegram/agenda no cambian modo; carry nunca real; lista y límites cerrados; pruebas de rutas completas.  
**Prompt:** `Implementa P08-T05. Refuerza aislamiento de real sin leer secretos. Añade tests que recorran panel, comandos, hilos y configuración intentando llegar a ejecución.`

#### P08-T06 — Confirmación local de hash del piloto

**Prioridad:** alta, futura. **Dependencias:** T05 y decisión de Roberto.  
**Aceptación:** cambio de código/config invalida confirmación; confirmación no se puede generar remotamente; no activa real automáticamente.  
**Prompt:** `Diseña P08-T06 sin habilitar real. Implementa verificación de hash y pruebas con configuración alterada; deja la confirmación ausente por defecto.`

### P09 — Panel, procesos y documentación

#### P09-T01 — Panel mínimo de cuatro vistas

**Prioridad:** media. **Dependencias:** P01-P03 y ADR-004.  
**Vistas:** cuenta/conciliación; operaciones; evidencia/experimentos; sistema/alertas.  
**Aceptación:** sombras separadas; cada cifra enlaza fuente; sin Mesa, Ceto, núcleo 3D, Macro, Sónar o Taller duplicado.  
**Prompt:** `Implementa P09-T01 por etapas. Conserva accesibilidad y funciones esenciales; añade pruebas de contratos de datos, no snapshots frágiles de decoración.`

#### P09-T02 — Retirar panel clásico

**Prioridad:** media. **Dependencias:** T01 y paridad comprobada.  
**Aceptación:** una sola ruta/frontend; enlaces y despliegue actualizados; no quedan comandos ocultos; historia preservada en Git.  
**Prompt:** `Implementa P09-T02 después de una matriz de paridad. Elimina integración del panel clásico y sus tests obsoletos; no borres datos.`

#### P09-T03 — Eliminar túnel sin clave y endurecer comandos

**Prioridad:** crítica. **Dependencias:** ADR-004.  
**Aceptación:** autenticación siempre; lectura/comandos separados; CSRF, límites y auditoría; remoto no modifica modo/riesgo/promoción; pruebas de bypass.  
**Prompt:** `Implementa P09-T03 sin leer PANEL_PASSWORD. Usa valores falsos en tests. Elimina tunel_sin_clave y prueba cabeceras, sesiones, CSRF y comandos prohibidos.`

#### P09-T04 — Un supervisor y mapa de hilos

**Prioridad:** media. **Dependencias:** P01.  
**Aceptación:** propietario, frecuencia, lock, parada y salud por tarea; no quedan hilos de módulos archivados; locks caducados recuperables; PC/VPS no compiten.  
**Prompt:** `Implementa P09-T04. Inventaría y consolida la agenda con un supervisor explícito; añade pruebas de doble instancia y cierre ordenado.`

#### P09-T05 — Alertas únicamente accionables

**Prioridad:** alta. **Dependencias:** P02-P03-P08.  
**Aceptación:** datos caducados, descuadre, stop ausente, huérfana, límites, error persistente, hash y divergencia; deduplicación y severidad.  
**Prompt:** `Implementa P09-T05 con un sumidero falso. No configures Telegram; prueba deduplicación, escalado y recuperación.`

#### P09-T06 — Manual vigente breve e historial separado

**Prioridad:** alta. **Dependencias:** cambios anteriores.  
**Archivos:** `ESTADO_ACTUAL.md`, `CONFIGURACION_EFECTIVA.md`, `EXPERIMENTOS.md`, `OPERACION_Y_RECUPERACION.md`, `CRITERIOS_DE_PROMOCION.md`.  
**Aceptación:** corregidas las cinco contradicciones auditadas; los documentos históricos se rotulan como tales; valores se verifican automáticamente cuando sea posible.  
**Prompt:** `Implementa P09-T06. Reescribe la documentación para un propietario no programador; no copies cronologías al manual vigente. Añade una comprobación de valores configurables citados.`

### P10 — Calidad del repositorio

#### P10-T01 — Mutation testing de gates críticos

**Prioridad:** alta. **Dependencias:** P01-P09.  
**Aceptación:** mutar sombra, real, auth, antigüedad, holdout, costes, stops, conciliación y reduce-only provoca fallos; informe acotado y reproducible.  
**Prompt:** `Implementa P10-T01 con mutaciones selectivas de seguridad. No exijas mutación total del proyecto; publica sobrevivientes y crea tareas concretas.`

#### P10-T02 — Fixtures sintéticos conocidos

**Prioridad:** alta. **Dependencias:** P02-P06.  
**Escenarios:** tendencia, rango, gap, funding, base, parcial, ausente, liquidación y correlación.  
**Aceptación:** resultados esperados calculados a mano y comentados; sin red ni reloj real.  
**Prompt:** `Implementa P10-T02. Crea un paquete pequeño de fixtures deterministas reutilizado por laboratorio, paper, carry y riesgo.`

#### P10-T03 — Fijar LF/CRLF en repositorio

**Prioridad:** baja. **Dependencias:** P00.  
**Origen:** primer clon Windows convirtió 222 `.py` y rompió la prueba.  
**Aceptación:** `.gitattributes` o política equivalente; checkout Windows probado; no reescribir todo el repositorio sin revisión.  
**Prompt:** `Implementa P10-T03 con el cambio mínimo de .gitattributes y pruebas/documentación. Evita un commit masivo de finales de línea.`

#### P10-T04 — Cerrar `ResourceWarning` del panel

**Prioridad:** baja. **Dependencias:** ninguna.  
**Origen:** `tests/test_panel_web.py:161`.  
**Aceptación:** archivo abierto con context manager; batería sin ese warning; cambio aislado.  
**Prompt:** `Implementa P10-T04 como arreglo pequeño y evidente. Añade o ajusta la prueba sin silenciar warnings globalmente.`

#### P10-T05 — Eliminar dependencias del reloj real

**Prioridad:** media. **Dependencias:** P00.  
**Origen:** `main` falló en `tests/test_cartera_regimen.py:283`; revisión lo corrige.  
**Aceptación:** reloj inyectable en tests; fechas futuras/pasadas; no flakes.  
**Prompt:** `Ejecuta P10-T05. Verifica que el arreglo de revisión está presente y busca patrones equivalentes. Sustituye reloj real por fixtures únicamente donde afecte determinismo.`

### P11 — Gobierno de investigación

#### P11-T01 — Ficha obligatoria por experimento

**Prioridad:** crítica. **Dependencias:** P04.  
**Aceptación:** hipótesis económica, datos, costes, parámetros, variantes, n, métrica, éxito, abandono, holdout y decisión; sin ficha no se agenda.  
**Prompt:** `Implementa P11-T01 como esquema validado y gate de agenda. Migra los experimentos vigentes sin fingir campos desconocidos.`

#### P11-T02 — Cementerio de hipótesis

**Prioridad:** alta. **Dependencias:** T01 y P05-T01.  
**Aceptación:** versión, datos, resultado, motivo y condición de reapertura; búsqueda por similitud/nombre; no altera resultados históricos.  
**Prompt:** `Implementa P11-T02. Importa investigaciones rechazadas y crea un aviso cuando una nueva ficha duplique una hipótesis materialmente igual.`

#### P11-T03 — Presupuesto de investigación

**Prioridad:** alta. **Dependencias:** P00-T02.  
**Aceptación:** máximo de experimentos simultáneos, horas/mes, CPU/red, complejidad y capital; exceder requiere decisión.  
**Prompt:** `Implementa P11-T03 principalmente como política y medición, no como burocracia ornamental. No inventes costes: marca lo no medido.`

#### P11-T04 — Revisiones prefijadas

**Prioridad:** alta. **Dependencias:** T01.  
**Aceptación:** semanal integridad; mensual evidencia sin cambiar reglas; final según preregistro; abrir resultados no altera hipótesis.  
**Prompt:** `Implementa P11-T04 en agenda de solo informes. No permitas que una revisión automática promueva o cambie parámetros.`

#### P11-T05 — Cuadro mensual mínimo

**Prioridad:** alta. **Dependencias:** P02-P07.  
**Métricas:** retorno neto/R, IC, uplift, n efectivo, drawdown, costes/bruto, concentración, error de ejecución, carry oportunidades/rechazos, incidentes, horas y componentes retirados.  
**Prompt:** `Implementa P11-T05 con cálculos offline y fuentes enlazadas. Evita una puntuación compuesta que oculte resultados negativos.`

### P12 — Testnet, piloto y decisión final

#### P12-T01 — Gates automáticos de candidato a testnet

**Prioridad:** crítica, futura. **Dependencias:** P05 o P06 superado; P08.  
**Aceptación:** ventaja neta OOS, referencias, holdout, estabilidad, n, ejecución calibrada, contabilidad, recuperación y economía absoluta; fallo cerrado.  
**Prompt:** `Implementa P12-T01 como verificador de evidencias firmadas. No habilita testnet ni real: solo emite apto/no apto y razones.`

#### P12-T02 — Campaña testnet de diez escenarios

**Prioridad:** alta, futura. **Dependencias:** T01 y decisión de Roberto.  
**Aceptación:** apertura/cierre, parcial, stop, reinicio, duplicado, huérfana, latencia, rechazo, reconciliación y emergencia; nunca mainnet.  
**Prompt:** `Prepara P12-T02 con dry-run y fixtures. La ejecución testnet real requiere credenciales colocadas por Roberto y confirmación; verifica que otra URL sea rechazada.`

#### P12-T03 — Simulacro de VPS, copia y restauración

**Prioridad:** media, futura. **Dependencias:** T02 superado.  
**Aceptación:** instalación limpia, zona horaria, locks, reinicio, restauración verificada, sin secretos en logs; no desplegar antes de existir candidato.  
**Prompt:** `Ejecuta P12-T03 solo tras superar testnet. Usa secretos ficticios en CI y documenta pasos que Roberto debe completar personalmente.`

#### P12-T04 — Diseño del piloto mínimo

**Prioridad:** crítica, futura. **Dependencias:** T01-T03 y decisión expresa.  
**Límites propuestos:** una estrategia, activos líquidos, 0,25–0,5 % por operación, una posición inicial, pérdida total fija, sin exploración/cerebro, sin subir riesgo durante el piloto.  
**Aceptación:** comparación diaria real-paper, plazo/capital fijos, parada automática, aprobación humana; implementación por defecto inactiva.  
**Prompt:** `Diseña P12-T04 sin activar real. Genera configuración de ejemplo sin secretos y pruebas que demuestren que sigue bloqueada hasta aprobación externa y hash local.`

#### P12-T05 — Revisión a 90 días

**Prioridad:** crítica. **Dependencias:** P05/P06 y plazo.  
**Aceptación:** decisión por hipótesis: archivar, prolongar sombra o candidato testnet; coste humano y dólares esperados; no introducir nuevas ideas en la misma reunión.  
**Prompt:** `Ejecuta P12-T05 con los datos congelados y scripts de auditoría. Aplica criterios prerregistrados y propone decisiones a Roberto sin aprobarlas.`

## 7. Orden estricto recomendado

1. **Semana 1:** P00; P01-T01/T02/T04/T05; P08-T05; P09-T03; P10-T03/T04/T05.
2. **Semana 2:** resto de P01, P02 y P03-T01/T04.
3. **Semanas 3–4:** P04 y P11-T01/T02.
4. **Semanas 4–6:** P05-T01/T02; P06-T01..T05; P07-T01..T05.
5. **Semanas 6–12:** acumular evidencia sin cambiar reglas; P03-T02/T03; P08, P09, P10 y P11 restantes.
6. **Fin de semana 12:** P05-T04, P06-T06 y P12-T05. P12-T01..T04 solo si la evidencia los desbloquea.

No es realista implementar y validar estadísticamente todo en tres meses. El código de aislamiento y medición sí; la evidencia de rentabilidad puede necesitar mucho más tiempo. Esa demora no autoriza a bajar el listón.

## 8. Condiciones para parar

- Si tras tres meses el carry tiene cero oportunidades válidas, o su beneficio absoluto no compensa operación y mantenimiento, se archiva.
- Si `ruptura_4h_regimen` incumple su preregistro, se archiva.
- Si el cerebro no supera referencias simples con uplift neto, continúa fuera de decisiones o se elimina.
- Si ninguna hipótesis queda prometedora, se congela el bot en modo investigación. No se responde creando diez estrategias nuevas.
- Cualquier fallo de conciliación, barrera de real, autenticación o recuperación detiene trabajos de promoción hasta corregirse.

## 9. Qué no debe interpretar Claude como tarea autorizada

- Aprobar ADR o decisiones en nombre de Roberto.
- Fusionar ramas o desplegar a producción.
- Configurar secretos, Telegram, Groq, wallet, Cloudflare, R2 o cuentas.
- Operar real o usar una cuenta de exchange, aunque sea con poco capital.
- Borrar datos, historia, experimentos negativos o evidencia incómoda.
- Declarar que el bot es rentable porque una muestra corta termina positiva.

## 10. Resultado documental de cada tarea

Claude debe entregar siempre:

1. Resumen comprensible para Roberto.
2. Archivos y líneas cambiadas.
3. Prueba que demuestra el problema y prueba que demuestra la solución.
4. Resultado exacto de la batería completa.
5. Riesgos o límites que siguen sin comprobarse.
6. Commit y rama, sin fusionar.
7. Progreso en Brain con evidencia; si aparece una decisión, queda propuesta, nunca aprobada.

