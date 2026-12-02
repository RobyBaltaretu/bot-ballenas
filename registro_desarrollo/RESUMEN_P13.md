# P13 — Liga de estrategias en sombra con autopromoción solo a simulado

**Rama:** `desarrollo/liga-sombras` (sale de `desarrollo/plan-auditoria` en `7f9abef`; ese commit añade a `ed44974`
el arreglo de la vista Salud). **No fusionada** y sin desplegar en el bot vivo. Decisión de Roberto del 01/12/2026;
ADR-005 y ADR-006 siguen **propuestas** en el Brain: no se aprueban aquí.

## En sencillo

- **Sombra:** la estrategia propone, el bot sigue la operación «en papel» con precios reales y los mismos costes,
  sin tocar dinero, posiciones ni margen. El resultado es hipotético.
- **Promocionar:** si una versión supera su puerta, la liga la pasa sola a `SIMULADO_PROBATORIO`, donde opera en la
  cuenta simulada con 0,25 % por operación. Con muestras nuevas puede subir a `SIMULADO_CONFIRMATORIO` (0,5 %) y
  `SIMULADO_APROBADO` (1 %). Siempre 2x como máximo y siempre dinero ficticio.
- **Lo que no es:** no es testnet, ni real, ni una recomendación. Ninguna ruta automática llega a testnet, a real, a
  más riesgo real ni a una wallet.
- **Por qué ganar en papel no basta:** con pocas operaciones, con unas pocas muy buenas o con los costes mal medidos
  salen falsas victorias. Por eso se exigen muestra, días, intervalo de confianza, costes completos, estabilidad y que
  no dependa de cinco operaciones.
- **Cómo se degrada:** con dos evaluaciones malas separadas (histéresis), baja un nivel. Con caída excesiva o costes
  que se comen el beneficio bruto, baja en el acto. Ante un fallo de contabilidad, stop, posición huérfana, sombra
  contaminada, lookahead o datos, se **bloquea** en el acto. Cambiar código o parámetros crea una versión nueva con
  muestra cero. La anterior se cierra, pero no se borra.
- **Agresiva:** se mantiene en su propia cuenta simulada (`SIMULADO_EXPERIMENTAL`). Su historia negativa sigue a la
  vista y nunca tiene camino a real.
- **Carry:** se juzga por ciclos cerrados, y cada oportunidad pasa su propia puerta antes de abrir las dos patas.

## Commits

| Commit | Bloque |
|---|---|
| `7f9abef` | (antes de P13) Taller: la vista Salud no revienta sin p95 tras un reinicio |
| `88cebe3` | P13-1 niveles simulados en `estados_estrategia` y doble barrera contra testnet/real |
| `104b5e1` | P13-2 registro canónico, evaluador común, puertas versionadas y motor de la liga |
| `5113e67` | P13-3 integración en el bot: sombras comparables y riesgo por nivel |
| `4f5b1a9` | P13-4 pruebas (las 35 del encargo) |
| `7223dfa` | P13-5 vista «Liga de estrategias» e informe determinista |
| `7f6032b` | P13-6 mutaciones (24 de 24 detectadas) |
| (último) | P13-7 documentación, funding previsto del carry, liquidaciones como participante offline |

Archivos nuevos: `liga.py`, `liga_metricas.py`, `liga_politica.py`, `carry/politica.py`,
`panel_web/assets/js/vistas/liga.js` y `tests/test_liga.py`.

Archivos modificados: `estados_estrategia.py`, `configuracion.py`, `promocion.py`, `bot.py`, `gestor.py`,
`aprendizaje.py`, `estrategia.py` (solo contadores), `carry/motor.py`, `panel.py`, `panel_web/index.html`,
`panel_web/assets/js/app.js`, `veredicto.py`, `revisiones.py`, `manual.py`, `tests/comunes.py`,
`tests/test_estados_estrategia.py`, `tests/mutaciones.py` y los documentos.

## Participantes registradas (21) y estado inicial

Todas nacen con **muestra cero**: nada aparece promovido por su historia.

| Participante | Familia | Evaluación | Estado inicial | ¿Promocionable? |
|---|---|---|---|---|
| `ruptura_4h` | direccional | en vivo | SOMBRA | sí |
| `ruptura_4h_regimen` (derivada, prerregistrada) | direccional | en vivo | SOMBRA | sí |
| `fuerza_4h`, `momentum_4h`, `retroceso_4h`, `reversion_4h`, `funding_4h` | direccional | en vivo | SOMBRA | no: archivadas (P05-T01) |
| `ruptura_1h`, `retroceso_1h`, `reversion_1h`, `funding_1h`, `fuerza_1h` | direccional | en vivo | SOMBRA | no: archivadas |
| `ballenas_1h` | direccional | en vivo | SOMBRA | no: solo observación (P01-T03) |
| `liquidaciones_1h` | direccional | offline (retirada) | SOMBRA | no |
| `cartera_funding` | direccional | offline (archivada) | SOMBRA | no |
| `cerebro_4h`, `cerebro_1h` | selector | en vivo | SOMBRA | no: volvería a decidir (ADR-001) |
| `memoria`, `exploracion_amplia` | selector | offline (retiradas) | SOMBRA | no |
| `agresiva` | agresiva | cuenta simulada independiente | SIMULADO_EXPERIMENTAL | solo la etiqueta confirmatoria |
| `carry_cubierto` | carry | por oportunidad | SIMULADO_EXPERIMENTAL | solo la etiqueta confirmatoria |

`ballenas_aperturas_1h` y cualquier otra clave que aparezca en las sombras se registran solas al verse.

## Reglas exactas

**Puerta inicial (1 h y 4 h; `liga_politica.DEFECTO`, política `liga-puertas` v1, hash `9679249228127fd2`).**
Son obligatorias todas estas condiciones:

- ≥ 60 cierres, ≥ 45 días naturales y n efectivo ≥ 30;
- R neto medio ≥ +0,10 y extremo inferior del IC90 > 0;
- uplift > 0 frente a la referencia. En la probatoria basta con que el IC no sea claramente negativo; en la
  confirmatoria y la aprobada, el IC entero debe quedar por encima de 0;
- ≥ 2 de 3 subperiodos positivos;
- las 5 mejores ≤ 50 % del beneficio;
- caída < 20 R;
- costes completos y ≥ 90 % de propuestas con datos frescos;
- sin lookahead y sin discrepancias contables;
- DSR ≥ 0,95 si se probaron varias variantes (número real del laboratorio);
- PBO ≤ 0,5 cuando procede;
- prerregistro con la política congelada, versión congelada y familia promocionable.

**Muestra.** Cada nivel exige muestra **nueva** desde que se entró en él.

**Enfriamiento.** Durante 7 días tras cualquier transición no hay cambios estadísticos.

**Caducidad.** 365 días.

**Rechazo automático.** ≥ 100 cierres con el IC90 entero por debajo de 0.

**Degradación.**

- En la ventana de las últimas 30 operaciones (mínimo 20), baja si el R medio queda por debajo de 0, si pierde el
  uplift o si la concentración supera el 70 %. Hacen falta 2 confirmaciones separadas ≥ 20 h.
- Bajada inmediata («GRAVE») si la caída llega a 20 R o si los costes son ≥ 100 % del beneficio bruto.
- Pasa a `BLOQUEADA` en el acto por:
  - discrepancia del PnL de 24 h;
  - una sombra con fills en la cuenta principal;
  - lookahead;
  - error de stop o posición huérfana;
  - ≥ 3 fallos de ejecución simulada;
  - falta de prerregistro.
- Sale de `BLOQUEADA` hacia SOMBRA (con muestra nueva) cuando la causa se resuelve y pasa el enfriamiento.

**Riesgo por nivel.** Son topes de código: la configuración puede bajarlos, nunca subirlos.

| Nivel | Por operación | Posiciones por estrategia | Agregado | Apalancamiento |
|---|---|---|---|---|
| PROBATORIO | 0,25 % | 1 | 0,5 % | 2x |
| CONFIRMATORIO | 0,5 % | 2 | 1,5 % | 2x |
| APROBADO | 1 % | 2 | 3 % (también el total de la liga) | 2x |

**Agresiva (etiqueta confirmatoria).**

- ≥ 200 cierres forward de la versión de reglas actual y ≥ 60 días;
- R neto > 0 con el IC90 por encima de 0;
- uplift no claramente negativo frente a su gemela;
- ≥ 66 % de meses positivos;
- caída de la cuenta < 50 % (desde la versión actual);
- costes ≤ 60 % del bruto;
- top 5 ≤ 50 %.

Se ven por separado tres muestras: la historia (723 operaciones, −192,52 $), el forward de cada versión y la versión
actual, que es la única que cuenta.

**Carry.**

- Por ciclos: ≥ 30 cierres con la huella actual, 20 días distintos y 30 de observación.
- Neto > 0 y positivo también en el escenario adverso.
- Sin desequilibrios.
- Funding realizado ≥ 50 % del previsto. Desde este commit, cada cierre guarda su funding previsto.
- Puerta de cada oportunidad: dos patas y contado comprable, datos sincronizados (≤ 120 s) y frescos (≤ 300 s),
  bid/ask válidos, profundidad ≥ 3 × el tamaño, funding válido y positivo, base calculada y dentro de su máximo,
  4 costes con deslizamiento, neto adverso > 0 con margen, exposición desnuda ≤ 1 $ y capital suficiente.

## Pruebas

- Línea base antes de modificar: `Ran 1202 tests in 120.271s OK`.
- Final: `Ran 1248 tests in 125.112s OK`.
- Después: 1269 con H1–H4 (01/12) y **1311 con P13-F** (02/12/2026; mutaciones 30 de 30). Ver la sección P13-F de
  `CLAUDE.md` y `revision_p13/INFORME_ANALISTA.md`.
- Mutaciones (`python tests/mutaciones.py`): **24 de 24 detectadas**. Las 10 nuevas cubren:
  - la barrera de testnet/real;
  - el nivel de la liga aplicado en real;
  - las puertas;
  - la concentración;
  - los costes;
  - la antigüedad de datos;
  - la separación sombra/ledger;
  - la versión nueva;
  - la agresiva en la cuenta principal;
  - la memoria abriendo posiciones.

## Migración

No destructiva. No reescribe `aprendizaje.json`, el ledger, los datos de la agresiva ni los del carry. Los registros
antiguos sin versión cuentan como historia («desconocida») y nunca entran en la muestra de una versión. La primera
ejecución es cerrada: todas empiezan con muestra cero, y la puerta exige ≥ 45 días. `liga_estado.json` y
`registro/liga_eventos.jsonl` los crea el bot al arrancar.

## Limitaciones

- **Hoy ninguna estrategia está cerca de la puerta.** Con el ritmo actual (pocas señales de 4 h a favor del régimen),
  llegar a 60 cierres de `ruptura_4h` puede llevar muchos meses. Implementar la puerta no significa que alguna la vaya
  a superar.
- Solo `ruptura_4h` y su derivada por régimen pueden promocionarse. Las demás están archivadas, solo observan o son
  selectores: reabrirlas es decisión de Roberto.
- El código material de la versión incluye `bot.py`: cualquier cambio de código vuelve a poner las muestras a cero.
- El funding de una sombra se **estima** con la tasa en contra de la señal (media de 8 h) por las horas abiertas. El
  funding a favor no se suma.
- El exceso frente al mercado por propuesta se calcula solo en el laboratorio, no en vivo. El PBO en vivo «no
  procede» porque no hay serie de variantes.
- El lookahead en vivo se comprueba por marcas de tiempo (información ≤ señal ≤ entrada). La prueba completa sigue en
  `tests/test_lookahead.py`.
- La vista del panel se comprobó con datos copiados y modo offline (127.0.0.1:8091). No se ha ejecutado en el bot
  vivo.

## Decisiones que siguen siendo de Roberto

1. Aprobar o no ADR-005 y ADR-006 en el Brain.
2. Si las estrategias archivadas pueden promocionarse en la liga (hoy no: P05-T01) y si un selector (cerebro) puede
   llegar a filtrar (hoy no: ADR-001).
3. Revisar los umbrales antes de que haya datos. No se rebajarán después de observar.
4. Fusionar y desplegar: `/aplicarconfig` para el bot y reinicio aparte del panel.
5. Testnet, real, más riesgo real y promociones reales: siempre manuales.
