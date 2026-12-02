# Revisión independiente de P13 y de los cambios posteriores (analista, 01/12/2026)

## Datos de la revisión

- **Código revisado:** `ed44974..f371947` en `main`. El encargo y el prompt están en `3e3317b` y `c556647`.
- **Rama de esta revisión:** `revision/p13`, desde `main` en `c556647`. Contiene:
  - `tests/test_revision_p13.py`: 12 pruebas de reproducción, marcadas `expectedFailure`;
  - este informe.
  - No se ha tocado código de producción ni se ha fusionado nada.
- **Entorno:** Linux, Python 3.12, venv con `requirements-bloqueado.txt`.
  - Sin `.env` y sin red durante las pruebas.
  - No se ha enviado ninguna orden ni se ha llamado a `/exchange`.
  - No se ha cambiado `modo`, `piloto_real`, `TECHOS_REAL` ni ninguna promoción.
- **Límites de esta revisión:**
  - **AI Central Brain no estaba disponible.** El conector `ai-central-brain` de esta sesión no arrancó: apunta a
    `C:/Program Files/nodejs/node.exe` del PC de Roberto. No he podido leer ni actualizar R-P13, P13, los checkpoints
    ni las ADR. La sección 6 lo detalla y trae el texto listo para registrar.
  - **El estado vivo tampoco se ha podido ver.** La carpeta viva está en el PC de Windows. Los datos que uso son los del
    repositorio:
    - `aprendizaje.json`, `registro/ledger.jsonl` y `registro/agresiva.jsonl`: commit `d22281d`, 29/11;
    - `papel_carry.json`: commit `82ba6e7`, 24/11.
  - No he podido verificar las cifras del estado vivo del encargo (§3: 23 eventos, 19 participantes en SOMBRA y 2 en
    SIMULADO_EXPERIMENTAL, 275,50 USD).

### Resultados reproducidos

| Comando | Resultado |
|---|---|
| `python -m unittest discover -s tests -t .` (`main`, caché limpia) | `Ran 1269 tests … OK` |
| `python tests/mutaciones.py` | `28 de 28 detectadas` |
| La misma batería **justo después** de `mutaciones.py` | `FAILED (failures=1)`: `H3ExtremoAExtremo` (ver A-10) |
| `python bot.py --validar-config` | Configuración válida. Política `liga-puertas v1`, hash `9679249228127fd2`. Niveles 0,25 / 0,5 / 1 %, 2x |
| `python liga.py` (datos del repositorio) | 21 participantes. No escribe nada (`git status` limpio) |
| `python manual.py` | `CONFIGURACION_EFECTIVA.md` sale idéntico |
| Rama `revision/p13` | `Ran 1281 tests … OK (expected failures=12)` |

## 1. Veredicto global: **aceptable con correcciones**

**Lo que está bien hecho:**

- **Ninguna ruta lleva a testnet ni a real.**
  - Doble barrera: `TRANSICIONES_AUTOMATICAS` y `transicion_automatica` en `estados_estrategia.py:132-141`.
  - En real, el nivel de la liga no cuenta (`estado_efectivo`, `estados_estrategia.py:159-162`).
  - Las archivadas siguen en RECHAZADO pase lo que pase.
  - Los selectores y las ballenas no son promocionables.
  - Ningún comando del panel toca la liga: `/api/liga` es solo GET.
- **La sombra no toca el capital** (pruebas 1–4 y contaminación).
- **La agresiva queda fuera de la cuenta principal.**
- **El carry tiene su propia puerta.**
- **El versionado es inmutable.**
- **Las correcciones H1–H4 son correctas** (sección 4).

**Por qué no es «aceptable» sin más:**

1. **A-10 (alta).** La herramienta oficial de mutaciones puede dejar **activa** una mutación ya restaurada, mediante
   el bytecode en caché. Me pasó en esta revisión: tras `python tests/mutaciones.py`, `bot.py` seguía ejecutándose con
   `max(` en vez de `min(` en el tope de riesgo de los niveles de la liga, y la batería pasó de OK a 1 fallo. Si
   alguien ejecuta ese script en la carpeta viva, el bot puede arrancar con una barrera rota sin que nada lo diga.
2. **La puerta de promoción mide peor de lo que parece:**
   - para las direccionales, la única referencia es «no operar», así que el uplift es el mismo R medio (A-02, amplía
     H5);
   - la «regla base» de la agresiva es la misma señal con otro tamaño (A-03);
   - el DSR usa un recuento de variantes distinto del que fijó Roberto (A-04).

   En la práctica:
   - **Direccionales:** las puertas son más **difíciles** por el DSR (con 1 098 variantes, la condición equivale a
     exigir ≈ 0,69 R de media frente a los 0,10 R escritos), pero sin un control de mercado (beta).
   - **Agresiva:** su puerta la decide el ruido de las comisiones.
3. **Robustez operativa:**
   - un reloj adelantado puede caducar versiones para siempre y congelar la liga (A-01);
   - lo que `aprendizaje.py` archiva desaparece de la muestra de la liga (A-11).

**Riesgo hoy:** ninguna estrategia está en un nivel simulado, así que ningún hallazgo mueve dinero ficticio ahora
mismo. Sí afectan a lo que la liga hará cuando haya muestra, y A-10 afecta a la fiabilidad de las propias pruebas.

## 2. Matriz de requisitos (REQUISITOS_P13.md)

Leyenda: ✅ cumple · 🟡 parcial · ❌ no cumple.

| § | Requisito | Estado | Evidencia o motivo |
|---|---|---|---|
| 3 | Preparación | 🟡 | Base 1202 sobre `7f9abef`, no `ed44974` (desviación documentada en `RESUMEN_P13.md:141`). Brain: no verificable |
| 4 | Flujo de estados; nada automático a testnet o real | ✅ | `estados_estrategia.py:84-97,132-141`. `CANDIDATA_TESTNET` es solo una etiqueta (`liga.py:754-760`): cumple el espíritu del §4. `SIMULADO_APROBADO` viene del §15 |
| 5 | Todas las familias; nada retirado vuelve | ✅ | `liga.catalogo` (`liga.py:90-177`): 21 participantes. Lo retirado, solo offline (`liga.py:51-52,109`) |
| 6 | Registro canónico | 🟡 | Campos en `liga.py:409-434`. El riesgo permitido va dentro de la política (no como campo propio). Una versión activa por participante ✓ |
| 7 | Versionado inmutable | ✅ / 🟡 | `Liga.registrar` (`liga.py:403-440`). Granularidad muy gruesa (H7): incluye `bot.py`, `riesgo.py` y `papel.py` |
| 8 | Evaluador común e invariantes | 🟡 | `liga_metricas.py:18-104`. `benchmark` siempre `None` (`:70,102`). Invariantes de contaminación ✓ |
| 9 | Referencias obligatorias | ❌ | Direccional: solo «no operar» (`liga.py:128`); faltan «todas las señales», regla sencilla, campeona y mercado (A-02 / H5). Agresiva: gemela ≈ ella misma (A-03). Cerebro: aceptar y rechazar todo ✓; media por estrategia y regla por régimen ✗ |
| 10 | Métricas | 🟡 | `liga_metricas.metricas`, casi todo calculado. Faltan los errores operativos como métrica. PBO «no procede» |
| 11 | Puertas versionadas, con hash, cerradas por defecto | ✅ | `liga_politica.py:17-19,119-138`; copia congelada en el prerregistro |
| 12 | Puerta 1 h / 4 h | 🟡 | Umbrales del §12 en `liga_politica.py:35-48`. Pero el uplift repite el R medio (A-02), el DSR usa 1 098 variantes (A-04) y «congelada» siempre se cumple (`liga.py:615`) |
| 13 | Agresiva | 🟡 | Separación ✓ (pruebas 18–21). Historia, forward y versión actual por separado ✓. La «regla base» no lo es (A-03). Una discrepancia de la principal la bloquea (A-06) |
| 14 | Carry | 🟡 | Puerta por oportunidad: `carry/politica.py` ✓. Ciclos ✓. Funding previsto frente a realizado ✓. Base de salida y fills parciales, no. «Comprable» sin `aptas` = verdadero (`carry/motor.py:347`) |
| 15 | Riesgo por nivel | 🟡 | Topes: `liga_politica.py:22-29`, `bot.py:1043-1049`, `bot.py:2185-2204` ✓. Pero el §15 pide para PROBATORIO un «ledger simulado separado», y opera en la cuenta y el ledger principales con la marca `nivel_liga` |
| 16 | Degradación | 🟡 | Ventana, mínimo, histéresis y enfriamiento ✓ (`liga.py:733-749,774-801`). CADUCADA no tiene salida (A-01). Incidencias sin estrategia no bloquean (A-05) |
| 17 | Idempotencia, lock, atomicidad, recuperación, reloj | 🟡 | IDs estables, `.bak`, fsync y recuperación ✓. Reloj: solo hacia atrás (A-01). `nueva_version` se duplica tras un corte (A-09) |
| 18 | Panel | 🟡 | `liga.js` sin `innerHTML`, estilos en línea ni comandos ✓. Los selectores aparentan estar cerca de la puerta (A-07). Orden con R = 0 (A-08) |
| 19 | Informe y veredicto sin LLM | 🟡 | `veredicto.informe_liga`, en `/api/liga`. No está en `veredicto.evaluar` ni en la vista Objetivo |
| 20 | 35 pruebas y mutaciones | 🟡 | Las 35 existen. La 27 y la 27b son textuales (débiles). La fixture de la agresiva inventa 0,1 R de diferencia con la gemela (`tests/test_liga.py:351`). La herramienta de mutaciones tiene A-10 |
| 21 | Migración no destructiva | ✅ | Nada nace promovido; la historia de las offline no es promocionable |
| 22 | Configuración y validación cruzada | ✅ | `liga_politica.validar` (`:159-231`), `--validar-config` |
| 23 | Documentación | 🟡 | Notas de la decisión de Roberto en `auditoria_externa/*` ✓. `CLAUDE.md:771` dice «24 de 24» (son 28) y `RESUMEN_P13.md:142` dice 1248 pruebas (son 1269) |
| 24 | Commits y secuencia | 🟡 | Pequeños y ordenados. Pero `e972ada` no pasa sus propias pruebas por sí solo (A-12) |
| 25 | Brain | — | No verificable desde esta sesión (sección 6) |
| 26 | Definición de terminado | 🟡 | Ver sección 6: P13 DONE con reservas. «No se ha tocado el bot vivo ni fusionado» no se cumple, aunque Roberto lo autorizó después de forma expresa |
| 27 | Entrega final | ✅ | `RESUMEN_P13.md`, `ENCARGO_ANALISTA.md` |
| Post 1–4 | Fusión, agresiva en el panel, v5 sin `retroceso_15m`, Experimentos en el móvil | ✅ | `ddc6537`, `7720302` (riesgo de la agresiva sin cambiar), `d1778a3` (`index.html`: Salud → `#/mas`) |

## 3. Hallazgos nuevos

Cada hallazgo tiene una prueba en `tests/test_revision_p13.py`. La prueba afirma el comportamiento correcto y está
marcada `expectedFailure`; todas fallan hoy por el motivo descrito (comprobado quitando la marca).

### Alta

**A-10. `tests/mutaciones.py` puede dejar cargándose el bytecode de una mutación ya restaurada.**

- **Dónde:** `tests/mutaciones.py:105-113`.
- **Mecanismo:**
  - el script escribe el archivo mutado;
  - el subproceso de pruebas guarda `__pycache__/*.pyc` del código mutado;
  - el script restaura el original.
- **El fallo:** Python da por válido un `.pyc` si coinciden el segundo de modificación y el tamaño del fuente. La
  mutación `min(` → `max(` en `bot.py:1046` tiene la misma longitud, y la restauración cayó en el mismo segundo:
  - caché escrita a las 20:05:20.853;
  - fuente restaurado a las 20:05:20.977.
- **Consecuencia:**
  - todas las ejecuciones siguientes cargaban `max(`: el desensamblado de la caché muestra `LOAD_GLOBAL max` en la
    línea 1046;
  - el riesgo de los niveles de la liga quedaba **sin recortar**: 9,95 USD frente a 2,50 en `H3ExtremoAExtremo`;
  - al borrar esa caché, la prueba vuelve a pasar.
- **Cómo reproducir:** `MutacionesDejanBytecodeMutado` lo hace en una carpeta temporal; falla en el 1.er intento en 3
  de 3 ejecuciones. Hoy solo esa mutación tiene la misma longitud, pero cualquier mutación futura de igual longitud
  quedaría expuesta igual.
- **Impacto:**
  - la cifra «1269 OK» depende del orden: es cierta antes de las mutaciones y falsa justo después;
  - el uso documentado del script es «desde la raíz del repositorio», y si eso se hace en la carpeta viva, el bot
    arrancará con la barrera rota (en simulado, el riesgo general en vez del 0,25 %).
- **Corrección propuesta:**
  - lanzar el subproceso con `-B` o con `PYTHONDONTWRITEBYTECODE=1`;
  - y, tras restaurar, borrar el `.pyc` del archivo (`importlib.util.cache_from_source`) o forzar con `os.utime` un
    mtime distinto;
  - o, mejor, mutar en una copia del repositorio y no en la carpeta de trabajo.
- **Acción inmediata para Roberto:** si `tests/mutaciones.py` se ha ejecutado alguna vez en la carpeta viva, borrar
  sus `__pycache__` (no son datos) antes del próximo arranque. No lo he podido comprobar desde aquí.

### Media

**A-01. Un reloj adelantado caduca versiones para siempre y congela la liga.**

- **Dónde:** `liga.py:476-479` (solo rechaza el reloj hacia atrás), `liga.py:728-732` (caducidad) y
  `estados_estrategia.py:94` (`CADUCADA: ()`).
- **Qué pasa:** basta una pasada con el reloj adelantado (NTP mal ajustado, una VM que se reanuda, un cambio manual):
  - si el salto supera los 365 días, todas las versiones pasan a CADUCADA, y no hay salida automática ni manual;
  - deja `ultima_evaluacion_ts` en el futuro, y todas las pasadas con la hora buena se rechazan («reloj hacia atrás»)
    hasta que el reloj real la alcanza: durante ese tiempo no hay bloqueos ni degradaciones, aunque haya estrategias
    operando en PROBATORIO;
  - el salto infla también `dias_naturales` (`liga_metricas.py:146`).
- **Cómo reproducir:** `RelojAdelantado` (2 pruebas).
- **Corrección propuesta:**
  - rechazar `ahora > reloj del sistema + tolerancia` y, si llega, no persistir `ultima_evaluacion_ts`;
  - comparar con la última vela o evento recibido;
  - dar a CADUCADA una salida hacia SOMBRA con muestra nueva, o permitir renovar la versión sin cambiar la huella.

**A-02. La referencia direccional es «no operar»: el uplift es el mismo R medio (amplía y confirma H5).**

- **Dónde:** `liga.py:128,551-555` y `liga_metricas.py:158-159`.
- **Qué pasa:**
  - `uplift_medio == r_neto_medio` (0,22 = 0,22 en la prueba), así que las condiciones «uplift > 0» e «IC del uplift»
    repiten las de R e IC;
  - `referencias.py:17-28` ya calcula «todas_validas» y «regla_simple» (régimen de BTC), y `validacion.py:557-637`
    calcula el exceso frente al universo en el mismo lado (CP-A01) para el laboratorio, pero la liga no usa nada de
    eso.
- **Impacto:** una estrategia que solo recoge la tendencia del mercado (beta) puede superar la puerta. La auditoría ya
  midió que el exceso del bot frente al mercado no es significativo (+0,40 %, t 0,53;
  `auditoria_independiente/experimentos/forense_ledger_resultado.json`).
- **Cómo reproducir:** `ReferenciaDireccional`.
- **Corrección propuesta:** referencia por defecto para las direccionales = exceso frente al universo equiponderado en
  el mismo lado y ventana (CP-A01), y además «regla_simple» y la campeona de la familia, todo emparejado. Que la puerta
  exija el IC del uplift frente a la referencia de mercado.

**A-03. La «regla base» de la agresiva (la gemela) es la misma señal: su uplift es ≈ 0 por construcción.**

- **Dónde:** `liga.py:169,510-515` y `agresiva/logica.py:18,266-270`. La gemela es la misma señal con 2 % de riesgo y
  hasta 5x.
- **Datos:** en `registro/agresiva.jsonl` del repositorio hay 60 cierres. La diferencia de R por señal entre agresiva
  y gemela es de 0,0003 R de media, con una desviación de 0,0034 R; 29 cierres son idénticos.
- **Qué pasa:** con piernas idénticas, el IC del uplift es `[0,0, 0,0]` y la condición falla siempre. Con diferencias
  de céntimos, la decide el ruido de las comisiones. La prueba 20 de `tests/test_liga.py` solo pasa porque su fixture
  fabrica una gemela con 0,1 R menos por señal (`tests/test_liga.py:351`), algo que no existe en los datos reales.
- **Cómo reproducir:** `AgresivaGemelaIdentica`: R medio +0,5 y aun así falla `uplift_ic`.
- **Corrección propuesta:** una referencia de verdad, que debe decidir Roberto. Por ejemplo, la misma regla sin el
  filtro de stop ≥ 2 %, todas las señales de la regla sin `excluir_regla_lado`, o el universo en el mismo lado. Y una
  fixture con datos realistas.

**A-04. El DSR de la liga usa 1 098 variantes, no el listón por familias que fijó Roberto (27).**

- **Dónde:** `bot.py:2163-2168` (`RegistroVariantes.total()` para todas las direccionales). En cambio:
  - el laboratorio usa `efectivas()` (`laboratorio.py:1459,1645`);
  - el panel también (`bot.py:2027-2028`);
  - y `CLAUDE.md` lo documenta como decisión del 19/11.
- **Cifras:** con 60 operaciones y 1 R de desviación, el DSR ≥ 0,95 exige un R medio de unos:
  - 0,23 R con 1 variante;
  - 0,51 R con 27;
  - 0,69 R con 1 098 (calculado con `validacion.deflated_sharpe` sobre una serie estandarizada).
- **Impacto:** la puerta escrita es «+0,10 R»; la real, ≈ 0,7 R. No es un riesgo, pero hace la autopromoción casi
  inalcanzable, y es incoherente con el laboratorio. Los selectores y la derivada por régimen heredan 1 o el del padre.
- **Cómo reproducir:** `VariantesDelDsr` (1098 != 27).
- **Corrección propuesta:** usar `efectivas()`, o el recuento de la familia, y documentar la decisión. **No es rebajar
  la puerta:** es aplicar la regla ya aprobada. Decide Roberto.

**A-11. Lo que `aprendizaje.py` archiva desaparece de la muestra de la liga.**

- **Dónde:**
  - `aprendizaje.py:29,129-139`: más de 5 000 registros se pasan a `aprendizaje_archivo.jsonl`;
  - la liga solo lee `memoria.datos["registros"]` (`bot.py:2218`) o `aprendizaje.json`
    (`liga.fuentes_desde_disco`, `liga.py:933`).
- **Ritmo (estimación):** antes de P13, 942 registros en 37 días y unas 73 señales al día (`registro/ledger.jsonl`, 7
  días hasta el 29/11). Con una sombra por estrategia y las archivadas también en sombra, se puede llegar a 5 000 en
  pocos meses; es una estimación sin medir.
- **Impacto:** una muestra larga (45 días o más por puerta y varias puertas seguidas) pierde sus operaciones antiguas.
  `n_cerradas` puede **bajar** y el informe offline deja de reproducir lo que se evaluó.
- **Cómo reproducir:** `MuestraRecortadaPorElArchivo`, con el tope bajado a 50: 50 en vez de 90.
- **Corrección propuesta:** que la liga lea también `aprendizaje_archivo.jsonl`, o que guarde su propia copia de las
  propuestas de cada versión (`registro/liga_propuestas.jsonl`).

### Baja

- **A-05. Las incidencias sin estrategia no bloquean a nadie.**
  - `liga.py:258` las guarda bajo «?».
  - `contar_incidencias` se describe como «cerrado por defecto», pero una huérfana o un error de stop sin estrategia no
    afecta a ningún nivel.
  - Propuesta: que bloquee todos los niveles simulados hasta revisarlo, con la misma idea que H1 plantea como
    «bloqueo global».
  - Prueba: `IncidenciaSinEstrategia`.
- **A-06. Una discrepancia de la cuenta principal bloquea la agresiva y el carry.**
  - `liga.py:689-690`. La conciliación de 24 h de la principal (`bot.py:2133`) bloquea a todas, también a las cuentas
    independientes, con 7 días de enfriamiento.
  - Propuesta: aplicar `discrepancia_global` solo a la familia direccional.
  - Prueba: `DiscrepanciaPrincipalYCuentasAparte`.
- **A-07. Los selectores aparentan estar a un paso de la puerta.**
  - `liga.py:662-664,677-682`. Una familia sin puertas sale con `siguiente = SIMULADO_PROBATORIO` y «le falta 1 de 5».
  - Con los datos del repositorio, `python liga.py` muestra así a `exploracion_amplia` (118 cierres, +0,31 R),
    `cerebro_4h`, `cerebro_1h` y `memoria`.
  - Es justo la duda del §18: «¿induce a error?». Sí.
  - Propuesta: `siguiente = None` y «sin puerta (decisión de Roberto)».
  - Prueba: `SelectoresSinPuerta`.
- **A-08. Un R medio de 0,0 se ordena como −99.**
  - `liga.py:886`: `-(r or -99)`.
  - Prueba: `OrdenConRCero`.
- **A-09. Un corte entre `registrar` y `guardar` duplica `nueva_version`.**
  - `liga.py:333-341` no recupera ese tipo de evento.
  - Propuesta: añadir los IDs de todos los tipos a `eventos_aplicados` en la recuperación.
  - Prueba: `EventoNuevaVersionDuplicado`.
- **A-12. `e972ada` no pasa sus propias pruebas.**
  - Incluye `H4SincroniaCarry`, pero el código de H4 llega en `f371947`.
  - En `e972ada` solo: `Ran 14 tests … FAILED (failures=2)`.
  - Dificulta `git bisect`. Sin efecto hoy.
- **A-13. Documentación desfasada.**
  - `CLAUDE.md:771` («24 de 24»).
  - `RESUMEN_P13.md:142` (1248 pruebas).
  - El texto fijo de la tarjeta de Inicio («120 días»).
- **A-14. «Comprable» abierto por defecto.**
  - `carry/motor.py:347`: `… or {coin: 1}`. Si `aptas` está vacío, la moneda cuenta como comprable.
  - Hoy no llega a pasar, porque sin aptas no hay oportunidades.
- **A-15. Condiciones y pruebas que no pueden fallar.**
  - «congelada» siempre se cumple (`liga.py:615`).
  - La prueba 27 solo mira nombres de comandos y la 27b busca texto en el fuente.
  - La prueba 35 no comprueba qué recuento pasa el bot (lo cubre A-04).

## 4. Evaluación de H1–H11

| H | Evaluación | Detalle |
|---|---|---|
| **H1** | **Corrección correcta y completa** en lo que pide | Ver detalle debajo de la tabla |
| **H2** | **Correcta** | Ver detalle debajo de la tabla |
| **H3** | **Correcta, con cobertura parcial** | La prueba de extremo a extremo sí demuestra el 0,25 % y 2x, el cupo de 1 y el real. No prueba el agregado del 0,5 % entre dos probatorias ni el 3 % total (la lógica, `bot.py:2196-2203`, es correcta por lectura). Las posiciones previas sin `nivel_liga` no cuentan en el agregado de la liga, pero sí en los límites generales: razonable. **Ojo:** esta prueba es la que falla con A-10 |
| **H4** | **Correcta** | Ver detalle debajo de la tabla |
| **H5** | **Confirmado y más grave** | Ver A-02. Para las direccionales no hay ninguna referencia del §9 salvo «no operar», y no hay control de mercado. Para la agresiva, A-03 |
| **H6** | **Confirmado** | Ver detalle debajo de la tabla |
| **H7** | **Confirmado; es la principal amenaza a la utilidad de la liga** | Entre el 24/11 y el 01/12, el código material direccional cambió **6 de 8 días**, en 44 commits (`git log -- liga.CODIGO_DIRECCIONAL`). A ese ritmo ninguna versión llega a 45 días: la liga sería segura pero inútil. Propuesta: separar la huella por estrategia (su módulo de señales, salida y costes) del código común, y versionar `bot.py` solo con un hash de las funciones que afectan a la sombra |
| **H8** | **Confirmado, menor** | Con el ledger del repositorio (4,7 MB, 7 483 eventos): 0,21 s de lectura, 1,1 s de evaluación y tabla de 135 KB. Crece de forma lineal |
| **H9** | **Confirmado** | Ver detalle debajo de la tabla |
| **H10** | **Matizado** | Ver detalle debajo de la tabla |
| **H11** | **Lado del repositorio: correcto. Lado del Brain: no verificable** | Ver detalle debajo de la tabla |

**H1.**

- `contar_incidencias` (`liga.py:273-281`) cuenta desde el inicio de la muestra o del nivel.
- Una incidencia sin hora cuenta siempre.
- `_epoch` lee bien las horas del ledger (ISO con «Z»).
- `cerrada_ts` de una huérfana es la hora del cierre contable, una fecha prudente.

Respuestas a las preguntas del encargo:

- Que una huérfana de la versión anterior no cuente para la nueva es correcto.
- Que lo de antes de entrar en un nivel no cuente para su integridad es correcto.
- Un bloqueo global, sí, pero para lo **no atribuible** (A-05).
- La ventana es «desde el nivel», no móvil: 3 fallos en 6 meses en PROBATORIO también bloquean. Es aceptable.

**H2.**

- Los estados `rechazada`, `error` y `fallida` coinciden con lo que se escribe; en el ledger del repositorio hay 1
  `rechazada` (`retroceso_1h`, 23/11).
- Las acciones de stop que busca la liga (`ausente_o_incorrecto`, `fallo`, `no_verificado`, `no_enviado`) coinciden
  con `gestor.py:742-841`.
- `cruzado` y `disparado_parcial` no cuentan. Es defendible (son cierres de protección), pero conviene contarlos como
  aviso.
- Un umbral de 3 es razonable.

**H4.**

- Con `time` en `l2Book`, mide la hora del exchange.
- Sin él, usa la hora de lectura: las dos lecturas en serie siempre dan unos segundos de desfase, y la edad se mide
  frente al `ahora` de la pasada, así que la condición casi siempre se cumple.
- 120 s y 300 s son razonables para el carry. Mejor exigir `time` del exchange y, sin él, solo aviso.
- Ver A-14.

**H6.**

- `hay_sombra_abierta(..., modulo)` (`aprendizaje.py:188-193`) permite varias sombras por moneda y lado, y las
  archivadas llegan a sombra. Cambia la población de:
  - `Memoria.probador`;
  - `referencias.comparar_cerebro`;
  - `sombras.py` (Sónar).
- `metricas["senales"]` cuenta ahora también las archivadas (`bot.py:927-935`).
- Además, A-11.
- Propuesta: marcar esas sombras con su origen y filtrar por fecha de P13 en los informes anteriores.

**H9.**

- `despliegue/iniciar_windows.ps1:174-179` arranca la agresiva una vez y no la relanza.
- Al salir, la para solo si es su hija (`:207`).
- En el VPS, `bot-ballenas-agresiva.service` tiene `Restart=always`.

**H10.**

- 2 posiciones en APROBADO, el rechazo con ≥ 100 operaciones e IC90 < 0 y la caducidad de 365 días son decisiones
  razonables y van documentadas.
- **La caducidad sin salida sí es un problema** (A-01).
- Las offline en la clasificación confunden (A-07).
- Que los selectores y las archivadas no sean promocionables por política **no** contradice «todas las elegibles»:
  participan y se miden. Su promoción es una decisión de Roberto, como dice el encargo.

**H11.**

- Las 86 filas de `TAREAS.md` citan commits, y todos están en `main` (`git merge-base --is-ancestor`).
- Por estados: P00, P01, P02, P04 y P08–P11 HECHA (P01 con un NO_SE_HACE); P03, P05, P06 y P07 con alguna subtarea
  BLOQUEADA; P12 BLOQUEADA entera.
- Coincide con lo que el encargo dice haber hecho en el Brain, pero no he podido leer el Brain.

## 5. Riesgos operativos del despliegue actual

1. **A-10:** comprobar los `__pycache__` de la carpeta viva y no ejecutar `tests/mutaciones.py` allí hasta corregirlo.
2. **Reloj (A-01):** el PC de Windows sincroniza la hora, pero un cambio manual o una VM puede activarlo. Hoy no
   caducaría nada, porque las versiones nacieron el 01/12, pero una pasada con el reloj mal congelaría la liga.
3. **H7:** cualquier cambio en `bot.py`, `riesgo.py` o `papel.py` reinicia todas las muestras direccionales. Hoy pasa
   casi a diario.
4. **A-11:** cuando `aprendizaje.json` llegue a 5 000 registros, la liga empezará a perder muestra sin avisar.
5. **H9:** si la agresiva se cae en Windows, nadie la relanza. El panel muestra «sin datos de la cuenta agresiva», pero
   no avisa.
6. **A-06:** un aviso de conciliación de la principal deja la agresiva y el carry BLOQUEADOS en la liga durante 7 días.
   Solo es una etiqueta, porque sus procesos siguen operando.
7. **Ninguna** ruta a real ni a testnet. Los topes de los niveles sí funcionan (con la caché limpia).

## 6. Contraste con el Brain

**No he podido hacerlo.** El conector `ai-central-brain` de esta sesión falló al arrancar: busca `node.exe` en
`C:/Program Files/nodejs/`, en el PC de Roberto, y esta revisión corre en un contenedor Linux. Por eso:

- no he leído ni contrastado R-P13, P13, los checkpoints 73–81, los artefactos ni las ADR-005 y ADR-006;
- no he registrado progreso ni checkpoint, y **no he pasado R-P13 a DONE**;
- no he aprobado nada.

**Propuesta de estado para P13 (no se aplica: decide Roberto o quien tenga el Brain):** mantener P13 en DONE «con
reservas» y abrir una tarea de seguimiento **P13-F**:

- A-10, A-01, A-11 y A-02/H5, que son lo que impide usar la liga para decidir algo;
- A-03 y A-04, que requieren decisión de Roberto;
- el resto de bajas.

Motivos:

- la definición de terminado del §26 no se cumple al pie de la letra: se fusionó y se tocó el bot vivo, aunque con
  autorización posterior expresa;
- el §9 está ❌;
- la batería de verificación depende del orden (A-10).

**Texto para registrar en el Brain** (progreso de R-P13 y checkpoint), cuando haya una sesión con el conector:

```
R-P13 · revisión independiente de P13 (analista, 01/12/2026)
Rama: revision/p13 (desde main c556647). Commits: 588a18c (pruebas A-01..A-10) y 27269c1 (A-11 + informe).
Archivos: revision_p13/INFORME_ANALISTA.md, tests/test_revision_p13.py.
Pruebas: main 1269 OK; mutaciones 28/28; la batería justo después de mutaciones: 1 fallo (A-10, bytecode mutado);
rama revision/p13: 1281 OK (12 expectedFailure).
Veredicto: ACEPTABLE CON CORRECCIONES. H1-H4 correctas (H3 sin probar los agregados). H5, H6, H7, H8 y H9 confirmados;
H10 matizado; H11 coincide con el repositorio (Brain no verificado).
Hallazgos nuevos: A-10 (alta: tests/mutaciones.py deja el bytecode mutado); A-01, A-02, A-03, A-04, A-11 (media);
A-05..A-09 y A-12..A-15 (baja).
Decisiones de Roberto: referencia de la agresiva (A-03); recuento de variantes del DSR (A-04); granularidad de la huella
(H7); promoción de selectores y archivadas; abrir P13-F. ADR-005 y ADR-006 siguen PROPUESTAS.
```

## 7. Decisiones que siguen siendo de Roberto

1. **Referencia de la agresiva (A-03):** qué es su «regla base» de verdad.
2. **Recuento de variantes del DSR en la liga (A-04):** ¿`efectivas()` (27), como el laboratorio, o el total (1 098)?
3. **Granularidad de la huella (H7):** ¿una versión por cambio en `bot.py`, o solo por cambios que afecten a la señal,
   la salida o los costes de cada estrategia?
4. **Referencia de mercado para las direccionales (A-02):** ¿se exige el exceso frente al universo (CP-A01) para
   promocionar?
5. Si las archivadas y los selectores pueden promocionarse en la liga.
6. Abrir P13-F y en qué orden. Mi propuesta: A-10 → A-01 → A-11 → A-02 → A-03/A-04 → bajas.
7. ADR-005 y ADR-006 siguen PROPUESTAS. Testnet, real y promociones reales, siempre manuales.

## 8. Estado de las correcciones (02/12/2026, P13-F)

Roberto pidió desarrollar todo lo de este informe, con sus decisiones. Rama `claude/audit-algo-trading-bot-nua1pw`.

| Hallazgo | Estado | Commit |
|---|---|---|
| A-01 reloj adelantado | Hecho: hora del mercado, caducidad confirmada y renovable | `aa8c4fc` |
| A-02 referencia de mercado (H5) | Hecho: universo en el mismo lado y ventana, en R, mismos costes | `f624ad3` |
| A-03 referencia de la agresiva | Hecho: regla base sin filtros, seguida sin dinero | `f624ad3` |
| A-04 variantes del DSR | Hecho: 27 familias (`efectivas()`) | `aa8c4fc` |
| A-05 incidencias sin estrategia | Hecho: bloquean los niveles simulados | `aa8c4fc` |
| A-06 discrepancia de la principal | Hecho: no bloquea agresiva ni carry | `aa8c4fc` |
| A-07 selectores sin puerta | Hecho: «sin puerta» en tabla y panel | `aa8c4fc` |
| A-08 orden con R = 0 | Hecho | `aa8c4fc` |
| A-09 evento duplicado | Hecho | `aa8c4fc` |
| A-10 mutaciones con bytecode | Hecho: `-B` y borrado del `.pyc` | `074ac0b` |
| A-11 archivo de aprendizaje | Hecho: `registros_completos` | `aa8c4fc` |
| A-12 commit sin verde | Proceso: cada commit de P13-F con la batería en verde | — |
| A-13 documentación | Hecho | (commit de documentación) |
| A-14 carry comprable | Hecho | `aa8c4fc` |
| A-15 condición tautológica | Hecho: fuera «congelada» | `aa8c4fc` |
| H3 agregados | Hecho: pruebas | `074ac0b` |
| H4 hora del exchange | Hecho: aviso y `ultima_puerta` publicada | `aa8c4fc` |
| H6 población de las sombras | Hecho: marca «solo_liga» | `074ac0b` |
| H7 huella | Hecho: fragmentos por AST + `VERSION_MATERIAL` | `aa8c4fc` |
| H8 rendimiento | No se toca: 1,9 s por pasada con la referencia de mercado (medido); leer el ledger por partes no compensa el riesgo de tocar la contabilidad | — |
| H9 agresiva sin vigilancia | Hecho: vigilante y aviso del taller | `074ac0b` |
| H10, H11 | Decisiones y Brain: ver `revision_p13/BRAIN_P13F.md` | — |

Pruebas: 1311 OK. Mutaciones: 30 de 30 detectadas (las 2 nuevas: simulado fuera de los mercados del piloto y
referencia de mercado ignorada).
