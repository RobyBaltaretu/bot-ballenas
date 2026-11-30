# Prompt para el desarrollador: arreglos de la revisión del analista (30/11/2026)

Copia el texto entre las dos líneas `=====`.

=====

Vas a aplicar los arreglos de la revisión del analista sobre el trabajo del 28/11 y el 29/11/2026. Todo está en la
rama `revision/analista` (sale de `main` en `34009ae`):
- `revision_analista/INFORME.md`: veredicto, tabla por tarea y hallazgos RA-01 a RA-12 con archivo:línea, cómo
  reproducirlos y la propuesta de cada uno.
- `tests/test_revision_analista.py`: pruebas de RA-01, RA-02 y RA-03.
- Commits ya hechos en la rama:
  - `25cbe5a`: pruebas.
  - `c8a8f61`: arreglo de RA-01, la barrera de red de las pruebas ignora los proxies del entorno.
  - `fda6837`: informe.

Cómo empezar:
1. `git fetch origin revision/analista`, y después crea tu rama de trabajo desde ella:
   `git checkout -b desarrollo/revision-analista origin/revision/analista`.
2. Pasa la batería (`.venv\Scripts\python -m unittest discover -s tests -t .`). Tienen que salir 972 OK con
   «expected failures=1». Ese fallo esperado es RA-03.
3. Lee `revision_analista/INFORME.md` entero antes de tocar nada.

Qué tienes que hacer (un commit por ID, con el ID en el mensaje; la batería en verde al cerrar cada uno):

| ID | Qué hacer | Hecho cuando |
|---|---|---|
| RA-03 | `replica_piloto.py`: calcular el riesgo de cada operación con el mismo dimensionado que el real. Lo preferible es `riesgo.dimensionar(..., limites=limites_efectivos(cfg_real))` sobre el capital del piloto en ese momento; como mínimo, tope de nocional `margen_max_por_operacion_pct` × capital × apalancamiento. Añadir los límites semanal, de caída máxima y de operaciones por día. Usar el valor de la cuenta (con lo no realizado) para los frenos si se puede, y si no, decirlo en `nota`. Al llegar a `perdida_max_usd`, marcar lo abierto como cerrado en ese momento. En la vista, listar lo que no se replica. | Quitar `@unittest.expectedFailure` de `ReplicaPilotoMargen` y que pase. Pruebas nuevas para el semanal, la caída máxima y las operaciones por día. |
| RA-09 | `carry/motor.py`: `HiloCarry._tomar` captura `Exception` (no solo `InstanciaDuplicada`) y deja el estado «fallo». `_correr` no puede morir por una excepción. `resumen()` añade `vivo: hilo.is_alive()` y el panel lo muestra. | Prueba: `instancia._Bloqueo.tomar` lanza `OSError` → el hilo sigue vivo, el estado es «fallo» y la siguiente vuelta lo reintenta. |
| RA-08 | Quitar los restos de CP-E05: `filtros_relajados` en `bot.py:1928`, el parámetro `relajado` de `aprendizaje.valorar` (y quien lo pase) y el ajuste `aprendizaje.explorar_en_simulado` del panel (`config_panel.py:159`). La clave de `configuracion.DEFECTOS` puede quedarse para no romper `config.json` antiguos, pero clasificada en `promocion.CONFIG_SIN_EFECTO`. | Ninguna referencia viva (`grep`). El panel ya no ofrece el ajuste. |
| RA-10 | CP-M13 tal como estaba aprobado: si el margen libre no alcanza, `papel.order()` redimensiona al margen disponible (lo que Hyperliquid aceptaría) en vez de solo anotarlo. Que `margen_excedido_n` cuente de verdad (hoy sale `None`). Solo actúa cuando en real la orden sería imposible: no reduzcas nada más. | Prueba: dos posiciones grandes abiertas y una tercera que no cabe entera → entra redimensionada y el contador sube. |
| RA-04 | `audit/agresiva/ESTUDIO_2021_2026.md`: decir «diseño 2021–2023, comprobación 2024–2026 con reglas inspiradas en todo el periodo» y no contar los días en vivo de la v3 como evidencia de la v4. Solo texto. | El texto ya no dice «validada fuera de muestra». |
| RA-11 | `PROMPT_ANALISTA.md`: «2 % de riesgo» → 3 % (lo que dice `config.json`), salvo que Roberto diga otra cosa. | — |

Lo que NO debes hacer sin respuesta de Roberto (sección 5 del informe):
- **RA-05** (`PROMPT_CODEX.md`): Roberto descartó Codex el 26/11. No lo actualices ni lo borres hasta que decida.
- **RA-06** (confirmación local del `piloto_real` al arrancar en real): es un control nuevo del real; espera su sí.
- **RA-07** (datos de los estudios fuera de git): depende de dónde quiera guardarlos.

Reglas (las de siempre de `CLAUDE.md`, sin excepciones):
- Nada de modo real, órdenes reales, `/exchange` ni wallets. No muestres ni pidas secretos.
- No cambies `config.json → modo`, `piloto_real`, `riesgo.TECHOS_REAL` ni las promociones.
- **El bot tiene que seguir operando igual en simulado**: ninguno de estos cambios puede apagar estrategias o vías,
  bajar el riesgo ni bloquear entradas. RA-10 solo recorta lo que en real sería imposible. Si algo reduciría la
  operativa, no lo hagas así: explícalo.
- Todo `.py` nuevo, clasificado en `promocion.ARCHIVOS_CODIGO` o en los «sin efecto». Panel sin `innerHTML`, estilos
  en línea ni `onclick`. No borres datos.
- Las pruebas no pueden salir a la red (la barrera ya ignora proxies). Para cada prueba nueva, comprueba que falla si
  quitas el arreglo.
- No hagas push a `main` ni fusiones. Sube tu rama y Roberto la revisa.

Al terminar, entrega:
- tabla `ID → hecho / no hecho / hecho de otra forma`, con el commit y la prueba (y el motivo si no);
- resultado de la batería completa;
- qué cambia en el comportamiento del bot, confirmando que en simulado sigue abriendo operaciones igual que antes;
- `CLAUDE.md` actualizado.

Para aplicarlo al bot en marcha, después de que Roberto lo apruebe y lo fusione: el reinicio ordenado de siempre
(`/aplicarconfig`). Ninguno de estos cambios toca `piloto_real`.

=====
