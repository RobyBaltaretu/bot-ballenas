# Estado actual

Lo que es verdad hoy en esta versión del bot (rama `desarrollo/plan-auditoria`). Es breve a propósito. La historia y
el detalle técnico están en `LEEME.md`, en `CLAUDE.md` y en `registro_desarrollo/`. Si algo de esos documentos
contradice este manual, **manda este**.

## En una frase

El bot está en **modo investigación**: mide todo en **sombra** y no arriesga nada. Ninguna estrategia ha demostrado
ventaja, y el dinero real está bloqueado por diseño.

## Qué opera y qué no

- **Todas las estrategias están en `SOMBRA`** por defecto (ADR-001): generan señales, se registran y se siguen «en
  papel», pero la cuenta simulada no abre nada. Para que una opere en simulado hay que ponerla a mano en
  `SIMULADO_VALIDACION` (`estados_estrategia` en `config.json`).
- **Archivadas** (`RECHAZADO`, sin vuelta por configuración): retroceso, reversión, funding, fuerza y momentum de 4 h,
  y todas las de 1 h. Están en el cementerio de hipótesis.
- **El cerebro, la memoria y la exploración amplia solo miden**: su opinión queda registrada, pero no abre, ni veta,
  ni cambia tamaños.
- **Las ballenas y Binance/Bybit solo observan.**
- **Retirados del funcionamiento:** la cartera direccional de funding, el analista de IA, macro, CoinGlass y las
  liquidaciones inferidas.
- **La investigación nocturna está congelada** (ADR-002). El laboratorio de los domingos sigue.
- **La cuenta agresiva sigue** como experimento aparte (ADR-003).

## Experimentos vivos

- `ruptura_4h_regimen`: hipótesis prerregistrada. Se juzga con 30 operaciones y 20 días. Con esa muestra solo puede
  detectar una ventaja ≥ 0,73 R.
- **Carry cubierto:** su cuenta ficticia propia. Para entrar exige además un beneficio neto positivo en el escenario
  adverso (≈ 124 %/año de funding). Con 200–230 USD no compensa ni al 200 %/año.

## Seguridad

- **El modo real no arranca:** está bloqueado por `cerrojo_real.INVESTIGACION` antes de leer ninguna clave, y además
  exigiría una confirmación local atada a la huella del código.
- **Parada experimental:** si se pasa un límite, todo vuelve a sombra hasta que lo revises
  (`/revisarparada CONFIRMAR-REVISION`).
- **La cuenta simulada usa los límites del piloto:** 1 %, 3 %, 2x y 3 posiciones.
- **El panel por el túnel sin contraseña es de solo lectura** (ADR-004).

## Dónde mirar

- Configuración que se aplica de verdad: `CONFIGURACION_EFECTIVA.md` (generado; no se edita a mano).
- Experimentos y su criterio: `EXPERIMENTOS.md`.
- Qué hacer ante cada fallo: `OPERACION_Y_RECUPERACION.md`.
- Qué haría falta para el dinero real: `CRITERIOS_DE_PROMOCION.md`.
- Tareas del plan, con commit y evidencia: `registro_desarrollo/TAREAS.md` y `NOTAS_TAREAS.md`.
