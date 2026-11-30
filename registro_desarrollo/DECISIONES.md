# Decisiones de Roberto sobre la auditoría (P00-T02)

**Fecha:** 30/11/2026
**Cómo se tomaron:** Claude le presentó las cuatro propuestas de la auditoría (ADR-001…004 del Brain), con su efecto y
sus alternativas. Roberto contestó por chat. Aquí se copia su respuesta tal cual. Claude no ha aprobado nada por su cuenta:
en el Brain las ADR siguen como propuestas, y lo que manda es esta respuesta.

| ADR | Pregunta | Respuesta de Roberto | Efecto en el plan |
|---|---|---|---|
| ADR-001 | ¿Todo lo que no ha superado el laboratorio (cerebro, memoria, exploración amplia, cartera de funding) deja de operar en simulado y se mide solo en sombra? | **«Sí, todo a sombra»** | Desbloquea P01-T02 (cerebro, memoria y exploración a sombra) y P01-T04 (archivar la cartera direccional de funding). |
| ADR-002 | ¿Congelar funciones nuevas 3 meses y centrarse en el carry ejecutable y en `ruptura_4h_regimen`? | **«Sí, congelar 3 meses»** | Ninguna estrategia ni variante nueva fuera del plan. Las dos hipótesis siguen hasta su criterio prerregistrado. |
| ADR-003 | ¿Cerrar y archivar la cuenta agresiva? | **«Mantenerla como está»** | P01-T05 **no se hace**. La agresiva sigue como hoy, en su propia cuenta simulada. Su PnL no cuenta como prueba de ventaja ni se suma al de la cuenta principal (P02-T01 lo tendrá en cuenta). |
| ADR-004 | ¿Quitar el túnel sin clave y dejar el panel en 4 vistas? | **«Todo menos contraseña en el panel»** | Sí al panel de 4 vistas (P09-T01/T02). **No** se elimina `tunel_sin_clave` ni se exige contraseña. P09-T03 se reduce a comprobar con pruebas de bypass que sin contraseña el túnel siga siendo solo lectura (hoy ya lo es) y a revisar CSRF y límites, sin pedir contraseña. |

## Riesgo que acepta Roberto con ADR-004

La auditoría calificó el túnel sin clave como un hallazgo de seguridad. Comprobado en el código (`panel.py:1011-1022`):
quien conozca la URL del túnel **puede ver** el panel entero (saldo, posiciones, operaciones, registros), pero **no
puede mandar comandos**. Por el túnel sin contraseña el panel es solo de lectura: para mandar hay que estar en el propio
equipo o tener la contraseña (`puede_mandar`). Hoy la cuenta es simulada, así que se expone información, no dinero.
Claude no reabrirá esta decisión. Antes de cualquier paso a testnet o a real (P12) habrá que decidirlo de nuevo, porque P08-T05 exige que no
quede ninguna vía remota hacia la ejecución.
