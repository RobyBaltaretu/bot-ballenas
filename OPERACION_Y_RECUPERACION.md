# Operación y recuperación

Qué hace el bot ante cada fallo y qué tienes que hacer tú. Cada caso tiene una prueba que demuestra que el estado final
es seguro. La lista completa está en `tests/test_recuperacion.py`.

| Si pasa esto… | El bot hace… | Tú… |
|---|---|---|
| Se corta entre la orden de entrada y el stop | Al arrancar, reconstruye la posición desde la cuenta y pone el stop (uno solo). | Nada; revisa el aviso. |
| Se reinicia con posiciones abiertas | Las concilia con el registro y no duplica stops. | Nada. |
| Una orden se envía dos veces | El exchange rechaza el `cloid` repetido y no hay entrada doble. | Nada. |
| Respuesta ambigua del exchange | No reenvía a ciegas: comprueba antes de repetir. | Nada. |
| Fill parcial tras cancelar | No manda una IOC encima; trabaja con lo llenado. | Nada. |
| Cierre registrado dos veces | El PnL y las comisiones cuentan una sola vez. | Nada. |
| Queda un lock de un proceso muerto | Se libera solo; nunca hay dos instancias a la vez. | Nada. |
| Precio viejo u obsoleto | Bloquea entradas hasta tener datos frescos. | Mira la conexión si dura. |
| Stop rechazado | Cierra la posición (sin stop no se queda abierta). | Revisa el motivo. |
| Stop ausente | Lo repone sin duplicarlo. | Nada. |
| Orden huérfana propia | La cancela. Las ajenas no se tocan nunca. | Nada. |
| Línea corrupta en el ledger | La salta, la cuenta y lo avisa; no inventa su contenido. | Revisa el aviso. |
| Registro del laboratorio corrupto | Falla cerrado: no empieza de cero, porque eso bajaría el listón. | Restaura la copia `.bak`. |
| `estado.json` dañado | Usa la última copia buena (`estado.json.bak`) y guarda la dañada aparte (`.danado-<fecha>`). Sin copia válida **no arranca**. | Si no arranca, restaura una copia de `archivo_reinicios/` o de R2. |
| Reloj desfasado más de 10 s | Bloquea entradas. | Sincroniza la hora de Windows. |
| Parada experimental (P08-T03) | Todo vuelve a sombra y abre un incidente. | Revisa la causa y envía `/revisarparada CONFIRMAR-REVISION` desde el equipo. |
| Modo real en `config.json` | No arranca: el cerrojo de investigación lo bloquea antes de leer ninguna clave. | Nada: es lo esperado durante la investigación. |

Reglas que no cambian: el bot nunca toca posiciones externas. Lo que no sabe lo guarda como desconocido. Ante la duda,
no entra.
