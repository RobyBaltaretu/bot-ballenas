# Avance parcial 2B (notas de trabajo, se sobrescribe)
- Copia privada: <scratchpad>/aud/2B/repo (sin .git ni datos pesados).
- Batería: relanzada (el primer intento falló por /usr/bin/time inexistente).
- promocion.py: leído entero (695 líneas). Notas: huella no incluye versiones de dependencias (SDK); aprobar() exige apta_revision antes de real_habilitado; vigente() falla cerrado si huella mal formada o registro corrupto.
## Avance 2 (19:20 UTC)
- Batería: 1511 pruebas OK en 100,7 s (104 s reloj), Python 3.13, copia privada. Log en resultados/2B_bateria_completa.log.
- Cobertura: lanzada (coverage 7.18 en carpeta privada).
- Leídos enteros: promocion.py, estados_estrategia.py, configuracion.py, config_panel.py, liga.py, notificaciones.py, observabilidad.py, alertas.py, supervisor.py; panel.py líneas 1-120, 660-980, 1180-1759 (seguridad).
- Hallazgos candidatos: (1) panel sin validación de Host -> DNS rebinding permite comandos locales; (2) panel en vivo sin autenticación (tunel_sin_clave) y sin HSTS, token del panel público; (3) Telegram: _llamar no comprueba ok -> fallos silenciosos y componente 'correcto'; (4) alertas.CATALOGO: solo 'parada_experimental' se emite; sumidero nunca cae al log; (5) config_panel.restaurar revierte bloques fuera de lista blanca sin listarlos; (6) bloqueo por fuerza bruta compartido por IP 127.0.0.1 (túnel) -> DoS del panel con clave.

## Avance 3 (reanudación tras compactación)
- Batería completa: 1511 OK (100,7 s). Cobertura con coverage.py (concurrency=thread): 77 % total; copia en 2B_cobertura_report.txt.
- Leídos enteros: liga.py, feed.py, comprobar.py, diagnostico.py, informe.py, manual.py, revisiones.py, carry/* (6 archivos).
- Candidatos nuevos: carry (funding con marca actual; comisiones de igualación fuera; congeladas sin resolución;
  bot.apagar no espera al hilo del carry y os._exit puede cortar entre papel_spot.json y papel_carry.json),
  liga (eventos_aplicados sin límite; hash «FALTA»), supervisor (carry_hilo.lock frente a carry.lock).
- Siguiente: agresiva/motor.py, despliegue/*, herramientas/*, panel local (seguridad), dependencias, mutaciones.

## Avance 4 (10/12/2026): cierre

- informe_2B.md escrito, con las secciones 1 a 11.
- hallazgos_2B.jsonl tiene 24 hallazgos (A2-S-001 … A2-S-024) y los 27 campos están validados.
- cobertura_2B.tsv tiene 43 filas.
- La parte 2B está terminada. Lo pendiente está en el informe, apartado 11.
