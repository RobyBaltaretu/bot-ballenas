# 07 — Evidencias y pruebas (validación experimental)

Este documento responde a la sección 28 del encargo: qué afirmaciones se comprobaron experimentalmente, con qué script,
con qué datos y con qué resultado. Los anexos A, B y C, al final, se generan con
`consolidacion/generar_documentos.py` y listan todos los scripts, todos los resultados y el nivel de evidencia de cada
hallazgo.

## 1. Reglas con las que se obtuvieron las evidencias

- **Sin órdenes de ningún tipo**, ni reales ni de testnet. Ningún auditor llamó a `/exchange`.
- **Hyperliquid:** solo `POST /info` público (`meta`, `metaAndAssetCtxs`, `l2Book`, `candleSnapshot`, `fundingHistory`).
- **Panel en vivo:** solo `GET`. En los recorridos con navegador (3B), cualquier petición que no fuera GET se abortaba
  con `page.route`. Hubo 0 abortadas y no se pulsó ningún botón.
- **Copias del código:** el código del bot solo se ejecutó en copias privadas, dentro del scratchpad de cada auditor.
  Las pruebas se ejecutaron con la red cortada (`tests/__init__.py`).
- **Sin LLM:** ni Groq ni ningún otro.
- **Sin secretos:** no se leyó `.env`. El token del panel en vivo se guardó enmascarado. La única cadena con forma de
  clave que aparece en los resultados es una clave **sintética** de prueba («gsk_» seguido de 48 «Z»), en
  `auditor2/resultados/2B_observabilidad.txt`. Sirvió para comprobar el enmascarado de A2-S-010.
- **Binance:** desde este entorno respondía «restricted location», así que se usaron solo sus datos públicos ya
  guardados en las cachés del repositorio.
- **Foto en vivo compartida:** `evidencias/vivo_20261209T1050Z/` (GET del 09/12 a las 10:50 UTC, con `SHA256SUMS`).
  Más tarde, los auditores hicieron GET puntuales los días 09 y 10/12, que se citan en sus informes.

## 2. Niveles de evidencia

| Nivel | Significado | Hallazgos |
|---|---|---|
| reproducido | Un script lo demuestra y su salida está en `resultados/` | véase el anexo C |
| analisis_estatico | Lectura del código, con archivo:línea | — |
| evidencia_parcial | Datos en vivo, cifras del repositorio que no se rehicieron, o una parte comprobada | — |
| hipotesis | Plausible y sin demostrar; **nunca se presenta como error confirmado** | — |

## 3. Experimentos principales

| # | Afirmación | Script | Resultado | Nivel | Repetido por |
|---|---|---|---|---|---|
| E1 | El laboratorio semanal aborta con `AttributeError: 'Memoria' object has no attribute 'valorar'` (`laboratorio.py:888`) | `auditor3/scripts/3A_lab_con_aprendizaje.py` | `auditor3/resultados/3A_lab_con_aprendizaje.txt` | reproducido | A1 y A2, en sus copias |
| E2 | Ninguna estrategia operada tiene ventaja neta: ruptura_4h +0,017 R (IC −0,11..+0,14, n 586); fuerza_4h +0,34 R (n 37); cartera del piloto con CAGR 1,5 % y caída del 24,8 % | `auditor1/scripts/1A_prep_datos.py`, `1A_backtest.py` | `1A_backtest_resumen.json`, `1A_bt_*.csv` | reproducido | A2 revisó si había fugas (sin fugas) y recalculó las medias |
| E3 | Con velas de 15 min, ruptura pasa de −0,012 a +0,063 R, y la ventaja de «solo stop + tiempo» baja de +0,14 a +0,064 R | `1A_salidas_15m.py` | `1A_salidas_15m_lab.json`, `_prod.json` | reproducido | — |
| E4 | Agresiva v5: −0,033 R neto (n 14 710, IC −0,054..−0,013); +0,032 R bruto; −0,055 R en el universo de Hyperliquid | `1B_backtest_agresiva.py`, `1B_analisis_backtest_agresiva.py` | `1B_backtest_agresiva.json` | reproducido | A2 revisó si había fugas (sin fugas) |
| E5 | La entrada contraria de la agresiva da lo mismo que la señal | `1B_control_incondicional.py` | `1B_control_incondicional.json` | reproducido | — |
| E6 | La réplica del TMI coincide con una implementación independiente en 10 267 de 10 267 operaciones; la paridad con TradingView **no** está demostrada | `1B_tmi_independiente.py`, `1B_comparar_paridad.py`, `1B_mutaciones_paridad.py` | `1B_paridad_tmi_190.json`, `1B_paridad_mutaciones.json` | reproducido (la de TradingView no es evaluable) | — |
| E7 | Con un riesgo del 5 % por operación y R ≤ 0, la quiebra es casi segura: 43 % a 90 días y 98,7 % a 365 | `1B_backtest_agresiva.py` (Monte Carlo) | `1B_backtest_agresiva.json` | reproducido | — |
| E8 | Escenarios de riesgo de la cuenta principal; un salto del 20 % con stops del 1,5 % costaría ~35 % | `1A_escenarios_riesgo.py` | `1A_escenarios_riesgo.json` | reproducido | — |
| E9 | Paridad entre el simulado y el laboratorio: +0,008 R de media (IC −0,053..+0,069); los stops, −0,075 R | `estudios_ext/paridad.py` (rehecho) | `1A_paridad_rerun.json` | reproducido | A3 recalcula: la diferencia de los stops no es significativa |
| E10 | `manifiesto_datos` da avisos falsos de «historia cambiada» | `1A_manifiesto_falso_positivo.py` | `1A_manifiesto_falso_positivo.txt` | reproducido | — |
| E11 | Un cierre que falla deja la operación en «cerrando» sin reintento | `auditor2/scripts/2A_cerrando_sin_reintento.py` | `2A_cerrando_sin_reintento.json` | reproducido | A1 y A3 |
| E12 | Un corte de ~75 s activa una parada persistente; con la parada activa, el panel dice «operando» | `2A_parada_por_degradado.py`, `A2_rc_parada_invisible.py` | `2A_parada_por_degradado.json`, `A2_rc_parada_invisible.json` | reproducido | A1 (la parada) |
| E13 | Escenarios de reinicio R1-R11: aguantan R1, R2, R2b, R3 y R11; fallan los que causan A2-E-002/003/004/005/006 | `2A_reinicios.py` | `2A_reinicios.json`, `2A_reinicios_extra.json` | reproducido | A1 (R4, R6b y R7-R11) |
| E14 | La puerta a real está cerrada: 34 comprobaciones y 21 mutaciones, de las que se detectan 17 | `2B_gates.py`, `2B_mutaciones.py` | `2B_gates.txt`, `2B_mutaciones.txt` | reproducido | — |
| E15 | Seguridad del panel: Host sin validar (DNS rebinding), freno de contraseñas por IP y cabeceras | `2B_seguridad_panel.py` | `2B_seguridad_panel_sin_clave.txt`, `_con_clave.txt`, `2B_vivo_cabeceras.txt` | reproducido | A3 repitió el GET sin credenciales y obtuvo 200 |
| E16 | Batería de pruebas: 1 511 OK en 100,7 s; cobertura de líneas del 77 % | `python -m unittest`, coverage.py | `2B_bateria_completa.log`, `2B_cobertura_report.txt` | reproducido | — |
| E17 | Las dependencias, contra la base de vulnerabilidades de PyPI | pip-audit | `2B_pip_audit_*.json`, `2B_dependencias.md` | evidencia_parcial (OSV bloqueado por la red) | — |
| E18 | El enmascarado de secretos no cubre `gsk_…` ni credenciales en una URL | `2B_observabilidad.py` | `2B_observabilidad.txt` | reproducido | — |
| E19 | El cerebro en vivo no tiene valor demostrado; la lectura «rechaza lo que gana» es un efecto de composición | `3A_cerebro_vivo.py` | `3A_cerebro_vivo.json` | reproducido (A3) y recalculado por estrategia (A1) | A1 |
| E20 | Defensas de las noticias: 6 de 8 frases de inyección pasan; el filtro del DOCTYPE se esquiva | `3A_defensas_noticias.py` | `3A_defensas_noticias.json` | reproducido | A2 (y una segunda vía) |
| E21 | Huecos en los datos grabados (`ctx`, libro, funding) | `3A_huecos_datos.py` | `3A_huecos_datos.json` | reproducido | — |
| E22 | Recorrido del panel: 244 pantallas, 0 errores de consola; capturas | `3B_recorrido.js`, `3B_capturas_informe.js`, `3B_lanzar_panel_local.py` | `3B_recorrido_*.json`, `capturas/*.png` | reproducido | — |
| E23 | ¿Por qué no opera? Motivos de descarte en vivo | `3B_motivos_rechazo.py` | `3B_motivos_rechazo_vivo.json` | reproducido | A1 (mismo desglose) |
| E24 | Binance frente a Hyperliquid: correlación de la rentabilidad de 4 h de 0,997 a 0,9999 y señales de ruptura 72 de 72 | `A3_rc_hl_vs_binance.py` | `A3_rc_hl_vs_binance.json` | reproducido | — |
| E25 | Comprobación de solo lectura de la API de Hyperliquid: tamaños, ticks y comisiones | `2A_hl_info_lectura.py` | `2A_hl_info_lectura.json` | reproducido | — |
| E26 | Cifras del panel en vivo frente al backend | `3B_vivo_comparar.py` | `3B_comparacion_vivo.json` | reproducido | A2 (definiciones) |

## 4. Lo que NO se pudo validar experimentalmente

Está detallado en `08_EVALUACION_GLOBAL.md` §5 (registro de lo no verificado y limitaciones de acceso). En corto:

- **Nada en testnet:** ni la ejecución real, ni la latencia, ni el límite por dirección.
- **Paridad del TMI con TradingView:** falta el export de TradingView.
- **Comportamiento en Windows:** ni `WinError 5` ni el `estado.json` dañado en el PC.
- **Ventaja de las ballenas:** no hay backtest propio de A1, así que no es evaluable.
- **Equivalencia entre Binance y Hyperliquid antes del 15/10/2026:** el tope de 5 000 velas lo impide.
- **Base de vulnerabilidades OSV:** bloqueada por la red.
- **Logs del PC posteriores al 02/12:** no disponibles.

## Anexo A — Índice de scripts (generado)

Todos se ejecutaron en copias privadas del repositorio, con la red del bot cortada cuando ejecutaban su código,
sin órdenes y sin LLM. La primera línea es la descripción que lleva el propio script.

### Auditor 1 (`auditor1/scripts/`)

| Script | Qué hace |
|---|---|
| `1A_backtest.py` | 1A_backtest.py — Auditor 1, parte 1A. Backtest PROPIO y reproducible de ruptura_4h y fuerza_4h. |
| `1A_escenarios_riesgo.py` | 1A_escenarios_riesgo.py — Auditor 1, parte 1A. Escenarios adversos con el dimensionado REAL del bot |
| `1A_mae_mfe_vivo.py` | 1A_mae_mfe_vivo.py — Auditor 1, parte 1A. MAE/MFE (en R) de las operaciones cerradas de ruptura_4h y fuerza_4h del |
| `1A_manifiesto_falso_positivo.py` | 1A: reproduce que manifiesto_datos.construir marca «historia cambiada» sin que cambie ningún dato. |
| `1A_prep_datos.py` | 1A_prep_datos.py — Auditor 1, parte 1A. Prepara velas de 4 h (y el rango de la última vela de 1 h frente a su ATR) |
| `1A_salidas_15m.py` | 1A_salidas_15m.py — Auditor 1, parte 1A. ¿La ventaja de «solo stop + tiempo» sobre la salida actual de ruptura_4h es |
| `1B_analisis_backtest_agresiva.py` | Análisis del backtest independiente de la agresiva (salida de 1B_backtest_agresiva.py). Auditor 1, parte 1B. |
| `1B_backtest_agresiva.py` | Backtest INDEPENDIENTE de la cuenta agresiva (reglas v5) escrito por el auditor 1 (parte 1B), sin importar agresiva/. |
| `1B_bajar_hl15.py` | Descarga velas PÚBLICAS de 15 min de Hyperliquid (POST /info, candleSnapshot; solo lectura) para las monedas de las |
| `1B_bajar_hl1d.py` | Velas diarias PÚBLICAS de Hyperliquid (POST /info candleSnapshot, solo lectura) para reconstruir el universo de la |
| `1B_comparar_paridad.py` | Compara, moneda a moneda, las operaciones de la implementación independiente del auditor (1B_tmi_independiente.py) |
| `1B_control_incondicional.py` | Control LIMPIO de entrada al azar para la agresiva v5 (auditor 1, parte 1B). |
| `1B_generar_hallazgos.py` | Genera auditor1/hallazgos_1B.jsonl (se va ampliando por partes). |
| `1B_mutaciones_paridad.py` | Control de sensibilidad del comparador: si la implementación independiente se altera a propósito (una regla del Pine |
| `1B_tmi_independiente.py` | Implementación INDEPENDIENTE de The Mathematical Indicator (capa teórica) escrita por el auditor 1 (parte 1B) |
| `1B_vivo_agresiva.py` | Reconstrucción de las operaciones EN VIVO (simuladas) de la cuenta agresiva y su gemela, auditor 1 (parte 1B). |
| `1B_zonafija_vs_zoneinfo.py` | ¿Da ZonaFija (respaldo de pine.py en Windows sin tzdata) las mismas ventanas de sesión que zoneinfo? Usa una COPIA de |

### Auditor 2 (`auditor2/scripts/`)

| Script | Qué hace |
|---|---|
| `2A_cerrando_sin_reintento.py` | 2A (auditor 2): una operación que falla al cerrarse queda en «cerrando» y nadie reintenta el cierre. |
| `2A_hl_info_lectura.py` | 2A (auditor 2): comprobaciones de SOLO LECTURA contra POST https://api.hyperliquid.xyz/info (tipos públicos permitidos |
| `2A_parada_por_degradado.py` | 2A (auditor 2): 5 lecturas fallidas seguidas (p. ej. ~1 min sin internet) -> ejecución degradada -> parada |
| `2A_reinicios.py` | 2A (auditor 2): reinicios en cada fase del ciclo de una operación, con la cuenta simulada y sin red. |
| `2A_rendimiento_ledger.py` | 2A (auditor 2): cuánto tarda leer el ledger entero (Ledger.leer y Ledger.operaciones), que el bot hace en el hilo |
| `2B_gates.py` | Auditoría 2B: comprobación de los gates hacia testnet/real y de la puerta del panel a la configuración. |
| `2B_mutaciones.py` | Auditoría 2B: mutaciones complementarias a tests/mutaciones.py (barreras de seguridad del panel, promoción, carry...). |
| `2B_observabilidad.py` | Auditoría 2B: avisos y observabilidad (Telegram, Alertador, máscara de secretos). Sin red: requests.post se sustituye. |
| `2B_seguridad_panel.py` | Auditoría 2B: pruebas de seguridad contra una COPIA LOCAL del panel (127.0.0.1, puerto propio). |
| `A2_rc_anadir.py` | Revisión cruzada del auditor 2: añade líneas a revision_cruzada_A2.jsonl de forma incremental. |
| `A2_rc_parada_invisible.py` | Revisión cruzada (auditor 2): con la parada experimental ACTIVA, bloqueos_entrada() devuelve [] y panel_datos dice |
| `A2_unir_hallazgos.py` | Redactor del auditor 2 (10/12/2026): añade las fuentes oficiales consultadas a los hallazgos de 2A y 2B, |

### Auditor 3 (`auditor3/scripts/`)

| Script | Qué hace |
|---|---|
| `3A_cerebro_vivo.py` | 3A: predicción del cerebro en vivo frente al resultado (aprendizaje.json, foto del repositorio del 29/11/2026). |
| `3A_defensas_noticias.py` | 3A: pruebas de las defensas de noticias.py (sin red). Uso: python 3A_defensas_noticias.py <ruta_copia_repo> |
| `3A_esceptico.py` | 3A: ¿acertó el escéptico (analista_ia, archivado)? Cruza registro/analista/esceptico.jsonl con los cierres del ledger. |
| `3A_hallazgos_fuente.py` | Fuente de hallazgos_3A.jsonl (auditor 3, parte 3A). Ejecutar: python 3A_hallazgos_fuente.py |
| `3A_huecos_datos.py` | 3A: huecos y marcas de tiempo de datos_mercado (ctx, flujo, externo) y del libro de datos_archivo. Solo lectura. |
| `3A_lab_con_aprendizaje.py` | 3A: ¿laboratorio.con_aprendizaje sigue funcionando tras P01-T08 (Memoria.valorar retirado)? |
| `3B_capturas_informe.js` | Auditoría 3B: capturas a escala 2 para el informe (solo GET; aborta cualquier otra petición). |
| `3B_desplegables.js` | Auditoría 3B: ¿el repintado automático pliega los <details> abiertos? (hallazgo A3-U-018) |
| `3B_hallazgos.py` | Auditoría 3B: genera hallazgos_3B.jsonl (formato de FORMATO_HALLAZGO.md) a partir de la lista de abajo. |
| `3B_lanzar_panel_local.py` | Auditoría 3B: arranca panel.py de una COPIA privada (sin .git ni .env) en 127.0.0.1:<puerto>, sin el bot. |
| `3B_motivos_rechazo.py` | Auditoría 3B: agrega los motivos de rechazo de ruptura_4h y fuerza_4h desde una fecha (respuesta a «¿por qué no opera?»). |
| `3B_recorrido.js` | Auditoría 3B: recorrido de TODAS las vistas y pestañas del panel con Playwright (Chromium). |
| `3B_vivo_comparar.py` | Auditoría 3B: compara lo que sirve el panel EN VIVO con Hyperliquid (solo POST /info público) y entre sus propias APIs. |
| `A3_extraer_texto.py` | A3: extrae el texto visible de una página HTML descargada (dato no fiable) a un .txt. Uso: python -I A3_extraer_texto.py <html> <txt> |
| `A3_rc_anadir.py` | A3_rc_anadir.py — añade líneas a un jsonl de la revisión cruzada sin duplicar ids (la última versión gana). |
| `A3_rc_hallazgos_nuevos.py` | A3_rc_hallazgos_nuevos.py — escribe hallazgos_nuevos_A3.jsonl (revisión cruzada, auditor 3). Idempotente. |
| `A3_rc_hl_vs_binance.py` | A3_rc_hl_vs_binance.py — Auditor 3, revisión cruzada. ¿Vale Binance como sustituto de Hyperliquid en los backtests |
| `A3_unir.py` | A3: actualiza las fuentes de los hallazgos 3A y 3B con lo descargado de verdad el 10/12/2026, registra esas descargas |
| `A3_unir_cobertura.py` | A3: une cobertura_3A.tsv y cobertura_3B.tsv en cobertura_A3.tsv. Si un archivo aparece en las dos, se queda el nivel |

## Anexo B — Índice de resultados (generado)

### Auditor 1 (`auditor1/resultados/`)

| Archivo | Tamaño |
|---|---|
| `1A_backtest_resumen.json` | 214 KB |
| `1A_bt_fuerza_lab.csv` | 34 KB |
| `1A_bt_fuerza_prod.csv` | 5 KB |
| `1A_bt_ruptura_lab.csv` | 381 KB |
| `1A_bt_ruptura_prod.csv` | 76 KB |
| `1A_escenarios_riesgo.json` | 7 KB |
| `1A_mae_mfe_vivo.csv` | 2 KB |
| `1A_manifiesto_falso_positivo.txt` | 0 KB |
| `1A_paridad_rerun.json` | 16 KB |
| `1A_salidas_15m_lab.json` | 1 KB |
| `1A_salidas_15m_prod.json` | 1 KB |
| `1B_backtest_agresiva.json` | 19 KB |
| `1B_control_incondicional.json` | 1699 KB |
| `1B_paridad_mutaciones.json` | 0 KB |
| `1B_paridad_tmi_190.json` | 31 KB |
| `1B_paridad_tmi_empate_estricto.json` | 3 KB |
| `1B_vivo_agresiva.json` | 246 KB |

### Auditor 2 (`auditor2/resultados/`)

| Archivo | Tamaño |
|---|---|
| `2A_cerrando_sin_reintento.err` | 0 KB |
| `2A_cerrando_sin_reintento.json` | 2 KB |
| `2A_hl_info_lectura.err` | 0 KB |
| `2A_hl_info_lectura.json` | 3 KB |
| `2A_notas_progreso.md` | 5 KB |
| `2A_parada_por_degradado.err` | 0 KB |
| `2A_parada_por_degradado.json` | 1 KB |
| `2A_reinicios.err` | 0 KB |
| `2A_reinicios.json` | 7 KB |
| `2A_reinicios_extra.json` | 2 KB |
| `2A_rendimiento_ledger.json` | 0 KB |
| `2B_AVANCE.md` | 2 KB |
| `2B_bateria_completa.log` | 11 KB |
| `2B_cobertura_report.txt` | 5 KB |
| `2B_dependencias.md` | 1 KB |
| `2B_gates.txt` | 4 KB |
| `2B_mutaciones.txt` | 4 KB |
| `2B_observabilidad.txt` | 1 KB |
| `2B_pip_audit_bloqueado_pypi.json` | 2 KB |
| `2B_pip_audit_requirements_pypi.json` | 0 KB |
| `2B_seguridad_panel_con_clave.txt` | 6 KB |
| `2B_seguridad_panel_sin_clave.txt` | 5 KB |
| `2B_vivo_cabeceras.txt` | 2 KB |
| `A2_fuentes_consultadas.json` | 11 KB |
| `A2_rc_parada_invisible.json` | 0 KB |
| `A2_union_cambios.json` | 1 KB |

### Auditor 3 (`auditor3/resultados/`)

| Archivo | Tamaño |
|---|---|
| `3A_cerebro_vivo.json` | 4 KB |
| `3A_defensas_noticias.json` | 2 KB |
| `3A_esceptico.json` | 2 KB |
| `3A_huecos_datos.json` | 29 KB |
| `3A_lab_con_aprendizaje.txt` | 1 KB |
| `3B_comparacion_vivo.json` | 5 KB |
| `3B_desplegables_vivo.json` | 1 KB |
| `3B_motivos_rechazo_vivo.json` | 3 KB |
| `3B_recorrido_local_escritorio.json` | 295 KB |
| `3B_recorrido_local_movil.json` | 292 KB |
| `3B_recorrido_vivo_escritorio.json` | 405 KB |
| `3B_recorrido_vivo_movil.json` | 402 KB |
| `A3_fuentes_consultadas.json` | 6 KB |
| `A3_rc_hl_vs_binance.json` | 6 KB |
| `capturas/3B_local_movil_agresiva_cerradas.png` | 477 KB |
| `capturas/3B_local_movil_inicio_cuenta.png` | 634 KB |
| `capturas/3B_local_movil_inicio_resumen.png` | 505 KB |
| `capturas/3B_local_movil_sistema_componentes.png` | 465 KB |
| `capturas/3B_vivo_agresiva_resumen.png` | 1398 KB |
| `capturas/3B_vivo_estrategias_que_se_opera.png` | 803 KB |
| `capturas/3B_vivo_inicio_cuenta.png` | 1261 KB |
| `capturas/3B_vivo_inicio_resumen.png` | 728 KB |
| `capturas/3B_vivo_inteligencia_resumen.png` | 1089 KB |
| `capturas/3B_vivo_movil_agresiva_cerradas.png` | 519 KB |
| `capturas/3B_vivo_movil_inicio_cuenta.png` | 583 KB |
| `capturas/3B_vivo_movil_inicio_resumen.png` | 363 KB |
| `capturas/3B_vivo_movil_sistema_componentes.png` | 439 KB |
| `capturas/3B_vivo_noticias_evaluacion.png` | 989 KB |
| `capturas/3B_vivo_operaciones_descartes.png` | 693 KB |
| `capturas/3B_vivo_operaciones_historial.png` | 1017 KB |
| `capturas/3B_vivo_operaciones_por_via.png` | 846 KB |
| `capturas/3B_vivo_taller.png` | 986 KB |

## Anexo C — Nivel de evidencia de cada hallazgo (generado)

Totales por verificación del autor: reproducido 64, analisis_estatico 34, evidencia_parcial 15, hipotesis 2.

| Id | Sev. | Verificación | Reproducido también por | Cómo reproducirlo |
|---|---|---|---|---|
| A1-Q-001 | P1 | reproducido | A2, A3 | cd <copia>; python -c "import laboratorio as lab, configuracion as conf; c,_=conf.migrar(conf.cargar('config.json')); c=conf.validar(c, entorno={}); lab.con_aprendizaje('ruptura_4h', [{'t':1000.0+i,'moneda':'BTC','lado'… |
| A2-E-001 | P1 | reproducido | A1, A3 | En una copia privada: python -B auditor2/scripts/2A_cerrando_sin_reintento.py <copia_repo> |
| A3-I-001 | P1 | reproducido | A1, A2 | En una copia privada: python auditoria_integral_2026-12/auditor3/scripts/3A_lab_con_aprendizaje.py (construye 40 operaciones sintéticas y llama a laboratorio.con_aprendizaje('ruptura_4h', ...)). |
| A1-G-105 | P2 | reproducido | — | python scripts/1B_backtest_agresiva.py <velas bn> bt.json 1 && python scripts/1B_analisis_backtest_agresiva.py bt.json salida.json <dir_hl1d> |
| A1-Q-002 | P2 | reproducido | — | python scripts/1A_prep_datos.py <velas_15m> <agg>; python scripts/1A_backtest.py <copia_repo> <agg> <funding> <res>; comparar las claves 'lab' y 'prod' de ruptura_4h y fuerza_4h. |
| A1-Q-003 | P2 | reproducido | — | scripts/1A_backtest.py; claves fuerza_4h.prod (n, largos_pct, rebalanceos_con_ambos_lados_pct) y operaciones_por_ano. |
| A1-Q-005 | P2 | reproducido | — | python scripts/1A_salidas_15m.py <copia> <agg> <velas_15m> <funding> resultados/1A_bt_ruptura_lab.csv salida.json |
| A1-Q-006 | P2 | reproducido | A2, A3 | scripts/1A_prep_datos.py y scripts/1A_backtest.py (ver cabecera). |
| A1-Q-010 | P2 | reproducido | A2 | python -I -c 'from carry import logica as L; print(L.funding_minimo_neto_anual_pct())' en la copia. |
| A2-E-002 | P2 | reproducido | — | python -B auditor2/scripts/2A_reinicios.py <copia_repo> R4 R5 ; python -B auditor2/scripts/2A_reinicios.py <copia_repo> extra |
| A2-E-003 | P2 | reproducido | A1, A3 | python -B auditor2/scripts/2A_reinicios.py <copia_repo> R7 |
| A2-E-004 | P2 | reproducido | A1 | python -B auditor2/scripts/2A_reinicios.py <copia_repo> R9 |
| A2-E-005 | P2 | reproducido | A1 | python -B auditor2/scripts/2A_reinicios.py <copia_repo> R10 |
| A2-E-008 | P2 | reproducido | A1 | python -B auditor2/scripts/2A_parada_por_degradado.py <copia_repo> |
| A2-E-014 | P2 | reproducido | — | python auditor2/scripts/A2_rc_parada_invisible.py <copia_del_repo> |
| A2-S-001 | P2 | evidencia_parcial | — | Arrancar panel.py en una copia con panel.puerto 18080 y sin PANEL_PASSWORD; python 2B_seguridad_panel.py 18080 |
| A2-S-002 | P2 | reproducido | A3 | curl -sI https://<panel>/api/datos (solo cabeceras) |
| A2-S-003 | P2 | reproducido | — | nice python 2B_gates.py <copia> <tmp> |
| A2-S-004 | P2 | reproducido | — | python 2B_seguridad_panel.py 18080 con_clave (panel arrancado con PANEL_PASSWORD de prueba) |
| A3-I-004 | P2 | evidencia_parcial | — | GET a /api/inteligencia y /api/noticias en el panel (solo lectura); leer inteligencia.evaluar y noticias_ia.marcador. |
| A3-U-001 | P2 | reproducido | A1 | python -I auditoria_integral_2026-12/auditor3/scripts/3B_vivo_comparar.py <carpeta con los JSON de /api> salida.json; o abrir Inicio → Cuenta y Operaciones → Historial y comparar. |
| A3-U-002 | P2 | evidencia_parcial | — | Abrir Sistema → Taller (banco Cerebro), Inicio → Control → «Cerebro», Operaciones → Por vía y la ficha de la operación HYPE del 03/12. |
| A3-U-003 | P2 | reproducido | A1 | Abrir Inicio en vivo y buscar por qué no hay posiciones; comparar con el agregado de motivos del ledger. |
| A3-U-005 | P2 | analisis_estatico | — | GET /api/taller y listar los id de las comprobaciones. |
| A3-U-009 | P2 | reproducido | — | Abrir el panel. |
| A3-U-013 | P2 | reproducido | — | Noticias → Titulares y Noticias → Evaluación. |
| A3-U-023 | P2 | analisis_estatico | — | 1) python auditor2/scripts/2A_cerrando_sin_reintento.py <copia> → estado «cerrando». 2) Con ese estado en panel_datos.json de una copia, abrir el panel local: la tarjeta de la posición y «Necesita tu atención» no cambia… |
| A3-U-024 | P2 | reproducido | — | GET https://bot.kreatyalabs.com/api/carry y abrir #/estrategias → Carry: el listón dibujado es 20 %/año. |
| A3-U-025 | P2 | analisis_estatico | — | Leer las líneas citadas; reproducir A2-E-008 con auditor2/scripts/2A_parada_por_degradado.py y comprobar que el panel no tiene acción para levantarla. |
| A1-G-101 | P3 | evidencia_parcial | — | python scripts/1B_comparar_paridad.py <tmi_historia.json> <velas bn> salida.json nuevo <monedas>; leer cerradas_b de tmi_historia.json (campo divergente). |
| A1-G-102 | P3 | reproducido | — | Script en línea del informe (apartado 2.6): stop_frac = riesgo_usd/(sz0·entrada) frente a 1/(2·apal). |
| A1-G-103 | P3 | analisis_estatico | — | Leer tmi_historia.json → capa_b. |
| A1-G-104 | P3 | analisis_estatico | — | Lectura de código. |
| A1-G-106 | P3 | reproducido | — | python scripts/1B_bajar_hl1d.py <dir>; python scripts/1B_analisis_backtest_agresiva.py bt_agresiva.json salida.json <dir_hl1d> |
| A1-G-107 | P3 | reproducido | — | python scripts/1B_backtest_agresiva.py <velas> bt.json; python scripts/1B_control_incondicional.py <velas> bt.json salida.json |
| A1-G-109 | P3 | reproducido | — | scripts/1B_analisis_backtest_agresiva.py |
| A1-G-110 | P3 | evidencia_parcial | — | Contar stop_pct == 3.0 en las filas v5. |
| A1-G-111 | P3 | reproducido | A2 | precio_liquidacion(1, e, 20, 20) frente a plan(...)['stop'] con ATR alto. |
| A1-G-112 | P3 | hipotesis | A3 | En el PC del bot: comparar, para cada stop en vivo, la vela 1 min de HL, la de Binance y el markPx histórico. |
| A1-G-113 | P3 | reproducido | — | scripts/1B_analisis_backtest_agresiva.py |
| A1-G-114 | P3 | reproducido | — | scripts/1B_comparar_paridad.py, 1B_mutaciones_paridad.py, 1B_zonafija_vs_zoneinfo.py |
| A1-G-115 | P3 | analisis_estatico | — | — |
| A1-Q-004 | P3 | reproducido | — | scripts/1A_backtest.py (bucle 'fuerza: fases'; clase Desfase). |
| A1-Q-007 | P3 | evidencia_parcial | — | GET /api/operacion?id=op-20261126160220-6f8b7a y comparar fills_entrada (sin rol ampliacion) con precio_referencia. |
| A1-Q-008 | P3 | evidencia_parcial | — | GET /api/operaciones?estado=rechazada (filtrar estrategia ruptura_4h desde 2026-12-03) y ?estado=cerrada (cartera_funding_4h). |
| A1-Q-009 | P3 | reproducido | — | python scripts/1A_escenarios_riesgo.py <copia> resultados/1A_escenarios_riesgo.json |
| A1-Q-011 | P3 | analisis_estatico | — | Leer validacion.py:1009-1072 y laboratorio.py:1531-1535; comparar con bot.py:2168-2174. |
| A1-Q-012 | P3 | evidencia_parcial | — | GET /api/operacion?id=op-20261203081359-2671de; aplicar ledger.via_decision a su decision. |
| A1-Q-013 | P3 | analisis_estatico | — | Leer preregistro.py:241-266 y senales.py (salida de ruptura). |
| A1-Q-014 | P3 | reproducido | — | Con la copia: referencias.ic_bootstrap(xs, 2000, 12345, 0.90) frente a validacion.bootstrap_bloques(xs, 10, 1000, 12345) sobre la columna r de resultados/1A_bt_ruptura_lab.csv ordenada por t. |
| A1-Q-015 | P3 | analisis_estatico | — | Leer el código citado. |
| A1-Q-016 | P3 | evidencia_parcial | — | Leer investigacion.py:590-616 (resumen con binomial sobre pares) y el JSON citado. |
| A1-Q-017 | P3 | reproducido | — | python -I scripts/1A_manifiesto_falso_positivo.py <copia del repositorio> |
| A1-Q-018 | P3 | evidencia_parcial | — | Leer el JSON y el código citados. |
| A1-Q-019 | P3 | reproducido | A3 | En una copia: python -m estudios_ext.paridad --salida <ruta>; el análisis de stops es una agregación de 'filas' por causa_vivo == 'stop-loss'. |
| A1-Q-020 | P3 | analisis_estatico | — | Leer el código citado. |
| A1-Q-021 | P3 | reproducido | — | python auditor2/scripts/2A_reinicios.py en una copia privada; mirar R6b. Después leer los eventos 'cierre' del ledger de la copia con trazabilidad.py y con ledger.operaciones(). |
| A1-Q-022 | P3 | reproducido | — | Agrupar por sl_pct las filas de los CSV citados (script de 1A: auditor1/scripts/1A_backtest.py, ya ejecutado; el análisis por tramo es un groupby de 5 cortes fijos). |
| A2-E-006 | P3 | reproducido | A1 | python -B auditor2/scripts/2A_reinicios.py <copia_repo> R6 |
| A2-E-007 | P3 | reproducido | A1 | python -B auditor2/scripts/2A_reinicios.py <copia_repo> R8 |
| A2-E-009 | P3 | analisis_estatico | — | Lectura de bot.py y del SDK fijado en requirements.txt. |
| A2-E-010 | P3 | reproducido | A3 | python auditor2/scripts/2A_hl_info_lectura.py <repo> (POST /info de solo lectura) y lectura de papel.py:332-343. |
| A2-E-011 | P3 | evidencia_parcial | — | Lectura del código y consulta fundingHistory de solo lectura. |
| A2-E-012 | P3 | reproducido | — | python auditor2/scripts/2A_hl_info_lectura.py <repo> |
| A2-E-013 | P3 | analisis_estatico | — | Lectura de gestor.abrir; recuento de orden_estado rol 'entrada' en registro/ledger.jsonl. |
| A2-S-005 | P3 | reproducido | — | python 2B_seguridad_panel.py 18080 |
| A2-S-006 | P3 | reproducido | — | nice python 2B_observabilidad.py <copia> |
| A2-S-007 | P3 | reproducido | — | nice python 2B_observabilidad.py <copia> |
| A2-S-008 | P3 | reproducido | — | nice python 2B_gates.py <copia> <tmp> |
| A2-S-009 | P3 | analisis_estatico | — | nice python 2B_gates.py <copia> <tmp> |
| A2-S-010 | P3 | reproducido | — | nice python 2B_observabilidad.py <copia> |
| A2-S-011 | P3 | analisis_estatico | — | post falso que lance requests.Timeout en el candleSnapshot de 15 min de la 2.ª moneda del universo y comprobar que la 3.ª no se evalúa. |
| A2-S-012 | P3 | hipotesis | — | Prueba con un motor del carry y un PapelSpot que lance SystemExit justo después de spot.guardar en una apertura. |
| A2-S-013 | P3 | analisis_estatico | — | Prueba con dos pagos de horas distintas y marcas distintas. |
| A2-S-014 | P3 | analisis_estatico | A1 | grep -n carry_hilo supervisor.py; grep -n 'carry.lock' carry/motor.py |
| A2-S-015 | P3 | analisis_estatico | — | Simular 10^5 eventos y medir tamaño/tiempo de guardado. |
| A2-S-016 | P3 | reproducido | — | coverage run -m unittest discover -s tests -t . (en una copia) |
| A2-S-017 | P3 | analisis_estatico | — | grep -n puede_agendarse investigacion.py laboratorio_semanal.py (sin resultados) |
| A2-S-018 | P3 | analisis_estatico | — | — |
| A2-S-019 | P3 | analisis_estatico | — | systemd-analyze security bot-ballenas-panel (en el VPS; no ejecutado aquí) |
| A2-S-020 | P3 | analisis_estatico | A1 | — |
| A2-S-021 | P3 | analisis_estatico | — | PRUEBA=1 bash despliegue/actualizar_vps.sh (en una copia) y revisar las unidades habilitadas. |
| A2-S-022 | P3 | analisis_estatico | — | — |
| A2-S-023 | P3 | reproducido | A1, A3 | od -c herramientas/probar-avisos.bat \| grep '\\a' |
| A2-S-024 | P3 | reproducido | — | nice python 2B_mutaciones.py <copia> <python> |
| A3-I-002 | P3 | evidencia_parcial | A1 | python auditoria_integral_2026-12/auditor3/scripts/3A_cerebro_vivo.py (lee aprendizaje.json en solo lectura). |
| A3-I-003 | P3 | analisis_estatico | — | Leer laboratorio.py:843-850 y los pesos de cerebro_modelo.json. |
| A3-I-005 | P3 | evidencia_parcial | A1 | GET /api/inteligencia; leer inteligencia.contexto_riesgo y puntuar. |
| A3-I-006 | P3 | reproducido | A2 | python auditoria_integral_2026-12/auditor3/scripts/3A_defensas_noticias.py |
| A3-I-007 | P3 | reproducido | A2 | python auditoria_integral_2026-12/auditor3/scripts/3A_defensas_noticias.py |
| A3-I-008 | P3 | reproducido | — | python auditoria_integral_2026-12/auditor3/scripts/3A_defensas_noticias.py |
| A3-I-009 | P3 | reproducido | — | python auditoria_integral_2026-12/auditor3/scripts/3A_defensas_noticias.py |
| A3-I-010 | P3 | evidencia_parcial | — | GET /api/noticias (pestaña Fuentes). |
| A3-I-012 | P3 | analisis_estatico | — | grep -n no_coincide *.py |
| A3-I-013 | P3 | analisis_estatico | — | Añadir una llamada a api.groq.com en agresiva/x.py: la prueba sigue pasando. |
| A3-I-014 | P3 | analisis_estatico | — | Leer mercado_unificado.py. |
| A3-I-015 | P3 | reproducido | A2 | python -c "import json;d=json.load(open('calendario_macro.json'));print(max(e['fecha'] for e in d['fomc']))" |
| A3-I-016 | P3 | analisis_estatico | — | Leer noticias_ia.py. |
| A3-I-017 | P3 | evidencia_parcial | — | GET /api/noticias → ia_estado. |
| A3-I-018 | P3 | reproducido | — | python auditor3/scripts/A3_rc_hl_vs_binance.py <copia_repo> <velas_hl_15m> <velas_bn_15m> <salida.json> (sin red; datos ya descargados en la carpeta privada). |
| A3-U-004 | P3 | analisis_estatico | A2 | Arrancar el panel con datos viejos (auditoria_integral_2026-12/auditor3/scripts/3B_lanzar_panel_local.py) y abrir Inicio. |
| A3-U-006 | P3 | analisis_estatico | — | grep -n 'json.load' taller.py |
| A3-U-007 | P3 | reproducido | A1 | Operaciones → Historial sin filtros. |
| A3-U-008 | P3 | reproducido | — | python -I auditoria_integral_2026-12/auditor3/scripts/3B_vivo_comparar.py … |
| A3-U-010 | P3 | analisis_estatico | — | grep de los textos citados. |
| A3-U-011 | P3 | reproducido | — | node auditoria_integral_2026-12/auditor3/scripts/3B_recorrido.js http://127.0.0.1:8791 <capturas> movil 1 salida.json |
| A3-U-012 | P3 | analisis_estatico | — | Abrir el panel en un móvil e intentar parar la cinta. |
| A3-U-014 | P3 | analisis_estatico | — | Comparar la hora de una ficha con el ledger. |
| A3-U-015 | P3 | reproducido | — | auditoria_integral_2026-12/auditor3/scripts/3B_lanzar_panel_local.py con la copia del 29/11. |
| A3-U-016 | P3 | reproducido | — | Recorrido móvil. |
| A3-U-017 | P3 | analisis_estatico | — | Con PANEL_PASSWORD puesto, 10 peticiones con contraseña mala por el túnel. |
| A3-U-018 | P3 | reproducido | — | Desplegar «Clasificación completa» en la Liga y esperar 60 s. |
| A3-U-019 | P3 | reproducido | — | Abrir Inicio → Cuenta → 1D con la cuenta sin posiciones abiertas (o pasar a graficoLinea una serie constante con el último punto 3e-5 más bajo). |
| A3-U-021 | P3 | reproducido | — | Abrir Inicio y Salud. |
| A3-U-022 | P3 | reproducido | A1 | Operaciones → Descartes. |
