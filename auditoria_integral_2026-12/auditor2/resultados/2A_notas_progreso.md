# Notas 2A (progreso)
Leídos enteros: ejecucion.py, ejecucion_publica.py, cerrojo_real.py, papel.py, compat.py, instancia.py, limitador.py
## Candidatos
- papel: trigger orders: dirección de disparo solo por compra/venta (asume SL); ignora tpsl/isMarket. Verificar gestor.
- papel: sin validación tick/szDecimals/5 cifras sig. -> verificar redondeo en gestor (live rechazaría).
- papel: _ctx() traga excepción y usa marca vieja indefinidamente (stops/liq con marca congelada); mecha 1m mitiga.
- papel: funding horario con ctx.funding (tasa predicha de la hora nueva), no fundingHistory de la hora pagada.
- papel: user_state/frontend_open_orders leen self.d sin bloqueo (carreras si otro hilo).
- papel: __init__ sin recuperación si papel.json corrupto/vacío; _guardar sin fsync.
- papel: liquidación al precio liq exacto (optimista vs mercado + mantenimiento perdido); funding no mueve liq.
- papel: hueco: stop sin DESL_STOP_MECHA (inconsistente con mecha), sin liquidación en el hueco, candleSnapshot 5000 velas máx.
- papel: query_order de orden GTC parcial en reposo: origSz = resto -> 'abierta' no 'parcial'.
- papel: duplicado cloid -> verificar comportamiento HL.
- papel: reduce-only < 10$ admitido; trigger sin mínimo -> verificar HL.
- ejecucion: user_fills máx 2000 recientes (HL); user_funding paginado 500 -> verificar.
- ejecucion: _alerta usa time.time no reloj (menor).
- limitador: '429' in str(e)[:20]; ClientError del SDK formato? verificar. por_tipo sin bloqueo (diagnóstico).
- compat.reemplazar: sin fsync; solo PermissionError.
- instancia: msvcrt.locking 1 byte en 'a+' — en Windows, lock en offset 0 tras seek(0) OK; .info no atómico.
- cerrojo_real: INVESTIGACION=True; comprobar uso en bot.crear_cliente; confirmacion_valida ¿se usa?
Leídos enteros: ledger.py, gestor.py, contabilidad.py (+ redondear_precio/redondear_tamano en estrategia/riesgo)
- **GRAVE candidato**: gestor.cerrar() deja op en estado 'cerrando' si falla (leer() None => return False sin aviso; IOC sin llenar => aviso "lo reintento en el siguiente ciclo"). NADIE reintenta: gestionar() sale si estado no abierta/parcial; conciliar no trata 'cerrando'; causa_pendiente no se lee. TPs ya cancelados. Posición queda solo con stop, sin tiempo máximo, sin trailing. Reproducir.
- ledger._rotar_si_hace_falta usa os.replace directo (no compat.reemplazar): en Windows con panel leyendo -> PermissionError dentro de registrar(); si ocurre en orden_estado tras enviar, enviar() lanza y se pierde el resultado (hipótesis; rotación a 20 MB ~cada 4 meses).
- gestor.abrir: espera ALO hasta 20 s bloqueando bucle principal (+cancel 1-3 s).
- ventana caída tras enviar antes de _registrar_orden: op sin ordenes; conciliar->_despues_de_entrada: si ALO en reposo -> op cerrada 'entrada sin ejecutar' y orden cancelada como huérfana vía ledger (_cloids_ledger). Probar.
- procesar_cierre: user_funding paginado (HL 500?) ; userFills 2000 máx.
- gestor._orden_propia: _cloids_ledger cache una vez por proceso.
- guardar_estado_json: .bak = versión ANTERIOR (un paso atrás), sin fsync.
- procesar_cierre doble tras caída: memoria.cerrar_real/al_cerrar/perdidas_seguidas duplicables (ledger dedup OK).
- papel duplicado cloid
Leídos enteros: bot.py, mercado.py, datos.py, archivo.py, conciliacion_pnl.py, curva_valor.py, trazabilidad.py, vigilancia.py, parada_experimental.py, versiones_datos.py
- REAL: crear_cliente crea Exchange(agente, url, vault_address=cuenta) SIN timeout (SDK API.post timeout=None) -> envío colgado bloquea bucle hasta vigilante 1200 s (os._exit). Exchange.__init__ también hace peticiones meta sin timeout.
- estado.json del repo (snapshot 02/12 12:01) es JSON INVÁLIDO: falta la llave final '}' (CRLF, indent 2). Sin .bak en el repo. cargar_estado_seguro -> lo renombra a .danado-* y EstadoDanado (salida 3). PERO al relanzar a mano (INICIAR.bat) estado.json ya no existe -> cargar_json devuelve {} -> arranque a ciegas. Protección de un solo uso.
- estado modo distinto -> estado = {} (a ciegas) solo al cambiar de modo.
- parada_experimental: ej.degradado (5 errores seguidos, p.ej. lecturas/cancel) -> motivo 'error' -> parada PERSISTENTE de entradas en simulado hasta /revisarparada (aunque degradado se recupere en 3 aciertos). Ledger del repo: 0 paradas. Contraste con regla "el bot tiene que seguir operando" (decisión de diseño P08-T03; informar).
- conciliacion_pnl: funding de abiertas no escrito hasta cierre -> diferencia (documentado). Fills por ts_exchange.
- versiones_datos: os.replace directo (no compat) — proceso de laboratorio, menor.
- ledger repo: 0 líneas ilegibles; 44 cierres; 1 entrada rechazada; kPEPE 23/10 entrada incierta (ejecutado 7666 > plan 4714).
Siguiente: scripts 2A_* (cerrando sin reintento; persistencia; marca vieja; tp trigger; rotación ledger), doc HL, fuentes.
- Hallazgos escritos 001-009 (cerrando, reinicios R4/R5c, estado.json una vez, ledger línea cortada, rotación, causa cierre, papel.json, parada degradado, Exchange timeout). Siguiente: docs HL, PAPER-LIVE, puerta real, informe.
- FIN: informe_2A.md, hallazgos_2A.jsonl (13), cobertura_2A.tsv completos.
