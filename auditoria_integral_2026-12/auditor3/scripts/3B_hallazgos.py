"""Auditoría 3B: genera hallazgos_3B.jsonl (formato de FORMATO_HALLAZGO.md) a partir de la lista de abajo.

Uso: python -I 3B_hallazgos.py <salida.jsonl>. Se rehace entera en cada ejecución (avance incremental).
"""
import json
import sys

R = "auditoria_integral_2026-12/auditor3/resultados/"
S = "auditoria_integral_2026-12/auditor3/scripts/"
BASE = {"auditor": "A3", "fuentes": []}

H = []


def h(**k):
    d = dict(BASE)
    d.update(k)
    d.setdefault("alternativas", "—")
    d.setdefault("efectos_secundarios", "Ninguno en la operativa: solo cambia lo que se muestra.")
    d.setdefault("dependencias", "—")
    d.setdefault("impacto_financiero", "Ninguno directo (simulado); puede inducir decisiones equivocadas de Roberto.")
    H.append(d)


h(id="A3-U-001", titulo="Cuatro cifras distintas para «cuántas operaciones y cuánto ha ganado» la cuenta principal",
  categoria="producto", severidad="P2", confianza="alta", verificacion="reproducido",
  componente="panel.py (resumen_cerradas, resumen_vias, filtrar_operaciones, informe del objetivo) · inicio.js · operaciones.js",
  ubicacion=["panel.py:334-347", "panel.py:350-371", "panel.py:916-938", "panel_web/assets/js/vistas/operaciones.js:280-293",
             "panel_web/assets/js/vistas/inicio.js:200-208"],
  descripcion="La pregunta 8 («¿cuánto dinero gana o pierde realmente?») tiene cuatro respuestas en el panel en vivo, todas "
              "a la vez y sin explicar la diferencia: Inicio → Cuenta (cerradas «Todo»): 43 operaciones (1 sin resultado), "
              "+36,98 $; Operaciones → Por vía: 42 cerradas (+1 sin resultado), +36,98 $; Informe del día: 40 operaciones, "
              "+36,98 $; Operaciones → Historial: 52 cerradas, +26,88 $ y R medio −0,027 (frente a +0,145 en Por vía). Solo el "
              "saldo (268,98 − 232 = +36,98 $) permite saber cuál cuadra.",
  evidencia="Foto del 10/12/2026 06:22 UTC (GET): /api/datos → cerradas.Todo {n 43, pnl 36.9832, desconocidas 1}; /api/vias "
            "→ total {n 42, desconocidas 1, pnl 36.9832}; /api/objetivo → analista.total {n 40, pnl_usd 36.98}; "
            "/api/operaciones?estado=cerrada → resumen {cerradas 52, pnl_neto 26.884}. " + R + "3B_comparacion_vivo.json "
            "(comprobación ganancia_inicio_vs_historial_vs_vias = false).",
  reproduccion="python -I " + S + "3B_vivo_comparar.py <carpeta con los JSON de /api> salida.json; o abrir Inicio → Cuenta y "
               "Operaciones → Historial y comparar.",
  esperado="Una sola cifra de referencia «desde la última puesta a cero» (la que cuadra con el saldo) en todas las vistas, y las "
           "demás etiquetadas con su ámbito.",
  observado="Conciliado a mano: 52 (Historial) = 43 posteriores a la puesta a cero del 28/10 + 9 anteriores (−10,10 $); "
            "43 (Inicio) = 40 ejecutadas + 2 «entrada sin ejecutar» contadas como cerradas a 0,00 $ (SKY 19/11, CASHCAT 12/11) "
            "+ 1 incompleta (kPEPE, resultado desconocido); 42 (Por vía) = 43 − la incompleta; 40 (informe) = solo las que "
            "tienen R. Las cuatro son «verdad» con filtros distintos que la pantalla no dice.",
  causa_raiz="Cada vista calcula su propio resumen con un filtro distinto (sin puesta a cero en filtrar_operaciones; n con o sin "
             "desconocidas en _estadistica frente a resumen_cerradas; el informe filtra por r_neto) y no hay un único servicio "
             "de «resultado contable» compartido ni etiqueta del ámbito en la pantalla.",
  impacto_tecnico="Métricas incoherentes entre vistas.", impacto_operativo="El usuario no puede responder la pregunta 8 sin "
  "ambigüedad; Historial enseña 10 $ menos y un R medio negativo que no corresponde a la cuenta actual.",
  solucion="1) Un único cálculo (p. ej. ledger.resumen_cuenta(desde=puesta_a_cero)) usado por Inicio, Historial, Por vía e "
           "informe. 2) Historial por defecto desde la última puesta a cero, con un selector explícito «Todo el registro». "
           "3) Escribir siempre el ámbito junto a la cifra («desde el 28/10, 43 cerradas, 1 sin resultado»). 4) Prueba que "
           "compare las cuatro cifras con saldo − saldo_inicial.",
  complejidad="baja", urgencia="proxima_fase",
  pruebas_necesarias="Prueba unitaria con un ledger con operaciones antes y después de la puesta a cero y una sin resultado.",
  criterios_aceptacion="Las cuatro vistas muestran el mismo n y el mismo neto para el mismo ámbito, y coinciden con saldo − inicial.")

h(id="A3-U-002", titulo="El panel sigue diciendo que el cerebro (o la exploración) decide qué se opera, y etiqueta así operaciones abiertas por configuración",
  categoria="producto", severidad="P2", confianza="alta", verificacion="evidencia_parcial",
  componente="taller.py · inicio.js · estrategias.js · operaciones.js (Por vía, «Quién decidió») · ledger.via_decision",
  ubicacion=["taller.py:271", "panel_web/assets/js/vistas/inicio.js:308-322", "panel_web/assets/js/vistas/estrategias.js:146-156",
             "panel_web/assets/js/vistas/operaciones.js:750-775", "ledger.py:286-305"],
  descripcion="ESTADO_ACTUAL.md (manual vigente) dice que «el cerebro, la memoria y la exploración amplia solo miden» y que "
              "ruptura_4h y fuerza_4h operan por decisión de Roberto (configuración). El panel dice lo contrario en varios "
              "sitios: Taller «El cerebro es el modelo que decide qué propuestas se operan»; Inicio → Control «Cerebro: quién "
              "decide qué se opera» con la columna «Decide en este modo: solo exploración (simulado)»; Estrategias → Cerebro «Es "
              "el único que decide qué propuestas se operan»; y Por vía/ficha atribuyen la entrada a «cerebro en exploración». "
              "La operación HYPE ruptura_4h abierta el 03/12 08:14 UTC (después del despliegue de las 07:42) aparece con vía "
              "«cerebro_exploracion».",
  evidencia="Textos citados en el código; /api/operaciones (vivo, 10/12): HYPE ruptura_4h via=cerebro_exploracion abierta "
            "2026-12-03 08:14; ledger.via_decision deduce la vía del bloque «cerebro» (exploracion=true) aunque ese bloque ya "
            "no decida.",
  reproduccion="Abrir Sistema → Taller (banco Cerebro), Inicio → Control → «Cerebro», Operaciones → Por vía y la ficha de la "
               "operación HYPE del 03/12.",
  esperado="Pregunta 2 («¿por qué está operando?»): «porque ruptura_4h está en SIMULADO_VALIDACION por decisión de Roberto; el "
           "cerebro solo midió (habría dicho X)».",
  observado="El panel responde «porque lo decidió el cerebro en exploración».",
  causa_raiz="Los textos y la clasificación de vías se escribieron cuando el cerebro decidía (19/11) y no se actualizaron con "
             "ADR-001/P13 (02-03/12); via_decision no tiene un valor para «estado de la estrategia/configuración».",
  impacto_tecnico="Atribución errónea en el ledger derivado y en el resumen por vía.",
  impacto_operativo="Roberto puede creer que el cerebro tiene voto y juzgar al cerebro por operaciones que no decidió (Por vía "
                    "le asigna +36,85 $ en 19 operaciones).",
  solucion="1) Añadir la vía «configuracion» (estado SIMULADO_VALIDACION) y «liga» en ledger.via_decision, con prioridad sobre "
           "el bloque del cerebro cuando éste solo mide; guardar la opinión del cerebro aparte («habría dicho…»). 2) Reescribir "
           "los textos del Taller, Inicio y Estrategias: «El cerebro solo mide: no abre, no veta ni cambia tamaños». 3) En la "
           "ficha, «Quién decidió» = regla de configuración + estado de la estrategia.",
  complejidad="baja", urgencia="proxima_fase", dependencias="Revisión de A1/A2 sobre ledger.via_decision (afecta al ledger derivado).",
  efectos_secundarios="Cambia el agrupado de Por vía (las operaciones posteriores al 03/12 dejan de contar como del cerebro).",
  pruebas_necesarias="Prueba de via_decision con decisión aprobada por estado SIMULADO_VALIDACION y bloque de cerebro que solo mide.",
  criterios_aceptacion="Ningún texto del panel dice que el cerebro decide mientras ESTADO_ACTUAL diga que solo mide; la HYPE del "
                       "03/12 aparece como «configuración».")

h(id="A3-U-003", titulo="Nadie responde «¿por qué no está operando?»: 7 días sin entradas y el panel solo dice «Todo en orden»",
  categoria="producto", severidad="P2", confianza="alta", verificacion="reproducido",
  componente="inicio.js (bloqueAtencion) · operaciones.js (Descartes) · panel.py",
  ubicacion=["panel_web/assets/js/vistas/inicio.js:211-222", "panel_web/assets/js/vistas/operaciones.js:265-300"],
  descripcion="La última entrada de la cuenta principal es del 03/12 08:14 UTC; a 10/12 lleva 7 días sin abrir nada, con "
              "«entradas permitidas», 0 bloqueos y 0 operaciones hoy. La vista que explicaba los motivos («¿Por qué no entra "
              "nada?», Mesa) se retiró en P09-T01 y no hay sustituto: la portada muestra «✓ Todo en orden · Bot activo, datos "
              "frescos y entradas permitidas». Para saber el motivo hay que ir a Operaciones → Descartes y abrir las fichas una a "
              "una (o deducirlo de Estrategias → «Qué se opera»: solo 2 estrategias, solo 10 monedas, solo a favor de BTC).",
  evidencia="/api/datos (vivo 10/12 06:22): operando=true, bloqueos=[], ops_hoy=0, posiciones=[]; /api/operaciones: última "
            "abierta 2026-12-03 08:14. Capturas del recorrido en vivo (escritorio_inicio*.png). Código: bloqueAtencion solo "
            "mira datos del bot y bloqueos. La respuesta existe en el ledger pero el panel no la agrega: GET "
            "/api/operaciones?estado=rechazada&estrategia=ruptura_4h (vivo, 10/12 12:43 UTC) da 96 propuestas rechazadas "
            "desde el 03/12, 23 en los 10 mercados del piloto: 13 por «máximo de posiciones abiertas (3)» (03/12–05/12, con "
            "3 abiertas), 8 por «stop 12,8–20,9 % fuera de límites (0,25–12 %)» (05/12–07/12) y 2 «contra el régimen de BTC»; "
            "fuera del piloto, 54 por stop y 14 por régimen en total. fuerza_4h: solo 4 propuestas desde el 03/12 (03/12 "
            "04:01, rechazadas como «solo sombra»). Es decir: desde el 05/12 el bot no entra porque las rupturas de esos "
            "mercados piden stops de más del 12 % con la volatilidad actual. Nada de eso aparece en Inicio.",
  reproduccion="Abrir Inicio en vivo y buscar por qué no hay posiciones; comparar con el agregado de motivos del ledger.",
  esperado="Una tarjeta «Sin entradas desde hace 7 d» con los motivos agregados de las propuestas descartadas (24 h / 7 d), "
           "como hacía la Mesa, y el embudo propuesta → filtro → descartada.",
  observado="«Todo en orden» y ninguna explicación agregada.",
  causa_raiz="La Mesa se retiró con la limpieza de P09-T01 sin trasladar su bloque «¿Por qué no entra nada?» a otra vista.",
  impacto_tecnico="—", impacto_operativo="Pregunta 3 sin respuesta en < 30 s; un bot que no opera por un fallo silencioso "
  "(filtro mal configurado, datos externos caídos) se vería igual de «en orden».",
  solucion="Recuperar el agregado de motivos de descarte (panel.py ya tiene los descartes en el ledger) en Inicio → Resumen: "
           "«Última entrada hace X · propuestas 24 h: N · descartadas por: régimen BTC n, mercado fuera del piloto n, …», con "
           "aviso ámbar si pasan más de K días sin entradas con entradas permitidas.",
  complejidad="media", urgencia="proxima_fase",
  pruebas_necesarias="Prueba del agregado con descartes de varios motivos; prueba de la tarjeta con 0 propuestas.",
  criterios_aceptacion="Desde Inicio se lee en < 30 s cuánto hace de la última entrada y los 3 motivos principales.")

h(id="A3-U-004", titulo="«Retrasado» nunca aparece y la franja «En vivo»/«LIVE» solo mira el latido del bot principal",
  categoria="observabilidad", severidad="P3", confianza="alta", verificacion="analisis_estatico",
  componente="app.js (pintarFranja) · marco.js (cinta) · panel.py (bot_vivo)",
  ubicacion=["panel_web/assets/js/app.js:52-80", "panel.py:60", "panel.py:1204-1205", "panel_web/assets/js/formato.js:71-77"],
  descripcion="bot_vivo es edad < 120 s y frescura() llama «retrasado» a 120–600 s, así que la rama «Retrasado» es inalcanzable: "
              "se pasa de «En vivo» a «Sin señales» sin término medio. Además la cinta dice «LIVE» siempre (también con datos "
              "de hace 10,7 días en la copia local) y la franja no refleja la agresiva, el TMI, el carry, las noticias ni el "
              "laboratorio (de 11 días el 10/12).",
  evidencia="Código citado; captura local movil_inicio.png («LIVE» con «Sin señales» y datos de hace 10,7 d).",
  reproduccion="Arrancar el panel con datos viejos (" + S + "3B_lanzar_panel_local.py) y abrir Inicio.",
  esperado="Tres estados (en vivo / retrasado / sin señales) y una cinta que diga «en directo» solo si el feed es fresco.",
  observado="Dos estados y «LIVE» fijo.", causa_raiz="Mismo umbral (120 s) en el servidor y en el cliente.",
  impacto_tecnico="—", impacto_operativo="Pérdida de una señal intermedia de alerta.",
  solucion="bot_vivo con umbral 600 s (o que el cliente use frescura() sin bot_vivo); cinta con la frescura del último evento; "
           "un punto por subsistema (agresiva, carry, noticias, laboratorio) en la franja o en el Taller.",
  complejidad="baja", urgencia="cuando_se_pueda", pruebas_necesarias="Prueba de la franja con edades 60, 300 y 900 s.",
  criterios_aceptacion="Con datos de 300 s se ve «Retrasado».")

h(id="A3-U-005", titulo="El Taller da por sanos subsistemas que no vigila (carry, TMI, noticias e inteligencia, liga, parada experimental) y una agresiva parada sale en verde",
  categoria="observabilidad", severidad="P2", confianza="alta", verificacion="analisis_estatico",
  componente="taller.py (revisar, _agresiva, _json)", ubicacion=["taller.py"],
  descripcion="El Taller (anillo de salud y «23 comprobaciones») no tiene ninguna comprobación del hilo del carry (RA-09), del "
              "TMI (09/12), de la frescura de noticias/inteligencia, del estado de la liga ni de la parada experimental. "
              "_agresiva convierte estado «apagado»/«parado» en ok («Parada a propósito»). Con 20 ok de 23, el usuario lee "
              "«el sistema está bien» aunque, por ejemplo, el TMI haya dejado de escribir.",
  evidencia="Lectura completa de taller.py; /api/taller (vivo 10/12): grupos motor/datos/proteccion/cerebro/almacen, 23 checks, "
            "ninguno de carry/tmi/noticias/liga.",
  reproduccion="GET /api/taller y listar los id de las comprobaciones.",
  esperado="Una comprobación por proceso/hilo que pinta el panel, con su frescura.", observado="Cobertura parcial.",
  causa_raiz="El Taller se diseñó el 18/11; los subsistemas posteriores (carry en el bot 29/11, liga 01/12, inteligencia 05/12, "
             "TMI 09/12) no se añadieron.",
  impacto_tecnico="Paradas silenciosas no detectadas desde el panel.", impacto_operativo="Pregunta 10 («¿qué problemas existen?») "
  "con respuesta incompleta.",
  solucion="Añadir comprobaciones: carry (panel_datos.carry.vivo y ts ≤ 3×intervalo), TMI (tmi_estado.ts), noticias "
           "(estado.json ts y fuentes en error), inteligencia (evaluacion.ts), liga (bloqueadas/caducadas), parada experimental. "
           "Agresiva parada = «aviso» salvo que agresiva_config.activo sea false. Leer con compat.leer_json.",
  complejidad="baja", urgencia="proxima_fase", pruebas_necesarias="Pruebas por comprobación con estado sano, viejo y ausente.",
  criterios_aceptacion="Parar el hilo del carry o el TMI pone el Taller en aviso en ≤ 2 revisiones.")

h(id="A3-U-006", titulo="taller._json abre los JSON con json.load(fh) (riesgo del «WinError 5» del 05/12)",
  categoria="persistencia", severidad="P3", confianza="media", verificacion="analisis_estatico",
  componente="taller.py", ubicacion=["taller.py:37-40"],
  descripcion="El 05/12 se arregló el «[WinError 5] Acceso denegado» haciendo que el panel lea con compat.leer_json (bytes y "
              "cierra antes de interpretar). taller._json sigue con json.load(fh), que mantiene abierto aprendizaje.json y "
              "panel_datos.json mientras interpreta, cada 30 s por pestaña abierta.",
  evidencia="Lectura de taller.py; CLAUDE.md (05/12) describe la causa.", reproduccion="grep -n 'json.load' taller.py",
  esperado="compat.leer_json en todas las lecturas del proceso del panel.", observado="json.load(fh).",
  causa_raiz="El arreglo del 05/12 cubrió panel.leer_json, revisiones.py e investigacion.py, no taller.py.",
  impacto_tecnico="Más probabilidad de que os.replace falle en Windows y se pierda un ciclo de guardado.",
  impacto_operativo="Aviso «error en el ciclo» esporádico.", solucion="Usar compat.leer_json en taller._json.",
  complejidad="baja", urgencia="cuando_se_pueda", pruebas_necesarias="La de tests/test_compat_reemplazar.py aplicada al taller.",
  criterios_aceptacion="Ningún json.load(fh) sobre archivos que el bot reescribe.")

h(id="A3-U-007", titulo="Historial: posiciones abiertas con la etiqueta «completada» y entradas que nunca se ejecutaron contadas como «cerrada · 0,00 $»",
  categoria="producto", severidad="P3", confianza="alta", verificacion="reproducido",
  componente="operaciones.js (ESTADOS, filaHistorial) · panel.py (filtrar_operaciones)",
  ubicacion=["panel_web/assets/js/vistas/operaciones.js:18-33", "panel_web/assets/js/vistas/operaciones.js:283-291"],
  descripcion="En Operaciones → Historial las posiciones abiertas aparecen con el chip gris «completada» (la orden de entrada se "
              "completó, pero la operación sigue abierta) y sin resultado, mezcladas con las cerradas. Las entradas que nunca se "
              "llenaron («entrada sin ejecutar») salen como «cerrada» con «0,00 $», sin tamaño ni precio, y cuentan en el KPI "
              "«Cerradas» y en el % de ganadoras.",
  evidencia="Captura escritorio_operaciones__1_Historial.png (copia local, 29/11): XMR, PAXG, kBONK, BNB «completada»; SKY 19/11 y "
            "CASHCAT 12/11 «cerrada 0,00 $». En vivo (10/12) las dos sin ejecutar siguen en las 52 cerradas.",
  reproduccion="Operaciones → Historial sin filtros.", esperado="«abierta» para las abiertas; «no ejecutada» fuera de los KPIs de cerradas.",
  observado="«completada» y «cerrada 0,00 $».", causa_raiz="El estado de la operación del ledger se pinta tal cual; el ledger cierra "
  "con pnl 0 las entradas sin fill.", impacto_tecnico="KPIs de cerradas inflados (n) y % de ganadoras sesgado a la baja.",
  impacto_operativo="Confusión sobre qué sigue abierto.", solucion="Mapear completada/parcial → «abierta»; estado derivado "
  "«no ejecutada» cuando no hay fills de entrada, excluido de los KPIs y con su propio filtro.", complejidad="baja",
  urgencia="cuando_se_pueda", pruebas_necesarias="Prueba de filtrar_operaciones con una operación sin fills de entrada.",
  criterios_aceptacion="Ninguna fila sin fills cuenta como cerrada; ninguna abierta dice «completada».")

h(id="A3-U-008", titulo="El «precio de entrada» de la lista mezcla la ampliación: XMR enseña 437,73, un precio que no cotizó en la hora de entrada",
  categoria="producto", severidad="P3", confianza="alta", verificacion="reproducido",
  componente="operaciones.js (filaHistorial) · panel.py (fila_operacion)", ubicacion=["panel_web/assets/js/vistas/operaciones.js:225-245"],
  descripcion="La fila del historial dice «0,1210 XMR a 437,73» con la fecha de apertura 26/11 17:02 (hora local). La vela de 1 h de "
              "Hyperliquid de esa hora fue 442,90–454,70. El 437,73 es la media ponderada de la entrada (0,081 a 453,35, 26/11 "
              "16:02 UTC) y la ampliación (0,04 a 406,10, 27/11 14:38 UTC). La ficha lo separa; la lista no.",
  evidencia=R + "3B_comparacion_vivo.json (cerradas_precios_dentro_de_vela_hl: XMR entrada fuera de la vela); fills en "
            "registro/ledger.jsonl de la copia (op-20261126160220-6f8b7a). Las otras 11 entradas/salidas comprobadas caen "
            "dentro de su vela de Hyperliquid.",
  reproduccion="python -I " + S + "3B_vivo_comparar.py …", esperado="«entrada 453,35 + ampliación 406,10 (media 437,73)».",
  observado="Solo la media, junto a la hora de la primera entrada.", causa_raiz="precio_medio_entrada incluye los fills de "
  "ampliación (CLAUDE.md 19/11: «fills ampliacion cuentan como entrada»).", impacto_tecnico="—",
  impacto_operativo="Al comparar con el gráfico parece un llenado imposible.", solucion="En la lista, precio de la entrada "
  "original y chip «ampliada» con la media en el título; o rotular «precio medio (con ampliación)».", complejidad="baja",
  urgencia="cuando_se_pueda", pruebas_necesarias="Prueba de fila_operacion con fills de ampliación.",
  criterios_aceptacion="La fila de una operación ampliada no muestra como entrada un precio sin rotular.")

h(id="A3-U-009", titulo="La portada no contesta lo básico: la pestaña por defecto no enseña saldo, posiciones ni resultado, y la cabecera gasta su espacio en «Variantes 1098» y «Listón t»",
  categoria="producto", severidad="P2", confianza="alta", verificacion="reproducido",
  componente="inicio.js (pestañas Resumen/Cuenta/Control, embudo) · marco.js (contadores de la cabecera)",
  ubicacion=["panel_web/assets/js/vistas/inicio.js", "panel_web/assets/js/marco.js"],
  descripcion="Al abrir el panel (Inicio → Resumen) se ve el embudo de ideas (840 ideas, 1 098 variantes, 0 aspirantes: la "
              "investigación está congelada), «Necesita tu decisión», el informe del día y la tarjeta de la agresiva. El saldo, "
              "las posiciones, el resultado y el riesgo están en la segunda pestaña («Cuenta») y en la tercera («Control»). La "
              "cabecera, visible en todas las vistas, enseña Variantes, Listón t, Abiertas y Riesgo, pero no el saldo ni el "
              "resultado. El embudo dice «En simulado» contando estrategias con activa=true en la configuración, no las que "
              "pueden abrir (2).",
  evidencia="Capturas movil_inicio.png, escritorio_inicio.png (local y vivo); tiempos de las 10 preguntas en informe_3B.md §3.",
  reproduccion="Abrir el panel.", esperado="Arriba y sin tocar nada: saldo y resultado desde la puesta a cero, posiciones "
  "abiertas con su riesgo, estado (operando / sin entradas desde X / bloqueado) y problemas activos.",
  observado="Hace falta cambiar de pestaña para las preguntas 6, 7 y 8.", causa_raiz="El rediseño del 18/11 puso en portada el "
  "embudo de investigación cuando la investigación era la actividad principal; tras congelarla (ADR-002) no se reordenó.",
  impacto_tecnico="—", impacto_operativo="Preguntas 1, 6, 7 y 8 en 10–25 s en lugar de < 5 s; información decorativa por "
  "delante de la crítica.", solucion="Resumen = tira fija «Saldo · resultado desde 28/10 · abiertas n/3 · riesgo x/3 % · "
  "última entrada hace X · problemas n» y debajo posiciones; embudo y variantes a Estrategias; cabecera con saldo y "
  "resultado en vez de Variantes/Listón.", complejidad="media", urgencia="proxima_fase",
  efectos_secundarios="Cambia la costumbre de uso; conviene mantener las pestañas.",
  pruebas_necesarias="Prueba de humo de la vista con y sin posiciones; repetir el cronometraje de las 10 preguntas.",
  criterios_aceptacion="Las preguntas 1, 6, 7 y 8 se responden sin pulsar nada en < 10 s.")

h(id="A3-U-010", titulo="Textos e instrucciones obsoletos en el panel (carry como proceso aparte, «tras el laboratorio del 22/11», «Dos hipótesis», regla «Giro», «las 25 monedas»…)",
  categoria="documentacion", severidad="P3", confianza="alta", verificacion="analisis_estatico",
  componente="carry.js · estrategias.js · agresiva.js · mas.js · objetivo.js · explicaciones.js",
  ubicacion=["panel_web/assets/js/vistas/carry.js:79-88", "panel_web/assets/js/vistas/estrategias.js:31", "panel_web/assets/js/vistas/estrategias.js:210-219",
             "panel_web/assets/js/vistas/estrategias.js:339-343", "panel_web/assets/js/vistas/agresiva.js", "panel_web/assets/js/vistas/explicaciones.js:47-58"],
  descripcion="Ejemplos: (1) carry.js manda arrancar el carry con «INICIAR.bat o python -m carry.motor», pero desde el 29/11 el "
              "carry corre en un hilo del bot y lanzar el proceso aparte compite por carry.lock; (2) «La curva aparece tras el "
              "laboratorio del 22/11» y «Aparece tras el laboratorio del domingo 22/11» (ya pasó); (3) Hipótesis prerregistradas: "
              "«Dos estrategias fijadas (17/11)» cuando hay tres (CP-A05, 29/11); (4) la agresiva menciona la regla «Giro», "
              "retirada en v4; (5) «las 25 de más volumen (mínimo 20 M$)» cuando hoy solo 9 monedas pasan el mínimo; (6) Más → "
              "«Noticias cripto» lleva a «Inteligencia de mercado» y el menú dice «Noticias e inteligencia»; (7) «Objetivo y "
              "analista» cuando el analista está retirado (P01-T06); (8) menú «Salud» → título «Taller»; (9) explicaciones de "
              "ballenas/liquidaciones como si fueran hipótesis activas (liquidaciones está apagada).",
  evidencia="Líneas citadas; /api/agresiva en vivo: universo de 9 monedas con universo_n=25 y volumen_min_usd=20e6; "
            "metaAndAssetCtxs de Hyperliquid (10/12 06:2x UTC): solo 9 monedas ≥ 20 M$ de volumen diario.",
  reproduccion="grep de los textos citados.", esperado="Textos que describen el estado vigente (ESTADO_ACTUAL.md).",
  observado="Textos de fechas pasadas.", causa_raiz="Los textos se escriben a mano en cada vista y no hay una revisión de textos "
  "al cambiar de estado (no hay prueba que compare textos con ESTADO_ACTUAL).", impacto_tecnico="—",
  impacto_operativo="Instrucciones equivocadas en caso de fallo (carry) y desconfianza en el resto de textos.",
  solucion="Corregir los textos; para el carry, «el carry corre dentro del bot: si el hilo está parado, reinicio ordenado "
           "(/aplicarconfig)»; sustituir fechas fijas por condiciones («aparece cuando el laboratorio guarde la curva»).",
  complejidad="baja", urgencia="cuando_se_pueda", pruebas_necesarias="Prueba que busque «python -m carry.motor» y fechas "
  "pasadas en panel_web.", criterios_aceptacion="Ningún texto del panel contradice ESTADO_ACTUAL.md.")

h(id="A3-U-011", titulo="Accesibilidad: contraste insuficiente en el botón de emergencia y en textos pequeños, información solo por color y objetivos táctiles de 18 px",
  categoria="producto", severidad="P3", confianza="alta", verificacion="reproducido",
  componente="app.css · estrategias.js (meses, regletas) · info.js (botón ⓘ)",
  ubicacion=["panel_web/assets/app.css:384", "panel_web/assets/app.css:693-695", "panel_web/assets/app.css:1325",
             "panel_web/assets/js/vistas/estrategias.js:275-282"],
  descripcion="Medido con Playwright (Chromium, contraste calculado sobre el color de fondo efectivo): (1) «Cerrar todas las "
              "posiciones del bot» (button.peligro-btn) blanco sobre #ff6b5e = 2,79:1 (mínimo 4,5:1 para 13,8 px); (2) casillas de "
              "«Robustez por meses» con opacidad 0,35–1 y texto de 9,6 px: 3,0–4,4:1, y el resultado del mes solo se lee por "
              "color/intensidad o en un title (inaccesible al tacto); (3) textos secundarios de las estrategias apagadas (opacidad "
              ",8): 3,97:1; (4) 78 botones ⓘ de 18×18 px y 4 de 15×15 (WCAG 2.5.8 pide 24×24 o separación equivalente). Lo "
              "demás pasa: los tokens declarados cumplen (texto-3 #7f8c99 sobre superficie = 5,59:1) y el foco es visible en los 40 "
              "primeros elementos con Tab.",
  evidencia=R + "3B_recorrido_local_movil.json y 3B_recorrido_local_escritorio.json (contraste_fallos, objetivos_pequenos, foco). "
            "El botón primario con degradado salió como falso positivo y se descartó (11,5:1 real).",
  reproduccion="node " + S + "3B_recorrido.js http://127.0.0.1:8791 <capturas> movil 1 salida.json",
  esperado="WCAG 2.2 AA: 1.4.3 (4,5:1), 1.4.1 (no solo color), 2.5.8 (24×24).", observado="Ver descripción.",
  causa_raiz="Opacidad aplicada al contenedor entero (también al texto) y rojo de marca claro con texto blanco.",
  impacto_tecnico="—", impacto_operativo="El botón de emergencia es el que menos se lee.", solucion="Texto oscuro (#06080a) en "
  "peligro-btn o rojo más oscuro; opacidad solo en el fondo de .mes (color-mix) y la cifra del mes como texto visible; "
  "área táctil de 24×24 en .info-btn con padding.", complejidad="baja", urgencia="cuando_se_pueda",
  pruebas_necesarias="Repetir el recorrido y comprobar 0 fallos de contraste en texto activo.",
  criterios_aceptacion="0 fallos de contraste en controles activos; ⓘ ≥ 24×24.")

h(id="A3-U-012", titulo="Accesibilidad: la cinta de eventos se mueve sin control de pausa en el móvil y las pestañas no siguen el patrón ARIA",
  categoria="producto", severidad="P3", confianza="alta", verificacion="analisis_estatico",
  componente="marco.js / index.html (cinta) · dom.js (pestanasVista)",
  ubicacion=["panel_web/index.html:39-40", "panel_web/assets/app.css:181", "panel_web/assets/js/dom.js:52-71"],
  descripcion="(1) La cinta «LIVE» se desplaza sola sin fin; solo se para con hover o foco (no existe en pantallas táctiles) o "
              "con «reducir movimiento». WCAG 2.2.2 (nivel A) pide un mecanismo para pausar contenido en movimiento que dura más "
              "de 5 s, que no dependa solo de hover/foco. (2) Las pestañas tienen role=tab pero no se mueven con las flechas, no "
              "tienen aria-controls ni tabindex itinerante, y llevan aria-pressed (atributo no válido en role=tab). «Reducir "
              "movimiento» sí funciona: con reducedMotion=reduce no queda ninguna animación activa (sin él: pulso-anillo y "
              "rodar).",
  evidencia="Código citado; " + R + "3B_recorrido_local_movil.json (reducir_movimiento: 0 animaciones; sin_reducir: 2).",
  reproduccion="Abrir el panel en un móvil e intentar parar la cinta.", esperado="Botón de pausa en la cinta; pestañas con el "
  "patrón APG (flechas, aria-controls, tabindex).", observado="Ver descripción.", causa_raiz="Diseño pensado para escritorio.",
  impacto_tecnico="—", impacto_operativo="Distracción constante en móvil; navegación por teclado más lenta.",
  solucion="Botón «pausar cinta» (recordado en localStorage) y patrón de pestañas del APG en pestanasVista.",
  complejidad="baja", urgencia="cuando_se_pueda", pruebas_necesarias="Prueba de teclado de pestanasVista.",
  criterios_aceptacion="La cinta se puede parar con un toque; ← → cambian de pestaña.")

h(id="A3-U-013", titulo="Las posturas «▲ COMPRA / ▼ VENTA» de la IA se muestran en grande en cada noticia aunque su acierto medido es peor que «decir siempre compra»",
  categoria="producto", severidad="P2", confianza="alta", verificacion="reproducido",
  componente="noticias.js (postura, veredicto) · inteligencia.js", ubicacion=["panel_web/assets/js/vistas/noticias.js:76-92", "panel_web/assets/js/vistas/noticias.js:116", "panel_web/assets/js/vistas/inteligencia.js (resumen, «Lo más importante ahora»)"],
  descripcion="Cada titular analizado muestra un bloque destacado «▲ COMPRA BTC · próximos 1-3 días · confianza alta», con el "
              "aviso genérico en letra pequeña al final. El marcador (otra pestaña) dice que a 24 h acierta el 40,9 % frente al "
              "59,1 % de «siempre compra» (44 casos, movimiento medio a favor −1,92 %) y a 72 h el 16,7 % frente al 91,7 % (12 "
              "casos); con confianza alta, 50 % frente a 80 %. La tarjeta no enseña nada de eso donde se lee la postura. "
              "Además, en Inteligencia → Resumen («Lo más importante ahora») cada acontecimiento lleva en negrita una "
              "recomendación imperativa de la IA: «Mantener posición larga moderada en XMR y BTC…», «considera una posición "
              "alcista de corto plazo…», en un módulo que se declara «MODO OBSERVACIÓN» y con ese marcador.",
  evidencia="/api/noticias en vivo (10/12 06:21 UTC): marcador_ia.horizontes.24h {evaluadas 44, acierto_pct 40.9, "
            "siempre_compra_pct 59.1, mov_medio_pct −1.92}; 72h {12, 16.7, 91.7}. Captura privada escritorio_noticias__0_Resumen.png "
            "(vivo, 10/12 06:32 UTC) y resultados/capturas/3B_vivo_inteligencia_resumen.png.",
  reproduccion="Noticias → Titulares y Noticias → Evaluación.", esperado="Si el marcador dice «no mejora», la postura se "
  "muestra atenuada o se oculta, con su acierto al lado («esta IA acierta el 41 % a 24 h; decir siempre compra, 59 %»).",
  observado="Postura destacada sin su historial.", causa_raiz="El marcador se añadió después (05/12) en otra pestaña y no "
  "retroalimenta la presentación.", impacto_tecnico="—",
  impacto_financiero="Ninguno hoy (nada operativo lee la postura); riesgo de que una persona opere a mano siguiendo una "
  "señal medida como peor que la referencia trivial.", impacto_operativo="Presenta como señal algo que la evidencia desmiente.",
  solucion="Mostrar el acierto del marcador junto a cada postura; atenuar u ocultar posturas mientras «no mejora a siempre "
           "compra»; renombrar «COMPRA/VENTA» a «opinión alcista/bajista de la IA».", complejidad="baja",
  urgencia="proxima_fase", dependencias="A3-I (auditoría de la IA de noticias).",
  pruebas_necesarias="Prueba de la vista con marcador favorable y desfavorable.",
  criterios_aceptacion="Ninguna postura se muestra sin su acierto medido al lado.")

h(id="A3-U-014", titulo="Horas mezcladas: cabecera y cinta en UTC, «Hoy (UTC)» en Inicio, pero historial, noticias y fichas agrupados y fechados en hora local sin decirlo",
  categoria="producto", severidad="P3", confianza="alta", verificacion="analisis_estatico",
  componente="formato.js (fecha, horaCorta) · operaciones.js (porDias) · noticias.js (dia, hora) · marco.js (reloj)",
  ubicacion=["panel_web/assets/js/formato.js", "panel_web/assets/js/vistas/operaciones.js:247-264", "panel_web/assets/js/vistas/noticias.js:35-40", "panel_web/assets/js/vistas/operaciones.js:198-205"],
  descripcion="La cabecera enseña la hora UTC; la cinta, horas UTC; Inicio, «Hoy (UTC)»; Objetivo, semanas en UTC. En cambio el "
              "historial agrupa por día LOCAL de apertura, las noticias por día local y las fichas usan hora local sin sufijo. "
              "Una operación abierta a las 23:30 UTC sale en el día siguiente del historial y no cuenta en «Hoy (UTC)» del mismo "
              "modo.",
  evidencia="Código citado; capturas con zona Europe/Madrid (cabecera 06:27 UTC frente a fichas 17:02 local de una entrada a "
            "las 16:02 UTC).", reproduccion="Comparar la hora de una ficha con el ledger.",
  esperado="Una sola zona en todo el panel (o la zona escrita junto a cada hora).", observado="Dos zonas sin rotular.",
  causa_raiz="formato.fecha usa la zona del navegador; los resúmenes del servidor usan UTC.", impacto_tecnico="—",
  impacto_operativo="Cuadrar «hoy» entre vistas es imposible cerca de medianoche.", solucion="Elegir UTC (como el bot y los "
  "límites diarios) o mostrar «hora local» con la zona; agrupar el historial por día de cierre UTC.", complejidad="baja",
  urgencia="cuando_se_pueda", pruebas_necesarias="Prueba de formato con TZ distinta de UTC.",
  criterios_aceptacion="Todas las horas llevan zona o comparten la misma.")

h(id="A3-U-015", titulo="Con datos viejos, las tarjetas siguen diciendo «Entradas: Permitidas», «Hoy +0,65 $» y el informe se fecha hoy",
  categoria="observabilidad", severidad="P3", confianza="alta", verificacion="reproducido",
  componente="inicio.js (resumen, informeDia) · panel.py (informe del objetivo)", ubicacion=["panel_web/assets/js/vistas/inicio.js:200-222"],
  descripcion="Con la foto del 29/11 servida el 10/12, el aviso rojo «El bot no da señales (10,7 d)» es claro, pero debajo las "
              "tarjetas siguen con «Entradas: Permitidas», «Operaciones hoy 0 de 12», «Hoy (UTC) +0,65 $» y «Stop desconocido» "
              "en cada posición, y el «Informe del día» enlaza «Ver el informe completo (10/12, 07:23)» aunque se calculó sobre "
              "datos de hace 10 días.", evidencia="Capturas movil_inicio.png y movil_inicio__1_Cuenta_4_.png (copia local).",
  reproduccion=S + "3B_lanzar_panel_local.py con la copia del 29/11.", esperado="Cifras atenuadas y rotuladas «último dato del "
  "29/11 13:40» cuando el bot no da señales.", observado="Cifras normales.", causa_raiz="Solo la franja y el bloque de atención "
  "miran la frescura.", impacto_tecnico="—", impacto_operativo="Estado aparentemente sano bajo un aviso de parada.",
  solucion="Clase «obsoleto» global (atenúa y añade la hora del dato) cuando bot_vivo es false; el informe con la fecha de los "
  "datos, no la del cálculo.", complejidad="baja", urgencia="cuando_se_pueda", pruebas_necesarias="Prueba con datos viejos.",
  criterios_aceptacion="Con el bot parado ninguna tarjeta dice «Permitidas» sin rotular.")

h(id="A3-U-016", titulo="Desbordamiento horizontal en el móvil en Sistema → Componentes y Agresiva → Cerradas",
  categoria="producto", severidad="P3", confianza="alta", verificacion="reproducido",
  componente="sistema.js · agresiva.js · app.css", ubicacion=["panel_web/assets/js/vistas/sistema.js", "panel_web/assets/js/vistas/agresiva.js"],
  descripcion="Con el perfil iPhone 13 (390 px), el documento mide 398 px en Sistema → Componentes y 413 px en Agresiva → "
              "Cerradas: aparece desplazamiento horizontal de página (WCAG 1.4.10 Reflow).",
  evidencia=R + "3B_recorrido_local_movil.json (ancho_doc 398 y 413 con ancho_vista 390).", reproduccion="Recorrido móvil.",
  esperado="ancho_doc = 390.", observado="398 / 413.", causa_raiz="Tablas o textos monoespaciados sin min-width:0 / overflow.",
  impacto_tecnico="—", impacto_operativo="Lectura incómoda en el móvil.", solucion="overflow-x:auto en el contenedor de la tabla "
  "y word-break en identificadores.", complejidad="baja", urgencia="cuando_se_pueda", pruebas_necesarias="Comprobación de "
  "ancho en el recorrido móvil.", criterios_aceptacion="Ninguna vista supera el ancho de la ventana.")

h(id="A3-U-017", titulo="(Seguridad, para A2) El freno de contraseñas cuenta por IP y detrás del túnel todas las peticiones son 127.0.0.1: 10 fallos de cualquiera bloquean a todos",
  categoria="seguridad", severidad="P3", confianza="alta", verificacion="analisis_estatico", componente="panel.py (_autorizado)",
  ubicacion=["panel.py:1301", "panel.py:1336-1351"],
  descripcion="fallos_auth se indexa por self.client_address[0]. Con Cloudflare Tunnel el cliente siempre es 127.0.0.1, así que "
              "cuando Roberto ponga PANEL_PASSWORD (pendiente), 10 contraseñas incorrectas de cualquiera en 5 min devolverán 429 "
              "a todo el mundo, Roberto incluido. Hoy no aplica porque no hay contraseña (tunel_sin_clave: el panel en vivo se lee "
              "sin autenticación, ya documentado como pendiente).",
  evidencia="Código citado.", reproduccion="Con PANEL_PASSWORD puesto, 10 peticiones con contraseña mala por el túnel.",
  esperado="Freno por IP real del cliente (Cf-Connecting-Ip, solo si la petición viene del túnel) o por cuenta.",
  observado="Freno global.", causa_raiz="Se diseñó pensando en acceso directo por red.", impacto_tecnico="Denegación de servicio "
  "trivial del panel remoto.", impacto_operativo="Roberto podría quedarse sin panel remoto 5 min de cada 5.",
  impacto_financiero="Ninguno directo.", solucion="Usar Cf-Connecting-Ip cuando la petición llega por el túnel (y solo entonces); "
  "mantener 127.0.0.1 para lo local.", complejidad="baja", urgencia="antes_de_real",
  efectos_secundarios="Cf-Connecting-Ip se puede falsificar si el puerto no está solo detrás del túnel; el panel escucha en "
  "127.0.0.1, así que es aceptable.", pruebas_necesarias="Prueba del freno con dos IP de túnel distintas.",
  criterios_aceptacion="Los fallos de una IP no bloquean a otra.")

h(id="A3-U-018", titulo="Las vistas que se repintan solas (agresiva 15/30 s, liga 60 s, carry 30 s) cierran lo que el usuario había desplegado",
  categoria="producto", severidad="P3", confianza="alta", verificacion="reproducido",
  componente="agresiva.js · liga.js · carry.js · estrategias.js", ubicacion=["panel_web/assets/js/vistas/agresiva.js", "panel_web/assets/js/vistas/liga.js:219-232",
                                                            "panel_web/assets/js/vistas/carry.js:133-146"],
  descripcion="Estas vistas sustituyen todo su DOM en cada sondeo. Los <details> desplegados («Clasificación completa», «Por qué "
              "no entra cada moneda», fichas de cerradas de la agresiva) vuelven a plegarse y se pierde la posición de lectura. "
              "Noticias sí lo evita (no recarga si hay un análisis abierto o un filtro); Sistema conserva la zona del Taller.",
  evidencia="Lectura del código (reemplazar(raiz, …cuerpo(...)) en cada intervalo) y prueba en el panel en vivo (10/12 "
  "12:37–12:43 UTC, solo GET) con " + S + "3B_desplegables.js → " + R + "3B_desplegables_vivo.json: tras abrir todos los "
  "<details> visibles y esperar, Agresiva 1 → 0 abiertos (40 s), Liga 3 → 1 (70 s; los 3 nodos fueron sustituidos), "
  "Estrategias 1 → 0 (40 s; se repinta al llegar /api/datos).", reproduccion="Desplegar «Clasificación "
  "completa» en la Liga y esperar 60 s.", esperado="Repintar solo las cifras o conservar el estado de los desplegables.",
  observado="Se pliega.", causa_raiz="Patrón «repintar todo» sin estado de interfaz.", impacto_tecnico="—",
  impacto_operativo="Leer una tabla larga se interrumpe.", solucion="Guardar los ids abiertos y restaurarlos (como noticias.js) "
  "o no recargar mientras haya un desplegable abierto.", complejidad="baja", urgencia="cuando_se_pueda",
  pruebas_necesarias="Prueba de Playwright: abrir, esperar un ciclo, comprobar open.", criterios_aceptacion="Un desplegable "
  "abierto sigue abierto tras el repintado.")

h(id="A3-U-019", titulo="El gráfico del saldo dibuja una caída vertical y «▼ −0,00 $» en rojo cuando el saldo no ha cambiado",
  categoria="producto", severidad="P2", confianza="alta", verificacion="reproducido",
  componente="inicio.js (serie del saldo) · grafico.js (graficoLinea, autoescala)",
  ubicacion=["panel_web/assets/js/vistas/inicio.js:48-54", "panel_web/assets/js/grafico.js:20-32"],
  descripcion="En Inicio → Cuenta, con el periodo 1D, la línea del saldo es plana y al final cae en vertical hasta el borde "
              "inferior del gráfico, con «▼ −0,00 $ ▼ −0,00 % en 24 h» en rojo. El saldo no se ha movido: no hay posiciones "
              "abiertas ni cierres en 24 h. Es el gráfico más visible de la cuenta y sugiere una pérdida brusca que no existe.",
  evidencia="Panel en vivo 10/12/2026 06:30 UTC y otra vez a las 12:41 UTC (captura resultados/capturas/3B_vivo_inicio_cuenta.png). /api/datos: "
            "historial_saldo de 24 h = 277 puntos, todos 268.9832 (redondeados a 4 decimales en el servidor); saldo actual "
            "268.98317… sin redondear. inicio.js:48-54 añade el saldo sin redondear al final de la serie; graficoLinea "
            "autoescala el eje a [mín, máx] en cuanto la diferencia supera 1e-9, así que 0,00003 $ ocupa toda la altura.",
  reproduccion="Abrir Inicio → Cuenta → 1D con la cuenta sin posiciones abiertas (o pasar a graficoLinea una serie constante "
               "con el último punto 3e-5 más bajo).",
  esperado="Línea plana, variación «0,00 $» en gris.", observado="Caída vertical y cifra negativa en rojo.",
  causa_raiz="Dos fuentes con distinta precisión en la misma serie (historial redondeado + saldo vivo sin redondear) y una "
             "autoescala sin rango mínimo; el color se decide por el signo, no por la magnitud.",
  impacto_tecnico="—", impacto_operativo="Señal visual falsa de pérdida en la portada de la cuenta.",
  solucion="1) Redondear el saldo vivo igual que el historial antes de añadirlo. 2) Rango mínimo del eje (p. ej. ±0,5 % del "
           "valor o ±1 $). 3) Tratar |Δ| < 0,005 $ como cero (gris, sin flecha).", complejidad="baja", urgencia="proxima_fase",
  pruebas_necesarias="Prueba de graficoLinea con serie constante y con ruido de 1e-5; prueba de la tarjeta con Δ = −0,00003.",
  criterios_aceptacion="Con el saldo sin cambios, la línea es plana y la variación sale «0,00 $» sin color.")

h(id="A3-U-020", titulo="«Riesgo informativo 81 (crítico)» en rojo con 0 acontecimientos críticos: el índice crece con el número de noticias, no con su gravedad",
  categoria="producto", severidad="P3", confianza="alta", verificacion="reproducido",
  componente="inteligencia.js (resumen, KPI) · inteligencia.py (riesgo_informativo)",
  ubicacion=["panel_web/assets/js/vistas/inteligencia.js:290-306", "inteligencia.py:1298"],
  descripcion="La primera cifra de Noticias e inteligencia es «81 riesgo informativo (crítico)» en rojo; al lado, «0 críticos». "
              "La fórmula (100 × (1 − Π(1 − peso)) sobre los acontecimientos activos) se acerca a 100 cuantos más acontecimientos "
              "haya, aunque ninguno sea grave: con 200 activos, satura. El propio texto dice que no está calibrada, pero se pinta "
              "como alarma.",
  evidencia="Panel en vivo 10/12/2026 06:32 UTC: KPI 81 (crítico), 0 críticos, 9 altos, 78 en verificación, «Ver los 200 "
            "acontecimientos activos». Captura resultados/capturas/3B_vivo_inteligencia_resumen.png.",
  reproduccion="Abrir Noticias e inteligencia → Resumen.", esperado="Un índice que no suba solo por volumen, o sin color de "
  "alarma mientras no esté calibrado.", observado="Rojo «crítico» permanente con un día normal de noticias.",
  causa_raiz="Combinación «o probabilística» de pesos no calibrados sobre un conjunto que crece; el umbral de color se aplica "
             "sin calibrar.", impacto_tecnico="—", impacto_operativo="Fatiga de alarma: el rojo deja de significar algo.",
  solucion="Mostrar el índice en gris con «sin calibrar» hasta que Evaluación lo valide; o usar el máximo/los 3 mayores en vez "
           "del producto sobre todos; o normalizar por número de acontecimientos.", complejidad="baja", urgencia="cuando_se_pueda",
  dependencias="A3 parte IA (inteligencia).", pruebas_necesarias="Prueba con 200 acontecimientos de peso bajo: el índice no "
  "llega a «crítico».", criterios_aceptacion="Sin acontecimientos críticos, el resumen no enseña nivel «crítico».")

h(id="A3-U-021", titulo="Formato numérico mezclado: decimales con punto y «USD» en unos textos, con coma y «$» en otros",
  categoria="producto", severidad="P3", confianza="alta", verificacion="reproducido",
  componente="veredicto.py (informe del día) · taller.py (textos de comprobaciones) · feed", 
  ubicacion=["veredicto.py:325", "taller.py:138", "taller.py:255"],
  descripcion="En la misma pantalla de Inicio aparecen «268,98 $» y «Media +0.145 R; resultado neto +36.98 USD» (informe del "
              "día); el Taller dice «hace 10.9 días» y «Ciclo típico 7.5 s» junto a «320 GB libres»; la cinta, «(-0.0406%/h)». "
              "Los textos hechos en el servidor con f-strings no pasan por el formateador del panel (formato.js).",
  evidencia="Capturas en vivo de Inicio → Resumen y Salud → Taller (10/12 06:30–06:32 UTC); código citado.",
  reproduccion="Abrir Inicio y Salud.", esperado="Coma decimal y «$» en todo el panel (es-ES).", observado="Mezcla.",
  causa_raiz="Textos de presentación generados en Python sin un formateador común.", impacto_tecnico="—",
  impacto_operativo="Lectura más lenta; «36.98» y «36,98» parecen cifras distintas.",
  solucion="Que el servidor envíe números y el panel los formatee, o un formateador es-ES único en Python para los textos.",
  complejidad="baja", urgencia="cuando_se_pueda", pruebas_necesarias="Búsqueda de patrones «\\d\\.\\d» en los textos de /api.",
  criterios_aceptacion="Ningún texto visible usa punto decimal.")

h(id="A3-U-022", titulo="Descartes: 3 329 «operaciones» rechazadas sin el motivo en la lista; las de estrategias apagadas se mezclan con los rechazos de verdad",
  categoria="producto", severidad="P3", confianza="alta", verificacion="reproducido",
  componente="operaciones.js (modo descartes) · panel.py (filtrar_operaciones)",
  ubicacion=["panel_web/assets/js/vistas/operaciones.js:269", "panel_web/assets/js/vistas/operaciones.js:300-306"],
  descripcion="La pestaña Descartes lista 15 por página de 3 329 «en total», con la etiqueta «15 operaciones», todas «rechazada»; "
              "el motivo solo está dentro de cada ficha. La gran mayoría son propuestas de estrategias apagadas o archivadas "
              "(momentum_4h, funding_1h, ruptura_1h) que se rechazan por diseño, mezcladas con los pocos rechazos de las dos "
              "estrategias que operan. Para saber por qué no se abrió nada en una semana hay que abrir fichas una a una.",
  evidencia="Captura en vivo escritorio_operaciones__2_Descartes.png (10/12 06:31 UTC): «Página 1 de 222 · 3329 en total», "
            "11 de 15 de momentum_4h y 4 de *_1h; la cinta muestra el motivo («estrategia apagada: se sigue en sombra») que la "
            "lista no enseña.", reproduccion="Operaciones → Descartes.",
  esperado="Motivo resumido en cada fila y filtro por defecto «solo estrategias que pueden operar», con contador de motivos.",
  observado="Lista indiferenciada.", causa_raiz="Reutiliza la lista de operaciones con estado=rechazada; no hay agregación por "
  "motivo.", impacto_tecnico="—", impacto_operativo="La pregunta 3 («¿por qué no opera?») no se puede responder aquí en < 30 s.",
  solucion="Fila con el motivo corto; filtro «operables / sombra»; arriba, «motivos de las últimas 24 h / 7 días» agrupados "
           "(lo hacía la Mesa retirada). Ver A3-U-003.", complejidad="baja", urgencia="proxima_fase",
  dependencias="A3-U-003.", pruebas_necesarias="Prueba de la vista con rechazos de estrategias operables y apagadas.",
  criterios_aceptacion="En la primera pantalla se ve cuántas propuestas de estrategias operables se rechazaron y por qué.")

# Fuentes consultadas de verdad (ver informe_3B.md §9; las de w3.org y FreqUI se leyeron por resumen de búsqueda porque
# la red de la auditoría no resolvía esos dominios).
WCAG_CT = "https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html"
WCAG_TS = "https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum"
WCAG_PSH = "https://www.w3.org/WAI/WCAG22/Understanding/pause-stop-hide"
APG_TABS = "https://www.w3.org/WAI/ARIA/apg/patterns/tabs/"
GRAFANA = "https://grafana.com/docs/grafana/latest/visualizations/dashboards/build-dashboards/best-practices/"
FREQUI = "https://gitcode.com/GitHub_Trending/fr/freqtrade/blob/develop/docs/freq-ui.md (espejo de docs/freq-ui.md de Freqtrade)"
PW_EMU = "https://playwright.dev/docs/emulation"
PW_ROUTE = "https://playwright.dev/docs/api/class-route"
EST = "ESTADO_ACTUAL.md (manual vigente del proyecto)"
FUENTES = {
    "A3-U-001": [GRAFANA, PW_ROUTE], "A3-U-002": [EST, "CLAUDE.md"], "A3-U-003": [FREQUI, GRAFANA, EST],
    "A3-U-004": [GRAFANA], "A3-U-005": [GRAFANA], "A3-U-006": ["CLAUDE.md («[WinError 5] Acceso denegado…», 05/12/2026)"], "A3-U-017": ["CLAUDE.md (Pendientes 0: túnel sin contraseña)"], "A3-U-007": [PW_ROUTE], "A3-U-008": [PW_ROUTE],
    "A3-U-009": [FREQUI, GRAFANA, PW_EMU], "A3-U-010": [EST, "CLAUDE.md"], "A3-U-011": [WCAG_CT, WCAG_TS],
    "A3-U-012": [WCAG_PSH, APG_TABS], "A3-U-013": [PW_ROUTE], "A3-U-014": [GRAFANA], "A3-U-015": [GRAFANA],
    "A3-U-016": [PW_EMU], "A3-U-018": [GRAFANA], "A3-U-019": [GRAFANA, PW_ROUTE], "A3-U-020": [GRAFANA],
    "A3-U-021": [PW_ROUTE], "A3-U-022": [FREQUI, PW_ROUTE],
}
for _d in H:
    _d["fuentes"] = list(FUENTES.get(_d["id"], []))

if __name__ == "__main__":
    with open(sys.argv[1], "w", encoding="utf-8") as fh:
        for d in H:
            fh.write(json.dumps(d, ensure_ascii=False) + "\n")
    print(len(H), "hallazgos")
