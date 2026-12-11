# Revisión cruzada del auditor 2 (ingeniería, ejecución y seguridad)

Commit auditado: `8c7a665`. Revisados los 71 hallazgos de los otros dos auditores: 34 del auditor 1
(`01_AUDITORIA_TRADING_CUANTITATIVO.md`, `auditor1/hallazgos_A1.jsonl`) y 37 del auditor 3
(`03_AUDITORIA_IA_DATOS_PRODUCTO.md`, `auditor3/hallazgos_A3.jsonl`). No he tocado el 02, `hallazgos_A2.jsonl` ni nada
fuera de `auditor2/`.

Entregables:

- `auditor2/revision_cruzada_A2.jsonl`: 72 líneas. Son 71 veredictos y 1 autocorrección.
- `auditor2/hallazgos_nuevos_A2.jsonl`: 1 hallazgo nuevo, A2-E-014.
- Scripts nuevos:
  - `auditor2/scripts/A2_rc_anadir.py`: añade y valida las líneas de forma incremental.
  - `auditor2/scripts/A2_rc_parada_invisible.py`: reproduce A2-E-014.
- Resultado: `auditor2/resultados/A2_rc_parada_invisible.json`.

## 1. Resumen

| | Auditor 1 | Auditor 3 | Total |
|---|---|---|---|
| Confirma | 31 | 33 | 64 |
| Discute | 3 | 4 | 7 |
| Refuta | 0 | 0 | 0 |
| Pendiente | 0 | 0 | 0 |

He reproducido o recalculado 9 de los 71. El resto lo he comprobado sobre el código citado (archivo:línea) o sobre los
resultados de los otros auditores. Ningún hallazgo es falso. En 6 propongo otra severidad: 1 de P1 a P2 y 5 de P2 a P3.

Respuesta a las cuatro preguntas del coordinador:

1. **¿Tienen fugas o errores de código los backtests propios?**
   - **Backtest de las estrategias de 4 h** (`1A_backtest.py`, `1A_prep_datos.py`): no tiene fugas.
     - La entrada se hace a la apertura de la vela i+1.
     - El régimen de BTC sale de la vela de la señal, igual que en `motor.py:494`.
     - El funding se toma hasta el cierre de la señal.
     - La volatilidad extrema usa la última vela de 1 h del bloque.
     - El universo solo usa velas anteriores (`bisect_left − 1`).
     - El R está bien calculado: deslizamiento en R, funding con su signo y comisión tomadora a la entrada y a la salida.
     - Hay un error inocuo en `agrupar`: el cierre se calcula mal, pero después se sobrescribe con el correcto.
     - He recalculado las cuatro medias desde sus CSV y coinciden.
   - **Backtest de la agresiva** (`1B_backtest_agresiva.py`): tampoco tiene fugas.
     - El universo de cada día sale de los 7 días anteriores.
     - La entrada se hace a la apertura siguiente, y no se entra si hay un hueco en los datos.
     - El recorrido dentro de la vela es conservador.
     - Los objetivos solo se cuentan si el precio los cruza.
     - El control de entrada aleatoria solo usa los 7 días previos.
   - **Sesgos que quedan:**
     - Supervivencia parcial: entre las 214 monedas solo hay 2 que dejaron de cotizar antes del final (RNDR y MATIC).
     - Se usan precios y funding de Binance, no de Hyperliquid.

     Los dos favorecerían a las estrategias, así que refuerzan la conclusión de que no hay ventaja.
2. **¿Se reproduce el laboratorio roto?** Sí. Lo he reproducido en mi copia con el script del auditor 3:
   `AttributeError: 'Memoria' object has no attribute 'valorar'` en `laboratorio.py:888`. A1-Q-001 y A3-I-001 son el
   mismo hallazgo.
3. **¿Salen las cifras del panel del backend que se dice?** Sí, en todo lo que he comprobado. Las discrepancias vienen
   de definiciones distintas entre vistas:
   - **A3-U-001:** `panel._estadistica` excluye del recuento los resultados desconocidos; `resumen_cerradas` los incluye;
     el Historial no aplica la puesta a cero. Eso da 42, 43 y 52 operaciones.
   - **A3-U-019:** el saldo se añade sin redondear y la escala del gráfico solo se ensancha si la diferencia es menor
     que 1e-9.
   - **A3-U-004:** la etiqueta «Retrasado» no puede aparecer nunca, porque los dos umbrales son de 120 s.
   - **A3-I-005:** el riesgo informativo es un noisy-OR que se acerca a 100 al haber muchos acontecimientos
     (`inteligencia.py:1258-1261`).
4. **¿Son reales los fallos de seguridad de las noticias?** Sí, pero su impacto es bajo. Los dejo en P3.
   - Lo he reproducido con un script propio en la copia, con `python -I` y expat 2.9.0:
     - Un DOCTYPE colocado tras un comentario con `<x` esquiva `_prologo_peligroso`. Hay una segunda vía que el
       auditor 3 no cita: tras una instrucción de proceso con `<x`.
     - Cualquiera de las dos permite expandir una entidad interna.
   - No hay XXE: expat deja sin resolver las entidades externas y da «undefined entity». La entidad de parámetro externa
     se acepta, pero no se carga.
   - La expansión exponencial (10^8) la corta el límite de amplificación de expat.
   - Lo único que se consigue es meter un texto que el autor del feed podría escribir directamente.
   - La inyección de prompts (A3-I-006) existe, pero la defensa del sistema es estructural:
     - la IA no tiene herramientas ni poder de decisión;
     - su salida se valida campo a campo;
     - el panel la pinta con `textContent`;
     - los enlaces los pone el código.

     Lo que sí falta es cotejar el contenido de la respuesta (A3-I-016).

## 2. Desacuerdos importantes

| Hallazgo | Ellos | Yo | Argumento |
|---|---|---|---|
| A1-Q-002 (el laboratorio valida otra población) | P1 | P2 | Ver abajo. |
| A1-G-101 (la capa A del TMI mira dentro de la vela) | P2 | P3 | Ver abajo. |
| A1-Q-004 (fuerza depende de la fase del rebalanceo) | P2 | P3 | Ver abajo. |
| A3-I-002 (el cerebro no tiene valor demostrado) | P2 | P3 | Ver abajo. |
| A3-I-004 («concluyente» con 30 casos correlacionados) | P2 | P3 | Ver abajo. |
| A3-U-019 (caída vertical y −0,00 $ en el gráfico) | P2 | P3 | Ver abajo. |
| A3-I-003 (reentreno con el holdout) | P3 | P3 | Ver abajo. |

**A1-Q-002 (P1 → P2).** El defecto es real y el backtest que lo prueba es correcto. Lo bajo a P2 por tres razones:

- Hoy no se promueve nada con ese veredicto: el paso a real exige `promocion.py` y la aprobación de Roberto.
- Las dos poblaciones llegan a lo mismo: no hay ventaja (t por días de 0,29 y −0,27).
- La paridad completa es imposible, porque la horquilla, la profundidad y el impacto dependen del libro en vivo.

Urgencia: antes de real.

**A1-G-101 (P2 → P3).** La semántica del Pine se reproduce bien, y la capa B ya la ejecuta sin llenados retroactivos
(`ejecutada_divergente`). El panel ya distingue «A · teórica» de «B · ejecutable», y las dos capas son negativas, así
que ninguna conclusión cambia.

**A1-Q-004 (P2 → P3).** Con los CSV del auditor 1 (fase vigente: n 260, desviación típica del R 1,97), el error típico
de cada fase es de unos 0,12 R. Dos errores típicos (±0,24 R) cubren todo el rango entre fases (−0,12..+0,26), y las
fases comparten días y monedas. Muestra fragilidad, no un defecto.

**A3-I-002 (P2 → P3).** El análisis es correcto, pero el cerebro solo mide (`bot.py:1016-1024`) y no lleva a ninguna
decisión. Añado una causa alternativa: la comparación entre aceptadas y rechazadas mezcla operaciones con llenado
pesimista de `papel.py` y sombras modeladas.

**A3-I-004 (P2 → P3).** El defecto estadístico es real. Lo bajo porque ningún módulo de decisión lee esas evaluaciones y
porque el error no favorece a la IA: ya rinde peor que la línea base.

**A3-U-019 (P2 → P3).** El mecanismo está confirmado en el código, pero es cosmético: la cifra se lee bien (−0,00 $) y
nadie decide nada a partir de ese trazo.

**A3-I-003 (sigue en P3, discuto el contenido).** Reentrenar con todos los datos después de validar es práctica habitual.
El riesgo está en otro sitio: que el holdout siguiente se solape con datos que el modelo desplegado ya ha visto. El
indicador de «faltan datos» sí es un defecto de los rasgos.

**Lo que mantengo aunque podría parecer exagerado.** A1-Q-001 y A3-I-001 se quedan en **P1**, porque es un fallo
silencioso que afecta a decisiones:

- la agenda da el laboratorio por hecho aunque falle;
- no hay validación semanal;
- los veredictos por periodo se quedan sin laboratorio.

Matiz: hoy no reduce las entradas. El cerebro solo mide, y ruptura y fuerza operan por configuración, así que cuando el
modelo caduque (hacia el 13/12) el bot seguirá operando.

**Duplicados entre auditores**, que conviene fundir al consolidar:

- A1-Q-001 = A3-I-001.
- A1-Q-012 ≈ A3-U-002 (mismo origen en `ledger.via_decision`).
- A1-Q-007 ≈ A3-U-008 (los fills de la ampliación entran en el precio de entrada).
- **A3-U-017 = A2-S-004.** Debe quedar con la severidad de A2-S-004 (P2) y contarse una sola vez.
- A3-I-005 ya incluye A3-U-020; A3-U-022 y A3-U-003 se resuelven con el mismo agregado de motivos de descarte.

## 3. Descubrimientos nuevos y autocorrección

**A2-E-014 (P2, reproducido).** Con la parada experimental activa, el bot dice «operando» y «sin bloqueos». La parada
(P08-T03) se aplica candidata a candidata en `procesar_candidatas` (`bot.py:1003-1004`), pero no está en
`bloqueos_entrada`.

Consecuencias:

- `panel_datos.json` publica `operando: true` y `bloqueos: []`, sin ningún campo de parada.
- La portada y la comprobación «Entradas permitidas» del Taller dicen que todo está en orden, mientras todas las
  propuestas se rechazan.
- Solo lo delatan el contador genérico «Incidentes técnicos» y las fichas de Descartes.

Está en la frontera entre mi A2-E-008, que explica cómo se dispara, y A3-U-003 / A3-U-005, que tratan de lo que el
panel no cuenta. Script: `auditor2/scripts/A2_rc_parada_invisible.py`.

**Autocorrección de A2-E-008:**

- **Se dispara menos de lo que dije.** `_parada_experimental` solo se evalúa en `procesar_candidatas` (`bot.py:916`).
  Un corte de unos 75 s solo activa la parada si la ejecución sigue degradada justo cuando se procesan propuestas.
  - Es plausible con errores 502 o 429 de la API de lectura en los cierres de 4 h.
  - Mi script llamó directamente a `parada_experimental.motivos`, no al bucle del bot.
  - Bajo la confianza a media. Mantengo P2, porque cuando ocurre es persistente.
- **Es más difícil de ver de lo que dije.** No «queda en el panel», como escribí: ver A2-E-014.

**Candidatos que he descartado:**

- Un laboratorio fallido guarda igualmente unos 80 MB en `datos_lab_versiones/`: `versiones_datos.guardar` se ejecuta en
  `laboratorio.py:1434-1441`, antes del bucle que falla. Lo descarto porque un laboratorio correcto guarda lo mismo y la
  agenda no reintenta: no hay crecimiento extra.
- Las `shadow_abiertas` cuentan en los huecos de riesgo (`bot.py:1118`). Lo descarto porque solo existen en modo shadow,
  no en simulado.

## 4. Lo que no he podido comprobar

- No he vuelto a ejecutar enteros los backtests del auditor 1 (horas de CPU). Lo que hice:
  - revisar su código buscando fugas;
  - recalcular las cifras de 4 h desde sus CSV;
  - comprobar las de la agresiva en su JSON.

  Tampoco he ejecutado sus scripts del TMI (paridad, mutaciones) ni el Monte Carlo.
- No he pedido de nuevo al panel en vivo las cifras que citan el auditor 1 y el auditor 3 (`/api/operaciones`,
  `/api/inteligencia`, `/api/noticias` y `/api/carry` del 09/12 y el 10/12), ni he hecho capturas. Las doy por buenas
  porque el código que las produce coincide con su lectura.
- No tengo logs del PC posteriores al 02/12. No puedo confirmar cuántos laboratorios fallaron de verdad, ni si alguna vez
  saltó una parada por ejecución degradada.
- No he medido la base de precios entre Hyperliquid y Binance por moneda (A1-G-112). El archivo
  `auditor3/resultados/A3_rc_hl_vs_binance.json` podría servir.
- Los hallazgos de accesibilidad y diseño (A3-U-009, U-011, U-012 y U-016) están fuera de mi especialidad. Solo he
  comprobado que existe el código citado, y he aceptado la severidad del auditor 3.
- Para Binance, la API pública responde «restricted location» desde este entorno. No he podido descargar datos nuevos,
  así que he usado los que ya estaban en caché.
