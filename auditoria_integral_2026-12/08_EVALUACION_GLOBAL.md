# 08 — Evaluación global

Commit auditado: `8c7a665` y foto en vivo del 09/12/2026, más los GET puntuales del 09 y el 10/12. Este documento
pone la nota del comité (sección 33 del encargo). Lo hace con los criterios de `CRITERIOS_PUNTUACION.md`, que el
coordinador escribió y registró en git (commit `5424e6e`) **antes de recibir ningún hallazgo**. No se han cambiado. Si
alguno encaja mal, se dice en la fila.

Reglas que se aplican sin excepciones:

- Un P1 abierto limita la nota del componente a 4.
- No hay P0 abiertos.
- «Abierto» quiere decir confirmado en la revisión cruzada y sin arreglar en `8c7a665`.
- Se valora lo que hay, no lo que promete la documentación.
- No se calcula una media global: promediar dimensiones de naturaleza tan distinta daría una cifra sin significado.

## 1. Scorecard

| # | Dimensión | Nota | Justificación (hallazgos y evidencias) |
|---|---|---|---|
| 1 | Arquitectura | **6** | **A favor:** buena separación por procesos y cuentas. La agresiva, el carry y el TMI no tocan la cuenta principal, y hay pruebas de aislamiento. El panel corre en un proceso aparte. La puerta a real es una barrera de código. **En contra:** el laboratorio y la producción son dos caminos que divergen (A1-Q-002, P2) y cada lector del ledger deduplica a su manera (A1-Q-021). Hay un único PC con Windows como punto único de fallo, y el VPS sigue pendiente. Los subsistemas crecen más deprisa que su vigilancia (A3-U-005). |
| 2 | Código | **4** | Hay dos P1 abiertos, así que el tope es 4: el laboratorio llama a una función retirada (A1-Q-001) y el reintento de cierre no existe (A2-E-001). En total, 115 hallazgos sobre 45 303 líneas: 2 P1, 21 P2 únicos y el resto P3. Ninguno es P0. La legibilidad y la documentación interna son buenas. Quedan restos de retiradas a medias (A3-U-002, A1-Q-012). |
| 3 | Estabilidad | **4** | **Tope por P1:** A2-E-001. **Persistencia con defectos reproducidos** (P2): A2-E-002, A2-E-003, A2-E-004 y A2-E-005. **Parada persistente por un corte de red** (A2-E-008, P2), que además no se ve (A2-E-014, A3-U-025). **A favor:** los cortes antes del envío y con la respuesta perdida se recuperan bien (R1-R3 y R11, E13). |
| 4 | Seguridad | **5** | **A favor:** la puerta a real aguanta. Hay 34 comprobaciones y 21 mutaciones, de las que se detectan 17 (E14). No hay ningún método de retirada ni de transferencia. No se filtra ningún secreto en las respuestas en vivo. **P2 relevantes:** el Host no se valida, lo que permite DNS rebinding (A2-S-001). El panel es público por el túnel y sin contraseña (A2-S-002). `restaurar` cambia claves ocultas (A2-S-003). El freno de contraseñas bloquea también el acceso local (A2-S-004). |
| 5 | Calidad de datos | **7** | Las velas en vivo coinciden 48 de 48 con Hyperliquid (E22). Hay pocos huecos de `ctx`, y ninguna línea corrupta (E21). Binance sirve como sustituto en el piloto, con un sesgo pesimista (E24). Solo hay P3: funding con la tasa predicha (A2-E-012), `no_coincide` que no se limpia (A3-I-012), calendario agotado (A3-I-015) y fuentes de noticias rotas (A3-I-010). No es evaluable antes del 15/10 por el tope de velas. |
| 6 | Calidad de las estrategias (diseño) | **5** | Las reglas están bien definidas y se aplican como se especifican: en la paridad, la réplica del TMI coincide 10 267 de 10 267. Pero hay P2 de diseño: fuerza_4h depende del régimen y de la fase (A1-Q-003, A1-Q-004). El laboratorio valida otras reglas de las que se operan (A1-Q-002). El filtro de stop de la agresiva contradice su techo (A1-G-110). Se puntúa el diseño, no el resultado. |
| 7 | Fundamento matemático | **6** | El R, el dimensionado, la liquidación y el funding están bien calculados (A1, A2 y A3; E2 y E8). **P2:** el supuesto intrabar «peor» con velas de 4 h (A1-Q-005) y la anualización del carry sobre días invertidos (A1-Q-010). **P3:** tres DSR distintos (A1-Q-011) e IC i.i.d. con observaciones agrupadas (A1-Q-014, A1-Q-016, A3-I-004). |
| 8 | Evidencia estadística | **1** | Según el criterio: ninguna estrategia operada tiene ventaja neta fuera de muestra, **y hay resultados negativos significativos en lo que se opera**. La agresiva v5 da −0,033 R (IC −0,054..−0,013, E4) y el TMI −0,13 R (t −5,1). En la cuenta principal, ruptura_4h da +0,017 R y fuerza_4h +0,34 R con n 37, los dos inconcluyentes. En vivo, +0,145 R (t 0,8), explicado por el lado corto. |
| 9 | Gestión del riesgo | **5** | **A favor:** límites de tamaño y de riesgo abierto correctos, y el riesgo desconocido no cuenta como 0 (A1). **En contra:** el simulado «confirmatorio» no aplica la pérdida diaria ni el tope de 46 $ del real (A1-Q-009). El desplome conjunto solo cubre llenados dentro del 10 % de tolerancia: con stops del 1,5 %, un salto del 20 % costaría ~35 % (E8). La agresiva opera con un 5 % de riesgo y R ≤ 0: ruina del 98,7 % a un año (E7). Es simulado y está documentado, pero es un diseño de riesgo inviable. |
| 10 | Calidad de ejecución | **4** | El código real no se puede probar sin testnet, así que el máximo sería 6. Hay además un P1 abierto (A2-E-001), así que el tope es 4. Los stops verificados y la conciliación funcionan en los escenarios R1-R3. Falla la adopción de órdenes propias tras un reinicio (A2-E-002). En real habría que paginar `userFunding` (A2-E-011) y poner un timeout al cliente firmante (A2-E-009). |
| 11 | Realismo del paper trading | **6** | Tabla PAPER-LIVE de 02 §13: la protección es fiel o pesimista. Hay sesgos optimistas en los llenados en reposo, que siempre son enteros, en los huecos de más de 83 h (A2-E-010) y en la liquidación al precio exacto. La paridad entre el simulado y el laboratorio es de +0,008 R (E9). No llega a 7 porque no hay ninguna comparación con llenados reales: la evidencia es parcial. |
| 12 | Calidad del backtesting | **3** | **Tope por P1:** el laboratorio está caído desde el 30/11 (A1-Q-001). **A favor del diseño:** prueba de look-ahead, holdout sellado, t por días, Bonferroni por familias, DSR, PBO, preregistro y meseta. **En contra:** valida otra población (A1-Q-002), usa el supuesto intrabar «peor» (A1-Q-005), tiene un manifiesto con avisos falsos (A1-Q-017) y la agresiva elige sus reglas mirando todo el periodo (A1-G-109). Se pone 3 y no 4 porque hoy no produce veredictos. |
| 13 | Inteligencia artificial | **3** | **A favor:** el aislamiento es correcto; ninguna IA decide operaciones (A3, E). **En contra:** el valor medido es inferior a la línea base ingenua, con estas cifras: posturas al 45,7 % frente al 51,4 %, y al 40,9 % frente al 59,1 %; inteligencia al 39 % frente al 70,1 %. Aun así, el panel las declara «concluyentes» y pinta «▲ COMPRA» (A3-I-004, A3-U-013). La salida solo se valida en la forma (A3-I-016). El cerebro no tiene valor demostrado (A3-I-002). |
| 14 | Seguimiento de ballenas | **no evaluable** | No hay backtest independiente, la latencia no está medida y en vivo solo hay 2 operaciones. Además, la selección del laboratorio tiene sesgo de supervivencia y de selección por resultado (A1-Q-015, análisis estático). Puntuarlo sería inventar. |
| 15 | Análisis de noticias | **4** | **A favor:** lista blanca, niveles de fuente (N1-N3), agrupación en acontecimientos y aislamiento. **En contra:** 3 fuentes rotas y el 73 % de lo recibido viene de una sola fuente N3 (A3-I-010). El valor medido está por debajo de la línea base (A3-I-004). Las puntuaciones no están calibradas (A3-I-005). Hay duplicados mal detectados (A3-I-008) y falsos positivos de monedas (A3-I-009). |
| 16 | Cuenta principal | **4** | Resultado: +0,145 R (t 0,8, n 42) desde la puesta a cero, inconcluyente. Lleva 7 días sin entradas y el panel no lo explica (A3-U-003). Opera dos estrategias sin ventaja demostrada (A1-Q-006). Su validación semanal está rota (A1-Q-001) y su cifra de resultado sale de cuatro formas (A3-U-001). |
| 17 | Cuenta agresiva | **3** | Como experimento, responde a su pregunta: con números, el estilo no es viable. **Implementación:** la liquidación y el rescate son como en Hyperliquid, con funding real y libro real. **Diseño:** −0,033 R significativo (A1-G-105), una quiebra casi segura con un riesgo del 5 % (A1-G-113), controles que no miden la señal (A1-G-107), un universo distinto del que se backtestea (A1-G-106) y reglas elegidas mirando todo el periodo (A1-G-109). El TMI dentro de ella: −0,49 R ejecutable. |
| 18 | Observabilidad | **3** | El estado que se muestra no siempre es el real. Dice «✓ Todo en orden» con el laboratorio caído y 7 días sin entradas (A3-U-003, A3-U-005). Una parada activa sale como «operando» (A2-E-014). Una operación atascada no avisa (A3-U-023). Las alertas solo van a Telegram, que no está configurado (A2-S-007). Un envío rechazado por Telegram se da por bueno (A2-S-006). **A favor:** las métricas de ciclo, el ledger y los incidentes existen y se registran. |
| 19 | UX/UI | **4** | De las 10 preguntas del apartado 25, el panel contesta 4 bien, 3 en parte y 3 no (A3, §7). Hay cuatro cifras de resultado (A3-U-001), un gráfico con una caída falsa (A3-U-019) y una portada que no enseña lo básico (A3-U-009). **A favor:** técnicamente es sólido: 0 errores de consola en 244 pantallas y CSP estricta. La accesibilidad tiene defectos P3 (A3-U-011, A3-U-012). |
| 20 | Calidad de pruebas | **6** | **A favor:** 1 511 pruebas OK, herméticas, con un 77 % de cobertura; de 21 mutaciones se detectan 17 (E14, E16). **En contra:** ninguna prueba ejecuta el laboratorio de punta a punta, y por eso nadie vio A1-Q-001. Hay huecos: `informe.py` al 0 % y `comprobar.py` al 16 % (A2-S-016). El filtro de chat de Telegram no tiene prueba (A2-S-024). |
| 21 | Preparación para operar con dinero real | **1** | Según el criterio: ninguna estrategia tiene ventaja demostrada. Además, no hay ejecución en testnet, hay P1 abiertos y la seguridad del panel tiene defectos P2. La ingeniería de la barrera a real es buena, pero eso no cambia la nota. |

## 2. Lectura de conjunto

- **Lo que está bien hecho:**
  - la barrera a real;
  - el aislamiento entre cuentas y entre la IA y las decisiones;
  - la contabilidad base (ledger y R);
  - la calidad de los datos de mercado;
  - el método de validación sobre el papel;
  - una batería de pruebas grande y hermética;
  - la honestidad de la documentación del proyecto («pierde menos, NO gana»).
- **Lo que falla:**
  - la ventaja: no hay ninguna demostrada;
  - el laboratorio, que hoy está caído y valida otra población;
  - la robustez ante cortes en la ejecución;
  - la verdad del panel: dice «todo en orden» cuando no lo está, da cuatro cifras de resultado y enseña posturas de
    la IA peores que la línea base como si fueran concluyentes.

## 3. Comparación con buenas prácticas de referencia

Fuentes consultadas de verdad, con las URL en `auditor2/resultados/A2_fuentes_consultadas.json` y
`auditor3/resultados/A3_fuentes_consultadas.json`. No se citan fuentes que no se pudieran abrir.

| Práctica | Referencia (quién la consultó) | Bot Ballenas |
|---|---|---|
| Simulación intrabar: el orden dentro de la barra es una convención, no una reconstrucción | Freqtrade, «Backtesting assumptions»; NautilusTrader, «Bar execution» y «Fill models» (A1, 01 §11) | Usa la misma convención («peor»), con deslizamiento, así que es más prudente. Con velas de 4 h penaliza las salidas (A1-Q-005). Los llenados en reposo del simulado son más prudentes que el «llena al tocar» por defecto de NautilusTrader. |
| Una salida que no se llena no se abandona | Freqtrade (`unfilledtimeout.exit_timeout_count`, `emergency_exit`); NautilusTrader (comando con resultado desconocido «en vuelo», conciliación) (A2, 02 §12) | No hay reintento del cierre (A2-E-001). |
| Adoptar al arrancar las órdenes que el exchange reporta | NautilusTrader (reconciliación: órdenes externas); Hyperliquid (`orderStatus` por cloid) (A2, 02 §16) | Una orden propia se toma por ajena tras un corte (A2-E-002). |
| Validar Host / Origin, autenticar y frenar por cliente | OWASP: hoja de CSRF, hoja de autenticación, cabeceras HTTP, HSTS y WSTG Host Header Injection (A2, 02 §17) | Falta validar el Host (A2-S-001). El panel es público y sin clave (A2-S-002). El freno se aplica por IP tras el túnel (A2-S-004). |
| Validar con código determinista la salida de un LLM y rotular su fiabilidad | OWASP LLM01:2025 y LLM09:2025 (A3, 03 §10) | El aislamiento estructural está bien. Falta validar el contenido (A3-I-016) y rotular la fiabilidad: se enseña «▲ COMPRA» con un acierto inferior a la línea base (A3-U-013). |
| Corregir por pruebas múltiples (DSR, PBO, listón de t ≈ 3) | Bailey y López de Prado; Harvey, Liu y Zhu (citadas por A1 en 01 §11) | Están implementados, pero con tres N distintos (A1-Q-011). La liga usa IC i.i.d. (A1-Q-014). |
| Evaluar con muestras independientes (validación por bloques) | Kapoor y Narayanan, arXiv 2207.07048 (A3) | El marcador de la IA y la liga tratan como independientes observaciones del mismo día (A3-I-004, A1-Q-014). |

No hay comparación con Hummingbot: `docs.hummingbot.org` redirige a un dominio que la red de la sesión bloquea (02 §20).

## 4. Respuesta resumida a «¿funciona?»

- **Sí funciona, en el sentido mecánico:**
  - opera en simulado;
  - protege con stops;
  - registra en el ledger;
  - el panel enseña datos reales;
  - la puerta a real está cerrada.
- **No funciona** en lo que daría sentido a operar:
  - no hay ventaja demostrada;
  - la máquina que debería medirla (el laboratorio) está parada desde el 30/11;
  - el panel no avisa ni de eso ni de que lleva 7 días sin operar.

Las 22 preguntas se contestan en `11_RESUMEN_EJECUTIVO.md`.

## 5. Registro de lo NO verificado y limitaciones de acceso

### 5.1 Limitaciones de acceso

| Qué | Por qué | Efecto en la auditoría |
|---|---|---|
| El PC de Roberto (Windows) | La sesión corre en la nube y no había ninguna máquina conectada | No se vio `bot.log`, `.env` (y no debía verse), `liga_estado.json`, `agresiva_config.json` ni el `estado.json` vivo. Los datos del repositorio son una foto del 29/11 (el ledger llega al 26/11). |
| Datos en vivo | Solo GET al panel público, los días 09 y 10/12 | Cifras posteriores al 29/11 tomadas del panel, no de los archivos fuente. |
| Binance | «restricted location» desde este entorno | Solo los datos de las cachés del repositorio. |
| Hyperliquid | Solo `POST /info` público; el tope de 5 000 velas por petición | No se pudo comprobar la equivalencia entre Binance y Hyperliquid antes del 15/10/2026, ni simular parones de más de 83 h con datos reales. |
| Documentación externa | Bloqueadas por la red: hummingbot.org (destino de la redirección), wstg.owasp.org, top10.owasp.org, grafana.com, playwright.dev, docs.python.org y OSV. SSRN responde 403 a clientes automáticos | No se citan. pip-audit se hizo contra PyPI, sin OSV. |
| Testnet | No hay credenciales de testnet, y no debía haberlas | Ninguna prueba de ejecución real. |
| TradingView | No hay export de datos | La paridad del TMI con TradingView no es evaluable. |

### 5.2 Afirmaciones sin verificar (no se presentan como hechos)

- **A2-E-013:** que las entradas ALO que se llenan sean peores (selección adversa). Es una hipótesis de A1, sin medir.
- **A2-E-011:** el tope de `userFunding` en real. No es verificable sin una dirección de usuario.
- **A2-E-005 y A2-E-003 en el PC:** el `WinError 5` de la rotación del ledger y si el `estado.json` vivo está dañado.
  Se reprodujeron en Linux con la lógica del bot; en Windows, no.
- **Cuántos laboratorios fallaron de verdad** y si alguna vez saltó una parada por ejecución degradada: no hay logs del
  PC posteriores al 02/12.
- **A3-U-023 y A3-U-025:** análisis estático de las vistas, sin ver el panel renderizado en ese estado.
- **Ventaja de las ballenas y su latencia:** no hay backtest propio.
- **A1-G-112** (la vela de disparo menos adversa entre Hyperliquid y Binance): la diferencia de base por moneda solo
  se midió en el periodo comparable (A3).
- **Las 30 mutaciones de `tests/mutaciones.py`:** no se relanzaron. Se lanzaron 21 propias (2B).
- **Accesibilidad:** solo la revisó A3. A2 comprobó que el código citado existe.
- **Las cifras en vivo de A1 y A3** (`/api/operaciones`, `/api/inteligencia`, `/api/noticias` y `/api/carry` del
  09-10/12): A2 no las volvió a pedir. Las da por buenas porque el código que las produce coincide.

### 5.3 Límite de independencia

Los tres auditores, sus seis instancias y el coordinador son **el mismo modelo**. Ese modelo escribió una parte del
código auditado:

- el TMI;
- la inteligencia de mercado;
- la IA de noticias;
- varios arreglos de P08-P13.

Para limitar el efecto:

- trabajaron en contextos separados;
- sin leerse en la fase 1;
- con reglas y criterios de nota escritos antes de empezar;
- con más escepticismo en ese código.

Aun así, no equivale a tres expertos humanos independientes. **Recomendación:** que una persona, u otro modelo,
revise los dos P1 y la conclusión «sin ventaja» antes de cualquier decisión irreversible.
