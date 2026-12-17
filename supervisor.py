"""Mapa de hilos y procesos del bot (P09-T04). Solo describe: quién es el dueño de cada tarea, cada cuánto corre, con
qué candado, cómo se para y dónde se ve su salud. Una prueba (tests/test_supervisor.py) recorre el código y exige que
TODO threading.Thread esté aquí, y que ningún módulo archivado arranque hilos.

PC y VPS no deben competir: el candado de instancia (instancia.BloqueoInstancia) impide dos bots en la MISMA carpeta y
cuenta, pero no entre máquinas. Antes de arrancar en el VPS hay que parar el del PC (despliegue/parar_windows.ps1 o
preparar_migracion.ps1); el laboratorio y la investigación usan *.lock en su carpeta y systemd en el VPS.
"""
HILOS = {
    # archivo: [(función o nombre, dueño, frecuencia, candado, cómo se para, salud)]
    "bot.py": [
        ("seleccion_ballenas", "bot", "cada refrescar_ballenas_horas", "solo uno a la vez (_hilo_seleccion vivo)",
         "daemon: muere con el bot", "sistema: ballenas"),
        ("_vigilar_cuelgue", "bot", "continuo", "—", "bot.parar (Event)", "sistema: ciclo"),
        ("latido_externo", "bot", "cada 5 min", "—", "daemon", "sistema: latido_externo"),
    ],
    "archivo.py": [("_fotos", "archivo", "por ciclo", "solo una a la vez", "daemon", "registro de libro (archivo)")],
    "carry/motor.py": [("carry", "carry", "carry.intervalo_s", "carry.lock + bot.parar",
                        "parar (Event); bot.apagar espera hasta 30 s a que termine la pasada (HiloCarry.detener)",
                        "carry_estado.json")],
    "contexto_externo.py": [("_leer", "contexto_externo", "cada pocos minutos", "solo una lectura a la vez", "daemon",
                             "contexto_externo.resumen")],
    "motor.py": [("_descargar", "motor", "al arrancar / monedas nuevas", "lote", "daemon", "sistema: motor"),
                 ("_funding_hist", "motor", "por hora", "solo uno a la vez", "daemon", "sistema: funding")],
    "notificaciones.py": [("_enviar_en_fondo", "telegram", "cola de avisos", "cola", "daemon", "avisos")],
    "panel.py": [("latido_panel", "panel", "cada pocos s", "—", "daemon", "panel_latido.json"),
                 ("bucle_veredicto", "panel", "cada 10 min", "—", "daemon", "veredicto (solo archiva)"),
                 ("bucle_noticias", "panel", "cada noticias.intervalo_min (5 min por defecto)", "—", "daemon",
                  "registro/noticias/estado.json → fuentes (panel → Noticias → Fuentes)")],
}

PROCESOS = {
    "laboratorio_semanal.py": "domingos ≥ 04:00 (agenda del bot) · laboratorio.lock · ficha experimentos.laboratorio_semanal",
    "investigacion.py": "CONGELADA (ADR-002, experimentos.investigacion_nocturna) · investigacion.lock",
    "agresiva/motor.py": "proceso aparte (bot-ballenas-agresiva.service / lanzador): Roberto la mantiene (ADR-003)",
    "agresiva/tmi/motor.py": "proceso aparte desde el 17/12/2026 (bot-ballenas-tmi.service / vigilar_tmi.ps1) · tmi.lock",
    "panel.py": "proceso aparte; el bot lo relanza si deja de dar señales (como mucho cada 10 min)",
}

# Módulos retirados o archivados: no pueden arrancar hilos ni procesos. calendario_macro.py sigue usándose como librería
# de datos (inteligencia, proceso del panel, solo informa; F3-03, A3-I-015).
ARCHIVADOS = ("cartera_funding.py", "analista_ia.py", "coinglass.py", "calendario_macro.py")
