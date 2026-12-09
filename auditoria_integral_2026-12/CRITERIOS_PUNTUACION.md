# Criterios de puntuación del scorecard (fijados ANTES de leer ningún hallazgo)

El coordinador los escribió el 09/12/2026, mientras los auditores trabajaban y antes de recibir ningún informe. Se
aplican tal cual en `08_EVALUACION_GLOBAL.md`. Si algo no encaja, se dirá allí, sin cambiar estos criterios.

## Escala general (0–10)

| Nota | Significado |
|---|---|
| 0–2 | Ausente, no funciona o es peligroso: hay un P0 abierto en el componente, o el componente hace lo contrario de lo que promete |
| 3–4 | Funciona en parte: P1 abiertos, o falta la evidencia básica de que hace lo que dice |
| 5–6 | Funciona con limitaciones: sin P0 ni P1 abiertos, pero con P2 relevantes, o la evidencia es solo parcial (análisis estático sin reproducción) |
| 7–8 | Correcto y verificado: comprobado con reproducción o pruebas, solo con P2 menores o P3 |
| 9–10 | Ejemplar: verificado, probado, documentado y sin hallazgos materiales; comparable con las buenas prácticas de referencia (Freqtrade, NautilusTrader, OWASP…) |
| no evaluable | No hay información suficiente para puntuar sin inventar |

Reglas de aplicación:

- Cada nota cita los ids de los hallazgos y las evidencias que la justifican.
- Un P0 abierto limita la nota del componente a 2 como máximo; un P1 abierto, a 4. «Abierto» = confirmado en la
  revisión cruzada y no arreglado en el commit auditado.
- La nota mide lo que hay en el commit `8c7a665` y en la foto en vivo del 09/12, no lo que dice la documentación.

## Criterios específicos por dimensión

- **Arquitectura:** separación de responsabilidades, aislamiento entre cuentas y procesos, acoplamiento, puntos únicos
  de fallo y capacidad de crecer.
- **Código:** corrección (errores encontrados por cada 1 000 líneas revisadas), manejo de errores, legibilidad y código
  muerto.
- **Estabilidad:** comportamiento ante caídas, reinicios, datos que faltan y límites de la API; paradas silenciosas.
- **Seguridad:** secretos, autenticación, superficie expuesta, imposibilidad de pasar a real sin aprobación y
  dependencias.
- **Calidad de datos:** exactitud, frescura, velas cerradas, huecos, coherencia entre fuentes y trazabilidad.
- **Calidad de las estrategias:** reglas bien definidas, coherentes y con hipótesis económica, aplicadas como se
  especifican. Se puntúa el diseño, no el resultado.
- **Fundamento matemático:** fórmulas correctas (R, tamaño, costes, funding, métricas), supuestos explícitos y
  unidades.
- **Evidencia estadística** (mide si HAY ventaja demostrada, no la metodología):
  - 0–2: ninguna estrategia operada tiene ventaja neta fuera de muestra y hay resultados negativos significativos;
  - 3–4: ninguna ventaja demostrada, sin resultados negativos significativos en lo que se opera;
  - 5–6: alguna estrategia con ventaja fuera de muestra, pero sin confirmar en vivo o sin pasar la corrección por
    pruebas múltiples;
  - 7–8: ventaja neta fuera de muestra, corregida por pruebas múltiples y coherente en vivo con n suficiente;
  - 9–10: lo anterior en varios regímenes y años.
- **Gestión del riesgo:** límites correctos y efectivos, riesgo desconocido no contado como 0, escenarios adversos
  cubiertos y riesgo de ruina medido.
- **Calidad de ejecución:** órdenes, stops verificados, conciliación, idempotencia y recuperación (en real, si existe
  código; si no se puede probar, como mucho 6).
- **Realismo del paper trading:** diferencia medida o estimada frente a Hyperliquid real en llenados, costes, funding,
  margen y liquidación.
- **Calidad del backtesting:** ausencia de look-ahead y fugas, costes, fuera de muestra, holdout, pruebas múltiples
  (DSR/PBO), reproducibilidad y paridad entre el backtest y producción.
- **Inteligencia artificial:** valor medido frente a no usar IA, aislamiento de las decisiones, validación de la salida,
  coste y defensa ante inyección de prompts.
- **Seguimiento de ballenas:** selección sin sesgo, latencia y ventaja neta medida.
- **Análisis de noticias:** fuentes fiables, rumor frente a hecho, duplicados, frescura, valor medido y aislamiento de
  las decisiones.
- **Cuenta principal / cuenta agresiva:** diseño, resultados medidos con su incertidumbre, coherencia con su propósito y
  control del riesgo.
- **Observabilidad:** que el estado que se muestra sea el real, que las alertas lleguen y que los errores no queden
  tragados.
- **UX/UI:** si el propietario puede contestar las 10 preguntas del apartado 25 del encargo; coherencia entre el
  frontal y el backend; accesibilidad; estados vacíos y de error.
- **Calidad de pruebas:** que pasen, cobertura de rutas críticas y de error, pruebas que de verdad prueban (mutaciones)
  y hermeticidad.
- **Preparación para operar con dinero real:** 0–2 si no hay ninguna estrategia con ventaja demostrada, aunque la
  ingeniería sea buena. Por encima de 4 solo con ventaja demostrada, ejecución real probada en testnet y P0/P1
  cerrados.
