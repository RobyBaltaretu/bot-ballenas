# Revisión cruzada (sección 30 del encargo)

La fase 1 está terminada. Los informes 01, 02 y 03 y sus `hallazgos_A*.jsonl` NO se modifican: conservan las
conclusiones iniciales. Desde ahora cada auditor puede leer las carpetas y los informes de los otros dos.

Para cada hallazgo de los otros dos auditores, revísalos TODOS: los P1 y P2, a fondo; los P3, al menos su evidencia.

1. Comprueba la evidencia (archivo:línea, script, resultado).
2. Intenta reproducir el problema: ejecuta el script del otro auditor en una copia privada o escribe uno propio.
3. Evalúa la causa raíz.
4. Cuestiona los supuestos.
5. Busca explicaciones alternativas.
6. Revisa la solución propuesta.
7. Identifica efectos secundarios.
8. Mira si hay una solución más sencilla.
9. Emite un veredicto independiente: `confirma` / `refuta` / `discute` / `pendiente`, con la severidad que tú le darías.

Además:
- Busca descubrimientos que los otros dos hayan pasado por alto, sobre todo en las fronteras entre áreas (p. ej. lo
  cuantitativo que depende de la ejecución, o la IA que depende de los datos). Añádelos como hallazgos nuevos con tu
  prefijo y la numeración siguiente, marcados con `"origen": "revision_cruzada"`.
- Si en tu propio informe hay algo que ahora ves mal, no lo borres: añade una línea en tu jsonl de revisión con
  `veredicto: "autocorreccion"`.
- La coincidencia entre auditores no sustituye a la evidencia. Un P0 o P1 bien demostrado por un solo auditor no se
  descarta por falta de consenso. No busques unanimidad artificial.

Entregables, en tu carpeta:
- `revision_cruzada_AN.jsonl`: una línea por hallazgo revisado, con estos campos: `id`, `veredicto`,
  `severidad_propuesta`, `confianza`, `reproducido` (sí/no/no_aplica), `evidencia`, `causa_raiz_alternativa`,
  `solucion_alternativa`, `efectos_secundarios`, `comentario`.
- `hallazgos_nuevos_AN.jsonl`: en el formato de `FORMATO_HALLAZGO.md`.
- `revision_cruzada_AN.md`: resumen; desacuerdos importantes con sus argumentos; descubrimientos nuevos; y lo que no
  pudiste comprobar.

Siguen en vigor las reglas de seguridad de `REGLAS_COMUNES.md`: copias privadas, ninguna orden, solo GET al panel en
vivo, sin secretos y sin tocar git.
