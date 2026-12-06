# Cuenta agresiva: ¿qué distingue las entradas que pierden? Prerregistro (06/12/2026)

Pedido por Roberto el 06/12/2026: «analiza los patrones de las últimas operaciones agresivas y busca cualquier cosa
determinante para abrir o no abrir posición; hemos tenido muchas operaciones negativas». Es solo un estudio: no cambia la
cuenta agresiva, ni el bot, ni la liga. Este documento se sube ANTES de calcular ningún resultado de rasgos.

## Qué ya se sabe (no se repite)

`ESTUDIO_2021_2026.md` (29/11) ya midió hora, día, stop, movimiento previo de la moneda y de BTC, volatilidad y
tendencia de BTC, funding, volumen, distancia al extremo del día, amplitud del mercado y citas macro: nada ganaba en ningún
año. Aquí se miden rasgos **nuevos**, sobre todo la idea que salió de aquel estudio y no se probó como filtro previo:
los peores días son «violentos y sin dirección» (latigazos). ¿Se ve ANTES de entrar?

## Datos

- Velas de 15 min de futuros USDT-M de Binance (archivo público `data.binance.vision`), 01/2023 – 05/12/2026, de las
  monedas de Hyperliquid (también retiradas) que existen en Binance.
- Velas de 15 min de Hyperliquid (`candleSnapshot`, API pública), las últimas 5 000 (~52 días), de las 60 monedas de más
  volumen hoy.
- Universo de cada día: las 25 de más volumen en los 7 días ANTERIORES (`agresiva.historia.universo_por_dia`), como la cuenta.

## Señales y resultado

- **Población principal (P1):** las señales que opera hoy la agresiva (v5): `ruptura_15m` en largo, stop ≥ 2 %
  (`logica.detectar_en` con `logica.CFG_DEFECTO`).
- **Población secundaria (P2, solo informa):** todas las `ruptura_15m` en largo, con cualquier stop.
- Cada señal por su cuenta (sin cupo ni saldo), con las funciones de la cuenta (`logica.plan`, `nueva_pierna`, `avanzar`,
  `cerrar_mercado`, `resultado_r`): entrada a la apertura de la vela siguiente con 0,05 % de deslizamiento y comisión de
  tomador, 5 objetivos (0,5/1/1,5/2/3 R), stop a la entrada tras el primero, cierre a 48 h; una a la vez por moneda.
  Resultado en R neto de comisiones y deslizamiento (sin funding: la mediana de duración en vivo es ~1,3 h).
- También se guarda, solo para informar, el máximo avance a favor (MFE) y en contra (MAE) en R.

## Rasgos (todos con datos hasta el cierre de la vela de la señal, incluida)

| Id | Rasgo | Definición |
|---|---|---|
| F1 | eficiencia_24h | \|c[i] − c[i−96]\| / Σ\|c[k] − c[k−1]\| en 96 velas (Kaufman). Bajo = latigazos |
| F2 | eficiencia_btc_24h | lo mismo en BTC |
| F3 | eficiencia_4h | lo mismo en 16 velas |
| F4 | exceso_ruptura_atr | (c[i] − máx. de las 20 velas previas) / ATR: cuánto se ha ido ya por encima |
| F5 | cuerpo_vela | (c − o) / (h − l) de la vela de la señal |
| F6 | mecha_superior | (h − c) / (h − l) de la vela de la señal |
| F7 | volumen_relativo | volumen de la vela / media de las 20 previas |
| F8 | extension_ema50_atr | (c − EMA50) / ATR |
| F9 | rango_24h_relativo | (máx − mín de 24 h) / c, dividido entre la mediana del mismo dato en los 30 días previos |
| F10 | rupturas_fallidas_24h | rupturas en largo de la misma moneda en las 24 h previas cuyo cierre volvió por debajo del nivel roto en las 4 velas siguientes |
| F11 | rupturas_simultaneas | monedas del universo con ruptura en largo en la misma vela |
| F12 | expansion_atr | ATR(14) / media de ATR(14) en las 96 velas previas |
| F13 | rsi | RSI(14) de la vela de la señal |
| F14 | btc_ret_1h | variación de BTC en las 4 velas previas |
| F15 | stop_pct | stop de la señal (2–3 %) |
| F16 | rupturas_ganadoras_previas | de las rupturas en largo de esa moneda en los 7 días previos ya CERRADAS, % con R > 0 |

## Método, fijado de antemano

- **Descubrimiento (D):** 01/01/2023 – 31/12/2024. **Comprobación (V):** 01/01/2025 – 30/11/2026. **Reciente (H):** las
  velas de Hyperliquid (solapa con el final de V; es otra fuente de precios, solo informa).
- En D, para cada rasgo: quintiles con los cortes de D; se compara el quintil extremo PEOR (el 1.º o el 5.º) con el resto.
  t de la diferencia con error típico por bootstrap por días (2 000 remuestreos, semilla 7).
- Un rasgo es **candidato** si en D: (a) ese quintil extremo es el peor de los cinco, y (b) |t| ≥ 3,0 (Bonferroni para 16
  rasgos × 2 extremos al 5 %). Como mucho 3 candidatos (los de mayor |t|).
- **Pasa** un filtro (excluir ese quintil con los cortes de D) si en V: la diferencia «resto − excluidas» es > 0 con el
  extremo inferior del IC del 90 % (bootstrap por días, 5 000 remuestreos, semilla 7) > 0.
- **«Gana dinero»** solo si, además, el R medio de lo que queda en V tiene el extremo inferior del IC del 90 % > 0.
- Se publica todo: los 16 rasgos por quintiles en D y en V, y H, pasen o no.

## Salidas (solo informa; con las mismas entradas P1, sin elegir ninguna)

- E0: la actual. E1: sin pasar el stop a la entrada tras el primer objetivo. E2: un solo objetivo a 2 R. E3: solo stop y
  cierre a las 4 h. E4: stop a la entrada solo tras el SEGUNDO objetivo.
- R medio con IC del 90 % por días, en D y en V. No se aplica ninguna.

## Lo que esto no puede hacer

- Las operaciones en vivo posteriores al 29/11 están en el PC de Roberto y no en el repositorio: aquí se reconstruyen con
  velas públicas (de 15 min, no de 1 min; sin el libro real), así que no coinciden una a una con las de la cuenta.
- Precios de Binance; Hyperliquid solo en H.
- Nada de lo que salga cambia la cuenta: aplicar un filtro es decisión de Roberto.
