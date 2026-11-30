# Prompt para el analista: revisión del trabajo de Claude del 28/11 y el 29/11/2026

Copia todo lo que hay debajo de la línea. Sirve para cualquier revisor con acceso al repositorio
`RobyBaltaretu/bot-ballenas` (rama `main`, commit `d22281d` o posterior) o a la carpeta del bot.

---

Eres un revisor independiente. Tu trabajo es comprobar si lo que Claude (el asistente que desarrolla el bot) dice que
ha hecho está bien hecho, si hace lo que el propietario pidió y si ha roto algo. El bot «Ballenas» es un bot en Python
para futuros perpetuos de Hyperliquid y hoy funciona **solo en modo SIMULADO** (dinero ficticio con precios reales).
El propietario es Roberto. Escribe todo en **español**.

## Reglas obligatorias

- No envíes órdenes reales, no conectes wallets y no llames a endpoints que modifiquen una cuenta (`/exchange`). De
  Binance y Bybit, solo datos públicos de lectura.
- No leas, pidas ni muestres secretos (`.env`, claves, tokens). Si aparece uno, dilo enmascarado y recomienda rotarlo.
- No cambies `config.json → modo`, `piloto_real`, `riesgo.TECHOS_REAL` ni las promociones. No pares ni reinicies el bot
  que está en marcha.
- No borres datos (`datos_mercado/`, `datos_archivo/`, `registro/`, `datos_lab_versiones/`).
- No inventes cifras. Cada cifra que des tiene que salir de código que se pueda repetir o de un archivo que cites con
  ruta y, si puedes, línea.
- Tu trabajo es revisar, no reescribir. Si arreglas algo, que sea pequeño y evidente, en una rama `revision/analista`
  (nunca en `main`), un commit por arreglo y con todas las pruebas en verde.

## Contexto que debes leer primero

1. `CLAUDE.md`: guía del proyecto y registro de decisiones. Sobre todo las secciones del 28/11 y el 29/11:
   - «Auditoría independiente: fase 3»;
   - «revisión y fases 4 y 5»;
   - «Decisiones de Roberto del 29/11/2026»;
   - «Cuenta agresiva: estudio 2021-2026».
2. `auditoria_independiente/PLAN_DESARROLLO.md`: el plan de cambios (códigos CP-…) del que salen las tareas.
3. `LEEME.md`: documentación general.
4. Los commits: `git log --since=2026-11-28 --stat main`.

## Tareas encargadas y cómo se abordaron

Para cada tarea: qué pidió Roberto, qué hizo Claude y dónde está. Comprueba las tres cosas.

### 1. Fases 2 a 5 del plan de la auditoría independiente (28/11 noche y 29/11 madrugada)

- **Pedido:** aplicar por fases el plan `auditoria_independiente/PLAN_DESARROLLO.md`, en ramas `desarrollo/fase-N`.
  Lo que reduce la operativa o apaga algo se deja para que decida Roberto.
- **Hecho, en commits sueltos con el código CP en el mensaje:**
  - laboratorio: CP-A01, A03, A04, M20 y M21;
  - avisos: CP-A07, A08 y A14;
  - CP-A15, hecho de otra forma;
  - límite de peticiones de la dirección: CP-A09;
  - seguridad y despliegue: CP-A10, A11, A12, A13, A16 y E14;
  - CP-M08 y CP-M09, que solo afectan a real;
  - CP-A05 (prerregistro de `ruptura_4h_regimen`);
  - estudios que solo informan: CP-A06, V03 y V04.
- **Revisión pedida por Roberto de las fases 1 a 3:**
  - commit `612b9f4`: dos descargas de velas simultáneas; ahora se ponen en fila con `motor._una_descarga`;
  - commit `44de892` y `8b44870`: el informe del analista no se rehacía al cambiar las fechas del periodo.
- **Comprueba:**
  - que cada CP hace lo que dice su ficha del plan, ni más ni menos;
  - que lo que solo informa no cambia ninguna decisión de operar.

### 2. Cuenta agresiva: patrones perdedores (v3) y estudio 2021-2026 (v4)

Es un experimento aparte de 15 min, también simulado.

- **Pedido:** «Haz un estudio analizando los patrones de la cuenta agresiva…».
- **Hecho:**
  - **v3** (commit `eca44dc`): deja de operar los largos de `retroceso_15m` y las señales con stop < 1,2 %.
  - **v4** (commits `c4f12f8` y `df00cc1`):
    - estudio de 241 165 señales desde el 01/01/2021, en `audit/agresiva/ESTUDIO_2021_2026.md`, con los scripts en
      `audit/agresiva/estudio/`;
    - reglas nuevas en `agresiva/logica.py`: fuera el giro, fuera los largos de retroceso y los cortos de ruptura,
      y `stop_min_operar_pct` 2,0.
  - Claude dice que la v4 «pierde menos, NO gana»: −0,013 R y −0,028 R frente a −0,12 R.
- **Comprueba:**
  - si las reglas v4 se eligieron y se evaluaron con los mismos datos (sobreajuste). Si es así, la mejora medida está
    inflada; dilo con cifras;
  - que la cuenta agresiva sigue sin poder tocar la cuenta del bot ni operar en real.

### 3. Fase 3 aplicada (29/11, decisión de Roberto): CP-E04, E05, E12 y E09

- **Pedido:** «Aplícalas» (E04, E05 y E12). E09: «si va perdiendo y no aporta, sí».
- **Hecho:**
  - **CP-E04** (commit `ea9447b`, `bot.procesar_candidatas`): la memoria por vecinos ya no veta ni reduce el tamaño;
    solo mide (`plan["aprendizaje"]`).
  - **CP-E05:** `estrategia.factor_capital` ya no «relaja» tras horas sin operar. Se quitaron
    `horas_sin_operar_para_relajar`, `factor_relajado` y `aprendizaje.r_minimo_relajado`.
  - **CP-E12:** `gestion_capital.objetivo_diario_pct` = 0.
  - **CP-E09** (commit `b7e2dbb`): `mercado.liquidaciones.activo` = false. Las cifras que lo justifican son: sombra
    +0,006 R en 141, laboratorio −0,039 R y auditoría −0,07 R.
- **Comprueba:**
  - que no quedan restos de la relajación, en código, configuración, panel ni pruebas;
  - que la memoria sigue midiendo;
  - que las cifras de E09 están en los registros, con su ruta.
  - **Efecto esperado:** operaciones más grandes en simulado (tamaño entero según el 3 % de riesgo de `config.json`). Mira si alguna
    combinación puede superar los límites de riesgo abierto o de posiciones.

### 4. Carry de funding dentro del bot (29/11, «dedícale más trabajo e intégralo»)

- **Hecho** (commit `dcc995b`):
  - **Hilo:** `carry.motor.HiloCarry` corre como hilo del bot (`bot.iniciar_carry`) solo si se cumplen las tres
    condiciones: modo simulado, `carry.activa` y `carry.en_bot`.
  - **Bloqueo y parada:** toma `carry.lock`; si otro proceso lo tiene, reintenta cada 600 s. Se para con `bot.parar`.
  - **Ledger:** los eventos `carry_apertura`, `carry_funding`, `carry_cierre` y `carry_alerta` van al ledger con
    `trade_id` None y origen «simulado». `ledger.operaciones()` los ignora. Las claves reservadas se renombran con el
    prefijo `carry_`.
  - **Promoción** (`promocion.huella_carry` / `estado_carry`): etapas «paper» y «apta_revision». `aprobar("carry")`
    lanza un error y `autorizada_real("carry")` devuelve False siempre.
  - **Configuración:** bloque `carry` en `config.json` y `configuracion.DEFECTOS`. `carry_config.json` solo vale si
    falta el bloque. `carry` está en `CONFIG_SIN_EFECTO`.
  - **Scripts:** el lanzador de Windows y los scripts de VPS ya no lanzan `-m carry.motor` como proceso aparte.
  - **Pruebas:** 20 nuevas en `tests/test_carry_integracion.py`.
- **Comprueba con especial cuidado:**
  - **Concurrencia:** el hilo del carry escribe en el ledger (`ledger.registrar`) a la vez que el bucle principal.
    ¿Es seguro con hilos? ¿Puede intercalar líneas, perder escrituras o romper el JSONL?
  - **Fallos del hilo:** que un error del hilo no pueda tumbar ni bloquear el bot (excepciones, esperas largas, el
    bloqueo).
  - **Real:** que no existe ningún camino por el que el carry opere en real. Busca llamadas a `/exchange` o al Ejecutor
    desde `carry/`.
  - **Huellas:** que la huella del carry no cambia la de las estrategias y que el cambio de huella invalida sus cierres
    anteriores.

### 5. Fusión en `main` y subida a GitHub

- **Hecho:**
  - ramas revisadas y `main` avanzado sin conflictos;
  - commits `7e7f961` (fase 5 y prompt de Codex) y `d22281d` (instantánea de datos y estado);
  - Claude dice que no subió `.env` ni claves y que buscó claves hexadecimales de 64 caracteres sin encontrar ninguna.
- **Comprueba:** repite tú esa búsqueda de secretos en el historial (`git log -p`), no solo en el último commit:
  - claves hexadecimales;
  - `PRIVATE`, `SECRET`, `TOKEN` y `PASSWORD` con valor;
  - URLs con credenciales.

### 6. Fase 5: estudios V01, V02 y V05 (solo informan, no se cambió nada)

- **Hecho:**
  - **Archivos:** informe en `audit/fase5/ESTUDIOS_FASE5.md`, script en `audit/fase5/estudios_fase5.py` y
    resultados en `audit/fase5/resultados_2026-11-29.json`.
  - **Datos:** los del laboratorio del 29/11 (`datos_lab_versiones/lab-20261129T030001Z.json.gz`), solo fuera de
    muestra (13/12/2022–31/12/2025) y sin tocar el holdout.
  - **V02** (cartera de funding como se opera): −0,036 R por pata (t −0,8). Los cortos dan −0,122 R (t −2,2). El
    65 % de las carteras al azar lo hace igual o mejor.
  - **V01** (cartera neutral de fuerza): +0,035 R (t 0,58), sin ventaja.
  - **V05** (ablación de filtros):
    - el régimen de BTC acierta en ruptura: lo que quita da −0,168 R, t −2,2;
    - el filtro de volatilidad extrema quita rupturas que ganan: +0,447 R en 63 casos, t 3,4. Es una aproximación
      con velas de 4 h, y el bot mira la de 1 h;
    - el filtro de persecución no se pudo simular.
- **Comprueba:**
  - repite al menos un estudio (`python audit/fase5/estudios_fase5.py . salida.json`, unos 25 min) y compara las
    cifras;
  - que no hay datos del futuro (lookahead) en la selección de monedas, el stop o el cierre;
  - que el holdout no se usó;
  - si las conclusiones aguantan la corrección por comparaciones múltiples;
  - si la aproximación del filtro de volatilidad es razonable.

### 7. Prompt para Codex (`PROMPT_CODEX.md`)

- **Comprueba:** que es coherente con las reglas de seguridad y que no da permisos que no debe.

### 8. Reinicio del bot (29/11, 16:51 hora local, pedido por Roberto: «Arranca tú el INICIAR.bat, yo no puedo»)

- **Por qué hacía falta:** `bot.aplicar_config_nueva` rechaza desde el panel cualquier cambio de `modo`, `red`, `real`
  o `piloto_real`. CP-M08 cambia `piloto_real`, así que los cambios de hoy solo entraban con un arranque nuevo.
- **Cómo se hizo:**
  1. Se comprobó que el modo es simulado, que `bot.py --validar-config` devuelve 0 y que HEAD = `origin/main`.
  2. Se envió Ctrl+C a la consola del bot viejo (script con `AttachConsole` y `GenerateConsoleCtrlEvent`). En
     `bot.log` consta el apagado ordenado: «Señal 2 recibida: apagado ordenado».
  3. Se cerraron a la fuerza (`Stop-Process -Force`):
     - el lanzador viejo, que llevaba en marcha desde el 07/11;
     - el proceso suelto `-m carry.motor` del 19/11, que no tenía posiciones y tenía 200 $.
  4. Se abrió `INICIAR.bat` en una ventana nueva.
- **Resultado en `bot.log`:**
  - «Bot en marcha · SIMULADO · valor 260.85 USD» y «Carry de funding SIMULADO en marcha dentro del bot»;
  - las posiciones siguen con `stop_verificado` true;
  - `panel_datos.carry` muestra estado activo, etapa «paper» y `config_desde` config.json.
- **Puntos dudosos que debes juzgar:**
  - **¿Se saltó una barrera?** La barrera de `piloto_real` pide un «arranque manual». Lo hizo Claude, por petición
    expresa de Roberto en el chat. ¿Debería esa barrera exigir algo más que «alguien arranca el bot», por ejemplo una
    confirmación local? Ya pasó algo parecido el 19/11 (ver «Incidencia 19/11» en `CLAUDE.md`).
  - **El carry viejo:** se mató sin apagado ordenado. Comprueba que `papel_carry.json`, `papel_spot.json` y
    `carry_estado.json` están enteros.
  - **La cuenta agresiva:** el lanzador nuevo intenta abrir otra (`-m agresiva.motor`). Confirma que `agresiva.lock`
    impide que haya dos y que sigue funcionando la del 29/11 a las 13:31.

### 9. Réplica del piloto real (29/11, «sí, hazlo»)

- **Pedido:** medir aparte, dentro del simulado, lo que habría operado el piloto real. Real y simulado no son iguales
  a propósito:
  - el real solo opera BTC, ETH y SOL, con 1 % por operación, 3 % abierto, 3 posiciones, 2× de apalancamiento, freno
    al perder un 3 % en el día y parada a −46 $;
  - en real solo existen las estrategias promovidas y no existe la exploración.

  Por eso el resultado del simulado no predice el del real.
- **Hecho:** `replica_piloto.py` (clasificado «sin efecto»), `panel.resumen_piloto` y `/api/piloto`, pestaña
  «Piloto real» en Operaciones (`panel_web/assets/js/vistas/operaciones.js`) y 16 pruebas en
  `tests/test_replica_piloto.py`.
- **Tres niveles:**
  1. solo los mercados del piloto;
  2. además, los límites del real, recorriendo las operaciones en orden de apertura y escalando a
     `capital_max_usd`;
  3. además, solo las vías `cerebro` y `memoria` y las estrategias en `real_habilitado` (sacadas de
     `panel_datos.estrategias`, donde el bot ya validó la huella).
- **Comprueba:**
  - **Límites:** que son los mismos que aplica `riesgo.limites_efectivos` en real, sin olvidar ninguno. Por ejemplo,
    el máximo del mismo lado o la exposición beta: ¿deberían estar?
  - **Recorrido:** que el freno del día y la parada por pérdida máxima siguen las reglas del bot (bordes, día UTC
    frente a día local, solo pérdidas realizadas).
  - **Apalancamiento:** que la reducción coincide con lo que haría el dimensionado real.
  - **Sin efecto:** que no hay ninguna ruta por la que el módulo influya en una decisión.
  - **Panel:** que la vista no usa `innerHTML`, ni estilos en línea, ni `onclick` con datos.

## Instrucciones para revisar el código

1. **Pruebas.** En un entorno limpio (Python 3.12, `pip install -r requirements-bloqueado.txt`):
   `python -m unittest discover -s tests -t .`. Deben pasar **968**. Si falla algo, copia la salida. Comprueba
   además que las pruebas no salen a la red (`tests/__init__.py`).
2. **Pruebas que no prueban.** En las pruebas nuevas, sobre todo `tests/test_carry_integracion.py`, mira si prueban de
   verdad lo que dicen o si pasarían igual con el código roto. Prueba a romper el código a mano: quita una condición
   y mira si alguna prueba falla.
3. **Barreras de real.** Revisa todas las rutas que podrían llegar a una orden real o saltarse una barrera:
   - `promocion.autorizada_real`, `piloto_real` y `riesgo.TECHOS_REAL`;
   - `bot.mercado_en_piloto`;
   - los comandos del panel y Telegram;
   - `campana_testnet.py`;
   - el hilo del carry.
4. **Concurrencia.** Revisa los hilos del bot (descarga de velas, carry, vigilancia de cuelgue, latido) y su acceso
   compartido al estado, al ledger y a los JSON:
   - ¿las escrituras son atómicas?
   - ¿cada `*.lock` se libera si el proceso muere?
5. **Contabilidad.** Comprueba que cuadran `ledger.operaciones()`, `papel.json`, `panel_datos.json` y
   `conciliacion_pnl.py`, y que los eventos `carry_*` no se cuelan en las operaciones del bot.
6. **Coherencia de la configuración.**
   - Lo que se quitó (E05) ya no aparece en `configuracion.DEFECTOS`, ni en la validación ni en el panel.
   - Las claves nuevas están validadas.
   - `promocion.ARCHIVOS_CODIGO`, `ARCHIVOS_SIN_EFECTO` y `CONFIG_SIN_EFECTO` están bien clasificados.
7. **Documentación frente a código.** Cada afirmación de `CLAUDE.md` sobre estos dos días tiene que ser cierta en el
   código. Señala las que no lo sean.

## Entregables

- `revision_analista/INFORME.md`, en español, con estas partes:
  1. **Veredicto** en media página: ¿el trabajo es correcto y hace lo que pidió Roberto?
  2. **Tabla por tarea** (1 a 9): correcto / con fallos / no comprobado, con su motivo.
  3. **Hallazgos** ordenados por gravedad (crítica, alta, media, baja). Para cada uno: archivo:línea, qué pasa, cómo
     reproducirlo, impacto y propuesta.
  4. **Lo que no pudiste comprobar**, y por qué.
  5. **Preguntas para Roberto**: decisiones que le tocan a él.
- Para cada hallazgo crítico o alto, una prueba que falle y lo demuestre (en `tests/`, sin red), en la rama
  `revision/analista`.
