# Criterios de promoción

Qué tendría que pasar para que una estrategia llegue a operar dinero real. Hoy no hay ninguna en camino: el riesgo
real autorizado es **cero**.

## El camino (sin atajos)

`INVESTIGACION` → `SOMBRA` → `SIMULADO_VALIDACION` → `CANDIDATO_TESTNET` → `PILOTO_REAL`

- Cada paso es una transición cerrada (`estados_estrategia.TRANSICIONES`): no se puede saltar ninguno.
- Testnet y real exigen **aprobación humana expresa** de Roberto.
- `CANDIDATO_TESTNET` y `PILOTO_REAL` **no se pueden escribir en `config.json`** ni cambiar desde el panel.
- `RECHAZADO` vuelve como mucho a `INVESTIGACION`, y solo con una hipótesis materialmente nueva.

## Qué hace falta en cada paso

1. **A `SIMULADO_VALIDACION`:** el laboratorio da «supera» con:
   - el ajuste por comparaciones múltiples (número de variantes y Deflated Sharpe);
   - meseta de parámetros vecinos;
   - holdout de un solo uso con manifiesto;
   - exceso sobre el mercado;
   - superar las tres referencias.

   Además, decisión de Roberto.
2. **A `CANDIDATO_TESTNET`:**
   - el experimento prerregistrado se cumple con su muestra fija;
   - la simulación de la ejecución está calibrada contra precios públicos (P03-T03);
   - la contabilidad cuadra y la campaña de recuperación está superada.

   Además, aprobación de Roberto.
3. **A `PILOTO_REAL`:**
   - campaña en testnet de diez escenarios;
   - `promocion.py` con sus requisitos (`REQUISITOS_APTA`);
   - Roberto levanta a mano el cerrojo de investigación (`cerrojo_real.py`);
   - confirmación local atada a la huella (`python cerrojo_real.py --confirmar-piloto`).

## Liga de sombras: autopromoción SOLO a simulado (P13)

Decisión de Roberto del 01/12/2026 (ADR-006, propuesta). La liga mide todas las estrategias con el mismo evaluador
(mismos costes, mismas reglas de datos, mismo R) y puede mover **sola** una versión por
`estados_estrategia.TRANSICIONES_AUTOMATICAS`:

`SOMBRA` → `SIMULADO_PROBATORIO` (0,25 %) → `SIMULADO_CONFIRMATORIO` (0,5 %) → `SIMULADO_APROBADO` (1 %)

- **Nunca** a `CANDIDATO_TESTNET` ni a `PILOTO_REAL`: lo impide `transicion_automatica` aunque alguien añada ese
  destino a la tabla. «CANDIDATA_TESTNET» es solo una etiqueta informativa.
- **Puerta inicial (1 h y 4 h):** ≥ 60 cierres, ≥ 45 días, n efectivo ≥ 30, R neto ≥ +0,10, IC90 inferior > 0,
  uplift > 0 frente al **mercado** (probatoria: IC no claramente negativo; después, IC entero > 0), ≥ 2 de 3
  subperiodos positivos, las 5 mejores ≤ 50 % del beneficio, caída < 20 R, costes completos, ≥ 90 % de datos
  frescos, sin lookahead ni discrepancias, DSR ≥ 0,95 con el número de familias del laboratorio (27; 02/12/2026) y la
  política congelada en su prerregistro.
- **Referencias (02/12/2026, decisión de Roberto):** direccionales → operar el universo entero en el mismo lado y la
  misma ventana, en R y con los mismos costes (CP-A01; precios de las velas de 1 h archivadas; sin precios, la
  propuesta no cuenta); `ruptura_4h_regimen` → todas las señales de ruptura 4 h; agresiva → su regla base sin filtros
  (ruptura_15m en los dos lados y con cualquier stop); cerebro → aceptar todo.
- **Cada nivel exige una muestra nueva** desde que entró en él, y nada estadístico cambia en 7 días tras un cambio.
- **Baja sola:** R medio de las últimas 30 < 0, uplift perdido o concentración, con 2 confirmaciones separadas
  ≥ 20 h; caída ≥ 20 R o costes que se comen el beneficio bruto, al momento. Integridad (contabilidad, stop,
  huérfana, contaminación de una sombra, lookahead, datos) → `BLOQUEADA` al momento.
- **No se promociona por ranking:** ser la mejor de estrategias negativas no vale. Una familia sin política, los
  selectores y las archivadas no se promocionan (cerrado por defecto) y el panel las muestra «sin puerta».
- **Bloqueo por lo que no tiene dueño:** una huérfana o un error de stop del ledger sin estrategia bloquea todos los
  niveles simulados. La discrepancia de la cuenta principal no bloquea la agresiva ni el carry (cuentas propias).
- **Caducidad:** 365 días; tiene que verse dos veces (20 h) y, tras 7 días, la versión vuelve a sombra con muestra
  nueva.
- **Agresiva:** su puerta (≥ 200 cierres de la versión actual, ≥ 60 días…) solo le da la etiqueta confirmatoria;
  sigue en su propia cuenta y no tiene camino a real.
- **Carry:** su propia puerta por ciclos (≥ 30 cierres, 20 días distintos, 30 de observación, neto > 0, positivo en
  el escenario adverso, sin desequilibrios). Nunca hay carry real.
- La liga no toca `modo`, `piloto_real`, `riesgo.TECHOS_REAL` ni las promociones reales (la validación lo impide).

## Límites del piloto (cuando llegue)

Los fija `piloto_real` y nunca superan los techos del código (`riesgo.TECHOS_REAL`): 1 % por operación, 3 % de riesgo
abierto, 2x y 3 posiciones. Ningún resultado del laboratorio sube límites ni activa nada por sí solo.
