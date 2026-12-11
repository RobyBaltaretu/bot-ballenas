# 11 — Resumen ejecutivo y veredicto del comité

**Bot Ballenas: auditoría integral independiente de tres expertos.** Diciembre de 2026.

- **Código auditado:** commit `8c7a665`.
- **Datos:** foto del repositorio del 29/11/2026 y panel en vivo (`bot.kreatyalabs.com`, solo GET) el 09 y el
  10/12/2026.
- **Seguridad de la auditoría:**
  - no se envió ninguna orden;
  - no se usó ningún LLM;
  - no se leyó `.env` ni ningún otro secreto;
  - no se cambió código, configuración, posiciones ni datos del bot.

## 1. Veredicto en cinco líneas

1. **Mecánicamente funciona.**
   - En simulado opera, protege con stops, lleva una contabilidad correcta y la puerta a real está cerrada y bien
     probada.
2. **No hay ninguna ventaja estadística demostrada.**
   - Ninguna estrategia que opera o ha operado gana después de costes.
   - La cuenta agresiva y el TMI pierden de forma significativa en backtest.
3. **El laboratorio que debería medirlo está caído desde el 30/11.**
   - Además, valida otra población de operaciones de la que se opera.
4. **El panel no dice la verdad completa.**
   - Dice «Todo en orden» con 7 días sin entradas y con el laboratorio caído.
   - Da cuatro cifras distintas de resultado.
   - Enseña «▲ COMPRA» de una IA que acierta menos que una regla ingenua.
5. **No está preparado para dinero real** (nota 1 sobre 10), y no lo estará mientras no haya una ventaja demostrada en
   la población que se opera.

## 2. Cifras de la auditoría

| | |
|---|---|
| Archivos de producción auditados | 180, con 45 303 líneas. Todos leídos enteros por al menos un auditor; 44 por dos |
| Hallazgos registrados | 115: 108 de la fase 1 y 7 de la revisión cruzada |
| Revisiones cruzadas | 216 veredictos y 3 autocorrecciones: ninguno refuta; 15 discuten la severidad o la lectura |
| Consenso | 100 confirmados por los 3; 7 por 2; 7 por 1 con evidencia; 1 discutido; 0 refutados |
| Hallazgos únicos | **0 P0 · 2 P1 · 21 P2 · 81 P3** |
| Experimentos reproducibles | 26 (E1-E26 en el 07), con sus scripts y resultados |
| Pruebas del proyecto | 1 511 OK, herméticas, con un 77 % de cobertura |

## 3. Respuestas a las 22 preguntas (sección 37)

### 1. ¿Bot Ballenas funciona correctamente?

**En lo mecánico sí, y con defectos.**

- **Lo que funciona:**
  - opera en simulado;
  - pone y verifica los stops;
  - el ledger cuadra con el saldo (+36,98 $ desde el 28/10 = 268,98 − 232);
  - los datos de mercado coinciden con Hyperliquid;
  - la barrera a real aguanta.
- **Lo que no funciona:**
  - **El laboratorio semanal.** Falla desde el 30/11 con `AttributeError` (P1, G01).
  - **Las salidas que fallan.** Una salida que falla deja la operación en «cerrando» para siempre: sin reintento y sin
    aviso (P1, G02).
  - **La parada experimental.** Un corte de red breve, si coincide con el procesado de propuestas, puede activarla y
    bloquear todas las entradas mientras el panel dice «operando» (P2, G03).

### 2. ¿Qué funcionalidades están realmente verificadas?

Verificadas con reproducción o pruebas:

- **La barrera a real** (E14):
  - 34 comprobaciones;
  - de 21 mutaciones se detectan 17;
  - ningún botón, comando, configuración o promoción de la liga lleva a testnet o a real;
  - no hay ningún método de retirada.
- **El dimensionado y el riesgo abierto:** correctos, y el riesgo desconocido no cuenta como 0 (A1, E8).
- **El cálculo del R, la liquidación y el funding:** fórmulas correctas y coherentes con la documentación de
  Hyperliquid (A1, A2).
- **La recuperación tras un corte** antes del envío o con la respuesta perdida (E13: R1-R3 y R11).
- **Los datos de mercado en vivo:** 48 de 48 velas idénticas a Hyperliquid; precios dentro de su vela (E22).
- **El aislamiento:** la agresiva, el carry y el TMI no tocan la cuenta principal, y ninguna IA decide operaciones (A2,
  A3).
- **La réplica en Python del TMI:** 10 267 de 10 267 operaciones idénticas a una implementación independiente (E6).
- **La batería de pruebas:** 1 511 OK y sin red (E16).
- **La técnica del panel:** 0 errores de consola en 244 pantallas, CSP estricta y escapado por `textContent` (E22).

### 3. ¿Qué funcionalidades parecen funcionar, pero no están suficientemente probadas?

- **La ejecución real.** No se ha probado en testnet. Hay defectos que solo se ven en real:
  - `userFunding` sin paginar (A2-E-011);
  - cliente firmante sin timeout (A2-E-009).
- **Los llenados del simulado.** No se han comparado nunca con llenados reales. Los llenados en reposo son siempre
  enteros (optimista) (02 §13).
- **La recuperación tras parones de más de 83 h** (A2-E-010). Nunca ha pasado.
- **Las alertas.** Solo van a Telegram, que no está configurado, y un envío rechazado se da por bueno (A2-S-006,
  A2-S-007).
- **El carry.** Opera con 0 operaciones: no se ha ejercitado (A1-Q-010).
- **Las ballenas.** La ventaja y la latencia no están medidas.
- **El Taller.** Da por sanos subsistemas que no vigila (A3-U-005).
- **La paridad del TMI con TradingView.** No está demostrada (A1-G-114).
- **El despliegue en el VPS.** Los scripts existen, pero no se han usado (A2-S-017 a A2-S-021).

### 4. ¿Cuáles son los principales errores?

1. **El laboratorio semanal está roto** (A1-Q-001 = A3-I-001, P1).
2. **Un cierre fallido no se reintenta** y además no se ve (A2-E-001 + A3-U-023, P1).
3. **El laboratorio valida una población distinta de la que se opera** (A1-Q-002; P2 hoy, P1 antes de promocionar).
4. **La parada experimental** es persistente por un corte de red, invisible y sin salida desde el panel (A2-E-008,
   A2-E-014, A3-U-025).
5. **Fallos de persistencia tras un corte** (A2-E-002 a A2-E-007):
   - órdenes propias tomadas por ajenas;
   - `estado.json` dañado que solo se protege una vez;
   - el ledger, que no repara una línea cortada;
   - la rotación sin reintento en Windows.
6. **El panel** dice «Todo en orden» sin estarlo, da cuatro cifras de resultado y atribuye al cerebro decisiones que
   no toma (A3-U-001, A3-U-002, A3-U-003, A3-U-005).
7. **Seguridad del panel:**
   - sin validar el Host (DNS rebinding);
   - público sin clave;
   - un freno de contraseñas que bloquea también al acceso local;
   - una restauración de configuración que cambia claves protegidas (A2-S-001 a A2-S-004).
8. **La IA y la inteligencia** se presentan como concluyentes aunque rinden peor que la línea base (A3-I-004,
   A3-U-013).

### 5. ¿Cuáles son los mayores riesgos?

- **Tomar decisiones sin un instrumento de medida.**
  - El laboratorio está caído, valida otra población y la estadística de la liga trata como independientes
    observaciones que no lo son.
  - Riesgo de promocionar algo por error, o de abandonar algo sin motivo.
- **Confundir la suerte con la ventaja.**
  - El +0,145 R en vivo (t 0,8) se explica por los cortos en un mercado bajista.
- **Fallo silencioso.**
  - Paradas, cierres atascados o laboratorios caídos que el panel no enseña.
  - Sin Telegram, nadie se entera.
- **Exposición del panel a internet sin clave.** Hoy no expone secretos (A3 lo comprobó), pero sí todo el estado.
- **La cuenta agresiva:**
  - con un riesgo del 5 % y R ≤ 0, la quiebra es casi segura: 43 % a 90 días y 98,7 % a un año (E7);
  - en simulado es un experimento;
  - en real sería una pérdida segura.
- **Un salto de precio grande.** Con stops cortos, un salto del 20 % costaría ~35 % de la cuenta: el control de
  desplome solo cubre los llenados dentro del 10 % de tolerancia (E8).
- **Independencia limitada de esta auditoría.** El mismo modelo escribió parte del código (08 §5.3).

### 6. ¿Qué estrategias presentan mejor evidencia estadística?

**Ninguna tiene ventaja demostrada.** Las «menos malas» son:

| Estrategia | Población | n | R medio | IC95 | Lectura |
|---|---|---|---|---|---|
| ruptura_4h, como se opera | backtest propio de 3,9 años | 586 | +0,017 | −0,11..+0,14 | inconcluyente |
| ruptura_4h, simulando las salidas con velas de 15 min | ídem | 586 | +0,088 | −0,06..+0,22 | inconcluyente |
| fuerza_4h, como se opera | ídem | 37 | +0,34 | −0,26..+0,98 | inconcluyente, y con su ritmo (~9,5 al año) no acumulará evidencia útil |
| Carry de funding (laboratorio) | — | — | +12,7 %/año | — | anualizado solo sobre los días con posición |

Sobre el carry:

- La regla que se opera exige un funding de ≈ 124 %/año para entrar y lleva 0 operaciones.
- El único estudio aparte que superó sus criterios (el factor de funding, estudio B) no es la regla que se operó
  (A1-Q-018).

### 7. ¿Qué estrategias presentan peor evidencia?

Con resultados **negativos y significativos**:

| Estrategia | n | R medio | Medida |
|---|---|---|---|
| Rupturas de 15 min sin filtros | 186 058 | −0,134 | IC −0,147..−0,122 |
| Variantes de ruptura de 4 h con stop a 1,5 ATR | — | −0,20..−0,22 | t de −6,5 a −10 |
| TMI capa A (teórica) | — | −0,13 | t −5,1; además, no se puede ejecutar |
| TMI capa B (ejecutable) | — | −0,49 | 2 quiebras |
| Agresiva v5 | 14 710 | −0,033 | IC −0,054..−0,013 |
| Agresiva v5 en el universo de Hyperliquid | — | −0,055 | — |

Las retiradas antes (retroceso_4h, funding_4h y reversion_4h) ya eran negativas en los laboratorios del proyecto.

### 8. ¿La cuenta agresiva está bien diseñada para trading intradía?

**No.** Como experimento cumple su propósito: demuestra con números que ese estilo no es viable. Pero como diseño de
trading:

- **Ventaja y costes:** su ventaja bruta (+0,032 R) es la mitad de sus costes (≈ 0,065 R), y en vivo las comisiones
  son el 80 % del bruto.
- **Sin dirección:** la entrada contraria da lo mismo que la señal, así que la ruptura aporta movimiento, pero no
  dirección (A1-G-107).
- **Riesgo:** el 5 % por operación con R ≤ 0 lleva a la quiebra (A1-G-113).
- **Universo:** el backtest usa otro universo que el que se opera (A1-G-106).
- **Reglas:** las reglas v3, v4 y v5 se eligieron mirando todo el periodo (A1-G-109).
- **Stops:** el filtro de stop y el techo de stop se contradicen (A1-G-110).
- **Lo que está bien:** la mecánica de liquidación, el funding y el libro reales.

### 9. ¿Qué está impidiendo mejorar su rendimiento?

1. **No hay ventaja en la señal.** Antes de costes, el R está prácticamente en cero en todos los años.
2. **Los costes de las operaciones cortas.** Con stops del 2-3 %, las comisiones de tomador a la entrada y a la salida
   se comen más de lo que la señal aporta.
3. **El riesgo por operación (5 %).** Convierte la varianza en quiebra antes de que se pueda medir nada.
4. **Un método que se adapta a lo ya visto.** Cada versión filtra lo que perdió en el periodo que se miró, así que su
   mejora en backtest no se sostiene fuera de muestra.

**No es un problema de ajustes:** el comité no recomienda seguir afinando filtros (ver las propuestas descartadas del
09).

### 10. ¿El seguimiento de ballenas aporta valor real?

**No evaluable, y sin evidencia a favor.**

- No hay ningún backtest independiente y la latencia no está medida.
- En vivo solo hay 2 operaciones.
- La selección del laboratorio tiene sesgo de supervivencia y de selección por resultado: elige con la tabla de líderes
  de hoy y mide su pasado (A1-Q-015).
- Hoy las ballenas solo observan.

### 11. ¿La inteligencia artificial mejora las decisiones?

**No.** Hoy ninguna IA decide operaciones, lo cual es correcto. Donde se mide, rinde peor que una regla ingenua:

| Medida | Fecha | IA | Regla ingenua |
|---|---|---|---|
| Posturas de la IA de noticias a 24 h | 09/12 | 45,7 % (n 35) | 51,4 % |
| Posturas de la IA de noticias a 24 h | 10/12 | 40,9 % (n 44) | 59,1 % |
| Inteligencia | — | 39 % (n 77) | 70,1 % |

Sobre el cerebro (modelo ridge):

- No tiene valor demostrado.
- La lectura «rechaza lo que gana» es un efecto de composición: dentro de ruptura_4h, lo que acepta (+0,38 R) supera
  a lo que rechaza (−0,03 R), con n 24 y 23. No es significativo.

### 12. ¿Estamos utilizando correctamente los datos disponibles?

**En parte.**

- **Bien:**
  - las velas cerradas de Hyperliquid;
  - el funding en sus unidades;
  - la ausencia de look-ahead;
  - la contabilidad desde el ledger.
- **Mal o incompleto:**
  - **El laboratorio:** no usa los filtros de producción (A1-Q-002).
  - **Las salidas:** se simulan con velas de 4 h teniendo velas de 1 h (A1-Q-005).
  - **El simulado:** cobra el funding predicho en vez del liquidado (A2-E-012).
  - **Binance:** se usa como sustituto de Hyperliquid sin comprobarlo de forma sistemática (A3-I-018). A3 lo midió:
    es equivalente en el piloto desde el 15/10, salvo XMR.
  - **La historia propia de Hyperliquid de 15 min y 1 min:** no se archiva. El tope de 5 000 velas impide
    reconstruirla después.
  - **Las evaluaciones:** tratan como independientes observaciones del mismo día (A1-Q-014, A1-Q-016, A3-I-004).

### 13. ¿Qué fuentes de información nos faltan?

Por orden de utilidad; todas públicas y de solo lectura:

1. **Historia propia de Hyperliquid** de 1 min y 15 min, archivada día a día.
2. **Funding liquidado por hora** (`fundingHistory`) como referencia contable.
3. **OI y liquidaciones de Hyperliquid propios**, por si se vuelve a estudiar esa idea.
4. **Calibración de la ejecución con datos de testnet** (llenados, cola y latencia).
5. **Fuentes de noticias N1/N2 que funcionen:** hoy el 73 % viene de una sola fuente N3 y 3 están rotas.

**On-chain y sentimiento:** el comité **no** los recomienda mientras no haya una hipótesis prerregistrada que los
necesite. Añadir fuentes sin hipótesis aumenta las pruebas múltiples.

### 14. ¿Los resultados del paper trading son fiables?

- **Contablemente, sí:** el ledger cuadra con el saldo.
- **En la protección (stops), sí:** el simulado es fiel o pesimista.
- **En los llenados en reposo y en los huecos largos:** algo optimista (02 §13).
- **Estadísticamente, no son concluyentes:**
  - 42 operaciones, +0,145 R, t 0,8;
  - los largos dan −0,654 R (n 16) y los cortos +0,678 R (n 26);
  - el resultado sigue la dirección del mercado.
- **No se pueden usar como prueba de ventaja.** Y ojo con la cifra que se lea: el panel da cuatro (A3-U-001); la
  correcta es +36,98 $ desde el 28/10.

### 15. ¿Qué funcionalidades deberíamos eliminar?

Detalle y forma de comprobar que no se rompe nada en el 09, sección 35:

- `laboratorio.con_aprendizaje` (rompe el laboratorio).
- Las etiquetas y los textos «el cerebro decide».
- «▲ COMPRA / ▼ VENTA» de la IA sin su acierto.
- `panel.tunel_sin_clave`, tras poner la contraseña.
- Los indicadores «falta» del cerebro.
- Las 3 fuentes de noticias rotas.

Para que **decida Roberto**: archivar la agresiva v5, el TMI y fuerza_4h (sin ventaja; la agresiva y el TMI, con
resultados negativos significativos).

### 16. ¿Qué funcionalidades deberíamos mejorar?

- Laboratorio: población de producción, salidas con 1 h, prueba de humo y reintento.
- Reintento de cierres.
- Parada experimental: proporcionada, visible y con salida.
- Persistencia tras un corte.
- Una sola cifra de resultado.
- Un Taller que vigile de verdad.
- Estadística por bloques de días.
- Marcador de la IA.
- Seguridad del panel.
- Una portada que conteste lo básico.

Son las Fases 0 a 5 del 09.

### 17. ¿Qué funcionalidades deberíamos añadir?

- Prueba de humo de punta a punta del laboratorio y de cada `main()`.
- «¿Por qué no opera?» en la portada.
- Comprobación «salidas pendientes».
- `poblacion_produccion` en el veredicto.
- Paridad automática entre el simulado y el laboratorio.
- La utilidad común `ic_por_bloques`.
- Archivo propio de velas de 1 y 15 min de Hyperliquid.
- Alertas al panel además de a Telegram.

### 18. ¿Qué diez acciones tendrían mayor impacto sobre la calidad global del bot?

1. **Reparar el laboratorio antes del 13/12 a las 08:53 UTC**, con prueba de humo y reintento (F0-01).
2. **Reintentar los cierres** y avisar de las salidas atascadas (F1-01).
3. **Hacer que el laboratorio valide la población que se opera** (F2-01) y simular las salidas con velas de 1 h
   (F2-02).
4. **Una sola estadística**, con IC por bloques de días y un solo DSR (F2-03).
5. **Parada experimental** proporcionada, visible y con salida desde el panel (F1-02).
6. **Un Taller que vigile todos los subsistemas** y diga «roto» cuando lo esté (F1-04).
7. **Cerrar el panel:**
   - primero, el freno separado;
   - después, la contraseña y Access;
   - además, validar el Host (F0-02, F0-03 y F0-04).
8. **Persistencia robusta tras un corte** (F1-03).
9. **Una sola cifra de resultado** y «¿por qué no opera?» en la portada (F1-05, F1-06 y F5-01).
10. **Decidir qué archivar** (agresiva v5, TMI, fuerza_4h, el cerebro) y concentrar el esfuerzo en **una** hipótesis
    prerregistrada (F2-04, F2-06, F3-01 y F6-02).

### 19. ¿Existe evidencia suficiente de ventaja estadística neta?

**No.** Ni en backtest independiente, ni en el laboratorio del proyecto, ni en vivo:

- **Ruptura_4h y fuerza_4h:** los intervalos incluyen el 0.
- **La agresiva y el TMI:** son negativos y significativos.
- **El vivo:** no es concluyente y lo explica la dirección del mercado.

### 20. ¿Está preparado para operar con dinero real?

**No.** Nota de preparación para real: **1 sobre 10** (08).

### 21. Si no está preparado, ¿qué requisitos concretos quedan pendientes?

Todos a la vez (09, F6-04):

1. **Ventaja demostrada.** Al menos una estrategia con el IC inferior > 0 que cumpla todo esto:
   - en la población que se opera;
   - fuera de muestra;
   - corregida por pruebas múltiples;
   - con costes al doble;
   - en el holdout;
   - prerregistrada;
   - confirmada en vivo con 30 días distintos o más.
2. **Defectos cerrados:**
   - los 2 P1;
   - los P2 de ejecución, persistencia y seguridad (Fases 0, 1 y 4);
   - lo que solo importa en real (F4-03: timeout del cliente firmante, paginar `userFunding`, Telegram con su
     comprobación de envío y su filtro de chat probados, y las dependencias en la huella).
3. **Laboratorio operativo** y con paridad automática.
4. **Campaña en testnet superada**, lanzada por Roberto con sus claves.
5. **Alertas que lleguen:** Telegram configurado por Roberto y comprobado.
6. **Revisión independiente** que no sea de este modelo (F6-01).
7. **`promocion.py` en «apta_revision»** y la **aprobación expresa de Roberto**.

### 22. ¿Qué harías de forma diferente si tuvieras que construir este bot desde cero?

1. **Empezar por una hipótesis, no por la infraestructura.** Una o dos ideas con una razón económica, prerregistradas,
   con una muestra fijada de antemano. Construir solo lo necesario para probarlas.
2. **El mismo código para el backtest y para el vivo**, al estilo de un motor de eventos como NautilusTrader: filtros,
   cartera y salidas idénticos. Así el «valida otra población» no puede existir.
3. **Archivar los datos propios desde el primer día:** velas de 1 min y 15 min, libro y funding liquidado de
   Hyperliquid. No depender de Binance ni de topes de la API.
4. **Una única fuente de verdad para las métricas:** un módulo de estadística, con IC por bloques de días y un DSR,
   que usen todos (laboratorio, liga, IA y panel).
5. **El cierre como una máquina de estados** con reintento, idempotencia y alerta. Reinicios probados con inyección de
   fallos desde el principio.
6. **Un panel que conteste primero las 10 preguntas** (saldo, posiciones, por qué opera o no, problemas) y que diga
   «no lo sé» antes que «todo en orden».
7. **Nada de IA en el bucle** hasta que una medición fuera de muestra la justifique. Mientras tanto, solo en sombra y
   etiquetada con su acierto.
8. **Menos subsistemas en paralelo.** Una cuenta, una estrategia y el carry solo cuando la otra funcione. Cada
   subsistema añadido necesita su vigilancia y su prueba de punta a punta.
9. **Riesgo pequeño y fijo** (≤ 1 %) hasta tener una ventaja demostrada. Nunca un 5 %.
10. **Una revisión independiente** (humana o de otro modelo) de cada cambio que toque la ejecución o la validación.

## 4. Documentos

| # | Documento | Contenido |
|---|---|---|
| 00 | `00_INVENTARIO.md` | Inventario objetivo compartido (fase 0) |
| 01 | `01_AUDITORIA_TRADING_CUANTITATIVO.md` | Auditor 1: estrategias, agresiva, TMI, ballenas, backtests y riesgo |
| 02 | `02_AUDITORIA_TECNICA_SEGURIDAD.md` | Auditor 2: ejecución, persistencia, seguridad, despliegue y pruebas |
| 03 | `03_AUDITORIA_IA_DATOS_PRODUCTO.md` | Auditor 3: IA, cerebro, datos, noticias, UX/UI y recorridos |
| 04 | `04_REVISION_CRUZADA_AUDITORES.md` | Revisión cruzada y consenso |
| 05 | `05_MATRIZ_COBERTURA.md` | Cobertura archivo por archivo |
| 06 | `06_REGISTRO_HALLAZGOS.md` | Los 115 hallazgos con su ficha completa |
| 07 | `07_EVIDENCIAS_Y_PRUEBAS.md` | 26 experimentos, scripts, resultados y nivel de evidencia |
| 08 | `08_EVALUACION_GLOBAL.md` | Scorecard de 21 dimensiones, buenas prácticas y lo no verificado |
| 09 | `09_PLAN_MAESTRO_SOLUCIONES.md` | Fases 0 a 6, y mantener, eliminar, mejorar, añadir y descartadas |
| 10 | `10_HANDOFF_DESARROLLO.md` | Traspaso para implementar |
| 11 | `11_RESUMEN_EJECUTIVO.md` | Este documento |

Los informes individuales (01-03) conservan sus conclusiones iniciales. Las correcciones posteriores están en el 04 y
en `auditorN/revision_cruzada_AN.*`.
