# 02 — Auditoría técnica y de seguridad (auditor 2)

**Auditoría integral independiente de diciembre de 2026.** Repositorio `bot-ballenas`, commit `8c7a665`. Trabajo hecho
entre el 9 y el 10/12/2026. Este documento une las dos partes del auditor 2:

- **2A**, núcleo de ejecución y persistencia;
- **2B**, plataforma, gates, panel, despliegue y pruebas (la hizo otra instancia del mismo auditor).

Las fuentes externas se consultaron de verdad el 10/12/2026, cuando la red de la sesión abrió los dominios de
documentación (§20).

**Materiales, todos en `auditoria_integral_2026-12/auditor2/`:**

| archivo | contenido |
|---|---|
| `hallazgos_A2.jsonl` | 37 hallazgos (13 de 2A, 24 de 2B), sin duplicados, con los campos `parte`, `duplicado_de` y `relacionados` |
| `cobertura_A2.tsv` | 63 filas: 20 de 2A y 43 de 2B |
| `informe_2A.md`, `informe_2B.md` | informes de cada parte, conservados como estaban |
| `hallazgos_2A.jsonl`, `hallazgos_2B.jsonl` | los de cada parte, con las fuentes ya actualizadas |
| `scripts/` | scripts reproducibles: `2A_*`, `2B_*` y `A2_unir_hallazgos.py` |
| `resultados/` | salidas de los scripts, `A2_fuentes_consultadas.json` y `A2_union_cambios.json` |

**Reglas que se han respetado:**

- **Órdenes:** ninguna, ni real ni de testnet. Nunca se llamó a `/exchange`.
- **Hyperliquid:** solo `POST /info` públicos (`meta`, `metaAndAssetCtxs`, `l2Book`, `candleSnapshot`, `fundingHistory`).
- **Panel en vivo:** solo GET pasivos.
- **LLM externos:** no se ha usado ninguno.
- **Secretos:** ninguno impreso. El token del panel en vivo se guardó enmascarado.
- **Código del bot:** solo se ejecutó en copias privadas y con la red cortada (`tests/__init__.py`).
- **git:** no se ha tocado.
- **Independencia:** no se ha leído nada de `auditor1/` ni de `auditor3/`.

**Severidad.** Se mide por lo que pasa hoy en el modo simulado. Cuando el impacto solo existe en real, el hallazgo lleva
la urgencia `antes_de_real`.

**Clasificación de la evidencia:**

- `reproducido`: un script lo demuestra;
- `analisis_estatico`: lectura del código;
- `evidencia_parcial`: se ha comprobado una parte;
- `hipotesis`: plausible, sin demostrar.

---

## 0. Resumen ejecutivo

| severidad | n.º | hallazgos |
|---|---|---|
| P0 | 0 | — |
| P1 | 1 | A2-E-001 |
| P2 | 10 | A2-E-002, A2-E-003, A2-E-004, A2-E-005, A2-E-008, A2-E-010, A2-S-001, A2-S-002, A2-S-003, A2-S-004 |
| P3 | 26 | el resto |

**Evidencia de los 37:** 21 reproducidos, 13 por análisis estático, 2 con evidencia parcial y 1 hipótesis.

**Urgencia:** 2 inmediatos (A2-E-001 y A2-S-002), 13 para la próxima fase, 9 antes de real y 13 cuando se pueda.

**Conclusiones.** Son las de 2A y 2B, reordenadas y sin suavizar.

1. **Lo más grave del núcleo es A2-E-001 (P1, reproducido).** Un cierre que falla deja la operación en «cerrando»
   para siempre: nadie vuelve a intentar cerrarla. Basta con un solo fallo de lectura o tres IOC sin contrapartida.
   - **Salidas que se pierden:** tiempo máximo, funding extremo, «liquidación más cerca que el stop» y «no se pudo
     poner el stop».
   - **Gestión que se pierde:** tiempo máximo, trailing, paso a sin pérdidas y vigilancia de liquidación.
   - **Qué queda:** la posición sigue con su stop inicial y sin ninguna gestión.
   - **Aviso:** si el fallo fue de lectura, no hay ni un aviso.
2. **La puerta a real está cerrada, y la de testnet o real aguanta.**
   - **En simulado:** no se crea ningún cliente firmante.
   - **En real:** el arranque lo bloquea `cerrojo_real.INVESTIGACION = True` antes de leer ninguna clave.
   - **Panel y Telegram:** no pueden cambiar el modo.
   - **Promoción:** ninguna transición automática, ningún valor de `config.json`, ningún botón del panel y ninguna
     promoción de la liga llevan a `PILOTO_REAL` ni a `CANDIDATO_TESTNET`. Lo comprueban 34 verificaciones reproducidas
     y 17 mutaciones detectadas.
   - **Retiradas:** el bot no usa ningún método de retirada ni de transferencia, y la API wallet tampoco podría retirar.
     La documentación oficial lo confirma (§20).
   - **Resultado:** no se ha encontrado ningún camino que convierta el simulado en real.
3. **La persistencia aguanta los cortes antes de enviar y los de respuesta perdida, pero falla en dos casos.**
   - Los escenarios R1, R2, R2b, R3 y R11 de 2A salen bien.
   - **Falla con un corte entre la respuesta del exchange y el guardado** (A2-E-002, A2-E-006): una orden propia se
     toma por «otra instancia», el mercado queda congelado toda la operación, el stop se duplica y, en una ampliación,
     una parte se queda sin stop.
   - **Falla con un ledger o un `estado.json` dañados** (A2-E-003, A2-E-004, A2-E-005, A2-E-007). El `estado.json` del
     repositorio, además, es JSON inválido.
4. **Lo más grave de la plataforma está en el panel, no en los gates** (A2-S-001 … A2-S-004, los cuatro P2):
   - **A2-S-001:** el panel no valida `Host`, así que un DNS rebinding se hace pasar por «local».
   - **A2-S-002:** el panel en vivo es público por el túnel, sin contraseña, sin Cloudflare Access y sin HSTS.
     Comprobado el 10/12/2026 con GET pasivos.
   - **A2-S-003:** `restaurar` aplica en silencio claves fuera de la lista blanca.
   - **A2-S-004:** 10 fallos de contraseña llegados por el túnel bloquean también el acceso local.
5. **El simulado se puede quedar sin operar sin que nadie se entere.**
   - **A2-E-008:** un corte de red de unos 75 s activa una parada experimental persistente que bloquea todas las
     entradas y no se levanta sola.
   - **A2-S-007:** el único aviso de esa parada se descarta cuando Telegram no está configurado, que es la situación de
     hoy.
   - **Juntos:** el bot puede quedar sin operar en simulado hasta que alguien mire el panel. Esto incumple la regla de
     Roberto de que «el bot tiene que seguir operando».
6. **El simulado no imita los topes de respuesta de la API real** (A2-E-010 y A2-E-011), así que las pruebas no pueden
   detectarlos.
   - Los dos topes están confirmados por la documentación oficial: `candleSnapshot` da solo las 5 000 velas más
     recientes, y las respuestas por rango traen como mucho 500 elementos.
7. **Las pruebas son buenas en los gates y flojas en lo demás.**
   - **Batería:** 1 511 pruebas OK, con un 77 % de cobertura de líneas.
   - **Huecos:** los fallos de seguridad hallados (A2-S-001, 003, 004) no tienen ninguna prueba que los habría
     detectado, y el filtro de chat de Telegram no tiene ninguna (A2-S-024).

**Con las fuentes oficiales no cambió la verificación de ningún hallazgo.** Lo que sí cambió:

- se añadieron fuentes oficiales a 16 hallazgos (a A2-S-006 solo se le anotó que su fuente no se pudo abrir);
- la confianza de A2-E-011 subió de media a alta;
- la fuente de funding de A2-E-012 pasó de «citada por búsqueda» a consultada;
- tres fuentes de 2B quedan anotadas como «no abierta», porque su dominio redirige a un host bloqueado.

El detalle está en §20.

---

## Tabla de hallazgos

La sección (§) indica dónde se trata el hallazgo en este documento. En la columna «urgencia», «próx. fase» es la
próxima fase y «cuando se pueda» es sin prisa.

| id | sev. | verificación | urgencia | § | qué pasa |
|---|---|---|---|---|---|
| A2-E-001 | **P1** | reproducido | inmediata | 12 | Un cierre fallido deja la operación en «cerrando» para siempre: no hay reintento y se pierde la gestión |
| A2-E-002 | P2 | reproducido | próx. fase | 16 | Una orden propia enviada justo antes de un corte no se adopta al reiniciar: congela el mercado, duplica el stop y, en una ampliación, deja parte sin stop |
| A2-E-003 | P2 | reproducido | próx. fase | 16 | La protección de `estado.json` dañado funciona una sola vez: el segundo arranque entra a ciegas (y el del repositorio es inválido) |
| A2-E-004 | P2 | reproducido | próx. fase | 16 | Con la última línea del ledger cortada, el evento siguiente se pierde |
| A2-E-005 | P2 | reproducido | próx. fase | 16 | La rotación del ledger usa `os.replace` sin reintentos: en Windows lanza `PermissionError` dentro de `registrar()` |
| A2-E-006 | P3 | reproducido | cuando se pueda | 16 | Tras un corte en el cierre, la causa se reinventa y queda un `cierre` duplicado que `curva_valor` cuenta dos veces |
| A2-E-007 | P3 | reproducido | cuando se pueda | 16 | Con `papel.json` dañado el bot entra en un bucle de reinicios; no tiene `.bak` ni `fsync` |
| A2-E-008 | P2 | reproducido | próx. fase | 18 | Un corte de unos 75 s activa una parada experimental persistente de todas las entradas en simulado |
| A2-E-009 | P3 | estático | antes de real | 12 | En real, `Exchange` se crea sin timeout |
| A2-E-010 | P2 | reproducido | próx. fase | 13/14 | Tras más de ~83 h parado, el simulado solo repasa las últimas 5 000 velas de 1 min del hueco |
| A2-E-011 | P3 | evid. parcial | antes de real | 14 | En real, `userFunding` se lee sin paginar (tope de 500); el simulado no tiene tope |
| A2-E-012 | P3 | reproducido | cuando se pueda | 13 | El simulado cobra el funding con la tasa predicha de la hora nueva, no con la pagada |
| A2-E-013 | P3 | estático | cuando se pueda | 15 | Cada entrada límite bloquea el hilo principal hasta ~20-25 s |
| A2-S-001 | P2 | evid. parcial | antes de real | 17 | El panel no valida `Host`: un DNS rebinding llega como «local» y puede mandar comandos |
| A2-S-002 | P2 | reproducido | **inmediata** | 17 | Panel público por el túnel sin contraseña, sin Access y sin HSTS |
| A2-S-003 | P2 | reproducido | próx. fase | 17 | `config_panel.restaurar` aplica en silencio claves fuera de la lista blanca |
| A2-S-004 | P2 | reproducido | próx. fase | 17 | Con contraseña, 10 fallos por el túnel bloquean 5 minutos a todos, también al acceso local |
| A2-S-005 | P3 | reproducido | cuando se pueda | 17 | `ThreadingHTTPServer` sin timeout: una petición a medias retiene un hilo |
| A2-S-006 | P3 | reproducido | antes de real | 18 | Telegram da por bueno un envío rechazado (400/401/429) |
| A2-S-007 | P3 | reproducido | antes de real | 18 | El Alertador solo emite `parada_experimental` y, sin Telegram, su salida se pierde |
| A2-S-008 | P3 | reproducido | cuando se pueda | 17 | `restaurar` trocea el mensaje de error letra a letra |
| A2-S-009 | P3 | estático | antes de real | 17 | La huella de promoción no incluye las versiones de las dependencias |
| A2-S-010 | P3 | reproducido | cuando se pueda | 17 | `ocultar_secretos` no cubre `gsk_…` ni credenciales dentro de una URL |
| A2-S-011 | P3 | estático | cuando se pueda | 14 | Agresiva: un fallo de red o un JSON malo aborta la pasada entera |
| A2-S-012 | P3 | hipótesis | cuando se pueda | 16 | Carry: el apagado no espera al hilo; `os._exit` puede cortar entre sus dos archivos |
| A2-S-013 | P3 | estático | cuando se pueda | 14 | Carry: el funding atrasado se valora con la marca de ahora; la igualación de patas no entra en las comisiones |
| A2-S-014 | P3 | estático | cuando se pueda | 18 | `supervisor.HILOS` desfasado respecto al código |
| A2-S-015 | P3 | estático | cuando se pueda | 15 | `liga.eventos_aplicados` crece sin límite |
| A2-S-016 | P3 | reproducido | próx. fase | 19 | Huecos de pruebas: `informe.py` 0 %, `comprobar.py` 16 %, `notificaciones.py` 53 %; sin pruebas de Host, bloqueo compartido ni `restaurar` |
| A2-S-017 | P3 | estático | próx. fase | 17 | systemd lanza laboratorio e investigación sin pasar por `experimentos.puede_agendarse` |
| A2-S-018 | P3 | estático | cuando se pueda | 17 | cloudflared «latest» sin verificar; en Windows el token se ve en pantalla |
| A2-S-019 | P3 | estático | antes de real | 17 | Endurecimiento mínimo de las unidades systemd |
| A2-S-020 | P3 | estático | próx. fase | 17 | El PC instala `requirements.txt` y no el bloqueado |
| A2-S-021 | P3 | estático | próx. fase | 17 | Scripts de VPS incoherentes (recordatorio de Oracle, servicio del carry retirado) |
| A2-S-022 | P3 | estático | antes de real | 16/17 | Copias a R2 con `sync` y un token que puede borrar; solo 14 días de versiones |
| A2-S-023 | P3 | reproducido | próx. fase | 18 | `probar-avisos.bat` roto por caracteres BEL |
| A2-S-024 | P3 | reproducido | antes de real | 19 | El filtro de chat de Telegram no tiene ninguna prueba |

**Duplicados.** Revisados uno a uno, ningún par describe el mismo defecto, así que `duplicado_de` queda `null` en los 37.

**Relacionados** (campo `relacionados`):

- **A2-E-008 ↔ A2-S-007:** la parada salta (E-008) y su aviso se pierde (S-007). El efecto conjunto está en §18.
- **A2-E-009 ↔ A2-S-005:** dos esperas sin timeout, una en el cliente firmante y otra en el servidor del panel.
- **A2-E-005 ↔ A2-S-015:** crecimiento y rotación de archivos de estado.
- **A2-S-016 → A2-S-001, 003 y 004:** son los fallos que no tienen prueba.

---

## 11. Código línea a línea: alcance y cobertura

El detalle está en `cobertura_A2.tsv`.

### Parte 2A: 20 archivos leídos enteros, línea a línea (unas 8 000 líneas)

`bot.py`, `gestor.py`, `ejecucion.py`, `papel.py`, `ledger.py`, `instancia.py`, `compat.py`, `limitador.py`,
`mercado.py`, `datos.py`, `archivo.py`, `contabilidad.py`, `conciliacion_pnl.py`, `curva_valor.py`, `trazabilidad.py`,
`vigilancia.py`, `parada_experimental.py`, `cerrojo_real.py`, `ejecucion_publica.py` y `versiones_datos.py`.

**Excepción:** la rama de Windows de `instancia.py` (`msvcrt`) se leyó, pero no se ejecutó.

### Parte 2B: 43 entradas

- **Leídos enteros:**
  - `configuracion.py`, `promocion.py`, `estados_estrategia.py` y `liga.py`;
  - `feed.py`, `observabilidad.py`, `supervisor.py`, `alertas.py` y `notificaciones.py`;
  - `config_panel.py`, `comprobar.py`, `diagnostico.py`, `manual.py`, `informe.py` y `revisiones.py`;
  - los 6 archivos de `carry/`;
  - la parte de ingeniería de `agresiva/motor.py`;
  - todo `despliegue/`, `INICIAR.bat` y los 19 `.bat` de `herramientas/`.
- **Parcial:**
  - `panel.py`: líneas 1-120, 660-1000 y 1180-1759. Las líneas 120-660 solo se revisaron por búsqueda de operaciones
    sensibles.
  - `panel_web/`: `dom.js`, `api.js` y `estado.js`, más una búsqueda de sumideros en los 28 `.js`.

### Fuera del alcance de A2

Solo se miraron como contexto, sin auditarlos:

- `motor.py`, `senales.py`, `estrategia.py`, `riesgo.py`, `cerebro*.py` y `laboratorio.py`;
- `noticias.py`, `noticias_ia.py` e `inteligencia.py`;
- el resto de `agresiva/` y `agresiva/tmi/`.

### Calidad general del código

- **Comentarios:** abundantes y en español, y explican el porqué. Los docstrings de las barreras dicen qué protegen.
- **Excepciones:**
  - se captura `Exception`, nunca `BaseException`. Por eso los cortes simulados en 2A funcionan.
  - hay muchos `except Exception` con `noqa: BLE001`. Casi todos anotan el fallo y degradan.
  - el patrón de 2B «se asume que los fallos llegan como excepciones» (A2-S-006, A2-S-011) es la otra cara: un fallo
    que llega como valor de retorno pasa sin ruido.
- **Concurrencia:** bucle principal de un solo hilo, más hilos auxiliares (§15). No se ha visto ninguna carrera.
- **Deuda visible:** documentación desfasada respecto al código (A2-S-014; el panel clásico retirado que CLAUDE.md
  aún cita) e integraciones a medias (A2-S-007).

---

## 12. Motor de ejecución

### Flujo de un ciclo

Cada ciclo de `bot.ciclo` dura unos 15 s y corre en un solo hilo.

```
datos (Info + limitador; velas en hilo motor._leer_velas; websocket mercado)
  → gestor.conciliar(mids): leer cuenta → entradas a medias → conciliar()
       → cerradas → procesar_cierre      → tam_menor → _reduccion / stop disparado parcial
       → tam_mayor → adoptar o congelar  → órdenes externas → _cancelar_huerfanas (ledger) o congelar
       → sin_stop / stop_incorrecto → _recuperar_stop → stops_extra → _reconciliar_tps
       → vigilar_liquidacion → descongelar → guardar
  → gestionar(op) [solo «abierta»/«parcial»]: tiempo máximo, funding extremo, sin pérdidas, trailing
  → _ampliar_ganadoras → señales → procesar_candidatas → gestor.abrir(plan) secuencial
  → cierre: cerrar() IOC reduce-only ×3 → procesar_cierre → ledger.jsonl (fsync)
```

### Máquina de envío (`Ejecutor.enviar`)

1. `orden_enviada` se escribe en el ledger con `fsync`.
2. `ex.order(cloid)`. Ante una excepción o una respuesta dudosa: consulta por cloid 3 veces (1, 2 y 4 s) y, si no se
   resuelve, congela el mercado. **Nunca reenvía a ciegas.**
3. Se escribe `orden_estado`.
4. El gestor la anota en `op["ordenes"]` y guarda. **Este paso es el que se pierde en A2-E-002.**

### Lo que está bien

Contrastado con la documentación oficial de Hyperliquid (§20):

- **cloid:** uno nuevo por envío (`"0x"` + 32 hexadecimales). Hyperliquid lo define como «128 bit hex string».
- **Estados de orden:** `ESTADOS_HL` traduce 22 de los 29 estados que lista la documentación de `orderStatus`. Los
  otros 7 terminan en `Rejected` y `ejecucion.py:120` los clasifica por sufijo como «rechazada». No queda ningún
  estado sin tratar (comprobado comparando la tabla oficial con el mapa).
- **`expiresAfter` (15 s, solo en real):** la documentación confirma que, pasada esa hora, la acción se rechaza. Por
  eso dar la orden por muerta después es correcto. El coste: una acción cancelada por caducidad consume 5 veces el
  límite por dirección, no el peso por IP.
- **Nonce:** el SDK usa la hora en ms. Hyperliquid guarda los 100 nonces más altos por firmante y exige uno nuevo
  dentro de (T − 2 días, T + 1 día). Con un solo proceso firmante y el bloqueo de instancia no se ve posible una
  colisión. Esto ya está verificado con la documentación; en 2A estaba pendiente.
- **Tick y lote:**
  - `estrategia.redondear_precio` aplica 5 cifras significativas y 6 − szDecimals decimales, que es la regla oficial.
    En las 10 monedas del piloto, con 5 precios de prueba, no la incumplió.
  - `riesgo.redondear_tamano_abajo` trunca a szDecimals.
- **Dos operaciones en la misma moneda:** imposible por diseño (`gestor.py:990-1003`).
- **El stop es reduce-only.** La documentación dice que un TP/SL que no es reduce-only se rechaza en la prevalidación.
  Su `isMarket` hace que, al dispararse, sea de mercado con un 10 % de tolerancia.

### A2-E-001 (P1, reproducido): «cerrando» sin reintento

`Gestor.cerrar()` (`gestor.py:1445-1478`) sigue este orden:

1. Pone la operación en `cerrando` y cancela tp1 y tpf.
2. Lee la cuenta. Si falla, devuelve `False` **sin avisar**.
3. Lanza 3 IOC reduce-only. Si no cierran, avisa «lo reintento en el siguiente ciclo».

Ese siguiente ciclo no existe: `gestionar()`, `vigilar_liquidacion`, `ampliable` y la reposición de objetivos solo
actúan sobre las operaciones en `abierta` o `parcial`. Solo vuelven a llamar a `cerrar()` la emergencia y `/cerrarbot`.

Resultado del script `scripts/2A_cerrando_sin_reintento.py`:

| escenario | tras el fallo | tras 10 ciclos (2,5 h, precio +2,99 R) |
|---|---|---|
| A: una lectura 502 dentro de un cierre por tiempo máximo | `cerrando`, 0 órdenes, **0 avisos**, objetivos 2 → 0 | sigue abierta, stop sin mover (3920,4), sin pasar a sin pérdidas |
| B: 3 IOC rechazadas | `cerrando`, aviso «lo reintento…» | igual: ningún reintento |

**Excepción.** Si la causa es un stop disparado, la conciliación ve `sin_stop` y `_recuperar_stop` vuelve a intentar el
cierre.

**Probabilidad.** En simulado es baja. En real es mayor, por los 5xx y los 429. El ledger del repositorio tiene 13
salidas pedidas y 13 cierres, así que no muestra ningún caso.

**Cómo lo resuelven los marcos de referencia** (consultados el 10/12/2026):

- **Freqtrade:** una salida que no se llena no se abandona. `unfilledtimeout.exit_timeout_count` lanza una salida de
  emergencia a mercado al agotar los reintentos. Si falla poner el stop en el exchange, también inicia una
  `emergency_exit`.
- **NautilusTrader:** un comando con resultado desconocido «queda en vuelo» para consultas y conciliación. Al agotar
  los reintentos se aplica un evento terminal explícito (`INFLIGHT_TIMEOUT`).
- **El bot no hace ninguna de las dos cosas.** `cerrando` es un estado sin salida.

### A2-E-009 (P3, antes de real): `Exchange` sin timeout

El SDK 0.24.0 usa `timeout=None` por defecto.

- `Info` se crea con `TIMEOUT_API_SEG`.
- `Exchange(…)`, en `bot.py:2528`, no lleva timeout.

En real, un envío colgado bloquea el bucle, y con él la gestión de stops, hasta que el vigilante mata el proceso a los
1 200 s. `expiresAfter` limita lo que el exchange hará con la orden, pero no la espera del hilo.

### A2-E-013 (P3): entradas límite que bloquean el hilo

`abrir()` espera hasta `espera_limite_seg` (20 s) por cada ALO, más la IOC de reserva. Varias entradas en el mismo
cierre de vela retrasan la gestión de las posiciones abiertas. En el ledger hay 47 ALO abiertas, de las que se
completaron 16 y se cancelaron 17.

---

## 13. PAPER–LIVE (`papel.py` MODELO 6 frente a Hyperliquid)

**Fuentes de la columna «ref.»:**

- **«oficial»:** documentación de Hyperliquid leída el 10/12/2026 (§20).
- **«verificado»:** consulta de solo lectura a `POST /info` del 10/12/2026 (`resultados/2A_hl_info_lectura.json`).
- **«SDK»:** código de `hyperliquid-python-sdk` 0.24.0.

La columna «sentido» dice si el simulado da un resultado mejor (optimista) o peor (pesimista) que el real.

| tema | papel.py | Hyperliquid | sentido | impacto hoy | ref. |
|---|---|---|---|---|---|
| disparo del stop | por la marca y, además, por la mecha de las velas de 1 min de operaciones (CP-M03) | por la marca | pesimista: puede saltar con una mecha que no mueve la marca | bajo; elección documentada | oficial |
| llenado del stop | barre el libro real (20 niveles y, si no basta, el agregado), con un tope de trigger ± 10 % | orden de mercado con un 10 % de tolerancia; un SL límite puede quedar en reposo si el precio salta | parecido; sin cola ni latencia | bajo (el bot usa `isMarket`) | oficial |
| tipos de trigger | todos se tratan como stop de mercado | `tpsl` sl o tp, de mercado o límite | — | ninguno: el bot solo usa `sl` con `isMarket` | — |
| límites en reposo (objetivos, ALO) | se llenan **enteras** si hay contrapartida o una vela posterior se imprimió peor | llenado parcial, con prioridad de cola | **optimista** | medio (MODELO 3, documentado) | — |
| ALO que cruza | se rechaza | se rechaza (`BadAloPx`) | igual | — | oficial |
| cloid duplicado | se rechaza | cloid único | igual | — | oficial y 3.º |
| mínimo de 10 $ | solo para lo que no es reduce-only | `MinTradeNtl` de 10 $; **la documentación no dice si reduce-only está exento** | posiblemente optimista | bajo: el bot filtra los objetivos < 10 $; un stop residual < 10 $ sigue **sin verificar** | oficial (no dice) |
| tick y tamaño | no se validan | `tickRejected`; tamaño a szDecimals | — | ninguno medido: el redondeo del bot cumple | oficial y verificado |
| margen insuficiente | RA-10: redimensiona la IOC a lo que cabe; < 10 $ → se rechaza; la límite en reposo → `marginCanceled` | `PerpMargin` («Insufficient margin to place order»); `marginCanceled` («insufficient margin to fill»); una orden puede llenarse en parte y cancelarse después por margen (página de TP/SL) | parecido | bajo (sin casos desde CP-M13) | oficial |
| liquidación | margen aislado, mmr = 1/(2·maxLeverage), al precio exacto; el funding no la mueve | por la marca, con tramos de margen; mantenimiento = ½ del margen inicial al apalancamiento máximo; respaldo por debajo de 2/3; en aislado, el pnl no realizado y el funding cambian el margen | **optimista** (precio exacto) | bajo con apalancamiento ≤ 2× | oficial |
| funding: tasa | **predicha** de la hora nueva (`ctx.funding`) | prima muestreada cada 5 s y promediada en la hora | ruido | bajo | **A2-E-012**, oficial y verificado |
| funding: precio | `oraclePx` (o `markPx` si falta) | tamaño × precio del **oráculo** × tasa | igual | — | oficial |
| funding: lectura de una operación | lista local sin tope | respuestas por rango con 500 elementos como máximo; `userFunding` es por rango | el simulado no ve el problema | solo en real | **A2-E-011**, oficial |
| PnL no realizado | con el mid | con la marca | 0-4 pb en las 10 del piloto | despreciable | verificado |
| bot parado (huecos) | repasa las velas de 1 min del hueco, **solo las 5 000 últimas**; sin deslizamiento en la mecha ni liquidación | el exchange sigue funcionando | **optimista** | medio en parones > 83 h | **A2-E-010**, oficial y verificado |
| funding de las horas perdidas | `fundingHistory`, hasta 168 h | — | correcto (< 500) | — | verificado |
| comisiones | creadora 0,015 %, tomadora 0,045 % | nivel base | igual | — | oficial (página de comisiones) |
| `expiresAfter` | no aplica | solo en real | — | ninguno en simulado | SDK y oficial |
| límite por dirección | no existe | 10 000 acciones de colchón + 1 por USDC negociado; las cancelaciones tienen un margen mayor | el simulado no lo ejercita | solo en real (lo vigila CP-A09) | oficial |

**Conclusión (de 2A, sin cambios):**

- La **protección** (disparo y llenado del stop) es razonablemente fiel o pesimista.
- Los sesgos **optimistas** están en los llenados en reposo, que siempre son enteros, en los huecos largos y en la
  liquidación.
- Las diferencias de **contabilidad** (funding) son pequeñas.
- Ninguna diferencia invalida por sí sola el simulado.
- El simulado **no puede ejercitar** los topes de respuesta ni el límite por dirección de la API real.

**Novedad respecto a 2A.** La documentación oficial muestra que una orden de Hyperliquid puede llenarse en parte y
cancelarse después por falta de margen. Por eso la fila «margen insuficiente» pasa de «posiblemente optimista / no
verificado» a «parecido».

---

## 14. Datos y exchanges

### Hyperliquid: topes de respuesta

| petición | tope | cómo se sabe | qué hace el bot |
|---|---|---|---|
| `candleSnapshot` | 5 000, las más recientes | oficial y verificado | `papel._velas_1m` y `_recuperar_hueco` no paginan (**A2-E-010**) |
| respuestas por rango (`fundingHistory`, `userFunding`…) | 500 elementos; se pagina con el último `startTime` | oficial; `fundingHistory` verificado (500 desde `startTime`) | `datos.descargar_funding` pagina bien; `Ejecutor.funding` hace una sola llamada (**A2-E-011**) |
| `userFills` | 2 000 recientes (10 000 accesibles por tiempo) | oficial | `Ejecutor.fills` lee una página; basta para la frecuencia del bot |
| `l2Book` | 20 niveles por lado (también con `nSigFigs` 3) | verificado | papel recurre al libro agregado si no basta |

### Límites de peso

`limitador.py` coincide punto por punto con la documentación oficial:

- 1 200 de peso por minuto y por IP;
- `l2Book`, `allMids`, `clearinghouseState`, `orderStatus`, `spotClearinghouseState` y `exchangeStatus` pesan 2;
- `userRole` pesa 60, y el resto 20;
- recargo por cada 20 elementos en `fundingHistory`, `userFunding`, `userFills`… y por cada 60 en `candleSnapshot`.

El limitador reserva 900 por minuto. Desde una IP compartida, un 429 puede llegar sin haber gastado peso propio: le pasó
a esta auditoría en la primera petición. El bot lo trata como un fallo de lectura y cuenta para el estado degradado
(A2-E-008).

### Hallazgos de datos

- **A2-E-010 (P2, reproducido).** Tras un parón de más de unas 83 h, `_recuperar_hueco` solo ve las 5 000 velas más
  recientes y no compara `velas[0]["t"]` con el principio del hueco. Los stops cruzados al principio del hueco se
  pierden o se llenan a otro precio.
- **A2-E-011 (P3, antes de real; evidencia parcial, confianza alta).** El tope de 500 de las respuestas por rango es
  oficial y `userFunding` es por rango. No se ha podido reproducir porque exige la dirección de una cuenta. El
  simulado no tiene tope y no puede detectarlo.
- **A2-E-012 (P3, reproducido).** Datos del 10/12/2026 a las 06:32 UTC:
  - BTC: tasa predicha 1,25e-05, frente a los pagados de las horas anteriores, de 3,25e-06 a 8,65e-06;
  - TRUMP: predicha −6,63e-05, frente a pagados de −3,97e-05 a −6,60e-05.

  No se midió el sesgo acumulado.
- **A2-S-013 (P3, estático).** El carry valora el funding de horas pasadas con la marca de ahora. La documentación dice
  que el pago usa el precio del oráculo de esa hora.
- **A2-S-011 (P3, estático).** La agresiva aborta toda la pasada ante un `requests.RequestException` o un JSON malo, y
  pierde las señales del resto del universo en ese cuarto de hora.

### Binance y Bybit

En lo revisado por A2 (el carry y la parte de ingeniería de la agresiva) solo hay GET públicos y listas blancas de
`/info`. `contexto_externo.py` y `historia_externa.py` no están en el alcance de A2.

---

## 15. Arquitectura y rendimiento

### Hilos

- bucle principal: órdenes, conciliación y gestión, en un solo hilo;
- descarga de velas, en fila desde la revisión del 29/11;
- archivo de velas y del libro;
- websockets de mercado y de ballenas;
- carry, con su candado propio (`carry.lock`);
- vigilante de cuelgue, que hace `os._exit(1)` a los 1 200 s.

El panel es otro proceso y solo lee archivos.

**Lock de `papel.py`.** El `RLock` solo lo usan `order`, `procesar` y `query_order`. `user_state` y
`frontend_open_orders` leen sin él, pero solo los llama el hilo principal. No se ha visto ninguna carrera.

### Bloqueos del hilo principal

- `abrir()`, hasta unos 20-25 s por entrada (A2-E-013);
- `resolver`, hasta unos 7 s, más la caducidad (solo en real);
- `Exchange` sin timeout (A2-E-009).

### Ledger y archivos de estado

Tiempos de lectura del ledger:

| ledger | `leer()` | `operaciones()` |
|---|---|---|
| 4,75 MB (7 483 eventos, el del repositorio) | 0,10 s | 0,14 s |
| 19 MB (tamaño de rotación) | 0,44 s | 0,78 s |

El bot lo lee entero dos veces por hora, cada 6 h y al arrancar. No es un problema.

Tamaño de los archivos de estado:

- `estado.json`: 212 KB.
- `papel.json`: 610 KB, con topes de 3 000 fills, 5 000 eventos de funding y 5 000 de historial.

### Crecimiento

- **A2-S-015:** `liga.eventos_aplicados` crece sin límite y se convierte de nuevo en set con cada evento (análisis
  estático). Hoy el coste es pequeño.
- **Fuera del alcance de A2:** `datos_mercado/` (unos 200 MB al mes) y `datos_lab_versiones/` (unos 4 GB al año).

### Apagado

**A2-S-012 (hipótesis).** `HiloCarry` es un hilo daemon y `bot.apagar()` no lo espera. `_salir()` hace `os._exit`, que
puede cortar entre `papel_spot.json` y `papel_carry.json`.

---

## 16. Persistencia y recuperación

### Cómo se simuló el corte

Se lanza una `BaseException`, que el bot no captura, y se arranca un `Gestor` nuevo con lo que quedó en disco.

- **Script:** `scripts/2A_reinicios.py`.
- **Resultados:** `resultados/2A_reinicios.json` y `resultados/2A_reinicios_extra.json`.

| # | punto del corte | al reiniciar | veredicto |
|---|---|---|---|
| R1 | antes de enviar la entrada | se cierra como «entrada sin ejecutar» | correcto |
| R2 | IOC ejecutada, sin respuesta | adopta la posición, pone stop y objetivos | correcto |
| R2b | ALO en reposo, sin respuesta | cancela la ALO huérfana (por el ledger) | correcto |
| R3 | llena, antes de enviar el stop | detecta que falta el stop, lo repone y avisa | correcto (unos segundos sin stop) |
| R4 / R4b | stop aceptado, antes de guardar | **2 stops, mercado congelado** toda la operación, aviso «¿otra instancia?»; con +2,49 R no pasa a sin pérdidas | **A2-E-002** |
| R5c | ampliación ejecutada, antes de anotarla | cuenta 0,075 frente a 0,05 de la operación: **0,025 sin stop**, congelado | **A2-E-002** |
| R6 | IOC de cierre ejecutada, antes de contabilizar | causa «stop-loss» en vez de «tiempo máximo» | A2-E-006 |
| R6b | justo después del evento `cierre` | segundo `cierre` en el ledger (`curva_valor` lo cuenta dos veces) | A2-E-006 |
| R7 | `estado.json` cortado o vacío | con `.bak`, recupera; sin `.bak`, `EstadoDanado`… y **el segundo arranque entra a ciegas** | **A2-E-003** |
| R7e | `estado.json` del repositorio | **JSON inválido**: le falta la `}` final | A2-E-003 |
| R8 | `papel.json` cortado o vacío | bucle de reinicios cada 30 s; no hay `.bak` | A2-E-007 |
| R9 | ledger con la última línea cortada | **el evento siguiente se pierde** | **A2-E-004** |
| R10 | `PermissionError` al rotar el ledger | la excepción sale de `registrar()` y el evento no se escribe | **A2-E-005** |
| R11 | dos instancias | la segunda falla con `InstanciaDuplicada` | correcto |

### Lo que está bien

- La operación se guarda antes de enviar.
- `orden_enviada` va al ledger antes del envío y con `fsync`. Es más fuerte que NautilusTrader, cuya documentación dice
  que la persistencia antes de enviar «no espera al almacenamiento duradero».
- Una respuesta dudosa se resuelve por cloid.
- Una entrada a medias se reconstruye desde la cuenta.
- Las órdenes huérfanas de operaciones cerradas se reconocen por el ledger.
- `compat.reemplazar` reintenta unos 10 s ante `PermissionError`.

### La debilidad

Lo que el gestor anota **después** de la respuesta se pierde si el proceso cae antes de guardar: el stop, los
objetivos, la ampliación y la causa del cierre.

Al reiniciar, la conciliación **no cruza los cloid de `orden_enviada` del ledger con las operaciones abiertas**. Por eso
toma por ajena una orden propia y congela.

- **NautilusTrader:** al arrancar, una orden que el exchange reporta y que falta en la caché se crea como orden externa
  con su `client_order_id`. Si no puede alinear el estado local con el informe de posición, el arranque falla cerrado.
- **Freqtrade:** supone que posee la cuenta y recomienda una subcuenta. El bot ya exige subcuenta en real
  (`verificar_subcuenta`).

**Recomendación:** al conciliar, adoptar las órdenes cuyo cloid figure en una `orden_enviada` de una operación todavía
abierta.

Para A2-E-006, NautilusTrader usa IDs deterministas en los eventos sintéticos, de modo que repetirlos tras un reinicio
los deduplica. El bot deduplica por `cierre_id` en `operaciones()`, pero no en `curva_valor`.

### Otros puntos

- Ni `guardar_json`, ni `papel._guardar`, ni el `.bak` (`shutil.copy2`) hacen `fsync` antes de `os.replace`.
- `confirmacion_piloto.json` se escribe sin escritura atómica (menor).
- **A2-S-012 (hipótesis):** el corte entre los dos archivos del carry (§15).
- **A2-S-022:** las copias a R2 son un `rclone sync` con un token que puede borrar. Una corrupción local o un servidor
  comprometido se propagan a la copia, y solo hay 14 días de versiones.

---

## 17. Ciberseguridad

### 17.1 Puerta a real y gates

**Cómo elige el exchange `crear_cliente` (`bot.py:2470-2530`):**

- **shadow:** `EjecutorShadow`. Cualquier envío, cancelación, consulta de la cuenta o cambio de apalancamiento lanza
  `ErrorShadow`.
- **simulado:** `Info` de solo lectura + `CuentaPapel`. Sin `Exchange` y sin claves.
- **real:** pasa por estas barreras, **antes de leer las claves**:
  1. `cerrojo_real.comprobar_arranque` (`INVESTIGACION = True` → `RealBloqueado`);
  2. `confirmacion_valida`, atada a la huella;
  3. `verificar_subcuenta` (`userRole` debe ser `subAccount` o `agent`);
  4. `verificar_propiedad_inicial`;
  5. comisiones de la cuenta.

**Uso del cliente firmante:**

- El único `Exchange` del bot está en `bot.py:2528`. Hay otro en `despliegue/campana_testnet.py`, que solo acepta la
  URL de testnet.
- Del cliente firmante, el bot solo usa `order`, `cancel`, `cancel_by_cloid`, `update_leverage` y `set_expires_after`.
- Un grep de los métodos de retirada y transferencia (`withdraw`, `usd_transfer`, `sub_account_transfer`,
  `vault_usd_transfer`, `send_asset`, `approve_agent`…) no encuentra ninguna llamada.
- La documentación oficial confirma que una API wallet solo firma: las retiradas las firma la wallet maestra.

**Gates (script `scripts/2B_gates.py`, 34 OK):**

- `transicion_automatica`, probada con las 169 parejas de estados, nunca acepta testnet ni real.
- Una tabla manipulada se rechaza (doble barrera).
- `aprobacion_humana="True"` (una cadena) se rechaza.
- `estado_efectivo` solo da `PILOTO_REAL` con `autorizada_real is True`.
- `config.json` con estados de testnet o real acaba en SOMBRA.
- `autorizada_real` falla cerrado ante un registro ilegible.
- El panel rechaza las 7 rutas prohibidas: modo, `real.habilitado`, `piloto_real`, `estados_estrategia`,
  `panel.tunel_sin_clave`, `red` y comisiones.

**Mutaciones:** de 21, se detectan 17.

**Límite del modelo de amenaza (de 2B).** `promociones.json` y `confirmacion_piloto.json` no llevan firma. La barrera
que no se puede saltar sin editar código es `cerrojo_real.INVESTIGACION`. Hay que revisarlo antes de pasar a real.

**Antes de real, según la documentación oficial:**

- usar una API wallet por proceso;
- no reutilizar la dirección de una API wallet dada de baja, porque al podar su estado de nonces se podrían repetir
  acciones firmadas antes;
- vigilar el límite de acciones por dirección (lo hace CP-A09).

**`/cerrarbot CONFIRMAR` por Telegram.** Solo cierra con reduce-only las posiciones del bot. Su único control de acceso
es el filtro de chat, que no tiene pruebas (A2-S-024).

**Veredicto:** con `8c7a665`, el simulado no puede enviar órdenes reales y el real no puede arrancar.

### 17.2 Panel

**Cómo se probó:**

- copia local en 127.0.0.1:18080, sin contraseña y con una contraseña de prueba (`scripts/2B_seguridad_panel.py`);
- en vivo, GET pasivos el 10/12/2026 a las 06:29 UTC (`resultados/2B_vivo_cabeceras.txt`).

**Lo que está bien:**

- **Cabeceras:** CSP estricta, `X-Frame-Options: DENY`, `nosniff`, `Referrer-Policy: no-referrer` y `no-store`.
- **CSRF con el Host correcto:** se rechaza sin token, con un token falso, con un Origin ajeno o con
  `Sec-Fetch-Site: cross-site` (403); con `text/plain` (415); con más de 4 KiB (413); y con un comando fuera de la
  lista (400).
- **Recorridos de ruta:** 12 probados, sin fugas.
- **Métodos:** OPTIONS, PUT, DELETE y TRACE dan 501, sin CORS.
- **Secretos:** 0 coincidencias en 24 rutas `/api/*`.
- **Frontal:** no usa `innerHTML` ni `eval`, y los textos van con `textContent`.
- **Mutaciones:** de 7 barreras rotas, las pruebas detectan las 7.

**Hallazgos.** OWASP se consultó el 10/12/2026.

- **A2-S-001 (P2, evidencia parcial, confianza media).**
  - **Qué pasa:** `es_local()` solo mira la IP y `_origen_valido()` acepta `Origin == http(s)://{Host}` con el Host
    que manda el cliente. `GET /` entrega el `X-Panel-Token`.
  - **Comprobado:** en la parte del servidor, un Host ajeno obtiene 200 con token, y un POST `/api/comando /pausa`
    obtiene 202 (sin contraseña).
  - **Sin comprobar:** la parte del navegador. Chrome 142 o posterior pide permiso de red local, y eso lo mitiga.
  - **Referencias:** OWASP CSRF Cheat Sheet (verificar el origen con cabeceras estándar, Fetch Metadata y cuidado al
    fiarse de Host); NCC Group Singularity; GitLab.
- **A2-S-002 (P2, reproducido, inmediata).**
  - **Qué pasa:** `/`, `/api/datos`, `/api/config` y `/api/diagnostico` responden 200 por el túnel sin credenciales ni
    Cloudflare Access, y no hay HSTS.
  - **Lo que no pasa:** no se filtran secretos, y los POST remotos dan 403.
  - **Referencia:** OWASP HSTS Cheat Sheet (`max-age=63072000; includeSubDomains`).
  - **Contexto:** la opción `panel.tunel_sin_clave` es temporal según CLAUDE.md.
- **A2-S-003 (P2, reproducido).**
  - **Qué pasa:** `config_panel.restaurar` cambia claves decisivas que no están en la lista blanca (`piramide`,
    `simulado.solo_mercados_piloto`, filtros, órdenes…), sin enseñarlas ni anotarlas.
  - **Referencia:** OWASP Mass Assignment Cheat Sheet: «Explicitly allow-list fields» y no fiarse de una lista de
    bloqueo (CWE-915).
- **A2-S-004 (P2, reproducido).**
  - **Qué pasa:** tras cloudflared, la IP de origen siempre es 127.0.0.1. Por eso 10 fallos remotos dan 429 también al
    acceso local durante 5 minutos.
  - **Referencia:** OWASP Authentication Cheat Sheet: el bloqueo no debe poder usarse para denegar el servicio a otros.
- **A2-S-005 (P3).** Una petición a medias sigue abierta a los 8 s. Referencia: OWASP DoS Cheat Sheet (ataques HTTP
  lentos y timeout absoluto de conexión).
- **A2-S-008 (P3).** El mensaje de error de `restaurar` sale troceado letra a letra.

### 17.3 Secretos, dependencias y despliegue

- **A2-S-010.** `ocultar_secretos` no cubre `gsk_…` ni `usuario:clave@` dentro de una URL. Referencias: OWASP Logging
  Cheat Sheet («Data to exclude») y Secrets Management Cheat Sheet.
- **Dependencias.** pip-audit 2.10.1 con el servicio de PyPI da 0 avisos (31 + 3 paquetes). OSV no se pudo consultar.
  Los requirements no llevan hashes.
  - **A2-S-009:** la huella no incluye las versiones del SDK ni de `eth-account`.
  - **A2-S-020:** el PC instala `requirements.txt` y no el bloqueado.
  - Referencia: OWASP Vulnerable Dependency Management Cheat Sheet.
- **Despliegue.**
  - **Lo que está bien:** usuario sin privilegios, cortafuegos solo para SSH, panel en 127.0.0.1 detrás del túnel,
    `.env` con permisos 600, entorno igual al bloqueado en el VPS, copias cifradas, `RestartPreventExitStatus=3` y
    paquetes de migración sin `.env`.
  - **Hallazgos:** A2-S-017 (systemd sin ficha de experimentos), A2-S-018 (cloudflared «latest» sin verificar; token
    en pantalla en Windows), A2-S-019 (endurecimiento mínimo; el panel corre con el mismo usuario y puede leer
    `.env`), A2-S-021 (scripts incoherentes) y A2-S-022 (copias que se pueden borrar).

### 17.4 IA

`noticias_ia.py` e `inteligencia.py` quedan fuera del alcance de A2. Solo como contexto: el diseño descrito en CLAUDE.md
(la IA solo recibe texto público y ningún módulo de decisión lee su salida) va en la línea de OWASP LLM01 (mínimo
privilegio y separar el contenido externo). Ni se ha auditado ni se ha probado.

---

## 18. Observabilidad

### Estados que parecen sanos y no lo son

1. **Operación en «cerrando» (A2-E-001).** El panel la muestra abierta y con stop, pero nadie la va a cerrar. Si el
   fallo fue de lectura, no hubo aviso.
2. **Mercado congelado tras un reinicio (A2-E-002).** Una vez por hora se avisa de «otra instancia» que no existe. La
   congelación dura toda la operación y apaga el trailing sin decirlo.
3. **Parada experimental tras un corte breve (A2-E-008 + A2-S-007).**
   - **Cómo salta:** `Ejecutor.degradado` salta con 5 errores seguidos, unos 75 s con lecturas cada 15 s. Cualquier
     `degradado` se convierte en el motivo `error` de la parada, que se escribe en el ledger y bloquea todas las
     entradas (`bot.py:1003`), también en simulado.
   - **Qué pasa después:** la ejecución se recupera sola tras 3 lecturas buenas, pero la parada no se levanta hasta
     que una persona envíe `/revisarparada CONFIRMAR-REVISION`.
   - **El aviso:** el Alertador solo emite `parada_experimental` y nunca llama a `resolver()`. Como `tg` nunca es
     `None`, con Telegram apagado la alerta se descarta.
   - **Lo que lo mitiga:** el mismo punto escribe `log_sis.error` y un incidente, y el taller y el panel muestran la
     parada.
   - **Resultado:** el simulado deja de operar en silencio para quien no abra el panel.
4. **Segundo arranque sin `estado.json` (A2-E-003).** Arranca «sano», pero con cero operaciones propias.
5. **Ledger (A2-E-004).** Un evento pegado a una línea rota no deja rastro propio.
6. **`conciliacion_pnl`.** La tolerancia mínima es de 1 $ porque el funding de las abiertas llega al cierre. Un desfase
   menor de 1 $ al día no se detecta. Una diferencia fuera de tolerancia también activa la parada (`divergencia`).
7. **`curva_valor`.** Puede contar dos veces un cierre duplicado (A2-E-006).

### Avisos y documentación

- **A2-S-006.** `_llamar` no mira `ok` ni el código HTTP: un 401 o un 429 de Telegram se dan por enviados.
  `despliegue/avisos.py` tiene el mismo fallo. La documentación de Telegram no se pudo abrir (host no permitido).
- **A2-S-014.** `supervisor.HILOS` está desfasado respecto al código.
- **A2-S-023.** `herramientas/probar-avisos.bat` tiene caracteres BEL y no envía nunca el aviso de prueba.
- **Menor, sin hallazgo propio.** `Ejecutor._alerta` usa `time.time()` en vez de `self.reloj`.

---

## 19. Pruebas

### Batería

1 511 pruebas OK en 100,7 s, en una copia con la red cortada (`resultados/2B_bateria_completa.log`).

### Cobertura de líneas

77 % del total (coverage.py, `concurrency=thread`). Por archivo:

| archivo | cobertura |
|---|---|
| `estados_estrategia` | 98 % |
| `liga` | 89 % |
| `configuracion` | 89 % |
| `promocion` | 77 % |
| `panel` | 77 % |
| `notificaciones` | 53 % |
| `comprobar` | 16 % |
| `informe` | 0 % |

### Señales de calidad

- No hay `assertTrue(True)`.
- 4 pruebas se saltan sin bash.
- `tests/__init__.py` corta la red, así que las pruebas son herméticas.

### Mutaciones de 2B

De 21 mutaciones, se detectan 17 y sobreviven 4:

- **2 de `config_panel`:** cada capa cubre a la otra.
- **1 equivalente:** el registro corrupto.
- **1 hueco real:** el filtro de chat de Telegram (A2-S-024).

Las 30 de `tests/mutaciones.py` no se han vuelto a lanzar.

### Lo que las pruebas no pueden detectar hoy

- Los topes de la API real (A2-E-010 y A2-E-011): el `MercadoFalso` y papel no los imitan.
- La transición `cerrando` → reintento (A2-E-001): no hay ninguna prueba de un cierre fallido seguido de ciclos
  normales.
- La adopción de órdenes propias tras un corte (A2-E-002) ni las líneas cortadas del ledger (A2-E-004).
- Lo de A2-S-016: `Host` y rebinding, el bloqueo compartido y `restaurar` fuera de la lista blanca.
- El modo real más allá del cerrojo. Es lo esperado mientras siga el cerrojo.

**Los scripts de esta auditoría sirven como base de pruebas de regresión:**

- `scripts/2A_cerrando_sin_reintento.py`;
- `scripts/2A_reinicios.py`;
- `scripts/2A_parada_por_degradado.py`;
- `scripts/2B_seguridad_panel.py`.

---

## 20. Fuentes externas

El registro completo, con la URL, el código HTTP, la fecha y lo que dice cada página, está en
`auditor2/resultados/A2_fuentes_consultadas.json`. Todas las páginas se descargaron el **10/12/2026** a una carpeta
privada y se trataron como datos no fiables.

| fuente | páginas | para qué | estado |
|---|---|---|---|
| Hyperliquid Docs (`hyperliquid.gitbook.io/hyperliquid-docs`, versión `.md`) | TP/SL, tipos de orden, límites de peticiones, funding, liquidaciones, margen, nonces y API wallets, endpoint info (y perpetuals), endpoint exchange, tick y lote, errores, comisiones | §12, §13, §14, §17 | **leídas enteras** (13 páginas, HTTP 200) |
| API pública `POST /info` (10/12/2026, 06:32 UTC) | `candleSnapshot`, `fundingHistory`, `l2Book`, `metaAndAssetCtxs`, `meta` | §13, §14 | consultada |
| hyperliquid-python-sdk 0.24.0 | `api.py`, `exchange.py` | §12 | código instalado |
| Freqtrade (`www.freqtrade.io/en/stable`) | configuration, stoploss, exchanges, faq, rest-api | §12, §16 | **leídas** |
| NautilusTrader (`nautilustrader.io/docs/latest`) | concepts/live, execution, execution/reconciliation, execution/policies | §12, §16 | **leídas** |
| Hummingbot (`docs.hummingbot.org`) | connectors | — | **no abierta:** redirige (301) a `hummingbot.org`, que el proxy bloquea; reintentada |
| OWASP Cheat Sheets (`cheatsheetseries.owasp.org`) | CSRF, Authentication, HTTP Headers, HSTS, Secrets Management, Logging, Mass Assignment, Denial of Service, Vulnerable Dependency Management | §17 | **leídas** |
| OWASP GenAI (`genai.owasp.org`) | LLM01 Prompt Injection | §17.4 (solo contexto) | leída |
| OWASP WSTG y Top 10 (`owasp.org`) | WSTG-INPV-17 Host Header Injection; Top 10 A01 | — | **no abiertas:** redirigen (308) a `wstg.owasp.org` y `top10.owasp.org`, que el proxy bloquea; reintentadas |
| De 2B, por buscador | NCC Singularity, GitLab DNS rebinding, Chrome LNA (solo el resumen), Cloudflare Access, rest-api de Freqtrade (espejo) | §17.2 | como estaban en 2B |
| De 2A, terceros | Chainstack, GoldRush y QuickNode | §14 | se conservan; ahora los confirma la fuente oficial |

### Qué cambió en los hallazgos

Script `scripts/A2_unir_hallazgos.py`; registro en `resultados/A2_union_cambios.json`. **No cambió la verificación de
ningún hallazgo.**

| hallazgo | cambio |
|---|---|
| A2-E-001 | + Freqtrade (`exit_timeout_count` y `emergency_exit`) y NautilusTrader (resultado desconocido en vuelo y `INFLIGHT_TIMEOUT`) |
| A2-E-002 | + NautilusTrader (órdenes externas adoptadas al arrancar), Freqtrade (la cuenta es suya) y Hyperliquid (`orderStatus` por cloid) |
| A2-E-003 | + NautilusTrader («fails closed»; un informe que falta no significa posición plana) |
| A2-E-006 | + NautilusTrader (IDs deterministas en los eventos sintéticos) |
| A2-E-009 | + Hyperliquid (`expiresAfter` y su coste de 5× en el límite por dirección) |
| A2-E-010 | + Hyperliquid («Only the most recent 5000 candles») y Freqtrade («only offers 5000 historic candles») |
| A2-E-011 | + Hyperliquid (500 elementos por respuesta de rango; `userFunding` es por rango; recargo de peso). **Confianza: media → alta.** La verificación sigue siendo evidencia parcial: no se ha reproducido con una cuenta |
| A2-E-012 | la fuente «citada por búsqueda; dominio bloqueado» se sustituye por la página de funding leída: prima promediada en la hora y pago con el oráculo |
| A2-S-001 | + OWASP CSRF Cheat Sheet. La fuente WSTG queda anotada como no abierta (redirección bloqueada) |
| A2-S-002 | + OWASP HSTS y Authentication Cheat Sheets. La fuente Top 10 queda anotada como no abierta |
| A2-S-003 | + OWASP Mass Assignment Cheat Sheet |
| A2-S-004 | + OWASP Authentication Cheat Sheet (bloqueo de cuenta usado para denegar el servicio) |
| A2-S-005 | + OWASP Denial of Service Cheat Sheet |
| A2-S-006 | la fuente de Telegram queda anotada como no abierta (host no permitido) |
| A2-S-009, A2-S-020 | + OWASP Vulnerable Dependency Management Cheat Sheet |
| A2-S-010 | + OWASP Logging y Secrets Management Cheat Sheets |

### Respuestas a preguntas que 2A dejó abiertas

- **Nonces y API wallets:** verificado (§12 y §17.1).
- **Coste de `expiresAfter`:** 5 veces el límite **por dirección** cuando se cancela por caducidad; no cambia el peso
  por IP.
- **Tope de `userFunding`:** 500 por respuesta de rango (oficial, sin reproducir).
- **IOC sin margen:** puede llenarse en parte y cancelarse después por margen (`marginCanceled`), o rechazarse entera
  (`PerpMargin`).
- **Sigue abierto:** si un stop reduce-only de menos de 10 $ se acepta (la documentación no lo dice) y el formato del
  429 en el SDK.

---

## 21. Validación experimental

Clasificación de cada afirmación del informe.

| afirmación | clase | soporte |
|---|---|---|
| «cerrando» no se reintenta y se pierde la gestión (A2-E-001) | reproducido | `2A_cerrando_sin_reintento.json`, escenarios A y B |
| Corte entre la respuesta y el guardado: 2 stops, congelación, 0,025 sin stop (A2-E-002) | reproducido | `2A_reinicios*.json`, R4, R4b y R5c |
| R1, R2, R2b, R3 y R11 correctos | reproducido | `2A_reinicios.json` |
| `estado.json`: protección de un solo uso; el del repositorio es inválido (A2-E-003) | reproducido | R7 y R7e |
| Línea cortada del ledger y `PermissionError` al rotar (A2-E-004, A2-E-005) | reproducido (el `PermissionError` se simuló; Windows real sin probar) | R9 y R10 |
| Causa reinventada y cierre duplicado (A2-E-006) | reproducido | R6 y R6b |
| `papel.json` dañado: bucle de reinicios (A2-E-007) | reproducido | R8 |
| Parada experimental tras unos 75 s de corte (A2-E-008) | reproducido | `2A_parada_por_degradado.json` |
| Tope de 5 000 velas y hueco no cubierto (A2-E-010) | reproducido (tope verificado en la API y en la documentación) | `2A_hl_info_lectura.json` |
| `userFunding` sin paginar (A2-E-011) | evidencia parcial | código + documentación oficial; sin cuenta para probarlo |
| Funding predicho frente a pagado (A2-E-012) | reproducido | `2A_hl_info_lectura.json` |
| `Exchange` sin timeout; ALO que bloquea (A2-E-009, A2-E-013) | estático | código + SDK; ledger |
| Puerta a real cerrada | reproducido (34 comprobaciones, 17 mutaciones) + estático (grep) | `2B_gates.txt`, `2B_mutaciones.txt` |
| Rebinding (A2-S-001) | evidencia parcial | servidor reproducido; navegador sin probar |
| Panel público (A2-S-002) | reproducido | `2B_vivo_cabeceras.txt` (GET pasivos) |
| `restaurar`, bloqueo compartido, timeout del servidor, `restaurar` troceado (A2-S-003, 004, 005, 008) | reproducido | `2B_seguridad_panel_*.txt`, `2B_gates.txt` |
| Telegram y Alertador (A2-S-006, A2-S-007) | reproducido | `2B_observabilidad.txt` |
| `ocultar_secretos` incompleto (A2-S-010) | reproducido | `2B_observabilidad.txt` |
| Huecos de pruebas y filtro de chat sin prueba (A2-S-016, A2-S-024) | reproducido | `2B_cobertura_report.txt`, `2B_mutaciones.txt` |
| BEL en `probar-avisos.bat` (A2-S-023) | reproducido (byte comprobado) | — |
| Despliegue, dependencias, carry, agresiva y liga (A2-S-009, 011, 013, 014, 015, 017-022) | estático | lectura del código y los scripts |
| Corte del carry entre sus dos archivos (A2-S-012) | hipótesis | — |
| `limitador.py` coincide con los pesos oficiales | estático + documentación oficial | `limitador.py:12-25` |
| El mapa de estados de orden cubre los 29 de la documentación | estático + documentación oficial | `ejecucion.py:27-35, 120` |
| Rendimiento del ledger (0,10-0,78 s) | reproducido | `2A_rendimiento_ledger.json` |
| PnL con el mid frente a la marca: 0-4 pb | reproducido | `2A_hl_info_lectura.json` |

---

## 22. Causas raíz

Son las de 2A y 2B unidas. Ninguna se ha eliminado.

1. **Estados intermedios sin dueño.**
   - `cerrando` no tiene transición de reintento (A2-E-001).
   - Lo que se anota tras la respuesta vive en memoria hasta el siguiente `guardar()` (A2-E-002, A2-E-006).
   - El diseño es «primero la operación al disco, luego la orden», pero no «primero la orden al disco, luego la
     respuesta».
2. **Dos fuentes de verdad que solo se cruzan al cerrar.** La propiedad de las órdenes está en `estado.json` y en el
   ledger. Solo se cruzan para las operaciones cerradas (A2-E-002). Los marcos de referencia concilian al arrancar
   contra el exchange y adoptan por `client_order_id`.
3. **Protecciones de persistencia a medias.**
   - `compat.reemplazar` no se aplica en la rotación del ledger (A2-E-005).
   - Hay `.bak` en `estado.json`, pero no en `papel.json` (A2-E-007).
   - La protección de `estado.json` borra su propia señal (A2-E-003).
   - El append del ledger no comprueba la frontera de línea (A2-E-004).
   - No hay `fsync` antes de `os.replace`.
   - El carry no espera al apagado (A2-S-012).
4. **El simulado no imita los límites de respuesta de la API** (A2-E-010, A2-E-011), así que las pruebas no pueden
   verlos.
5. **Disparadores pensados para real que se aplican igual en simulado** (A2-E-008).
6. **Se confía en la IP 127.0.0.1 como identidad** (A2-S-001, A2-S-004).
7. **Excepciones temporales que se quedan:** `tunel_sin_clave` (A2-S-002) y CP-M18 aplicado solo en el VPS
   (A2-S-020).
8. **Validación por lista parcial en vez de por diferencia completa** (A2-S-003).
9. **Se asume que los fallos llegan como excepciones** (A2-S-006, A2-S-011, y la lectura fallida sin aviso de
   A2-E-001).
10. **Integraciones a medias que la documentación da por hechas** (A2-S-007, A2-S-014, A2-S-021).
11. **Las barreras sin mutación propia acaban sin prueba** (A2-S-024, A2-S-016).

---

## 23. Lo NO verificado y limitaciones de acceso

### Acceso

- **Hummingbot:** `docs.hummingbot.org` redirige a `hummingbot.org`, que el proxy bloquea. No hay comparación con
  Hummingbot.
- **OWASP WSTG y Top 10:** `owasp.org` redirige a `wstg.owasp.org` y a `top10.owasp.org`, que el proxy bloquea. Se
  usaron las Cheat Sheets en su lugar.
- **Otros hosts sin acceso:** `core.telegram.org`, OSV (`api.osv.dev`) y `developer.chrome.com` (de este solo hay el
  resumen del buscador).
- **Panel en vivo:** solo GET pasivos, sin POST, carga ni fuzzing (por las reglas).
- **Real y testnet:** nada ejecutado. `userFills` y `userFunding` exigen una dirección de usuario y no se consultaron.

### Hyperliquid

- Si un stop reduce-only de menos de 10 $ se acepta: la documentación no lo dice.
- El formato del 429 en el SDK: el limitador lo detecta con `"429" in str(e)[:20]`.
- El tope de `userFunding`: es oficial, pero no se ha reproducido.

### Escenarios sin reproducir

- un corte durante `reemplazar_stop` (por análogo a R4: un stop extra y la congelación);
- un corte durante la cancelación de objetivos dentro de `cerrar()`;
- `float_to_wire` con un tamaño que no se puede representar;
- la parte del navegador del rebinding (A2-S-001).

### Windows (el bot corre allí)

Nada se ha ejecutado en Windows:

- el bloqueo con `msvcrt`;
- el WinError 5 real de la rotación;
- las escrituras con CRLF;
- los `.ps1` y `.bat` (solo análisis estático).

### Otros

- **`estado.json` vivo:** no se sabe si el del PC está dañado como el del repositorio.
- **`despliegue/campana_testnet.py`:** se leyó, pero no se ejecutó.
- **`tests/mutaciones.py`:** no se ha vuelto a lanzar.
- **`systemd-analyze`:** no se ha ejecutado, porque no hay VPS.
- **Lectura parcial:** `panel.py` (líneas 120-660) y las vistas de `panel_web/`, solo por búsqueda.
- **Fuera del alcance de A2** (solo contexto): `motor.py`, `riesgo.py`, `estrategia.py`, cerebro, laboratorio,
  noticias e inteligencia, el resto de la agresiva y `agresiva/tmi/`, `contexto_externo.py` e
  `historia_externa.py`.
