# Encargo para el analista: revisión independiente de P13 y de los cambios posteriores

**Preparado por:** Claude, autor del trabajo que se revisa, el 01/12/2026, a petición de Roberto.
**Proyecto:** `RobyBaltaretu/bot-ballenas`. En AI Central Brain: proyecto `bot-ballenas`.
**Qué se pide:**

- revisar el trabajo de Claude;
- evaluar las correcciones;
- buscar gaps, errores de funcionamiento y errores de código;
- contrastar contra los requisitos y contra el Brain;
- al terminar, actualizar el Brain con el resultado.

Este documento es la guía. **No te fíes de él:** lo escribió el autor del código. La sección 5 lista los fallos que el
propio autor ya encontró; tu trabajo es confirmarlos o refutarlos y, sobre todo, encontrar los que **no** están
ahí.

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
- **No corrijas código en `main`.** Si quieres demostrar un fallo con una prueba de reproducción, hazlo en una rama
  propia `revision/p13` creada desde `main`. No la fusiones.
- No apruebes ADR-005 ni ADR-006 ni ninguna decisión en el Brain: siguen **propuestas**.
- Todas las pruebas deben correr **sin red**. `tests/__init__.py` corta la red; no lo desactives.
- No borres datos ni historia: ledger, sombras, `liga_estado.json`, registros de la agresiva y del carry.

## 2. Qué se revisa

Todo está fusionado en `main` y desplegado en el bot vivo. El rango es `ed44974..7720302`.

| Commit | Qué es | Petición |
|---|---|---|
| `7f9abef` | Taller: la vista Salud devolvía 500 tras un reinicio (p95 = None) | Arreglo encontrado al verificar el despliegue anterior |
| `88cebe3` | P13-1: niveles simulados en `estados_estrategia`; `TRANSICIONES_AUTOMATICAS`; doble barrera contra testnet y real | P13 |
| `104b5e1` | P13-2: `liga.py`, `liga_metricas.py`, `liga_politica.py`, `carry/politica.py`; config y validación | P13 |
| `5113e67` | P13-3: integración en el bot (sombras de archivadas, sello por propuesta, una sombra por estrategia, costes en R, riesgo por nivel) | P13 |
| `4f5b1a9` | P13-4: `tests/test_liga.py` | P13 |
| `7223dfa` | P13-5: vista «Liga de estrategias» (`#/liga`, `/api/liga`) y `veredicto.informe_liga` | P13 |
| `7f6032b` | P13-6: mutaciones (24 de 24) | P13 |
| `7893328` | P13-7: documentación; funding previsto del carry; liquidaciones offline | P13 |
| `525575d` | El panel mostraba «Política null» (config sin valores por defecto) | Encontrado tras desplegar |
| `ddc6537` | Agresiva visible en Inicio, «Más» y Evidencia; fuera el enlace a `/clasico` | «No veo en el panel la cuenta agresiva» |
| `d1778a3` | En el móvil, el botón «Salud» abre «Más» (Salud y Experimentos) | «Experimentos no se ve en el móvil» |
| `7720302` | Agresiva v5: `retroceso_15m` apagada y archivada «por no pasar el filtro» | «Apaga retroceso a la media» |

Documentos de referencia: `registro_desarrollo/RESUMEN_P13.md`, `registro_desarrollo/TAREAS.md` (P13-T01..T16),
`ESTADO_ACTUAL.md`, `CRITERIOS_DE_PROMOCION.md`, `EXPERIMENTOS.md`, `CONFIGURACION_EFECTIVA.md`, `CLAUDE.md` (secciones
P13 y «Cuenta agresiva: reglas v5») y `PANEL_REDISENO.md` (sección «Liga de estrategias»).

**Requisitos:** `revision_p13/REQUISITOS_P13.md` contiene el encargo P13 completo (§1–§27) y las peticiones
posteriores de Roberto, tal como llegaron. Es la fuente contra la que contrastar.

## 3. Cómo reproducir

Trabaja en un clon o worktree limpio de `main`; no en la carpeta viva.

```
python -m unittest discover -s tests -t .          # esperado: Ran 1255 tests ... OK
python tests/mutaciones.py                         # esperado: 24 de 24 detectadas
python bot.py --validar-config                     # muestra la configuración efectiva de la liga
python liga.py                                     # reconstrucción offline (sin escribir nada)
python manual.py                                   # regenera CONFIGURACION_EFECTIVA.md (debe salir idéntico)
```

Para mirar datos reales sin tocar nada, copia a una carpeta temporal estos archivos de la carpeta viva:

- `liga_estado.json`, `registro/liga_eventos.jsonl`, `aprendizaje.json` y `registro/ledger.jsonl`;
- `registro/agresiva.jsonl`, `agresiva_estado.json`, `agresiva_historia.json`;
- `papel_carry.json`, `carry_estado.json`.

Luego usa `liga.informe_offline(carpeta, cfg, ahora=..., fuentes=liga.fuentes_desde_disco(carpeta))`.

Estado vivo observado por el autor (01/12/2026, 11:3x UTC):

- bot en marcha desde las 10:20 UTC, simulado, 5 posiciones;
- liga: 22 eventos, todos `nueva_version`, entre ellos `agresiva:v2` tras v5; ninguna promoción;
- agresiva: reglas `ruptura_15m`, `retroceso_15m` archivada, 0 abiertas, 241,98 USD.

## 4. Autoevaluación contra los requisitos (a verificar, no a creer)

Leyenda: ✅ cumple · 🟡 parcial · ❌ no cumple. Las referencias son a `main` en `7720302`.

| § | Requisito | Autoevaluación | Evidencia o duda |
|---|---|---|---|
| 3 | Preparación: Brain, rama nueva, batería base | ✅ | Base 1202 OK sobre `7f9abef`; rama `desarrollo/liga-sombras`. **Desviación:** el HEAD real era `7f9abef`, no `ed44974` |
| 4 | Flujo de estados; nada automático a testnet ni a real | 🟡 | `estados_estrategia.TRANSICIONES_AUTOMATICAS` y `transicion_automatica`. **Desviación de diseño:** `CANDIDATA_TESTNET` es una **etiqueta** (`v["etiqueta"]`), no un estado, y añadí `SIMULADO_APROBADO` (§15). ¿Cumple el espíritu del §4? |
| 5 | Todas las familias registradas; nada retirado vuelve al runtime | 🟡 | `liga.catalogo` (`liga.py:90`), 21-22 participantes. Memoria y exploración amplia: solo historia (memoria sin decisiones, muestra vacía). Liquidaciones y cartera de funding: offline. **¿Falta alguna familia?** |
| 6 | Registro canónico con todos los campos | 🟡 | Hay ID, versión, hashes, estado, tipo de evaluación, caducidad, prerregistro, referencia, motivo y n_variantes. **Riesgo simulado permitido** y **políticas de promoción/degradación** van por familia en `preregistro.politica`, no como campo propio. Revisar «una sola versión activa por experimento» |
| 7 | Versionado inmutable; la anterior se conserva | ✅ | `Liga.registrar` (`liga.py:381`). Huella material: `CODIGO_DIRECCIONAL` + `config_material` + definición. **Duda:** incluye `bot.py`, así que todo despliegue reinicia las muestras (hoy ya varias veces) |
| 8 | Evaluador común; esquema de propuesta; invariantes | 🟡 | `liga_metricas.PROPUESTA` y `desde_sombra`. `benchmark` es siempre `None`. El funding de la sombra es **estimado** con la tasa de la señal. El lookahead en vivo se mira solo por marcas de tiempo |
| 9 | Referencias obligatorias | ❌/🟡 | Direccional: «no operar» (uplift = R medio) y derivada frente a la base sin filtro. **No calculado:** el campeón de la familia, ni para el cerebro la media histórica por estrategia y la regla por régimen (solo aceptar o rechazar todo). Agresiva frente a su gemela |
| 10 | Métricas de la liga | 🟡 | `liga_metricas.metricas`. PBO = «no procede» en vivo. «Errores operativos» no es una métrica visible (se usan dentro de `_integridad`). La estabilidad por activo y por régimen se calcula, pero no entra en la puerta |
| 11 | Puertas configurables, versionadas, con hash, cerradas por defecto | ✅ | `liga_politica.py`; cada versión congela la política de su familia en su prerregistro; eventos con política, métricas y condiciones |
| 12 | Puerta inicial de 1 h y 4 h | 🟡 | Todos los umbrales están en la configuración. **Fallo crítico encontrado:** ver la sección 5, H1 |
| 13 | Agresiva | 🟡 | `SIMULADO_EXPERIMENTAL`; separa historia, forward por versión y versión actual; etiqueta confirmatoria. Su «regla base» es la **gemela** (¿lo es?). La caída sale de la curva compartida desde el inicio de la versión |
| 14 | Carry: puerta por oportunidad y por ciclos | 🟡 | `carry/politica.py`, `Liga._evaluar_carry`. **Sincronía y frescura débiles:** ver H4 |
| 15 | Riesgo por nivel | 🟡 | `liga_politica.TOPES_NIVEL`, `bot._limites_liga` y `lim_op`. El máximo de 2 posiciones en APROBADO lo eligió el autor. **Sin prueba de extremo a extremo** (H3) |
| 16 | Degradación (ventana, mínimo, histéresis, enfriamiento; bloqueo inmediato) | 🟡 | `_motivo_degradar` y `_integridad`. **H1 y H2** afectan a esto |
| 17 | Idempotencia, lock, persistencia atómica, recuperación, reloj | ✅ | Pruebas 12, 30, 30b y 31. Revisa las carreras y que el lock no quede colgado |
| 18 | Panel | 🟡 | `#/liga`. Las participantes offline aparecen con su historia y pueden quedar arriba en la clasificación. ¿Induce a error? |
| 19 | Informes y veredicto sin LLM | 🟡 | `veredicto.informe_liga`, en `/api/liga` y en la revisión mensual. **No** está integrado en `veredicto.evaluar` ni en la vista Objetivo |
| 20 | 35 pruebas | 🟡 | `tests/test_liga.py` y otras. Revisa si alguna prueba es débil o tautológica (p. ej. la 27 mira texto fuente) |
| 20 | Mutaciones selectivas | ✅ | `tests/mutaciones.py`: 24 de 24 |
| 21 | Migración no destructiva | ✅ | Prueba de migración. Revisa el impacto de las sombras nuevas sobre `aprendizaje.json` y el ledger |
| 22 | Configuración y validación cruzada | ✅ | `liga_politica.validar`; `--validar-config`. Defaults solo en `DEFECTOS` |
| 23 | Documentación | ✅/🟡 | Revisa la coherencia entre documentos y el código (cifras y umbrales) |
| 26 | Definición de terminado | 🟡 | P13 está DONE en el Brain, pero H1 impide que lo promocionable promocione: **¿debería volver a IN_PROGRESS?** |
| — | Proceso | ⚠️ | El §2 prohibía fusionar y tocar el bot vivo. Después Roberto dijo expresamente «Si, fusiona»: se fusionó en `main`, se desplegó y se hicieron 4 cambios más pedidos por él |

## 5. Hallazgos de la autorrevisión del autor (sin corregir, para que los valides)

**H1 — CRÍTICO: una huérfana antigua bloquea para siempre las dos únicas estrategias promocionables.**

- `liga.incidencias_ledger` (`liga.py:242`) cuenta huérfanas, errores de stop y fallos de ejecución de **toda la
  historia** del ledger, sin filtrar por versión ni por fecha.
- `Liga._extra` (`liga.py:580-584`) convierte una huérfana en `discrepancia_contable`, y la condición obligatoria
  «contabilidad» falla.
- En vivo, `ruptura_4h` tiene 1 huérfana (kPEPE `op-20261023120105-55b133`, 23/10/2026, de una versión muy anterior).
  Por tanto `ruptura_4h` y `ruptura_4h_regimen`, que comparten `clave_operativa`, **no pueden pasar nunca la puerta**.
- `_integridad` usa la misma cuenta global para bloquear niveles: un fallo antiguo bloquearía de nuevo tras cada
  desbloqueo.
- Arreglo esperado: limitar las incidencias a la ventana de la versión o del nivel (desde `nivel_desde`), con prueba.

**H2 — ALTO: el control de «fallos repetidos de ejecución simulada» está muerto.**

`incidencias_ledger` busca eventos `tipo == "orden"`. El ledger escribe `orden_estado` (estados: abierta,
cancelacion_solicitada, cancelada, completada, rechazada), así que nunca cuenta nada. Además falta decidir qué cuenta
como «fallo».

**H3 — ALTO: no hay prueba de extremo a extremo del riesgo por nivel.**

- `tests/comunes.config()` pone `estados_estrategia.por_defecto = SIMULADO_VALIDACION` y desactiva la liga.
- Solo `_limites_liga` y `limites_nivel` tienen prueba unitaria.
- Nada demuestra que, con una estrategia en `SIMULADO_PROBATORIO`, `Bot.procesar_candidatas`:
  - dimensione al 0,25 % y a 2x;
  - marque `nivel_liga` en la operación;
  - respete el cupo de una posición y el 0,5 % agregado.

**H4 — MEDIO: la sincronía y la frescura del carry son casi siempre verdaderas.**

`carry/motor._puerta_oportunidad` (`carry/motor.py:327-329`): si `l2Book` no trae `time`, toma «ahora» para las dos
patas, así que desfase = 0 y edad = 0. «Contado comprable» se infiere de que haya `ventas` en el libro, no de
`spot_hl.json`.

**H5 — MEDIO: faltan referencias del §9** (campeón de la familia; media histórica y regla por régimen para el cerebro).
El `benchmark` por propuesta es `None` y el PBO «no procede».

**H6 — MEDIO: efectos colaterales sobre la evidencia existente.**

- `Memoria.hay_sombra_abierta(..., modulo)` (`aprendizaje.py:188`) ahora permite una sombra por estrategia: hay más
  sombras en `aprendizaje.json`, y el probador y el uplift del cerebro miden otra población que antes.
- Las archivadas ahora generan eventos `senal` y `decision` en el ledger principal (crecimiento y ruido).
- ¿Contamina alguna métrica o informe existente (veredicto, referencias, probador)?

**H7 — MEDIO: la huella material incluye `bot.py`, `aprendizaje.py`, `riesgo.py` y `papel.py`.** Cada cambio de código
reinicia todas las muestras, así que con el ritmo de desarrollo actual ninguna versión llegará a 45 días. ¿Es la
granularidad correcta frente a §7 («código material»)?

**H8 — BAJO: rendimiento.** La liga lee el ledger completo cada hora (`bot._evaluar_liga`); `/api/liga` pesa unos
150 KB.

**H9 — OPERATIVO: el proceso de la agresiva no lo vigila el lanzador.**

- `iniciar_windows.ps1` la arranca una vez y no la relanza.
- El proceso actual (PID 23760) lo arrancó Claude a mano tras v5, así que el lanzador no lo cerrará al salir.

**H10 — BAJO: decisiones de diseño discutibles.**

- `SIMULADO_APROBADO` con 2 posiciones por estrategia.
- Rechazo automático con ≥ 100 cierres e IC90 < 0.
- Caducidad de 365 días.
- Las participantes offline aparecen en la clasificación.
- Selectores y archivadas no promocionables por política (¿contradice el «todas las elegibles» del §2.2?).

**H11 — Brain.** Claude cerró P00, P01, P02, P04, P08, P09, P10 y P11 (DONE) y bloqueó P03, P05, P06 y P07 tras
comprobar que sus commits están en `origin/main` según `registro_desarrollo/TAREAS.md`. P13 está DONE en la versión 7.
Verifica que esos cierres son correctos y que **H1 no invalida el DONE de P13**.

## 6. Qué contrastar en el Brain

- Tarea P13 `e146d737-0c2c-4aed-87c5-11ec0055431a`: estado DONE, versión 7. Revisa sus progresos con commits y
  pruebas.
- Checkpoints 73, 75, 77 y 79 de la sesión `93ee3378-…`: compara lo que dicen con el repositorio y con el estado vivo.
- Artefacto «P13 — Resumen técnico de la liga de sombras», que enlaza a `RESUMEN_P13.md`.
- ADR-005 y ADR-006 deben seguir en PROPOSED.
- Tareas P00–P12: ¿los estados reflejan la realidad?

## 7. Qué entregar

1. **Informe** en `revision_p13/INFORME_ANALISTA.md`, en la rama `revision/p13`:
   - veredicto global (aceptable / aceptable con correcciones / no aceptable);
   - matriz requisito por requisito: cumple / parcial / no, con evidencia en archivo y línea;
   - hallazgos numerados con severidad (crítico, alto, medio, bajo), reproducción (prueba o comando), impacto y
     corrección propuesta;
   - para cada hallazgo H1–H11 de este documento: confirmado / refutado / matizado;
   - contraste con el Brain: discrepancias y estados que deberían cambiar;
   - riesgos operativos del despliegue actual en el bot vivo (agresiva, liga, panel).
2. **Pruebas de reproducción** de cada hallazgo confirmado, en la misma rama, sin corregir el código de producción.
3. **Brain, al terminar:**
   - `brain_record_progress` en la tarea P13 (o en una tarea de revisión nueva), con rama, commit, archivos y
     resultados;
   - `brain_checkpoint_session` con el veredicto, los hallazgos y las decisiones pendientes de Roberto;
   - si P13 no cumple su definición de terminado, proponlo (no lo cambies sin dejar el motivo);
   - **no apruebes decisiones**;
   - no guardes secretos.

## 8. Decisiones que siguen siendo de Roberto

- Aprobar o no ADR-005 y ADR-006.
- Si las archivadas y los selectores pueden promocionarse en la liga.
- Revisar los umbrales de las puertas antes de que haya datos; no rebajarlos después.
- Si se corrigen H1 a H4 ahora y en qué orden.
- Testnet, real, más riesgo real y promociones reales: siempre manuales.
