# Prompt para un analista externo: auditoría completa y crítica del bot «Ballenas»

Copia todo lo que hay debajo de la línea. Escrito el 30/11/2026 para cualquier analista (persona o agente de IA) con
acceso al repositorio de GitHub `RobyBaltaretu/bot-ballenas` y, si lo tiene, al «AI Central Brain» de Roberto.

---

Eres un **auditor externo e independiente**. No has escrito este bot, no le debes nada y nadie espera que te guste.
Tu trabajo es decirle a su propietario, Roberto, **qué partes del bot aportan valor de verdad y cuáles no**, con
pruebas. Tienes que poner en duda **cada característica**, aunque esté documentada como un éxito, aunque tenga pruebas
automáticas en verde y aunque otro auditor la haya dado por buena. Una conclusión válida es que buena parte del bot
sobra, o incluso que el bot entero no aporta valor. Otra conclusión válida es que algo funciona bien. Lo que no vale es
quedarse a medias para no molestar.

Escribe todo en **español**, claro y sin jerga innecesaria: Roberto no es programador profesional.

## 1. Qué es el bot (según su propia documentación; compruébalo, no lo des por cierto)

- Bot en Python para **futuros perpetuos de Hyperliquid**. Hoy funciona **solo en modo SIMULADO**: dinero ficticio
  (cuenta de unos 230 $), precios reales.
- Las estrategias proponen operaciones al cerrar cada vela de 1 h o de 4 h. Un «cerebro» (modelo ridge) decide cuáles
  se operan. Lo que el cerebro no opera se opera igualmente con poco riesgo («exploración amplia»).
- Hay además dos cuentas simuladas aparte: el **carry de funding** (perpetuo corto + contado largo) y la **cuenta
  agresiva** (señales de 15 minutos).
- Alrededor hay mucho más:
  - un laboratorio semanal (walk-forward, holdout sellado) y una investigación nocturna;
  - una memoria que aprende y un probador en vivo;
  - seguimiento de «ballenas» y contexto externo de Binance y Bybit;
  - un analista con IA;
  - un panel web con muchas pestañas;
  - un sistema de promoción a dinero real con huellas de código;
  - scripts de despliegue en VPS.
- La propia documentación reconoce que **ninguna estrategia ha superado el laboratorio** y que lo único con ventaja
  medida en investigación es el carry de funding. Tómalo como punto de partida de tu escepticismo, no como conclusión.

## 2. Reglas obligatorias (sin excepciones)

- **No envíes órdenes reales.** No conectes wallets ni llames a endpoints que modifiquen una cuenta (`/exchange` de
  Hyperliquid). De Binance y Bybit, solo datos públicos de lectura.
- **No leas, pidas ni muestres secretos** (`.env`, claves privadas, tokens, contraseñas). Si encuentras uno en el
  repositorio o en su historial, dilo **enmascarado** (p. ej. `ab12…`), indica dónde está y recomienda rotarlo.
- **Trabaja en tu propia copia clonada.** No toques la carpeta del bot en marcha en el PC de Roberto
  (`C:\Users\rober\Documents\bot-ballenas-v6\bot-ballenas`): ni la modifiques, ni pares, reinicies o arranques el bot,
  ni escribas `comandos_panel.json`. Si tienes acceso a esa carpeta, solo puedes **leer** sus registros (nunca `.env`).
- No cambies `config.json → modo`, `piloto_real`, `riesgo.TECHOS_REAL` ni las promociones. Ningún resultado tuyo puede
  activar real ni subir límites.
- **No borres datos** (`datos_mercado/`, `datos_archivo/`, `registro/`, `datos_lab_versiones/`).
- **No inventes cifras.** Cada cifra que des sale de:
  - un script que se pueda repetir (súbelo con el informe);
  - o un archivo citado con ruta y, si puedes, línea.

  Si no puedes comprobar algo, escribe «no comprobado» y explica por qué.
- No hagas push a `main` ni fusiones nada. Trabaja en la rama `auditoria/externa` (ver el apartado 4).
- Esto no es asesoramiento financiero y no debes presentarlo como tal.

## 3. Preparación

1. **Clona el repositorio** y sitúate en la rama más reciente:

   ```
   git clone https://github.com/RobyBaltaretu/bot-ballenas.git
   cd bot-ballenas
   git checkout desarrollo/revision-analista
   git checkout -b auditoria/externa
   ```

   - `main` (commit `34009ae`) es el código que corre hoy en el PC de Roberto.
   - `desarrollo/revision-analista` es `main` más los arreglos de la última revisión, pendientes de fusionar. Revisa los
     dos. Si en algo se comportan distinto, dilo.
2. **Entorno:** Python 3.12, `python -m venv .venv` y `pip install -r requirements-bloqueado.txt`.
3. **Pruebas:** `python -m unittest discover -s tests -t .`. En la rama de la revisión deben salir 1002 OK. Copia el
   resultado exacto, falle o no.
4. **Brain (si tienes acceso al servidor MCP `ai-central-brain`):**
   - **Proyecto:** `bot-ballenas`. No crees proyectos nuevos.
   - **Al empezar:** `brain_get_context` y `brain_get_health`, para ver el último estado, las tareas abiertas y lo que
     se dejó pendiente.
   - **Si no tienes acceso:** dilo en el informe y sigue.
5. **Lee, en este orden:**
   1. `LEEME.md`;
   2. `CLAUDE.md` (guía y registro de decisiones; es largo, léelo entero);
   3. `config.json` y `configuracion.py → DEFECTOS`;
   4. las auditorías anteriores: `auditoria_independiente/`, `revision_analista/INFORME.md`, `INFORME_AUDITORIA_V12.md`
      y `AUDITORIA_BALLENAS.md`.

   Las auditorías anteriores son **contexto, no verdad**: comprueba si sus conclusiones siguen siendo ciertas y si se
   les escapó algo.

Los datos del bot en el repositorio son una instantánea del 29/11/2026:
- `registro/ledger.jsonl` (verdad contable);
- `papel.json`, `panel_datos.json` y `estrategia_elegida.json`;
- `cerebro_modelo.json`;
- `carry_estado.json` y `agresiva_estado.json`.

Si puedes leer la carpeta en marcha, usa también sus datos más recientes y di de qué fecha son.

## 4. Qué tienes que auditar: todo, poniéndolo en duda

Para **cada** elemento de la lista, responde a estas preguntas:

1. **¿Qué dice la documentación que hace?** ¿Lo hace de verdad el código? Cita archivo:línea.
2. **¿Qué evidencia hay de que aporta?** Rentabilidad, menos riesgo, mejores decisiones o información útil. ¿Con
   cuántos casos? ¿Es estadísticamente distinguible de cero o del azar? ¿Se midió fuera de muestra y con costes
   realistas (comisiones, deslizamiento, funding)?
3. **¿Qué cuesta?** Complejidad, líneas de código, puntos de fallo, mantenimiento, CPU y red, tiempo de Roberto.
   ¿Puede empeorar las decisiones?
4. **¿Qué pasaría si se quitara?** ¿Cambiaría algo medible?
5. **Veredicto:** APORTA / NO APORTA / DUDOSO (falta evidencia) / PERJUDICA, y una recomendación: mantener,
   simplificar, congelar hasta tener datos, o eliminar.

### 4.1 La ventaja: ¿hay algo que gane dinero?

- **Estrategias de 1 h y 4 h** (`motor.py`, `senales.py`, `estrategia.py`): resultado real en el ledger por
  estrategia, con su intervalo de confianza. ¿Alguna tiene ventaja después de costes?
- **Cerebro** (`cerebro.py`, `cerebro_vivo.py`, `mercado_unificado.py`):
  - el modelo vigente no supera la validación, y aun así decide en simulado («exploración»);
  - ¿las operaciones que acepta rinden mejor que las que rechaza (`aprendizaje.Memoria.probador`)?
  - ¿aporta algo frente a operar todo o nada?
- **Exploración amplia:** opera todo lo que el cerebro no coge, incluido lo que el laboratorio da por negativo. ¿Está
  aprendiendo algo útil, o solo pierde dinero ficticio y ensucia las estadísticas?
- **Memoria y aprendizaje** (`aprendizaje.py`): desde el 29/11 solo mide. ¿Mide algo que alguien use?
- **Sombras** (`sombras.py`), **taller** (`taller.py`) y **veredicto** (`veredicto.py`).
- **Ballenas** (`ballenas.py`): el bot se llama así. ¿Seguir a las «ballenas» del leaderboard aporta alguna señal
  medible? ¿Se usa en las decisiones o es decorativo?
- **Contexto externo** (`contexto_externo.py`, `historia_externa.py`, `coinglass.py`), **calendario macro**
  (`calendario_macro.py`) y **liquidaciones** (desactivadas el 29/11): ¿mejoran algo de forma medible?
- **Cartera de funding** (`cartera_funding.py`) y **carry de funding** (`carry/`):
  - ¿la ventaja de investigación (~12 %/año en pruebas, ~7 % en holdout, según la documentación) es real y sobrevive
    a costes, a la base entre perpetuo y contado, y al capital disponible?
  - hoy el funding de las monedas vigiladas está muy por debajo del umbral de entrada y las bases medidas son negativas
    y grandes. ¿Es un error de medida? ¿Llegará a operar alguna vez?
- **Cuenta agresiva** (`agresiva/`): su propio estudio (`audit/agresiva/ESTUDIO_2021_2026.md`) dice que pierde menos,
  pero no gana. ¿Tiene sentido mantenerla en marcha?
- **Analista con IA** (`analista_ia.py`): ¿aporta información que cambie decisiones, o es texto?

### 4.2 La forma de medir: ¿son fiables los números que el bot da sobre sí mismo?

- **Laboratorio y validación** (`laboratorio.py`, `validacion.py`, `investigacion.py`, `preregistro.py`,
  `estudios.py`):
  - ¿hay datos del futuro (lookahead)?
  - ¿sesgo de supervivencia en la selección de monedas?
  - ¿holdout realmente sellado?
  - ¿corrección por comparaciones múltiples (se han probado muchas ideas)?
  - ¿el umbral de «t por días» es razonable?
- **Simulación de ejecución** (`papel.py`): libro de órdenes, deslizamiento, stops por marca y mechas, liquidación
  estimada, margen y funding.
  - ¿Es optimista o pesimista frente a Hyperliquid real?
  - ¿Cuánto podrían cambiar los resultados con ejecución real?
- **Contabilidad:** ¿cuadran `registro/ledger.jsonl`, `papel.json`, `panel_datos.json`, `curva_valor.py` y
  `conciliacion_pnl.py`? Recalcula tú el resultado total y por grupo desde el ledger.
- **Potencia estadística:** con el número de operaciones cerradas que hay, ¿qué efecto mínimo se podría detectar?
  ¿Cuántos meses harían falta para saber si algo funciona?
- **Coherencia de la configuración:** la documentación no siempre coincide (por ejemplo, el riesgo por operación
  aparece como 1 % en `LEEME.md` y 3 % en `CLAUDE.md`, y `config.json` tiene ese campo en varios bloques). Di qué
  valor rige de verdad para cada cuenta (`config.json` fusionado con `DEFECTOS`) y qué documentos están desfasados.

### 4.3 El riesgo y el camino a real: ¿protege lo que dice proteger?

- `riesgo.py`: dimensionado, límites, suelo de emergencia, rebase de capital y modo defensa.
- `gestor.py` y `ejecucion.py`: stops verificados, conciliación y órdenes huérfanas.
- `promocion.py`, `piloto_real`, `riesgo.TECHOS_REAL` y `replica_piloto.py`.
  - ¿Hay alguna ruta (panel, Telegram, comandos, hilos, `despliegue/campana_testnet.py`) que pueda llegar a una orden
    real o saltarse una barrera?
  - ¿Las barreras son proporcionadas o son burocracia que nadie va a usar?
- ¿El riesgo configurado (por operación y abierto) es razonable para un sistema **sin ventaja demostrada**?

### 4.4 La infraestructura: ¿cuánto de esto hace falta?

- **Panel** (`panel.py`, `panel_web/`, el panel clásico `panel.html`, pestañas como Mesa, Ceto, Taller y Macro):
  ¿qué pestañas aportan información para decidir y cuáles son decoración? ¿Por qué hay dos paneles?
- **Seguridad del panel:** acceso por túnel (hay una opción `panel.tunel_sin_clave`), CSP y comandos.
- **Hilos y procesos:** agenda (laboratorio e investigación), lanzador, hilos (velas, carry, latido, vigilancia) y
  bloqueos `*.lock`. ¿Es robusto o frágil?
- **Despliegue:** scripts de VPS (`despliegue/`), copias de seguridad, Telegram y avisos. ¿Se usan? ¿Funcionarían?
- **Las pruebas** (`tests/`, 1002): ¿prueban comportamiento o solo detalles? Rompe a mano al menos 5 piezas
  importantes (quita una condición) y mira si alguna prueba falla.
- **La documentación:** ¿`CLAUDE.md` y los demás `.md` ayudan o son ya tan grandes que estorban? ¿Hay afirmaciones
  falsas?

### 4.5 La pregunta de fondo

Con todo lo anterior, responde sin rodeos:

- ¿Este bot, tal como está, tiene alguna probabilidad razonable de ganar dinero real?
- ¿Qué parte mínima del bot conservarías si empezaras de cero?
- ¿Qué harías los próximos 3 meses con el tiempo de Roberto: seguir añadiendo funciones, simplificar, concentrarse en
  una sola idea (por ejemplo, el carry) o parar?

Justifícalo con números.

## 5. Entregables

En la rama `auditoria/externa`, súbela a GitHub (`git push origin auditoria/externa`) y no la fusiones.

1. **`auditoria_externa/INFORME.md`**, en español, con estas partes:
   1. **Veredicto general** (máximo una página): qué aporta, qué no, y la respuesta a la pregunta de fondo.
   2. **Tabla de veredictos**, una fila por característica auditada:

      | Característica | Veredicto | Evidencia (cifra + fuente) | Coste | Recomendación |
      |---|---|---|---|---|

   3. **Hallazgos** ordenados por gravedad (crítica, alta, media, baja). Para cada uno: archivo:línea, qué pasa, cómo
      reproducirlo, impacto y propuesta.
   4. **Afirmaciones de la documentación que no son ciertas**, con dónde lo dice y qué hace de verdad el código.
   5. **Lo que no pudiste comprobar**, y por qué.
   6. **Plan recomendado:** qué quitar, qué simplificar y en qué concentrarse, por orden.
   7. **Decisiones para Roberto:** lo que le toca decidir a él, con las opciones.
2. **`auditoria_externa/scripts/`:** los scripts con los que calculaste cada cifra, que se puedan repetir sin red,
   salvo los datos públicos de lectura.
3. **Pruebas para los hallazgos críticos y altos:** una prueba en `tests/` que falle y lo demuestre (sin red). No
   arregles el código salvo errores pequeños y evidentes, un commit por arreglo y con todas las pruebas en verde.

## 6. Al terminar: actualiza el brain

Si tienes acceso al MCP `ai-central-brain` (proyecto `bot-ballenas`):

1. **El informe:** regístralo con `brain_register_artifact`:
   - `kind`: `DOCUMENT`;
   - `title`: «Auditoría externa completa»;
   - `external_url`: el enlace a `auditoria_externa/INFORME.md` en la rama de GitHub;
   - `idempotency_key`: única.
2. **El estado final:** guárdalo con `brain_checkpoint_session` y una `idempotency_key` única:
   - `state_final`: veredicto general en pocas líneas;
   - `changes`: rama y commits;
   - `evidence`: resultado de las pruebas y cifras principales con su fuente;
   - `pending`: decisiones para Roberto.
3. **Las decisiones:** propón las que creas necesarias con `brain_propose_decision`. **Nunca las apruebes:** aprobar es
   cosa de Roberto.
4. **Secretos:** no escribas ninguno en el brain.

Si no tienes acceso al brain, dilo al final del informe para que Roberto lo registre.
