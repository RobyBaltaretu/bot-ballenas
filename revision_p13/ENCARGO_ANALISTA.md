# Encargo para el analista: revisión independiente de P13 y de los cambios posteriores

**Preparado por:** Claude, autor del trabajo que se revisa. Versión 2, del 01/12/2026 a las 16:50 UTC: incluye las
correcciones H1–H4 que pidió Roberto.
**Proyecto:** `RobyBaltaretu/bot-ballenas`. En AI Central Brain: proyecto `bot-ballenas`, tarea de revisión
**R-P13** (`867c568e-5ccf-4c1c-900f-2f1053c893ec`).

**Qué se pide:**

- revisar el trabajo de Claude;
- evaluar las correcciones, en especial H1–H4;
- buscar gaps, errores de funcionamiento y errores de código;
- contrastar contra los requisitos (`revision_p13/REQUISITOS_P13.md`) y contra el Brain;
- al terminar, actualizar el Brain con el resultado.

**No te fíes de este documento: lo escribió el autor del código.** La sección 5 lista lo que el propio autor encontró
y corrigió o dejó abierto. Tu trabajo es confirmarlo o refutarlo y, sobre todo, encontrar lo que **no** está ahí.

---

## 1. Reglas de seguridad (obligatorias)

Son las de `CLAUDE.md`. Además, para esta revisión:

- No leas ni muestres `.env`, claves, tokens, wallets ni credenciales. No pidas secretos.
- No envíes órdenes, no llames a `/exchange`, no conectes una wallet.
- No cambies `modo`, ni `piloto_real`, ni `riesgo.TECHOS_REAL`, ni ninguna promoción real.
- **No toques la carpeta viva** (`C:\Users\rober\Documents\bot-ballenas-v6\bot-ballenas`):
  - no escribas `comandos_panel.json`;
  - no arranques, pares ni reinicies el bot, el panel ni la cuenta agresiva;
  - lo que necesites de la carpeta viva, léelo o cópialo a una carpeta temporal.
- **No corrijas código en `main`.** Las pruebas de reproducción van en una rama propia, `revision/p13`, creada desde
  `main`. No la fusiones.
- No apruebes ADR-005 ni ADR-006 ni ninguna decisión en el Brain: siguen **propuestas**.
- Todas las pruebas corren **sin red**: `tests/__init__.py` corta la red y no se desactiva.
- No borres datos ni historia: ledger, sombras, `liga_estado.json`, registros de la agresiva y del carry.

## 2. Qué se revisa

Todo está fusionado en `main` y desplegado en el bot vivo. El rango es `ed44974..f371947`.

| Commit | Qué es | Petición |
|---|---|---|
| `7f9abef` | Taller: la vista Salud devolvía 500 tras un reinicio (p95 = None) | Arreglo encontrado al verificar un despliegue |
| `88cebe3` | P13-1: niveles simulados en `estados_estrategia`; `TRANSICIONES_AUTOMATICAS`; doble barrera contra testnet y real | P13 |
| `104b5e1` | P13-2: `liga.py`, `liga_metricas.py`, `liga_politica.py`, `carry/politica.py`; config y validación | P13 |
| `5113e67` | P13-3: integración en el bot (sombras de archivadas, sello por propuesta, una sombra por estrategia, costes en R, riesgo por nivel) | P13 |
| `4f5b1a9` | P13-4: `tests/test_liga.py` | P13 |
| `7223dfa` | P13-5: vista «Liga de estrategias» (`#/liga`, `/api/liga`) y `veredicto.informe_liga` | P13 |
| `7f6032b` | P13-6: mutaciones | P13 |
| `7893328` | P13-7: documentación; funding previsto del carry; liquidaciones offline | P13 |
| `525575d` | El panel mostraba «Política null» (config sin valores por defecto) | Encontrado tras desplegar |
| `ddc6537` | Agresiva visible en Inicio, «Más» y Evidencia; fuera el enlace a `/clasico` | «No veo en el panel la cuenta agresiva» |
| `d1778a3` | En el móvil, el botón «Salud» abre «Más» (Salud y Experimentos) | «Experimentos no se ve en el móvil» |
| `7720302` | Agresiva v5: `retroceso_15m` apagada y archivada «por no pasar el filtro» | «Apaga retroceso a la media» |
| `ab617b1` | Primera versión de este encargo y `REQUISITOS_P13.md` | «Prepara un informe para el analista» |
| `e972ada` | **H1** incidencias por versión, **H2** fallos de ejecución reales, **H3** prueba de extremo a extremo | «Corrige las incidencias» |
| `f371947` | **H4** sincronía real de los libros del carry | «Corrige las incidencias» |

Documentos de referencia:

- `registro_desarrollo/RESUMEN_P13.md` y `registro_desarrollo/TAREAS.md` (P13-T01..T16);
- el manual vigente: `ESTADO_ACTUAL.md`, `CRITERIOS_DE_PROMOCION.md`, `EXPERIMENTOS.md`, `CONFIGURACION_EFECTIVA.md`;
- `CLAUDE.md`, secciones P13 y «Cuenta agresiva: reglas v5»;
- `PANEL_REDISENO.md`, sección «Liga de estrategias».

## 3. Cómo reproducir

Trabaja en un clon o worktree limpio de `main`, no en la carpeta viva.

```
python -m unittest discover -s tests -t .          # esperado: Ran 1269 tests ... OK
python tests/mutaciones.py                         # esperado: 28 de 28 detectadas
python bot.py --validar-config                     # configuración efectiva de la liga
python liga.py                                     # reconstrucción offline (sin escribir nada)
python manual.py                                   # regenera CONFIGURACION_EFECTIVA.md (debe salir idéntico)
```

Para mirar datos reales sin tocar nada, copia a una carpeta temporal estos archivos de la carpeta viva:

- `liga_estado.json` y `registro/liga_eventos.jsonl`;
- `aprendizaje.json` y `registro/ledger.jsonl`;
- `registro/agresiva.jsonl`, `agresiva_estado.json` y `agresiva_historia.json`;
- `papel_carry.json` y `carry_estado.json`.

Luego usa `liga.informe_offline(carpeta, cfg, ahora=..., fuentes=liga.fuentes_desde_disco(carpeta))`, o
`liga.incidencias_ledger` y `liga.contar_incidencias` sobre `Ledger(carpeta + "/registro")`.

**Estado vivo observado por el autor** (01/12/2026, 16:48 UTC, tras desplegar `f371947`):

- bot reiniciado a las 16:47 UTC, simulado, 275,50 USD;
- liga:
  - 23 eventos, todos `nueva_version`, entre ellos `agresiva:v2` tras v5 y `carry_cubierto:v2`, porque cambió su
    código;
  - 19 participantes en SOMBRA y 2 en SIMULADO_EXPERIMENTAL; ninguna promoción;
  - `ruptura_4h:v1` ya **no** falla «contabilidad» (H1); solo le faltan condiciones de muestra;
- agresiva: reglas `ruptura_15m`, `retroceso_15m` archivada, 0 abiertas.

## 4. Autoevaluación contra los requisitos (a verificar, no a creer)

Leyenda: ✅ cumple · 🟡 parcial · ❌ no cumple. Las referencias son a `main` en `f371947`.

| § | Requisito | Autoevaluación | Evidencia o duda |
|---|---|---|---|
| 3 | Preparación: Brain, rama nueva, batería base | ✅ | Base 1202 OK sobre `7f9abef`; rama `desarrollo/liga-sombras`. **Desviación:** el HEAD real era `7f9abef`, no `ed44974` |
| 4 | Flujo de estados; nada automático a testnet ni a real | 🟡 | `estados_estrategia.TRANSICIONES_AUTOMATICAS` y `transicion_automatica`. **Desviación de diseño:** `CANDIDATA_TESTNET` es una **etiqueta**, no un estado, y se añadió `SIMULADO_APROBADO` (§15). ¿Cumple el espíritu del §4? |
| 5 | Todas las familias; nada retirado vuelve al runtime | 🟡 | `liga.catalogo`: 21 participantes. La memoria no tiene decisiones (muestra vacía). Liquidaciones y cartera de funding: offline. ¿Falta alguna familia? |
| 6 | Registro canónico con todos los campos | 🟡 | El riesgo simulado permitido y las políticas van por familia en `preregistro.politica`, no como campo propio. Revisar «una sola versión activa por experimento» |
| 7 | Versionado inmutable; la anterior se conserva | ✅ | `Liga.registrar`. **Duda:** la huella incluye `bot.py`, así que cambiarlo reinicia las muestras (ver H7) |
| 8 | Evaluador común; esquema de propuesta; invariantes | 🟡 | `liga_metricas.PROPUESTA`. `benchmark` siempre `None`; el funding de la sombra es estimado; el lookahead en vivo se mira solo por marcas de tiempo |
| 9 | Referencias obligatorias | ❌/🟡 | **No calculado:** el campeón de la familia, ni para el cerebro la media histórica por estrategia y la regla por régimen (H5) |
| 10 | Métricas de la liga | 🟡 | El PBO «no procede» en vivo. Los errores operativos no se ven como métrica. La estabilidad por activo y por régimen se calcula, pero no entra en la puerta |
| 11 | Puertas configurables, versionadas, con hash, cerradas por defecto | ✅ | `liga_politica.py`; cada versión congela su política en el prerregistro |
| 12 | Puerta inicial de 1 h y 4 h | ✅ (tras H1) | Antes de `e972ada`, la huérfana antigua impedía pasarla (H1). **Verifica la corrección** |
| 13 | Agresiva | 🟡 | `SIMULADO_EXPERIMENTAL`; separa historia, forward y versión actual. Su «regla base» es la gemela (¿lo es?) |
| 14 | Carry: puerta por oportunidad y por ciclos | 🟡→✅ | `carry/politica.py`; sincronía real desde `f371947` (H4). Mide funding previsto frente a realizado desde `7893328`; las bases de entrada y salida y los fills parciales, solo en parte |
| 15 | Riesgo por nivel | ✅ (tras H3) | `liga_politica.TOPES_NIVEL`, `bot._limites_liga` y `lim_op`. Ahora con prueba de extremo a extremo. El máximo de 2 posiciones en APROBADO lo eligió el autor |
| 16 | Degradación: ventana, mínimo, histéresis, enfriamiento; bloqueo inmediato | 🟡→✅ | `_motivo_degradar` y `_integridad`; incidencias por ventana (H1) y fallos de ejecución reales (H2) |
| 17 | Idempotencia, lock, persistencia atómica, recuperación, reloj | ✅ | Pruebas 12, 30, 30b y 31. Revisa carreras y que el lock no quede colgado |
| 18 | Panel | 🟡 | `#/liga`. Las participantes offline aparecen con su historia. ¿Induce a error? |
| 19 | Informes y veredicto sin LLM | 🟡 | `veredicto.informe_liga`, en `/api/liga` y en la revisión mensual. **No** está en `veredicto.evaluar` ni en la vista Objetivo |
| 20 | 35 pruebas y mutaciones selectivas | ✅ | `tests/test_liga.py`, `tests/test_liga_correcciones.py`; 28 de 28 mutaciones. Revisa si alguna prueba es débil o tautológica (p. ej. la 27 mira texto fuente) |
| 21 | Migración no destructiva | ✅ | Revisa el impacto de las sombras nuevas en `aprendizaje.json` y en el ledger (H6) |
| 22 | Configuración y validación cruzada | ✅ | `liga_politica.validar`; `--validar-config` |
| 23 | Documentación | ✅/🟡 | Revisa la coherencia entre documentos y código |
| 26 | Definición de terminado | 🟡 | P13 está DONE en el Brain. H1 lo ponía en duda: ya está corregido. ¿Basta? |
| — | Proceso | ⚠️ | El §2 prohibía fusionar y tocar el bot vivo. Roberto lo autorizó después de forma expresa («Si, fusiona») y pidió los cambios posteriores |

## 5. Hallazgos de la autorrevisión

### 5.1 Corregidos a petición de Roberto: verifica que la corrección es correcta y completa

**H1 — CRÍTICO, corregido en `e972ada`: una huérfana antigua bloqueaba para siempre las promocionables.**

- **Antes:** `liga.incidencias_ledger` contaba huérfanas, errores de stop y fallos de **toda la historia**. La huérfana
  kPEPE (`op-20261023120105-55b133`, 23/10) hacía fallar siempre la condición «contabilidad» de `ruptura_4h` y de
  `ruptura_4h_regimen`.
- **Ahora:**
  - `incidencias_ledger` devuelve cada incidencia con su hora;
  - `contar_incidencias(lista, desde)` cuenta solo las posteriores a `desde`, que es el inicio de la muestra de la
    puerta (`Liga._desde`) o del nivel (`v["nivel_desde"]`) en `_integridad`;
  - una incidencia sin hora cuenta siempre (cerrado por defecto);
  - la contaminación solo cuenta si la sombra está en la muestra de esa versión (`m["_contaminadas"]`).
- **Comprobado con el ledger vivo:** la huérfana sigue en la historia, pero cuenta 0 para la versión actual.
- **Pruebas:** `H1IncidenciasPorVersion`, 5 casos, incluido «tras desbloquear, un fallo antiguo no vuelve a
  bloquear».
- **Revisa:**
  - ¿es correcto que la huérfana de una versión anterior no cuente nunca para la siguiente?
  - ¿y que la de antes de entrar en un nivel no cuente para la integridad de ese nivel?
  - ¿debería existir un bloqueo global si aparece una huérfana nueva de **cualquier** estrategia?
  - ¿hay casos de hora mal parseada (`_epoch`) que hagan contar o descontar mal?

**H2 — ALTO, corregido en `e972ada`: el control de fallos repetidos de ejecución estaba muerto.**

- **Antes:** buscaba eventos `tipo == "orden"`, que no existen en el ledger.
- **Ahora:** lee `orden_estado` con estado `rechazada`, `error` o `fallida` (`ESTADOS_FALLO_ORDEN`) y lo atribuye a la
  estrategia por `trade_id`. Bloquea con 3 o más en la ventana del nivel (`degradacion.fallos_ejecucion_max`).
- **Pruebas:** `H2FallosDeEjecucion`.
- **Revisa:**
  - ¿son esos los estados correctos? En el ledger vivo hay 1 `rechazada`.
  - ¿es razonable el umbral de 3?
  - ¿debería contar también otras señales de fallo de la ejecución simulada?

**H3 — ALTO, corregido en `e972ada`: no había prueba de extremo a extremo del riesgo por nivel.**

- **Ahora:** `H3ExtremoAExtremo` monta el bot simulado completo, sin red, con producción en SOMBRA y comprueba:
  - sin nivel, no abre;
  - con `SIMULADO_PROBATORIO`, abre con riesgo ≤ 0,25 % del valor y ≤ 2x, y marca `nivel_liga`;
  - una segunda candidata de la misma estrategia se rechaza por cupo;
  - en real, el nivel no cuenta.
- **Revisa:** el agregado de 0,5 % entre probatorias, el de 3 % de toda la liga y las posiciones abiertas antes de P13
  sin `nivel_liga`.

**H4 — MEDIO, corregido en `f371947`: la sincronía y la frescura del carry eran casi siempre verdaderas.**

- **Antes:** si `l2Book` no traía `time`, se tomaba «ahora» para las dos patas.
- **Ahora:**
  - `MotorCarry._libros` guarda la hora de lectura de cada libro (`self._ts_libros`);
  - la puerta usa la hora del libro o la de lectura, y sin ninguna rechaza;
  - «comprable» exige además que la moneda esté entre las aptas del terreno.
- **Pruebas:** `H4SincroniaCarry`.
- **Revisa:** ¿mide de verdad la sincronía? Los dos libros se leen en serie, con segundos de diferencia. ¿Los
  umbrales de 120 s y 300 s tienen sentido?

### 5.2 Abiertos: no corregidos

**H5 — MEDIO: faltan referencias del §9.** No hay campeón de familia, ni media histórica por estrategia o regla por
régimen para el cerebro. El `benchmark` por propuesta es `None` y el PBO en vivo «no procede».

**H6 — MEDIO: efectos sobre la evidencia existente.**

- `Memoria.hay_sombra_abierta(..., modulo)` permite una sombra por estrategia, así que el probador y el uplift del
  cerebro miden otra población que antes.
- Las archivadas generan eventos `senal` y `decision` en el ledger principal (crecimiento y ruido).
- ¿Contamina algún informe existente?

**H7 — MEDIO: la huella material incluye `bot.py`, `aprendizaje.py`, `riesgo.py` y `papel.py`.**

- Cualquier cambio en ellos reinicia todas las muestras direccionales.
- Hoy no ha pasado: `ruptura_4h` sigue en v1 porque `e972ada` y `f371947` no tocan esos archivos. Pero el carry pasó
  a v2.
- ¿Es la granularidad correcta frente al §7?

**H8 — BAJO: rendimiento.** La liga lee el ledger completo cada hora y `/api/liga` pesa unos 150 KB.

**H9 — OPERATIVO: el proceso de la agresiva no lo vigila el lanzador.** `iniciar_windows.ps1` la arranca una vez y no
la relanza. El proceso actual lo arrancó Claude a mano tras v5, así que el lanzador no lo cerrará al salir.

**H10 — BAJO: decisiones de diseño discutibles.**

- `SIMULADO_APROBADO` con 2 posiciones por estrategia.
- Rechazo automático con ≥ 100 cierres e IC90 < 0.
- Caducidad de 365 días.
- Las participantes offline aparecen en la clasificación.
- Selectores y archivadas no promocionables por política (¿contradice el «todas las elegibles»?).

**H11 — Brain.** Claude cerró P00, P01, P02, P04, P08, P09, P10 y P11 (DONE) y bloqueó P03, P05, P06 y P07 tras
comprobar que sus commits están en `origin/main` según `TAREAS.md`. P13 está DONE. ¿Son correctos esos cierres?

## 6. Qué contrastar en el Brain

- **R-P13** `867c568e-…`: la tarea de esta revisión.
- **P13** `e146d737-…`: DONE; progresos con commits y pruebas, incluida la anotación de H1–H3.
- **Checkpoints** 73 a 81 o posteriores de la sesión `93ee3378-…`: compáralos con el repositorio y con el estado vivo.
- **Artefactos:** «P13 — Resumen técnico de la liga de sombras» y «Encargo para el analista — revisión de P13».
- **ADR-005 y ADR-006:** deben seguir en PROPOSED.
- **P00–P12:** ¿reflejan la realidad?

## 7. Qué entregar

1. **Informe** `revision_p13/INFORME_ANALISTA.md` en la rama `revision/p13`, con:
   - un veredicto global: aceptable, aceptable con correcciones o no aceptable;
   - una matriz requisito por requisito (cumple, parcial o no), con evidencia en archivo y línea;
   - hallazgos numerados con severidad, reproducción, impacto y corrección propuesta;
   - para H1–H4: si la **corrección** es correcta y completa;
   - para H5–H11: confirmado, refutado o matizado;
   - el contraste con el Brain y los riesgos operativos del despliegue actual.
2. **Pruebas de reproducción** de cada hallazgo nuevo, en la misma rama, sin corregir producción.
3. **Brain, al terminar:**
   - `brain_record_progress` en R-P13, con rama, commit, archivos y resultados;
   - `brain_checkpoint_session` con el veredicto, los hallazgos y las decisiones pendientes de Roberto;
   - cambia el estado de R-P13 a DONE solo si entregas el informe; propón, sin forzarlo, cualquier cambio de estado de
     P13;
   - **no apruebes decisiones** ni guardes secretos.

## 8. Decisiones que siguen siendo de Roberto

- Aprobar o no ADR-005 y ADR-006.
- Si las archivadas y los selectores pueden promocionarse en la liga.
- Revisar los umbrales de las puertas antes de que haya datos; no rebajarlos después.
- Qué hacer con H5–H11 y en qué orden.
- Testnet, real, más riesgo real y promociones reales: siempre manuales.
