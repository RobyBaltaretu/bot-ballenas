# Resumen de la ejecución del plan de la auditoría

Rama `desarrollo/plan-auditoria`, sin fusionar. El bot en marcha (`main`) no se ha tocado. 1201 pruebas OK.

**Tablero:** 59 tareas hechas, 1 que no se hace (P01-T05, por tu decisión ADR-003) y 10 bloqueadas porque necesitan
tiempo o muestra:
- P03-T03: calibrar la simulación;
- P05-T03/T04: estabilidad y decisión sobre la ruptura;
- P06-T06: decisión sobre el carry a 3 meses;
- P07-T06: promoción del cerebro;
- P12: testnet, piloto y revisión a 90 días.

Detalle de cada tarea (commit, pruebas y límites) en `NOTAS_TAREAS.md`.

## Qué cambia cuando fusiones

- **La cuenta simulada deja de abrir operaciones:** todo está en `SOMBRA` (ADR-001) y se mide en sombra.
- **El cerebro, la memoria y la exploración solo miden.** Las ballenas y Binance/Bybit solo observan.
- **Archivadas:** la cartera direccional de funding y las estrategias negativas (retroceso, reversión, funding, fuerza
  y momentum de 4 h, y todas las de 1 h).
- **Retirados del funcionamiento:** el analista de IA, macro, CoinGlass y las liquidaciones.
- **La investigación nocturna queda congelada** (ADR-002). El laboratorio de los domingos sigue.
- **La cuenta simulada usa los límites del piloto** (1 %, 3 %, 2x y 3 posiciones). Si prefieres los anteriores, pon
  `"simulado": {"limites": "estres"}`.
- **El modo real no puede arrancar** (`cerrojo_real`) y además exigiría una confirmación local atada a la huella.
- **Parada experimental persistente:** si salta, todo vuelve a sombra hasta `/revisarparada CONFIRMAR-REVISION`.
- **El panel queda en cuatro vistas** (Cuenta, Operaciones, Evidencia y Salud) y sin el panel clásico. No lo he probado
  en el navegador.
- **El carry** usa precios del mismo momento para la base (fallo corregido) y exige un beneficio neto adverso
  positivo (≈ 124 %/año).

## Lo que dicen los datos (instantánea de git del 29/11; nada es concluyente)

- **Cerebro:** frente a operar todas las señales resta valor, −0,46 R por señal, IC95 [−0,64; −0,27]. Comparado dentro
  de cada estrategia, la diferencia es ≈ 0, con IC95 [−0,52; +0,51].
- **Carry:** con 200–230 USD no compensa ni con un funding del 200 %/año. Para empatar con 20 USD al mes de coste
  humano harían falta ~1.526 USD a un 124 %/año.
- **`ruptura_4h_regimen`:** con 30 operaciones solo puede detectar una ventaja ≥ 0,73 R.
- **Lo operado hasta ahora:** 44 operaciones, +18,17 USD, pero R medio −0,12, con IC95 [−0,46; +0,24].
- **El laboratorio** tarda 5–6 h, no 1,5 h.

## Lo que queda en tus manos

1. Revisar y fusionar la rama: después, `/aplicarconfig` y reiniciar el panel.
2. Decidir el presupuesto propuesto, que hoy se supera: 4 experimentos frente a 3, y 355 minutos de laboratorio frente
   a 240.
3. Si quieres, marcar en el Brain las ADR como aprobadas: yo no puedo hacerlo.
