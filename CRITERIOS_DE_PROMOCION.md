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

## Límites del piloto (cuando llegue)

Los fija `piloto_real` y nunca superan los techos del código (`riesgo.TECHOS_REAL`): 1 % por operación, 3 % de riesgo
abierto, 2x y 3 posiciones. Ningún resultado del laboratorio sube límites ni activa nada por sí solo.
