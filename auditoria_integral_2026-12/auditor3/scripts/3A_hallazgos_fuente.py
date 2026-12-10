"""Fuente de hallazgos_3A.jsonl (auditor 3, parte 3A). Ejecutar: python 3A_hallazgos_fuente.py
Escribe ../hallazgos_3A.jsonl. Solo genera texto: no toca el bot."""
import json
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(os.path.dirname(AQUI), "hallazgos_3A.jsonl")

OWASP = "https://genai.owasp.org/llmrisk/llm01-prompt-injection/ (OWASP LLM01:2025; página NO descargada: host fuera de la red de la sesión; contenido según resúmenes de https://www.hackerone.com/blog/owasp-top-10-llms-2025-how-genai-risks-are-evolving)"
GPTOSS = "https://arxiv.org/pdf/2508.10925 (OpenAI, tarjeta de gpt-oss-120b y gpt-oss-20b, 05/08/2025; resumen del buscador)"
LOPEZLIRA = "https://arxiv.org/abs/2304.07619 (Lopez-Lira y Tang, 2023; resumen del buscador)"
PURGA = "https://en.wikipedia.org/wiki/Purged_cross-validation (López de Prado 2018, cap. 7; fuente secundaria)"
GNEITING = "https://apps.dtic.mil/sti/pdfs/ADA459827.pdf (Gneiting y Raftery, JASA 2007; resumen del buscador)"

H = []


def h(**k):
    base = {"auditor": "A3", "fuentes": []}
    base.update(k)
    H.append(base)


h(id="A3-I-001",
  titulo="El laboratorio semanal falla con AttributeError (Memoria.valorar retirado) y el modelo del cerebro caduca el 13/12/2026 sin relevo",
  categoria="validacion", severidad="P1", confianza="alta", verificacion="reproducido",
  componente="laboratorio.con_aprendizaje / aprendizaje.Memoria / cerebro_vivo (caducidad) / agenda del bot",
  ubicacion=["laboratorio.py:878-890", "laboratorio.py:1556-1567", "aprendizaje.py (commit 88f5d76, P01-T08: valorar retirado)",
             "cerebro_vivo.py (MAX_DIAS_MODELO 14)", "cerebro_modelo.json (generado 2026-11-29T08:53:33)", "bot.py:1700-1800 (agenda)"],
  descripcion=("laboratorio.con_aprendizaje() llama a Memoria.valorar(), que P01-T08 (commit 88f5d76, 30/11/2026) eliminó al reducir la "
               "memoria al probador. La llamada (l.1567) no está protegida por try y se ejecuta siempre que aprendizaje.activo sea true "
               "(lo es en config.json del repositorio y en el panel en vivo). Por tanto, cualquier laboratorio lanzado después del 30/11 "
               "aborta con AttributeError al evaluar la primera estrategia con operaciones. Sin laboratorio no se regenera "
               "cerebro_modelo.json (caduca a los 14 días: 13/12/2026 08:53 UTC); después el cerebro se abstendrá en TODO y se pierde la "
               "única medición en sombra de su valor. Tampoco se renuevan los veredictos de estrategias (lo juzga 1A)."),
  evidencia=("scripts/3A_lab_con_aprendizaje.py -> resultados/3A_lab_con_aprendizaje.txt: 'EXCEPCION AttributeError: 'Memoria' object has "
             "no attribute 'valorar'' en laboratorio.py:888; Memoria_tiene_valorar=false; aprendizaje.activo=true. En vivo (GET /api/laboratorio "
             "y /api/taller, 09/12/2026): el último laboratorio es lab-20261129T030001Z y el Taller dice 'Último resultado hace 10,1 días' "
             "(el del domingo 06/12 no produjo resultado). registro/laboratorio_semanal.jsonl del repositorio termina el 29/11. "
             "grep: ninguna prueba en tests/ menciona con_aprendizaje."),
  reproduccion=("En una copia privada: python auditoria_integral_2026-12/auditor3/scripts/3A_lab_con_aprendizaje.py (construye 40 "
                "operaciones sintéticas y llama a laboratorio.con_aprendizaje('ruptura_4h', ...))."),
  esperado="El laboratorio semanal termina, regenera estrategia_elegida.json y cerebro_modelo.json y la agenda reintenta si falla.",
  observado=("AttributeError inmediato; en vivo ningún laboratorio desde el 29/11; el cerebro vigente caduca el 13/12 08:53 UTC. "
             "No se ha visto el log del 06/12 (no está en el repositorio ni en el panel): que la causa en vivo sea esta es muy "
             "probable pero no está confirmado con el log."),
  causa_raiz=("Retirada de una API (Memoria.valorar) sin buscar todos sus llamantes; con_aprendizaje no tiene prueba y el laboratorio "
              "solo se ejecuta los domingos, así que el fallo no aparece en la suite. Agravante: la agenda decide si ya corrió por el "
              "mtime de registro/laboratorio_semanal.jsonl, que laboratorio_semanal.py escribe también cuando el laboratorio sale con "
              "error, y no reintenta hasta el domingo siguiente."),
  impacto_tecnico=("Validación semanal parada; cerebro_modelo.json y veredictos congelados al 29/11; desde el 13/12 cerebro_vivo devuelve "
                   "abstención (estado sin modelo) en cada propuesta."),
  impacto_financiero="Ninguno directo hoy (el cerebro solo mide desde P01-T02); se pierde evidencia, no dinero.",
  impacto_operativo=("Se pierde la medición del cerebro en vivo y la renovación de veredictos y del listón; el panel sigue mostrando "
                     "resultados de hace semanas sin alarma explícita."),
  solucion=("Sustituir con_aprendizaje por una función que use lo que hoy hace el probador (o eliminar el bloque 'val_ap' si ya no "
            "aporta), proteger la llamada para que un fallo en un bloque informativo no aborte el laboratorio, añadir una prueba que "
            "ejecute el laboratorio con datos sintéticos mínimos y hacer que la agenda reintente cuando el último código no sea 0. "
            "Relanzar el laboratorio antes del 13/12."),
  alternativas="Poner aprendizaje.activo=false como parche temporal (deja de construir 'todos' y no llama a con_aprendizaje).",
  efectos_secundarios="Cambia la huella de código del laboratorio (esperado).",
  dependencias="Coordinar con 1A (validación) y 2A/2S (agenda y pruebas).",
  complejidad="baja", urgencia="inmediata",
  pruebas_necesarias="Prueba de humo del laboratorio con 2 monedas sintéticas y aprendizaje.activo=true; prueba de la agenda con código != 0.",
  criterios_aceptacion=("python -m unittest pasa con la nueva prueba; un laboratorio manual termina con código 0 y renueva "
                        "cerebro_modelo.json con generado posterior al 09/12."),
  fuentes=["laboratorio.py", "aprendizaje.py", "git show 88f5d76", "GET https://bot.kreatyalabs.com/api/laboratorio (09/12/2026)"])

h(id="A3-I-002",
  titulo="El cerebro no tiene valor demostrado: en vivo las propuestas que rechaza rinden más que las que acepta y su predicción no ordena resultados",
  categoria="ia", severidad="P2", confianza="media", verificacion="evidencia_parcial",
  componente="cerebro_vivo / aprendizaje.Memoria.probador / laboratorio.evaluar_cerebro",
  ubicacion=["cerebro_vivo.py:150-213", "aprendizaje.py (probador)", "laboratorio.py:757-860", "cerebro_modelo.json"],
  descripcion=("Desde P01-T02 el cerebro solo mide, así que no decide nada. Su valor no está demostrado: en la foto del repositorio "
               "(aprendizaje.json, 29/11) y en vivo (09/12) las propuestas rechazadas rinden más que las aceptadas. La predicción no "
               "tiene correlación de rango con el resultado y su error cuadrático es mayor que el de predecir la media constante. En el "
               "laboratorio del 29/11 su veredicto es no_supera. Además, las comparaciones del probador mezclan operaciones reales con "
               "sombras modeladas y no controlan la mezcla de estrategias (el modelo da +0,10 R a momentum y −0,14 R a funding_4h), así "
               "que 'aceptadas frente a rechazadas' está confundido."),
  evidencia=("resultados/3A_cerebro_vivo.json (script scripts/3A_cerebro_vivo.py sobre aprendizaje.json del repositorio): aceptadas n=36, "
             "+0,307 R; rechazadas n=103, +0,617 R; diferencia −0,31 R, IC95 bootstrap [−0,75, +0,13]; Spearman(pred, R) = −0,0145 con "
             "n=139; MSE de la predicción 1,82 frente a 1,43 de la media constante; 27 días distintos. Panel en vivo (/api/datos, "
             "09/12): aceptadas n=49, +0,111 R, 49 % ganadoras; rechazadas n=140, +0,465 R, 66,4 %; abstenciones n=7, −0,327 R. "
             "Laboratorio 29/11 (estrategia_elegida.json): todas las candidatas −0,02 R fuera de muestra (n=3833); cerebro_con_todo "
             "+0,05 R (t 1,33, n=1017) fuera de muestra y +0,093 R (t 1,9, n=567) en el holdout; solo HL +0,036 / +0,006. La t es por "
             "operación con operaciones solapadas; estado no_supera."),
  reproduccion="python auditoria_integral_2026-12/auditor3/scripts/3A_cerebro_vivo.py (lee aprendizaje.json en solo lectura).",
  esperado="Un filtro que se presenta como 'cerebro' debería separar ganadoras de perdedoras fuera de muestra, por días y por estrategia.",
  observado="Sin separación; signo contrario al esperado, aunque con un IC que incluye el 0 (inconcluyente, 27 días).",
  causa_raiz=("Rasgos genéricos (tendencia, impulso, volatilidad, funding, flujo, base) con una relación muy débil con el R de "
              "estrategias ya filtradas por sus propias reglas; modelo lineal sin término por régimen; muestra en vivo pequeña y "
              "correlacionada."),
  impacto_tecnico="El 'cerebro' consume trabajo de mantenimiento (huella, caducidad, rasgos externos) sin aportar señal medible.",
  impacto_financiero="Ninguno hoy (no decide). Si volviera a decidir sin nueva validación, rechazaría las operaciones que más rinden (estimación con IC amplio).",
  impacto_operativo="Riesgo de que alguien lo reactive leyendo textos obsoletos que dicen que decide (ver A3-I-011).",
  solucion=("Mantenerlo solo como medición y definir una evaluación prospectiva prerregistrada (ver informe_3A.md, sección B) "
            "estratificada por estrategia y agrupada por días, separando operaciones reales de sombras modeladas. Retirarlo si no "
            "pasa el criterio fijado de antemano."),
  alternativas="Retirarlo ya del runtime (menos piezas en la huella) y conservar solo el estudio del laboratorio.",
  efectos_secundarios="Ninguno sobre la operativa.", dependencias="A3-I-001 (sin laboratorio caduca el 13/12).",
  complejidad="media", urgencia="proxima_fase",
  pruebas_necesarias="Script de evaluación con bootstrap por días y estratificación por estrategia.",
  criterios_aceptacion="Informe automático con IC por días y por estrategia, y regla de retirada aplicada sin intervención manual.",
  fuentes=["aprendizaje.json", "estrategia_elegida.json", "GET https://bot.kreatyalabs.com/api/datos (09/12/2026)"])

h(id="A3-I-003",
  titulo="El modelo del cerebro que se despliega se reentrena con todo, holdout incluido, y aprende que 'faltan datos' equivale a +0,28 R",
  categoria="validacion", severidad="P3", confianza="alta", verificacion="analisis_estatico",
  componente="laboratorio.evaluar_cerebro / cerebro.Modelo",
  ubicacion=["laboratorio.py:843-850", "cerebro.py (_vector: indicador de falta)", "cerebro_modelo.json (pesos)", "cerebro_vivo.py:185-187"],
  descripcion=("Tras validar las variantes, el laboratorio reentrena el modelo final con TODAS las candidatas del universo elegido, "
               "incluidas las del holdout (l.847-848). Las cifras de fuera de muestra y del holdout son del procedimiento, no de los "
               "coeficientes que se despliegan; la única prueba independiente de esos coeficientes es la medición en vivo. Además, el "
               "indicador de 'falta' de cada rasgo externo recibe un peso positivo (+0,0694 cada uno, +0,278 R si faltan los cuatro): "
               "la ausencia de datos se aprende como señal favorable, seguramente por un efecto de periodo (los tramos sin datos "
               "externos son los más antiguos). cerebro_vivo lo neutraliza absteniéndose cuando faltan externos."),
  evidencia="cerebro_modelo.json: pesos de falta de dif_funding8h, flujo1, flujo6 y base_pct = 0,0694; bias −0,037; laboratorio.py:847 entrena con base_ent completo.",
  reproduccion="Leer laboratorio.py:843-850 y los pesos de cerebro_modelo.json.",
  esperado="Holdout sellado también para el modelo desplegado, o al menos declararlo; tratar la ausencia de datos sin aprender un efecto de periodo.",
  observado="Holdout usado en el ajuste final; peso positivo de la ausencia.",
  causa_raiz="Práctica habitual de 'reajustar con todo' sin tener en cuenta que el holdout del proyecto debe seguir independiente; imputación con indicador sin control temporal.",
  impacto_tecnico="Las cifras del laboratorio sobrestiman lo que se sabe de los coeficientes desplegados.",
  impacto_financiero="Ninguno hoy.", impacto_operativo="Ninguno hoy; relevante si el cerebro volviera a decidir.",
  solucion="Excluir el holdout del ajuste final (o reservar un periodo posterior) y quitar los indicadores de falta o entrenar solo con el tramo con datos externos.",
  alternativas="Documentar en estrategia_elegida.json que el modelo desplegado incluye el holdout.",
  efectos_secundarios="Cambia el modelo y la huella del cerebro.", dependencias="A3-I-001.",
  complejidad="baja", urgencia="cuando_se_pueda",
  pruebas_necesarias="Prueba de que entrenado_hasta < inicio del holdout.", criterios_aceptacion="El modelo desplegado no contiene operaciones del holdout.",
  fuentes=["laboratorio.py", "cerebro_modelo.json", PURGA])

h(id="A3-I-004",
  titulo="La evaluación de inteligencia y el marcador de la IA de noticias se declaran 'concluyentes' con 30 casos correlacionados, y ambos rinden por debajo de la línea base ingenua",
  categoria="observabilidad", severidad="P2", confianza="media", verificacion="evidencia_parcial",
  componente="inteligencia.evaluar / noticias_ia.marcador / vista Noticias e inteligencia",
  ubicacion=["inteligencia.py (evaluar: concluyente = n >= 30)", "noticias_ia.py (marcador)", "panel_web/assets/js/vistas/inteligencia.js"],
  descripcion=("Los dos evaluadores marcan 'concluyente' en cuanto hay 30 predicciones, sin tener en cuenta que muchas salen del mismo "
               "acontecimiento y de muy pocos días (la inteligencia funciona desde el 05/12/2026), ni que comparten horizonte y "
               "movimiento de mercado. Con los datos en vivo, ninguno supera a la línea base ingenua de 'siempre alcista' o 'siempre "
               "compra'. El panel puede presentar como 'concluyente' una evaluación que, por días efectivos, no lo es."),
  evidencia=("GET /api/inteligencia y /api/noticias (09/12/2026). Posturas de la IA: a 24 h, n=35, 45,7 % de aciertos frente a 51,4 % de "
             "'siempre compra'; a 72 h, n=6, 0 %. Evaluación de inteligencia: en su horizonte, n=101, 45,5 % frente a 54,5 %; a 4 h, 40,2 % "
             "frente a 70,1 %; a 24 h, n=77, 39 % frente a 70,1 %; 'concluyente: true'. Anomalías de datos del bot: 31,2 %."),
  reproduccion="GET a /api/inteligencia y /api/noticias en el panel (solo lectura); leer inteligencia.evaluar y noticias_ia.marcador.",
  esperado="'Concluyente' solo con un mínimo de días o acontecimientos independientes (por ejemplo, ≥ 30 días distintos) y con IC por bloques.",
  observado="'Concluyente' con n ≥ 30 predicciones de 4-5 días.",
  causa_raiz="Contar predicciones en vez de unidades independientes; no hay bootstrap por bloques.",
  impacto_tecnico="Métrica de calidad engañosa.", impacto_financiero="Ninguno directo (las noticias no deciden); riesgo de decisiones manuales de Roberto basadas en una lectura 'concluyente'.",
  impacto_operativo="Puede dar por buena o por mala la IA de noticias antes de tiempo.",
  solucion="Agrupar por acontecimiento y día, exigir ≥ 30 días distintos, y mostrar IC por bloques y la diferencia frente a la línea base con su IC.",
  alternativas="Mostrar solo 'acumulando (n días)' hasta llegar al mínimo.",
  efectos_secundarios="Ninguno.", dependencias="Ninguna.", complejidad="baja", urgencia="proxima_fase",
  pruebas_necesarias="Prueba de evaluar con 40 predicciones del mismo día: debe salir no concluyente.",
  criterios_aceptacion="concluyente=false mientras haya menos de N días distintos; IC por bloques visible.",
  fuentes=["GET https://bot.kreatyalabs.com/api/inteligencia (09/12/2026)", "GET https://bot.kreatyalabs.com/api/noticias (09/12/2026)", LOPEZLIRA, GNEITING])

h(id="A3-I-005",
  titulo="Puntuaciones heurísticas sin calibrar se presentan como 'crítico': riesgo informativo saturado en 85 y alerta crítica por un titular de opinión con una sola fuente",
  categoria="ia", severidad="P2", confianza="media", verificacion="evidencia_parcial",
  componente="inteligencia.puntuar / inteligencia.contexto_riesgo / inteligencia.alertas_de",
  ubicacion=["inteligencia.py (puntuar, CRITERIOS)", "inteligencia.py (contexto_riesgo: 1-∏(1-w))", "inteligencia.py (alertas_de)"],
  descripcion=("Las 7 puntuaciones son reglas de criterio sin calibrar (lo dice el propio INFORME.md), pero se presentan en escalas 0-100 "
               "con etiquetas 'alto/crítico'. contexto_riesgo combina los acontecimientos activos con una OR probabilística "
               "(1 − ∏(1 − w)); con más de mil acontecimientos activos el valor tiende al máximo aunque ninguno sea crítico. El "
               "impacto mezcla una previa heurística con la 'intensidad' que da el LLM, así que un texto (o una inyección) puede "
               "subirlo. Resultado: alertas críticas para ruido."),
  evidencia=("GET /api/inteligencia (09/12/2026): riesgo_informativo 85, 'crítico', con 1 224 acontecimientos activos y la lista "
             "'criticos' vacía; alerta crítica con impacto 85 para el titular 'Analysts split on bitcoin outlook…', con una sola fuente."),
  reproduccion="GET /api/inteligencia; leer inteligencia.contexto_riesgo y puntuar.",
  esperado="Escalas descritas como heurísticas, sin etiqueta 'crítico' mientras no estén calibradas; agregación que no sature con el número de acontecimientos; nada crítico con una sola fuente N2/N3.",
  observado="Saturación y alerta crítica sobre opinión.",
  causa_raiz="Agregación noisy-OR de pesos que no son probabilidades, y umbrales fijados a criterio.",
  impacto_tecnico="Alarmas con poca información (riesgo de fatiga de alertas).",
  impacto_financiero="Ninguno directo; posible influencia en decisiones manuales.",
  impacto_operativo="Si se activa Telegram para inteligencia (hoy apagado por defecto), llegarían avisos críticos falsos.",
  solucion="Usar el máximo o la media de los k acontecimientos más fuertes y de fuentes independientes; exigir ≥ 2 fuentes, o 1 N1, para 'crítico'; renombrar las escalas como 'puntuación heurística'.",
  alternativas="Ocultar el riesgo agregado hasta calibrarlo con la evaluación.",
  efectos_secundarios="Menos alertas.", dependencias="A3-I-004.", complejidad="baja", urgencia="proxima_fase",
  pruebas_necesarias="Prueba con 1 000 acontecimientos de impacto 30: el riesgo agregado no debe ser crítico.",
  criterios_aceptacion="Ningún 'crítico' sin un acontecimiento crítico con fuentes independientes.",
  fuentes=["GET https://bot.kreatyalabs.com/api/inteligencia (09/12/2026)", "inteligencia_mercado/INFORME.md"])

h(id="A3-I-006",
  titulo="Defensa contra inyección de prompts débil en la entrada: la marca 'sospechosa' no detecta 6 de 8 frases típicas y la lectura rápida no la envía a la IA",
  categoria="seguridad", severidad="P3", confianza="alta", verificacion="reproducido",
  componente="noticias.sospechosa / noticias_ia.peticion / noticias_ia.peticion_informe",
  ubicacion=["noticias.py (_INYECCION, sospechosa)", "noticias_ia.py (peticion: no incluye 'sospechosa')", "noticias_ia.py (INSTRUCCIONES)"],
  descripcion=("El texto público de los RSS va al LLM. La única defensa de entrada es una expresión regular: no detecta variantes "
               "simples (en otros idiomas, con homoglifos, sin palabras clave). Además, el comentario de noticias.py dice que la IA "
               "recibe la marca, pero peticion() de la lectura rápida no la envía (solo peticion_informe lo hace), aunque las "
               "marcadas se excluyen de la lectura rápida. La defensa real es la de salida: listas cerradas para sesgo, importancia y "
               "postura, sin herramientas ni acceso a órdenes, y una salida que solo informa. Lo que una inyección sí puede hacer: "
               "cambiar textos, posturas y la 'intensidad' que alimenta la puntuación de impacto y las alertas (A3-I-005)."),
  evidencia="resultados/3A_defensas_noticias.json: 6 de 8 frases de inyección sin marca (incluida una con homoglifo cirílico).",
  reproduccion="python auditoria_integral_2026-12/auditor3/scripts/3A_defensas_noticias.py",
  esperado="Considerar todo el texto externo como no fiable (OWASP LLM01) y que nada derivado del LLM pueda elevar alertas sin una comprobación determinista.",
  observado="Regex fácil de esquivar; la intensidad del LLM influye en el impacto.",
  causa_raiz="Confianza en una lista de patrones para un problema que no se resuelve con patrones.",
  impacto_tecnico="Contenido manipulado visible en el panel y en las alertas.", impacto_financiero="Ninguno directo (aislamiento comprobado).",
  impacto_operativo="Posible desinformación al propietario.",
  solucion="Mantener la regex solo como señal; delimitar el texto externo (etiquetas y escapado), no dejar que la intensidad del LLM sola suba a 'crítico', y añadir pruebas con un corpus de inyecciones.",
  alternativas="Desactivar la intensidad del LLM en el impacto.",
  efectos_secundarios="Ninguno.", dependencias="A3-I-005.", complejidad="baja", urgencia="cuando_se_pueda",
  pruebas_necesarias="Corpus de 20 inyecciones; comprobar que ninguna altera alertas.",
  criterios_aceptacion="Ninguna alerta crítica derivada solo de un texto con instrucciones.",
  fuentes=[OWASP])

h(id="A3-I-007",
  titulo="El filtro del prólogo XML (DOCTYPE/ENTITY) se esquiva con un comentario que contiene '<x'",
  categoria="seguridad", severidad="P3", confianza="alta", verificacion="reproducido",
  componente="noticias._prologo_peligroso / noticias.parsear",
  ubicacion=["noticias.py (_prologo_peligroso, _entidades_html, parsear)"],
  descripcion=("La comprobación busca DOCTYPE/ENTITY antes del primer elemento, pero un comentario previo que contiene '<x' hace que "
               "el prólogo se corte antes de tiempo: el DOCTYPE posterior pasa y una entidad interna de una letra se expande. "
               "Mitigación existente: expat 2.9.0 corta la expansión exponencial (billion laughs), ElementTree no resuelve entidades "
               "externas, _entidades_html neutraliza nombres de 2 o más letras y solo se descargan hosts de la lista blanca."),
  evidencia="resultados/3A_defensas_noticias.json (caso doctype_tras_comentario: aceptado y entidad expandida; exponencial bloqueada por expat).",
  reproduccion="python auditoria_integral_2026-12/auditor3/scripts/3A_defensas_noticias.py",
  esperado="Rechazar cualquier DOCTYPE en todo el documento, o usar defusedxml.", observado="Bypass reproducido.",
  causa_raiz="Detección del prólogo con búsqueda de texto en vez de con el parser.",
  impacto_tecnico="Bajo (las mitigaciones de expat y de la lista blanca contienen el daño).", impacto_financiero="Ninguno.",
  impacto_operativo="Ninguno hoy.", solucion="Usar defusedxml (forbid_dtd=True) o rechazar '<!DOCTYPE' en cualquier posición.",
  alternativas="Quitar los comentarios antes de comprobar.", efectos_secundarios="Ninguno.", dependencias="Ninguna.",
  complejidad="baja", urgencia="cuando_se_pueda", pruebas_necesarias="Caso del script como prueba.",
  criterios_aceptacion="El caso doctype_tras_comentario se rechaza.",
  fuentes=["https://docs.python.org/3.12/library/xml.html (resumen del buscador)", "https://pypi.org/project/defusedxml/ (resumen del buscador)"])

h(id="A3-I-008",
  titulo="id_noticia ignora la query: dos noticias distintas con la misma ruta se toman por duplicadas",
  categoria="datos", severidad="P3", confianza="media", verificacion="reproducido",
  componente="noticias.id_noticia", ubicacion=["noticias.py (id_noticia)"],
  descripcion=("El id es sha256(host sin www + path sin query). Las URL que solo se distinguen por la query (?p=123, ?id=…) "
               "colisionan y la segunda se descarta como repetida. Esto se ha reproducido con URL sintéticas; no se ha comprobado "
               "con qué frecuencia pasa en las fuentes reales."),
  evidencia="resultados/3A_defensas_noticias.json: '/?p=1' y '/?p=2' dan el mismo id.",
  reproduccion="python auditoria_integral_2026-12/auditor3/scripts/3A_defensas_noticias.py",
  esperado="Conservar los parámetros que identifican (por ejemplo, p o id) y quitar solo los de seguimiento (utm_*).",
  observado="Colisión.", causa_raiz="Normalización demasiado agresiva para deduplicar entre feeds.",
  impacto_tecnico="Pérdida silenciosa de titulares.", impacto_financiero="Ninguno.", impacto_operativo="Cobertura incompleta.",
  solucion="Quitar solo los parámetros utm_*, fbclid y similares.", alternativas="Usar el guid del feed si existe.",
  efectos_secundarios="Puede aumentar duplicados entre fuentes.", dependencias="Ninguna.", complejidad="baja",
  urgencia="cuando_se_pueda", pruebas_necesarias="Prueba con ?p=1/?p=2 y con utm_source.",
  criterios_aceptacion="Ids distintos para ?p=1/?p=2 e iguales con y sin utm_source.", fuentes=[])

h(id="A3-I-009",
  titulo="Falsos positivos en la detección de monedas de los titulares (stellar, avalanche, Pepe, 'sui generis', NEAR)",
  categoria="datos", severidad="P3", confianza="alta", verificacion="reproducido",
  componente="noticias.monedas_en / inteligencia (agrupación y contexto)", ubicacion=["noticias.py (monedas_en, NOMBRES)"],
  descripcion=("Palabras corrientes se asignan a monedas: 'stellar' → XLM, 'avalanche' → AVAX, 'Pepe' → PEPE, 'sui generis' → SUI y "
               "'NEAR' en mayúsculas → NEAR. Esto afecta a los filtros 'tus monedas' y 'piloto', a 'Lo que hizo el precio' y a la "
               "agrupación de acontecimientos y el contexto de mercado que se envía a la IA."),
  evidencia="resultados/3A_defensas_noticias.json (casos monedas_en).",
  reproduccion="python auditoria_integral_2026-12/auditor3/scripts/3A_defensas_noticias.py",
  esperado="Palabras ambiguas solo con contexto cripto (por ejemplo, 'Stellar (XLM)' o el ticker con $).", observado="Asignación directa.",
  causa_raiz="Diccionario de nombres sin desambiguación.", impacto_tecnico="Etiquetas y agrupaciones erróneas.",
  impacto_financiero="Ninguno.", impacto_operativo="Ruido en filtros y alertas.",
  solucion="Lista de nombres ambiguos que exigen ticker o contexto cripto cerca.", alternativas="Dejar que solo la IA asigne monedas, validado con la lista del universo.",
  efectos_secundarios="Algún falso negativo.", dependencias="Ninguna.", complejidad="baja", urgencia="cuando_se_pueda",
  pruebas_necesarias="Los 5 casos del script como prueba.", criterios_aceptacion="Ninguno de los 5 casos asigna moneda.", fuentes=[])

h(id="A3-I-010",
  titulo="Tres fuentes de noticias no funcionan en vivo (dos de ellas nunca han funcionado) y el 73 % de lo recibido viene de una sola fuente de nivel 3",
  categoria="datos", severidad="P3", confianza="alta", verificacion="evidencia_parcial",
  componente="noticias.FUENTES / noticias.descargar", ubicacion=["noticias.py (FUENTES)"],
  descripcion=("En la pestaña Fuentes en vivo: cointelegraph_es responde HTTP 410 y nunca ha funcionado; bitcoinmagazine y "
               "google_seguridad dan 'redirección fuera de la lista blanca' (google_seguridad, nunca). De las 150 noticias recientes, "
               "109 son de diariobitcoin (N3, temprana). La cobertura está sesgada hacia una sola fuente no primaria."),
  evidencia="GET /api/noticias e /api/inteligencia (09/12/2026), estado de las fuentes y recuento por fuente.",
  reproduccion="GET /api/noticias (pestaña Fuentes).",
  esperado="Las fuentes de la lista funcionan o se retiran; hay un aviso cuando una fuente falla de forma persistente.",
  observado="Fallos permanentes y concentración en una fuente N3.",
  causa_raiz="Las URL se comprobaron con búsquedas web, sin descargarlas (lo dice CLAUDE.md), y no hay una alarma de fuente muerta.",
  impacto_tecnico="Menos diversidad; dependencia de una fuente N3.", impacto_financiero="Ninguno.", impacto_operativo="La inteligencia ve el mundo a través de diariobitcoin.",
  solucion="Corregir o retirar las 3 fuentes; avisar en el Taller cuando una fuente lleve más de 24 h fallando; limitar el peso de una sola fuente.",
  alternativas="Añadir redirecciones conocidas a la lista blanca, tras comprobarlas.", efectos_secundarios="Ninguno.", dependencias="Ninguna.",
  complejidad="baja", urgencia="cuando_se_pueda", pruebas_necesarias="Comprobación de las fuentes en el PC.",
  criterios_aceptacion="0 fuentes con fallo permanente; ninguna fuente aporta más del 40 %.", fuentes=["GET https://bot.kreatyalabs.com/api/noticias (09/12/2026)"])

h(id="A3-I-011",
  titulo="Textos del panel, CLAUDE.md, comentarios y claves de configuración siguen diciendo que el cerebro decide (y que las ballenas operan)",
  categoria="documentacion", severidad="P3", confianza="alta", verificacion="analisis_estatico",
  componente="taller.py / vistas/estrategias.js / bot.py / CLAUDE.md / config.json",
  ubicacion=["taller.py:271", "panel_web/assets/js/vistas/estrategias.js:149", "bot.py:307", "CLAUDE.md (Estado a 19/11 y Cambios del 19/11)",
             "config.json: cerebro.decide, cerebro.exploracion_simulado, exploracion_amplia.activa, aprendizaje.*",
             "ballenas.py:1-23 (docstring: veto y señal)", "mercado.py:1-18 (docstring: señal de liquidaciones)"],
  descripcion=("Desde P01-T02, P01-T03 y P01-T08 el cerebro, la memoria y las ballenas solo miden. Sin embargo, el Taller dice 'El "
               "cerebro es el modelo que decide qué propuestas se operan', la vista de Estrategias dice 'Es el único que decide qué "
               "propuestas se operan' y bot.py:307 dice 'ÚNICO que decide'. CLAUDE.md (marcado como histórico) mantiene 'Cerebro: "
               "único que decide' y 'Ballenas operan en simulado'. Siguen en la configuración claves sin efecto con valores que "
               "sugieren lo contrario (cerebro.decide=true, exploracion_simulado=['4h'], exploracion_amplia.activa=true y los "
               "parámetros de vecinos de aprendizaje). El manual vigente (ESTADO_ACTUAL.md) sí es correcto."),
  evidencia="grep de las líneas citadas; procesar_candidatas (bot.py:912-1150) solo guarda plan['cerebro'] con solo_mide=True.",
  reproduccion="grep -n 'decide qué propuestas' taller.py panel_web/assets/js/vistas/estrategias.js",
  esperado="Los textos de cara al usuario describen lo que hace el código.", observado="Describen el diseño anterior.",
  causa_raiz="Los ADR cambiaron la jerarquía de decisión sin barrer textos ni claves de configuración.",
  impacto_tecnico="Ninguno.", impacto_financiero="Ninguno.",
  impacto_operativo="El propietario o un futuro asistente pueden creer que cambiar cerebro.decide tiene efecto, o que el cerebro filtra operaciones.",
  solucion="Corregir los textos; marcar en configuracion.DEFECTOS las claves como obsoletas y avisar en --validar-config si están presentes.",
  alternativas="Retirar las claves con migración.", efectos_secundarios="Ninguno.", dependencias="Ninguna.", complejidad="baja",
  urgencia="cuando_se_pueda", pruebas_necesarias="Prueba que busque 'único que decide' en textos del panel.",
  criterios_aceptacion="Ningún texto del panel atribuye decisión al cerebro.", fuentes=["ESTADO_ACTUAL.md"])

h(id="A3-I-012",
  titulo="contexto_externo.no_coincide nunca se limpia: una discrepancia de precio puntual queda marcada hasta reiniciar",
  categoria="observabilidad", severidad="P3", confianza="alta", verificacion="analisis_estatico",
  componente="contexto_externo.ContextoExterno", ubicacion=["contexto_externo.py:149", "contexto_externo.py:205", "contexto_externo.py:327"],
  descripcion="Cuando el precio de Binance o Bybit se desvía de Hyperliquid se anota en no_coincide, pero no se borra cuando vuelve a cuadrar. Solo informa (estado 'no_coinciden'), sin efecto en decisiones.",
  evidencia="No hay ningún 'del' ni ninguna reasignación de no_coincide fuera de __init__ (grep).", reproduccion="grep -n no_coincide *.py",
  esperado="Quitar la marca al leer de nuevo un precio coherente.", observado="Marca permanente.", causa_raiz="Olvido.",
  impacto_tecnico="Estado engañoso.", impacto_financiero="Ninguno.", impacto_operativo="Falso aviso en el panel.",
  solucion="self.no_coincide.pop((lec.nombre, m), None) cuando el precio cuadra.", alternativas="Guardar la hora y caducar.",
  efectos_secundarios="Ninguno.", dependencias="Ninguna.", complejidad="baja", urgencia="cuando_se_pueda",
  pruebas_necesarias="Prueba unitaria: desviación seguida de lectura normal.", criterios_aceptacion="La marca desaparece.", fuentes=[])

h(id="A3-I-013",
  titulo="La prueba 'solo noticias_ia habla con Groq' no mira los subpaquetes ni el proceso de la agresiva",
  categoria="pruebas", severidad="P3", confianza="alta", verificacion="analisis_estatico",
  componente="tests/test_sin_analista_ia.py", ubicacion=["tests/test_sin_analista_ia.py:12-36"],
  descripcion=("test_solo_noticias_ia_habla_con_groq solo recorre los .py de la raíz, y RUNTIME no incluye agresiva/motor.py, "
               "agresiva/tmi/* ni carry/*, que también corren en producción. Hoy no hay ninguna llamada a Groq fuera de "
               "noticias_ia.py (comprobado con grep en todo el repositorio: solo analista_ia.py, archivado, y un docstring de "
               "agresiva/tmi/analista.py), pero la prueba no lo garantizaría en el futuro."),
  evidencia="Lectura de la prueba; grep -rniE 'groq|api.groq.com|GROQ_API_KEY' --include=*.py.",
  reproduccion="Añadir una llamada a api.groq.com en agresiva/x.py: la prueba sigue pasando.",
  esperado="Recorrer todos los .py del repositorio (os.walk), salvo tests y auditorías.", observado="Solo la raíz.",
  causa_raiz="La prueba se escribió antes de los subpaquetes.", impacto_tecnico="Barrera incompleta.", impacto_financiero="Ninguno.",
  impacto_operativo="Ninguno hoy.", solucion="os.walk con exclusiones explícitas.", alternativas="Lista de paquetes de runtime.",
  efectos_secundarios="Ninguno.", dependencias="Ninguna.", complejidad="baja", urgencia="cuando_se_pueda",
  pruebas_necesarias="La propia prueba ampliada.", criterios_aceptacion="Una llamada plantada en un subpaquete hace fallar la prueba.", fuentes=[])

h(id="A3-I-014",
  titulo="El funding entra dos veces en los rasgos del cerebro (funding8h y dif_funding8h comparten la misma media de HL)",
  categoria="ia", severidad="P3", confianza="media", verificacion="analisis_estatico",
  componente="mercado_unificado.rasgos", ubicacion=["mercado_unificado.py (funding8h, dif_funding8h)"],
  descripcion="funding8h = −sg·fh y dif_funding8h = −sg·(fh − fe) comparten fh, y la misma media alimenta el filtro funding_max_en_contra_pct. Hay colinealidad en el ridge y la evidencia del funding se cuenta en el filtro y en el modelo. Sin efecto hoy (el cerebro no decide).",
  evidencia="Lectura de mercado_unificado.py; pesos fund +0,0862 y dif −0,0103 en cerebro_modelo.json.", reproduccion="Leer mercado_unificado.py.",
  esperado="Rasgos ortogonales (por ejemplo, fe y fh por separado) o documentar la colinealidad.", observado="Colinealidad.",
  causa_raiz="Diseño de rasgos.", impacto_tecnico="Coeficientes inestables.", impacto_financiero="Ninguno.", impacto_operativo="Ninguno.",
  solucion="Sustituir dif_funding8h por fe (funding externo) o eliminarlo.", alternativas="Documentarlo.",
  efectos_secundarios="Cambia VERSION_RASGOS y la huella.", dependencias="A3-I-002.", complejidad="baja", urgencia="cuando_se_pueda",
  pruebas_necesarias="Ninguna nueva.", criterios_aceptacion="Correlación entre rasgos < 0,7 en los datos del laboratorio.", fuentes=[])

h(id="A3-I-015",
  titulo="calendario_macro está 'archivado' pero lo usa inteligencia en el proceso del panel, y sus datos se agotan (último FOMC el 09/12/2026) sin aviso",
  categoria="datos", severidad="P3", confianza="alta", verificacion="reproducido",
  componente="calendario_macro / inteligencia.catalizadores / supervisor.ARCHIVADOS",
  ubicacion=["calendario_macro.py:7-9", "calendario_macro.json", "inteligencia.py:857-873", "inteligencia.py:1411", "supervisor.py:39",
             "tests/test_sin_macro_coinglass_liquidaciones.py:18-25"],
  descripcion=("P01-T07 retiró macro del runtime y del panel, y supervisor.ARCHIVADOS incluye calendario_macro.py, pero inteligencia.py "
               "(que corre en el proceso del panel) lo importa y sirve el calendario en /api/inteligencia; la prueba solo busca el "
               "texto en panel.py. El docstring dice 'Hoy SOLO lo usa la investigación'. Además, calendario_macro.json termina: "
               "FOMC el 09/12/2026 y CPI el 13/01/2027. Desde hoy no hay próximas reuniones de la Fed y, desde el 14/01/2027, "
               "ninguna cita; catalizadores() devuelve [] sin decir que faltan datos."),
  evidencia="Script en línea: fomc 71 fechas, la última 2026-12-09; cpi 95, la última 2027-01-13. grep de importaciones.",
  reproduccion="python -c \"import json;d=json.load(open('calendario_macro.json'));print(max(e['fecha'] for e in d['fomc']))\"",
  esperado="Coherencia entre política y uso; aviso cuando el calendario no cubre los próximos 30 días.", observado="Uso no declarado y caducidad silenciosa.",
  causa_raiz="Datos copiados a mano sin fecha de caducidad; inteligencia se añadió después de P01-T07.",
  impacto_tecnico="Calendario vacío presentado como 'sin citas'.", impacto_financiero="Ninguno.", impacto_operativo="Información macro incompleta.",
  solucion="Añadir las fechas de 2027 desde federalreserve.gov y bls.gov, hacer que catalizadores devuelva 'calendario sin datos' cuando no cubra el horizonte y actualizar la política y la prueba.",
  alternativas="Retirar el calendario de inteligencia.", efectos_secundarios="Ninguno.", dependencias="Ninguna.", complejidad="baja",
  urgencia="cuando_se_pueda", pruebas_necesarias="Prueba de cobertura del calendario a 60 días.",
  criterios_aceptacion="El panel avisa cuando el calendario no cubre el horizonte.", fuentes=["calendario_macro.json"])

h(id="A3-I-016",
  titulo="La salida del LLM de noticias se valida solo en la forma: las cifras, los tickers y los 'hechos' de los informes no se cotejan",
  categoria="ia", severidad="P3", confianza="media", verificacion="analisis_estatico",
  componente="noticias_ia.validar / noticias_ia.validar_informe", ubicacion=["noticias_ia.py (validar, validar_informe)"],
  descripcion=("Las listas cerradas cubren sesgo, importancia, postura y confianza, pero 'monedas' y 'postura_moneda' aceptan cualquier "
               "ticker [A-Z0-9]{2,10}, los apartados del informe son texto libre (con cifras) y los 'hechos' solo comprueban que la "
               "referencia F1..Fn exista, no que la fuente diga eso. El analista archivado tenía verificar_dato; noticias_ia no tiene "
               "nada equivalente. No se ha medido la tasa de cifras inventadas (necesitaría contrastar cada informe con sus fuentes)."),
  evidencia="Lectura de validar y validar_informe.", reproduccion="Leer noticias_ia.py.",
  esperado="Tickers dentro del universo conocido; las cifras citadas aparecen en el texto de la fuente o en el contexto de mercado enviado.",
  observado="Solo validación de forma.", causa_raiz="Diseño orientado a la forma JSON.",
  impacto_tecnico="Posibles alucinaciones mostradas como análisis.", impacto_financiero="Ninguno directo.",
  impacto_operativo="Desinformación posible en decisiones manuales.",
  solucion="Restringir los tickers al universo de Hyperliquid; comprobar que cada número de 'claves' y 'hechos' aparece en la fuente citada o en el contexto, y marcar 'sin verificar' si no.",
  alternativas="Mostrar solo el titular traducido y la postura.", efectos_secundarios="Más texto marcado.", dependencias="Ninguna.",
  complejidad="media", urgencia="cuando_se_pueda", pruebas_necesarias="Respuesta simulada con un ticker inventado y una cifra ausente.",
  criterios_aceptacion="Ticker inventado rechazado y cifra ausente marcada.", fuentes=[OWASP, GPTOSS])

h(id="A3-I-017",
  titulo="Los topes diarios de la IA se agotan a media mañana (UTC): a partir de entonces no hay análisis profundos",
  categoria="ia", severidad="P3", confianza="media", verificacion="evidencia_parcial",
  componente="noticias_ia (topes por modelo y max_informes_dia)", ubicacion=["noticias_ia.py", "configuracion.py:197-201"],
  descripcion=("Lo observado el 09/12/2026 a las 10:50 UTC: 40 de 40 informes del día gastados y el modelo 120b con 177 714 de 180 000 "
               "unidades. Lo que pase el resto del día UTC no recibe informe profundo y la lectura rápida pasa al modelo de reserva "
               "(20b). La cobertura de la IA queda sesgada hacia las primeras horas UTC y la calidad varía según el modelo, sin que "
               "la evaluación lo separe."),
  evidencia="GET /api/inteligencia y /api/noticias (ia_estado), 09/12/2026 10:50 UTC.", reproduccion="GET /api/noticias → ia_estado.",
  esperado="Presupuesto repartido a lo largo del día y evaluación separada por modelo.", observado="Agotamiento por la mañana.",
  causa_raiz="Cola sin reparto horario; el umbral de informe es muy permisivo con 1 224 acontecimientos activos.",
  impacto_tecnico="Cobertura desigual.", impacto_financiero="Ninguno (plan gratuito).", impacto_operativo="Los acontecimientos de la tarde pasan sin análisis.",
  solucion="Cupo por franja horaria; subir umbral_informe; evaluar por modelo.", alternativas="Plan de pago.",
  efectos_secundarios="Menos informes por la mañana.", dependencias="A3-I-005.", complejidad="baja", urgencia="cuando_se_pueda",
  pruebas_necesarias="Simulación de un día con la cola real.", criterios_aceptacion="Informes disponibles en las 24 h.",
  fuentes=["GET https://bot.kreatyalabs.com/api/noticias (09/12/2026)"])

with open(SALIDA, "w", encoding="utf-8") as fh:
    for x in H:
        fh.write(json.dumps(x, ensure_ascii=False) + "\n")
print(len(H), "hallazgos ->", SALIDA)
