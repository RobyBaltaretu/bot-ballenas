# Rediseño del panel — fase 4: agresiva, carry y «qué se opera ahora»

**Rama:** `desarrollo/panel-premium`, fusionada en `main` y desplegada el 03/12/2026 a petición de Roberto.

## Petición de Roberto (03/12/2026)

1. Aplicar la configuración nueva de la agresiva y no compararla con su gemela.
2. Tener en sombra la evidencia de las ventas que la agresiva no opera.
3. Dejar claro en Evidencia qué estrategias se operan y cuáles no, con una explicación breve de cada una.
4. Seguir con la fase siguiente.
5. Reiniciar el bot para ver los cambios aplicados.

## Lo que se encontró

- **La carpeta viva no tenía P13-F ni las decisiones del 02/12.** Estaba en `f371947`; `main` llegaba hasta `2ff7fdd`.
  Eso suponía:
  - la agresiva viva no medía su regla base sin filtros (A-03), que incluye las ventas (cortos);
  - ruptura_4h y fuerza_4h no estaban en `SIMULADO_VALIDACION`;
  - `simulado.solo_mercados_piloto` y los 10 mercados del piloto no se aplicaban.
- Con esa configuración vieja **ninguna estrategia podía abrir posiciones**: estaban en sombra, archivadas o eran solo de
  observación. Las dos posiciones abiertas (TRUMP y PONS) eran de la cartera de funding, ya archivada.
- La comparación oficial de la agresiva es su **regla base sin filtros**: ruptura de 15 min en los dos lados y con
  cualquier stop, seguida sin dinero (EXPERIMENTOS.md: «antes la gemela, 02/12/2026»).

## Cambios en el panel

- **Agresiva:**
  - **Arriba, el saldo de la cuenta y un marcador nuevo:** versión actual con filtros frente a la regla base sin
    filtros. Las dos en R por señal, solo con las señales de la versión vigente.
  - **En el centro del marcador, la diferencia por señal y su IC90**, calculadas como en la liga: política = R si pasa
    los filtros y 0 si no; referencia = R de todas.
  - **La gemela queda plegada** como «control del apalancamiento». Las cerradas, las columnas y el «por regla» usan ahora
    la R de la cuenta agresiva.
  - **Pestaña Sombra:** bloque nuevo «Ventas (cortos) en sombra», con las ventas abiertas y cerradas, su R medio, el
    acierto, la t y cuántas faltan para leer algo (30).
- **Estrategias → pestaña nueva «Qué se opera» (la primera):**
  - dos columnas, «Operan ahora» y «Solo en sombra», con lo que persigue cada estrategia y el motivo de su estado;
  - las archivadas, plegadas;
  - los mercados donde puede abrir en simulado y el aviso del filtro de régimen de BTC;
  - cada regleta del laboratorio lleva además «● opera» o «○ sombra».
- **Carry:** tira de datos (con el listón y las comisiones), la última puerta de oportunidad con las condiciones que
  cumple, la hoja de cada posición como ticket y columnas con el neto de cada cierre.

## Backend (solo lectura)

- `panel.estrategias_operativas()` va dentro de `/api/laboratorio → operativas`. Usa las mismas reglas que
  `bot.procesar_candidatas`: `estados_estrategia.ARCHIVADAS`, `MODULOS_SOLO_OBSERVACION`, `activa`, `estado_efectivo`
  con los niveles de la liga (`liga.Liga.estados_operativos`) y `puede_operar`. No escribe nada.
- `panel.datos_agresiva()` añade `referencia`: n, política, base, diferencia e IC90 de la versión vigente.
- Pruebas: `tests/test_panel_agresiva_sombra.py` (referencia y operativas).
