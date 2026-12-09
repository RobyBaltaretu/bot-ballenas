# 00 — Inventario objetivo compartido (fase 0)

Auditoría integral independiente, 09/12/2026. Este documento **solo describe**: no contiene conclusiones ni hallazgos.
Es el punto de partida común de los tres auditores. Lo pueden compartir porque es un inventario objetivo, no una opinión.

## 1. Base común (todos los auditores parten de aquí)

| Elemento | Valor |
|---|---|
| Repositorio | `RobyBaltaretu/bot-ballenas` (público) |
| Commit auditado | `8c7a665` («Agresiva: The Mathematical Indicator (tmi_15m) en PAPER…»), igual a `origin/main` el 09/12/2026 |
| Rama de trabajo de la auditoría | `claude/audit-algo-trading-bot-nua1pw` (avanzada a `8c7a665`, sin cambios locales al empezar) |
| Configuración del repositorio | `config.json` (último commit 02/12/2026). `agresiva_config.json` y `liga_estado.json` **no están** en el repositorio (existen solo en el PC) |
| Configuración en vivo | `evidencias/vivo_20261209T1050Z/api_config.json` (lo que el panel enseña, sin secretos) |
| Datos de ejecución en el repositorio | `registro/ledger.jsonl` (7 483 líneas), `registro/agresiva.jsonl` (934), `papel*.json`, `aprendizaje.json`, `estrategia_elegida.json`, `panel_datos.json`, `cerebro_modelo.json`: **foto del 29/11/2026** (último commit con datos) |
| Datos en vivo | Foto de la API del panel (solo GET) en `evidencias/vivo_20261209T1050Z/`, tomada el 09/12/2026 a las 10:50 UTC; sumas SHA-256 en `SHA256SUMS`. Se pueden pedir más GET de solo lectura a `https://bot.kreatyalabs.com/api/...` |
| Pruebas | 1 511 pruebas, todas OK en Python 3.13 (102 s, `unittest discover -s tests -t .`), 152 archivos en `tests/` |
| Entorno de la auditoría | Contenedor Linux en la nube; sin acceso al PC Windows de producción ni a `.env`; red limitada a Hyperliquid (`api.hyperliquid.xyz`, `stats-data.hyperliquid.xyz`), Binance (`api`, `fapi`, `data.binance.vision`), Bybit (`api.bybit.com`) y el panel (`bot.kreatyalabs.com`), más búsquedas web |

## 2. Qué es el sistema

Bot de trading para Hyperliquid (futuros perpetuos), en Python, interfaz en español, de un único propietario (Roberto).
**Modo actual: SIMULADO** (dinero ficticio con precios reales). No existe ninguna cuenta real operando.

### 2.1 Cuentas y estrategias en marcha (según el repositorio y la foto en vivo)

| Cuenta | Proceso | Archivo de cuenta | Estrategias o reglas |
|---|---|---|---|
| Principal (simulada) | `bot.py` | `papel.json` | Con `estados_estrategia: SIMULADO_VALIDACION`: `ruptura_4h` y `fuerza_4h`. `estrategias.ballenas_1h.activa: true`. El resto, en sombra. En simulado, límites del piloto (`simulado.limites = "piloto"`: 1 % / 3 % / 3 posiciones / 2×) y solo 10 mercados para abrir (`simulado.solo_mercados_piloto`). Exploración amplia activa (0,5 %, máx. 4) |
| Carry de funding (simulada) | hilo dentro de `bot.py` (`carry.motor.HiloCarry`) | `papel_carry.json`, `papel_spot.json` | Corto en perpetuo + largo en contado; listón 20 %/año |
| Agresiva (simulada) | `python -m agresiva.motor` (vigilado por `despliegue/vigilar_agresiva.ps1`) | `papel_agresiva.json` (+ gemela) | Reglas v5: `ruptura_15m` largos con stop ≥ 2 %; `retroceso_15m` archivada; piernas de referencia |
| TMI (simulada) | dentro de `agresiva.motor` (`agresiva/tmi/vivo.py`) | `papel_tmi.json` | Réplica de «The Mathematical Indicator» (Pine, preset ORIGINAL), 15 min |
| Liga de sombras | dentro de `bot.py` (`liga.py`) | `liga_estado.json` | Peldaños de evidencia; autopromoción solo dentro del simulado |
| Cartera de funding | dentro de `bot.py` (`cartera_funding.py`) | `papel.json` | Lunes, 2 largos/2 cortos por funding |

### 2.2 Procesos y tareas programadas (PC Windows de producción)

- `INICIAR.bat` → `despliegue/iniciar_windows.ps1`: entorno virtual, panel (`pythonw panel.py`), agresiva con vigilante,
  `bot.py --validar-config` y bucle del bot (código 4 = reiniciar; 0/3 = parar).
- Agenda interna del bot (`bot.agenda`): laboratorio los domingos ≥ 04:00 y investigación de lunes a sábado ≥ 02:30, hora local.
- Panel: `panel.py` en 127.0.0.1:8080, publicado por túnel de Cloudflare en `bot.kreatyalabs.com` (en el repositorio,
  `panel.tunel_sin_clave` aparece como pendiente de quitar).
- VPS (Hetzner): scripts y servicios systemd en `despliegue/`; según la documentación, **todavía no hay máquina**.

### 2.3 Servicios externos referenciados en el código de producción

| Servicio | Uso declarado |
|---|---|
| `api.hyperliquid.xyz` (`/info`) | Precios, libros, velas, funding, meta, fills de ballenas, rate limit |
| `api.hyperliquid-testnet.xyz` | Solo `despliegue/campana_testnet.py` |
| `stats-data.hyperliquid.xyz` | Tabla de líderes (selección de ballenas) |
| `fapi.binance.com`, `api.binance.com`, `api.bybit.com` | Datos públicos (contexto externo, historia, vela de 1 min de la agresiva) |
| `open-api-v4.coinglass.com` | `coinglass.py` |
| `api.groq.com` | `noticias_ia.py` (modelo por defecto `openai/gpt-oss-120b`, reserva `openai/gpt-oss-20b`); `analista_ia.py` (archivado) |
| `api.telegram.org` | Avisos (sin token configurado según la documentación) |
| RSS/Atom (CoinDesk, Cointelegraph, Decrypt, The Block, Bitcoin Magazine, CriptoNoticias, DiarioBitcoin, BeInCrypto, Fed, BCE, BLS, CISA, NIST, Google Security, Ethereum blog, Bitcoin Optech, GitHub releases) | `noticias.py` / `inteligencia.py` |
| `stablecoins.llama.fi` | Desvío de stablecoins (`inteligencia.py`) |
| `federalreserve.gov`, `bls.gov` | Calendario macro (copiado a mano en `calendario_macro.json`) |

## 3. Código de producción

180 archivos y 45 303 líneas: Python, JS, CSS, HTML, PowerShell, shell, `.bat` y unidades systemd. Quedan fuera `tests/`, `copias/`,
`audit/`, auditorías anteriores y datos. El detalle archivo a archivo, con su auditor, está en
`inventario/archivos.tsv`.

| Bloque | Archivos | Líneas | Auditor (parte) |
|---|---:|---:|---|
| Estrategias, validación, laboratorio, investigación, liga (métricas/política), réplica | 32 | 10 630 | 1 (1A) |
| Carry: lógica y política de entrada | 2 | 378 | 1 (1A + 1B) |
| Agresiva y TMI (cuantitativo) | 12 | 3 735 | 1 (1B) |
| Motor de la agresiva | 1 | 636 | 1 (1B) + 2 (2B) |
| Analista del TMI | 1 | 236 | 1 (1B) + 3 (3A) |
| Núcleo de ejecución y persistencia | 20 | 8 000 | 2 (2A) |
| Configuración, promoción, liga, avisos, despliegue, carry (procesos), herramientas | 71 | 7 391 | 2 (2B) |
| Cerebro, contexto externo, noticias, inteligencia, IA | 9 | 4 662 | 3 (3A) |
| Panel (servidor `panel.py`, `taller.py`) y frontal `panel_web/` | 32 | 9 635 | 3 (3B) |

Pruebas: 152 archivos en `tests/` (unas 38 000 líneas). Su calidad la revisa el auditor 2 (2B); cada auditor usa las
de su área.

Bibliotecas externas (`requirements.txt` / `requirements-bloqueado.txt`): **no** se revisan línea a línea. Se revisan
versión, seguridad conocida, integración y riesgos.

## 4. Documentación y auditorías anteriores

- Manual vigente: `ESTADO_ACTUAL.md`, `CONFIGURACION_EFECTIVA.md`, `EXPERIMENTOS.md`, `OPERACION_Y_RECUPERACION.md`,
  `CRITERIOS_DE_PROMOCION.md`. Histórico y técnico: `CLAUDE.md`, `LEEME.md`.
- Auditorías y revisiones anteriores:
  - `INFORME_AUDITORIA_V12.md`, `AUDITORIA_BALLENAS.md`;
  - `audit/ballenas/`, `audit/agresiva/` (incluido `tmi/`), `audit/fase5/`, `audit/patrones_2026-12/`;
  - `auditoria_independiente/`, `auditoria_externa/`, `revision_analista/`, `revision_p13/`.

  **Regla de esta auditoría:** se pueden leer para no repetir sin más, pero cada hallazgo se verifica de nuevo
  contra el código del commit `8c7a665`, y no basta con citarlas.

## 5. Datos de mercado disponibles para experimentos (inmutables; copiar antes de usar, no modificar)

| Datos | Ruta | Contenido |
|---|---|---|
| Velas de 15 min de Binance (perpetuos), 214 monedas | `<scratchpad>/patrones/datos/bn/<MONEDA>.json` | `[[ts_ms, o, h, l, c, vol_usd], …]`, 2021–12/2026 (según la moneda) |
| Velas de Hyperliquid, 60 monedas | `<scratchpad>/patrones/datos/hl/` y `hl_meta.json` | Muestra de comparación |
| Funding de Binance de 190 monedas | `<scratchpad>/tmi/fund/` | Historia de funding (backtest del TMI) |
| Resultado completo del backtest del TMI | `<scratchpad>/tmi/tmi_historia.json` (con operaciones), `res_a.pkl` | Capa A/B/C |
| Archivo del bot | `datos_mercado/` (243 MB: `ctx_*`, `libro_*`, `flujo_*`) y `datos_archivo/` (118 MB) | Contextos, libros y flujos grabados por el bot |
| Pine original del TMI | `/home/user/roan-maverick/tradingview-mathematical-indicator/` (commit `8a53719`) | Fuente de verdad del TMI |

`<scratchpad>` = `/tmp/claude-0/-home-user-bot-ballenas/7e7b382c-1d1b-5d18-bf98-3739c53dcfb6/scratchpad`.
No hay `datos_backtest/` en la copia del repositorio: el laboratorio necesitaría descargarlo (datos públicos).

## 6. Entornos Python

- `<scratchpad>/venv/bin/python` (3.13, con las dependencias del proyecto): el que pasa las 1 511 pruebas.
- `<scratchpad>/venv312/bin/python` (3.12).

## 7. Limitaciones de acceso conocidas antes de empezar

1. No hay acceso al PC Windows: ni a `.env`, `liga_estado.json`, `agresiva_config.json`, registros posteriores al 29/11,
   `bot.log` y `papel*.json` actuales, ni a procesos o tareas programadas. Lo posterior al 29/11 solo se ve a través
   de la API del panel.
2. No hay acceso a la cuenta de Groq, a la de Cloudflare ni a Telegram. No se prueba nada contra Groq.
3. No se envía ninguna orden, ni a la red real ni a testnet (no hay claves, a propósito).
4. Desde la nube no se pudieron descargar algunas fuentes RSS (documentado en `CLAUDE.md`).
5. El panel en vivo se consulta solo con GET. `/api/comando` y `/api/config/restaurar` **no se llaman nunca**.
