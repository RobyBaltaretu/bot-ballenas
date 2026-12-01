"""P10-T01: mutaciones selectivas de las barreras de seguridad (no es una prueba: se lanza a mano).

Cada mutación rompe UNA barrera crítica en su archivo, ejecuta solo las pruebas que deberían detectarlo y restaura el
archivo pase lo que pase. «detectada» = alguna prueba falla (bien); «sobrevive» = nada falla (hay que añadir prueba).

Uso (desde la raíz del repositorio):  ..\\bot-ballenas\\.venv\\Scripts\\python tests\\mutaciones.py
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
]


def ejecutar(python=None):
    python = python or sys.executable
    filas = []
    for nombre, archivo, buscar, poner, pruebas in MUTACIONES:
        ruta = os.path.join(RAIZ, archivo)
        with open(ruta, encoding="utf-8") as fh:
            original = fh.read()
        if buscar not in original:
            filas.append((nombre, "NO APLICABLE (el código cambió: actualiza la mutación)"))
            continue
        try:
            with open(ruta, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(original.replace(buscar, poner, 1))
            r = subprocess.run([python, "-m", "unittest", *pruebas], cwd=RAIZ, capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=600)
            filas.append((nombre, "detectada" if r.returncode != 0 else "SOBREVIVE"))
        finally:
            with open(ruta, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(original)
    return filas


if __name__ == "__main__":
    filas = ejecutar()
    for nombre, res in filas:
        print(f"{res:>10} · {nombre}")
    print(f"\n{sum(1 for _, r in filas if r == 'detectada')} de {len(filas)} detectadas")
