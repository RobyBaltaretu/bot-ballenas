# Revisión del analista: trabajo de Claude del 28/11 y el 29/11/2026

- **Revisado:** `main` en `34009ae` (incluye `d22281d` y todo lo posterior). Copia aparte; el bot en marcha no se tocó.
- **Rama de esta revisión:** `revision/analista` (desde `34009ae`). Contiene:
  - `25cbe5a`: pruebas que demuestran los hallazgos (`tests/test_revision_analista.py`).
  - `c8a8f61`: un único arreglo pequeño, el de la barrera de red de las pruebas (RA-01).
- **Entorno:** Linux, Python 3.12, venv con `requirements-bloqueado.txt`. Sin `.env` ni variables `HL_*`, `GROQ_*` ni
  `TELEGRAM_*`. No se envió ninguna orden ni se llamó a `/exchange`. No se cambió `modo`, `piloto_real`, `TECHOS_REAL` ni
  ninguna promoción.
- **Pruebas:**
  - En `main` (`34009ae`): 968, todas bien salvo `tests/test_hermetico.py:25`, que falla en cualquier máquina con un
    proxy HTTPS local. Es justo RA-01; sin las variables de proxy, las 968 pasan.
  - En `revision/analista`: 972 pruebas OK, con 1 fallo esperado (RA-03, marcado `expectedFailure`). Pasan igual con
    proxy y sin él.

## 1. Veredicto

El trabajo del 28 y el 29/11 está **bien hecho en lo que importa para la seguridad**:
- Ningún camino nuevo lleva al real ni a órdenes reales.
- El carry dentro del bot comparte el ledger con su bloqueo, nunca puede aprobarse para real y no toca la contabilidad
  de las operaciones.
- La cuenta agresiva está aislada del bot.
- El historial de git está limpio de secretos.
- Los estudios de la fase 5 no miran al futuro ni gastan el holdout.

No he encontrado **ningún hallazgo crítico ni alto**.

Hay **seis hallazgos de gravedad media**. Ninguno pone dinero en riesgo hoy (todo corre en simulado), pero tres de ellos
hacen que algo **parezca más seguro o más fiable de lo que es**:
1. **RA-01:** la barrera que impide que las pruebas salgan a internet se salta con un proxy local. Arreglado en esta
   rama.
2. **RA-02:** las dos barreras que impiden que el carry llegue al real no tenían ninguna prueba que fallara si se
   borraban. Ahora la tienen.
3. **RA-03:** la nueva «réplica del piloto real» exagera el tamaño de las operaciones con stops de menos del 1,43 %,
   porque no aplica el tope de margen por operación del real, y omite varios límites del real. Su resultado en dólares
   sale **más optimista** de lo que daría el real.

Los otros tres de gravedad media:
4. **RA-04:** el estudio de la cuenta agresiva v4 se presenta como «validado» con más fuerza de la que tiene, aunque su
   conclusión («no gana») se sostiene.
5. **RA-05:** `PROMPT_CODEX.md` está desfasado y le faltan prohibiciones.
6. **RA-06:** la barrera de «arranque manual» para `piloto_real` es una convención: el código no la impone.

El resto son restos de código y cifras que no se pueden repetir desde el repositorio porque los datos no están en git.

**Recomendación:** aceptar el trabajo, fusionar `revision/analista`, corregir RA-03 antes de usar la réplica para
decidir nada sobre el real y contestar las preguntas de la sección 5.

## 2. Tabla por tarea

| # | Tarea | Estado | Motivo |
|---|---|---|---|
| 1 | Fases 2–5 (CP) y revisiones `612b9f4`, `44de892`/`8b44870` | Correcto, con un fallo menor | Revisado por muestreo: no todas las tareas línea a línea. CP-M13 anota el exceso de margen en vez de redimensionar (RA-10) |
| 2 | Cuenta agresiva v3 (`eca44dc`) / v4 (`c4f12f8`, `df00cc1`) | Con fallos (de método, no de código) | Aislamiento correcto. El sobreajuste y el «validado» de v4 están sobredimensionados (RA-04). Las cifras no se pueden repetir sin datos (sección 4) |
| 3 | CP-E04/E05/E12 (`ea9447b`) y E09 (`b7e2dbb`) | Correcto, con restos | La memoria sigue midiendo y ya no veta ni reduce. Las cifras de E09 del laboratorio y de la auditoría cuadran. Quedan restos de E05 (RA-08) |
| 4 | Carry dentro del bot (`dcc995b`) | Correcto, con un hueco de pruebas | Ledger con un único bloqueo, escrituras atómicas, ningún camino a `/exchange`, huella propia. Las barreras contra el real no tenían prueba (RA-02). Riesgo menor en el hilo (RA-09) |
| 5 | Fusión y secretos en todo el historial | Correcto | Ningún secreto en el historial de `main` (búsqueda de patrones de claves, tokens y `.env` en todos los commits) |
| 6 | Estudios de la fase 5 (V01/V02/V05) | Correcto en el código; no se pudo repetir | Sin lookahead (universo y señales con datos cerrados) y el holdout no se usa. No se pudieron repetir: `datos_lab_versiones/` no está en git (`.gitignore:13`) |
| 7 | `PROMPT_CODEX.md` frente a las reglas de seguridad | Con fallos | Le faltan prohibiciones y está desfasado (RA-05) |
| 8 | Reinicio del 29/11 a las 16:51 | No comprobado en el PC; correcto en el código | La barrera de `piloto_real` no se impone en código (RA-06). No se puede comprobar el estado real de los archivos del carry ni de `agresiva.lock` del PC desde aquí |
| 9 | Réplica del piloto (`replica_piloto.py`, panel) | Con fallos | Sin efecto en las decisiones y panel limpio (sin `innerHTML`, estilos en línea ni `onclick`). Pero los límites y el tamaño no son los del real (RA-03) |

## 3. Hallazgos por gravedad

No hay hallazgos **críticos** ni **altos**.

### Media

**RA-01. La barrera de red de las pruebas se salta con un proxy local.** Arreglado en `c8a8f61`.

- **Dónde:** `tests/__init__.py` (barrera CP-M19). Solo deja conectar con 127.0.0.1, ::1 y localhost.
- **Qué pasa:** si `HTTPS_PROXY` apunta a un proxy en la propia máquina, `requests` conecta con 127.0.0.1 (permitido) y
  es el proxy el que sale a internet. Una prueba que llamara sin querer a `api.hyperliquid.xyz` pasaría en una máquina
  así. Por la misma causa, `tests/test_hermetico.py:25` falla en cualquier entorno con un proxy local.
- **Cómo reproducir:** `tests/test_revision_analista.py::BarreraDeRedConProxy`. Con el código de `main` acaba en
  `ProxyError` contra 127.0.0.1:9 en lugar de `RedProhibida`.
- **Impacto:** la garantía de pruebas herméticas no se cumplía en todos los entornos.
- **Arreglo:** el paquete de pruebas quita las variables `*_proxy` al importarse, y `getproxies` (de urllib y de
  requests) devuelve `{}`.

**RA-02. Las barreras del carry contra el real no tenían prueba.** Cubierto en `25cbe5a`.

- **Dónde:** `promocion.py:366-367` (`autorizada_real`: `if clave == "carry": return False`) y `promocion.py:533-535`
  (`aprobar` lanza un error para el carry).
- **Qué pasa:** las quité una a una y las 968 pruebas seguían en verde. Queda una defensa adicional: la huella del carry
  empieza por `carry-`, no pasa `huella_bien_formada` y por eso `autorizada_real` ya fallaría por otro lado. Pero
  depende de un detalle de formato que cualquiera puede cambiar.
- **Cómo reproducir:** borrar cualquiera de las dos comprobaciones y ejecutar
  `tests/test_revision_analista.py::BarrerasDelCarry`. Comprobado con las dos mutaciones: las dos pruebas nuevas las
  detectan.
- **Impacto:** una regla de seguridad del real podía romperse sin que nada avisara.

**RA-03. La réplica del piloto exagera el tamaño con stops cortos y omite límites del real.** La prueba está en
`25cbe5a`, marcada `expectedFailure`. Sin arreglar.

- **Dónde:** `replica_piloto.py:102-145` (`_recorrer`), frente a `riesgo.py:145-147` (`dimensionar`).
- **Qué pasa:**
  1. **Tope de margen.** El real limita el nocional a `margen_max_por_operacion_pct` (35 %, `configuracion.py:64`) ×
     apalancamiento tope (2× en el piloto). Eso da un 70 % del capital, y además el 95 % del margen libre. La réplica
     solo reduce cuando `riesgo / distancia > apalancamiento_max` (línea 136). Con el piloto de CP-M08 (1 %, 2×), la
     réplica asigna el 1 % entero a cualquier stop de 0,5 % o más, mientras que el real se queda por debajo del 1 % con
     stops de menos de 1 / (0,35 × 2) ≈ 1,43 %. Con un stop del 1 %: réplica 1,00 %, real 0,70 %. Es la salida de la
     prueba, con `riesgo.dimensionar` y `limites_efectivos` en modo real.
  2. **Límites que no aplica:** el límite semanal, la caída máxima, las operaciones por día, la pausa y los escenarios
     de stop severo y de stop a precio límite de `dimensionar`. Estos escenarios pueden recortar todavía más el tamaño.
  3. **PnL que usa:** la pérdida diaria y la pérdida máxima se calculan solo con el PnL **realizado**. El bot usa el
     valor de la cuenta, que incluye lo no realizado.
  4. **Al llegar a `perdida_max_usd`:** la réplica deja de abrir, pero no cierra lo que está abierto.
  5. **Vías:** `VIAS_REAL = ("cerebro", "memoria")` cuenta como del real operaciones de la vía «memoria» que en simulado
     entraron con `factor_exploracion`.
- **Cómo reproducir:** quitar el `@unittest.expectedFailure` de
  `tests/test_revision_analista.py::ReplicaPilotoMargen` → `AssertionError: 1.0 not less than or equal to 0.735`.
- **Impacto:** el panel → Operaciones → Piloto real enseña un PnL del piloto **más grande en valor absoluto** (y, con
  rachas, más optimista en los frenos) de lo que habría dado el real. Hoy solo mide, pero es justo la cifra que se
  miraría para decidir si se pasa a real.
- **Propuesta:** calcular el riesgo de cada operación con `riesgo.dimensionar(..., limites=limites_efectivos(cfg_real))`
  sobre el capital del piloto en ese momento, o como mínimo aplicar `min(notional, 0,35 × capital × apal)`. Añadir los
  límites semanal, de caída máxima y de operaciones por día, y avisar en la vista de lo que no se replica.

**RA-04. La cuenta agresiva v4 se presenta como «validada» con más fuerza de la que tiene.**

- **Dónde:** `audit/agresiva/ESTUDIO_2021_2026.md` (tabla v4) y `audit/agresiva/estudio/redisenar.py` (diseño con
  datos ≤ 2023 y validación ≥ 2024, con selección hacia delante).
- **Qué pasa:**
  - El corte diseño/validación existe en el script.
  - Pero las reglas que se prueban se eligieron después de ver los seis años: el texto las justifica con resultados de
    2021–2026.
  - Los días en vivo de la v3 vuelven a contarse como apoyo de la v4.
  - Por eso «validada fuera de muestra» no es del todo cierto.
  - El resultado de la tabla (−0,013 y −0,028) ya dice que **no gana**, y esa conclusión se sostiene.
- **Cómo reproducir:** no se puede desde el repositorio, porque las velas del estudio no están en git (sección 4).
- **Impacto:** bajo hoy (la conclusión es negativa), pero el mismo método repetido con otra regla podría «validar» un
  sobreajuste.
- **Propuesta:** escribir «diseño 2021–2023, comprobación 2024–2026 con reglas inspiradas en todo el periodo», y no
  contar los días de la v3 como evidencia de la v4.

**RA-05. `PROMPT_CODEX.md` está desfasado y le faltan prohibiciones.**

- **Dónde:** `PROMPT_CODEX.md:34-67`.
- **Qué pasa:**
  - Dice «hoy deben pasar 952» (son 968, y 972 en esta rama).
  - Llama al carry «único con ventaja medida en el laboratorio» (línea 60). Es una afirmación que el propio `CLAUDE.md`
    matiza: «~12 %/año en pruebas, ~7 % en holdout», y hoy ninguna moneda llega al listón del 20 %.
  - No prohíbe expresamente:
    - lanzar el laboratorio o la investigación en la carpeta del bot (gasta holdout y cambia `estrategia_elegida.json`);
    - llamar a `promocion.py aprobar`;
    - arrancar el bot o el motor del carry;
    - trabajar fuera de una copia.
- **Impacto:** un agente que siga el texto al pie de la letra podría hacer algo de lo anterior.
- **Propuesta:** añadir esas prohibiciones y quitar la cifra fija de pruebas. Además, Roberto descartó Codex el 26/11
  (pregunta 1).

**RA-06. La barrera de «arranque manual» de `piloto_real` es una convención, no un control.**

- **Dónde:**
  - `/aplicarconfig` rechaza cambios de `piloto_real`.
  - Pero cualquier arranque por consola (o un reinicio del lanzador después de editar `config.json`, como en la
    incidencia del 19/11 que cuenta `CLAUDE.md`) carga el piloto nuevo sin que una persona lo confirme.
- **Impacto:** ninguno en simulado. En real, un cambio de límites del piloto podría entrar sin aprobación expresa.
- **Propuesta:** al arrancar en real, comparar el hash del bloque `piloto_real` con uno confirmado a mano en local, por
  ejemplo en un archivo que escribe `INICIAR.bat` después de preguntar, y negarse a arrancar si no coinciden.

### Baja

- **RA-07. Cifras que no se pueden repetir desde el repositorio.**
  - Estudios de la fase 5 (`audit/fase5/estudios_fase5.py` necesita `datos_lab_versiones/`, que está en
    `.gitignore:13`).
  - Estudios de la cuenta agresiva.
  - Cifra de sombras de E09 en la fecha del commit.
  - El código es correcto, pero las cifras de los informes no se pueden comprobar sin los datos del PC.
- **RA-08. Restos de CP-E05:**
  - `bot.py:1928` sigue exportando `filtros_relajados`.
  - `aprendizaje.py:263-267`: `valorar(relajado=...)` no hace nada.
  - `config_panel.py:159` ofrece en el panel el ajuste `aprendizaje.explorar_en_simulado`, que ya no tiene efecto
    (`configuracion.py:147`).
  - Propuesta: quitarlos o marcarlos «sin efecto» en el panel para que nadie crea que cambia algo.
- **RA-09. El hilo del carry puede morir sin decir nada.** Comprobado leyendo el código:
  - `carry/motor.py:354-362`: `HiloCarry._tomar` solo captura `InstanciaDuplicada`.
  - Un `OSError` al crear la carpeta o abrir el archivo de bloqueo (`instancia.py:38-39`; por ejemplo, disco lleno o
    permisos) sale de `vuelta()`, y `_correr` (`carry/motor.py:392-397`) no tiene `try`.
  - El hilo (daemon) se acaba y `resumen()` sigue enseñando el último estado como si estuviera vivo.
  - El bot no se ve afectado.
  - Propuesta: capturar `Exception` en `_tomar` (estado «fallo») o envolver el cuerpo de `_correr`, y que el panel
    muestre si `hilo.is_alive()`.
- **RA-10. CP-M13 anota el exceso de margen en vez de redimensionar.**
  - El plan pedía redimensionar al margen disponible.
  - Con varios tamaños completos abiertos a la vez puede haber más margen comprometido que el que permitiría
    Hyperliquid.
  - `margen_excedido_n` sale `None` en la foto consultada, así que no se sabe cuántas veces pasa.
- **RA-11. `PROMPT_ANALISTA.md` habla de «2 % de riesgo».** `config.json` tiene un 3 % (y `CLAUDE.md` también). Es solo
  texto.
- **RA-12. Huérfanos al forzar el cierre del lanzador.**
  - `despliegue/iniciar_windows.ps1:168-207` limpia solo a sus hijos.
  - Si el lanzador muere a la fuerza, el proceso de la cuenta agresiva puede quedar vivo con `agresiva.lock` tomado. El
    bloqueo es del sistema operativo y se suelta cuando el proceso muere, así que no hay corrupción, pero sí un proceso
    suelto.

### Comprobado y correcto

- **Ledger:** `ledger.py:97-134` escribe y rota con un único `threading.Lock`, que comparten el bot y el carry
  (`bot.py:2187-2211` le pasa `self.ledger`). `ledger.operaciones()` (174-187) ignora los eventos `carry_*` porque no
  llevan `trade_id`.
- **Carry:**
  - Ninguna llamada a `/exchange`: solo usa `papel_perp`, `papel_spot` y la API pública de lectura.
  - Escrituras JSON atómicas (`compat.reemplazar`).
  - Bloqueos del sistema operativo que se sueltan si el proceso muere.
  - `huella_carry` tiene su propio prefijo y el carry está en `CONFIG_SIN_EFECTO`.
- **Cuenta agresiva:** no importa nada de `bot.py` y se niega a correr fuera de simulado (`agresiva/motor.py:198-200`).
- **CP-E04:** la memoria sigue midiendo y guarda la valoración con el texto «solo mide».
- **CP-E09:** las cifras del laboratorio (`estrategia_elegida.json`, `lab-20261129T030001Z`) y las de la auditoría
  cuadran.
- **Panel de la réplica** (`operaciones.js`, `panel.py:376-395`): sin `innerHTML`, estilos en línea ni `onclick`. Solo
  lectura.

## 4. Lo que no se pudo comprobar

- El estado de los archivos del PC de Roberto tras el reinicio del 29/11 a las 16:51: `papel_carry.json`,
  `carry_estado.json`, `agresiva.lock`, si el piloto que cargó el bot es el de `config.json`, y `bot.log`. Los archivos
  del carry de este repositorio son del último commit que los incluía (24/11) y no reflejan el PC.
- Repetir los estudios de la fase 5 y los de la cuenta agresiva: los datos (`datos_lab_versiones/` y las velas de los
  estudios) no están en git.
- La revisión línea a línea de las cerca de 48 tareas de las fases 2–5. Se muestrearon las que tocan riesgo, real,
  ledger y panel.
- El comportamiento en Windows (bloqueos `msvcrt`, PowerShell): las pruebas corrieron en Linux.

## 5. Preguntas para Roberto

1. Descartaste Codex el 26/11, pero `PROMPT_CODEX.md` volvió a `main`. ¿Se mantiene, se actualiza con RA-05 o se borra?
2. ¿Quieres que la réplica del piloto use el mismo dimensionado que el real (RA-03) antes de mirarla para decidir nada?
   Cambia solo un archivo «sin efecto».
3. ¿Quieres que el arranque en real exija una confirmación local atada al hash de `piloto_real` (RA-06)?
4. ¿Se pueden subir los datos de los estudios (o un manifiesto con sus hashes) a un almacén para poder repetirlos
   (RA-07)?
5. ¿El texto «2 % de riesgo» del prompt del analista era un error, o hay intención de bajar del 3 %?
