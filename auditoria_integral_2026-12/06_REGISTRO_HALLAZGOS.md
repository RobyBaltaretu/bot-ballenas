# 06 — Registro consolidado de hallazgos

Generado por `consolidacion/generar_documentos.py` a partir de `consolidacion/registro_consolidado.jsonl`
(que escribe `consolidar.py` con los hallazgos de los tres auditores, sus revisiones cruzadas, los grupos de
duplicados `grupos.json` y las decisiones del coordinador `decisiones.json`). Commit auditado: `8c7a665`.

## Cómo leerlo

- **Severidad consolidada:** la del autor, salvo que los otros dos auditores propusieran la misma otra severidad o
  que el coordinador decidiera (motivo escrito en la ficha). P0 = pérdida de dinero real o camino a real sin
  aprobación; P1 = defecto que invalida una función o una conclusión importante; P2 = defecto relevante con
  impacto acotado; P3 = menor o de mejora (definiciones completas en `FORMATO_HALLAZGO.md`).
- **Consenso** (sección 30): confirmado por 3 (autor + los otros dos), por 2 (autor + uno, sin refutación), por 1
  con evidencia suficiente (reproducido o verificado por el coordinador), discutido, refutado o pendiente.
- **Grupo:** hallazgos duplicados o con la misma raíz. El primero es el principal y es el que cuenta en los
  totales; los demás se conservan con su ficha.
- **Verificación:** reproducido / analisis_estatico / evidencia_parcial / hipotesis (la del autor).

## Totales

- Hallazgos registrados: **115** (A1 36, A2 38, A3 41), incluidos los nuevos de la revisión cruzada.
- Revisiones cruzadas: **219** líneas (216 veredictos sobre hallazgos de otros auditores y 3 autocorrecciones).
- Consenso: confirmado por 1 con evidencia suficiente 7, confirmado por 2 7, confirmado por 3 100, discutido 1. **Ninguno refutado.**
- Únicos (principal de cada grupo) no refutados por severidad: P1 2, P2 21, P3 81. **P0: 0.**

## Grupos de duplicados

| Grupo | Hallazgos (el primero es el principal) |
|---|---|
| G01 Laboratorio semanal caído (Memoria.valorar) | A1-Q-001, A3-I-001 |
| G02 Operación atascada en «cerrando» e invisible | A2-E-001, A3-U-023 |
| G03 Parada experimental por corte de red sin salida ni aviso | A2-E-008, A2-E-014, A3-U-025, A2-S-007 |
| G04 Freno de contraseñas por IP tras el túnel | A2-S-004, A3-U-017 |
| G05 ¿Por qué no opera? (stops > sl_max; no subir sl_max) | A3-U-003, A1-Q-022 |
| G06 Precio de entrada mezclado con la ampliación | A1-Q-007, A3-U-008 |
| G07 Vía «cerebro» cuando el cerebro solo mide | A3-U-002, A1-Q-012 |
| G08 IA de noticias e inteligencia: evaluación y posturas | A3-I-004, A3-U-013 |
| G09 Carry: listón real ≈124 %/año frente a 20 % mostrado | A1-Q-010, A3-U-024 |

## Tabla resumen

| Id | Sev. | Sev. autor | Consenso | Verif. | Componente | Título | Grupo |
|---|---|---|---|---|---|---|---|
| A1-Q-001 | P1 | P1 | confirmado por 3 | reproducido | laboratorio.py (con_aprendizaje) / apre… | El laboratorio semanal se cae desde el 30/11: con_aprendizaje llama a Memoria.valorar, que P01-T08 retiró | G01 |
| A2-E-001 | P1 | P1 | confirmado por 2 | reproducido | gestor.Gestor.cerrar / gestionar / vigi… | Un cierre que falla deja la operación en «cerrando» para siempre: nadie lo reintenta y se pierde la gestión (tiempo máximo, trailing, sin pérdidas, liquidación) | G02 |
| A3-I-001 | P1 | P1 | confirmado por 3 | reproducido | laboratorio.con_aprendizaje / aprendiza… | El laboratorio semanal falla con AttributeError (Memoria.valorar retirado) y el modelo del cerebro caduca el 13/12/2026 sin relevo | G01 (sec.) |
| A1-G-105 | P2 | P2 | confirmado por 3 | reproducido | agresiva/logica.py (_ruptura, detectar_… | Agresiva v5: la señal ruptura_15m (largos, stop ≥ 2 %) no tiene ventaja neta de costes; negativa en 2025 y 2026 | — |
| A1-Q-002 | P2 | P1 | confirmado por 3 | reproducido | laboratorio.py (simular) frente a bot.p… | El laboratorio valida una población de operaciones distinta de la que se opera: no simula los filtros de producción ni los 3 huecos de cartera | — |
| A1-Q-003 | P2 | P2 | confirmado por 3 | reproducido | senales.m_fuerza + bot (régimen, mercad… | fuerza_4h tal como se opera no puede acumular evidencia: ~9,5 operaciones al año y el régimen de BTC la convierte en direccional | — |
| A1-Q-005 | P2 | P2 | confirmado por 3 | reproducido | estrategia.SimSalida (politica_intrabar… | El supuesto intrabar «peor» con velas de 4 h penaliza ~0,075 R por operación las salidas con sin pérdidas y cobro parcial; el estudio de salidas del laboratori… | — |
| A1-Q-006 | P2 | P2 | confirmado por 3 | reproducido | ruptura_4h y fuerza_4h (SIMULADO_VALIDA… | Ni ruptura_4h ni fuerza_4h tienen ventaja demostrada en un backtest independiente de 3,9 años; la cartera del piloto rinde un 1,5 % anual con un 25 % de caída | — |
| A1-Q-010 | P2 | P2 | confirmado por 3 | reproducido | carry/logica.py (CRITERIO_NETO, oportun… | El carry en vivo no prueba el carry validado: exige un funding de ≥ 124 %/año (no del 20 %) y cierra a los 14 días; el +12,7 %/año del laboratorio está anualiz… | G09 |
| A2-E-002 | P2 | P2 | confirmado por 3 | reproducido | gestor.Gestor.conciliar / _cancelar_hue… | Una orden propia ejecutada o colocada justo antes de un corte no se adopta al reiniciar: se toma por «otra instancia», congela el mercado toda la operación, du… | — |
| A2-E-003 | P2 | P2 | confirmado por 3 | reproducido | bot.cargar_estado_seguro / cargar_json … | La protección de estado.json dañado solo funciona una vez: el primer arranque lo renombra y se niega, el segundo arranca con el estado vacío | — |
| A2-E-004 | P2 | P2 | confirmado por 3 | reproducido | ledger.Ledger.registrar | El ledger no repara una última línea cortada: el siguiente evento se pega a ella y también se pierde | — |
| A2-E-005 | P2 | P2 | confirmado por 3 | reproducido | ledger.Ledger._rotar_si_hace_falta | La rotación del ledger usa os.replace sin reintentos: en Windows, con el panel leyendo, registrar() lanza PermissionError en mitad del flujo de órdenes | — |
| A2-E-008 | P2 | P2 | confirmado por 3 | reproducido | parada_experimental.motivos / bot._para… | Un corte de red de ~75 s activa una parada experimental PERSISTENTE de todas las entradas en simulado, que no se levanta al volver la red | G03 |
| A2-E-014 | P2 | P2 | confirmado por 1 con evidencia suficiente | reproducido | bot.bloqueos_entrada / bot.escribir_pan… | Con la parada experimental activa, el bot informa «operando» y «sin bloqueos»: la portada y el Taller dicen que las entradas están permitidas mientras se recha… | G03 (sec.) |
| A2-S-001 | P2 | P2 | confirmado por 3 | evidencia_parcial | panel.py (Manejador) | El panel no valida la cabecera Host: un ataque de DNS rebinding desde el navegador del PC llega como «local» y puede mandar comandos | — |
| A2-S-002 | P2 | P2 | confirmado por 3 | reproducido | panel.py / config.json panel.tunel_sin_… | Panel público por el túnel sin contraseña ni Cloudflare Access: cualquiera en internet lee el estado completo del bot y la configuración | — |
| A2-S-003 | P2 | P2 | confirmado por 3 | reproducido | config_panel.py | config_panel.restaurar aplica en silencio claves que el panel no deja cambiar (fuera de la lista blanca) y no las anota | — |
| A2-S-004 | P2 | P2 | confirmado por 3 | reproducido | panel.py (_autorizado, fallos_auth) | Con contraseña, 10 fallos desde internet bloquean 5 minutos a TODOS, también al acceso local (la IP tras el túnel siempre es 127.0.0.1) | G04 |
| A3-I-004 | P2 | P2 | confirmado por 2 | evidencia_parcial | inteligencia.evaluar / noticias_ia.marc… | La evaluación de inteligencia y el marcador de la IA de noticias se declaran 'concluyentes' con 30 casos correlacionados, y ambos rinden por debajo de la línea… | G08 |
| A3-U-001 | P2 | P2 | confirmado por 3 | reproducido | panel.py (resumen_cerradas, resumen_via… | Cuatro cifras distintas para «cuántas operaciones y cuánto ha ganado» la cuenta principal | — |
| A3-U-002 | P2 | P2 | confirmado por 3 | evidencia_parcial | taller.py · inicio.js · estrategias.js … | El panel sigue diciendo que el cerebro (o la exploración) decide qué se opera, y etiqueta así operaciones abiertas por configuración | G07 |
| A3-U-003 | P2 | P2 | confirmado por 3 | reproducido | inicio.js (bloqueAtencion) · operacione… | Nadie responde «¿por qué no está operando?»: 7 días sin entradas y el panel solo dice «Todo en orden» | G05 |
| A3-U-005 | P2 | P2 | confirmado por 3 | analisis_estatico | taller.py (revisar, _agresiva, _json) | El Taller da por sanos subsistemas que no vigila (carry, TMI, noticias e inteligencia, liga, parada experimental) y una agresiva parada sale en verde | — |
| A3-U-009 | P2 | P2 | confirmado por 3 | reproducido | inicio.js (pestañas Resumen/Cuenta/Cont… | La portada no contesta lo básico: la pestaña por defecto no enseña saldo, posiciones ni resultado, y la cabecera gasta su espacio en «Variantes 1098» y «Listón… | — |
| A3-U-013 | P2 | P2 | confirmado por 3 | reproducido | noticias.js (postura, veredicto) · inte… | Las posturas «▲ COMPRA / ▼ VENTA» de la IA se muestran en grande en cada noticia aunque su acierto medido es peor que «decir siempre compra» | G08 (sec.) |
| A3-U-017 | P2 | P3 | confirmado por 3 | analisis_estatico | panel.py (_autorizado) | (Seguridad, para A2) El freno de contraseñas cuenta por IP y detrás del túnel todas las peticiones son 127.0.0.1: 10 fallos de cualquiera bloquean a todos | G04 (sec.) |
| A3-U-023 | P2 | P2 | confirmado por 1 con evidencia suficiente | analisis_estatico | panel_web (inicio.js, operaciones.js) ·… | El panel y el Taller no muestran una posición atascada en «cerrando» ni una salida vencida: A2-E-001 pasa inadvertido para el usuario | G02 (sec.) |
| A3-U-024 | P2 | P2 | confirmado por 1 con evidencia suficiente | reproducido | panel_web/assets/js/vistas/carry.js · /… | El panel promete evidencia que no llegará: el carry muestra un listón del 20 %/año cuando el criterio efectivo exige ≈ 124 %/año, y los contadores «X de 30» no… | G09 (sec.) |
| A3-U-025 | P2 | P2 | confirmado por 1 con evidencia suficiente | analisis_estatico | panel.py (COMANDOS, COMANDOS_TALLER) · … | Una parada experimental (que un corte de red de ~75 s puede activar, A2-E-008) no tiene salida desde el panel: /revisarparada no está entre los comandos del pa… | G03 (sec.) |
| A1-G-101 | P3 | P2 | confirmado por 2 | evidencia_parcial | agresiva/tmi/indicador.py (capa A) y ej… | El TMI (Pine y capa A) decide al cierre de la vela si la mecha llegó antes que la rotura: la mitad de las ejecuciones reales serían operaciones que el indicado… | — |
| A1-G-102 | P3 | P3 | confirmado por 3 | reproducido | agresiva/tmi/ejecucion.py:_tamano | Capa B del TMI: la comprobación de liquidación (0,8/apal) ignora el margen de mantenimiento y no se simula la liquidación; hoy sin efecto | — |
| A1-G-103 | P3 | P3 | confirmado por 3 | analisis_estatico | agresiva/tmi/historia.py:informe_b | tmi_historia: caida_max_pct de la capa B (182,8 %) se calcula sobre la curva acumulada con reinicios tras quiebra | — |
| A1-G-104 | P3 | P3 | confirmado por 3 | analisis_estatico | agresiva/tmi/analista.py | Analista del TMI: rr_objetivo se mide desde el cierre y con el techo siguiente, no desde la entrada/1R como el Pine; parte de las 'divergencias' son un artefac… | — |
| A1-G-106 | P3 | P3 | confirmado por 3 | reproducido | agresiva/historia.py (universo_por_dia)… | Agresiva: los backtests miden un universo distinto del que se opera (20-25 monedas por volumen de Binance frente a 9 de Hyperliquid); en el universo real la v5… | — |
| A1-G-107 | P3 | P3 | confirmado por 3 | reproducido | agresiva/cuenta.py (gemela, referencias… | Agresiva: los controles no miden la señal: la gemela solo separa el tamaño y las piernas de referencia solo los filtros; falta control de dirección y de entrad… | — |
| A1-G-109 | P3 | P3 | confirmado por 3 | reproducido | agresiva/logica.py (excluir_regla_lado,… | Reglas v3/v4/v5 elegidas mirando todo el periodo y con muestras en vivo pequeñas (retroceso n = 24): sesgo de selección; el método de filtrar no mejora fuera d… | — |
| A1-G-110 | P3 | P3 | confirmado por 3 | evidencia_parcial | agresiva/logica.py:plan, detectar_en | Stop: el filtro 'stop ≥ 2 %' y el techo del 3 % se contradicen; en vivo 30 de 42 operaciones v5 llevan el stop recortado a 3 % (dentro de 1,5 ATR) | — |
| A1-G-111 | P3 | P3 | confirmado por 3 | reproducido | agresiva/logica.py:apal_tramos, tamano_… | Agresiva: el apalancamiento no se comprueba contra el stop; con maxLeverage 20 (SOL, XRP) la liquidación (≈ 2,56 %) llega antes que un stop de 2,56-3 % | — |
| A1-G-112 | P3 | P3 | confirmado por 3 | hipotesis | agresiva/logica.py:vela_disparo; agresi… | vela_disparo toma el extremo MENOS adverso entre Hyperliquid y Binance: con diferencia de base persistente, los stops de un lado se disparan de menos (hipótesi… | — |
| A1-G-113 | P3 | P3 | confirmado por 3 | reproducido | agresiva/logica.py:CFG_DEFECTO (riesgo_… | Riesgo del 5 % por operación con R ≤ 0: quiebra casi segura en meses (Monte Carlo 43 % a 90 días y 98,7 % a 365 días); incluso con R = 0 exacto, 69 % a 365 días | — |
| A1-G-114 | P3 | P3 | confirmado por 3 | reproducido | agresiva/tmi/indicador.py, pine.py, par… | TMI: la paridad con TradingView no está demostrada; la réplica en Python sí coincide con una implementación independiente (10 267 de 10 267 operaciones) | — |
| A1-G-115 | P3 | P3 | confirmado por 3 | analisis_estatico | agresiva/tmi/vivo.py | TMI en vivo con historia corta: niveles de 15 min/1 h solo desde ~50 días y escalera semanal hecha con diarias de Hyperliquid; el vivo no reproduce el backtest | — |
| A1-Q-004 | P3 | P2 | confirmado por 2 | reproducido | senales.m_fuerza (int(t // tf) % rebala… | El resultado de fuerza_4h depende de la fase arbitraria del rebalanceo (anclada al epoch): R medio entre −0,12 y +0,26 según la vela | — |
| A1-Q-007 | P3 | P3 | confirmado por 3 | evidencia_parcial | ledger.operaciones (resumen de una oper… | Deslizamiento de entrada y nota de proceso contaminados por la ampliación: la media de entrada mezcla la compra original con la piramidación | G06 |
| A1-Q-008 | P3 | P3 | confirmado por 3 | evidencia_parcial | bot.procesar_candidatas (comprobar_agre… | Posiciones abiertas por una vía ya archivada (cartera de funding) ocupan los 3 huecos del experimento: 13 señales de ruptura_4h descartadas en 36 h | — |
| A1-Q-009 | P3 | P3 | confirmado por 3 | reproducido | riesgo.limites_efectivos, riesgo.suelo_… | La cuenta simulada 'confirmatoria' no replica dos frenos del real (pérdida diaria 3 % y tope de 46 $) y el control de desplome deja sin cubrir los saltos más a… | — |
| A1-Q-011 | P3 | P3 | confirmado por 3 | analisis_estatico | validacion.deflated_sharpe / varianza_s… | Deflated Sharpe incoherente: el laboratorio usa N = 1 098 variantes con la varianza de una rejilla de 16-24, y la liga N = 27 familias; un PBO de 0 no implica … | — |
| A1-Q-012 | P3 | P3 | confirmado por 3 | evidencia_parcial | ledger.via_decision frente a bot.proces… | La vía de cada operación se etiqueta 'cerebro_exploracion' aunque desde el 30/11 el cerebro solo mide: el desglose 'Por vía' del panel atribuye mal las operaci… | G07 (sec.) |
| A1-Q-013 | P3 | P3 | confirmado por 3 | analisis_estatico | preregistro.PRERREGISTRO_RUPTURA_REGIME… | El preregistro formal de ruptura_4h_regimen describe una salida que no es la del módulo y solo tiene potencia para ventajas ≥ 0,73 R; además no avanza mientras… | — |
| A1-Q-014 | P3 | P3 | confirmado por 3 | reproducido | referencias.ic_bootstrap (usado por lig… | Las puertas de la liga usan un IC bootstrap i.i.d. por operación: con operaciones agrupadas (mismo día y mismo lado) el intervalo es demasiado estrecho y la pu… | — |
| A1-Q-015 | P3 | P3 | confirmado por 3 | analisis_estatico | laboratorio.descargar_ballenas / probar… | El laboratorio elige las ballenas candidatas con la tabla de líderes de hoy (PnL del mes > 0 y PnL histórico ≥ 500 k$) y mide su pasado: sesgo de supervivencia… | — |
| A1-Q-016 | P3 | P3 | confirmado por 3 | evidencia_parcial | investigacion.estudio_regimen_btc / res… | El filtro de régimen de BTC se activó en producción el 13/11 con un estudio cuya prueba de signos trata como independientes 20 pares que comparten datos, perio… | — |
| A1-Q-017 | P3 | P3 | confirmado por 3 | reproducido | manifiesto_datos.construir | manifiesto_datos marca «HISTORIA CAMBIADA» sin que cambie ningún dato: con la ventana móvil del laboratorio el primer mes parcial y el último mes del manifiest… | — |
| A1-Q-018 | P3 | P3 | confirmado por 3 | evidencia_parcial | estudios_ext/factor_funding.py frente a… | El único estudio aparte que superó sus criterios (B, factor de funding: Sharpe neto 1,21, t 2,91, holdout +) no se llevó a la práctica: lo que se operó (carter… | — |
| A1-Q-019 | P3 | P3 | confirmado por 2 | reproducido | estudios_ext/paridad.py | La paridad simulado ↔ laboratorio se mide a mano (último informe 13/11, 27 ops). Repetida: media aceptable (+0,008 R, IC95 −0,053..+0,069), pero los stops en v… | — |
| A1-Q-020 | P3 | P3 | confirmado por 3 | analisis_estatico | investigacion.py, experimentos.py | Desajustes menores en investigación y documentación del método: docstring «costes ×1,5» frente a costes ×2 en el código; la ronda marca cada noche el holdout d… | — |
| A1-Q-021 | P3 | P3 | confirmado por 1 con evidencia suficiente | reproducido | ledger / curva_valor / trazabilidad / r… | Un cierre repetido tras un corte no se deduplica igual en todos los lectores del ledger: ledger.operaciones() se queda con el primero, trazabilidad y revision_… | — |
| A1-Q-022 | P3 | P3 | confirmado por 1 con evidencia suficiente | reproducido | ruptura_4h / riesgo.sl_max_pct / labora… | «¿Por qué no opera?»: subir sl_max para que ruptura_4h vuelva a entrar iría contra los datos; en el backtest independiente el tramo de stops anchos (10-12 %) e… | G05 (sec.) |
| A2-E-006 | P3 | P3 | confirmado por 3 | reproducido | gestor.procesar_cierre / cerrar; curva_… | Tras un corte durante el cierre, la causa se reinventa ('stop-loss') aunque el ledger ya decía 'tiempo máximo', y queda un segundo evento 'cierre' que curva_va… | — |
| A2-E-007 | P3 | P3 | confirmado por 3 | reproducido | papel.CuentaPapel.__init__ / _guardar | papel.json dañado o vacío impide arrancar (bucle de reinicios cada 30 s) y no tiene copia .bak; se escribe sin fsync | — |
| A2-E-009 | P3 | P3 | confirmado por 3 | analisis_estatico | bot.crear_cliente (rama real) / hyperli… | En real, el cliente firmante Exchange se crea sin timeout: un envío o una cancelación colgados bloquean el bucle (sin gestión de stops) hasta que el vigilante … | — |
| A2-E-010 | P3 | P2 | confirmado por 2 | reproducido | papel.CuentaPapel._velas_1m / _recupera… | Tras un parón de más de ~83 h, el simulado solo repasa las últimas 5 000 velas de 1 min: los stops cruzados al principio del hueco se pierden o se llenan a otr… | — |
| A2-E-011 | P3 | P3 | confirmado por 3 | evidencia_parcial | ejecucion.Ejecutor.funding / gestor.pro… | En real, el funding de una operación se lee con UNA sola llamada a userFunding sin paginar: con varias posiciones y operaciones largas se perderían pagos (en s… | — |
| A2-E-012 | P3 | P3 | confirmado por 3 | reproducido | papel.CuentaPapel._funding | El simulado cobra el funding de cada hora con la tasa PREDICHA de la hora nueva (metaAndAssetCtxs.funding), no con la tasa pagada de la hora que termina | — |
| A2-E-013 | P3 | P3 | confirmado por 3 | analisis_estatico | gestor.Gestor.abrir / bot.procesar_cand… | Cada entrada con orden límite bloquea el hilo principal hasta ~20-25 s; varias entradas en el mismo cierre de vela retrasan la gestión de las posiciones abiert… | — |
| A2-S-005 | P3 | P3 | confirmado por 3 | reproducido | panel.py (main) | ThreadingHTTPServer sin timeout de conexión: una petición a medias retiene un hilo indefinidamente | — |
| A2-S-006 | P3 | P3 | confirmado por 3 | reproducido | notificaciones.py | Telegram: un envío rechazado (token revocado, chat erróneo, 400/401/429) se da por bueno sin rastro | — |
| A2-S-007 | P3 | P3 | confirmado por 3 | reproducido | alertas.py / bot._alertador | El Alertador (P09-T05) solo se usa para 'parada_experimental' y, con Telegram sin configurar, su salida no va a ningún sitio | G03 (sec.) |
| A2-S-008 | P3 | P3 | confirmado por 3 | reproducido | config_panel.py | config_panel.restaurar trocea el mensaje de error de validación letra a letra | — |
| A2-S-009 | P3 | P3 | confirmado por 3 | analisis_estatico | promocion.py (huella) | La huella de promoción no incluye las versiones de las dependencias (SDK de Hyperliquid, eth-account, requests…) | — |
| A2-S-010 | P3 | P3 | confirmado por 3 | reproducido | observabilidad.py | Patrones de ocultar_secretos incompletos: no cubre claves de Groq (gsk_…) ni credenciales dentro de URL | — |
| A2-S-011 | P3 | P3 | confirmado por 3 | analisis_estatico | agresiva/motor.py | Cuenta agresiva: un fallo de red (requests.RequestException) o un JSON malo aborta toda la pasada y pierde las señales del resto del universo en ese cuarto de … | — |
| A2-S-012 | P3 | P3 | confirmado por 3 | hipotesis | bot.py / carry/motor.py | Carry: el apagado del bot no espera al hilo del carry; os._exit puede cortar entre papel_spot.json y papel_carry.json | — |
| A2-S-013 | P3 | P3 | confirmado por 3 | analisis_estatico | carry/papel_perp.py / carry/ejecucion.py | Carry: el funding de horas pasadas se valora con la marca de ahora y la igualación de patas no entra en comisiones_apertura | — |
| A2-S-014 | P3 | P3 | confirmado por 3 | analisis_estatico | supervisor.py | Documentación de hilos desfasada: supervisor.HILOS dice 'carry_hilo.lock' (el código usa carry.lock) y 15 min para noticias (por defecto 5) | — |
| A2-S-015 | P3 | P3 | confirmado por 3 | analisis_estatico | liga.py | Liga: eventos_aplicados crece sin límite en liga_estado.json y se convierte en set en cada evento | — |
| A2-S-016 | P3 | P3 | confirmado por 3 | reproducido | tests/ | Huecos de pruebas en la plataforma: informe.py 0 %, comprobar.py 16 %, notificaciones.py 53 %, panel.py 77 %; ninguna prueba de Host/rebinding, de bloqueo comp… | — |
| A2-S-017 | P3 | P3 | confirmado por 3 | analisis_estatico | despliegue/*.timer, *.service | En el VPS, systemd lanza laboratorio e investigación sin pasar por experimentos.puede_agendarse (fichas P11-T01 / ADR-002) | — |
| A2-S-018 | P3 | P3 | confirmado por 3 | analisis_estatico | despliegue/cloudflare_linux.sh, desplie… | Instalación del túnel: cloudflared 'latest' descargado e instalado como root sin verificar firma ni suma; en Windows el token se escribe a la vista | — |
| A2-S-019 | P3 | P3 | confirmado por 3 | analisis_estatico | despliegue/*.service | Unidades systemd con endurecimiento básico solamente (sin ProtectHome, PrivateDevices, RestrictAddressFamilies, CapabilityBoundingSet…) y sin MemoryMax en pane… | — |
| A2-S-020 | P3 | P3 | confirmado por 3 | analisis_estatico | despliegue/iniciar_windows.ps1 | En el PC (donde corre el bot) INICIAR.bat instala requirements.txt y no requirements-bloqueado.txt: las dependencias indirectas flotan | — |
| A2-S-021 | P3 | P3 | confirmado por 3 | analisis_estatico | despliegue/actualizar_vps.sh, despliegu… | Scripts de VPS incoherentes: actualizar_vps.sh activa el recordatorio de Oracle en cualquier proveedor y restaurar.sh manda arrancar el servicio de carry retir… | — |
| A2-S-022 | P3 | P3 | confirmado por 3 | analisis_estatico | despliegue/copia_seguridad.sh, desplieg… | Copias a R2 con rclone sync y un token que puede borrar: una corrupción local o un servidor comprometido se propagan; solo 14 días de versiones | — |
| A2-S-023 | P3 | P3 | confirmado por 3 | reproducido | herramientas/probar-avisos.bat (CP-A11) | herramientas/probar-avisos.bat está roto: contiene caracteres BEL (\a) en lugar de '\a' en las rutas y nunca llega a enviar el aviso de prueba | — |
| A2-S-024 | P3 | P3 | confirmado por 3 | reproducido | notificaciones.py (Telegram.comandos) /… | El filtro de chat de Telegram (único control de acceso a /pausa, /cerrartodo y /cerrarbot por Telegram) no tiene ninguna prueba: borrarlo no rompe nada | — |
| A3-I-002 | P3 | P2 | confirmado por 3 | evidencia_parcial | cerebro_vivo / aprendizaje.Memoria.prob… | El cerebro no tiene valor demostrado: en vivo las propuestas que rechaza rinden más que las que acepta y su predicción no ordena resultados | — |
| A3-I-003 | P3 | P3 | discutido | analisis_estatico | laboratorio.evaluar_cerebro / cerebro.M… | El modelo del cerebro que se despliega se reentrena con todo, holdout incluido, y aprende que 'faltan datos' equivale a +0,28 R | — |
| A3-I-005 | P3 | P2 | confirmado por 2 | evidencia_parcial | inteligencia.puntuar / inteligencia.con… | Puntuaciones heurísticas sin calibrar se presentan como 'crítico': riesgo informativo saturado en 85 y alerta crítica por un titular de opinión con una sola fu… | — |
| A3-I-006 | P3 | P3 | confirmado por 3 | reproducido | noticias.sospechosa / noticias_ia.petic… | Defensa contra inyección de prompts débil en la entrada: la marca 'sospechosa' no detecta 6 de 8 frases típicas y la lectura rápida no la envía a la IA | — |
| A3-I-007 | P3 | P3 | confirmado por 3 | reproducido | noticias._prologo_peligroso / noticias.… | El filtro del prólogo XML (DOCTYPE/ENTITY) se esquiva con un comentario que contiene '<x' | — |
| A3-I-008 | P3 | P3 | confirmado por 3 | reproducido | noticias.id_noticia | id_noticia ignora la query: dos noticias distintas con la misma ruta se toman por duplicadas | — |
| A3-I-009 | P3 | P3 | confirmado por 3 | reproducido | noticias.monedas_en / inteligencia (agr… | Falsos positivos en la detección de monedas de los titulares (stellar, avalanche, Pepe, 'sui generis', NEAR) | — |
| A3-I-010 | P3 | P3 | confirmado por 3 | evidencia_parcial | noticias.FUENTES / noticias.descargar | Tres fuentes de noticias no funcionan en vivo (dos de ellas nunca han funcionado) y el 73 % de lo recibido viene de una sola fuente de nivel 3 | — |
| A3-I-012 | P3 | P3 | confirmado por 3 | analisis_estatico | contexto_externo.ContextoExterno | contexto_externo.no_coincide nunca se limpia: una discrepancia de precio puntual queda marcada hasta reiniciar | — |
| A3-I-013 | P3 | P3 | confirmado por 3 | analisis_estatico | tests/test_sin_analista_ia.py | La prueba 'solo noticias_ia habla con Groq' no mira los subpaquetes ni el proceso de la agresiva | — |
| A3-I-014 | P3 | P3 | confirmado por 3 | analisis_estatico | mercado_unificado.rasgos | El funding entra dos veces en los rasgos del cerebro (funding8h y dif_funding8h comparten la misma media de HL) | — |
| A3-I-015 | P3 | P3 | confirmado por 3 | reproducido | calendario_macro / inteligencia.cataliz… | calendario_macro está 'archivado' pero lo usa inteligencia en el proceso del panel, y sus datos se agotan (último FOMC el 09/12/2026) sin aviso | — |
| A3-I-016 | P3 | P3 | confirmado por 3 | analisis_estatico | noticias_ia.validar / noticias_ia.valid… | La salida del LLM de noticias se valida solo en la forma: las cifras, los tickers y los 'hechos' de los informes no se cotejan | — |
| A3-I-017 | P3 | P3 | confirmado por 3 | evidencia_parcial | noticias_ia (topes por modelo y max_inf… | Los topes diarios de la IA se agotan a media mañana (UTC): a partir de entonces no hay análisis profundos | — |
| A3-I-018 | P3 | P3 | confirmado por 1 con evidencia suficiente | reproducido | datos de backtest (Binance 15 min) fren… | Backtests y estudios usan Binance como sustituto de Hyperliquid sin comprobación sistemática; medida en 52 días: equivalente en señales para el piloto, con XMR… | — |
| A3-U-004 | P3 | P3 | confirmado por 3 | analisis_estatico | app.js (pintarFranja) · marco.js (cinta… | «Retrasado» nunca aparece y la franja «En vivo»/«LIVE» solo mira el latido del bot principal | — |
| A3-U-006 | P3 | P3 | confirmado por 3 | analisis_estatico | taller.py | taller._json abre los JSON con json.load(fh) (riesgo del «WinError 5» del 05/12) | — |
| A3-U-007 | P3 | P3 | confirmado por 3 | reproducido | operaciones.js (ESTADOS, filaHistorial)… | Historial: posiciones abiertas con la etiqueta «completada» y entradas que nunca se ejecutaron contadas como «cerrada · 0,00 $» | — |
| A3-U-008 | P3 | P3 | confirmado por 3 | reproducido | operaciones.js (filaHistorial) · panel.… | El «precio de entrada» de la lista mezcla la ampliación: XMR enseña 437,73, un precio que no cotizó en la hora de entrada | G06 (sec.) |
| A3-U-010 | P3 | P3 | confirmado por 3 | analisis_estatico | carry.js · estrategias.js · agresiva.js… | Textos e instrucciones obsoletos en el panel (carry como proceso aparte, «tras el laboratorio del 22/11», «Dos hipótesis», regla «Giro», «las 25 monedas»…) | — |
| A3-U-011 | P3 | P3 | confirmado por 3 | reproducido | app.css · estrategias.js (meses, reglet… | Accesibilidad: contraste insuficiente en el botón de emergencia y en textos pequeños, información solo por color y objetivos táctiles de 18 px | — |
| A3-U-012 | P3 | P3 | confirmado por 3 | analisis_estatico | marco.js / index.html (cinta) · dom.js … | Accesibilidad: la cinta de eventos se mueve sin control de pausa en el móvil y las pestañas no siguen el patrón ARIA | — |
| A3-U-014 | P3 | P3 | confirmado por 3 | analisis_estatico | formato.js (fecha, horaCorta) · operaci… | Horas mezcladas: cabecera y cinta en UTC, «Hoy (UTC)» en Inicio, pero historial, noticias y fichas agrupados y fechados en hora local sin decirlo | — |
| A3-U-015 | P3 | P3 | confirmado por 3 | reproducido | inicio.js (resumen, informeDia) · panel… | Con datos viejos, las tarjetas siguen diciendo «Entradas: Permitidas», «Hoy +0,65 $» y el informe se fecha hoy | — |
| A3-U-016 | P3 | P3 | confirmado por 3 | reproducido | sistema.js · agresiva.js · app.css | Desbordamiento horizontal en el móvil en Sistema → Componentes y Agresiva → Cerradas | — |
| A3-U-018 | P3 | P3 | confirmado por 3 | reproducido | agresiva.js · liga.js · carry.js · estr… | Las vistas que se repintan solas (agresiva 15/30 s, liga 60 s, carry 30 s) cierran lo que el usuario había desplegado | — |
| A3-U-019 | P3 | P2 | confirmado por 3 | reproducido | inicio.js (serie del saldo) · grafico.j… | El gráfico del saldo dibuja una caída vertical y «▼ −0,00 $» en rojo cuando el saldo no ha cambiado | — |
| A3-U-021 | P3 | P3 | confirmado por 3 | reproducido | veredicto.py (informe del día) · taller… | Formato numérico mezclado: decimales con punto y «USD» en unos textos, con coma y «$» en otros | — |
| A3-U-022 | P3 | P3 | confirmado por 3 | reproducido | operaciones.js (modo descartes) · panel… | Descartes: 3 329 «operaciones» rechazadas sin el motivo en la lista; las de estrategias apagadas se mezclan con los rechazos de verdad | — |

## Fichas

### A1-Q-001 · P1 · El laboratorio semanal se cae desde el 30/11: con_aprendizaje llama a Memoria.valorar, que P01-T08 retiró

- **Auditor:** A1 · **categoría:** validacion · **componente:** laboratorio.py (con_aprendizaje) / aprendizaje.py (Memoria)
- **Severidad:** autor P1 → consolidada **P1** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3 · **grupo:** G01 Laboratorio semanal caído (Memoria.valorar)
- **Origen:** fase1
- **Descripción:** P01-T08 (30/11/2026) redujo aprendizaje.Memoria al probador y quitó el método valorar (vecinos). laboratorio.con_aprendizaje sigue llamando a mem.valorar(...) para cada operación de validación. En main(), ese camino se ejecuta siempre que c['aprendizaje']['activo'] sea true (lo es en config.json) o se pase --guardar-memoria (laboratorio_semanal.py siempre lo pasa), y NO está dentro de un try: la primera estrategia evaluada lanza AttributeError y el laboratorio entero termina con error antes de escribir estrategia_elegida.json.
- **Ubicación:** laboratorio.py:876-890; laboratorio.py:1554-1566; aprendizaje.py:1-19; aprendizaje.py:113-301; laboratorio_semanal.py:96-126
- **Evidencia:** Reproducido en la copia privada: llamar a laboratorio.con_aprendizaje('ruptura_4h', [5 operaciones sintéticas], corte, config) -> AttributeError: 'Memoria' object has no attribute 'valorar' (laboratorio.py:888). grep: 'def valorar' no existe en aprendizaje.py. Evidencia en vivo coherente: /api/laboratorio (foto 09/12 10:50 UTC) sigue con generado 2026-11-29T08:53:33 y run_id lab-20261129T030001Z; el Taller dice 'Último resultado hace 10.1 días: toca uno nuevo' (estado aviso, sin mencionar fallo). El domingo 06/12 no produjo veredictos nuevos. No hay acceso a registro/laboratorio_semanal.jsonl del PC para ver el código de salida (hipótesis fuerte, no confirmada en el PC).
- **Reproducción:** cd <copia>; python -c "import laboratorio as lab, configuracion as conf; c,_=conf.migrar(conf.cargar('config.json')); c=conf.validar(c, entorno={}); lab.con_aprendizaje('ruptura_4h', [{'t':1000.0+i,'moneda':'BTC','lado':'L','r':0.5,'cierre_ts':1001.0+i,'rasgos':{}} for i in range(5)], 1002.0, c)"
- **Esperado:** El laboratorio de los domingos termina y renueva estrategia_elegida.json, promociones.json, laboratorios_veredicto y el modelo del cerebro.
- **Observado:** AttributeError en el primer módulo; el resultado vigente se queda en el del 29/11 sin que el panel diga que el laboratorio falla (Telegram no está configurado, así que el aviso de laboratorio_semanal.py no llega a nadie).
- **Causa raíz:** Retirada de una API (Memoria.valorar) sin retirar a su último consumidor en laboratorio.py; ninguna prueba ejecuta el camino de main() que llama a con_aprendizaje (grep en tests/ no encuentra con_aprendizaje).
- **Impacto técnico:** Sin laboratorio nuevo: veredictos, IC del laboratorio que usa promocion.requisitos_apta, desviacion_laboratorio (CP-A07), periodos de veredicto.py y el preregistro (que solo se evalúa dentro del laboratorio) quedan congelados en el 29/11.
- **Impacto financiero:** Ninguno directo en simulado. Las decisiones de Roberto (qué opera en simulado) se apoyan en veredictos que envejecen sin aviso claro.
- **Impacto operativo:** Cada domingo se gastan horas de CPU y peticiones hasta el fallo; el fallo es silencioso.
- **Solución:** Quitar con_aprendizaje y el campo validacion_con_aprendizaje (la memoria ya no decide nada) o devolver una lista vacía; añadir una prueba de humo que ejecute main() con datos sintéticos (--desde-version con una versión mínima) y que falle ante cualquier excepción; que el Taller marque 'mal' si laboratorio_semanal.jsonl tiene codigo != 0.
- **Alternativas:** Envolver con_aprendizaje en try/except como los estudios (solo tapa el síntoma).
- **Efectos secundarios:** Cambia laboratorio.py (huella). validacion_con_aprendizaje desaparece de estrategia_elegida.json (motor.py lo lee solo si supera_solo_con_aprendizaje).
- **Dependencias:** Ninguna.
- **Complejidad:** baja
- **Urgencia:** inmediata
- **Pruebas necesarias:** Prueba de humo de laboratorio.main() con --desde-version sobre un archivo de datos pequeño; prueba que con_aprendizaje (si se conserva) no llame a métodos inexistentes.
- **Criterios de aceptación:** Un laboratorio completo en la copia termina con código 0 y escribe estrategia_elegida.json con generado nuevo; el Taller muestra el código de salida del último laboratorio.
- **Revisión cruzada:**
  - A2: **confirma**, propone P1 (confianza alta, reproducido: sí). Duplicado exacto de A3-I-001 (misma causa, misma línea). Mantengo P1 por la definición común («fallo silencioso que afecta a decisiones»): la validación semanal y los veredictos por periodo (veredicto.elegir_lab) dependen de él y nadie se entera. Matiz: hoy NO reduce entradas, porque el cerebro solo mide (bot.py:1016-1024, plan['cerebro']['solo_mide']) y ruptura/fuerza operan por config (SIMULADO_VALIDACION). Cuando el modelo caduque (cerebro_vivo.MAX_DIAS_MODELO = 14, ~13/12) el bot seguirá operando. Urgencia inmediata y arreglo trivial.
  - A3: **confirma**, propone P1 (confianza alta, reproducido: sí). Hallazgo duplicado entre A1 y A3, encontrado de forma independiente. Mantengo P1: deja sin veredictos nuevos al periodo de dos semanas y paraliza el preregistro. El panel lo esconde como un simple «toca uno nuevo» (A3-U-005).

### A2-E-001 · P1 · Un cierre que falla deja la operación en «cerrando» para siempre: nadie lo reintenta y se pierde la gestión (tiempo máximo, trailing, sin pérdidas, liquidación)

- **Auditor:** A2 · **categoría:** ejecucion · **componente:** gestor.Gestor.cerrar / gestionar / vigilar_liquidacion
- **Severidad:** autor P1 → consolidada **P1** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 2 · **grupo:** G02 Operación atascada en «cerrando» e invisible
- **Origen:** fase1
- **Decisión del coordinador:** Coordinador: se mantiene P1 (A3 lo reproduce y añade A3-U-023: el panel no lo enseña). A1 propone P2 hoy porque el stop sigue y hay 0 casos en 44 cierres; aceptado como matiz de urgencia: P1 bloqueante para real, corrección en Fase 1.
- **Descripción:** Gestor.cerrar() pone op['estado']='cerrando' y cancela los objetivos (tp1/tpf) ANTES de intentar el cierre. Si la lectura de la cuenta falla (return False sin aviso) o las tres IOC reduce-only no cierran la posición (aviso «lo reintento en el siguiente ciclo»), devuelve False y deja la operación en 'cerrando'. Ningún código vuelve a llamar a cerrar() para esa operación: gestionar() sale si el estado no es abierta/parcial, vigilar_liquidacion exige 'abierta', ampliable exige 'abierta', _reconciliar_tps exige 'abierta' y 'causa_pendiente' no se lee en ningún sitio. Solo la emergencia (suelo) y /cerrarbot vuelven a llamar a cerrar(). El aviso promete un reintento que no existe.
- **Ubicación:** gestor.py:1445-1478; gestor.py:1220-1227; gestor.py:414-424; gestor.py:348-358; bot.py:845-853; bot.py:1530-1545
- **Evidencia:** Script auditor2/scripts/2A_cerrando_sin_reintento.py, salida auditor2/resultados/2A_cerrando_sin_reintento.json. Escenario A (UNA lectura 502 dentro de cerrar por tiempo máximo de 1 h): estado_op 'cerrando', 0 órdenes de cierre, 0 alertas, TPs 2 -> 0. Tras 10 ciclos normales (2,5 h después del vencimiento, precio +2,99 R): posición sigue en la cuenta, estado 'cerrando', 0 órdenes de cierre, 1 sola salida_solicitada, stop sin mover (3920,4), en_breakeven False. Escenario B (3 IOC rechazadas «could not immediately match»): aviso «lo reintento en el siguiente ciclo» y el mismo resultado tras 10 ciclos. grep: 'cerrando' y 'causa_pendiente' solo aparecen en gestor.py:642 (huérfanas del ledger) y 1449-1451. El ledger del repositorio (snapshot 02/12) no muestra ningún caso: 13 salida_solicitada y 13 cierres completados.
- **Reproducción:** En una copia privada: python -B auditor2/scripts/2A_cerrando_sin_reintento.py <copia_repo>
- **Esperado:** Una salida pedida (tiempo máximo, funding extremo, liquidación más cerca que el stop, stop no puesto) se reintenta en cada ciclo hasta que la posición queda cerrada o se congela con alerta; mientras tanto la posición conserva stop y objetivos o, como mínimo, se sigue gestionando.
- **Observado:** La operación queda en 'cerrando' indefinidamente, con su stop inicial (no se mueve a sin pérdidas ni persigue) y sin objetivos; el tiempo máximo nunca se aplica; en el escenario A ni siquiera hay aviso.
- **Causa raíz:** Máquina de estados de la operación incompleta: 'cerrando' es un estado intermedio sin transición de reintento. El diseño confía en un 'siguiente ciclo' que no está programado (gestionar filtra por estado antes de mirar causa_pendiente).
- **Impacto técnico:** Estado intermedio sin salida; los objetivos ya se han cancelado; vigilar_liquidacion deja de vigilar la operación.
- **Impacto financiero:** No cuantificado. Una operación que debía cerrarse por tiempo o por funding extremo sigue expuesta hasta el stop inicial; con 'liquidación más cerca que el stop' la posición queda con la liquidación antes del stop. En simulado la probabilidad es baja (lecturas locales de papel.json, libro con 2-5 % de deslizamiento), en real mayor (errores 5xx/429 de la API).
- **Impacto operativo:** El panel muestra la operación abierta sin que nadie sepa que su salida está pendiente; el probador y la memoria aprenden una salida distinta de la diseñada.
- **Solución:** En gestionar() (o al principio de cada ciclo, en conciliar), si op['estado']=='cerrando' llamar de nuevo a cerrar(op, op['causa_pendiente']) con un contador de intentos y, a partir de N fallos, congelar la moneda y alertar. Además: cancelar los objetivos DESPUÉS de confirmar que la lectura de la cuenta funciona, avisar también cuando leer() devuelve None dentro de cerrar(), y permitir que vigilar_liquidacion trate también 'cerrando'.
- **Alternativas:** Mantener el estado 'abierta' con una marca 'salida_pendiente' que gestionar() atienda primero; o delegar en el exchange (orden límite reduce-only GTC al precio de salida) en lugar de IOC repetidas.
- **Efectos secundarios:** Reintentos con un exchange caído: limitar la frecuencia (p. ej. una vez por ciclo) y respetar el limitador.
- **Dependencias:** Ninguna.
- **Complejidad:** baja
- **Urgencia:** inmediata
- **Pruebas necesarias:** Prueba unitaria: cerrar() falla una vez (lectura y IOC) y en el ciclo siguiente se cierra; prueba de liquidación más cerca que el stop con cierre fallido; prueba de que el aviso solo se emite si hay reintento real.
- **Criterios de aceptación:** El script 2A_cerrando_sin_reintento.py termina con la posición cerrada y causa 'tiempo máximo' en los dos escenarios; ninguna operación permanece en 'cerrando' más de N ciclos sin alerta.
- **Fuentes:** Código del repositorio en 8c7a665 (gestor.py, bot.py); auditor2/resultados/2A_cerrando_sin_reintento.json; https://www.freqtrade.io/en/stable/configuration/ (consultada el 10/12/2026; 'unfilledtimeout.exit_timeout_count': al agotar los reintentos de una salida se lanza una salida de emergencia; la salida fallida no se abandona); https://www.freqtrade.io/en/stable/stoploss/ (consultada el 10/12/2026; si falla crear el stop en el exchange se inicia una 'emergency exit' a mercado); https://nautilustrader.io/docs/latest/concepts/execution/policies/ (consultada el 10/12/2026; un resultado desconocido queda 'in flight' para consultas y conciliación; al agotar reintentos se aplica un evento terminal explícito)
- **Revisión cruzada:**
  - A1: **discute**, propone P2 (confianza alta, reproducido: sí). El mecanismo está confirmado. Discuto la severidad para hoy: en simulado (cerrojo_real.INVESTIGACION) el stop inicial sigue protegiendo, así que la pérdida máxima es 1 R y no un riesgo ilimitado, y en el ledger hay 0 casos. Lo propongo como P2 hoy y P1 antes de real. Efecto cuantitativo: la salida por tiempo (120 h) dio 7 de los 15 cierres de ruptura_4h en vivo y +1,07 R (mi 01, §8). Una operación atascada en «cerrando» pierde justo esa salida, y también el trailing, así que su R deja de ser comparable con el laboratorio. Con 1 caso ya se sesgaría la muestra pequeña de la liga.
  - A3: **confirma**, propone P1 (confianza alta, reproducido: sí). Mantengo P1: es un fallo silencioso que cambia la salida decidida (tiempo máximo, trailing), y el panel lo hace doblemente silencioso. El riesgo queda acotado por el stop, que sigue puesto.

### A3-I-001 · P1 · El laboratorio semanal falla con AttributeError (Memoria.valorar retirado) y el modelo del cerebro caduca el 13/12/2026 sin relevo

- **Auditor:** A3 · **categoría:** validacion · **componente:** laboratorio.con_aprendizaje / aprendizaje.Memoria / cerebro_vivo (caducidad) / agenda del bot
- **Severidad:** autor P1 → consolidada **P1** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3 · **grupo:** G01 Laboratorio semanal caído (Memoria.valorar) (secundario)
- **Origen:** fase1
- **Descripción:** laboratorio.con_aprendizaje() llama a Memoria.valorar(), que P01-T08 (commit 88f5d76, 30/11/2026) eliminó al reducir la memoria al probador. La llamada (l.1567) no está protegida por try y se ejecuta siempre que aprendizaje.activo sea true (lo es en config.json del repositorio y en el panel en vivo). Por tanto, cualquier laboratorio lanzado después del 30/11 aborta con AttributeError al evaluar la primera estrategia con operaciones. Sin laboratorio no se regenera cerebro_modelo.json (caduca a los 14 días: 13/12/2026 08:53 UTC); después el cerebro se abstendrá en TODO y se pierde la única medición en sombra de su valor. Tampoco se renuevan los veredictos de estrategias (lo juzga 1A).
- **Ubicación:** laboratorio.py:878-890; laboratorio.py:1556-1567; aprendizaje.py (commit 88f5d76, P01-T08: valorar retirado); cerebro_vivo.py (MAX_DIAS_MODELO 14); cerebro_modelo.json (generado 2026-11-29T08:53:33); bot.py:1700-1800 (agenda)
- **Evidencia:** scripts/3A_lab_con_aprendizaje.py -> resultados/3A_lab_con_aprendizaje.txt: 'EXCEPCION AttributeError: 'Memoria' object has no attribute 'valorar'' en laboratorio.py:888; Memoria_tiene_valorar=false; aprendizaje.activo=true. En vivo (GET /api/laboratorio y /api/taller, 09/12/2026): el último laboratorio es lab-20261129T030001Z y el Taller dice 'Último resultado hace 10,1 días' (el del domingo 06/12 no produjo resultado). registro/laboratorio_semanal.jsonl del repositorio termina el 29/11. grep: ninguna prueba en tests/ menciona con_aprendizaje.
- **Reproducción:** En una copia privada: python auditoria_integral_2026-12/auditor3/scripts/3A_lab_con_aprendizaje.py (construye 40 operaciones sintéticas y llama a laboratorio.con_aprendizaje('ruptura_4h', ...)).
- **Esperado:** El laboratorio semanal termina, regenera estrategia_elegida.json y cerebro_modelo.json y la agenda reintenta si falla.
- **Observado:** AttributeError inmediato; en vivo ningún laboratorio desde el 29/11; el cerebro vigente caduca el 13/12 08:53 UTC. No se ha visto el log del 06/12 (no está en el repositorio ni en el panel): que la causa en vivo sea esta es muy probable pero no está confirmado con el log.
- **Causa raíz:** Retirada de una API (Memoria.valorar) sin buscar todos sus llamantes; con_aprendizaje no tiene prueba y el laboratorio solo se ejecuta los domingos, así que el fallo no aparece en la suite. Agravante: la agenda decide si ya corrió por el mtime de registro/laboratorio_semanal.jsonl, que laboratorio_semanal.py escribe también cuando el laboratorio sale con error, y no reintenta hasta el domingo siguiente.
- **Impacto técnico:** Validación semanal parada; cerebro_modelo.json y veredictos congelados al 29/11; desde el 13/12 cerebro_vivo devuelve abstención (estado sin modelo) en cada propuesta.
- **Impacto financiero:** Ninguno directo hoy (el cerebro solo mide desde P01-T02); se pierde evidencia, no dinero.
- **Impacto operativo:** Se pierde la medición del cerebro en vivo y la renovación de veredictos y del listón; el panel sigue mostrando resultados de hace semanas sin alarma explícita.
- **Solución:** Sustituir con_aprendizaje por una función que use lo que hoy hace el probador (o eliminar el bloque 'val_ap' si ya no aporta), proteger la llamada para que un fallo en un bloque informativo no aborte el laboratorio, añadir una prueba que ejecute el laboratorio con datos sintéticos mínimos y hacer que la agenda reintente cuando el último código no sea 0. Relanzar el laboratorio antes del 13/12.
- **Alternativas:** Poner aprendizaje.activo=false como parche temporal (deja de construir 'todos' y no llama a con_aprendizaje).
- **Efectos secundarios:** Cambia la huella de código del laboratorio (esperado).
- **Dependencias:** Coordinar con 1A (validación) y 2A/2S (agenda y pruebas).
- **Complejidad:** baja
- **Urgencia:** inmediata
- **Pruebas necesarias:** Prueba de humo del laboratorio con 2 monedas sintéticas y aprendizaje.activo=true; prueba de la agenda con código != 0.
- **Criterios de aceptación:** python -m unittest pasa con la nueva prueba; un laboratorio manual termina con código 0 y renueva cerebro_modelo.json con generado posterior al 09/12.
- **Fuentes:** laboratorio.py; aprendizaje.py; git show 88f5d76; GET https://bot.kreatyalabs.com/api/laboratorio (09/12/2026)
- **Revisión cruzada:**
  - A1: **confirma**, propone P1 (confianza alta, reproducido: sí). Duplica A1-Q-001: lo fusiono con él. Severidad P1 en los dos informes.
  - A2: **confirma**, propone P1 (confianza alta, reproducido: sí). Duplicado de A1-Q-001: en la consolidación conviene fundirlos en uno. La afirmación 'caduca sin relevo' es correcta; la consecuencia operativa hoy es solo de medición.

### A1-G-105 · P2 · Agresiva v5: la señal ruptura_15m (largos, stop ≥ 2 %) no tiene ventaja neta de costes; negativa en 2025 y 2026

- **Auditor:** A1 · **categoría:** estrategia · **componente:** agresiva/logica.py (_ruptura, detectar_en, plan, avanzar)
- **Severidad:** autor P2 → consolidada **P2** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** Backtest independiente (sin importar agresiva/), 214 monedas de Binance 15 min 2023-01-01..2026-12-05, universo diario de las 25 de más volumen de los 7 días previos con ≥ 20 M$/día, entrada a la apertura siguiente + 0,05 %, comisiones 0,045/0,015 %, mismos objetivos y stop a la entrada. v5 = 14 710 señales: −0,033 R (IC95 bootstrap por días −0,054..−0,013); antes de costes +0,032 R (IC +0,012..+0,052). Por año: 2023 +0,008 (inconcluyente), 2024 −0,023 (inconcluyente), 2025 −0,057 y 2026 −0,059 (negativas). Sin filtros: −0,134 R (186 058). Con costes ×2: −0,100 R.
- **Ubicación:** agresiva/logica.py:56-84; agresiva/logica.py:142-153; agresiva/logica.py:186-209; agresiva/logica.py:486-530
- **Evidencia:** resultados/1B_backtest_agresiva.json (claves v5, v5_por_anio, v5_costes, sin_filtros); scripts/1B_backtest_agresiva.py y 1B_analisis_backtest_agresiva.py. En vivo v5: +0,026 R en 42 operaciones (IC −0,26..+0,31, 7 días), compatible con el backtest.
- **Reproducción:** python scripts/1B_backtest_agresiva.py <velas bn> bt.json 1 && python scripts/1B_analisis_backtest_agresiva.py bt.json salida.json <dir_hl1d>
- **Esperado:** Una regla operada con riesgo del 5 % debería tener R neto > 0 con IC por encima de 0 fuera de muestra.
- **Observado:** R neto < 0 con IC por debajo de 0 en el total y en los dos últimos años; la ventaja bruta (≈ 0,03 R) es la mitad de los costes (≈ 0,065 R).
- **Causa raíz:** Señal de momento a 15 min con ventaja bruta mínima; los costes de ida y vuelta (≈ 0,13 % del nocional) son ≈ 0,05–0,07 R con stops de 2–3 %.
- **Impacto técnico:** El experimento mide un estilo sin ventaja.
- **Impacto financiero:** Simulado: pérdida esperada ≈ 0,033 R × 5 % ≈ 0,17 % de la cuenta por operación (estimado). En real sería pérdida segura a medio plazo.
- **Impacto operativo:** Quiebras y reinicios manuales esperables (ver A1-G-113).
- **Solución:** No llevar a real. Si se quiere seguir midiendo, hacerlo con riesgo pequeño y comparar siempre con los controles (A1-G-107). Cualquier nueva regla, prerregistrada y validada fuera de muestra.
- **Alternativas:** Apagar la cuenta agresiva o dejarla solo en modo referencia (sin cuenta).
- **Efectos secundarios:** ninguno conocido
- **Dependencias:** ninguna
- **Complejidad:** baja
- **Urgencia:** antes_de_real
- **Pruebas necesarias:** Repetir el backtest con datos de Hyperliquid y el universo de vivo (A1-G-106).
- **Criterios de aceptación:** Ninguna regla de la agresiva pasa a real sin R neto > 0 con IC > 0 fuera de muestra y prerregistro.
- **Fuentes:** audit/agresiva/ESTUDIO_2021_2026.md (llega a la misma conclusión: 'pierde menos, NO gana')
- **Revisión cruzada:**
  - A2: **confirma**, propone P2 (confianza alta, reproducido: no). El backtest es técnicamente sólido y sus cifras salen del JSON que cita. No lo re-ejecuté entero (horas de CPU sobre 214 monedas de 15 min); revisé el código y las cifras. Es una conclusión cuantitativa más que un defecto, pero material para cualquier decisión sobre la agresiva.
  - A3: **confirma**, propone P2 (confianza media, reproducido: no). Conclusión robusta a la fuente de datos en el periodo comparable. Fuera de él (2023-2025, HL menos líquido) no puedo comprobarlo: solo hay 5 000 velas de 15 min de HL por moneda.

### A1-Q-002 · P2 · El laboratorio valida una población de operaciones distinta de la que se opera: no simula los filtros de producción ni los 3 huecos de cartera

- **Auditor:** A1 · **categoría:** validacion · **componente:** laboratorio.py (simular) frente a bot.py (evaluar, procesar_candidatas)
- **Severidad:** autor P1 → consolidada **P2** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Decisión del coordinador:** Coordinador: los tres confirman el defecto; A2 y A3 proponen P2 porque hoy ninguna población da ventaja (≈0 R, IC solapados) y la cifra «toma las peores» depende del orden de recorrido dentro de la vela. Pasa a P1 (bloqueante) antes de cualquier promoción o de un laboratorio que dé «supera».
- **Descripción:** laboratorio.simular solo aplica sl_min/sl_max y costes_excesivos. En vivo, una señal además debe pasar: régimen de BTC (EMA200), funding en contra ≤ 0,005 %/h, volatilidad extrema (vela de 1 h > 4 ATR), persecución ≤ 0,3 R, horquilla, profundidad e impacto, solo los 10 mercados del piloto (simulado.solo_mercados_piloto), moneda libre, enfriamiento y los límites del piloto (3 posiciones, 3 % abierto). El veredicto, el IC que usa promocion.requisitos_apta, la desviación frente al laboratorio (CP-A07) y la liga comparan la operativa real con una población que no es la operada. validacion.cartera_produccion existe, pero solo informa y no modela régimen, funding, volatilidad ni mercados.
- **Ubicación:** laboratorio.py:175-210; laboratorio.py:1339-1345; bot.py:736-790; bot.py:1003-1010; bot.py:1031-1034; riesgo.py:100-110; validacion.py:345-403
- **Evidencia:** Backtest propio (scripts/1A_backtest.py, resultados/1A_backtest_resumen.json), ruptura_4h 2023-01..2026-12: la población del laboratorio da n 2 901 y −0,012 R; la de producción, n 586 (20 %) y +0,017 R. La composición también cambia: largos 61 % frente a 57 %; régimen bajista 39 % frente a 0 % para largos. En fuerza_4h, la población de producción tiene 0 % de rebalanceos con los dos lados (la del laboratorio, 71,7 %) y 9,5 operaciones al año frente a 66,6. Con 3 huecos por orden de llegada, en la población del laboratorio las tomadas promedian −0,085 R y las rechazadas +0,024 R (cálculo sobre resultados/1A_bt_ruptura_lab.csv): el R por operación del laboratorio no es lo que gana una cartera de 3 posiciones (−62,7 % en 3,9 años con el 1 %).
- **Reproducción:** python scripts/1A_prep_datos.py <velas_15m> <agg>; python scripts/1A_backtest.py <copia_repo> <agg> <funding> <res>; comparar las claves 'lab' y 'prod' de ruptura_4h y fuerza_4h.
- **Esperado:** El veredicto que justifica operar (o promocionar) una estrategia se calcula sobre las mismas operaciones que el bot abriría, o al menos se publica el resultado de la población de producción junto al del laboratorio.
- **Observado:** El laboratorio juzga la regla sin filtros, en 37 monedas y sin límite de huecos; el bot opera ~20 % de esas señales, en 10 monedas, con régimen, y elige por orden de llegada.
- **Causa raíz:** Los filtros de entrada se añadieron al bot a lo largo de noviembre (13/11 régimen, CP-M14 funding, 02/12 mercados del piloto) sin llevarlos a laboratorio.simular; la función de producción (bot.evaluar) depende del libro en vivo y no tiene versión histórica.
- **Impacto técnico:** Las métricas de validación (t, DSR, PBO, IC del laboratorio) no describen la estrategia operada; CP-A07 (desviación frente al IC del laboratorio) compara poblaciones distintas.
- **Impacto financiero:** Sin impacto directo en simulado. En real, la expectativa calculada no sería la de las operaciones abiertas: la diferencia medida aquí va de −0,03 a +0,1 R por operación según el filtro, del mismo orden que la ventaja buscada.
- **Impacto operativo:** Decisiones (activar, archivar, promover) con evidencia de otra población.
- **Solución:** Añadir a laboratorio.simular los filtros reproducibles con datos históricos (régimen, funding_contra, volatilidad extrema de 1 h, lista de mercados del piloto) como opción, y publicar en estrategia_elegida.json el veredicto de la población 'como se opera' junto al de la regla sin filtros; exigir el primero para promocionar. Pasar cartera_produccion con 3 huecos al veredicto (no solo informativo).
- **Alternativas:** Quitar del bot los filtros que el laboratorio no valida (régimen, volatilidad extrema) hasta que se validen como ablación.
- **Efectos secundarios:** Cambia la huella de laboratorio.py y validacion.py; reduce n de la población juzgada (más difícil superar el listón).
- **Dependencias:** A1-Q-001 (el laboratorio debe volver a terminar).
- **Complejidad:** media
- **Urgencia:** antes_de_real
- **Pruebas necesarias:** Prueba que compare, con datos sintéticos, que una señal vetada en vivo por régimen/funding/volatilidad/mercado también se excluye en la simulación del laboratorio con la opción activada.
- **Criterios de aceptación:** estrategia_elegida.json trae para cada estrategia operada un bloque 'poblacion_produccion' con n, R, IC y veredicto, y promocion.requisitos_apta lo usa.
- **Fuentes:** auditoria_integral_2026-12/auditor1/resultados/1A_backtest_resumen.json; auditoria_integral_2026-12/auditor1/scripts/1A_backtest.py
- **Revisión cruzada:**
  - A2: **discute**, propone P2 (confianza alta, reproducido: no). El defecto es real y el backtest que lo demuestra es técnicamente correcto (sin fugas; sesgo de supervivencia parcial: entre sus 214 monedas solo RNDR y MATIC terminan antes, faltan p. ej. OCEAN/AGIX/EOS/LUNA, lo que favorece a la estrategia y refuerza 'sin ventaja'). Lo dejo en P2 y no P1 porque hoy nada se promueve con ese veredicto (no hay estrategias promovidas y el real exige promocion.py + Roberto) y las dos poblaciones dan lo mismo en lo esencial: ninguna ventaja (t por días 0,29 frente a −0,27). La comparación vivo frente a IC del laboratorio (CP-A07, requisitos_apta) sí queda sesgada: urgencia antes_de_real.
  - A3: **discute**, propone P2 (confianza media, reproducido: no). Confirmo el defecto de diseño, pero bajaría a P2. Hoy las dos poblaciones dan ≈ 0 R con intervalos que se solapan casi del todo, así que la conclusión práctica (no hay ventaja) no cambia. El impacto aparecería si el laboratorio diera «supera» con la población amplia: entonces sí invalidaría la promoción (lo vigilaría como antes_de_real). Otro sesgo menor que A1 no comenta: la lista PILOTO se eligió el 02/12/2026 por el volumen de HL de ese día y se aplica a 2023-2026 (selección a posteriori). Con lab_piloto −0,004 frente a lab −0,012, el efecto es pequeño.

### A1-Q-003 · P2 · fuerza_4h tal como se opera no puede acumular evidencia: ~9,5 operaciones al año y el régimen de BTC la convierte en direccional

- **Auditor:** A1 · **categoría:** estrategia · **componente:** senales.m_fuerza + bot (régimen, mercados del piloto) + liga_politica (≥ 60 operaciones)
- **Severidad:** autor P2 → consolidada **P2** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** fuerza es una cartera de momentum transversal larga-corta (top 2 / bottom 2 de ~45 monedas cada 14 días). En simulado solo puede abrir en 10 mercados y solo a favor del régimen de BTC. Para abrir, una de las 10 debe estar entre las 2 primeras (alcista) o las 2 últimas (bajista) de ~40 en la vela de rebalanceo; y el régimen elimina el lado contrario, así que la cartera deja de ser neutral.
- **Ubicación:** senales.py:193-210; senales.py:242-267; motor.py:463-470; bot.py:1003-1010; bot.py:1031-1034; config.json:estados_estrategia
- **Evidencia:** Backtest propio 2023-01..2026-12 (resultados/1A_backtest_resumen.json → fuerza_4h.prod): 37 operaciones en 3,8 años (9,5/año), 33 rebalanceos, 81 % largos, 0 % de rebalanceos con largos y cortos (población del laboratorio: 71,7 %). El filtro de régimen baja el R en la población amplia de +0,128 (n 260) a +0,051 (n 139). En vivo (GET /api/operaciones y señales rechazadas): 0 señales de fuerza_4h desde el 03/12; el rebalanceo del 03/12 cayó a las 04:00 UTC, antes del despliegue de las 07:42; el siguiente es el 17/12.
- **Reproducción:** scripts/1A_backtest.py; claves fuerza_4h.prod (n, largos_pct, rebalanceos_con_ambos_lados_pct) y operaciones_por_ano.
- **Esperado:** Una estrategia en SIMULADO_VALIDACION produce muestra suficiente para juzgarla en un plazo razonable y opera la hipótesis que se validó (larga-corta).
- **Observado:** Con este ritmo, 30 fechas distintas (promocion.requisitos_apta) llevan ~3 años y 60 operaciones (liga) ~6 años; lo que se mediría sería una apuesta direccional en BTC/ETH/SOL…, no la cartera del laboratorio.
- **Causa raíz:** Se aplicaron a fuerza dos restricciones pensadas para estrategias direccionales de una moneda (régimen de BTC, lista de mercados del piloto) sin comprobar su efecto en una cartera transversal.
- **Impacto técnico:** El experimento en simulado de fuerza_4h no podrá concluir; sus pocas operaciones son de otra estrategia.
- **Impacto financiero:** Ninguno directo (simulado).
- **Impacto operativo:** Ocupa uno de los dos 'cupos' de validación sin producir información.
- **Solución:** Decidir explícitamente (Roberto) entre: (a) excluir fuerza del filtro de régimen (como ya se hacía con la cartera de funding) y medirla en sombra en todo el universo, o (b) archivarla. Si sigue, rebalancear en varias fases escalonadas (p. ej. 6 subcarteras desfasadas 14 velas) para que el resultado no dependa de la fase.
- **Alternativas:** Mantenerla, pero que el panel diga cuántos años tardará en tener muestra.
- **Efectos secundarios:** Quitar el régimen para fuerza cambia la huella de bot.py.
- **Dependencias:** A1-Q-004.
- **Complejidad:** baja
- **Urgencia:** proxima_fase
- **Pruebas necesarias:** Prueba de que una señal corta de fuerza en régimen alcista llega al plan cuando la excepción está activa.
- **Criterios de aceptación:** La documentación o el panel muestran el ritmo esperado de operaciones de fuerza_4h y su neutralidad (largos frente a cortos por rebalanceo).
- **Fuentes:** auditoria_integral_2026-12/auditor1/resultados/1A_backtest_resumen.json
- **Revisión cruzada:**
  - A2: **confirma**, propone P2 (confianza alta, reproducido: no). Bien demostrado. El 03/12 el despliegue (07:42 UTC) llegó después del rebalanceo de las 04:00: coherente con 0 señales operables en vivo.
  - A3: **confirma**, propone P2 (confianza media, reproducido: no). Aritmética de potencia correcta. El panel de la liga muestra «acumulando» sin fecha esperada: el usuario no ve que tardará años (lo meto en A3-U-024).

### A1-Q-005 · P2 · El supuesto intrabar «peor» con velas de 4 h penaliza ~0,075 R por operación las salidas con sin pérdidas y cobro parcial; el estudio de salidas del laboratorio exagera la ventaja de «solo stop + tiempo»

- **Auditor:** A1 · **categoría:** validacion · **componente:** estrategia.SimSalida (politica_intrabar='peor') usada con velas de 4 h por laboratorio.simular_entrada y laboratorio.estudio_salidas
- **Severidad:** autor P2 → consolidada **P2** · **confianza:** media · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** Con velas de 4 h, si en la misma vela se alcanza 1 R (paso a sin pérdidas) o el objetivo 1 y después el precio vuelve, SimSalida cuenta el stop recién movido. En una vela de 4 h esto pasa a menudo y no refleja la gestión en vivo (sin pérdidas inmediato, stop dinámico al cierre de 4 h). Además ruptura hereda breakeven_tras_r = 1,0 del bloque global 'salida', antes de su objetivo 1 (1,5 R).
- **Ubicación:** estrategia.py:196-245; laboratorio.py:213-239; laboratorio.py:424-452
- **Evidencia:** Mismas 2 901 entradas de ruptura_4h (población del laboratorio, 2023-2026): salida actual con 4 h y 'peor' −0,012 R; con 4 h y 'favorable' +0,068; con velas de 15 min y la lógica del gestor +0,063 (IC −0,05..+0,17). 'Solo stop + tiempo': +0,121 (4 h) y +0,128 (15 min). Diferencia tiempo − actual: +0,138 R (t por días 3,65; IC +0,05..+0,24) con 4 h, y +0,064 R (t 1,93; IC −0,01..+0,15) con 15 min. Población de producción: +0,164 frente a +0,095 (IC −0,01..+0,20). El laboratorio del 29/11 (estudio_salidas) dio +0,18 R de diferencia con IC −0,23..−0,13. Resultados: resultados/1A_salidas_15m_lab.json y _prod.json.
- **Reproducción:** python scripts/1A_salidas_15m.py <copia> <agg> <velas_15m> <funding> resultados/1A_bt_ruptura_lab.csv salida.json
- **Esperado:** Las salidas que dependen del orden de los extremos dentro de la vela se simulan con velas más finas (las de 1 h que el laboratorio ya descarga, o las de 15 min) o se informa la horquilla peor/favorable.
- **Observado:** El laboratorio solo usa 'peor' con 4 h para decidir; el sesgo (~0,075 R) es del orden del listón de ventaja y afecta a todas las estrategias con parcial o sin pérdidas (ruptura, retroceso, reversión, funding).
- **Causa raíz:** Política conservadora elegida para no sobreestimar, aplicada a una resolución en la que el orden intrabar importa en ~10 % de las operaciones.
- **Impacto técnico:** Veredictos sesgados a la baja para salidas con sin pérdidas; la conclusión 'solo tiempo + stop rinde más' (estudio de la fase 5) es en parte un artefacto: con 15 min la diferencia ya no es significativa.
- **Impacto financiero:** Ninguno directo. Si Roberto cambiara la salida de ruptura por ese estudio, lo haría con una ventaja medida 2 veces mayor que la real.
- **Impacto operativo:** Ninguno.
- **Solución:** Simular la salida con velas de 1 h dentro de cada vela de 4 h (el laboratorio ya tiene esas velas) o con 15 min de la historia externa; mantener 'peor' solo dentro de la vela fina. Dar a ruptura su propio breakeven_tras_r (≥ tp1_r) o probarlo en la rejilla.
- **Alternativas:** Publicar siempre el par 'peor'/'favorable' y no decidir con la diferencia si cambia de signo o de significación.
- **Efectos secundarios:** Cambia la huella del laboratorio y probablemente los veredictos de las estrategias con parcial.
- **Dependencias:** A1-Q-001.
- **Complejidad:** media
- **Urgencia:** proxima_fase
- **Pruebas necesarias:** Prueba con una serie sintética en la que el orden de los extremos dentro de la vela de 4 h sea conocido por las velas finas: el resultado con velas finas debe coincidir con el exacto.
- **Criterios de aceptación:** estudio_salidas y el veredicto se calculan con resolución ≤ 1 h; la diferencia entre 'peor' y 'favorable' baja de 0,02 R.
- **Fuentes:** auditoria_integral_2026-12/auditor1/resultados/1A_salidas_15m_lab.json; auditoria_integral_2026-12/auditor1/resultados/1A_salidas_15m_prod.json; auditoria_integral_2026-12/auditor1/scripts/1A_salidas_15m.py
- **Revisión cruzada:**
  - A2: **confirma**, propone P2 (confianza media, reproducido: no). Importante para el estudio de salidas del laboratorio (CP-V04): su conclusión 'solo tiempo + stop rinde más' (+0,18 R en ruptura) se debilita mucho con 15 min (t 1,93, IC que cruza 0). El sesgo es conservador: no infla ninguna rentabilidad.
  - A3: **confirma**, propone P2 (confianza media, reproducido: no). Hallazgo importante para el estudio de salidas del 29/11: la ventaja de «solo tiempo + stop» no supera sus criterios con 15 min (t 1,93).

### A1-Q-006 · P2 · Ni ruptura_4h ni fuerza_4h tienen ventaja demostrada en un backtest independiente de 3,9 años; la cartera del piloto rinde un 1,5 % anual con un 25 % de caída

- **Auditor:** A1 · **categoría:** estrategia · **componente:** ruptura_4h y fuerza_4h (SIMULADO_VALIDACION)
- **Severidad:** autor P2 → consolidada **P2** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** Hipótesis fijadas antes de ejecutar (H1-H4: R medio > 0 en la población de producción y en la del laboratorio). Ninguna se rechaza tras Holm. Coincide con los veredictos no_supera del propio laboratorio (29/11). No es un defecto de código: es la conclusión cuantitativa que debe acompañar a cualquier decisión sobre estas estrategias.
- **Ubicación:** senales.py:137-150; senales.py:193-210; config.json:estados_estrategia; estrategia_elegida.json:resultados
- **Evidencia:** resultados/1A_backtest_resumen.json: ruptura prod +0,017 R (n 586, IC −0,11..+0,14, p 0,39); ruptura lab −0,012 (n 2 901, IC −0,11..+0,08); fuerza prod +0,34 (n 37, IC −0,26..+0,98, p 0,15); fuerza lab +0,13 (n 260, IC −0,09..+0,37, p 0,13); Holm: 0,77 / 0,77 / 0,54 / 0,54. Walk-forward de ruptura: −0,010 (lab) y −0,051 (prod). Cartera prod conjunta con 1 %: +5,7 % en 3,8 años (CAGR 1,5 %), caída 24,8 %, Sharpe 0,17; mantener BTC +148 % (CAGR 26 %, caída 66 %); BTC > EMA200 +155 % (caída 33 %). Monte Carlo (1 %): P(perder en un año) 39 %, P(racha de 10 pérdidas en un año) 37 %.
- **Reproducción:** scripts/1A_prep_datos.py y scripts/1A_backtest.py (ver cabecera).
- **Esperado:** Una estrategia que opera con dinero (aunque sea ficticio) como 'validación' tiene una hipótesis de ventaja con evidencia previa, o se presenta explícitamente como experimento sin ventaja conocida.
- **Observado:** Operan dos estrategias con veredicto no_supera y sin ventaja en un backtest independiente; la de fuerza, además, sin muestra posible (A1-Q-003).
- **Causa raíz:** Búsqueda de reglas técnicas clásicas (ruptura, fuerza relativa) en cripto de 4 h con costes del 0,1-0,2 % ida y vuelta: la ventaja bruta, si existe, es del orden de los costes (lado al azar −0,10 R; regla +0,0 R).
- **Impacto técnico:** Ninguno en el código.
- **Impacto financiero:** En real, con lo medido, la esperanza sería ≈ 0 menos costes no modelados; no hay base para pasar a real.
- **Impacto operativo:** El simulado mide la ejecución (útil), no una ventaja.
- **Solución:** Mantenerlo como experimento de ejecución y decirlo así en el panel; no tomar el resultado del simulado como evidencia de rentabilidad sin superar un contraste prerregistrado con la población de producción (A1-Q-002).
- **Alternativas:** Archivar ambas y dedicar el simulado a medir ejecución con una regla trivial controlada (p. ej. 'BTC > EMA200').
- **Efectos secundarios:** Ninguno.
- **Dependencias:** A1-Q-002.
- **Complejidad:** baja
- **Urgencia:** antes_de_real
- **Pruebas necesarias:** Ninguna de código.
- **Criterios de aceptación:** Cualquier propuesta de pasar ruptura o fuerza a real cita un contraste prerregistrado con IC inferior > 0 en la población de producción.
- **Fuentes:** auditoria_integral_2026-12/auditor1/resultados/1A_backtest_resumen.json
- **Revisión cruzada:**
  - A2: **confirma**, propone P2 (confianza alta, reproducido: sí). Conclusión, no defecto de código, pero es la prueba independiente que coincide con los no_supera del laboratorio. 'Reproducido' se refiere a las cifras recalculadas desde sus CSV, no a una re-ejecución completa.
  - A3: **confirma**, propone P2 (confianza media, reproducido: sí). Supuestos estadísticos correctos: unidad = día, bootstrap por bloques de 10 días, Holm sobre 5 hipótesis fijadas antes. El funding es el de Binance (8 h) y no el de HL (1 h, otro tope y base). Es una limitación declarada, de efecto pequeño con stops del 2-12 %. La cartera supone riesgo fijo y solo lo realizado (lo dicen).

### A1-Q-010 · P2 · El carry en vivo no prueba el carry validado: exige un funding de ≥ 124 %/año (no del 20 %) y cierra a los 14 días; el +12,7 %/año del laboratorio está anualizado sobre los días invertidos

- **Auditor:** A1 · **categoría:** estrategia · **componente:** carry/logica.py (CRITERIO_NETO, oportunidades, evaluar_salida) frente a laboratorio.carry_realista
- **Severidad:** autor P2 → consolidada **P2** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3 · **grupo:** G09 Carry: listón real ≈124 %/año frente a 20 % mostrado
- **Origen:** fase1
- **Descripción:** El laboratorio (carry_realista, la hipótesis prerregistrada con umbral del 20 %) entra con un funding medio de 24 h ≥ 20 %/año y sale cuando baja de la mitad, sin tiempo máximo. El carry en vivo exige además CRITERIO_NETO (P06-T03): funding × 72 h − costes ×2 − 0,3 % de base − 0,1 % > 0. Con los costes por defecto (0,31 % de ida y vuelta), eso equivale a un funding esperado ≥ 124,1 %/año (logica.funding_minimo_neto_anual_pct). Además cierra a las 336 h. Son dos estrategias distintas: la que se valida no es la que se opera. Por otro lado, la 'rentab_anual_capital_pct' del laboratorio divide por los días con posición abierta, no por los días de calendario: no es una rentabilidad anual de la cuenta. veredicto._carry usa esa cifra del holdout para decidir 'cambiar_de_rumbo' y veredicto._capital_necesario la usa como rentabilidad anual para calcular el capital necesario para 300-400 €/mes: al ser por día invertido, ese capital sale subestimado.
- **Ubicación:** carry/logica.py:35-50; carry/logica.py:78-93; carry/logica.py:189-199; carry/logica.py:249-250; laboratorio.py:569-640; veredicto.py:_carry; veredicto.py:_capital_necesario
- **Evidencia:** Calculado con la copia: coste_ida_vuelta_pct 0,31; funding_minimo_neto_anual_pct 124,1; neto adverso a 72 h −0,86 % con 20 %/año, −0,20 % con 100 % y +0,21 % con 150 %. GET /api/carry (10/12): 0 operaciones desde el 19/11; funding anualizado BTC 4,6 %, ETH 2,1 %, HYPE 8,6 %, SOL 1,1 %, ZEC 7,5 %. CRITERIO_NETO prevé archivar el carry si en 3 meses no hay entradas: con este umbral es lo esperable [H].
- **Reproducción:** python -I -c 'from carry import logica as L; print(L.funding_minimo_neto_anual_pct())' en la copia.
- **Esperado:** La regla operada en simulado es la validada (o se valida la regla operada), y la rentabilidad anual del laboratorio se expresa sobre el calendario (con el tiempo sin posición).
- **Observado:** El laboratorio juzga un carry a 20 %/año; el vivo solo entraría a ≥ 124 %/año durante como mucho 14 días; ninguno de los dos produce evidencia del otro.
- **Causa raíz:** P06-T03 añadió un criterio de beneficio neto a 72 h (prudente) sin trasladarlo al laboratorio ni al preregistro; la métrica anual del laboratorio se definió por día invertido.
- **Impacto técnico:** El experimento en vivo no puede acumular los 30 cierres de REQUISITOS_CARRY; el preregistro (que se juzga con el laboratorio) no dice nada del carry operado.
- **Impacto financiero:** Ninguno directo; riesgo de archivar (o promover) el carry por un experimento que no mide lo que se cree.
- **Impacto operativo:** Lo que CLAUDE.md llama 'lo más sólido en investigación' está parado sin generar información.
- **Solución:** Decisión de Roberto: (a) llevar CRITERIO_NETO y horas_max al laboratorio (carry_realista con horizonte 72 h y salida a 14 días) para validar lo que se opera, o (b) medir en vivo, en sombra, la regla del laboratorio (20 %/año, sin neto a 72 h) en paralelo a la cuenta ficticia. En los dos casos, publicar la rentabilidad del laboratorio sobre días de calendario además de por día invertido.
- **Alternativas:** Bajar horizonte_neto_h a la duración media de los cierres del laboratorio (la evidencia dirá cuántas horas de funding son 'seguras').
- **Efectos secundarios:** Ninguno en la cuenta principal (el carry está en CONFIG_SIN_EFECTO y tiene su cuenta).
- **Dependencias:** A1-Q-001 (el laboratorio debe volver a terminar).
- **Complejidad:** media
- **Urgencia:** proxima_fase
- **Pruebas necesarias:** Prueba que compare la regla de entrada del laboratorio con la del vivo con las mismas tasas.
- **Criterios de aceptación:** Una sola definición de carry (o dos, declaradas) con su veredicto y su rentabilidad sobre calendario.
- **Revisión cruzada:**
  - A2: **confirma**, propone P2 (confianza alta, reproducido: sí). Bien demostrado: la estrategia del carry en vivo no es la validada, y con este umbral la prueba en vivo no acumulará cierres.
  - A3: **confirma**, propone P2 (confianza media, reproducido: no). Es un problema también de PRODUCTO: el panel del carry muestra el listón del 20 %/año (el del laboratorio) y «esperando». Lo que bloquea de verdad es el criterio neto (~124 %/año), y eso no se ve. El usuario cree que falta poco y en realidad es casi inalcanzable (lo meto en A3-U-024).

### A2-E-002 · P2 · Una orden propia ejecutada o colocada justo antes de un corte no se adopta al reiniciar: se toma por «otra instancia», congela el mercado toda la operación, duplica el stop y, en una ampliación, deja parte de la posición sin stop

- **Auditor:** A2 · **categoría:** persistencia · **componente:** gestor.Gestor.conciliar / _cancelar_huerfanas / conciliar() puro / ampliar
- **Severidad:** autor P2 → consolidada **P2** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** Ejecutor.enviar registra 'orden_enviada' (con su cloid) en el ledger ANTES de enviar, pero la operación solo anota la orden en op['ordenes'] y la guarda en estado.json DESPUÉS de recibir la respuesta. Si el proceso muere en esa ventana, al reiniciar la conciliación pura clasifica la orden por op['ordenes'] (no la encuentra) y la manda a 'ordenes_externas'. _cancelar_huerfanas sí la reconoce como propia por el ledger, pero como su operación sigue abierta la devuelve al 'resto' sin adoptarla. Resultado: congelación 'divergencia' que solo se levanta cuando la operación desaparece (gestor.py:389), aviso «¿hay otra instancia del bot?», y gestionar() deja de mover el stop (gestor.py:1232: moneda congelada -> return). Con un stop: se pone un SEGUNDO stop. Con una ampliación: la cuenta crece (tam_mayor) y no se explica con los fills de la orden 'ampliacion' que consta en el ledger, así que la parte añadida queda sin stop.
- **Ubicación:** gestor.py:126-176; gestor.py:233-250; gestor.py:278-390; gestor.py:1175-1190; gestor.py:1370-1440
- **Evidencia:** auditor2/scripts/2A_reinicios.py -> resultados/2A_reinicios.json (R4) y resultados/2A_reinicios_extra.json (R4b, R5c). R4: corte tras aceptarse el stop y antes de guardar -> tras reiniciar hay 2 stops de 0,05 sobre una posición de 0,05, ETH congelado ('hay órdenes desconocidas en un mercado con posición del bot') y aviso de CLOID desconocido. R4b: 10 ciclos más con el precio +2,49 R: la congelación sigue, en_breakeven False, stop sin mover. R5c: corte tras ejecutarse la IOC de Gestor.ampliar -> cuenta 0,075, op 0,05, stop 0,05 (0,025 sin stop), ETH congelado por divergencia tras 5 ciclos; ampliacion_intentada no persistida.
- **Reproducción:** python -B auditor2/scripts/2A_reinicios.py <copia_repo> R4 R5 ; python -B auditor2/scripts/2A_reinicios.py <copia_repo> extra
- **Esperado:** Al reiniciar, una orden cuyo cloid consta en 'orden_enviada' del ledger para una operación ABIERTA se adopta en op['ordenes'] con su rol (stop, tp, ampliación); un stop adoptado sustituye al que falta; una ampliación ejecutada se atribuye con sus fills (cloid conocido) y el stop se rehace al tamaño real.
- **Observado:** Congelación para toda la vida de la operación (sin trailing ni sin pérdidas), stop duplicado, aviso falso de otra instancia y, tras una ampliación cortada, un tercio de la posición sin stop.
- **Causa raíz:** Dos fuentes de verdad para la propiedad de las órdenes (op['ordenes'] en estado.json frente a 'orden_enviada' en el ledger) que solo se reconcilian para operaciones cerradas; el registro en el estado ocurre después del envío.
- **Impacto técnico:** Estado divergente persistente entre cuenta y registro hasta que la operación se cierre por su stop.
- **Impacto financiero:** No cuantificado. Pérdida de la gestión dinámica de esa operación; en la ampliación, la parte añadida (0,5× el tamaño inicial con la configuración vigente) sin stop.
- **Impacto operativo:** Aviso de 'otra instancia' engañoso; la persona no tiene una acción clara para descongelar.
- **Solución:** En _cancelar_huerfanas (o antes de la conciliación pura), si el cloid consta en el ledger para un trade_id ABIERTO, añadirlo a op['ordenes'] con su rol y estado consultado; si es un stop y op no tiene stop_cloid, adoptarlo como stop. En tam_mayor, intentar explicar el exceso con los fills de las órdenes 'ampliacion' del ledger de esa operación antes de congelar. Persistir 'ampliacion_intentada' (guardar) ANTES de enviar la ampliación.
- **Alternativas:** Registrar la orden en op['ordenes'] con estado 'enviando' y guardar estado.json antes de cada envío (como ya se hace con la operación en abrir()).
- **Efectos secundarios:** Más escrituras de estado.json por ciclo (una por orden).
- **Dependencias:** Ninguna.
- **Complejidad:** media
- **Urgencia:** proxima_fase
- **Pruebas necesarias:** Corte tras stop aceptado, tras TP aceptado, tras reemplazar_stop y tras ampliación; en todos, tras reiniciar: un solo stop del tamaño real, sin congelación ni aviso de otra instancia.
- **Criterios de aceptación:** Los escenarios R4, R4b y R5c de 2A_reinicios.py terminan sin congelación, con un único stop que cubre toda la posición.
- **Fuentes:** Código en 8c7a665; auditor2/resultados/2A_reinicios.json; auditor2/resultados/2A_reinicios_extra.json; https://nautilustrader.io/docs/latest/concepts/execution/reconciliation/ (consultada el 10/12/2026; al arrancar, una orden que el exchange reporta y que falta en la caché se crea como orden externa con su client_order_id; el estado local se alinea con el exchange o el arranque 'fails closed'); https://www.freqtrade.io/en/stable/exchanges/ (consultada el 10/12/2026; en Hyperliquid Freqtrade supone que 'posee' la cuenta y recomienda subcuentas y no operar a mano a la vez); https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/info-endpoint (consultada el 10/12/2026; orderStatus admite oid o cloid y devuelve el estado de la orden)
- **Revisión cruzada:**
  - A1: **confirma**, propone P2 (confianza media, reproducido: no). Efecto cuantitativo: con la moneda congelada, la operación pierde la gestión (trailing, sin pérdidas, tiempo máximo), igual que en A2-E-001. Ya no representa la estrategia validada. La ventana dura milisegundos y hace falta un corte justo en ella: la probabilidad es baja, pero el daño a la evidencia de esa operación es completo. Mantengo P2.
  - A3: **confirma**, propone P2 (confianza media, reproducido: no). En el panel, un mercado congelado aparece en «Necesita tu atención» («mercado congelado», inicio.js:27): este caso SÍ es visible, aunque el texto no dice que la orden era propia.

### A2-E-003 · P2 · La protección de estado.json dañado solo funciona una vez: el primer arranque lo renombra y se niega, el segundo arranca con el estado vacío

- **Auditor:** A2 · **categoría:** persistencia · **componente:** bot.cargar_estado_seguro / cargar_json / main
- **Severidad:** autor P2 → consolidada **P2** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** Si estado.json no se puede interpretar y no hay .bak válido, cargar_estado_seguro lo mueve a estado.json.danado-<marca> y lanza EstadoDanado (salida 3: el lanzador no reinicia). Pero al volver a lanzar el bot (INICIAR.bat, o el servicio tras un reinicio del equipo), estado.json ya no existe y cargar_json devuelve {} sin error: el bot arranca a ciegas, justo lo que la protección quería evitar. Las posiciones del bot pasan a 'externas' (no las gestiona: ni tiempo máximo ni trailing) y las comprobaciones de riesgo agregado dejan de contarlas. Además, el estado.json del repositorio (copia del 02/12/2026 12:01) es JSON inválido: le falta la llave de cierre final. No hay .bak en el repositorio.
- **Ubicación:** bot.py:134-169; bot.py:2625-2631; despliegue/iniciar_windows.ps1:191-205
- **Evidencia:** auditor2/resultados/2A_reinicios.json, R7: c) 'EstadoDanado (no arranca)'; d) segundo arranque -> {'arranca': True, 'posiciones': None}, solo queda estado.json.danado-*. e) estado.json del repositorio: 'INVÁLIDO: Expecting ',' delimiter: line 14172 column 1 (char 198249)'; termina en '"desviaciones_lab": {}\r\n' sin '}'. No se sabe si el archivo vivo del PC está así o si es un defecto de la copia (no se puede comprobar desde aquí).
- **Reproducción:** python -B auditor2/scripts/2A_reinicios.py <copia_repo> R7
- **Esperado:** Mientras exista un estado.json.danado-* sin resolver y no haya estado válido, cada arranque se niega con el mismo mensaje hasta que una persona lo resuelva de forma explícita.
- **Observado:** El segundo arranque continúa con estado vacío.
- **Causa raíz:** El marcador del problema es la existencia del archivo dañado, y la acción de protección (renombrarlo) borra ese marcador; la ausencia de estado.json se trata igual que una instalación nueva.
- **Impacto técnico:** Arranque sin registro de operaciones propias, cloids_propios, saldo_maximo ni agenda.
- **Impacto financiero:** No cuantificado. En simulado, las posiciones abiertas siguen con su stop en papel.json, pero sin gestión y fuera de los límites de riesgo agregado del bot; en real, lo mismo con dinero.
- **Impacto operativo:** Una persona que relanza el bot tras ver 'NO ARRANCO' obtiene un bot que parece sano.
- **Solución:** Antes de cargar, si existe algún estado.json.danado-* más nuevo que el último estado válido (o una marca 'estado_danado.flag'), negarse hasta que se borre a mano la marca; o no renombrar el original (copiarlo) para que el siguiente arranque vuelva a fallar. Escribir estado.json con fsync antes de os.replace y el .bak con escritura atómica.
- **Alternativas:** Reconstruir las operaciones abiertas desde el ledger (Ledger.operaciones) cuando falta el estado y la cuenta tiene posiciones.
- **Efectos secundarios:** Una instalación nueva necesitará distinguir 'nunca hubo estado' de 'el estado se perdió' (p. ej. con el ledger no vacío).
- **Dependencias:** Ninguna.
- **Complejidad:** baja
- **Urgencia:** proxima_fase
- **Pruebas necesarias:** Dos arranques seguidos con estado.json dañado y sin .bak: los dos deben negarse.
- **Criterios de aceptación:** R7 d) termina en EstadoDanado.
- **Fuentes:** Código en 8c7a665; auditor2/resultados/2A_reinicios.json; https://nautilustrader.io/docs/latest/concepts/execution/reconciliation/ (consultada el 10/12/2026; 'aligns to that report within reconciliation tolerances or fails closed'; 'missing reports do not mean flat')
- **Revisión cruzada:**
  - A1: **confirma**, propone P2 (confianza alta, reproducido: sí). Efecto cuantitativo: si arranca a ciegas, las posiciones del bot pasan a «externas», no cuentan en el riesgo agregado (3 % / 3 posiciones) y se pueden abrir otras encima. La réplica del piloto y las métricas de riesgo quedarían falseadas. Mantengo P2.
  - A3: **confirma**, propone P2 (confianza alta, reproducido: sí). El Taller dice «registro: ok — Sin líneas dañadas», pero solo revisa el ledger. Un estado.json dañado no tiene comprobación propia en el Taller.

### A2-E-004 · P2 · El ledger no repara una última línea cortada: el siguiente evento se pega a ella y también se pierde

- **Auditor:** A2 · **categoría:** persistencia · **componente:** ledger.Ledger.registrar
- **Severidad:** autor P2 → consolidada **P2** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** registrar() abre ledger.jsonl en modo 'a' y escribe 'linea + \n' con fsync, sin comprobar que el archivo termine en salto de línea. Si una escritura anterior quedó a medias (corte de luz, os._exit del vigilante de cuelgue desde otro hilo, disco lleno), el evento nuevo se concatena a la línea rota y leer() descarta la línea entera como 'JSON corrupto': se pierde también el evento bueno. El ledger es la verdad contable (fills, funding, cierres).
- **Ubicación:** ledger.py:157-190; ledger.py:209-234
- **Evidencia:** auditor2/resultados/2A_reinicios.json, R9: tras una línea cortada se registra un 'fill' (id 48625f9efe48); leer() solo devuelve el primer evento y marca la línea 2 como 'JSON corrupto'; nuevo_se_lee False.
- **Reproducción:** python -B auditor2/scripts/2A_reinicios.py <copia_repo> R9
- **Esperado:** El evento nuevo queda en su propia línea y se lee; la línea rota queda aislada y señalada.
- **Observado:** El evento nuevo es ilegible.
- **Causa raíz:** Escritura append sin comprobación de frontera de registro.
- **Impacto técnico:** Pérdida silenciosa (solo aparece como 'problema' en leer()) de un evento contable por cada corte a mitad de escritura.
- **Impacto financiero:** No cuantificado; un fill o un cierre perdido altera PnL, R y evidencia de promoción reconstruidos desde el ledger.
- **Impacto operativo:** El taller o el panel pueden mostrar una línea corrupta sin indicar que el evento siguiente también se perdió.
- **Solución:** En registrar(), bajo el bloqueo: si el archivo existe y su último byte no es '\n', escribir '\n' antes del evento (o hacerlo una vez al abrir el Ledger y avisar).
- **Alternativas:** Prefijar cada línea con '\n' y tolerar líneas vacías (leer() ya las salta).
- **Efectos secundarios:** Ninguno relevante.
- **Dependencias:** Ninguna.
- **Complejidad:** baja
- **Urgencia:** proxima_fase
- **Pruebas necesarias:** Prueba de R9: tras una línea cortada, el evento siguiente se lee.
- **Criterios de aceptación:** R9 da nuevo_se_lee True y un solo problema (la línea cortada).
- **Fuentes:** Código en 8c7a665; auditor2/resultados/2A_reinicios.json
- **Revisión cruzada:**
  - A1: **confirma**, propone P2 (confianza alta, reproducido: sí). Efecto cuantitativo directo: el evento perdido puede ser un fill, un funding o un cierre. ledger.operaciones() recalcula el PnL con fills, así que una operación perdería comisiones o tamaño de salida sin aviso visible en las métricas (solo en 'problemas' de leer()). Es la verdad contable: P2 correcto.
  - A3: **confirma**, propone P2 (confianza media, reproducido: no). El ledger es la verdad contable: el Taller («Sin líneas dañadas») sí detectaría la línea pegada después.

### A2-E-005 · P2 · La rotación del ledger usa os.replace sin reintentos: en Windows, con el panel leyendo, registrar() lanza PermissionError en mitad del flujo de órdenes

- **Auditor:** A2 · **categoría:** persistencia · **componente:** ledger.Ledger._rotar_si_hace_falta
- **Severidad:** autor P2 → consolidada **P2** · **confianza:** media · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Decisión del coordinador:** Coordinador: se mantiene P2 (A1 propone P3): el PC de producción es Windows y el mismo WinError 5 ya ocurrió el 05/12 con aprendizaje.json.
- **Descripción:** Cuando ledger.jsonl pasa de max_bytes (20 MB), la rotación se hace dentro de registrar() con os.replace directo, no con compat.reemplazar (que existe justo para el WinError 5 cuando otro proceso tiene el archivo abierto; el panel lee el ledger). Si falla, la excepción sale de registrar(). Si ocurre en 'orden_estado' (después de ex.order), Ejecutor.enviar lanza y el llamador pierde el resultado de una orden que SÍ se envió (mismo efecto que A2-E-002 sin caída del proceso). Si ocurre en 'orden_enviada', la orden no se envía y salta una excepción en abrir()/cerrar().
- **Ubicación:** ledger.py:177-199; ejecucion.py:285-320; compat.py:14-28
- **Evidencia:** auditor2/resultados/2A_reinicios.json, R10: con max_bytes reducido y os.replace lanzando PermissionError(13), registrar('orden_estado') lanza 'PermissionError dentro de registrar()' y el evento no queda en el ledger. Frecuencia estimada: el ledger del repositorio pesa 4,75 MB tras ~1 mes, así que la rotación toca cada ~4 meses; solo falla si en ese instante otro proceso tiene el archivo abierto (no medido).
- **Reproducción:** python -B auditor2/scripts/2A_reinicios.py <copia_repo> R10
- **Esperado:** La rotación reintenta como compat.reemplazar y, si aun así falla, se aplaza (se sigue escribiendo en el archivo actual) sin lanzar.
- **Observado:** Excepción dentro de registrar().
- **Causa raíz:** compat.reemplazar se aplicó a los JSON de estado (05/12/2026) pero no a la rotación del ledger.
- **Impacto técnico:** Excepción en un punto arbitrario del ciclo de una orden.
- **Impacto financiero:** Indirecto y raro: resultado de orden perdido (congelación o stop duplicado).
- **Impacto operativo:** Error difícil de diagnosticar porque depende del panel y del tamaño del archivo.
- **Solución:** Usar compat.reemplazar en _rotar_si_hace_falta y capturar el fallo final (aplazar la rotación con un aviso).
- **Alternativas:** Rotar fuera de registrar() (al arrancar o en un hilo de mantenimiento).
- **Efectos secundarios:** El archivo puede pasar algo de 20 MB.
- **Dependencias:** Ninguna.
- **Complejidad:** baja
- **Urgencia:** proxima_fase
- **Pruebas necesarias:** R10: con PermissionError en la rotación, registrar() no lanza y el evento queda escrito.
- **Criterios de aceptación:** R10 da orden_estado_en_ledger True.
- **Fuentes:** Código en 8c7a665; CLAUDE.md, sección del 05/12/2026 sobre WinError 5; auditor2/resultados/2A_reinicios.json
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza media, reproducido: sí). El mecanismo está confirmado, pero hace falta que coincidan una rotación (cada ~4 meses) y una lectura del panel en ese milisegundo. compat.leer_json ya reduce el tiempo que el panel tiene el archivo abierto, aunque el panel lee el ledger por otra vía, que no comprobé. Propongo P3 por probabilidad, salvo que A2 tenga una medición de cuánto tiempo mantiene el panel abierto el ledger.
  - A3: **confirma**, propone P2 (confianza media, reproducido: no). Frecuencia baja (rotación cada ~4 meses), pero cae en mitad del flujo de órdenes. P2 razonable.

### A2-E-008 · P2 · Un corte de red de ~75 s activa una parada experimental PERSISTENTE de todas las entradas en simulado, que no se levanta al volver la red

- **Auditor:** A2 · **categoría:** observabilidad · **componente:** parada_experimental.motivos / bot._parada_experimental / ejecucion.Ejecutor._fallo / papel.user_state
- **Severidad:** autor P2 → consolidada **P2** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3 · **grupo:** G03 Parada experimental por corte de red sin salida ni aviso
- **Origen:** fase1
- **Descripción:** Ejecutor.degradado salta con 5 errores seguidos (riesgo.errores_seguidos_para_degradar). En simulado, leer la cuenta llama a papel.user_state, que pide all_mids a la API pública: con la red o la API caídas, 5 ciclos de 15 s bastan. Cualquier 'degradado' se convierte en el motivo 'error' de la parada experimental, que se escribe en el ledger y bloquea TODAS las entradas (bot.py:1003), también en simulado, hasta que una persona envíe /revisarparada CONFIRMAR-REVISION. La ejecución se recupera sola tras 3 lecturas buenas, pero la parada no. La parada persistente se diseñó (P08-T03) para límites de pérdida y divergencias; tratar un corte de red breve igual contradice la regla de Roberto de que nada impida operar en simulado.
- **Ubicación:** parada_experimental.py:19-35; bot.py:667-689; bot.py:1003-1004; ejecucion.py:185-203; gestor.py:213-221; papel.py:593-596
- **Evidencia:** auditor2/scripts/2A_parada_por_degradado.py -> resultados/2A_parada_por_degradado.json: tras 5 lecturas 502, degradado; tras 3 lecturas buenas, degradado None; parada_activa_tras_recuperarse True, motivo 'error operativo: 5 errores seguidos con el exchange: lectura de la cuenta: 502 Bad Gateway'. El ledger del repositorio (hasta el 02/12) no tiene ninguna parada.
- **Reproducción:** python -B auditor2/scripts/2A_parada_por_degradado.py <copia_repo>
- **Esperado:** Un estado degradado transitorio bloquea entradas mientras dura (como ya hace bloqueos_entrada) y la parada persistente solo salta si la degradación se prolonga o se repite (p. ej. > N minutos o > M veces al día), o solo en real.
- **Observado:** Bloqueo indefinido de entradas en simulado tras un corte breve.
- **Causa raíz:** Se reutiliza 'ej.degradado' (umbral pensado para bloquear entradas mientras dura) como disparador de una parada que exige revisión humana.
- **Impacto técnico:** El bot sigue en marcha y 'sano' (la ejecución ya no está degradada) pero no abre nada.
- **Impacto financiero:** Ninguno directo; pérdida de evidencia en simulado mientras nadie revise.
- **Impacto operativo:** Sin Telegram configurado (pendiente de Roberto), el aviso solo queda en el log, el taller y el panel.
- **Solución:** Para el motivo 'error', exigir duración mínima o repetición (p. ej. degradado > 15 min) o limitarlo a modo real; mantener el bloqueo temporal actual de bloqueos_entrada para el resto.
- **Alternativas:** Que la parada por 'error' se levante sola tras X horas sin errores en simulado, dejando constancia en el ledger.
- **Efectos secundarios:** En real conviene mantener la regla estricta.
- **Dependencias:** Decisión de Roberto (P08-T03 es una regla suya).
- **Complejidad:** baja
- **Urgencia:** proxima_fase
- **Pruebas necesarias:** Corte de 5 ciclos en simulado: no queda parada persistente; degradación de 30 min: sí.
- **Criterios de aceptación:** 2A_parada_por_degradado.py da parada_activa_tras_recuperarse False en simulado.
- **Fuentes:** Código en 8c7a665; CLAUDE.md (regla de que el bot siga operando, fase 1 del plan); auditor2/resultados/2A_parada_por_degradado.json
- **Revisión cruzada:**
  - A1: **confirma**, propone P2 (confianza alta, reproducido: sí). Es el hallazgo de A2 con más efecto sobre la evidencia: una parada silenciosa congela la acumulación de muestra de ruptura_4h y fuerza_4h, que ya es muy lenta (fuerza ~9,5 operaciones al año, A1-Q-003). Sin aviso visible (A3-U-003 y A3-U-005: el Taller no la vigila), puede durar días. Hoy no está activa. P2.
  - A3: **confirma**, propone P2 (confianza media, reproducido: no). P2 confirmado. La parte de producto (sin salida desde el panel) es el hallazgo nuevo A3-U-025. Hoy el Taller dice «incidentes: ok», así que no hay ninguna parada activa.
- **Autocorrección del autor:** Dos correcciones a mi A2-E-008. (1) Disparo menos frecuente de lo que dije: bot._parada_experimental solo se evalúa dentro de procesar_candidatas (bot.py:916), es decir, cuando hay propuestas tras un cierre de vela. Un corte de ~75 s solo activa la parada si la ejecución sigue 'degradada' (se recupera tras 3 lecturas buenas, ~45 s) justo cuando se procesan candidatas; además, sin red tampoco se descargan las velas que generan las candidatas. Es plausible sobre todo con errores de la API de lectura (502/429) en los cierres de 4 h, cuando el limitador ya frena, pero mi script lo reprodujo llamando a parada_experimental.motivos directamente, no con el bucle del bot. Bajo la confianza a media; …

### A2-E-014 · P2 · Con la parada experimental activa, el bot informa «operando» y «sin bloqueos»: la portada y el Taller dicen que las entradas están permitidas mientras se rechazan todas

- **Auditor:** A2 · **categoría:** observabilidad · **componente:** bot.bloqueos_entrada / bot.escribir_panel / panel (portada y Taller)
- **Severidad:** autor P2 → consolidada **P2** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 1 con evidencia suficiente · **grupo:** G03 Parada experimental por corte de red sin salida ni aviso (secundario)
- **Origen:** revision_cruzada
- **Decisión del coordinador:** Coordinador: verificado: la parada se aplica candidata a candidata (bot.py:1003-1004) y no entra en bloqueos_entrada, así que operando/bloqueos no la reflejan.
- **Descripción:** La parada experimental (P08-T03) no entra en bot.bloqueos_entrada(): se aplica candidata a candidata en procesar_candidatas (bot.py:1003-1004). Por eso self.bloqueos queda vacío y panel_datos.json publica operando = true y bloqueos = [] sin ningún campo de parada. La portada (bloqueAtencion) y la comprobación «Entradas permitidas» del Taller leen esos campos y dicen «Todo en orden · entradas permitidas», mientras TODAS las propuestas se rechazan con «parada experimental activa (revisión pendiente)». Solo lo delatan el contador genérico «Incidentes técnicos» del Taller y las fichas de Descartes una a una. Se suma a A2-E-008: un corte de red de ~75 s puede activar una parada persistente en simulado y nadie lo ve en la portada.
- **Ubicación:** bot.py:703-733; bot.py:910-915; bot.py:1001-1004; bot.py:1943; taller.py:218-229; panel_web/assets/js/vistas/inicio.js:211-222
- **Evidencia:** auditor2/scripts/A2_rc_parada_invisible.py (copia privada de 8c7a665, montaje de tests/test_parada_experimental.py, sin red) → auditor2/resultados/A2_rc_parada_invisible.json: parada_activa true; bloqueos_entrada []; motivos de la decisión ['parada experimental activa (revisión pendiente): error operativo: 5 errores seguidos…']; posiciones abiertas 0; panel_datos operando true, bloqueos [], ninguna clave con 'parada'.
- **Reproducción:** python auditor2/scripts/A2_rc_parada_invisible.py <copia_del_repo>
- **Esperado:** Con la parada activa, panel_datos dice operando = false (o un campo parada explícito) y la portada y el Taller avisan en rojo con el motivo y el comando /revisarparada.
- **Observado:** operando = true, bloqueos = [], portada «Todo en orden»; las entradas se rechazan en silencio.
- **Causa raíz:** La parada se añadió (P08-T03) como fallo por candidata para poder respetar estados_estrategia (bot.py:1001-1004) y no se conectó con bloqueos_entrada ni con los datos del panel; los consumidores del panel (A3-U-003, A3-U-005) solo miran bloqueos.
- **Impacto técnico:** Estado del bot mal publicado: la fuente de verdad de 'puede entrar' para el panel no incluye uno de los dos bloqueos globales.
- **Impacto financiero:** Ninguno directo en simulado (dinero ficticio). Pérdida de días de evidencia en simulado mientras nadie revisa la parada (sin cifra: depende de cuánto dure).
- **Impacto operativo:** Roberto puede pasar días creyendo que el bot está operando con normalidad. Con Telegram sin configurar (pendiente), el único aviso activo es el Alertador, que hoy no va a ningún sitio (A2-S-007).
- **Solución:** En bot.ciclo, tras calcular la parada (bot.py:916), si parada['activa'] añadir a self.bloqueos un motivo «parada experimental activa: <motivos> (envía /revisarparada …)», y publicar en panel_datos un bloque 'parada' {activa, desde, motivos}. La portada y el Taller ya pintan bloqueos: no hace falta tocar el front. Prueba: con la parada activa, panel_datos.operando es false y bloqueos la nombra.
- **Alternativas:** Solo publicar 'parada' en panel_datos y añadir una comprobación al Taller (sin tocar self.bloqueos) si se quiere que 'bloqueos' siga significando solo bloqueos duros.
- **Efectos secundarios:** Si la parada entra en self.bloqueos, procesar_candidatas podría dejar de evaluar y registrar las propuestas (y sus sombras) cuando hay bloqueos: comprobar que las sombras y el probador siguen recibiendo candidatas; si no, usar la alternativa. bot.py está en ARCHIVOS_CODIGO: cambia la huella.
- **Dependencias:** A2-E-008 (causa más probable de una parada en simulado), A3-U-003 y A3-U-005 (mismas vistas).
- **Complejidad:** baja
- **Urgencia:** proxima_fase
- **Pruebas necesarias:** Prueba en tests/test_parada_experimental.py: con la parada activa, escribir_panel publica operando false (o parada.activa true) y el Taller marca 'Entradas permitidas' en aviso/mal; las sombras se siguen registrando.
- **Criterios de aceptación:** Con una parada activa, la portada no dice «Todo en orden» y muestra el motivo y cómo revisarla; al revisarla vuelve a ok.
- **Fuentes:** bot.py (commit 8c7a665); tests/test_parada_experimental.py; auditor3/hallazgos_A3.jsonl (A3-U-003, A3-U-005)

### A2-S-001 · P2 · El panel no valida la cabecera Host: un ataque de DNS rebinding desde el navegador del PC llega como «local» y puede mandar comandos

- **Auditor:** A2 · **categoría:** seguridad · **componente:** panel.py (Manejador)
- **Severidad:** autor P2 → consolidada **P2** · **confianza:** media · **verificación:** evidencia_parcial
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** es_local() solo mira la IP (127.0.0.1) y la ausencia de cabeceras de túnel; _origen_valido() acepta Origin == http(s)://{Host} con el Host que manda el cliente; GET / entrega el X-Panel-Token a cualquiera que la pida. Ningún punto comprueba que Host sea 127.0.0.1/localhost. Una página de internet que haga rebinding de su dominio a 127.0.0.1 obtiene, desde el navegador de Roberto, una petición «local» con Host y Origin de su propio dominio: lee la página (y el token) y puede hacer POST.
- **Ubicación:** panel.py:1318-1321; panel.py:1323-1335; panel.py:1537-1547; panel.py:1548-1590; panel.py:1388-1392
- **Evidencia:** Copia local del panel en 127.0.0.1:18080 sin PANEL_PASSWORD (como hoy): con Host 'atacante.example:18080' GET / = 200 con token; GET /api/datos = 200 (209 595 bytes); POST /api/config (previsualizar) con token y Origin del atacante = 200; POST /api/comando /pausa = 202 (encolado en comandos_panel.json de la copia). Con PANEL_PASSWORD de prueba, el mismo Host sin credenciales recibe 401. Resultados: auditoria_integral_2026-12/auditor2/resultados/2B_seguridad_panel_sin_clave.txt y 2B_seguridad_panel_con_clave.txt; script auditoria_integral_2026-12/auditor2/scripts/2B_seguridad_panel.py. La parte del navegador (resolución DNS cambiante) NO se ha reproducido.
- **Reproducción:** Arrancar panel.py en una copia con panel.puerto 18080 y sin PANEL_PASSWORD; python 2B_seguridad_panel.py 18080
- **Esperado:** Peticiones con Host distinto de 127.0.0.1/localhost/::1 (y del nombre del túnel, si se configura) rechazadas con 400 antes de autorizar.
- **Observado:** Se aceptan como locales: lectura completa, token y comandos (/pausa, /cerrarbot, /aplicarconfig, /laboratorio, /investigacion), cambios de config de la lista blanca y restaurar copias.
- **Causa raíz:** Se confía en la IP de origen como prueba de que la petición viene de una pestaña local, y el control de Origin se compara con el Host que controla el atacante; falta una lista blanca de Host.
- **Impacto técnico:** Una web maliciosa visitada con el panel en marcha puede pausar el bot, reiniciarlo, lanzar laboratorio/investigación, previsualizar y guardar cambios de configuración dentro de la lista blanca (por ejemplo subir riesgo.riesgo_por_operacion_pct dentro de lo que valida configuracion.validar) o restaurar una copia.
- **Impacto financiero:** Hoy ninguno directo (dinero ficticio). En real, un cambio de riesgo o un /cerrarbot en mal momento podría costar dinero (sin cifra; los techos de riesgo.TECHOS_REAL lo acotan).
- **Impacto operativo:** Cambios hechos «desde este equipo» que Roberto no hizo; quedan en registro/cambios_config.jsonl como origen 'panel (este equipo)'.
- **Solución:** En _autorizado (antes de todo): rechazar con 400 si Host no está en {127.0.0.1:<puerto>, localhost:<puerto>, [::1]:<puerto>} más los nombres públicos configurados (panel.hosts_permitidos); y exigir Origin/Sec-Fetch-Site same-origin también en GET de la página que lleva el token. Poner PANEL_PASSWORD (pendiente 0) mitiga el rebinding porque el navegador no envía credenciales Basic al origen del atacante.
- **Alternativas:** Token por sesión en cookie SameSite=Strict en vez de meta en la página; servir el panel en un socket Unix o con un nombre de host aleatorio.
- **Efectos secundarios:** Si el túnel reescribe Host, hay que añadir su nombre a la lista; comprobar que cloudflared envía el Host público.
- **Dependencias:** A2-S-003 (contraseña del panel).
- **Complejidad:** baja
- **Urgencia:** antes_de_real
- **Pruebas necesarias:** Prueba unitaria con Host ajeno en GET / y POST /api/comando (esperar 400) y con Host local (200).
- **Criterios de aceptación:** Con Host ajeno: GET / y /api/* devuelven 400 y no contienen el token; POST rechazado; las pruebas existentes siguen pasando.
- **Fuentes:** https://github.com/nccgroup/singularity/wiki/Preventing-DNS-Rebinding-Attacks; https://owasp.org/www-project-web-security-testing-guide/latest/4-Web_Application_Security_Testing/07-Injection_Testing/17-Testing_for_Host_Header_Injection [10/12/2026: redirige a wstg.owasp.org, que el proxy de la sesión bloquea; no abierta]; https://developer.chrome.com/blog/local-network-access (solo el resumen del buscador: la página no se pudo abrir desde esta sesión); https://docs.gitlab.com/user/application_security/api_security_testing/checks/dns_rebinding_check/; https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html (consultada el 10/12/2026; verificar el origen con cabeceras estándar, Fetch Metadata (Sec-Fetch-Site) y cuidado al fiarse de Host/X-Forwarded-Host)
- **Revisión cruzada:**
  - A1: **confirma**, propone P2 (confianza media, reproducido: no). Fuera de mi área. Solo valoro el efecto en el trading: un POST /api/comando /pausa o un cambio de config desde una página maliciosa podría parar o alterar el simulado. Los gates impiden pasar a real, así que el daño es a la evidencia, no al dinero. Coherente con P2.
  - A3: **confirma**, propone P2 (confianza media, reproducido: no). De acuerdo con P2 antes_de_real. En simulado, lo peor que puede mandar un atacante es /pausa, /stopmanual o /aplicarconfig, no dinero.

### A2-S-002 · P2 · Panel público por el túnel sin contraseña ni Cloudflare Access: cualquiera en internet lee el estado completo del bot y la configuración

- **Auditor:** A2 · **categoría:** seguridad · **componente:** panel.py / config.json panel.tunel_sin_clave / Cloudflare Tunnel
- **Severidad:** autor P2 → consolidada **P2** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** Con panel.tunel_sin_clave = true y sin PANEL_PASSWORD, el túnel entrega todo en solo lectura sin autenticación. El panel en vivo responde 200 a /api/datos, /api/config y /api/diagnostico sin credenciales y sin cabecera de Cloudflare Access. No hay HSTS.
- **Ubicación:** panel.py:1187-1200; panel.py:1323-1335; config.json (panel.tunel_sin_clave: true); despliegue/cloudflare_linux.sh:2
- **Evidencia:** GET pasivos al panel en vivo el 10/12/2026 06:29 UTC: '/', '/api/datos', '/api/config', '/api/diagnostico' -> HTTP/2 200, sin www-authenticate ni cf-access, sin strict-transport-security (auditoria_integral_2026-12/auditor2/resultados/2B_vivo_cabeceras.txt). En la copia local, con cabeceras de túnel, GET / entrega el token y los POST se rechazan con 403 (auditoria_integral_2026-12/auditor2/resultados/2B_seguridad_panel_sin_clave.txt).
- **Reproducción:** curl -sI https://<panel>/api/datos (solo cabeceras)
- **Esperado:** Sin contraseña ni Access, el túnel debería rechazar (es lo que hace el código si tunel_sin_clave = false).
- **Observado:** Lectura pública de posiciones, operaciones, configuración de riesgo, diagnóstico e incidentes; los secretos están enmascarados (0 coincidencias de patrones de secretos en 24 rutas de la copia local).
- **Causa raíz:** Excepción temporal (pendiente 0 de CLAUDE.md) que sigue activa; el script de túnel habla de Cloudflare Access pero no lo configura ni lo comprueba.
- **Impacto técnico:** Divulgación de información: estrategia, posiciones, límites, estado de salud, nombres de archivos y rutas internas.
- **Impacto financiero:** Hoy ninguno directo (simulado). En real permitiría a terceros conocer posiciones y stops (sin cifra).
- **Impacto operativo:** Reconocimiento para otros ataques (p. ej. A2-S-001).
- **Solución:** Poner PANEL_PASSWORD en .env (el código ya desactiva tunel_sin_clave con contraseña, CP-A16) y/o una aplicación de Cloudflare Access delante del nombre público; después quitar tunel_sin_clave del código. Activar HSTS en Cloudflare.
- **Alternativas:** Cloudflare Access con política de correo de Roberto (sin tocar el código).
- **Efectos secundarios:** Con contraseña aparece A2-S-004 (bloqueo compartido) si no se corrige a la vez.
- **Dependencias:** Acción de Roberto (.env / panel de Cloudflare).
- **Complejidad:** baja
- **Urgencia:** inmediata
- **Pruebas necesarias:** GET sin credenciales por el túnel -> 401/redirección de Access.
- **Criterios de aceptación:** Las 4 rutas devuelven 401 o la página de Access sin credenciales.
- **Fuentes:** https://owasp.org/Top10/ (A01 Broken Access Control) [10/12/2026: redirige a top10.owasp.org, que el proxy bloquea; no abierta]; https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Strict_Transport_Security_Cheat_Sheet.html (consultada el 10/12/2026; ejemplo 'Strict-Transport-Security: max-age=63072000; includeSubDomains'); https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html (consultada el 10/12/2026)
- **Revisión cruzada:**
  - A1: **confirma**, propone P2 (confianza alta, reproducido: no). Expone saldo, posiciones y la estrategia en tiempo real, pero no permite operar. Para un bot en simulado es sobre todo privacidad. P2, como dice A2.
  - A3: **confirma**, propone P2 (confianza alta, reproducido: sí). Confirmo la exposición. Lo expuesto es la estrategia, la configuración, las posiciones y las noticias analizadas: sin secretos ni dinero real. Mantengo P2, pero la urgencia «inmediata» me parece alta para un simulado: la pondría en proxima_fase, salvo que se considere sensible la lógica de la estrategia. Es una decisión pendiente de Roberto (CP-A16).

### A2-S-003 · P2 · config_panel.restaurar aplica en silencio claves que el panel no deja cambiar (fuera de la lista blanca) y no las anota

- **Auditor:** A2 · **categoría:** seguridad · **componente:** config_panel.py
- **Severidad:** autor P2 → consolidada **P2** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** restaurar solo comprueba que los bloques PROHIBIDOS no cambien y lista únicamente los campos de la lista blanca. Una copia antigua que difiera en claves decisivas fuera de la lista (piramide, simulado.solo_mercados_piloto, filtros_entrada, ordenes, liga, cerebro, carry…) se escribe entera; esos cambios no aparecen en la respuesta ni en registro/cambios_config.jsonl.
- **Ubicación:** config_panel.py:399-424
- **Evidencia:** 2B_gates.py: copia con ordenes.tolerancia_stop_pct, piramide.activa, simulado.solo_mercados_piloto y filtros_entrada.regimen_btc.activo cambiados -> aplicadas las 4, listadas al usuario 0 (auditoria_integral_2026-12/auditor2/resultados/2B_gates.txt, línea 'restaurar aplica…').
- **Reproducción:** nice python 2B_gates.py <copia> <tmp>
- **Esperado:** Restaurar solo lo que el panel puede cambiar, o listar y registrar TODAS las diferencias (y pedir confirmación si hay claves fuera de la lista).
- **Observado:** Se revierten decisiones tomadas a mano en config.json sin dejar rastro del cambio.
- **Causa raíz:** La comparación se hace sobre campos(estrategias) y no sobre el diff completo de los dos JSON.
- **Impacto técnico:** Cambio de configuración decisiva sin trazabilidad (rompe la promesa de que el panel solo toca la lista blanca).
- **Impacto financiero:** Hoy ninguno directo (simulado). Cambia la huella y reinicia evidencia sin que se sepa por qué.
- **Impacto operativo:** Decisiones de Roberto (p. ej. piramide, mercados del piloto en simulado) podrían deshacerse con un clic sin aviso.
- **Solución:** Calcular el diff completo (recorriendo ambos JSON); si hay diferencias fuera de la lista blanca, rechazar o restaurar solo la lista blanca sobre la config actual; registrar todas las rutas cambiadas.
- **Alternativas:** Restaurar solo los campos de la lista blanca (copia parcial).
- **Efectos secundarios:** Ninguno relevante.
- **Dependencias:** —
- **Complejidad:** baja
- **Urgencia:** proxima_fase
- **Pruebas necesarias:** Prueba con copia que difiere en una clave fuera de la lista: rechazo o listado completo.
- **Criterios de aceptación:** Ninguna clave fuera de la lista blanca cambia sin aparecer en la respuesta y en cambios_config.jsonl.
- **Fuentes:** https://cheatsheetseries.owasp.org/cheatsheets/Mass_Assignment_Cheat_Sheet.html (consultada el 10/12/2026; 'Explicitly allow-list fields'; no fiarse de una lista de bloqueo; CWE-915)
- **Revisión cruzada:**
  - A1: **confirma**, propone P2 (confianza alta, reproducido: no). Efecto cuantitativo relevante: claves como filtros_entrada.regimen_btc, simulado.solo_mercados_piloto o piramide entran en la huella y cambian la población operada. Si cambian en silencio, la evidencia acumulada deja de corresponder a la estrategia declarada sin que nadie lo vea. La liga sí crea versión nueva si cambia la config material, pero el panel no lo cuenta. Mantengo P2.
  - A3: **confirma**, propone P2 (confianza media, reproducido: no). Es también un problema de producto: la previsualización de «Restaurar copia» del panel no enseña esas claves, así que el usuario confirma sin ver lo que cambia.

### A2-S-004 · P2 · Con contraseña, 10 fallos desde internet bloquean 5 minutos a TODOS, también al acceso local (la IP tras el túnel siempre es 127.0.0.1)

- **Auditor:** A2 · **categoría:** seguridad · **componente:** panel.py (_autorizado, fallos_auth)
- **Severidad:** autor P2 → consolidada **P2** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3 · **grupo:** G04 Freno de contraseñas por IP tras el túnel
- **Origen:** fase1
- **Descripción:** El freno de fuerza bruta cuenta fallos por client_address[0]. Detrás de cloudflared todas las conexiones vienen de 127.0.0.1, igual que el acceso local: el contador es común.
- **Ubicación:** panel.py:1301; panel.py:1336-1351
- **Evidencia:** Panel local con PANEL_PASSWORD de prueba: 11 intentos fallidos con Cf-Connecting-Ip -> 429; después, clave buena por el túnel -> 429 y clave buena desde el propio equipo -> 429 (auditoria_integral_2026-12/auditor2/resultados/2B_seguridad_panel_con_clave.txt).
- **Reproducción:** python 2B_seguridad_panel.py 18080 con_clave (panel arrancado con PANEL_PASSWORD de prueba)
- **Esperado:** El bloqueo de un atacante remoto no debe impedir el acceso local ni el de otro cliente legítimo.
- **Observado:** Denegación de servicio del panel con 10 peticiones cada 5 minutos.
- **Causa raíz:** Se usa la IP de la conexión TCP en vez de distinguir local / túnel (y, en el túnel, Cf-Connecting-Ip, que solo es fiable si llega por cloudflared).
- **Impacto técnico:** Panel inaccesible mientras dure el ataque; el bot sigue operando.
- **Impacto financiero:** Ninguno directo.
- **Impacto operativo:** Roberto pierde la vista y los botones (Telegram sigue sin configurar).
- **Solución:** Contadores separados: local (sin cabeceras de túnel) exento o con su propio cupo; túnel por Cf-Connecting-Ip; o delegar en Cloudflare Access/WAF el freno.
- **Alternativas:** Cloudflare Access (no llega tráfico sin identificar al panel).
- **Efectos secundarios:** Cf-Connecting-Ip se puede falsificar si alguien llega al puerto sin el túnel (hoy solo escucha en 127.0.0.1).
- **Dependencias:** A2-S-002 (al poner la contraseña aparece este problema).
- **Complejidad:** baja
- **Urgencia:** proxima_fase
- **Pruebas necesarias:** 10 fallos por túnel y luego acceso local con clave buena = 200.
- **Criterios de aceptación:** El acceso local con la clave buena funciona tras un ataque remoto de fuerza bruta.
- **Fuentes:** https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html (consultada el 10/12/2026; bloqueo de cuenta: 'care must be taken to prevent it from being used to cause a denial of service by locking out other users')
- **Revisión cruzada:**
  - A1: **confirma**, propone P2 (confianza alta, reproducido: no). Fuera de mi área. Es el mismo hallazgo que A3-U-017. Sin efecto en las métricas.
  - A3: **confirma**, propone P2 (confianza alta, reproducido: no). COINCIDE con mi A3-U-017 (3B), encontrado de forma independiente. Yo lo puse en P3 porque hoy no hay contraseña y el freno no actúa. A2 lo pone en P2 porque, cuando Roberto ponga PANEL_PASSWORD (pendiente 0), el bloqueo afectará también al acceso local. Acepto P2 con urgencia proxima_fase: debe arreglarse ANTES de poner la contraseña. Ver autocorrección de A3-U-017.

### A3-I-004 · P2 · La evaluación de inteligencia y el marcador de la IA de noticias se declaran 'concluyentes' con 30 casos correlacionados, y ambos rinden por debajo de la línea base ingenua

- **Auditor:** A3 · **categoría:** observabilidad · **componente:** inteligencia.evaluar / noticias_ia.marcador / vista Noticias e inteligencia
- **Severidad:** autor P2 → consolidada **P2** · **confianza:** media · **verificación:** evidencia_parcial
- **Consenso:** confirmado por 2 · **grupo:** G08 IA de noticias e inteligencia: evaluación y posturas
- **Origen:** fase1
- **Decisión del coordinador:** Coordinador: se mantiene P2 (A2 propone P3 porque nada decide con ello): el panel enseña «▲ COMPRA/▼ VENTA» con la etiqueta de concluyente y una persona puede actuar a mano sobre ello.
- **Descripción:** Los dos evaluadores marcan 'concluyente' en cuanto hay 30 predicciones, sin tener en cuenta que muchas salen del mismo acontecimiento y de muy pocos días (la inteligencia funciona desde el 05/12/2026), ni que comparten horizonte y movimiento de mercado. Con los datos en vivo, ninguno supera a la línea base ingenua de 'siempre alcista' o 'siempre compra'. El panel puede presentar como 'concluyente' una evaluación que, por días efectivos, no lo es.
- **Ubicación:** inteligencia.py (evaluar: concluyente = n >= 30); noticias_ia.py (marcador); panel_web/assets/js/vistas/inteligencia.js
- **Evidencia:** GET /api/inteligencia y /api/noticias (09/12/2026). Posturas de la IA: a 24 h, n=35, 45,7 % de aciertos frente a 51,4 % de 'siempre compra'; a 72 h, n=6, 0 %. Evaluación de inteligencia: en su horizonte, n=101, 45,5 % frente a 54,5 %; a 4 h, 40,2 % frente a 70,1 %; a 24 h, n=77, 39 % frente a 70,1 %; 'concluyente: true'. Anomalías de datos del bot: 31,2 %.
- **Reproducción:** GET a /api/inteligencia y /api/noticias en el panel (solo lectura); leer inteligencia.evaluar y noticias_ia.marcador.
- **Esperado:** 'Concluyente' solo con un mínimo de días o acontecimientos independientes (por ejemplo, ≥ 30 días distintos) y con IC por bloques.
- **Observado:** 'Concluyente' con n ≥ 30 predicciones de 4-5 días.
- **Causa raíz:** Contar predicciones en vez de unidades independientes; no hay bootstrap por bloques.
- **Impacto técnico:** Métrica de calidad engañosa.
- **Impacto financiero:** Ninguno directo (las noticias no deciden); riesgo de decisiones manuales de Roberto basadas en una lectura 'concluyente'.
- **Impacto operativo:** Puede dar por buena o por mala la IA de noticias antes de tiempo.
- **Solución:** Agrupar por acontecimiento y día, exigir ≥ 30 días distintos, y mostrar IC por bloques y la diferencia frente a la línea base con su IC.
- **Alternativas:** Mostrar solo 'acumulando (n días)' hasta llegar al mínimo.
- **Efectos secundarios:** Ninguno.
- **Dependencias:** Ninguna.
- **Complejidad:** baja
- **Urgencia:** proxima_fase
- **Pruebas necesarias:** Prueba de evaluar con 40 predicciones del mismo día: debe salir no concluyente.
- **Criterios de aceptación:** concluyente=false mientras haya menos de N días distintos; IC por bloques visible.
- **Fuentes:** GET https://bot.kreatyalabs.com/api/inteligencia (09/12/2026); GET https://bot.kreatyalabs.com/api/noticias (09/12/2026); https://apps.dtic.mil/sti/pdfs/ADA459827.pdf (Gneiting y Raftery, JASA 2007; resumen del buscador); https://arxiv.org/pdf/2207.07048 — S. Kapoor y A. Narayanan, arXiv 2207.07048 (14/07/2022): taxonomía de fugas; [L1] falta de separación limpia entre entrenamiento y prueba; [L3.1] fuga temporal; [L3.2] falta de independencia entre muestras de entrenamiento y prueba, con validación por bloques como remedio. Aplica: [L3.2] predicciones del mismo día/acontecimiento no independientes; https://arxiv.org/abs/2304.07619 — A. Lopez-Lira y Y. Tang, arXiv 2304.07619 v6 (28/10/2025): GPT-4 capta la reacción inicial «non-tradable» (~90 % de aciertos cartera-día) y predice la deriva posterior, sobre todo en acciones pequeñas y malas noticias; «Strategy returns decline as LLM adoption rises». Acciones, no cripto; https://arxiv.org/abs/2204.05781 — D. Ider y S. Lessmann, arXiv 2204.05781 v3 (19/03/2023): el ajuste con etiquetas débiles mejora el valor predictivo de los rasgos de texto para rendimientos de criptomonedas (solo leído el resumen)
- **Revisión cruzada:**
  - A1: **confirma**, propone P2 (confianza alta, reproducido: no). Con ~5 días efectivos, el «40 % frente a 70 %» es básicamente «el mercado bajó esos días». No dice nada de la IA ni a favor ni en contra. P2 porque el panel lo rotula como concluyente.
  - A2: **discute**, propone P3 (confianza alta, reproducido: no). Defecto estadístico real. Lo bajo a P3 porque ningún módulo de decisión lee estas evaluaciones (prueba SinEfecto) y, además, el error no favorece a la IA: con datos que hoy ya rinden peor que la línea base, la etiqueta 'concluyente' no empuja a usarla.

### A3-U-001 · P2 · Cuatro cifras distintas para «cuántas operaciones y cuánto ha ganado» la cuenta principal

- **Auditor:** A3 · **categoría:** producto · **componente:** panel.py (resumen_cerradas, resumen_vias, filtrar_operaciones, informe del objetivo) · inicio.js · operaciones.js
- **Severidad:** autor P2 → consolidada **P2** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** La pregunta 8 («¿cuánto dinero gana o pierde realmente?») tiene cuatro respuestas en el panel en vivo, todas a la vez y sin explicar la diferencia: Inicio → Cuenta (cerradas «Todo»): 43 operaciones (1 sin resultado), +36,98 $; Operaciones → Por vía: 42 cerradas (+1 sin resultado), +36,98 $; Informe del día: 40 operaciones, +36,98 $; Operaciones → Historial: 52 cerradas, +26,88 $ y R medio −0,027 (frente a +0,145 en Por vía). Solo el saldo (268,98 − 232 = +36,98 $) permite saber cuál cuadra.
- **Ubicación:** panel.py:334-347; panel.py:350-371; panel.py:916-938; panel_web/assets/js/vistas/operaciones.js:280-293; panel_web/assets/js/vistas/inicio.js:200-208
- **Evidencia:** Foto del 10/12/2026 06:22 UTC (GET): /api/datos → cerradas.Todo {n 43, pnl 36.9832, desconocidas 1}; /api/vias → total {n 42, desconocidas 1, pnl 36.9832}; /api/objetivo → analista.total {n 40, pnl_usd 36.98}; /api/operaciones?estado=cerrada → resumen {cerradas 52, pnl_neto 26.884}. auditoria_integral_2026-12/auditor3/resultados/3B_comparacion_vivo.json (comprobación ganancia_inicio_vs_historial_vs_vias = false).
- **Reproducción:** python -I auditoria_integral_2026-12/auditor3/scripts/3B_vivo_comparar.py <carpeta con los JSON de /api> salida.json; o abrir Inicio → Cuenta y Operaciones → Historial y comparar.
- **Esperado:** Una sola cifra de referencia «desde la última puesta a cero» (la que cuadra con el saldo) en todas las vistas, y las demás etiquetadas con su ámbito.
- **Observado:** Conciliado a mano: 52 (Historial) = 43 posteriores a la puesta a cero del 28/10 + 9 anteriores (−10,10 $); 43 (Inicio) = 40 ejecutadas + 2 «entrada sin ejecutar» contadas como cerradas a 0,00 $ (SKY 19/11, CASHCAT 12/11) + 1 incompleta (kPEPE, resultado desconocido); 42 (Por vía) = 43 − la incompleta; 40 (informe) = solo las que tienen R. Las cuatro son «verdad» con filtros distintos que la pantalla no dice.
- **Causa raíz:** Cada vista calcula su propio resumen con un filtro distinto (sin puesta a cero en filtrar_operaciones; n con o sin desconocidas en _estadistica frente a resumen_cerradas; el informe filtra por r_neto) y no hay un único servicio de «resultado contable» compartido ni etiqueta del ámbito en la pantalla.
- **Impacto técnico:** Métricas incoherentes entre vistas.
- **Impacto financiero:** Ninguno directo (simulado); puede inducir decisiones equivocadas de Roberto.
- **Impacto operativo:** El usuario no puede responder la pregunta 8 sin ambigüedad; Historial enseña 10 $ menos y un R medio negativo que no corresponde a la cuenta actual.
- **Solución:** 1) Un único cálculo (p. ej. ledger.resumen_cuenta(desde=puesta_a_cero)) usado por Inicio, Historial, Por vía e informe. 2) Historial por defecto desde la última puesta a cero, con un selector explícito «Todo el registro». 3) Escribir siempre el ámbito junto a la cifra («desde el 28/10, 43 cerradas, 1 sin resultado»). 4) Prueba que compare las cuatro cifras con saldo − saldo_inicial.
- **Alternativas:** —
- **Efectos secundarios:** Ninguno en la operativa: solo cambia lo que se muestra.
- **Dependencias:** —
- **Complejidad:** baja
- **Urgencia:** proxima_fase
- **Pruebas necesarias:** Prueba unitaria con un ledger con operaciones antes y después de la puesta a cero y una sin resultado.
- **Criterios de aceptación:** Las cuatro vistas muestran el mismo n y el mismo neto para el mismo ámbito, y coinciden con saldo − inicial.
- **Fuentes:** https://grafana.com/docs/grafana/latest/visualizations/dashboards/build-dashboards/best-practices/; https://playwright.dev/docs/api/class-route
- **Revisión cruzada:**
  - A1: **confirma**, propone P2 (confianza alta, reproducido: sí). Confirmo, y el defecto me afectó: en mi 01 y en 1A usé /api/operaciones (52 / +26,88 $ / R medio −0,027) como si fuera la cuenta desde la puesta a cero. Lo corrijo en una línea de autocorrección aparte. Las conclusiones no cambian.
  - A2: **confirma**, propone P2 (confianza alta, reproducido: no). Matiz: 3 de las 4 cifras dan el mismo PnL; la diferencia está en el recuento. Las cifras sí salen del backend que A3 cita.

### A3-U-002 · P2 · El panel sigue diciendo que el cerebro (o la exploración) decide qué se opera, y etiqueta así operaciones abiertas por configuración

- **Auditor:** A3 · **categoría:** producto · **componente:** taller.py · inicio.js · estrategias.js · operaciones.js (Por vía, «Quién decidió») · ledger.via_decision
- **Severidad:** autor P2 → consolidada **P2** · **confianza:** alta · **verificación:** evidencia_parcial
- **Consenso:** confirmado por 3 · **grupo:** G07 Vía «cerebro» cuando el cerebro solo mide
- **Origen:** fase1
- **Decisión del coordinador:** Coordinador: P2 para el grupo G07 (A1 proponía P3 para A3-U-002): textos y etiquetas atribuyen decisiones a un componente que no decide.
- **Descripción:** ESTADO_ACTUAL.md (manual vigente) dice que «el cerebro, la memoria y la exploración amplia solo miden» y que ruptura_4h y fuerza_4h operan por decisión de Roberto (configuración). El panel dice lo contrario en varios sitios: Taller «El cerebro es el modelo que decide qué propuestas se operan»; Inicio → Control «Cerebro: quién decide qué se opera» con la columna «Decide en este modo: solo exploración (simulado)»; Estrategias → Cerebro «Es el único que decide qué propuestas se operan»; y Por vía/ficha atribuyen la entrada a «cerebro en exploración». La operación HYPE ruptura_4h abierta el 03/12 08:14 UTC (después del despliegue de las 07:42) aparece con vía «cerebro_exploracion». \|\| A3-I-011: Desde P01-T02, P01-T03 y P01-T08 el cerebro, la memoria y las ballenas solo miden. Sin embargo, el Taller dice 'El cerebro es el modelo que decide qué propuestas se operan', la vista de Estrategias dice 'Es el único que decide qué propuestas se operan' y bot.py:307 dice 'ÚNICO que decide'. CLAUDE.md (marcado como histórico) mantiene 'Cerebro: único que decide' y 'Ballenas operan en simulado'. Siguen en la configuración claves sin efecto con valores que sugieren lo contrario (cerebro.decide=true, exploracion_simulado=['4h'], exploracion_amplia.activa=true y los parámetros de vecinos de aprendizaje). El manual vigente (ESTADO_ACTUAL.md) sí es correcto.
- **Ubicación:** taller.py:271; panel_web/assets/js/vistas/inicio.js:308-322; panel_web/assets/js/vistas/estrategias.js:146-156; panel_web/assets/js/vistas/operaciones.js:750-775; ledger.py:286-305; panel_web/assets/js/vistas/estrategias.js:149; bot.py:307; CLAUDE.md (Estado a 19/11 y Cambios del 19/11); config.json: cerebro.decide, cerebro.exploracion_simulado, exploracion_amplia.activa, aprendizaje.*; ballenas.py:1-23 (docstring: veto y señal); mercado.py:1-18 (docstring: señal de liquidaciones)
- **Evidencia:** Textos citados en el código; /api/operaciones (vivo, 10/12): HYPE ruptura_4h via=cerebro_exploracion abierta 2026-12-03 08:14; ledger.via_decision deduce la vía del bloque «cerebro» (exploracion=true) aunque ese bloque ya no decida. \|\| Del hallazgo fusionado A3-I-011 (Textos del panel, CLAUDE.md, comentarios y claves de configuración siguen diciendo que el cerebro decide (y que las ballenas operan)): grep de las líneas citadas; procesar_candidatas (bot.py:912-1150) solo guarda plan['cerebro'] con solo_mide=True.
- **Reproducción:** Abrir Sistema → Taller (banco Cerebro), Inicio → Control → «Cerebro», Operaciones → Por vía y la ficha de la operación HYPE del 03/12.
- **Esperado:** Pregunta 2 («¿por qué está operando?»): «porque ruptura_4h está en SIMULADO_VALIDACION por decisión de Roberto; el cerebro solo midió (habría dicho X)».
- **Observado:** El panel responde «porque lo decidió el cerebro en exploración».
- **Causa raíz:** Los textos y la clasificación de vías se escribieron cuando el cerebro decidía (19/11) y no se actualizaron con ADR-001/P13 (02-03/12); via_decision no tiene un valor para «estado de la estrategia/configuración».
- **Impacto técnico:** Atribución errónea en el ledger derivado y en el resumen por vía.
- **Impacto financiero:** Ninguno directo (simulado); puede inducir decisiones equivocadas de Roberto.
- **Impacto operativo:** Roberto puede creer que el cerebro tiene voto y juzgar al cerebro por operaciones que no decidió (Por vía le asigna +36,85 $ en 19 operaciones).
- **Solución:** 1) Añadir la vía «configuracion» (estado SIMULADO_VALIDACION) y «liga» en ledger.via_decision, con prioridad sobre el bloque del cerebro cuando éste solo mide; guardar la opinión del cerebro aparte («habría dicho…»). 2) Reescribir los textos del Taller, Inicio y Estrategias: «El cerebro solo mide: no abre, no veta ni cambia tamaños». 3) En la ficha, «Quién decidió» = regla de configuración + estado de la estrategia. \|\| A3-I-011: Corregir los textos; marcar en configuracion.DEFECTOS las claves como obsoletas y avisar en --validar-config si están presentes.
- **Alternativas:** —
- **Efectos secundarios:** Cambia el agrupado de Por vía (las operaciones posteriores al 03/12 dejan de contar como del cerebro).
- **Dependencias:** Revisión de A1/A2 sobre ledger.via_decision (afecta al ledger derivado). Fusiona A3-I-011 (mismo problema visto en 3A y 3B).
- **Complejidad:** baja
- **Urgencia:** proxima_fase
- **Pruebas necesarias:** Prueba de via_decision con decisión aprobada por estado SIMULADO_VALIDACION y bloque de cerebro que solo mide.
- **Criterios de aceptación:** Ningún texto del panel dice que el cerebro decide mientras ESTADO_ACTUAL diga que solo mide; la HYPE del 03/12 aparece como «configuración».
- **Fuentes:** ESTADO_ACTUAL.md (manual vigente del proyecto); CLAUDE.md; ESTADO_ACTUAL.md
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza alta, reproducido: no). Duplica A1-Q-012 (P3). A3 lo pone en P2 por lo que comunica; yo lo dejo en P3 porque el desglose «Por vía» no alimenta ninguna decisión. No pido unanimidad: la diferencia es de impacto en el producto, no de hechos.
  - A2: **confirma**, propone P2 (confianza alta, reproducido: no). Importa más a partir del ~13/12: al caducar el modelo, el Taller dirá que 'el bot se abstiene' mientras sigue abriendo operaciones.

### A3-U-003 · P2 · Nadie responde «¿por qué no está operando?»: 7 días sin entradas y el panel solo dice «Todo en orden»

- **Auditor:** A3 · **categoría:** producto · **componente:** inicio.js (bloqueAtencion) · operaciones.js (Descartes) · panel.py
- **Severidad:** autor P2 → consolidada **P2** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3 · **grupo:** G05 ¿Por qué no opera? (stops > sl_max; no subir sl_max)
- **Origen:** fase1
- **Descripción:** La última entrada de la cuenta principal es del 03/12 08:14 UTC; a 10/12 lleva 7 días sin abrir nada, con «entradas permitidas», 0 bloqueos y 0 operaciones hoy. La vista que explicaba los motivos («¿Por qué no entra nada?», Mesa) se retiró en P09-T01 y no hay sustituto: la portada muestra «✓ Todo en orden · Bot activo, datos frescos y entradas permitidas». Para saber el motivo hay que ir a Operaciones → Descartes y abrir las fichas una a una (o deducirlo de Estrategias → «Qué se opera»: solo 2 estrategias, solo 10 monedas, solo a favor de BTC).
- **Ubicación:** panel_web/assets/js/vistas/inicio.js:211-222; panel_web/assets/js/vistas/operaciones.js:265-300
- **Evidencia:** /api/datos (vivo 10/12 06:22): operando=true, bloqueos=[], ops_hoy=0, posiciones=[]; /api/operaciones: última abierta 2026-12-03 08:14. Capturas del recorrido en vivo (escritorio_inicio*.png). Código: bloqueAtencion solo mira datos del bot y bloqueos. La respuesta existe en el ledger pero el panel no la agrega: GET /api/operaciones?estado=rechazada&estrategia=ruptura_4h (vivo, 10/12 12:43 UTC) da 96 propuestas rechazadas desde el 03/12, 23 en los 10 mercados del piloto: 13 por «máximo de posiciones abiertas (3)» (03/12–05/12, con 3 abiertas), 8 por «stop 12,8–20,9 % fuera de límites (0,25–12 %)» (05/12–07/12) y 2 «contra el régimen de BTC»; fuera del piloto, 54 por stop y 14 por régimen en total. fuerza_4h: solo 4 propuestas desde el 03/12 (03/12 04:01, rechazadas como «solo sombra»). Es decir: desde el 05/12 el bot no entra porque las rupturas de esos mercados piden stops de más del 12 % con la volatilidad actual. Nada de eso aparece en Inicio.
- **Reproducción:** Abrir Inicio en vivo y buscar por qué no hay posiciones; comparar con el agregado de motivos del ledger.
- **Esperado:** Una tarjeta «Sin entradas desde hace 7 d» con los motivos agregados de las propuestas descartadas (24 h / 7 d), como hacía la Mesa, y el embudo propuesta → filtro → descartada.
- **Observado:** «Todo en orden» y ninguna explicación agregada.
- **Causa raíz:** La Mesa se retiró con la limpieza de P09-T01 sin trasladar su bloque «¿Por qué no entra nada?» a otra vista.
- **Impacto técnico:** —
- **Impacto financiero:** Ninguno directo (simulado); puede inducir decisiones equivocadas de Roberto.
- **Impacto operativo:** Pregunta 3 sin respuesta en < 30 s; un bot que no opera por un fallo silencioso (filtro mal configurado, datos externos caídos) se vería igual de «en orden».
- **Solución:** Recuperar el agregado de motivos de descarte (panel.py ya tiene los descartes en el ledger) en Inicio → Resumen: «Última entrada hace X · propuestas 24 h: N · descartadas por: régimen BTC n, mercado fuera del piloto n, …», con aviso ámbar si pasan más de K días sin entradas con entradas permitidas.
- **Alternativas:** —
- **Efectos secundarios:** Ninguno en la operativa: solo cambia lo que se muestra.
- **Dependencias:** —
- **Complejidad:** media
- **Urgencia:** proxima_fase
- **Pruebas necesarias:** Prueba del agregado con descartes de varios motivos; prueba de la tarjeta con 0 propuestas.
- **Criterios de aceptación:** Desde Inicio se lee en < 30 s cuánto hace de la última entrada y los 3 motivos principales.
- **Fuentes:** https://gitcode.com/GitHub_Trending/fr/freqtrade/blob/develop/docs/freq-ui.md (espejo de docs/freq-ui.md de Freqtrade); https://grafana.com/docs/grafana/latest/visualizations/dashboards/build-dashboards/best-practices/; ESTADO_ACTUAL.md (manual vigente del proyecto)
- **Revisión cruzada:**
  - A1: **confirma**, propone P2 (confianza alta, reproducido: sí). Confirmo. La explicación de «7 días sin entradas» es correcta y no es un fallo de trading: son los límites funcionando. Lo grave es que no se ve, y que una parada experimental (A2-E-008) tendría exactamente el mismo aspecto en la portada. Lo amplío en el hallazgo nuevo A1-Q-022: en mi backtest, el tramo de stops del 10 al 12 % es el peor (−0,14 R, t −3,4 en el universo del laboratorio), así que subir sl_max para que opere empeoraría. La frecuencia por trimestre es estable (23 a 52 en el piloto), así que el silencio actual es un episodio de pocos días.
  - A2: **confirma**, propone P2 (confianza alta, reproducido: no). Autocorrección relacionada en mi lado: la falta de entradas desde el 05/12 no se debe a la parada experimental (bloqueos = []), sino a stops > 12 % y, antes, al tope de 3 posiciones (A1-Q-008).

### A3-U-005 · P2 · El Taller da por sanos subsistemas que no vigila (carry, TMI, noticias e inteligencia, liga, parada experimental) y una agresiva parada sale en verde

- **Auditor:** A3 · **categoría:** observabilidad · **componente:** taller.py (revisar, _agresiva, _json)
- **Severidad:** autor P2 → consolidada **P2** · **confianza:** alta · **verificación:** analisis_estatico
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** El Taller (anillo de salud y «23 comprobaciones») no tiene ninguna comprobación del hilo del carry (RA-09), del TMI (09/12), de la frescura de noticias/inteligencia, del estado de la liga ni de la parada experimental. _agresiva convierte estado «apagado»/«parado» en ok («Parada a propósito»). Con 20 ok de 23, el usuario lee «el sistema está bien» aunque, por ejemplo, el TMI haya dejado de escribir.
- **Ubicación:** taller.py
- **Evidencia:** Lectura completa de taller.py; /api/taller (vivo 10/12): grupos motor/datos/proteccion/cerebro/almacen, 23 checks, ninguno de carry/tmi/noticias/liga.
- **Reproducción:** GET /api/taller y listar los id de las comprobaciones.
- **Esperado:** Una comprobación por proceso/hilo que pinta el panel, con su frescura.
- **Observado:** Cobertura parcial.
- **Causa raíz:** El Taller se diseñó el 18/11; los subsistemas posteriores (carry en el bot 29/11, liga 01/12, inteligencia 05/12, TMI 09/12) no se añadieron.
- **Impacto técnico:** Paradas silenciosas no detectadas desde el panel.
- **Impacto financiero:** Ninguno directo (simulado); puede inducir decisiones equivocadas de Roberto.
- **Impacto operativo:** Pregunta 10 («¿qué problemas existen?») con respuesta incompleta.
- **Solución:** Añadir comprobaciones: carry (panel_datos.carry.vivo y ts ≤ 3×intervalo), TMI (tmi_estado.ts), noticias (estado.json ts y fuentes en error), inteligencia (evaluacion.ts), liga (bloqueadas/caducadas), parada experimental. Agresiva parada = «aviso» salvo que agresiva_config.activo sea false. Leer con compat.leer_json.
- **Alternativas:** —
- **Efectos secundarios:** Ninguno en la operativa: solo cambia lo que se muestra.
- **Dependencias:** —
- **Complejidad:** baja
- **Urgencia:** proxima_fase
- **Pruebas necesarias:** Pruebas por comprobación con estado sano, viejo y ausente.
- **Criterios de aceptación:** Parar el hilo del carry o el TMI pone el Taller en aviso en ≤ 2 revisiones.
- **Fuentes:** https://grafana.com/docs/grafana/latest/visualizations/dashboards/build-dashboards/best-practices/
- **Revisión cruzada:**
  - A1: **confirma**, propone P2 (confianza media, reproducido: no). Lo uno con A2-E-008 y A3-U-003: la parada experimental persistente y el carry o el TMI parados son justo los fallos que detienen la acumulación de evidencia sin hacer ruido. P2.
  - A2: **confirma**, propone P2 (confianza alta, reproducido: no). Coincide con mi A2-E-008/observabilidad: la salud agregada se ve verde con subsistemas sin vigilancia.

### A3-U-009 · P2 · La portada no contesta lo básico: la pestaña por defecto no enseña saldo, posiciones ni resultado, y la cabecera gasta su espacio en «Variantes 1098» y «Listón t»

- **Auditor:** A3 · **categoría:** producto · **componente:** inicio.js (pestañas Resumen/Cuenta/Control, embudo) · marco.js (contadores de la cabecera)
- **Severidad:** autor P2 → consolidada **P2** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** Al abrir el panel (Inicio → Resumen) se ve el embudo de ideas (840 ideas, 1 098 variantes, 0 aspirantes: la investigación está congelada), «Necesita tu decisión», el informe del día y la tarjeta de la agresiva. El saldo, las posiciones, el resultado y el riesgo están en la segunda pestaña («Cuenta») y en la tercera («Control»). La cabecera, visible en todas las vistas, enseña Variantes, Listón t, Abiertas y Riesgo, pero no el saldo ni el resultado. El embudo dice «En simulado» contando estrategias con activa=true en la configuración, no las que pueden abrir (2).
- **Ubicación:** panel_web/assets/js/vistas/inicio.js; panel_web/assets/js/marco.js
- **Evidencia:** Capturas movil_inicio.png, escritorio_inicio.png (local y vivo); tiempos de las 10 preguntas en informe_3B.md §3.
- **Reproducción:** Abrir el panel.
- **Esperado:** Arriba y sin tocar nada: saldo y resultado desde la puesta a cero, posiciones abiertas con su riesgo, estado (operando / sin entradas desde X / bloqueado) y problemas activos.
- **Observado:** Hace falta cambiar de pestaña para las preguntas 6, 7 y 8.
- **Causa raíz:** El rediseño del 18/11 puso en portada el embudo de investigación cuando la investigación era la actividad principal; tras congelarla (ADR-002) no se reordenó.
- **Impacto técnico:** —
- **Impacto financiero:** Ninguno directo (simulado); puede inducir decisiones equivocadas de Roberto.
- **Impacto operativo:** Preguntas 1, 6, 7 y 8 en 10–25 s en lugar de < 5 s; información decorativa por delante de la crítica.
- **Solución:** Resumen = tira fija «Saldo · resultado desde 28/10 · abiertas n/3 · riesgo x/3 % · última entrada hace X · problemas n» y debajo posiciones; embudo y variantes a Estrategias; cabecera con saldo y resultado en vez de Variantes/Listón.
- **Alternativas:** —
- **Efectos secundarios:** Cambia la costumbre de uso; conviene mantener las pestañas.
- **Dependencias:** —
- **Complejidad:** media
- **Urgencia:** proxima_fase
- **Pruebas necesarias:** Prueba de humo de la vista con y sin posiciones; repetir el cronometraje de las 10 preguntas.
- **Criterios de aceptación:** Las preguntas 1, 6, 7 y 8 se responden sin pulsar nada en < 10 s.
- **Fuentes:** https://gitcode.com/GitHub_Trending/fr/freqtrade/blob/develop/docs/freq-ui.md (espejo de docs/freq-ui.md de Freqtrade); https://grafana.com/docs/grafana/latest/visualizations/dashboards/build-dashboards/best-practices/; https://playwright.dev/docs/emulation
- **Revisión cruzada:**
  - A1: **confirma**, propone P2 (confianza baja, reproducido: no). Producto, fuera de mi área. Solo aviso de que la cifra que se suba a la cabecera tiene que ser la del ámbito correcto, o se repetirá A3-U-001.
  - A2: **confirma**, propone P2 (confianza media, reproducido: no). Fuera de mi especialidad; acepto la severidad del auditor 3. La parte 'En simulado cuenta activa=true y no las que pueden abrir' sí es observabilidad engañosa.

### A3-U-013 · P2 · Las posturas «▲ COMPRA / ▼ VENTA» de la IA se muestran en grande en cada noticia aunque su acierto medido es peor que «decir siempre compra»

- **Auditor:** A3 · **categoría:** producto · **componente:** noticias.js (postura, veredicto) · inteligencia.js
- **Severidad:** autor P2 → consolidada **P2** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3 · **grupo:** G08 IA de noticias e inteligencia: evaluación y posturas (secundario)
- **Origen:** fase1
- **Descripción:** Cada titular analizado muestra un bloque destacado «▲ COMPRA BTC · próximos 1-3 días · confianza alta», con el aviso genérico en letra pequeña al final. El marcador (otra pestaña) dice que a 24 h acierta el 40,9 % frente al 59,1 % de «siempre compra» (44 casos, movimiento medio a favor −1,92 %) y a 72 h el 16,7 % frente al 91,7 % (12 casos); con confianza alta, 50 % frente a 80 %. La tarjeta no enseña nada de eso donde se lee la postura. Además, en Inteligencia → Resumen («Lo más importante ahora») cada acontecimiento lleva en negrita una recomendación imperativa de la IA: «Mantener posición larga moderada en XMR y BTC…», «considera una posición alcista de corto plazo…», en un módulo que se declara «MODO OBSERVACIÓN» y con ese marcador.
- **Ubicación:** panel_web/assets/js/vistas/noticias.js:76-92; panel_web/assets/js/vistas/noticias.js:116; panel_web/assets/js/vistas/inteligencia.js (resumen, «Lo más importante ahora»)
- **Evidencia:** /api/noticias en vivo (10/12 06:21 UTC): marcador_ia.horizontes.24h {evaluadas 44, acierto_pct 40.9, siempre_compra_pct 59.1, mov_medio_pct −1.92}; 72h {12, 16.7, 91.7}. Captura privada escritorio_noticias__0_Resumen.png (vivo, 10/12 06:32 UTC) y resultados/capturas/3B_vivo_inteligencia_resumen.png.
- **Reproducción:** Noticias → Titulares y Noticias → Evaluación.
- **Esperado:** Si el marcador dice «no mejora», la postura se muestra atenuada o se oculta, con su acierto al lado («esta IA acierta el 41 % a 24 h; decir siempre compra, 59 %»).
- **Observado:** Postura destacada sin su historial.
- **Causa raíz:** El marcador se añadió después (05/12) en otra pestaña y no retroalimenta la presentación.
- **Impacto técnico:** —
- **Impacto financiero:** Ninguno hoy (nada operativo lee la postura); riesgo de que una persona opere a mano siguiendo una señal medida como peor que la referencia trivial.
- **Impacto operativo:** Presenta como señal algo que la evidencia desmiente.
- **Solución:** Mostrar el acierto del marcador junto a cada postura; atenuar u ocultar posturas mientras «no mejora a siempre compra»; renombrar «COMPRA/VENTA» a «opinión alcista/bajista de la IA».
- **Alternativas:** —
- **Efectos secundarios:** Ninguno en la operativa: solo cambia lo que se muestra.
- **Dependencias:** A3-I (auditoría de la IA de noticias).
- **Complejidad:** baja
- **Urgencia:** proxima_fase
- **Pruebas necesarias:** Prueba de la vista con marcador favorable y desfavorable.
- **Criterios de aceptación:** Ninguna postura se muestra sin su acierto medido al lado.
- **Fuentes:** https://playwright.dev/docs/api/class-route; https://genai.owasp.org/llmrisk/llm092025-misinformation/ — OWASP LLM09:2025 Misinformation (descargada 10/12/2026). Mitigaciones: validación automática de las salidas clave, comunicación del riesgo, y diseño de interfaz que rotule claramente el contenido generado por IA e informe de sus límites de fiabilidad; riesgo de exceso de confianza. Aplica: rotular el contenido de IA e informar de su fiabilidad donde se lee
- **Revisión cruzada:**
  - A1: **confirma**, propone P2 (confianza alta, reproducido: no). Confirmo P2 por el riesgo de que Roberto opere a mano siguiendo un «▲ COMPRA · confianza alta» sin ninguna validación. El «16,7 % frente a 91,7 %» a 72 h tampoco prueba que la IA sea peor que el azar: con 12 casos de pocos días es el mismo movimiento de mercado contado 12 veces.
  - A2: **confirma**, propone P2 (confianza alta, reproducido: no). Riesgo real de que una persona opere a mano siguiendo 'COMPRA' con un acierto medido peor que la línea base; P2 correcto.

### A3-U-017 · P2 · (Seguridad, para A2) El freno de contraseñas cuenta por IP y detrás del túnel todas las peticiones son 127.0.0.1: 10 fallos de cualquiera bloquean a todos

- **Auditor:** A3 · **categoría:** seguridad · **componente:** panel.py (_autorizado)
- **Severidad:** autor P3 → consolidada **P2** · **confianza:** alta · **verificación:** analisis_estatico
- **Consenso:** confirmado por 3 · **grupo:** G04 Freno de contraseñas por IP tras el túnel (secundario)
- **Origen:** fase1
- **Decisión del coordinador:** Coordinador: autocorrección de A3 (P3 → P2): es el mismo defecto que A2-S-004 (grupo G04).
- **Descripción:** fallos_auth se indexa por self.client_address[0]. Con Cloudflare Tunnel el cliente siempre es 127.0.0.1, así que cuando Roberto ponga PANEL_PASSWORD (pendiente), 10 contraseñas incorrectas de cualquiera en 5 min devolverán 429 a todo el mundo, Roberto incluido. Hoy no aplica porque no hay contraseña (tunel_sin_clave: el panel en vivo se lee sin autenticación, ya documentado como pendiente).
- **Ubicación:** panel.py:1301; panel.py:1336-1351
- **Evidencia:** Código citado.
- **Reproducción:** Con PANEL_PASSWORD puesto, 10 peticiones con contraseña mala por el túnel.
- **Esperado:** Freno por IP real del cliente (Cf-Connecting-Ip, solo si la petición viene del túnel) o por cuenta.
- **Observado:** Freno global.
- **Causa raíz:** Se diseñó pensando en acceso directo por red.
- **Impacto técnico:** Denegación de servicio trivial del panel remoto.
- **Impacto financiero:** Ninguno directo.
- **Impacto operativo:** Roberto podría quedarse sin panel remoto 5 min de cada 5.
- **Solución:** Usar Cf-Connecting-Ip cuando la petición llega por el túnel (y solo entonces); mantener 127.0.0.1 para lo local.
- **Alternativas:** —
- **Efectos secundarios:** Cf-Connecting-Ip se puede falsificar si el puerto no está solo detrás del túnel; el panel escucha en 127.0.0.1, así que es aceptable.
- **Dependencias:** —
- **Complejidad:** baja
- **Urgencia:** antes_de_real
- **Pruebas necesarias:** Prueba del freno con dos IP de túnel distintas.
- **Criterios de aceptación:** Los fallos de una IP no bloquean a otra.
- **Fuentes:** CLAUDE.md (Pendientes 0: túnel sin contraseña)
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza alta, reproducido: no). Duplica A2-S-004: fusionar con la severidad mayor (P2).
  - A2: **confirma**, propone P3 (confianza alta, reproducido: no). DUPLICADO de mi A2-S-004 (P2 en mi informe). Mantengo P2 en A2-S-004; aquí lo marco P3 solo para no contarlo dos veces: en la consolidación debe fundirse con A2-S-004 y quedarse con su severidad.
- **Autocorrección del autor:** Lo puntué P3 porque hoy no hay contraseña y el freno no actúa. Es un error de juicio: el arreglo tiene que estar ANTES de que Roberto ponga la contraseña (pendiente 0 / CP-A16). Si no, el primer intento de fuerza bruta desde internet le bloqueará también a él. Subo a P2, urgencia proxima_fase, y lo fusiono con A2-S-004. No modifico hallazgos_A3.jsonl, como se pidió.

### A3-U-023 · P2 · El panel y el Taller no muestran una posición atascada en «cerrando» ni una salida vencida: A2-E-001 pasa inadvertido para el usuario

- **Auditor:** A3 · **categoría:** observabilidad · **componente:** panel_web (inicio.js, operaciones.js) · taller.py · bot.panel_datos
- **Severidad:** autor P2 → consolidada **P2** · **confianza:** alta · **verificación:** analisis_estatico
- **Consenso:** confirmado por 1 con evidencia suficiente · **grupo:** G02 Operación atascada en «cerrando» e invisible (secundario)
- **Origen:** revision_cruzada
- **Decisión del coordinador:** Coordinador: verificado en el código con un matiz: el Historial sí enseña un chip ámbar «cerrando» (ledger.py:413, operaciones.js:19-21), pero ni «En vivo», ni «Necesita tu atención», ni el Taller avisan, y limite_ts no se usa. Severidad P2 dentro del grupo G02.
- **Descripción:** bot.panel_datos publica posiciones[].estado (abierta / cerrando) y limite_ts (fin del tiempo máximo), pero ninguna vista los lee. «Necesita tu atención» (inicio.js:19-38) solo avisa de stop sin confirmar, mercado congelado, liquidación, bloqueos, externas, riesgo desconocido, cerebro e incidentes. El Taller da «stops: ok» porque el stop sigue puesto. Cuando un cierre falla (A2-E-001), la posición se ve como una más, durante horas o días, sin ningún aviso. En el escenario B, la única alerta («lo reintento en el siguiente ciclo») promete un reintento que no ocurre, y sin Telegram esa alerta solo va al log.
- **Ubicación:** bot.py:1858-1866; panel_web/assets/js/vistas/inicio.js:19-38; panel_web/assets/js/vistas/inicio.js:239-262; taller.py (grupo protección); gestor.py:1445-1478
- **Evidencia:** grep de 'estado_op', 'limite_ts', 'p.estado' y '"cerrando"' en panel_web/assets/js: sin uso en las tarjetas de posición (solo existe el rótulo del estado de ÓRDENES en operaciones.js:19-21). He reproducido A2-E-001 con su script en mi copia (scratchpad/aud/3A/rc_cerrando.json): «cerrando» 2,5 h después del vencimiento con +2,99 R y 0 alertas (escenario A). GET /api/taller (10/12 18:43 UTC): la lista de comprobaciones no incluye ninguna de salida pendiente.
- **Reproducción:** 1) python auditor2/scripts/2A_cerrando_sin_reintento.py <copia> → estado «cerrando». 2) Con ese estado en panel_datos.json de una copia, abrir el panel local: la tarjeta de la posición y «Necesita tu atención» no cambian (análisis del código; no renderizado).
- **Esperado:** Una posición en «cerrando» o con limite_ts vencido aparece en «Necesita tu atención» y en el Taller (Protección) como «salida pendiente».
- **Observado:** No aparece en ningún sitio; el Taller da todo en verde.
- **Causa raíz:** Los datos llegan al panel, pero las vistas solo pintan los estados de riesgo que existían antes de P08/P09, y el Taller no tiene ninguna comprobación de salidas pendientes.
- **Impacto técnico:** Un fallo de gestión silencioso se vuelve invisible también en la interfaz.
- **Impacto financiero:** En simulado, solo distorsiona resultados (tiempos máximos no aplicados). En real, una posición viva más tiempo del planeado, con el stop como único límite.
- **Impacto operativo:** Roberto no puede actuar (cerrar a mano) porque no se entera.
- **Solución:** En inicio.js/atencion: aviso «mal» si p.estado === 'cerrando' o ahora > p.limite_ts + margen. En taller.py: comprobación «salidas pendientes» en Protección, que lea panel_datos.posiciones.
- **Alternativas:** Que gestor.cerrar registre un incidente (sistema.incidente) al fallar, que el panel ya enseña.
- **Efectos secundarios:** Puede avisar en falso durante un cierre normal (un ciclo): exigir antigüedad > 1-2 ciclos.
- **Dependencias:** A2-E-001
- **Complejidad:** baja
- **Urgencia:** proxima_fase
- **Pruebas necesarias:** Prueba del panel con una posición en «cerrando» (debe aparecer en atención) y prueba del Taller.
- **Criterios de aceptación:** Con estado «cerrando» > 2 ciclos o limite_ts vencido, el panel muestra el aviso y el Taller pasa a «mal».
- **Fuentes:** auditor2/hallazgos_A2.jsonl (A2-E-001)

### A3-U-024 · P2 · El panel promete evidencia que no llegará: el carry muestra un listón del 20 %/año cuando el criterio efectivo exige ≈ 124 %/año, y los contadores «X de 30» no dicen cuánto falta ni qué ventaja podrían detectar

- **Auditor:** A3 · **categoría:** producto · **componente:** panel_web/assets/js/vistas/carry.js · /api/carry · estrategias.js (preregistro) · liga
- **Severidad:** autor P2 → consolidada **P2** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 1 con evidencia suficiente · **grupo:** G09 Carry: listón real ≈124 %/año frente a 20 % mostrado (secundario)
- **Origen:** revision_cruzada
- **Decisión del coordinador:** Coordinador: verificado: carry.js:50/99/109 usa criterios.funding_min_anual_pct (20 por defecto); el listón efectivo ≈124 %/año lo confirman los tres en A1-Q-010.
- **Descripción:** La vista del carry dibuja el radar de funding frente a un «listón» del 20 %/año y dice «espera a que el funding supere 20 %/año y compense las comisiones». Pero desde P06-T03 la puerta efectiva (CRITERIO_NETO) exige un funding de ≈ 124 %/año (A1-Q-010), y /api/carry → criterios no lo incluye. El usuario ve monedas al 5-9 % «acercándose» a un listón que no es el real. Igual con el preregistro («X de 30 operaciones · Y de 20 días») y fuerza_4h: la barra sugiere que al llegar habrá respuesta, cuando con n=30 solo se detectan ventajas ≥ 0,7 R (A1-Q-013) y fuerza da ~9,5 operaciones al año (A1-Q-003).
- **Ubicación:** panel_web/assets/js/vistas/carry.js:50-58; panel_web/assets/js/vistas/carry.js:99; panel_web/assets/js/vistas/carry.js:109; carry/logica.py:43-50; carry/logica.py:89-93; carry/logica.py:189-199; panel_web/assets/js/vistas/estrategias.js:217
- **Evidencia:** GET /api/carry (10/12/2026): criterios = {funding_min_anual_pct: 20.0, horas_amortizacion_max: 72, …}, sin el umbral neto; ultima_puerta = None; ningún texto con «hace falta ≥ … %/año» (ese texto existe en carry/logica.py:199, pero no llega a la API). carry.js:50 usa funding_min_anual_pct como listón y carry.js:109 lo cita al usuario.
- **Reproducción:** GET https://bot.kreatyalabs.com/api/carry y abrir #/estrategias → Carry: el listón dibujado es 20 %/año.
- **Esperado:** El radar y el texto muestran el umbral que de verdad decide (≈ 124 %/año con los costes y el horizonte actuales), y los contadores de evidencia muestran el ritmo esperado y la ventaja mínima detectable.
- **Observado:** Listón del 20 % y «espera…», y barras de progreso sin horizonte.
- **Causa raíz:** CRITERIO_NETO se añadió a carry/logica.py (P06-T03), pero el panel y el resumen del motor siguen exponiendo el criterio antiguo; la interfaz muestra los requisitos de muestra sin la potencia que dan.
- **Impacto técnico:** —
- **Impacto financiero:** Ninguno directo (simulado).
- **Impacto operativo:** Expectativas falsas: Roberto puede esperar meses a un carry que, con el mercado actual, no entrará, o leer «28 de 30» como «casi tengo la respuesta».
- **Solución:** Exponer funding_minimo_neto_anual_pct(c) en /api/carry → criterios y usarlo como listón (con el del 20 % como referencia secundaria). En preregistro y liga, añadir «ritmo actual: N/mes → llegaría el <fecha>» y «con 30 operaciones solo se detectaría una ventaja ≥ X R».
- **Alternativas:** Al menos una nota en el diálogo ⓘ del carry.
- **Efectos secundarios:** Ninguno en la decisión (solo presentación).
- **Dependencias:** A1-Q-010; A1-Q-013; A1-Q-003
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Prueba de panel.datos_carry: criterios incluye el umbral neto; prueba de la vista.
- **Criterios de aceptación:** El listón del radar coincide con el que hace pasar o no la puerta del carry.
- **Fuentes:** auditor1/hallazgos_A1.jsonl (A1-Q-010, A1-Q-013, A1-Q-003)

### A3-U-025 · P2 · Una parada experimental (que un corte de red de ~75 s puede activar, A2-E-008) no tiene salida desde el panel: /revisarparada no está entre los comandos del panel ni del Taller y, sin Telegram, solo se levanta editando comandos_panel.json a mano y sin BOM

- **Auditor:** A3 · **categoría:** producto · **componente:** panel.py (COMANDOS, COMANDOS_TALLER) · bot.ejecutar_comando · taller.py
- **Severidad:** autor P2 → consolidada **P2** · **confianza:** alta · **verificación:** analisis_estatico
- **Consenso:** confirmado por 1 con evidencia suficiente · **grupo:** G03 Parada experimental por corte de red sin salida ni aviso (secundario)
- **Origen:** revision_cruzada
- **Decisión del coordinador:** Coordinador: verificado: panel.COMANDOS (panel.py:55) no incluye /revisarparada aunque el bot lo acepta del panel (bot.py:1555, 1605).
- **Descripción:** Al activarse la parada experimental, el bot abre un incidente con el texto «Revisa la causa y envía /revisarparada <CONFIRMACIÓN>». El panel enseña «N incidente(s) técnico(s) activo(s)», pero no ofrece ninguna forma de enviar ese comando: panel.COMANDOS y COMANDOS_TALLER no lo incluyen y ninguna vista lo menciona. Telegram está sin configurar (Taller: «pendiente»). La única vía es escribir comandos_panel.json a mano, y CLAUDE.md advierte de que con BOM el bot lo ignora. Con A2-E-008 (un corte breve deja la parada puesta para siempre), el simulado dejaría de abrir operaciones hasta que alguien edite un JSON.
- **Ubicación:** panel.py:55; panel.py:58; bot.py:684-687; bot.py:1004; bot.py:1605-1615
- **Evidencia:** grep -rn 'revisarparada' panel_web/assets/js panel.py taller.py → sin resultados. panel.py:55 COMANDOS = (/pausa, /reanudar, /cerrarbot, /stopmanual, /tpmanual, /aplicarconfig, /laboratorio, /investigacion). bot.py:1606: «solo desde el propio equipo (comandos_panel.json) y con confirmación expresa».
- **Reproducción:** Leer las líneas citadas; reproducir A2-E-008 con auditor2/scripts/2A_parada_por_degradado.py y comprobar que el panel no tiene acción para levantarla.
- **Esperado:** Un arreglo del Taller, solo local y con la confirmación escrita, para dar por revisada la parada, con un texto que diga qué se revisa.
- **Observado:** Instrucción a un comando que el producto no permite enviar.
- **Causa raíz:** P08-T03 diseñó la revisión como un comando de confirmación local pensando en Telegram o un archivo; el panel (la interfaz real de Roberto) no se actualizó.
- **Impacto técnico:** —
- **Impacto financiero:** Ninguno directo; el simulado deja de acumular evidencia mientras dure.
- **Impacto operativo:** Roberto no puede reanudar sin ayuda técnica; riesgo de editar el JSON con BOM y creer que se aplicó.
- **Solución:** Añadir /revisarparada a COMANDOS_TALLER (solo es_local) con un campo de confirmación, y una tarjeta en el Taller que muestre los motivos y si siguen activos (parada['actuales']).
- **Alternativas:** Que los motivos de conectividad se reconozcan solos al recuperarse (A2-E-008).
- **Efectos secundarios:** Hacerlo demasiado fácil anula el propósito de la parada: mantener la confirmación escrita.
- **Dependencias:** A2-E-008
- **Complejidad:** baja
- **Urgencia:** proxima_fase
- **Pruebas necesarias:** Prueba de panel: /revisarparada solo local, con confirmación; prueba de bot: la parada se levanta.
- **Criterios de aceptación:** Con una parada activa, el Taller muestra el motivo y permite revisarla desde el propio equipo.
- **Fuentes:** auditor2/hallazgos_A2.jsonl (A2-E-008)

### A1-G-101 · P3 · El TMI (Pine y capa A) decide al cierre de la vela si la mecha llegó antes que la rotura: la mitad de las ejecuciones reales serían operaciones que el indicador no registra

- **Auditor:** A1 · **categoría:** estrategia · **componente:** agresiva/tmi/indicador.py (capa A) y ejecucion.py (capa B); Pine líneas 965-1044
- **Severidad:** autor P2 → consolidada **P3** · **confianza:** alta · **verificación:** evidencia_parcial
- **Consenso:** confirmado por 2
- **Origen:** fase1
- **Decisión del coordinador:** Coordinador: mecanismo confirmado por A2 y A3; P3 porque la medida ejecutable (capa B) ya es la que se presenta y las dos capas son negativas: ninguna conclusión cambia.
- **Descripción:** dipFirst = wickSeen or (wickNow and open<trig) se evalúa con la vela ya cerrada: si en una misma vela hay mecha de 'rubber band' y rotura del disparo, el Pine supone que la mecha fue primero. Una orden stop real se llena durante la vela, antes de saber si el Pine la anulará por 'nipple wick'. La capa A reproduce esto fielmente (es la definición del Pine), así que su R (−0,129) usa información posterior al llenado; la capa B lo ejecuta de verdad y la mitad de sus operaciones son 'divergentes'.
- **Ubicación:** roan-maverick/tradingview-mathematical-indicator@8a53719:mathematical-indicator.pine:965-1044; agresiva/tmi/indicador.py:425-470; agresiva/tmi/ejecucion.py:178-300
- **Evidencia:** tmi_historia.json completo (scratchpad/tmi): capa B al_armar 2 769 operaciones, 1 381 divergentes (1 171 'cierre_divergente'), −0,49 R; tras_mecha 150 operaciones −0,318 R (IC95 −0,48..−0,15); capa A −0,129 R. Mi implementación independiente reproduce la capa A operación a operación (resultados/1B_paridad_tmi_190.json).
- **Reproducción:** python scripts/1B_comparar_paridad.py <tmi_historia.json> <velas bn> salida.json nuevo <monedas>; leer cerradas_b de tmi_historia.json (campo divergente).
- **Esperado:** Que las cifras 'del indicador' que se muestran sean ejecutables o estén etiquetadas como teóricas con look-ahead dentro de la vela.
- **Observado:** La capa A/registro del Pine sobrestima lo ejecutable (−0,13 R teórico frente a −0,49 R ejecutable).
- **Causa raíz:** Semántica del Pine: la condición de entrada depende del orden intrabar, que no se conoce hasta el cierre.
- **Impacto técnico:** Sesgo optimista de la capa A frente a la capa B.
- **Impacto financiero:** Ninguno real (paper). En el backtest del bot, la diferencia A−B es ≈ 0,36 R por operación (cifras del bot).
- **Impacto operativo:** ninguno inmediato (simulado)
- **Solución:** Mantener la capa B como la única medida de rentabilidad; etiquetar la capa A como 'teórica, mira dentro de la vela' en panel e informes. Cualquier variante (p. ej. tras_mecha) debe ir como experimento SEPARADO, sin tocar el preset ORIGINAL.
- **Alternativas:** —
- **Efectos secundarios:** ninguno conocido
- **Dependencias:** ninguna
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Prueba que compruebe que el panel nunca presenta la R de la capa A como resultado operable.
- **Criterios de aceptación:** Panel e informe distinguen capa A (teórica) y B (ejecutable).
- **Fuentes:** roan-maverick/tradingview-mathematical-indicator@8a53719:mathematical-indicator.pine; https://www.tradingview.com/pine-script-docs/concepts/repainting/ (leída directamente el 10/12/2026); https://www.tradingview.com/pine-script-docs/language/execution-model/ (leída directamente el 10/12/2026)
- **Revisión cruzada:**
  - A2: **discute**, propone P3 (confianza alta, reproducido: no). El mecanismo es correcto y bien demostrado, pero el impacto es bajo: es un experimento en papel, la medida ejecutable (B) ya es la que se presenta como tal y las dos capas son negativas, así que ninguna conclusión cambia. Por eso P3 en vez de P2.
  - A3: **confirma**, propone P2 (confianza media, reproducido: no). De acuerdo. El panel (agresiva_tmi.js) enseña las capas A y B; convendría rotular la A como «no ejecutable» para que el usuario no la lea como resultado.

### A1-G-102 · P3 · Capa B del TMI: la comprobación de liquidación (0,8/apal) ignora el margen de mantenimiento y no se simula la liquidación; hoy sin efecto

- **Auditor:** A1 · **categoría:** riesgo · **componente:** agresiva/tmi/ejecucion.py:_tamano
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** El bucle 'while apal > 1 and 1/apal*0.8 <= stop_frac' supone que la liquidación está a ~1/apal del precio. En Hyperliquid, con margen aislado, está a (1/apal − mmr)/(1 − mmr·lado) con mmr = 1/(2·apal_max). Además CuentaTMI no tiene precio de liquidación.
- **Ubicación:** agresiva/tmi/ejecucion.py:152-172
- **Evidencia:** En las 2 769 operaciones de la capa B (tmi_historia.json), en el peor caso mmr = 1/(2·apal): 0 operaciones con el stop más allá de la liquidación; la distancia al stop tiene p50 0,56 %, p99 2,5 % y máximo 6,8 %, frente al 5 % de 10× con apal_max 10.
- **Reproducción:** Script en línea del informe (apartado 2.6): stop_frac = riesgo_usd/(sz0·entrada) frente a 1/(2·apal).
- **Esperado:** Comprobación con la fórmula de Hyperliquid (como agresiva/logica.precio_liquidacion).
- **Observado:** Aproximación sin mmr; comentario engañoso.
- **Causa raíz:** Simplificación al escribir la capa B.
- **Impacto técnico:** Ninguno con los stops actuales (stops de vela de 15 min, cortos).
- **Impacto financiero:** Ninguno medido.
- **Impacto operativo:** ninguno inmediato (simulado)
- **Solución:** Usar logica.precio_liquidacion con apal_max de la moneda y exigir liq más allá del stop con margen; o simular la liquidación en CuentaTMI.
- **Alternativas:** —
- **Efectos secundarios:** ninguno conocido
- **Dependencias:** ninguna
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Prueba con una moneda de 3× y un stop del 6 %.
- **Criterios de aceptación:** Ninguna orden con la liquidación antes del stop.
- **Fuentes:** https://hyperliquid.gitbook.io/hyperliquid-docs/trading/liquidations (leída directamente el 10/12/2026)
- **Revisión cruzada:**
  - A2: **confirma**, propone P3 (confianza alta, reproducido: no). Correcto y sin efecto medido.
  - A3: **confirma**, propone P3 (confianza media, reproducido: no). Hoy sin efecto, como dice A1.

### A1-G-103 · P3 · tmi_historia: caida_max_pct de la capa B (182,8 %) se calcula sobre la curva acumulada con reinicios tras quiebra

- **Auditor:** A1 · **categoría:** observabilidad · **componente:** agresiva/tmi/historia.py:informe_b
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** analisis_estatico
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** Tras una quiebra la cuenta se reinicia y la curva sigue acumulando: la caída máxima resultante pasa del 100 % y no se puede leer como caída de una cuenta.
- **Ubicación:** agresiva/tmi/historia.py:182-214
- **Evidencia:** tmi_historia.json (raíz): capa_b.caida_max_pct = 182,84 con 2 quiebras.
- **Reproducción:** Leer tmi_historia.json → capa_b.
- **Esperado:** Caída máxima por etapa (entre reinicios) y número de quiebras por separado.
- **Observado:** Una sola cifra > 100 %.
- **Causa raíz:** La curva no se parte por etapas.
- **Impacto técnico:** Métrica engañosa en el panel/informe.
- **Impacto financiero:** Ninguno.
- **Impacto operativo:** ninguno inmediato (simulado)
- **Solución:** Calcular la caída por etapa y mostrar el número de quiebras aparte.
- **Alternativas:** —
- **Efectos secundarios:** ninguno conocido
- **Dependencias:** ninguna
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Prueba con dos etapas sintéticas.
- **Criterios de aceptación:** caida_max_pct ≤ 100 % por etapa.
- **Revisión cruzada:**
  - A2: **confirma**, propone P3 (confianza alta, reproducido: no). Métrica mal definida, sin efecto en decisiones.
  - A3: **confirma**, propone P3 (confianza alta, reproducido: no). El panel enseña esa cifra al usuario (vista agresiva_tmi): es observabilidad engañosa visible, P3 correcto.

### A1-G-104 · P3 · Analista del TMI: rr_objetivo se mide desde el cierre y con el techo siguiente, no desde la entrada/1R como el Pine; parte de las 'divergencias' son un artefacto

- **Auditor:** A1 · **categoría:** observabilidad · **componente:** agresiva/tmi/analista.py
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** analisis_estatico
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** El analista determinista anota divergencias cuando el RR al objetivo es bajo; lo calcula con el precio de cierre de la vela y next_ceiling desde ahí, mientras que el Pine fija el objetivo como el primer nivel más allá de 1R − 0,02R desde el precio de llenado. Las dos medidas no son comparables.
- **Ubicación:** agresiva/tmi/analista.py
- **Evidencia:** Lectura de analista.py (rr_objetivo) frente al Pine 994-1007.
- **Reproducción:** Lectura de código.
- **Esperado:** Medir el RR con la misma definición que el Pine (entrada, stop y tgt del paquete).
- **Observado:** Medida distinta; las divergencias no indican un fallo del indicador.
- **Causa raíz:** Diseño del analista.
- **Impacto técnico:** Ruido en registro/tmi_analista.jsonl.
- **Impacto financiero:** Ninguno (no veta).
- **Impacto operativo:** ninguno inmediato (simulado)
- **Solución:** Usar trade.entry, trade.stop y trade.target del paquete.
- **Alternativas:** —
- **Efectos secundarios:** ninguno conocido
- **Dependencias:** ninguna
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Prueba con un paquete conocido.
- **Criterios de aceptación:** Sin divergencias por RR cuando el paquete cumple el Pine.
- **Fuentes:** roan-maverick/tradingview-mathematical-indicator@8a53719:mathematical-indicator.pine
- **Revisión cruzada:**
  - A2: **confirma**, propone P3 (confianza media, reproducido: no). P3: el analista del TMI es solo informativo.
  - A3: **confirma**, propone P3 (confianza baja, reproducido: no). Plausible; no verificado contra el Pine por mí.

### A1-G-106 · P3 · Agresiva: los backtests miden un universo distinto del que se opera (20-25 monedas por volumen de Binance frente a 9 de Hyperliquid); en el universo real la v5 es peor (−0,055 R) y no tiene ni ventaja bruta

- **Auditor:** A1 · **categoría:** validacion · **componente:** agresiva/historia.py (universo_por_dia) frente a agresiva/motor.py (_leer_mercado, volumen_min_usd con dayNtlVlm)
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** historia.py elige cada día las --monedas (20) de más volumen de BINANCE de los 7 días anteriores; el motor en vivo usa el volumen nocional de HYPERLIQUID (dayNtlVlm) con el mínimo de 20 M$, que hoy deja 9 monedas (BTC, ETH, HYPE, ZEC, SOL, ENA, NEAR, XRP, STRK). Las cifras del backtest (y las de la decisión v4/v5) no corresponden al universo operado.
- **Ubicación:** agresiva/historia.py:88-180; agresiva/motor.py:213-231; agresiva/logica.py:56-84
- **Evidencia:** resultados/1B_backtest_agresiva.json: con el universo de HL rehecho con velas diarias públicas de HL (top 25 con notional del día anterior ≥ 20 M$; media 8,9 monedas/día) la v5 da −0,055 R (n 5 300, 707 días, IC95 por días −0,086..−0,025), bruto +0,011 (IC −0,020..+0,040, inconcluyente); por año 2024 −0,001, 2025 −0,085, 2026 −0,063. Con el universo de Binance (25): −0,033 R, bruto +0,032 (IC +0,012..+0,052). En vivo: latencia media 6,0 s por el barrido de 9 monedas (resultados/1B_vivo_agresiva.json).
- **Reproducción:** python scripts/1B_bajar_hl1d.py <dir>; python scripts/1B_analisis_backtest_agresiva.py bt_agresiva.json salida.json <dir_hl1d>
- **Esperado:** Que el backtest use la misma regla de universo que el vivo (volumen de Hyperliquid) o que lo declare y lo mida aparte.
- **Observado:** Universo de Binance en historia.py y en el estudio 2021-2026.
- **Causa raíz:** Historia larga de velas solo en Binance; el universo de HL no se reconstruyó.
- **Impacto técnico:** Sobreestimación de la señal en el backtest (≈ 0,02 R por operación según mi reproducción).
- **Impacto financiero:** Ninguno real (simulado).
- **Impacto operativo:** ninguno inmediato (simulado)
- **Solución:** Añadir a historia.py la opción de universo por volumen de Hyperliquid (candleSnapshot 1d, público) y mostrar ambas cifras en el panel.
- **Alternativas:** —
- **Efectos secundarios:** ninguno conocido
- **Dependencias:** ninguna
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Prueba de universo_por_dia con volúmenes de HL sintéticos.
- **Criterios de aceptación:** agresiva_historia.json indica el universo usado y da la cifra con el universo de HL.
- **Revisión cruzada:**
  - A2: **confirma**, propone P3 (confianza alta, reproducido: no). Refuerza A1-G-105.
  - A3: **confirma**, propone P3 (confianza media, reproducido: no). Buen control. Es de datos y universo: refuerza que la elección de fuente y universo importa más en la agresiva (stops cortos) que en la principal.

### A1-G-107 · P3 · Agresiva: los controles no miden la señal: la gemela solo separa el tamaño y las piernas de referencia solo los filtros; falta control de dirección y de entrada al azar (mis controles: el lado contrario rinde igual que la señal)

- **Auditor:** A1 · **categoría:** validacion · **componente:** agresiva/cuenta.py (gemela, referencias), agresiva/logica.py (detectar_referencia)
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** La gemela usa las mismas entradas, stops y objetivos: su R por señal es idéntica a la de la agresiva (v5 en vivo: +0,026 en las dos), así que no dice nada de la calidad de la señal. Las piernas de referencia (ruptura sin filtros) miden lo que aportan los filtros, no la ruptura. No hay control de dirección (lado contrario o al azar) ni de momento (entrada al azar).
- **Ubicación:** agresiva/cuenta.py:152-263; agresiva/logica.py:186-209
- **Evidencia:** resultados/1B_backtest_agresiva.json (v5, 14 710 señales): señal −0,033 R; lado contrario −0,018 (IC −0,037..+0,001); lado al azar −0,023; resultados/1B_control_incondicional.json: entrada al azar sin condicionar (cualquier vela de la misma moneda en el universo, mismo stop) −0,096 (IC −0,115..−0,077). Lectura: el momento de la ruptura aporta ≈ +0,06 R frente al azar, pero la dirección no aporta nada; nada cubre los costes. Aviso: mis controles 'mismo día' (+0,102) y '7 días previos' (+0,039) están sesgados al alza (condicionados a la ruptura) y no se usan.
- **Reproducción:** python scripts/1B_backtest_agresiva.py <velas> bt.json; python scripts/1B_control_incondicional.py <velas> bt.json salida.json
- **Esperado:** Una pierna de referencia con el lado contrario (o al azar) y otra con entrada en una vela al azar, con la misma salida, para medir en vivo si la señal predice la dirección.
- **Observado:** Solo gemela (tamaño) y referencia sin filtros.
- **Causa raíz:** Diseño del experimento centrado en el apalancamiento.
- **Impacto técnico:** El experimento no puede distinguir 'señal' de 'volatilidad + salida'.
- **Impacto financiero:** Ninguno (simulado).
- **Impacto operativo:** ninguno inmediato (simulado)
- **Solución:** Añadir piernas de referencia 'lado contrario' y 'entrada al azar' (solo miden, 1×), como experimento aparte que no cambie las reglas v5.
- **Alternativas:** —
- **Efectos secundarios:** ninguno conocido
- **Dependencias:** ninguna
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Prueba de que las referencias nuevas no abren piernas operadas ni cambian la huella.
- **Criterios de aceptación:** El panel muestra señal frente a lado contrario y frente a azar con IC.
- **Revisión cruzada:**
  - A2: **confirma**, propone P3 (confianza alta, reproducido: no). Correcto.
  - A3: **confirma**, propone P3 (confianza media, reproducido: no). Supuesto estadístico bien planteado. A1 mismo avisa de que sus controles «mismo día» y «7 días previos» están sesgados: bien declarado.

### A1-G-109 · P3 · Reglas v3/v4/v5 elegidas mirando todo el periodo y con muestras en vivo pequeñas (retroceso n = 24): sesgo de selección; el método de filtrar no mejora fuera de muestra

- **Auditor:** A1 · **categoría:** validacion · **componente:** agresiva/logica.py (excluir_regla_lado, stop_min_operar_pct, reglas_archivadas); audit/agresiva/estudio/
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** Los filtros v4 se eligieron con 2021-2026 (el propio informe lo reconoce, RA-04). La v5 archivó retroceso_15m con 24 operaciones en vivo (−0,184 R, inconcluyente). Mi walk-forward del procedimiento 'elegir lado y stop mínimo con los años anteriores' da fuera de muestra: 2024 elige largos con stop ≥ 2,4 % (+0,006 R, inconcluyente); 2025 y 2026 ver resultados/1B_backtest_agresiva.json (walk_forward).
- **Ubicación:** agresiva/logica.py:56-84; agresiva/cuenta.py:CAMBIOS_V3..V5
- **Evidencia:** resultados/1B_backtest_agresiva.json → walk_forward; resultados/1B_vivo_agresiva.json → por_regla_lado.
- **Reproducción:** scripts/1B_analisis_backtest_agresiva.py
- **Esperado:** Reglas fijadas antes de ver los datos de prueba; decisiones en vivo con n suficiente.
- **Observado:** Filtros elegidos con todo el periodo; decisión de v5 con n = 24.
- **Causa raíz:** Iteración rápida sobre la misma historia y sobre pocos días en vivo.
- **Impacto técnico:** Las cifras 'v4/v5 pierden poco' son optimistas.
- **Impacto financiero:** Ninguno directo (simulado).
- **Impacto operativo:** ninguno inmediato (simulado)
- **Solución:** Prerregistrar cualquier cambio de reglas de la agresiva (como preregistro.py) y juzgarlo con datos posteriores.
- **Alternativas:** —
- **Efectos secundarios:** ninguno conocido
- **Dependencias:** ninguna
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** —
- **Criterios de aceptación:** Cada versión de reglas con fecha de registro y juicio solo con datos posteriores.
- **Revisión cruzada:**
  - A2: **confirma**, propone P3 (confianza alta, reproducido: no). Sesgo de selección reconocido por el propio proyecto.
  - A3: **confirma**, propone P3 (confianza media, reproducido: no). Coherente con RA-04 del propio proyecto.

### A1-G-110 · P3 · Stop: el filtro 'stop ≥ 2 %' y el techo del 3 % se contradicen; en vivo 30 de 42 operaciones v5 llevan el stop recortado a 3 % (dentro de 1,5 ATR)

- **Auditor:** A1 · **categoría:** estrategia · **componente:** agresiva/logica.py:plan, detectar_en
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** evidencia_parcial
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** stop_pct = clamp(1,5·ATR/precio, 0,8, 3). El filtro v4 selecciona monedas con ATR alto (stop ≥ 2 %) y el techo de 3 % estrecha el stop de las más volátiles por debajo de 1,5 ATR, justo donde el ruido es mayor. En el backtest la banda 2,5-3 % es la menos mala (−0,014 R frente a −0,056 R en 2-2,5 %), así que no hay daño medido.
- **Ubicación:** agresiva/logica.py:260-263; agresiva/logica.py:186-209
- **Evidencia:** resultados/1B_vivo_agresiva.json (stop_pct = 3,0 en 30/42 v5); resultados/1B_backtest_agresiva.json → por_lado_banda_anio.
- **Reproducción:** Contar stop_pct == 3.0 en las filas v5.
- **Esperado:** Una definición de stop coherente (o el techo explícitamente justificado).
- **Observado:** Dos reglas que tiran en sentidos opuestos.
- **Causa raíz:** El techo del 3 % viene de la v1 (estilo de los canales); el filtro de 2 % se añadió en la v4.
- **Impacto técnico:** Bajo; la banda recortada no rinde peor en la historia.
- **Impacto financiero:** No medido aparte.
- **Impacto operativo:** ninguno inmediato (simulado)
- **Solución:** Documentar el techo o medir en el backtest la variante sin techo (stop = 1,5 ATR) con las mismas entradas.
- **Alternativas:** —
- **Efectos secundarios:** ninguno conocido
- **Dependencias:** ninguna
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Backtest de la variante sin techo.
- **Criterios de aceptación:** Decisión documentada con cifras.
- **Revisión cruzada:**
  - A2: **confirma**, propone P3 (confianza alta, reproducido: no). El propio A1 dice que no hay daño medido: P3 correcto.
  - A3: **confirma**, propone P3 (confianza media, reproducido: no). —

### A1-G-111 · P3 · Agresiva: el apalancamiento no se comprueba contra el stop; con maxLeverage 20 (SOL, XRP) la liquidación (≈ 2,56 %) llega antes que un stop de 2,56-3 %

- **Auditor:** A1 · **categoría:** riesgo · **componente:** agresiva/logica.py:apal_tramos, tamano_agresiva, precio_liquidacion
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** apal = min(20, maxLeverage, tramo) sin mirar la distancia al stop. Con mmr = 1/(2·maxLev) = 2,5 % y apal 20, liq = e·(1 − 0,025/0,975) ≈ −2,56 % (largo). Un stop del 2,6-3 % queda detrás. La liquidación por el libro conserva el margen sobrante (pérdida parecida a la del stop), pero corta operaciones que podrían recuperarse. Fórmula comprobada algebraicamente frente a la de la documentación de Hyperliquid.
- **Ubicación:** agresiva/logica.py:271-303; agresiva/logica.py:319-332
- **Evidencia:** meta pública de Hyperliquid (09-10/12/2026): maxLeverage 20 = SOL y XRP, 25 = ETH, 40 = BTC. En vivo: 22 piernas con apal 20 (todas v1-v2 con stop 0,8 % salvo SOL v5 con stop 2,03 %); 0 liquidaciones; distancia mínima a liq 2,43 %.
- **Reproducción:** precio_liquidacion(1, e, 20, 20) frente a plan(...)['stop'] con ATR alto.
- **Esperado:** Bajar el apalancamiento hasta que la liquidación quede más allá del stop (como hace la capa B del TMI, aunque esa con una aproximación).
- **Observado:** Sin comprobación.
- **Causa raíz:** Diseño 'copiar el apalancamiento de los canales'.
- **Impacto técnico:** Operaciones cortadas por liquidación en monedas de 20×.
- **Impacto financiero:** Bajo (0 casos en vivo).
- **Impacto operativo:** ninguno inmediato (simulado)
- **Solución:** En tamano_agresiva, reducir apal mientras \|liq − e\| ≤ distancia al stop × 1,1.
- **Alternativas:** —
- **Efectos secundarios:** ninguno conocido
- **Dependencias:** ninguna
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Prueba con SOL (maxLev 20) y stop 2,9 %.
- **Criterios de aceptación:** Ninguna pierna con liq antes del stop.
- **Fuentes:** https://hyperliquid.gitbook.io/hyperliquid-docs/trading/liquidations (leída directamente el 10/12/2026)
- **Revisión cruzada:**
  - A2: **confirma**, propone P3 (confianza alta, reproducido: sí). Mecanismo comprobado aritméticamente. P3 porque es papel y separado del bot, pero antes de cualquier uso real es un fallo de gestión de riesgo.
  - A3: **confirma**, propone P3 (confianza media, reproducido: no). —

### A1-G-112 · P3 · vela_disparo toma el extremo MENOS adverso entre Hyperliquid y Binance: con diferencia de base persistente, los stops de un lado se disparan de menos (hipótesis)

- **Auditor:** A1 · **categoría:** ejecucion · **componente:** agresiva/logica.py:vela_disparo; agresiva/motor.py:_gestionar
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** hipotesis
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** Para un largo, l = min(max(l_HL, l_Binance), o, c). Si Binance cotiza sistemáticamente por encima de Hyperliquid, el mínimo de Binance casi nunca llega al stop y el stop solo salta cuando también lo hace en Binance. El precio de marca de Hyperliquid combina oráculo, libro propio y bolsas externas, así que la aproximación es razonable, pero el sesgo depende de la base de cada moneda y no está medido.
- **Ubicación:** agresiva/logica.py:362-375; agresiva/motor.py:287-305
- **Evidencia:** Lectura de código. No medible desde esta sesión: Binance devuelve 'restricted location'.
- **Reproducción:** En el PC del bot: comparar, para cada stop en vivo, la vela 1 min de HL, la de Binance y el markPx histórico.
- **Esperado:** Estimación medida del sesgo.
- **Observado:** Sin medir.
- **Causa raíz:** Aproximación del precio de marca.
- **Impacto técnico:** Posible optimismo del simulado en stops.
- **Impacto financiero:** Desconocido; probablemente pequeño.
- **Impacto operativo:** ninguno inmediato (simulado)
- **Solución:** Registrar markPx de Hyperliquid (metaAndAssetCtxs) en cada pasada y comparar con vela_disparo.
- **Alternativas:** —
- **Efectos secundarios:** ninguno conocido
- **Dependencias:** ninguna
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Comparación sobre 1 semana de datos.
- **Criterios de aceptación:** Sesgo medido < 0,02 R por operación.
- **Fuentes:** https://hyperliquid.gitbook.io/hyperliquid-docs/trading/liquidations (leída directamente el 10/12/2026)
- **Revisión cruzada:**
  - A2: **confirma**, propone P3 (confianza media, reproducido: no). Hipótesis bien razonada; falta medir la base real por moneda (A3 dejó A3_rc_hl_vs_binance.json, que podría servir).
  - A3: **confirma**, propone P3 (confianza baja, reproducido: sí). Ya no es solo hipótesis: hay evidencia parcial y el efecto es pequeño (pb frente a stops del 2-3 %).

### A1-G-113 · P3 · Riesgo del 5 % por operación con R ≤ 0: quiebra casi segura en meses (Monte Carlo 43 % a 90 días y 98,7 % a 365 días); incluso con R = 0 exacto, 69 % a 365 días

- **Auditor:** A1 · **categoría:** riesgo · **componente:** agresiva/logica.py:CFG_DEFECTO (riesgo_pct 5, apalancamiento 20); agresiva/cuenta.py (frenos)
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** Cuenta simulada con las operaciones v5 del backtest, cupo de 3, riesgo sobre el saldo realizado y los frenos del bot (15 % diario, pausa al −50 %, quiebra < 10 %). Monte Carlo remuestreando días (bloques de 1 y de 5 días, 2 000 réplicas). Con riesgo 5 %: P(quiebra) 0,7 % a 30 días, 43 % a 90, 84 % a 180 y 98,7 % a 365; mediana final a 90 días 0,16 × el saldo. Con 2 %: 0,2 % a 90 días y 65 % a 365. La historia real 2024, 2025 y 2026 quiebra a los 110-190 días con 5 %.
- **Ubicación:** agresiva/logica.py:56-84; agresiva/cuenta.py:110-147
- **Evidencia:** resultados/1B_backtest_agresiva.json → monte_carlo_v5, monte_carlo_v5_centrado_en_0, cuenta_v5_por_anio. El backtest del bot (agresiva_historia.json, 120 días, v4) da 29,9 % de quiebra en 121 días: mismo orden.
- **Reproducción:** scripts/1B_analisis_backtest_agresiva.py
- **Esperado:** Si el objetivo es 'ver si el estilo es viable', saber de antemano que la quiebra es lo esperable.
- **Observado:** La agresiva lleva −30 % de caída máxima en 15 días (panel 09/12).
- **Causa raíz:** Riesgo alto, varias operaciones al día y R ≤ 0: la varianza y la deriva negativa se componen.
- **Impacto técnico:** Quiebras y reinicios manuales.
- **Impacto financiero:** Ninguno (simulado). En real: pérdida casi segura del capital asignado.
- **Impacto operativo:** La cuenta pasará a 'quebrada' y exigirá --reiniciar.
- **Solución:** Mantenerla solo en simulado y no llevarla nunca a real; si se reduce el riesgo, documentarlo como versión nueva.
- **Alternativas:** —
- **Efectos secundarios:** ninguno conocido
- **Dependencias:** ninguna
- **Complejidad:** baja
- **Urgencia:** antes_de_real
- **Pruebas necesarias:** —
- **Criterios de aceptación:** Ninguna versión con riesgo ≥ 2 % y R ≤ 0 pasa a real.
- **Revisión cruzada:**
  - A2: **confirma**, propone P3 (confianza alta, reproducido: no). Es un experimento ficticio diseñado a propósito con riesgo alto; el hallazgo informa, no es defecto.
  - A3: **confirma**, propone P3 (confianza media, reproducido: no). El Monte Carlo remuestrea por días (bien). Antes de real sería P1; hoy es simulado.

### A1-G-114 · P3 · TMI: la paridad con TradingView no está demostrada; la réplica en Python sí coincide con una implementación independiente (10 267 de 10 267 operaciones)

- **Auditor:** A1 · **categoría:** validacion · **componente:** agresiva/tmi/indicador.py, pine.py, paridad.py
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** Mi implementación propia desde el Pine (sin importar agresiva/tmi) reproduce operación a operación las 10 267 operaciones de la capa A en 190 monedas (horas, precios, R y motivo). El criterio de empate de pivotes no cambia nada en 20 monedas; ZonaFija = zoneinfo en 2023-2026. Queda sin medir contra TradingView: datos de marcos superiores nativos frente a agregados, historia/calentamiento (TradingView ve toda la historia; el backtest desde 2023-01-01 y el vivo ~400 días de diarias y ~50 días de 15 min).
- **Ubicación:** agresiva/tmi/paridad.py; agresiva/tmi/indicador.py:292-560; audit/agresiva/tmi/PARIDAD.md
- **Evidencia:** resultados/1B_paridad_tmi_190.json, 1B_paridad_tmi_empate_estricto.json, 1B_paridad_mutaciones.json.
- **Reproducción:** scripts/1B_comparar_paridad.py, 1B_mutaciones_paridad.py, 1B_zonafija_vs_zoneinfo.py
- **Esperado:** Comparación con un export de TradingView (paridad.py --csv).
- **Observado:** paridad.py nunca ejecutado contra TradingView.
- **Causa raíz:** Falta el export.
- **Impacto técnico:** Riesgo residual bajo-medio en la equivalencia con el indicador original.
- **Impacto financiero:** Ninguno (paper).
- **Impacto operativo:** ninguno inmediato (simulado)
- **Solución:** Exportar desde TradingView 2-3 meses de BINANCE:XXXUSDT.P en 15 min con los plots del indicador y ejecutar paridad.py.
- **Alternativas:** —
- **Efectos secundarios:** ninguno conocido
- **Dependencias:** ninguna
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** paridad.py con el CSV.
- **Criterios de aceptación:** ≥ 99 % de velas con el mismo sesgo/estado y mismas operaciones.
- **Fuentes:** roan-maverick/tradingview-mathematical-indicator@8a53719:mathematical-indicator.pine; https://www.tradingview.com/pine-script-docs/concepts/sessions/ (leída directamente el 10/12/2026); https://www.tradingview.com/pine-script-docs/concepts/repainting/ (leída directamente el 10/12/2026)
- **Revisión cruzada:**
  - A2: **confirma**, propone P3 (confianza alta, reproducido: no). Añade una prueba independiente útil (réplica = implementación propia).
  - A3: **confirma**, propone P3 (confianza alta, reproducido: no). —

### A1-G-115 · P3 · TMI en vivo con historia corta: niveles de 15 min/1 h solo desde ~50 días y escalera semanal hecha con diarias de Hyperliquid; el vivo no reproduce el backtest

- **Auditor:** A1 · **categoría:** datos · **componente:** agresiva/tmi/vivo.py
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** analisis_estatico
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** MotorTMI siembra D/W/4H/1H y repasa 15 min desde un lunes dentro de las últimas 4 800 velas. Como los niveles persisten hasta romperse (y se guardan 3 por marco y lado), un nivel anterior al repaso que siga vivo en el backtest no existe en vivo, y las sesiones de los primeros días pueden diferir. No he medido cuánto (haría falta correr el indicador con historia completa y con historia cortada sobre las mismas velas).
- **Ubicación:** agresiva/tmi/vivo.py
- **Evidencia:** Lectura de vivo.py (inicio_repaso, VELAS_D/H/O, semanas()).
- **Reproducción:** —
- **Esperado:** Medir la divergencia historia completa/cortada.
- **Observado:** Sin medir.
- **Causa raíz:** Límite de 5 000 velas de candleSnapshot.
- **Impacto técnico:** Diferencias vivo/backtest.
- **Impacto financiero:** Ninguno (paper, 0 operaciones).
- **Impacto operativo:** ninguno inmediato (simulado)
- **Solución:** Prueba: correr Indicador con la historia completa de Binance y con la cortada a 50 días y contar operaciones distintas en las semanas siguientes.
- **Alternativas:** —
- **Efectos secundarios:** ninguno conocido
- **Dependencias:** ninguna
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** La descrita.
- **Criterios de aceptación:** Divergencia medida y documentada.
- **Revisión cruzada:**
  - A2: **confirma**, propone P3 (confianza media, reproducido: no). Plausible y sin cuantificar.
  - A3: **confirma**, propone P3 (confianza baja, reproducido: no). Une A1-G-115 con A2-E-010: la misma limitación de la API afecta a la siembra del TMI y a la recuperación de huecos del simulado.

### A1-Q-004 · P3 · El resultado de fuerza_4h depende de la fase arbitraria del rebalanceo (anclada al epoch): R medio entre −0,12 y +0,26 según la vela

- **Auditor:** A1 · **categoría:** validacion · **componente:** senales.m_fuerza (int(t // tf) % rebalanceo) y laboratorio (rejilla sin fase)
- **Severidad:** autor P2 → consolidada **P3** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 2
- **Origen:** fase1
- **Decisión del coordinador:** Coordinador: A2 y A3 coinciden en que las 12 fases no son muestras independientes: es una señal de fragilidad, no la prueba de que el resultado venga de la fase.
- **Descripción:** La vela de rebalanceo es la que cumple int(t_apertura/4h) % 84 == 0: una fase fija desde 1970. Con un rebalanceo cada 14 días y top 2, el resultado depende de qué día cae el rebalanceo. Ni el laboratorio ni la liga prueban otras fases, así que la elección de rebalanceo=84 frente a 42 mezcla la ventaja con la suerte de la fase.
- **Ubicación:** senales.py:202-204; senales.py:306-315
- **Evidencia:** Misma regla y parámetros, 12 fases (0, 7, …, 77 velas), población del laboratorio 2023-2026 (resultados/1A_backtest_resumen.json → fuerza_4h.fases): R medio 0,128 · −0,122 · 0,050 · 0,126 · 0,083 · 0,111 · 0,097 · 0,108 · −0,123 · 0,028 · −0,003 · 0,258 (media de fases ≈ +0,06; la fase vigente, 0, queda en el tercio alto).
- **Reproducción:** scripts/1A_backtest.py (bucle 'fuerza: fases'; clase Desfase).
- **Esperado:** La validación de una cartera con rebalanceo periódico promedia (o escalona) las fases, o al menos informa la dispersión entre fases.
- **Observado:** Se valida y opera una sola fase; su resultado es una muestra de una distribución con dispersión del mismo orden que la ventaja.
- **Causa raíz:** Diseño del rebalanceo por módulo del tiempo (sencillo y determinista) sin análisis de sensibilidad de fase.
- **Impacto técnico:** Veredictos de fuerza (y de momentum, que usa la misma regla) inestables; PBO 0,557 en el laboratorio es coherente con ello.
- **Impacto financiero:** Ninguno directo (simulado).
- **Impacto operativo:** Ninguno.
- **Solución:** Escalonar la cartera (n subcarteras desfasadas rebalanceo/n velas, cada una con 1/n del riesgo) en laboratorio y vivo, o promediar el resultado sobre fases en el laboratorio y en la liga.
- **Alternativas:** Publicar en estrategia_elegida.json el R medio por fase como robustez.
- **Efectos secundarios:** Cambia la huella de senales.py y laboratorio.py.
- **Dependencias:** Ninguna.
- **Complejidad:** media
- **Urgencia:** proxima_fase
- **Pruebas necesarias:** Prueba de lookahead (tests/test_lookahead.py) extendida a las fases.
- **Criterios de aceptación:** El veredicto de fuerza (y momentum) se calcula con todas las fases o con la cartera escalonada.
- **Fuentes:** auditoria_integral_2026-12/auditor1/resultados/1A_backtest_resumen.json
- **Revisión cruzada:**
  - A2: **discute**, propone P3 (confianza media, reproducido: no). Es una señal de fragilidad, no una prueba de que el resultado venga de la fase. P3.
  - A3: **confirma**, propone P2 (confianza media, reproducido: no). La lectura «depende de la fase» es correcta. La conclusión útil es que la fase vigente no es especial y que el resultado de una sola fase no es fiable.

### A1-Q-007 · P3 · Deslizamiento de entrada y nota de proceso contaminados por la ampliación: la media de entrada mezcla la compra original con la piramidación

- **Auditor:** A1 · **categoría:** observabilidad · **componente:** ledger.operaciones (resumen de una operación) y revision_proceso (nota y calibración del deslizamiento)
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** evidencia_parcial
- **Consenso:** confirmado por 3 · **grupo:** G06 Precio de entrada mezclado con la ampliación
- **Origen:** fase1
- **Descripción:** El resumen del ledger calcula precio_medio_entrada con fills_entrada, que incluye los fills de rol 'ampliacion' (piramidación, en otro momento y a otro precio). Después compara esa media con precio_referencia (el precio de la señal) para calcular deslizamiento_entrada_pct. En una operación ampliada, el 'deslizamiento' incluye todo lo que se movió el precio hasta la ampliación. revision_proceso lo usa para la nota de proceso y para la calibración del deslizamiento por tipo de entrada (pendiente 5 de CLAUDE.md). También lo consume replica_piloto._distancia_stop (riesgo_inicial / (precio_medio_entrada × tam_entrada)), que mezcla la ampliación al estimar la distancia del stop.
- **Ubicación:** ledger.py:455-485; revision_proceso.py:95-100; revision_proceso.py:200-210; replica_piloto.py:_distancia_stop
- **Evidencia:** GET /api/operacion de op-20261126160220-6f8b7a (XMR, corto, ruptura): precio_referencia 454,45; fills de la entrada original ≈ 453,35; ampliación de 0,04 a 406,10; precio_medio_entrada 437,73 → deslizamiento_entrada_pct 3,68 % y proceso.medidas.deslizamiento_entrada_pb 367,9. El deslizamiento real de la entrada original es ≈ 0,24 %. Detalle en la carpeta privada (vivo/det/).
- **Reproducción:** GET /api/operacion?id=op-20261126160220-6f8b7a y comparar fills_entrada (sin rol ampliacion) con precio_referencia.
- **Esperado:** El deslizamiento de entrada se mide solo con los fills de la entrada original (los de rol 'ampliacion' ya están en fills_ampliacion).
- **Observado:** La media incluye la ampliación; una operación con piramidación aparece con 368 pb de deslizamiento.
- **Causa raíz:** Al añadir la piramidación (19/11), los fills 'ampliacion' se hicieron contar como entrada para el tamaño y el PnL, sin separar la métrica de deslizamiento.
- **Impacto técnico:** Sesga la media de deslizamiento y la calibración por tipo de entrada; la nota de proceso de las ampliadas no es fiable.
- **Impacto financiero:** Ninguno directo. Si se usara para calibrar costes del simulador, sobreestimaría el deslizamiento.
- **Impacto operativo:** Confunde la revisión de operaciones en el panel.
- **Solución:** En ledger.operaciones, calcular deslizamiento_entrada_pct con los fills de entrada que no tienen rol 'ampliacion' (o con la media antes de la primera ampliación); mantener precio_medio_entrada como está para el PnL.
- **Alternativas:** Excluir de la calibración de revision_proceso las operaciones con 'ampliacion'.
- **Efectos secundarios:** ledger.py está en la huella: reinicia la evidencia.
- **Dependencias:** Ninguna.
- **Complejidad:** baja
- **Urgencia:** proxima_fase
- **Pruebas necesarias:** Prueba con una operación sintética con una ampliación a otro precio: el deslizamiento no cambia al añadirla.
- **Criterios de aceptación:** XMR op-20261126160220-6f8b7a da ≈ 24 pb de deslizamiento al recalcular.
- **Revisión cruzada:**
  - A2: **confirma**, propone P3 (confianza alta, reproducido: no). Duplicado en lo esencial de A3-U-008 (misma causa, vista desde el panel).
  - A3: **confirma**, propone P3 (confianza media, reproducido: no). Visible para el usuario: la ficha de XMR enseña un deslizamiento del 3,68 % que no ocurrió. Es observabilidad engañosa en el panel; P3 por ser una sola operación.

### A1-Q-008 · P3 · Posiciones abiertas por una vía ya archivada (cartera de funding) ocupan los 3 huecos del experimento: 13 señales de ruptura_4h descartadas en 36 h

- **Auditor:** A1 · **categoría:** ejecucion · **componente:** bot.procesar_candidatas (comprobar_agregados con todas las posiciones) y transición de configuración del 03/12
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** evidencia_parcial
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** Desde el 03/12 a las 07:42 UTC solo deben operar ruptura_4h y fuerza_4h con 3 posiciones como máximo. Seguían abiertas dos posiciones de la cartera de funding, ya archivada (P01-T04), del 30/11: TRUMP largo y PONS corto (PONS ni siquiera está en los 10 mercados del piloto). Estuvieron abiertas hasta su tiempo máximo (07/12 01:00). Con el corto de HYPE (ruptura_4h, 03/12) se llenaron los 3 huecos.
- **Ubicación:** bot.py:999-1001; bot.py:1113-1122; riesgo.py:373-411
- **Evidencia:** GET /api/operaciones (rechazadas): del 03/12 12:04 al 05/12 00:03 UTC, 13 señales de ruptura_4h (BTC, ETH, SOL y XRP, cortos) descartadas con 'máximo de posiciones abiertas (3)'; dos de ellas también por correlación 0,80-0,81 con HYPE. Cerradas: PONS S y TRUMP L, cartera_funding_4h, abiertas el 30/11 00:02 y cerradas el 07/12 01:00 por tiempo máximo. Las rechazadas no traen r_modelado: no se sabe qué habrían dado.
- **Reproducción:** GET /api/operaciones?estado=rechazada (filtrar estrategia ruptura_4h desde 2026-12-03) y ?estado=cerrada (cartera_funding_4h).
- **Esperado:** Una configuración nueva de validación arranca con sus huecos libres, o las posiciones heredadas se distinguen al juzgar el experimento (y sus descartes se marcan como 'por herencia').
- **Observado:** El experimento perdió la mayor parte de sus señales durante 36 h por posiciones de una vía archivada.
- **Causa raíz:** Los cambios de configuración no tienen plan de transición para las posiciones abiertas por vías que dejan de operar.
- **Impacto técnico:** Muestra del experimento reducida y sesgada (se tomó la primera señal y se perdieron las siguientes, todas del mismo lado).
- **Impacto financiero:** Ninguno en simulado.
- **Impacto operativo:** Las conclusiones de la liga y del preregistro para ruptura_4h tardarán más.
- **Solución:** Decisión de Roberto entre: (a) al cambiar la configuración de validación, cerrar en simulado las posiciones de vías archivadas, o (b) dejar que sigan, pero que el motivo del descarte diga 'hueco ocupado por posición heredada' y que la liga los cuente aparte.
- **Alternativas:** Que las posiciones heredadas no cuenten para max_posiciones (sí para el riesgo abierto y el salto).
- **Efectos secundarios:** (a) cierra posiciones antes de su salida; (alternativa) permite más exposición durante la transición.
- **Dependencias:** Ninguna.
- **Complejidad:** baja
- **Urgencia:** proxima_fase
- **Pruebas necesarias:** Prueba con una posición de cartera_funding abierta y una señal de ruptura: el motivo identifica la herencia.
- **Criterios de aceptación:** Tras un cambio de configuración, los descartes por hueco ocupado por posiciones heredadas se distinguen en el ledger y en el panel.
- **Fuentes:** auditoria_integral_2026-12/auditor1/informe_1A.md#44-anomalías
- **Revisión cruzada:**
  - A2: **confirma**, propone P3 (confianza media, reproducido: no). Correcto y ya resuelto por el paso del tiempo; desde el 05/12 la causa de no entrar es otra (stops > 12 %, A3-U-003).
  - A3: **confirma**, propone P3 (confianza media, reproducido: no). En el panel, la Mesa dice «máximo de posiciones» pero no QUÉ posiciones ocupan los huecos ni que son de una vía archivada.

### A1-Q-009 · P3 · La cuenta simulada 'confirmatoria' no replica dos frenos del real (pérdida diaria 3 % y tope de 46 $) y el control de desplome deja sin cubrir los saltos más allá del 10 % del stop

- **Auditor:** A1 · **categoría:** riesgo · **componente:** riesgo.limites_efectivos, riesgo.suelo_emergencia y riesgo.comprobar_salto
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** Con simulado.limites='piloto', limites_efectivos solo copia del piloto 4 claves: riesgo por operación, riesgo abierto, posiciones y apalancamiento. No aplica TECHOS_REAL['perdida_diaria_max_pct'] (3 %): el simulado usa el 6 % de configuracion.DEFECTOS. Tampoco aplica perdida_max_usd (46 $): suelo_emergencia solo lo usa con modo='real'. Además, comprobar_salto acota la pérdida conjunta de un lado al 20 % suponiendo que cada stop llena en su precio límite (disparo ± 10 %); un salto mayor no está cubierto. Con stops del 1,5 %, 3 posiciones del mismo lado pasan el control y un salto del 20 % costaría ~35 % de la cuenta.
- **Ubicación:** riesgo.py:537-557; riesgo.py:516-530; riesgo.py:320-370; configuracion.py:78-80
- **Evidencia:** scripts/1A_escenarios_riesgo.py → resultados/1A_escenarios_riesgo.json (dimensionado del bot, 232 $, límites del piloto): salto del 20 % con 3 posiciones del mismo lado → −42,1 % (sl 0,5 %, la tercera la bloquea comprobar_salto), −34,6 % (sl 1,5 %, no la bloquea: 19,6 % con stop en límite), −18,6 % (sl 3 %), −9,6 % (6 %), −4,9 % (12 %). Racha de 10 pérdidas: −6,1 % al 1 % con gestión de capital; −13,8 % al 3 %. La réplica del piloto (replica_piloto.py, RA-03) sí aplica los frenos del real a posteriori, sobre lo realizado.
- **Reproducción:** python scripts/1A_escenarios_riesgo.py <copia> resultados/1A_escenarios_riesgo.json
- **Esperado:** Si el simulado es la evidencia confirmatoria del piloto real (P08-T01), aplica los mismos frenos que el real o publica el resultado como si los aplicara.
- **Observado:** Paridad parcial; el riesgo de cola por salto solo está acotado mientras las estrategias activas tengan stops anchos (hoy, del 5 al 12 % con 2,5 ATR de 4 h).
- **Causa raíz:** P08-T01 copió los límites de tamaño, pero no los frenos de pérdida; comprobar_salto se diseñó con la hipótesis de llenado dentro de la tolerancia (lo dice SIN_TOPE).
- **Impacto técnico:** Días que en real se habrían parado siguen generando operaciones en simulado.
- **Impacto financiero:** Hoy bajo (1 % por operación, stops anchos). Si se activaran estrategias de 1 h con stops estrechos, el desplome conjunto podría costar ~35 % de la cuenta.
- **Impacto operativo:** Ninguno inmediato.
- **Solución:** Con limites='piloto', aplicar también perdida_diaria_max_pct = min(simulado, techo real) y perdida_max_usd en simulado; en comprobar_salto, añadir un escenario de salto fijo (p. ej. 20 % del precio) con todas las posiciones del lado, o exigir una distancia mínima de stop cuando hay ≥ 2 posiciones del mismo lado.
- **Alternativas:** Mantenerlo y publicar en la vista del piloto las operaciones que el real no habría abierto por esos frenos (ya lo hace replica_piloto con lo realizado).
- **Efectos secundarios:** Puede reducir las entradas del simulado (regla de Roberto: decide él).
- **Dependencias:** Ninguna.
- **Complejidad:** baja
- **Urgencia:** antes_de_real
- **Pruebas necesarias:** Prueba de limites_efectivos con simulado/piloto: perdida_diaria_max_pct ≤ 3; prueba de comprobar_salto con salto del 20 %.
- **Criterios de aceptación:** El simulado con límites del piloto aplica los mismos frenos que el real, y el escenario de salto del 20 % no pasa del límite fijado.
- **Fuentes:** auditoria_integral_2026-12/auditor1/resultados/1A_escenarios_riesgo.json; auditoria_integral_2026-12/auditor1/scripts/1A_escenarios_riesgo.py
- **Revisión cruzada:**
  - A2: **confirma**, propone P3 (confianza alta, reproducido: no). Urgencia antes_de_real.
  - A3: **confirma**, propone P3 (confianza media, reproducido: no). Supuesto de A1 a revisar: un salto del 20 % simultáneo en 3 posiciones del mismo lado. Es un escenario de estrés, no una probabilidad. Correcto como estrés. Antes de real: P2.

### A1-Q-011 · P3 · Deflated Sharpe incoherente: el laboratorio usa N = 1 098 variantes con la varianza de una rejilla de 16-24, y la liga N = 27 familias; un PBO de 0 no implica ventaja

- **Auditor:** A1 · **categoría:** validacion · **componente:** validacion.deflated_sharpe / varianza_sharpe / pbo; llamadas en laboratorio y liga
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** analisis_estatico
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** El DSR de Bailey y López de Prado usa N intentos y la varianza de sus Sharpe. El laboratorio pasa N = reg_var.total() (1 098, todas las variantes de todos los módulos y de la investigación) y var_sr = la varianza de la rejilla del módulo (16 o 24 combinaciones de parámetros muy correlacionadas). La liga (A-04, 02/12) pasa N = 27 familias y ninguna varianza (usa 1/(T−1)). La misma estrategia tiene dos listones de Sharpe distintos según quién la juzgue. El PBO (CSCV) de ruptura es 0,0 porque la rejilla es heterogénea (sl_atr 1,5 pierde siempre): el mejor dentro de muestra cae siempre en la mitad buena fuera, pero eso no dice que haya ventaja. Además, la liga calcula el DSR sobre la serie de R por operación (liga_metricas.metricas), y el laboratorio sobre la serie de R sumado por día con operaciones: la unidad estadística también cambia. Hay además una tercera implementación del DSR en estudios_ext/metricas.sharpe_deflactado (estudios A y B), que calcula SR0 con la desviación de estimación del propio Sharpe en lugar de la dispersión de los Sharpe entre pruebas, con n_pruebas = 3 (los tres estudios) [E].
- **Ubicación:** validacion.py:1009-1029; validacion.py:1032-1072; laboratorio.py:1531-1535; bot.py:2164-2174; liga_metricas.py:163; estudios_ext/metricas.py:63-80
- **Evidencia:** estrategia_elegida.json (29/11): ruptura_4h DSR 0,0 (sharpe 0,027 frente a umbral 0,375, n_pruebas 1 098, 470 días), PBO 0,0 (16 intentos); fuerza_4h DSR 0,041, PBO 0,557 (24 intentos). Mi rejilla (resultados/1A_backtest_resumen.json): con sl_atr 1,5, R de −0,20 a −0,22 (t −6 a −10) frente a ≈ 0 en el resto.
- **Reproducción:** Leer validacion.py:1009-1072 y laboratorio.py:1531-1535; comparar con bot.py:2168-2174.
- **Esperado:** Un solo N y una varianza coherentes con él (la varianza de los Sharpe de las N pruebas que cuentan), iguales en el laboratorio y en la liga; el PBO se publica junto a la dispersión de la rejilla y no como prueba de robustez.
- **Observado:** Dos N distintos; varianza de otra población; un PBO de 0 que el lector puede tomar por robustez.
- **Causa raíz:** CP-A03 (laboratorio) y A-04 (liga) se resolvieron en momentos distintos con criterios distintos.
- **Impacto técnico:** Hoy no cambia ningún veredicto (todas fallan otras reglas); si una estrategia se acercara al listón, el resultado dependería de quién la juzgue.
- **Impacto financiero:** Ninguno directo.
- **Impacto operativo:** Ninguno inmediato.
- **Solución:** Usar el mismo N en los dos sitios (el de familias, que es lo que decidió Roberto) y, si se usa la varianza de la rejilla, documentar que es una aproximación; añadir al PBO el número de combinaciones que dominan (p. ej. 'mejor IS siempre fuera de sl_atr 1,5').
- **Alternativas:** Calcular la varianza con los Sharpe de los representantes de cada familia.
- **Efectos secundarios:** validacion.py y laboratorio.py están en la huella.
- **Dependencias:** A1-Q-001.
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Prueba de que el DSR del laboratorio y el de la liga coinciden con la misma serie.
- **Criterios de aceptación:** El laboratorio y la liga publican el mismo n_pruebas para la misma estrategia.
- **Fuentes:** Bailey, D. y López de Prado, M. (2014), 'The Deflated Sharpe Ratio', Journal of Portfolio Management 40(5) [cita de memoria; véase el apartado 7 del informe]
- **Revisión cruzada:**
  - A2: **confirma**, propone P3 (confianza alta, reproducido: no). Correcto.
  - A3: **confirma**, propone P3 (confianza media, reproducido: no). Coincide con mi A3-I-004 en el patrón de fondo: cada componente tiene su propia estadística con supuestos distintos.

### A1-Q-012 · P3 · La vía de cada operación se etiqueta 'cerebro_exploracion' aunque desde el 30/11 el cerebro solo mide: el desglose 'Por vía' del panel atribuye mal las operaciones

- **Auditor:** A1 · **categoría:** observabilidad · **componente:** ledger.via_decision frente a bot.procesar_candidatas (ADR-001: el cerebro solo mide)
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** evidencia_parcial
- **Consenso:** confirmado por 3 · **grupo:** G07 Vía «cerebro» cuando el cerebro solo mide (secundario)
- **Origen:** fase1
- **Descripción:** Desde ADR-001 (30/11) abre lo que está en SIMULADO_VALIDACION y el cerebro solo mide (plan['cerebro']['solo_mide'] = True). Pero via_decision sigue deduciendo la vía del bloque del cerebro: con cer.exploracion = true devuelve 'cerebro_exploracion' y, con una predicción sin abstención, 'cerebro'. No mira estado_estrategia ni solo_mide. replica_piloto (nivel 3, 'reglas_real') solo admite VIAS_REAL = ('cerebro', 'memoria'): tras ADR-001, una estrategia promovida que opere por su estado quedaría fuera por la vía ('cerebro_exploracion') o dentro por una etiqueta equivocada.
- **Ubicación:** ledger.py:286-305; bot.py:1016-1024; replica_piloto.py:VIAS_REAL; replica_piloto.py:calcular
- **Evidencia:** GET /api/operacion de op-20261203081359-2671de (HYPE, ruptura_4h, 03/12): plan.estado_estrategia = 'SIMULADO_VALIDACION', cerebro.exploracion = true → via = 'cerebro_exploracion'. El desglose por vía de /api/vias mezcla así operaciones de antes y después de ADR-001 bajo la misma etiqueta.
- **Reproducción:** GET /api/operacion?id=op-20261203081359-2671de; aplicar ledger.via_decision a su decision.
- **Esperado:** via = 'estado_estrategia' (o 'simulado_validacion') cuando la decisión la toma el estado formal y el cerebro solo mide.
- **Observado:** La vía se atribuye al cerebro.
- **Causa raíz:** ADR-001 cambió quién decide sin actualizar via_decision.
- **Impacto técnico:** Las métricas por vía (panel, R-07) no separan las evidencias como pretendían.
- **Impacto financiero:** Ninguno.
- **Impacto operativo:** Lecturas erróneas del panel (p. ej. 'el cerebro en exploración gana').
- **Solución:** En via_decision, si plan.cerebro.solo_mide o plan.estado_estrategia está en los niveles que abren, devolver esa vía ('estado:SIMULADO_VALIDACION' o 'liga:<nivel>').
- **Alternativas:** Que el panel corte /api/vias en el 30/11.
- **Efectos secundarios:** ledger.py está en la huella.
- **Dependencias:** Ninguna.
- **Complejidad:** baja
- **Urgencia:** proxima_fase
- **Pruebas necesarias:** Prueba de via_decision con un plan con solo_mide True.
- **Criterios de aceptación:** La operación HYPE del 03/12 aparece con la vía del estado, no del cerebro.
- **Revisión cruzada:**
  - A2: **confirma**, propone P3 (confianza alta, reproducido: no). Duplicado en lo esencial de A3-U-002 (mismo origen).
  - A3: **confirma**, propone P3 (confianza alta, reproducido: no). Lo enlazo con A3-U-002: los dos juntos hacen que el usuario atribuya al cerebro operaciones que decidió la configuración.

### A1-Q-013 · P3 · El preregistro formal de ruptura_4h_regimen describe una salida que no es la del módulo y solo tiene potencia para ventajas ≥ 0,73 R; además no avanza mientras el laboratorio esté caído

- **Auditor:** A1 · **categoría:** validacion · **componente:** preregistro.PRERREGISTRO_RUPTURA_REGIMEN y HIPOTESIS
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** analisis_estatico
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** PRERREGISTRO_RUPTURA_REGIMEN dice 'salida estándar del bot (tp1 1R parcial, objetivo 2,5R, trailing 1R, tiempo máximo)'. La salida del módulo ruptura es otra: tp1 1,5 R con el 50 %, paso a sin pérdidas a 1,0 R (del bloque global), trailing 1,5 R, objetivo 4 R y 30 velas. La huella (HIPOTESIS) no incluye la salida, que va ligada a la versión del módulo. Con σ = 1,336 R y n = 30, la ventaja mínima detectable es 0,73 R (el propio texto lo dice); mi backtest da +0,02 R para la población operada, así que la hipótesis acabará casi seguro 'rechazada' sin informar de ventajas realistas. Se juzga con operaciones que genera el laboratorio, que se cae desde el 30/11 (A1-Q-001): no avanza.
- **Ubicación:** preregistro.py:44-68; preregistro.py:241-266; senales.py:137-150
- **Evidencia:** preregistro.py:247-248 frente a senales.MODULOS['ruptura'] (apartado 2.1 del informe); preregistro.py:251-264; resultados/1A_backtest_resumen.json.
- **Reproducción:** Leer preregistro.py:241-266 y senales.py (salida de ruptura).
- **Esperado:** El preregistro describe la regla exacta que se juzga y su potencia es adecuada a la ventaja plausible (≤ 0,2 R), o declara que solo sirve para descartar ventajas grandes.
- **Observado:** Descripción incorrecta de la salida; una prueba con potencia para 0,73 R puede 'rechazar y enviar al cementerio' una estrategia con una ventaja pequeña real.
- **Causa raíz:** El formulario P05-T02 se redactó a mano sin generarlo desde la definición del módulo.
- **Impacto técnico:** Un veredicto 'rechazada' se interpretará como evidencia en contra cuando solo descarta ventajas grandes.
- **Impacto financiero:** Ninguno.
- **Impacto operativo:** Ninguno inmediato.
- **Solución:** Generar el texto de entrada_salida desde senales.MODULOS[...]['salida'] y la versión; publicar junto al veredicto la ventaja mínima detectable; no archivar una estrategia por un 'rechazada' con potencia insuficiente.
- **Alternativas:** Preregistrar con n mayor (≈ 390 operaciones para 0,2 R con σ 1,336, α 5 %/3 y potencia 0,8) y aceptar el plazo.
- **Efectos secundarios:** Cambiar el texto no cambia la huella de HIPOTESIS.
- **Dependencias:** A1-Q-001.
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Prueba de que el texto de salida del preregistro coincide con la salida del módulo y versión registrados.
- **Criterios de aceptación:** El preregistro muestra la salida real y la ventaja mínima detectable.
- **Revisión cruzada:**
  - A2: **confirma**, propone P3 (confianza media, reproducido: no). Plausible.
  - A3: **confirma**, propone P3 (confianza media, reproducido: no). El panel muestra el preregistro como «acumulando X de 30» con barra de progreso: transmite que a los 30 habrá respuesta, cuando a los 30 solo se detectarían ventajas enormes (A3-U-024).

### A1-Q-014 · P3 · Las puertas de la liga usan un IC bootstrap i.i.d. por operación: con operaciones agrupadas (mismo día y mismo lado) el intervalo es demasiado estrecho y la puerta, más permisiva que el laboratorio

- **Auditor:** A1 · **categoría:** validacion · **componente:** referencias.ic_bootstrap (usado por liga_metricas._ic para ic_r_neto e ic_uplift)
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** Las puertas de la liga exigen 'extremo inferior del IC90 del R neto > 0' y un IC del uplift. Ese IC se calcula remuestreando operaciones una a una (i.i.d.). Las operaciones de las estrategias direccionales llegan en racimos: varias en el mismo cierre de 4 h, del mismo lado y con correlación > 0,6 entre monedas. Por ejemplo, del 03 al 05/12 hubo 13 cortos de ruptura en BTC, ETH, SOL y XRP. El laboratorio, en cambio, usa bootstrap por bloques y t por días (validacion.bootstrap_bloques, veredicto); la liga cuenta n_efectivo, pero no lo usa para el IC. Como la liga promociona sola (a niveles simulados), esta es la regla que mueve las estrategias.
- **Ubicación:** referencias.py:ic_bootstrap; liga_metricas.py:_ic; liga_metricas.py:metricas; liga_metricas.py:condiciones; liga_politica.py:_puerta_direccional
- **Evidencia:** Código: referencias.ic_bootstrap muestrea difs[rng.randrange(n)] sin bloques; liga_metricas._ic lo usa para ic_r_neto e ic_uplift; las condiciones 'ic' y 'uplift_ic' son obligatorias en las tres puertas direccionales. Con mis backtests (resultados/1A_bt_*.csv), IC90 del R medio i.i.d. frente a bootstrap por bloques de 10 operaciones (validacion.bootstrap_bloques): ruptura «lab» (2 901 operaciones, 3,6 por día con operaciones) [−0,044; +0,019] frente a [−0,074; +0,049], la mitad de ancho; ruptura «prod» (586, 1,8 por día) [−0,055; +0,096] frente a [−0,077; +0,126], un 25 % más estrecho. En vivo: 79 descartes por correlación y racimos de cortos del mismo cierre (apartados 4.4 y 5.2).
- **Reproducción:** Con la copia: referencias.ic_bootstrap(xs, 2000, 12345, 0.90) frente a validacion.bootstrap_bloques(xs, 10, 1000, 12345) sobre la columna r de resultados/1A_bt_ruptura_lab.csv ordenada por t.
- **Esperado:** La misma unidad de independencia que el laboratorio (días o bloques) para el IC de las puertas.
- **Observado:** IC i.i.d. por operación.
- **Causa raíz:** referencias.ic_bootstrap se escribió para comparar políticas emparejadas por señal y se reutilizó en la liga.
- **Impacto técnico:** Puertas de la liga algo más fáciles de pasar que el laboratorio con el mismo resultado medio.
- **Impacto financiero:** Ninguno directo (los niveles son simulados, ≤ 1 %).
- **Impacto operativo:** Promociones simuladas con menos evidencia de la que dicen.
- **Solución:** En liga_metricas._ic usar validacion.bootstrap_bloques sobre la serie diaria (o por bloques de fechas), como el laboratorio.
- **Alternativas:** Mantener el i.i.d., pero exigir además t por días ≥ umbral.
- **Efectos secundarios:** Ralentiza las promociones de la liga.
- **Dependencias:** Ninguna.
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Prueba con una muestra sintética en racimos: el IC por bloques es más ancho que el i.i.d.
- **Criterios de aceptación:** Las puertas de la liga publican el IC con la unidad de independencia declarada.
- **Revisión cruzada:**
  - A2: **confirma**, propone P3 (confianza alta, reproducido: no). Correcto.
  - A3: **confirma**, propone P3 (confianza alta, reproducido: no). De acuerdo con P3 hoy (la liga solo promueve a simulado). Cuidado: los IC del panel heredan este defecto y se presentan con el mismo aspecto que los del laboratorio.

### A1-Q-015 · P3 · El laboratorio elige las ballenas candidatas con la tabla de líderes de hoy (PnL del mes > 0 y PnL histórico ≥ 500 k$) y mide su pasado: sesgo de supervivencia y de selección por resultado

- **Auditor:** A1 · **categoría:** validacion · **componente:** laboratorio.descargar_ballenas / probar_ballenas y seleccion.elegir_ballenas
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** analisis_estatico
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** descargar_ballenas obtiene el grupo de candidatas con elegir_ballenas sobre el ranking ACTUAL (valor ≥ 500 k$, PnL histórico ≥ 500 k$, PnL del mes > 0, día no muy negativo) y descarga su historial de órdenes para medir si sus cargas pasadas anticipan el precio. Las cuentas que perdieron o desaparecieron no pueden entrar: el universo está elegido por el resultado. probar_ballenas separa una mitad para puntuar, pero sobre ese universo sesgado; predictivas_finales se puntúa con todo el periodo. El rasgo flujo_ballenas del cerebro (laboratorio.py:204) hereda el sesgo.
- **Ubicación:** laboratorio.py:898-924; laboratorio.py:1001-1040; laboratorio.py:204; seleccion.py:79-128
- **Evidencia:** Lectura de laboratorio.py:898-924 (elegir_ballenas(c, post, ranking, ...)) y seleccion.py:116-128 (filtros por pnl_mes > 0 y pnl_total).
- **Reproducción:** Leer el código citado.
- **Esperado:** Universo de ballenas point-in-time: candidatas elegidas con la información disponible en cada fecha (p. ej. guardar instantáneas diarias del ranking desde ahora) o, como mínimo, declarar el sesgo en el veredicto.
- **Observado:** Selección con información posterior.
- **Causa raíz:** No hay histórico del ranking: se usa el de hoy por comodidad.
- **Impacto técnico:** Cualquier resultado positivo de ballenas en el laboratorio está inflado.
- **Impacto financiero:** Ninguno hoy (P01-T03: las ballenas solo observan).
- **Impacto operativo:** Ninguno inmediato.
- **Solución:** Guardar a diario el ranking (ya se descarga) y, cuando haya historia, elegir el grupo de cada periodo con el ranking de su fecha; hasta entonces, marcar el veredicto de ballenas como 'sesgado por supervivencia' y no usarlo para reactivarlas.
- **Alternativas:** Medir las ballenas solo hacia delante (sombra), con el grupo fijado de antemano.
- **Efectos secundarios:** Ninguno.
- **Dependencias:** A1-Q-001.
- **Complejidad:** media
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Prueba de que el grupo usado para un periodo solo depende de rankings anteriores a ese periodo.
- **Criterios de aceptación:** El veredicto de ballenas declara cómo se eligió el universo y desde qué fecha es point-in-time.
- **Revisión cruzada:**
  - A2: **confirma**, propone P3 (confianza media, reproducido: no). Sesgo de supervivencia clásico; plausible.
  - A3: **confirma**, propone P3 (confianza media, reproducido: no). Hoy las ballenas solo observan (P01-T03): impacto solo informativo.

### A1-Q-016 · P3 · El filtro de régimen de BTC se activó en producción el 13/11 con un estudio cuya prueba de signos trata como independientes 20 pares que comparten datos, periodo y efecto de mercado (p = 0,000 sobrestima la evidencia), y sin el examen que el propio estudio exigía

- **Auditor:** A1 · **categoría:** validacion · **componente:** investigacion.estudio_regimen_btc / resumen del estudio y filtros_entrada.regimen_btc
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** evidencia_parcial
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** El estudio compara, para 10 disparadores × 2 intervalos, el R medio con y sin el filtro «a favor de BTC» y aplica una prueba de signos de una cola sobre los 20 pares. Los pares no son independientes: usan las mismas monedas, el mismo periodo y el filtro actúa igual en todos (quita los largos en mercado bajista de BTC y los cortos en alcista), de modo que un único efecto de mercado del periodo mueve los 20 pares en la misma dirección. Con esa dependencia la prueba de signos no tiene el nivel nominal; el «p = 0,000» equivale a mucho menos de 20 observaciones independientes. Además el estudio usa la salida «sin_objetivo», elegida a partir del estudio de salidas sobre los mismos datos. El docstring dice que «si sale una hipótesis, pasará después el examen normal», pero el filtro se activó el mismo día en producción (13/11) sin ese examen.
- **Ubicación:** investigacion.py:590-616; investigacion.py:618-700; registro/estudio_regimen_btc.json; CLAUDE.md (Cambios del 13/11/2026)
- **Evidencia:** registro/estudio_regimen_btc.json (13/11/2026 09:57 UTC): 19 de 20 pares mejoran, +0,044 R de diferencia media, p_signos 0,0; 1 h −0,033 → +0,013 R; 4 h +0,0097 → +0,052 R; salida 'sin_objetivo'. Mi ablación (apartado 3.4): ruptura 4 h del laboratorio pasa de −0,012 a +0,020 R con el filtro, y el efecto cambia de signo por lado y periodo (largos −0,12, cortos +0,16). El estudio V05 del proyecto (29/11) también ve que acierta en ruptura (t −2,2 en lo que quita).
- **Reproducción:** Leer investigacion.py:590-616 (resumen con binomial sobre pares) y el JSON citado.
- **Esperado:** Prueba que respete la dependencia: bootstrap por bloques de días sobre la diferencia diaria agregada (con/sin filtro), o una prueba por periodos (meses) en vez de por pares; y el examen completo (walk-forward, holdout, listón) antes de activarlo.
- **Observado:** p = 0,000 sobre pares dependientes y activación directa.
- **Causa raíz:** La prueba de signos se eligió por simplicidad; la decisión de activar se tomó con la «pista» como si fuera evidencia.
- **Impacto técnico:** La evidencia del filtro está sobrestimada; su efecto real es dependiente del régimen del periodo.
- **Impacto financiero:** Indeterminado: el filtro reduce operaciones (aprox. 40 % menos en el estudio) y puede ayudar en ruptura; no hay prueba de que mejore en otro periodo.
- **Impacto operativo:** Ninguno inmediato.
- **Solución:** Repetir el estudio con bootstrap por bloques de días (o por meses) sobre la diferencia agregada y con la salida de producción; si el IC inferior no es > 0, documentarlo como filtro de criterio y no como validado.
- **Alternativas:** Mantenerlo como regla de criterio declarada (sin pretender evidencia estadística).
- **Efectos secundarios:** Ninguno: es una medición.
- **Dependencias:** A1-Q-002.
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Prueba sintética: con un efecto común a todos los pares y ruido independiente nulo, la prueba nueva no debe dar p < 0,05 por el mero número de pares.
- **Criterios de aceptación:** El estudio informa un IC por bloques de días y la ficha del filtro dice si está validado o es de criterio.
- **Fuentes:** Harvey, Liu y Zhu (2016), RFS 29(1); Moskowitz, Ooi y Pedersen (2012), JFE 104(2)
- **Revisión cruzada:**
  - A2: **confirma**, propone P3 (confianza media, reproducido: no). Plausible.
  - A3: **confirma**, propone P3 (confianza media, reproducido: no). Mismo patrón de supuestos de independencia que A1-Q-014 y A3-I-004.

### A1-Q-017 · P3 · manifiesto_datos marca «HISTORIA CAMBIADA» sin que cambie ningún dato: con la ventana móvil del laboratorio el primer mes parcial y el último mes del manifiesto anterior cambian de hash cada semana o cada cambio de mes

- **Auditor:** A1 · **categoría:** observabilidad · **componente:** manifiesto_datos.construir
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** construir compara el hash de cada mes con el del manifiesto anterior y excluye solo el mes en curso del manifiesto NUEVO. Pero el mes en curso del manifiesto ANTERIOR (que entonces era parcial) se compara con el mismo mes ya completo, y el primer mes de la serie es parcial y se desplaza con la ventana de 4 años del laboratorio. Ambos cambian de hash sin que se reescriba ningún precio.
- **Ubicación:** manifiesto_datos.py:82-92; laboratorio.py:1822-1830
- **Evidencia:** scripts/1A_manifiesto_falso_positivo.py: misma serie sintética, ventana [29/11/2022, 29/11/2026] y una semana después [06/12/2022, 06/12/2026]: resultado [{'serie': 'BTC\|1h', 'meses': ['2022-12', '2026-11']}] (resultados/1A_manifiesto_falso_positivo.txt). El manifiesto real (29/11) aún no tenía anterior (comparado_con: None), así que el primer aviso falso saldrá en el próximo laboratorio, en las 74 series.
- **Reproducción:** python -I scripts/1A_manifiesto_falso_positivo.py <copia del repositorio>
- **Esperado:** Comparar solo meses completos en AMBOS manifiestos (excluir el primer y el último mes de cada uno) o guardar el número de velas por mes y comparar solo si coincide.
- **Observado:** Aviso falso de historia reescrita en todas las series.
- **Causa raíz:** Solo se excluye el último mes del manifiesto nuevo.
- **Impacto técnico:** La alarma pierde valor (ruido en cada ejecución) y una reescritura real pasaría desapercibida.
- **Impacto financiero:** Ninguno directo.
- **Impacto operativo:** Avisos falsos en el registro del laboratorio.
- **Solución:** En construir: meses_validos = meses completos de ambos (mes > min(meses) y mes < max(meses) en los dos manifiestos) y comparar solo esos.
- **Alternativas:** Guardar por mes (n_velas, hash) y comparar solo si n_velas es el esperado en ambos.
- **Efectos secundarios:** Ninguno.
- **Dependencias:** Ninguna.
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** La del script: ventana desplazada sin cambios = sin avisos; un precio cambiado en un mes completo = aviso.
- **Criterios de aceptación:** El script devuelve [] y una alteración deliberada se detecta.
- **Revisión cruzada:**
  - A2: **confirma**, propone P3 (confianza alta, reproducido: no). Falso positivo de un control 'sin efecto'.
  - A3: **confirma**, propone P3 (confianza alta, reproducido: no). Cuando el laboratorio vuelva a correr (A1-Q-001), el primer aviso será un falso «HISTORIA CAMBIADA» en 74 series. Si se muestra en el panel, el usuario tendrá un incidente falso justo al reparar el laboratorio.

### A1-Q-018 · P3 · El único estudio aparte que superó sus criterios (B, factor de funding: Sharpe neto 1,21, t 2,91, holdout +) no se llevó a la práctica: lo que se operó (cartera_funding) es otra regla, no validada, que perdió

- **Auditor:** A1 · **categoría:** estrategia · **componente:** estudios_ext/factor_funding.py frente a cartera_funding.py
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** media · **verificación:** evidencia_parcial
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** Estudio B: terciles (≈10 largos/10 cortos) de 30 monedas por volumen, funding de 7 días de Binance, pesos por volatilidad inversa, neutral en dólares, rebalanceo semanal, sin stops. La cartera operada (13/11): 2 largos/2 cortos, funding de Hyperliquid, 1 % de riesgo por pata con stop, ventana de 12 h los lunes. Son estrategias distintas; la operada no tiene validación propia y el estudio V02 del proyecto la encontró perdedora (−0,036 R por pata; cortos −0,12 R, t −2,2). Además, el resultado de B viene sobre todo del PRECIO (Sharpe 0,99 sin costes) y no del cobro de funding (+6,8 %/año): es un efecto de «apiñamiento» que la cartera de 2+2 con stops no captura. El veredicto de B no incluye el listón t ≥ 2,13 que sí exige A (B lo pasaría: t 2,91; holdout t 1,79), y sufre sesgo de supervivencia (monedas listadas hoy).
- **Ubicación:** estudios_ext/factor_funding.py:1-20; estudios_ext/factor_funding.py:150-160; registro/estudio_factor_funding.json; cartera_funding.py; audit/fase5/ESTUDIOS_FASE5.md (V02)
- **Evidencia:** registro/estudio_factor_funding.json (13/11): neto Sharpe 1,211, CAGR 20,8 %, t 2,91, caída 21 %; holdout Sharpe 1,92 (317 días); invertida −1,62; aleatoria máx. 0,28; sin SOL/TRX/BCH 1,18; DSR 0,981 con n_pruebas 3; descomposición precio 0,99 / funding 6,8 %/año. CLAUDE.md: «No es lo mismo que lo medido en el estudio B».
- **Reproducción:** Leer el JSON y el código citados.
- **Esperado:** O se implementa la regla B tal cual (en simulado, preregistrada, con datos de Hyperliquid) o se documenta que la cartera operada no tiene relación probatoria con B.
- **Observado:** La evidencia de B se usó como motivación de una cartera distinta.
- **Causa raíz:** Adaptación de la regla a la cuenta pequeña (2+2, stops, riesgo en R) sin nueva validación.
- **Impacto técnico:** Se descartó en la práctica una regla con evidencia y se operó otra sin ella.
- **Impacto financiero:** La cartera operada perdió en el estudio V02; ver también A1-Q-008 (sus posiciones heredadas bloquearon señales).
- **Impacto operativo:** Ninguno inmediato si sigue apagada.
- **Solución:** Preregistrar B con funding y precios de Hyperliquid (universo point-in-time, ≥ 10 por pata, sin stops por pata, neutral en dólares) y medirlo en sombra/simulado con muestra fijada; con 232 $ comprobar antes la orden mínima de 10 $ por moneda (20 patas = ≥ 200 $ brutos).
- **Alternativas:** Archivar B declarando que no es implementable con el capital actual.
- **Efectos secundarios:** Ninguno: SOLO simulado.
- **Dependencias:** A1-Q-008, A1-Q-010.
- **Complejidad:** media
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Réplica en sombra con las reglas de B y comparación con el estudio en el mismo periodo.
- **Criterios de aceptación:** Existe una ficha que dice qué regla se mide y su relación con B.
- **Fuentes:** Bailey y López de Prado (2014), DSR, SSRN 2460551; Liu, Tsyvinski y Wu (2022), JF 77(2)
- **Revisión cruzada:**
  - A2: **confirma**, propone P3 (confianza media, reproducido: no). Informativo.
  - A3: **confirma**, propone P3 (confianza media, reproducido: no). El estudio B tiene sesgo de supervivencia declarado y un holdout corto (317 días, t 1,79): la frase «la única evidencia positiva» es correcta, pero débil.

### A1-Q-019 · P3 · La paridad simulado ↔ laboratorio se mide a mano (último informe 13/11, 27 ops). Repetida: media aceptable (+0,008 R, IC95 −0,053..+0,069), pero los stops en vivo pierden 0,075 R más que en la reproducción y la «misma causa» se infravalora (59,5 % por comparar textos; 35/37 al normalizar)

- **Auditor:** A1 · **categoría:** validacion · **componente:** estudios_ext/paridad.py
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** media · **verificación:** reproducido
- **Consenso:** confirmado por 2
- **Origen:** fase1
- **Descripción:** La herramienta reproduce cada operación cerrada con SimSalida (A: entrada real; B: entrada del laboratorio). No corre en la agenda; el JSON del registro es del 13/11. Repetida sobre la copia del 26/11 (42 cerradas, 37 comparables): el criterio fijado (\|media A\| < 0,10 R con ≥ 30) se cumple, pero (1) los 18 stop-loss en vivo dan −1,099 R de media frente a −1,024 en la reproducción (colas de −1,66 y −1,39 R): el laboratorio no modela bien el deslizamiento de stops y lo compensan otras operaciones; (2) `misma_causa_de_cierre_pct` compara textos literales («tiempo máximo (120 h)» ≠ «tiempo máximo»); (3) toma solo el primer fill de entrada y el pnl_neto total, así que una operación ampliada mezcla la ampliación (A1-Q-007); (4) usa la salida de DEFECTOS+config y no la `salida` guardada en cada operación [H]; (5) ballenas y cartera_funding no son reproducibles; (6) la hora del fill hasta la siguiente vela de 1 h no se simula.
- **Ubicación:** estudios_ext/paridad.py:37-66; estudios_ext/paridad.py:73-117; estudios_ext/paridad.py:140-150
- **Evidencia:** resultados/1A_paridad_rerun.json: comparables 37, A media +0,008 (abs 0,094), B +0,041; misma causa 59,5 % (35/37 normalizando el texto). Stops: n 18, vivo −1,099, A −1,024, diferencia +0,075 R.
- **Reproducción:** En una copia: python -m estudios_ext.paridad --salida <ruta>; el análisis de stops es una agregación de 'filas' por causa_vivo == 'stop-loss'.
- **Esperado:** Paridad automática tras cada laboratorio, con IC, desglose por causa y aviso cuando una causa (p. ej. stops) se desvíe más de 0,05 R.
- **Observado:** Ejecución manual, sin desglose, con la métrica de causa rota.
- **Causa raíz:** Herramienta de estudio puntual, nunca integrada.
- **Impacto técnico:** El sesgo de stops (≈ 0,075 R por stop; ≈ 0,035 R por operación si la mitad son stops) no llega al laboratorio.
- **Impacto financiero:** La esperanza del laboratorio está sobrestimada en ese orden; relevante porque las estrategias rondan 0 R.
- **Impacto operativo:** Ninguno.
- **Solución:** Normalizar la causa (texto antes del paréntesis), usar la salida guardada en la operación, excluir o separar ampliaciones, añadir desglose por causa con IC y correrla tras cada laboratorio; si los stops siguen 0,05 R peor, añadir ese deslizamiento al coste del laboratorio.
- **Alternativas:** Calibrar DESL_STOP del laboratorio con los stops del simulado (y luego del real).
- **Efectos secundarios:** Bajar la esperanza del laboratorio puede cambiar veredictos (es lo correcto).
- **Dependencias:** A1-Q-005, A1-Q-007.
- **Complejidad:** baja
- **Urgencia:** proxima_fase
- **Pruebas necesarias:** Prueba unitaria de la normalización de causa y de la exclusión de ampliaciones.
- **Criterios de aceptación:** El informe de paridad sale en cada laboratorio con desglose por causa.
- **Fuentes:** NautilusTrader, Fill models y Bar execution (nautilustrader.io/docs/latest/concepts/backtesting/)
- **Revisión cruzada:**
  - A2: **confirma**, propone P3 (confianza media, reproducido: no). Hallazgo en la frontera ejecución-cuantitativo; correcto.
  - A3: **discute**, propone P3 (confianza media, reproducido: sí). Confirmo que la paridad es aceptable en media. Discuto que «los stops en vivo pierden 0,075 R más» sea un hecho: no es significativo, la mediana es −0,02 R y la causa más probable es el pesimismo del propio papel.py.

### A1-Q-020 · P3 · Desajustes menores en investigación y documentación del método: docstring «costes ×1,5» frente a costes ×2 en el código; la ronda marca cada noche el holdout de investigación como visto aunque no haya ideas; las ideas del analista se borran antes de descartarse por la congelación; la ficha del laboratorio dice «holdout de un solo uso» aunque se consulta cada semana

- **Auditor:** A1 · **categoría:** validacion · **componente:** investigacion.py, experimentos.py
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** analisis_estatico
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** (1) El docstring promete «positiva con costes ×1,5» y examinar usa el escenario costes_x2 (más exigente: bien, pero la documentación no coincide). (2) Con busqueda_congelada la ronda no examina nada pero llama a reg_ho.marcar('investigacion:1h/4h', ahora) cada noche: la cadena de accesos registra consultas que no ocurrieron y visto_hasta avanza (conservador, pero ensucia la auditoría del holdout). (3) ideas_del_analista lee y BORRA ideas_pendientes.jsonl y luego la congelación las descarta: se pierden (hoy el analista está archivado, así que no hay efecto). (4) experimentos.FICHAS describe el holdout como «de un solo uso», pero el laboratorio lo mira en cada ejecución semanal (A1-Q-002/011).
- **Ubicación:** investigacion.py:11; investigacion.py:330; investigacion.py:124-145; investigacion.py:427-434; investigacion.py:466-468; experimentos.py:25-27
- **Evidencia:** Líneas citadas.
- **Reproducción:** Leer el código citado.
- **Esperado:** Documentación igual al código; marcar el holdout solo si se examinó alguna idea; no borrar ideas que no se procesan.
- **Observado:** Lo descrito.
- **Causa raíz:** Cambios sucesivos (congelación del 17/11, costes ×2) sin actualizar textos ni flujo.
- **Impacto técnico:** Registro de accesos al holdout menos fiable; texto engañoso para quien revise el método.
- **Impacto financiero:** Ninguno.
- **Impacto operativo:** Ninguno.
- **Solución:** Corregir el docstring; mover el marcado dentro de 'if probadas:'; con la búsqueda congelada no llamar a ideas_del_analista (o volver a escribir las ideas); cambiar la ficha a «holdout acumulativo con cadena de accesos».
- **Alternativas:** Ninguna necesaria.
- **Efectos secundarios:** Ninguno.
- **Dependencias:** A1-Q-002, A1-Q-011.
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Prueba: ronda con búsqueda congelada no añade accesos al holdout ni borra el archivo de ideas.
- **Criterios de aceptación:** Las pruebas citadas pasan.
- **Revisión cruzada:**
  - A2: **confirma**, propone P3 (confianza alta, reproducido: no). Documentación.
  - A3: **confirma**, propone P3 (confianza media, reproducido: no). «Holdout de un solo uso» consultado cada semana: el texto de la ficha del panel induce a error sobre la garantía estadística. Encaja con mis hallazgos de textos del panel que prometen más de lo que hay (A3-U-002).

### A1-Q-021 · P3 · Un cierre repetido tras un corte no se deduplica igual en todos los lectores del ledger: ledger.operaciones() se queda con el primero, trazabilidad y revision_proceso con el último, el feed publica los dos y curva_valor los suma

- **Auditor:** A1 · **categoría:** datos · **componente:** ledger / curva_valor / trazabilidad / revision_proceso / feed
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 1 con evidencia suficiente
- **Origen:** revision_cruzada
- **Descripción:** A2-E-006 muestra que, si el proceso cae después de escribir el «cierre» y antes de guardar estado.json, al reiniciar procesar_cierre se repite y escribe un segundo «cierre» con el mismo cierre_id y una causa reinventada. El ledger tiene idempotencia (ledger._repetido por cierre_id/fill_id/funding_id), pero solo la aplica ledger.operaciones(). Cada lector directo de eventos «cierre» resuelve el duplicado a su manera: operaciones() usa el primero, trazabilidad.py y revision_proceso.py el último (reversed), feed.py publica los dos, y curva_valor.cierres_del_ledger suma el pnl_neto de los dos cuando reconstruye la curva. La memoria y al_cerrar (evidencia, rachas) reciben la causa reinventada.
- **Ubicación:** ledger.py:315-328; ledger.py:415-423; curva_valor.py:91-99; curva_valor.py:110-120; trazabilidad.py:71; revision_proceso.py:127; feed.py:260; gestor.py:1486-1640
- **Evidencia:** [R] Con auditor2/scripts/2A_reinicios.py, escenario R6b, ejecutado en mi copia privada (salida en <scratchpad>/aud/1A/rc/reinicios.out): cierres_ledger 2, con causas ['tiempo máximo (prueba)', 'stop-loss'] y al_cerrar llamado una vez, tras el reinicio. [E] Lectura de los lectores citados en 'ubicacion'. [R] Ledger del repositorio: 44 cierres, 0 cierre_id repetidos, 0 funding_id repetidos. Hay 19 fill_id repetidos, pero en operaciones DISTINTAS: la cuenta simulada reinició su contador 'tid:papel-N' tras la puesta a cero del 28/10. La deduplicación es por operación (op['_ids'], gestor.fills_vistos por op), así que no tienen efecto; sí indica que fill_id no es único globalmente.
- **Reproducción:** python auditor2/scripts/2A_reinicios.py en una copia privada; mirar R6b. Después leer los eventos 'cierre' del ledger de la copia con trazabilidad.py y con ledger.operaciones().
- **Esperado:** Un único resultado y una única causa por trade_id en todas las vistas y en la memoria; la curva reconstruida suma cada cierre una vez.
- **Observado:** Hay dos causas distintas según la vista (ficha «La operación en números» o nota de proceso frente al historial y resumen), y la curva reconstruida desde el ledger suma el PnL dos veces.
- **Causa raíz:** No hay una sola capa de lectura: varios módulos recorren los eventos en bruto en vez de usar ledger.operaciones(), y procesar_cierre no guarda la causa antes de escribir el cierre (solo cierre_en_curso).
- **Impacto técnico:** Vistas incoherentes de la misma operación; duplicado en el feed.
- **Impacto financiero:** Ninguno sobre el saldo. El PnL de los dos cierres sale de los mismos fills (mismo R). curva_valor solo usa cierres_del_ledger al crear la curva de una cuenta sin puntos, así que la suma doble solo aparecería en esa reconstrucción. La causa equivocada (stop frente a tiempo máximo) sesga el reparto de salidas que usan la memoria, el probador y la nota de proceso, en 1 operación por incidente.
- **Impacto operativo:** Confusión al revisar una operación: la ficha y el historial dicen cosas distintas.
- **Solución:** (1) Guardar op['causa_salida'] junto con cierre_en_curso antes de escribir el cierre y reutilizarla al repetir. (2) Que trazabilidad, revision_proceso, curva_valor y feed dedupliquen por cierre_id (o lean ledger.operaciones()) con la MISMA regla: el primero.
- **Alternativas:** En procesar_cierre, si el ledger ya tiene un cierre con ese cierre_id, no escribir otro y solo terminar la limpieza local.
- **Efectos secundarios:** Buscar en el ledger en cada cierre cuesta una lectura del archivo. Basta con buscar en los eventos de ese trade_id del día.
- **Dependencias:** A2-E-006 (misma causa).
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Prueba que escriba dos cierres con el mismo cierre_id y compruebe que operaciones(), trazabilidad, revision_proceso, curva_valor.reconstruir y el feed dan una sola causa y un solo PnL.
- **Criterios de aceptación:** Las cinco lecturas coinciden y la curva reconstruida suma cada cierre una vez.
- **Fuentes:** ledger.py; curva_valor.py; trazabilidad.py; revision_proceso.py; feed.py; gestor.py; auditor2/resultados/2A_reinicios.json

### A1-Q-022 · P3 · «¿Por qué no opera?»: subir sl_max para que ruptura_4h vuelva a entrar iría contra los datos; en el backtest independiente el tramo de stops anchos (10-12 %) es el peor

- **Auditor:** A1 · **categoría:** estrategia · **componente:** ruptura_4h / riesgo.sl_max_pct / laboratorio
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** media · **verificación:** reproducido
- **Consenso:** confirmado por 1 con evidencia suficiente · **grupo:** G05 ¿Por qué no opera? (stops > sl_max; no subir sl_max) (secundario)
- **Origen:** revision_cruzada
- **Descripción:** A3-U-003 muestra que, desde el 05/12, ruptura_4h no entra en los mercados del piloto porque sus stops (2,5 ATR de 4 h) piden del 12,8 al 20,9 %, por encima de sl_max 12 %. La respuesta intuitiva («subir sl_max para que opere») empeoraría el resultado esperado. En mi backtest independiente de 1A, el R medio baja según crece el stop, y el tramo de 10 a 12 % es el peor tanto en el universo del laboratorio como en los 10 mercados del piloto. El laboratorio aplica el mismo límite que el bot (configurar_globales lee config.json), así que no hay discrepancia entre los dos. Las señales de más del 12 % nunca se han validado. Por otro lado, la frecuencia por trimestre es estable (23-52 operaciones por trimestre en el piloto), así que el silencio actual es un episodio de días de volatilidad alta, no un cambio estructural.
- **Ubicación:** config.json:255-256; riesgo.py:130-131; bot.py:744-745; laboratorio.py:172; laboratorio.py:1339-1344; investigacion.py:290
- **Evidencia:** [R] auditor1/resultados/1A_bt_ruptura_lab.csv (2 901 operaciones, 01/2023-12/2026) por tramo de sl_pct: ≤4 %: +0,092 R (n 276, t 1,24); 4-6: +0,088 (622, t 1,88); 6-8: −0,025 (814, t −0,70); 8-10: −0,031 (682, t −0,83); 10-12: −0,141 (507, t −3,37). En 1A_bt_ruptura_prod.csv (586, piloto con los filtros de producción), el tramo 10-12 % da −0,27 R (n 51, t −2,12). Operaciones del piloto por trimestre: mínimo 23 y máximo 52. [E] laboratorio.configurar_globales toma sl_min/sl_max de config.json; investigacion.py lo llama en todas sus entradas. La constante laboratorio.SL_MAX_PCT = 8.0 (l. 172), con el comentario «los mismos que usa el bot», está desfasada (el bot usa 12) y solo vale si nadie llama a configurar_globales.
- **Reproducción:** Agrupar por sl_pct las filas de los CSV citados (script de 1A: auditor1/scripts/1A_backtest.py, ya ejecutado; el análisis por tramo es un groupby de 5 cortes fijos).
- **Esperado:** Antes de tocar sl_max, una validación que diga cómo rinden las señales fuera del límite.
- **Observado:** No hay medida del rendimiento por tramo de stop en el laboratorio. Lo único disponible (este backtest) indica que los stops anchos rinden peor.
- **Causa raíz:** El laboratorio valida la población ya filtrada y no informa del rendimiento por tramo de stop ni de cuántas señales descarta el límite.
- **Impacto técnico:** Ninguno hoy.
- **Impacto financiero:** Ninguno hoy. Si se subiera sl_max sin validar, se añadirían operaciones de un tramo con R esperado negativo según este backtest (ESTIMADO, con las limitaciones de 1A: universo de Binance con sesgo de supervivencia, entrada tomadora, intrabar «peor»).
- **Impacto operativo:** Evita una decisión equivocada ante el «no opera».
- **Solución:** Documentar en la vista del «por qué no opera» (A3-U-003) que el motivo «stop fuera de límites» es el límite validado funcionando. Añadir al laboratorio un informe por tramo de sl_pct (solo informe, sin cambiar la selección).
- **Alternativas:** Si Roberto quisiera más operaciones en volatilidad alta, la vía correcta es una variante nueva (por ejemplo, stop en ATR más corto con tope de tamaño), prerregistrada y validada; no relajar el límite.
- **Efectos secundarios:** Ninguno (solo informe). Aviso: los 5 tramos se eligieron después de ver los datos y las operaciones se solapan en el tiempo, así que t −3,37 sobreestima la significación. Tampoco justifica BAJAR sl_max sin validarlo aparte.
- **Dependencias:** A1-Q-001 (el laboratorio tiene que volver a correr).
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Prueba de que el informe por tramo no cambia la selección ni la huella.
- **Criterios de aceptación:** estrategia_elegida.json lleva, para cada estrategia, el R fuera de muestra por tramo de sl_pct y el número de señales descartadas por el límite.
- **Fuentes:** auditor1/resultados/1A_bt_ruptura_lab.csv; auditor1/resultados/1A_bt_ruptura_prod.csv; auditor3/hallazgos_A3.jsonl (A3-U-003); audit/fase5/ESTUDIOS_FASE5.md (V05: el filtro de volatilidad extrema por rango de la vela > 4 ATR quita rupturas que ganan; es una condición distinta del stop en % y no la contradice)

### A2-E-006 · P3 · Tras un corte durante el cierre, la causa se reinventa ('stop-loss') aunque el ledger ya decía 'tiempo máximo', y queda un segundo evento 'cierre' que curva_valor cuenta dos veces

- **Auditor:** A2 · **categoría:** persistencia · **componente:** gestor.procesar_cierre / cerrar; curva_valor.cierres_del_ledger
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** cerrar() fija causa_pendiente y estado 'cerrando' en memoria pero no guarda estado.json antes de enviar la IOC; si el proceso cae tras ejecutarse, al reiniciar la conciliación ve la posición cerrada y llama procesar_cierre(op, None), que infiere la causa por el R ('stop-loss' si R > -0,5 sin sin pérdidas), aunque 'salida_solicitada' con la causa real esté en el ledger. Si el corte cae después de escribir el evento 'cierre' y antes de quitar la operación del estado, al reiniciar se escribe un segundo 'cierre' (mismo cierre_id, otra causa). Ledger.operaciones() lo deduplica por cierre_id, pero curva_valor.cierres_del_ledger suma todos los eventos 'cierre' con pnl_neto.
- **Ubicación:** gestor.py:1445-1452; gestor.py:1595-1600; curva_valor.py:91-100
- **Evidencia:** auditor2/resultados/2A_reinicios.json: R6 -> causa registrada 'stop-loss' (la orden era de tiempo máximo), -0,06 R; R6b -> 2 eventos 'cierre' con causas 'tiempo máximo (prueba)' y 'stop-loss'.
- **Reproducción:** python -B auditor2/scripts/2A_reinicios.py <copia_repo> R6
- **Esperado:** La causa se toma de op['causa_pendiente'] (guardada antes de enviar) o del último 'salida_solicitada' del ledger; ningún lector cuenta dos veces el mismo cierre_id.
- **Observado:** Causa inferida errónea y evento duplicado.
- **Causa raíz:** Persistencia del intento de salida posterior al envío; lectores del ledger sin la misma deduplicación.
- **Impacto técnico:** Estadísticas de causas de salida y curva de valor reconstruida ligeramente sesgadas tras cortes.
- **Impacto financiero:** Ninguno directo.
- **Impacto operativo:** Informes de salidas (tiempo frente a stop) con ruido.
- **Solución:** Guardar estado.json tras fijar 'cerrando'/causa_pendiente y antes de la primera IOC; en procesar_cierre usar op.get('causa_pendiente') cuando causa es None; deduplicar por cierre_id en curva_valor.cierres_del_ledger.
- **Alternativas:** Consultar el último 'salida_solicitada' del trade en el ledger.
- **Efectos secundarios:** Una escritura más de estado.json por cierre.
- **Dependencias:** A2-E-001 (mismo estado 'cerrando').
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** R6 y R6b con causa conservada y curva_valor sin duplicar.
- **Criterios de aceptación:** R6 registra 'tiempo máximo'; cierres_del_ledger devuelve un único cierre por trade.
- **Fuentes:** Código en 8c7a665; auditor2/resultados/2A_reinicios.json; https://nautilustrader.io/docs/latest/concepts/execution/reconciliation/ (consultada el 10/12/2026; los fills sintéticos o inferidos usan IDs deterministas: repetir lo mismo tras reiniciar produce el mismo id y se deduplica)
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza alta, reproducido: sí). Lo amplío como hallazgo nuevo A1-Q-021 (efecto en métricas). El PnL de los dos cierres se calcula con los mismos fills, así que el R no cambia. Lo que cambia es la CAUSA (tiempo frente a stop) que ven la memoria, la nota de proceso y el reparto de salidas, y la suma doble en la curva reconstruida. En el ledger del repositorio hay 0 cierre_id repetidos (44 cierres). P3.
  - A3: **confirma**, propone P3 (confianza media, reproducido: no). Un cierre doble en curva_valor afecta a lo que el usuario ve en el gráfico de valor. Mi A3-U-019 (caída falsa en el gráfico del saldo) es otra vía al mismo síntoma: el gráfico del panel no es robusto a datos de la contabilidad.

### A2-E-007 · P3 · papel.json dañado o vacío impide arrancar (bucle de reinicios cada 30 s) y no tiene copia .bak; se escribe sin fsync

- **Auditor:** A2 · **categoría:** persistencia · **componente:** papel.CuentaPapel.__init__ / _guardar
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** CuentaPapel solo trata FileNotFoundError; un papel.json cortado o vacío lanza JSONDecodeError en crear_cliente, el proceso sale con código 1 y el lanzador lo reintenta cada 30 s sin fin. _guardar escribe tmp + reemplazar sin fsync (tras un corte de luz en NTFS el archivo puede quedar vacío). No hay copia .bak como en estado.json. Falla cerrado (no inventa una cuenta nueva), lo cual es correcto, pero sin mensaje claro ni recuperación.
- **Ubicación:** papel.py:70-101; papel.py:104-115
- **Evidencia:** auditor2/resultados/2A_reinicios.json, R8: 'cortado' y 'vacio' -> JSONDecodeError.
- **Reproducción:** python -B auditor2/scripts/2A_reinicios.py <copia_repo> R8
- **Esperado:** Mensaje 'papel.json dañado' con salida definitiva (3) o recuperación desde una copia .bak, como estado.json.
- **Observado:** Excepción genérica y bucle de reinicios.
- **Causa raíz:** La protección P08-T04 se aplicó a estado.json pero no a la cuenta simulada.
- **Impacto técnico:** Bot parado hasta reparación manual.
- **Impacto financiero:** Ninguno (simulado).
- **Impacto operativo:** Bucle de reinicios con trazas poco claras.
- **Solución:** Reutilizar guardar_estado_json/cargar_estado_seguro (con .bak y fsync) para papel.json; salida definitiva con mensaje si no hay copia.
- **Alternativas:** Reconstruir la cuenta simulada desde el ledger (fills y funding).
- **Efectos secundarios:** Ninguno.
- **Dependencias:** A2-E-003.
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** papel.json cortado con y sin .bak.
- **Criterios de aceptación:** R8 recupera de .bak o sale con código 3 y mensaje claro.
- **Fuentes:** Código en 8c7a665; auditor2/resultados/2A_reinicios.json
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza alta, reproducido: sí). Efecto cuantitativo: papel.json es el saldo de la cuenta simulada (268,98 $). Sin copia, la única reconstrucción es saldo inicial + ledger, que ya da +36,98 $ desde la puesta a cero (coincide). Por eso la pérdida de datos se puede recuperar y lo dejo en P3.
  - A3: **confirma**, propone P3 (confianza media, reproducido: no). —

### A2-E-009 · P3 · En real, el cliente firmante Exchange se crea sin timeout: un envío o una cancelación colgados bloquean el bucle (sin gestión de stops) hasta que el vigilante mata el proceso a los 20 min

- **Auditor:** A2 · **categoría:** ejecucion · **componente:** bot.crear_cliente (rama real) / hyperliquid.api.API
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** analisis_estatico
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** Info se crea con timeout=TIMEOUT_API_SEG, pero Exchange(agente, url, vault_address=cuenta) no pasa timeout. En el SDK fijado (hyperliquid-python-sdk 0.24.0), API.__init__(base_url=None, timeout=None) y post() llama session.post(url, json=payload, timeout=self.timeout): sin timeout, requests puede esperar indefinidamente si la conexión queda abierta sin respuesta. Exchange.__init__ además crea internamente un Info con ese mismo timeout=None para leer meta y spot_meta. Todo el envío, la cancelación y el apalancamiento pasan por ahí, y el bucle es de un solo hilo: mientras espera, no hay conciliación ni movimiento de stops. El vigilante (_vigilar_cuelgue) hace os._exit(1) tras 1 200 s.
- **Ubicación:** bot.py:2527-2530; bot.py:2497; .venv: hyperliquid/api.py:13-23; .venv: hyperliquid/exchange.py:83-94
- **Evidencia:** bot.py:2528 'exchange = Exchange(agente, url, vault_address=cuenta)'; SDK instalado: api.py:13 'def __init__(self, base_url=None, timeout=None)', api.py:23 'self.session.post(url, json=payload, timeout=self.timeout)'; exchange.py:92 'timeout: Optional[float] = None'. Hoy no tiene efecto: en simulado no se crea ningún Exchange y cerrojo_real.INVESTIGACION=True bloquea el modo real.
- **Reproducción:** Lectura de bot.py y del SDK fijado en requirements.txt.
- **Esperado:** Exchange(..., timeout=TIMEOUT_API_SEG); un timeout se trata como respuesta ambigua (ya existe la ruta: resolver por cloid y expiresAfter).
- **Observado:** Sin timeout.
- **Causa raíz:** Valor por defecto del SDK sin límite y parámetro no pasado.
- **Impacto técnico:** Bloqueo del hilo principal de hasta 20 min y reinicio brusco (os._exit) a mitad de una orden.
- **Impacto financiero:** Solo en real: posición sin gestión durante el bloqueo (el stop en el exchange sigue protegiendo).
- **Impacto operativo:** Reinicios por cuelgue difíciles de atribuir.
- **Solución:** Pasar timeout=TIMEOUT_API_SEG al crear Exchange y añadir una prueba que lo compruebe.
- **Alternativas:** Envolver session con un adaptador con timeout por defecto.
- **Efectos secundarios:** Más respuestas 'ambiguas' con red lenta (ya se resuelven por cloid).
- **Dependencias:** Ninguna.
- **Complejidad:** baja
- **Urgencia:** antes_de_real
- **Pruebas necesarias:** Prueba que inspeccione el timeout del cliente creado en crear_cliente (con un Exchange falso).
- **Criterios de aceptación:** El Exchange del modo real tiene timeout finito.
- **Fuentes:** https://github.com/hyperliquid-dex/hyperliquid-python-sdk (v0.24.0, api.py y exchange.py, instalado en el venv de la auditoría); Código en 8c7a665; https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/exchange-endpoint (consultada el 10/12/2026; 'expiresAfter': pasada esa hora la acción se rechaza; las acciones canceladas por expiresAfter caducado consumen 5 veces el límite por dirección)
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza alta, reproducido: no). Solo en real, que hoy está bloqueado. Sin efecto en las métricas del simulado. Antes de real.
  - A3: **confirma**, propone P3 (confianza media, reproducido: no). Solo en real; antes_de_real correcto.

### A2-E-010 · P3 · Tras un parón de más de ~83 h, el simulado solo repasa las últimas 5 000 velas de 1 min: los stops cruzados al principio del hueco se pierden o se llenan a otro precio

- **Auditor:** A2 · **categoría:** ejecucion · **componente:** papel.CuentaPapel._velas_1m / _recuperar_hueco / _stop_por_mecha
- **Severidad:** autor P2 → consolidada **P3** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 2
- **Origen:** fase1
- **Decisión del coordinador:** Coordinador: P3 (A1): no ha habido parones > 83 h (huecos_recuperados vacío); A3 confirma el tope de 5 000 velas.
- **Descripción:** _velas_1m pide candleSnapshot de 1 min desde 'desde_ms' hasta ahora en UNA sola petición. Hyperliquid devuelve como mucho 5 000 velas y son las MÁS RECIENTES del rango, no las primeras. _recuperar_hueco (R-14) y la comprobación de mechas no detectan que la primera vela devuelta empieza después del inicio del hueco. Con el bot parado más de 5 000 min (~83 h, p. ej. un fin de semana con el PC apagado), el principio del hueco no se mira: un stop que se cruzó y luego el precio volvió no se ejecuta (optimista) o se ejecuta más tarde a otro precio.
- **Ubicación:** papel.py:332-343; papel.py:478-515
- **Evidencia:** auditor2/scripts/2A_hl_info_lectura.py -> resultados/2A_hl_info_lectura.json: candleSnapshot BTC 1m de 5 días (≈7 200 velas pedidas) devuelve 5 000, desde 1796584380000 hasta 1796884320000 (las más recientes; 'devuelve_las_mas_recientes' True). papel.py:339 pide int(desde_ms)..ahora sin paginar; _recuperar_hueco no compara velas[0]['t'] con cursor.
- **Reproducción:** python auditor2/scripts/2A_hl_info_lectura.py <repo> (POST /info de solo lectura) y lectura de papel.py:332-343.
- **Esperado:** Paginar hacia delante (startTime = última vela + 1 min) hasta cubrir el hueco, o como mínimo detectar el hueco sin cubrir y avisar o marcar la operación como 'resultado estimado incompleto'.
- **Observado:** Solo se cubren las últimas ~83 h del hueco y nadie lo dice.
- **Causa raíz:** Supuesto implícito de que candleSnapshot devuelve todo el rango pedido.
- **Impacto técnico:** Resultado del simulado optimista tras parones largos.
- **Impacto financiero:** No cuantificado (depende de cuántos parones > 83 h hubo con posiciones abiertas; no medido).
- **Impacto operativo:** Sesga la evidencia en simulado justo en los casos que R-14 quería corregir.
- **Solución:** Paginar en _velas_1m cuando len == 5000 o velas[0]['t'] > desde_ms + 60 000; registrar en huecos_recuperados si quedó un tramo sin velas.
- **Alternativas:** Para huecos largos usar velas de 5 min o 15 min (menos velas) para el tramo antiguo, sabiendo que pierden detalle.
- **Efectos secundarios:** Más peso en el limitador al volver de un parón largo (≈20 + 1 por cada 60 velas por petición).
- **Dependencias:** Ninguna.
- **Complejidad:** baja
- **Urgencia:** proxima_fase
- **Pruebas necesarias:** Prueba con un Info falso que devuelva como mucho 5 000 velas recientes: un stop cruzado en la vela 100 del hueco debe ejecutarse.
- **Criterios de aceptación:** Un hueco de 6 días se cubre entero o queda marcado como incompleto.
- **Fuentes:** POST https://api.hyperliquid.xyz/info candleSnapshot (consulta del 10/12/2026, resultados/2A_hl_info_lectura.json); https://docs.chainstack.com/reference/hyperliquid-info-user-fills (límites de respuesta de /info, tercero); https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/info-endpoint (consultada el 10/12/2026; candleSnapshot: 'Only the most recent 5000 candles are available'); https://www.freqtrade.io/en/stable/exchanges/ (consultada el 10/12/2026; 'hyperliquid only offers 5000 historic candles')
- **Revisión cruzada:**
  - A1: **discute**, propone P3 (confianza media, reproducido: no). El mecanismo está bien descrito. La severidad depende de que el PC esté parado más de 3,5 días, cosa que no ha ocurrido. Cuando ocurra, el efecto es optimista (posiciones que deberían haberse parado siguen vivas) y sesga al alza el R en vivo de esas operaciones. La cuenta agresiva tiene el mismo tope de 5 000 velas (mi 1B, §6.5). Propongo P3 con nota «P2 si se migra a un VPS con mantenimientos largos».
  - A3: **confirma**, propone P2 (confianza alta, reproducido: sí). Si el hueco no se recupera, al menos debería quedar en papel.json → huecos_recuperados como «parcial» y verse en el panel. Hoy huecos_recuperados no aparece en ninguna vista.

### A2-E-011 · P3 · En real, el funding de una operación se lee con UNA sola llamada a userFunding sin paginar: con varias posiciones y operaciones largas se perderían pagos (en simulado no hay tope)

- **Auditor:** A2 · **categoría:** ejecucion · **componente:** ejecucion.Ejecutor.funding / gestor.procesar_cierre
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** evidencia_parcial
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** procesar_cierre pide self.ej.funding(abierta_ts, fin) y Ejecutor.funding llama una vez a info.user_funding_history. userFunding devuelve los pagos de TODAS las monedas de la cuenta. Si, como fundingHistory, devuelve como mucho 500 registros empezando por startTime, una operación de 14 días (duracion_max_global_h = 336) con 3 posiciones a la vez (≈1 000 pagos) perdería los más recientes y el funding de la operación saldría mal. La cuenta simulada no tiene ese tope (papel.user_funding_history filtra su lista local), así que el simulado no puede mostrar el problema.
- **Ubicación:** ejecucion.py:420-427; gestor.py:1570-1580; papel.py:628-629
- **Evidencia:** Verificado: fundingHistory (BTC, 60 días) devuelve exactamente 500 registros desde startTime (499 h; resultados/2A_hl_info_lectura.json). NO verificado: el tope de userFunding (necesita una dirección de usuario, fuera de lo permitido); las docs de terceros consultadas describen ventanas startTime/endTime sin decir el tope. Ejecutor.funding no pagina.
- **Reproducción:** Lectura del código y consulta fundingHistory de solo lectura.
- **Esperado:** Paginar userFunding por tiempo hasta 'fin' (startTime = último + 1) como ya hace datos.descargar_funding con fundingHistory.
- **Observado:** Una sola llamada.
- **Causa raíz:** La API de la cuenta simulada no reproduce los límites de respuesta de la real.
- **Impacto técnico:** Funding atribuido incompleto en real.
- **Impacto financiero:** Solo en real; pequeño (funding por hora del orden de 0,001 % del nocional) pero sesga el R neto contabilizado.
- **Impacto operativo:** Ninguno hoy.
- **Solución:** Paginar en Ejecutor.funding; añadir un tope de 500 a papel.user_funding_history para que las pruebas lo ejerciten.
- **Alternativas:** Pedir por ventanas de 24 h.
- **Efectos secundarios:** Más peso de API al cerrar operaciones largas.
- **Dependencias:** Verificar el tope real de userFunding en la testnet (CP-A10).
- **Complejidad:** baja
- **Urgencia:** antes_de_real
- **Pruebas necesarias:** Info falso con tope de 500 registros: el funding de la operación cuadra.
- **Criterios de aceptación:** El funding contabilizado no depende del número de pagos.
- **Fuentes:** POST https://api.hyperliquid.xyz/info fundingHistory (10/12/2026); https://docs.chainstack.com/reference/hyperliquid-info-user-funding (tercero); https://goldrush.dev/docs/api-reference/hyperliquid-info/user-funding (tercero); https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/info-endpoint (consultada el 10/12/2026; 'Responses that take a time range will only return 500 elements ... use the last returned timestamp as the next startTime for pagination'); https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/info-endpoint/perpetuals (consultada el 10/12/2026; userFunding toma startTime y endTime, es decir, es una respuesta por rango); https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/rate-limits-and-user-limits (consultada el 10/12/2026; userFunding suma peso extra por cada 20 elementos devueltos)
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza media, reproducido: no). Solo en real. Efecto cuantitativo potencial: el funding de una operación larga quedaría infravalorado, y con él el R neto y la comparación con el laboratorio. Antes de real.
  - A3: **confirma**, propone P3 (confianza media, reproducido: no). —

### A2-E-012 · P3 · El simulado cobra el funding de cada hora con la tasa PREDICHA de la hora nueva (metaAndAssetCtxs.funding), no con la tasa pagada de la hora que termina

- **Auditor:** A2 · **categoría:** ejecucion · **componente:** papel.CuentaPapel._funding
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** Al pasar la hora, _funding lee ctx.funding de metaAndAssetCtxs, que es la estimación para la hora en curso, y la aplica como pago de la hora cerrada. Hyperliquid paga con la tasa de la hora que acaba de terminar (la que luego aparece en fundingHistory). Para las horas perdidas (CP-M15) el propio código ya usa fundingHistory, así que hay dos criterios distintos según el bot estuviera parado o no. El precio (oráculo) sí es el correcto.
- **Ubicación:** papel.py:261-289
- **Evidencia:** resultados/2A_hl_info_lectura.json (10/12/2026 06:32 UTC): BTC predicho 1,25e-05 frente a los 6 últimos pagados 3,25e-06, -3,68e-06, 3,48e-06, 8,32e-06, 1,25e-05 y 8,65e-06; TRUMP predicho -6,63e-05 frente a -3,97e-05 … -6,60e-05. No se midió el sesgo acumulado.
- **Reproducción:** python auditor2/scripts/2A_hl_info_lectura.py <repo>
- **Esperado:** Usar el último registro de fundingHistory de la hora pagada (como _funding_perdido).
- **Observado:** Tasa predicha.
- **Causa raíz:** Atajo para no hacer una petición por moneda.
- **Impacto técnico:** Funding simulado con ruido; no se sabe si sesgado.
- **Impacto financiero:** Pequeño: del orden de 1e-5 por hora del nocional.
- **Impacto operativo:** Ninguno.
- **Solución:** Reutilizar _funding_perdido también para la hora actual (fundingHistory con startTime = hora anterior).
- **Alternativas:** Medir el error acumulado comparando papel.d['funding'] con fundingHistory a posteriori.
- **Efectos secundarios:** Una petición fundingHistory (peso 20) por moneda abierta y hora.
- **Dependencias:** Ninguna.
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** El funding simulado de una hora coincide con fundingHistory × oráculo × tamaño.
- **Criterios de aceptación:** Diferencia nula frente a fundingHistory en una muestra de horas.
- **Fuentes:** POST https://api.hyperliquid.xyz/info metaAndAssetCtxs y fundingHistory (10/12/2026); https://hyperliquid.gitbook.io/hyperliquid-docs/trading/funding (consultada el 10/12/2026; la prima se muestrea cada 5 s y se promedia en la hora; el pago es tamaño × precio del oráculo × tasa. El bot usa oraclePx, como dice la documentación)
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza alta, reproducido: no). La diferencia entre la tasa predicha y la realizada es pequeña frente al R de estrategias con stops de 2 a 12 %: ruido, no sesgo, salvo en el carry, donde el funding ES el resultado. El carry tiene su propio motor y usa fundingHistory (A2-S-013 trata su valoración). P3.
  - A3: **confirma**, propone P3 (confianza media, reproducido: no). Sesgo esperado pequeño y de signo variable.

### A2-E-013 · P3 · Cada entrada con orden límite bloquea el hilo principal hasta ~20-25 s; varias entradas en el mismo cierre de vela retrasan la gestión de las posiciones abiertas

- **Auditor:** A2 · **categoría:** ejecucion · **componente:** gestor.Gestor.abrir / bot.procesar_candidatas
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** analisis_estatico
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** Con ordenes.entrada_limite true y espera_limite_seg 20 (config.json), abrir() consulta la ALO cada 2 s hasta 10 veces y después la cancela con confirmación (1-3 consultas más), todo en el hilo del bucle. procesar_candidatas abre las aprobadas una tras otra. Con N entradas en el mismo cierre de vela, el ciclo se alarga ~20·N s y en ese tiempo no se concilia, no se gestiona el trailing ni el tiempo máximo de las abiertas ni se vigila la liquidación. Los stops ya puestos siguen en el exchange (o en papel), así que la protección básica no se pierde.
- **Ubicación:** gestor.py:1037-1060; configuracion.py:110; bot.py:905-915
- **Evidencia:** Código: bucle 'for _ in range(max(1, int(cfg["espera_limite_seg"] // 2)))' con self.esperar(2); config.json 'espera_limite_seg': 20. Ledger del repositorio: 47 entradas ALO abiertas, 16 completadas y 17 canceladas tras la espera (las canceladas agotaron la espera de 20 s).
- **Reproducción:** Lectura de gestor.abrir; recuento de orden_estado rol 'entrada' en registro/ledger.jsonl.
- **Esperado:** La espera de la entrada no bloquea la gestión del resto (máquina de estados por ciclo o un hilo de ejecución por entrada).
- **Observado:** Bloqueo secuencial.
- **Causa raíz:** Diseño síncrono de la entrada.
- **Impacto técnico:** Latencia de gestión de hasta ~20·N s.
- **Impacto financiero:** Bajo: retraso de trailing o de cierre por tiempo de decenas de segundos.
- **Impacto operativo:** El vigilante de cuelgue (1 200 s) queda lejos; no hay riesgo de reinicio.
- **Solución:** Convertir la entrada límite en un estado 'entrada_pendiente' que se revisa en cada ciclo (como ya hace la conciliación con 'enviada').
- **Alternativas:** Reducir espera_limite_seg cuando haya varias candidatas.
- **Efectos secundarios:** Más estados intermedios que persistir (ver A2-E-002).
- **Dependencias:** A2-E-002.
- **Complejidad:** media
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Tres entradas en el mismo ciclo: la gestión de una abierta se ejecuta en el ciclo siguiente sin esperar 60 s.
- **Criterios de aceptación:** Duración del ciclo independiente del número de entradas límite.
- **Fuentes:** Código en 8c7a665; registro/ledger.jsonl (copia del repositorio)
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza alta, reproducido: no). Añado el ángulo cuantitativo: con ~1/3 de las ALO canceladas sin llenar, las entradas que SÍ se llenan están sesgadas a los casos en que el precio vino en contra (selección adversa de las órdenes límite). El laboratorio y mi backtest suponen entrada tomadora en todas las señales (mi informe_1A, «Filtros sin historia»), así que la población operada no es la validada. Es otra pieza de A1-Q-002. No lo convierto en hallazgo nuevo porque no he medido el R de las canceladas frente a las llenadas [H].
  - A3: **confirma**, propone P3 (confianza media, reproducido: no). El Taller mide p95: un bloqueo de 20-25 s cada 4 h no sube el p95 y queda escondido en la estadística del panel. Propondría mostrar también el máximo.

### A2-S-005 · P3 · ThreadingHTTPServer sin timeout de conexión: una petición a medias retiene un hilo indefinidamente

- **Auditor:** A2 · **categoría:** seguridad · **componente:** panel.py (main)
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** BaseHTTPRequestHandler no tiene timeout por defecto; cada conexión colgada mantiene un hilo. Desde el túnel, Cloudflare amortigua (entrega peticiones completas), así que el riesgo es sobre todo local.
- **Ubicación:** panel.py:1742
- **Evidencia:** Petición 'GET / HTTP/1.1' sin terminar: la conexión seguía abierta a los 8 s (auditoria_integral_2026-12/auditor2/resultados/2B_seguridad_panel_sin_clave.txt, última prueba).
- **Reproducción:** python 2B_seguridad_panel.py 18080
- **Esperado:** El servidor corta conexiones inactivas (p. ej. 30 s).
- **Observado:** Sin límite.
- **Causa raíz:** Manejador sin atributo timeout.
- **Impacto técnico:** Agotamiento de hilos/descriptores con muchas conexiones lentas.
- **Impacto financiero:** Ninguno.
- **Impacto operativo:** Panel lento o caído; el bot no se ve afectado.
- **Solución:** Manejador.timeout = 30 (y límite de conexiones simultáneas).
- **Alternativas:** Servidor WSGI con límites.
- **Efectos secundarios:** El SSE de /api/feed/stream necesita su propio manejo del timeout.
- **Dependencias:** —
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Conexión a medias cortada tras el timeout; SSE sigue funcionando.
- **Criterios de aceptación:** Conexión inactiva cerrada en ≤ 30 s.
- **Fuentes:** https://cheatsheetseries.owasp.org/cheatsheets/Denial_of_Service_Cheat_Sheet.html (consultada el 10/12/2026; ataques HTTP lentos; 'Define an absolute connection timeout' y timeouts de lectura)
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza baja, reproducido: no). Fuera de mi área. Sin efecto en las métricas.
  - A3: **confirma**, propone P3 (confianza media, reproducido: no). Detrás de cloudflared el riesgo es menor (el túnel corta conexiones lentas), pero no lo he comprobado.

### A2-S-006 · P3 · Telegram: un envío rechazado (token revocado, chat erróneo, 400/401/429) se da por bueno sin rastro

- **Auditor:** A2 · **categoría:** observabilidad · **componente:** notificaciones.py
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** _llamar devuelve r.json() sin mirar el código HTTP ni 'ok'; _enviar_en_fondo solo registra excepciones de red. El sistema marca 'notificaciones' como correcto solo porque hay token y chat.
- **Ubicación:** notificaciones.py:98-113; bot.py:2316; despliegue/avisos.py:20-27
- **Evidencia:** requests.post sustituido por uno que responde 401 {'ok': false}: 1 llamada sendMessage, log vacío, activo=True (auditoria_integral_2026-12/auditor2/resultados/2B_observabilidad.txt).
- **Reproducción:** nice python 2B_observabilidad.py <copia>
- **Esperado:** Si Telegram rechaza, aviso en el log, contador de fallos y componente 'notificaciones' degradado.
- **Observado:** Los avisos se pierden en silencio. Hoy Telegram no está configurado (pendiente 1), así que el fallo aún no se manifiesta.
- **Causa raíz:** Se asume que la API de Telegram lanza excepción al fallar; responde 200/4xx con JSON.
- **Impacto técnico:** Canal de alertas roto sin que nadie lo sepa.
- **Impacto financiero:** Ninguno hoy; en real, un aviso de stop ausente que no llega.
- **Impacto operativo:** Falsa sensación de vigilancia.
- **Solución:** Comprobar r.status_code y res.get('ok'); si falla, log de aviso (enmascarado), contador y sistema.marcar('notificaciones','degradado'); respetar retry_after en 429.
- **Alternativas:** Prueba de envío al arrancar (herramientas\probar-avisos.bat ya existe, pero es manual).
- **Efectos secundarios:** Ninguno.
- **Dependencias:** —
- **Complejidad:** baja
- **Urgencia:** antes_de_real
- **Pruebas necesarias:** Respuesta 401/ok:false -> log y componente degradado.
- **Criterios de aceptación:** Un rechazo de Telegram aparece en bot.log y en el panel.
- **Fuentes:** https://core.telegram.org/bots/api#making-requests (respuesta con campo 'ok'; consultado por conocimiento previo, no abierto en esta sesión) [10/12/2026: host no permitido en la sesión; sigue sin abrir]
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza baja, reproducido: no). Fuera de mi área. Telegram aún no está configurado (pendiente 1 de CLAUDE.md).
  - A3: **confirma**, propone P3 (confianza media, reproducido: no). Hoy Telegram no está configurado («telegram: pendiente» en el Taller).

### A2-S-007 · P3 · El Alertador (P09-T05) solo se usa para 'parada_experimental' y, con Telegram sin configurar, su salida no va a ningún sitio

- **Auditor:** A2 · **categoría:** observabilidad · **componente:** alertas.py / bot._alertador
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3 · **grupo:** G03 Parada experimental por corte de red sin salida ni aviso (secundario)
- **Origen:** fase1
- **Descripción:** El catálogo tiene 9 tipos (stop_ausente, descuadre, huerfana, datos_caducados, divergencia, error_persistente, hash, limite, parada_experimental) pero bot.py solo emite 'parada_experimental' y nunca llama a resolver(). El sumidero solo escribe en el log si tg es None, y tg nunca es None (por defecto Telegram(None, None) inactivo): con Telegram apagado la alerta se descarta.
- **Ubicación:** bot.py:691-701; bot.py:279; bot.py:684; alertas.py
- **Evidencia:** Alertador con el sumidero literal de bot.py y Telegram inactivo: log vacío, cola 0 (auditoria_integral_2026-12/auditor2/resultados/2B_observabilidad.txt). grep: única llamada a emitir en bot.py:684.
- **Reproducción:** nice python 2B_observabilidad.py <copia>
- **Esperado:** Alertas con escalado y aviso de resuelta para los 9 tipos; con Telegram apagado, al menos al log.
- **Observado:** Mitigado: en el mismo punto se escribe log_sis.error y un incidente del sistema; para los otros 8 tipos el escalado no existe.
- **Causa raíz:** Comprobación 'tg is not None' en vez de 'tg.activo'; integración de P09-T05 incompleta.
- **Impacto técnico:** Escalado/resolución de alertas inexistente; código parcialmente muerto.
- **Impacto financiero:** Ninguno hoy.
- **Impacto operativo:** La documentación promete alertas accionables que no existen.
- **Solución:** Sumidero: si not tg.activo -> log; emitir/resolver para stop_ausente, descuadre, huérfana, datos caducados, etc. o recortar el catálogo.
- **Alternativas:** Eliminar el Alertador y documentar que las alertas son incidentes del sistema.
- **Efectos secundarios:** Más avisos en Telegram.
- **Dependencias:** A2-S-006.
- **Complejidad:** media
- **Urgencia:** antes_de_real
- **Pruebas necesarias:** Cada tipo emitido al menos por un camino; con Telegram inactivo aparece en el log.
- **Criterios de aceptación:** Prueba que recorre el catálogo y comprueba que cada tipo tiene emisor.
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza media, reproducido: no). Lo relaciono con A2-E-008: si la parada salta, hoy no hay ningún canal que la haga visible. Eso convierte un problema de evidencia en uno silencioso.
  - A3: **confirma**, propone P3 (confianza media, reproducido: no). Frontera con producto: sin Telegram, el panel es el único canal, y las alertas del Alertador no llegan a él.

### A2-S-008 · P3 · config_panel.restaurar trocea el mensaje de error de validación letra a letra

- **Auditor:** A2 · **categoría:** producto · **componente:** config_panel.py
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** '; '.join(map(str, e.args[0])) cuando e.args[0] es una cadena produce 'C; o; n; f; i; g; …'. aplicar_cambios sí distingue lista/cadena.
- **Ubicación:** config_panel.py:414-417
- **Evidencia:** 2B_gates.py: copia con ordenes.tolerancia_stop_pct = 0,5 -> 'la copia no es válida con esta versión: C; o; n; f; i; g; u; r; a; c; i; ó; n; …' (auditoria_integral_2026-12/auditor2/resultados/2B_gates.txt).
- **Reproducción:** nice python 2B_gates.py <copia> <tmp>
- **Esperado:** Mensaje legible con la lista de errores.
- **Observado:** Mensaje ilegible en el panel.
- **Causa raíz:** Se asume que ErrorConfig.args[0] es una lista.
- **Impacto técnico:** Ninguno funcional (se rechaza bien).
- **Impacto financiero:** Ninguno.
- **Impacto operativo:** Roberto no sabe por qué no se restaura.
- **Solución:** Reutilizar el mismo tratamiento que aplicar_cambios.
- **Alternativas:** —
- **Efectos secundarios:** —
- **Dependencias:** —
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** restaurar con copia inválida: mensaje sin '; ' entre letras.
- **Criterios de aceptación:** Mensaje igual al de configuracion.validar.
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza baja, reproducido: no). Cosmético.
  - A3: **confirma**, propone P3 (confianza alta, reproducido: no). Lo ve el usuario en el panel.

### A2-S-009 · P3 · La huella de promoción no incluye las versiones de las dependencias (SDK de Hyperliquid, eth-account, requests…)

- **Auditor:** A2 · **categoría:** seguridad · **componente:** promocion.py (huella)
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** analisis_estatico
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** hash_codigo recorre ARCHIVOS_CODIGO (.py del bot); requirements*.txt no está. Actualizar hyperliquid-python-sdk (que firma y envía órdenes) o eth-account no invalida ninguna aprobación ni la confirmación local del piloto.
- **Ubicación:** promocion.py:50-110; promocion.py:189-200; requirements.txt; requirements-bloqueado.txt
- **Evidencia:** 2B_gates.py: 'requirements*.txt en ARCHIVOS_CODIGO: False' (auditoria_integral_2026-12/auditor2/resultados/2B_gates.txt). CP-M18 compara pip freeze al instalar, pero el actualizador solo avisa.
- **Reproducción:** nice python 2B_gates.py <copia> <tmp>
- **Esperado:** Cambiar la versión de una librería que interviene en órdenes cambia la huella.
- **Observado:** No cambia.
- **Causa raíz:** La huella se pensó para el código propio.
- **Impacto técnico:** Una aprobación de real sobrevive a un cambio de la librería de órdenes.
- **Impacto financiero:** Solo en real (hoy imposible por cerrojo_real).
- **Impacto operativo:** —
- **Solución:** Añadir requirements-bloqueado.txt (normalizado) o la salida de importlib.metadata de los paquetes críticos a la huella.
- **Alternativas:** Comprobar al arrancar en real que pip freeze == requirements-bloqueado.txt y negarse si no.
- **Efectos secundarios:** Cambia la huella una vez.
- **Dependencias:** —
- **Complejidad:** baja
- **Urgencia:** antes_de_real
- **Pruebas necesarias:** Cambiar una versión en requirements-bloqueado.txt cambia la huella.
- **Criterios de aceptación:** Prueba que lo demuestra.
- **Fuentes:** https://cheatsheetseries.owasp.org/cheatsheets/Vulnerable_Dependency_Management_Cheat_Sheet.html (consultada el 10/12/2026; análisis automatizado de dependencias desde el principio, incluidas las transitivas)
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza media, reproducido: no). Relevante para la reproducibilidad: una versión distinta de numpy o pandas puede cambiar resultados del laboratorio (redondeos, ordenaciones estables). Lo apoyo.
  - A3: **confirma**, propone P3 (confianza media, reproducido: no). —

### A2-S-010 · P3 · Patrones de ocultar_secretos incompletos: no cubre claves de Groq (gsk_…) ni credenciales dentro de URL

- **Auditor:** A2 · **categoría:** seguridad · **componente:** observabilidad.py
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** Tokens de Telegram, claves 0x, Authorization, key=valor y hc-ping se enmascaran; 'gsk_' + 48 caracteres y 'https://usuario:clave@host' pasan tal cual.
- **Ubicación:** observabilidad.py:55-75
- **Evidencia:** auditoria_integral_2026-12/auditor2/resultados/2B_observabilidad.txt (5 OK, 2 sin enmascarar).
- **Reproducción:** nice python 2B_observabilidad.py <copia>
- **Esperado:** Defensa en profundidad para cualquier secreto que acabe en un mensaje de excepción.
- **Observado:** Dos formatos sin cubrir.
- **Causa raíz:** Lista de patrones cerrada a los secretos que había al escribirla (Groq llegó después).
- **Impacto técnico:** Si una excepción incluyera la clave de Groq, llegaría al log/panel. No se ha visto ningún caso.
- **Impacto financiero:** Ninguno.
- **Impacto operativo:** —
- **Solución:** Añadir patrones gsk_[A-Za-z0-9]{20,} y ://[^/@\s]+:[^/@\s]+@.
- **Alternativas:** Enmascarar por valor (leer de .env los valores y sustituirlos).
- **Efectos secundarios:** —
- **Dependencias:** —
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Casos de la prueba 2B.
- **Criterios de aceptación:** Los 7 casos enmascarados.
- **Fuentes:** https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html (consultada el 10/12/2026; 'Data to exclude': tokens de acceso, contraseñas…); https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html (consultada el 10/12/2026)
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza media, reproducido: no). Fuera de mi área.
  - A3: **confirma**, propone P3 (confianza media, reproducido: no). P3 correcto.

### A2-S-011 · P3 · Cuenta agresiva: un fallo de red (requests.RequestException) o un JSON malo aborta toda la pasada y pierde las señales del resto del universo en ese cuarto de hora

- **Auditor:** A2 · **categoría:** persistencia · **componente:** agresiva/motor.py
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** media · **verificación:** analisis_estatico
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** _info solo convierte a ErrorApi los códigos HTTP; requests.Timeout/ConnectionError y un 200 con cuerpo no JSON salen como otras excepciones. _graficos y _senales solo capturan ErrorApi/ErrorLimite; en _senales 'ultimo_bloque' ya se ha marcado, así que tras la excepción el resto de monedas del universo no se mira hasta el siguiente cuarto de hora. bucle() captura la excepción y la anota.
- **Ubicación:** agresiva/motor.py:61-70; agresiva/motor.py:234-266; agresiva/motor.py:345-357; agresiva/motor.py:381-426
- **Evidencia:** Lectura del código (excepciones capturadas en cada bloque). No reproducido.
- **Reproducción:** post falso que lance requests.Timeout en el candleSnapshot de 15 min de la 2.ª moneda del universo y comprobar que la 3.ª no se evalúa.
- **Esperado:** Un fallo de red en una moneda solo salta esa moneda.
- **Observado:** Se salta el resto del cuarto de hora; el estado en memoria se guarda en la pasada siguiente.
- **Causa raíz:** _info no normaliza las excepciones de requests.
- **Impacto técnico:** Señales perdidas de forma no aleatoria (dependen del orden por volumen).
- **Impacto financiero:** Experimento simulado: sesga ligeramente la muestra de la agresiva (sin cifra).
- **Impacto operativo:** —
- **Solución:** En _info: envolver requests.RequestException y ValueError en ErrorApi.
- **Alternativas:** try/except amplio por moneda.
- **Efectos secundarios:** —
- **Dependencias:** —
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** La del apartado reproducción.
- **Criterios de aceptación:** Un Timeout en una moneda no impide evaluar las demás.
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza media, reproducido: no). Efecto cuantitativo: una pasada perdida retrasa la gestión de stops de 15 min de la agresiva, aunque vela_disparo la recupera en la pasada siguiente con las velas de 1 min. El sesgo es pequeño.
  - A3: **confirma**, propone P3 (confianza baja, reproducido: no). —

### A2-S-012 · P3 · Carry: el apagado del bot no espera al hilo del carry; os._exit puede cortar entre papel_spot.json y papel_carry.json

- **Auditor:** A2 · **categoría:** persistencia · **componente:** bot.py / carry/motor.py
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** media · **verificación:** hipotesis
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** HiloCarry es daemon; bot.apagar() no lo espera y _salir() hace os._exit. El contado (papel_spot.json) se guarda en cada ejecución y la cartera (papel_carry.json) al final de la pasada: un corte entre ambos deja el contado comprado y la cartera sin la pata ni el gasto.
- **Ubicación:** bot.py:2456-2479; bot.py:2692-2700; carry/motor.py:186-231; carry/motor.py:434-497; carry/papel_spot.py:39-54; carry/papel_spot.py:107
- **Evidencia:** Lectura del código; no reproducido (requiere cortar el proceso en una ventana de milisegundos durante una apertura del carry).
- **Reproducción:** Prueba con un motor del carry y un PapelSpot que lance SystemExit justo después de spot.guardar en una apertura.
- **Esperado:** Apagado: parar.set() y join del hilo del carry antes de os._exit; o un único archivo de estado.
- **Observado:** Sin join.
- **Causa raíz:** Dos archivos de estado sin transacción y salida forzada del proceso.
- **Impacto técnico:** Posible descuadre de la contabilidad ficticia del carry.
- **Impacto financiero:** Ninguno (dinero ficticio).
- **Impacto operativo:** Promoción del carry evaluada sobre una cartera descuadrada.
- **Solución:** En apagar(): si self.carry, parar.set() y self.carry.hilo.join(timeout=30). A medio plazo, guardar contado y cartera en un solo archivo.
- **Alternativas:** Reconciliar al arrancar contado frente a cartera.
- **Efectos secundarios:** Apagado hasta 30 s más lento.
- **Dependencias:** —
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Apagado durante una pasada: ambos archivos coherentes.
- **Criterios de aceptación:** Tras apagar, cartera y contado cuadran.
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza media, reproducido: no). Si papel_spot.json y papel_carry.json quedan descuadrados, el carry tendría una pata sin la otra en su contabilidad, y eso falsea su PnL. Es una probabilidad baja por apagado.
  - A3: **confirma**, propone P3 (confianza baja, reproducido: no). —

### A2-S-013 · P3 · Carry: el funding de horas pasadas se valora con la marca de ahora y la igualación de patas no entra en comisiones_apertura

- **Auditor:** A2 · **categoría:** datos · **componente:** carry/papel_perp.py / carry/ejecucion.py
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** media · **verificación:** analisis_estatico
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** acreditar_funding multiplica sz × marca ACTUAL × tasa para todos los pagos atrasados (tras un parón, varias horas con un único precio). La comisión de la orden de igualación de tamaños no se suma a comisiones_apertura (sí se descuenta de la caja).
- **Ubicación:** carry/papel_perp.py:97-111; carry/ejecucion.py:103-118
- **Evidencia:** Lectura del código (líneas citadas).
- **Reproducción:** Prueba con dos pagos de horas distintas y marcas distintas.
- **Esperado:** Notional de cada hora (precio de esa hora) e informe de comisiones completo.
- **Observado:** Aproximación con la marca actual; informe de comisiones incompleto.
- **Causa raíz:** Simplificación del simulador.
- **Impacto técnico:** Error pequeño en el funding acreditado tras parones; métricas de coste algo optimistas.
- **Impacto financiero:** Simulado; magnitud no medida.
- **Impacto operativo:** —
- **Solución:** Usar el precio de la vela de 1 h de cada pago (como papel._funding_perdido) y sumar la igualación a las comisiones registradas.
- **Alternativas:** —
- **Efectos secundarios:** Cambia la promoción del carry (huella_carry).
- **Dependencias:** —
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Funding con varias horas y precios.
- **Criterios de aceptación:** Funding por hora con su precio.
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza alta, reproducido: no). Con el hilo cada 10 min, normalmente se acredita un pago por llamada y el error es nulo. Solo importa tras un parón. Mi A1-Q-010 ya dice que el carry en vivo no mide lo validado; esto es menor que eso.
  - A3: **confirma**, propone P3 (confianza media, reproducido: no). Con 0 operaciones del carry (A1-Q-010), hoy no tiene efecto.

### A2-S-014 · P3 · Documentación de hilos desfasada: supervisor.HILOS dice 'carry_hilo.lock' (el código usa carry.lock) y 15 min para noticias (por defecto 5)

- **Auditor:** A2 · **categoría:** documentacion · **componente:** supervisor.py
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** analisis_estatico
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** El mapa de hilos (P09-T04) no coincide con el código en el nombre del candado del carry ni en la frecuencia de noticias; tampoco dice que el apagado no espera al hilo del carry.
- **Ubicación:** supervisor.py:18-19; supervisor.py:26-27; carry/motor.py:422-433; configuracion.py:195
- **Evidencia:** Lectura de supervisor.py y carry/motor.py.
- **Reproducción:** grep -n carry_hilo supervisor.py; grep -n 'carry.lock' carry/motor.py
- **Esperado:** El mapa refleja el código.
- **Observado:** Desfase.
- **Causa raíz:** Mapa escrito a mano; la prueba solo comprueba que cada Thread esté listado.
- **Impacto técnico:** Ninguno.
- **Impacto financiero:** Ninguno.
- **Impacto operativo:** Diagnóstico confuso.
- **Solución:** Corregir el texto.
- **Alternativas:** Generar el candado desde una constante del módulo.
- **Efectos secundarios:** —
- **Dependencias:** —
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** —
- **Criterios de aceptación:** Texto igual al código.
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza alta, reproducido: sí). Documentación.
  - A3: **confirma**, propone P3 (confianza media, reproducido: no). —

### A2-S-015 · P3 · Liga: eventos_aplicados crece sin límite en liga_estado.json y se convierte en set en cada evento

- **Auditor:** A2 · **categoría:** persistencia · **componente:** liga.py
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** analisis_estatico
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** Cada evento aplicado se añade a una lista que nunca se poda; set(lista) se recalcula por evento (coste O(n) por evento y archivo creciente).
- **Ubicación:** liga.py:433; liga.py:444-457; liga.py:479
- **Evidencia:** Lectura del código.
- **Reproducción:** Simular 10^5 eventos y medir tamaño/tiempo de guardado.
- **Esperado:** Ventana acotada o marca de agua por id/ts.
- **Observado:** Crecimiento lineal indefinido.
- **Causa raíz:** Idempotencia implementada con lista completa.
- **Impacto técnico:** Archivo y tiempo de evaluación crecientes a largo plazo.
- **Impacto financiero:** Ninguno.
- **Impacto operativo:** Lentitud progresiva.
- **Solución:** Guardar marca de agua (último ts/id aplicado) o podar a N días.
- **Alternativas:** —
- **Efectos secundarios:** Hay que preservar la idempotencia al recuperar.
- **Dependencias:** —
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Idempotencia tras poda.
- **Criterios de aceptación:** Tamaño acotado sin reaplicar eventos.
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza alta, reproducido: no). Rendimiento, no métricas.
  - A3: **confirma**, propone P3 (confianza media, reproducido: no). —

### A2-S-016 · P3 · Huecos de pruebas en la plataforma: informe.py 0 %, comprobar.py 16 %, notificaciones.py 53 %, panel.py 77 %; ninguna prueba de Host/rebinding, de bloqueo compartido ni de restaurar fuera de la lista blanca

- **Auditor:** A2 · **categoría:** pruebas · **componente:** tests/
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** Batería completa: 1511 pruebas OK. Cobertura de líneas con coverage.py (concurrency=thread): 77 % total. Los gates tienen buena cobertura (estados_estrategia 98 %, promocion 77 %, liga 89 %, configuracion 89 %), pero los fallos de seguridad hallados (A2-S-001, 003, 004) no tienen prueba que los habría detectado.
- **Ubicación:** auditoria_integral_2026-12/auditor2/resultados/2B_cobertura_report.txt
- **Evidencia:** auditoria_integral_2026-12/auditor2/resultados/2B_bateria_completa.log (1511 OK) y auditoria_integral_2026-12/auditor2/resultados/2B_cobertura_report.txt.
- **Reproducción:** coverage run -m unittest discover -s tests -t . (en una copia)
- **Esperado:** Pruebas de seguridad del panel para Host, token, Origin, bloqueo y restaurar.
- **Observado:** No existen.
- **Causa raíz:** Las pruebas del panel comprueban la ruta feliz y el CSRF clásico, no el modelo de amenaza de rebinding.
- **Impacto técnico:** Regresiones de seguridad sin detectar.
- **Impacto financiero:** Ninguno directo.
- **Impacto operativo:** —
- **Solución:** Añadir las pruebas de 2B_seguridad_panel.py (en proceso, puerto efímero) a tests/.
- **Alternativas:** —
- **Efectos secundarios:** —
- **Dependencias:** A2-S-001/003/004.
- **Complejidad:** baja
- **Urgencia:** proxima_fase
- **Pruebas necesarias:** Las propias.
- **Criterios de aceptación:** Las pruebas fallan con el código actual y pasan con el arreglo.
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza baja, reproducido: no). Añado una laguna del lado cuantitativo: ninguna prueba ejecuta laboratorio.con_aprendizaje con la Memoria actual, y por eso A1-Q-001 (el laboratorio se cae desde el 30/11) pasó desapercibido.
  - A3: **confirma**, propone P3 (confianza media, reproducido: no). Añado un hueco de pruebas que ellos no listan: ninguna prueba ejecuta laboratorio.semana() con aprendizaje.activo=true; por eso pasó A1-Q-001/A3-I-001.

### A2-S-017 · P3 · En el VPS, systemd lanza laboratorio e investigación sin pasar por experimentos.puede_agendarse (fichas P11-T01 / ADR-002)

- **Auditor:** A2 · **categoría:** despliegue · **componente:** despliegue/*.timer, *.service
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** analisis_estatico
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** El bot comprueba la ficha antes de lanzar (investigacion_nocturna está congelada), pero el timer de systemd ejecuta investigacion.py cada noche directamente. Mitigado: investigacion.py respeta laboratorio.busqueda_congelada (true por defecto) y no prueba ideas nuevas.
- **Ubicación:** despliegue/bot-ballenas-investigacion.timer; despliegue/bot-ballenas-investigacion.service; despliegue/bot-ballenas-laboratorio.timer; bot.py:1727-1740; experimentos.py:57-63; herramientas/activar-investigacion-nocturna.bat; herramientas/activar-laboratorio-semanal.bat; herramientas/laboratorio.bat; herramientas/investigar.bat
- **Evidencia:** Lectura de las unidades y de bot.lanzar_investigacion; grep: investigacion.py y laboratorio_semanal.py no llaman a experimentos.puede_agendarse.
- **Reproducción:** grep -n puede_agendarse investigacion.py laboratorio_semanal.py (sin resultados)
- **Esperado:** La misma barrera en ambos caminos.
- **Observado:** En el VPS la ficha no manda.
- **Causa raíz:** La comprobación vive en bot.py y no en los scripts lanzados.
- **Impacto técnico:** Ejecuciones nocturnas que la ficha prohíbe (sin efecto en decisiones).
- **Impacto financiero:** Ninguno.
- **Impacto operativo:** CPU/memoria del VPS cada noche; el VPS aún no existe.
- **Solución:** Comprobar experimentos.puede_agendarse al principio de investigacion.py y laboratorio_semanal.py (salida 0 con mensaje) o no habilitar el timer de investigación.
- **Alternativas:** —
- **Efectos secundarios:** —
- **Dependencias:** Migración a VPS (pendiente 2).
- **Complejidad:** baja
- **Urgencia:** proxima_fase
- **Pruebas necesarias:** Con ficha congelada, el script sale sin trabajar.
- **Criterios de aceptación:** —
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza media, reproducido: no). Hoy no tiene efecto: el VPS no existe y el laboratorio se cae igualmente (A1-Q-001 / A3-I-001).
  - A3: **confirma**, propone P3 (confianza media, reproducido: no). —

### A2-S-018 · P3 · Instalación del túnel: cloudflared 'latest' descargado e instalado como root sin verificar firma ni suma; en Windows el token se escribe a la vista

- **Auditor:** A2 · **categoría:** despliegue · **componente:** despliegue/cloudflare_linux.sh, despliegue/cloudflare_windows.ps1
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** analisis_estatico
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** El .deb se baja de releases/latest de GitHub y se instala con dpkg -i sin comprobar suma/firma ni fijar versión. En Windows, Read-Host sin -AsSecureString muestra el token del túnel en pantalla (el de Linux usa read -s).
- **Ubicación:** despliegue/cloudflare_linux.sh:13-17; despliegue/cloudflare_windows.ps1:27-28
- **Evidencia:** Lectura de los scripts.
- **Reproducción:** —
- **Esperado:** Repositorio apt oficial con clave GPG (o suma publicada) y versión fijada; token oculto al escribir.
- **Observado:** Confianza solo en TLS y en 'latest'.
- **Causa raíz:** Script de comodidad.
- **Impacto técnico:** Cadena de suministro más débil; token visible a quien mire la pantalla.
- **Impacto financiero:** Ninguno directo.
- **Impacto operativo:** —
- **Solución:** Usar el repositorio pkg.cloudflare.com con su clave; Read-Host -AsSecureString.
- **Alternativas:** Descargar con suma SHA-256 fijada en el script.
- **Efectos secundarios:** —
- **Dependencias:** —
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** —
- **Criterios de aceptación:** —
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza baja, reproducido: no). Fuera de mi área.
  - A3: **confirma**, propone P3 (confianza media, reproducido: no). —

### A2-S-019 · P3 · Unidades systemd con endurecimiento básico solamente (sin ProtectHome, PrivateDevices, RestrictAddressFamilies, CapabilityBoundingSet…) y sin MemoryMax en panel y agresiva

- **Auditor:** A2 · **categoría:** despliegue · **componente:** despliegue/*.service
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** analisis_estatico
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** Solo NoNewPrivileges, PrivateTmp y ProtectSystem=full. El panel (expuesto por túnel) corre con el mismo usuario que el bot y puede leer .env (aunque limpia HL_* de su entorno). instalar_vps.sh copia también bot-ballenas-carry.service (que luego desactiva).
- **Ubicación:** despliegue/bot-ballenas.service; despliegue/bot-ballenas-panel.service; despliegue/bot-ballenas-agresiva.service; despliegue/instalar_vps.sh:178-195
- **Evidencia:** Lectura de las unidades.
- **Reproducción:** systemd-analyze security bot-ballenas-panel (en el VPS; no ejecutado aquí)
- **Esperado:** Panel con ProtectSystem=strict, ReadWritePaths mínimos, ProtectHome, PrivateDevices, RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX, CapabilityBoundingSet= vacío, MemoryMax.
- **Observado:** Endurecimiento parcial.
- **Causa raíz:** Unidades escritas para funcionar, no para minimizar privilegios.
- **Impacto técnico:** Si el panel se viera comprometido, alcance igual al del bot (incluido .env).
- **Impacto financiero:** Ninguno hoy.
- **Impacto operativo:** —
- **Solución:** Añadir las directivas y, a medio plazo, un usuario distinto para el panel sin acceso de lectura a .env.
- **Alternativas:** —
- **Efectos secundarios:** Probar que el panel sigue pudiendo escribir comandos_panel.json, config.json y registro/.
- **Dependencias:** Migración a VPS.
- **Complejidad:** media
- **Urgencia:** antes_de_real
- **Pruebas necesarias:** systemd-analyze security; arranque y comandos del panel.
- **Criterios de aceptación:** Puntuación de systemd-analyze mejorada y panel funcional.
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza baja, reproducido: no). Fuera de mi área.
  - A3: **confirma**, propone P3 (confianza media, reproducido: no). —

### A2-S-020 · P3 · En el PC (donde corre el bot) INICIAR.bat instala requirements.txt y no requirements-bloqueado.txt: las dependencias indirectas flotan

- **Auditor:** A2 · **categoría:** despliegue · **componente:** despliegue/iniciar_windows.ps1
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** analisis_estatico
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** CP-M18 fijó el entorno completo en el VPS, pero el lanzador de Windows instala requirements.txt (3 paquetes) y deja que pip resuelva las ~28 dependencias indirectas el día de la instalación; la marca de reinstalación solo mira el hash de requirements.txt. Sin hashes (--require-hashes) en ningún caso.
- **Ubicación:** despliegue/iniciar_windows.ps1:73-81; despliegue/instalar_vps.sh:145-150; requirements.txt; requirements-bloqueado.txt
- **Evidencia:** Lectura de los scripts; pip-audit avisa de que no hay hashes (auditoria_integral_2026-12/auditor2/resultados/2B_dependencias.md).
- **Reproducción:** —
- **Esperado:** pip install -r requirements-bloqueado.txt (idealmente con hashes) también en Windows y comparación con pip freeze.
- **Observado:** Entorno del PC no reproducible respecto al probado.
- **Causa raíz:** CP-M18 se aplicó solo a los scripts de VPS.
- **Impacto técnico:** El PC puede llevar versiones indirectas distintas de las probadas (p. ej. urllib3, eth-*).
- **Impacto financiero:** Ninguno directo.
- **Impacto operativo:** Diferencias PC/VPS difíciles de diagnosticar.
- **Solución:** Instalar requirements-bloqueado.txt en iniciar_windows.ps1 y rehacer la marca con su hash; añadir hashes con pip-compile --generate-hashes.
- **Alternativas:** —
- **Efectos secundarios:** Una reinstalación la primera vez.
- **Dependencias:** —
- **Complejidad:** baja
- **Urgencia:** proxima_fase
- **Pruebas necesarias:** Prueba de despliegue que compruebe el archivo que instala el lanzador.
- **Criterios de aceptación:** pip freeze del PC igual al bloqueado.
- **Fuentes:** https://cheatsheetseries.owasp.org/cheatsheets/Vulnerable_Dependency_Management_Cheat_Sheet.html (consultada el 10/12/2026)
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza alta, reproducido: sí). Lo relaciono con A2-S-009: las dependencias del PC pueden diferir de las de las pruebas y del laboratorio, y la huella no lo detecta.
  - A3: **confirma**, propone P3 (confianza media, reproducido: no). —

### A2-S-021 · P3 · Scripts de VPS incoherentes: actualizar_vps.sh activa el recordatorio de Oracle en cualquier proveedor y restaurar.sh manda arrancar el servicio de carry retirado

- **Auditor:** A2 · **categoría:** despliegue · **componente:** despliegue/actualizar_vps.sh, despliegue/restaurar.sh
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** analisis_estatico
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** instalar_vps.sh solo instala bot-ballenas-recordatorio en Oracle, pero actualizar_vps.sh copia todos los *.timer y hace enable --now de bot-ballenas-recordatorio.timer siempre. restaurar.sh termina pidiendo 'systemctl start … bot-ballenas-carry …', servicio que desde el 29/11 no debe correr (el carry va dentro del bot; carry.lock evita la doble ejecución, pero el hilo del bot queda esperando).
- **Ubicación:** despliegue/actualizar_vps.sh:55-61; despliegue/restaurar.sh:45; despliegue/restaurar.sh:54; despliegue/instalar_vps.sh:185-196
- **Evidencia:** Lectura de los scripts (líneas citadas).
- **Reproducción:** PRUEBA=1 bash despliegue/actualizar_vps.sh (en una copia) y revisar las unidades habilitadas.
- **Esperado:** Mismo criterio de proveedor en instalar y actualizar; instrucciones sin el servicio retirado.
- **Observado:** Incoherencias.
- **Causa raíz:** Cambios del 21/11 y 29/11 aplicados solo en parte de los scripts.
- **Impacto técnico:** Recordatorio mensual inútil en Hetzner; posible carry fuera del bot tras restaurar.
- **Impacto financiero:** Ninguno.
- **Impacto operativo:** Confusión durante una restauración.
- **Solución:** Condicionar el recordatorio a PROVEEDOR=oracle en actualizar_vps.sh; quitar bot-ballenas-carry de restaurar.sh.
- **Alternativas:** —
- **Efectos secundarios:** —
- **Dependencias:** —
- **Complejidad:** baja
- **Urgencia:** proxima_fase
- **Pruebas necesarias:** tests/test_despliegue.py con estos casos.
- **Criterios de aceptación:** —
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza baja, reproducido: no). Fuera de mi área.
  - A3: **confirma**, propone P3 (confianza media, reproducido: no). —

### A2-S-022 · P3 · Copias a R2 con rclone sync y un token que puede borrar: una corrupción local o un servidor comprometido se propagan; solo 14 días de versiones

- **Auditor:** A2 · **categoría:** despliegue · **componente:** despliegue/copia_seguridad.sh, despliegue/configurar_copias.sh
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** media · **verificación:** analisis_estatico
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** La copia es un espejo (sync) con --backup-dir de 14 días y el token de R2 tiene 'Object Read & Write'. Un ledger truncado por un fallo o un atacante con acceso al servidor puede vaciar 'actual' y borrar 'anteriores'. No hay bloqueo de objetos ni copia fuera de línea.
- **Ubicación:** despliegue/copia_seguridad.sh:77-80; despliegue/configurar_copias.sh:1-5
- **Evidencia:** Lectura de los scripts. restaurar.sh --prueba compara tamaños pero no la integridad del ledger.
- **Reproducción:** —
- **Esperado:** Retención inmutable (R2 bucket lock / retención) o un segundo destino sin permiso de borrado, y comprobación del ledger antes de sincronizar.
- **Observado:** Espejo borrable.
- **Causa raíz:** Diseño de copia incremental simple.
- **Impacto técnico:** Pérdida de la verdad contable (registro/ledger.jsonl) más allá de 14 días ante corrupción silenciosa.
- **Impacto financiero:** Ninguno directo.
- **Impacto operativo:** Recuperación imposible de un error detectado tarde.
- **Solución:** Activar reglas de retención/bloqueo en el cubo de R2 y/o copias semanales con nombre de fecha que nunca se borran; validar que ledger.jsonl solo crece antes de sincronizar.
- **Alternativas:** Token sin permiso de borrado + rclone copy en vez de sync.
- **Efectos secundarios:** Más almacenamiento.
- **Dependencias:** Migración a VPS.
- **Complejidad:** media
- **Urgencia:** antes_de_real
- **Pruebas necesarias:** Simulacro: truncar ledger en una copia y comprobar que la copia lo detecta.
- **Criterios de aceptación:** Una versión de hace > 14 días sigue recuperable.
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza media, reproducido: no). Efecto cuantitativo: una corrupción del ledger (A2-E-004) se propagaría a la copia con rclone sync. El ledger es la única fuente de la evidencia en vivo y no se regenera. Apoyo la copia con versiones.
  - A3: **confirma**, propone P3 (confianza media, reproducido: no). Las copias incluyen registro/noticias/** (archivo de noticias que nunca se borra): con sync, una corrupción del archivo de noticias también se propaga. Es menor.

### A2-S-023 · P3 · herramientas/probar-avisos.bat está roto: contiene caracteres BEL (\a) en lugar de '\a' en las rutas y nunca llega a enviar el aviso de prueba

- **Auditor:** A2 · **categoría:** observabilidad · **componente:** herramientas/probar-avisos.bat (CP-A11)
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** Las rutas '.venv\Scripts\activate.bat' y 'despliegue\avisos.py' tienen el byte 0x07 donde iba '\a' ('Scripts<BEL>ctivate.bat', 'despliegue<BEL>visos.py'). La comprobación 'if not exist' falla siempre y el script dice 'Ejecuta antes INICIAR.bat' y sale.
- **Ubicación:** herramientas/probar-avisos.bat:4-7
- **Evidencia:** od -c herramientas/probar-avisos.bat: '\a' (BEL) en los desplazamientos 0o100, 0o220 y 0o440; grep cuenta 3 líneas con BEL. La herramienta de CP-A11 no se puede usar tal cual.
- **Reproducción:** od -c herramientas/probar-avisos.bat \| grep '\\a'
- **Esperado:** Rutas con la barra invertida y la 'a'.
- **Observado:** Caracteres de control.
- **Causa raíz:** El archivo se generó desde una cadena con escape '\a' sin escapar la barra.
- **Impacto técnico:** La prueba de avisos (CP-A11) no funciona.
- **Impacto financiero:** Ninguno.
- **Impacto operativo:** Roberto no puede comprobar Telegram con la herramienta prevista y puede creer que le falta INICIAR.bat.
- **Solución:** Reescribir las dos líneas con '\activate.bat' y '\avisos.py'; añadir a tests/test_codificacion.py que ningún .bat/.ps1/.sh contenga caracteres de control.
- **Alternativas:** —
- **Efectos secundarios:** —
- **Dependencias:** —
- **Complejidad:** baja
- **Urgencia:** proxima_fase
- **Pruebas necesarias:** Prueba de codificación sobre herramientas/*.bat.
- **Criterios de aceptación:** 0 caracteres de control (salvo CR/LF/TAB) en scripts.
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza alta, reproducido: sí). Confirmado.
  - A3: **confirma**, propone P3 (confianza alta, reproducido: sí). —

### A2-S-024 · P3 · El filtro de chat de Telegram (único control de acceso a /pausa, /cerrartodo y /cerrarbot por Telegram) no tiene ninguna prueba: borrarlo no rompe nada

- **Auditor:** A2 · **categoría:** pruebas · **componente:** notificaciones.py (Telegram.comandos) / tests
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** Mutación: 'if str(msg.get("chat", {}).get("id")) != self.chat_id:' -> 'if False:'. Las pruebas que importan notificaciones pasan todas. Ninguna prueba llama a Telegram.comandos(). El código actual filtra bien (análisis estático); lo que falta es la red de seguridad.
- **Ubicación:** notificaciones.py:131-152
- **Evidencia:** auditoria_integral_2026-12/auditor2/resultados/2B_mutaciones.txt (línea 'telegram: comandos de cualquier chat' = SOBREVIVE) y script auditoria_integral_2026-12/auditor2/scripts/2B_mutaciones.py.
- **Reproducción:** nice python 2B_mutaciones.py <copia> <python>
- **Esperado:** Una prueba con getUpdates falso de otro chat que compruebe que se ignora.
- **Observado:** Sin prueba.
- **Causa raíz:** tests/mutaciones.py (P10-T01) no incluye esta barrera.
- **Impacto técnico:** Una regresión dejaría a cualquiera que escriba al bot mandar comandos (cuando Telegram se configure).
- **Impacto financiero:** Ninguno hoy (Telegram sin configurar).
- **Impacto operativo:** —
- **Solución:** Prueba unitaria de comandos() con requests.post falso (chat propio y ajeno) y añadir la mutación a tests/mutaciones.py.
- **Alternativas:** —
- **Efectos secundarios:** —
- **Dependencias:** —
- **Complejidad:** baja
- **Urgencia:** antes_de_real
- **Pruebas necesarias:** La descrita.
- **Criterios de aceptación:** La mutación queda detectada.
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza baja, reproducido: no). Fuera de mi área. Telegram aún no está configurado.
  - A3: **confirma**, propone P3 (confianza media, reproducido: no). —

### A3-I-002 · P3 · El cerebro no tiene valor demostrado: en vivo las propuestas que rechaza rinden más que las que acepta y su predicción no ordena resultados

- **Auditor:** A3 · **categoría:** ia · **componente:** cerebro_vivo / aprendizaje.Memoria.probador / laboratorio.evaluar_cerebro
- **Severidad:** autor P2 → consolidada **P3** · **confianza:** media · **verificación:** evidencia_parcial
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Decisión del coordinador:** Coordinador: los tres coinciden en que el cerebro no tiene valor demostrado. La parte «rechaza lo que gana» queda REFUTADA por A1 como efecto de composición (64 de 103 rechazadas son sombras de momentum_4h; dentro de ruptura_4h el signo se invierte: +0,38 R aceptadas frente a −0,03 R rechazadas). Como hoy solo mide, P3.
- **Descripción:** Desde P01-T02 el cerebro solo mide, así que no decide nada. Su valor no está demostrado: en la foto del repositorio (aprendizaje.json, 29/11) y en vivo (09/12) las propuestas rechazadas rinden más que las aceptadas. La predicción no tiene correlación de rango con el resultado y su error cuadrático es mayor que el de predecir la media constante. En el laboratorio del 29/11 su veredicto es no_supera. Además, las comparaciones del probador mezclan operaciones reales con sombras modeladas y no controlan la mezcla de estrategias (el modelo da +0,10 R a momentum y −0,14 R a funding_4h), así que 'aceptadas frente a rechazadas' está confundido.
- **Ubicación:** cerebro_vivo.py:150-213; aprendizaje.py (probador); laboratorio.py:757-860; cerebro_modelo.json
- **Evidencia:** resultados/3A_cerebro_vivo.json (script scripts/3A_cerebro_vivo.py sobre aprendizaje.json del repositorio): aceptadas n=36, +0,307 R; rechazadas n=103, +0,617 R; diferencia −0,31 R, IC95 bootstrap [−0,75, +0,13]; Spearman(pred, R) = −0,0145 con n=139; MSE de la predicción 1,82 frente a 1,43 de la media constante; 27 días distintos. Panel en vivo (/api/datos, 09/12): aceptadas n=49, +0,111 R, 49 % ganadoras; rechazadas n=140, +0,465 R, 66,4 %; abstenciones n=7, −0,327 R. Laboratorio 29/11 (estrategia_elegida.json): todas las candidatas −0,02 R fuera de muestra (n=3833); cerebro_con_todo +0,05 R (t 1,33, n=1017) fuera de muestra y +0,093 R (t 1,9, n=567) en el holdout; solo HL +0,036 / +0,006. La t es por operación con operaciones solapadas; estado no_supera.
- **Reproducción:** python auditoria_integral_2026-12/auditor3/scripts/3A_cerebro_vivo.py (lee aprendizaje.json en solo lectura).
- **Esperado:** Un filtro que se presenta como 'cerebro' debería separar ganadoras de perdedoras fuera de muestra, por días y por estrategia.
- **Observado:** Sin separación; signo contrario al esperado, aunque con un IC que incluye el 0 (inconcluyente, 27 días).
- **Causa raíz:** Rasgos genéricos (tendencia, impulso, volatilidad, funding, flujo, base) con una relación muy débil con el R de estrategias ya filtradas por sus propias reglas; modelo lineal sin término por régimen; muestra en vivo pequeña y correlacionada.
- **Impacto técnico:** El 'cerebro' consume trabajo de mantenimiento (huella, caducidad, rasgos externos) sin aportar señal medible.
- **Impacto financiero:** Ninguno hoy (no decide). Si volviera a decidir sin nueva validación, rechazaría las operaciones que más rinden (estimación con IC amplio).
- **Impacto operativo:** Riesgo de que alguien lo reactive leyendo textos obsoletos que dicen que decide (ver A3-I-011).
- **Solución:** Mantenerlo solo como medición y definir una evaluación prospectiva prerregistrada (ver informe_3A.md, sección B) estratificada por estrategia y agrupada por días, separando operaciones reales de sombras modeladas. Retirarlo si no pasa el criterio fijado de antemano.
- **Alternativas:** Retirarlo ya del runtime (menos piezas en la huella) y conservar solo el estudio del laboratorio.
- **Efectos secundarios:** Ninguno sobre la operativa.
- **Dependencias:** A3-I-001 (sin laboratorio caduca el 13/12).
- **Complejidad:** media
- **Urgencia:** proxima_fase
- **Pruebas necesarias:** Script de evaluación con bootstrap por días y estratificación por estrategia.
- **Criterios de aceptación:** Informe automático con IC por días y por estrategia, y regla de retirada aplicada sin intervención manual.
- **Fuentes:** aprendizaje.json; estrategia_elegida.json; GET https://bot.kreatyalabs.com/api/datos (09/12/2026); https://arxiv.org/pdf/2207.07048 — S. Kapoor y A. Narayanan, arXiv 2207.07048 (14/07/2022): taxonomía de fugas; [L1] falta de separación limpia entre entrenamiento y prueba; [L3.1] fuga temporal; [L3.2] falta de independencia entre muestras de entrenamiento y prueba, con validación por bloques como remedio. Aplica: bootstrap por días (no independencia)
- **Revisión cruzada:**
  - A1: **discute**, propone P3 (confianza media, reproducido: sí). Estoy de acuerdo en lo esencial: el cerebro NO tiene valor demostrado (no_supera en el laboratorio; en vivo el IC incluye 0 en todos los cortes). Discrepo en la lectura «rechaza lo que gana»: no se sostiene al estratificar. Severidad: desde el 30/11 el cerebro solo mide (no decide en simulado ni en real sin modelo que supere), así que hoy no cambia ninguna operación. Lo propongo como P3; sería P2 si alguien quisiera volver a darle la decisión con estos datos.
  - A2: **discute**, propone P3 (confianza alta, reproducido: no). El análisis es correcto, pero el componente ya no decide nada: sin camino a ninguna decisión, la falta de valor es una conclusión, no un defecto con impacto. P3.

### A3-I-003 · P3 · El modelo del cerebro que se despliega se reentrena con todo, holdout incluido, y aprende que 'faltan datos' equivale a +0,28 R

- **Auditor:** A3 · **categoría:** validacion · **componente:** laboratorio.evaluar_cerebro / cerebro.Modelo
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** analisis_estatico
- **Consenso:** discutido
- **Origen:** fase1
- **Decisión del coordinador:** Coordinador: queda discutido: la mitad sobre los indicadores «falta» con coeficiente positivo se acepta; el reentreno final con todos los datos es práctica normal y no es defecto por sí solo.
- **Descripción:** Tras validar las variantes, el laboratorio reentrena el modelo final con TODAS las candidatas del universo elegido, incluidas las del holdout (l.847-848). Las cifras de fuera de muestra y del holdout son del procedimiento, no de los coeficientes que se despliegan; la única prueba independiente de esos coeficientes es la medición en vivo. Además, el indicador de 'falta' de cada rasgo externo recibe un peso positivo (+0,0694 cada uno, +0,278 R si faltan los cuatro): la ausencia de datos se aprende como señal favorable, seguramente por un efecto de periodo (los tramos sin datos externos son los más antiguos). cerebro_vivo lo neutraliza absteniéndose cuando faltan externos.
- **Ubicación:** laboratorio.py:843-850; cerebro.py (_vector: indicador de falta); cerebro_modelo.json (pesos); cerebro_vivo.py:185-187
- **Evidencia:** cerebro_modelo.json: pesos de falta de dif_funding8h, flujo1, flujo6 y base_pct = 0,0694; bias −0,037; laboratorio.py:847 entrena con base_ent completo.
- **Reproducción:** Leer laboratorio.py:843-850 y los pesos de cerebro_modelo.json.
- **Esperado:** Holdout sellado también para el modelo desplegado, o al menos declararlo; tratar la ausencia de datos sin aprender un efecto de periodo.
- **Observado:** Holdout usado en el ajuste final; peso positivo de la ausencia.
- **Causa raíz:** Práctica habitual de 'reajustar con todo' sin tener en cuenta que el holdout del proyecto debe seguir independiente; imputación con indicador sin control temporal.
- **Impacto técnico:** Las cifras del laboratorio sobrestiman lo que se sabe de los coeficientes desplegados.
- **Impacto financiero:** Ninguno hoy.
- **Impacto operativo:** Ninguno hoy; relevante si el cerebro volviera a decidir.
- **Solución:** Excluir el holdout del ajuste final (o reservar un periodo posterior) y quitar los indicadores de falta o entrenar solo con el tramo con datos externos.
- **Alternativas:** Documentar en estrategia_elegida.json que el modelo desplegado incluye el holdout.
- **Efectos secundarios:** Cambia el modelo y la huella del cerebro.
- **Dependencias:** A3-I-001.
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Prueba de que entrenado_hasta < inicio del holdout.
- **Criterios de aceptación:** El modelo desplegado no contiene operaciones del holdout.
- **Fuentes:** laboratorio.py; cerebro_modelo.json; https://en.wikipedia.org/wiki/Purged_cross-validation (resumen del buscador, NO descargada; López de Prado 2018 cap. 7; SSRN inaccesible por 403); https://arxiv.org/pdf/2207.07048 — S. Kapoor y A. Narayanan, arXiv 2207.07048 (14/07/2022): taxonomía de fugas; [L1] falta de separación limpia entre entrenamiento y prueba; [L3.1] fuga temporal; [L3.2] falta de independencia entre muestras de entrenamiento y prueba, con validación por bloques como remedio. Aplica: [L1] el modelo desplegado se ajusta con el holdout
- **Revisión cruzada:**
  - A1: **discute**, propone P3 (confianza media, reproducido: no). La parte «aprende que faltan datos» la confirmo. La parte «holdout incluido» la discuto como defecto: es lícita si el holdout no se reutiliza. Severidad P3 (el cerebro hoy solo mide).
  - A2: **discute**, propone P3 (confianza media, reproducido: no). De acuerdo con la mitad del hallazgo (indicador de falta); la otra mitad (reentreno con todo) no es un defecto por sí sola.

### A3-I-005 · P3 · Puntuaciones heurísticas sin calibrar se presentan como 'crítico': riesgo informativo saturado en 85 y alerta crítica por un titular de opinión con una sola fuente

- **Auditor:** A3 · **categoría:** ia · **componente:** inteligencia.puntuar / inteligencia.contexto_riesgo / inteligencia.alertas_de
- **Severidad:** autor P2 → consolidada **P3** · **confianza:** media · **verificación:** evidencia_parcial
- **Consenso:** confirmado por 2
- **Origen:** fase1
- **Decisión del coordinador:** Coordinador: P3: A1 corrige el mecanismo (el índice combina solo los 10 acontecimientos más fuertes; lo saturan ~10 moderados, no «más de mil»). Solo informa.
- **Descripción:** Las 7 puntuaciones son reglas de criterio sin calibrar (lo dice el propio INFORME.md), pero se presentan en escalas 0-100 con etiquetas 'alto/crítico'. contexto_riesgo combina los acontecimientos activos con una OR probabilística (1 − ∏(1 − w)); con más de mil acontecimientos activos el valor tiende al máximo aunque ninguno sea crítico. El impacto mezcla una previa heurística con la 'intensidad' que da el LLM, así que un texto (o una inyección) puede subirlo. Resultado: alertas críticas para ruido. \|\| A3-U-020: La primera cifra de Noticias e inteligencia es «81 riesgo informativo (crítico)» en rojo; al lado, «0 críticos». La fórmula (100 × (1 − Π(1 − peso)) sobre los acontecimientos activos) se acerca a 100 cuantos más acontecimientos haya, aunque ninguno sea grave: con 200 activos, satura. El propio texto dice que no está calibrada, pero se pinta como alarma.
- **Ubicación:** inteligencia.py (puntuar, CRITERIOS); inteligencia.py (contexto_riesgo: 1-∏(1-w)); inteligencia.py (alertas_de); panel_web/assets/js/vistas/inteligencia.js:290-306; inteligencia.py:1298
- **Evidencia:** GET /api/inteligencia (09/12/2026): riesgo_informativo 85, 'crítico', con 1 224 acontecimientos activos y la lista 'criticos' vacía; alerta crítica con impacto 85 para el titular 'Analysts split on bitcoin outlook…', con una sola fuente. \|\| Del hallazgo fusionado A3-U-020 («Riesgo informativo 81 (crítico)» en rojo con 0 acontecimientos críticos: el índice crece con el número de noticias, no con su gravedad): Panel en vivo 10/12/2026 06:32 UTC: KPI 81 (crítico), 0 críticos, 9 altos, 78 en verificación, «Ver los 200 acontecimientos activos». Captura resultados/capturas/3B_vivo_inteligencia_resumen.png.
- **Reproducción:** GET /api/inteligencia; leer inteligencia.contexto_riesgo y puntuar.
- **Esperado:** Escalas descritas como heurísticas, sin etiqueta 'crítico' mientras no estén calibradas; agregación que no sature con el número de acontecimientos; nada crítico con una sola fuente N2/N3.
- **Observado:** Saturación y alerta crítica sobre opinión.
- **Causa raíz:** Agregación noisy-OR de pesos que no son probabilidades, y umbrales fijados a criterio.
- **Impacto técnico:** Alarmas con poca información (riesgo de fatiga de alertas).
- **Impacto financiero:** Ninguno directo; posible influencia en decisiones manuales.
- **Impacto operativo:** Si se activa Telegram para inteligencia (hoy apagado por defecto), llegarían avisos críticos falsos.
- **Solución:** Usar el máximo o la media de los k acontecimientos más fuertes y de fuentes independientes; exigir ≥ 2 fuentes, o 1 N1, para 'crítico'; renombrar las escalas como 'puntuación heurística'. \|\| A3-U-020: Mostrar el índice en gris con «sin calibrar» hasta que Evaluación lo valide; o usar el máximo/los 3 mayores en vez del producto sobre todos; o normalizar por número de acontecimientos.
- **Alternativas:** Ocultar el riesgo agregado hasta calibrarlo con la evaluación.
- **Efectos secundarios:** Menos alertas.
- **Dependencias:** A3-I-004. Fusiona A3-U-020 (mismo problema visto en 3A y 3B).
- **Complejidad:** baja
- **Urgencia:** proxima_fase
- **Pruebas necesarias:** Prueba con 1 000 acontecimientos de impacto 30: el riesgo agregado no debe ser crítico.
- **Criterios de aceptación:** Ningún 'crítico' sin un acontecimiento crítico con fuentes independientes.
- **Fuentes:** GET https://bot.kreatyalabs.com/api/inteligencia (09/12/2026); inteligencia_mercado/INFORME.md; https://genai.owasp.org/llmrisk/llm092025-misinformation/ — OWASP LLM09:2025 Misinformation (descargada 10/12/2026). Mitigaciones: validación automática de las salidas clave, comunicación del riesgo, y diseño de interfaz que rotule claramente el contenido generado por IA e informe de sus límites de fiabilidad; riesgo de exceso de confianza. Aplica: comunicar el riesgo; no presentar heurísticas como alarma; https://grafana.com/docs/grafana/latest/visualizations/dashboards/build-dashboards/best-practices/; https://genai.owasp.org/llmrisk/llm092025-misinformation/ — OWASP LLM09:2025 Misinformation (descargada 10/12/2026). Mitigaciones: validación automática de las salidas clave, comunicación del riesgo, y diseño de interfaz que rotule claramente el contenido generado por IA e informe de sus límites de fiabilidad; riesgo de exceso de confianza
- **Revisión cruzada:**
  - A1: **discute**, propone P3 (confianza alta, reproducido: sí). Sin efecto en el trading: inteligencia es «sin efecto», y la prueba lo garantiza. P3 desde el lado cuantitativo. A3 puede mantener P2 por lo que comunica al usuario.
  - A2: **confirma**, propone P2 (confianza alta, reproducido: no). Observabilidad engañosa en la primera cifra de la vista (rojo con 0 críticos); P2. Duplica A3-U-020, ya fusionado por A3.

### A3-I-006 · P3 · Defensa contra inyección de prompts débil en la entrada: la marca 'sospechosa' no detecta 6 de 8 frases típicas y la lectura rápida no la envía a la IA

- **Auditor:** A3 · **categoría:** seguridad · **componente:** noticias.sospechosa / noticias_ia.peticion / noticias_ia.peticion_informe
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** El texto público de los RSS va al LLM. La única defensa de entrada es una expresión regular: no detecta variantes simples (en otros idiomas, con homoglifos, sin palabras clave). Además, el comentario de noticias.py dice que la IA recibe la marca, pero peticion() de la lectura rápida no la envía (solo peticion_informe lo hace), aunque las marcadas se excluyen de la lectura rápida. La defensa real es la de salida: listas cerradas para sesgo, importancia y postura, sin herramientas ni acceso a órdenes, y una salida que solo informa. Lo que una inyección sí puede hacer: cambiar textos, posturas y la 'intensidad' que alimenta la puntuación de impacto y las alertas (A3-I-005).
- **Ubicación:** noticias.py (_INYECCION, sospechosa); noticias_ia.py (peticion: no incluye 'sospechosa'); noticias_ia.py (INSTRUCCIONES)
- **Evidencia:** resultados/3A_defensas_noticias.json: 6 de 8 frases de inyección sin marca (incluida una con homoglifo cirílico).
- **Reproducción:** python auditoria_integral_2026-12/auditor3/scripts/3A_defensas_noticias.py
- **Esperado:** Considerar todo el texto externo como no fiable (OWASP LLM01) y que nada derivado del LLM pueda elevar alertas sin una comprobación determinista.
- **Observado:** Regex fácil de esquivar; la intensidad del LLM influye en el impacto.
- **Causa raíz:** Confianza en una lista de patrones para un problema que no se resuelve con patrones.
- **Impacto técnico:** Contenido manipulado visible en el panel y en las alertas.
- **Impacto financiero:** Ninguno directo (aislamiento comprobado).
- **Impacto operativo:** Posible desinformación al propietario.
- **Solución:** Mantener la regex solo como señal; delimitar el texto externo (etiquetas y escapado), no dejar que la intensidad del LLM sola suba a 'crítico', y añadir pruebas con un corpus de inyecciones.
- **Alternativas:** Desactivar la intensidad del LLM en el impacto.
- **Efectos secundarios:** Ninguno.
- **Dependencias:** A3-I-005.
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Corpus de 20 inyecciones; comprobar que ninguna altera alertas.
- **Criterios de aceptación:** Ninguna alerta crítica derivada solo de un texto con instrucciones.
- **Fuentes:** https://genai.owasp.org/llmrisk/llm01-prompt-injection/ — OWASP GenAI Security Project, LLM01:2025 Prompt Injection (descargada 10/12/2026). «it is unclear if there are fool-proof methods of prevention»; mitigaciones: 2) «use deterministic code to validate adherence to these formats», 4) mínimo privilegio, 6) «Separate and clearly denote untrusted content», 7) pruebas adversarias; escenario 9: ataques multilingües u ofuscados que evitan filtros; https://console.groq.com/docs/rate-limits.md — Groq, Rate Limits (descargada 10/12/2026): openai/gpt-oss-120b y gpt-oss-20b 30 RPM, 1K RPD, 8K TPM, 200K TPD, presentados como «base limits for the Developer plan»; límites por organización; el límite exacto solo en la página de límites de la cuenta; retry-after solo con 429; la tabla incluye meta-llama/llama-prompt-guard-2 (clasificador de inyección). Alternativa: clasificador llama-prompt-guard-2 en lugar de la regex
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza baja, reproducido: no). Fuera de mi área; sin efecto en decisiones.
  - A2: **confirma**, propone P3 (confianza alta, reproducido: sí). El fallo es real; el impacto máximo es texto engañoso en una vista de observación. P3 correcto.

### A3-I-007 · P3 · El filtro del prólogo XML (DOCTYPE/ENTITY) se esquiva con un comentario que contiene '<x'

- **Auditor:** A3 · **categoría:** seguridad · **componente:** noticias._prologo_peligroso / noticias.parsear
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** La comprobación busca DOCTYPE/ENTITY antes del primer elemento, pero un comentario previo que contiene '<x' hace que el prólogo se corte antes de tiempo: el DOCTYPE posterior pasa y una entidad interna de una letra se expande. Mitigación existente: expat 2.9.0 corta la expansión exponencial (billion laughs), ElementTree no resuelve entidades externas, _entidades_html neutraliza nombres de 2 o más letras y solo se descargan hosts de la lista blanca.
- **Ubicación:** noticias.py (_prologo_peligroso, _entidades_html, parsear)
- **Evidencia:** resultados/3A_defensas_noticias.json (caso doctype_tras_comentario: aceptado y entidad expandida; exponencial bloqueada por expat).
- **Reproducción:** python auditoria_integral_2026-12/auditor3/scripts/3A_defensas_noticias.py
- **Esperado:** Rechazar cualquier DOCTYPE en todo el documento, o usar defusedxml.
- **Observado:** Bypass reproducido.
- **Causa raíz:** Detección del prólogo con búsqueda de texto en vez de con el parser.
- **Impacto técnico:** Bajo (las mitigaciones de expat y de la lista blanca contienen el daño).
- **Impacto financiero:** Ninguno.
- **Impacto operativo:** Ninguno hoy.
- **Solución:** Usar defusedxml (forbid_dtd=True) o rechazar '<!DOCTYPE' en cualquier posición.
- **Alternativas:** Quitar los comentarios antes de comprobar.
- **Efectos secundarios:** Ninguno.
- **Dependencias:** Ninguna.
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Caso del script como prueba.
- **Criterios de aceptación:** El caso doctype_tras_comentario se rechaza.
- **Fuentes:** https://docs.python.org/3.12/library/xml.html (resumen del buscador); https://pypi.org/project/defusedxml/ (resumen del buscador)
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza baja, reproducido: no). Fuera de mi área.
  - A2: **confirma**, propone P3 (confianza alta, reproducido: sí). Real pero de impacto bajo: con la entidad interna el autor del feed solo consigue meter un texto que podría haber escrito directamente. No hay XXE ni denegación de servicio con el expat del Python del bot. P3.

### A3-I-008 · P3 · id_noticia ignora la query: dos noticias distintas con la misma ruta se toman por duplicadas

- **Auditor:** A3 · **categoría:** datos · **componente:** noticias.id_noticia
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** media · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** El id es sha256(host sin www + path sin query). Las URL que solo se distinguen por la query (?p=123, ?id=…) colisionan y la segunda se descarta como repetida. Esto se ha reproducido con URL sintéticas; no se ha comprobado con qué frecuencia pasa en las fuentes reales.
- **Ubicación:** noticias.py (id_noticia)
- **Evidencia:** resultados/3A_defensas_noticias.json: '/?p=1' y '/?p=2' dan el mismo id.
- **Reproducción:** python auditoria_integral_2026-12/auditor3/scripts/3A_defensas_noticias.py
- **Esperado:** Conservar los parámetros que identifican (por ejemplo, p o id) y quitar solo los de seguimiento (utm_*).
- **Observado:** Colisión.
- **Causa raíz:** Normalización demasiado agresiva para deduplicar entre feeds.
- **Impacto técnico:** Pérdida silenciosa de titulares.
- **Impacto financiero:** Ninguno.
- **Impacto operativo:** Cobertura incompleta.
- **Solución:** Quitar solo los parámetros utm_*, fbclid y similares.
- **Alternativas:** Usar el guid del feed si existe.
- **Efectos secundarios:** Puede aumentar duplicados entre fuentes.
- **Dependencias:** Ninguna.
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Prueba con ?p=1/?p=2 y con utm_source.
- **Criterios de aceptación:** Ids distintos para ?p=1/?p=2 e iguales con y sin utm_source.
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza baja, reproducido: no). Fuera de mi área.
  - A2: **confirma**, propone P3 (confianza alta, reproducido: no). Correcto.

### A3-I-009 · P3 · Falsos positivos en la detección de monedas de los titulares (stellar, avalanche, Pepe, 'sui generis', NEAR)

- **Auditor:** A3 · **categoría:** datos · **componente:** noticias.monedas_en / inteligencia (agrupación y contexto)
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** Palabras corrientes se asignan a monedas: 'stellar' → XLM, 'avalanche' → AVAX, 'Pepe' → PEPE, 'sui generis' → SUI y 'NEAR' en mayúsculas → NEAR. Esto afecta a los filtros 'tus monedas' y 'piloto', a 'Lo que hizo el precio' y a la agrupación de acontecimientos y el contexto de mercado que se envía a la IA.
- **Ubicación:** noticias.py (monedas_en, NOMBRES)
- **Evidencia:** resultados/3A_defensas_noticias.json (casos monedas_en).
- **Reproducción:** python auditoria_integral_2026-12/auditor3/scripts/3A_defensas_noticias.py
- **Esperado:** Palabras ambiguas solo con contexto cripto (por ejemplo, 'Stellar (XLM)' o el ticker con $).
- **Observado:** Asignación directa.
- **Causa raíz:** Diccionario de nombres sin desambiguación.
- **Impacto técnico:** Etiquetas y agrupaciones erróneas.
- **Impacto financiero:** Ninguno.
- **Impacto operativo:** Ruido en filtros y alertas.
- **Solución:** Lista de nombres ambiguos que exigen ticker o contexto cripto cerca.
- **Alternativas:** Dejar que solo la IA asigne monedas, validado con la lista del universo.
- **Efectos secundarios:** Algún falso negativo.
- **Dependencias:** Ninguna.
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Los 5 casos del script como prueba.
- **Criterios de aceptación:** Ninguno de los 5 casos asigna moneda.
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza media, reproducido: no). Efecto cuantitativo: los falsos positivos de moneda asignan precios equivocados en noticias.reaccion y en la evaluación de inteligencia, lo que añade ruido a métricas que ya no son concluyentes (A3-I-004).
  - A2: **confirma**, propone P3 (confianza alta, reproducido: no). Calidad de datos de una vista de observación.

### A3-I-010 · P3 · Tres fuentes de noticias no funcionan en vivo (dos de ellas nunca han funcionado) y el 73 % de lo recibido viene de una sola fuente de nivel 3

- **Auditor:** A3 · **categoría:** datos · **componente:** noticias.FUENTES / noticias.descargar
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** evidencia_parcial
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** En la pestaña Fuentes en vivo: cointelegraph_es responde HTTP 410 y nunca ha funcionado; bitcoinmagazine y google_seguridad dan 'redirección fuera de la lista blanca' (google_seguridad, nunca). De las 150 noticias recientes, 109 son de diariobitcoin (N3, temprana). La cobertura está sesgada hacia una sola fuente no primaria.
- **Ubicación:** noticias.py (FUENTES)
- **Evidencia:** GET /api/noticias e /api/inteligencia (09/12/2026), estado de las fuentes y recuento por fuente.
- **Reproducción:** GET /api/noticias (pestaña Fuentes).
- **Esperado:** Las fuentes de la lista funcionan o se retiran; hay un aviso cuando una fuente falla de forma persistente.
- **Observado:** Fallos permanentes y concentración en una fuente N3.
- **Causa raíz:** Las URL se comprobaron con búsquedas web, sin descargarlas (lo dice CLAUDE.md), y no hay una alarma de fuente muerta.
- **Impacto técnico:** Menos diversidad; dependencia de una fuente N3.
- **Impacto financiero:** Ninguno.
- **Impacto operativo:** La inteligencia ve el mundo a través de diariobitcoin.
- **Solución:** Corregir o retirar las 3 fuentes; avisar en el Taller cuando una fuente lleve más de 24 h fallando; limitar el peso de una sola fuente.
- **Alternativas:** Añadir redirecciones conocidas a la lista blanca, tras comprobarlas.
- **Efectos secundarios:** Ninguno.
- **Dependencias:** Ninguna.
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Comprobación de las fuentes en el PC.
- **Criterios de aceptación:** 0 fuentes con fallo permanente; ninguna fuente aporta más del 40 %.
- **Fuentes:** GET https://bot.kreatyalabs.com/api/noticias (09/12/2026)
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza baja, reproducido: no). Fuera de mi área.
  - A2: **confirma**, propone P3 (confianza media, reproducido: no). Correcto.

### A3-I-012 · P3 · contexto_externo.no_coincide nunca se limpia: una discrepancia de precio puntual queda marcada hasta reiniciar

- **Auditor:** A3 · **categoría:** observabilidad · **componente:** contexto_externo.ContextoExterno
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** analisis_estatico
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** Cuando el precio de Binance o Bybit se desvía de Hyperliquid se anota en no_coincide, pero no se borra cuando vuelve a cuadrar. Solo informa (estado 'no_coinciden'), sin efecto en decisiones.
- **Ubicación:** contexto_externo.py:149; contexto_externo.py:205; contexto_externo.py:327
- **Evidencia:** No hay ningún 'del' ni ninguna reasignación de no_coincide fuera de __init__ (grep).
- **Reproducción:** grep -n no_coincide *.py
- **Esperado:** Quitar la marca al leer de nuevo un precio coherente.
- **Observado:** Marca permanente.
- **Causa raíz:** Olvido.
- **Impacto técnico:** Estado engañoso.
- **Impacto financiero:** Ninguno.
- **Impacto operativo:** Falso aviso en el panel.
- **Solución:** self.no_coincide.pop((lec.nombre, m), None) cuando el precio cuadra.
- **Alternativas:** Guardar la hora y caducar.
- **Efectos secundarios:** Ninguno.
- **Dependencias:** Ninguna.
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Prueba unitaria: desviación seguida de lectura normal.
- **Criterios de aceptación:** La marca desaparece.
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza media, reproducido: no). Solo informa (CP-M23); sin efecto en decisiones.
  - A2: **confirma**, propone P3 (confianza alta, reproducido: no). Hay que comprobar qué consume no_coincide: si algún rasgo del cerebro lo usa, solo afecta a medición (el cerebro solo mide).

### A3-I-013 · P3 · La prueba 'solo noticias_ia habla con Groq' no mira los subpaquetes ni el proceso de la agresiva

- **Auditor:** A3 · **categoría:** pruebas · **componente:** tests/test_sin_analista_ia.py
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** analisis_estatico
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** test_solo_noticias_ia_habla_con_groq solo recorre los .py de la raíz, y RUNTIME no incluye agresiva/motor.py, agresiva/tmi/* ni carry/*, que también corren en producción. Hoy no hay ninguna llamada a Groq fuera de noticias_ia.py (comprobado con grep en todo el repositorio: solo analista_ia.py, archivado, y un docstring de agresiva/tmi/analista.py), pero la prueba no lo garantizaría en el futuro.
- **Ubicación:** tests/test_sin_analista_ia.py:12-36
- **Evidencia:** Lectura de la prueba; grep -rniE 'groq\|api.groq.com\|GROQ_API_KEY' --include=*.py.
- **Reproducción:** Añadir una llamada a api.groq.com en agresiva/x.py: la prueba sigue pasando.
- **Esperado:** Recorrer todos los .py del repositorio (os.walk), salvo tests y auditorías.
- **Observado:** Solo la raíz.
- **Causa raíz:** La prueba se escribió antes de los subpaquetes.
- **Impacto técnico:** Barrera incompleta.
- **Impacto financiero:** Ninguno.
- **Impacto operativo:** Ninguno hoy.
- **Solución:** os.walk con exclusiones explícitas.
- **Alternativas:** Lista de paquetes de runtime.
- **Efectos secundarios:** Ninguno.
- **Dependencias:** Ninguna.
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** La propia prueba ampliada.
- **Criterios de aceptación:** Una llamada plantada en un subpaquete hace fallar la prueba.
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza baja, reproducido: no). Fuera de mi área. En 1B leí agresiva/ y agresiva/tmi/ y no vi llamadas a Groq, pero no lo comprobé de forma exhaustiva.
  - A2: **confirma**, propone P3 (confianza alta, reproducido: no). Hueco de la prueba, sin incumplimiento real hoy.

### A3-I-014 · P3 · El funding entra dos veces en los rasgos del cerebro (funding8h y dif_funding8h comparten la misma media de HL)

- **Auditor:** A3 · **categoría:** ia · **componente:** mercado_unificado.rasgos
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** media · **verificación:** analisis_estatico
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** funding8h = −sg·fh y dif_funding8h = −sg·(fh − fe) comparten fh, y la misma media alimenta el filtro funding_max_en_contra_pct. Hay colinealidad en el ridge y la evidencia del funding se cuenta en el filtro y en el modelo. Sin efecto hoy (el cerebro no decide).
- **Ubicación:** mercado_unificado.py (funding8h, dif_funding8h)
- **Evidencia:** Lectura de mercado_unificado.py; pesos fund +0,0862 y dif −0,0103 en cerebro_modelo.json.
- **Reproducción:** Leer mercado_unificado.py.
- **Esperado:** Rasgos ortogonales (por ejemplo, fe y fh por separado) o documentar la colinealidad.
- **Observado:** Colinealidad.
- **Causa raíz:** Diseño de rasgos.
- **Impacto técnico:** Coeficientes inestables.
- **Impacto financiero:** Ninguno.
- **Impacto operativo:** Ninguno.
- **Solución:** Sustituir dif_funding8h por fe (funding externo) o eliminarlo.
- **Alternativas:** Documentarlo.
- **Efectos secundarios:** Cambia VERSION_RASGOS y la huella.
- **Dependencias:** A3-I-002.
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Ninguna nueva.
- **Criterios de aceptación:** Correlación entre rasgos < 0,7 en los datos del laboratorio.
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza media, reproducido: no). Con ridge, la colinealidad reparte el coeficiente entre los dos rasgos; no sesga la predicción, pero hace ilegibles los coeficientes. Es menor mientras el cerebro solo mide.
  - A2: **confirma**, propone P3 (confianza alta, reproducido: no). Sin efecto en decisiones (el cerebro solo mide).

### A3-I-015 · P3 · calendario_macro está 'archivado' pero lo usa inteligencia en el proceso del panel, y sus datos se agotan (último FOMC el 09/12/2026) sin aviso

- **Auditor:** A3 · **categoría:** datos · **componente:** calendario_macro / inteligencia.catalizadores / supervisor.ARCHIVADOS
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** P01-T07 retiró macro del runtime y del panel, y supervisor.ARCHIVADOS incluye calendario_macro.py, pero inteligencia.py (que corre en el proceso del panel) lo importa y sirve el calendario en /api/inteligencia; la prueba solo busca el texto en panel.py. El docstring dice 'Hoy SOLO lo usa la investigación'. Además, calendario_macro.json termina: FOMC el 09/12/2026 y CPI el 13/01/2027. Desde hoy no hay próximas reuniones de la Fed y, desde el 14/01/2027, ninguna cita; catalizadores() devuelve [] sin decir que faltan datos.
- **Ubicación:** calendario_macro.py:7-9; calendario_macro.json; inteligencia.py:857-873; inteligencia.py:1411; supervisor.py:39; tests/test_sin_macro_coinglass_liquidaciones.py:18-25
- **Evidencia:** Script en línea: fomc 71 fechas, la última 2026-12-09; cpi 95, la última 2027-01-13. grep de importaciones.
- **Reproducción:** python -c "import json;d=json.load(open('calendario_macro.json'));print(max(e['fecha'] for e in d['fomc']))"
- **Esperado:** Coherencia entre política y uso; aviso cuando el calendario no cubre los próximos 30 días.
- **Observado:** Uso no declarado y caducidad silenciosa.
- **Causa raíz:** Datos copiados a mano sin fecha de caducidad; inteligencia se añadió después de P01-T07.
- **Impacto técnico:** Calendario vacío presentado como 'sin citas'.
- **Impacto financiero:** Ninguno.
- **Impacto operativo:** Información macro incompleta.
- **Solución:** Añadir las fechas de 2027 desde federalreserve.gov y bls.gov, hacer que catalizadores devuelva 'calendario sin datos' cuando no cubra el horizonte y actualizar la política y la prueba.
- **Alternativas:** Retirar el calendario de inteligencia.
- **Efectos secundarios:** Ninguno.
- **Dependencias:** Ninguna.
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Prueba de cobertura del calendario a 60 días.
- **Criterios de aceptación:** El panel avisa cuando el calendario no cubre el horizonte.
- **Fuentes:** calendario_macro.json
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza media, reproducido: no). Sin efecto en decisiones. El estudio macro del 22/11 (investigacion.py --estudio-macro) tampoco podría repetirse con citas de 2027 hasta que se añadan.
  - A2: **confirma**, propone P3 (confianza alta, reproducido: sí). Correcto.

### A3-I-016 · P3 · La salida del LLM de noticias se valida solo en la forma: las cifras, los tickers y los 'hechos' de los informes no se cotejan

- **Auditor:** A3 · **categoría:** ia · **componente:** noticias_ia.validar / noticias_ia.validar_informe
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** media · **verificación:** analisis_estatico
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** Las listas cerradas cubren sesgo, importancia, postura y confianza, pero 'monedas' y 'postura_moneda' aceptan cualquier ticker [A-Z0-9]{2,10}, los apartados del informe son texto libre (con cifras) y los 'hechos' solo comprueban que la referencia F1..Fn exista, no que la fuente diga eso. El analista archivado tenía verificar_dato; noticias_ia no tiene nada equivalente. No se ha medido la tasa de cifras inventadas (necesitaría contrastar cada informe con sus fuentes).
- **Ubicación:** noticias_ia.py (validar, validar_informe)
- **Evidencia:** Lectura de validar y validar_informe.
- **Reproducción:** Leer noticias_ia.py.
- **Esperado:** Tickers dentro del universo conocido; las cifras citadas aparecen en el texto de la fuente o en el contexto de mercado enviado.
- **Observado:** Solo validación de forma.
- **Causa raíz:** Diseño orientado a la forma JSON.
- **Impacto técnico:** Posibles alucinaciones mostradas como análisis.
- **Impacto financiero:** Ninguno directo.
- **Impacto operativo:** Desinformación posible en decisiones manuales.
- **Solución:** Restringir los tickers al universo de Hyperliquid; comprobar que cada número de 'claves' y 'hechos' aparece en la fuente citada o en el contexto, y marcar 'sin verificar' si no.
- **Alternativas:** Mostrar solo el titular traducido y la postura.
- **Efectos secundarios:** Más texto marcado.
- **Dependencias:** Ninguna.
- **Complejidad:** media
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Respuesta simulada con un ticker inventado y una cifra ausente.
- **Criterios de aceptación:** Ticker inventado rechazado y cifra ausente marcada.
- **Fuentes:** https://genai.owasp.org/llmrisk/llm092025-misinformation/ — OWASP LLM09:2025 Misinformation (descargada 10/12/2026). Mitigaciones: validación automática de las salidas clave, comunicación del riesgo, y diseño de interfaz que rotule claramente el contenido generado por IA e informe de sus límites de fiabilidad; riesgo de exceso de confianza; https://arxiv.org/pdf/2508.10925 — OpenAI, gpt-oss-120b & gpt-oss-20b Model Card, arXiv 2508.10925 (08/08/2025), tabla 9: tasa de alucinación SimpleQA 0,782 (120b) y 0,914 (20b); PersonQA 0,491 y 0,532; peor que o4-mini; navegar reduce la alucinación; https://console.groq.com/docs/structured-outputs.md — Groq, Structured Outputs (descargada 10/12/2026): json_schema con strict:true usa decodificación restringida («100% schema adherence») y está disponible para gpt-oss-20b y 120b; JSON Object Mode da JSON válido «though it may not match your schema»; recomiendan strict en producción. Alternativa: json_schema strict con enums (tickers del universo)
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza baja, reproducido: no). Fuera de mi área.
  - A2: **confirma**, propone P3 (confianza alta, reproducido: no). Es la defensa que de verdad falta frente a inyección y alucinación (más útil que ampliar 'sospechosa').

### A3-I-017 · P3 · Los topes diarios de la IA se agotan a media mañana (UTC): a partir de entonces no hay análisis profundos

- **Auditor:** A3 · **categoría:** ia · **componente:** noticias_ia (topes por modelo y max_informes_dia)
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** media · **verificación:** evidencia_parcial
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** Lo observado el 09/12/2026 a las 10:50 UTC: 40 de 40 informes del día gastados y el modelo 120b con 177 714 de 180 000 unidades. Lo que pase el resto del día UTC no recibe informe profundo y la lectura rápida pasa al modelo de reserva (20b). La cobertura de la IA queda sesgada hacia las primeras horas UTC y la calidad varía según el modelo, sin que la evaluación lo separe.
- **Ubicación:** noticias_ia.py; configuracion.py:197-201
- **Evidencia:** GET /api/inteligencia y /api/noticias (ia_estado), 09/12/2026 10:50 UTC.
- **Reproducción:** GET /api/noticias → ia_estado.
- **Esperado:** Presupuesto repartido a lo largo del día y evaluación separada por modelo.
- **Observado:** Agotamiento por la mañana.
- **Causa raíz:** Cola sin reparto horario; el umbral de informe es muy permisivo con 1 224 acontecimientos activos.
- **Impacto técnico:** Cobertura desigual.
- **Impacto financiero:** Ninguno (plan gratuito).
- **Impacto operativo:** Los acontecimientos de la tarde pasan sin análisis.
- **Solución:** Cupo por franja horaria; subir umbral_informe; evaluar por modelo.
- **Alternativas:** Plan de pago.
- **Efectos secundarios:** Menos informes por la mañana.
- **Dependencias:** A3-I-005.
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Simulación de un día con la cola real.
- **Criterios de aceptación:** Informes disponibles en las 24 h.
- **Fuentes:** GET https://bot.kreatyalabs.com/api/noticias (09/12/2026); https://console.groq.com/docs/rate-limits.md — Groq, Rate Limits (descargada 10/12/2026): openai/gpt-oss-120b y gpt-oss-20b 30 RPM, 1K RPD, 8K TPM, 200K TPD, presentados como «base limits for the Developer plan»; límites por organización; el límite exacto solo en la página de límites de la cuenta; retry-after solo con 429; la tabla incluye meta-llama/llama-prompt-guard-2 (clasificador de inyección)
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza media, reproducido: no). Efecto cuantitativo: la muestra del marcador mezcla dos modelos (120b y 20b) y una franja horaria fija. Cualquier acierto medido queda confundido con la hora UTC (sesión asiática o europea) y con el modelo. Se suma a A3-I-004.
  - A2: **confirma**, propone P3 (confianza media, reproducido: no). Operativo, sin efecto en el bot.

### A3-I-018 · P3 · Backtests y estudios usan Binance como sustituto de Hyperliquid sin comprobación sistemática; medida en 52 días: equivalente en señales para el piloto, con XMR como excepción y mechas de Binance algo más extremas (sesgo pesimista en stops)

- **Auditor:** A3 · **categoría:** datos · **componente:** datos de backtest (Binance 15 min) frente a HL · laboratorio/historia_externa · backtests de A1
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** media · **verificación:** reproducido
- **Consenso:** confirmado por 1 con evidencia suficiente
- **Origen:** revision_cruzada
- **Descripción:** El laboratorio (historia larga), los estudios aparte y los backtests independientes de A1 usan velas y funding de Binance porque HL solo sirve 5 000 velas por petición (A2-E-010). Nadie mide la equivalencia. Mi comparación de los 10 mercados del piloto, con velas de 15 min de los dos mercados del 15/10 al 05/12/2026 (4 944 velas comunes por moneda), da: correlación de rentabilidad de 4 h de 0,9974 (XMR) a 0,9999; diferencia de cierre p95 de 3,4 pb (ETH) a 24 pb (XMR); m_ruptura (parámetros del 29/11) da 72 señales con HL y 77 con Binance, y las 72 de HL coinciden (Jaccard 0,935). Las 5 de más son de Binance: 4 de XMR y 1 de ZEC. Stops a X % de la apertura: con un stop del 1 % en velas de 15 min saltan 5 625 en los dos, 513 solo en Binance y 217 solo en HL. Con el 2 %: 1 131 / 107 / 38.
- **Ubicación:** auditoria_integral_2026-12/auditor3/scripts/A3_rc_hl_vs_binance.py; auditoria_integral_2026-12/auditor1/scripts/1A_backtest.py:1-10; auditoria_integral_2026-12/auditor1/scripts/1A_prep_datos.py
- **Evidencia:** auditoria_integral_2026-12/auditor3/resultados/A3_rc_hl_vs_binance.json.
- **Reproducción:** python auditor3/scripts/A3_rc_hl_vs_binance.py <copia_repo> <velas_hl_15m> <velas_bn_15m> <salida.json> (sin red; datos ya descargados en la carpeta privada).
- **Esperado:** Una comprobación periódica de equivalencia por moneda antes de usar Binance como sustituto, con exclusión o aviso para las que divergen.
- **Observado:** Para el piloto en 2026 la sustitución es buena y algo pesimista en stops; XMR es la excepción (12 frente a 8 señales y p95 de 24 pb). No hay datos para comprobar 2023-2025, cuando HL tenía menos liquidez.
- **Causa raíz:** Tope de 5 000 velas de HL y ausencia de un control de calidad entre fuentes.
- **Impacto técnico:** Bajo para la cuenta principal (stops del 2-12 %); mayor para estrategias de stop corto (agresiva, TMI) y monedas con base persistente (TRUMP/WLFI: mediana −5/−6 pb).
- **Impacto financiero:** Ninguno directo.
- **Impacto operativo:** Refuerza las conclusiones de A1-Q-006 y A1-G-105 en el periodo comparable.
- **Solución:** Script semanal que compare las velas de HL archivadas por el bot (datos_archivo/velas/1h, ya sin huecos: 4 huecos en 80 monedas) con las de Binance del mismo periodo y marque las monedas con p95 > 15 pb o correlación < 0,999.
- **Alternativas:** Construir la historia larga de HL con candleSnapshot paginado.
- **Efectos secundarios:** Ninguno.
- **Dependencias:** A2-E-010
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** —
- **Criterios de aceptación:** Informe de equivalencia por moneda guardado con cada laboratorio.
- **Fuentes:** Velas públicas de HL (POST /info candleSnapshot, 15 min, ya descargadas) y de Binance USDT-M (15 min, ya descargadas)

### A3-U-004 · P3 · «Retrasado» nunca aparece y la franja «En vivo»/«LIVE» solo mira el latido del bot principal

- **Auditor:** A3 · **categoría:** observabilidad · **componente:** app.js (pintarFranja) · marco.js (cinta) · panel.py (bot_vivo)
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** analisis_estatico
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** bot_vivo es edad < 120 s y frescura() llama «retrasado» a 120–600 s, así que la rama «Retrasado» es inalcanzable: se pasa de «En vivo» a «Sin señales» sin término medio. Además la cinta dice «LIVE» siempre (también con datos de hace 10,7 días en la copia local) y la franja no refleja la agresiva, el TMI, el carry, las noticias ni el laboratorio (de 11 días el 10/12).
- **Ubicación:** panel_web/assets/js/app.js:52-80; panel.py:60; panel.py:1204-1205; panel_web/assets/js/formato.js:71-77
- **Evidencia:** Código citado; captura local movil_inicio.png («LIVE» con «Sin señales» y datos de hace 10,7 d).
- **Reproducción:** Arrancar el panel con datos viejos (auditoria_integral_2026-12/auditor3/scripts/3B_lanzar_panel_local.py) y abrir Inicio.
- **Esperado:** Tres estados (en vivo / retrasado / sin señales) y una cinta que diga «en directo» solo si el feed es fresco.
- **Observado:** Dos estados y «LIVE» fijo.
- **Causa raíz:** Mismo umbral (120 s) en el servidor y en el cliente.
- **Impacto técnico:** —
- **Impacto financiero:** Ninguno directo (simulado); puede inducir decisiones equivocadas de Roberto.
- **Impacto operativo:** Pérdida de una señal intermedia de alerta.
- **Solución:** bot_vivo con umbral 600 s (o que el cliente use frescura() sin bot_vivo); cinta con la frescura del último evento; un punto por subsistema (agresiva, carry, noticias, laboratorio) en la franja o en el Taller.
- **Alternativas:** —
- **Efectos secundarios:** Ninguno en la operativa: solo cambia lo que se muestra.
- **Dependencias:** —
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Prueba de la franja con edades 60, 300 y 900 s.
- **Criterios de aceptación:** Con datos de 300 s se ve «Retrasado».
- **Fuentes:** https://grafana.com/docs/grafana/latest/visualizations/dashboards/build-dashboards/best-practices/
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza baja, reproducido: no). Fuera de mi área.
  - A2: **confirma**, propone P3 (confianza alta, reproducido: sí). Coincide con mi observación de observabilidad: la franja solo mide el latido del bot principal, no agresiva/carry/panel.

### A3-U-006 · P3 · taller._json abre los JSON con json.load(fh) (riesgo del «WinError 5» del 05/12)

- **Auditor:** A3 · **categoría:** persistencia · **componente:** taller.py
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** media · **verificación:** analisis_estatico
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** El 05/12 se arregló el «[WinError 5] Acceso denegado» haciendo que el panel lea con compat.leer_json (bytes y cierra antes de interpretar). taller._json sigue con json.load(fh), que mantiene abierto aprendizaje.json y panel_datos.json mientras interpreta, cada 30 s por pestaña abierta.
- **Ubicación:** taller.py:37-40
- **Evidencia:** Lectura de taller.py; CLAUDE.md (05/12) describe la causa.
- **Reproducción:** grep -n 'json.load' taller.py
- **Esperado:** compat.leer_json en todas las lecturas del proceso del panel.
- **Observado:** json.load(fh).
- **Causa raíz:** El arreglo del 05/12 cubrió panel.leer_json, revisiones.py e investigacion.py, no taller.py.
- **Impacto técnico:** Más probabilidad de que os.replace falle en Windows y se pierda un ciclo de guardado.
- **Impacto financiero:** Ninguno directo (simulado); puede inducir decisiones equivocadas de Roberto.
- **Impacto operativo:** Aviso «error en el ciclo» esporádico.
- **Solución:** Usar compat.leer_json en taller._json.
- **Alternativas:** —
- **Efectos secundarios:** Ninguno en la operativa: solo cambia lo que se muestra.
- **Dependencias:** —
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** La de tests/test_compat_reemplazar.py aplicada al taller.
- **Criterios de aceptación:** Ningún json.load(fh) sobre archivos que el bot reescribe.
- **Fuentes:** CLAUDE.md («[WinError 5] Acceso denegado…», 05/12/2026)
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza baja, reproducido: no). Coherente con el incidente del 05/12 (CLAUDE.md).
  - A2: **confirma**, propone P3 (confianza alta, reproducido: no). Impacto bajo: compat.reemplazar ya reintenta ~10 s con espera creciente, así que una lectura del Taller casi nunca hará perder un guardado; el Taller lee cada 30 s.

### A3-U-007 · P3 · Historial: posiciones abiertas con la etiqueta «completada» y entradas que nunca se ejecutaron contadas como «cerrada · 0,00 $»

- **Auditor:** A3 · **categoría:** producto · **componente:** operaciones.js (ESTADOS, filaHistorial) · panel.py (filtrar_operaciones)
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** En Operaciones → Historial las posiciones abiertas aparecen con el chip gris «completada» (la orden de entrada se completó, pero la operación sigue abierta) y sin resultado, mezcladas con las cerradas. Las entradas que nunca se llenaron («entrada sin ejecutar») salen como «cerrada» con «0,00 $», sin tamaño ni precio, y cuentan en el KPI «Cerradas» y en el % de ganadoras.
- **Ubicación:** panel_web/assets/js/vistas/operaciones.js:18-33; panel_web/assets/js/vistas/operaciones.js:283-291
- **Evidencia:** Captura escritorio_operaciones__1_Historial.png (copia local, 29/11): XMR, PAXG, kBONK, BNB «completada»; SKY 19/11 y CASHCAT 12/11 «cerrada 0,00 $». En vivo (10/12) las dos sin ejecutar siguen en las 52 cerradas.
- **Reproducción:** Operaciones → Historial sin filtros.
- **Esperado:** «abierta» para las abiertas; «no ejecutada» fuera de los KPIs de cerradas.
- **Observado:** «completada» y «cerrada 0,00 $».
- **Causa raíz:** El estado de la operación del ledger se pinta tal cual; el ledger cierra con pnl 0 las entradas sin fill.
- **Impacto técnico:** KPIs de cerradas inflados (n) y % de ganadoras sesgado a la baja.
- **Impacto financiero:** Ninguno directo (simulado); puede inducir decisiones equivocadas de Roberto.
- **Impacto operativo:** Confusión sobre qué sigue abierto.
- **Solución:** Mapear completada/parcial → «abierta»; estado derivado «no ejecutada» cuando no hay fills de entrada, excluido de los KPIs y con su propio filtro.
- **Alternativas:** —
- **Efectos secundarios:** Ninguno en la operativa: solo cambia lo que se muestra.
- **Dependencias:** —
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Prueba de filtrar_operaciones con una operación sin fills de entrada.
- **Criterios de aceptación:** Ninguna fila sin fills cuenta como cerrada; ninguna abierta dice «completada».
- **Fuentes:** https://playwright.dev/docs/api/class-route
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza alta, reproducido: sí). Efecto cuantitativo: contar 2 entradas sin ejecutar como cerradas con 0 $ baja el % de ganadoras del Historial (no cambia el PnL). Mis cifras de R del 01 ya las excluían.
  - A2: **confirma**, propone P3 (confianza media, reproducido: no). Relacionado con A3-U-001 (no hay una definición única de operación cerrada).

### A3-U-008 · P3 · El «precio de entrada» de la lista mezcla la ampliación: XMR enseña 437,73, un precio que no cotizó en la hora de entrada

- **Auditor:** A3 · **categoría:** producto · **componente:** operaciones.js (filaHistorial) · panel.py (fila_operacion)
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3 · **grupo:** G06 Precio de entrada mezclado con la ampliación (secundario)
- **Origen:** fase1
- **Descripción:** La fila del historial dice «0,1210 XMR a 437,73» con la fecha de apertura 26/11 17:02 (hora local). La vela de 1 h de Hyperliquid de esa hora fue 442,90–454,70. El 437,73 es la media ponderada de la entrada (0,081 a 453,35, 26/11 16:02 UTC) y la ampliación (0,04 a 406,10, 27/11 14:38 UTC). La ficha lo separa; la lista no.
- **Ubicación:** panel_web/assets/js/vistas/operaciones.js:225-245
- **Evidencia:** auditoria_integral_2026-12/auditor3/resultados/3B_comparacion_vivo.json (cerradas_precios_dentro_de_vela_hl: XMR entrada fuera de la vela); fills en registro/ledger.jsonl de la copia (op-20261126160220-6f8b7a). Las otras 11 entradas/salidas comprobadas caen dentro de su vela de Hyperliquid.
- **Reproducción:** python -I auditoria_integral_2026-12/auditor3/scripts/3B_vivo_comparar.py …
- **Esperado:** «entrada 453,35 + ampliación 406,10 (media 437,73)».
- **Observado:** Solo la media, junto a la hora de la primera entrada.
- **Causa raíz:** precio_medio_entrada incluye los fills de ampliación (CLAUDE.md 19/11: «fills ampliacion cuentan como entrada»).
- **Impacto técnico:** —
- **Impacto financiero:** Ninguno directo (simulado); puede inducir decisiones equivocadas de Roberto.
- **Impacto operativo:** Al comparar con el gráfico parece un llenado imposible.
- **Solución:** En la lista, precio de la entrada original y chip «ampliada» con la media en el título; o rotular «precio medio (con ampliación)».
- **Alternativas:** —
- **Efectos secundarios:** Ninguno en la operativa: solo cambia lo que se muestra.
- **Dependencias:** —
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Prueba de fila_operacion con fills de ampliación.
- **Criterios de aceptación:** La fila de una operación ampliada no muestra como entrada un precio sin rotular.
- **Fuentes:** https://playwright.dev/docs/api/class-route
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza alta, reproducido: no). Duplica A1-Q-007 (P3).
  - A2: **confirma**, propone P3 (confianza alta, reproducido: no). Duplicado en lo esencial de A1-Q-007.

### A3-U-010 · P3 · Textos e instrucciones obsoletos en el panel (carry como proceso aparte, «tras el laboratorio del 22/11», «Dos hipótesis», regla «Giro», «las 25 monedas»…)

- **Auditor:** A3 · **categoría:** documentacion · **componente:** carry.js · estrategias.js · agresiva.js · mas.js · objetivo.js · explicaciones.js
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** analisis_estatico
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** Ejemplos: (1) carry.js manda arrancar el carry con «INICIAR.bat o python -m carry.motor», pero desde el 29/11 el carry corre en un hilo del bot y lanzar el proceso aparte compite por carry.lock; (2) «La curva aparece tras el laboratorio del 22/11» y «Aparece tras el laboratorio del domingo 22/11» (ya pasó); (3) Hipótesis prerregistradas: «Dos estrategias fijadas (17/11)» cuando hay tres (CP-A05, 29/11); (4) la agresiva menciona la regla «Giro», retirada en v4; (5) «las 25 de más volumen (mínimo 20 M$)» cuando hoy solo 9 monedas pasan el mínimo; (6) Más → «Noticias cripto» lleva a «Inteligencia de mercado» y el menú dice «Noticias e inteligencia»; (7) «Objetivo y analista» cuando el analista está retirado (P01-T06); (8) menú «Salud» → título «Taller»; (9) explicaciones de ballenas/liquidaciones como si fueran hipótesis activas (liquidaciones está apagada).
- **Ubicación:** panel_web/assets/js/vistas/carry.js:79-88; panel_web/assets/js/vistas/estrategias.js:31; panel_web/assets/js/vistas/estrategias.js:210-219; panel_web/assets/js/vistas/estrategias.js:339-343; panel_web/assets/js/vistas/agresiva.js; panel_web/assets/js/vistas/explicaciones.js:47-58
- **Evidencia:** Líneas citadas; /api/agresiva en vivo: universo de 9 monedas con universo_n=25 y volumen_min_usd=20e6; metaAndAssetCtxs de Hyperliquid (10/12 06:2x UTC): solo 9 monedas ≥ 20 M$ de volumen diario.
- **Reproducción:** grep de los textos citados.
- **Esperado:** Textos que describen el estado vigente (ESTADO_ACTUAL.md).
- **Observado:** Textos de fechas pasadas.
- **Causa raíz:** Los textos se escriben a mano en cada vista y no hay una revisión de textos al cambiar de estado (no hay prueba que compare textos con ESTADO_ACTUAL).
- **Impacto técnico:** —
- **Impacto financiero:** Ninguno directo (simulado); puede inducir decisiones equivocadas de Roberto.
- **Impacto operativo:** Instrucciones equivocadas en caso de fallo (carry) y desconfianza en el resto de textos.
- **Solución:** Corregir los textos; para el carry, «el carry corre dentro del bot: si el hilo está parado, reinicio ordenado (/aplicarconfig)»; sustituir fechas fijas por condiciones («aparece cuando el laboratorio guarde la curva»).
- **Alternativas:** —
- **Efectos secundarios:** Ninguno en la operativa: solo cambia lo que se muestra.
- **Dependencias:** —
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Prueba que busque «python -m carry.motor» y fechas pasadas en panel_web.
- **Criterios de aceptación:** Ningún texto del panel contradice ESTADO_ACTUAL.md.
- **Fuentes:** ESTADO_ACTUAL.md (manual vigente del proyecto); CLAUDE.md
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza baja, reproducido: no). Fuera de mi área.
  - A2: **confirma**, propone P3 (confianza alta, reproducido: no). Documentación en el panel.

### A3-U-011 · P3 · Accesibilidad: contraste insuficiente en el botón de emergencia y en textos pequeños, información solo por color y objetivos táctiles de 18 px

- **Auditor:** A3 · **categoría:** producto · **componente:** app.css · estrategias.js (meses, regletas) · info.js (botón ⓘ)
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** Medido con Playwright (Chromium, contraste calculado sobre el color de fondo efectivo): (1) «Cerrar todas las posiciones del bot» (button.peligro-btn) blanco sobre #ff6b5e = 2,79:1 (mínimo 4,5:1 para 13,8 px); (2) casillas de «Robustez por meses» con opacidad 0,35–1 y texto de 9,6 px: 3,0–4,4:1, y el resultado del mes solo se lee por color/intensidad o en un title (inaccesible al tacto); (3) textos secundarios de las estrategias apagadas (opacidad ,8): 3,97:1; (4) 78 botones ⓘ de 18×18 px y 4 de 15×15 (WCAG 2.5.8 pide 24×24 o separación equivalente). Lo demás pasa: los tokens declarados cumplen (texto-3 #7f8c99 sobre superficie = 5,59:1) y el foco es visible en los 40 primeros elementos con Tab.
- **Ubicación:** panel_web/assets/app.css:384; panel_web/assets/app.css:693-695; panel_web/assets/app.css:1325; panel_web/assets/js/vistas/estrategias.js:275-282
- **Evidencia:** auditoria_integral_2026-12/auditor3/resultados/3B_recorrido_local_movil.json y 3B_recorrido_local_escritorio.json (contraste_fallos, objetivos_pequenos, foco). El botón primario con degradado salió como falso positivo y se descartó (11,5:1 real).
- **Reproducción:** node auditoria_integral_2026-12/auditor3/scripts/3B_recorrido.js http://127.0.0.1:8791 <capturas> movil 1 salida.json
- **Esperado:** WCAG 2.2 AA: 1.4.3 (4,5:1), 1.4.1 (no solo color), 2.5.8 (24×24).
- **Observado:** Ver descripción.
- **Causa raíz:** Opacidad aplicada al contenedor entero (también al texto) y rojo de marca claro con texto blanco.
- **Impacto técnico:** —
- **Impacto financiero:** Ninguno directo (simulado); puede inducir decisiones equivocadas de Roberto.
- **Impacto operativo:** El botón de emergencia es el que menos se lee.
- **Solución:** Texto oscuro (#06080a) en peligro-btn o rojo más oscuro; opacidad solo en el fondo de .mes (color-mix) y la cifra del mes como texto visible; área táctil de 24×24 en .info-btn con padding.
- **Alternativas:** —
- **Efectos secundarios:** Ninguno en la operativa: solo cambia lo que se muestra.
- **Dependencias:** —
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Repetir el recorrido y comprobar 0 fallos de contraste en texto activo.
- **Criterios de aceptación:** 0 fallos de contraste en controles activos; ⓘ ≥ 24×24.
- **Fuentes:** https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html (Understanding, comprobada accesible el 10/12/2026; la norma citada es WCAG 2.2 de 12/12/2024); https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum (HTTP 200 el 10/12/2026); https://www.w3.org/TR/WCAG22/ — W3C, WCAG 2.2, W3C Recommendation 12 December 2024 (descargada 10/12/2026), texto normativo. SC 1.4.3 (AA): 4,5:1, inactivos exentos; SC 1.4.1 (A) uso del color; SC 2.5.8 (AA): 24×24 salvo excepciones de espaciado, equivalente, en línea… (las excepciones no se evaluaron caso a caso)
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza baja, reproducido: no). Fuera de mi área.
  - A2: **confirma**, propone P3 (confianza media, reproducido: no). Fuera de mi especialidad.

### A3-U-012 · P3 · Accesibilidad: la cinta de eventos se mueve sin control de pausa en el móvil y las pestañas no siguen el patrón ARIA

- **Auditor:** A3 · **categoría:** producto · **componente:** marco.js / index.html (cinta) · dom.js (pestanasVista)
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** analisis_estatico
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** (1) La cinta «LIVE» se desplaza sola sin fin; solo se para con hover o foco (no existe en pantallas táctiles) o con «reducir movimiento». WCAG 2.2.2 (nivel A) pide un mecanismo para pausar contenido en movimiento que dura más de 5 s, que no dependa solo de hover/foco. (2) Las pestañas tienen role=tab pero no se mueven con las flechas, no tienen aria-controls ni tabindex itinerante, y llevan aria-pressed (atributo no válido en role=tab). «Reducir movimiento» sí funciona: con reducedMotion=reduce no queda ninguna animación activa (sin él: pulso-anillo y rodar).
- **Ubicación:** panel_web/index.html:39-40; panel_web/assets/app.css:181; panel_web/assets/js/dom.js:52-71
- **Evidencia:** Código citado; auditoria_integral_2026-12/auditor3/resultados/3B_recorrido_local_movil.json (reducir_movimiento: 0 animaciones; sin_reducir: 2).
- **Reproducción:** Abrir el panel en un móvil e intentar parar la cinta.
- **Esperado:** Botón de pausa en la cinta; pestañas con el patrón APG (flechas, aria-controls, tabindex).
- **Observado:** Ver descripción.
- **Causa raíz:** Diseño pensado para escritorio.
- **Impacto técnico:** —
- **Impacto financiero:** Ninguno directo (simulado); puede inducir decisiones equivocadas de Roberto.
- **Impacto operativo:** Distracción constante en móvil; navegación por teclado más lenta.
- **Solución:** Botón «pausar cinta» (recordado en localStorage) y patrón de pestañas del APG en pestanasVista.
- **Alternativas:** —
- **Efectos secundarios:** Ninguno en la operativa: solo cambia lo que se muestra.
- **Dependencias:** —
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Prueba de teclado de pestanasVista.
- **Criterios de aceptación:** La cinta se puede parar con un toque; ← → cambian de pestaña.
- **Fuentes:** https://www.w3.org/WAI/WCAG22/Understanding/pause-stop-hide (HTTP 200 el 10/12/2026); https://www.w3.org/TR/WCAG22/ — W3C, WCAG 2.2, W3C Recommendation 12 December 2024 (descargada 10/12/2026), texto normativo. SC 2.2.2 (nivel A): lo que se mueve > 5 s en paralelo con otro contenido necesita pausa; https://www.w3.org/WAI/ARIA/apg/patterns/tabs/ — W3C WAI-ARIA APG, Tabs Pattern (descargada 10/12/2026): flechas entre pestañas; cada tab con aria-controls
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza baja, reproducido: no). Fuera de mi área.
  - A2: **confirma**, propone P3 (confianza media, reproducido: no). Fuera de mi especialidad.

### A3-U-014 · P3 · Horas mezcladas: cabecera y cinta en UTC, «Hoy (UTC)» en Inicio, pero historial, noticias y fichas agrupados y fechados en hora local sin decirlo

- **Auditor:** A3 · **categoría:** producto · **componente:** formato.js (fecha, horaCorta) · operaciones.js (porDias) · noticias.js (dia, hora) · marco.js (reloj)
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** analisis_estatico
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** La cabecera enseña la hora UTC; la cinta, horas UTC; Inicio, «Hoy (UTC)»; Objetivo, semanas en UTC. En cambio el historial agrupa por día LOCAL de apertura, las noticias por día local y las fichas usan hora local sin sufijo. Una operación abierta a las 23:30 UTC sale en el día siguiente del historial y no cuenta en «Hoy (UTC)» del mismo modo.
- **Ubicación:** panel_web/assets/js/formato.js; panel_web/assets/js/vistas/operaciones.js:247-264; panel_web/assets/js/vistas/noticias.js:35-40; panel_web/assets/js/vistas/operaciones.js:198-205
- **Evidencia:** Código citado; capturas con zona Europe/Madrid (cabecera 06:27 UTC frente a fichas 17:02 local de una entrada a las 16:02 UTC).
- **Reproducción:** Comparar la hora de una ficha con el ledger.
- **Esperado:** Una sola zona en todo el panel (o la zona escrita junto a cada hora).
- **Observado:** Dos zonas sin rotular.
- **Causa raíz:** formato.fecha usa la zona del navegador; los resúmenes del servidor usan UTC.
- **Impacto técnico:** —
- **Impacto financiero:** Ninguno directo (simulado); puede inducir decisiones equivocadas de Roberto.
- **Impacto operativo:** Cuadrar «hoy» entre vistas es imposible cerca de medianoche.
- **Solución:** Elegir UTC (como el bot y los límites diarios) o mostrar «hora local» con la zona; agrupar el historial por día de cierre UTC.
- **Alternativas:** —
- **Efectos secundarios:** Ninguno en la operativa: solo cambia lo que se muestra.
- **Dependencias:** —
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Prueba de formato con TZ distinta de UTC.
- **Criterios de aceptación:** Todas las horas llevan zona o comparten la misma.
- **Fuentes:** https://grafana.com/docs/grafana/latest/visualizations/dashboards/build-dashboards/best-practices/
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza media, reproducido: no). Efecto cuantitativo: si el usuario compara «hoy» del historial (día local) con el freno diario (día UTC), una operación entre las 23:00 y las 24:00 UTC sale en días distintos. Menor.
  - A2: **confirma**, propone P3 (confianza media, reproducido: no). Importa para cruzar el panel con bot.log (en UTC) durante una incidencia.

### A3-U-015 · P3 · Con datos viejos, las tarjetas siguen diciendo «Entradas: Permitidas», «Hoy +0,65 $» y el informe se fecha hoy

- **Auditor:** A3 · **categoría:** observabilidad · **componente:** inicio.js (resumen, informeDia) · panel.py (informe del objetivo)
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** Con la foto del 29/11 servida el 10/12, el aviso rojo «El bot no da señales (10,7 d)» es claro, pero debajo las tarjetas siguen con «Entradas: Permitidas», «Operaciones hoy 0 de 12», «Hoy (UTC) +0,65 $» y «Stop desconocido» en cada posición, y el «Informe del día» enlaza «Ver el informe completo (10/12, 07:23)» aunque se calculó sobre datos de hace 10 días.
- **Ubicación:** panel_web/assets/js/vistas/inicio.js:200-222
- **Evidencia:** Capturas movil_inicio.png y movil_inicio__1_Cuenta_4_.png (copia local).
- **Reproducción:** auditoria_integral_2026-12/auditor3/scripts/3B_lanzar_panel_local.py con la copia del 29/11.
- **Esperado:** Cifras atenuadas y rotuladas «último dato del 29/11 13:40» cuando el bot no da señales.
- **Observado:** Cifras normales.
- **Causa raíz:** Solo la franja y el bloque de atención miran la frescura.
- **Impacto técnico:** —
- **Impacto financiero:** Ninguno directo (simulado); puede inducir decisiones equivocadas de Roberto.
- **Impacto operativo:** Estado aparentemente sano bajo un aviso de parada.
- **Solución:** Clase «obsoleto» global (atenúa y añade la hora del dato) cuando bot_vivo es false; el informe con la fecha de los datos, no la del cálculo.
- **Alternativas:** —
- **Efectos secundarios:** Ninguno en la operativa: solo cambia lo que se muestra.
- **Dependencias:** —
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Prueba con datos viejos.
- **Criterios de aceptación:** Con el bot parado ninguna tarjeta dice «Permitidas» sin rotular.
- **Fuentes:** https://grafana.com/docs/grafana/latest/visualizations/dashboards/build-dashboards/best-practices/
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza media, reproducido: no). Fuera de mi área.
  - A2: **confirma**, propone P3 (confianza media, reproducido: no). La franja superior sí dice 'Sin señales' en ese caso, lo que mitiga.

### A3-U-016 · P3 · Desbordamiento horizontal en el móvil en Sistema → Componentes y Agresiva → Cerradas

- **Auditor:** A3 · **categoría:** producto · **componente:** sistema.js · agresiva.js · app.css
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** Con el perfil iPhone 13 (390 px), el documento mide 398 px en Sistema → Componentes y 413 px en Agresiva → Cerradas: aparece desplazamiento horizontal de página (WCAG 1.4.10 Reflow).
- **Ubicación:** panel_web/assets/js/vistas/sistema.js; panel_web/assets/js/vistas/agresiva.js
- **Evidencia:** auditoria_integral_2026-12/auditor3/resultados/3B_recorrido_local_movil.json (ancho_doc 398 y 413 con ancho_vista 390).
- **Reproducción:** Recorrido móvil.
- **Esperado:** ancho_doc = 390.
- **Observado:** 398 / 413.
- **Causa raíz:** Tablas o textos monoespaciados sin min-width:0 / overflow.
- **Impacto técnico:** —
- **Impacto financiero:** Ninguno directo (simulado); puede inducir decisiones equivocadas de Roberto.
- **Impacto operativo:** Lectura incómoda en el móvil.
- **Solución:** overflow-x:auto en el contenedor de la tabla y word-break en identificadores.
- **Alternativas:** —
- **Efectos secundarios:** Ninguno en la operativa: solo cambia lo que se muestra.
- **Dependencias:** —
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Comprobación de ancho en el recorrido móvil.
- **Criterios de aceptación:** Ninguna vista supera el ancho de la ventana.
- **Fuentes:** https://playwright.dev/docs/emulation; https://www.w3.org/TR/WCAG22/ — W3C, WCAG 2.2, W3C Recommendation 12 December 2024 (descargada 10/12/2026), texto normativo. SC 1.4.10 Reflow (AA) se mide a 320 px CSS y EXCLUYE las tablas de datos: el desbordamiento de las tablas Componentes y Cerradas es un problema de usabilidad, no un incumplimiento WCAG
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza baja, reproducido: no). Fuera de mi área.
  - A2: **confirma**, propone P3 (confianza media, reproducido: no). Fuera de mi especialidad.

### A3-U-018 · P3 · Las vistas que se repintan solas (agresiva 15/30 s, liga 60 s, carry 30 s) cierran lo que el usuario había desplegado

- **Auditor:** A3 · **categoría:** producto · **componente:** agresiva.js · liga.js · carry.js · estrategias.js
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** Estas vistas sustituyen todo su DOM en cada sondeo. Los <details> desplegados («Clasificación completa», «Por qué no entra cada moneda», fichas de cerradas de la agresiva) vuelven a plegarse y se pierde la posición de lectura. Noticias sí lo evita (no recarga si hay un análisis abierto o un filtro); Sistema conserva la zona del Taller.
- **Ubicación:** panel_web/assets/js/vistas/agresiva.js; panel_web/assets/js/vistas/liga.js:219-232; panel_web/assets/js/vistas/carry.js:133-146
- **Evidencia:** Lectura del código (reemplazar(raiz, …cuerpo(...)) en cada intervalo) y prueba en el panel en vivo (10/12 12:37–12:43 UTC, solo GET) con auditoria_integral_2026-12/auditor3/scripts/3B_desplegables.js → auditoria_integral_2026-12/auditor3/resultados/3B_desplegables_vivo.json: tras abrir todos los <details> visibles y esperar, Agresiva 1 → 0 abiertos (40 s), Liga 3 → 1 (70 s; los 3 nodos fueron sustituidos), Estrategias 1 → 0 (40 s; se repinta al llegar /api/datos).
- **Reproducción:** Desplegar «Clasificación completa» en la Liga y esperar 60 s.
- **Esperado:** Repintar solo las cifras o conservar el estado de los desplegables.
- **Observado:** Se pliega.
- **Causa raíz:** Patrón «repintar todo» sin estado de interfaz.
- **Impacto técnico:** —
- **Impacto financiero:** Ninguno directo (simulado); puede inducir decisiones equivocadas de Roberto.
- **Impacto operativo:** Leer una tabla larga se interrumpe.
- **Solución:** Guardar los ids abiertos y restaurarlos (como noticias.js) o no recargar mientras haya un desplegable abierto.
- **Alternativas:** —
- **Efectos secundarios:** Ninguno en la operativa: solo cambia lo que se muestra.
- **Dependencias:** —
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Prueba de Playwright: abrir, esperar un ciclo, comprobar open.
- **Criterios de aceptación:** Un desplegable abierto sigue abierto tras el repintado.
- **Fuentes:** https://grafana.com/docs/grafana/latest/visualizations/dashboards/build-dashboards/best-practices/
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza baja, reproducido: no). Fuera de mi área.
  - A2: **confirma**, propone P3 (confianza media, reproducido: no). Correcto.

### A3-U-019 · P3 · El gráfico del saldo dibuja una caída vertical y «▼ −0,00 $» en rojo cuando el saldo no ha cambiado

- **Auditor:** A3 · **categoría:** producto · **componente:** inicio.js (serie del saldo) · grafico.js (graficoLinea, autoescala)
- **Severidad:** autor P2 → consolidada **P3** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Decisión del coordinador:** Coordinador: mecanismo confirmado por los tres; A1 y A2 lo bajan a P3 (la cifra −0,00 $ es correcta en magnitud; defecto visual).
- **Descripción:** En Inicio → Cuenta, con el periodo 1D, la línea del saldo es plana y al final cae en vertical hasta el borde inferior del gráfico, con «▼ −0,00 $ ▼ −0,00 % en 24 h» en rojo. El saldo no se ha movido: no hay posiciones abiertas ni cierres en 24 h. Es el gráfico más visible de la cuenta y sugiere una pérdida brusca que no existe.
- **Ubicación:** panel_web/assets/js/vistas/inicio.js:48-54; panel_web/assets/js/grafico.js:20-32
- **Evidencia:** Panel en vivo 10/12/2026 06:30 UTC y otra vez a las 12:41 UTC (captura resultados/capturas/3B_vivo_inicio_cuenta.png). /api/datos: historial_saldo de 24 h = 277 puntos, todos 268.9832 (redondeados a 4 decimales en el servidor); saldo actual 268.98317… sin redondear. inicio.js:48-54 añade el saldo sin redondear al final de la serie; graficoLinea autoescala el eje a [mín, máx] en cuanto la diferencia supera 1e-9, así que 0,00003 $ ocupa toda la altura.
- **Reproducción:** Abrir Inicio → Cuenta → 1D con la cuenta sin posiciones abiertas (o pasar a graficoLinea una serie constante con el último punto 3e-5 más bajo).
- **Esperado:** Línea plana, variación «0,00 $» en gris.
- **Observado:** Caída vertical y cifra negativa en rojo.
- **Causa raíz:** Dos fuentes con distinta precisión en la misma serie (historial redondeado + saldo vivo sin redondear) y una autoescala sin rango mínimo; el color se decide por el signo, no por la magnitud.
- **Impacto técnico:** —
- **Impacto financiero:** Ninguno directo (simulado); puede inducir decisiones equivocadas de Roberto.
- **Impacto operativo:** Señal visual falsa de pérdida en la portada de la cuenta.
- **Solución:** 1) Redondear el saldo vivo igual que el historial antes de añadirlo. 2) Rango mínimo del eje (p. ej. ±0,5 % del valor o ±1 $). 3) Tratar \|Δ\| < 0,005 $ como cero (gris, sin flecha).
- **Alternativas:** —
- **Efectos secundarios:** Ninguno en la operativa: solo cambia lo que se muestra.
- **Dependencias:** —
- **Complejidad:** baja
- **Urgencia:** proxima_fase
- **Pruebas necesarias:** Prueba de graficoLinea con serie constante y con ruido de 1e-5; prueba de la tarjeta con Δ = −0,00003.
- **Criterios de aceptación:** Con el saldo sin cambios, la línea es plana y la variación sale «0,00 $» sin color.
- **Fuentes:** https://grafana.com/docs/grafana/latest/visualizations/dashboards/build-dashboards/best-practices/; https://playwright.dev/docs/api/class-route
- **Revisión cruzada:**
  - A1: **discute**, propone P3 (confianza alta, reproducido: no). El mecanismo está confirmado. Discuto la severidad: la cifra que acompaña al gráfico (−0,00 $) es correcta, y el error es de escala, no de contabilidad. Lo propongo como P3. Si A3 tiene pruebas de que lleva a decisiones equivocadas, P2.
  - A2: **discute**, propone P3 (confianza alta, reproducido: no). Real pero cosmético: la cifra que se lee (−0,00 $) es correcta en magnitud y nadie decide nada con ese trazo. P3.

### A3-U-021 · P3 · Formato numérico mezclado: decimales con punto y «USD» en unos textos, con coma y «$» en otros

- **Auditor:** A3 · **categoría:** producto · **componente:** veredicto.py (informe del día) · taller.py (textos de comprobaciones) · feed
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** En la misma pantalla de Inicio aparecen «268,98 $» y «Media +0.145 R; resultado neto +36.98 USD» (informe del día); el Taller dice «hace 10.9 días» y «Ciclo típico 7.5 s» junto a «320 GB libres»; la cinta, «(-0.0406%/h)». Los textos hechos en el servidor con f-strings no pasan por el formateador del panel (formato.js).
- **Ubicación:** veredicto.py:325; taller.py:138; taller.py:255
- **Evidencia:** Capturas en vivo de Inicio → Resumen y Salud → Taller (10/12 06:30–06:32 UTC); código citado.
- **Reproducción:** Abrir Inicio y Salud.
- **Esperado:** Coma decimal y «$» en todo el panel (es-ES).
- **Observado:** Mezcla.
- **Causa raíz:** Textos de presentación generados en Python sin un formateador común.
- **Impacto técnico:** —
- **Impacto financiero:** Ninguno directo (simulado); puede inducir decisiones equivocadas de Roberto.
- **Impacto operativo:** Lectura más lenta; «36.98» y «36,98» parecen cifras distintas.
- **Solución:** Que el servidor envíe números y el panel los formatee, o un formateador es-ES único en Python para los textos.
- **Alternativas:** —
- **Efectos secundarios:** Ninguno en la operativa: solo cambia lo que se muestra.
- **Dependencias:** —
- **Complejidad:** baja
- **Urgencia:** cuando_se_pueda
- **Pruebas necesarias:** Búsqueda de patrones «\d\.\d» en los textos de /api.
- **Criterios de aceptación:** Ningún texto visible usa punto decimal.
- **Fuentes:** https://playwright.dev/docs/api/class-route
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza baja, reproducido: no). Fuera de mi área.
  - A2: **confirma**, propone P3 (confianza alta, reproducido: no). Cosmético.

### A3-U-022 · P3 · Descartes: 3 329 «operaciones» rechazadas sin el motivo en la lista; las de estrategias apagadas se mezclan con los rechazos de verdad

- **Auditor:** A3 · **categoría:** producto · **componente:** operaciones.js (modo descartes) · panel.py (filtrar_operaciones)
- **Severidad:** autor P3 → consolidada **P3** · **confianza:** alta · **verificación:** reproducido
- **Consenso:** confirmado por 3
- **Origen:** fase1
- **Descripción:** La pestaña Descartes lista 15 por página de 3 329 «en total», con la etiqueta «15 operaciones», todas «rechazada»; el motivo solo está dentro de cada ficha. La gran mayoría son propuestas de estrategias apagadas o archivadas (momentum_4h, funding_1h, ruptura_1h) que se rechazan por diseño, mezcladas con los pocos rechazos de las dos estrategias que operan. Para saber por qué no se abrió nada en una semana hay que abrir fichas una a una.
- **Ubicación:** panel_web/assets/js/vistas/operaciones.js:269; panel_web/assets/js/vistas/operaciones.js:300-306
- **Evidencia:** Captura en vivo escritorio_operaciones__2_Descartes.png (10/12 06:31 UTC): «Página 1 de 222 · 3329 en total», 11 de 15 de momentum_4h y 4 de *_1h; la cinta muestra el motivo («estrategia apagada: se sigue en sombra») que la lista no enseña.
- **Reproducción:** Operaciones → Descartes.
- **Esperado:** Motivo resumido en cada fila y filtro por defecto «solo estrategias que pueden operar», con contador de motivos.
- **Observado:** Lista indiferenciada.
- **Causa raíz:** Reutiliza la lista de operaciones con estado=rechazada; no hay agregación por motivo.
- **Impacto técnico:** —
- **Impacto financiero:** Ninguno directo (simulado); puede inducir decisiones equivocadas de Roberto.
- **Impacto operativo:** La pregunta 3 («¿por qué no opera?») no se puede responder aquí en < 30 s.
- **Solución:** Fila con el motivo corto; filtro «operables / sombra»; arriba, «motivos de las últimas 24 h / 7 días» agrupados (lo hacía la Mesa retirada). Ver A3-U-003.
- **Alternativas:** —
- **Efectos secundarios:** Ninguno en la operativa: solo cambia lo que se muestra.
- **Dependencias:** A3-U-003.
- **Complejidad:** baja
- **Urgencia:** proxima_fase
- **Pruebas necesarias:** Prueba de la vista con rechazos de estrategias operables y apagadas.
- **Criterios de aceptación:** En la primera pantalla se ve cuántas propuestas de estrategias operables se rechazaron y por qué.
- **Fuentes:** https://gitcode.com/GitHub_Trending/fr/freqtrade/blob/develop/docs/freq-ui.md (espejo de docs/freq-ui.md de Freqtrade); https://playwright.dev/docs/api/class-route
- **Revisión cruzada:**
  - A1: **confirma**, propone P3 (confianza alta, reproducido: sí). Va con A3-U-003.
  - A2: **confirma**, propone P3 (confianza media, reproducido: no). Relacionado con A3-U-003: el agregado de motivos resolvería los dos.
