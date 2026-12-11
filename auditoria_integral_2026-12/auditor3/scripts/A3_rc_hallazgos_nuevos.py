"""A3_rc_hallazgos_nuevos.py — escribe hallazgos_nuevos_A3.jsonl (revisión cruzada, auditor 3). Idempotente."""
import json, os, sys
AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = []
def h(**k):
    base = dict(auditor="A3", origen="revision_cruzada", fuentes=[])
    base.update(k); H.append(base)

h(id="A3-U-023", titulo="El panel y el Taller no muestran una posición atascada en «cerrando» ni una salida vencida: A2-E-001 pasa inadvertido para el usuario",
  categoria="observabilidad", severidad="P2", confianza="alta", verificacion="analisis_estatico",
  componente="panel_web (inicio.js, operaciones.js) · taller.py · bot.panel_datos",
  ubicacion=["bot.py:1858-1866", "panel_web/assets/js/vistas/inicio.js:19-38", "panel_web/assets/js/vistas/inicio.js:239-262", "taller.py (grupo protección)", "gestor.py:1445-1478"],
  descripcion="bot.panel_datos publica posiciones[].estado (abierta / cerrando) y limite_ts (fin del tiempo máximo), pero ninguna vista los lee. «Necesita tu atención» (inicio.js:19-38) solo avisa de stop sin confirmar, mercado congelado, liquidación, bloqueos, externas, riesgo desconocido, cerebro e incidentes. El Taller da «stops: ok» porque el stop sigue puesto. Cuando un cierre falla (A2-E-001), la posición se ve como una más, durante horas o días, sin ningún aviso. En el escenario B, la única alerta («lo reintento en el siguiente ciclo») promete un reintento que no ocurre, y sin Telegram esa alerta solo va al log.",
  evidencia="grep de 'estado_op', 'limite_ts', 'p.estado' y '\"cerrando\"' en panel_web/assets/js: sin uso en las tarjetas de posición (solo existe el rótulo del estado de ÓRDENES en operaciones.js:19-21). He reproducido A2-E-001 con su script en mi copia (scratchpad/aud/3A/rc_cerrando.json): «cerrando» 2,5 h después del vencimiento con +2,99 R y 0 alertas (escenario A). GET /api/taller (10/12 18:43 UTC): la lista de comprobaciones no incluye ninguna de salida pendiente.",
  reproduccion="1) python auditor2/scripts/2A_cerrando_sin_reintento.py <copia> → estado «cerrando». 2) Con ese estado en panel_datos.json de una copia, abrir el panel local: la tarjeta de la posición y «Necesita tu atención» no cambian (análisis del código; no renderizado).",
  esperado="Una posición en «cerrando» o con limite_ts vencido aparece en «Necesita tu atención» y en el Taller (Protección) como «salida pendiente».",
  observado="No aparece en ningún sitio; el Taller da todo en verde.",
  causa_raiz="Los datos llegan al panel, pero las vistas solo pintan los estados de riesgo que existían antes de P08/P09, y el Taller no tiene ninguna comprobación de salidas pendientes.",
  impacto_tecnico="Un fallo de gestión silencioso se vuelve invisible también en la interfaz.",
  impacto_financiero="En simulado, solo distorsiona resultados (tiempos máximos no aplicados). En real, una posición viva más tiempo del planeado, con el stop como único límite.",
  impacto_operativo="Roberto no puede actuar (cerrar a mano) porque no se entera.",
  solucion="En inicio.js/atencion: aviso «mal» si p.estado === 'cerrando' o ahora > p.limite_ts + margen. En taller.py: comprobación «salidas pendientes» en Protección, que lea panel_datos.posiciones.",
  alternativas="Que gestor.cerrar registre un incidente (sistema.incidente) al fallar, que el panel ya enseña.",
  efectos_secundarios="Puede avisar en falso durante un cierre normal (un ciclo): exigir antigüedad > 1-2 ciclos.",
  dependencias=["A2-E-001"], complejidad="baja", urgencia="proxima_fase",
  pruebas_necesarias="Prueba del panel con una posición en «cerrando» (debe aparecer en atención) y prueba del Taller.",
  criterios_aceptacion="Con estado «cerrando» > 2 ciclos o limite_ts vencido, el panel muestra el aviso y el Taller pasa a «mal».",
  fuentes=["auditor2/hallazgos_A2.jsonl (A2-E-001)"])

h(id="A3-U-024", titulo="El panel promete evidencia que no llegará: el carry muestra un listón del 20 %/año cuando el criterio efectivo exige ≈ 124 %/año, y los contadores «X de 30» no dicen cuánto falta ni qué ventaja podrían detectar",
  categoria="producto", severidad="P2", confianza="alta", verificacion="reproducido",
  componente="panel_web/assets/js/vistas/carry.js · /api/carry · estrategias.js (preregistro) · liga",
  ubicacion=["panel_web/assets/js/vistas/carry.js:50-58", "panel_web/assets/js/vistas/carry.js:99", "panel_web/assets/js/vistas/carry.js:109", "carry/logica.py:43-50", "carry/logica.py:89-93", "carry/logica.py:189-199", "panel_web/assets/js/vistas/estrategias.js:217"],
  descripcion="La vista del carry dibuja el radar de funding frente a un «listón» del 20 %/año y dice «espera a que el funding supere 20 %/año y compense las comisiones». Pero desde P06-T03 la puerta efectiva (CRITERIO_NETO) exige un funding de ≈ 124 %/año (A1-Q-010), y /api/carry → criterios no lo incluye. El usuario ve monedas al 5-9 % «acercándose» a un listón que no es el real. Igual con el preregistro («X de 30 operaciones · Y de 20 días») y fuerza_4h: la barra sugiere que al llegar habrá respuesta, cuando con n=30 solo se detectan ventajas ≥ 0,7 R (A1-Q-013) y fuerza da ~9,5 operaciones al año (A1-Q-003).",
  evidencia="GET /api/carry (10/12/2026): criterios = {funding_min_anual_pct: 20.0, horas_amortizacion_max: 72, …}, sin el umbral neto; ultima_puerta = None; ningún texto con «hace falta ≥ … %/año» (ese texto existe en carry/logica.py:199, pero no llega a la API). carry.js:50 usa funding_min_anual_pct como listón y carry.js:109 lo cita al usuario.",
  reproduccion="GET https://bot.kreatyalabs.com/api/carry y abrir #/estrategias → Carry: el listón dibujado es 20 %/año.",
  esperado="El radar y el texto muestran el umbral que de verdad decide (≈ 124 %/año con los costes y el horizonte actuales), y los contadores de evidencia muestran el ritmo esperado y la ventaja mínima detectable.",
  observado="Listón del 20 % y «espera…», y barras de progreso sin horizonte.",
  causa_raiz="CRITERIO_NETO se añadió a carry/logica.py (P06-T03), pero el panel y el resumen del motor siguen exponiendo el criterio antiguo; la interfaz muestra los requisitos de muestra sin la potencia que dan.",
  impacto_tecnico="—", impacto_financiero="Ninguno directo (simulado).",
  impacto_operativo="Expectativas falsas: Roberto puede esperar meses a un carry que, con el mercado actual, no entrará, o leer «28 de 30» como «casi tengo la respuesta».",
  solucion="Exponer funding_minimo_neto_anual_pct(c) en /api/carry → criterios y usarlo como listón (con el del 20 % como referencia secundaria). En preregistro y liga, añadir «ritmo actual: N/mes → llegaría el <fecha>» y «con 30 operaciones solo se detectaría una ventaja ≥ X R».",
  alternativas="Al menos una nota en el diálogo ⓘ del carry.", efectos_secundarios="Ninguno en la decisión (solo presentación).",
  dependencias=["A1-Q-010", "A1-Q-013", "A1-Q-003"], complejidad="baja", urgencia="cuando_se_pueda",
  pruebas_necesarias="Prueba de panel.datos_carry: criterios incluye el umbral neto; prueba de la vista.",
  criterios_aceptacion="El listón del radar coincide con el que hace pasar o no la puerta del carry.",
  fuentes=["auditor1/hallazgos_A1.jsonl (A1-Q-010, A1-Q-013, A1-Q-003)"])

h(id="A3-U-025", titulo="Una parada experimental (que un corte de red de ~75 s puede activar, A2-E-008) no tiene salida desde el panel: /revisarparada no está entre los comandos del panel ni del Taller y, sin Telegram, solo se levanta editando comandos_panel.json a mano y sin BOM",
  categoria="producto", severidad="P2", confianza="alta", verificacion="analisis_estatico",
  componente="panel.py (COMANDOS, COMANDOS_TALLER) · bot.ejecutar_comando · taller.py",
  ubicacion=["panel.py:55", "panel.py:58", "bot.py:684-687", "bot.py:1004", "bot.py:1605-1615"],
  descripcion="Al activarse la parada experimental, el bot abre un incidente con el texto «Revisa la causa y envía /revisarparada <CONFIRMACIÓN>». El panel enseña «N incidente(s) técnico(s) activo(s)», pero no ofrece ninguna forma de enviar ese comando: panel.COMANDOS y COMANDOS_TALLER no lo incluyen y ninguna vista lo menciona. Telegram está sin configurar (Taller: «pendiente»). La única vía es escribir comandos_panel.json a mano, y CLAUDE.md advierte de que con BOM el bot lo ignora. Con A2-E-008 (un corte breve deja la parada puesta para siempre), el simulado dejaría de abrir operaciones hasta que alguien edite un JSON.",
  evidencia="grep -rn 'revisarparada' panel_web/assets/js panel.py taller.py → sin resultados. panel.py:55 COMANDOS = (/pausa, /reanudar, /cerrarbot, /stopmanual, /tpmanual, /aplicarconfig, /laboratorio, /investigacion). bot.py:1606: «solo desde el propio equipo (comandos_panel.json) y con confirmación expresa».",
  reproduccion="Leer las líneas citadas; reproducir A2-E-008 con auditor2/scripts/2A_parada_por_degradado.py y comprobar que el panel no tiene acción para levantarla.",
  esperado="Un arreglo del Taller, solo local y con la confirmación escrita, para dar por revisada la parada, con un texto que diga qué se revisa.",
  observado="Instrucción a un comando que el producto no permite enviar.",
  causa_raiz="P08-T03 diseñó la revisión como un comando de confirmación local pensando en Telegram o un archivo; el panel (la interfaz real de Roberto) no se actualizó.",
  impacto_tecnico="—", impacto_financiero="Ninguno directo; el simulado deja de acumular evidencia mientras dure.",
  impacto_operativo="Roberto no puede reanudar sin ayuda técnica; riesgo de editar el JSON con BOM y creer que se aplicó.",
  solucion="Añadir /revisarparada a COMANDOS_TALLER (solo es_local) con un campo de confirmación, y una tarjeta en el Taller que muestre los motivos y si siguen activos (parada['actuales']).",
  alternativas="Que los motivos de conectividad se reconozcan solos al recuperarse (A2-E-008).",
  efectos_secundarios="Hacerlo demasiado fácil anula el propósito de la parada: mantener la confirmación escrita.",
  dependencias=["A2-E-008"], complejidad="baja", urgencia="proxima_fase",
  pruebas_necesarias="Prueba de panel: /revisarparada solo local, con confirmación; prueba de bot: la parada se levanta.",
  criterios_aceptacion="Con una parada activa, el Taller muestra el motivo y permite revisarla desde el propio equipo.",
  fuentes=["auditor2/hallazgos_A2.jsonl (A2-E-008)"])

h(id="A3-I-018", titulo="Backtests y estudios usan Binance como sustituto de Hyperliquid sin comprobación sistemática; medida en 52 días: equivalente en señales para el piloto, con XMR como excepción y mechas de Binance algo más extremas (sesgo pesimista en stops)",
  categoria="datos", severidad="P3", confianza="media", verificacion="reproducido",
  componente="datos de backtest (Binance 15 min) frente a HL · laboratorio/historia_externa · backtests de A1",
  ubicacion=["auditoria_integral_2026-12/auditor3/scripts/A3_rc_hl_vs_binance.py", "auditoria_integral_2026-12/auditor1/scripts/1A_backtest.py:1-10", "auditoria_integral_2026-12/auditor1/scripts/1A_prep_datos.py"],
  descripcion="El laboratorio (historia larga), los estudios aparte y los backtests independientes de A1 usan velas y funding de Binance porque HL solo sirve 5 000 velas por petición (A2-E-010). Nadie mide la equivalencia. Mi comparación de los 10 mercados del piloto, con velas de 15 min de los dos mercados del 15/10 al 05/12/2026 (4 944 velas comunes por moneda), da: correlación de rentabilidad de 4 h de 0,9974 (XMR) a 0,9999; diferencia de cierre p95 de 3,4 pb (ETH) a 24 pb (XMR); m_ruptura (parámetros del 29/11) da 72 señales con HL y 77 con Binance, y las 72 de HL coinciden (Jaccard 0,935). Las 5 de más son de Binance: 4 de XMR y 1 de ZEC. Stops a X % de la apertura: con un stop del 1 % en velas de 15 min saltan 5 625 en los dos, 513 solo en Binance y 217 solo en HL. Con el 2 %: 1 131 / 107 / 38.",
  evidencia="auditoria_integral_2026-12/auditor3/resultados/A3_rc_hl_vs_binance.json.",
  reproduccion="python auditor3/scripts/A3_rc_hl_vs_binance.py <copia_repo> <velas_hl_15m> <velas_bn_15m> <salida.json> (sin red; datos ya descargados en la carpeta privada).",
  esperado="Una comprobación periódica de equivalencia por moneda antes de usar Binance como sustituto, con exclusión o aviso para las que divergen.",
  observado="Para el piloto en 2026 la sustitución es buena y algo pesimista en stops; XMR es la excepción (12 frente a 8 señales y p95 de 24 pb). No hay datos para comprobar 2023-2025, cuando HL tenía menos liquidez.",
  causa_raiz="Tope de 5 000 velas de HL y ausencia de un control de calidad entre fuentes.",
  impacto_tecnico="Bajo para la cuenta principal (stops del 2-12 %); mayor para estrategias de stop corto (agresiva, TMI) y monedas con base persistente (TRUMP/WLFI: mediana −5/−6 pb).",
  impacto_financiero="Ninguno directo.", impacto_operativo="Refuerza las conclusiones de A1-Q-006 y A1-G-105 en el periodo comparable.",
  solucion="Script semanal que compare las velas de HL archivadas por el bot (datos_archivo/velas/1h, ya sin huecos: 4 huecos en 80 monedas) con las de Binance del mismo periodo y marque las monedas con p95 > 15 pb o correlación < 0,999.",
  alternativas="Construir la historia larga de HL con candleSnapshot paginado.", efectos_secundarios="Ninguno.",
  dependencias=["A2-E-010"], complejidad="baja", urgencia="cuando_se_pueda",
  pruebas_necesarias="—", criterios_aceptacion="Informe de equivalencia por moneda guardado con cada laboratorio.",
  fuentes=["Velas públicas de HL (POST /info candleSnapshot, 15 min, ya descargadas) y de Binance USDT-M (15 min, ya descargadas)"])

with open(os.path.join(AQUI, "hallazgos_nuevos_A3.jsonl"), "w", encoding="utf-8") as f:
    for x in H:
        f.write(json.dumps(x, ensure_ascii=False) + "\n")
print(len(H))
