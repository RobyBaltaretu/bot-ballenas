# Prompt: rediseño completo del panel (front) del bot de ballenas

Copia todo lo que hay entre las dos líneas `=====` y pégalo al diseñador o al agente que vaya a rehacer el front.
Describe la aplicación tal como está en `main` el 02/12/2026.

=====

Eres un diseñador de producto y desarrollador front-end sénior. Vas a **rediseñar por completo el panel web** del
«Bot de ballenas», un bot de trading para Hyperliquid (futuros perpetuos de cripto) escrito en Python, de un único
propietario, Roberto. El objetivo es un front **moderno, limpio, responsive y con un acabado visual muy premium**, con
detalles de «escritorio de trading» que llamen la atención. Pero sigue siendo una herramienta de control de riesgo:
**nada visual puede esconder información, inventar datos ni facilitar una acción peligrosa**.

Repositorio: `RobyBaltaretu/bot-ballenas`, carpeta `panel_web/` (el panel nuevo) y `panel.py` (el servidor).
Idioma de toda la interfaz: **español de España**, con un lenguaje llano y explicaciones cortas.

---

## 1. Qué es la aplicación (contexto imprescindible)

### El bot

- **Modos**:
  - **simulado**: dinero ficticio con precios reales; es el modo actual.
  - **shadow**: sin órdenes; solo apunta lo que haría.
  - **real**: bloqueado por diseño. Necesita una promoción con `promocion.py`, la aprobación expresa de Roberto y quitar
    un cerrojo en el código.
- **Estrategias**:
  - Proponen operaciones al cierre de las velas de 1 h y 4 h.
  - Cada una tiene un estado: `SOMBRA` (se sigue «en papel», sin dinero), `SIMULADO_VALIDACION` (opera en la cuenta
    simulada), `RECHAZADO` (archivada) y otros.
  - Hoy operan en simulado `ruptura_4h` y `fuerza_4h`, con los límites del piloto real (1 % de riesgo por operación,
    3 % de riesgo abierto, 3 posiciones, 2x) y solo en 10 monedas: BTC, ETH, SOL, HYPE, ZEC, TRUMP, NEAR, XMR, WLFI y
    XRP. El resto se mide en sombra.
- **Sombra**: el bot sigue la operación como si se hubiera hecho, con precios reales y costes, sin tocar dinero. Su
  resultado es **hipotético** y el front tiene que distinguirlo siempre del simulado y del real.
- **Unidad R**: el resultado de una operación medido en «riesgos». 1 R es lo que se pierde si salta el stop. Es la
  unidad que se usa para comparar estrategias.
- **Liga de estrategias**:
  - Todas las estrategias se miden igual en sombra y pueden subir **solas, y solo en simulado**, por niveles: SOMBRA →
    PROBATORIO (0,25 %) → CONFIRMATORIO (0,5 %) → APROBADO (1 %).
  - Nunca suben solas a testnet ni a real.
  - Se comparan contra referencias: el mercado, para las direccionales; la regla base sin filtros, para la agresiva.
- **Cuenta agresiva**: experimento aparte, con su propia cuenta ficticia de 232 $.
  - Opera solo `ruptura_15m` en largo, con stop ≥ 2 %.
  - Arriesga un 5 % por operación, hasta 20x de apalancamiento y 3 abiertas a la vez.
  - Tiene una «gemela» que opera las mismas señales con un tamaño normal (2 %, ≤ 5x).
  - No suma a la cuenta principal.
- **Carry de funding**: estrategia de dos patas (largo al contado + corto en el perpetuo) para cobrar el funding.
  Usa su propia cuenta ficticia y corre en un hilo dentro del bot.
- **Laboratorio**: cada domingo valida estrategias con datos históricos (walk-forward, holdout sellado, t por días,
  DSR, PBO). El **cerebro** (un modelo ridge) solo mide; ya no decide.
- **Ballenas**: cuentas grandes de Hyperliquid que se observan. Solo informan.

### Reglas de seguridad que el front NO puede romper (obligatorio)

1. **Ninguna pantalla aprueba nada.** Promociones, real y testnet se deciden fuera del panel. Las tarjetas de
   «Necesita tu decisión» solo informan y enlazan.
2. Los **únicos comandos** que puede enviar el panel son estos. El servidor los vuelve a filtrar y el bot los vuelve a
   validar.

   | Comando | Qué hace |
   |---|---|
   | `/pausa` | Pausa las entradas nuevas |
   | `/reanudar` | Reanuda las entradas |
   | `/cerrarbot` | Cierre de emergencia de todas las posiciones del bot. Exige marcar TODAS las posiciones y escribir `CERRAR-BOT` |
   | `/stopmanual` | Mueve el stop de UNA operación abierta (solo simulado) |
   | `/tpmanual` | Pone o quita el objetivo de UNA operación abierta (solo simulado) |
   | `/aplicarconfig` | Reinicio ordenado del bot |
   | `/laboratorio` | Lanza el laboratorio |
   | `/investigacion` | Lanza la investigación |

   - Los arreglos del Taller solo son `/reanudar`, `/aplicarconfig`, `/laboratorio` y `/investigacion`.
   - No añadas ningún comando nuevo.
3. **Solo lectura desde fuera**. Si `meta[name="panel-solo-lectura"]` vale `1` (panel abierto por el túnel), todos los
   botones de acción salen desactivados y se dice por qué.
4. El token del panel está en `meta[name="panel-token"]` y va **solo** en la cabecera `X-Panel-Token` de los POST.
   Nunca en la URL, en `localStorage` ni en registros.
5. **No mostrar secretos.** Nunca muestres `.env`, claves ni tokens. De `.env` el backend solo dice si una variable
   tiene valor.
6. **Evidencia negativa visible.** Los números negativos se muestran igual de grandes que los positivos. El color nunca
   es la única pista: siempre hay texto o un icono. Ordenar no es recomendar.
7. **Lo modelado o estimado se etiqueta como tal**: «hipotético», «modelado», «estimado», «sin dato». Distingue «— sin
   dato» de «0» y de «ninguno».
8. **Datos viejos.** Si el bot no da señales o los datos son viejos, la interfaz lo grita: estado «Sin conexión» y los
   últimos datos marcados como antiguos.

---

## 2. Arquitectura técnica que hay que respetar

- **Servidor**: `panel.py` sirve `panel_web/index.html` en `/` (127.0.0.1:8080; acceso remoto opcional por túnel de
  Cloudflare) y los archivos de `panel_web/assets/`. No cambies el backend salvo que sea imprescindible, y en ese caso
  documéntalo.
- **CSP estricta** (`panel.CSP_WEB`):

  ```
  default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self';
  frame-ancestors 'none'; base-uri 'none'; form-action 'none'; object-src 'none'
  ```

  - Nada de CDN, Google Fonts ni scripts de terceros.
  - Las fuentes y los iconos van **alojados en `panel_web/assets/`**.
  - Nada de `<script>` ni `<style>` en línea, ni atributos `style="..."` en el HTML. Sí se pueden fijar propiedades
    desde JS con CSSOM (`el.style.setProperty`), como hace hoy `dom.h` con `estilo`.
- **Sin compilación ni Node**: módulos ES nativos (`import`/`export`) servidos tal cual. Puedes reorganizar archivos,
  pero el resultado tiene que funcionar copiando la carpeta. Nada de React, frameworks con build ni npm.
- **El DOM se construye con `dom.h()`** (usa `textContent`), **nunca con `innerHTML`**, `outerHTML` ni
  `insertAdjacentHTML`, y sin `onclick` en el HTML. Hay pruebas que lo comprueban (`tests/test_panel_web.py` y
  similares): tienen que seguir pasando.
- **Estado y refresco**:
  - `estado.js` consulta `/api/datos` cada 10 s, y también al volver a la pestaña. Las vistas se suscriben y tienen
    `entrar(main, arg)`, `salir()` y, opcionalmente, `actualizar(estado)`.
  - La cinta de eventos (`marco.js`) consulta `/api/feed` cada 12 s.
  - Actividad usa SSE (`/api/feed/stream`) y, si falla, consulta cada 5 s.
  - Los datos lentos se piden cada 5 min.
- **`localStorage`**: solo para preferencias (`panel.tema`, `panel.experto`, la pestaña recordada), siempre dentro de
  `try/catch`.
- **Enrutado por hash**: `#/vista/argumento`. Si cambias rutas, mantén las antiguas como alias.
- **Accesibilidad**:
  - enlace «Saltar al contenido», `aria-current`, `aria-live` en los mensajes de comandos, `role="progressbar"` en las
    barras;
  - diálogo de ayuda nativo `<dialog>`;
  - contraste ≥ 4,5:1;
  - `prefers-reduced-motion` apaga **todas** las animaciones;
  - todo se puede usar con el teclado.
- **Tema**: oscuro tipo «terminal» por defecto y claro opcional (`html[data-tema="claro"]`). Hoy los tokens están en
  `:root` de `assets/app.css`: fondo `#06080a`, superficie `#0c1013`, texto `#dbe4e8`, verde `#3ddc97`, rojo
  `#ff6b5e`, ámbar `#f2b84b`, enlace `#6fd6ff`, radio 12 px, fuente mono para las cifras.
- **Componentes que existen hoy** y que puedes rediseñar manteniendo su API:

  | Archivo | Qué contiene |
  |---|---|
  | `dom.js` | `h`, `reemplazar`, `pestanasVista` (pestañas por vista con barra pegada arriba), `tabla`, `chip`, `seccion`, `plegable`, `listaDef`, `vacio`, `errorCarga`, `escribiendo` |
  | `grafico.js` | `graficoLinea` (SVG con cursor, cifra viva y pie de variación), `graficoVelas` (velas con niveles de stop, entrada y objetivos, y marcas de eventos) |
  | `anim.js` | `cifraViva` (cifras que cuentan hacia su valor), `marcarEntrada` (entrada escalonada), un bus de eventos (`emitirEvento`/`alEvento`), `chispa` (minigráfico) |
  | `info.js` | Diálogos «ⓘ» de ayuda con un glosario |
  | `formato.js` | `usd`, `pct`, `precio`, `num`, `conSigno`, `resultado` (colorea con signo), `fecha`, `hace`, `frescura`, `lado` (Largo/Corto), `duracion` |

---

## 3. Estructura general (marco)

### Cabecera (fija arriba)

- **Marca**: «Ballenas // bot» con el icono. Enlaza a Inicio.
- **Franja de estado**, con píldoras y su explicación al pasar el ratón:
  - el modo: Simulado (info), Shadow (aviso) o REAL (rojo);
  - el estado del bot: «En vivo», «Retrasado», «Sin señales» o «Bot sin datos»;
  - «Entradas bloqueadas», con los motivos;
  - «N incidentes», que enlaza a Salud;
  - «Sin conexión» y «Estado: desconocido» si falla el panel;
  - «Solo lectura» por el túnel.
- **Contadores**: variantes probadas, listón t, abiertas/máximo y riesgo abierto %. Las cifras «cuentan» al cambiar.
- **Reloj UTC** que avanza cada segundo.
- **Navegación móvil**: barra inferior con 4 secciones: Cuenta (`#/inicio`), Operaciones, Evidencia (`#/estrategias`)
  y Salud (`#/mas`, que en el móvil agrupa Salud, Experimentos y el resto).
- **Cinta «LIVE»**:
  - Teletipo horizontal infinito con los últimos 25 eventos (primero los del bot y luego los del mercado, sin repetir):
    hora, tipo (señal, aprobada, descartada, orden, fill, entrada, salida, cierre, stop movido, protección, sombra,
    alerta, error, ballena, grande, liquidación, datos, reconexión, fuente) con su tono, moneda y detalle.
  - Va a unos 45 px/s y se para al pasar el ratón.
  - Cada evento nuevo (como mucho 4) se emite al bus para que otras piezas reaccionen.

### Menú lateral (escritorio, más de 860 px)

Va pegado bajo la cabecera, con grupos e insignias:

- **Cuenta:** Inicio.
- **Operaciones:** Operaciones (insignia con las abiertas) y Actividad (punto «vivo»).
- **Evidencia:** Estrategias (insignia con las aspirantes), Liga de estrategias, Objetivo y analista, Aprendizaje y
  Ballenas.
- **Experimento aparte:** Cuenta agresiva.
- **Salud:** Salud (insignia con los incidentes), Configuración y Más.
- **Pie:** «● bot en marcha / ○ sin señales», «foto hace X» y «modo · red».

### Comportamiento global

- El título de la pestaña del navegador lleva delante las abiertas: «(3) Inicio · Bot de ballenas».
- Al entrar en una vista, el contenido aparece escalonado (~1,6 s; se apaga con «reducir movimiento»).
- Diálogo de ayuda «ⓘ» en todo término técnico: R, stop verificado, funding, resultado neto, límites, etapas…
- Estados de carga («Cargando…»), vacío (con explicación de por qué está vacío) y error (con el mensaje, sin pantalla
  rota) en **todas** las vistas.
- **Modo experto** (interruptor en «Más»): añade columnas técnicas (origen, comisiones…) y tablas en lugar de tarjetas.

---

## 4. Pantallas, una a una (todo lo que tiene que seguir existiendo)

### 4.1 Inicio / Cuenta (`#/inicio`, `vistas/inicio.js`, vista ancha)

**Bloque de atención**, arriba si hay algo grave:

- «Requiere tu atención» con avisos de este tipo:
  - el bot no ha escrito datos / no da señales (y desde cuándo);
  - precios obsoletos (no abre);
  - la cuenta no cuadra con el registro;
  - entradas bloqueadas (cada motivo);
  - posiciones antiguas sin identificar;
  - modelo del cerebro no disponible;
  - sin conexión con el panel (lo de abajo son los últimos datos).
- Si no hay nada: «✓ Todo en orden», con el bot activo, los datos frescos y si las entradas están permitidas o en
  pausa.

**Pestañas**: Resumen · Cuenta (N) · Control.

**Resumen**

1. **Tubería de idea a dinero real**: una fila de pasos con cifra, barra en escala logarítmica que se estrecha y pie:
   - Ideas (probadas por la noche);
   - Variantes (con el laboratorio);
   - Aspirantes (seguidas en vivo);
   - Superan el lab;
   - En simulado (destacado: estrategias activas);
   - En real (solo con tu aprobación).
2. **«Necesita tu decisión»**: tarjetas que enlazan, nunca aprueban:
   - promoción apta para revisión;
   - idea de investigación lista;
   - vigilancia: una estrategia rinde peor y se le ha bajado el tamaño;
   - entradas en pausa;
   - preregistro con veredicto (confirmada o rechazada).

   Si no hay nada: «Nada pendiente. El bot sigue acumulando evidencia».
3. **«Informe del día»**: los 3 primeros hallazgos del informe determinista (calculado por código, sin IA) y un enlace
   al informe completo.
4. **Tarjeta «Experimento aparte · Cuenta agresiva»**: valor de la cuenta (variación en $ y % desde el inicial),
   abiertas, cierres en vivo, etapa y estado. Lleva la nota «no suma a la principal; su historia pierde: lo que gane en
   vivo aún no es evidencia de ventaja».

**Cuenta**

1. **Portada del saldo**:
   - etiqueta según el modo: «Saldo SIMULADO (ficticio)», «Saldo teórico (shadow)» o «Valor de la cuenta (REAL)», con
     su ⓘ;
   - cifra grande y variación del periodo ($ y %, verde o rojo con texto);
   - desglose: cerradas en el periodo (n, resultado, «sin resultado») y abiertas ahora (n y resultado);
   - **gráfico de línea del saldo** (una muestra cada 5 min) con cursor que actualiza la cifra;
   - selector de periodo (botones `aria-pressed`);
   - pie: «Dinero ficticio con precios reales · saldo leído hace X».
2. Bloque de atención si no había nada grave.
3. **Posiciones** («N de máx.»): lista con estos datos.
   - Avatar con el ticker, coloreado por lado.
   - Moneda, lado y cantidad, «entrada → precio de marca» y su antigüedad. Marca «cartera de funding» o «exploración»
     si toca.
   - A la derecha: resultado abierto en $, stop y objetivos (obj. 1 ✓ si se cumplió) y un chip de protección: «Stop
     confirmado», «Stop SIN CONFIRMAR» o «Stop desconocido» si no hay conciliación reciente.
   - Al tocar una posición se abre su ficha. En simulado: «Toca una posición para ajustar su stop u objetivo».
   - Si hay intenciones shadow abiertas, se listan aparte.
4. **Resumen**, en tarjetas:
   - Hoy UTC: $ y % frente al límite del día;
   - resultado abierto;
   - margen libre;
   - riesgo abierto % frente al máximo;
   - operaciones hoy frente al límite;
   - entradas: permitidas o en pausa, con los bloqueos.

**Control**

1. **Avisos recientes**: los 5 últimos, con su severidad (error o aviso) y un enlace a Actividad.
2. **Límites de pérdida y de actividad** (plegable): barras de progreso para la pérdida del día, la pérdida de la
   semana, la caída desde el máximo y las operaciones de hoy. Ámbar al 60 %, rojo al 90 %. Nota: «Al llegar a un límite
   no se abre nada nuevo».
3. **Cerebro: quién decide qué se opera** (plegable): tabla por intervalo con el veredicto del laboratorio, si decide
   en este modo, hasta cuándo se entrenó y su identidad. Contadores: entra, no entra, se abstiene.
4. **Camino a dinero real** (plegable): cuántas estrategias están aprobadas para real (hoy ninguna) y un enlace.
5. **Controles del bot** (plegable): «Pausar entradas nuevas» y «Reanudar entradas». Al pulsar, mensaje en vivo:
   «Enviado al bot; esperando su confirmación…», y después «Hecho: …» o el error. **Lo confirma el bot**, que se
   consulta con `/api/resultado?id=`.
6. **«Emergencia: cerrar posiciones»** (plegable en rojo):
   - casillas con todas las monedas abiertas (hay que marcarlas **todas**);
   - un campo para escribir `CERRAR-BOT`;
   - el botón peligroso;
   - desactivado en shadow, sin posiciones o en solo lectura.

### 4.2 Operaciones (`#/operaciones`, `vistas/operaciones.js`)

Pestañas: **En vivo (N) · Historial · Descartes · Por vía · Piloto real · Ampliaciones · Proceso**.

- **En vivo**:
  - Una tarjeta por posición abierta. Cabecera con avatar, moneda, lado, cantidad y resultado abierto.
  - **Carril**: una barra horizontal con las marcas stop · entrada · obj. 1 · objetivo y un punto «ahora» que se mueve
    con el precio. El tramo entre la entrada y «ahora» va en verde si gana y en rojo si pierde.
  - Datos: cantidad, entrada, importe, apalancamiento, margen y riesgo $.
  - Pie: stop confirmado o sin confirmar, «ampliada +x», distancia al stop % (en aviso si es menor de 0,6 %), estrategia
    y «abierta hace».
  - Se repinta en cada consulta. Si no hay posiciones, un estado de reposo animado («El bot está vigilando…»).
  - Limpia un texto heredado: el estado vacío aún dice «pregúntale a la Mesa», y la Mesa ya no existe. Enlaza al
    Historial o a la pestaña Descartes (por qué se descartó cada señal).
- **Historial**:
  - **KPI**: cerradas (con el filtro), resultado neto (tras comisiones y funding), R neto medio y un **anillo** con el %
    de ganadoras.
  - **Tira de pulso**: barritas de las últimas 24 cerradas, con altura según |R|, verdes o rojas, enlazadas a cada
    operación.
  - **Agrupado por día**, de la más reciente a la más antigua. Cada fila lleva:
    - avatar;
    - moneda y lado;
    - estrategia, fecha, estado y «ampliada»;
    - «cantidad a precio · importe · apalancamiento · salida»;
    - una barra divergente de R (±3 R);
    - el resultado $ y la R.
  - Paginación de 20. En modo experto, una tabla con origen y comisiones.
  - **Filtros** plegables: estado, moneda, lado, estrategia, origen (experto), búsqueda y «Ocultar señales y descartes».
- **Descartes**: las propuestas rechazadas, con sus motivos, de 15 en 15.
- **Por vía**: resultado por vía de decisión (cerebro, exploración, memoria…) y por vía y estrategia, desde la última
  puesta a cero.
- **Piloto real** (réplica, «solo mide»):
  - Qué habría hecho el piloto real con las operaciones del simulado, en tres niveles: universo de sus mercados, con sus
    límites y con las reglas del real.
  - Tablas de lo que queda fuera de los mercados del piloto, de lo que los límites habrían dejado fuera (sin hueco,
    riesgo abierto lleno, freno del día…) y de lo que la réplica no reproduce.
  - Lista de las operaciones en los mercados del piloto.
- **Ampliaciones**: operaciones a las que se añadió tamaño, con resultado con y sin la ampliación.
- **Proceso**: nota de proceso A–D de cada operación: si el stop se puso y se verificó, deslizamientos, riesgo
  real/plan, costes en R, orden de pasos e incidencias. Lista de las de peor proceso.

### 4.3 Ficha de una operación (`#/operacion/<trade_id>`)

- Enlace «← Operaciones».
- Título «MONEDA · Largo/Corto» y chip de estado: señal, aprobada, rechazada, orden enviada, abierta, cerrando,
  cerrada, error o desconocido. Al lado, la estrategia y el origen.
- **Avisos**:
  - resultado DESCONOCIDO;
  - comisiones estimadas;
  - eventos repetidos;
  - estado sin resolver.
- **Tarjetas**: resultado neto, R neto, comisiones y funding.
- Si está abierta, su **carril**.
- **«La operación en números»**:
  - cantidad, precio de la señal, precio de entrada y apalancamiento;
  - riesgo al abrir, stop, objetivo, valor ahora y resultado abierto;
  - liquidación, precio de salida, comisiones, funding y duración;
  - quién decidió, predicción del cerebro y ampliación.
- **«Cómo se hizo»** (nota de proceso) y **«Qué dijo el escéptico al abrir»** (histórico).
- **Pestañas**:
  - **Precio y ajuste**:
    - gráfico de velas (`/api/velas`) con niveles y periodos («Operación» y otros);
    - si está abierta y en simulado, **«Ajustar esta operación»**: stop y objetivos actuales, campo «Stop» con «Mover
      stop», campo «Objetivo» con «Poner objetivo» y «Quitar objetivo»;
    - el bot valida que el stop no quede más lejos que el inicial ni al otro lado del precio;
    - mensaje en vivo y repintado tras la confirmación.
  - **Qué cabe esperar**: lectura de la estrategia fuera de muestra (a favor, en contra o moneda al aire), % de
    ganadoras, R medio con su intervalo, reparto de salidas y resultados en vivo. «Describe el pasado; no predice esta
    operación».
  - **Datos**: motivo de la señal, decisión (aprobada o rechazada con motivos), entrada y salida medias, stop inicial y
    actual, riesgo inicial, deslizamiento de entrada, causa de salida, apertura, cierre y las alertas de la operación.
  - **Historia y órdenes**: cronología de eventos (con el funding agrupado) y tabla de órdenes (rol, estado, tamaño,
    precio/trigger, cloid/oid).

### 4.4 Actividad (`#/actividad`, `vistas/actividad.js`)

- Feed persistente del bot por SSE, con estado de conexión visible: conectado, reconectando o consultando.
- **Grupos**: Bot (señales, decisiones, órdenes, protección, entradas y salidas, sombras, alertas, errores), Mercado
  (fills de ballenas, cambios inferidos, operaciones grandes, liquidaciones inferidas), Sistema (datos obsoletos,
  reconexiones, fuentes) y Otros. Filtro por tipo (`/api/feed/tipos`).
- **Distingue lo observado de lo inferido.**
- Botón de pausa: acumula los nuevos y avisa «N nuevos».
- Búfer de 400 eventos, deduplicado por `seq`. Aviso si se han perdido eventos.
- 25 visibles y «Ver más».

### 4.5 Estrategias (`#/estrategias`) y ficha (`#/estrategia/<clave>`)

- Fecha del laboratorio y tarjetas «Experimentos», que llevan a la Cuenta agresiva y a la Liga.
- **Pestañas**:
  - **Estrategias**: «Qué dice el laboratorio». Lista ordenada con las activas primero y después por R fuera de
    muestra. Cada fila lleva:
    - nombre e intervalo;
    - veredicto (supera / no supera / sin modelo);
    - etapa de promoción y si «propone» o está «apagada»;
    - **minigráfico** de la curva;
    - **barra de evidencia**: la t de la estrategia frente al listón de t (hoy ≈ 3).

    Explicación plegable de cómo leer la lista.
  - **En vivo**:
    - probador por estrategia: operadas, exploración y sombra, con n, R medio y % de ganadoras;
    - cerebro: aceptadas frente a rechazadas;
    - **hipótesis prerregistradas** (`fuerza_4h`, `carry_realista`, `ruptura_4h_regimen`): «acumulando» hasta llegar a
      la muestra fijada; después, veredicto definitivo.
  - **Cerebro y tendencia**: modelos por intervalo y régimen de BTC (cierre frente a la EMA200).
  - **Carry (2 patas)** (`vistas/carry.js`, `/api/carry`):
    - «Qué es el carry» (qué hace, cómo funciona, qué persigue);
    - KPI: cuenta simulada, funding cobrado, posiciones y cerradas;
    - **posiciones abiertas** por moneda: corto en perpetuo, largo al contado, funding cobrado real, base, comisiones,
      resultado si cerrara ya, margen hasta la liquidación del corto y capital usado; «DESEQUILIBRIO: revisar» si toca;
    - **radar de funding**: por qué no entra cada moneda;
    - tabla de **cierres**: moneda, cuándo, horas, funding, comisiones, base, neto y motivo;
    - estado del hilo dentro del bot.
  - **Cartera de funding** (archivada): tabla histórica de moneda, lado, funding de 7 días y abierta.
- **Ficha de estrategia**:
  - título con nombre e intervalo, chip del veredicto, etapa y «propone» o «apagada»;
  - tarjeta **«Qué es»**: resumen y tres bloques (qué hace, cómo funciona, qué persigue), salidos de
    `explicaciones.js`;
  - **KPI** fuera de muestra:
    - acierto %;
    - riesgo : beneficio («1 : x»);
    - esperanza en R;
    - operaciones;
    - caída máxima en R;

    cada uno con su ayuda.
  - **curva de capital** en R acumulado, con cifra viva;
  - gráfico **«bajo el agua»** (caída desde el máximo);
  - **robustez por meses**: celdas por mes, opacidad según |R|, verde o rojo;
  - sección **«En vivo (simulado)»**;
  - comprobaciones del laboratorio que no cumple.

### 4.6 Liga de estrategias (`#/liga`, `vistas/liga.js`, `/api/liga`)

- Cabecera: política (id, versión y hash), autopromoción activa (solo a niveles simulados) y la nota «ordenar no es
  promocionar».
- **Clasificación** (tabla):
  - puesto;
  - estrategia (nombre, versión · hash · familia);
  - estado (chip con texto y su ayuda) y cuenta: principal simulada, agresiva independiente, carry propia o ninguna
    (sombra);
  - operaciones · días;
  - R neto con su IC;
  - uplift;
  - «le falta X de Y» o **«sin puerta»** (selectores, archivadas, offline).
- **Estados que hay que distinguir visualmente** (además del color, con texto o icono): Sombra, Registrada, Simulado
  experimental, Simulado probatorio, Simulado confirmatorio, Simulado aprobado, Candidata a testnet (solo una
  etiqueta), Bloqueada, Caducada y Rechazada.
- **Ficha de cada participante**:
  - familia, cuenta, tipo de evaluación y versión;
  - operaciones, días naturales y efectivos, n efectivo;
  - R neto (bruto) e IC90;
  - PnL hipotético (sombras) **separado** del PnL simulado;
  - caída máxima, costes (y % del bruto) y uplift frente a la referencia con su IC;
  - **qué referencia usa** (el mercado; todas las señales de la base; la regla sin filtros);
  - acierto y payoff, subperiodos, las 5 mejores (% del beneficio) y el resultado sin las mejores;
  - DSR, PBO y variantes probadas;
  - calidad de datos, caducidad y último cambio;
  - motivo del estado, «no promocionable / sin puerta» y degradación pendiente.
- **Agresiva**: «Tres muestras que no se mezclan»: historia (backtest), forward por versión de reglas y versión actual
  (la que cuenta).
- **Carry**: oportunidades, rechazos por moneda, ciclos, funding previsto frente a realizado, neto y escenario adverso,
  desequilibrios y exposición desnuda.
- **Condiciones de la siguiente puerta** (plegable): cada una con ✓/✕, valor observado, lo que falta e «informativa».
  Si no hay puerta: «solo informan».
- **Versiones anteriores**, que conservan su muestra.
- **Últimos cambios**: tabla de eventos (promoción, degradación, bloqueo, desbloqueo, caducidad, renovación, rechazo,
  nueva versión).
- Pie: «Implementar la puerta no significa que ninguna estrategia la haya superado. Nunca testnet ni real».

### 4.7 Objetivo y analista (`#/objetivo`, vista estrecha)

- **Pestaña Veredicto**:
  - El veredicto del periodo (adelante, cambiar de rumbo, no vale, sin laboratorio, aún sin resultado): solo lo que
    calculó el código.
  - Criterios fijados el 04/11, cada uno cumple, no cumple o pendiente, y los días que quedan.
  - Hasta P09 lo decía «Ceto», una ballena-robot en SVG; se retiró por decorativo. Puedes proponer recuperarla (ver la
    sección 6).
  - **«¿Bot o mercado?»**: las mismas operaciones, todas cortas o todas largas.
- **Pestaña Semanas**: cada semana desde el 02/11 (lunes a domingo UTC) con su estado: aún no empezada, en objetivo, en
  positivo o en negativo. «Solo informa: en dos semanas pesa mucho la suerte».
- **Pestaña Periodos**: periodos cerrados de dos semanas, archivados.
- **Pestaña Resumen**: el informe determinista del día (sin IA), con hallazgos y fuentes.

### 4.8 Aprendizaje (`#/aprendizaje`)

Pestañas:

- **¿Acierta el bot al filtrar?**: grupos (aceptadas o rechazadas) con señales cerradas y R medio; resultados por tipo
  de seguimiento (real, sombra…); motivos de descarte con su resultado en papel.
- **Ideas nuevas**: aspirantes de la investigación, con su estado.
- **Descartes recientes**: fecha, moneda, estrategia, motivo y resultado en papel.

### 4.9 Ballenas (`#/ballenas`)

Pestañas:

- **Cuentas seguidas**: cuenta, tipo de dato, frescura, tiempo real, posiciones observadas, cambio en 1 h (inferido),
  casos y R medio de la inferencia, vetada y regla de selección.
- **Qué compran y venden**: neto por moneda en USD (+ = compran).
- **Binance y Bybit**: fuentes externas de solo lectura, con estado, detalle y hora de lectura.

### 4.10 Cuenta agresiva (`#/agresiva`, `vistas/agresiva.js`, `/api/agresiva`)

- Chip «Motor en marcha» o «parado/apagado», con cómo arrancarlo.
- **KPI**:
  - cuenta agresiva ($ y variación);
  - gemela (tamaño normal);
  - abiertas/3 y el margen agresivo en uso;
  - cerradas;
  - peor caída %.
- **Pestañas**:
  - **Resumen**:
    - **evolución**: curva de la agresiva frente a la gemela (una lectura cada 15 min);
    - **frenos** con barras: pérdida de la etapa (pausa al 50 %), pérdida de hoy (freno al 15 %) y camino a la quiebra
      (10 % del saldo inicial);
    - **agresiva frente a gemela**: operaciones, resultado, riesgo medio, media por operación, R medio, acierto, llegan
      al objetivo 1, stops y stops en la entrada, liquidaciones, comisiones y funding, con la explicación «por qué hay
      una gemela»;
    - **señales abiertas**: un gráfico de 1 min y 15 min por señal, con entrada, stop, 5 objetivos y eventos.
  - **Cerradas**: lista con el resultado de cada pierna.
  - **Por regla**: resultados por regla de entrada.
  - **Prueba con historia**: el backtest de 120 días y el estudio 2021–2026. Operaciones, gemela, agresiva y quiebras;
    resultados por regla; **simulación de ruina**.
  - **Reglas del juego**: todos los parámetros (riesgo 5 %, apalancamiento 20x, margen 30 % y 90 %, 3 abiertas,
    frenos, stop 1,5 ATR entre 0,8 % y 3 %, objetivos 0,5/1/1,5/2/3 R al 20 %, 48 h, reglas activas y **archivadas**,
    lados excluidos, stop mínimo para operar 2 %, universo de 25 monedas por encima de 20 M$).
- También: cambios de reglas (v1…v5, con fecha y texto), últimas señales, etapas anteriores y avisos del motor.

### 4.11 Salud (`#/sistema`, `vistas/sistema.js` + `vistas/taller.js`)

Pestañas:

- **Taller** (`/api/taller`):
  - **Anillo de salud** y una «planta» con una luz por banco: Motor, Datos, Protección, Cerebro y Almacén.
  - Unas 23 comprobaciones en lenguaje llano, con 5 estados: En orden ✓, Revisar !, Falla ✕, Sin comprobar ? y
    Pendiente tuyo ○. Por ejemplo: el bot está vivo, la cuenta agresiva está viva, ritmo de trabajo, datos frescos, la
    cuenta cuadra, todas las posiciones tienen stop, lejos de la liquidación, modelo del cerebro, copias y claves
    puestas…
  - **Órdenes de trabajo**, de la más grave a la menos. Las que tienen arreglo llevan su botón (`/reanudar`,
    `/aplicarconfig`, `/laboratorio`, `/investigacion`), con confirmación «Sí, hazlo / Cancelar», y el progreso
    «Enviando… → recibida → Hecho. Comprobando que funciona…». Tras el arreglo **vuelve a revisar**: «arreglado y
    comprobado ✓» o «sigue sin quedar en orden».
  - **Pendiente de ti**: pasos para cosas como Telegram o la contraseña del panel. De `.env` solo se dice si hay valor.
  - **Libro del taller** (lo que ha cambiado en la sesión) y «Descargar diagnóstico (sin saldo ni secretos)».
  - Se revisa al abrir y cada 30 s.
- **Componentes**: estado global, último latido, duración del ciclo e incidentes abiertos. Tabla de componentes
  (componente, estado, detalle, actualizado) y de incidentes (severidad, componente, mensaje, primera y última vez,
  botón «Reconocer» → `POST /api/incidente`).
- **Registros**: registros técnicos filtrables por nivel (CRITICAL, ERROR, WARNING…) y componente, con la hora UTC.
- **Contadores**: contadores internos (peticiones, peso por tipo, ciclos…).

### 4.12 Configuración (`#/configuracion`, `/api/config`)

- **Solo los campos de la lista blanca** de `config_panel.py`, por secciones:
  - Monedas;
  - Ballenas;
  - Estrategias;
  - Riesgo y tamaño;
  - Salidas;
  - Órdenes;
  - Gestión del capital;
  - Ritmo y avisos.
- Cada sección lleva su texto y cada campo un «¿Qué es?» plegable.
- Editores según el tipo: interruptor, número con mínimo, máximo, paso y unidad, lista, selección.
- **Barra de cambios fija**: «Sin cambios» / «N cambios», «Revisar cambios…» (vista previa con antes → después y aviso
  **si sube el riesgo**; luego confirmación) y «Descartar».
- **Historial y restaurar** (`/api/config/historial`, `/api/config/restaurar`).
- Aplicar implica un reinicio ordenado. El backend rechaza modo, real, claves, red y permisos.

### 4.13 Más (`#/mas`, vista estrecha; en el móvil es la puerta a todo lo secundario)

- **Salud**: Taller y observabilidad (con los incidentes), Configuración.
- **Experimentos**: Cuenta agresiva, Liga de estrategias.
- **Objetivo**: Objetivo y analista.
- **Investigación**: Ballenas y datos externos, Aprendizaje e investigación.
- **Preferencias**: modo experto (columnas técnicas) y tema claro. Solo afectan a este navegador.

---

## 5. API que consume el front (todo GET salvo donde se indica; mismo origen)

| Endpoint | Qué devuelve |
|---|---|
| `/api/datos` | Foto completa del bot, consultada cada 10 s. `ahora`, `bot_vivo`, `sistema_resumen` (estado, latido, incidentes activos), `cerradas` por periodo. En `bot`: modo, red, ts, saldo, libre, historial del saldo, posiciones (trade_id, moneda, lado, tam, entrada, precio_mark, sl, sl_inicial, tp1, tpf, pnl_no_realizado, stop_verificado, distancia_stop_pct, notional, margen, apalancamiento, riesgo_usd, estrategia, ampliación…), shadow_abiertas, bloqueos, operando, limites (día, semana, caída, operaciones hoy, riesgo abierto), efectiva (límites efectivos), estrategias (clave, etapa, activa), investigación (variantes, t requerido, aspirantes), cerebro, probador, vigilancia, alertas, conciliación |
| `/api/feed`, `/api/feed/tipos`, `/api/feed/stream` (SSE) | Eventos del bot y del mercado (`seq`, tipo, moneda, detalle, ts) |
| `/api/operaciones?…` | Historial y descartes, paginados y con filtros. `/api/operacion?id=` da la ficha completa con eventos y órdenes |
| `/api/velas?moneda&iv&desde&hasta` | Velas para los gráficos |
| `/api/vias` | Resultado por vía |
| `/api/piloto` | Réplica del piloto real |
| `/api/ampliaciones` | Operaciones ampliadas |
| `/api/proceso` | Nota de proceso |
| `/api/laboratorio` | Veredictos, minicurvas y preregistro |
| `/api/estrategia?clave=` | Ficha de una estrategia |
| `/api/liga` | Liga de estrategias |
| `/api/objetivo` | Veredicto, semanas, periodos, informe |
| `/api/agresiva` | Cuenta agresiva |
| `/api/carry` | Carry de dos patas |
| `/api/taller` | Comprobaciones del Taller |
| `/api/observabilidad` | Componentes, incidentes, registros, contadores. `POST /api/incidente` reconoce uno |
| `/api/diagnostico` | Descarga sin secretos |
| `/api/glosario` | Ayudas |
| `/api/config` (GET y POST), `/api/config/historial`, `POST /api/config/restaurar` | Configuración |
| `POST /api/comando` | `{cmd, …}` → `{id}`; después se consulta `/api/resultado?id=` hasta que el BOT confirma |

---

## 6. Dirección visual: moderno, limpio y muy premium

### Personalidad

Escritorio de trading profesional, nocturno y preciso, más cercano a un terminal de mercado de alta gama que a un
dashboard genérico. Calma y control: el bot vigila el mercado y lo cuenta con honestidad.

### Lenguaje visual

- **Fondo y superficies**:
  - Negro azulado muy profundo con capas de superficies elevadas, finas como el cristal: bordes de 1 px semitransparentes
    y un leve desenfoque solo en las capas flotantes (cabecera, diálogos, barra móvil).
  - Sin gradientes chillones. Un brillo radial muy sutil detrás de la cifra principal.
- **Tipografía**:
  - Una sans geométrica limpia (por ejemplo Inter o similar, **alojada en `assets/`**).
  - Una mono para todas las cifras, con `font-variant-numeric: tabular-nums` para que no bailen.
  - Jerarquía clara: cifra heroica en la portada, KPI medianos y etiquetas en versalitas pequeñas con espaciado.
- **Color**:
  - Neutros fríos.
  - Un acento de marca (sugerencia: cian eléctrico `#6fd6ff` o un turquesa) para lo interactivo y «lo vivo».
  - Semánticos fijos: verde (gana / en orden), rojo (pierde / falla), ámbar (aviso), violeta suave (hipotético o sombra).
  - Mismo significado en todas las pantallas. Contraste AA mínimo en los dos temas.
- **Iconografía**: SVG propios de trazo fino y coherente. Nada de emojis en la interfaz salvo los ya presentes en
  textos.
- **Espaciado y rejilla**: rejilla de 8 px. Tarjetas con radio de 14–16 px. Mucho aire. Densidad ajustable con el modo
  experto (más compacto).

### Detalles de escritorio de trading que llamen la atención

Tómalos como guía de estilo, con este nivel de acabado: inspirados en escritorios de trading como HyperGrok
(galleonlabs/hypergrok-trading-desk), del que el bot ya tomó controles.

- **Cinta LIVE** de tipo teletipo, con un punto que late. Cada evento nuevo entra con un destello del color de su tipo.
- **Cifras que cuentan** al cambiar, con un breve parpadeo verde o rojo según suban o bajen (como un libro de órdenes).
- **Carriles de posición** como «pistas de carrera»: el precio actual es un punto con estela y un halo que pulsa. El
  stop y los objetivos son hitos con su etiqueta. Si está a menos del 0,6 % del stop, el carril late en ámbar.
- **Minigráficos** (sparklines) en cada estrategia, cada KPI de la Liga y cada tarjeta de la agresiva.
- **Anillos y medidores**: salud del Taller, % de ganadoras, uso de los límites. Animados al entrar y quietos después.
- **Mapa de calor por meses** (robustez) y por monedas, con leyenda.
- **Gráficos de velas** con cursor en cruz, información flotante con OHLC y niveles anclados (stop, entrada y
  objetivos), con etiquetas a la derecha como en una plataforma profesional.
- **Embudo de idea a dinero real**: barras que se estrechan con brillo en el paso activo («En simulado»).
- **Ceto (opcional)**: la ballena-robot que daba el veredicto (retirada en P09). Si la recuperas, que sea un SVG
  premium con una ligera animación de respiración y una burbuja que escribe, y que solo pronuncie lo calculado.
- **Núcleo / radar opcional**: existió un núcleo 3D de partículas en canvas (retirado en P09, junto con la «Mesa»). Puedes proponer un elemento
  «héroe» similar: radar de mercado o esfera de partículas que reacciona a los eventos reales del bus. Tiene que
  ser decorativo, ligero (~30 fps como máximo, pausado fuera de pantalla y con la pestaña oculta) y desactivable.
- **Microinteracciones**: hover con elevación sutil, foco visible y elegante, transiciones de 150–250 ms con curvas
  suaves, esqueletos de carga en lugar de «Cargando…».
- **Estados del bot** muy claros en la cabecera: «En vivo» con pulso verde, «Retrasado» en ámbar y «Sin señales» en
  rojo fijo. Píldora del modo SIMULADO siempre visible.

### Lo que NO se hace con lo visual

- No usar el color o el orden para esconder pérdidas.
- No dar «tono de recomendación» a la clasificación de la Liga.
- No animar números de forma que no se puedan leer.
- No poner contenido decorativo encima de las cifras.

---

## 7. Responsive

- **Móvil (< 600 px)**:
  - Una columna con margen lateral de 16 px y sin desplazamiento horizontal.
  - Barra inferior fija de 4 secciones (respetando `safe-area-inset`).
  - Cabecera compacta: marca, píldora de estado y reloj. Los contadores pasan a una fila deslizable.
  - Las pestañas de cada vista en una barra deslizable pegada arriba.
  - Las tablas se convierten en tarjetas.
  - Gráficos a todo el ancho, con gestos táctiles: arrastrar para el cursor.
  - Los botones de acción tienen como mínimo 44 px.
- **Tableta (600–1024 px)**: dos columnas donde tenga sentido (KPI, tarjetas). Menú lateral plegable.
- **Escritorio (> 1024 px)**:
  - Menú lateral fijo.
  - Rejillas de 2–3 columnas: Inicio con el saldo y el embudo a lo ancho; Operaciones con las tarjetas vivas en
    rejilla.
  - Ancho máximo legible para el texto.
  - Paneles de detalle al lado (por ejemplo, la ficha de una participante de la Liga en un panel lateral).
- **Pantallas grandes (> 1600 px)**: modo «sala de operaciones», con más paneles a la vez, sin estirar los textos.
- **Impresión y descarga**: no es necesario.

---

## 8. Calidad, rendimiento y accesibilidad (criterios de aceptación)

- Funciona sin conexión a internet (todo en `assets/`), con la CSP indicada y **sin un solo error de CSP en la
  consola**.
- Primera carga ligera: CSS y JS propios, sin librerías pesadas. Gráficos en SVG o canvas propios (`grafico.js`
  ampliado).
- Todas las animaciones se desactivan con `prefers-reduced-motion`. No hay ninguna animación continua fuera de
  pantalla ni con la pestaña oculta.
- Teclado completo, foco visible, `aria` correctos, contraste AA en los temas oscuro y claro.
- Todos los estados (cargando, vacío, error, sin conexión, solo lectura, shadow, real) diseñados y visibles.
- Las pruebas del repositorio siguen pasando (`python -m unittest discover -s tests -t .`), incluidas las del panel
  (sin `innerHTML`, solo GET en `/api/liga`, comandos permitidos…). Si alguna prueba de presentación depende de clases
  o textos concretos, actualízala sin rebajar lo que comprueba y explícalo.
- Textos en español, cortos, con las explicaciones largas en los diálogos «ⓘ».

## 9. Entregables

1. **Propuesta de diseño**: tokens (color, tipografía, espaciado, radios, sombras, movimiento), componentes y maquetas
   de cada pantalla en móvil y escritorio.
2. **Implementación en `panel_web/`**: `index.html`, `assets/app.css` (o varios CSS) y `assets/js/**`, manteniendo
   rutas, API y comandos.
3. Lista de lo que cambia y lo que no. Si cambia algo del backend, el motivo.
4. Capturas de cada pantalla en los temas oscuro y claro, en móvil y en escritorio.
5. Batería de pruebas en verde.

Trabaja por fases: (1) marco, tokens y componentes; (2) Inicio y Operaciones; (3) Evidencia (Estrategias, Liga,
Objetivo, Aprendizaje, Ballenas); (4) Agresiva y Carry; (5) Salud y Configuración; (6) pulido de animaciones y
accesibilidad. En cada fase, enséñalo antes de seguir.

=====
