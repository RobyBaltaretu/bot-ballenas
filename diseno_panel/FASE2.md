# Rediseño del panel — fase 2: Inicio, Operaciones y ficha de una operación

**Rama:** `desarrollo/panel-premium`, sin fusionar. Las capturas, en `fase2/`, están hechas con datos reales en solo
lectura.

## Inicio

- **Portada del saldo «heroica»:**
  - caja con un filo cian a verde y un brillo radial detrás de la cifra;
  - cifra grande en mono tabular;
  - variación en cápsula con **▲/▼ + signo + color**: el color nunca va solo;
  - desglose en mono;
  - línea del saldo con brillo;
  - selector 1D/1S/Todo como control segmentado.
- **Tarjeta «Experimento aparte»:** lleva ahora el **minigráfico de la curva de la agresiva** (sus últimas lecturas),
  verde o rojo según vaya desde el inicio del tramo dibujado.
- **Límites:** barras con degradado y **marcas al 60 % (ámbar) y al 90 % (rojo)**, como pide el prompt.

## Operaciones

- **Tarjetas en vivo:**
  - filo superior y brillo de esquina del color del resultado;
  - datos en un bloque mono;
  - elevación al pasar el ratón.
- **Carril «pista de carrera»:**
  - marcas de pista cada 10 %;
  - **estela** con brillo entre la entrada y el precio actual (verde si gana, roja si pierde);
  - hitos de stop, entrada y objetivos;
  - **halo que pulsa** en «ahora».
- **A menos del 0,6 % del stop**, la tarjeta y su pista **laten en ámbar**. Antes latían en rojo: es un aviso, no un
  fallo.
- **Reposo sin posiciones:** radar que barre. **Corregido el texto heredado** que mandaba a «la Mesa», ya retirada:
  ahora remite a Historial y a Descartes.
- **Historial:** KPI con sombra, anillo de ganadoras con brillo cian, tira de pulso con barras que brillan y la barra
  de R con brillo.

## Ficha de una operación

- **Velas en vez de línea** (`/api/velas`). Antes se dibujaba solo el cierre de cada vela; si hay menos de dos velas,
  se sigue usando la línea.
- **Cursor en cruz:**
  - línea vertical y horizontal;
  - **precio de esa altura en una etiqueta cian a la derecha**;
  - **ficha OHLC flotante** junto al puntero (fecha, apertura, máximo, mínimo y cierre con ▲/▼).
  - En el móvil basta la leyenda de arriba.
- Niveles anclados con etiqueta a la derecha: stop, entrada, objetivos y **«Ahora»** (precio de marca).
- `graficoVelas` gana la cruz para todos los que lo usan, también la cuenta agresiva.

## Qué NO cambia

- Rutas, API, comandos y backend.
- Los ajustes de stop y objetivo: siguen en la ficha y los valida el bot.
- La CSP: sin errores en la consola.
- Las pruebas: 1311 OK.

## Visto al probar (no es del diseño)

- La cabecera marca «Abiertas 4/3»: hay 4 posiciones con un máximo de 3. Vienen de antes del cambio de límites.
