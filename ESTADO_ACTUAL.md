# Estado actual

Lo que es verdad hoy en esta versión del bot (simplificación del 17–18/12/2026, sobre P13 y la auditoría integral de
diciembre). Es breve a propósito. La historia y el detalle técnico están en `LEEME.md`, en `CLAUDE.md` y en
`registro_desarrollo/` (sobre todo `PLAN_SIMPLIFICACION.md`). Si algo de esos documentos contradice este manual,
**manda este**.

## En una frase

Tres cuentas **simuladas** operan a la vez, cada una con su dinero ficticio (232 $ al empezar), sus reglas y un
**prerregistro** con la muestra fijada de antemano: la **principal** (`ruptura_4h` v2 y `momentum_4h` v3), la
**agresiva** (`ruptura_15m` v7) y la **TMI** (The Mathematical Indicator, preset ORIGINAL). Ninguna estrategia ha
demostrado ventaja, y el dinero real está bloqueado por diseño.

## Qué opera y qué no

- **Principal** (`config.json → estados_estrategia`, decisión de Roberto del 17/12/2026): `ruptura_4h` v2 (1 % por
  operación, salida solo por stop o tiempo) y `momentum_4h` v3 (0,5 %), en las 10 monedas del piloto y a favor del
  régimen de BTC. Con las **7 reglas de riesgo** (`riesgo.reglas_simples`, solo simulado; `riesgo.REGLAS_SIMPLES`):
  riesgo fijo, 3 posiciones, 3 % de riesgo abierto, una posición por moneda, stop verificado entre 0,25 % y 8 %, frenos
  −3 % día / −6 % semana / −20 % caída y datos y libro en orden. Cada rechazo dice qué regla lo paró. `fuerza_4h`
  volvió al archivo. En real no cambia nada: sin promoción, nada.
- **Agresiva** (`agresiva/`, proceso propio): v7, `ruptura_15m` en los dos lados con stop ≥ 2 %, 5 % de riesgo hasta el
  stop, como mucho 3 abiertas; mide además su regla base sin filtros (referencias REF-).
- **TMI** (`agresiva/tmi/`, proceso propio con su vigilante desde el 18/12): 0,5 % por operación, ≤ 10×.
- **Prerregistros en vivo** (`preregistro.PRERREGISTROS_VIVOS`, desde el 18/12/2026 00:00 UTC): «acumulando» hasta la
  revisión de las 50, que solo da la dirección; veredicto UNA vez a la muestra (300 / 300 / 200 / 150): R medio > 0,
  IC al 90 % por días > 0, > 0 con costes al doble y mejor que su referencia (mercado / regla base sin filtros / no
  operar). En la principal y la agresiva hay cortacircuitos que PARA la estrategia si el R medio cae del límite.
- **El resto, en `SOMBRA` o archivado** (estado por defecto de una estrategia sin decisión expresa). La liga, la autopromoción y el cerebro decidiendo están apagados; el cerebro, la
  memoria y las ballenas solo miden. La investigación nocturna sigue congelada; el laboratorio de los domingos sigue.
- **Única IA:** `noticias_ia.py` en el panel (noticias e inteligencia, en observación); ningún módulo de decisión la lee.

## Liga de estrategias (P13) — APAGADA desde el 18/12/2026 (`liga.activa: false`); se conserva por si vuelve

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

## Cómo se lee el panel (desde el 18/12/2026)

- **Resumen:** la «carrera» (el % de cada cuenta desde su inicio, en un mismo gráfico: compara, no suma), una columna
  por cuenta y «Requiere atención».
- **Una página por cuenta** (`#/cuenta/principal`, `agresiva`, `tmi`), igual en las tres: valor y estado, evolución con
  la caída, frenos, abiertas, historial, estrategias con su prerregistro, por qué no entra, sombra y reglas. Cada cuenta
  tiene su color (principal cobalto, agresiva fucsia, TMI lavanda); verde gana, rojo pierde, ámbar avisa.
- Además: Noticias, Salud del sistema y Configuración. Una sola cifra de resultado, UTC y coma decimal; si los datos
  de una cuenta tienen más de 10 min, la página lo dice.
- Los controles de la principal (pausar, reanudar, cerrar todo) están al final de su página; ninguna pantalla aprueba
  nada.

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
