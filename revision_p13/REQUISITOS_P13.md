# Requisitos de P13 y peticiones posteriores (fuente para el analista)

Transcripción del encargo P13 que recibió Claude el 01/12/2026 (redactado por Codex para Roberto). Se conservan la
estructura y el contenido; solo cambia el formato (las listas largas van en línea). Después vienen las peticiones de
Roberto que llegaron una vez terminado P13.

---

## P13 — Liga de estrategias en sombra y autopromoción a simulado

Trabaja en el repositorio `RobyBaltaretu/bot-ballenas`.

### 1. Contexto y cambio decidido por Roberto

La auditoría y el plan anterior ya se desarrollaron en la rama `desarrollo/plan-auditoria`. Según el último
checkpoint de `bot-ballenas` en AI Central Brain:

- P00–P11 se desarrollaron en esa rama.
- El último handoff menciona el commit `ed44974`.
- La batería terminó con 1.201 pruebas OK.
- Cerebro, memoria, exploración y ballenas quedaron en sombra.
- La cuenta agresiva no se eliminó.

No repitas P00–P11.

Roberto ha decidido:

1. La cuenta agresiva se mantiene activa en SIMULADO, aislada de la cuenta principal y con sus propias estadísticas.
2. Todas las estrategias elegibles deben participar en una liga de sombras.
3. Una estrategia podrá promocionarse automáticamente de sombra a niveles simulados cuando demuestre evidencia
   suficiente.
4. También debe degradarse automáticamente si pierde esa evidencia o aparece un problema técnico.
5. Nunca habrá autopromoción a testnet, piloto real o dinero real.
6. Testnet, REAL, aumento de riesgo real y promociones reales necesitan una decisión manual y explícita de Roberto.
7. El objetivo no es que todas operen: es que todas generen evidencia comparable y que solo las mejores ocupen
   riesgo ficticio.

AI Central Brain contiene ADR-005 (mantener la agresiva simulada e independiente), ADR-006 (liga de sombras con
autopromoción solo a simulado) y la tarea P13 `e146d737-0c2c-4aed-87c5-11ec0055431a` (IN_PROGRESS, owner
`client:claude`). Las ADR siguen como propuestas: no las apruebes en nombre de Roberto.

### 2. Seguridad obligatoria

- No leas ni muestres `.env`, claves, tokens, contraseñas o wallets. No pidas secretos.
- No llames a `/exchange`, no envíes órdenes reales y no conectes una wallet.
- No cambies `modo` a REAL ni actives `piloto_real`.
- No aumentes `riesgo.TECHOS_REAL` ni cambies promociones reales.
- No modifiques la carpeta del bot en marcha, no escribas `comandos_panel.json` y no arranques, pares ni reinicies el
  bot vivo.
- No borres datos ni historia.
- No hagas push a `main` ni fusiones ramas.
- Todas las pruebas deben funcionar sin red; los servicios públicos de mercado se prueban con fixtures.
- La cuenta agresiva sigue siendo exclusivamente simulada.
- La autopromoción termina siempre en un estado simulado.

### 3. Preparación

1. Recupera el proyecto `bot-ballenas` de AI Central Brain.
2. Lee el contexto, la salud, el último checkpoint y la tarea P13.
3. No crees otro proyecto Brain.
4. Comprueba el estado remoto de `desarrollo/plan-auditoria`.
5. Verifica cuál es su último commit real; no des por hecho que sigue siendo `ed44974`.
6. Crea una rama nueva desde esa: `desarrollo/liga-sombras`.
7. No trabajes sobre la carpeta viva.
8. Ejecuta antes de modificar `python -m unittest discover -s tests -t .`.
9. Guarda el resultado exacto.
10. Inspecciona antes de diseñar nada:
    - código: `estados_estrategia.py`, `sombras.py`, `aprendizaje.py`, `veredicto.py`, `laboratorio.py`,
      `validacion.py`, `preregistro.py`, `papel.py`, `bot.py`, `configuracion.py`, `panel.py`;
    - configuración y carpetas: `config.json`, `agresiva/`, `carry/`, `panel_web/`;
    - pruebas: las incorporadas en `desarrollo/plan-auditoria`;
    - documentos: `registro_desarrollo/RESUMEN_FINAL.md`, `registro_desarrollo/TAREAS.md`,
      `auditoria_externa/INFORME.md`, `auditoria_externa/PLAN_DESARROLLO_CLAUDE.md`.

Reutiliza el trabajo existente: no construyas un segundo sistema de estados, ledger o evaluador si ya existe uno
ampliable.

### 4. Objetivo funcional

Liga común en la que las estrategias generen propuestas y resultados comparables sin tocar capital.

Flujo de subida: REGISTRADA → SOMBRA → SIMULADO_PROBATORIO → SIMULADO_CONFIRMATORIO → CANDIDATA_TESTNET.

Flujo de bajada: SIMULADO_CONFIRMATORIO → SIMULADO_PROBATORIO → SOMBRA → RECHAZADA o CADUCADA.

`CANDIDATA_TESTNET` es solo una etiqueta informativa y no puede iniciar testnet. No debe existir ninguna transición
automática desde ningún estado hacia: testnet efectiva, PILOTO_REAL, REAL, aumento de riesgo real, promoción de
estrategia real o autorización de wallet.

### 5. Estrategias incluidas

Como mínimo:

- ruptura 4 h y ruptura 4 h por régimen;
- retroceso, reversión, fuerza, momentum y funding direccional;
- ballenas;
- cerebro como selector, memoria y exploración amplia;
- carry cubierto y cuenta agresiva;
- cualquier otra familia que siga en el registro de estrategias.

Macro, CoinGlass, liquidaciones y los conectores retirados no deben volver a activarse en el runtime solo para
participar en la liga. Si una estrategia puede evaluarse offline con datos existentes, se usa el modo offline.

La liga no justifica reintroducir hilos innecesarios, consultas LLM, APIs de pago, vistas decorativas, servicios
eliminados ni dependencias externas no validadas.

### 6. Registro canónico de estrategias

Registro único con, como mínimo:

- identidad: `strategy_id`, nombre legible, familia y versión;
- huellas: hash de código y hash de parámetros;
- estado y tipo de evaluación (runtime, offline, cuenta simulada independiente o carry por oportunidad);
- fechas: inicio de la versión y caducidad;
- preregistro asociado, referencia contra la que se compara y políticas de promoción y de degradación;
- riesgo simulado permitido;
- motivo del estado y momento del último cambio;
- ID del experimento y número real de variantes probadas.

Los IDs deben ser estables e idempotentes. Solo una versión activa por experimento.

### 7. Versionado inmutable

Si cambia cualquiera de estos elementos, la versión anterior se cierra y la nueva vuelve a SOMBRA con muestra cero:
entrada, salida, stop, take profit, filtro, régimen, parámetros, universo, features, modelo, costes, horizonte,
dimensionado o código material.

Ejemplo: `ruptura_4h:v1` conserva sus 80 operaciones y `ruptura_4h:v2` empieza de nuevo en sombra. No mezcles
muestras de versiones materialmente diferentes. No borres la versión anterior.

### 8. Evaluador común de sombras

Cuando sea técnicamente aplicable, todas se evalúan con:

- los mismos timestamps de mercado, modelo de costes y reglas de antigüedad de datos;
- el mismo esquema de resultados y las mismas convenciones de R;
- separación entre PnL hipotético y PnL simulado;
- la misma política de cierre cuando haya comparabilidad;
- referencias calculadas sobre el mismo periodo.

Cada propuesta registra:

- identidad: ID único, estrategia y versión, experimento;
- fechas: información disponible, señal y entrada hipotética;
- mercado: activo, lado y régimen;
- precios: entrada teórica, entrada ejecutable estimada, stop y salida;
- costes: comisiones, deslizamiento, funding y costes adicionales;
- resultado: R bruto, R neto, PnL hipotético y benchmark;
- razón de aceptación o rechazo, y calidad y antigüedad de los datos.

Una sombra nunca puede:

- modificar efectivo ni patrimonio;
- crear una posición en `papel.json`, consumir margen ni ocupar cupos;
- modificar el riesgo abierto;
- mezclarse con el ledger principal ni aparecer como fill real o paper.

Añade invariantes automáticos que lo demuestren.

### 9. Referencias obligatorias

Cada estrategia se compara al menos contra:

1. no operar;
2. operar todas las señales válidas;
3. una regla sencilla de su misma familia;
4. la estrategia vigente o campeona de esa familia.

Para el cerebro: aceptar todo, rechazar todo, media histórica por estrategia y regla sencilla por régimen.

Para una estrategia direccional: la señal sin filtros adicionales, el mismo lado y periodo, y los mismos costes y
salidas.

El ranking no puede usar solo PnL bruto.

### 10. Métricas de la liga

Calcular y mostrar:

- **Muestra:** operaciones cerradas, días naturales, días efectivos y n efectivo.
- **Resultado:** R medio bruto y neto con intervalo de confianza, PnL hipotético y drawdown.
- **Costes:** beneficio bruto, costes y costes como % del beneficio bruto.
- **Referencias:** uplift frente a la referencia y su intervalo.
- **Calidad del resultado:** % de aciertos y payoff.
- **Estabilidad:** por subperiodo, por activo y por régimen; resultado de largos y cortos.
- **Concentración:** contribución de las 1, 2 y 5 mejores operaciones, resultado sin ellas y concentración.
- **Sobreajuste:** DSR, PBO cuando proceda y número de variantes probadas.
- **Operativa:** calidad de datos y errores operativos.
- Motivo por el que no supera la siguiente puerta.

Toda cifra debe poder reconstruirse offline desde el ledger o los registros de sombra.

### 11. Puertas de promoción configurables y versionadas

No disperses umbrales por el código. Crea una política de gates:

- versionada, validada y auditable;
- con valores por familia, fecha de vigencia y hash;
- con pruebas y cerrada por defecto.

Cada promoción registra:

- la política aplicada, las métricas observadas y los umbrales;
- el resultado de cada condición y la decisión final;
- los estados anterior y posterior y el timestamp;
- la versión de la estrategia y el hash de código;
- un evento idempotente.

No se promociona por ranking: ser la mejor de estrategias negativas no basta.

### 12. Puerta inicial para estrategias de 1 h y 4 h

Configuración inicial conservadora, no constantes escondidas:

- **Muestra:** mínimo 60 operaciones cerradas, mínimo 45 días naturales y n efectivo mínimo configurable.
- **Resultado:** R medio neto mínimo de +0,10 R, con el límite inferior del IC90 por encima de cero.
- **Referencia:** uplift neto positivo frente a la referencia; según la fase, su intervalo favorable o al menos no
  claramente negativo.
- **Estabilidad:** al menos dos de tres subperiodos positivos.
- **Integridad:** ninguna violación de lookahead ni discrepancia contable; datos de calidad suficiente y costes
  completos.
- **Concentración:** las cinco mejores operaciones no explican más del 50 % del beneficio.
- **Riesgo:** drawdown inferior al máximo prerregistrado.
- **Sobreajuste:** DSR y PBO dentro de sus límites cuando se hayan probado variantes múltiples.
- **Congelación:** estrategia y parámetros congelados.

Separa las condiciones obligatorias de las informativas. No rebajes estos umbrales tras ver que ninguna promociona.
Si algún valor no puede imponerse bien, documenta el motivo y déjalo configurable y bloqueado.

### 13. Cuenta agresiva

Se mantiene. No la cierres, no la archives y no la pases a sombra en sustitución de su cuenta.

Conserva:

- su cuenta simulada, su capital, su ledger y su riesgo, todos separados;
- su proceso, si sigue haciendo falta;
- su panel e informe propios;
- su resultado histórico visible.

Participa en la liga como participante especial:

- estado inicial `SIMULADO_EXPERIMENTAL`;
- no se suma al PnL principal ni consume riesgo de la cuenta principal;
- no puede promocionarse automáticamente a real;
- su historia de 723 operaciones negativas no se oculta, y las 60 operaciones recientes positivas no la reinician ni
  borran la evidencia histórica;
- se distinguen la muestra histórica, la muestra forward y la versión actual.

Puerta orientativa para considerarla `SIMULADO_CONFIRMATORIO`:

- muestra: al menos 200 operaciones forward de la versión actual y al menos 60 días;
- resultado: neto de todas las comisiones, R medio neto positivo y límite inferior del IC90 por encima de cero;
- referencia: uplift positivo frente a su regla base;
- estabilidad mensual;
- drawdown dentro del preregistro;
- costes razonables respecto al beneficio bruto;
- resultado no concentrado en pocas operaciones.

Puede seguir operando en simulado aunque no supere la puerta; entonces conserva la etiqueta `SIMULADO_EXPERIMENTAL`.
No cambies su riesgo durante P13 salvo que una prueba demuestre un bug.

### 14. Carry

El carry no usa automáticamente el requisito de 60 operaciones: tiene una política específica.

Una oportunidad pasa de sombra a ejecución paper de dos patas si se cumple todo esto:

- **Patas:** existen las dos y el contado es comprable.
- **Datos:** timestamps sincronizados, bid/ask válido y datos no obsoletos.
- **Mercado:** profundidad suficiente, funding previsto válido y base correctamente calculada.
- **Costes:** los de las dos entradas y las dos salidas, más el deslizamiento y un margen de seguridad.
- **Resultado:** beneficio neto positivo en el escenario adverso.
- **Exposición:** desnuda dentro del máximo y capital suficiente.

Promover una oportunidad no equivale a promover toda la estrategia. La estrategia carry acumula ciclos cerrados y
mide:

- funding previsto frente al realizado;
- base de entrada y de salida;
- coste de cada pata y fills parciales;
- tiempo de permanencia y beneficio neto;
- incidentes y exposición desnuda;
- resultado en escenario adverso.

Nunca habilites carry real.

### 15. Estados simulados y riesgo

| Nivel | Riesgo por operación | Posiciones | Riesgo agregado | Apalancamiento |
|---|---|---|---|---|
| SOMBRA | 0 % | sin capital ni posiciones | — | — |
| SIMULADO_PROBATORIO | 0,25 % | máx. 1 por estrategia | 0,50 % entre probatorias | 2x |
| SIMULADO_CONFIRMATORIO | 0,50 % | máx. 2 | 1,50 % | 2x |
| SIMULADO_APROBADO | 1 % | — | 3 % total | 2x |

- SOMBRA: resultado solo hipotético.
- PROBATORIO: para estrategias recién promocionadas; capital ficticio y ledger simulado separado.
- CONFIRMATORIO: tras superar una segunda puerta con muestra nueva.
- APROBADO: solo con evidencia confirmatoria suficiente; sigue siendo dinero ficticio.

No subas automáticamente más allá de esos límites ni modifiques los límites reales. La agresiva conserva su riesgo
simulado independiente y no entra en el agregado de la principal. El carry usa sus propios límites de capital y de
exposición de dos patas.

### 16. Autodegradación

Automática y reversible. Vuelve a SOMBRA o BLOQUEADA si:

- **Versión:** cambia el código, los parámetros o el hash de configuración material; caduca la versión; falta el
  preregistro.
- **Datos:** aparecen datos obsoletos, se detecta lookahead o el modelo o los datos son incompatibles.
- **Contabilidad:** falla una conciliación o una sombra contamina el PnL.
- **Resultado:** supera el drawdown permitido, pierde el uplift mínimo en su ventana, sube demasiado la concentración
  o los costes eliminan el beneficio.
- **Ejecución:** error de stop, posición huérfana o fallos repetidos de la ejecución simulada.

Las condiciones estadísticas móviles tienen ventana fija, tamaño mínimo, histéresis y periodo de enfriamiento. Los
fallos de seguridad, integridad o contabilidad bloquean al momento.

### 17. Promociones idempotentes

El evaluador puede ejecutarse varias veces sin duplicar transiciones. Hace falta:

- ID estable de evaluación y de evento;
- bloqueo contra promociones simultáneas;
- persistencia atómica y recuperación tras reinicio;
- auditoría de los estados anterior y posterior, con la razón completa;
- protección frente a un reloj incorrecto.

No se puede promocionar dos veces la misma versión con la misma evidencia.

### 18. Panel

Vista «Liga de estrategias» dentro del panel simplificado.

Por cada estrategia muestra:

- **Identidad:** posición en la tabla, estrategia, versión, familia, hash abreviado.
- **Estado:** estado, cuenta y motivo del estado.
- **Muestra:** operaciones, días y n efectivo.
- **Resultado:** R medio neto con su intervalo, PnL y drawdown.
- **Calidad:** costes, uplift, concentración, DSR/PBO y calidad de datos.
- **Puerta:** criterios superados y pendientes, y cuánto falta para la siguiente.
- **Ciclo de vida:** fecha de caducidad y última promoción o degradación.

No uses colores ni el ranking para esconder evidencia negativa.

Distingue visualmente sombra, simulado experimental, simulado probatorio, simulado confirmatorio, candidata a
testnet, bloqueada y rechazada. La agresiva se ve como independiente. El carry muestra oportunidades, rechazos y
ciclos, no solo operaciones.

### 19. Informes y veredicto

Amplía el informe determinista y `veredicto.py` para generar:

- clasificación completa;
- promociones y degradaciones;
- estrategias próximas a la puerta y bloqueadas, con sus motivos;
- cambios de versión;
- resultado por familia, concentración y costes;
- comparación contra las referencias.

Sin LLM. El ranking no es una recomendación financiera.

### 20. Pruebas obligatorias

Pruebas sin red para, como mínimo:

| N.º | Prueba |
|---|---|
| 1–4 | Una sombra no modifica efectivo, no crea posiciones, no consume margen y no entra en el PnL principal |
| 5 | PnL positivo con muestra insuficiente no promociona |
| 6 | Muchas operaciones con R neto negativo no promociona |
| 7 | Depender de las cinco mejores operaciones no promociona |
| 8 | Costes incompletos no promociona |
| 9 | Datos obsoletos no promociona |
| 10 | Lookahead no promociona |
| 11 | Superar todos los gates pasa a probatorio |
| 12 | La transición es idempotente |
| 13 | Cambiar parámetros crea una versión nueva en sombra |
| 14 | La muestra anterior se conserva |
| 15 | Una probatoria puede degradarse |
| 16 | La histéresis impide oscilaciones diarias |
| 17 | Un fallo contable bloquea al momento |
| 18 | La agresiva sigue funcionando en su cuenta simulada |
| 19 | La agresiva no se suma a la cuenta principal |
| 20 | La agresiva no puede promocionarse a real |
| 21 | El historial negativo de la agresiva sigue visible |
| 22 | El carry usa su puerta específica |
| 23 | Una oportunidad de carry con una sola pata se rechaza |
| 24 | Una oportunidad de carry con neto negativo se rechaza |
| 25 | Ningún estado salta solo a testnet |
| 26 | Ningún estado salta solo a real |
| 27 | Ningún comando del panel aprueba testnet ni real |
| 28 | Mutar el gate de real hace fallar una prueba |
| 29 | Mutar la separación del ledger hace fallar una prueba |
| 30 | Reiniciar conserva estados y no duplica promociones |
| 31 | El reloj es inyectable |
| 32 | La tabla del panel explica cada condición |
| 33 | Las métricas se reconstruyen offline |
| 34 | Dos ejecuciones con los mismos datos dan el mismo resultado |
| 35 | La corrección por múltiples pruebas usa el número real de variantes |

Mutation testing selectivo de:

- la separación entre sombra y cuenta principal;
- los gates de promoción;
- las prohibiciones de testnet y de real;
- la separación de la cuenta agresiva;
- la integridad de costes y la antigüedad de datos;
- la creación de versión nueva.

### 21. Migración

Migración no destructiva desde `desarrollo/plan-auditoria`.

No borres:

- el ledger ni las sombras existentes;
- los datos de la agresiva ni los del carry;
- los modelos, las versiones, los resultados históricos ni los estados anteriores.

Si faltan campos: márcalos como `desconocido`, no inventes valores, conserva el registro original y documenta la
limitación.

La primera ejecución es segura y cerrada por defecto. Ninguna estrategia antigua aparece ya promocionada solo por su
PnL histórico positivo.

### 22. Configuración

Configuración validada para:

- **Liga:** habilitación, familias elegibles, frecuencia del evaluador y modo offline/runtime.
- **Puertas:** gates por familia, tamaños de muestra, días mínimos, umbrales de R y nivel de confianza.
- **Límites:** concentración máxima y drawdown.
- **Transiciones:** histéresis, enfriamiento y caducidad.
- **Riesgo:** riesgo por nivel.
- **Experimentos aparte:** política del carry y cuenta agresiva.

Los defaults son conservadores. No dupliques valores entre `config.json` y `DEFECTOS` sin una regla clara.
`python bot.py --validar-config` muestra la configuración efectiva.

Validaciones cruzadas:

- riesgo probatorio ≤ confirmatorio ≤ simulado aprobado;
- la liga no puede modificar nada de real;
- muestra mínima y días mínimos positivos;
- niveles de confianza válidos;
- carry con política propia y agresiva separada.

### 23. Documentación

Actualiza:

- `ESTADO_ACTUAL.md`, `CONFIGURACION_EFECTIVA.md`, `EXPERIMENTOS.md` y `CRITERIOS_DE_PROMOCION.md`;
- el manual del panel;
- el registro de tareas y el resumen final.

Explica en lenguaje sencillo:

- qué es una sombra;
- qué significa promocionar y qué no significa;
- por qué ganar dinero hipotético no basta;
- cómo se degrada una estrategia;
- cómo interpretar la cuenta agresiva;
- por qué el carry tiene otra puerta;
- por qué nunca se autopromociona a real.

Corrige cualquier documento que todavía diga que la agresiva se eliminará. No reescribas la historia de la auditoría:
añade una nota con la decisión posterior de Roberto.

### 24. Commits y secuencia

WIP máximo de uno y commits pequeños. Secuencia recomendada:

1. Inventario y diseño compatible.
2. Registro y estados.
3. Esquema de métricas.
4. Evaluador común de sombras.
5. Políticas de gates.
6. Motor de promoción.
7. Motor de degradación.
8. Versionado y migración.
9. Integración de la agresiva.
10. Política del carry.
11. Riesgo simulado por nivel.
12. Persistencia e idempotencia.
13. Panel.
14. Informes.
15. Mutation testing.
16. Documentación.

Después de cada bloque:

- pruebas focalizadas, y la batería completa cuando el riesgo lo justifique;
- `git diff --check`;
- un commit pequeño;
- progreso de P13 en el Brain, con commit y pruebas.

### 25. AI Central Brain

Proyecto `bot-ballenas`. No crees proyectos nuevos.

Al empezar, llama a `brain_get_project`, `brain_get_health`, `brain_get_context` y `brain_get_task` (P13
`e146d737-0c2c-4aed-87c5-11ec0055431a`). Usa control optimista de versión.

Después de cada bloque relevante, `brain_record_progress` con la rama, el commit, los archivos, las pruebas y las
limitaciones. No apruebes ADR-005, ADR-006 ni ninguna otra decisión.

Si P00–P11 aparecen abiertas aunque estén terminadas:

- verifica sus commits y su evidencia;
- ciérralas solo si el trabajo está efectivamente completo, no por una simple afirmación del checkpoint;
- registra cualquier excepción.

Al finalizar:

1. Registra el documento técnico como artefacto, si es nuevo.
2. Crea un checkpoint con:
   - estado final, rama, commits y archivos;
   - resultado exacto de pruebas y de mutaciones;
   - estrategias incorporadas, gates y migración;
   - limitaciones y decisiones pendientes de Roberto.
3. Marca P13 DONE solo si se cumple toda la definición de terminado.
4. No guardes secretos en el Brain.

### 26. Definición de terminado

P13 solo termina si se cumple todo esto:

- **Registro y estados:**
  - todas las estrategias elegibles están en el registro;
  - las versiones son inmutables;
  - la migración no destructiva está probada.
- **Separación:**
  - las sombras no contaminan el capital;
  - la agresiva sigue separada;
  - el carry tiene su propia política.
- **Evaluación:**
  - existe el evaluador común;
  - las puertas están configuradas y versionadas;
  - la promoción y la degradación son idempotentes.
- **Seguridad:**
  - no existe ruta automática a testnet ni a real;
  - el mutation testing detecta la eliminación de los gates críticos.
- **Visibilidad:** el panel explica cada estado.
- **Calidad y cierre:**
  - toda la batería está en verde;
  - la documentación está actualizada;
  - la rama está subida y el Brain actualizado;
  - no se ha tocado el bot vivo ni se ha fusionado nada.

### 27. Entrega final

A Roberto:

- **Resumen:** un resumen sencillo.
- **Código:** rama, commits y archivos cambiados.
- **Estrategias:** número registrado y estado inicial de cada una.
- **Reglas:** reglas exactas de promoción y de degradación; riesgo por nivel.
- **Experimentos aparte:** tratamiento de la agresiva y del carry.
- **Panel:** captura o descripción.
- **Resultados:** resultado exacto de las pruebas y del mutation testing.
- **Pendiente:** limitaciones y decisiones que todavía corresponden a Roberto.

No declares que una estrategia tiene ventaja solo porque el sistema de autopromoción esté implementado. Implementar
la puerta no significa que ninguna estrategia la haya superado.

---

## Peticiones posteriores de Roberto (01/12/2026, después de cerrar P13)

1. Al ofrecerle fusionar (aviso: el §2 lo prohibía), respondió **«Si, fusiona»**. Se fusionó en `main`, se desplegó
   en el bot vivo y se reiniciaron el bot y el panel. Commits `7893328` y, después, `525575d`.
2. **«No veo en el panel en ningún sitio la cuenta agresiva, revísalo y añádelo al panel. Actualiza el brain con los
   últimos detalles y modificaciones.»** Commit `ddc6537`.
3. **«En la cuenta agresiva, vamos a apagar retroceso a la media, archívala como que no pasa el filtro.»** Commit
   `7720302`.
4. **«Experimentos no se ve en el móvil.»** Commit `d1778a3`.
5. **«Prepara un informe completo para el analista, que revise tu trabajo, evalúe las correcciones y busque gaps,
   errores de funcionamiento, errores de código y lo contraste contra los requisitos ofrecidos, así como contrastar
   contra el brain y actualice con lo que obtenga al finalizar el análisis.»** Este encargo (`ENCARGO_ANALISTA.md`).
