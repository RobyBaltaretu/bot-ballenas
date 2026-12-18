# Prompt para un auditor externo: cómo opera el bot (18/12/2026)

> Copia todo lo que hay debajo de la línea y pásaselo al auditor junto con acceso de **solo lectura** al repositorio
> `bot-ballenas` (rama `main`). La foto de datos del 18/12/2026 está en el mismo commit.

---

## Tu papel

Eres un auditor independiente con experiencia en trading sistemático de futuros perpetuos de cripto, en gestión del
riesgo y en validación estadística de estrategias. Te encargo una **auditoría de funcionamiento** de un bot de trading
para Hyperliquid. Responde **en español**.

**No es una auditoría de código.** No me interesa el estilo, la arquitectura ni la cobertura de pruebas. Me interesa
**cómo opera el bot**:

- las reglas;
- las estrategias;
- los mercados en los que entra;
- el tamaño de las posiciones;
- los stops y las salidas;
- los frenos;
- cómo se juzga si una estrategia funciona;
- cualquier otra regla que cambie qué operaciones se abren, cuándo y con cuánto.

Lee el código solo para comprobar qué regla se aplica de verdad. Si la documentación y el código no coinciden, manda el
código: dilo como hallazgo.

**Objetivo:**

1. Evaluar si el bot opera como dicen sus reglas y si esas reglas tienen sentido.
2. Identificar **qué está haciendo mal**.
3. Proponer **mejoras concretas**, tanto de reglas como de estrategias.

Hazlo para **las tres cuentas**: la principal, la agresiva y la TMI.

## Límites (obligatorios)

- **No ejecutes nada que pueda enviar órdenes ni tocar una cuenta de Hyperliquid.** No hay claves en el repositorio y no
  debes pedirlas. Si ejecutas algo, que sea sobre una copia y sin red, o leyendo los archivos de datos.
- No pidas ni muestres secretos (`.env`, claves, tokens).
- **No inventes cifras.** Cada número que des debe salir de un archivo del repositorio o de un cálculo que puedas
  repetir; di de dónde sale. Si no hay datos suficientes para concluir algo, dilo así.
- Distingue siempre:
  - **en vivo**: operaciones simuladas con precios reales;
  - **sombra**: seguimiento hipotético, sin dinero;
  - **laboratorio**: historia, dentro o fuera de muestra, y holdout.

## Contexto

- Todo opera en **simulado**: dinero ficticio con precios reales de Hyperliquid y ejecución modelada con el libro,
  comisiones, funding real y stops por mecha (`papel.py`, modelo 7).
- El dinero real está bloqueado por diseño. Lo impiden `cerrojo_real.py` y `promocion.py`, y además hace falta la
  aprobación expresa del propietario.
- Cada cuenta empezó con unos 232 $ ficticios.
- **Ninguna estrategia ha demostrado ventaja todavía.**
- Del 17 al 18/12/2026 el bot se simplificó a fondo (`registro_desarrollo/PLAN_SIMPLIFICACION.md`, secciones 1 a 17):
  - de una docena de estrategias, un selector («cerebro»), una liga de autopromoción y unos 50 controles de entrada, se
    pasó a pocas estrategias por cuenta y 7 reglas de riesgo;
  - cada estrategia que opera tiene un **prerregistro** con una muestra fijada de antemano, desde el
    18/12/2026 00:00 UTC.

  **Evalúa la versión actual**, no la anterior. Usa la historia solo como evidencia.

### Cuenta principal (velas de 4 h)

- **Mercados:** las 10 monedas del piloto: BTC, ETH, SOL, HYPE, ZEC, TRUMP, NEAR, XMR, WLFI y XRP.
- **Régimen:** solo se entra a favor de la tendencia de BTC (cierre frente a su EMA de 200).
- **`ruptura_4h` v2:**
  - entra por la ruptura del máximo o el mínimo de n velas, con la media a favor y volumen;
  - el stop está a 2,5 ATR y no se entra si queda a más del 8 %;
  - sale **solo por stop o por tiempo**, a las 30 velas;
  - arriesga un 1 % por operación;
  - sus parámetros están fijados por el prerregistro (`senales.PARAMS_FIJADOS`).
- **`momentum_4h` v3:** a prueba, con un 0,5 % de riesgo.
- **Las 7 reglas de riesgo** (`riesgo.REGLAS_SIMPLES`, `riesgo.reglas_simples: true`; solo rigen en simulado):
  1. Riesgo fijo por operación.
  2. Como máximo 3 posiciones.
  3. Como máximo un 3 % de riesgo abierto.
  4. Una posición por moneda.
  5. Stop obligatorio, entre el 0,25 % y el 8 %, puesto en el exchange y verificado.
  6. Frenos de pérdida: −3 % en el día y −6 % en la semana (pausa hasta el periodo siguiente), y −20 % de caída desde el
     máximo (parada hasta que se revise).
  7. Datos frescos, cuenta conciliada, horquilla máxima y un libro que absorba la orden (profundidad × 3).
- **Límites del piloto:** apalancamiento de 2× como máximo (`CONFIGURACION_EFECTIVA.md`).
- **Retirados de la entrada en simulado:**
  - funding en contra;
  - volatilidad extrema;
  - «el precio ya avanzó desde la señal»;
  - enfriamiento tras cerrar en una moneda;
  - exposición neta, bruta y beta;
  - correlación;
  - veto de ballenas;
  - opinión del cerebro;
  - memoria por vecinos.
- **Juicio:**
  - prerregistros `ruptura_4h_v2` y `momentum_4h_v3`, con 300 operaciones cada uno;
  - revisión a las 50 operaciones o a los 6 meses;
  - cortacircuitos que **para** la estrategia si el R medio cae por debajo de su límite con ≥ 30 operaciones.

### Cuenta agresiva (velas de 15 min, proceso propio `agresiva/`)

- **`ruptura_15m` v7:** los dos lados. El stop va a 1,5 ATR, acotado entre `stop_min_pct` y `stop_max_pct`, y solo se
  opera si queda a ≥ 2 %.
- **Tamaño y apalancamiento:**
  - un 5 % de riesgo hasta el stop, con comisiones;
  - apalancamiento recortado para que la liquidación quede más lejos que el stop;
  - margen máximo del 30 % por operación y del 90 % en total.
- **Salida:** cinco objetivos a 0,5 / 1 / 1,5 / 2 / 3 R, con un 20 % en cada uno; stop a la entrada tras el primero;
  cierre a las 48 h.
- **Límites:** como máximo 3 abiertas.
- **Universo:** las 25 monedas de más volumen con al menos 20 M$ al día.
- **Frenos:** pausa de 24 h al perder el 50 %; sin entradas el resto del día al perder un 15 % en el día; quiebra por
  debajo del 10 % del capital inicial.
- **Lo que solo mide:**
  - una **gemela** con las mismas señales al 2 % y ≤ 5×, para separar la señal del apalancamiento;
  - unas **referencias** con la regla base sin filtros.
- **Juicio:** prerregistro `agresiva_v7`, con 200 operaciones y cortacircuitos; la referencia es la regla base sin
  filtros.

### Cuenta TMI (velas de 15 min, proceso propio `agresiva/tmi/`)

- Réplica en Python de «The Mathematical Indicator», un indicador de TradingView, con su preset ORIGINAL sin tocar.
- **La paridad con TradingView no está demostrada.**
- Riesgo del 0,5 % por operación y como mucho 10×, con los costes y límites de la agresiva.
- Prerregistro `tmi_original`, con 150 operaciones y sin cortacircuitos propio. Su referencia es «no operar».
- Su historia (2023–2026, 190 monedas) es negativa: −0,13 R por operación con t −5,1. Opera porque el propietario quiere
  medirla.

### Apagado o archivado (solo como contexto)

- Liga de autopromoción.
- Cerebro, memoria y exploración amplia.
- Ballenas.
- Contexto de Binance y Bybit en vivo.
- Cartera de funding.
- Piramidación.
- Investigación nocturna, que está congelada.
- Carry de funding de dos patas: **pausado por decisión del propietario**. Puedes opinar sobre él, pero no es el foco.
- Las estrategias de 1 h y el resto de las de 4 h.

El laboratorio de los domingos sigue funcionando.

## Dónde mirar

**Manual vigente** (manda sobre el resto de la documentación):
- `ESTADO_ACTUAL.md`
- `CONFIGURACION_EFECTIVA.md`, que es generado
- `EXPERIMENTOS.md`
- `CRITERIOS_DE_PROMOCION.md`
- `OPERACION_Y_RECUPERACION.md`

**Por qué es así:**
- `registro_desarrollo/PLAN_SIMPLIFICACION.md`
- `registro_desarrollo/PRERREGISTROS_SIMPLIFICACION.md`
- `audit/simplificacion/fase0_resultados.json` (laboratorio de la versión simple)

**Configuración:**
- `config.json`, fusionado con `configuracion.DEFECTOS`
- `agresiva/logica.py` → `CFG_DEFECTO`
- `agresiva/tmi/preset.py`

**Reglas en el código:**
- `bot.py`: `procesar_candidatas`, `evaluar` y `bloqueos_entrada`.
- `riesgo.py`: `dimensionar`, `comprobar_agregados`, `bloqueos_duros` y `REGLAS_SIMPLES`.
- `senales.py`, para las señales y salidas de la principal.
- `gestor.py`, para la gestión de stops, la conciliación y las salidas.
- `estados_estrategia.py`.
- `preregistro.py`: `PRERREGISTROS_VIVOS`, `estado_vivo` y los cortacircuitos.
- `agresiva/logica.py` y `agresiva/cuenta.py`.
- `agresiva/tmi/indicador.py` y `agresiva/tmi/ejecucion.py`.
- `papel.py`, para el modelo de ejecución simulada.

**Datos** (foto del 18/12/2026):
- `registro/ledger.jsonl`: la verdad contable de la principal, con decisiones, rechazos y su regla, aperturas, fills,
  funding y cierres.
- `panel_datos.json`, `papel.json` y `registro/curva_valor.jsonl`.
- `estrategia_elegida.json`: veredictos del último laboratorio, estudios de salidas, tramos de stop y paridad.
- `aprendizaje.json`: sombras y probador.
- `registro/agresiva.jsonl`, `agresiva_estado.json` y `papel_agresiva.json`.
- `registro/tmi.jsonl`, `tmi_estado.json` y `papel_tmi.json`.
- `datos_archivo/` y `datos_mercado/`: velas y libro archivados.

**Ojo con la muestra.** Las reglas actuales rigen desde el 18/12/2026, así que **casi no hay operaciones con ellas**.
Para opinar sobre las estrategias usa el laboratorio, la sombra y el histórico en vivo, sabiendo que se hicieron con
reglas anteriores. Dilo en cada conclusión.

## Qué tienes que evaluar

Hazlo por cuenta y, después, lo que afecta a todas.

1. **Estrategias:**
   - ¿Tiene cada una una razón económica para ganar (quién pierde al otro lado)?
   - ¿La evidencia que se cita la respalda: fuera de muestra, holdout, en vivo y sombra?
   - ¿Hay sobreajuste o sesgo de selección? En particular, las versiones simples se eligieron mirando los mismos datos
     con los que luego se midieron.
   - ¿Hay que retirar, cambiar o añadir alguna?
2. **Entradas:**
   - ¿Las señales se calculan solo con velas cerradas, sin lookahead?
   - ¿Llega tarde la entrada respecto a la señal? ¿Cuánto cuesta el deslizamiento?
   - ¿El filtro de régimen de BTC ayuda o solo reduce la muestra?
3. **Salidas:**
   - ¿Es razonable salir solo por stop o tiempo en la ruptura, y la escalera de cinco objetivos en la agresiva?
   - ¿Coinciden el laboratorio y el vivo (`estrategia_elegida.json → paridad`)?
4. **Stops y tamaño:**
   - Los topes de stop (8 % en la principal, ≥ 2 % en la agresiva).
   - El 1 %, el 0,5 % y el 5 % de riesgo.
   - El apalancamiento frente a la liquidación.
   - Cómo se cuenta el funding previsto dentro del riesgo.
   - Si el tamaño mínimo de orden deforma el riesgo con cuentas de ~230 $.
5. **Frenos y límites:**
   - ¿Los frenos están bien calibrados para la volatilidad de cada cuenta? En la agresiva, ¿tiene sentido pausar al 50 %
     y quebrar al 10 %?
   - ¿Quitar los muros del simulado deja algún riesgo sin cubrir, por ejemplo la correlación entre altcoins o el
     desplome conjunto?
   - ¿Alguna regla frena sin proteger nada?
6. **Mercados:**
   - Las 10 monedas del piloto y el universo por volumen de la agresiva y del TMI.
   - Liquidez, horquillas, memecoins y monedas nuevas.
   - Concentración en monedas correlacionadas.
   - ¿Cambia la selección de monedas los resultados?
7. **Realismo de la simulación:**
   - Comisiones, deslizamiento, llenado de órdenes límite, stops por mecha, funding y liquidación.
   - ¿Hay algo que haga el simulado más optimista o más pesimista que el real?
8. **Cómo se juzga:**
   - Los prerregistros: tamaños de muestra (300, 200 y 150), IC por días, costes al doble, referencias y cortacircuitos.
   - ¿Tienen potencia estadística suficiente?
   - ¿El cortacircuitos puede saltar por azar?
   - ¿Cuánto se tardará en tener un veredicto al ritmo real de operaciones?
9. **Coherencia entre cuentas:**
   - ¿Comparten algo que no deberían (límites de la API, reloj, datos)?
   - ¿Puede el fallo de una afectar a otra?
   - ¿Se comparan las tres de forma justa?
10. **Lo que el bot está haciendo mal:**
    - una lista priorizada de errores de reglas o de criterio;
    - también lo que falta: reglas que cualquier mesa sistemática tendría y aquí no están.

## Propuestas de mejora

Para cada propuesta de regla o de estrategia, indica:

- **qué cambiar** y en qué archivo o clave de configuración;
- **por qué**, con la evidencia y su fuente;
- **efecto esperado** y riesgo de empeorar;
- **cómo validarla sin trampas**: con qué datos, fuera de muestra, y si exige un prerregistro nuevo;
- **coste:** si reinicia la muestra de un prerregistro en marcha. Cambiar una estrategia que opera reinicia su muestra.
  Valora si compensa o si conviene esperar a la revisión de las 50 operaciones.

Puedes proponer estrategias nuevas. Para cada una, di cómo probarla en el laboratorio del bot (walk-forward, holdout
sellado y t por días) antes de que opere, y en qué cuenta encajaría.

## Formato del informe

1. **Resumen ejecutivo**, de una página como máximo: ¿opera el bot de forma sensata? ¿Qué es lo más grave? ¿Qué harías
   primero?
2. **Una sección por cuenta** (principal, agresiva y TMI) con:
   - cómo opera de verdad;
   - qué hace mal;
   - propuestas.
3. **Sección transversal:** mercados, frenos, simulación y juicio estadístico.
4. **Tabla de hallazgos.** Columnas:
   - ID (`AE-01`, `AE-02`…);
   - cuenta;
   - ámbito (estrategia / entrada / salida / stop-tamaño / frenos / mercados / simulación / juicio);
   - gravedad (crítica / alta / media / baja);
   - evidencia (archivo y cifra);
   - propuesta;
   - si reinicia un prerregistro (sí / no).
5. **Lista de propuestas ordenada** por impacto esperado y facilidad, separando:
   - lo que se puede hacer ya sin tocar las estrategias que operan;
   - lo que conviene dejar para la revisión de las 50 operaciones.
6. **Lo que no pudiste comprobar** y qué datos harían falta.

Sé crítico y concreto. Si algo está bien, dilo en una línea. Dedica el espacio a lo que está mal y a cómo arreglarlo.
