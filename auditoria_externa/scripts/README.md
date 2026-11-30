# Scripts reproducibles

Todos son de solo lectura y no usan red.

```powershell
.venv\Scripts\python.exe auditoria_externa\scripts\recalcular_auditoria.py .
```

`recalcular_auditoria.py` reconstruye cierres y grupos desde `registro/ledger.jsonl`, calcula intervalos bootstrap,
potencia aproximada, comparación del cerebro, coherencia contable, resumen del laboratorio, carry, agresiva e inventario
de líneas. La semilla y el método quedan fijados en el propio script.

Para repetir el contraste forense más detallado ya versionado por la auditoría anterior:

```powershell
.venv\Scripts\python.exe auditoria_independiente\experimentos\forense_ledger.py . resultado.json
```

El segundo script identifica la puesta a cero mediante su fecha exacta y añade MAE/MFE y referencias de mercado.
