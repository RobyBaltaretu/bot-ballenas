# Estado actual

Lo que es verdad hoy en esta versión del bot (rama `desarrollo/liga-sombras`, sobre `desarrollo/plan-auditoria`). Es breve a propósito. La historia y
el detalle técnico están en `LEEME.md`, en `CLAUDE.md` y en `registro_desarrollo/`. Si algo de esos documentos
contradice este manual, **manda este**.

## En una frase

El bot está en **modo investigación**: mide todo en **sombra** y no arriesga nada. Ninguna estrategia ha demostrado
ventaja, y el dinero real está bloqueado por diseño.

## Qué opera y qué no

- **Todas las estrategias están en `SOMBRA`** por defecto (ADR-001): generan señales, se registran y se siguen «en
  papel», pero la cuenta simulada no abre nada. Solo dos caminos llevan una a operar en simulado: ponerla a mano en
  `SIMULADO_VALIDACION` (`estados_estrategia` en `config.json`) o que la **liga** la promocione (ver abajo).
- **Archivadas** (`RECHAZADO`, sin vuelta por configuración): retroceso, reversión, funding, fuerza y momentum de 4 h,
  y todas las de 1 h. Nunca operan; desde P13 se siguen en sombra para que generen evidencia comparable, pero la
  liga no puede promocionarlas (reabrirlas es decisión de Roberto).
- **El cerebro, la memoria y la exploración amplia solo miden**: su opinión queda registrada, pero no abre, ni veta,
  ni cambia tamaños.
- **Las ballenas y Binance/Bybit solo observan.**
- **Retirados del funcionamiento:** la cartera direccional de funding, el analista de IA, macro, CoinGlass y las
  liquidaciones inferidas.
- **La investigación nocturna está congelada** (ADR-002). El laboratorio de los domingos sigue.
- **La cuenta agresiva sigue** como experimento SIMULADO independiente (ADR-003 «mantenerla»; ADR-005 propuesta,
  decisión de Roberto del 01/12/2026): su propia cuenta, capital, registro y riesgo; no suma al PnL principal.

## Liga de estrategias (P13)

- **Qué es una sombra:** la estrategia propone, el bot sigue la operación «en papel» con precios reales y los mismos
  costes, pero no toca dinero, posiciones ni margen. Es un resultado **hipotético**.
- **Qué es promocionar:** si una versión supera su puerta (≥ 60 operaciones, ≥ 45 días, R neto ≥ +0,10 con el IC90
  por encima de 0, costes completos, datos frescos, sin concentración ni lookahead…), pasa a
  `SIMULADO_PROBATORIO` y opera en la cuenta **simulada** con 0,25 % por operación. Con una muestra **nueva**,
  `SIMULADO_CONFIRMATORIO` (0,5 %) y `SIMULADO_APROBADO` (1 %), siempre con 2x como máximo y dinero ficticio.
- **Qué no es:** no es testnet, ni real, ni una recomendación. La liga **nunca** promociona a testnet ni a real.
- **Por qué ganar en papel no basta:** pocas operaciones, unas pocas muy buenas o costes mal medidos dan falsas
  victorias. Por eso se exigen muestra, días, intervalo, costes y estabilidad, no solo PnL.
- **Cómo baja:** con dos evaluaciones malas separadas (histéresis) vuelve un nivel atrás; ante un fallo contable,
  de stop, de datos o un lookahead se **bloquea** al momento. Cambiar código o parámetros crea una versión nueva que
  empieza en sombra con muestra cero (la anterior se conserva).
- **Agresiva:** participa aparte como `SIMULADO_EXPERIMENTAL`. Su historia (723 operaciones, −192,52 $) sigue visible;
  «confirmatorio» para ella es solo una etiqueta.
- **Carry:** se juzga por ciclos cerrados y cada oportunidad pasa su propia puerta (dos patas, libros, neto adverso).
- Panel → Evidencia → **Liga de estrategias**. Detalle en `CRITERIOS_DE_PROMOCION.md`.

## Experimentos vivos

- `ruptura_4h_regimen`: hipótesis prerregistrada. Se juzga con 30 operaciones y 20 días. Con esa muestra solo puede
  detectar una ventaja ≥ 0,73 R.
- **Carry cubierto:** su cuenta ficticia propia. Para entrar exige además un beneficio neto positivo en el escenario
  adverso (≈ 124 %/año de funding). Con 200–230 USD no compensa ni al 200 %/año.

## Seguridad

- **El modo real no arranca:** está bloqueado por `cerrojo_real.INVESTIGACION` antes de leer ninguna clave, y además
  exigiría una confirmación local atada a la huella del código.
- **Parada experimental:** si se pasa un límite, todo vuelve a sombra hasta que lo revises
  (`/revisarparada CONFIRMAR-REVISION`).
- **La cuenta simulada usa los límites del piloto:** 1 %, 3 %, 2x y 3 posiciones.
- **El panel por el túnel sin contraseña es de solo lectura** (ADR-004).

## Dónde mirar

- Configuración que se aplica de verdad: `CONFIGURACION_EFECTIVA.md` (generado; no se edita a mano).
- Experimentos y su criterio: `EXPERIMENTOS.md`.
- Qué hacer ante cada fallo: `OPERACION_Y_RECUPERACION.md`.
- Qué haría falta para el dinero real: `CRITERIOS_DE_PROMOCION.md`.
- Tareas del plan, con commit y evidencia: `registro_desarrollo/TAREAS.md` y `NOTAS_TAREAS.md`.
