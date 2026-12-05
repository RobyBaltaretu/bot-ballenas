# Centro de inteligencia de mercado: informe de entrega (05/12/2026)

Pedido por Roberto: convertir la sección Noticias en un sistema de inteligencia de mercado (detección, contraste,
puntuación, análisis de impacto con IA, alertas y evaluación retrospectiva).

**Modo:** observación (shadow). Ninguna noticia, puntuación ni respuesta de la IA abre, cierra, cambia o bloquea una
operación. Ningún módulo de decisión lo lee, y hay una prueba que lo comprueba.

---

## 1. Diagnóstico (lo que había antes)

- `noticias.py` leía 9 RSS de medios (4 en español, 5 en inglés) cada 15 min.
- Cada titular se trataba por separado. Diez medios contando el mismo hackeo eran diez noticias.
- Faltaba todo esto:
  - fuentes oficiales;
  - niveles de fiabilidad;
  - agrupación por acontecimiento;
  - estados o historial;
  - datos de mercado propios del bot;
  - calendario;
  - alertas;
  - una evaluación más allá del marcador de «compra / venta» por noticia.
- `noticias_ia.py` daba una opinión por noticia (análisis v2). Seguía igual para cualquier titular, importante o no.
- Seguridad de la descarga:
  - **ya había:** lista blanca de URL, límite de tamaño y rechazo de DOCTYPE/ENTITY;
  - **faltaba:** que las redirecciones no salieran de la lista blanca (riesgo de SSRF) y marcar el texto que intenta
    dar órdenes a una IA (inyección de prompt).

## 2. Arquitectura

```
RSS oficiales + medios ─┐
(noticias.py, cadencia  │     datos_mercado/ctx_*.jsonl (precio, OI, funding por minuto) ─┐
 por fuente, N1/N2/N3)  │     datos_mercado/flujo_*.jsonl (operaciones grandes)           │
                        ▼                                                                 ▼
          inteligencia.procesar()  (sin IA, determinista, ~0,3 s)  ◄── DefiLlama stablecoins (cada 15 min)
           1 clasificar (7 categorías + mercado, tipo de hecho, rumor, desmentido, ruido, inyección)
           2 agrupar en acontecimientos (tokens + sinónimos, entidad, cifra en $ entre idiomas)
           3 anomalías del bot (movimiento, interés abierto, funding, flujo de ballenas) -> acontecimientos «dato medido»
           4 relacionar noticias con anomalías y citas del calendario (FOMC, IPC)
           5 verificación por fuentes (nivel, independientes, oficial, rumor, desmentido)
           6 siete puntuaciones 0-100 con criterios escritos (CRITERIOS)
           7 estado (detectado → … → resuelto → archivado) con historial que no se pisa
           8 ¿pedir análisis profundo? (umbral 60 o cambio material; tope diario y por acontecimiento)
           9 alertas (una por acontecimiento, enfriamiento, tope por hora, resumen)
          10 contexto de riesgo EN SOMBRA (propuestas marcadas «no aplicada», choques con posiciones)
          11 predicciones congeladas al analizar
                        │
                        ▼
          noticias_ia.analizar()  -> lectura rápida (solo noticias con relevancia ≥ 30)
          noticias_ia.informar()  -> análisis profundo por acontecimiento (14 apartados, fuentes citadas F1..Fn)
                        │
                        ▼
          inteligencia.evaluar()  cada 30 min -> evaluacion.json (solo precios POSTERIORES al análisis)
                        │
                        ▼
          panel: GET /api/inteligencia -> vista Noticias (Resumen · Acontecimientos · Titulares · Calendario ·
                                                          Alertas · Evaluación · Fuentes)
```

- **Dónde corre:** todo va dentro del proceso del panel (`panel.pasada_noticias`, llamado por `panel.bucle_noticias`
  cada ≥ 5 min). No corre nada en el proceso del bot.
- **Dónde escribe:** solo en `registro/noticias/`.
- **Clasificación de archivos:**
  - `inteligencia.py` está en `promocion.ARCHIVOS_SIN_EFECTO`;
  - el bloque `noticias` de la configuración ya estaba en `CONFIG_SIN_EFECTO`.

## 3. Fuentes

### Seleccionadas

| Nivel | Fuente | Tipo | Cada | Por qué |
|---|---|---|---|---|
| N1 | Reserva Federal: comunicados (`federalreserve.gov/feeds/press_all.xml`) | oficial | 5 min | Decisiones de tipos, actas, avisos regulatorios: fuente primaria macro |
| N1 | Reserva Federal: discursos (`speeches.xml`) | oficial | 30 min | Tono de los miembros del FOMC |
| N1 | BCE: notas de prensa (`ecb.europa.eu/rss/press.xml`) | oficial | 10 min | Política monetaria del euro |
| N1 | BLS: últimos datos (`bls.gov/feed/bls_latest.rss`) | oficial | 5 min | IPC y empleo de EE. UU. (fuente primaria) |
| N1 | CISA: avisos de ciberseguridad | oficial | 60 min | Vulnerabilidades explotables (riesgo tecnológico) |
| N1 | NIST: noticias | oficial | 120 min | Criptografía poscuántica y estándares |
| N1 | Bitcoin Core: versiones (GitHub Atom) | técnica | 180 min | Versiones y correcciones de seguridad del nodo |
| N1 | go-ethereum: versiones (GitHub Atom) | técnica | 180 min | Cliente principal de Ethereum |
| N1 | Ethereum Foundation: blog | técnica | 120 min | Bifurcaciones, avisos de seguridad |
| N1 | Google Security Blog | técnica | 240 min | Avances cuánticos y criptográficos de Google |
| N2 | Bitcoin Optech | técnica | 360 min | Boletín técnico de Bitcoin (soft forks, propuestas poscuánticas) |
| N2 | CoinDesk, Cointelegraph, The Block | medio | 10 min | Velocidad y cobertura cripto |
| N2 | Decrypt, Cointelegraph en español, CriptoNoticias | medio | 15 min | Cobertura cripto (también en español) |
| N3 | BeInCrypto en español, DiarioBitcoin, Bitcoin Magazine | medio | 15 min | Detección temprana; nunca confirman un rumor por sí solos |
| N1 | Datos medidos por el bot (precio, interés abierto, funding, operaciones grandes) | dato | 5 min | Ya los graba el bot: detectan movimientos sin noticia |
| N2 | DefiLlama, precio de las stablecoins (`stablecoins.llama.fi/stablecoins?includePrices=true`) | dato | 15 min | API pública sin clave: detecta pérdidas de paridad (USDC 2023, UST 2022) |
| N1 | Calendario FOMC e IPC (`calendario_macro.json`, ya existía) | calendario | — | Catalizadores y «estaba previsto» |

- Las fuentes oficiales y técnicas solo cogen publicaciones recientes (`max_dias`): 7 días en Fed, BCE y BLS; 14 en
  CISA, NIST y los blogs; 30 en las versiones de GitHub. Así el archivo histórico de un RSS no se toma como noticia
  nueva.
- **Ojo, sin comprobar:** desde la nube no hay red hacia esos sitios. Las URL se comprobaron con búsquedas web, no
  descargándolas. La pestaña Fuentes dice en el PC cuál falla. Si una falla, las demás siguen, y se puede apagar con
  `noticias.fuentes_apagadas`.

### Descartadas y por qué

| Fuente | Motivo |
|---|---|
| SEC (EDGAR, notas de prensa) | Su política de acceso automatizado exige un User-Agent con datos de contacto. No se envían datos personales de Roberto a terceros sin su permiso. Se puede añadir si él lo autoriza. |
| CFTC, ESMA, NSA, BEA, Banco de Japón | No se pudo confirmar desde aquí un RSS público estable con su URL actual. No se inventan URL. |
| FRED (St. Louis Fed) | Necesita clave de API. |
| Reuters, Bloomberg, Financial Times, WSJ | De pago o con muro: no se eluden. |
| Farside (flujos de ETF) | Solo web, sin API. Extraerla raspando la página choca con sus condiciones. |
| CoinGlass, CryptoQuant, Glassnode, Nansen, Arkham, Dune, Whale Alert | Necesitan clave o un plan de pago para lo útil. Las liquidaciones y el interés abierto ya los mide el bot en Hyperliquid. |
| CoinGecko, CoinMarketCap | Necesitan clave para un uso continuo y no aportan sobre lo que ya hay. |
| X/Twitter, Telegram, Reddit | API de pago o sin acceso fiable; además son la principal vía de rumores e inyección. |
| Búsqueda web adicional («motor de descubrimiento» por buscador) | Necesitaría una API de búsqueda de pago. No está implementada. El descubrimiento se hace con fuentes no cripto (Fed, BCE, BLS, CISA, NIST, Google, clientes), con anomalías del mercado sin noticia y con el seguimiento de cada acontecimiento. |
| Consenso de previsiones macro | No hay una fuente gratuita fiable. Por eso no se mide la sorpresa frente a lo esperado, y la IA tiene prohibido inventarla. |

## 4. Funcionalidades

- **Clasificación** en Macro, Tecnológico/criptográfico, Institucional, Regulación/geopolítica, On-chain/ballenas,
  Derivados, Sistémico y Mercado general. Usa reglas con peso, y lo que sale en el titular pesa 1,3 veces más.
  Reconoce entidades (Fed, BCE, SEC, BlackRock, Strategy, Binance, FTX, Terra, Tether, Circle…).
- **Tipo de hecho:**
  - en tecnología: amenaza teórica → demostración experimental → vulnerabilidad explotable → ataque confirmado. Un
    aviso cuántico se queda en amenaza o demostración; «ataque confirmado» exige un robo;
  - en flujos: intención → autorización → operación confirmada → movimiento on-chain sin identificar;
  - en sistémico: suspensión confirmada.
- **Transferencia a un exchange:** se marca y se dice expresamente que no implica una venta (en la regla, la ficha y
  el prompt).
- **Rumores, desmentidos, ruido e inyección:**
  - un rumor de N3 solo se queda «en verificación»;
  - un desmentido creíble pasa el acontecimiento a «desmentido» y le baja la credibilidad;
  - las predicciones de precio y lo patrocinado se tratan como ruido;
  - el texto que intenta dar órdenes a una IA se marca como sospechoso y no va a la IA rápida.
- **Acontecimientos:** varias fuentes del mismo hecho forman un solo acontecimiento con todas sus fuentes. Se agrupan
  por:
  - tokens con sinónimos;
  - entidad y categoría;
  - la misma cifra en dólares entre idiomas.
  
  Su historial es una lista que solo crece.
- **Estados:** detectado, en verificación, confirmado, en seguimiento, actualizado, desmentido, resuelto (72 h sin
  novedades) y archivado (14 días, pasa a `acontecimientos_archivo.jsonl`). Cada cambio queda en `cambios.jsonl`.
- **Datos del propio bot:**
  - movimientos de precio extraordinarios (z ≥ 4 y ≥ 1,5 % en BTC/ETH o ≥ 3 % en el resto);
  - interés abierto ±8 %, con lectura de «liquidación de largos/cortos»;
  - funding ≥ 0,05 %/h;
  - flujo neto de operaciones grandes ≥ 5 veces lo habitual.
  
  Un dato solo no pasa de impacto 65 (75 si es un movimiento de precio).
- **Stablecoins:** desvío ≥ 0,5 % en las de más de 500 M$ → acontecimiento sistémico.
- **Calendario:** las próximas citas, y una noticia de una cita programada cuenta como «estaba prevista» (menos
  novedad).
- **Puntuaciones** (0-100): relevancia, impacto, credibilidad, novedad, urgencia, confianza y riesgo sistémico. El
  criterio de cada una está escrito en `inteligencia.CRITERIOS` y se ve con ⓘ en el panel. Niveles: 0-19 irrelevante,
  20-39 bajo, 40-59 moderado, 60-79 alto, 80-100 crítico.
- **Análisis profundo** (`noticias_ia.informar`, una llamada con las cinco perspectivas). Tiene 14 apartados:
  1. titular y resumen;
  2. qué ocurrió;
  3. por qué importa;
  4. hechos confirmados (cada uno con sus fuentes F1..Fn; sin fuente válida se descarta);
  5. lo no confirmado;
  6. activos y dirección probable;
  7. horizontes;
  8. contexto cuantitativo (más la reacción medida);
  9. si estaba descontado;
  10. escenarios alcista, base y bajista (condiciones e invalidación);
  11. cinco perspectivas;
  12. lo que va en contra;
  13. qué vigilar;
  14. conclusión.

  Reglas del análisis:
  - **Probabilidades:** no se piden porcentajes.
  - **Enlaces:** los pone el código, nunca la IA.
  - **Validación:** cada campo se valida por separado.
  - **Versiones:** cada una se añade y ninguna se sobrescribe.
  - **Re-análisis:** solo con un cambio material:
    - llega una fuente oficial;
    - hay un desmentido o una confirmación;
    - aparecen muchas fuentes nuevas;
    - el precio se mueve un 5 % o un 10 %;
    - aparece una anomalía relacionada.
  - **Límites:** 2 h como mínimo entre análisis, 2 versiones al día por acontecimiento y 40 análisis al día en total.
- **Alertas:**
  - una por acontecimiento (no una por medio);
  - vuelve a avisar solo si cambia algo material;
  - enfriamiento de 6 h;
  - tope de 6 por hora, y lo que sobra va en un resumen.
  
  Por defecto solo salen en el panel. Telegram es opcional y viene apagado.
- **Contexto de riesgo en sombra:**
  - un «riesgo informativo» de 0 a 100;
  - las monedas con más carga;
  - propuestas marcadas «PROPUESTA, no aplicada»;
  - choques entre la dirección de un acontecimiento y una posición abierta (solo aviso; quedan en `conflictos.jsonl`).
- **Evaluación retrospectiva:**
  - **Momento del análisis:** cada análisis congela lo que dijo y el precio conocido en ese momento
    (`predicciones.jsonl`).
  - **Horizontes:** 5 min, 15 min, 1 h, 4 h, 24 h, 72 h, 7 días y 30 días, más el horizonte que dijo el propio
    análisis.
  - **Qué mide:**
    - acierto de la dirección frente a «siempre alcista»;
    - movimiento a favor, también ajustado por lo que hizo BTC;
    - resultados por categoría, fuente y activo;
    - calibración por confianza y por nivel de impacto;
    - falsos positivos (impacto alto sin movimiento) y falsos negativos (movimiento sin aviso);
    - latencia;
    - coste por acontecimiento.
  - **Brier:** no aplica, porque no hay probabilidades.
  - **Muestra:** con menos de 30 casos, todo es «no concluyente».
  - **Datos:** 5 y 15 minutos solo con los datos por minuto grabados; el resto, con velas de 1 h.
- **Panel:** la vista Noticias pasa a llamarse «Noticias e inteligencia». Tiene estas pestañas:
  - **Resumen**: indicadores, choques, lo más importante, propuestas, monedas y catalizadores;
  - **Acontecimientos**: 9 secciones y 10 filtros (activo, impacto, dirección, categoría, estado, fuente, nivel,
    confianza, horizonte y fecha). Cada tarjeta se despliega con las puntuaciones, el análisis completo, las versiones,
    lo relacionado, las fuentes con enlace y el historial;
  - **Titulares** (lo de antes);
  - **Calendario**;
  - **Alertas**;
  - **Evaluación**, que incluye el marcador anterior;
  - **Fuentes**, con nivel, tipo, cadencia, estado y cómo se puntúa.
  
  Se comprobó en Chromium a 1280 px y a 390 px: sin errores de JavaScript ni scroll horizontal.

## 5. Archivos

| Archivo | Cambio |
|---|---|
| `inteligencia.py` (nuevo, «sin efecto») | Motor de acontecimientos, anomalías, stablecoins, puntuaciones, estados, alertas, contexto en sombra, predicciones y evaluación |
| `noticias.py` | Fuentes con nivel, tipo y cadencia; 11 fuentes oficiales y técnicas nuevas; `max_dias`; redirecciones solo dentro de la lista blanca; marca de inyección (`sospechosa`) |
| `noticias_ia.py` | Análisis profundo (`INSTRUCCIONES_INFORME`, `validar_informe`, `informar`) con su propio tope; la IA rápida solo para lo relevante; historial de consumo de 60 días |
| `configuracion.py` | `noticias.intervalo_min` 5; `noticias.ia.informes_*`; bloque `noticias.inteligencia` con validación |
| `panel.py` | `pasada_noticias`, `datos_inteligencia`, ruta `GET /api/inteligencia` |
| `promocion.py` | `inteligencia.py` en `ARCHIVOS_SIN_EFECTO` |
| `panel_web/assets/js/vistas/inteligencia.js` (nuevo), `noticias.js`, `app.css`, `index.html` | Vista nueva |
| `tests/test_inteligencia.py` (nuevo, 51 pruebas), `tests/test_noticias.py` | Pruebas |
| `ESTADO_ACTUAL.md`, `CLAUDE.md` | Documentación |

**Datos nuevos** (todos en `registro/noticias/`; entran en la copia de seguridad por `registro/**`):
- `acontecimientos.json` (estado vivo, máximo 400 activos) y `acontecimientos_archivo.jsonl`;
- `cambios.jsonl`, `alertas.jsonl`, `predicciones.jsonl`, `conflictos.jsonl`;
- `contexto_riesgo.json`, `evaluacion.json`, `informes.jsonl`.

No se borra nada. Los archivos `.jsonl` solo crecen; con el ritmo esperado son unos pocos MB al mes.

## 6. Migraciones y configuración

- **No hace falta migrar nada:** si los archivos nuevos no existen, se crean, y el bloque de configuración nuevo se
  rellena con `configuracion.DEFECTOS`.
- **Configuración (`config.json → noticias`), todo opcional:**

```json
"noticias": {
  "intervalo_min": 5,
  "ia": {"informes_activos": true, "max_informes_dia": 40, "informes_por_pasada": 1},
  "inteligencia": {
    "activa": true, "umbral_ia": 30, "umbral_informe": 60, "versiones_dia": 2, "evaluar_cada_min": 30,
    "anomalias": {"activas": true, "z_min": 4.0, "oi_cambio_min_pct": 8.0, "funding_min_pct_h": 0.05},
    "stablecoins": {"activa": true, "cada_min": 15, "desvio_aviso_pct": 0.5, "circulante_min_musd": 500},
    "alertas": {"activas": true, "impacto_min": 80, "sistemico_min": 70, "credibilidad_min": 50,
                "enfriamiento_h": 6, "max_por_hora": 6, "telegram": false}
  }
}
```

- **Para apagarlo:** `noticias.inteligencia.activa: false`; los titulares siguen como antes. Para dejar solo los
  análisis profundos sin IA: `noticias.ia.informes_activos: false`.

## 7. Costes (estimación; sin medir contra Groq)

- **IA rápida:** grupos de 8 noticias, unos 2 500 tokens por consulta (estimado).
- **Análisis profundo:** unos 2 400 tokens de entrada y como mucho 2 600 de salida (unos 4 500-5 000 por análisis).
- Los dos comparten los topes diarios por modelo (`max_unidades_dia` 180 000 por modelo, con
  `openai/gpt-oss-20b` de reserva).

| Escenario | Noticias relevantes/día | Análisis profundos/día | Tokens/día | Tokens/mes |
|---|---|---|---|---|
| Bajo | ~150 | ~5 | ~71 000 | ~2,1 M |
| Medio | ~300 | ~20 | ~190 000 | ~5,7 M |
| Alto | ~500 | 40 (tope) | ~337 000 | ~10 M |

- **Plan gratuito de Groq:** 0 $. Los límites se tomaron de fuentes de terceros y no se comprobaron en la consola
  (gpt-oss-120b: unos 200 000 tokens/día). En el escenario alto se pasa del cupo de un modelo y entra el de reserva.
  Si se agotan los dos, ese día no hay más IA, pero la clasificación, la agrupación, las puntuaciones y las alertas
  siguen (no usan IA).
- **Si algún día fuera de pago:** los precios publicados de gpt-oss-120b en Groq varían según la fuente (unos
  0,15 $/0,60 $ o 0,33 $/0,71 $ por millón de tokens de entrada/salida; sin verificar). Con 60 % de entrada, eso son
  unos 0,7-1 $/mes en el escenario bajo, unos 2-3 $ en el medio y unos 3-5 $ en el alto.
- **Dónde se mide el gasto real:** pestaña Evaluación → «Coste en 30 días» y `ia_estado.json → consumo_dias`.
- **Sin coste:** DefiLlama y los RSS son gratuitos y sin clave.

## 8. Resultados de las pruebas

- **Batería completa:** 1448 pruebas, todas en verde (`python -m unittest discover -s tests -t .`, sin red).
- **`tests/test_inteligencia.py`** (51 pruebas). Todos los casos son **sintéticos**: titulares escritos al estilo de
  los reales para probar las reglas, no copias ni resultados de mercado. Cubre:
  - **Clasificación:**
    - las 7 categorías;
    - una noticia relevante sin palabras cripto (NIST/NSA);
    - la cuántica nunca es «ataque confirmado»;
    - las escaleras de tipos de hecho;
    - una transferencia a un exchange no es una venta;
    - rumores, desmentidos y ruido;
    - cifras.
  - **Casos obligatorios:**
    - FTX (suspensión: sistémico ≥ 80 y una sola alerta);
    - Terra/UST (pérdida de paridad, dos medios en un acontecimiento confirmado);
    - USDC (depeg desde DefiLlama, sistémico ≥ 90 y alerta);
    - aprobación de un ETF;
    - sorpresa de la Fed o IPC con cita del calendario («programado», menos novedad);
    - venta del Gobierno alemán (transferencia, no venta);
    - hackeo de un exchange (4 medios en 2 idiomas, un solo acontecimiento);
    - liquidaciones masivas (anomalía de interés abierto y precio, lectura «liquidación de largos»);
    - aviso cuántico;
    - vulnerabilidad de un protocolo (CVE);
    - rumor después desmentido;
    - noticia alcista con reacción bajista;
    - noticia descontada o programada;
    - duplicados;
    - fuentes oficiales contradictorias (gana la duda: «desmentido»);
    - inyección de prompt (marcada, credibilidad ≤ 40, no da órdenes).
  - **Sin mirar al futuro:** contexto y precios para la IA (todos ≤ el momento del análisis), predicción congelada, y
    evaluación solo con precios posteriores.
  - **Estados en el tiempo:** resuelto a 72 h y archivado a 14 días.
  - **Alertas:** deduplicación, enfriamiento, cambio material, credibilidad mínima, tope con resumen y Telegram apagado.
  - **Anomalías** con archivos de datos falsos.
  - **IA (Groq falso):**
    - validación campo a campo;
    - una fuente inventada se descarta;
    - un hecho sin fuente se descarta;
    - un enlace de la IA se descarta;
    - no se envían enlaces;
    - la clave no se guarda;
    - las versiones se añaden;
    - tope diario;
    - re-análisis solo con un cambio material.
  - **Evaluación:** acierto, referencia y ajuste por BTC; sin datos por minuto no se inventa nada; < 30 casos «no
    concluyente»; falsos positivos y negativos.
  - **Panel:** la pasada completa sin red y la ruta.
  - **Barrera:** ningún archivo de `ARCHIVOS_CODIGO` importa `inteligencia` ni lee sus archivos.
  - **Descarga:** redirecciones solo a la lista blanca (rechaza 169.254.169.254 y dominios ajenos), cadencia y
    `max_dias`.
- **Prueba de humo con los datos reales del repositorio** (`datos_mercado` y `datos_archivo` hasta el 29/11):
  - la pasada tarda unos 0,3 s;
  - encontró una anomalía real de flujo de ballenas en BTC (compras grandes netas de unos 146 M$ en 1 h, 32 veces lo
    habitual), que queda como acontecimiento «dato medido» de impacto alto, no crítico.
- **Navegador:** Chromium con datos de ejemplo, a 1280 px y 390 px, sin errores.

## 9. Limitaciones

- **Fuentes nuevas sin descargar nunca desde aquí:** la nube no tiene red hacia ellas. Puede que alguna URL falle o
  cambie de formato. Se verá en Fuentes.
- **Umbrales sin calibrar:** las reglas, pesos y umbrales (z ≥ 4, impacto ≥ 80, etc.) son de criterio. La pestaña
  Evaluación dirá con el tiempo si sirven. Hasta 30 casos, nada es concluyente.
- **Clasificación por palabras:** se equivoca con titulares ambiguos o irónicos. La IA solo la corrige en los
  acontecimientos con análisis profundo.
- **Agrupación conservadora:** dos medios que cuenten el mismo hecho con palabras muy distintas pueden quedar como
  dos acontecimientos. La fusión posterior lo arregla solo si coinciden los titulares en español de la IA.
- **Sorpresa macro:** sin consenso no se puede medir, y no se inventa.
- **Precios de 5 y 15 minutos:** solo para las monedas y días con datos por minuto grabados (`ctx_*.jsonl`). Si no
  hay, se dejan en blanco.
- **Reacción del precio:** coincidir en el tiempo no prueba causa.
- **Lo que no detecta sin fuentes de pago:** flujos de ETF, tesorerías corporativas ni movimientos on-chain que no se
  publiquen en un RSS.
- **Telegram:** viene apagado y no se ha probado de verdad.

## 10. Riesgos y cómo se cubren

- **Una noticia o la IA moviendo dinero:** ningún módulo de decisión lo importa ni lee sus archivos (prueba). Las
  propuestas son texto marcado «no aplicada».
- **Inyección de prompt:**
  - el texto de fuera se trata como dato;
  - el que es sospechoso se marca y no va a la IA rápida;
  - el prompt manda ignorar instrucciones;
  - la respuesta se valida campo a campo y se pinta como texto;
  - los enlaces los pone el código.
- **SSRF:** solo URL de la lista blanca, redirecciones solo a hosts de la lista y con https, y como mucho 3.
- **Secretos:**
  - la clave de Groq se lee de `.env` en cada consulta y no se guarda;
  - a Groq solo van textos públicos y precios públicos;
  - el panel no muestra campos con nombres sensibles.
- **Coste:** los topes diarios por modelo y el tope de análisis profundos son independientes de cuántas noticias
  lleguen.
- **Ruido de alertas:** enfriamiento, tope por hora y resumen.

## 11. Acciones manuales para Roberto

1. **Reiniciar el panel** (o `INICIAR.bat`). El bucle de noticias corre en el panel, así que `/aplicarconfig` no
   basta.
2. Abrir **Noticias e inteligencia → Fuentes** y comprobar qué fuentes nuevas están «al día». Si alguna falla siempre,
   apagarla con `noticias.fuentes_apagadas` (por su id).
3. Si quieres las alertas por Telegram: poner `noticias.inteligencia.alertas.telegram: true` cuando estén
   `TELEGRAM_TOKEN` y `TELEGRAM_CHAT_ID` en `.env`.
4. Dentro de unas semanas, mirar **Evaluación**. Si con ≥ 30 casos las direcciones no superan a «siempre alcista», el
   análisis no aporta para operar (aunque siga sirviendo para informarse).
5. **Cualquier uso operativo** de las noticias exige antes backtesting, simulado, fuera de muestra, comparación con
   el bot sin noticias y tu aprobación expresa. Nada de eso se ha hecho.

## 12. Despliegue y marcha atrás

- **Despliegue:**
  - fusionar la rama y reiniciar el panel;
  - el bot no necesita reinicio para esto;
  - `configuracion.py` está en `ARCHIVOS_CODIGO`: en el próximo reinicio del bot cambia la huella de promoción. No
    había nada promovible, y la huella de la liga (fragmentos por AST) no incluye ese archivo.
- **Marcha atrás rápida:** `noticias.inteligencia.activa: false` en `config.json` y reiniciar el panel. Los titulares
  y la IA por noticia siguen como el 05/12.
- **Marcha atrás completa:**
  - revertir el commit y reiniciar el panel;
  - los archivos nuevos de `registro/noticias/` se pueden dejar (nadie más los lee).
