# Línea base de desarrollo (P00-T01)

**Fecha:** 30/11/2026
**Tarea:** P00-T01 de `auditoria_externa/PLAN_DESARROLLO_CLAUDE.md`
**Qué es esto:** una foto del punto de partida, antes de cambiar código, para que cualquier mejora o empeoramiento
posterior se pueda comparar contra algo fijo. No contiene secretos ni datos vivos: solo commits, hashes, recuentos de
pruebas y valores de configuración.

## 1. Commit y rama

| Concepto | Valor |
|---|---|
| Rama de trabajo | `desarrollo/plan-auditoria` (nueva, sin upstream; nunca se sube a `main`) |
| Commit base | `32914e9cf527644fd941b7a9fa593e08d23ec409` (`origin/auditoria/externa`, 30/11/2026 21:57 +0100) |
| ¿Contiene los arreglos de `desarrollo/revision-analista`? | **Sí**: `7bbf99d` es antepasado de la base (`git merge-base --is-ancestor`) |
| Lo que corre hoy en el bot | `main` = `34009ae` (carpeta viva en `desarrollo/carry`, mismo commit) |
| Diferencia con `main` | 17 commits por delante, 0 por detrás; 35 archivos, +2661 / −168 líneas |
| Estado del árbol antes de cambiar nada | limpio (`git status --short` vacío) |

Por qué esta base: es la única rama que contiene a la vez los arreglos de la revisión (RA-01…RA-10) y la auditoría
(`auditoria_externa/`). Roberto no indicó otra; si prefiere otra base, esta rama solo tiene este documento y se rehace
en minutos.

### Commits de la auditoría sobre `desarrollo/revision-analista`

| Commit | Contenido |
|---|---|
| `1b2668a` | `tests/test_riesgo_desconocido.py` (+11 líneas): prueba `SaltoConjunto` (de ahí 1002 → 1003 pruebas) |
| `1f7115a` | `auditoria_externa/INFORME.md` y `auditoria_externa/scripts/` |
| `32914e9` | `auditoria_externa/PLAN_DESARROLLO_CLAUDE.md` |

No hay cambios de código de producción en esos tres commits: solo una prueba y documentos.

### Huellas (SHA-256) de la auditoría

| Archivo | SHA-256 |
|---|---|
| `auditoria_externa/INFORME.md` | `376b39035af05c5be4b5f0d3ddbebea32f3d8dd993624c3a678806cd49cec5d3` |
| `auditoria_externa/PLAN_DESARROLLO_CLAUDE.md` | `043c53313dec234e307d883c52274b15ceb44faaa6a8f2d41221f31d58fdae69` |
| `auditoria_externa/scripts/README.md` | `75f4994f6fe9a8696a8bddeebed4ebd74725eb40bb0f1cf0c9801cebe7fbc9bd` |
| `auditoria_externa/scripts/recalcular_auditoria.py` | `c6522eaaef06bb97e41f2c2e1aaeda16a1642d582c4346055cadfe4ae6991052` |

El plan que Roberto envió por chat es idéntico byte a byte (sin contar finales de línea) al del repositorio.

## 2. Batería de pruebas

Comando (desde la copia de trabajo, con el entorno virtual de la carpeta del bot, Python 3.14.5):

```
..\bot-ballenas\.venv\Scripts\python -m unittest discover -s tests -t .
```

Resultado exacto:

```
Ran 1003 tests in 104.057s

OK
```

Avisos conocidos (no fallan): un `ResourceWarning: unclosed file` en `tests/test_panel_web.py:161` (tarea P10-T04) y
varios `ResourceWarning` de `HTTPError` en pruebas del panel. Las pruebas no salen a la red.

## 3. Configuración efectiva

Obtenida con el validador del propio bot, que **no arranca nada ni conecta** (`python bot.py --validar-config`), en la
copia de trabajo (no existe `.env` allí, solo `.env.example`; no se ha leído ningún `.env`). El árbol sigue limpio
después (no hubo migración de `config.json`).

`config.json` de la base y el de la carpeta viva tienen **el mismo SHA-256**
(`c3e751fa9a4563e2a1efdec560c145c145adc1475501faefb9562e058c451145`): lo que sigue es también lo que aplica hoy el bot.

### Riesgo (salida literal del validador; todo con fuente `riesgo`)

| Clave | Valor |
|---|---|
| modo | **simulado** |
| riesgo_por_operacion_pct | **3.0** |
| riesgo_abierto_max_pct | **9.0** |
| max_posiciones_abiertas | 6 |
| max_mismo_lado | 4 |
| max_operaciones_dia | 12 |
| apalancamiento_max | **5** |
| margen_max_por_operacion_pct | 35 |
| exposicion_max_mercado_pct | 100 |
| exposicion_bruta_max_pct | 250 |
| exposicion_neta_max_pct | 150 |
| exposicion_beta_btc_max_pct | 200 |
| sl_min_pct / sl_max_pct | 0.25 / 12 |
| duracion_max_global_h | 336 |
| perdida_diaria_max_pct / perdida_semanal_max_pct | 6 / 12 |
| drawdown_max_pct / perdida_max_total_pct | 25 / 50 |
| pausa_tras_perdidas_seguidas / minutos_pausa_tras_racha | 4 / 120 |
| deslizamiento_estimado_pct | 0.05 |
| spread_max_pct / impacto_max_pct | 0.15 / 0.15 |
| coste_max_fraccion_riesgo | 0.2 |
| correlacion_max | 0.8 |
| datos_max_antiguedad_seg / cuenta_max_antiguedad_seg | 120 / 90 |
| riesgo_salto_max_pct / beta_desconocida | 20 / 1.5 |
| politica_riesgo_desconocido | bloquear |
| distancia_liquidacion_min_multiplo_stop | 1.5 |
| mantenimiento_max_fraccion_equity | 0.5 |
| perdida_limite_stop_max_pct | 15.0 |

(El resto de claves de `riesgo` que imprime el validador están en la salida completa; no cambian nada de lo anterior.)

### Otros bloques que deciden qué se opera (fusionados con `configuracion.DEFECTOS`)

| Bloque | Valor efectivo |
|---|---|
| `saldo_simulado_usd` | 232 |
| `cerebro.exploracion_simulado` | `["4h"]` (el cerebro de 4 h decide en simulado aunque no apruebe) |
| `exploracion_amplia` | activa, 0,5 % por operación, máx. 4 abiertas |
| `cartera_funding` (direccional) | activa, 1 % por operación, máx. 2 por lado |
| `carry` | activo y dentro del bot, cuenta simulada 200 USD, umbral 20 %/año, máx. 3 posiciones, 336 h |
| `piloto_real` (inactivo en simulado) | 232 USD máx., 1 % / 3 %, 3 posiciones, 2x, pérdida máx. 46 USD, BTC/ETH/SOL |
| `panel.tunel_sin_clave` | **true** |
| `agenda` | activa |
| `agresiva`, analista IA, macro, CoinGlass, liquidaciones | sin bloque en `config.json`; se controlan en sus módulos/estado (se revisará en P01-T05…T07) |

## 4. Diferencias y contradicciones que ya se ven (no se corrigen aquí)

1. **Riesgo documentado ≠ riesgo efectivo.** El validador da 3 % / 9 % / 5x. `LEEME.md` habla de 1 % y el `CLAUDE.md`
   de la carpeta `Documents` dice 2 % / 4 %. El dato bueno es el del validador. Se corrige en P08-T01 (si Roberto lo
   decide) y en P09-T06.
2. **Exploración amplia:** el `CLAUDE.md` de `Documents` dice 0,25 % y 2 abiertas; el efectivo es 0,5 % y 4.
3. **`tunel_sin_clave` = true** en la configuración efectiva (P09-T03, depende de ADR-004).
4. **Sin `.gitattributes`** y `core.autocrlf=false` en esta copia: aquí las pruebas pasan, pero un clon con
   conversión automática rompe `test_codificacion` (P10-T03).

## 5. Qué no se ha hecho

- No se ha arrancado el bot ni tocado la carpeta viva (solo se leyó el hash de su `config.json` y su commit).
- No se ha leído ningún `.env`, clave ni token.
- No se ha cambiado código, configuración, modo, `piloto_real`, `TECHOS_REAL` ni promociones.
- Nada fusionado ni subido a `main`.

## 6. Cómo reproducir

```
git fetch origin
git checkout 32914e9
..\bot-ballenas\.venv\Scripts\python -m unittest discover -s tests -t .
..\bot-ballenas\.venv\Scripts\python bot.py --validar-config
sha256sum config.json auditoria_externa/INFORME.md auditoria_externa/PLAN_DESARROLLO_CLAUDE.md
```
