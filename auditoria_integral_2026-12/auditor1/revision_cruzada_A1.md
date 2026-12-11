# Revisión cruzada del AUDITOR 1 (cuantitativo) sobre los informes 02 y 03

Fecha: 10-11/12/2026. Commit auditado: 8c7a665. Archivos:

- `revision_cruzada_A1.jsonl`: 75 líneas, una por cada hallazgo de A2 (37) y de A3 (37) y una de autocorrección.
- `hallazgos_nuevos_A1.jsonl`: 2 hallazgos nuevos, A1-Q-021 y A1-Q-022.

Etiquetas de cada afirmación:

- [R]: lo reproduje en mi copia privada o con mis datos;
- [E]: lo comprobé leyendo el código;
- [P]: evidencia parcial;
- [H]: hipótesis.

## 1. Resumen

| | A2 (37) | A3 (37) | Total |
|---|---|---|---|
| confirma | 35 | 33 | 68 |
| discute | 2 (E-001, E-010) | 4 (I-002, I-003, I-005, U-019) | 6 |
| refuta | 0 | 0 | 0 |
| pendiente | 0 | 0 | 0 |

No refuto ningún hallazgo: los hechos que pude comprobar son correctos. Las seis discusiones son de severidad o de
interpretación, no de hechos.

Reproduje en mi copia privada tres scripts de A2:

- `2A_parada_por_degradado.py`;
- `2A_cerrando_sin_reintento.py`;
- `2A_reinicios.py`, con los escenarios R4, R6b, R7, R8, R9, R10 y R11.

Con mis propios datos de vivo y de backtest, recalculé:

- las cifras de A3-U-001 y A3-U-003;
- el análisis del cerebro de A3-I-002, estratificado por estrategia;
- el índice de riesgo de A3-I-005.

Los hallazgos de seguridad, despliegue y UX que no tienen efecto cuantitativo los confirmo solo por su evidencia,
con confianza «baja» o «media». Lo indico en cada línea: no son de mi especialidad y no los reejecuté.

Duplicados entre auditores:

- A3-I-001 = A1-Q-001;
- A3-U-002 = A1-Q-012;
- A3-U-008 = A1-Q-007;
- A3-U-017 = A2-S-004.

En cada pareja propongo fusionar con la severidad mayor.

## 2. Lo que tiene efecto cuantitativo (lo pedido)

- **Parada por degradado (A2-E-008): confirmo P2 [R].**
  - En mi copia, la parada sigue activa después de que la red se recupera.
  - Con la parada activa, bloquea todas las candidatas también en simulado.
  - Hoy no está activa: no hay ningún evento en el ledger del repositorio (que llega al 29/11), ni ese motivo en los
    descartes en vivo desde el 03/12.
  - Los cortes de red ya ocurrieron en noviembre (comandos `corte-red-104643` y `fix-degradado-1211`) [P].
  - Es el fallo que más daño haría a la evidencia: fuerza_4h acumula unas 9,5 operaciones al año (A1-Q-003). El Taller
    no vigila la parada (A3-U-005) y en la portada tendría el mismo aspecto que «no hay señales» (A3-U-003).
- **Operación atascada en «cerrando» (A2-E-001): confirmo el mecanismo [R] y discuto la severidad (P2 hoy, P1 antes de
  real).**
  - El stop inicial sigue protegiendo, así que la pérdida queda acotada a 1 R.
  - En el ledger hay 0 casos de 44 cierres.
  - Efecto cuantitativo: la salida por tiempo (120 h) dio 7 de los 15 cierres de ruptura_4h y +1,07 R en vivo. Una
    operación atascada pierde esa salida y el trailing, y deja de representar lo validado.
- **Persistencia (A2-E-002 a E-007): confirmo [R].**
  - Lo más grave para las métricas es A2-E-004: una línea cortada del ledger se come el evento siguiente, que puede ser
    un fill, un funding o un cierre de la verdad contable.
  - A2-E-005 lo bajo a P3 por probabilidad: hace falta que coincidan una rotación cada unos 4 meses y una lectura del
    panel en ese momento.
  - A2-E-006 lo amplío en **A1-Q-021**.
- **Realismo de papel.py:**
  - A2-E-010 (solo se pueden pedir las últimas 5 000 velas de 1 min): lo discuto y propongo P3. No ha habido parones de
    más de 83 h (`huecos_recuperados = []`). Hay un arreglo más simple: velas de 1 h para la parte más antigua.
  - A2-E-012 (funding con la tasa predicha): confirmo P3. Es ruido, no sesgo, en estrategias con stops del 2 al 12 %.
  - A2-E-013 (entrada ALO): añado un ángulo [H]. Un tercio de las ALO se cancelan sin llenarse, así que las que se
    llenan tienden a ser las de precio en contra (selección adversa). El laboratorio supone entrada tomadora: es otra
    pieza de A1-Q-002. Sin medir.
- **El cerebro (A3-I-002): discuto la interpretación y propongo P3 [R].**
  - «No tiene valor demostrado» es correcto.
  - «Las que rechaza rinden más que las que acepta» es un efecto de composición:
    - 64 de las 103 rechazadas son sombras de momentum_4h (archivada) a +1,09 R, de una misma tendencia de noviembre;
    - dentro de ruptura_4h, la única que opera, el signo es el contrario: aceptadas +0,38 R (24) frente a rechazadas
      −0,03 R (23), con Spearman +0,24;
    - la comparación mezcla sombras modeladas con operaciones reales.
  - Hoy el cerebro solo mide.
  - A3-I-003: el reajuste final con todos los datos es práctica normal. El defecto real son los indicadores «falta» con
    coeficiente positivo.
- **«¿Por qué no opera?» (A3-U-003): confirmo P2 [R], con el mismo desglose que obtuve en 1A.**
  - El límite sl_max del 12 % es el mismo en el laboratorio (`configurar_globales`), así que no es una discrepancia.
  - Hallazgo nuevo **A1-Q-022**:
    - en mi backtest, el tramo de stops del 10 al 12 % es el peor: −0,141 R, t −3,37, n 507 en el universo del
      laboratorio; −0,27 R, t −2,1, n 51 en el piloto;
    - «subir sl_max para que opere» iría contra los datos;
    - la frecuencia por trimestre es estable (23 a 52 operaciones en el piloto), así que el silencio actual es un
      episodio de pocos días.
- **Métricas del panel:**
  - A3-U-001: confirmo P2 [R]. Me afectó a mí: ver el apartado 3.
  - A3-I-004 y A3-U-013 (marcador de la IA «concluyente» con 30 casos): confirmo P2. Es el mismo defecto que mis
    A1-Q-014 y A1-Q-016: trata como independientes observaciones de 5 días con un mismo movimiento de mercado. Por eso
    discuto la solución de A3 de enseñar el «40,9 %» junto a cada postura: mejor «sin evidencia (n días)».
  - A3-I-005: discuto el mecanismo, no la conclusión. El índice solo combina los 10 acontecimientos más fuertes con peso
    > 0,05, así que no crece con «más de mil». Lo satura que bastan unos 10 acontecimientos moderados (impacto 50,
    credibilidad 85) para dar ≈ 84 «crítico» [R, cálculo].
  - A3-U-019: el mecanismo es correcto, pero la cifra (−0,00 $) también lo es; lo propongo como P3.

## 3. ¿Contradicen mis cifras? Sí, en un punto: autocorrección

En el 01 (§2.2 y §8.2) y en informe_1A di la cuenta principal como:

- 52 cerradas y 49 con R;
- +26,88 $;
- R medio −0,027 (t −0,17);
- memoria −0,81 R (16).

Esas cifras son de **todo el historial**, que incluye 10 operaciones anteriores a la puesta a cero del 28/10. Es justo
el defecto A3-U-001: `/api/operaciones` no filtra por la puesta a cero.

Desde la puesta a cero [R]:

| Grupo | n | con R | R medio | t | PnL |
|---|---|---|---|---|---|
| Total | 42 | 40 | +0,145 | 0,8 | +36,98 $ (coincide con el saldo 268,98 − 232) |
| Largos | 16 | — | −0,654 | −3,75 | −12,56 $ |
| Cortos | 26 | 24 | +0,678 | 3,06 | +49,54 $ |
| Memoria | 7 | — | −0,82 | — | — |

Las conclusiones no cambian:

- el resultado no es concluyente;
- lo explica el lado corto, que coincide con la dirección del mercado, y no una ventaja de las estrategias.

Queda como línea `autocorreccion` en el jsonl. No he modificado el 01.

Ningún otro dato de A2 o A3 contradice mis cifras:

- el cerebro: no_supera y modelo de 4 h que caduca el 13/12, coherente;
- el desglose de descartes desde el 03/12: idéntico al mío;
- la tabla PAPER-LIVE de A2: compatible con mi paridad (+0,008 R, IC −0,053..+0,069).

## 4. Hallazgos nuevos

- **A1-Q-021 (P3, reproducido).** Un cierre repetido tras un corte (A2-E-006) no se resuelve igual en todos los
  lectores del ledger:
  - `ledger.operaciones()` deduplica por cierre_id y se queda con el primero;
  - `trazabilidad.py:71` y `revision_proceso.py:127` toman el último;
  - `feed.py` publica los dos;
  - `curva_valor.cierres_del_ledger` suma los dos al reconstruir.

  El PnL no cambia (mismos fills), pero la causa de salida sí. De paso: 19 `fill_id` del ledger se repiten entre
  operaciones distintas (el contador `tid:papel-N` se reinició con la puesta a cero). No tiene efecto porque la
  deduplicación es por operación, pero el identificador no es único globalmente.
- **A1-Q-022 (P3, reproducido con mis CSV de 1A).** No subir sl_max para que ruptura_4h opere: el tramo de stops anchos
  es el peor en el backtest. El laboratorio debería informar del R por tramo de stop y de las señales que descarta el
  límite. Aviso: los tramos se eligieron después de ver los datos y las operaciones se solapan, así que la t está
  sobreestimada. No justifica tampoco bajar el límite sin validarlo.

## 5. Lo que no pude comprobar

- **Pruebas de seguridad del panel** (A2-S-001 a S-004): no las reejecuté. Me baso en sus resultados en `auditor2/resultados/`.
- **Capturas y recorrido de UX de A3**: no los repetí.
- **Mediciones en vivo de A3** (marcador de la IA, inteligencia): tampoco; me baso en sus fotos.
- **Escenarios R4b y R5c de A2** (`2A_reinicios_extra.json`): no los reejecuté.
- **Tope de userFunding** (A2-E-011): no verificable sin una dirección de usuario.
- **PC con Windows**:
  - no hay ninguno, así que no pude comprobar el WinError de la rotación (A2-E-005) ni si el estado.json vivo está
    dañado como la copia del repositorio (A2-E-003);
  - tampoco pude comprobar cuánto tiempo mantiene el panel abierto el ledger.
- **R de las entradas ALO canceladas frente a las llenadas** (A2-E-013): sin medir; queda como hipótesis.
