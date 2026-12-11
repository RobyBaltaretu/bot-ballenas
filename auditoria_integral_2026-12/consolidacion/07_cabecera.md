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

