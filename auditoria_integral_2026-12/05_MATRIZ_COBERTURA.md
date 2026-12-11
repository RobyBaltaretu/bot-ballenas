# 05 — Matriz de cobertura

Generada por `consolidacion/generar_documentos.py` a partir de `consolidacion/matriz_cobertura.tsv`, que cruza
el inventario objetivo de la fase 0 (`inventario/archivos.tsv`: 180 archivos de producción, 45 303 líneas en el
commit `8c7a665`) con lo que cada auditor declaró en su `cobertura_AN.tsv`.

## Resumen

- Archivos del inventario: **180** (45303 líneas).
- Estado: completo 180.
- Archivos revisados por 1, 2 y 3 auditores: 1 auditor(es) → 136, 2 auditor(es) → 44.
- «completo» = al menos un auditor lo leyó entero (cobertura 100 % o nivel «leído entero» / «línea a línea» sin
  «parcial»). «parcial» = solo lecturas parciales. «NO REVISADO» = nadie lo declaró.

## Qué NO cubre esta matriz (dicho expresamente)

- **Pruebas (`tests/`, 1 511 pruebas):** no se revisaron línea a línea. Se evaluaron por ejecución (1 511 OK, red
  cortada), cobertura de líneas (77 %, coverage.py), mutaciones (2B: 21 mutaciones, 17 detectadas; 1B: mutaciones
  de la paridad del TMI) y lectura dirigida de las pruebas de las barreras. Ver 02 §19 y A2-S-016.
- **Datos de ejecución** (`registro/`, `datos_*`, `*.json` de estado): se analizaron como datos, no como código.
- **Archivos solo del PC** (`.env`, `bot.log`, `liga_estado.json`, `agresiva_config.json`): sin acceso (ver 08 §5).
- **El Pine original del TMI** solo lo leyó el auditor 1 (1B); A3 no lo revisó (revisión cruzada).

## Matriz completa

| Archivo | Líneas | Asignado | Revisado por | Cobertura declarada | Estado |
|---|---|---|---|---|---|
| `INICIAR.bat` | 3 | A2 | A2 | A2:según nivel_revision | completo |
| `agresiva/__init__.py` | 13 | A1 | A1 | A1:100% | completo |
| `agresiva/cuenta.py` | 386 | A1 | A1 | A1:100% (386/386) | completo |
| `agresiva/historia.py` | 310 | A1 | A1 | A1:100% (310/310) | completo |
| `agresiva/logica.py` | 544 | A1 | A1 | A1:100% (544/544) | completo |
| `agresiva/motor.py` | 636 | A1+2 | A1,A2 | A1:≈ 70% (parte cuantitativa entera; resto para 2B); A2:según nivel_revision | completo |
| `agresiva/tmi/__init__.py` | 15 | A1 | A1 | A1:100% | completo |
| `agresiva/tmi/analista.py` | 236 | A1+3 | A1,A3 | A1:100% de la lógica (236/236 leídas); A3:100% | completo |
| `agresiva/tmi/ejecucion.py` | 511 | A1 | A1 | A1:100% (511/511) | completo |
| `agresiva/tmi/historia.py` | 383 | A1 | A1 | A1:100% (383/383) | completo |
| `agresiva/tmi/indicador.py` | 667 | A1 | A1 | A1:100% (667/667) | completo |
| `agresiva/tmi/paridad.py` | 145 | A1 | A1 | A1:100% (145/145) | completo |
| `agresiva/tmi/pine.py` | 265 | A1 | A1 | A1:100% (265/265) | completo |
| `agresiva/tmi/preset.py` | 93 | A1 | A1 | A1:100% (93/93) | completo |
| `agresiva/tmi/vivo.py` | 403 | A1 | A1,A3 | A1:100% (403/403); A3:~15% | completo |
| `alertas.py` | 61 | A2 | A2 | A2:según nivel_revision | completo |
| `analista_ia.py` | 750 | A3 | A3 | A3:100% | completo |
| `aprendizaje.py` | 342 | A1 | A1,A3 | A1:100%; A3:~20% | completo |
| `archivo.py` | 206 | A2 | A2,A3 | A2:100 %; A3:~15% (lógica: otro auditor) | completo |
| `ballenas.py` | 162 | A1 | A1,A3 | A1:100%; A3:~20% (lógica: otro auditor) | completo |
| `bot.py` | 2717 | A2 | A2,A3 | A2:100 %; A3:~15% | completo |
| `calendario_macro.py` | 103 | A3 | A3 | A3:100% | completo |
| `carry/__init__.py` | 12 | A2 | A2 | A2:según nivel_revision | completo |
| `carry/ejecucion.py` | 146 | A2 | A2 | A2:según nivel_revision | completo |
| `carry/logica.py` | 302 | A1 | A1 | A1:100% | completo |
| `carry/motor.py` | 537 | A2 | A2 | A2:según nivel_revision | completo |
| `carry/papel_perp.py` | 111 | A2 | A2 | A2:según nivel_revision | completo |
| `carry/papel_spot.py` | 108 | A2 | A2 | A2:según nivel_revision | completo |
| `carry/politica.py` | 76 | A1 | A1 | A1:100% | completo |
| `carry/terreno.py` | 157 | A2 | A2 | A2:según nivel_revision | completo |
| `cartera_funding.py` | 121 | A1 | A1 | A1:100% | completo |
| `cerebro.py` | 184 | A3 | A3 | A3:100% | completo |
| `cerebro_vivo.py` | 213 | A3 | A3 | A3:100% | completo |
| `cerrojo_real.py` | 122 | A2 | A2 | A2:100 % | completo |
| `coinglass.py` | 134 | A1 | A1,A3 | A1:100%; A3:~20% (desactivado) | completo |
| `compat.py` | 86 | A2 | A2 | A2:100 % | completo |
| `comprobar.py` | 185 | A2 | A2 | A2:según nivel_revision | completo |
| `conciliacion_pnl.py` | 67 | A2 | A2 | A2:100 % | completo |
| `config_panel.py` | 424 | A2 | A2 | A2:según nivel_revision | completo |
| `configuracion.py` | 756 | A2 | A2 | A2:según nivel_revision | completo |
| `contabilidad.py` | 86 | A2 | A2 | A2:100 % | completo |
| `contexto_externo.py` | 356 | A3 | A3 | A3:100% | completo |
| `curva_valor.py` | 124 | A2 | A2 | A2:100 % | completo |
| `datos.py` | 180 | A2 | A2 | A2:100 % | completo |
| `despliegue/actualizar_vps.sh` | 65 | A2 | A2 | A2:según nivel_revision | completo |
| `despliegue/avisos.py` | 32 | A2 | A2 | A2:según nivel_revision | completo |
| `despliegue/bot-ballenas-agresiva.service` | 17 | A2 | A2 | A2:según nivel_revision | completo |
| `despliegue/bot-ballenas-carry.service` | 19 | A2 | A2 | A2:según nivel_revision | completo |
| `despliegue/bot-ballenas-copia.service` | 13 | A2 | A2 | A2:según nivel_revision | completo |
| `despliegue/bot-ballenas-copia.timer` | 10 | A2 | A2 | A2:según nivel_revision | completo |
| `despliegue/bot-ballenas-investigacion.path` | 9 | A2 | A2 | A2:según nivel_revision | completo |
| `despliegue/bot-ballenas-investigacion.service` | 20 | A2 | A2 | A2:según nivel_revision | completo |
| `despliegue/bot-ballenas-investigacion.timer` | 10 | A2 | A2 | A2:según nivel_revision | completo |
| `despliegue/bot-ballenas-laboratorio.path` | 9 | A2 | A2 | A2:según nivel_revision | completo |
| `despliegue/bot-ballenas-laboratorio.service` | 20 | A2 | A2 | A2:según nivel_revision | completo |
| `despliegue/bot-ballenas-laboratorio.timer` | 9 | A2 | A2 | A2:según nivel_revision | completo |
| `despliegue/bot-ballenas-panel.service` | 17 | A2 | A2 | A2:según nivel_revision | completo |
| `despliegue/bot-ballenas-recordatorio.service` | 9 | A2 | A2 | A2:según nivel_revision | completo |
| `despliegue/bot-ballenas-recordatorio.timer` | 9 | A2 | A2 | A2:según nivel_revision | completo |
| `despliegue/bot-ballenas.service` | 26 | A2 | A2 | A2:según nivel_revision | completo |
| `despliegue/campana_testnet.py` | 194 | A2 | A2 | A2:según nivel_revision | completo |
| `despliegue/cloudflare_linux.sh` | 32 | A2 | A2 | A2:según nivel_revision | completo |
| `despliegue/cloudflare_windows.ps1` | 44 | A2 | A2 | A2:según nivel_revision | completo |
| `despliegue/configurar_copias.sh` | 53 | A2 | A2 | A2:según nivel_revision | completo |
| `despliegue/copia_seguridad.sh` | 86 | A2 | A2 | A2:según nivel_revision | completo |
| `despliegue/desconectar_cloudflare_windows.ps1` | 16 | A2 | A2 | A2:según nivel_revision | completo |
| `despliegue/energia_windows.ps1` | 28 | A2 | A2 | A2:según nivel_revision | completo |
| `despliegue/iniciar_windows.ps1` | 219 | A2 | A2 | A2:según nivel_revision | completo |
| `despliegue/instalar_vps.sh` | 208 | A2 | A2 | A2:según nivel_revision | completo |
| `despliegue/parar_windows.ps1` | 47 | A2 | A2 | A2:según nivel_revision | completo |
| `despliegue/preparar_actualizacion.ps1` | 30 | A2 | A2 | A2:según nivel_revision | completo |
| `despliegue/preparar_migracion.ps1` | 37 | A2 | A2 | A2:según nivel_revision | completo |
| `despliegue/restaurar.sh` | 54 | A2 | A2 | A2:según nivel_revision | completo |
| `despliegue/vigilar_agresiva.ps1` | 12 | A2 | A2 | A2:según nivel_revision | completo |
| `diagnostico.py` | 107 | A2 | A2 | A2:según nivel_revision | completo |
| `ejecucion.py` | 480 | A2 | A2 | A2:100 % | completo |
| `ejecucion_publica.py` | 71 | A2 | A2 | A2:100 % | completo |
| `estados_estrategia.py` | 179 | A2 | A2 | A2:según nivel_revision | completo |
| `estrategia.py` | 269 | A1 | A1 | A1:100% | completo |
| `estudios.py` | 119 | A1 | A1 | A1:100% | completo |
| `estudios_ext/__init__.py` | 7 | A1 | A1 | A1:100% | completo |
| `estudios_ext/carry2026.py` | 157 | A1 | A1 | A1:100% | completo |
| `estudios_ext/datos.py` | 103 | A1 | A1 | A1:100% | completo |
| `estudios_ext/factor_funding.py` | 166 | A1 | A1 | A1:100% | completo |
| `estudios_ext/metricas.py` | 139 | A1 | A1 | A1:100% | completo |
| `estudios_ext/paridad.py` | 191 | A1 | A1 | A1:100% | completo |
| `estudios_ext/rasgos.py` | 89 | A1 | A1 | A1:100% | completo |
| `estudios_ext/tendencia.py` | 268 | A1 | A1 | A1:100% | completo |
| `experimentos.py` | 176 | A1 | A1 | A1:100% | completo |
| `feed.py` | 386 | A2 | A2 | A2:según nivel_revision | completo |
| `gestor.py` | 1656 | A2 | A2 | A2:100 % | completo |
| `herramientas/abrir-panel.bat` | 8 | A2 | A2 | A2:según nivel_revision | completo |
| `herramientas/activar-arranque-automatico.bat` | 6 | A2 | A2 | A2:según nivel_revision | completo |
| `herramientas/activar-investigacion-nocturna.bat` | 13 | A2 | A2 | A2:según nivel_revision | completo |
| `herramientas/activar-laboratorio-semanal.bat` | 13 | A2 | A2 | A2:según nivel_revision | completo |
| `herramientas/comprobar.bat` | 6 | A2 | A2 | A2:según nivel_revision | completo |
| `herramientas/conectar-cloudflare.bat` | 2 | A2 | A2 | A2:según nivel_revision | completo |
| `herramientas/configurar-energia.bat` | 2 | A2 | A2 | A2:según nivel_revision | completo |
| `herramientas/desactivar-arranque-automatico.bat` | 4 | A2 | A2 | A2:según nivel_revision | completo |
| `herramientas/desactivar-investigacion-nocturna.bat` | 5 | A2 | A2 | A2:según nivel_revision | completo |
| `herramientas/desactivar-laboratorio-semanal.bat` | 4 | A2 | A2 | A2:según nivel_revision | completo |
| `herramientas/desconectar-cloudflare.bat` | 2 | A2 | A2 | A2:según nivel_revision | completo |
| `herramientas/investigar.bat` | 11 | A2 | A2 | A2:según nivel_revision | completo |
| `herramientas/laboratorio.bat` | 13 | A2 | A2 | A2:según nivel_revision | completo |
| `herramientas/parar-para-migrar.bat` | 2 | A2 | A2 | A2:según nivel_revision | completo |
| `herramientas/preparar-actualizacion.bat` | 2 | A2 | A2 | A2:según nivel_revision | completo |
| `herramientas/preparar-migracion.bat` | 2 | A2 | A2 | A2:según nivel_revision | completo |
| `herramientas/probar-avisos.bat` | 10 | A2 | A2 | A2:según nivel_revision | completo |
| `herramientas/telegram-ver-chat-id.bat` | 8 | A2 | A2 | A2:según nivel_revision | completo |
| `herramientas/ver-informe.bat` | 8 | A2 | A2 | A2:según nivel_revision | completo |
| `historia_externa.py` | 389 | A1 | A1 | A1:100% | completo |
| `informe.py` | 122 | A2 | A2 | A2:según nivel_revision | completo |
| `instancia.py` | 112 | A2 | A2 | A2:100 % (Windows/msvcrt sin ejecutar) | completo |
| `inteligencia.py` | 1686 | A3 | A3 | A3:100% | completo |
| `investigacion.py` | 813 | A1 | A1 | A1:100% | completo |
| `laboratorio.py` | 1929 | A1 | A1,A3 | A1:100%; A3:~10% | completo |
| `laboratorio_semanal.py` | 131 | A1 | A1 | A1:100% | completo |
| `ledger.py` | 483 | A2 | A2,A3 | A2:100 %; A3:parcial | completo |
| `liga.py` | 1179 | A2 | A2,A3 | A2:según nivel_revision; A3:~5% | completo |
| `liga_metricas.py` | 322 | A1 | A1 | A1:100% | completo |
| `liga_politica.py` | 231 | A1 | A1 | A1:100% | completo |
| `limitador.py` | 101 | A2 | A2 | A2:100 % | completo |
| `manifiesto_datos.py` | 134 | A1 | A1 | A1:100% | completo |
| `manual.py` | 81 | A2 | A2 | A2:según nivel_revision | completo |
| `mercado.py` | 290 | A2 | A2,A3 | A2:100 %; A3:~40% (lógica: otro auditor) | completo |
| `mercado_unificado.py` | 87 | A3 | A3 | A3:100% | completo |
| `modelo_costes.py` | 98 | A1 | A1 | A1:100% | completo |
| `motor.py` | 615 | A1 | A1 | A1:100% | completo |
| `noticias.py` | 468 | A3 | A3 | A3:100% | completo |
| `noticias_ia.py` | 815 | A3 | A3 | A3:100% | completo |
| `notificaciones.py` | 183 | A2 | A2 | A2:según nivel_revision | completo |
| `observabilidad.py` | 278 | A2 | A2 | A2:según nivel_revision | completo |
| `panel.py` | 1759 | A3 | A2,A3 | A2:según nivel_revision; A3:100% | completo |
| `panel_web/assets/app.css` | 1533 | A3 | A2,A3 | A2:según nivel_revision; A3:100% | completo |
| `panel_web/assets/js/anim.js` | 91 | A3 | A2,A3 | A2:según nivel_revision; A3:100% | completo |
| `panel_web/assets/js/api.js` | 58 | A3 | A2,A3 | A2:según nivel_revision; A3:100% | completo |
| `panel_web/assets/js/app.js` | 130 | A3 | A2,A3 | A2:según nivel_revision; A3:100% | completo |
| `panel_web/assets/js/componentes.js` | 141 | A3 | A2,A3 | A2:según nivel_revision; A3:100% | completo |
| `panel_web/assets/js/dom.js` | 131 | A3 | A2,A3 | A2:según nivel_revision; A3:100% | completo |
| `panel_web/assets/js/estado.js` | 63 | A3 | A2,A3 | A2:según nivel_revision; A3:100% | completo |
| `panel_web/assets/js/formato.js` | 88 | A3 | A2,A3 | A2:según nivel_revision; A3:100% | completo |
| `panel_web/assets/js/grafico.js` | 174 | A3 | A2,A3 | A2:según nivel_revision; A3:100% | completo |
| `panel_web/assets/js/info.js` | 70 | A3 | A2,A3 | A2:según nivel_revision; A3:100% | completo |
| `panel_web/assets/js/marco.js` | 146 | A3 | A2,A3 | A2:según nivel_revision; A3:100% | completo |
| `panel_web/assets/js/vistas/actividad.js` | 232 | A3 | A2,A3 | A2:según nivel_revision; A3:100% | completo |
| `panel_web/assets/js/vistas/agresiva.js` | 541 | A3 | A2,A3 | A2:según nivel_revision; A3:100% | completo |
| `panel_web/assets/js/vistas/agresiva_tmi.js` | 192 | A3 | A2,A3 | A2:según nivel_revision; A3:100% | completo |
| `panel_web/assets/js/vistas/aprendizaje.js` | 61 | A3 | A2,A3 | A2:según nivel_revision; A3:100% | completo |
| `panel_web/assets/js/vistas/ballenas.js` | 58 | A3 | A2,A3 | A2:según nivel_revision; A3:100% | completo |
| `panel_web/assets/js/vistas/carry.js` | 146 | A3 | A2,A3 | A2:según nivel_revision; A3:100% | completo |
| `panel_web/assets/js/vistas/configuracion.js` | 149 | A3 | A2,A3 | A2:según nivel_revision; A3:100% | completo |
| `panel_web/assets/js/vistas/estrategias.js` | 364 | A3 | A2,A3 | A2:según nivel_revision; A3:100% | completo |
| `panel_web/assets/js/vistas/explicaciones.js` | 65 | A3 | A2,A3 | A2:según nivel_revision; A3:100% | completo |
| `panel_web/assets/js/vistas/inicio.js` | 428 | A3 | A2,A3 | A2:según nivel_revision; A3:100% | completo |
| `panel_web/assets/js/vistas/inteligencia.js` | 440 | A3 | A2,A3 | A2:según nivel_revision; A3:100% | completo |
| `panel_web/assets/js/vistas/liga.js` | 236 | A3 | A2,A3 | A2:según nivel_revision; A3:100% | completo |
| `panel_web/assets/js/vistas/mas.js` | 80 | A3 | A2,A3 | A2:según nivel_revision; A3:100% | completo |
| `panel_web/assets/js/vistas/noticias.js` | 277 | A3 | A2,A3 | A2:según nivel_revision; A3:100% | completo |
| `panel_web/assets/js/vistas/objetivo.js` | 159 | A3 | A2,A3 | A2:según nivel_revision; A3:100% | completo |
| `panel_web/assets/js/vistas/operaciones.js` | 1045 | A3 | A2,A3 | A2:según nivel_revision; A3:100% | completo |
| `panel_web/assets/js/vistas/sistema.js` | 105 | A3 | A2,A3 | A2:según nivel_revision; A3:100% | completo |
| `panel_web/assets/js/vistas/taller.js` | 239 | A3 | A2,A3 | A2:según nivel_revision; A3:100% | completo |
| `panel_web/index.html` | 86 | A3 | A2,A3 | A2:según nivel_revision; A3:100% | completo |
| `papel.py` | 812 | A2 | A2 | A2:100 % | completo |
| `parada_experimental.py` | 65 | A2 | A2 | A2:100 % | completo |
| `preregistro.py` | 266 | A1 | A1 | A1:100% | completo |
| `promocion.py` | 694 | A2 | A2 | A2:según nivel_revision | completo |
| `referencias.py` | 252 | A1 | A1 | A1:100% | completo |
| `replica_piloto.py` | 323 | A1 | A1 | A1:100% | completo |
| `revisiones.py` | 168 | A2 | A2 | A2:según nivel_revision | completo |
| `riesgo.py` | 557 | A1 | A1 | A1:100% | completo |
| `seleccion.py` | 173 | A1 | A1 | A1:100% | completo |
| `senales.py` | 427 | A1 | A1 | A1:100% | completo |
| `supervisor.py` | 39 | A2 | A2 | A2:según nivel_revision | completo |
| `taller.py` | 348 | A3 | A3 | A3:100% | completo |
| `trazabilidad.py` | 112 | A2 | A2 | A2:100 % | completo |
| `validacion.py` | 1133 | A1 | A1 | A1:100% | completo |
| `veredicto.py` | 394 | A1 | A1,A3 | A1:100%; A3:parcial | completo |
| `versiones_datos.py` | 84 | A2 | A2 | A2:100 % | completo |
| `vigilancia.py` | 146 | A2 | A2 | A2:100 % | completo |
