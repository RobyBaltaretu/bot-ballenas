# Rediseño del panel — fase 3: Evidencia, consola de posiciones y sombra de la agresiva

**Rama:** `desarrollo/panel-premium`, sin fusionar. Las capturas, en `fase3/`, están hechas con datos reales en solo
lectura, salvo una marcada `DATOS-DE-PRUEBA`.

Roberto pidió además cambiar los componentes típicos por otros («sé creativo»), proponer otra cosa en lugar de las
tarjetas de las posiciones y ver en la agresiva lo que opera en sombra, con todos sus detalles.

## Componentes nuevos (`panel_web/assets/js/componentes.js`)

| Componente | Sustituye a | Dónde |
|---|---|---|
| **Consola de posiciones**: un fader vertical en R por posición | Tarjetas «En vivo» con carril horizontal | Operaciones → En vivo |
| **Ticket**: hoja de datos con guías de puntos | Rejillas de cajas y listas de definición | Posición elegida, piernas de la agresiva, hoja de la liga |
| **Marcador** enfrentado | Cinco cajas de KPI | Agresiva frente a gemela |
| **Manómetro** de 180° | Barras de progreso | Frenos de la agresiva |
| **Columnas** desde el cero, con banda opcional | Listas de semanas y tablas de dos filas | Semanas (franja del objetivo), últimos 30 cierres, descartes, aceptadas frente a rechazadas |
| **Barras divergentes** | Tablas de R medio | Por regla, sombra, por tipo de seguimiento, flujo de ballenas, «¿bot o mercado?» |
| **Regleta**: valor frente a listón | Barra de «evidencia» | Lista de estrategias |
| **Mapa de evidencia**: R medio × t, con listón y zona «pasaría» | Nada | Estrategias |
| **Escalera de puertas** | Tabla de 22 filas | Liga |
| **Sello** del veredicto y **casillas** de criterios | Chip y lista | Objetivo |
| **Tiras desplegables** | Tabla de 12 columnas | Cerradas de la agresiva |
| **Luces** | Tabla de estado | Fuentes externas (Binance y Bybit) |
| **Pips** (puntos llenos de 5) | «3/5» | Objetivos tocados |

El color nunca va solo: cada cifra lleva signo, flecha ▲/▼ o texto. Todo se construye con `dom.h` y las posiciones van
por CSSOM, así que la CSP sigue estricta. Con «reducir movimiento» todo queda quieto.

## Consola de posiciones (la propuesta para las tarjetas)

- **Una escala común en R para todas las posiciones:**
  - abajo, el stop inicial (−1 R); en medio, la entrada (0 R);
  - los objetivos van como rombos y el mando es el precio de ahora;
  - arriba siempre es «a favor»: en un corto, que el precio baje.

  Así se ve de un golpe cuál va mejor y cuál está más cerca del stop.
- **Cada canal enseña:**
  - R y $ abiertos, moneda y lado (▲ largo / ▼ corto);
  - si el stop está confirmado (✓/✕) y la distancia al stop;
  - la vía, si no es una estrategia normal (cartera, exploración).
- **Avisos en el canal:** a menos del 0,6 % del stop, late en ámbar; con el stop sin confirmar, la pista se marca en rojo.
- **Al tocar un canal**, su hoja completa aparece al lado en escritorio y debajo en el móvil:
  - resultado, vía, cantidad, entrada, precio de marca con su hora, importe, apalancamiento, margen y riesgo;
  - stop con su estado y su distancia, objetivos y liquidación;
  - ampliación, antigüedad y por qué entró;
  - un botón «Ver su historia y ajustar», que lleva a la ficha de siempre (los ajustes los sigue validando el bot).

## Cuenta agresiva

- **Arriba, el marcador:** agresiva frente a gemela, y en el centro cuánto suma o resta el apalancamiento. Debajo, una
  tira con abiertas, cerradas, R medio, peor caída, pico y señales.
- **Frenos:** tres manómetros (pérdida de la etapa, pérdida de hoy, camino a la quiebra).
- **Cerradas:**
  - columnas con la R de los últimos 30 cierres;
  - cada cierre es una tira con salida, objetivos tocados, R y resultado de las dos piernas;
  - al abrirla sale la hoja de cada pierna: entrada → salida, % de la cuenta, riesgo, margen, liquidación, comisiones,
    funding y duración.
- **Por regla:** barras de R medio encima de la tabla.
- **Pestaña nueva «Sombra»:**
  - **Referencias (A-03):** la regla base, ruptura de 15 min, en los dos lados y con cualquier stop, seguida sin dinero
    a 1× con las mismas salidas.
  - **«¿Aciertan los filtros?»:** R medio de lo que opera frente a lo que quitan los filtros (por filtro y por lado).
  - Las referencias abiertas («en el agua»), las cerradas con su R, y las señales descartadas agrupadas por motivo.

### Lo que hay que saber de la sombra

- **El motor de la agresiva que está en marcha arrancó el 01/12 a las 12:26, antes de P13-F (02/12).** Todavía no mide
  referencias: la pestaña lo dice y, hasta que se reinicie ese proceso (`python -m agresiva.motor`), solo enseña las
  374 señales descartadas, que se cuentan pero no tienen resultado.
- La captura `escritorio-agresiva-sombra-DATOS-DE-PRUEBA.jpg` usa referencias **inventadas** en una carpeta temporal,
  solo para ver cómo se pinta. No son resultados.
- **Las señales de retroceso (regla archivada en v5) no se siguen en sombra.** Medirlas exigiría tocar `agresiva/*.py`,
  y cualquier cambio en esos archivos abre en la liga una versión nueva de la agresiva con la muestra a cero. No lo he
  hecho: decide Roberto.

## Backend (lo imprescindible, solo lectura)

- `panel.datos_agresiva()`: `/api/agresiva` devuelve lo mismo de antes **más** `sombra`. Lo lee de
  `papel_agresiva.json` (referencias abiertas) y de `registro/agresiva.jsonl` (referencias cerradas y señales
  descartadas). No escribe nada ni toca el motor.
- Funciones auxiliares: `_stats_r` (n, R medio, acierto y t) y `_motivo_descarte`.
- Pruebas: `tests/test_panel_agresiva_sombra.py` (4).

## Qué NO cambia

- Rutas, comandos, la CSP y la lógica del bot, de la agresiva y de la liga.
- Los ajustes de stop y objetivo: siguen en la ficha de cada operación.
- La ficha de una operación conserva su carril y sus velas de la fase 2.
- Pruebas: 1347 OK.

## Visto al probar (no es del diseño)

- La barra de pestañas pegada arriba deja asomar el texto que pasa por debajo; también sale en la captura del móvil de
  Roberto. Se corrige en la fase 6 (pulido).
- El proceso del panel vivo también es del 01/12 a las 12:26: los cambios de `panel.py` posteriores no están cargados
  hasta reiniciarlo.
