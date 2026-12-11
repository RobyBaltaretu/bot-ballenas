# Revisión cruzada del auditor 3 (IA, datos y producto)

Fecha: 10-11/12/2026. Revisados los 71 hallazgos de los auditores 1 (34) y 2 (37). Commit auditado: `8c7a665`.
Entregables:

- `revision_cruzada_A3.jsonl`: una línea por hallazgo, más una autocorrección.
- `hallazgos_nuevos_A3.jsonl`: 4 hallazgos nuevos.
- Scripts y resultados:
  - `scripts/A3_rc_hl_vs_binance.py` → `resultados/A3_rc_hl_vs_binance.json`;
  - `scripts/A3_rc_anadir.py`;
  - `scripts/A3_rc_hallazgos_nuevos.py`.

No he modificado el 03, `hallazgos_A3.jsonl`, el código, la configuración, los datos del repositorio ni git. Las
ejecuciones se han hecho sobre mi copia privada (`scratchpad/aud/3A/repo`, sin `.git`), con `nice` y `timeout`. Al
panel en vivo solo le he hecho tres GET: `/api/datos`, `/api/taller` y `/api/carry`, el 10/12 a las 18:43 UTC.

## 1. Resumen

| Veredicto | Número |
|---|---|
| Confirma | 69 (1 con cambio de urgencia: A2-S-002) |
| Discute | 2 (A1-Q-002 P1 → P2; A1-Q-019, se mantiene P3 pero cambia la lectura) |
| Refuta | 0 |
| Autocorrección | 1 (A3-U-017 P3 → P2, igual que A2-S-004) |

Reproducido por mí:

- **A2-E-001:** su script, en mi copia. Sigue «cerrando» 2,5 h después del vencimiento, con 0 alertas.
- **A2-E-003:** `estado.json` del repositorio inválido en la línea 14172.
- **A2-E-010:** mis velas de 15 min de HL tienen exactamente 5 000 por moneda.
- **A2-S-002:** GET sin credenciales → 200.
- **A2-S-023:** 3 bytes BEL en `probar-avisos.bat`.
- **A1-Q-019:** recalculado con sus filas.
- **A1-Q-006 y A1-G-112:** mi comparación entre HL y Binance.

**Coincidencias independientes:**

- A1-Q-001 = A3-I-001: el laboratorio roto por `Memoria.valorar`.
- A2-S-004 = A3-U-017: el freno de contraseñas por IP detrás del túnel.
- A1-Q-012 y A3-U-002 tienen la misma raíz: la retirada del cerebro de la decisión no se propagó a etiquetas ni textos.
- A1-Q-014, A1-Q-016 y A3-I-004 comparten un patrón transversal: IC y contrastes que tratan como independientes
  operaciones o pares que comparten día y mercado.

## 2. Calidad de los datos de sus backtests

**¿Vale Binance como sustituto de Hyperliquid?** A1 lo declara como limitación, pero no lo mide. Lo he medido en el
único periodo en que hay velas de 15 min de los dos mercados: del 15/10 al 05/12/2026, 4 944 velas comunes por moneda,
en los 10 del piloto.

- **Correlación de la rentabilidad de 4 h:** de 0,9974 (XMR) a 0,9999 (BTC y ETH).
- **Diferencia de cierre (p95):** de 3,4 pb (ETH) a 24 pb (XMR).
- **Señales de `m_ruptura`** (parámetros del 29/11):
  - 72 con HL y 77 con Binance;
  - las 72 de HL están también en Binance (Jaccard 0,935);
  - las 5 de más son de Binance (4 de XMR y 1 de ZEC).
- **Stops a X % de la apertura** (velas de 15 min):

  | Stop | Saltan en los dos | Solo en Binance | Solo en HL |
  |---|---|---|---|
  | 1 % | 5 625 | 513 | 217 |
  | 2 % | 1 131 | 107 | 38 |

  Las mechas de Binance son algo más extremas, así que el backtest con Binance es, si acaso, un poco **pesimista** en
  los stops.

**Lectura:**

- Para la cuenta principal (stops del 2-12 %), las conclusiones de A1-Q-006 y A1-Q-002 no dependen de la fuente en el
  periodo comparable.
- Para la agresiva (stops del 2-3 %), la diferencia sigue siendo de pocos pb.
- XMR es la excepción.
- No he podido comprobar 2023-2025, cuando HL tenía menos liquidez, por el tope de 5 000 velas (A2-E-010). Queda como
  hallazgo nuevo de método: A3-I-018 (P3).

**Universo:**

- La población «prod» de A1 usa la lista del piloto elegida el 02/12/2026 por el volumen de HL de ese día, aplicada a
  2023-2026. Es una selección a posteriori que A1 no comenta.
- El efecto es pequeño: «lab_piloto» da −0,004 R y «lab» −0,012 R.
- Del universo de Binance de hoy (supervivencia), A1 ya avisa.

**¿Dependen sus conclusiones de datos que yo vi defectuosos?** No.

- Los huecos de `ctx` (22/10 y 06-07/11), las 219 líneas del libro fuera de orden y las unidades del funding afectan a
  los datos grabados del bot (cerebro, contexto, inteligencia).
- No afectan a los backtests de A1, que usan Binance, ni a su paridad. La paridad usa `datos_archivo/velas/1h`, que se
  rellena hacia atrás: he contado 4 huecos en 80 monedas, todos al entrar o salir del universo.
- La única conexión es de concepto. A2-E-012 (el simulado cobra la tasa **predicha** de funding) es la misma confusión
  entre tasa predicha y tasa pagada que vi en `ctx` y en el `lastFundingRate` de Binance.

## 3. Lo que el usuario ve en el panel frente a sus hallazgos

| Hallazgo | ¿Lo ve el usuario? |
|---|---|
| A1-Q-001 laboratorio caído | **No.** Taller: «aviso — toca uno nuevo», incidentes «ok». |
| A2-E-001 cierre atascado | **No.** `posiciones[].estado` y `limite_ts` llegan al panel y ninguna vista los usa; el Taller da «stops: ok». Hallazgo nuevo **A3-U-023 (P2)**. |
| A2-E-008 parada persistente | **Sí**, como «1 incidente técnico», pero **sin salida**: `/revisarparada` no está en `panel.COMANDOS` ni en el Taller, y sin Telegram hay que escribir `comandos_panel.json` a mano y sin BOM. Hallazgo nuevo **A3-U-025 (P2)**. |
| A2-E-002 orden propia tomada por ajena | **Sí**: «mercado congelado» en la atención, pero el texto no dice que la orden era propia. |
| A2-E-003 `estado.json` dañado | **No**: el Taller solo revisa el ledger («Sin líneas dañadas»). |
| A2-E-010 hueco no recuperado | **No**: `huecos_recuperados` no aparece en ninguna vista. |
| A2-E-013 bloqueos de 20-25 s | **No**: el Taller da el p95 del ciclo (8,6 s), que no recoge un bloqueo cada 4 h. |
| A2-S-007 alertas | Sin Telegram, las alertas del Alertador solo van al log; el panel no las recibe. |
| A1-Q-007 deslizamiento | Visible y **erróneo**: la ficha de XMR enseña un 3,68 %. |
| A1-Q-012 vía | Visible y **erróneo**: «Por vía» atribuye operaciones al cerebro. |
| A1-Q-010, A1-Q-013, A1-Q-003 evidencia | Visible y **engañoso**: el carry dibuja un listón del 20 %/año cuando la puerta efectiva exige ≈ 124 %/año (`/api/carry → criterios` no lo incluye), y las barras «X de 30» no dicen cuánto tardarán ni qué ventaja podrían detectar. Hallazgo nuevo **A3-U-024 (P2)**. |
| A1-G-103 caída del 182,8 % | Visible: una cifra imposible en la vista del TMI. |

Hoy el Taller en vivo da 20 «ok», 2 «aviso» y 1 «pendiente». Los 2 avisos son el laboratorio y el túnel sin clave;
ninguno de los dos dice «roto». La salud que percibe el usuario es mejor que la real.

## 4. Supuestos estadísticos

- **A1 (cuenta principal): correcto.**
  - Hipótesis fijadas antes y Holm.
  - La unidad es el día, con bootstrap por bloques de 10 días.
  - «Inconcluyente» con < 30 operaciones o < 20 días.
  - He comprobado la desviación típica del R (1,06-1,09) con sus CSV: las diferencias entre poblaciones son de
    ≈ 0,03 R, menos de 0,3 errores típicos.
- **A1-Q-002 (discuto la severidad, P1 → P2).**
  - El mecanismo es real.
  - La cifra «la cartera toma las peores (−0,085 frente a +0,024)» depende del orden en que se recorren las señales de
    una misma vela, que en el backtest es arbitrario, y las tomadas y las rechazadas comparten día.
  - Hoy las dos poblaciones dan ≈ 0 con intervalos que se solapan, así que la conclusión práctica no cambia.
  - Sería P1 si el laboratorio diera «supera».
- **A1-Q-019 (discuto la lectura).**
  - Los 18 stops dan −0,075 R de media, con IC95 −0,157..+0,008 (no significativo) y una mediana de −0,02 R que
    arrastran 2-3 casos.
  - La causa más probable es el pesimismo del propio `papel.py`: dispara el stop por la mecha de velas de operaciones
    de 1 min (CP-M03), mientras HL dispara por la marca, como A2 documenta en §13.
  - No conviene meter ese «deslizamiento» en el laboratorio.
- **A1-Q-004:** las 12 fases no son muestras independientes. La dispersión mide sobre todo ruido; la solución estándar
  es escalonar la cartera.
- **Patrón transversal**, en la liga (A1-Q-014), el régimen de BTC (A1-Q-016) y el marcador de la IA y la inteligencia
  (A3-I-004):
  - la unidad de muestreo no es la de independencia;
  - propongo una sola utilidad de IC por bloques de días para todo el proyecto.

## 5. Desacuerdos importantes

1. **A1-Q-002, P1 → P2.** Argumentos en el apartado 4. No lo descarto: es un defecto de diseño que habrá que arreglar
   antes de cualquier promoción.
2. **A1-Q-019:** la diferencia de los stops no es significativa y probablemente es del simulador, no del mercado.
3. **A2-S-002:** confirmo P2, pero pondría la urgencia en «próxima fase» y no en «inmediata». Lo expuesto (estrategia,
   configuración, posiciones simuladas, noticias) no contiene secretos: lo he comprobado en la respuesta de hoy (ni
   direcciones 0x, ni `gsk_`, y la cuenta es la simulada). Es una decisión de Roberto (CP-A16).
4. **A2-E-001:** mantengo P1. Añado que en el ledger del repositorio no ha ocurrido nunca (13 de 13 salidas solicitadas
   tienen su cierre), pero el panel lo haría invisible (A3-U-023).

## 6. Descubrimientos nuevos (`hallazgos_nuevos_A3.jsonl`)

| ID | Sev. | Título breve |
|---|---|---|
| A3-U-023 | P2 | El panel y el Taller no muestran una posición en «cerrando» ni una salida vencida (hace invisible A2-E-001) |
| A3-U-024 | P2 | El carry enseña un listón del 20 %/año frente al ≈ 124 %/año efectivo; los «X de 30» prometen evidencia que no llegará |
| A3-U-025 | P2 | La parada experimental no tiene salida desde el panel (`/revisarparada` solo editando el JSON a mano) |
| A3-I-018 | P3 | Binance como sustituto de HL sin comprobación sistemática; medida: equivalente para el piloto salvo XMR, con un sesgo pesimista en los stops |

## 7. Lo que no he podido comprobar

- **Equivalencia entre HL y Binance antes del 15/10/2026:** tope de 5 000 velas.
- **Scripts de A1 sin repetir:** `1A_backtest.py` completo, `1B_backtest_agresiva.py` y el Monte Carlo. He revisado
  sus métodos, sus CSV y sus JSON.
- **Escenarios de A2 sin repetir:** reinicios R4-R10, DNS rebinding, freno con contraseña y mutaciones. Solo he
  repetido A2-E-001.
- **El Pine del TMI** (A1-G-104).
- **El panel renderizado** con una posición en «cerrando»: A3-U-023 y A3-U-025 son de análisis estático de las vistas.
- **El origen de `estado.json`:** no puedo saber si está dañado en el PC o si es una copia hecha a mitad de escritura.
