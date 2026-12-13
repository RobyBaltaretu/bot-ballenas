# Cobertura de los 104 hallazgos de la auditoría integral de diciembre de 2026

Generada el 13/12/2026 a partir de `consolidacion/registro_consolidado.jsonl` (104 hallazgos principales; los 11
agrupados van entre paréntesis junto a su principal) y de la tabla de `CORRECCIONES_AUDITORIA.md`.

- **103 hechos** con su tarea, su commit y su prueba (que falla sin el arreglo).
- **1 fuera del encargo:** A2-S-002 (contraseña del panel, Cloudflare Access y HSTS), que lo pone Roberto (F0-03).
- «Hecha» quiere decir que el arreglo está en el código y probado aquí, no que se haya medido el efecto en el PC.
  Quedan por ejecutar allí, con datos reales: el laboratorio con la población de producción (F2-01), el estudio de
  régimen con IC por días (F2-03), `agresiva.historia --universo hl` y `--sin-techo-stop` (F2-06), la paridad del TMI
  con un CSV de TradingView y la IA de noticias contra Groq (F3-02).
- F6-02 está preparada y sin registrar; F6-01 (revisión independiente) y F6-03 (testnet) las hacen otros.
- Ninguna corrección pausa, impide ni reduce las entradas del simulado.

| Hallazgo | Sev. | Título | Tarea(s) | Estado |
|---|---|---|---|---|
| A1-G-101 | P3 | El TMI (Pine y capa A) decide al cierre de la vela si la mecha llegó antes que la rotura: la mi | F2-06 | hecha |
| A1-G-102 | P3 | Capa B del TMI: la comprobación de liquidación (0,8/apal) ignora el margen de mantenimiento y n | F2-06 | hecha |
| A1-G-103 | P3 | tmi_historia: caida_max_pct de la capa B (182,8 %) se calcula sobre la curva acumulada con rein | F2-06 | hecha |
| A1-G-104 | P3 | Analista del TMI: rr_objetivo se mide desde el cierre y con el techo siguiente, no desde la ent | F2-06 | hecha |
| A1-G-105 | P2 | Agresiva v5: la señal ruptura_15m (largos, stop ≥ 2 %) no tiene ventaja neta de costes; negativ | F2-06 | hecha |
| A1-G-106 | P3 | Agresiva: los backtests miden un universo distinto del que se opera (20-25 monedas por volumen  | F2-06 | hecha |
| A1-G-107 | P3 | Agresiva: los controles no miden la señal: la gemela solo separa el tamaño y las piernas de ref | F2-06 | hecha |
| A1-G-109 | P3 | Reglas v3/v4/v5 elegidas mirando todo el periodo y con muestras en vivo pequeñas (retroceso n = | F2-06 | hecha |
| A1-G-110 | P3 | Stop: el filtro 'stop ≥ 2 %' y el techo del 3 % se contradicen; en vivo 30 de 42 operaciones v5 | F2-06 | hecha |
| A1-G-111 | P3 | Agresiva: el apalancamiento no se comprueba contra el stop; con maxLeverage 20 (SOL, XRP) la li | F2-06 | hecha |
| A1-G-112 | P3 | vela_disparo toma el extremo MENOS adverso entre Hyperliquid y Binance: con diferencia de base  | F2-06 | hecha |
| A1-G-113 | P3 | Riesgo del 5 % por operación con R ≤ 0: quiebra casi segura en meses (Monte Carlo 43 % a 90 día | F2-06 | hecha |
| A1-G-114 | P3 | TMI: la paridad con TradingView no está demostrada; la réplica en Python sí coincide con una im | F2-06 | hecha |
| A1-G-115 | P3 | TMI en vivo con historia corta: niveles de 15 min/1 h solo desde ~50 días y escalera semanal he | F2-06 | hecha |
| A1-Q-001 (+ A3-I-001) | P1 | El laboratorio semanal se cae desde el 30/11: con_aprendizaje llama a Memoria.valorar, que P01- | F0-01 | hecha |
| A1-Q-002 | P2 | El laboratorio valida una población de operaciones distinta de la que se opera: no simula los f | F2-01 | hecha |
| A1-Q-003 | P2 | fuerza_4h tal como se opera no puede acumular evidencia: ~9,5 operaciones al año y el régimen d | 0.3, F2-04 | hecha |
| A1-Q-004 | P3 | El resultado de fuerza_4h depende de la fase arbitraria del rebalanceo (anclada al epoch): R me | F2-04 | hecha |
| A1-Q-005 | P2 | El supuesto intrabar «peor» con velas de 4 h penaliza ~0,075 R por operación las salidas con si | F2-02, F2-04 | hecha |
| A1-Q-006 | P2 | Ni ruptura_4h ni fuerza_4h tienen ventaja demostrada en un backtest independiente de 3,9 años;  | F2-01 | hecha |
| A1-Q-007 (+ A3-U-008) | P3 | Deslizamiento de entrada y nota de proceso contaminados por la ampliación: la media de entrada  | F1-06 | hecha |
| A1-Q-008 | P3 | Posiciones abiertas por una vía ya archivada (cartera de funding) ocupan los 3 huecos del exper | F2-07 | hecha |
| A1-Q-009 | P3 | La cuenta simulada 'confirmatoria' no replica dos frenos del real (pérdida diaria 3 % y tope de | F2-07 | hecha |
| A1-Q-010 (+ A3-U-024) | P2 | El carry en vivo no prueba el carry validado: exige un funding de ≥ 124 %/año (no del 20 %) y c | F2-05 | hecha |
| A1-Q-011 | P3 | Deflated Sharpe incoherente: el laboratorio usa N = 1 098 variantes con la varianza de una reji | F2-03 | hecha |
| A1-Q-013 | P3 | El preregistro formal de ruptura_4h_regimen describe una salida que no es la del módulo y solo  | F2-09 | hecha |
| A1-Q-014 | P3 | Las puertas de la liga usan un IC bootstrap i.i.d. por operación: con operaciones agrupadas (mi | F2-03 | hecha |
| A1-Q-015 | P3 | El laboratorio elige las ballenas candidatas con la tabla de líderes de hoy (PnL del mes > 0 y  | F2-09 | hecha |
| A1-Q-016 | P3 | El filtro de régimen de BTC se activó en producción el 13/11 con un estudio cuya prueba de sign | F2-03 | hecha |
| A1-Q-017 | P3 | manifiesto_datos marca «HISTORIA CAMBIADA» sin que cambie ningún dato: con la ventana móvil del | F2-09 | hecha |
| A1-Q-018 | P3 | El único estudio aparte que superó sus criterios (B, factor de funding: Sharpe neto 1,21, t 2,9 | F2-09 | hecha |
| A1-Q-019 | P3 | La paridad simulado ↔ laboratorio se mide a mano (último informe 13/11, 27 ops). Repetida: medi | F2-08 | hecha |
| A1-Q-020 | P3 | Desajustes menores en investigación y documentación del método: docstring «costes ×1,5» frente  | F2-09 | hecha |
| A1-Q-021 | P3 | Un cierre repetido tras un corte no se deduplica igual en todos los lectores del ledger: ledger | F1-03 | hecha |
| A2-E-001 (+ A3-U-023) | P1 | Un cierre que falla deja la operación en «cerrando» para siempre: nadie lo reintenta y se pierd | F1-01 | hecha |
| A2-E-002 | P2 | Una orden propia ejecutada o colocada justo antes de un corte no se adopta al reiniciar: se tom | F1-03 | hecha |
| A2-E-003 | P2 | La protección de estado.json dañado solo funciona una vez: el primer arranque lo renombra y se  | F1-03 | hecha |
| A2-E-004 | P2 | El ledger no repara una última línea cortada: el siguiente evento se pega a ella y también se p | F1-03 | hecha |
| A2-E-005 | P2 | La rotación del ledger usa os.replace sin reintentos: en Windows, con el panel leyendo, registr | F1-03 | hecha |
| A2-E-006 | P3 | Tras un corte durante el cierre, la causa se reinventa ('stop-loss') aunque el ledger ya decía  | F1-03 | hecha |
| A2-E-007 | P3 | papel.json dañado o vacío impide arrancar (bucle de reinicios cada 30 s) y no tiene copia .bak; | F1-03 | hecha |
| A2-E-008 (+ A2-E-014, A2-S-007, A3-U-025) | P2 | Un corte de red de ~75 s activa una parada experimental PERSISTENTE de todas las entradas en si | F1-02 | hecha |
| A2-E-009 | P3 | En real, el cliente firmante Exchange se crea sin timeout: un envío o una cancelación colgados  | F4-03 | hecha |
| A2-E-010 | P3 | Tras un parón de más de ~83 h, el simulado solo repasa las últimas 5 000 velas de 1 min: los st | F2-08 | hecha |
| A2-E-011 | P3 | En real, el funding de una operación se lee con UNA sola llamada a userFunding sin paginar: con | F4-03 | hecha |
| A2-E-012 | P3 | El simulado cobra el funding de cada hora con la tasa PREDICHA de la hora nueva (metaAndAssetCt | F2-08 | hecha |
| A2-E-013 | P3 | Cada entrada con orden límite bloquea el hilo principal hasta ~20-25 s; varias entradas en el m | F4-02 | hecha |
| A2-S-001 | P2 | El panel no valida la cabecera Host: un ataque de DNS rebinding desde el navegador del PC llega | F0-02 + F0-04 | hecha |
| A2-S-002 | P2 | Panel público por el túnel sin contraseña ni Cloudflare Access: cualquiera en internet lee el e | F0-03 | fuera del encargo (Roberto) |
| A2-S-003 | P2 | config_panel.restaurar aplica en silencio claves que el panel no deja cambiar (fuera de la list | F1-08 | hecha |
| A2-S-004 (+ A3-U-017) | P2 | Con contraseña, 10 fallos desde internet bloquean 5 minutos a TODOS, también al acceso local (l | F0-02 + F0-04 | hecha |
| A2-S-005 | P3 | ThreadingHTTPServer sin timeout de conexión: una petición a medias retiene un hilo indefinidame | F4-02 | hecha |
| A2-S-006 | P3 | Telegram: un envío rechazado (token revocado, chat erróneo, 400/401/429) se da por bueno sin ra | F4-03 | hecha |
| A2-S-008 | P3 | config_panel.restaurar trocea el mensaje de error de validación letra a letra | F1-08 | hecha |
| A2-S-009 | P3 | La huella de promoción no incluye las versiones de las dependencias (SDK de Hyperliquid, eth-ac | F4-03 | hecha |
| A2-S-010 | P3 | Patrones de ocultar_secretos incompletos: no cubre claves de Groq (gsk_…) ni credenciales dentr | F4-02 | hecha |
| A2-S-011 | P3 | Cuenta agresiva: un fallo de red (requests.RequestException) o un JSON malo aborta toda la pasa | F2-06 | hecha |
| A2-S-012 | P3 | Carry: el apagado del bot no espera al hilo del carry; os._exit puede cortar entre papel_spot.j | F4-02 | hecha |
| A2-S-013 | P3 | Carry: el funding de horas pasadas se valora con la marca de ahora y la igualación de patas no  | F4-02 | hecha |
| A2-S-014 | P3 | Documentación de hilos desfasada: supervisor.HILOS dice 'carry_hilo.lock' (el código usa carry. | F4-02 | hecha |
| A2-S-015 | P3 | Liga: eventos_aplicados crece sin límite en liga_estado.json y se convierte en set en cada even | F4-02 | hecha |
| A2-S-016 | P3 | Huecos de pruebas en la plataforma: informe.py 0 %, comprobar.py 16 %, notificaciones.py 53 %,  | F4-04 | hecha |
| A2-S-017 | P3 | En el VPS, systemd lanza laboratorio e investigación sin pasar por experimentos.puede_agendarse | F4-01 | hecha |
| A2-S-018 | P3 | Instalación del túnel: cloudflared 'latest' descargado e instalado como root sin verificar firm | F4-01 | hecha |
| A2-S-019 | P3 | Unidades systemd con endurecimiento básico solamente (sin ProtectHome, PrivateDevices, Restrict | F4-01 | hecha |
| A2-S-020 | P3 | En el PC (donde corre el bot) INICIAR.bat instala requirements.txt y no requirements-bloqueado. | F4-01 | hecha |
| A2-S-021 | P3 | Scripts de VPS incoherentes: actualizar_vps.sh activa el recordatorio de Oracle en cualquier pr | F4-01 | hecha |
| A2-S-022 | P3 | Copias a R2 con rclone sync y un token que puede borrar: una corrupción local o un servidor com | F4-01 | hecha |
| A2-S-023 | P3 | herramientas/probar-avisos.bat está roto: contiene caracteres BEL (\a) en lugar de '\a' en las  | F4-01 | hecha |
| A2-S-024 | P3 | El filtro de chat de Telegram (único control de acceso a /pausa, /cerrartodo y /cerrarbot por T | F4-03 | hecha |
| A3-I-002 | P3 | El cerebro no tiene valor demostrado: en vivo las propuestas que rechaza rinden más que las que | F3-01 | hecha |
| A3-I-003 | P3 | El modelo del cerebro que se despliega se reentrena con todo, holdout incluido, y aprende que ' | F3-01 | hecha |
| A3-I-004 (+ A3-U-013) | P2 | La evaluación de inteligencia y el marcador de la IA de noticias se declaran 'concluyentes' con | F2-03, F3-02 | hecha |
| A3-I-005 | P3 | Puntuaciones heurísticas sin calibrar se presentan como 'crítico': riesgo informativo saturado  | F3-02 | hecha |
| A3-I-006 | P3 | Defensa contra inyección de prompts débil en la entrada: la marca 'sospechosa' no detecta 6 de  | F3-03 | hecha |
| A3-I-007 | P3 | El filtro del prólogo XML (DOCTYPE/ENTITY) se esquiva con un comentario que contiene '<x' | F3-03 | hecha |
| A3-I-008 | P3 | id_noticia ignora la query: dos noticias distintas con la misma ruta se toman por duplicadas | F3-03 | hecha |
| A3-I-009 | P3 | Falsos positivos en la detección de monedas de los titulares (stellar, avalanche, Pepe, 'sui ge | F3-03 | hecha |
| A3-I-010 | P3 | Tres fuentes de noticias no funcionan en vivo (dos de ellas nunca han funcionado) y el 73 % de  | F3-03 | hecha |
| A3-I-012 | P3 | contexto_externo.no_coincide nunca se limpia: una discrepancia de precio puntual queda marcada  | F3-03 | hecha |
| A3-I-013 | P3 | La prueba 'solo noticias_ia habla con Groq' no mira los subpaquetes ni el proceso de la agresiv | F3-03 | hecha |
| A3-I-014 | P3 | El funding entra dos veces en los rasgos del cerebro (funding8h y dif_funding8h comparten la mi | F3-01 | hecha |
| A3-I-015 | P3 | calendario_macro está 'archivado' pero lo usa inteligencia en el proceso del panel, y sus datos | F3-03 | hecha |
| A3-I-016 | P3 | La salida del LLM de noticias se valida solo en la forma: las cifras, los tickers y los 'hechos | F3-02 | hecha |
| A3-I-017 | P3 | Los topes diarios de la IA se agotan a media mañana (UTC): a partir de entonces no hay análisis | F3-02 | hecha |
| A3-I-018 | P3 | Backtests y estudios usan Binance como sustituto de Hyperliquid sin comprobación sistemática; m | F2-08 | hecha |
| A3-U-001 | P2 | Cuatro cifras distintas para «cuántas operaciones y cuánto ha ganado» la cuenta principal | F1-06 | hecha |
| A3-U-002 (+ A1-Q-012) | P2 | El panel sigue diciendo que el cerebro (o la exploración) decide qué se opera, y etiqueta así o | F1-07 | hecha |
| A3-U-003 (+ A1-Q-022) | P2 | Nadie responde «¿por qué no está operando?»: 7 días sin entradas y el panel solo dice «Todo en  | 0.3, F1-05, F2-09 | hecha |
| A3-U-004 | P3 | «Retrasado» nunca aparece y la franja «En vivo»/«LIVE» solo mira el latido del bot principal | F5-01 | hecha |
| A3-U-005 | P2 | El Taller da por sanos subsistemas que no vigila (carry, TMI, noticias e inteligencia, liga, pa | F1-04 | hecha |
| A3-U-006 | P3 | taller._json abre los JSON con json.load(fh) (riesgo del «WinError 5» del 05/12) | F1-04 | hecha |
| A3-U-007 | P3 | Historial: posiciones abiertas con la etiqueta «completada» y entradas que nunca se ejecutaron  | F1-06 | hecha |
| A3-U-009 | P2 | La portada no contesta lo básico: la pestaña por defecto no enseña saldo, posiciones ni resulta | F5-01 | hecha |
| A3-U-010 | P3 | Textos e instrucciones obsoletos en el panel (carry como proceso aparte, «tras el laboratorio d | F1-07 | hecha |
| A3-U-011 | P3 | Accesibilidad: contraste insuficiente en el botón de emergencia y en textos pequeños, informaci | F5-02 | hecha |
| A3-U-012 | P3 | Accesibilidad: la cinta de eventos se mueve sin control de pausa en el móvil y las pestañas no  | F5-02 | hecha |
| A3-U-014 | P3 | Horas mezcladas: cabecera y cinta en UTC, «Hoy (UTC)» en Inicio, pero historial, noticias y fic | F5-01 | hecha |
| A3-U-015 | P3 | Con datos viejos, las tarjetas siguen diciendo «Entradas: Permitidas», «Hoy +0,65 $» y el infor | F1-04 | hecha |
| A3-U-016 | P3 | Desbordamiento horizontal en el móvil en Sistema → Componentes y Agresiva → Cerradas | F5-02 | hecha |
| A3-U-018 | P3 | Las vistas que se repintan solas (agresiva 15/30 s, liga 60 s, carry 30 s) cierran lo que el us | F5-02 | hecha |
| A3-U-019 | P3 | El gráfico del saldo dibuja una caída vertical y «▼ −0,00 $» en rojo cuando el saldo no ha camb | F1-06 | hecha |
| A3-U-021 | P3 | Formato numérico mezclado: decimales con punto y «USD» en unos textos, con coma y «$» en otros | F5-01 | hecha |
| A3-U-022 | P3 | Descartes: 3 329 «operaciones» rechazadas sin el motivo en la lista; las de estrategias apagada | F1-05 | hecha |
