# Auditoría integral 2026-12, parte 2A: núcleo de ejecución y persistencia

Auditor 2 (ingeniería de software, ejecución y seguridad). Commit auditado: `8c7a665`. Informe escrito de forma incremental:
las secciones marcadas «(en curso)» no están cerradas.

Archivos asignados (~8 000 líneas): `bot.py`, `gestor.py`, `ejecucion.py`, `papel.py`, `ledger.py`, `instancia.py`,
`compat.py`, `limitador.py`, `mercado.py`, `datos.py`, `archivo.py`, `contabilidad.py`, `conciliacion_pnl.py`,
`curva_valor.py`, `trazabilidad.py`, `vigilancia.py`, `parada_experimental.py`, `cerrojo_real.py`,
`ejecucion_publica.py`, `versiones_datos.py`. Todos leídos enteros (ver `cobertura_2A.tsv`).

Todo lo dinámico se ejecutó en una copia privada del repositorio, con la cuenta simulada (`papel.py`) y el `MercadoFalso`
de las pruebas. Importar el paquete `tests` corta la red: ningún script puede salir a internet ni enviar órdenes.

## 1. Resumen (en curso)

| id | sev. | verificación | qué pasa |
|---|---|---|---|
| A2-E-001 | P1 | reproducido | Un cierre fallido deja la operación en «cerrando» para siempre: no se reintenta y se pierde su gestión |
| A2-E-002 | P2 | reproducido | Una orden propia colocada justo antes de un corte no se adopta al reiniciar: congela el mercado, duplica el stop y, en una ampliación, deja parte de la posición sin stop |
| A2-E-003 | P2 | reproducido | La protección de `estado.json` dañado funciona una sola vez: el segundo arranque entra a ciegas (y el `estado.json` del repositorio es inválido) |
| A2-E-004 | P2 | reproducido | Si la última línea del ledger está cortada, el evento siguiente se pierde |
| A2-E-005 | P2 | reproducido | La rotación del ledger usa `os.replace` sin reintentos: en Windows lanza `PermissionError` dentro de `registrar()` |
| A2-E-006 | P3 | reproducido | Tras un corte en el cierre, la causa se reinventa y queda un `cierre` duplicado (`curva_valor` lo cuenta dos veces) |
| A2-E-007 | P3 | reproducido | Con `papel.json` dañado el bot no arranca y entra en un bucle de reinicios; no hay `.bak` y se escribe sin `fsync` |
| A2-E-008 | P2 | reproducido | Un corte de red de unos 75 s activa una parada experimental que bloquea las entradas en simulado y no se levanta sola |
| A2-E-009 | P3 · antes_de_real | análisis estático | En real, `Exchange` se crea sin timeout |
| A2-E-010 | P2 | reproducido | Tras un parón de más de ~83 h, el simulado solo repasa las últimas 5 000 velas de 1 min del hueco |
| A2-E-011 | P3 · antes_de_real | evidencia parcial | En real, `userFunding` se lee sin paginar; el simulado no tiene tope y no lo detecta |
| A2-E-012 | P3 | reproducido | El simulado cobra el funding con la tasa predicha, no con la pagada |

## 2. Hallazgos confirmados del núcleo

### A2-E-001 (P1, reproducido): una operación en «cerrando» no se vuelve a intentar cerrar

`Gestor.cerrar()` (`gestor.py:1445-1478`) sigue este orden:

1. Pone la operación en `cerrando` y cancela tp1 y tpf.
2. Lee la cuenta. Si la lectura falla, devuelve `False` sin avisar.
3. Lanza tres IOC reduce-only. Si no cierran, avisa «lo reintento en el siguiente ciclo» y devuelve `False`.

Pero ese siguiente ciclo no existe. Estas funciones solo actúan sobre operaciones en `abierta` o `parcial`, así que
saltan la que está en `cerrando`:

- `gestionar()` (`gestor.py:1223`);
- `vigilar_liquidacion` (`gestor.py:414`);
- `ampliable` (`gestor.py:1350`);
- la reposición de objetivos (`gestor.py:375`).

`causa_pendiente` no lo lee nadie. Solo vuelven a llamar a `cerrar()` la emergencia y `/cerrarbot`.

Resultado del script `scripts/2A_cerrando_sin_reintento.py` (`resultados/2A_cerrando_sin_reintento.json`):

| escenario | tras el fallo | tras 10 ciclos normales (2,5 h, precio +2,99 R) |
|---|---|---|
| A: una lectura 502 dentro de un cierre por tiempo máximo | `cerrando`, 0 órdenes de cierre, **0 avisos**, objetivos 2 → 0 | posición abierta, `cerrando`, stop sin mover (3920,4), sin pasar a sin pérdidas |
| B: 3 IOC rechazadas («could not immediately match») | `cerrando`, aviso «lo reintento…» | igual: ningún reintento |

**Excepción, parcial.** Si la causa del cierre es un stop disparado o cruzado, la posición se queda sin stop. Entonces la
conciliación la ve en `sin_stop` y `_recuperar_stop` vuelve a intentar el cierre. Con la política
`reponer_y_alertar`, en cambio, repone el stop pero no reintenta el cierre.

**Causas afectadas:** tiempo máximo, funding extremo, «liquidación más cerca que el stop» y «no se pudo poner el
stop».

**Probabilidad:** en simulado es baja, porque las lecturas son locales y el libro admite un deslizamiento de hasta el
5 %. En real es mayor, por los errores 5xx y 429 de la API. El ledger del repositorio no muestra ningún caso: 13
salidas pedidas y 13 cierres.

## 3. Mapa del flujo (en curso)

## 4. Persistencia: escenarios de reinicio

**Script:** `scripts/2A_reinicios.py`. **Resultados:** `resultados/2A_reinicios.json` y
`resultados/2A_reinicios_extra.json`.

**Cómo se simula el corte.** Se «mata» el proceso lanzando una `BaseException`, que el bot no captura porque solo
atrapa `Exception`. Lo que queda en disco es lo último que el gestor guardó con su función `guardar()`. Después se
arranca un `Gestor` nuevo con ese estado, `papel.json` y el ledger tal como quedaron, y se concilia de 3 a 10 veces.

| # | punto del corte | qué pasa al reiniciar | veredicto |
|---|---|---|---|
| R1 | antes de enviar la entrada (la operación ya se guardó como `enviada`) | se cierra como «entrada sin ejecutar»; nada abierto | correcto |
| R2 | entrada IOC ejecutada, sin respuesta | adopta la posición desde la cuenta, pone el stop y los objetivos, y la deja `abierta` | correcto |
| R2b | entrada ALO en reposo, sin respuesta | cancela la ALO huérfana (por el ledger) y cierra «entrada sin ejecutar» | correcto |
| R3 | llena, corte antes de enviar el stop | detecta que falta el stop, lo repone y avisa | correcto (unos segundos sin stop en el exchange) |
| R4 / R4b | stop aceptado, corte antes de guardar | **2 stops**, mercado **congelado** durante toda la operación y aviso «¿otra instancia?»; con +2,49 R no pasa a sin pérdidas | **A2-E-002** |
| R5c | ampliación IOC ejecutada, corte antes de anotarla | cuenta 0,075 frente a op 0,05: **0,025 sin stop** y congelado | **A2-E-002** |
| R6 | IOC de cierre ejecutada, corte antes de contabilizar | cierre registrado como «stop-loss», cuando era «tiempo máximo» | A2-E-006 (P3) |
| R6b | corte justo después de escribir el evento `cierre` | segundo `cierre` en el ledger (deduplicado por `cierre_id` en `operaciones()`, pero no en `curva_valor`) | A2-E-006 (P3) |
| R7 | `estado.json` cortado o vacío | con `.bak`: recupera la versión anterior. Sin `.bak`: `EstadoDanado`… y **el segundo arranque entra a ciegas** | **A2-E-003** |
| R7e | `estado.json` del repositorio (copia del 02/12) | **JSON inválido**: le falta la llave final | A2-E-003 (evidencia parcial) |
| R8 | `papel.json` cortado o vacío | `JSONDecodeError`: no arranca y entra en un bucle de reinicios cada 30 s; no hay `.bak` | A2-E-007 (P3) |
| R9 | ledger con la última línea cortada | **el evento siguiente se pierde** (queda pegado a la línea rota) | **A2-E-004** |
| R10 | rotación del ledger con `PermissionError` (Windows) | la excepción sale de `registrar()` y el evento no se escribe | **A2-E-005** |
| R11 | dos instancias en la misma carpeta o cuenta | la segunda falla con `InstanciaDuplicada` | correcto |

**Lo que está bien hecho:**

- la operación se guarda **antes** de enviar;
- `orden_enviada` va al ledger antes del envío y con `fsync`;
- una respuesta dudosa se resuelve consultando por cloid, sin reenviar;
- una entrada a medias se reconstruye desde la cuenta;
- las órdenes huérfanas de operaciones cerradas se cancelan reconociéndolas por el ledger.

**La debilidad común** (A2-E-002 y A2-E-006): todo lo que el gestor apunta en `op` **después** de recibir la respuesta
(stop, objetivos, ampliación, causa del cierre) se pierde si el proceso cae en ese intervalo. Al reiniciar, la
conciliación no aprovecha el ledger para las operaciones que siguen abiertas.

**Otros puntos:**

- `compat.reemplazar` funciona como se describe: reintenta ante `PermissionError` durante unos 10 s.
- Ni `guardar_json`, ni `papel._guardar`, ni `shutil.copy2` (el `.bak`) hacen `fsync` antes de `os.replace`. Tras un
  corte de luz, el archivo nuevo puede quedar vacío; la defensa en ese caso es el `.bak`, que tampoco tiene `fsync`.
- El bloqueo de instancia (`instancia.py`) usa `fcntl` o `msvcrt` sobre `bot.lock` y sobre un archivo por cuenta en
  `~/.bot-ballenas/bloqueos/`. Se comprobó en Linux (R11); en Windows no se ha comprobado.

## 5. Tabla PAPER–LIVE (papel.py MODELO 6 frente a Hyperliquid)

**De dónde sale cada dato de Hyperliquid:**

- «Verificado» = consulta de solo lectura a `POST /info` del 10/12/2026 (`scripts/2A_hl_info_lectura.py`,
  `resultados/2A_hl_info_lectura.json`).
- «SDK» = código de `hyperliquid-python-sdk` 0.24.0 instalado.
- «Docs» = documentación oficial citada a través de un buscador. `hyperliquid.gitbook.io` está bloqueado en la red de
  esta sesión, así que no se pudo leer la página directamente.
- «3.º» = documentación de terceros (Chainstack, GoldRush, QuickNode).

**Columna «Sentido»:** dice si el simulado da un resultado mejor o peor que el real.

| tema | papel.py | Hyperliquid | sentido | impacto hoy | ref. |
|---|---|---|---|---|---|
| disparo del stop | por la marca (`ctx.markPx`) y, además, por la mecha de las velas de 1 min de operaciones (CP-M03) | por la marca (docs) | pesimista: puede saltar con una mecha de operaciones que no mueve la marca | bajo; elección documentada | — |
| llenado del stop | barre el libro real (20 niveles y, si no basta, el agregado) con un tope de trigger ± 10 % | orden de mercado con un 10 % de tolerancia (docs) | parecido; no hay cola ni latencia | bajo | — |
| tipos de orden trigger | todas se tratan como stop-market; se ignoran `tpsl` e `isMarket` | `tpsl` sl o tp, y de mercado o límite | — | **ninguno**: el bot solo usa triggers `sl`/`isMarket` (`gestor.py:769`); los objetivos son GTC límite reduce-only | — |
| órdenes límite en reposo (objetivos, ALO) | se llenan **enteras** si hay contrapartida en el libro o una vela posterior se imprimió peor | llenado parcial, con prioridad de cola | optimista | medio (modelo documentado como MODELO 3) | — |
| ALO que cruza | se rechaza | se rechaza («Post only… would have immediately matched») | igual | — | 3.º |
| cloid duplicado | «Duplicate cloid» | se rechaza (cloid único por usuario) | igual | — | 3.º |
| mínimo de 10 $ | solo en órdenes que no son reduce-only; los triggers no se validan | `MinTradeNtl` de 10 $; para reduce-only solo consta (3.º) una excepción al cerrar la posición exacta | optimista | bajo: el bot filtra los objetivos < 10 $; un stop residual < 10 $ **no se ha verificado** en HL | 3.º |
| tick (5 cifras significativas, 6 − szDecimals) | no se valida | se rechaza con `tickRejected` | — | **ninguno medido**: `estrategia.redondear_precio` no incumplió la regla en las 10 monedas del piloto con 5 precios de prueba | verificado |
| tamaño (szDecimals) | no se valida | se redondea según szDecimals | — | ninguno: `riesgo.redondear_tamano_abajo` trunca | 3.º |
| margen insuficiente | RA-10: redimensiona la IOC a lo que cabe; < 10 $ → se rechaza | se rechaza la orden («Insufficient margin»); **no se ha verificado** si alguna vez llena en parte | posiblemente optimista | bajo (sin casos desde CP-M13) | no verificado |
| liquidación | margen aislado, mmr = 1/(2·maxLeverage), al precio exacto; el funding no la mueve | por la marca, con tramos de margen (`marginTableId`); el funding cambia el margen aislado; respaldo si el equity cae por debajo de 2/3 del mantenimiento | optimista (precio exacto) | bajo con apalancamiento ≤ 2× | docs |
| tipo de margen | aislado | el bot pide `is_cross=False` (`ejecucion.py:392`) | igual | — | — |
| funding: tasa | **predicha** de la hora nueva | la de la hora que termina | ruido | bajo | **A2-E-012**, verificado |
| funding: precio | oráculo | oráculo (docs) | igual | — | docs |
| funding: lectura de la operación | lista local sin tope | `userFunding` sin paginar en el bot (`fundingHistory` tiene un tope verificado de 500) | el simulado no ve el problema | solo en real | **A2-E-011** |
| PnL no realizado | con el mid | con la marca | diferencia de 0 a 4 pb medida en las 10 del piloto | despreciable | verificado |
| marca si falla `metaAndAssetCtxs` | se sigue usando la última (`_ctx` traga la excepción) | — | — | bajo: sin red tampoco funciona `all_mids` y la lectura falla igual | — |
| bot parado (huecos) | repasa las velas de 1 min del hueco; **solo las 5 000 últimas**; sin el 0,05 % de deslizamiento de la mecha y sin liquidación | el exchange sigue funcionando | optimista | medio en parones > 83 h | **A2-E-010**, verificado |
| funding de las horas perdidas | `fundingHistory`, hasta 168 h | — | correcto (< 500) | — | verificado |
| comisiones | maker 0,015 %, taker 0,045 % de la configuración | nivel base: las mismas | igual | — | — |
| estado consultado de una GTC parcial en reposo | `origSz` = resto, así que sale `abierta` y no `parcial` | `origSz` = original | — | ninguno: papel no deja parciales en reposo | — |
| caducidad (`expiresAfter`) | no aplica | se fija solo en real | — | ninguno en simulado | SDK |

**Conclusión:**

- La parte de **protección** (disparo y llenado del stop) es razonablemente fiel o pesimista.
- Los sesgos optimistas están en los **llenados en reposo** (siempre enteros), en los **huecos largos** y en la
  **liquidación**.
- Las diferencias de **contabilidad** (funding) son pequeñas.
- Ninguna diferencia invalida por sí sola los resultados del simulado. Lo que sí se debe tener en cuenta es que el
  simulado no puede ejercitar los límites de respuesta de la API real (A2-E-011).

## 6. Integración con Hyperliquid

**SDK 0.24.0** (instalado en el entorno de la auditoría, la misma versión que fija `requirements.txt`):

- `API.post` usa `timeout=None` por defecto. `Info` se crea con `TIMEOUT_API_SEG`, pero `Exchange` no
  (**A2-E-009**).
- Si la respuesta no es JSON, `post` devuelve `{"error": "Could not parse JSON"}`. `interpretar_respuesta` lo trata
  como ambiguo y lo resuelve consultando por cloid.
- `float_to_wire` lanza `ValueError` si al redondear a 8 decimales cambia el valor. La excepción salta antes de
  firmar, pero `enviar` la trata como ambigua: unos 18 s de consultas y, al final, congela el mercado. Es menor: con
  el redondeo del bot no ocurre.

**Idempotencia:**

- Cada envío lleva un cloid nuevo (`"0x"` + 32 hexadecimales). `orden_enviada` va al ledger antes del envío.
- Una respuesta dudosa nunca se reenvía: se consulta por cloid 3 veces (1, 2 y 4 s).
- En real, `expiresAfter` (15 s) permite dar la orden por muerta pasado ese tiempo.
- `cancelar_confirmada` vuelve a consultar el estado después del ACK.
- Coincide con lo que recomiendan los marcos de referencia (ver §10, que no se pudieron leer directamente).

**Nonce:** el SDK usa la hora en ms. Con un solo proceso firmante y el bloqueo de instancia, una colisión solo sería
posible con dos envíos en el mismo milisegundo. El bucle es de un solo hilo, así que no se ve probable. No se ha
verificado con la documentación oficial (bloqueada).

**Límites de peso** (docs vía buscador: 1 200 por minuto e IP; `l2Book`, `allMids`, `clearinghouseState` y
`orderStatus` pesan 2; casi todo lo demás, 20, más un recargo por cada 20 o 60 elementos):

- `limitador.py` reserva 900 por minuto y reintenta un 429 una vez.
- Solo envuelve `Info`. El `/exchange` tiene su propio límite por dirección, que en real vigila `bot._vigilar_limite_direccion` (CP-A09).
- En esta auditoría, la IP de salida compartida recibió un 429 en la primera petición. Es una muestra de que un 429
  puede llegar sin haber gastado peso propio. El bot lo trata como un fallo de lectura, así que cuenta para el estado
  degradado y entra en A2-E-008.

**Respuestas con tope**, que el bot debe tener en cuenta:

| petición | tope | comprobación | qué hace el bot |
|---|---|---|---|
| `candleSnapshot` | 5 000 velas, las más recientes | verificado | sin paginar (A2-E-010) |
| `fundingHistory` | 500 registros desde `startTime` | verificado | `datos.descargar_funding` pagina bien |
| `userFills` | 2 000 recientes | 3.º | `Ejecutor.fills` lee una página; suficiente para la frecuencia del bot |
| `userFunding` | sin comprobar | — | sin paginar (A2-E-011) |

**Libro:** 20 niveles por lado, y con `nSigFigs=3` el libro agregado también tiene 20 niveles (verificado). papel
recurre al agregado cuando los 20 visibles no bastan.

## 7. Puerta a real

**Cómo elige el exchange `crear_cliente` (`bot.py:2470-2530`):**

- **shadow** → `EjecutorShadow`: cualquier envío, cancelación, consulta de la cuenta o cambio de apalancamiento lanza
  `ErrorShadow`.
- **simulado** → `Info` de la red principal (solo lectura) + `CuentaPapel` + `Ejecutor(papel)`. No se crea ningún
  `Exchange` ni se lee ninguna clave. `InfoConPapel` desvía a la cuenta ficticia toda consulta de la cuenta
  `"simulado"`.
- **real** → pasa por estas barreras, en este orden, **antes de leer las claves**:
  1. `cerrojo_real.comprobar_arranque` (`INVESTIGACION = True` → `RealBloqueado`);
  2. `confirmacion_valida`: confirmación local atada a la huella;
  3. `verificar_subcuenta`: `userRole` debe ser `subAccount` o `agent`;
  4. `verificar_propiedad_inicial`: nada sin dueño en la subcuenta;
  5. comisiones de la cuenta.

  Solo después crea `Exchange(agente, url, vault_address=cuenta)`, firmado con una API wallet (agente) sobre la
  subcuenta.

**Cambio de modo:** ni el panel ni Telegram pueden cambiarlo.

- `config_panel.PROHIBIDOS` incluye `modo`, `red`, `real` y `piloto_real`.
- `aplicar_config_nueva` rechaza esos mismos cambios (`bot.py:1786`).
- `/aplicarconfig` no puede tocar `piloto_real`.

**Retiradas y transferencias.** Un grep en todo el código, excluidas `tests/`, `copias/` y la auditoría, busca:

- `withdraw`, `usd_transfer`, `sub_account_transfer`, `usd_class_transfer`, `vault_usd_transfer`, `send_asset`,
  `spot_transfer`, `approve_agent`;
- `modify`, `bulk_orders`, `market_open`, `market_close`, `update_isolated_margin`.

No hay ninguna llamada fuera de `papel.market_open`, que es el simulador.

- El único uso de `Exchange` del bot es `bot.py:2528`.
- Del cliente firmante, el bot solo usa `order`, `cancel`, `cancel_by_cloid`, `update_leverage` y
  `set_expires_after`.
- Según la documentación (vía buscador y terceros), una API wallet (agente) puede operar y cancelar, pero **no
  retirar**: las retiradas las firma la wallet maestra. Aunque el código quisiera, la clave que usa el bot no podría
  retirar fondos.
- Hay otro `Exchange` en `despliegue/campana_testnet.py` (testnet; no está en la parte 2A y no se ha auditado).

**Riesgos residuales de la puerta:**

- `Exchange` sin timeout (A2-E-009).
- `/cerrarbot CONFIRMAR` se admite también desde Telegram (`COMANDOS_PERMITIDOS`). Solo cierra con reduce-only las
  posiciones del bot, así que no salta ninguna barrera. La autenticación de Telegram corresponde a la parte 2B.
- `confirmacion_piloto.json` se escribe sin escritura atómica (menor).

**Veredicto:** con el código de `8c7a665`, el modo simulado no puede enviar órdenes reales y el modo real no puede
arrancar (`INVESTIGACION = True`). No se ha encontrado ningún camino que convierta el simulado en real.

## 8. Observabilidad (en curso)

## 9. Arquitectura y rendimiento (en curso)

## 10. Fuentes externas (en curso)

## 11. Causas raíz (en curso)

## 12. Lo NO verificado (en curso)
