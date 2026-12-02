> **Archivado el 02/12/2026 (decisión de Roberto, RA-05).** Roberto descartó la revisión de Codex el 26/11/2026. Este prompt queda solo como historia: está desfasado (cifras de pruebas, ventaja del carry) y no recoge todas las prohibiciones actuales. No lo uses.

# Prompt para Codex: revisión completa e independiente del bot «Ballenas» (29/11/2026)

Copia todo lo que hay debajo de la línea en Codex, con el repositorio `RobyBaltaretu/bot-ballenas` (rama `main`).

---

Eres un auditor independiente de software y de trading cuantitativo. Revisa a fondo el repositorio
`RobyBaltaretu/bot-ballenas` (rama `main`): un bot en Python para futuros perpetuos de Hyperliquid que hoy funciona
SOLO en modo SIMULADO (dinero ficticio con precios reales). El propietario es Roberto. Responde y escribe todo en
**español**.

## Reglas obligatorias (no se negocian)

- **No envíes órdenes reales**, no conectes ninguna wallet, no llames a endpoints que modifiquen una cuenta de
  Hyperliquid (`/exchange`) ni operes en Binance o Bybit (de esos dos, solo datos públicos de lectura).
- **No leas, pidas ni muestres secretos** (`.env`, claves, tokens). Si encuentras uno en el código o en el historial,
  dilo enmascarado (p. ej. `0x12…ab`) y recomienda rotarlo.
- **No cambies el modo** (`config.json → modo`), los límites de riesgo, `piloto_real`, `riesgo.TECHOS_REAL` ni las
  promociones. Ningún resultado tuyo puede activar nada: pasar a real exige `promocion.py` y la aprobación expresa de
  Roberto.
- Las pruebas que escribas no salen a la red (mira `tests/__init__.py`, CP-M19) y prueban órdenes solo con el
  adaptador simulado (`papel.py`).
- **No inventes cifras** de rentabilidad ni de acierto. Toda cifra debe salir de código que se pueda repetir o de un
  archivo del repositorio que cites (ruta y, si es posible, línea).
- No borres datos (`datos_mercado/`, `datos_archivo/`, `registro/`, `datos_lab_versiones/`).
- Si algo es irreversible o dudoso, no lo hagas: anótalo como pregunta para Roberto.

## Contexto que debes leer primero

1. `CLAUDE.md` (estado y decisiones más recientes, sobre todo las secciones del 26/11 al 29/11) y `LEEME.md`.
2. `auditoria_independiente/` (auditoría anterior: `README.md`, `15_veredicto_final.md`, `PLAN_DESARROLLO.md`,
   `PUNTOS_DEBILES_DE_ESTA_AUDITORIA.md`): no la repitas; comprueba si lo que dice sigue siendo cierto en el código.
3. `audit/ballenas/`, `audit/agresiva/` (incluido `ESTUDIO_2021_2026.md`) y `audit/fase5/`.
4. `PLAN_CARRY.md` y el paquete `carry/` (desde el 29/11 corre dentro del bot: `carry.motor.HiloCarry`).

Arquitectura clave: `bot.py` (bucle), `motor.py`/`senales.py`/`estrategia.py` (estrategias de 4 h), `cerebro.py` y
`cerebro_vivo.py` (modelo ridge), `riesgo.py`, `gestor.py`/`ejecucion.py`, `papel.py` (cuenta simulada),
`laboratorio.py`/`validacion.py` (walk-forward, holdout sellado), `promocion.py` (huellas y etapas), `ledger.py`
(verdad contable), `panel.py` + `panel_web/` (panel local), `agresiva/` (experimento aparte de 15 min), `despliegue/`.

## Qué tienes que hacer

1. **Pon en marcha la batería** en un entorno limpio (Python 3.12, `pip install -r requirements-bloqueado.txt`):
   `python -m unittest discover -s tests -t .` (hoy deben pasar 952). Informa de lo que falle con su salida.
2. **Corrección y seguridad del código**
   - Rutas por las que algo podría enviar una orden real o saltarse un gate (modo, `promocion.autorizada_real`,
     `piloto_real`, `TECHOS_REAL`, comandos del panel, Telegram, `campana_testnet.py`, el hilo del carry).
   - Concurrencia: hilos del bot (descarga de velas `motor._leer_velas`, carry, vigilancia de cuelgue, latido) y
     acceso compartido a estado, ledger y archivos JSON; escrituras atómicas; bloqueos `*.lock`.
   - Contabilidad: que `ledger.operaciones()`, `papel.json`, `panel_datos.json` y `conciliacion_pnl.py` cuadren;
     funding, comisiones, cierres parciales, ampliaciones (piramidación) y operaciones huérfanas.
   - Fugas de datos futuros (lookahead) en el laboratorio, el cerebro y los rasgos (`tests/test_lookahead.py` es el
     punto de partida: busca lo que no cubre).
   - Diferencias entre lo que mide el laboratorio y lo que hace el bot en vivo (entradas, stops por mecha, salidas,
     costes, deslizamiento, funding, filtros).
3. **Estrategia y evidencia** (con datos, no con opiniones)
   - ¿Tiene alguna estrategia ventaja real después de costes? Revisa `estrategia_elegida.json`, el último laboratorio
     (`registro/laboratorio_semanal_*.log`), las sombras (`aprendizaje.json`), el probador en vivo y el ledger.
     Ojo con el sesgo de selección: el listón de t usa Bonferroni por familias (`validacion.RegistroVariantes`).
   - Evalúa el carry de funding (único con ventaja medida en el laboratorio) y su integración nueva en el bot.
   - Evalúa los estudios de `audit/fase5/` (V01, V02, V05) y si sus conclusiones se sostienen.
   - Di qué deberíamos dejar de hacer y qué merece más trabajo, con su evidencia.
4. **Calidad**: código muerto, duplicado, configuración sin efecto o mal clasificada (`promocion.ARCHIVOS_CODIGO`,
   `ARCHIVOS_SIN_EFECTO`, `CONFIG_SIN_EFECTO`), pruebas que no prueban lo que dicen, scripts de despliegue
   (`despliegue/`) que fallarían en Linux.
5. **Revisa el trabajo del 29/11/2026** con especial cuidado (es lo más reciente): commits `ea9447b` (CP-E04, E05,
   E12), `b7e2dbb` (CP-E09), `dcc995b` (carry dentro del bot) y los de la fase 5. `git log --since=2026-11-26`.

## Entregables

- Un informe `auditoria_codex/INFORME.md` en español con:
  - resumen ejecutivo de una página (veredicto: ¿listo para real con poco capital? sí/no y por qué);
  - tabla de hallazgos ordenada por gravedad (crítica / alta / media / baja) con: ID, archivo:línea, qué pasa, cómo
    reproducirlo (prueba o comando), impacto y propuesta de arreglo;
  - qué NO pudiste comprobar y por qué.
- Para cada hallazgo crítico o alto, una **prueba que falle** que lo demuestre (en `tests/`, sin red). No arregles el
  código del bot salvo fallos evidentes y pequeños; cada arreglo en un commit propio con su ID, en una rama
  `auditoria/codex` (nunca en `main`), y con la batería entera en verde.
- Una lista corta de preguntas para Roberto (decisiones que le corresponden a él).
