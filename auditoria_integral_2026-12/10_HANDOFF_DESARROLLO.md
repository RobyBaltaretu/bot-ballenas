# 10 — Traspaso al equipo de desarrollo

Este documento es para el agente o la persona que vaya a implementar las soluciones **aprobadas por Roberto** sin
repetir la auditoría. Resume qué leer, en qué orden trabajar, qué tocar, cómo reproducir cada defecto antes y después,
y qué no hacer.

## 0. Lo primero que hay que saber

- **Nada de esto está aprobado todavía.** El plan (09) es una propuesta del comité. Implementa solo las tareas que
  Roberto apruebe de forma expresa. Las marcadas «decide Roberto» no se tocan sin su decisión escrita.
- **Reglas de `CLAUDE.md`, sin excepciones:**
  - nada de órdenes reales ni de conectar una wallet;
  - no mostrar secretos ni leer `.env`;
  - no cambiar a modo real;
  - Binance y Bybit, solo lectura pública;
  - solo `noticias_ia` habla con Groq.
- **Regla de Roberto: «el bot tiene que seguir operando».** Ninguna tarea obligatoria reduce las entradas del simulado.
  Si al implementarla ves que las reduciría, para y pregunta.
- **Ramas:** una por fase (`desarrollo/auditoria-integral-fase-N`), con un commit por tarea y el ID en el mensaje
  (`F1-01: …`). No fusiones a `main`: Roberto revisa cada fase.
- **Commit de partida:** la rama de la auditoría (`claude/audit-algo-trading-bot-nua1pw`) solo añade
  `auditoria_integral_2026-12/` sobre `8c7a665`. El código auditado es el de `8c7a665`. Empieza cada fase desde el
  `main` vigente y comprueba si alguna línea citada se ha movido.

## 1. Dónde está cada cosa

| Necesitas | Archivo |
|---|---|
| El resumen y las 22 respuestas | `11_RESUMEN_EJECUTIVO.md` |
| La lista de tareas con sus campos | `09_PLAN_MAESTRO_SOLUCIONES.md` |
| La ficha completa de cada hallazgo | `06_REGISTRO_HALLAZGOS.md`, o `consolidacion/registro_consolidado.jsonl` para leerlo con código |
| Los duplicados y las decisiones de severidad | `consolidacion/grupos.json` y `consolidacion/decisiones.json` |
| Cómo reproducir un defecto | `07_EVIDENCIAS_Y_PRUEBAS.md` (anexo C, columna «Cómo reproducirlo») y `auditorN/scripts/` |
| La razón técnica larga | `01_…`, `02_…` y `03_…`, y los informes parciales `auditorN/informe_*.md` |
| La foto del panel en vivo del 09/12 | `evidencias/vivo_20261209T1050Z/` |

Los scripts de los auditores se ejecutan **en una copia del repositorio**, nunca en la carpeta viva. Por ejemplo:
`python -B auditoria_integral_2026-12/auditor2/scripts/2A_cerrando_sin_reintento.py <ruta_copia>`. Algunos esperan la
ruta de la copia como argumento: lee la cabecera de cada script.

## 2. Orden de trabajo recomendado

```
F0-01 (laboratorio, antes del 13/12 08:53 UTC)
  └─ F2-01, F2-02, F2-08, F2-09, F3-01 (necesitan un laboratorio que funcione)
F0-02 → F0-03 (primero el freno separado, después la contraseña; la contraseña la pone Roberto)
F0-04
F1-01 → F1-03 → F1-06 (cierres → persistencia → una sola cifra)
F1-02 → F1-04 → F1-05 → F5-01 (parada → Taller → «¿por qué no opera?» → portada)
F1-07, F1-08 (independientes)
F2-03 → F3-02 (IC por bloques → marcador de la IA)
F4-* (cuando se pueda; F4-03 solo antes de testnet)
F6-01 en paralelo (revisión independiente)
```

## 3. Instrucciones por tarea (lo mínimo para empezar sin releer la auditoría)

### F0-01 · Laboratorio

- **Defecto:** `laboratorio.py:888`, dentro de `con_aprendizaje` (líneas 876-890), llama a
  `aprendizaje.Memoria.valorar`. Ese método lo retiró P01-T08 (commit `88f5d76`, 30/11). La llamada está en el flujo
  principal, en las líneas 1554-1567.
- **Reproducir:** `auditor3/scripts/3A_lab_con_aprendizaje.py` en una copia. Salida esperada antes del arreglo:
  `AttributeError`.
- **Arreglo mínimo:** borrar `con_aprendizaje` y la clave `validacion_con_aprendizaje`, o hacer que devuelva `[]` y lo
  anote. Comprueba con un grep que nadie más lee esa clave (`panel_web`, `veredicto.py`, `panel.py`).
- **Además:**
  - envolver los bloques informativos;
  - una prueba de humo con `--desde-version`;
  - reintento en `bot.agenda` si el código de salida no es 0;
  - una comprobación en `taller.py`.
- **Huella:** cambia, porque `laboratorio.py` está en `ARCHIVOS_CODIGO`. Dilo en la entrega.
- **Para aplicar:** `/aplicarconfig` (no toca `piloto_real`) y después `/laboratorio`. Tarda ~1,5 h; su log se escribe
  al terminar.

### F0-02, F0-03 y F0-04 · Panel

- **Archivo:** `panel.py`. Rutas: `_autorizado` (≈ líneas 1318-1351), `do_GET` y `do_POST` (≈ 1537-1590). El freno de
  fallos está en ≈ 1301 y 1336-1351.
- **Reproducir:** `auditor2/scripts/2B_seguridad_panel.py` contra un panel local de la copia. Para arrancarlo:
  `auditor3/scripts/3B_lanzar_panel_local.py`.
- **`PANEL_PASSWORD` la escribe Roberto en `.env`.** No le pidas el valor ni lo escribas tú.
- **El panel es otro proceso:** `/aplicarconfig` reinicia el bot, no el panel. Para cargar código del panel hay que
  reiniciar el panel o hacer un arranque con `INICIAR.bat`.

### F1-01 · Cierres

- **Archivos:** `gestor.py` (`cerrar` ≈ 1445-1478, `gestionar` ≈ 414-424, `vigilar_liquidacion` ≈ 348-358, cancelación
  de objetivos ≈ 1220-1227) y `bot.py` (≈ 845-853 y 1530-1545).
- **Reproducir:** `auditor2/scripts/2A_cerrando_sin_reintento.py`, con dos escenarios: lectura que falla e IOC sin
  contrapartida.
- **Cuidado:** que el reintento no duplique un `salida_solicitada` en el ledger en cada ciclo. Registra los intentos
  en `op` y como mucho un incidente.
- **Panel:** `panel_datos.posiciones[].estado` y `limite_ts` ya llegan al frontal (`bot.py:1858-1866`). Úsalos en
  `inicio.js` (bloque de atención, ≈ 19-38) y en `taller.py` (grupo Protección).

### F1-02 · Parada experimental

- **Archivos:** `parada_experimental.py:19-35` (los motivos), `bot.py:667-689` (`_parada_experimental`), `bot.py:916` y
  `1003-1004` (dónde se aplica), `bot.py:1605-1615` (`/revisarparada`), `panel.py:55` y `58` (`COMANDOS` y
  `COMANDOS_TALLER`), y `alertas.py`.
- **Reproducir:** `auditor2/scripts/2A_parada_por_degradado.py` y `A2_rc_parada_invisible.py`.
- **`comandos_panel.json`** se escribe **sin BOM**: con BOM el bot lo ignora.

### F1-03 · Persistencia

- **Reproducir todo con** `auditor2/scripts/2A_reinicios.py`. Escenarios y hallazgo de cada uno:

  | Escenario | Hallazgo |
  |---|---|
  | R4 / R4b / R5c | A2-E-002 |
  | R7d | A2-E-003 |
  | R9 | A2-E-004 |
  | R10 | A2-E-005 |
  | R6b | A2-E-006 |

  En la ficha de cada hallazgo (06) está el resultado esperado.
- **Deduplicación de cierres (A1-Q-021):** usa la regla de `ledger.operaciones()`, que se queda con el primer cierre
  por `cierre_id`, en `trazabilidad.py:71`, `revision_proceso.py:127`, `feed.py` y `curva_valor.cierres_del_ledger`.
- **Windows:** usa `compat.reemplazar` y `compat.leer_json`. Ya existen: no inventes otro mecanismo.

### F1-04, F1-05, F1-06, F1-07 y F5-01 · Panel

- **Frontal:** `panel_web/assets/js/vistas/*.js`, con módulos ES nativos y sin compilación.
  - Construye el DOM con `dom.h()` (`textContent`, nunca `innerHTML`).
  - Sin estilos ni scripts en línea (CSP estricta).
  - Ojo con los nombres de clase genéricos que ya existen (`.viva`, `.carril`, `.motivos`…).
- **Backend:** `panel.py`, `panel_datos` en `bot.py`, `taller.py` y `ledger.py`.
- **Para comprobar:** `auditor3/scripts/3B_recorrido.js` (Playwright; el navegador ya está instalado en el entorno).
- **Motivos de descarte en vivo:** `auditor3/scripts/3B_motivos_rechazo.py` da el desglose que hay que pintar.
- **No subas `sl_max`** (A1-Q-022).

### F2-01 · Población de producción en el laboratorio

- **Archivos:** `laboratorio.py` (`simular` ≈ 175-239, cartera ≈ 1339-1345), `validacion.py` (≈ 345-403) y `promocion.py`
  (`requisitos_apta`).
- **Referencia independiente:** `auditor1/scripts/1A_prep_datos.py` y `1A_backtest.py`, poblaciones «prod» y «lab»;
  resultados en `auditor1/resultados/1A_backtest_resumen.json`.
- **Objetivo:** tu implementación debe acercarse a esas cifras, que no son un objetivo de rentabilidad.
- **Datos:** los backtests de A1 usan Binance. A3 comprobó que, para el piloto, Binance equivale a Hyperliquid desde el
  15/10 (`auditor3/resultados/A3_rc_hl_vs_binance.json`), salvo XMR.

### F2-02 · Salidas con 1 h

- **Archivos:** `estrategia.py` (`SimSalida`, ≈ 196-245) y `laboratorio.py` (≈ 213-239 y 424-452).
- **Referencia:** `auditor1/scripts/1A_salidas_15m.py`.

### F2-03 · Estadística común

- **Dónde hay IC i.i.d. o un DSR propio:** `referencias.ic_bootstrap`, `liga_metricas`, `validacion.deflated_sharpe`,
  `estudios_ext/metricas`, `investigacion.estudio_regimen`, `inteligencia.evaluar` y `noticias_ia.marcador`.
- **Cambiar la liga cambia su huella:** todas sus participantes empiezan una versión nueva con muestra cero. Las
  pruebas desactivan la liga en `tests/comunes.config()`; actívala con `liga__activa=True`.

### F3-02 · IA de noticias

- **Archivos:** `noticias_ia.py` (`validar`, `marcador`), `inteligencia.py` (`evaluar`, `puntuar`, ≈ 1258-1261) y las
  vistas `noticias.js` (≈ 76-92 y 116) e `inteligencia.js`.
- **Sin llamadas a Groq desde las pruebas:** las pruebas cortan la red (`tests/__init__.py`).
- **Ningún módulo nuevo puede hablar con Groq:** lo vigila `tests/test_sin_analista_ia.py`, que además conviene
  ampliar a los subpaquetes (A3-I-013).

## 4. Convenciones del proyecto que hay que respetar

- **Todo `.py` nuevo** se clasifica en `promocion.ARCHIVOS_CODIGO` o en los «sin efecto»; hay una prueba que lo exige.
  Las claves de configuración nuevas que no deciden van a `promocion.CONFIG_SIN_EFECTO`.
- **Valores por defecto** en `configuracion.DEFECTOS`. Para validar: `python bot.py --validar-config`.
- **Para construir un `Bot` en una prueba,** usa `tests.comunes.aislar_bot(b)`.
- **Sin BOM ni CRLF** en los `.py` (`tests/test_codificacion.py`).
- **Si cambias la definición de un rasgo,** sube `mercado_unificado.VERSION_RASGOS`.
- **Español** en la interfaz, la documentación y los mensajes.
- **Pruebas:** `python -m unittest discover -s tests -t .` (en Windows, `.venv\Scripts\python`). Hoy son 1 511 y
  tienen que pasar todas.
- **Al terminar cada fase,** actualiza `ESTADO_ACTUAL.md` (el manual vigente) y la sección de cambios de `CLAUDE.md`,
  con el número de pruebas.

## 5. Qué NO hacer (aprendido en la auditoría)

- No subir `sl_max` para que se opere más (A1-Q-022).
- No meter en el laboratorio el «deslizamiento» de los stops del vivo (A1-Q-019).
- No presentar como ventaja el resultado de la cuenta principal en vivo (+0,145 R, t 0,8): lo explica el lado corto.
- No usar la etiqueta «concluyente» con menos de 30 días distintos.
- No aplicar a la cuenta simulada en marcha los frenos del real: reduciría las entradas. Solo en la réplica.
- No tocar `piloto_real` con `/aplicarconfig`: exige un arranque manual de Roberto.
- No crear `PANEL_PASSWORD` ni leer `.env`.
- No ejecutar los scripts de la auditoría en la carpeta viva del bot.
- No borrar `datos_mercado/` ni `datos_archivo/`. `datos_backtest/` es caché y sí se puede regenerar.

## 6. Cómo cerrar cada tarea

1. Reproducir el defecto con su script **antes** del arreglo, y guardar la salida.
2. Arreglar.
3. Volver a ejecutar el script: el resultado tiene que cumplir el criterio de aceptación de la ficha.
4. Prueba unitaria nueva que falle sin el arreglo y pase con él.
5. Batería completa.
6. Commit con el ID de la tarea y los hallazgos que cierra. Decir si cambia la huella.
7. Anotar en la ficha (o en un `registro_desarrollo/`) «cerrado en `<commit>`», para que el siguiente scorecard pueda
   subir la nota.

## 7. Lo que sigue abierto y no es de código

| Qué | Quién |
|---|---|
| Poner `PANEL_PASSWORD`, `TELEGRAM_TOKEN` y `TELEGRAM_CHAT_ID` en `.env` | Roberto |
| Exportar de TradingView un CSV para la paridad del TMI | Roberto |
| La campaña en testnet con sus claves | Roberto |
| Decidir fuerza_4h, el carry, la agresiva, el TMI y el cerebro (tareas «decide Roberto») | Roberto |
| Revisión independiente (F6-01) | otra persona u otro modelo |
