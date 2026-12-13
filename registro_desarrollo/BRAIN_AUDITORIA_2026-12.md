# Texto para registrar en AI Central Brain (auditoría integral de diciembre, 12–13/12/2026)

El conector del Brain no arranca en la sesión en la nube: busca `C:/Program Files/nodejs/node.exe`, que solo existe
en el PC de Roberto. Hay que registrar esto desde una sesión que lo tenga, en el proyecto `bot-ballenas`.

Reglas para quien lo registre:
- No aprobar ninguna decisión.
- No registrar el prerregistro F6-02: es un borrador, y lo registra Roberto.
- Los identificadores de tarea del Brain no se conocen desde aquí. Hay que buscar la tarea de la auditoría integral de
  diciembre o, si no existe, crearla con el nombre que se indica abajo. No inventar identificadores.

## Auditoría integral de diciembre 2026 (crear si no existe): brain_record_progress

```
Corrección de la auditoría integral de diciembre 2026 (auditoria_integral_2026-12, 104 hallazgos principales + 11 agrupados).
Encargo de Roberto: que el bot vuelva a operar en simulado y corregir los defectos, salvo la contraseña del panel.
Rama claude/awesome-heisenberg-0gfa2a (sin fusionar en main; la revisa Roberto).
Detalle por tarea: registro_desarrollo/CORRECCIONES_AUDITORIA.md
Cobertura: registro_desarrollo/COBERTURA_HALLAZGOS.md. Hechos 103 de 104. A2-S-002 (PANEL_PASSWORD) es de Roberto.
Pruebas: 1590 al empezar → 1859 OK al terminar, todas sin red. Mutaciones: 32 de 32 detectadas.

Por qué no operaba: la última entrada fue el 03/12. En 7 días hubo 621 propuestas y todas se descartaron.
Las de ruptura_4h tenían stops del 13–25 % (sl_max era 12 %), iban contra el régimen de BTC o estaban fuera del piloto.
fuerza_4h no daba señales.

Decisiones de Roberto del 12/12 (paso 0.3, commit d0f16bb):
- sl_max 25 % para todas las estrategias (la auditoría lo desaconseja, A1-Q-022).
- fuerza_4h exenta del filtro de régimen de BTC.
- simulado.fuera_del_piloto = "marcado": fuera de los 10 mercados se abre en simulado, marcado y sin evidencia de promoción.
- fuerza_4h también en sombra en todo el universo.
- Carry: llevar el criterio neto al laboratorio.
- Agresiva y TMI: seguir midiendo las dos.
- Cerebro: rediseñarlo y juzgarlo.
- Sin pérdidas de ruptura: medirlo en el estudio.

Fase 0: d0f16bb (decisiones), 8201e55 (F0-01: el laboratorio vuelve a terminar), 8c4ba31 (F0-02 + F0-04: panel).
Fase 1: 68737fb F1-01, 33db0b0 F1-02, cbbe47d F1-03, 9204cb9 F1-04, 10da4d4 F1-05, c863c3b F1-06, 6059e0d F1-07,
        8246e79 F1-08, 40aab67 F5-01; cierre 1b4619c.
Fase 2: 4846cd8 F2-03, 06461a8 F2-01, 1e42f93 F2-02, a2caa01 F2-04, 30757e1 F2-05, b83d9d2 F2-06, e6270e9 F2-07,
        2aeef51 F2-08, 55b52b6 F2-09; cierre 697eb5d.
Fase 3: c45c9be F3-02, a20f0e8 F3-01, cb913b1 F3-03; cierre e518386.
Fase 4: c7e020c F4-01, fb40309 F4-02, 1e65a81 F4-03, 829f687 F4-04; cierre 165dde1.
Fases 5 y 6: bf46031 + ad916e6 F5-02 (accesibilidad del panel), 43f9a7a F6-02 (prerregistro preparado y SIN registrar);
        cierre aa6cf8f.
Mantenimiento: d70626a (renormaliza los .bat de herramientas/ según .gitattributes; en Windows siguen con CRLF).

Ninguna tarea reduce las entradas del simulado.
Cambia la huella de código (esperado): la evidencia para promoción empieza de nuevo (hoy no había nada promovible).
Real: sigue bloqueado (cerrojo_real.INVESTIGACION = True; hace falta promoción + aprobación de Roberto).
No se ha dicho ni medido que el bot «ahora gane».
```

## brain_checkpoint_session

```
Estado: fases 0 a 6 de la auditoría integral hechas en la rama claude/awesome-heisenberg-0gfa2a,
pendientes de revisión y fusión. F6-01 (revisión independiente) y F6-03 (testnet) las hacen otros.

Urgente: el modelo del cerebro caduca el 13/12 a las 08:53 UTC. Además, VERSION_RASGOS 2 exige el modelo nuevo del
laboratorio. Fusionar antes del laboratorio del domingo (04:00 hora de Madrid) o lanzar /laboratorio al desplegar.

Pendiente de Roberto:
- Despliegue:
  - fusionar la rama;
  - arrancar con INICIAR.bat (cambia config; piloto_real no se aplica con /aplicarconfig);
  - reiniciar el panel.
- Pasadas en el PC:
  - /laboratorio;
  - repetir el estudio de régimen (python investigacion.py --estudio-regimen);
  - python -m agresiva.historia --universo hl y --sin-techo-stop.
- Decisiones:
  - aprobar o no el registro del prerregistro F6-02 (registro_desarrollo/PRERREGISTRO_F6-02.md);
  - llevar o no al bot el freno de salto conjunto del 20 % (replica_piloto.SALTO_FIJO_PCT);
  - el sin pérdidas tras TP1 en ruptura (ver estudio_salidas.breakeven_en_tp1).
- Claves y secretos, que pone él mismo:
  - PANEL_PASSWORD (A2-S-002);
  - TELEGRAM_TOKEN / TELEGRAM_CHAT_ID;
  - claves de testnet y la campaña F6-03;
  - GROQ_API_KEY (y probar el json_schema contra Groq).
- Datos y configuración:
  - copiar las fechas FOMC/IPC de 2027 (no se inventan);
  - exportar el CSV de TradingView para la paridad del TMI;
  - regla de bloqueo del cubo de R2;
  - un usuario aparte para el panel.
```

## Estado de tareas propuesto

- Auditoría integral de diciembre 2026, corrección: proponer DONE cuando Roberto fusione. Hasta entonces, IN REVIEW.
- F6-01 (revisión independiente): TODO, otro revisor.
- F6-03 (campaña en testnet): TODO, Roberto.
- Prerregistro ruptura_4h_produccion (F6-02): BLOQUEADA, falta la aprobación de Roberto.
- Registrar en el Brain: BLOQUEADA en la nube; este archivo es el texto para hacerlo desde el PC.
