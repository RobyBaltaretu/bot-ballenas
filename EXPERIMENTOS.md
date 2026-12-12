# Experimentos

Qué se está probando, con qué criterio y cuándo se abandona. Sin ficha completa no se lanza nada (`experimentos.py`);
sin prerregistro no se juzga nada (`preregistro.py`).

| Experimento | Estado | Criterio de éxito | Criterio de abandono |
|---|---|---|---|
| Laboratorio semanal (rejilla fija) | Activo (domingos) | «supera» con Deflated Sharpe, meseta, holdout de un solo uso y exceso sobre el mercado | `no_supera` → sigue en sombra o al cementerio |
| `ruptura_4h_regimen` | Acumulando muestra | Con la muestra fija (30 operaciones, 20 días): media > 0, t por días ≥ umbral (α 5 %/3) y > 0 con costes ×2 | Si falla cualquiera, rechazada y al cementerio; si en 3 meses no reúne la muestra, se archiva |
| Carry cubierto | Activo en su cuenta ficticia | Entradas con beneficio neto adverso > 0 (criterio `carry-neto-v1`, ≈ 124 %/año de funding). El laboratorio juzga esta misma regla (`carry_realista.regla_operada`, F2-05) por día de calendario. Con 200–230 USD no compensa ni al 200 %/año | Si en 3 meses no hay ninguna entrada válida o la economía no compensa, se archiva |
| Investigación nocturna | Congelada (ADR-002) | — | Le faltan la hipótesis y el criterio de abandono |
| Cuenta agresiva (reglas v5: solo ruptura en largo; retroceso archivado el 01/12 por no pasar el filtro) | Sigue, `SIMULADO_EXPERIMENTAL` (ADR-003; ADR-005 propuesta) | Etiqueta confirmatoria: ≥ 200 cierres forward de la versión actual, ≥ 60 días, R neto > 0 con IC90 > 0, mejor que su regla base sin filtros (ruptura_15m en los dos lados y con cualquier stop, seguida sin dinero; antes la gemela, 02/12/2026), meses estables | Decisión de Roberto (la liga no la cierra ni la lleva a real) |
| Liga de estrategias (P13) | Activa: todas en sombra con muestra cero | Puertas versionadas de `liga_politica` (ver `CRITERIOS_DE_PROMOCION.md`) | Rechazo automático de la versión con ≥ 100 cierres y el IC90 entero por debajo de 0; caducidad a los 365 días |

## Cómo se mide

- **Referencias obligatorias:** no operar, operar todas las señales válidas y una regla simple
  (`python referencias.py aprendizaje.json`).
- **Concentración:** mejores 1, 2 y 5 operaciones, el resultado sin ellas y el n efectivo. El resumen del panel lo
  incluye.
- **Cerebro:** uplift económico emparejado. Con la instantánea del 29/11 da −0,46 R por señal frente a operar todas.
- **Potencia:** para detectar +0,10 R hacen falta ≈ 1.104 operaciones independientes (la auditoría daba 1.103).

## Liga (P13)

- Participantes: cada estrategia que el bot genera (también las archivadas, solo medidas), `ruptura_4h_regimen`
  (derivada), cerebro 1 h y 4 h, memoria y exploración amplia (selectores, sin promoción: ADR-001), cartera de
  funding y liquidaciones (solo su historia), la cuenta agresiva y el carry.
- Cada versión guarda su prerregistro con la política de su familia **congelada**: cambiar la política después no
  rebaja sus puertas. El número de variantes del DSR es el real del laboratorio.
- Reconstrucción offline (mismos datos, mismo resultado): `python liga.py`.

## Cementerio

846 hipótesis rechazadas (840 de investigación y 6 estrategias del laboratorio), con su motivo y su condición de
reapertura: solo con una hipótesis **materialmente nueva**. `experimentos.importar_cementerio()` las lee sin
modificarlas.
