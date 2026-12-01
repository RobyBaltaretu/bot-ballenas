# Experimentos

Qué se está probando, con qué criterio y cuándo se abandona. Sin ficha completa no se lanza nada (`experimentos.py`);
sin prerregistro no se juzga nada (`preregistro.py`).

| Experimento | Estado | Criterio de éxito | Criterio de abandono |
|---|---|---|---|
| Laboratorio semanal (rejilla fija) | Activo (domingos) | «supera» con Deflated Sharpe, meseta, holdout de un solo uso y exceso sobre el mercado | `no_supera` → sigue en sombra o al cementerio |
| `ruptura_4h_regimen` | Acumulando muestra | Con la muestra fija (30 operaciones, 20 días): media > 0, t por días ≥ umbral (α 5 %/3) y > 0 con costes ×2 | Si falla cualquiera, rechazada y al cementerio; si en 3 meses no reúne la muestra, se archiva |
| Carry cubierto | Activo en su cuenta ficticia | Entradas con beneficio neto adverso > 0 (criterio `carry-neto-v1`) | Si en 3 meses no hay ninguna entrada válida o la economía no compensa, se archiva |
| Investigación nocturna | Congelada (ADR-002) | — | Le faltan la hipótesis y el criterio de abandono |
| Cuenta agresiva | Sigue (ADR-003) | No cuenta como evidencia de ventaja | Decisión de Roberto |

## Cómo se mide

- **Referencias obligatorias:** no operar, operar todas las señales válidas y una regla simple
  (`python referencias.py aprendizaje.json`).
- **Concentración:** mejores 1, 2 y 5 operaciones, el resultado sin ellas y el n efectivo. El resumen del panel lo
  incluye.
- **Cerebro:** uplift económico emparejado. Con la instantánea del 29/11 da −0,46 R por señal frente a operar todas.
- **Potencia:** para detectar +0,10 R hacen falta ≈ 1.104 operaciones independientes (la auditoría daba 1.103).

## Cementerio

846 hipótesis rechazadas (840 de investigación y 6 estrategias del laboratorio), con su motivo y su condición de
reapertura: solo con una hipótesis **materialmente nueva**. `experimentos.importar_cementerio()` las lee sin
modificarlas.
