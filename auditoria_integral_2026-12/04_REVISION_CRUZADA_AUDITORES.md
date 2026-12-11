# 04 — Revisión cruzada entre auditores

Commit auditado: `8c7a665`. Fase hecha el 10 y el 11/12/2026, cuando ya estaban cerrados los tres informes
individuales (01, 02 y 03). Esos informes **no se han modificado**: sus conclusiones iniciales siguen como se
escribieron, y las correcciones que surgieron aquí están en este documento y en los registros de cada auditor.

## 1. Método

Cada auditor recibió las mismas instrucciones (`INSTRUCCIONES_REVISION_CRUZADA.md`):

1. Leer los informes y los hallazgos de los otros dos.
2. Dar un veredicto por hallazgo, con evidencia: confirma, refuta, discute o pendiente. Opcionalmente, proponer otra
   severidad, otra causa raíz u otra solución.
3. Reproducir lo que pudiera en su propia copia privada, sobre todo lo que toca su especialidad.
4. Corregir sus propias cifras si las de los otros las contradicen (línea `autocorreccion`), sin tocar su informe.
5. Registrar los hallazgos nuevos que aparecieran al leer a los otros.

Cada auditor escribió solo en su carpeta. Archivos de salida:

- `revision_cruzada_AN.jsonl`: un veredicto por hallazgo;
- `hallazgos_nuevos_AN.jsonl`;
- `revision_cruzada_AN.md`: el resumen.

La consolidación la hizo el coordinador con `consolidacion/consolidar.py`:

- **Reglas de consenso fijas** (sección 30 del encargo):
  - **confirmado por 3:** autor más los otros dos;
  - **confirmado por 2:** autor más uno, sin ninguna refutación;
  - **confirmado por 1 con evidencia suficiente:** reproducido, o verificado por el coordinador en el código;
  - **discutido:** con alguna discrepancia que no se resuelve;
  - **refutado;**
  - **pendiente.**
- **Duplicados:** se unen en `consolidacion/grupos.json`.
- **Decisiones de severidad discutida:** el coordinador decide y deja el motivo escrito en
  `consolidacion/decisiones.json`.

| Auditor | Revisó | Confirma | Discute | Refuta | Pendiente | Autocorrecciones | Reproducidos por él | Nuevos |
|---|---|---|---|---|---|---|---|---|
| A1 (cuantitativo) | 74 (37 de A2 y 37 de A3) | 68 | 6 | 0 | 0 | 1 | 18 | 2 (A1-Q-021, A1-Q-022) |
| A2 (ingeniería y seguridad) | 71 (34 de A1 y 37 de A3) | 64 | 7 | 0 | 0 | 1 | 10 | 1 (A2-E-014) |
| A3 (IA, datos y producto) | 71 (34 de A1 y 37 de A2) | 69 | 2 | 0 | 0 | 1 | 9 | 4 (A3-U-023, U-024, U-025, A3-I-018) |

**Ningún auditor refutó ningún hallazgo de los otros.** Todas las discrepancias son de severidad o de interpretación,
no de hechos.

## 2. Resultado de la consolidación

Hay 115 hallazgos: 108 de la fase 1 y 7 de la revisión cruzada. Agrupados por consenso:

| Consenso | n | Hallazgos |
|---|---|---|
| Confirmado por 3 | 100 | todos los que no se listan abajo |
| Confirmado por 2 | 7 | A1-G-101, A1-Q-004, A1-Q-019, A2-E-001, A2-E-010, A3-I-004, A3-I-005 (el tercero discute la severidad o la lectura, no el hecho) |
| Confirmado por 1 con evidencia suficiente | 7 | A1-Q-021, A1-Q-022 y A2-E-014, reproducidos por su autor; A3-I-018, medido por su autor; A3-U-023, A3-U-024 y A3-U-025, verificados por el coordinador en el código (motivo en el registro) |
| Discutido | 1 | A3-I-003: la mitad del hallazgo (el reentreno final con todos los datos) no la aceptan A1 ni A2; la otra mitad (indicadores «falta» con coeficiente positivo) sí |
| Refutado | 0 | — |
| Pendiente | 0 | — |

Hallazgos únicos, contando una vez cada grupo de duplicados y sin refutados:

| Severidad | n |
|---|---|
| P0 | **0** |
| P1 | **2** |
| P2 | **21** |
| P3 | **81** |

El detalle de cada uno está en `06_REGISTRO_HALLAZGOS.md`.

## 3. Coincidencias independientes (la señal más fuerte)

En la fase 1 los auditores trabajaron sin leerse, y llegaron por separado a lo mismo en estos puntos:

| Coincidencia | Quiénes | Lectura |
|---|---|---|
| El laboratorio semanal está roto (`Memoria.valorar` ya no existe) | A1 (A1-Q-001) y A3 (A3-I-001); A2 lo reproduce en la revisión | Hallazgo P1, el mejor fundado de la auditoría |
| Ninguna estrategia operada tiene ventaja demostrada | A1 (backtest propio de 3,9 años); A3 (cerebro en vivo y laboratorio); A2 (revisa el backtest: sin fugas, y los sesgos que quedan favorecen a la estrategia) | Conclusión central del comité |
| La etiqueta «cerebro» persiste aunque el cerebro solo mide | A1 (A1-Q-012, vía en el ledger) y A3 (A3-U-002, textos del panel) | Una sola raíz: la retirada del cerebro no se propagó |
| El precio de entrada se mezcla con la ampliación | A1 (A1-Q-007) y A3 (A3-U-008) | Una sola raíz en `ledger.operaciones` |
| El freno de contraseñas por IP bloquea también el acceso local | A2 (A2-S-004) y A3 (A3-U-017) | Un solo defecto en `panel._autorizado` |
| Se tratan como independientes observaciones que comparten día y mercado | A1 (A1-Q-014 liga, A1-Q-016 régimen) y A3 (A3-I-004, marcador de la IA) | Patrón transversal: hace falta una utilidad común de IC por bloques de días |

## 4. Desacuerdos y cómo se resolvieron

| Hallazgo | Autor | Otros | Resolución del coordinador y motivo |
|---|---|---|---|
| A1-Q-002 (el laboratorio valida otra población) | P1 | A2: P2. A3: P2 | **P2 hoy, bloqueante (P1) antes de cualquier promoción.** Los tres confirman el defecto. Pero hoy ninguna de las dos poblaciones tiene ventaja (≈ 0 R, IC solapados), y la cifra «la cartera toma las peores» depende del orden de recorrido dentro de la vela, que es arbitrario (A3). |
| A2-E-001 (operación atascada en «cerrando») | P1 | A1: P2 hoy y P1 antes de real. A3: P1 | **P1.** A3 lo reproduce y añade que el panel no lo enseña (A3-U-023). El matiz de A1 se acepta: el stop inicial sigue y no ha pasado en 44 cierres, así que la pérdida queda acotada a 1 R. Se corrige en la Fase 1 del plan. |
| A3-I-002 (el cerebro no tiene valor) | P2 | A1: P3. A2: P3 | **P3, confirmado por 3 en lo esencial.** «Sin valor demostrado» lo comparten los tres. «Rechaza lo que gana» lo **refuta A1** como efecto de composición: 64 de las 103 rechazadas son sombras de momentum_4h, y dentro de ruptura_4h el signo se invierte (+0,38 R las aceptadas frente a −0,03 R las rechazadas). A2 añade que se mezclan sombras modeladas con llenados reales. |
| A3-I-004 (IA «concluyente» con 30 casos) | P2 | A1: P2. A2: P3 | **P2.** El panel enseña «▲ COMPRA / ▼ VENTA» con la etiqueta de concluyente, y una persona puede actuar a mano sobre eso. Ninguna decisión automática lo lee, pero el riesgo es humano. |
| A3-I-005 (puntuaciones «crítico») | P2 | A1: discute el mecanismo. A2: P2 | **P3.** A1 corrige el mecanismo: el índice solo combina los 10 acontecimientos más fuertes, así que lo saturan unos 10 moderados, no «más de mil». A2 lo describe como un noisy-OR. Solo informa. |
| A3-U-019 (gráfico del saldo) | P2 | A1: P3. A2: P3 | **P3:** es cosmético. |
| A1-G-101 (el TMI mira dentro de la vela) | P2 | A2: P3. A3: P2 | **P3:** la capa B ya es la ejecutable y las dos capas son negativas, así que ninguna conclusión cambia. |
| A1-Q-004 (fuerza depende de la fase) | P2 | A2: P3. A3: P2 | **P3.** Las 12 fases no son independientes y la dispersión cabe en ±2 errores típicos (A2). Es una señal de fragilidad, no la prueba de que el resultado venga de la fase. |
| A2-E-005 (rotación del ledger en Windows) | P2 | A1: P3. A3: P2 | **P2:** el PC de producción es Windows y el mismo `WinError 5` ya ocurrió el 05/12 con `aprendizaje.json`. |
| A2-E-010 (5 000 velas tras un parón) | P2 | A1: P3. A3: P2 | **P3:** no ha habido parones de más de 83 h. |
| A3-U-002 (el panel dice que decide el cerebro) | P2 | A1: P3. A2: P2 | **P2** para el grupo G07. |
| A1-Q-019 (los stops en vivo pierden 0,075 R) | P3 | A3: discute la lectura | **P3.** A3 muestra que la diferencia no es significativa (IC95 −0,157..+0,008, mediana −0,02 R). Lo más probable es que venga del simulador, que dispara por la mecha de 1 min mientras Hyperliquid lo hace por la marca. **No se debe meter ese «deslizamiento» en el laboratorio.** |
| A2-S-002 (panel público por el túnel) | P2, urgencia inmediata | A3: P2, próxima fase | **P2, en la Fase 0.** A3 comprobó que la respuesta no lleva secretos (ni direcciones 0x ni claves `gsk_`; la cuenta es la simulada). Se mantiene en la Fase 0 porque el arreglo es de configuración (poner `PANEL_PASSWORD`) y sin riesgo. |

## 5. Autocorrecciones

- **A1:** sus cifras de la cuenta principal en el 01 incluían 10 operaciones anteriores a la puesta a cero del 28/10.
  El error vino justo del defecto A3-U-001.

  | Medida | Lo que dio A1 en el 01 | Desde la puesta a cero |
  |---|---|---|
  | Operaciones | 52 | 42 |
  | Resultado | +26,88 $ | +36,98 $ (coincide con el saldo: 268,98 − 232) |
  | R medio | −0,027 R | +0,145 R (t 0,8) |
  | Largos | — | −0,654 R (n 16) |
  | Cortos | — | +0,678 R (n 26) |

  Las conclusiones no cambian: el resultado no es concluyente, y lo explica el lado corto, que coincide con la
  dirección del mercado.
- **A2 sobre A2-E-008:**
  - **Se dispara menos de lo que dijo:** la parada solo se evalúa al procesar propuestas tras un cierre de vela, así
    que el corte tiene que coincidir con ese momento. Baja la confianza a media y mantiene P2, porque cuando salta es
    persistente.
  - **Se ve menos de lo que dijo:** el panel no la muestra como bloqueo, como recoge A2-E-014.
- **A3 sobre A3-U-017:** pasa de P3 a P2 porque es el mismo defecto que A2-S-004. Hay que arreglarlo antes de que
  Roberto ponga la contraseña.

## 6. Hallazgos nuevos de la revisión cruzada

| Id | Sev. | Qué es |
|---|---|---|
| A1-Q-021 | P3 | Los lectores del ledger tratan distinto un cierre repetido tras un corte: `ledger.operaciones` se queda con el primero; `trazabilidad` y `revision_proceso`, con el último; `feed` publica los dos y `curva_valor` los suma. |
| A1-Q-022 | P3 | No hay que subir `sl_max` para que ruptura_4h vuelva a operar: en el backtest, los stops del 10 al 12 % son el peor tramo (−0,141 R, n 507). |
| A2-E-014 | P2 | Con la parada experimental activa, el bot publica `operando: true` y `bloqueos: []`: la portada y el Taller dicen «todo en orden» mientras rechaza todo. |
| A3-U-023 | P2 | El panel y el Taller no avisan de una operación en «cerrando» ni de una salida vencida, así que A2-E-001 pasa inadvertido. Matiz del coordinador: el Historial sí enseña un chip ámbar. |
| A3-U-024 | P2 | El carry enseña un listón del 20 %/año cuando la puerta efectiva exige ≈ 124 %/año, y las barras «X de 30» prometen una evidencia que no llegará. |
| A3-U-025 | P2 | La parada experimental no tiene salida desde el panel: `/revisarparada` no está entre los comandos del panel. |
| A3-I-018 | P3 | Binance se usa como sustituto de Hyperliquid sin comprobación sistemática. |

Medida de A3-I-018, del 15/10 al 05/12/2026, en los 10 mercados del piloto:

- **Rentabilidad de 4 h:** correlación de 0,997 a 0,9999.
- **Señales de ruptura:** las 72 de Hyperliquid están también entre las 77 de Binance.
- **Stops:** con Binance saltan algo más que con Hyperliquid.

Conclusión: para el piloto Binance es un sustituto aceptable, con un sesgo pesimista. La excepción es XMR. Antes del
15/10 no se puede comprobar.

## 7. Preguntas que el coordinador hizo a cada auditor, y respuestas

- **¿Tienen fugas los backtests propios de A1?** No (A2).
  - Entran a la apertura de la vela siguiente.
  - El universo solo usa datos anteriores.
  - El R incluye deslizamiento, funding y comisiones.
  - A2 recalculó las medias desde los CSV y coinciden.
  - Quedan dos sesgos, la supervivencia parcial y el uso de Binance, y los dos favorecen a la estrategia, así que
    refuerzan el «sin ventaja».
- **¿Dependen las conclusiones de A1 de datos defectuosos?** No (A3). Los defectos de datos que vio A3 afectan a los
  datos que graba el bot, no a los backtests. Estos son los defectos:
  - huecos de `ctx` del 22/10 y del 06-07/11;
  - el libro fuera de orden;
  - las unidades del funding.
- **¿Se reproduce el laboratorio roto?** Sí, en las tres copias: `AttributeError` en `laboratorio.py:888`.
- **¿Salen las cifras del panel del backend que se dice?** Sí (A2). Las discrepancias vienen de definiciones distintas
  entre vistas: si cuentan o no los resultados desconocidos, y si aplican o no la puesta a cero.
- **¿Son graves los fallos de seguridad de las noticias?** No (A2).
  - **DOCTYPE:** el filtro se esquiva, y hay una segunda vía (tras una instrucción de proceso). Pero no hay XXE, y
    expat corta la expansión exponencial.
  - **Inyección de prompts:** la defensa real es estructural: la IA no tiene herramientas ni decide, y el panel pinta
    texto.
  - **Lo que falta:** cotejar lo que responde la IA (A3-I-016).

## 8. Límites de la revisión cruzada

- **Nadie repitió entero el backtest de A1**, ni el de la agresiva, ni el Monte Carlo: son horas de CPU. A2 y A3
  revisaron el código y recalcularon las cifras desde los CSV y los JSON.
- **De A2 solo se repitieron** A2-E-001 (A1 y A3), la parada (A1) y los reinicios R4-R11 (A1). El DNS rebinding, el
  freno de contraseñas y las mutaciones no los repitió nadie.
- **El Pine del TMI** solo lo leyó A1.
- **A3-U-023 y A3-U-025** son análisis estático de las vistas; nadie los vio en un panel renderizado con una parada o
  un cierre atascado.
- **Límite de independencia, el más importante:**
  - Los seis subagentes (tres auditores con dos partes cada uno) y el coordinador son el **mismo modelo** que escribió
    buena parte del código auditado:
    - TMI;
    - `inteligencia.py`;
    - `noticias_ia.py`;
    - varios arreglos de las fases P08-P13.
  - Trabajaron en contextos separados, sin leerse en la fase 1, y con reglas escritas antes de empezar.
  - Aun así, comparten sesgos de formación y de criterio. Que «nadie refute nada» puede deberse en parte a ese origen
    común.
  - **Recomendación:** una revisión humana o con otro modelo de los dos P1 y de la conclusión «sin ventaja» antes de
    tomar decisiones irreversibles.
