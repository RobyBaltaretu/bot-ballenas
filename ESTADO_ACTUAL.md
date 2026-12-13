# Estado actual

Lo que es verdad hoy en esta versión del bot (P13, las correcciones P13-F del 02/12/2026 y las fases 0 a 6 de la
auditoría integral de diciembre, 12–13/12/2026). Es breve a propósito. La historia y el detalle técnico están en `LEEME.md`,
en `CLAUDE.md` y en `registro_desarrollo/`. Si algo de esos documentos contradice este manual, **manda este**.

## En una frase

El bot mide todo en **sombra** y, desde el 02/12/2026 (decisión de Roberto), opera en **simulado** solo `ruptura_4h` y
`fuerza_4h`, con los límites del piloto real y solo en las 10 monedas del piloto. Ninguna estrategia ha demostrado
ventaja, y el dinero real está bloqueado por diseño.

> **Auditoría integral (12/12/2026), pendiente de desplegar.** La cuenta principal no abría nada desde el 03/12:
> `ruptura_4h` pedía stops del 13–25 % con `sl_max` 12 %; el resto iba contra el régimen de BTC o fuera del piloto.
> Roberto decidió (12/12): `sl_max` 25 %, `fuerza_4h` sin filtro de régimen y abrir también fuera de los 10 mercados,
> **marcado aparte**. Rama `claude/awesome-heisenberg-0gfa2a`: entra en vigor al fusionarla y aplicar (`/aplicarconfig`
> y reiniciar el panel). Detalle: `registro_desarrollo/CORRECCIONES_AUDITORIA.md`.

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
- **`fuerza_4h`** (F2-04, Roberto 12/12): opera la fase 0 del rebalanceo; las otras 5 solo se miden en sombra
  (`fuerza_fase14_4h`…`70`) y en `estudio_fases`. Ritmo esperado ~9,5 operaciones al año (auditoría).
- **El resto están en `SOMBRA`** (ADR-001): generan señales, se registran y se siguen «en papel». Otra solo puede
  operar en simulado si se pone a mano en `SIMULADO_VALIDACION` o si la **liga** la promociona (ver abajo).
- **Archivadas** (`RECHAZADO`, sin vuelta por configuración): retroceso, reversión, funding y momentum de 4 h, y
  todas las de 1 h. Nunca operan; se siguen en sombra (marcadas «solo_liga») para que la liga tenga evidencia
  comparable, pero no pueden promocionarse.
- **El cerebro, la memoria y la exploración amplia solo miden**: su opinión queda registrada, pero no abre, ni veta,
  ni cambia tamaños.
- **Las ballenas y Binance/Bybit solo observan.**
- **Retirados:** la cartera direccional de funding, el analista de IA, macro, CoinGlass y las liquidaciones inferidas.
  **Única IA (Roberto, 03/12):** `noticias_ia.py`, en el panel: traduce titulares públicos y opina; desde el 05/12 es un
  **centro de inteligencia en observación** (`inteligencia.py`, `inteligencia_mercado/INFORME.md`) que agrupa, puntúa
  con reglas escritas y mide si acertó. No ve la cuenta y ningún módulo de decisión lo lee.
- **La investigación nocturna está congelada** (ADR-002). El laboratorio de los domingos sigue.
- **La cuenta agresiva sigue** como experimento SIMULADO independiente (ADR-003 y ADR-005, Roberto 01/12/2026): cuenta,
  capital, registro y riesgo propios; no suma al PnL principal.

## Liga de estrategias (P13)

- **Qué es una sombra:** la estrategia propone, el bot sigue la operación «en papel» con precios reales y los mismos
  costes, pero no toca dinero, posiciones ni margen. Es un resultado **hipotético**.
- **Qué es promocionar:** si una versión supera su puerta (≥ 60 operaciones, ≥ 45 días, R neto ≥ +0,10 con el IC90
  por encima de 0, **ganarle al mercado** en el mismo lado y periodo, costes completos, datos frescos, sin
  concentración ni lookahead, DSR con las 27 familias del laboratorio…), pasa a
  `SIMULADO_PROBATORIO` y opera en la cuenta **simulada** con 0,25 % por operación. Con una muestra **nueva**,
  `SIMULADO_CONFIRMATORIO` (0,5 %) y `SIMULADO_APROBADO` (1 %), siempre con 2x como máximo y dinero ficticio.
- **Qué no es:** ni testnet, ni real, ni una recomendación: la liga **nunca** promociona a testnet ni a real. Ganar en
  papel no basta (pocas operaciones o costes mal medidos dan falsas victorias): se exigen muestra, días, IC y costes.
- **Cómo baja:** con dos evaluaciones malas separadas (histéresis) vuelve un nivel atrás; ante un fallo contable,
  de stop, de datos o un lookahead se **bloquea** al momento. Cambiar el código que decide la sombra (señales, salida,
  costes, cómo se sigue la sombra) o los parámetros crea una versión nueva que empieza en sombra con muestra cero (la
  anterior se conserva). Desde P13-F, tocar otras partes de `bot.py`, `riesgo.py` o `papel.py` ya no la reinicia.
- **Reloj:** si la hora de la liga no cuadra con la del mercado, no evalúa; una versión caducada vuelve a sombra (7 días).
- **Agresiva:** participa aparte como `SIMULADO_EXPERIMENTAL`. Su historia (723 operaciones, −192,52 $) sigue visible;
  «confirmatorio» para ella es solo una etiqueta. Su referencia es su regla base **sin filtros** (ruptura_15m en los
  dos lados y con cualquier stop), que el motor sigue sin dinero señal a señal.
- **Carry:** se juzga por ciclos cerrados y cada oportunidad pasa su propia puerta (dos patas, libros, neto adverso).
- Panel → Evidencia → **Liga de estrategias**. Detalle en `CRITERIOS_DE_PROMOCION.md`.

## Experimentos vivos

- `ruptura_4h_regimen`: hipótesis prerregistrada. Se juzga con 30 operaciones y 20 días. Con esa muestra solo puede
  detectar una ventaja ≥ 0,73 R. Su texto de salida tenía una errata: la fe de erratas sale junto a su estado.
- **Carry cubierto:** cuenta ficticia propia; entra solo con beneficio neto adverso a 72 h > 0 (≈ 124 %/año de funding).
  Desde F2-05 el laboratorio juzga ESTA regla (por día de calendario); la del 20 %/año queda solo en el prerregistro.

## Seguridad

- **El modo real no arranca:** está bloqueado por `cerrojo_real.INVESTIGACION` antes de leer ninguna clave, y además
  exigiría una confirmación local atada a la huella del código.
- **Parada experimental:** si se pasa un límite, todo vuelve a sombra hasta que lo revises (`/revisarparada
  CONFIRMAR-REVISION` o el botón del Taller). La ejecución degradada solo la dispara en real; el panel la enseña.
- **Salidas que fallan:** se reintentan en cada ciclo; a los 5 intentos, alerta e incidente y un reintento cada 10 min.
- **La cuenta simulada usa los límites del piloto:** 1 %, 3 %, 2x y 3 posiciones.
- **El panel por el túnel sin contraseña es de solo lectura** (ADR-004).

## Cómo se lee el panel (desde la auditoría)

- Una sola cifra de resultado (`ledger.resumen_cuenta`, solo lo ejecutado), una zona horaria (UTC) y coma decimal.
- La cabecera de todas las vistas dice saldo, resultado, abiertas n/máx, riesgo x/límite, última entrada, problemas y
  si el dato del bot está retrasado (2–10 min) u obsoleto.
- «¿Por qué opera o no?» en la portada y en Descartes, con los motivos de 24 h y 7 días.
- «Quién decidió»: configuración, liga o promoción (desde ADR-001); el cerebro solo da su opinión («el cerebro habría
  dicho…»).
- Restaurar una copia de la configuración solo cambia lo que el panel puede cambiar; lo demás se dice y no se toca.

## Laboratorio, cerebro y simulado (fases 2 a 4 de la auditoría, al desplegar)

- El laboratorio juzga la **población que se opera** (filtros, mercados del piloto, 3 huecos), recorre las velas de 4 h
  con las de 1 h e informa en cada ejecución de: paridad simulado ↔ laboratorio por causa de cierre, equivalencia
  Hyperliquid ↔ Binance por moneda, R por tramo de stop y lo que descarta `sl_max`. IC por bloques de días y un DSR.
- **Cerebro** rediseñado (rasgos v2): el modelo vigente deja de cargarse hasta el próximo laboratorio, que lo juzga por
  estrategia y lo archiva si no aporta. Sigue sin decidir nada.
- **Simulado** (modelo 7): el funding de cada hora se cobra con la tasa pagada (`fundingHistory`) y, tras un parón de
  más de 5 000 min, las velas se piden por páginas o el tramo sin velas queda marcado.
- **Carry:** una definición, la que opera, por día de calendario. **Agresiva** v6: controles al azar y la liquidación
  nunca antes que el stop; TMI frente a ella. Réplica del piloto con salto del 20 %; heredadas a la vista; ballenas «sesgado».
- **Noticias** (fase 3): 17 fuentes, ninguna > 40 % de lo visto; órdenes para una IA no dan «crítico». **Faltan las
  fechas de 2027** del calendario. **Fase 4:** la entrada límite espera en el libro sin parar el ciclo; Telegram dice si
  rechaza un aviso; huella con dependencias. **Fase 5:** panel legible en el móvil. **F6-02:** `ruptura_4h_produccion`
  preparada en `preregistro.BORRADORES`, SIN registrar (`registro_desarrollo/PRERREGISTRO_F6-02.md`).

## Dónde mirar

- `CONFIGURACION_EFECTIVA.md` (lo que se aplica, generado), `EXPERIMENTOS.md`, `OPERACION_Y_RECUPERACION.md` (qué
  hacer ante cada fallo), `CRITERIOS_DE_PROMOCION.md` (dinero real) y `registro_desarrollo/` (tareas con commit).
