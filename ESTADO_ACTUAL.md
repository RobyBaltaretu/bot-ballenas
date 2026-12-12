# Estado actual

Lo que es verdad hoy en esta versión del bot (P13, las correcciones P13-F del 02/12/2026 y las fases 0 y 1 de la
auditoría integral de diciembre, 12/12/2026). Es breve a propósito. La historia y
el detalle técnico están en `LEEME.md`, en `CLAUDE.md` y en `registro_desarrollo/`. Si algo de esos documentos
contradice este manual, **manda este**.

## En una frase

El bot mide todo en **sombra** y, desde el 02/12/2026 (decisión de Roberto), opera en **simulado** solo `ruptura_4h` y
`fuerza_4h`, con los límites del piloto real y solo en las 10 monedas del piloto. Ninguna estrategia ha demostrado
ventaja, y el dinero real está bloqueado por diseño.

> **Auditoría integral (12/12/2026), pendiente de desplegar.** La cuenta principal no abría nada desde el 03/12: la única
> estrategia de 4 h que daba señales (`ruptura_4h`) pedía stops del 13–25 % y `sl_max` era 12 %; el resto iba contra el
> régimen de BTC o era de fuera del piloto. Roberto decidió (12/12): `sl_max` 25 % para todos, `fuerza_4h` fuera del
> filtro de régimen de BTC y abrir también fuera de los 10 mercados del piloto, **marcado aparte**. Todo está en la rama
> `claude/awesome-heisenberg-0gfa2a`; entra en vigor al fusionarla y aplicar (`/aplicarconfig` para el bot, reinicio
> para el panel). Hasta entonces sigue lo de abajo. Detalle: `registro_desarrollo/CORRECCIONES_AUDITORIA.md`.

> **En vigor desde el 03/12/2026, 07:42 UTC** (arranque manual con `INICIAR.bat`): P13-F, las decisiones del 02/12 y el
> rediseño del panel. La agresiva mide desde entonces su regla base sin filtros, que incluye los cortos que no opera.

## Qué opera y qué no

- **Operan en simulado `ruptura_4h` y `fuerza_4h`** (`SIMULADO_VALIDACION` en `config.json`, decisión de Roberto del
  02/12/2026; `fuerza_4h` salió del archivo para ello). Con los límites del piloto real (`simulado.limites = "piloto"`:
  1 % por operación, 3 % abierto, 3 posiciones, 2x) y **solo en los mercados del piloto**
  (`simulado.solo_mercados_piloto`): BTC, ETH, SOL, HYPE, ZEC, TRUMP, NEAR, XMR, WLFI y XRP, las 10 de más volumen
  el 02/12. Fuera de ellas, la señal se sigue en sombra. En real no cambia nada: sin promoción, sombra.
  **Con la auditoría de diciembre** (al desplegar): `sl_max` 25 % (antes 12 %; la auditoría lo desaconsejaba: el tramo
  de stops anchos es el peor del backtest), `fuerza_4h` sin el filtro de régimen de BTC y, fuera de los 10 mercados,
  también se abre en simulado marcado «fuera_piloto» (`simulado.fuera_del_piloto: "marcado"`): no cuenta como
  evidencia de promoción y va en su propio grupo del panel.
- **`fuerza_4h` y la fase del rebalanceo** (F2-04, Roberto 12/12): opera la fase 0, como siempre; las otras 5 (cada 14
  velas) solo se miden en sombra (`fuerza_fase14_4h`…`70`, ni operan ni compiten en la liga) y en `estudio_fases` del
  laboratorio. Ritmo esperado ~9,5 operaciones al año (auditoría); la ficha de la estrategia da el del último laboratorio.
- **El resto están en `SOMBRA`** (ADR-001): generan señales, se registran y se siguen «en papel». Otra solo puede
  operar en simulado si se pone a mano en `SIMULADO_VALIDACION` o si la **liga** la promociona (ver abajo).
- **Archivadas** (`RECHAZADO`, sin vuelta por configuración): retroceso, reversión, funding y momentum de 4 h, y
  todas las de 1 h. Nunca operan; se siguen en sombra (marcadas «solo_liga») para que la liga tenga evidencia
  comparable, pero no pueden promocionarse.
- **El cerebro, la memoria y la exploración amplia solo miden**: su opinión queda registrada, pero no abre, ni veta,
  ni cambia tamaños.
- **Las ballenas y Binance/Bybit solo observan.**
- **Retirados del funcionamiento:** la cartera direccional de funding, el analista de IA, macro, CoinGlass y las
  liquidaciones inferidas. **Única excepción de IA (Roberto, 03/12/2026):** `noticias_ia.py` traduce los titulares
  públicos de la sección Noticias y da un veredicto de opinión (sesgo e importancia). Corre en el panel, no ve la
  cuenta y no decide nada. Desde el 05/12/2026 la sección es un **centro de inteligencia en modo observación**
  (`inteligencia.py`, ver `inteligencia_mercado/INFORME.md`): agrupa noticias en acontecimientos, los puntúa con
  reglas escritas, pide un análisis profundo a la IA solo para los importantes y mide después si acertó. Ningún
  módulo de decisión lo lee.
- **La investigación nocturna está congelada** (ADR-002). El laboratorio de los domingos sigue.
- **La cuenta agresiva sigue** como experimento SIMULADO independiente (ADR-003 «mantenerla»; ADR-005 propuesta,
  decisión de Roberto del 01/12/2026): su propia cuenta, capital, registro y riesgo; no suma al PnL principal.

## Liga de estrategias (P13)

- **Qué es una sombra:** la estrategia propone, el bot sigue la operación «en papel» con precios reales y los mismos
  costes, pero no toca dinero, posiciones ni margen. Es un resultado **hipotético**.
- **Qué es promocionar:** si una versión supera su puerta (≥ 60 operaciones, ≥ 45 días, R neto ≥ +0,10 con el IC90
  por encima de 0, **ganarle al mercado** en el mismo lado y periodo, costes completos, datos frescos, sin
  concentración ni lookahead, DSR con las 27 familias del laboratorio…), pasa a
  `SIMULADO_PROBATORIO` y opera en la cuenta **simulada** con 0,25 % por operación. Con una muestra **nueva**,
  `SIMULADO_CONFIRMATORIO` (0,5 %) y `SIMULADO_APROBADO` (1 %), siempre con 2x como máximo y dinero ficticio.
- **Qué no es:** no es testnet, ni real, ni una recomendación. La liga **nunca** promociona a testnet ni a real.
- **Por qué ganar en papel no basta:** pocas operaciones, unas pocas muy buenas o costes mal medidos dan falsas
  victorias. Por eso se exigen muestra, días, intervalo, costes y estabilidad, no solo PnL.
- **Cómo baja:** con dos evaluaciones malas separadas (histéresis) vuelve un nivel atrás; ante un fallo contable,
  de stop, de datos o un lookahead se **bloquea** al momento. Cambiar el código que decide la sombra (señales, salida,
  costes, cómo se sigue la sombra) o los parámetros crea una versión nueva que empieza en sombra con muestra cero (la
  anterior se conserva). Desde P13-F, tocar otras partes de `bot.py`, `riesgo.py` o `papel.py` ya no la reinicia.
- **Reloj:** la liga contrasta su hora con la del mercado (última vela del exchange); si no cuadran, no evalúa. Una
  versión caducada vuelve a sombra con muestra nueva tras 7 días.
- **Agresiva:** participa aparte como `SIMULADO_EXPERIMENTAL`. Su historia (723 operaciones, −192,52 $) sigue visible;
  «confirmatorio» para ella es solo una etiqueta. Su referencia es su regla base **sin filtros** (ruptura_15m en los
  dos lados y con cualquier stop), que el motor sigue sin dinero señal a señal.
- **Carry:** se juzga por ciclos cerrados y cada oportunidad pasa su propia puerta (dos patas, libros, neto adverso).
- Panel → Evidencia → **Liga de estrategias**. Detalle en `CRITERIOS_DE_PROMOCION.md`.

## Experimentos vivos

- `ruptura_4h_regimen`: hipótesis prerregistrada. Se juzga con 30 operaciones y 20 días. Con esa muestra solo puede
  detectar una ventaja ≥ 0,73 R.
- **Carry cubierto:** cuenta ficticia propia; entra solo con beneficio neto adverso a 72 h > 0 (≈ 124 %/año de funding).
  Desde F2-05 el laboratorio juzga ESTA regla (por día de calendario); la del 20 %/año queda solo en el prerregistro.

## Seguridad

- **El modo real no arranca:** está bloqueado por `cerrojo_real.INVESTIGACION` antes de leer ninguna clave, y además
  exigiría una confirmación local atada a la huella del código.
- **Parada experimental:** si se pasa un límite, todo vuelve a sombra hasta que lo revises
  (`/revisarparada CONFIRMAR-REVISION`, también con un botón del Taller desde este equipo). Desde la auditoría, la
  ejecución degradada (cortes con el exchange) solo la dispara en real; en simulado bloquea mientras dura. El panel la
  enseña (ya no dice «operando» con la parada puesta).
- **Salidas que fallan:** una operación en «cerrando» se reintenta en cada ciclo; a los 5 intentos, alerta e incidente
  y un reintento cada 10 min.
- **La cuenta simulada usa los límites del piloto:** 1 %, 3 %, 2x y 3 posiciones.
- **El panel por el túnel sin contraseña es de solo lectura** (ADR-004).

## Cómo se lee el panel (desde la auditoría)

- Una sola cifra de resultado (`ledger.resumen_cuenta`): desde la puesta a cero, solo lo ejecutado; lo hipotético y lo
  desconocido, aparte.
- Una sola zona horaria (UTC, escrita junto a cada hora) y coma decimal.
- La cabecera de todas las vistas dice saldo, resultado, abiertas n/máx, riesgo x/límite, última entrada, problemas y
  si el dato del bot está retrasado (2–10 min) u obsoleto.
- «¿Por qué opera o no?» en la portada y en Descartes, con los motivos de 24 h y 7 días.
- «Quién decidió»: configuración, liga o promoción (desde ADR-001); el cerebro solo da su opinión («el cerebro habría
  dicho…»).
- Restaurar una copia de la configuración solo cambia lo que el panel puede cambiar; lo demás se dice y no se toca.

## Dónde mirar

- Configuración que se aplica de verdad: `CONFIGURACION_EFECTIVA.md` (generado; no se edita a mano).
- Experimentos y su criterio: `EXPERIMENTOS.md`.
- Qué hacer ante cada fallo: `OPERACION_Y_RECUPERACION.md`.
- Qué haría falta para el dinero real: `CRITERIOS_DE_PROMOCION.md`.
- Tareas del plan, con commit y evidencia: `registro_desarrollo/TAREAS.md` y `NOTAS_TAREAS.md`.
