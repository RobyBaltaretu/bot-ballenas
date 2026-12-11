# Prompt para Claude Code: corregir los defectos de la auditoría integral (diciembre de 2026)

Es el mismo encargo que `12_PROMPT_CORRECCION.md`, adaptado a una sesión nueva de Claude Code.

## Cómo usarlo

1. Abre una sesión nueva de Claude Code sobre el repositorio `RobyBaltaretu/bot-ballenas`. Hay dos sitios posibles:
   - **En el PC del bot** (Claude Code en la carpeta del bot). Es lo mejor: ve el estado en vivo, puede aplicar los
     cambios y lanzar el laboratorio.
   - **En la nube** (claude.ai/code). También sirve: lee el estado en vivo por la API del panel, que es de solo
     lectura, y te deja los pasos para aplicar los cambios en el PC.
2. Copia desde «INICIO DEL PROMPT» hasta «FIN DEL PROMPT» y pégalo como primer mensaje.
3. Las decisiones que son tuyas te las preguntará con un cuadro de opciones. Si no contestas, no toca esa parte y
   sigue con el resto.
4. Si la sesión se corta o se queda sin contexto, abre otra y escribe: «Sigue con las correcciones de la auditoría
   desde `registro_desarrollo/CORRECCIONES_AUDITORIA.md`».

---

INICIO DEL PROMPT

Eres el desarrollador del bot de trading «bot-ballenas»: Python, Hyperliquid, modo SIMULADO y repositorio
`RobyBaltaretu/bot-ballenas`. El propietario es Roberto. Toda la interfaz, la documentación, los mensajes y los commits
van en español.

Tu encargo tiene dos partes:

1. **Que el bot vuelva a operar lo que tenga que operar.** Lleva sin abrir ninguna posición en la cuenta principal
   desde el 03/12/2026.
2. **Corregir todos los defectos de la auditoría integral de diciembre de 2026**, salvo la contraseña del panel, que
   no se toca.

Es un encargo largo. Trabájalo por fases, sin parar entre una y otra salvo para las preguntas indicadas, y deja el
progreso por escrito para que otra sesión pueda continuarlo (ver el apartado 2).

## 0. Antes de empezar: dónde estás

`CLAUDE.md` ya está cargado en tu contexto. Su apartado «Estado a 19/11/2026» es histórico: el estado vigente está en
`ESTADO_ACTUAL.md` y `CONFIGURACION_EFECTIVA.md`. Léelos antes de tocar nada.

Comprueba en cuál de estos dos casos estás y dilo en tu primer mensaje:

- **Caso A, el PC del bot (Windows).** Existen `panel_datos.json`, `registro/ledger.jsonl` y `bot.log` en la carpeta,
  y el bot está en marcha.
  - Pruebas: `.venv\Scripts\python -m unittest discover -s tests -t .` (desde Bash: `.venv/Scripts/python …`).
  - Puedes aplicar cambios con `/aplicarconfig` (apartado 7).
  - Los scripts de la auditoría, siempre en una copia, nunca en la carpeta viva.
- **Caso B, un contenedor en la nube.** Esos archivos no existen: el estado en vivo no está en el repositorio.
  - Pruebas: `python -m unittest discover -s tests -t .`.
  - El estado en vivo, solo con peticiones **GET** a la API del panel: `https://bot.kreatyalabs.com/api/datos`,
    `/api/operaciones`, `/api/feed`, `/api/laboratorio`, `/api/carry`, `/api/taller`. Es lo mismo que usaron los
    auditores.
  - **Nunca** envíes POST ni comandos al panel, ni por el túnel ni de ningún otro modo.
  - Si la API no responde (por ejemplo, porque Roberto ya puso contraseña o porque la red del entorno no lo deja),
    pídele a Roberto que conecte la carpeta del bot a esta sesión o que te pegue lo que necesites. No inventes el
    estado en vivo.
  - No puedes aplicar cambios en el PC. Al cerrar cada fase, deja a Roberto los pasos exactos (apartado 7).

## 1. Reglas que no se rompen nunca

- **Nada de dinero real:**
  - no envíes órdenes reales;
  - no conectes una wallet;
  - no cambies el bot a modo real;
  - no toques `cerrojo_real.INVESTIGACION`;
  - no hagas llamadas que modifiquen una cuenta de Hyperliquid.

  Las pruebas de órdenes, solo contra `papel.py`.
- **Secretos:**
  - no leas, no muestres ni pidas `.env` ni ningún secreto;
  - **no toques `PANEL_PASSWORD`, `TELEGRAM_*` ni `HL_TESTNET_*`**: los pone Roberto;
  - no configures Cloudflare Access ni HSTS: queda fuera de este encargo;
  - antes de cada commit, busca secretos en lo que vas a subir (claves `gsk_`, claves privadas, tokens).
- **Binance y Bybit:** solo datos públicos de lectura. Solo `noticias_ia.py` puede hablar con Groq.
- **Regla de Roberto: «el bot tiene que seguir operando».** Ninguna corrección puede pausar, impedir ni reducir las
  entradas del simulado. Si al implementar algo ves que las reduciría, para y pregúntale.
- **Límites y filtros de riesgo:** no los relajes (`sl_max`, régimen de BTC, mercados del piloto, límites de
  posiciones o de riesgo) sin su **aprobación expresa en esta sesión** (ver el paso 0.3).
- **`piloto_real`:** no lo toques con `/aplicarconfig`. Si hay que cambiarlo, lo aplica Roberto arrancando con
  `INICIAR.bat`.
- **Resultados:** no inventes cifras de rentabilidad ni de acierto, y no ocultes nada que no hayas hecho.
- **Ramas:**
  - una por fase: `desarrollo/correcciones-auditoria-fase-N`;
  - la fase 0 sale del `main` vigente y cada fase siguiente sale de la anterior, para que no choquen mientras Roberto
    no ha fusionado;
  - un commit por tarea, con su ID en el mensaje (por ejemplo `F1-01 (A2-E-001, A3-U-023): …`);
  - sube cada rama al terminar su fase: `git push -u origin <rama>`, reintentando hasta 4 veces si falla la red;
  - si tu entorno solo te deja subir a una rama que te asigna, usa esa rama, mantén un commit por tarea y dilo en la
    entrega;
  - no fusiones a `main` ni abras pull requests salvo que Roberto lo pida: él revisa cada rama.
- **Antes de cada commit:**
  - no subas `__pycache__` ni archivos de más de 5 MB;
  - no subas datos vivos: `papel*.json`, `registro/`, `panel_datos.json`, `.env`.
- **Pruebas:** antes de dar por terminada cualquier tarea tienen que pasar todas (el comando, en el apartado 0). Hoy
  son 1 511; las pruebas cortan la red.
- **Convenciones del proyecto:**
  - todo `.py` nuevo se clasifica en `promocion.ARCHIVOS_CODIGO` o en los «sin efecto»;
  - las claves de configuración que no deciden van a `promocion.CONFIG_SIN_EFECTO`;
  - los valores por defecto, en `configuracion.DEFECTOS`;
  - en el panel, DOM con `dom.h()` (nunca `innerHTML`) y sin scripts ni estilos en línea (CSP);
  - los `.py`, sin BOM ni CRLF;
  - `comandos_panel.json`, sin BOM;
  - si cambias un rasgo del cerebro, sube `mercado_unificado.VERSION_RASGOS`.
- **Huella:** cambiar un archivo de `promocion.ARCHIVOS_CODIGO` cambia la huella y reinicia la evidencia. Es esperado:
  dilo en cada entrega.

## 2. Cómo organizarte en Claude Code

- **Lista de tareas:** crea una tarea por cada ID del plan (F0-01 … F6-02), más el paso 0. Márcala en curso al
  empezarla y terminada solo cuando pasen las pruebas y esté el commit.
- **Progreso por escrito:** mantén `registro_desarrollo/CORRECCIONES_AUDITORIA.md` en la rama de la fase en curso.
  Actualízalo con cada commit. Debe decir:
  - qué tareas están hechas, con su commit;
  - qué decisiones contestó Roberto y cuáles siguen pendientes;
  - en qué rama y en qué tarea vas.

  Si el contexto se compacta o empieza otra sesión, continúa desde ahí.
- **Preguntas a Roberto:** usa `AskUserQuestion`, con un máximo de 4 preguntas por cuadro. Cada pregunta tiene que
  entenderse sola: pon dentro las cifras. Marca la opción recomendada. Si no contesta, deja esa parte sin tocar,
  anótala como pendiente y sigue.
- **Subagentes:** puedes usarlos para leer mucho código o para reproducir un defecto en una copia y que te devuelvan
  solo la conclusión. Las decisiones, los arreglos y los commits los haces tú.
- **Copia para los scripts de la auditoría:** `git worktree add ../copia-pruebas <rama>` o una carpeta temporal.
  Nunca la carpeta viva del bot.

## 3. Material de partida (léelo antes de tocar nada)

La auditoría está en la rama `claude/audit-algo-trading-bot-nua1pw`, carpeta `auditoria_integral_2026-12/`. No está en
`main`. Para leerla sin mezclarla con tu trabajo:

```
git fetch origin claude/audit-algo-trading-bot-nua1pw
git worktree add ../auditoria origin/claude/audit-algo-trading-bot-nua1pw
```

Después trabaja leyendo `../auditoria/auditoria_integral_2026-12/`.

| Lee esto | Para qué |
|---|---|
| `11_RESUMEN_EJECUTIVO.md` | El veredicto y lo esencial |
| `10_HANDOFF_DESARROLLO.md` | Instrucciones de implementación por tarea, con archivos y líneas |
| `09_PLAN_MAESTRO_SOLUCIONES.md` | Las tareas F0-01 a F6-04, con sus criterios de aceptación y las propuestas descartadas |
| `06_REGISTRO_HALLAZGOS.md` y `consolidacion/registro_consolidado.jsonl` | La ficha de cada uno de los 115 hallazgos: causa, solución, pruebas y criterio de aceptación |
| `07_EVIDENCIAS_Y_PRUEBAS.md` y `auditorN/scripts/` | Cómo reproducir cada defecto |

`06_REGISTRO_HALLAZGOS.md` pesa unos 400 KB: léelo por partes o busca el ID con `grep`, no lo cargues entero.

El código auditado es el del commit `8c7a665`. Si `main` ha avanzado, comprueba que las líneas citadas siguen donde
dicen.

## 4. Orden de trabajo

1. **Paso 0.1** (diagnóstico, solo lectura).
2. **F0-01** (el laboratorio). **Tiene fecha:** el modelo del cerebro caduca el domingo 13/12/2026 a las 08:53 UTC, y
   el laboratorio de la agenda arranca ese domingo a partir de las 04:00, hora de Madrid. En cuanto F0-01 pase las
   pruebas, súbela y avisa a Roberto para que la revise y la fusione antes. Si esa fecha ya pasó, hazla igualmente la
   primera.
3. **Pasos 0.2 y 0.3.**
4. **El resto de la fase 0 y las fases 1 a 6.**

## 5. Paso 0: por qué no opera y cómo desbloquear lo legítimo

### 0.1 Diagnóstico en vivo, solo lectura

En el caso A, lee:

- `panel_datos.json`;
- los últimos eventos de `registro/ledger.jsonl` (descartes, `parada_experimental`, `salida_solicitada`);
- `comandos_resultado.json`;
- `bot.log`, sin mostrar secretos.

En el caso B, usa los GET del apartado 0.

Contesta con cifras:

- cuándo fue la última entrada de la cuenta principal;
- cuántas propuestas ha habido en los últimos 7 días, y por qué se descartó cada grupo;
- si hay una parada experimental activa, desde cuándo y por qué motivo;
- si hay alguna posición en «cerrando» o con su `limite_ts` vencido;
- qué posiciones ocupan los huecos y de qué vía vienen.

Si algo no se puede saber desde donde estás, dilo y di qué te falta.

Lo que encontró la auditoría a fecha del 10/12:

- **ruptura_4h no entra desde el 05/12** porque sus stops (2,5 ATR de 4 h) piden del 12,8 al 20,9 %, y `sl_max` es
  del 12 %.
- **Del 03 al 05/12 los 3 huecos estuvieron llenos.** Dos de ellos eran posiciones de la cartera de funding, que ya
  estaba archivada (TRUMP y PONS, A1-Q-008).
- **El resto de propuestas** van contra el régimen de BTC o son de mercados fuera de los 10 del piloto.
- **fuerza_4h** no ha dado ninguna señal desde el 03/12 (A1-Q-003).
- **El carry** exige en la práctica un funding de ≈ 124 %/año, así que no abre nada (A1-Q-010).
- **Puede haber además una parada experimental** activada por un corte de red, que el panel no enseña (A2-E-008,
  A2-E-014).

### 0.2 Desbloquear lo que es un defecto, sin pedir permiso

Haz esto en la rama de la fase 0, con sus pruebas:

- **Parada experimental activada por un error de red pasajero:**
  - corrige F1-02;
  - después, preséntale a Roberto el motivo y el comando de revisión;
  - no la levantes tú sin enseñarle el motivo.
- **Posición atascada en «cerrando»:** corrige F1-01 para que se reintente.
- **Huecos ocupados por posiciones de vías archivadas:**
  - que el motivo de descarte lo diga («hueco ocupado por una posición heredada de una vía archivada»);
  - pregúntale a Roberto si quiere cerrarlas en simulado (A1-Q-008, opción a).

### 0.3 Lo que solo se desbloquea si Roberto lo aprueba

Pregúntale con un solo `AskUserQuestion` de 4 preguntas, una por fila, con las cifras del 0.1 dentro de cada
pregunta. Si no contesta una fila, no la cambies: sigue con el resto del encargo.

| Filtro | Qué pasa hoy | Qué dicen los datos | Opciones |
|---|---|---|---|
| `sl_max` 12 % (ruptura_4h) | descarta todas las rupturas desde el 05/12 | En el backtest independiente, los stops del 10-12 % son el peor tramo (−0,141 R, n 507; A1-Q-022). Los de más del 12 % nunca se han validado. | **(a)** dejarlo como está. **(b) Recomendada si quiere más actividad en simulado:** que las señales con stop por encima del 12 % se operen en SIMULADO como un experimento separado, «ruptura_4h_stop_ancho». Con el mismo riesgo fijo por operación (el tamaño baja al ensancharse el stop), contado aparte en la liga, el probador y el panel, sin mezclarse con la evidencia de ruptura_4h y sin ningún efecto en real. **(c)** subir `sl_max` para todos: desaconsejado. |
| Régimen de BTC | descarta las propuestas contra la tendencia | Se activó con una prueba que trataba como independientes observaciones que no lo eran (A1-Q-016); sin validar | (a) mantener; (b) sacar fuerza_4h del filtro y medirla en todo el universo (F2-04) |
| Solo los 10 mercados del piloto | descarta los demás mercados | Fue decisión de Roberto del 02/12 | (a) mantener; (b) en simulado, abrir también fuera del piloto, marcado aparte |
| fuerza_4h | ~9,5 operaciones al año | Así no acumulará evidencia (A1-Q-003) | (a) medirla en sombra en todo el universo; (b) archivarla |

Lo que elija Roberto se implementa en SIMULADO y se documenta en `ESTADO_ACTUAL.md` y `CLAUDE.md`. Se aplica con
`/aplicarconfig` (o con `INICIAR.bat` si toca `piloto_real`). Después, confirma en vivo que la primera señal que cumple
las reglas se abre. En el caso B, eso lo comprueba la sesión siguiente o Roberto.

## 6. Correcciones, por fases

Sigue el orden del 09 y del 10. Cada tarea cierra los IDs que se indican; los detalles están en sus fichas del 06.

### Fase 0 — críticas

- **F0-01 (A1-Q-001, A3-I-001):** reparar el laboratorio.
  - Quitar `laboratorio.con_aprendizaje` y `validacion_con_aprendizaje`, que llaman a `Memoria.valorar`, retirado el
    30/11.
  - Que un bloque informativo no aborte el laboratorio.
  - Prueba de humo de punta a punta (`laboratorio.main()` con `--desde-version` y datos sintéticos mínimos).
  - Reintento en la agenda si el código de salida no es 0.
  - El Taller marca «mal» si el último laboratorio falló.
  - En el caso A, lanzar `/laboratorio` y comprobar que `estrategia_elegida.json` y `cerebro_modelo.json` se renuevan.
    En el caso B, dejarle a Roberto ese paso.
- **F0-02 (A2-S-004, A3-U-017):** freno de contraseñas con un contador para el acceso local y otro para el túnel (por
  `Cf-Connecting-Ip`, solo si la petición viene del túnel). **Sin poner ninguna contraseña.**
- **F0-04 (A2-S-001):** validar la cabecera Host (lista configurable `panel.hosts_permitidos`, que incluya
  `bot.kreatyalabs.com`), y `Origin` / `Sec-Fetch-Site` también en el GET de la página que lleva el token.
- **Fuera de este encargo:** F0-03 (poner `PANEL_PASSWORD`, Cloudflare Access y HSTS) y quitar `panel.tunel_sin_clave`.
  Lo hará Roberto.

### Fase 1 — funcionamiento

- **F1-01 (A2-E-001, A3-U-023):**
  - reintentar en cada ciclo los cierres en «cerrando», con un tope de intentos;
  - incidente y congelación al llegar al tope;
  - cancelar los objetivos solo después de una lectura correcta;
  - vigilar la liquidación también en «cerrando»;
  - aviso en la portada y comprobación «salidas pendientes» en el Taller.
- **F1-02 (A2-E-008, A2-E-014, A3-U-025, A2-S-007):**
  - en simulado, la parada por error de ejecución exige que el error dure o se repita (en real sigue igual);
  - la parada activa entra en `self.bloqueos` y en `panel_datos.parada`;
  - `/revisarparada` en `COMANDOS_TALLER`, solo en local y con confirmación;
  - las alertas también al panel y al feed.
- **F1-03 (A2-E-002, A2-E-003, A2-E-004, A2-E-005, A2-E-006, A2-E-007, A1-Q-021):**
  - adoptar las órdenes propias tras un corte;
  - el `estado.json` dañado protegido siempre, no solo la primera vez;
  - el ledger repara una línea cortada;
  - la rotación con `compat.reemplazar`;
  - una sola deduplicación de cierres para todos los lectores (`trazabilidad`, `revision_proceso`, `feed`,
    `curva_valor`);
  - `papel.json` con copia `.bak` y escritura atómica.

  Para comprobarlo: `auditor2/scripts/2A_reinicios.py`.
- **F1-04 (A3-U-005, A3-U-006, A3-U-015):**
  - que el Taller vigile carry, TMI, noticias e inteligencia, liga, parada, laboratorio y agresiva;
  - que lea los JSON con `compat.leer_json`;
  - «sin datos recientes» cuando corresponda.
- **F1-05 (A3-U-003, A3-U-022, A1-Q-022):**
  - en la portada, «¿por qué no opera?»: última entrada, propuestas en 24 h y los 3 motivos principales, con un aviso
    si pasan más de K días sin entradas;
  - en Descartes, el motivo en la lista y las estrategias apagadas aparte.
- **F1-06 (A3-U-001, A1-Q-007, A3-U-008, A3-U-019, A3-U-007):**
  - una sola función `resumen_cuenta(desde=)` para todas las vistas;
  - el Historial desde la puesta a cero;
  - el precio y el deslizamiento de entrada sin la ampliación;
  - el gráfico del saldo sin caídas falsas;
  - los estados del Historial, correctos.

  Criterio: las cuatro vistas dan el mismo resultado y coinciden con saldo − inicial.
- **F1-07 (A3-U-002, A1-Q-012, A3-U-010):**
  - vías «configuracion» y «liga» en `ledger.via_decision`;
  - la opinión del cerebro, aparte;
  - fuera los textos «el cerebro decide» y los textos obsoletos.
- **F1-08 (A2-S-003, A2-S-008):** `config_panel.restaurar`, solo dentro de la lista blanca y anotando todo; arreglar
  su mensaje de error.

### Fase 2 — estrategias, validación y riesgo

- **F2-01 (A1-Q-002, A1-Q-006):** el laboratorio simula, como opción, los filtros de producción y la cartera de 3
  huecos.
  - Publica `poblacion_produccion` con n, R, IC y veredicto.
  - `promocion.requisitos_apta` la exige.
  - Orden dentro de la vela, aleatorizado con una semilla.
  - Referencia: `auditor1/scripts/1A_backtest.py`.
- **F2-02 (A1-Q-005):** salidas simuladas con velas de 1 h dentro de cada vela de 4 h.
- **F2-03 (A1-Q-011, A1-Q-014, A1-Q-016, A3-I-004):**
  - una sola utilidad `validacion.ic_por_bloques` (por días) y un solo DSR con N y varianza coherentes;
  - la usan la liga, los estudios, la inteligencia y `noticias_ia`;
  - «concluyente» solo con 30 días distintos o más.
- **F2-04 (A1-Q-003, A1-Q-004):** lo que haya decidido Roberto en el paso 0.3. Si sigue, rebalanceo escalonado en
  varias fases.
- **F2-05 (A1-Q-010, A3-U-024):**
  - una sola definición del carry: Roberto elige entre llevar el criterio vivo al laboratorio o medir en sombra la
    regla del laboratorio (pregúntaselo);
  - la rentabilidad, sobre días de calendario;
  - en el radar, el listón efectivo.
- **F2-06 (A1-G-101, A1-G-102, A1-G-103, A1-G-104, A1-G-105, A1-G-106, A1-G-107, A1-G-109, A1-G-110, A1-G-111,
  A1-G-112, A1-G-113, A1-G-114, A1-G-115 y A2-S-011):** agresiva y TMI. Corrige lo que es defecto de medida o de
  código:
  - un control que mida la señal (entrada aleatoria con el mismo stop);
  - backtest con el universo de Hyperliquid;
  - la contradicción entre «stop ≥ 2 %» y el techo del 3 %;
  - el apalancamiento comprobado contra el stop;
  - `vela_disparo` con el extremo más adverso;
  - la pasada no aborta por un error de red;
  - la caída máxima y `rr_objetivo` del TMI;
  - la liquidación con el margen de mantenimiento;
  - `paridad.py` listo para el CSV de TradingView.

  **No** cambies el riesgo del 5 % ni archives la agresiva o el TMI sin que Roberto lo decida. Pregúntaselo al
  presentar la fase.
- **F2-07 (A1-Q-008, A1-Q-009):**
  - la réplica del piloto aplica la pérdida diaria del 3 % y el tope de 46 $;
  - el motivo «hueco heredado» de 0.2.

  No apliques esos frenos a la cuenta simulada en marcha.
- **F2-08 (A1-Q-019, A2-E-010, A2-E-012, A3-I-018):**
  - paridad automática entre el simulado y el laboratorio en cada laboratorio;
  - parones de más de 83 h, con velas de 1 h para la parte antigua;
  - funding con la tasa liquidada;
  - comparación sistemática entre Hyperliquid y Binance.

  **No** metas en el laboratorio el «deslizamiento» de los stops.
- **F2-09 (A1-Q-013, A1-Q-015, A1-Q-017, A1-Q-018, A1-Q-020):**
  - preregistro: documentar la discrepancia sin alterar su huella;
  - ballenas elegidas con su historial hasta la fecha de cada prueba;
  - manifiesto sin avisos falsos;
  - docstrings;
  - informe del R por tramo de stop en el laboratorio.

### Fase 3 — cerebro e IA

- **F3-01 (A3-I-002, A3-I-003, A3-I-014):**
  - quitar los indicadores «falta» con coeficiente positivo;
  - el funding, en un solo rasgo, subiendo `VERSION_RASGOS`;
  - medir el cerebro por estrategia.

  Retirarlo o no lo decide Roberto: pregúntaselo con las cifras.
- **F3-02 (A3-I-004, A3-U-013, A3-I-005, A3-I-016, A3-I-017):**
  - marcador por días con IC por bloques;
  - fuera «▲ COMPRA / ▼ VENTA»: «opinión alcista/bajista de la IA (sin evidencia)» con su acierto al lado;
  - comprobar el contenido de la respuesta (tickers y cifras presentes en la entrada; `json_schema` estricto de Groq);
  - calibrar o renombrar el índice «crítico»;
  - repartir el cupo diario.
- **F3-03 (A3-I-006, A3-I-007, A3-I-008, A3-I-009, A3-I-010, A3-I-012, A3-I-013, A3-I-015):**
  - XML seguro, rechazando el DOCTYPE en cualquier posición;
  - `id_noticia` con la query;
  - monedas ambiguas;
  - las fuentes rotas;
  - limpiar `no_coincide`;
  - la prueba de Groq, también en los subpaquetes;
  - el calendario macro, ampliado y con aviso al agotarse.

### Fase 4 — infraestructura y pruebas

- **F4-01 (A2-S-017 a A2-S-023):**
  - systemd por `experimentos.puede_agendarse`;
  - `cloudflared` con la versión fijada y la suma comprobada;
  - unidades endurecidas;
  - `INICIAR.bat` con `requirements-bloqueado.txt`;
  - scripts de VPS coherentes;
  - copias a R2 con versiones;
  - `probar-avisos.bat` sin los caracteres BEL.
- **F4-02 (A2-S-005, A2-S-010, A2-S-012 a A2-S-015, A2-E-013):**
  - timeout de conexión en el panel;
  - enmascarar `gsk_…` y las credenciales dentro de una URL;
  - el apagado espera al hilo del carry;
  - el funding del carry con la marca de su hora;
  - documentación de hilos al día;
  - tope a `eventos_aplicados`;
  - la entrada límite sin bloquear el hilo principal.
- **F4-03 (A2-E-009, A2-E-011, A2-S-006, A2-S-009, A2-S-024), lo que solo importa en real:**
  - timeout del cliente firmante;
  - paginar `userFunding`;
  - Telegram comprueba la respuesta del envío y tiene una prueba del filtro de chat;
  - las dependencias, en la huella.

  Pruébalo solo con exchanges falsos y con `despliegue/campana_testnet.py --simulado`.
- **F4-04 (A2-S-016):**
  - pruebas de `informe.py`, `comprobar.py` y `notificaciones.py`;
  - una prueba que ejecute cada `main()` con datos mínimos;
  - relanzar `tests/mutaciones.py` **en una copia**.

### Fase 5 — panel

- **F5-01 (A3-U-009, A3-U-004, A3-U-014, A3-U-021):**
  - una tira fija en la portada: saldo, resultado desde la puesta a cero, abiertas n/3, riesgo, última entrada y
    problemas;
  - «Retrasado» que de verdad pueda aparecer;
  - una sola zona horaria;
  - un solo formato numérico.
- **F5-02 (A3-U-011, A3-U-012, A3-U-016, A3-U-018):**
  - contraste;
  - que la información no dependa solo del color;
  - pausa de la cinta en el móvil;
  - pestañas según APG;
  - sin desbordamiento en el móvil;
  - repintar sin cerrar lo que el usuario abrió.

  Para comprobarlo: `auditor3/scripts/3B_recorrido.js`, con Playwright, contra un panel local con datos de prueba
  (nunca contra el panel vivo con comandos).

### Fase 6 — validación (solo lo que puedes hacer tú)

- **F6-02:** deja preparado el prerregistro de la próxima hipótesis candidata con la población de producción. **No** lo
  registres sin que Roberto lo apruebe.
- **Lo que hacen otros:** F6-01 (revisión independiente) y F6-03 (campaña en testnet) los hacen otras personas o
  Roberto. Déjalos documentados como pendientes.

## 7. Cómo trabajar cada tarea y cómo aplicarla

Para cada tarea:

1. Reproduce el defecto **antes** de arreglarlo, con el script de la auditoría y en una copia, y guarda la salida.
2. Arregla.
3. Vuelve a ejecutar el script: tiene que cumplir el criterio de aceptación de la ficha.
4. Añade una prueba que falle sin el arreglo y pase con él.
5. Ejecuta la batería completa.
6. Haz el commit con el ID de la tarea y los hallazgos que cierra. Indica si cambia la huella.
7. Actualiza `registro_desarrollo/CORRECCIONES_AUDITORIA.md` y la lista de tareas.

Para aplicar los cambios en el PC:

- **Caso A:**
  - `/aplicarconfig`: escribe `comandos_panel.json` **sin BOM** con `[{"cmd": "/aplicarconfig", "id": "<algo>"}]`.
    Reinicia el bot, no el panel; mira el resultado en `comandos_resultado.json`;
  - el código del panel se carga reiniciando el panel o arrancando con `INICIAR.bat`;
  - si cambia `piloto_real`, el arranque tiene que ser manual, con `INICIAR.bat`, y lo hace Roberto;
  - solo aplica en el PC lo que Roberto haya revisado y fusionado, salvo que te diga lo contrario.
- **Caso B:** al cerrar cada fase, deja a Roberto los pasos exactos: qué rama revisar, cómo fusionarla, `git pull` en
  el PC, y si basta con `/aplicarconfig` o hace falta reiniciar el panel o arrancar con `INICIAR.bat`.
- **En los dos casos, después de aplicar:** comprobar en vivo que el bot sigue en marcha, que el Taller no da «mal» y
  que la primera señal que cumpla las reglas vigentes se abre.

## 8. Entrega al final de cada fase y al final del encargo

Al terminar cada fase, escribe un resumen corto en el chat y sigue con la siguiente. Al final, la entrega completa:

- **Ramas subidas**, con la lista de commits y, por cada tarea, los IDs cerrados y si cambió la huella.
- **Número de pruebas**, antes y después.
- **Tabla de cobertura** en `registro_desarrollo/CORRECCIONES_AUDITORIA.md`: cada uno de los 104 hallazgos únicos de
  `06_REGISTRO_HALLAZGOS.md` con su estado:
  - corregido, con el commit;
  - pendiente de una decisión de Roberto, con la pregunta;
  - fuera del encargo (la contraseña del panel, testnet, claves de Telegram y el export de TradingView);
  - no se pudo, con el motivo.

  Ningún ID puede quedar sin estado.
- **`ESTADO_ACTUAL.md` y la sección de cambios de `CLAUDE.md`**, actualizados (número de pruebas incluido).
- **Respuesta a «¿por qué no opera?»** después de los cambios, con las cifras del paso 0.1 repetidas. En el caso B, si
  los cambios aún no están aplicados en el PC, dilo.
- **Lista de lo que queda en manos de Roberto:** decisiones sin contestar, ramas por fusionar y pasos en el PC.
- **Ninguna afirmación de que «ahora gana».** La auditoría concluyó que ninguna estrategia tiene ventaja demostrada.
  Lo que se arregla es que el bot funcione, mida bien y diga la verdad.

FIN DEL PROMPT
