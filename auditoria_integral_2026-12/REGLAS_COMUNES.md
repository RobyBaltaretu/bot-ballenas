# Reglas comunes de los auditores (obligatorias)

## Independencia (fase 1)
- No leas nada de `auditoria_integral_2026-12/auditor1/`, `auditor2/` ni `auditor3/` salvo tu propia carpeta. No leas
  los informes `01_…`, `02_…` ni `03_…` de los otros auditores hasta que se te pida la revisión cruzada.
- Solo es común `00_INVENTARIO.md`, `inventario/archivos.tsv`, esta hoja, `FORMATO_HALLAZGO.md` y `evidencias/` (datos
  inmutables).
- Las auditorías anteriores del repositorio se pueden leer, pero cada hallazgo se verifica otra vez contra el código del
  commit `8c7a665`. No copies conclusiones: compruébalas. Si coincides con una auditoría anterior, dilo y aporta tu
  propia evidencia.

## Seguridad (sin excepciones)
- **No modifiques** código de producción, `config.json`, datos del repositorio (`registro/`, `papel*.json`,
  `datos_mercado/`, `datos_archivo/`…) ni el estado de git (nada de commit, checkout, stash o reset: lo hace el
  coordinador).
- Escribe **solo** en tu carpeta (`auditoria_integral_2026-12/auditorN/…`) y en tu carpeta privada de trabajo
  `<scratchpad>/aud/<tu-id>/`.
- Para ejecutar código del bot que pueda escribir en la raíz (laboratorio, investigación, historia, motores), **haz
  antes una copia privada** (`cp -r` del repositorio sin `.git` a tu carpeta privada) y trabaja allí.
- Nunca envíes órdenes: ni reales ni de testnet. Nunca llames a `/exchange` de Hyperliquid ni a rutas de órdenes de
  Binance o Bybit. En Hyperliquid, solo `POST /info` público; en Binance y Bybit, solo GET públicos de datos.
- Panel en vivo `https://bot.kreatyalabs.com`: **solo GET** a `/api/...` y a páginas estáticas. Nunca `/api/comando`,
  `/api/config/restaurar` ni ningún POST, PUT o DELETE. Nada de pruebas de carga ni de fuzzing contra el panel en vivo
  (las pruebas de seguridad se hacen contra una copia local en 127.0.0.1).
- No imprimas, copies ni incluyas secretos (`.env`, claves, tokens). Si un archivo o una respuesta tiene algo que
  parezca un secreto, enmascáralo (`abc…xyz`) y dilo.
- No uses Groq ni ningún otro LLM externo para analizar nada.
- Pon un límite de tiempo a los procesos largos y no llenes el disco: hay unos 50 GB libres, y tu carpeta privada no
  debe pasar de 5 GB.

## Rigor
- Clasifica la evidencia de cada afirmación: **reproducido** (lo ejecutaste y se ve), **análisis estático** (lo leíste
  en el código), **evidencia parcial** o **hipótesis**. Una hipótesis nunca se presenta como error confirmado.
- No inventes cifras de rentabilidad, porcentajes de acierto ni referencias. Si un dato no basta, escribe
  «inconcluyente» y di cuántos casos hay.
- Fuentes externas: solo las que hayas consultado de verdad (WebSearch/WebFetch), con URL, autor o entidad, fecha si la
  hay, qué dice, cómo se aplica y sus límites. Si una página no carga, dilo.
- Cobertura honesta: por cada archivo asignado, marca «leído entero línea a línea», «leído parcialmente (líneas …)» o
  «no leído». Nunca digas 100 % si falta algo.
- No ocultes errores para proteger decisiones de diseño anteriores. Tampoco infles la gravedad.

## Entrega
- Hallazgos en `auditorN/hallazgos_<parte>.jsonl` (una línea JSON por hallazgo, formato de `FORMATO_HALLAZGO.md`).
- Cobertura en `auditorN/cobertura_<parte>.tsv`: archivo, responsabilidad, nivel de revisión, pruebas hechas, ids de
  hallazgos y cobertura.
- Informe parcial en `auditorN/informe_<parte>.md`, en español.
- Scripts de diagnóstico en `auditorN/scripts/` (reproducibles, sin red salvo los datos públicos permitidos), con
  resultados en `auditorN/resultados/`.
- Al terminar, responde con un resumen breve: qué cubriste, lo más grave, lo que queda pendiente y dónde están los
  archivos.
