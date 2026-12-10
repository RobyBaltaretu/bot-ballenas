# Auditoría integral 2026-12 · Auditor 3 · Parte 3B: producto, UX/UI y recorridos de punta a punta del panel

- **Código auditado:** commit `8c7a665` (HEAD `6f45f48`, que solo añade inventario y evidencias).
- **Fechas:** del 09/12/2026 al 10/12/2026.
- **Archivos:** `panel.py`, `taller.py`, `panel_web/index.html`, `panel_web/assets/app.css` y todo
  `panel_web/assets/js/**` (25 módulos), en total 9 635 líneas.
- **Entregables:**
  - `hallazgos_3B.jsonl`: 22 hallazgos, A3-U-001…022;
  - `cobertura_3B.tsv`;
  - `scripts/3B_*`;
  - `resultados/3B_*` y `resultados/capturas/` (capturas a escala 2).
- **Seguridad:**
  - Panel en vivo: solo peticiones GET. Todo lo demás lo aborta `page.route`: 0 peticiones abortadas en 4 recorridos.
    No se pulsó ningún botón de comando.
  - Hyperliquid: solo `POST /info` público (allMids, candleSnapshot, metaAndAssetCtxs).
  - Sin secretos, sin LLM y sin tocar git ni el código.

---

## 1. Resumen

El panel es técnicamente sólido:
- 0 errores de consola, 0 peticiones fallidas y 0 respuestas ≥ 400 en 244 pantallas: 61 por recorrido, en local y en
  vivo, en escritorio y en móvil;
- CSP estricta y DOM sin `innerHTML`;
- foco visible, «reducir movimiento» respetado y 10 MB de memoria;
- las velas que sirve coinciden al 100 % con Hyperliquid;
- 11 de 12 precios de entrada y salida caen dentro de su vela real, y el que no (XMR) se explica por la ampliación.

**Como producto, no responde bien a las preguntas que importan.** De las 10 preguntas del encargo:
- **4 se responden** en < 30 s y sin ambigüedad: la 4, la 5 (con reparos), la 6 y la 7;
- **3 a medias**: la 1, la 9 y la 10;
- **3 no se responden o se responden de forma contradictoria**: la 2, la 3 y la 8.

Lo más grave (todo P2; no hay P0 ni P1 en esta parte, porque nada de esto cambia la operativa):

1. **«¿Cuánto gana?» tiene cuatro respuestas** a la vez (A3-U-001):
   - 43 operaciones y +36,98 $ en Inicio;
   - 42 y +36,98 $ en Por vía;
   - 40 y +36,98 $ en el informe;
   - 52 operaciones, **+26,88 $** y R medio **−0,027** en Historial.

   Solo el saldo (268,98 − 232) dice cuál cuadra.
2. **El gráfico del saldo enseña una caída que no existe** (A3-U-019): línea plana que cae en vertical y «▼ −0,00 $» en
   rojo. Se reprodujo dos veces en vivo, a las 06:30 y a las 12:41 UTC del 10/12. Es un redondeo distinto entre el
   historial y el saldo vivo, más una autoescala sin rango mínimo.
3. **«¿Por qué no opera?» no tiene respuesta** (A3-U-003, A3-U-022):
   - el bot lleva 7 días sin entradas (la última, HYPE, el 03/12 08:14 UTC) y la portada dice «✓ Todo en orden · entradas
     permitidas»;
   - el motivo real está en el ledger y el panel no lo agrega. Las rupturas de los 10 mercados del piloto piden stops del
     12,8 al 20,9 %, por encima del límite del 12 %, desde el 05/12; del 03/12 al 05/12 estaban las 3 posiciones ocupadas.
4. **El panel dice que «el cerebro decide qué se opera»** (Inicio → Control, Taller, ficha del cerebro) y atribuye la
   última entrada a «cerebro en exploración» (A3-U-002). Hoy quien decide es la configuración: ruptura y fuerza en
   `SIMULADO_VALIDACION`, por decisión de Roberto. La única vista que lo dice bien es Estrategias → «Qué se opera».
   `registro_desarrollo/NOTAS_TAREAS.md:69` ya lo apuntaba como pendiente («se corrige en P09-T01/T06») y sigue igual.
5. **La IA de noticias recomienda operar en negrita**, con frases como «Mantener posición larga moderada en XMR y BTC…» y
   «▲ COMPRA», aunque su marcador va peor que «decir siempre compra»: 40,9 % frente a 59,1 % a 24 h (A3-U-013).
   A eso se suma un «riesgo informativo 81 (crítico)» en rojo con 0 acontecimientos críticos (A3-U-020).
6. **La portada no enseña el saldo, las posiciones ni el resultado** en la pestaña por defecto. La cabecera gasta su
   espacio en «Variantes 1098 · Listón t 3,0» y el embudo dice «En simulado: 4 estrategias activas», cuando solo pueden
   abrir 2 (A3-U-009).
7. **El Taller marca en verde subsistemas que no vigila**: carry, TMI, noticias e inteligencia, y liga. Una agresiva
   parada también sale en verde (A3-U-005). Además, la portada dice «Todo en orden» mientras el Taller dice «Hay cosas
   que revisar».

## 2. Método y evidencias

| Qué | Cómo | Resultado |
|---|---|---|
| Revisión estática | Lectura del 100 % de los archivos asignados (ver `cobertura_3B.tsv`) | Base de todos los hallazgos |
| Panel local | Copia privada del repositorio sin `.git` ni `.env` (405 MB) con los datos del 29/11. `scripts/3B_lanzar_panel_local.py` arranca `panel.main()` en 127.0.0.1:8791 sin el bot y sin los hilos de noticias y veredicto | Recorridos en escritorio y móvil: 15 vistas y 61 pantallas cada uno |
| Panel en vivo | `https://bot.kreatyalabs.com`, solo GET, el 10/12/2026: 06:30–06:38 UTC recorridos; 12:37–12:43 UTC desplegables y capturas del informe | Recorridos en escritorio y móvil: 15 vistas y 61 pantallas cada uno |
| Recorrido | `scripts/3B_recorrido.js` (Playwright 1.63, Chromium): pulsa cada pestaña `role=tab` de cada vista y captura cada pantalla. En cada una mide contraste, nombre accesible, objetivos < 24 px, ancho, nodos y h1. Prueba el foco con 40 pulsaciones de Tab, 60 s de reposo con recuento de peticiones, la memoria, y la vista con y sin `reducedMotion` | `resultados/3B_recorrido_{local,vivo}_{escritorio,movil}.json` |
| Frontal frente a backend y exchange | `scripts/3B_vivo_comparar.py` sobre los JSON de `/api/*` en vivo y `POST /info` de Hyperliquid | `resultados/3B_comparacion_vivo.json` |
| ¿Por qué no opera? | GET `/api/operaciones?estado=rechazada&estrategia=…` y `scripts/3B_motivos_rechazo.py` | `resultados/3B_motivos_rechazo_vivo.json` |
| Repintado | `scripts/3B_desplegables.js`: abre todos los `<details>` y espera un ciclo de refresco | `resultados/3B_desplegables_vivo.json` |
| Capturas del informe | `scripts/3B_capturas_informe.js` a escala 2 | `resultados/capturas/3B_*.png` (18) |

El móvil es el perfil «iPhone 13» de Playwright **emulado en Chromium**, porque en el entorno no hay WebKit. Los
recorridos usan la zona `Europe/Madrid` y el idioma `es-ES`. Las capturas a escala 1 de todas las pantallas están en
la carpeta privada: no se copian para no inflar el repositorio. Se pueden regenerar con el script.

## 3. Mapa de vistas y API

Las vistas salen de `app.js:12-28`. En escritorio, el menú lateral las agrupa en Cuenta, Operaciones, Evidencia,
Mercado, Experimento aparte y Salud. En móvil, la barra inferior tiene Cuenta, Operaciones, Evidencia y Más.

| Ruta | Título (h1) | Pestañas | API | Refresco |
|---|---|---|---|---|
| `#/inicio` | Inicio | Resumen · Cuenta (n) · Control | `/api/datos`, `/api/laboratorio`, `/api/objetivo`, `/api/agresiva` | datos 10 s (marco) |
| `#/operaciones`, `#/operacion/<id>` | Operaciones | En vivo · Historial · Descartes · Por vía · Piloto real · Ampliaciones · Proceso | `/api/operaciones`, `/api/operacion`, `/api/vias`, `/api/piloto`, `/api/ampliaciones`, `/api/proceso`, `/api/velas` | con datos |
| `#/actividad` | Actividad | — | `/api/feed`, `/api/feed/stream` (SSE), `/api/feed/tipos` | SSE |
| `#/estrategias`, `#/estrategia/<clave>` | Estrategias / nombre | Qué se opera · Laboratorio · En vivo · Cerebro y tendencia · Carry (2 patas) · Cartera de funding | `/api/laboratorio`, `/api/estrategia`, `/api/carry` | con datos; carry 30 s |
| `#/liga` | Liga de estrategias | — | `/api/liga` | 60 s |
| `#/objetivo` | Objetivo y analista | Veredicto · Semanas · Periodos · Resumen | `/api/objetivo` | — |
| `#/aprendizaje` | Aprendizaje | 3 | `/api/datos` | con datos |
| `#/ballenas` | Ballenas | Cuentas seguidas · Qué compran y venden · Binance y Bybit | `/api/datos` | con datos |
| `#/noticias` | Inteligencia de mercado (menú: «Noticias e inteligencia») | Resumen · Acontecimientos · Titulares · Calendario · Alertas · Evaluación · Fuentes | `/api/noticias`, `/api/inteligencia` | 5 min |
| `#/agresiva` | Cuenta agresiva | Resumen · Abiertas · Cerradas · Por regla · Sombra · Prueba con historia · Mathematical Indicator · Reglas del juego | `/api/agresiva` | 15/30 s |
| `#/sistema` | **Taller** (menú: «Salud») | Taller · Componentes · Incidentes · Registros · Contadores | `/api/taller`, `/api/observabilidad`, `/api/diagnostico`, `/api/incidente` | 30 s / 15 s |
| `#/configuracion` | Configuración | — | `/api/config`, `/api/config/historial` | — |
| `#/mas` | Más | — | — | — |

Además:
- **Cabecera y cinta** (`marco.js`): `/api/feed` cada 12 s y reloj cada 1 s.
- **En reposo**, en Inicio: 16 peticiones por minuto (feed 10, datos 6), medido igual en local y en vivo.
- **Endpoints de escritura** (`/api/comando`, `/api/config` POST, `/api/config/restaurar`): no se llamaron.

**Vistas que no existen** aunque `CLAUDE.md` las describa:
- la Mesa, el núcleo 3D, el Sónar de sombras y Ceto se retiraron en P09-T01;
- «Parte del mar» se retiró en P01-T07;
- sus endpoints (`/api/mesa`, `/api/sombras`) se retiraron en P09-T02.

`CLAUDE.md` todavía las describe como vigentes: es un asunto del documento, no del panel, y se anota en A3-U-010.

## 4. Las 10 preguntas del encargo (literales)

**Cómo se midió el tiempo:**
- Tiempos medidos en vivo: carga de la primera vista 4,4 s en móvil y 5,9 s en escritorio; documento listo en 0,8 y
  2,4 s.
- A eso se suma una estimación de unos 3 s por cada clic y unos 3–5 s por cada bloque que hay que leer. Ese tiempo de
  clic y lectura es una **estimación**, no una prueba con usuarios.
- Se parte de una persona que conoce el panel.
- «Sí» significa en < 30 s y sin ambigüedad.

| # | Pregunta (literal) | Dónde se responde | Respuesta que da el panel (vivo, 10/12) | Tiempo | ¿< 30 s y sin ambigüedad? | Hallazgos |
|---|---|---|---|---|---|---|
| 1 | ¿Qué está haciendo ahora el bot? | Franja «Simulado · En vivo · Solo lectura», cinta, Inicio → Cuenta («✓ Todo en orden»), Actividad | «Está vivo y sin posiciones». No dice qué hace: que vigila 10 mercados con 2 estrategias, que espera el cierre de 4 h ni que su última entrada fue hace 7 días. La cinta enseña sobre todo descartes de estrategias apagadas y ballenas | ~10 s para «vivo»; el resto no está | **Parcial** | U-003, U-004, U-009 |
| 2 | ¿Por qué está operando? | Bien: Estrategias → «Qué se opera» («Operan ahora · 2 … la pusiste tú a operar (configuración)») | Hay respuestas contradictorias: Inicio → Control, «Cerebro: quién decide qué se opera»; Taller, «El cerebro es el modelo que decide qué propuestas se operan»; Por vía, la última entrada como «cerebro en exploración»; embudo, «En simulado: 4 estrategias activas» | ~15 s si se sabe dónde; si no, > 30 s | **No (ambigua)** | U-002, U-009 |
| 3 | ¿Por qué no está operando? | Ninguna vista lo agrega. Descartes lista 3 329 rechazos sin el motivo en la fila; el motivo está en cada ficha | Inicio dice «Todo en orden · entradas permitidas». Lo que pasa de verdad (ledger, ver §6): desde el 05/12 los stops de ruptura en el piloto son del 12,8–20,9 % (límite 12 %); del 03/12 al 05/12 había 3 de 3 posiciones; los largos se vetan por el régimen bajista de BTC | > 2 min abriendo fichas una a una | **No** | U-003, U-022 |
| 4 | ¿Qué estrategia ha generado cada señal? | Historial, Descartes, Actividad, cinta y ficha («La operación en números», «Quién decidió») | Cada fila lleva su estrategia (`ruptura_4h`, `momentum_4h`…) | ~10 s | **Sí**. Reparos: la «vía» sale mal atribuida (U-002) y se usan nombres técnicos en unas vistas y «Ruptura» en otras | U-002 |
| 5 | ¿Qué está analizando la IA? | Noticias e inteligencia → Resumen y Titulares; Evaluación para el acierto | Acontecimientos con lectura de la IA, monedas, puntuaciones y propuestas «en sombra» | ~10 s | **Sí**, con reparos: posturas «▲ COMPRA» y consejos imperativos en negrita aunque el marcador va peor que la referencia (U-013); «riesgo 81 crítico» con 0 críticos (U-020); el menú «Objetivo y analista» sugiere un analista IA que está archivado (U-010) | U-013, U-020, U-010 |
| 6 | ¿Qué posiciones tiene abiertas? | Cabecera «Abiertas 0/3» (en todas las vistas), Inicio → «Cuenta (0)», Operaciones → En vivo; la agresiva en su tarjeta | 0 en la principal, la agresiva, el TMI y el carry. Coincide con `/api/datos` y `/api/agresiva` | ~5 s | **Sí** (la principal). Las posiciones del carry y del TMI solo están en sus vistas | U-009 |
| 7 | ¿Cuánto riesgo está asumiendo? | Cabecera «Riesgo 0,0 %», Inicio → Cuenta («Riesgo abierto 0,00 % · máximo 3,0 %») | 0 %, coherente con 0 posiciones y con el límite vigente del piloto (3 %) | ~5 s | **Sí** (principal). No hay vista que sume el riesgo de todas las cuentas simuladas. El cálculo con posiciones no se pudo contrastar: no había ninguna abierta | — |
| 8 | ¿Cuánto dinero gana o pierde realmente? | Inicio → Cuenta (saldo 268,98 $ desde 232 $); Historial; Por vía; informe del día | Cuatro cifras: 43 ops / 42 ops / 40 ops, todas a +36,98 $, y 52 ops a +26,88 $. Además, «▼ −0,00 $» en rojo con una caída falsa en el gráfico; la agresiva +2,19 $ aparte | ~15–20 s hasta el saldo, pero contradictorio | **No (ambigua)** | U-001, U-019, U-009 |
| 9 | ¿Qué estrategias funcionan mejor? | Estrategias (Laboratorio: t frente al listón; En vivo), Liga, Por vía, Objetivo | «Ninguna supera» (correcto). Pero el laboratorio es del 29/11 (11 días; el Taller lo marca), Por vía reparte por vías heredadas, Historial da R −0,027 y Por vía +0,145, y casi todas las muestras están por debajo de 30 | 20–30 s | **Parcial** | U-001, U-002, U-010 |
| 10 | ¿Qué problemas existen actualmente? | Salud → Taller («21 de 23 · Hay cosas que revisar»: laboratorio de 10,9 días y panel sin contraseña; Telegram pendiente); Incidentes · 0 | Lista correcta de lo que vigila, pero **no vigila** el carry, el TMI, las noticias ni la liga, ni que no haya entradas en 7 días. Inicio dice «Todo en orden» a la vez | ~10 s | **Parcial** | U-005, U-003, U-015 |

Resumen: **Sí 4** (preguntas 4, 5, 6 y 7) · **Parcial 3** (1, 9 y 10) · **No 3** (2, 3 y 8).

Las capturas de apoyo están en `resultados/capturas/`:
- `3B_vivo_inicio_resumen.png` y `3B_vivo_inicio_cuenta.png`;
- `3B_vivo_operaciones_{historial,por_via,descartes}.png`;
- `3B_vivo_estrategias_que_se_opera.png`, `3B_vivo_taller.png` y `3B_vivo_inteligencia_resumen.png`.

## 5. Recorridos por función (implementada / accesible / verificada)

«Verificada» quiere decir que el valor en pantalla se comparó con la API o con el exchange, o que se ejerció la
función. Los botones de comando se ven, pero **no se pulsaron** (regla de la auditoría).

| Función visible | Implementada | Accesible (escritorio / móvil) | Verificada | Nota |
|---|---|---|---|---|
| Franja «Simulado / En vivo / Solo lectura» | Sí | Sí / Sí | Parcial | «Retrasado» es inalcanzable; solo mira el latido del bot (U-004) |
| Cinta de eventos «LIVE» | Sí | Sí / Sí | Sí (frente a `/api/feed`) | Sin pausa táctil (U-012); motivos en inglés y en código |
| Cabecera (variantes, listón, abiertas, riesgo, reloj UTC) | Sí | Sí / Sí | Sí (0/3 y 0,0 % frente a `/api/datos`) | Gasta espacio en variantes y listón (U-009) |
| Inicio → Resumen: embudo | Sí | Sí / Sí (tira deslizable) | **Discrepa** | «En simulado: 4» con 2 operables (U-009) |
| Inicio → Resumen: «Necesita tu decisión» | Sí | Sí / Sí | Sí | «Nada pendiente» |
| Inicio → Resumen: informe del día | Sí | Sí / Sí | Sí (40 ops, +36,98 $) | Fechado en hora local y con «hoy» aunque los datos sean viejos (U-015); formato con punto decimal (U-021) |
| Inicio → Cuenta: saldo y gráfico 1D/1S/Todo | Sí | Sí / Sí | **Falla** | Caída falsa (U-019) |
| Inicio → Cuenta: «Todo en orden» | Sí | Sí / Sí | **Engañosa** | 7 días sin entradas (U-003) |
| Inicio → Cuenta: posiciones (carril stop · entrada · objetivos) | Sí | Sí / Sí | Solo en local (4 abiertas del 29/11) | En vivo no había posiciones |
| Inicio → Control: pausar, reanudar, cerrar todas | Sí | Sí / Sí (desactivados en solo lectura) | No pulsados | Botón rojo con contraste 2,79:1 (U-011) |
| Operaciones → En vivo | Sí | Sí / Sí | Sí (vacío = 0) | — |
| Operaciones → Historial (KPIs, tira de pulso, por días) | Sí | Sí / Sí | **Discrepa** | 52 ops / +26,88 $ (U-001); «completada» en abiertas (U-007); días locales (U-014) |
| Operaciones → ficha | Sí | Sí / Sí | Sí: precios frente a velas de HL, 11 de 12 dentro | XMR mezcla la ampliación (U-008) |
| Filtros, paginación y CSV del historial | Sí | Sí / Sí | Paginación sí; filtros y CSV no probados (solo código) | — |
| Operaciones → Descartes | Sí | Sí / Sí | Sí (3 329 en total) | Sin motivo en la fila (U-022) |
| Operaciones → Por vía | Sí | Sí / Sí | Sí frente a `/api/vias` | Vías heredadas (U-002) |
| Operaciones → Piloto real, Ampliaciones, Proceso | Sí | Sí / Sí | Se pintan sin error | Piloto: nivel 3 = 0 (coherente: no hay promovidas) |
| Actividad (SSE) | Sí | Sí / Sí | Sí: conecta y pinta | — |
| Estrategias → Qué se opera | Sí | Sí / Sí | **Sí, correcta** | La mejor respuesta a la pregunta 2 |
| Estrategias → Laboratorio, En vivo, Cerebro y tendencia | Sí | Sí / Sí | Sí | Laboratorio del 29/11; «tras el laboratorio del 22/11» (U-010); contraste de `.mes` (U-011) |
| Estrategias → Carry (2 patas) | Sí | Sí / Sí | Sí (0 ops, hilo vivo) | Si no hay datos, manda a «python -m carry.motor» (obsoleto, U-010) |
| Estrategias → Cartera de funding | Sí | Sí / Sí | Se pinta | — |
| Ficha de estrategia (ruptura, fuerza) | Sí | Sí / Sí | Se pinta | Contraste de los meses (U-011) |
| Liga de estrategias | Sí | Sí / Sí | Se pinta | Pliega los desplegables (U-018, reproducido) |
| Objetivo y analista | Sí | Sí / Sí | Sí: veredicto «cambiar de rumbo», periodo 3 | El nombre «analista» ya no corresponde (U-010) |
| Aprendizaje, Ballenas | Sí | Sí / Sí | Se pintan | — |
| Noticias e inteligencia (7 pestañas) | Sí | Sí / Sí | BTC 24 h: 2,51 % en el panel frente a 2,31 % en HL (último cierre de 1 h frente a marca de ahora: aceptable) | U-013, U-020; horas locales sin rotular (U-014) |
| Cuenta agresiva (8 pestañas, TMI incluido) | Sí | Sí / Sí | Universo: 9 monedas, todas ≥ 20 M$ en HL. Coincide | «Las 25 monedas» (U-010); pliega desplegables (U-018); desborda el móvil en local (U-016) |
| Salud → Taller (botones de arreglo) | Sí | Sí / Sí | Sí (20 ok · 2 aviso · 1 pendiente frente a `/api/taller`) | Cobertura incompleta (U-005); botones no pulsados |
| Salud → Componentes, Incidentes, Registros, Contadores | Sí | Sí / Sí (Componentes desborda en local) | Se pintan | U-016 |
| Configuración | Sí | Sí / Sí | Solo lectura: no se envió nada | No se puede comprobar en vivo que una configuración «se aplique» sin POST |
| Tema claro | Sí | Sí | Análisis estático del contraste (verde 4,46:1 sobre su fondo) | — |
| Reducir movimiento | Sí | Sí | Sí: 0 animaciones con `reduce`, 3–4 sin él | — |
| Mesa, Sónar de sombras, Parte del mar, núcleo 3D, Ceto | **No** (retiradas) | — | — | Solo quedan en `CLAUDE.md` |

## 6. Discrepancias entre frontal, backend y exchange

Fuente: `resultados/3B_comparacion_vivo.json` (10/12/2026, 06:26 UTC) y `resultados/3B_motivos_rechazo_vivo.json`
(12:43 UTC).

| Comprobación | Resultado | Detalle |
|---|---|---|
| Ganancia: Inicio frente a Historial, Por vía e informe | **FALLA** | Inicio: 43 ops, +36,98 $, 1 desconocida (desde la puesta a cero del 28/10). Por vía: 42 + 1, +36,98 $. Informe: 40, +36,98 $. Historial: 52, +26,88 $, R −0,027 (desde el 23/10). Saldo − inicial = +36,98 $. Conciliación: 52 = 43 + 9 operaciones anteriores a la puesta a cero (−10,10 $); 43 = 40 ejecutadas + 2 «entrada sin ejecutar» a 0 $ (SKY y CASHCAT) + 1 incompleta (kPEPE) |
| Gráfico del saldo frente al historial | **FALLA** | Historial de 24 h: 277 puntos, todos 268,9832; saldo vivo 268,98317… Se dibuja una caída del 100 % del alto (U-019) |
| Posiciones frente a allMids | OK (vacío) | 0 posiciones en todas las cuentas; no se pudo contrastar el precio |
| Velas `/api/velas` frente a candleSnapshot (BTC y HYPE, 48 h) | OK | 48 de 48 iguales, diferencia 0,0 % |
| Precios de las últimas 6 cerradas frente a la vela de 1 h de HL | 11 de 12 dentro | XMR 437,73 fuera de [442,9; 454,7]: es la media de la entrada (453,35) y la ampliación del día siguiente (406,10) (U-008) |
| «Vía» de las últimas entradas | **Discrepa** con `ESTADO_ACTUAL.md` | HYPE 03/12 y XMR como «cerebro_exploracion»; el cerebro solo mide (U-002) |
| Universo de la agresiva frente al volumen de HL | OK | 9 monedas; justo las 9 de HL con ≥ 20 M$. El texto dice «25» (U-010) |
| Radar del carry frente al funding actual de HL | Métrica distinta | Media reciente (BTC 5,63 %/año) frente a la tasa de ahora (10,95 %). El panel no dice que es una media (aclararlo en la etiqueta) |
| BTC 24 h (inteligencia) frente a prevDayPx de HL | Aceptable | 2,51 % frente a 2,31 %: último cierre de 1 h frente a marca de ahora |
| Frescura | OK, salvo el laboratorio | Bot 8 s, agresiva 34 s, TMI 33 s, carry 215 s, noticias 83 s, evaluación de inteligencia 27 min; laboratorio del 29/11 (11 días; el Taller avisa) |
| «Todo en orden» frente al Taller | **Discrepa** | La portada dice «Todo en orden» mientras el Taller dice «Hay cosas que revisar» (2 órdenes de trabajo) |
| «Entradas permitidas» frente a lo que ocurre | **Engañosa** | 7 días sin entradas. Motivos en el ledger desde el 03/12: ruptura_4h, 96 propuestas rechazadas (23 en el piloto). En el piloto: 13 por «máximo de posiciones abiertas (3)» entre el 03/12 y el 05/12; 8 por «stop 12,8–20,9 % fuera de límites (0,25–12 %)»; 2 por régimen de BTC. fuerza_4h: 4 propuestas, todas el 03/12 04:01, rechazadas como «solo sombra» (probablemente antes de aplicar la configuración del 03/12; no concluyente, para A1) |
| Embudo «En simulado: 4» frente a «Qué se opera: 2» | **Discrepa** | El embudo cuenta `activa=true`, no el estado efectivo (U-009) |

**No se detectaron datos simulados presentados como reales:**
- todas las cifras de dinero dicen «simulado» o «ficticio»;
- la franja dice «Simulado»;
- la agresiva se presenta como «experimento aparte · simulada e independiente».

## 7. Accesibilidad, móvil y rendimiento

| Aspecto | Medida | Referencia |
|---|---|---|
| Errores de consola, de página y peticiones fallidas | 0 en los 4 recorridos (244 pantallas) | — |
| Idioma | `lang="es"` | WCAG 3.1.1 |
| Encabezados | Un h1 por vista en las 15 | — |
| Nombre accesible | 0 controles sin nombre | WCAG 4.1.2 |
| Foco | Visible en los 40 primeros elementos con Tab (contorno o sombra) | WCAG 2.4.7 |
| Contraste | 8 grupos de fallos reales: `.peligro-btn` (blanco sobre #ff6b5e, **2,79:1** en local; en vivo sale 1,52 porque está desactivado por solo lectura); meses de las fichas de estrategia (2,24–4,38, texto de 9,6 px); filas «apagada» de la regleta (3,97, 10,8–11,1 px); «✕» del Taller (4,1, en local). Falsos positivos descartados: botón primario con degradado (1,01, la herramienta no lee degradados) y botones desactivados en solo lectura (3,64, exentos) | WCAG 1.4.3 (U-011) |
| Información solo por color | Meses y R en rojo/verde sin signo en las fichas | WCAG 1.4.1 (U-011) |
| Objetivos táctiles | 366 objetivos < 24 px en las 61 pantallas en vivo; casi todos `info-btn` de 18×18 | WCAG 2.5.8 (U-011) |
| Movimiento | La cinta solo se pausa con hover o foco, así que en el móvil no se puede parar. Con `reduce`, 0 animaciones | WCAG 2.2.2 (U-012) |
| Pestañas | `role=tab` + `aria-selected`, sin flechas, sin `aria-controls` ni tabindex itinerante | APG Tabs (U-012) |
| Desbordamiento a 390 px | En vivo: ninguno. En local (datos del 29/11): Salud → Componentes 398 px y Agresiva → Cerradas 413 px | U-016 |
| Carga | Documento listo en 0,8 s (móvil) y 2,4 s (escritorio); primera vista 4,4 / 5,9 s; local 0,1 / 3,6 s | — |
| Memoria y DOM | 10 MB; ~400–600 nodos por vista | — |
| Refresco en reposo | 16 peticiones por minuto en Inicio | Grafana: evitar refrescos innecesarios |
| Estado de la interfaz al refrescar | Agresiva, Liga y Estrategias pliegan lo desplegado (reproducido en vivo) | U-018 |

## 8. Hallazgos y correcciones priorizadas

| ID | Sev. | Verificación | Urgencia | Compl. | Título |
|---|---|---|---|---|---|
| A3-U-001 | P2 | reproducido | próxima fase | baja | Cuatro cifras distintas para «cuántas operaciones y cuánto ha ganado» |
| A3-U-002 | P2 | evidencia parcial | próxima fase | baja | El panel dice que el cerebro (o la exploración) decide, y así etiqueta lo abierto por configuración |
| A3-U-003 | P2 | reproducido | próxima fase | media | Nadie responde «¿por qué no está operando?» |
| A3-U-004 | P3 | estático | cuando se pueda | baja | «Retrasado» inalcanzable; la franja solo mira el latido del bot |
| A3-U-005 | P2 | estático | próxima fase | baja | El Taller da por sanos subsistemas que no vigila |
| A3-U-006 | P3 | estático | cuando se pueda | baja | `taller._json` con `json.load(fh)` (riesgo del WinError 5) |
| A3-U-007 | P3 | reproducido | cuando se pueda | baja | Abiertas como «completada»; no ejecutadas como «cerrada · 0,00 $» |
| A3-U-008 | P3 | reproducido | cuando se pueda | baja | El precio de entrada mezcla la ampliación (XMR) |
| A3-U-009 | P2 | reproducido | próxima fase | media | La portada no enseña saldo, posiciones ni resultado; el embudo dice 4 «en simulado» |
| A3-U-010 | P3 | estático | cuando se pueda | baja | Textos e instrucciones obsoletos |
| A3-U-011 | P3 | reproducido | cuando se pueda | baja | Contraste, información solo por color y objetivos de 18 px |
| A3-U-012 | P3 | estático | cuando se pueda | baja | Cinta sin pausa en el móvil; pestañas sin el patrón ARIA |
| A3-U-013 | P2 | reproducido | próxima fase | baja | Posturas COMPRA/VENTA y consejos imperativos de la IA, con un marcador peor que la referencia |
| A3-U-014 | P3 | estático | cuando se pueda | baja | Horas UTC y locales mezcladas sin rotular |
| A3-U-015 | P3 | reproducido | cuando se pueda | baja | Con datos viejos, las tarjetas siguen «sanas» y el informe se fecha hoy |
| A3-U-016 | P3 | reproducido | cuando se pueda | baja | Desbordamiento horizontal en el móvil |
| A3-U-017 | P3 | estático | antes de real | baja | (Para A2) Freno de contraseñas por IP detrás del túnel |
| A3-U-018 | P3 | reproducido | cuando se pueda | baja | El repintado pliega los desplegables |
| A3-U-019 | P2 | reproducido | próxima fase | baja | Caída falsa en el gráfico del saldo y «▼ −0,00 $» |
| A3-U-020 | P3 | reproducido | cuando se pueda | baja | «Riesgo informativo 81 (crítico)» con 0 críticos |
| A3-U-021 | P3 | reproducido | cuando se pueda | baja | Formato numérico mezclado (punto/coma, USD/$) |
| A3-U-022 | P3 | reproducido | próxima fase | baja | Descartes: sin motivo en la fila y mezcla las estrategias apagadas |

En resumen: 0 P0, 0 P1, **8 P2** y **14 P3**. Ninguno cambia la operativa del bot: todos son de presentación, salvo
U-006 (robustez de lectura) y U-017 (seguridad, para A2).

### Correcciones de producto, en orden

**Lote 1: que el panel no mienta.** Son P2 de complejidad baja; cada uno, horas y no días.

1. **U-019 Gráfico del saldo:**
   - redondear el saldo vivo como el historial;
   - fijar un rango mínimo del eje de ±0,5 % o ±1 $;
   - tratar |Δ| < 0,005 $ como 0, sin color ni flecha.
2. **U-001 Una cifra de resultado:**
   - un único cálculo «desde la última puesta a cero» que usen Inicio, Historial, Por vía e informe;
   - Historial, por defecto desde la puesta a cero, con un selector «todo el registro»;
   - el ámbito escrito junto a la cifra («desde el 28/10 · 43 cerradas · 1 sin resultado»);
   - una prueba que compare con saldo − inicial.
3. **U-002 Quién decide:**
   - que Inicio → Control, el Taller y la ficha del cerebro digan «El cerebro solo mide; opera lo que la configuración
     pone en `SIMULADO_VALIDACION`»;
   - que `via_decision` tenga la vía «configuración» (o «estado de la estrategia»);
   - que las vías heredadas salgan rotuladas como «anteriores al 02/12».
4. **U-013 IA:**
   - el acierto del marcador junto a cada postura;
   - atenuar las posturas mientras «no mejora a siempre compra»;
   - «opinión alcista/bajista de la IA» en vez de «COMPRA/VENTA»;
   - no destacar en negrita las recomendaciones imperativas, o reescribirlas en condicional.
5. **U-005 Taller y «Todo en orden»:**
   - comprobaciones de carry (hilo vivo y edad), TMI, noticias e inteligencia (edad de la última pasada) y liga;
   - una agresiva parada en ámbar;
   - que la tarjeta «Todo en orden» de Inicio use el mismo veredicto del Taller.

**Lote 2: responder lo que importa.** Son P2 de complejidad media.

6. **U-003 + U-022 «¿Por qué no opera?»:** en Inicio → Resumen, una tarjeta fija:
   - por ejemplo, con los datos del 10/12: «Última entrada hace 7 d · propuestas en el piloto desde el 03/12: 25 ·
     rechazadas por: máximo de posiciones (13), stop > 12 % (9), régimen de BTC (2)…»;
   - en ámbar si pasan más de N días sin entradas con las entradas permitidas.

   En Descartes:
   - el motivo corto en cada fila;
   - un filtro por defecto «solo estrategias que pueden operar».

   Los datos ya están en el ledger (`motivos_descarte`); `scripts/3B_motivos_rechazo.py` muestra el agregado.
7. **U-009 Portada:**
   - una tira fija arriba de Resumen: «Saldo · resultado desde 28/10 · abiertas n/3 · riesgo x/3 % · última entrada hace X
     · problemas n»;
   - el embudo y las variantes, a Estrategias;
   - la cabecera con saldo y resultado en vez de Variantes/Listón;
   - el embudo con el estado efectivo («Operan: 2»).

   Es el patrón de FreqUI: estado del bot y beneficio arriba, y operaciones abiertas y cerradas en la primera vista.

**Lote 3: claridad.** Son P3 de complejidad baja; se pueden agrupar en una tarea de «textos y formato».

8. **U-015:** atenuar las tarjetas y retirar «Permitidas» u «Hoy» cuando `frescura` sea vieja; fechar el informe con la
   fecha de los datos.
9. **U-004:** que «Retrasado» se pueda alcanzar (umbral distinto del de «caído»); «LIVE» solo si el feed es fresco.
10. **U-014 + U-021:** una zona horaria rotulada en todo el panel (UTC, como los límites) y un formateador es-ES para los
    textos del servidor.
11. **U-020:** el índice de riesgo informativo en gris y «sin calibrar» hasta que Evaluación lo valide, o que no sume
    por volumen.
12. **U-007 / U-008:** el estado «abierta» en las abiertas; «no ejecutada» fuera del recuento; la entrada original y la
    ampliación por separado en la lista.
13. **U-010:** limpiar los textos obsoletos y quitar de `CLAUDE.md` las vistas retiradas.
14. **Accesibilidad, U-011 / U-012 / U-016:**
    - `.peligro-btn` con texto oscuro o un rojo más oscuro (≥ 4,5:1);
    - `.mes` sin opacidad y con signo;
    - `info-btn` con zona táctil de 24 px;
    - un botón de pausa en la cinta;
    - flechas en las pestañas, `aria-controls` y tabindex itinerante;
    - `overflow-x:auto` en las tablas de Componentes y Cerradas.
15. **U-018:** conservar los `<details>` abiertos en el repintado, como ya hace `noticias.js`.
16. **U-006:** `taller._json` con `compat.leer_json`.
17. **U-017:** para A2, antes de poner contraseña.

**Lo que hace falta para que no vuelva a pasar:**
- añadir al repositorio una prueba de humo con Playwright, que hoy no existe (solo `tests/web/pruebas_estados.js`). Puede
  partir de `scripts/3B_recorrido.js`;
- que esa prueba falle ante errores de consola, desbordamiento a 390 px, pestañas que no pintan o textos que contradigan
  `estados_estrategia`.

`NOTAS_TAREAS.md:1265` dice de P09-T01: «Sin comprobar en el navegador».

## 9. Fuentes externas consultadas

**Límite común:** el entorno de la auditoría no resolvía `w3.org`, `w3c.github.io` ni `freqtrade.io` (ENOTFOUND con
WebFetch). Lo de esas fuentes se tomó de los resúmenes del buscador (WebSearch), consultados los días 09 y 10/12/2026,
no de la página completa. Las de Grafana y Playwright, también por resumen de búsqueda.

| Fuente | URL | Autor / fecha | Qué dice (lo usado) | Aplica a | Límites |
|---|---|---|---|---|---|
| WCAG 2.2, Understanding SC 1.4.3 Contrast (Minimum) | https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html | W3C WAI; WCAG 2.2, Recomendación del 05/10/2023 | 4,5:1 para el texto normal y 3:1 para el grande; los componentes inactivos están exentos | U-011 (y descartar los botones desactivados) | Resumen de búsqueda; contraste medido con colores calculados (sin degradados ni imágenes) |
| WCAG 2.2, Understanding SC 2.5.8 Target Size (Minimum) | https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum | W3C WAI, 2023 | Objetivos de al menos 24×24 px CSS, salvo excepciones de espaciado | U-011 (info-btn de 18 px) | No se evaluó la excepción por espaciado caso a caso |
| WCAG 2.2, Understanding SC 2.2.2 Pause, Stop, Hide | https://www.w3.org/WAI/WCAG22/Understanding/pause-stop-hide | W3C WAI, 2023 | Lo que se mueve más de 5 s junto a otro contenido necesita un mecanismo para pausarlo; los tickers son el ejemplo; técnica G186 | U-012 (cinta) | Resumen de búsqueda |
| ARIA APG, Tabs Pattern | https://www.w3.org/WAI/ARIA/apg/patterns/tabs/ | W3C WAI APG | Flechas entre pestañas, `aria-controls` y tabindex itinerante | U-012 | Es una guía de práctica, no un requisito normativo |
| Grafana, buenas prácticas de dashboards | https://grafana.com/docs/grafana/latest/visualizations/dashboards/build-dashboards/best-practices/ | Grafana Labs, documentación «latest» (sin fecha fija) | Consistencia entre paneles, documentación en el propio panel, evitar refrescos innecesarios y los paneles que no sirven a una pregunta | U-001, U-009, U-019, U-020 | Pensado para observabilidad, no para trading; se usó como criterio general |
| FreqUI (docs/freq-ui.md de Freqtrade) | https://gitcode.com/GitHub_Trending/fr/freqtrade/blob/develop/docs/freq-ui.md (espejo de GitHub; freqtrade.io no resolvía) | Proyecto Freqtrade, rama develop | La interfaz de referencia para bots de cripto muestra el estado del bot y el beneficio, listas de operaciones abiertas y cerradas y el modo dry-run | U-003, U-009, U-022 (qué debe estar en la primera vista) | Leído en un espejo y por resumen; no se ejecutó FreqUI |
| Playwright, Emulation | https://playwright.dev/docs/emulation | Microsoft | `devices`, `reducedMotion`, `timezoneId`, `locale` | Método (§2), U-016 | Sin WebKit: el iPhone 13 se emuló en Chromium |
| Playwright, Route | https://playwright.dev/docs/api/class-route | Microsoft | `route.abort()` / `continue()` para bloquear peticiones | Método (solo GET en vivo) | — |

**Documentos internos usados como especificación del estado vigente:**
- `ESTADO_ACTUAL.md`;
- `CLAUDE.md`;
- `registro_desarrollo/NOTAS_TAREAS.md` (P09-T01, P09-T02);
- `registro_desarrollo/DECISIONES.md` (ADR-004).

## 10. Causas raíz

1. **No hay una capa común de «hechos de la cuenta».** Cada vista y cada texto del servidor calcula y formatea por su
   cuenta:
   - conteo distinto (`resumen_cerradas`, `_estadistica`, `filtrar_operaciones`, informe de `veredicto.py`);
   - zona horaria distinta (`formato.js` local frente a resúmenes en UTC);
   - formato distinto (f-strings de Python frente a `formato.js`).

   Produce U-001, U-014, U-021 y U-008.
2. **La narrativa del panel no siguió a las decisiones de gobierno:**
   - el cerebro dejó de decidir (P09);
   - la investigación se congeló;
   - la Mesa se retiró;
   - el analista se archivó;
   - el carry pasó al bot;
   - la estrategia la decide la configuración (P13-F).

   Los textos están escritos a mano con fechas en JS y Python, sin una fuente única (`estados_estrategia`) que los
   alimente. `NOTAS_TAREAS.md:69` reconocía el texto del cerebro como pendiente. Produce U-002, U-010, U-009 (embudo con
   «activa») y U-013 (la IA pasó a «analista sénior» sin que la presentación se ajustara al marcador).
3. **La salud se mide por componente vivo y no por objetivo cumplido.** «Vivo», «datos frescos» y «entradas
   permitidas» se toman por «todo en orden»; no se vigila si el bot consigue operar, ni los subsistemas añadidos después
   del Taller del 18/11 (carry, TMI, inteligencia, liga). Produce U-003, U-005, U-004 y U-015.
4. **La portada se diseñó para la fase de investigación** (embudo, variantes, listón t) y no se reordenó al pasar a la
   fase de operar y medir. Produce U-009.
5. **Visualizaciones sin reglas de presentación:**
   - autoescala sin rango mínimo;
   - color decidido por el signo y no por la magnitud;
   - umbrales de color sin calibrar.

   Produce U-019, U-020 y U-011 (información solo por color).
6. **No se verifica en el navegador.** P09-T01 se cerró «sin comprobar en el navegador» y no hay pruebas de extremo a
   extremo de la interfaz. Por eso pasan los desbordamientos, los repintados que pliegan, los textos contradictorios y
   las cifras incoherentes. Produce U-016, U-018 y, en parte, todos los demás.

## 11. Lo que NO se verificó

- **Safari/WebKit real:** no está instalado (no se ejecutó `playwright install`, por regla). El móvil se emuló en
  Chromium.
- **Panel con contraseña** y freno de intentos (U-017): no hay `PANEL_PASSWORD`; no se probó contra el panel en vivo (no
  se hace fuzzing ni carga).
- **Comandos y configuración:** no se pulsó ningún botón ni se envió ningún POST. No se puede afirmar que «la
  configuración se aplica»; solo se leyó el código.
- **Posiciones abiertas en vivo:** no había ninguna el 10/12, así que no se contrastaron el carril, el PnL no realizado,
  la liquidación ni el riesgo por posición con allMids. Sí se pintaron en local, con la foto del 29/11 (4 abiertas), sin
  comparar con el exchange.
- **La foto del 09/12** (`evidencias/vivo_20261209T1050Z/`): no se sirvió con un servidor simulado. Se usó una foto propia
  del 10/12 (GET en vivo), guardada en la carpeta privada.
- **Filtros del historial y exportación CSV:** solo se revisó el código.
- **Tema claro:** solo el análisis estático del contraste.
- **Lector de pantalla real** (NVDA, VoiceOver): no disponible; solo se comprobaron los nombres accesibles y los roles.
- **Tiempos de las 10 preguntas:** la carga está medida; los clics y la lectura son estimados. No hubo pruebas con
  usuarios.
- **fuerza_4h:** que sus 4 propuestas del 03/12 04:01 salieran como «solo sombra» probablemente se debe a que la
  configuración del 03/12 se aplicó después. No se comprobó: es asunto de A1/A2.

## 12. Archivos

- `auditoria_integral_2026-12/auditor3/informe_3B.md` (este documento).
- `auditoria_integral_2026-12/auditor3/hallazgos_3B.jsonl` (22 hallazgos, generados por `scripts/3B_hallazgos.py`).
- `auditoria_integral_2026-12/auditor3/cobertura_3B.tsv`.
- `auditoria_integral_2026-12/auditor3/scripts/`:
  - `3B_lanzar_panel_local.py`, `3B_recorrido.js`, `3B_vivo_comparar.py`;
  - `3B_motivos_rechazo.py`, `3B_desplegables.js`, `3B_capturas_informe.js`, `3B_hallazgos.py`.
- `auditoria_integral_2026-12/auditor3/resultados/`:
  - `3B_recorrido_{local,vivo}_{escritorio,movil}.json`;
  - `3B_comparacion_vivo.json`, `3B_motivos_rechazo_vivo.json`, `3B_desplegables_vivo.json`;
  - `capturas/` (18 PNG a escala 2: 14 en vivo y 4 locales).
