# Cuenta agresiva: ¿qué distingue las entradas que pierden? Resultado (06/12/2026)

Pedido por Roberto el 06/12/2026. Reglas y criterios fijados en `PRERREGISTRO.md`, subido antes de calcular nada
(commit `6d0157a`). Es solo un estudio: no cambia la cuenta, ni el bot, ni la liga.

## Veredicto

**Ningún rasgo pasa el criterio.** No hay nada medible antes de entrar que separe con fiabilidad las rupturas que van a
perder de las que van a ganar. Tampoco hay una salida mejor que la actual. Las pérdidas no vienen de un tipo concreto de
entrada: vienen de que la señal no tiene ventaja y los costes se la comen.

## Datos

- **Binance** (archivo público `data.binance.vision`): velas de 15 min de 197 monedas que estuvieron en el universo
  diario de 25 entre el 01/2023 y el 05/12/2026.
- **Hyperliquid** (API pública): velas de 15 min de las 60 monedas de más volumen, del 23/10 al 06/12/2026.
- **Señales:** las que opera hoy la agresiva (v5: ruptura en largo con stop ≥ 2 %). Cada una se simula por su cuenta
  con las funciones de `agresiva/logica.py`, sin funding.

| Periodo | Señales | R medio | IC 90 % | Ganadoras |
|---|---|---|---|---|
| Descubrimiento 2023–2024 | 5 265 | −0,011 | −0,035 .. +0,013 | 66,6 % |
| Comprobación 2025–nov 2026 | 4 476 | **−0,054** | −0,079 .. −0,028 | 64,8 % |
| Hyperliquid 23/10–06/12/2026 | 118 | −0,089 | −0,244 .. +0,056 | 63,6 % |

Sin el filtro de stop ≥ 2 % (todas las rupturas en largo), el resultado es −0,13 a −0,18 R. El filtro de la v4 sí ayudó,
pero no basta para ganar.

## Por qué hay tantas operaciones negativas

Así terminan las 4 476 señales de 2025–2026:

| Cómo termina | % | R medio |
|---|---|---|
| Cobra el objetivo 1 y después salta el stop en la entrada | 53 % | +0,25 |
| Salta el stop sin cobrar nada | 35 % | **−1,06** |
| Llega a los cinco objetivos | 12 % | +1,58 |

- **Las cuentas no salen.** 0,53 × 0,25 + 0,12 × 1,58 − 0,35 × 1,06 = −0,05 R por operación. Cada stop completo se come
  el beneficio de unas cuatro operaciones «ganadoras».
- **Los costes.** Comisiones y deslizamiento de entrada y salida cuestan unos 0,075 R por operación con stops del
  2–3 %. Antes de costes la señal da unos +0,02 R, prácticamente nada (lo mismo que encontró `ESTUDIO_2021_2026.md`).
- **Con un 5 % de riesgo por operación, las rachas duelen.**
  - En 2025–2026 hubo hasta 12 stops completos seguidos (contando todas las señales, no solo las que caben en el cupo
    de 3).
  - Cuatro stops seguidos ya son casi un −20 % de la cuenta.
- **En los últimos días (Hyperliquid, del 29/11 al 06/12) se ve lo mismo:**
  - De 66 señales, 18 acabaron en stop completo, 38 cobraron poco (+0,02 a +0,98 R) y 10 llegaron lejos.
  - Muchas llegan a la vez: el 03/12 a las 14:30 hubo 6 rupturas en la misma vela y a las 21:15 otras 6, y el 05/12 a
    las 17:15, 5. Son el mismo movimiento del mercado, no seis apuestas distintas.

## Los 16 rasgos

Criterio fijado de antemano para quedar como candidato en 2023–2024: que el quintil extremo sea el peor de los cinco y
que su diferencia con el resto tenga |t| ≥ 3. Ninguno lo cumple; el más cercano es la mecha superior (t 2,8). Las tablas
completas, con 2025–2026 y Hyperliquid, están en `resultado.json`.

R medio por quintil (Q1 = valores más bajos, Q5 = más altos):

| Rasgo | 2023–24 (Q1 → Q5) | 2025–26 (Q1 → Q5) |
|---|---|---|
| Eficiencia 24 h («latigazos») | −0,01 / −0,01 / −0,05 / −0,02 / +0,04 | −0,09 / −0,09 / −0,00 / −0,06 / −0,01 |
| Eficiencia de BTC 24 h | −0,08 / +0,02 / −0,05 / +0,01 / +0,04 | −0,09 / −0,02 / −0,06 / +0,01 / −0,15 |
| Mecha superior de la vela | +0,01 / −0,01 / +0,00 / +0,02 / −0,08 | −0,04 / −0,05 / +0,00 / −0,04 / −0,13 |
| Volumen relativo | −0,06 / −0,03 / −0,06 / +0,05 / +0,05 | −0,14 / −0,07 / −0,06 / −0,01 / +0,04 |
| RSI | −0,06 / −0,03 / −0,02 / −0,00 / +0,06 | −0,11 / −0,10 / −0,01 / −0,02 / −0,03 |
| Expansión del ATR | −0,05 / −0,01 / −0,01 / −0,03 / +0,04 | −0,10 / −0,07 / −0,06 / −0,02 / −0,00 |
| Rupturas fallidas en 24 h | — / −0,00 / −0,07 / −0,01 / +0,05 | — / −0,06 / −0,07 / −0,03 / −0,06 |
| Rupturas a la vez | — / +0,00 / −0,06 / −0,01 / +0,01 | — / −0,06 / −0,03 / −0,07 / −0,06 |

- **La idea de los «latigazos» no se confirma.**
  - Ni la eficiencia de la moneda ni la de BTC, ni las rupturas que fallaron en las 24 h previas, avisan de forma estable
    antes de entrar.
  - Los días malos se reconocen al terminar, no al empezar.
- **Hay una tendencia débil que se repite en los dos periodos:** las rupturas «flojas» rinden algo peor (poco volumen,
  RSI bajo, poca expansión del ATR, poca distancia a la media de 50).
  - Ninguna llega al listón fijado.
  - Mirando ya los dos periodos, se juntaron las cinco en una puntuación de «ruptura fuerte»:
    - en 2023–2024 su mejor tramo daba +0,12 R (IC +0,07..+0,16);
    - en 2025–2026 da −0,006 R (IC −0,08..+0,07);
    - en Hyperliquid, −0,007 R (23 casos).
  - **Lo que parecía funcionar en el pasado desaparece en datos nuevos.** Es el caso típico de un filtro que se ajusta a
    la historia y no aguanta delante.

## Las salidas (mismas entradas)

| Salida | 2023–24 | 2025–26 |
|---|---|---|
| **E0 actual** (5 objetivos, stop a la entrada tras el 1.º) | **−0,011** | **−0,054** |
| E1 sin pasar el stop a la entrada | −0,041 | −0,079 |
| E2 un solo objetivo a 2 R | −0,043 | −0,092 |
| E3 solo stop y cierre a las 4 h | −0,041 | −0,086 |
| E4 stop a la entrada tras el 2.º objetivo | −0,041 | −0,074 |

La salida actual es la mejor de las cinco en los dos periodos. No es el problema.

## Qué se puede hacer (decide Roberto)

No hay un filtro de «abrir / no abrir» que convierta estas señales en ganadoras. Opciones honestas:

1. **Dar el experimento por respondido.** La pregunta era si el estilo de los canales de señales (stop corto, cinco
   objetivos, apalancamiento alto) es viable, y los números dicen que no: ni en 2023–2026 ni en vivo. La cuenta puede
   pararse o quedarse como referencia sin cambios, para seguir midiendo.
2. **Bajar el riesgo por operación** (del 5 % al 1–2 %). No cambia la media negativa, pero las rachas dejan de hundir
   la cuenta y se puede seguir midiendo más tiempo.
3. **Probar la «ruptura fuerte» hacia delante**, prerregistrada como hipótesis nueva y solo en sombra, nunca en la
   cuenta. Viendo que en 2025–2026 no aguantó, lo esperable es que tampoco gane.
4. **No hacer:** añadir filtros mirando las últimas operaciones perdedoras. Con estas muestras, cualquier filtro elegido
   así parecerá funcionar atrás y no delante (es lo que ha pasado con la puntuación de «ruptura fuerte»).

## Limitaciones

- Las operaciones en vivo posteriores al 29/11 están en el PC y no en el repositorio. Aquí se reconstruyen con velas
  públicas de 15 min (no de 1 min, sin libro real, sin el cupo de 3 ni los frenos), así que no coinciden una a una con
  las de la cuenta.
- Precios de Binance en 2023–2026 (Hyperliquid solo desde el 23/10/2026). Sin funding (la operación mediana dura
  ~1,3 h).
- Los 71 cierres en vivo hasta el 29/11 (con reglas v1–v3) sumaron +0,05 R de media y +5 $. Es poca muestra y con
  otras reglas; no contradice nada de lo anterior.

## Repetirlo

Desde esta carpeta:

```
python bajar.py
python senales.py bn bn.jsonl
python senales.py hl hl.jsonl
python analisis.py bn.jsonl hl.jsonl resultado.json
```

Datos en `datos/` (~1,3 GB, no van a git; se vuelven a bajar del archivo público).
