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
  ubicacion=["panel.py:334-347", "panel.py:350-371", "panel.py:916-938", "panel_web/assets/js/vistas/operaciones.js:283-291",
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
  observado="Historial suma TODO el ledger (desde el 23/10, antes de la puesta a cero del 28/10); Por vía cuenta n sin las "
            "desconocidas y Inicio con ellas; el informe excluye 3 operaciones sin valor de R.",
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
  categoria="producto", severidad="P2", confianza="media", verificacion="evidencia_parcial",
  componente="inicio.js (bloqueAtencion) · operaciones.js (Descartes) · panel.py",
  ubicacion=["panel_web/assets/js/vistas/inicio.js:211-222", "panel_web/assets/js/vistas/operaciones.js:265-300"],
  descripcion="La última entrada de la cuenta principal es del 03/12 08:14 UTC; a 10/12 lleva 7 días sin abrir nada, con "
              "«entradas permitidas», 0 bloqueos y 0 operaciones hoy. La vista que explicaba los motivos («¿Por qué no entra "
              "nada?», Mesa) se retiró en P09-T01 y no hay sustituto: la portada muestra «✓ Todo en orden · Bot activo, datos "
              "frescos y entradas permitidas». Para saber el motivo hay que ir a Operaciones → Descartes y abrir las fichas una a "
              "una (o deducirlo de Estrategias → «Qué se opera»: solo 2 estrategias, solo 10 monedas, solo a favor de BTC).",
  evidencia="/api/datos (vivo 10/12 06:22): operando=true, bloqueos=[], ops_hoy=0, posiciones=[]; /api/operaciones: última "
            "abierta 2026-12-03 08:14. Capturas del recorrido en vivo (escritorio_inicio*.png). Código: bloqueAtencion solo "
            "mira datos del bot y bloqueos.",
  reproduccion="Abrir Inicio en vivo y buscar por qué no hay posiciones.",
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
  componente="taller.py", ubicacion=["taller.py (_json)"],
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

if __name__ == "__main__":
    with open(sys.argv[1], "w", encoding="utf-8") as fh:
        for d in H:
            fh.write(json.dumps(d, ensure_ascii=False) + "\n")
    print(len(H), "hallazgos")
