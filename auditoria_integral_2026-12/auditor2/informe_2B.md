# Informe 2B: ingeniería de software, ejecución y seguridad

**Auditoría integral independiente, auditor 2, parte 2B.** Repositorio `bot-ballenas`, commit `8c7a665`. Trabajo hecho entre el 9 y el 10/12/2026.

- **Archivos de esta parte:**
  - `hallazgos_2B.jsonl`: 24 hallazgos, A2-S-001 … A2-S-024.
  - `cobertura_2B.tsv`.
  - `scripts/2B_*.py`.
  - `resultados/`.
- **Cómo se trabajó:** todo lo que ejecuta código del bot se lanzó con `nice` sobre copias privadas del repositorio (en la carpeta privada del auditor).
- **Lo que no se ha hecho:**
  - Ninguna orden, ni real ni de testnet. `campana_testnet.py` se leyó, pero no se ejecutó.
  - Ninguna llamada a `/exchange`.
  - Ningún POST al panel en vivo. En vivo solo hubo GET pasivos, con cabeceras y código de estado.
  - No se ha usado ningún LLM externo.
  - No se ha tocado git ni la carpeta del bot.
- **Secretos:** no se ha impreso ninguno. El token del panel en vivo se guardó enmascarado.

## 1. Resumen

| Severidad | Número de hallazgos | Hallazgos |
|---|---|---|
| P0 | 0 | — |
| P1 | 0 | — |
| P2 | 4 | A2-S-001, A2-S-002, A2-S-003, A2-S-004 |
| P3 | 20 | El resto |

**La puerta hacia testnet o real aguanta.** Ninguna transición automática, ningún valor de `config.json`, ningún botón del panel y ninguna promoción de la liga llevan a `PILOTO_REAL` ni a `CANDIDATO_TESTNET`. El arranque en real sigue bloqueado por `cerrojo_real.INVESTIGACION` antes de leer ninguna clave. Lo comprueban 34 verificaciones reproducidas y 17 mutaciones detectadas.

**Lo más grave está en el panel, no en los gates:**

1. **A2-S-001 (P2): el panel no valida la cabecera `Host`.** Con la configuración de hoy, sin `PANEL_PASSWORD`, una web que haga DNS rebinding a 127.0.0.1 desde el navegador del PC entra como «local». Así obtiene el token y puede:
   - pausar el bot;
   - reiniciarlo;
   - lanzar el laboratorio;
   - restaurar copias de la configuración;
   - guardar cambios de configuración de la lista blanca.

   La parte del servidor está reproducida. La del navegador no: Chrome 142 o posterior pide permiso de red local, y eso la mitiga.
2. **A2-S-002 (P2): el panel en vivo es público.** Lo he comprobado hoy con GET pasivos: `/api/datos`, `/api/config` y `/api/diagnostico` responden 200 sin credenciales ni Cloudflare Access, y no hay HSTS. No se filtran secretos: hay 0 coincidencias en 24 rutas de la copia local. Los POST remotos se rechazan con 403.
3. **A2-S-003 (P2): restaurar una copia cambia más de lo que muestra.** `config_panel.restaurar` cambia en silencio claves decisivas que no están en la lista blanca (piramide, `simulado.solo_mercados_piloto`, filtros, órdenes…). No las enseña y no las anota en el registro.
4. **A2-S-004 (P2): un bloqueo remoto deja también fuera el acceso local.** Con contraseña, 10 fallos llegados por el túnel bloquean 5 minutos a todos, también al acceso local, porque tras cloudflared la IP de origen siempre es 127.0.0.1.

**Lo que queda pendiente** está en el apartado 11.

## 2. Gates y promoción

Script: `scripts/2B_gates.py`. Resultado: `resultados/2B_gates.txt` (34 OK, 2 hallazgos, 3 informativos).

| Comprobación | Resultado |
|---|---|
| `transicion_automatica` probada con las 169 parejas de estados | Nunca acepta testnet ni real |
| Doble barrera: tabla manipulada con SOMBRA→PILOTO_REAL y SOMBRA→CANDIDATO_TESTNET | Rechazadas las 2 |
| Transición manual con `aprobacion_humana="True"` (una cadena, no el booleano) | Rechazada |
| `estado_efectivo` en real, con la liga a `SIMULADO_APROBADO` | Solo `autorizada_real is True` da PILOTO_REAL. `"True"`, `1` y `{...}` dan SOMBRA |
| `config.json` con PILOTO_REAL, CANDIDATO_TESTNET, SIMULADO_APROBADO o un valor basura | Todos acaban en SOMBRA. Las archivadas no se reactivan |
| `Registro.aprobar` | Rechaza `real_habilitado` sin pasar por `apta_revision`, el carry en cualquier etapa y una aprobación sin `--por` |
| `autorizada_real` | Con 5 huellas mal formadas da False; con un registro ilegible da False (falla cerrado); para el carry siempre da False |
| `promociones.json` editado a mano con `real_habilitado` y la huella actual | `autorizada_real = True` (solo informativo) |
| `cerrojo_real.comprobar_arranque("real")` | Lanza `RealBloqueado` |
| Confirmación local del piloto ausente | No es válida |
| `entorno_investigador` | Quita `HL_*` y `*PRIVATE*` |
| Panel: modo, `real.habilitado`, `piloto_real`, `estados_estrategia`, `panel.tunel_sin_clave`, `red`, comisiones | Las 7 rutas se rechazan |
| `config_decisiva` | Cambia con el riesgo y no cambia con el feed |
| `hash_codigo` | Igual en una copia exacta; distinto al tocar `liga.py`; falla cerrado si falta un archivo |
| Claves de la huella que `sin_secretos` enmascaría | Ninguna |
| `restaurar` | Hallazgo **A2-S-003** |
| Mensaje de error de `restaurar` | Sale troceado letra a letra (**A2-S-008**) |
| Dependencias en la huella | No están (**A2-S-009**) |

**Límite del modelo de amenaza.** `promociones.json` y `confirmacion_piloto.json` no llevan firma. Quien pueda escribir en la carpeta del bot puede fabricarlos. La barrera que no se puede saltar sin editar código es `cerrojo_real.INVESTIGACION`. Es coherente con el diseño: la CLI tampoco autentica a la persona. No lo cuento como hallazgo, pero hay que tenerlo en cuenta antes de pasar a real.

## 3. Seguridad del panel

Las pruebas se hicieron contra una copia local en 127.0.0.1:18080, con las noticias y la IA apagadas y sin `.env`. El panel se arrancó dos veces, sin contraseña y con una contraseña de prueba.

- **Script:** `scripts/2B_seguridad_panel.py`.
- **Resultados:** `resultados/2B_seguridad_panel_sin_clave.txt` y `resultados/2B_seguridad_panel_con_clave.txt`.
- **GET pasivos en vivo:** `resultados/2B_vivo_cabeceras.txt`.

| Prueba | Sin clave | Con clave |
|---|---|---|
| Cabeceras en `/`: CSP estricta, `X-Frame-Options: DENY`, `nosniff`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store` | Presentes. No hay HSTS (en local no corresponde; en vivo falta) | Igual |
| Host ajeno: GET `/` (con token) y `/api/datos` | **200, con token (A2-S-001)** | 401 sin credenciales |
| Host ajeno: POST `/api/config` (previsualizar) y `/api/comando /pausa` con token y Origin del atacante | **200 / 202** | Solo con la contraseña |
| CSRF con el Host correcto: sin token, token falso, Origin ajeno, `Sec-Fetch-Site: cross-site`, `text/plain`, cuerpo > 4 KiB, comando fuera de la lista | 403 / 403 / 403 / 403 / 415 / 413 / 400 | Igual |
| Túnel (`Cf-Connecting-Ip`): GET | 200 (`tunel_sin_clave`) | 401 |
| Túnel: POST `/api/comando` y `/api/incidente` con el token público | 403 | — |
| 12 recorridos de ruta (`/assets/..`, `%2e%2e`, `..%2f`, `/api/velas?moneda=../..`, `%00`…) | 404 / 400, sin fugas | Igual |
| OPTIONS, PUT, DELETE y TRACE | 501, sin `Access-Control-Allow-Origin` | Igual |
| Patrones de secretos en 24 rutas `/api/*`: clave 0x64, token de Telegram, `gsk_`, `NOMBRE=valor` | 0 coincidencias | — |
| Petición a medias | Sigue abierta a los 8 s (**A2-S-005**) | Igual |
| 11 fallos de contraseña por el túnel, y después la clave buena | — | **429 también en local (A2-S-004)** |

**Frontal (`panel_web/`).**
- No usa `innerHTML`, `eval` ni `new Function`: solo aparecen en comentarios.
- `dom.h` mete los textos con `textContent`.
- Los enlaces de noticias llevan `rel="noopener noreferrer nofollow"`, y además la CSP bloquea los enlaces `javascript:`.
- `localStorage` solo guarda el tema y el modo experto.
- El token va en una etiqueta `<meta>` de `index.html`. Eso es lo que hace posible A2-S-001.
- El panel clásico (`/clasico`) está retirado. CLAUDE.md aún lo menciona.

**Panel en vivo, 10/12/2026 a las 06:29 UTC, GET pasivos.**
- `/`, `/api/datos`, `/api/config` y `/api/diagnostico` responden HTTP/2 200 sin credenciales.
- Las cabeceras de seguridad son las mismas que en local, con `server: cloudflare`.
- Faltan `strict-transport-security` y `cf-access`.

**Mutaciones del panel.** Se rompieron 7 barreras, una cada vez: `es_local`, Origin, Sec-Fetch-Site, token, Basic, freno de fuerza bruta y túnel con contraseña. Las pruebas detectaron las 7.

## 4. Dependencias

- **pip-audit 2.10.1 con el servicio PyPI:** 0 avisos conocidos.
  - `requirements-bloqueado.txt`: 31 paquetes.
  - `requirements.txt`: 3 paquetes.
  - Resultados: `resultados/2B_pip_audit_*.json` y `resultados/2B_dependencias.md`.
- **OSV (`api.osv.dev`):** no consultado, porque el proxy de la sesión lo rechaza. Sin verificar por esa vía.
- **Hashes:** los requirements no llevan hashes.
- **Windows:** el PC instala `requirements.txt` y no el bloqueado (**A2-S-020**).
- **Huella:** no incluye las versiones de `hyperliquid-python-sdk` 0.24.0 ni de `eth-account` 0.13.7 (**A2-S-009**).

## 5. Despliegue y operación

He leído enteras las 14 unidades de systemd, todos los `.sh` y `.ps1`, `INICIAR.bat` y los 19 `.bat`.

**Lo que está bien:**
- **Instalación en VPS:**
  - usuario sin privilegios y cortafuegos solo para SSH;
  - el panel queda en 127.0.0.1 detrás del túnel;
  - `.env` con permisos 600 y claves pedidas sin eco.
- **Entorno de Python en el VPS:** comprobación de que coincide con el bloqueado (CP-M18) y validación de la configuración antes de arrancar.
- **Copias:** cifradas con rclone crypt (CP-A12).
- **`RestartPreventExitStatus=3`.**
- **Paquetes de migración y actualización:** excluyen `.env`, y el de actualización lo verifica.

**Lo que falla:**

| Hallazgo | Problema |
|---|---|
| A2-S-017 | systemd y las tareas de Windows lanzan el laboratorio y la investigación sin pasar por la ficha de `experimentos`. Lo mitiga `busqueda_congelada` |
| A2-S-018 | cloudflared se instala desde «latest» sin verificarlo, y el script de Windows muestra el token en pantalla |
| A2-S-019 | Las unidades de systemd tienen un endurecimiento mínimo. El panel lo ejecuta el mismo usuario que el bot y puede leer `.env` |
| A2-S-020 | El PC instala el entorno sin el archivo bloqueado |
| A2-S-021 | `actualizar_vps.sh` activa el recordatorio de Oracle en cualquier proveedor, y `restaurar.sh` manda arrancar el servicio del carry, que está retirado |
| A2-S-022 | Las copias a R2 son un espejo que se puede borrar, con solo 14 días de versiones |
| A2-S-023 | `herramientas/probar-avisos.bat` tiene caracteres BEL (0x07) en lugar de `\a` y no funciona nunca |

## 6. Observabilidad

Script: `scripts/2B_observabilidad.py`. Resultado: `resultados/2B_observabilidad.txt`.

- **A2-S-006: Telegram se da por enviado aunque lo rechacen.** `_llamar` no mira `ok` ni el código HTTP. Una respuesta 401 queda sin rastro, con `activo=True`. `despliegue/avisos.py` tiene el mismo fallo. Hoy no se nota, porque Telegram no está configurado.
- **A2-S-007: el Alertador casi no se usa.** Su catálogo tiene 9 tipos, pero solo se emite `parada_experimental` y nunca se llama a `resolver()`. Además, como `tg` nunca es `None`, con Telegram apagado la alerta se descarta. Lo mitiga que el mismo punto escribe `log_sis.error` y un incidente.
- **A2-S-010: `ocultar_secretos` deja pasar dos formatos.** Enmascara el token de Telegram (también dentro de la URL de una excepción de `requests`), las claves 0x, Authorization, `PANEL_PASSWORD=` y hc-ping. No enmascara `gsk_…` (Groq) ni `usuario:clave@` dentro de una URL.
- **A2-S-014: `supervisor.HILOS` está desfasado** respecto al código: candado del carry y frecuencia de noticias.
- **A2-S-015: `eventos_aplicados` de la liga crece sin límite** en `liga_estado.json`, y en cada evento se convierte de nuevo en set (`liga.py:433`, `444-457`, `479`). Hoy el coste es pequeño, pero crece con el tiempo. Es análisis estático.

## 7. Calidad de las pruebas

**Batería completa:** 1511 pruebas OK en 100,7 s, en la copia y con la red cortada (`resultados/2B_bateria_completa.log`).

**Cobertura de líneas:** 77 % del total, medida con coverage.py y `concurrency=thread` (`resultados/2B_cobertura_report.txt`).

| Archivo | Cobertura |
|---|---|
| estados_estrategia | 98 % |
| carry/papel_spot | 99 % |
| carry/ejecucion | 94 % |
| alertas, supervisor | 100 % |
| configuracion | 89 % |
| liga | 89 % |
| observabilidad | 89 % |
| promocion | 77 % |
| panel | 77 % |
| agresiva/motor | 77 % |
| despliegue/campana_testnet | 61 % |
| notificaciones | 53 % |
| comprobar | 16 % |
| informe | 0 % |

**Señales de calidad:**
- No hay `assertTrue(True)`.
- Solo 2 métodos de prueba no tienen un assert visible, y los dos comprueban con funciones auxiliares que lanzan excepción.
- Hay 4 pruebas que se saltan sin bash (`test_despliegue`). En Windows, las pruebas de los scripts de despliegue no se ejecutan.
- `tests/__init__.py` corta la red.

**Mutaciones propias** (`scripts/2B_mutaciones.py`, `resultados/2B_mutaciones.txt`). Complementan las 30 de `tests/mutaciones.py`, que no se han vuelto a lanzar.

- Se probaron 21 mutaciones: 17 detectadas y 4 sobreviven.
- Una de las 17 es «real sin `BOT_REAL_CONFIRMADO`». Al principio sobrevivió, pero era un fallo de mi selección de pruebas. Repetida con `test_configuracion`, se detecta.

Las 4 que sobreviven:

| Mutación | Lectura |
|---|---|
| Registro de promociones corrupto que autoriza | Equivalente en la práctica: un registro corrupto se carga vacío |
| `config_panel`: primer filtro de rutas prohibidas, quitado | Cada capa sobrevive sola porque la otra la cubre. Ninguna prueba ejercita cada capa por separado |
| `config_panel`: defensa extra de rutas prohibidas, quitada | Igual que la anterior |
| Telegram acepta comandos de cualquier chat | **Hueco real (A2-S-024):** ninguna prueba llama a `Telegram.comandos()` |

**Zonas sin pruebas** (A2-S-016):
- Host y rebinding.
- Bloqueo compartido por fuerza bruta.
- `restaurar` fuera de la lista blanca.
- `informe.py` y `comprobar.py`.
- Rechazos de Telegram.
- El modo real, más allá de la validación y el cerrojo. Es lo esperado mientras siga el cerrojo.

## 8. Carry

He leído enteros los 6 archivos.

**Lo que está bien:**
- No hay código de órdenes.
- `terreno` solo hace POST a `/info` y con una lista blanca de 4 tipos.
- Solo arranca en simulado: lo comprueban `bot.iniciar_carry` y `modo_permitido`, que relee `config.json` en cada pasada.
- Tiene candado propio (`carry.lock`).
- `promocion.estado_carry` nunca da real, y `Registro.aprobar("carry")` lo rechaza.
- El hilo no muere ante un fallo (RA-09).
- La caja de la cuenta ficticia es coherente.
- `abrir_par` deshace o congela y nunca deja una pata sin avisar.

**Problemas:**
- **A2-S-012:** el apagado del bot no espera al hilo del carry. Un `os._exit` puede cortar entre los dos archivos de estado. Es una hipótesis.
- **A2-S-013:** el funding atrasado se valora con la marca actual, y la comisión de igualar las patas no se suma a `comisiones_apertura`.

**Cuenta agresiva (parte de ingeniería).**
- Hace lo mismo que el carry: lista blanca de `/info`, solo GET a las velas de Binance, se para fuera de simulado, usa `agresiva.lock` y escribe de forma atómica.
- **A2-S-011:** un fallo de red sin normalizar (`requests.Timeout`) o un JSON malo aborta la pasada, y se pierden las señales del resto del universo en ese cuarto de hora.

## 9. Fuentes consultadas

Todas se consultaron de verdad, pero a través del buscador. `developer.chrome.com` no se pudo abrir desde la sesión.

| Tema | Fuentes |
|---|---|
| DNS rebinding y validación de `Host` | [NCC Group, Singularity: Preventing DNS Rebinding Attacks](https://github.com/nccgroup/singularity/wiki/Preventing-DNS-Rebinding-Attacks); [GitLab, comprobación de DNS rebinding](https://docs.gitlab.com/user/application_security/api_security_testing/checks/dns_rebinding_check/); [OWASP WSTG-INJT-17, Host Header Injection](https://owasp.org/www-project-web-security-testing-guide/latest/4-Web_Application_Security_Testing/07-Injection_Testing/17-Testing_for_Host_Header_Injection) |
| Chrome Local Network Access (prompt desde Chrome 142; protege también el loopback) | [developer.chrome.com/blog/local-network-access](https://developer.chrome.com/blog/local-network-access) (resumen del buscador); [tesis de la Radboud sobre LNA y rebinding](https://www.cs.ru.nl/masters-theses/2026/S_van_Ieperen___Local_Network_Access_Standard_A_Security_Evaluation.pdf) (resumen del buscador) |
| Cloudflare Tunnel con Access | [Publicar una aplicación propia con Access](https://developers.cloudflare.com/cloudflare-one/access-controls/applications/http-apps/self-hosted-public-app/); [Aplicaciones propias](https://developers.cloudflare.com/cloudflare-one/applications/configure-apps/self-hosted-apps/) |
| Freqtrade, para comparar | [docs/rest-api.md, espejo](https://codeclimate.com/github/freqtrade/freqtrade/docs/rest-api.md/source). La API escucha en 127.0.0.1 por defecto, con usuario, contraseña y JWT obligatorios y CORS vacío. Aquí, en cambio, sin contraseña basta con la IP local |
| Avisos de las dependencias | pip-audit con el servicio PyPI (ejecutado). OSV no estuvo disponible |
| Control de acceso | [OWASP Top 10](https://owasp.org/Top10/), A01 Broken Access Control |

## 10. Causas raíz comunes

1. **Se confía en la IP 127.0.0.1 como identidad.** Es la causa de A2-S-001 y A2-S-004. Detrás de un túnel o tras un rebinding, la IP local no prueba quién es el cliente. Hace falta autenticar siempre, o al menos fijar una lista blanca de `Host` y llevar contadores separados para lo local y lo que llega por el túnel.
2. **Excepciones temporales que se quedan.** `tunel_sin_clave` (A2-S-002) y CP-M18 aplicado solo en el VPS (A2-S-020).
3. **Validaciones por lista parcial en vez de por diferencia completa.** Es la causa de A2-S-003.
4. **Se asume que los fallos llegan como excepciones.** Telegram responde con un JSON con `ok:false` (A2-S-006), y la cuenta agresiva trata las excepciones de `requests` como si fueran de la API (A2-S-011).
5. **Integraciones a medias que la documentación da por hechas.** El Alertador (A2-S-007), `supervisor.HILOS` (A2-S-014) y los scripts de VPS (A2-S-021).
6. **Las barreras sin mutación propia acaban sin prueba.** El filtro de chat de Telegram (A2-S-024).

## 11. Lo que NO se ha verificado

- **La parte del navegador en el DNS rebinding.** No he montado un DNS que cambie de respuesta ni he probado un navegador real. Tampoco sé qué navegador ni qué versión usa Roberto. Por eso A2-S-001 tiene confianza media.
- **OSV y los avisos de GitHub sobre las dependencias:** el host está bloqueado. Solo hay resultado de la base de PyPI.
- **POST, carga y fuzzing contra el panel en vivo:** no se hacen, por las reglas.
- **`despliegue/campana_testnet.py`:** no se ha ejecutado, ni `--testnet` ni `--simulado`. El modo `--simulado` lee precios de mainnet y escribe en el `registro/` del repositorio.
- **`tests/mutaciones.py`:** no se ha relanzado. Su resultado de 30 de 30 viene de CLAUDE.md.
- **`systemd-analyze security` y una instalación real en Ubuntu:** no hay VPS.
- **Scripts de PowerShell y `.bat`:** solo análisis estático, porque no hay Windows. El byte BEL sí está comprobado.
- **`panel.py`, líneas 120-660:** revisión por búsqueda de operaciones sensibles, no lectura línea a línea.
- **`panel_web/`:** revisión por búsqueda de sumideros, más `dom.js`, `api.js` y `estado.js`. Las 28 vistas no se han leído enteras.
- **Hallazgos no reproducidos:** A2-S-011 y A2-S-013 son análisis estático, y A2-S-012 es una hipótesis.
