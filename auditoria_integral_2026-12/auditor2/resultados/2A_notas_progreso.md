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
