# Texto para registrar en AI Central Brain (P13-F, 02/12/2026)

El conector del Brain no arranca en la sesión en la nube (busca `node.exe` en el PC de Roberto). Desde una sesión que lo
tenga, registrar esto en el proyecto `bot-ballenas`. No aprobar ninguna decisión: ADR-005 y ADR-006 siguen PROPUESTAS.

## R-P13 (867c568e-5ccf-4c1c-900f-2f1053c893ec): brain_record_progress y pasar a DONE

```
Revisión independiente de P13 entregada.
Rama revision/p13 (commits 588a18c pruebas, 27269c1 informe, 0a39798). Informe: revision_p13/INFORME_ANALISTA.md.
Veredicto: ACEPTABLE CON CORRECCIONES. H1-H4 correctas. 1 hallazgo alto (A-10) y 5 medios (A-01, A-02, A-03, A-04, A-11).
Las correcciones se desarrollaron después (P13-F, ver abajo).
```

## P13 (e146d737-0c2c-4aed-87c5-11ec0055431a): brain_record_progress

```
P13-F: correcciones de la revisión y decisiones de Roberto del 02/12/2026.
Rama claude/audit-algo-trading-bot-nua1pw. Commits: ebc59ca (decisiones), aa8c4fc (liga), f624ad3 (referencias),
074ac0b (herramientas y operación) y el de documentación.
Pruebas: 1311 OK, sin red. Mutaciones: 30 de 30 detectadas.
Decisiones de Roberto aplicadas:
- ruptura_4h y fuerza_4h operan en SIMULADO (fuerza_4h sale del archivo; momentum_4h sigue archivada).
- Límites del piloto en simulado (1 % / 3 % / 3 posiciones / 2x).
- piloto_real.mercados = BTC, ETH, SOL, HYPE, ZEC, TRUMP, NEAR, XMR, WLFI, XRP; en simulado solo se abren posiciones
  en esas 10 (las sombras siguen en todo el universo). La agresiva no cambia.
- Referencias: mercado para las direccionales, regla base sin filtros para la agresiva; DSR con 27 familias; huella por
  estrategia; PROMPT_CODEX.md archivado; manifiesto de datos de estudios.
Al desplegar: piloto_real cambia, así que hace falta un arranque manual (INICIAR.bat). La liga empieza versiones nuevas
una vez (cambio de huella, H7).
Real: sigue bloqueado (cerrojo_real.INVESTIGACION = True; promoción + aprobación de Roberto).
```

## brain_checkpoint_session

```
Estado: P13 + P13-F hechos en la rama claude/audit-algo-trading-bot-nua1pw (pendiente de fusionar en main y desplegar).
Pendiente de Roberto: fusionar y desplegar con INICIAR.bat; si alguna vez ejecutó tests/mutaciones.py en la carpeta viva,
borrar allí __pycache__ antes de arrancar; ejecutar audit/manifiesto_estudios.py en el PC; aprobar o no ADR-005/ADR-006.
```

## Estado de tareas propuesto

- R-P13 → DONE (informe entregado).
- P13 → se mantiene DONE; P13-F registrado como progreso (o como tarea nueva hecha, si se prefiere separarla).
