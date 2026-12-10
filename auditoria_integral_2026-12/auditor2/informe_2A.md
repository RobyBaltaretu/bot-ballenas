# Auditoría integral 2026-12, parte 2A: núcleo de ejecución y persistencia

Auditor 2 (ingeniería de software, ejecución y seguridad). Commit auditado: `8c7a665`. Informe escrito de forma incremental:
las secciones marcadas «(en curso)» no están cerradas.

Archivos asignados (~8 000 líneas): `bot.py`, `gestor.py`, `ejecucion.py`, `papel.py`, `ledger.py`, `instancia.py`,
`compat.py`, `limitador.py`, `mercado.py`, `datos.py`, `archivo.py`, `contabilidad.py`, `conciliacion_pnl.py`,
`curva_valor.py`, `trazabilidad.py`, `vigilancia.py`, `parada_experimental.py`, `cerrojo_real.py`,
`ejecucion_publica.py`, `versiones_datos.py`. Todos leídos enteros (ver `cobertura_2A.tsv`).

Todo lo dinámico se ejecutó en una copia privada del repositorio, con la cuenta simulada (`papel.py`) y el `MercadoFalso`
de las pruebas. Importar el paquete `tests` corta la red: ningún script puede salir a internet ni enviar órdenes.

## 1. Resumen (en curso)

| id | sev. | verificación | qué pasa |
|---|---|---|---|
| A2-E-001 | P1 | reproducido | Un cierre fallido deja la operación en «cerrando» para siempre: no se reintenta y se pierde su gestión |
| A2-E-002 | P2 | reproducido | Una orden propia colocada justo antes de un corte no se adopta al reiniciar: congela el mercado, duplica el stop y, en una ampliación, deja parte de la posición sin stop |
| A2-E-003 | P2 | reproducido | La protección de `estado.json` dañado funciona una sola vez: el segundo arranque entra a ciegas (y el `estado.json` del repositorio es inválido) |
| A2-E-004 | P2 | reproducido | Si la última línea del ledger está cortada, el evento siguiente se pierde |
| A2-E-005 | P2 | reproducido | La rotación del ledger usa `os.replace` sin reintentos: en Windows lanza `PermissionError` dentro de `registrar()` |
| A2-E-006 | P3 | reproducido | Tras un corte en el cierre, la causa se reinventa y queda un `cierre` duplicado (`curva_valor` lo cuenta dos veces) |
| A2-E-007 | P3 | reproducido | Con `papel.json` dañado el bot no arranca y entra en un bucle de reinicios; no hay `.bak` y se escribe sin `fsync` |
| A2-E-008 | P2 | reproducido | Un corte de red de unos 75 s activa una parada experimental que bloquea las entradas en simulado y no se levanta sola |
| A2-E-009 | P3 · antes_de_real | análisis estático | En real, `Exchange` se crea sin timeout |

## 2. Hallazgos confirmados del núcleo

### A2-E-001 (P1, reproducido): una operación en «cerrando» no se vuelve a intentar cerrar

`Gestor.cerrar()` (`gestor.py:1445-1478`) sigue este orden:

1. Pone la operación en `cerrando` y cancela tp1 y tpf.
2. Lee la cuenta. Si la lectura falla, devuelve `False` sin avisar.
3. Lanza tres IOC reduce-only. Si no cierran, avisa «lo reintento en el siguiente ciclo» y devuelve `False`.

Pero ese siguiente ciclo no existe. Estas funciones solo actúan sobre operaciones en `abierta` o `parcial`, así que
saltan la que está en `cerrando`:

- `gestionar()` (`gestor.py:1223`);
- `vigilar_liquidacion` (`gestor.py:414`);
- `ampliable` (`gestor.py:1350`);
- la reposición de objetivos (`gestor.py:375`).

`causa_pendiente` no lo lee nadie. Solo vuelven a llamar a `cerrar()` la emergencia y `/cerrarbot`.

Resultado del script `scripts/2A_cerrando_sin_reintento.py` (`resultados/2A_cerrando_sin_reintento.json`):

| escenario | tras el fallo | tras 10 ciclos normales (2,5 h, precio +2,99 R) |
|---|---|---|
| A: una lectura 502 dentro de un cierre por tiempo máximo | `cerrando`, 0 órdenes de cierre, **0 avisos**, objetivos 2 → 0 | posición abierta, `cerrando`, stop sin mover (3920,4), sin pasar a sin pérdidas |
| B: 3 IOC rechazadas («could not immediately match») | `cerrando`, aviso «lo reintento…» | igual: ningún reintento |

**Excepción, parcial.** Si la causa del cierre es un stop disparado o cruzado, la posición se queda sin stop. Entonces la
conciliación la ve en `sin_stop` y `_recuperar_stop` vuelve a intentar el cierre. Con la política
`reponer_y_alertar`, en cambio, repone el stop pero no reintenta el cierre.

**Causas afectadas:** tiempo máximo, funding extremo, «liquidación más cerca que el stop» y «no se pudo poner el
stop».

**Probabilidad:** en simulado es baja, porque las lecturas son locales y el libro admite un deslizamiento de hasta el
5 %. En real es mayor, por los errores 5xx y 429 de la API. El ledger del repositorio no muestra ningún caso: 13
salidas pedidas y 13 cierres.

## 3. Mapa del flujo (en curso)

## 4. Persistencia: escenarios de reinicio

**Script:** `scripts/2A_reinicios.py`. **Resultados:** `resultados/2A_reinicios.json` y
`resultados/2A_reinicios_extra.json`.

**Cómo se simula el corte.** Se «mata» el proceso lanzando una `BaseException`, que el bot no captura porque solo
atrapa `Exception`. Lo que queda en disco es lo último que el gestor guardó con su función `guardar()`. Después se
arranca un `Gestor` nuevo con ese estado, `papel.json` y el ledger tal como quedaron, y se concilia de 3 a 10 veces.

| # | punto del corte | qué pasa al reiniciar | veredicto |
|---|---|---|---|
| R1 | antes de enviar la entrada (la operación ya se guardó como `enviada`) | se cierra como «entrada sin ejecutar»; nada abierto | correcto |
| R2 | entrada IOC ejecutada, sin respuesta | adopta la posición desde la cuenta, pone el stop y los objetivos, y la deja `abierta` | correcto |
| R2b | entrada ALO en reposo, sin respuesta | cancela la ALO huérfana (por el ledger) y cierra «entrada sin ejecutar» | correcto |
| R3 | llena, corte antes de enviar el stop | detecta que falta el stop, lo repone y avisa | correcto (unos segundos sin stop en el exchange) |
| R4 / R4b | stop aceptado, corte antes de guardar | **2 stops**, mercado **congelado** durante toda la operación y aviso «¿otra instancia?»; con +2,49 R no pasa a sin pérdidas | **A2-E-002** |
| R5c | ampliación IOC ejecutada, corte antes de anotarla | cuenta 0,075 frente a op 0,05: **0,025 sin stop** y congelado | **A2-E-002** |
| R6 | IOC de cierre ejecutada, corte antes de contabilizar | cierre registrado como «stop-loss», cuando era «tiempo máximo» | A2-E-006 (P3) |
| R6b | corte justo después de escribir el evento `cierre` | segundo `cierre` en el ledger (deduplicado por `cierre_id` en `operaciones()`, pero no en `curva_valor`) | A2-E-006 (P3) |
| R7 | `estado.json` cortado o vacío | con `.bak`: recupera la versión anterior. Sin `.bak`: `EstadoDanado`… y **el segundo arranque entra a ciegas** | **A2-E-003** |
| R7e | `estado.json` del repositorio (copia del 02/12) | **JSON inválido**: le falta la llave final | A2-E-003 (evidencia parcial) |
| R8 | `papel.json` cortado o vacío | `JSONDecodeError`: no arranca y entra en un bucle de reinicios cada 30 s; no hay `.bak` | A2-E-007 (P3) |
| R9 | ledger con la última línea cortada | **el evento siguiente se pierde** (queda pegado a la línea rota) | **A2-E-004** |
| R10 | rotación del ledger con `PermissionError` (Windows) | la excepción sale de `registrar()` y el evento no se escribe | **A2-E-005** |
| R11 | dos instancias en la misma carpeta o cuenta | la segunda falla con `InstanciaDuplicada` | correcto |

**Lo que está bien hecho:**

- la operación se guarda **antes** de enviar;
- `orden_enviada` va al ledger antes del envío y con `fsync`;
- una respuesta dudosa se resuelve consultando por cloid, sin reenviar;
- una entrada a medias se reconstruye desde la cuenta;
- las órdenes huérfanas de operaciones cerradas se cancelan reconociéndolas por el ledger.

**La debilidad común** (A2-E-002 y A2-E-006): todo lo que el gestor apunta en `op` **después** de recibir la respuesta
(stop, objetivos, ampliación, causa del cierre) se pierde si el proceso cae en ese intervalo. Al reiniciar, la
conciliación no aprovecha el ledger para las operaciones que siguen abiertas.

**Otros puntos:**

- `compat.reemplazar` funciona como se describe: reintenta ante `PermissionError` durante unos 10 s.
- Ni `guardar_json`, ni `papel._guardar`, ni `shutil.copy2` (el `.bak`) hacen `fsync` antes de `os.replace`. Tras un
  corte de luz, el archivo nuevo puede quedar vacío; la defensa en ese caso es el `.bak`, que tampoco tiene `fsync`.
- El bloqueo de instancia (`instancia.py`) usa `fcntl` o `msvcrt` sobre `bot.lock` y sobre un archivo por cuenta en
  `~/.bot-ballenas/bloqueos/`. Se comprobó en Linux (R11); en Windows no se ha comprobado.

## 5. Tabla PAPER–LIVE (en curso)

## 6. Integración con Hyperliquid (en curso)

## 7. Puerta a real (en curso)

## 8. Observabilidad (en curso)

## 9. Arquitectura y rendimiento (en curso)

## 10. Fuentes externas (en curso)

## 11. Causas raíz (en curso)

## 12. Lo NO verificado (en curso)
