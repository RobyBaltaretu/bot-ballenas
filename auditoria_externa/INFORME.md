# Auditoría externa completa del bot «Ballenas»

> **Nota posterior (01/12/2026, decisión de Roberto; ADR-005 y ADR-006 propuestas en el Brain):** la cuenta agresiva
> **no se cierra**. Se mantiene como experimento SIMULADO e independiente (su cuenta, su capital, su registro y su
> riesgo), sin sumar al PnL principal y sin ruta a real. Las estrategias se miden en una liga de sombras (P13) que
> puede promocionarlas sola, pero solo a niveles simulados. El texto de esta auditoría se conserva tal cual.

**Fecha:** 30/11/2026 · **rama:** `auditoria/externa` · **base revisada:** `desarrollo/revision-analista` (`7bbf99d`) y
`main` (`34009ae`) · **datos:** instantánea versionada del 29/11/2026. Esto no es asesoramiento financiero.

No se leyó `.env`, no se conectó ninguna wallet, no se llamó a `/exchange`, no se arrancó el bot y no se tocó su
carpeta en marcha. El análisis se hizo en clones y worktrees separados.

## 1. Veredicto general

**El bot no tiene hoy una ventaja demostrada y no hay una base razonable para esperar que gane dinero real tal como
está.** Puede ganar por azar o por acertar el lado de un régimen —la simulación reciente lo hizo—, pero eso no es una
ventaja repetible. El último laboratorio marca `no_supera` en todas las estrategias y en el cerebro. En 32 cierres desde
la puesta a cero, el resultado medio es +0,073 R, t = 0,35 e IC95 bootstrap [−0,329; +0,486]; dos operaciones explican
22,68 de los 28,27 USD netos. El efecto mínimo detectable con esta muestra es aproximadamente 0,587 R: no sirve para
detectar una ventaja pequeña.

La parte valiosa no es la estrategia sino la **infraestructura defensiva**: propiedad de órdenes, CLOID, reduce-only,
stops verificados, conciliación, ledger, límites y gates de promoción. Es mejor que la de muchos prototipos. Pero está
rodeada de capas que no han demostrado mejorar decisiones: cerebro, memoria, exploración amplia, ballenas, cartera de
funding, agresiva, analista LLM y un panel muy grande. La complejidad no compensa la falta de señal.

El candidato menos débil es el **carry de funding**, porque tiene fundamento económico y un estudio favorable. Aun así,
no está validado como sistema ejecutable: la cuenta simulada tiene 0 cierres y 0 USD, el funding observado es 0,29–7,56 %
anual frente a un umbral del 20 %, las bases son de −1,32 % a −1,63 % y el coste de ida y vuelta supuesto es 0,31 %.
Con esas condiciones tarda 359–9.338 horas en amortizar y el máximo de permanencia es 336 horas. Hoy no es una fuente de
rentabilidad: es una hipótesis que casi nunca llega a entrar.

**Qué conservaría desde cero:** ledger y contabilidad por fills, simulador mínimo, riesgo/conciliación/órdenes, laboratorio
reproducible, una vista web de salud y una sola hipótesis prerregistrada. Congelaría el resto. Durante tres meses no
añadiría funciones: mediría carry ejecutable y `ruptura_4h_regimen`, dejaría toda exploración solo en sombra y cerraría el
experimento agresivo si su historia sigue negativa.

## 2. Evidencia cuantitativa principal

Las cifras se reproducen con `auditoria_externa/scripts/recalcular_auditoria.py`; el contraste forense previo está en
`auditoria_independiente/experimentos/forense_ledger.py`.

| Medida | Resultado | Fuente |
|---|---:|---|
| Cierres con R reconstruible | 41; 1 cierre adicional con contabilidad incompleta | `registro/ledger.jsonl` |
| Desde puesta a cero | 32; +0,073 R de media; t 0,35; IC95 [−0,329; +0,486]; +28,27 USD | script, `registro/ledger.jsonl` |
| Sin las dos mayores ganancias | +5,59 USD | script |
| Cerebro: aceptadas | n=36; +0,307 R; IC95 [−0,058; +0,676] | `aprendizaje.json`, cálculo equivalente a `aprendizaje.py:310-335` |
| Cerebro: rechazadas | n=103; +0,617 R; IC95 [0,385; 0,851] | misma fuente |
| Vía memoria | n=7; −0,822 R; IC95 [−1,163; −0,467]; −4,77 USD | ledger |
| Cerebro en exploración | n=16; +0,382 R; IC95 [−0,156; +0,908] | ledger |
| Exploración amplia | n=8; +0,371 R; IC95 [−0,523; +1,290] | ledger |
| MDE actual (80 % potencia, α 5 %) | 0,587 R, suponiendo independencia | script |
| Para detectar +0,10 R | ≈1.103 operaciones, ≈31,7 meses al ritmo observado; es optimista por dependencia | script |
| Carry simulado | 0 cierres; funding anual 0,29–7,56 %; bases −1,32 % a −1,63 % | `carry_estado.json` |
| Agresiva en vivo | 60 cierres; +5,03 USD; +0,0479 R | `agresiva_estado.json` |
| Agresiva, 120 días | 723 cierres; −192,52 USD; −0,0381 R; 122,67 USD de comisiones | mismo archivo |
| Contabilidad instantánea | efectivo 259,95; valor 260,83; diferencia +0,89 no realizada; 4 posiciones; conciliación OK | `papel.json`, `panel_datos.json` |

### Laboratorio vigente

`estrategia_elegida.json` es `lab-20261129T030001Z`, con 1.098 variantes registradas. El método sí incluye walk-forward,
purga/embargo, n efectivo, Sharpe deflactado y PBO (`validacion.py:528-637`, `validacion.py:831`,
`validacion.py:884`, `validacion.py:912`). El holdout se sella y acumula (`validacion.py:763-774`). Eso hace que el
laboratorio sea útil para rechazar ideas, pero no elimina el sesgo de supervivencia ni convierte una simulación en
ejecución real.

| Estrategia 4 h | n OOS | R OOS | t OOS | t por días | Holdout R | DSR | PBO | Veredicto |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| ruptura | 1.305 | +0,030 | 1,00 | 0,58 | −0,001 | 0,0000 | 0,000 | NO SUPERA |
| retroceso | 1.007 | −0,087 | −2,88 | −2,06 | −0,111 | 0,0000 | 0,014 | NO SUPERA |
| reversión | 169 | −0,043 | −0,75 | −0,59 | −0,236 | 0,0015 | 0,000 | NO SUPERA |
| funding | 103 | −0,147 | −1,72 | −1,68 | +0,177 | 0,0004 | 0,400 | NO SUPERA |
| fuerza | 172 | +0,072 | 0,45 | 0,48 | +0,175 | 0,0411 | 0,557 | NO SUPERA |
| momentum | 1.077 | −0,018 | −0,48 | −0,19 | +0,114 | 0,0471 | 0,714 | NO SUPERA |

Un holdout positivo aislado no salva una estrategia negativa o inestable. Momentum es el ejemplo: holdout +0,114 R,
pero OOS −0,018 R, DSR 0,0471 y PBO 0,714.

## 3. Tabla de veredictos

| Característica | Veredicto | Evidencia (cifra + fuente) | Coste | Recomendación |
|---|---|---|---|---|
| Estrategias 1 h/4 h | **NO APORTA** | Ninguna supera; tabla anterior. 1 h no se regenera y lo antiguo era negativo. Señales definidas en `senales.py:270-326`; orquestación en `motor.py:403` | Seis familias, rejillas, datos y mantenimiento | Mantener solo `ruptura_4h_regimen` en sombra/prerregistro; congelar el resto |
| Cerebro ridge | **NO APORTA** | Modelo 4 h `no_supera`; aceptadas +0,307 R frente a rechazadas +0,617 R. En real falla cerrado (`cerebro_vivo.py:121-129`) | Tres módulos, modelo, rasgos externos, huellas | No usarlo para operar; conservar solo como estudio comparativo |
| Exploración amplia | **DUDOSO** | n=8, +0,371 R, IC95 [−0,523; +1,290]; abre rechazos en `bot.py:909-914` | Ensucia el PnL operado y consume huecos/riesgo ficticio | Pasar a sombra; no necesita ejecución completa para aprender dirección |
| Memoria/aprendizaje | **PERJUDICA** | Vía memoria n=7, −0,822 R, IC95 totalmente negativo; hoy “solo mide” en parte (`aprendizaje.py:310-335`) | 942 registros, vecinos, sombras, UI | Quitar de la decisión; conservar probador mínimo |
| Sombras | **APORTA** como medición | Permiten medir propuestas sin ocupar capital; resumen en `sombras.py:116` | Resultados modelados; riesgo de confundirlos con fills | Mantener, etiquetar siempre como simulación OHLC/mixta |
| Taller | **DUDOSO** | Salud técnica duplicada por Sistema; no cambia decisiones | UI y 22 comprobaciones; tiempo de Roberto | Fusionar con una sola página de salud |
| Veredicto periódico | **APORTA** | Obliga a una decisión y a referencias; cálculo en `veredicto.py:104` | Bajo | Mantener, pero basarlo en exceso y n efectivo, no en PnL bruto |
| Ballenas | **DUDOSO** | Solo 2 cierres operados (+1,926 R), insuficientes; sin OOS propio en lab. Señal en `ballenas.py:29-151` | WebSocket, selección, historial, panel | Solo sombra; no veto ni ejecución hasta evidencia independiente |
| Contexto Binance/Bybit | **DUDOSO** | Alimenta el cerebro, que no supera; documentación se contradice | Red, fallos geográficos, dependencia cross-venue | Mantener para investigación; no decisivo hasta validar cohorte HL-only |
| CoinGlass | **NO APORTA** hoy | Desactivado/sin clave, solo investigación | API de pago y otra dependencia | Eliminar del runtime; conservar conector aparte si se usa en un estudio |
| Calendario macro | **NO APORTA** | Estudio documentado: 7/20 pares y −0,006 R, p=0,94 (`CLAUDE.md:187-196`) | Datos manuales, vista animada | Eliminar del runtime/panel; archivar el estudio |
| Liquidaciones | **NO APORTA** | Desactivadas; sombra +0,006 R en 141 y laboratorio −0,039 R según `CLAUDE.md:590-600` | Captura OI/flujo y mantenimiento | Mantener apagado; retirar vista/código operativo |
| Cartera de funding | **PERJUDICA** | 1 cierre a −1,005 R; estudio V02: −0,036 R/pata, cortos −0,12 R (`CLAUDE.md:582-587`) | Rebalanceo, cuatro patas, cupos | Apagar; el carry cubierto es la hipótesis distinta que sí merece estudio |
| Carry cubierto | **DUDOSO** | Estudio ~12,7 % OOS/~6,9 % holdout, pero 0 cierres; condiciones actuales no pasan filtros | Hilo, dos cuentas, base, spot, reconciliación | Mantener un trimestre como experimento único; corregir/explicar la base antes de interpretar |
| Cuenta agresiva | **PERJUDICA** | 120 días: −192,52 USD en 723; comisiones 122,67 USD. En vivo +5,03 USD no vence esa evidencia | Proceso, cuenta, panel y gran consumo de peticiones/datos | Parar al terminar la muestra ya abierta y archivar |
| Analista con IA | **NO APORTA** | No decide; el texto no tiene prueba de impacto. Modelo/config en `analista_ia.py:28`; resumen en `analista_ia.py:722` | Hasta 40 consultas/día, mantenimiento y confianza falsa | Eliminar del runtime; informes deterministas bastan |
| Laboratorio/validación | **APORTA** | Es la fuente más útil: demuestra que nada supera; implementa holdout/DSR/PBO | Horas de CPU, 1.098 variantes, datos difíciles de versionar | Mantener, reducir preguntas y publicar paquetes de datos reproducibles |
| Investigación nocturna | **DUDOSO** | Búsqueda congelada; el cementerio evita repetir, pero cada idea aumenta selección | CPU, almacenamiento, deuda metodológica | Congelar tres meses; solo hipótesis prerregistradas |
| Simulación de ejecución | **DUDOSO** | Modelo 6, margen realista (`papel.py:50`, `papel.py:381`); no calibrado contra fills reales | Mucha lógica y supuestos L2/cola/marca | Mantener para paper; testnet antes de inferir real |
| Contabilidad/ledger | **APORTA** | Reconstrucción independiente cuadra; instantánea conciliada; 1 cierre incompleto explícito | Bajo frente a su valor | Mantener como núcleo, con curva diaria y conciliación |
| Riesgo | **APORTA**, configuración sim excesiva | 3 %/9 %/−50 % en simulado; techos real 1 %/3 %/2× (`riesgo.py:533`) | Código complejo, pero esencial | Mantener barreras; para cualquier real futuro usar ≤0,5–1 % y parada 10–20 % |
| Gestor/ejecución | **APORTA** | Conciliación `gestor.py:278`; barrera reduce-only `ejecucion.py:280-286`; mutación detectada | Complejidad alta y API real no probada | Conservar; campaña testnet obligatoria antes de real |
| Promoción/huellas | **APORTA** | Archivos decisivos en `promocion.py:50`; autorización en `promocion.py:374`; carry bloqueado | Burocracia razonable dado el riesgo | Mantener y añadir confirmación local del hash del piloto |
| Réplica del piloto | **DUDOSO** | Revisión corrige dimensionado; sigue sin marcar a mercado intradía (`replica_piloto.py:296`) | UI y otra simulación | Mantener solo como aproximación claramente rotulada |
| Panel nuevo + clásico | **DUDOSO** | Dos frontends; panel web 6.888 líneas y clásico 1.899 | Gran superficie de seguridad y mantenimiento | Un único panel: cuenta, operaciones, evidencia y salud |
| Mesa/Ceto/núcleo/Macro/Sónar | **NO APORTA** a decisiones | Presentación sin prueba de decisiones mejores | Animaciones, pestañas, distracción | Eliminar o mover a modo demostración no predeterminado |
| Agenda/hilos/bloqueos | **DUDOSO** | Serializa descargas y usa locks; carry reforzado en revisión (`carry/motor.py:331`) | Fallos de hilo/proceso, coordinación PC/VPS | Mantener mínimo; un solo supervisor y estado explícito |
| Despliegue/VPS/copias | **DUDOSO** | systemd reinicia (`despliegue/bot-ballenas.service:16-19`) y R2 conserva versiones (`despliegue/copia_seguridad.sh:75-78`); no probado aquí | Operación Linux, secretos y recuperación | Hacer simulacro de restauración y testnet antes de confiar |
| Pruebas | **APORTA** | Revisión: 1002 OK; 4/5 mutaciones detectadas; nueva prueba cubre la quinta | 95 archivos/10.439 líneas; 100+ s | Mantener; añadir mutación periódica en gates de seguridad |
| Documentación | **DUDOSO** | Muy completa, pero contradictoria y 7.667 líneas Markdown antes de esta auditoría | Roberto no puede distinguir vigente de histórico | Separar “manual vigente” de “historial de decisiones” |

## 4. Hallazgos por gravedad

### Crítica

**C-01 — No hay ventaja demostrada, pero el sistema simulado opera componentes rechazados.**

- **Dónde:** `estrategia_elegida.json`; `cerebro_modelo.json`; `bot.py:875-914`; `config.json:243-246`.
- **Qué pasa:** todas las estrategias y el cerebro están en `no_supera`; aun así, el cerebro de 4 h decide en
  exploración y la exploración amplia abre lo que rechaza.
- **Reproducción:** ejecutar el script y revisar `laboratorio.resultados`, `cerebro_modelo` y `ledger.por_via`.
- **Impacto:** no pierde dinero real hoy, pero produce un resultado paper que parece evidencia de trading cuando mezcla
  hipótesis incompatibles y regímenes. Si se interpretara como permiso para real, sería el riesgo principal.
- **Propuesta:** toda propuesta no aprobada debe ir a sombra. Una sola vía operada y una sola hipótesis activa.

### Alta

**A-01 — El cerebro no demuestra selección; sus rechazadas rinden más.**

- **Dónde:** `aprendizaje.py:310-335`, `aprendizaje.json`.
- **Qué pasa:** aceptadas n=36, +0,307 R; rechazadas n=103, +0,617 R; diferencia −0,310 R a favor de rechazar lo que el
  cerebro acepta. No es una comparación causal perfecta porque mezcla módulos y momentos, pero contradice que añada
  valor.
- **Impacto:** complejidad decisiva sin beneficio incremental y posibilidad de escoger el subconjunto peor.
- **Propuesta:** congelarlo como analítica; no vuelve a decidir hasta superar OOS, holdout y comparación contra operar todo.

**A-02 — La evidencia favorable del paper depende del lado y de pocas operaciones.**

- **Dónde:** `registro/ledger.jsonl`.
- **Qué pasa:** desde la puesta a cero, largos n=13 a −0,756 R y cortos n=19 a +0,639 R según el forense previo; dos
  ganancias aportan 22,68 USD. El total no se distingue de cero.
- **Impacto:** confundir un mercado favorable a cortos con selección del bot.
- **Propuesta:** todo informe debe mostrar lado, régimen, exceso frente a universo y resultado sin las dos mayores.

**A-03 — El carry “prometedor” no tiene prueba ejecutable y hoy probablemente no entra.**

- **Dónde:** `carry/logica.py:15`, `carry/motor.py:331`, `carry_estado.json`, `config.json:100-110`.
- **Qué pasa:** 0 cierres; el mejor funding observado (7,56 % anual) está muy por debajo del 20 %; bases negativas de
  aproximadamente 1,3–1,6 % exceden el filtro de 0,5 %. No hay evidencia de que el signo/unidad de base sea erróneo, pero
  la magnitud merece verificación con un script de terreno y snapshots contemporáneos.
- **Impacto:** mantener un hilo y una cuenta que pueden no producir muestra durante meses; el estudio histórico puede
  medir una oportunidad distinta de la implementada.
- **Propuesta:** prueba unitaria de signo de base con fixtures congelados, informe de descomposición por operación y un
  prerregistro que no baje el listón para forzar entradas.

**A-04 — Riesgo simulado desproporcionado para un sistema sin ventaja.**

- **Dónde:** `config.json:227-241`; defaults `configuracion.py:58-75`; techos reales `riesgo.py:533-548`.
- **Qué pasa:** 3 % por operación, 9 % abierto, 5× y suelo de −50 % en simulado. El piloto real ya es mucho menor
  (1 %/3 %/3 posiciones/2×/46 USD), lo que mejora `main`.
- **Impacto:** el paper sufre gran varianza y da una imagen de rentabilidad en USD que no corresponde al piloto.
- **Propuesta:** 1 %/3 % también en paper confirmatorio; exploración solo sombra.

**A-05 — El panel puede estar accesible por túnel sin contraseña.**

- **Dónde:** `config.json:133-137`, `panel.py:875-879`, `CLAUDE.md:755`.
- **Qué pasa:** `tunel_sin_clave: true` permite lectura remota si `PANEL_PASSWORD` no está configurada. Con contraseña,
  la revisión fuerza 401 y la mutación fue detectada. No se comprobó el `.env`, por prohibición.
- **Impacto:** exposición de posiciones, estrategia, estado y otra información sensible operativa.
- **Propuesta:** Roberto debe poner la contraseña y después eliminar por código/config la excepción temporal.

### Media

**M-01 — La batería tenía un hueco en el riesgo de salto conjunto.**

- **Dónde:** `riesgo.py:341-370`, `tests/test_riesgo_desconocido.py`.
- **Qué pasa:** al quitar `if desconocidas`, las 1002 pruebas seguían verdes. La operación nueva podría pasar aunque una
  posición del mismo lado no tuviera riesgo de salto calculable.
- **Impacto:** regresión futura de un límite agregado. El código actual es correcto.
- **Propuesta aplicada:** prueba `SaltoConjunto`; falla bajo la mutación y pasa restaurado.

**M-02 — `main` ya no tenía toda la batería verde el 30/11.**

- **Dónde:** `tests/test_cartera_regimen.py:283`; arreglo en revisión.
- **Qué pasa:** `main` ejecutó 968 pruebas y falló una por fecha real (`duracion_min` negativa); revisión ejecutó 1002 OK.
- **Impacto:** una prueba dependiente del calendario da falsa alarma y degrada confianza.
- **Propuesta:** fusionar el arreglo de fecha de la revisión.

**M-03 — La documentación afirma dos cosas incompatibles sobre el contexto externo.**

- **Dónde:** `LEEME.md:238-244` dice que alimenta el cerebro; `LEEME.md:258` dice “No cambia ninguna decisión”.
- **Impacto:** Roberto no sabe si Binance/Bybit es decorativo o decisivo.
- **Propuesta:** decir: “hoy cambia la predicción del cerebro en simulado; no autoriza real; otras tarjetas son informe”.

**M-04 — La simulación es sofisticada, pero no está calibrada contra ejecución real.**

- **Dónde:** `papel.py:50`, `papel.py:381`; limitación reconocida en `LEEME.md:407-415`.
- **Qué pasa:** usa snapshots, cruces, mechas y marca, pero no cola, reacción del libro ni latencia real. La campaña testnet
  existe, no fue ejecutada aquí.
- **Impacto:** el signo del sesgo puede variar; no se puede traducir paper a real con un multiplicador fiable.
- **Propuesta:** testnet primero; después piloto mínimo solo si existe ventaja.

**M-05 — El panel y la documentación dominan el tamaño del proyecto.**

- **Dónde:** `panel_web/` 6.888 líneas, `panel.html` 1.899, documentación previa 7.667, `bot.py` 2.422.
- **Impacto:** cada cambio de negocio exige tocar varias representaciones y aumenta superficie de seguridad.
- **Propuesta:** eliminar panel clásico y vistas sin decisión; manual vigente de menos de 100 páginas no es necesario:
  bastan 10–15 páginas.

### Baja

**B-01 — La prueba de codificación falla si Git convierte LF a CRLF.** Primera clonación Windows: 1002 ejecutadas,
1 fallo y 222 archivos denunciados; clon con `core.autocrlf=false`: 1002 OK. La prueba comprueba el checkout, no solo el
contenido versionado. Documentar la opción de clonación o usar `.gitattributes`.

**B-02 — `ResourceWarning` en pruebas del panel.** `tests/test_panel_web.py:161` abre un archivo sin `with`. No afecta al
resultado, pero ensucia una batería que se usa como prueba de calidad.

## 5. Mutaciones de seguridad

| Condición eliminada | Prueba ejecutada | Resultado |
|---|---|---|
| Modelo `no_supera` no decide en real (`cerebro_vivo.py`) | `test_en_real_un_modelo_no_supera_nunca_decide` | Detectada: falla |
| Carry nunca autorizado en real (`promocion.py`) | `test_autorizada_real_carry_es_falso...` | Detectada: falla |
| Protección/cierre exige reduce-only (`ejecucion.py`) | `test_orden_de_proteccion_sin_reduce_only...` | Detectada: falla |
| Riesgo de salto desconocido bloquea (`riesgo.py`) | batería original `test_riesgo_desconocido` | **No detectada:** 7 OK |
| Contraseña anula túnel sin clave (`panel.py`) | `test_con_clave_la_opcion_del_tunel_deja_de_valer` | Detectada: falla |

Después se añadió la prueba de salto; bajo la mutación falla con `motivos=[]` y restaurada pasa.

## 6. Fiabilidad de la medición

### Lookahead, supervivencia, holdout y comparaciones múltiples

- La prueba de lookahead existe y el laboratorio corta por tiempo; no encontré una fuga nueva. Eso no prueba todos los
  caminos posibles.
- El sesgo de supervivencia sigue: se estudian monedas disponibles hoy; `LEEME.md:411` lo reconoce. Esto favorece la
  historia externa.
- El holdout está sellado en código, pero varios resultados vigentes indican `holdout_independiente: false`; no deben
  venderse como confirmación. Momentum tiene 21 casos frescos, menos de 30.
- DSR usa las 1.098 pruebas reales; el listón t del laboratorio usa 27 familias. Es defendible para módulos, pero aún
  permite decisiones humanas adaptativas fuera del registro.
- El “t por días” es mejor que tratar cada trade como independiente. Con pocas fechas de rebalanceo sigue siendo débil;
  por eso `n_efectivo` debe mandar.

### Ejecución y costes

- El laboratorio supone taker en entrada y estrés; puede ser conservador frente a un maker real, pero no modela selección
  adversa de cola.
- Paper atraviesa libro real en IOC, pero la foto no reacciona a la orden.
- Stops por marca y mecha son aproximaciones; la marca se observa discretamente.
- Funding y comisiones están incluidos, pero los costes de una pata spot/perp y la base del carry necesitan paridad con
  la implementación.

### Contabilidad

El ledger es la mejor fuente. La reconstrucción da 41 cierres con R y uno incompleto; no se oculta el desconocido. En la
instantánea, `papel.efectivo=259,95`, panel `saldo=260,83` y 4 posiciones: los 0,89 USD son PnL no realizado, no un
descuadre. `conciliacion_ok=true`. `curva_valor.py` y `conciliacion_pnl.py` son útiles, pero la foto versionada no contiene
una conciliación de 24 h activa para revalidar aquí.

### Configuración efectiva

`python bot.py --validar-config` confirma:

- Cuenta principal simulada: 3 % por operación, 9 % abierto, 6 posiciones, 4 del mismo lado, 12/día, 5×, −50 % de suelo.
- Exploración amplia: 0,5 % y 4 abiertas (`config.json:243-247`).
- Cartera funding: 1 % por pata (`config.json:112-116`).
- Carry: cuenta aparte de 200 USD, 50 % máximo de capital y 2× (`config.json:100-110`).
- Agresiva: cuenta aparte; riesgo nominal 5 %, recortado por margen.
- Piloto real: 1 % por operación, 3 % abierto, 3 posiciones, 2×, BTC/ETH/SOL, pérdida máxima 46 USD
  (`config.json:5-17`), además de `TECHOS_REAL`.

## 7. Riesgo y camino a real

Las barreras son proporcionadas, no simple burocracia: modelo `supera`, estrategia promovida, huella vigente,
subcuenta, wallet API y límites. Las mutaciones muestran cobertura en gates esenciales. No encontré una ruta de panel,
Telegram, agenda, carry o campaña testnet que pueda aprobar por sí sola o enviar a mainnet sin los gates. La campaña
testnet se niega a otra URL según la revisión previa; no se ejecutó por falta de credenciales y por seguridad.

Quedan tres límites:

1. El código de órdenes no ha sido probado contra la API real.
2. La confirmación “manual” de cambios de `piloto_real` no está ligada a un hash local; cualquier reinicio normal carga el
   archivo editado.
3. Ningún stop garantiza precio en un salto.

Con una estrategia sin ventaja, incluso 1 % por operación es un máximo, no un objetivo. Recomiendo 0 % real hasta que
una hipótesis supere; después 0,5 % inicial, 1 posición y parada total al −10 %.

## 8. Infraestructura

- **Panel:** aportan Cuenta, Operaciones, Estrategias/evidencia y Sistema. Mesa, Ceto, núcleo 3D, Macro, Sónar y Taller
  duplican o decoran. Hay dos paneles por migración, no por una necesidad actual (`LEEME.md:57`).
- **Seguridad:** CSP y comandos locales son razonables; el túnel sin clave debe desaparecer. Remoto es solo lectura salvo
  contraseña + `comandos_remotos`, barrera en `panel.py:1221`.
- **Hilos/procesos:** carry fue reforzado en la revisión; descarga serializada y locks reducen carreras. Sigue habiendo
  fragilidad operativa por múltiples procesos y por PC/VPS no coordinados entre máquinas.
- **Despliegue:** scripts plausibles, dependencias bloqueadas, systemd y copias cifrables. No se comprobó instalación ni
  restauración en un VPS real.
- **Pruebas:** muchas sí prueban comportamiento crítico. También hay pruebas de detalles de UI y una dependencia temporal.
  Cuatro de cinco mutaciones críticas se detectaron antes de añadir la quinta.

## 9. Afirmaciones de documentación que no son ciertas o están desfasadas

| Documento | Afirmación | Realidad |
|---|---|---|
| `LEEME.md:112` | Riesgo por operación “1 % por defecto” dentro de la explicación práctica | El default de código es 1 %, pero el `config.json` vigente manda y aplica 3 %; el lector entiende mal el riesgo real del paper |
| `CLAUDE.md:24-29` | Estado actual: piloto real igual a simulado, 3 %/9 %/6/5× | Desde 29/11 el archivo tiene 1 %/3 %/3/2×; la cronología posterior lo corrige, pero el encabezado sigue pareciendo vigente |
| `LEEME.md:258` | Binance/Bybit “No cambia ninguna decisión” | Sus rasgos alimentan el cerebro que decide en simulado; solo el resto del contexto es informativo |
| `LEEME.md:279` | Carry modelado no incluye base ni comprueba spot | La sección anterior (`LEEME.md:238`) y el código actual sí incluyen base y universo con spot; quedó un párrafo antiguo |
| `CLAUDE.md:422-427` | Carry corre como proceso aparte | Desde 29/11 corre dentro del bot (`CLAUDE.md:601-611`, `bot.py:2182`) |
| `LEEME.md:57` | Dos paneles disponibles sin explicar coste | Es compatibilidad de migración; ya no hay justificación funcional para mantener ambos |

## 10. Diferencias entre `main` y la revisión

La revisión cambia 30 archivos: principalmente dimensionado realista de la réplica, margen simulado modelo 6, robustez
del hilo carry, barreras de pruebas sin proxy, limpieza de relajación y textos. No cambia la conclusión económica.

- `main` `34009ae`: 968 pruebas, **1 fallo** dependiente de la fecha (`test_cartera_regimen.py:283`), 3 omitidas.
- revisión `7bbf99d`: 1002 pruebas, **OK**, 3 omitidas.
- auditoría tras añadir la cobertura de salto: 1003 pruebas, **OK**, 3 omitidas.
- Primera clonación Windows con CRLF: 1002 ejecutadas, 1 fallo de codificación; clon LF: 1002 OK.

La revisión es técnicamente preferible a `main`; no convierte ninguna estrategia en rentable.

## 11. Lo que no pude comprobar

- Datos posteriores a la instantánea del 29/11 en la carpeta en marcha: no se leyó esa carpeta.
- `.env`, presencia real de `PANEL_PASSWORD`, Telegram, Groq o wallets: prohibido y no necesario.
- Ejecución en testnet/mainnet, colas, latencia y deslizamiento real.
- Estudios que dependen de `datos_lab_versiones/` o caches no subidas.
- CPU/red/almacenamiento reales durante una semana: solo se cuantificó código y arquitectura.
- Funcionamiento de VPS, R2, Cloudflare y restauración en infraestructura real.
- Si las bases negativas del carry son mercado real, convención de signo o emparejamiento: el estado muestra coherencia
  interna, pero hace falta fixture contemporáneo y terreno reproducible.
- Secretos históricos: la revisión anterior declaró el historial limpio; yo comprobé que `.env` no está versionado y no
  mostré contenidos sensibles, pero no volví a imprimir ni inspeccionar valores de todo el historial.

## 12. Plan recomendado para tres meses

### Semana 1: quitar ruido

1. No pasar a real.
2. Exploración amplia, cerebro no aprobado, ballenas y cartera de funding: solo sombra.
3. Congelar analista IA, agresiva, Macro y nuevas ideas.
4. Unificar panel en cuatro vistas y retirar el clásico.
5. Poner contraseña al túnel y hacer copia/restauración de prueba.

### Semanas 2–6: dos preguntas, no más

1. **Carry ejecutable:** validar signo/unidad de base, registrar las cuatro comisiones y cada pata, explicar por qué una
   oportunidad supera 20 % y base 0,5 %, y no bajar umbrales después de mirar resultados.
2. **`ruptura_4h_regimen`:** seguir el prerregistro sin cambiar definición; solo sombra hasta 30 operaciones y 20 días.
3. Versionar el paquete mínimo de datos/hash que permite repetir cada cifra.

### Semanas 7–12: decisión

- Si carry sigue con 0 operaciones, archivarlo como no operable con este universo/umbral.
- Si ruptura no supera, archivarla; no sustituirla inmediatamente por diez variantes.
- Solo si una hipótesis supera: campaña testnet de 10 escenarios, VPS, alertas y recuperación. Aún no dinero real.

## 13. Decisiones para Roberto

1. **¿Aceptas que todo lo no aprobado pase a sombra?** Recomendación: sí. Alternativa: mantener paper exploratorio, pero
   nunca usar su PnL como evidencia de ventaja.
2. **¿Mantener carry tres meses con posibilidad de 0 operaciones o archivarlo ya?** Recomendación: mantenerlo solo como
   experimento acotado y cerrarlo si no produce cierres válidos.
3. **¿Cerrar la agresiva?** Recomendación: sí; la historia grande es negativa y el vivo corto no la refuta.
4. **¿Simplificar panel/documentación?** Recomendación: sí; conservar cuatro vistas y separar manual vigente de diario.
5. **¿Riesgo paper confirmatorio?** Recomendación: igualarlo al piloto (1 %/3 %), no al exploratorio 3 %/9 %.
6. **¿Confirmación local del hash de `piloto_real`?** Recomendación: sí antes de cualquier modo real.
7. **¿Qué haría con dinero real hoy?** Nada con este bot. No hay ventaja que justifique asumir riesgo.

## 14. Brain

El proyecto `bot-ballenas` estaba accesible, estado `OBSERVED`, sincronización `SYNCED`, 11 tareas activas y ninguna
decisión aprobada. Al terminar se registrará este informe, un checkpoint y propuestas; no se aprobará ninguna decisión.
