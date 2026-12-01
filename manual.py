"""Manual vigente (P09-T06). Genera CONFIGURACION_EFECTIVA.md a partir de config.json + el validador, para que el
documento no pueda quedarse desfasado: una prueba lo regenera y lo compara. Solo escribe un informe.

Uso: python manual.py   (reescribe CONFIGURACION_EFECTIVA.md con la configuración actual)
"""
import os

import cerrojo_real
import configuracion as conf
import estados_estrategia as ee
import riesgo

AQUI = os.path.dirname(os.path.abspath(__file__))
RUTA = os.path.join(AQUI, "CONFIGURACION_EFECTIVA.md")
CLAVES_RIESGO = ("riesgo_por_operacion_pct", "riesgo_abierto_max_pct", "max_posiciones_abiertas", "max_mismo_lado",
                 "apalancamiento_max", "perdida_diaria_max_pct", "perdida_semanal_max_pct", "drawdown_max_pct",
                 "duracion_max_global_h")


def cargar(ruta=None):
    c, _ = conf.migrar(conf.cargar(ruta or os.path.join(AQUI, "config.json")))
    return conf.validar(c, entorno={})


def configuracion_efectiva_md(c):
    from carry import logica as carry
    ef = conf.efectiva(c)
    lineas = ["# Configuración efectiva", "",
              "Generado por `python manual.py` a partir de `config.json` y del validador del bot. **No se edita a mano**: "
              "una prueba lo regenera y falla si no coincide.", "",
              f"- Modo: **{c['modo']}**",
              f"- Límites de la cuenta simulada: **{c['simulado']['limites']}** "
              f"({'los del piloto real' if c['simulado']['limites'] == 'piloto' else 'prueba de estrés'})",
              f"- Cerrojo del modo real durante la investigación: **{'puesto' if cerrojo_real.INVESTIGACION else 'QUITADO'}**",
              f"- Estado por defecto de las estrategias: **{c['estados_estrategia']['por_defecto']}**",
              f"- Estrategias archivadas (siempre RECHAZADO): {', '.join(sorted(ee.ARCHIVADAS))}",
              f"- Módulos que solo observan: {', '.join(sorted(ee.MODULOS_SOLO_OBSERVACION))}", "",
              "## Riesgo que se aplica de verdad", "", "| Límite | Valor | De dónde sale |", "|---|---|---|"]
    for k in CLAVES_RIESGO:
        lineas.append(f"| {k} | {ef['riesgo'][k]} | {ef['fuente'].get(k, 'riesgo')} |")
    lineas += ["", "## Techos del dinero real (fijos en el código)", ""]
    lineas += [f"- {k}: {v}" for k, v in sorted(riesgo.TECHOS_REAL.items())]
    cc = carry.CFG_DEFECTO
    lineas += ["", "## Carry (cuenta simulada propia)", "",
               f"- Activo en config.json: {bool((c.get('carry') or {}).get('activa'))}",
               f"- Funding mínimo para entrar: {cc['funding_min_anual_pct']} %/año y, además, beneficio neto adverso "
               f"positivo a {cc['horizonte_neto_h']} h (≈ {carry.funding_minimo_neto_anual_pct():.0f} %/año)", ""]
    import liga_politica as lp
    lg = c.get("liga") or {}
    pol = lg.get("politica") or {}
    lineas += ["## Liga de estrategias (P13: solo niveles simulados)", "",
               f"- Activa: {lg.get('activa')} · autopromoción: {lg.get('autopromocion')} · evaluación: "
               f"{lg.get('evaluacion')} cada {lg.get('frecuencia_min')} min",
               f"- Política: {pol.get('id')} v{pol.get('version')} desde {pol.get('vigente_desde')} "
               f"(hash {lp.hash_politica(pol)})",
               f"- Caducidad de una versión: {lg.get('caducidad_dias')} días · enfriamiento tras un cambio: "
               f"{lg.get('enfriamiento_dias')} días · confianza IC{int(lg.get('nivel_confianza', 0.9) * 100)}",
               "- Nunca promociona a testnet ni a real (estados_estrategia.TRANSICIONES_AUTOMATICAS)", "",
               "| Nivel | Riesgo por operación | Posiciones por estrategia | Riesgo agregado | Apalancamiento |",
               "|---|---|---|---|---|"]
    for nivel in lp.ORDEN_NIVELES:
        x = lp.limites_nivel(c, nivel)
        lineas.append(f"| {nivel} | {x['riesgo_por_operacion_pct']} % | {x['max_posiciones_por_estrategia']} | "
                      f"{x['riesgo_agregado_pct']} % | {x['apalancamiento_max']}x |")
    lineas += ["", "| Familia | Promocionable | Puertas |", "|---|---|---|"]
    for nombre, fam in sorted((pol.get("familias") or {}).items()):
        puertas = "; ".join(f"{n}: " + ", ".join(f"{k}={v}" for k, v in sorted(p.items()))
                            for n, p in (fam.get("puertas") or {}).items()) or (fam.get("motivo") or "—")
        lineas.append(f"| {nombre} | {'sí' if fam.get('promocionable') else 'no'} | {puertas} |")
    lineas.append("")
    return "\n".join(lineas)


def escribir(c=None, ruta=RUTA):
    with open(ruta, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(configuracion_efectiva_md(c or cargar()))
    return ruta


if __name__ == "__main__":
    print(escribir())
