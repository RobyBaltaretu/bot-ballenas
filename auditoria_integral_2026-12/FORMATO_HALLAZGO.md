# Formato obligatorio de cada hallazgo (una línea JSON en `hallazgos_<parte>.jsonl`)

```json
{
  "id": "A1-Q-001",
  "titulo": "…",
  "auditor": "A1|A2|A3",
  "categoria": "estrategia|validacion|riesgo|ejecucion|persistencia|seguridad|datos|ia|producto|observabilidad|pruebas|despliegue|documentacion",
  "severidad": "P0|P1|P2|P3",
  "confianza": "alta|media|baja",
  "verificacion": "reproducido|analisis_estatico|evidencia_parcial|hipotesis",
  "componente": "…",
  "ubicacion": ["archivo.py:120-148", "…"],
  "descripcion": "…",
  "evidencia": "qué se vio exactamente (salida, cifra, línea); ruta del script y del resultado",
  "reproduccion": "pasos o comando",
  "esperado": "…",
  "observado": "…",
  "causa_raiz": "…",
  "impacto_tecnico": "…",
  "impacto_financiero": "… (sin inventar cifras; si es estimado, dilo)",
  "impacto_operativo": "…",
  "solucion": "…",
  "alternativas": "…",
  "efectos_secundarios": "…",
  "dependencias": "…",
  "complejidad": "baja|media|alta",
  "urgencia": "inmediata|antes_de_real|proxima_fase|cuando_se_pueda",
  "pruebas_necesarias": "…",
  "criterios_aceptacion": "…",
  "fuentes": ["URL o documento consultado de verdad", "…"]
}
```

Prefijos de `id`: `A1-Q-` (cuantitativo), `A1-G-` (agresiva y TMI), `A2-E-` (ejecución y persistencia),
`A2-S-` (seguridad, plataforma y pruebas), `A3-I-` (IA y datos), `A3-U-` (producto y UX).

## Severidad (se puntúa aparte de la confianza, el impacto, la complejidad y la urgencia)

- **P0 crítico:** puede causar pérdida real de fondos, órdenes no deseadas, saltarse un gate hacia real, exponer
  secretos o claves, o corromper la contabilidad sin que nadie lo vea. Hay que pararlo antes de seguir.
- **P1 alto:** invalida conclusiones (rentabilidad o validación falsas), rompe la equivalencia simulado-real en algo
  material, deja una posición sin protección, o es un fallo silencioso que afecta a decisiones.
- **P2 medio:** error real con impacto acotado, deuda que sesga métricas en algo menor, observabilidad engañosa o
  riesgo operativo con mitigación existente.
- **P3 bajo:** calidad, claridad, documentación, código muerto o mejoras sin impacto directo.

Se puntúa con lo que pasa **hoy** (modo simulado). Si el impacto solo aparecería en real, dilo y usa la urgencia
`antes_de_real`.
