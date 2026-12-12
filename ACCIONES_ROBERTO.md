# Lo que tienes que hacer tú (fase 4 de la auditoría)

Todo esto está preparado en el código, pero necesita una clave tuya, una cuenta tuya o un arranque a mano. Claude no
pone ni ve ninguna clave. Ve en este orden; cada paso dice cómo comprobar que ha ido bien.

---

## 1. Contraseña del panel (CP-A16) y quitar el acceso sin contraseña (CP-E14)

Ahora mismo, por el túnel de Cloudflare cualquiera que tenga la dirección puede **ver** el panel (saldo, posiciones,
estrategias). No puede mandar nada, pero lo ve.

1. Abre el archivo `.env` de la carpeta del bot con el Bloc de notas.
2. Añade una línea (inventa una contraseña larga, por ejemplo de un gestor de contraseñas):
   `PANEL_PASSWORD=tu-contraseña-larga`
3. Guarda el archivo y reinicia el bot con `INICIAR.bat`.
4. **Comprueba:** abre el panel desde el móvil por el túnel. Te tiene que pedir usuario y contraseña (el usuario da
   igual; la contraseña es la de arriba). En este mismo PC (`http://127.0.0.1:8080`) sigue entrando sin pedirla.
5. Desde ese momento la opción `tunel_sin_clave` de `config.json` ya no hace nada (aunque siga escrita). Cuando lo
   hayas comprobado, dile a Claude «quita tunel_sin_clave» y la borra de `config.json` y del código.
6. (Opcional, más seguro) **Cloudflare Access**: en el panel de Cloudflare → Zero Trust → Access → Applications →
   Add an application → Self-hosted, con el nombre del túnel del bot, y una política «Allow» con tu correo. Así
   Cloudflare te pide un código por correo antes incluso de llegar a la contraseña del panel.

## 2. Avisos al móvil (CP-A11)

1. **Telegram:** en Telegram habla con `@BotFather`, escribe `/newbot` y sigue los pasos. Te da un *token*.
2. En `.env` añade `TELEGRAM_TOKEN=el-token`. Escribe cualquier cosa a tu bot nuevo en Telegram y luego haz doble
   clic en `herramientas\telegram-ver-chat-id.bat`: te dice tu *chat id*. Añádelo: `TELEGRAM_CHAT_ID=el-número`.
3. **Healthchecks** (te avisa si el bot se cae): crea una cuenta gratis en healthchecks.io, «Add Check», con
   *Period* 5 minutos y *Grace* 5 minutos. Copia la dirección que empieza por `https://hc-ping.com/...` y añádela a
   `.env`: `HEALTHCHECK_URL=https://hc-ping.com/...`. En la integración de Healthchecks elige Telegram o correo.
4. Reinicia con `INICIAR.bat`.
5. **Comprueba Telegram:** doble clic en `herramientas\probar-avisos.bat` → te debe llegar un mensaje.
6. **Simulacro de caída:** cierra la ventana del bot. En menos de 10 minutos te debe llegar el aviso de
   Healthchecks. Vuelve a abrir `INICIAR.bat` (Healthchecks te avisará de que ha vuelto).

## 3. Servidor (VPS) y copias de seguridad (CP-A12)

1. Sigue `despliegue/GUIA_HETZNER.md` para crear la máquina e instalar el bot.
2. En el servidor: `sudo bash /opt/bot-ballenas/despliegue/configurar_copias.sh`. Te pide los datos de Cloudflare R2
   y una **clave de cifrado**: déjala vacía la primera vez y te enseñará una nueva **una sola vez**. Guárdala en tu
   gestor de contraseñas: sin ella no se pueden recuperar las copias.
3. **Comprueba la copia:** `sudo bash /opt/bot-ballenas/despliegue/restaurar.sh --prueba`. Restaura en una carpeta
   aparte, sin tocar el bot, y debe decir «OK: la carpeta restaurada es idéntica a la copia».
4. **Copias que no se puedan borrar (F4-01):** cada semana la copia deja una foto completa en `semanales/AAAA-Wnn` que el
   script nunca borra, pero el token de R2 sí podría. En Cloudflare → R2 → tu cubo → *Settings* → *Bucket lock rules*,
   añade una regla para el prefijo `bot-ballenas-cifrado/semanales/` (o `bot-ballenas/semanales/` sin cifrado) con la
   retención que quieras (por ejemplo, 365 días). Para restaurar una semana: `restaurar.sh --semana 2026-W50 --prueba`.

## 4. Campaña en la testnet (CP-A10)

Prueba el código de órdenes del bot contra Hyperliquid de verdad, pero en la red de pruebas (dinero ficticio).

1. Entra en `https://app.hyperliquid-testnet.xyz`, conecta un monedero **nuevo, solo para pruebas** y pide fondos de
   prueba en la sección *Faucet*.
2. En *More → API* de la testnet crea una *API wallet* y copia su clave privada.
3. En `.env` añade (son nombres distintos a los del dinero real a propósito):
   `HL_TESTNET_DIRECCION=0x...tu-dirección-de-testnet` y `HL_TESTNET_API_WALLET_KEY=0x...la-clave-de-la-api-wallet`
4. Primero, en el simulado (no sale nada del PC): `.venv\Scripts\python despliegue\campana_testnet.py --simulado`
5. Luego en la testnet: `.venv\Scripts\python despliegue\campana_testnet.py --testnet`
6. **Comprueba:** al final dice «10 de 10 escenarios superados» y deja el detalle en `registro\campana_testnet_*.json`.
   Si alguno falla, pásale ese archivo a Claude.

## 5. Límites más prudentes para el dinero real (CP-M08 y CP-M09)

Solo cambian el modo **real** (hoy no se usa). El simulado sigue exactamente igual. Ya están escritos en
`config.json` (`piloto_real`) y en `riesgo.py` (`TECHOS_REAL`):

| | Antes (real) | Ahora (real) |
|---|---|---|
| Riesgo por operación | 3 % | 1 % |
| Riesgo abierto máximo | 9 % | 3 % |
| Posiciones a la vez | 6 | 3 |
| Apalancamiento máximo | 5× | 2× |
| Pérdida máxima del piloto | 116 $ | 46 $ |
| Pérdida diaria máxima | 10 % | 3 % |
| Monedas | todas | BTC, ETH y SOL |

Por seguridad, el reinicio desde el panel (`/aplicarconfig`) **no** acepta cambios del piloto real: para que el bot
los cargue hay que **cerrar la ventana del bot y abrir `INICIAR.bat`**. Hasta que lo hagas, el panel no podrá aplicar
otros cambios de configuración (te dirá que hace falta un arranque manual).

**Comprueba:** abre `config.json` con el Bloc de notas y busca `"piloto_real"`: debe tener los valores de la tabla.
Después del arranque con `INICIAR.bat`, `bot.log` dice «Bot en marcha · SIMULADO» como siempre (el modo no cambia).
