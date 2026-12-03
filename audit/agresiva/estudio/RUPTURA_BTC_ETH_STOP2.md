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
