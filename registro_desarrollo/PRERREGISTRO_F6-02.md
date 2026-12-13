# F6-02 · Prerregistro de la próxima hipótesis candidata (PREPARADO, SIN REGISTRAR)

Fecha de preparación: 13/12/2026. **No está registrado.** Registrarlo exige la aprobación expresa de Roberto: hasta
entonces no cuenta ninguna operación, el laboratorio no lo evalúa y no cambia nada del bot.

## Qué es

`preregistro.BORRADORES["ruptura_4h_produccion"]`:

| Campo | Valor |
|---|---|
| Estrategia | `ruptura` en 4 h, versión 1 del módulo, con su salida real (`preregistro.salida_real`) |
| Parámetros | `n` 20, `ema` 100, `vol_min` 1,1, `sl_atr` 2,5 (los del laboratorio del 22/11, iguales a `ruptura_4h_regimen`) |
| Población | **producción** (F2-01): solo lo que el bot habría abierto |
| Filtros | régimen de BTC, funding en contra y volatilidad extrema de `config.json` (`laboratorio.FiltroProduccion`) |
| Mercados | los del piloto real |
| Cartera | `validacion.cartera_produccion` con los límites del piloto (`laboratorio.limites_piloto`): huecos, riesgo abierto, una por moneda, mismo lado, operaciones por día y frenos con lo realizado; empieza vacía el día del registro |
| Muestra | fijada de antemano, como las demás: las primeras 30 operaciones cerradas, ampliadas hasta 20 días distintos, solo abiertas desde el registro |
| Juicio | una sola vez, al llegar a la muestra |
| Criterios | (1) media > 0; (2) t por días ≥ umbral (una cola, α 5 % / número de hipótesis); (3) > 0 con costes al doble; (4) **nuevo:** límite inferior del IC por días (una cola, α 5 % / número de hipótesis) de la media con costes al doble > 0 (`criterio: "ic_dias_costes_x2"`) |
| Corrección | la que se fije al registrar: por defecto las 3 ya registradas + esta = **α/4** |

El holdout que pide el plan (F6-02: «IC inferior > 0 con costes al doble y en el holdout») es aquí toda la muestra: son
datos posteriores al registro, que nadie ha mirado al definir la hipótesis.

## Por qué esta

- `ruptura_4h` es la estrategia que hoy opera en simulado (decisión de Roberto del 02/12) y la única de 4 h activa con
  señales (diagnóstico del 12/12).
- `ruptura_4h_regimen` (29/11) la juzga sobre TODO el universo con el régimen de BTC; esta, sobre lo que el bot abriría de
  verdad (piloto, filtros y huecos). Es la población que decide la promoción (`promocion.requisitos_apta`, F2-01).
- Las dos se solapan: si se registran las dos, la corrección por 4 es conservadora (no son independientes).

**Alternativa** que puede preferir Roberto: esperar al primer laboratorio con la población de producción (F2-01) y
prerregistrar la estrategia que mejor salga allí. Es legítimo elegirla mirando el laboratorio, porque el juicio usa solo
datos posteriores al registro; lo que no se puede es cambiar la definición después.

## Lo que hay ya en el código (sin efecto mientras no se registre)

- `preregistro.definicion_para_registrar(clave, fecha_iso, n_hipotesis=None)`: devuelve la definición a copiar a
  `HIPOTESIS` con su fecha y su corrección. No registra nada.
- `preregistro.juzgar(..., criterio="ic_dias_costes_x2")`: la cuarta comprobación. Las hipótesis ya registradas no la
  llevan: sus huellas (`4836e293b617`, `0cd29314870d`, `5271f5bf4aff`) y su juicio no cambian.
- `laboratorio.hipotesis_produccion` y `laboratorio.operaciones_prereg_produccion`: para cada hipótesis REGISTRADA con
  `poblacion: "produccion"`, sus operaciones con los filtros y la cartera del piloto. Si falla, es un bloque informativo
  (no tumba el laboratorio).
- Pruebas: `tests/test_prerregistro_f602.py`.

## Cómo registrarlo (solo con la aprobación de Roberto)

1. Fijar la fecha de registro (00:00 UTC del día de la aprobación o posterior; nunca anterior).
2. `python -c "import preregistro as pr, json; print(json.dumps(pr.definicion_para_registrar('ruptura_4h_produccion', '2026-12-DDT00:00:00Z'), ensure_ascii=False, indent=1))"`
3. Copiar esa definición a `preregistro.HIPOTESIS["ruptura_4h_produccion"]` (y borrarla de `BORRADORES`), con un
   prerregistro formal en `PRERREGISTROS_FORMALES` como el de `ruptura_4h_regimen` (ventaja mínima detectable, potencia,
   criterio de abandono).
4. Pasar las pruebas. Desde ese momento la definición no se toca: cambiarla la deja «invalidada».

Cambia la huella de código (`preregistro.py` y `laboratorio.py` están en `promocion.ARCHIVOS_CODIGO`); hoy no había nada
promovible.

## Lo que no prueba

- Que la estrategia gane: no hay ningún resultado. Con 30 operaciones solo se detectan ventajas grandes (≈ 0,7 R con
  σ ≈ 1,3 R); una «rechazada» no demuestra que no haya una ventaja menor.
- La cartera del piloto usa solo lo realizado y no reproduce todo lo del bot (`laboratorio.NO_REPRODUCIDO_PRODUCCION`).
