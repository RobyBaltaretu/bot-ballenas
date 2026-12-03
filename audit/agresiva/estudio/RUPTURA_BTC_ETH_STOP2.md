# Ruptura de 15 min en BTC y ETH con stop mínimo del 2 %: prueba con la historia

Pedida por Roberto el 03/12/2026. Es solo un estudio: no cambia el bot, ni la agresiva, ni la liga.

## 1. Prerregistro (escrito y subido ANTES de ejecutar la prueba)

**Hipótesis.** La ruptura de 15 minutos de la cuenta agresiva, aplicada solo a BTC y ETH, en largo y con el stop
**como mínimo al 2 %**, gana dinero después de comisiones y funding.

**Por qué.** En BTC y ETH el stop calculado por volatilidad queda casi siempre en el suelo del 0,8 %, y con stops tan
cortos las comisiones se comen el resultado. Con el stop al 2 % la posición es más pequeña para el mismo riesgo y las
comisiones pesan menos. El estudio de 2021–2026 (`ESTUDIO_2021_2026.md`) no lo probó: allí los stops del 2 % o más eran
monedas volátiles por naturaleza, no BTC y ETH con el stop ensanchado.

**Datos.** Velas de 15 minutos y funding de los perpetuos `BTCUSDT` y `ETHUSDT` de Binance (archivo público
`data.binance.vision`), de enero de 2021 a noviembre de 2026.

**Reglas, fijadas de antemano y sin optimizar** (las de `agresiva/logica.py`, v5, salvo el stop mínimo):

- **Señal:** `ruptura_15m` (`logica.REGLAS`) al cierre de una vela de 15 min, **solo en largo**.
- **Entrada:** a la apertura de la vela siguiente, con un 0,05 % de deslizamiento y comisión de tomador (0,045 %).
- **Stop:** 1,5 × ATR(14), recortado entre **2 %** y 3 %.
- **Objetivos:** 0,5 / 1 / 1,5 / 2 / 3 R, un 20 % en cada uno (comisión de creador, 0,015 %). Al tocar el primero, el
  stop pasa a la entrada.
- **Salida por stop o a mercado:** comisión de tomador y 0,05 % de deslizamiento. Cierre por tiempo a las 48 h.
- **Funding:** el de Binance, cada 8 h, mientras la posición está abierta.
- **Una operación por moneda a la vez:** mientras hay una abierta en esa moneda, no se buscan señales nuevas en ella
  (como hace la agresiva).
- **Medida:** el resultado de cada operación en **R** (1 R = tamaño × distancia de la entrada al stop; un stop saltado
  sin objetivos cobrados da algo menos de −1 R por las comisiones y el deslizamiento), con
  `logica.avanzar`, `logica.cerrar_mercado`, `logica.aplicar_funding` y `logica.resultado_r` (las mismas funciones que
  usan la agresiva y su prueba con historia). Tamaño ficticio de 1 000 $ a 1×: el resultado en R no depende del tamaño.

**Periodos:**

- **Diseño:** 01/01/2021 – 31/12/2023.
- **Comprobación:** 01/01/2024 – 30/11/2026.

No hay nada que ajustar con el diseño: las reglas ya están fijadas. Se publican los dos periodos.

**Criterio de éxito, fijado de antemano.** La hipótesis pasa a la siguiente fase (seguirse en sombra en la liga) solo si,
en el periodo de **comprobación**:

1. hay **al menos 100 operaciones**;
2. el **R medio neto es mayor que 0**;
3. el **extremo inferior del intervalo de confianza del 90 %** del R medio (bootstrap por días, 5 000 remuestreos, semilla
   fija) es **mayor que 0**.

Si no se cumple todo, la hipótesis **no pasa** y no se crea la estrategia.

**Lo que se publica también, solo para informar:**

- la misma regla con el stop mínimo actual (0,8 %), para ver cuánto cambia al ensanchar el stop;
- el resultado antes de comisiones (sin comisiones ni funding);
- el reparto por moneda, por año y por tipo de salida.

Nada de esto cambia el criterio.

**Script:** `audit/agresiva/estudio/ruptura_btc_eth_stop2.py`. Resultado en `ruptura_btc_eth_stop2.json`.

## 2. Resultado (ejecutado el 03/12/2026, después de subir el prerregistro en `784a5b2`)

**Veredicto: NO PASA.** No se crea la estrategia.

Datos: 207 360 velas de 15 min por moneda (01/01/2021 – 30/11/2026, sin huecos) y 6 480 cobros de funding por moneda.
Huella del conjunto de .zip descargados (sha256 de la lista de sha256, 16 primeros caracteres): `ba41de8539f34ef5`. Los
datos no van a git; se vuelven a bajar del archivo público de Binance.

### Criterio (periodo de comprobación, 2024–2026)

| Condición | Resultado | ¿Cumple? |
|---|---|---|
| Al menos 100 operaciones | 1 535 | sí |
| R medio neto > 0 | **−0,074 R** | no |
| Extremo inferior del IC 90 % > 0 | **−0,117 R** (IC −0,117 .. −0,034) | no |

### Las cuatro variantes

| Variante | Periodo | Operaciones | R medio | IC 90 % | Ganadoras | Stop medio |
|---|---|---|---|---|---|---|
| **Stop mín. 2 %** (la hipótesis) | diseño | 1 900 | −0,065 | −0,104 .. −0,028 | 64,5 % | 2,02 % |
| | comprobación | 1 535 | −0,074 | −0,117 .. −0,034 | 64,4 % | 2,00 % |
| Stop mín. 2 %, sin costes | diseño | 1 899 | +0,022 | −0,016 .. +0,059 | 66,5 % | 2,02 % |
| | comprobación | 1 537 | +0,003 | −0,037 .. +0,044 | 66,0 % | 2,00 % |
| Stop mín. 0,8 % (como hoy) | diseño | 3 190 | −0,127 | −0,158 .. −0,097 | 38,2 % | 0,98 % |
| | comprobación | 2 887 | −0,176 | −0,209 .. −0,143 | 34,4 % | 0,85 % |
| Stop mín. 0,8 %, sin costes | diseño | 3 194 | +0,051 | +0,023 .. +0,080 | 68,6 % | 0,98 % |
| | comprobación | 2 881 | +0,014 | −0,017 .. +0,046 | 66,3 % | 0,85 % |

Por moneda (stop 2 %, comprobación): BTC −0,100 R (690), ETH −0,053 R (845). Por año: −0,069 (2021), −0,093 (2022),
−0,022 (2023), −0,060 (2024), −0,075 (2025), −0,093 (2026). **Pierde todos los años y en las dos monedas.**

Salidas (stop 2 %, comprobación): 728 por stop en la entrada tras el primer objetivo, 513 por stop, 176 por tiempo y
118 llegan al quinto objetivo.

### Lectura

- **Ensanchar el stop ayuda, pero no basta.** El coste por operación baja de ~0,18 R a ~0,08 R (comisiones de 0,097 a
  0,041 R; el resto es deslizamiento y funding), y la pérdida pasa de −0,18 R a −0,07 R por operación.
- **El problema es la señal, no el stop.** Antes de costes, la ruptura en BTC y ETH da +0,003 R en la comprobación:
  prácticamente cero. Sin ventaja antes de costes, ningún stop la hace ganadora después de costes.
- **Gana 64 de cada 100 y aun así pierde.** Muchas operaciones cobran el primer objetivo (0,5 R sobre el 20 %, es
  decir, +0,1 R) y luego salen en la entrada; las que saltan el stop cuestan −1 R entero.
- Con el stop ensanchado, en BTC y ETH el stop queda casi siempre clavado en el 2 % (96–100 % de las veces): ya no
  depende de la volatilidad.

### Qué NO se ha hecho

- No se han probado otros stops, objetivos ni filtros sobre estos datos (cada intento extra sería buscar hasta que algo
  salga bien). Si se quiere otra idea, debe prerregistrarse aparte.
- No se ha cambiado nada en el bot, la agresiva ni la liga.
