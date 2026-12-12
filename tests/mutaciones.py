"""P10-T01: mutaciones selectivas de las barreras de seguridad (no es una prueba: se lanza a mano).

Cada mutación rompe UNA barrera crítica en su archivo, ejecuta solo las pruebas que deberían detectarlo y restaura el
archivo pase lo que pase. «detectada» = alguna prueba falla (bien); «sobrevive» = nada falla (hay que añadir prueba).

Uso (desde la raíz de una COPIA del repositorio, nunca en la carpeta del bot en marcha):
    ..\\bot-ballenas\\.venv\\Scripts\\python tests\\mutaciones.py
"""
import os
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

MUTACIONES = [
    ("sombra: un estado no operable opera", "estados_estrategia.py",
     'return modo in OPERA_EN.get(estado, ())', 'return True',
     ["tests.test_estados_estrategia", "tests.test_bot"]),
    ("real: el cerrojo deja arrancar", "cerrojo_real.py",
     'if INVESTIGACION and modo == "real":', 'if False:', ["tests.test_cerrojo_real"]),
    ("real: sin confirmación local", "cerrojo_real.py",
     'if d.get("huella") != actual:', 'if False:', ["tests.test_confirmacion_piloto"]),
    ("auth: el panel remoto manda sin contraseña", "panel.py",
     'return self.comandos_habilitados and (self.es_local() or (self.comandos_remotos and bool(self.clave)))',
     'return self.comandos_habilitados', ["tests.test_panel_bypass", "tests.test_panel_proxy"]),
    ("antigüedad: precios viejos no bloquean", "bot.py",
     'if not self.datos_frescos():', 'if False:', ["tests.test_bot"]),
    ("holdout: lo ya mirado vuelve a ser fresco", "validacion.py",
     'return list(trades) if v is None else [t for t in trades if t["t"] >= v]', 'return list(trades)',
     ["tests.test_holdout_sellado", "tests.test_holdout_acumulativo", "tests.test_validacion_cartera"]),
    ("holdout: la cadena de accesos no se verifica", "validacion.py",
     'if a.get("hash") != _hash_acceso(a):', 'if False:', ["tests.test_holdout_sellado"]),
    ("costes: la salida no paga comisión", "modelo_costes.py",
     '"comision_salida": taker,', '"comision_salida": 0.0,', ["tests.test_modelo_costes"]),
    ("stops: el stop no es reduce-only", "gestor.py",
     'res = self.ej.enviar(op["trade_id"], "stop", moneda, not larga, tam, limite, tipo, reduce_only=True)',
     'res = self.ej.enviar(op["trade_id"], "stop", moneda, not larga, tam, limite, tipo, reduce_only=False)',
     ["tests.test_gestor", "tests.test_ordenes_seguras", "tests.test_ejecucion"]),
    ("stops: el stop fuera de límites se acepta", "riesgo.py",
     'if not (r["sl_min_pct"] <= sl_pct <= r["sl_max_pct"]):', 'if False:', ["tests.test_riesgo"]),
    ("conciliación: lo hipotético suma al principal", "ledger.py",
     'return ev_u_op.get("cuenta") == "principal" and ev_u_op.get("naturaleza") == "FILL_REALISTA"', 'return True',
     ["tests.test_ledger_cuentas"]),
    ("riesgo: sin máximo de posiciones", "riesgo.py",
     'if len(abiertas) >= r["max_posiciones_abiertas"]:', 'if False:', ["tests.test_riesgo_conjunto"]),
    ("parada: nunca está activa", "parada_experimental.py",
     'return {"activa": True, "desde": ultimo.get("ts")', 'return {"activa": False, "desde": ultimo.get("ts")',
     ["tests.test_parada_experimental"]),
    ("cerrojo de archivadas: se reactivan por config", "estados_estrategia.py",
     'if clave in ARCHIVADAS:\n        return RECHAZADO', 'if False:\n        return RECHAZADO', ["tests.test_estados_estrategia"]),
    # ---- P13: liga de sombras
    ("liga: la barrera de testnet/real desaparece", "estados_estrategia.py",
     'if destino in PROHIBIDOS_AUTOMATICOS or "real" in OPERA_EN.get(destino, ()):', 'if False:',
     ["tests.test_estados_estrategia"]),
    ("liga: el nivel de la liga se aplica también en real", "estados_estrategia.py",
     '        return PILOTO_REAL if autorizada_real is True else SOMBRA',
     '        return (liga or {}).get(clave) or (PILOTO_REAL if autorizada_real is True else SOMBRA)',
     ["tests.test_estados_estrategia", "tests.test_liga"]),
    ("liga: la puerta promociona sin cumplir las obligatorias", "liga_metricas.py",
     'return all(c["cumple"] for c in conds if c["obligatoria"])', 'return True', ["tests.test_liga"]),
    ("liga: la concentración de las 5 mejores no cuenta", "liga_metricas.py",
     't is not None and t <= p["top5_max_frac"]', 'True', ["tests.test_liga"]),
    ("liga: costes incompletos cuentan como completos", "liga_metricas.py",
     'completos = r_base is not None and None not in (com, des, fun)', 'completos = r_base is not None',
     ["tests.test_liga"]),
    ("liga: datos obsoletos cuentan como buenos", "liga_metricas.py",
     'fresca = edad is not None and edad <= max_edad_s', 'fresca = True', ["tests.test_liga"]),
    ("liga: una sombra con fills no se detecta (separación del ledger)", "liga.py",
     'if o and (o.get("fills_entrada") or o.get("estado") in ("abierta", "cerrada")):', 'if False:',
     ["tests.test_liga"]),
    ("liga: cambiar la huella no crea versión nueva", "liga.py",
     'if act and act.get("huella") == huella:', 'if act:', ["tests.test_liga"]),
    ("liga: la agresiva entra en la cuenta principal", "liga.py",
     '            if reg.get("familia") != "direccional":\n                continue',
     '            if reg.get("familia") not in ("direccional", "agresiva"):\n                continue',
     ["tests.test_liga"]),
    # ---- correcciones H1–H4 de la autorrevisión de P13
    ("liga: las incidencias antiguas cuentan (sin ventana)", "liga.py",
     'if x.get("ts") is None or desde is None or x["ts"] >= desde:', 'if True:', ["tests.test_liga_correcciones"]),
    ("liga: los rechazos de orden no cuentan", "liga.py",
     'elif ev.get("tipo") in ("orden_estado", "orden") and ev.get("estado") in ESTADOS_FALLO_ORDEN:', 'elif False:',
     ["tests.test_liga_correcciones"]),
    ("liga: el nivel no limita el riesgo en el bot", "bot.py",
     'lim_op = dict(lim, riesgo_por_operacion_pct=min(', 'lim_op = dict(lim, riesgo_por_operacion_pct=max(',
     ["tests.test_liga_correcciones"]),
    ("carry: la sincronía de los libros no se comprueba", "carry/politica.py",
     'desfase is not None and desfase <= pol["max_desfase_s"]', 'True', ["tests.test_liga_correcciones"]),
    # ---- P13-F (02/12/2026)
    ("simulado: opera fuera de los mercados del piloto", "bot.py",
     'elif not fallos and (self.c.get("simulado") or {}).get("solo_mercados_piloto") and \\',
     'elif False and (self.c.get("simulado") or {}).get("solo_mercados_piloto") and \\',
     ["tests.test_decisiones_20261202"]),
    ("liga: la referencia de mercado se ignora", "liga.py",
     'return lambda p: p.get("_ref_mercado")', 'return None', ["tests.test_revision_p13"]),
    ("sombra: la memoria abre posiciones en papel", "aprendizaje.py",
     'r["sim"] = sim.a_dict()\n        r["muestreo"], r["ohlc_hasta"] = "ohlc_1h", ts',
     'r["sim"] = sim.a_dict()\n        r["tipo"] = "real"\n        r["muestreo"], r["ohlc_hasta"] = "ohlc_1h", ts',
     ["tests.test_liga"]),
    # ---- F4-03 (A2-S-024): el filtro de chat es el único control de acceso a /pausa, /cerrartodo y /cerrarbot
    ("telegram: comandos de cualquier chat", "notificaciones.py",
     'if str(msg.get("chat", {}).get("id")) != self.chat_id:', 'if False:', ["tests.test_camino_real_f403"]),
    ("real: el cliente firmante sin timeout", "bot.py",
     'return clase(agente, url, vault_address=cuenta, timeout=TIMEOUT_API_SEG)',
     'return clase(agente, url, vault_address=cuenta)', ["tests.test_camino_real_f403"]),
]


def ejecutar(python=None):
    python = python or sys.executable
    filas = []
    for nombre, archivo, buscar, poner, pruebas, *otro in MUTACIONES:
        archivo = otro[0] if otro else archivo           # 6.º campo opcional: el archivo real donde mutar
        ruta = os.path.join(RAIZ, archivo)
        with open(ruta, encoding="utf-8") as fh:
            original = fh.read()
        if buscar not in original:
            filas.append((nombre, "NO APLICABLE (el código cambió: actualiza la mutación)"))
            continue
        try:
            with open(ruta, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(original.replace(buscar, poner, 1))
            # A-10 (revisión de P13): sin caché de bytecode (-B). Si el subproceso guardaba el .pyc del código MUTADO y la
            # restauración caía en el mismo segundo con el mismo tamaño, Python seguía cargando la mutación después.
            entorno = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
            r = subprocess.run([python, "-B", "-m", "unittest", *pruebas], cwd=RAIZ, capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=600, env=entorno)
            filas.append((nombre, "detectada" if r.returncode != 0 else "SOBREVIVE"))
        finally:
            with open(ruta, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(original)
            _borrar_cache(ruta)
    return filas


def _borrar_cache(ruta):
    """Borra el .pyc del archivo (por si una ejecución anterior, sin -B, dejó el de una mutación)."""
    import importlib.util
    try:
        os.remove(importlib.util.cache_from_source(ruta))
    except OSError:
        pass


if __name__ == "__main__":
    filas = ejecutar()
    for nombre, res in filas:
        print(f"{res:>10} · {nombre}")
    print(f"\n{sum(1 for _, r in filas if r == 'detectada')} de {len(filas)} detectadas")
