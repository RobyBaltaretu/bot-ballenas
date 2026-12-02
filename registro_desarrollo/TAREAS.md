# Registro de ejecución del plan de la auditoría (P00-T03)

Tablero **único** de las tareas de `auditoria_externa/PLAN_DESARROLLO_CLAUDE.md`. Aquí se ve qué está hecho, qué queda
y qué está bloqueado, sin repetir el informe. Las tareas del Brain (P00…P12) enlazan con este archivo.

Reglas (las comprueba `tests/test_registro_tareas.py`):

- Como mucho **una** tarea `EN_CURSO` a la vez (WIP = 1).
- Una tarea `HECHA` lleva su commit (SHA abreviado, o `cbf7ae1` mientras se hace el commit).
- Una tarea `HECHA` no puede depender de otra que no esté `HECHA` o `NO_SE_HACE`.
- `BLOQUEADA` y `NO_SE_HACE` llevan el motivo en «Evidencia / motivo».
- **No se añaden funciones fuera de este plan** (ADR-002, congelación de 3 meses). Una excepción exige hipótesis,
  métrica y decisión de Roberto, y se apunta aquí como fila nueva con prefijo `EXC-`.

Estados: `PENDIENTE`, `EN_CURSO`, `HECHA`, `BLOQUEADA`, `NO_SE_HACE`.

| ID | Tarea | Depende de | Estado | Commit | Evidencia / motivo |
|---|---|---|---|---|---|
| P00-T01 | Línea base de desarrollo | — | HECHA | bf0bdb5 | `registro_desarrollo/BASELINE.md`; 1003 pruebas OK |
| P00-T02 | Decisiones de Roberto sobre ADR-001..004 | P00-T01 | HECHA | d034cae | `registro_desarrollo/DECISIONES.md` |
| P00-T03 | Registro de alcance y WIP | P00-T02 | HECHA | cbf7ae1 | este archivo y `tests/test_registro_tareas.py` |
| P01-T01 | Estados formales de estrategia | P00-T03 | HECHA | 8acfe7d | `estados_estrategia.py`; todo SOMBRA por defecto; ver NOTAS_TAREAS.md |
| P01-T02 | Cerebro, memoria y exploración amplia a sombra | P01-T01 | HECHA | 7f77a47 | cerebro, memoria y exploración solo miden (ADR-001) |
| P01-T03 | Ballenas y contexto externo a observación | P01-T01 | HECHA | 8fdfb06 | ballenas sin veto ni operación; A/B idéntico |
| P01-T04 | Apagar y archivar la cartera direccional de funding | P01-T01 | HECHA | 5f9e599 | cartera direccional archivada; carry intacto |
| P01-T05 | Cerrar y archivar la cuenta agresiva | — | NO_SE_HACE | | ADR-003: Roberto decide «Mantenerla como está» |
| P01-T06 | Retirar analista IA del runtime | P00-T02 | HECHA | 4cc5fc7 | analista IA fuera del runtime; resumen determinista |
| P01-T07 | Retirar Macro, CoinGlass y liquidaciones del runtime | P00-T02 | HECHA | ab19eef | macro, CoinGlass y liquidaciones fuera del runtime; estudios conservados |
| P01-T08 | Memoria reducida al probador mínimo | P01-T02 | HECHA | 88f5d76 | memoria = probador mínimo; esquema v2 sin borrar |
| P02-T01 | Separar ledgers principal, sombra y experimentos | P01-T02 | HECHA | e0162ab | ledger v2: cuenta/naturaleza/experimento; invariante principal |
| P02-T02 | Esquema de trazabilidad por señal | P02-T01 | HECHA | 2faf318 | fichas offline con esquema v1; idempotentes |
| P02-T03 | Tres referencias obligatorias | P02-T02 | HECHA | c32afb0 | referencias.py: no operar, todas, regla simple; IC y caída |
| P02-T04 | Comparación homogénea aceptadas/rechazadas | P02-T03 | HECHA | edd26e2 | bruta −0,310 R reproducida; homogénea −0,011 [−0,52; +0,51] |
| P02-T05 | Informes de concentración | P02-T02 | HECHA | f544600 | concentración: mejores 1/2/5, HHI, n efectivo; en el resumen |
| P02-T06 | Invariantes contables y cierre incompleto | P02-T02 | HECHA | f2e0458 | propiedades: patrimonio, sin doble conteo, fills, reinicio; incompleto = None |
| P03-T01 | Modelo de costes por mercado y tamaño | P02-T01 | HECHA | bc62c5e | modelo_costes.py v1: 3 escenarios; mismas cifras que antes |
| P03-T02 | Registrar precios ejecutables públicos | P03-T01 | HECHA | 577f02d | foto pública del libro en cada decisión; error p50/p90/p99 offline |
| P03-T03 | Calibrar paper frente a ejecución observable | P03-T02 | BLOQUEADA | | Necesita snapshots acumulados durante semanas |
| P03-T04 | Gaps, marca, mechas y stops | P03-T01 | HECHA | dea159a | política conservadora registrada; causalidad y falta de precio |
| P04-T01 | Universo point-in-time | P00-T03 | HECHA | bee3df4 | universo PIT con cobertura y huella; vacío = nadie |
| P04-T02 | Sellado irreversible del holdout | P04-T01 | HECHA | 309574e | manifiesto + cadena de accesos con hash; manipulación falla cerrado |
| P04-T03 | Control de comparaciones múltiples | P04-T02 | HECHA | b087c0f | puerta: sin DSR/meseta/variantes no hay «supera» |
| P04-T04 | Prerregistro y potencia obligatorios | P04-T03 | HECHA | f0eb50f | esquema obligatorio + potencia; reproduce 1.103 ops y 0,587 R |
| P04-T05 | Pruebas automáticas de causalidad temporal | P04-T04 | HECHA | bc1eca4 | futuro alterado: pasado idéntico (ops, universo, particiones); control de fuga |
| P04-T06 | Paquetes de datos reproducibles | P04-T01 | HECHA | 4df90ad | manifiesto v2: procedencia, UTC, esquema, regenerar, licencia, verificar |
| P05-T01 | Archivar estrategias negativas | P04-T05 | HECHA | 01093b0 | ARCHIVADAS = RECHAZADO siempre; sin ledger ni sombra |
| P05-T02 | Prerregistrar `ruptura_4h_regimen` | P04-T05 | HECHA | 3de1db3 | prerregistro formal sin cambiar reglas; detecta solo ≥ 0,73 R |
| P05-T03 | Estabilidad y mesetas | P05-T02 | BLOQUEADA | | Necesita la muestra prerregistrada |
| P05-T04 | Decisión de continuidad de ruptura | P05-T03 | BLOQUEADA | | Solo al cumplirse n y días prerregistrados |
| P06-T01 | Instrumentar cada oportunidad y rechazo del carry | P03-T01 | HECHA | 778a3cd | evaluación estructurada: oportunidad / sin oportunidad / datos inválidos |
| P06-T02 | Fórmula, signo, unidad y sincronía de la base | P06-T01 | HECHA | c4828c0 | fallo de sincronía corregido: base con contado de ahora |
| P06-T03 | Umbral derivado del beneficio neto | P06-T02 | HECHA | 6f2bf95 | neto adverso > 0 a 72 h (≈124 %/año); solo añade exigencia |
| P06-T04 | Atomicidad de las dos patas | P06-T02 | HECHA | e631f87 | máquina de estados de dos patas; exposición desnuda visible |
| P06-T05 | Viabilidad con 200–230 USD | P06-T04 | HECHA | acbafd5 | no compensa con 200–230 USD ni al 200 %/año |
| P06-T06 | Decisión de continuidad del carry a 3 meses | P06-T05 | BLOQUEADA | | Al final del plazo de 3 meses |
| P07-T01 | Gate permanente de sombra del cerebro | P01-T02 | HECHA | 57a2566 | A/B de 5 cerebros = misma orden; 2 mutaciones detectadas |
| P07-T02 | Modelos base triviales | P02-T03 | HECHA | 9625a38 | media por estrategia y regla de régimen, mismas candidatas y trato |
| P07-T03 | Métrica económica de uplift | P07-T02 | HECHA | 13fafbd | uplift −0,46 R/señal [−0,64; −0,27]; en sombra −0,53 |
| P07-T04 | Ablaciones de fuentes | P07-T03 | HECHA | dfb0d27 | ablaciones implementadas y en el informe; cifras reales en el próximo laboratorio |
| P07-T05 | Fugas, caducidad y rollback | P04-T05 | HECHA | 5f2a7d4 | caducidad 14 días, manifiesto, rollback a sin cerebro; sin fugas |
| P07-T06 | Criterio de promoción del cerebro | P07-T05 | BLOQUEADA | | Necesita muestra; nunca automático |
| P08-T01 | Paper confirmatorio igual al piloto | P01-T02 | HECHA | 406a78d | simulado = límites del piloto (1/3/2x); estrés rotulado |
| P08-T02 | Riesgo conjunto y correlación | P02-T01 | HECHA | 95ea87a | un escenario por barrera agregada; 3 mutaciones detectadas |
| P08-T03 | Límites y parada experimental | P01-T02 | HECHA | 1e1753a | parada persistente en el ledger; solo se levanta revisando |
| P08-T04 | Campaña de recuperación ante fallos | P06-T04 | HECHA | 3398ba2 | 15 escenarios con estado final seguro; estado.json dañado ya no tumba el arranque |
| P08-T05 | Real físicamente inaccesible durante investigación | P00-T03 | HECHA | 13d4ee9 | cerrojo_real: real bloqueado y procesos sin credenciales |
| P08-T06 | Confirmación local del hash del piloto | P08-T05 | HECHA | 0ce9377 | confirmación local atada a la huella; ausente; no levanta el cerrojo |
| P09-T01 | Panel mínimo de cuatro vistas | P02-T01 | HECHA | 691fcab | 4 vistas (Cuenta/Operaciones/Evidencia/Salud); sin núcleo, Mesa, Ceto ni Sónar |
| P09-T02 | Retirar panel clásico | P09-T01 | HECHA | 7d9323c | matriz de paridad; clásico, Mesa y Sónar fuera; CSP estricta siempre |
| P09-T03 | Endurecer el panel remoto | P00-T02 | HECHA | 235437f | matriz de bypass: túnel sin clave solo lectura; panel sin credenciales |
| P09-T04 | Un supervisor y mapa de hilos | P01-T07 | HECHA | c218f7b | mapa de 12 hilos y procesos; ningún hilo sin registrar |
| P09-T05 | Alertas únicamente accionables | P08-T03 | HECHA | fb486fe | catálogo accionable con dedup, escalado y resuelta; parada lo usa |
| P09-T06 | Manual vigente breve e historial separado | P09-T05 | HECHA | 948027f | 5 documentos vigentes; configuración generada y comprobada; contradicciones corregidas |
| P10-T01 | Mutation testing de gates críticos | P09-T06 | HECHA | cfaf3fc | 14/14 mutaciones de barreras detectadas; aplicabilidad comprobada |
| P10-T02 | Fixtures sintéticos conocidos | P06-T04 | HECHA | 6c32e19 | paquete determinista usado en laboratorio, carry, paper y riesgo |
| P10-T03 | Fijar LF/CRLF en el repositorio | P00-T03 | HECHA | 31ab9c6 | .gitattributes mínimo; clon Windows comprobado |
| P10-T04 | Cerrar `ResourceWarning` del panel | — | HECHA | 11e3b48 | 0 ResourceWarning en la batería |
| P10-T05 | Eliminar dependencias del reloj real | P00-T03 | HECHA | bc792d3 | batería OK con reloj −400/+365/+1500 días |
| P11-T01 | Ficha obligatoria por experimento | P04-T04 | HECHA | 0ee2c82 | fichas; investigación nocturna congelada (ADR-002) |
| P11-T02 | Cementerio de hipótesis | P11-T01 | HECHA | 4e73dd0 | 846 lápidas importadas sin tocar registros; aviso de duplicados |
| P11-T03 | Presupuesto de investigación | P00-T02 | HECHA | afc6123 | presupuesto propuesto y medido; 2 límites excedidos piden decisión |
| P11-T04 | Revisiones prefijadas | P11-T01 | HECHA | 557a766 | semanal integridad + mensual evidencia; solo informes |
| P11-T05 | Cuadro mensual mínimo | P07-T03 | HECHA | df62435 | cuadro mensual con fuente por cifra y sin puntuación compuesta |
| P12-T01 | Gates automáticos de candidato a testnet | P08-T05 | BLOQUEADA | | Solo si P05 o P06 superan su prerregistro |
| P12-T02 | Campaña testnet de diez escenarios | P12-T01 | BLOQUEADA | | Requiere candidato y decisión de Roberto |
| P12-T03 | Simulacro de VPS, copia y restauración | P12-T02 | BLOQUEADA | | Solo tras superar testnet |
| P12-T04 | Diseño del piloto mínimo | P12-T03 | BLOQUEADA | | Requiere decisión expresa de Roberto |
| P12-T05 | Revisión a 90 días | P05-T04 | BLOQUEADA | | Al final del plazo, con datos congelados |

## P13 — Liga de sombras con autopromoción solo a simulado (01/12/2026)

Excepción a la congelación de ADR-002 decidida por Roberto el 01/12/2026 (ADR-005 y ADR-006 propuestas en el Brain; no aprobadas aquí). Rama `desarrollo/liga-sombras`.

| ID | Tarea | Depende de | Estado | Commit | Evidencia / motivo |
|---|---|---|---|---|---|
| P13-T01 | Inventario y diseño compatible (sin segundo sistema de estados) | P00-T03 | HECHA | 88cebe3 | estados_estrategia ampliado; RESUMEN_P13.md |
| P13-T02 | Registro canónico y estados de la liga | P13-T01 | HECHA | 104b5e1 | liga.catalogo y liga.Liga.registrar |
| P13-T03 | Esquema de métricas | P13-T02 | HECHA | 104b5e1 | liga_metricas.metricas |
| P13-T04 | Evaluador común de sombras | P13-T03 | HECHA | 5113e67 | sello por propuesta y costes en R (aprendizaje) |
| P13-T05 | Políticas de puertas versionadas | P13-T04 | HECHA | 104b5e1 | liga_politica (hash, validación cruzada) |
| P13-T06 | Motor de promoción | P13-T05 | HECHA | 104b5e1 | solo TRANSICIONES_AUTOMATICAS |
| P13-T07 | Motor de degradación (histéresis y enfriamiento) | P13-T06 | HECHA | 104b5e1 | pruebas 15, 16 y 17 |
| P13-T08 | Versionado inmutable y migración no destructiva | P13-T07 | HECHA | 104b5e1 | pruebas 13, 14 y migración |
| P13-T09 | Integración de la cuenta agresiva | P13-T08 | HECHA | 104b5e1 | SIMULADO_EXPERIMENTAL; pruebas 18-21 |
| P13-T10 | Política propia del carry | P13-T09 | HECHA | 104b5e1 | carry/politica.py; pruebas 22-24 |
| P13-T11 | Riesgo simulado por nivel | P13-T10 | HECHA | 5113e67 | liga_politica.limites_nivel y bot._limites_liga |
| P13-T12 | Persistencia e idempotencia | P13-T11 | HECHA | 104b5e1 | pruebas 12, 30 y 31 |
| P13-T13 | Vista «Liga de estrategias» | P13-T12 | HECHA | 7223dfa | #/liga y /api/liga (solo GET) |
| P13-T14 | Informe determinista de la liga | P13-T13 | HECHA | 7223dfa | veredicto.informe_liga |
| P13-T15 | Mutaciones selectivas | P13-T14 | HECHA | 7f6032b | 24 de 24 detectadas |
| P13-T16 | Documentación | P13-T15 | HECHA | (este commit) | manual vigente, CLAUDE.md y RESUMEN_P13.md |

## P13-F — Correcciones de la revisión de P13 y decisiones de Roberto (02/12/2026)

Pedido por Roberto tras `revision_p13/INFORME_ANALISTA.md`. Rama `claude/audit-algo-trading-bot-nua1pw`.

| ID | Tarea | Estado | Commit | Evidencia |
|---|---|---|---|---|
| P13F-T01 | Decisiones: ruptura_4h y fuerza_4h en simulado, 10 mercados del piloto, simulado solo en ellos | HECHA | ebc59ca | tests/test_decisiones_20261202.py |
| P13F-T02 | Liga: A-01, A-04..A-09, A-11, A-14, A-15, H4, H7 | HECHA | aa8c4fc | tests/test_liga_p13f.py, tests/test_revision_p13.py |
| P13F-T03 | Referencias: mercado (A-02) y regla base sin filtros de la agresiva (A-03) | HECHA | f624ad3 | tests/test_revision_p13.py, test_liga_p13f.ReferenciaDeLaAgresiva |
| P13F-T04 | Herramientas y operación: A-10, H3, H6, H9, RA-05, RA-07 | HECHA | 074ac0b | test_liga_p13f (H3, H6, H9, RA-07), test_revision_p13 (A-10) |
| P13F-T05 | Documentación, mutaciones (30 de 30) y texto para el Brain | HECHA | (este commit) | CLAUDE.md, ESTADO_ACTUAL.md, CRITERIOS_DE_PROMOCION.md, revision_p13/BRAIN_P13F.md |
| P13F-T06 | Registrar en el Brain | BLOQUEADA | | El conector del Brain no arranca en la sesión en la nube: texto en revision_p13/BRAIN_P13F.md |

