"""2A (auditor 2): una operación que falla al cerrarse queda en «cerrando» y nadie reintenta el cierre.

Uso (SIEMPRE sobre una COPIA privada del repositorio; escribe solo en una carpeta temporal):
    python 2A_cerrando_sin_reintento.py <ruta_copia_repo>

Monta Gestor + Ejecutor + CuentaPapel con el MercadoFalso de las pruebas (sin red: importar el paquete tests corta la
red). Escenario A: tiempo máximo cumplido y UNA lectura de la cuenta fallida (502) justo al cerrar. Escenario B: la IOC
de cierre la rechaza el exchange una vez («could not immediately match»). Después, 10 ciclos normales de
conciliar + gestionar con todo funcionando: ¿se vuelve a intentar el cierre? ¿se mueve el stop dinámico?
"""
import json
import os
import shutil
import sys
import tempfile
import time

REPO = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
sys.path.insert(0, REPO)
os.chdir(REPO)

import tests  # noqa: E402,F401  (corta la red)
from ejecucion import Ejecutor  # noqa: E402
from gestor import Gestor  # noqa: E402
from ledger import Ledger, nuevo_trade_id  # noqa: E402
from tests.comunes import LOG, MercadoFalso, config, mover, nuevo_papel  # noqa: E402


class InfoQueFalla:
    """Envuelve el Info de la cuenta simulada: falla user_state las veces que se le diga (502)."""

    def __init__(self, info):
        self._info = info
        self.fallos = 0

    def user_state(self, *a, **k):
        if self.fallos > 0:
            self.fallos -= 1
            raise ConnectionError("502 Bad Gateway (simulado por el auditor)")
        return self._info.user_state(*a, **k)

    def __getattr__(self, n):
        return getattr(self._info, n)


def montar(carpeta):
    c = config(ordenes__entrada_limite=False)
    m = MercadoFalso()
    papel, info = nuevo_papel(carpeta, m)
    ledger = Ledger(os.path.join(carpeta, "registro"))
    estado = {"posiciones": {}}
    alertas = []
    ej = Ejecutor(papel, info, "simulado", ledger, "simulado", LOG, c["ordenes"], esperar=lambda s: None)
    meta = {a["name"]: a for a in m.meta()["universe"]}
    envuelto = InfoQueFalla(info)
    g = Gestor(c, ej, envuelto, "simulado", ledger, estado, meta, LOG, "simulado",
               lambda t, s="info", tid=None: alertas.append((s, t)), lambda: None, None, esperar=lambda s: None)
    return c, m, papel, envuelto, ledger, estado, alertas, g


def plan(c, m, moneda="ETH"):
    sal = dict(c["salida"], trailing_sin_parcial=True, breakeven_tras_r=1.0, trailing_r=1.0)
    return {"trade_id": nuevo_trade_id(), "moneda": moneda, "lado": "L", "tam": 0.05, "apalancamiento": 2,
            "sl_pct": 2.0, "salida": sal, "duracion_min": 60, "estrategia": "prueba_1h", "version": "1",
            "precio_ref": m.precios[moneda], "riesgo_usd": 4.0, "motivo": "auditoria"}


def contar(ledger, tid, tipo, rol=None):
    evs, _ = ledger.leer()
    return sum(1 for e in evs if e.get("trade_id") == tid and e.get("tipo") == tipo and (rol is None or e.get("rol") == rol))


def escenario(nombre, provocar):
    carpeta = tempfile.mkdtemp(prefix="aud2a-cerrando-")
    try:
        c, m, papel, info, ledger, estado, alertas, g = montar(carpeta)
        op = g.abrir(plan(c, m))
        tid = op["trade_id"]
        out = {"escenario": nombre, "abierta": op["estado"], "stop_inicial": op.get("sl"),
               "tps_abiertos_antes": sum(1 for o in op["ordenes"].values() if o["rol"] in ("tp1", "tpf") and o["estado"] == "abierta")}
        provocar(papel, info)
        t_venc = op["abierta_ts"] + 2 * 3600                  # tiempo máximo (60 min) cumplido
        g.gestionar(op, m.precios["ETH"], ahora=t_venc)
        out["tras_fallo"] = {"estado_op": op["estado"], "causa_pendiente": op.get("causa_pendiente"),
                             "posicion_en_cuenta": "ETH" in papel.d["posiciones"],
                             "tps_abiertos": sum(1 for o in op["ordenes"].values() if o["rol"] in ("tp1", "tpf") and o["estado"] == "abierta"),
                             "salida_solicitada": contar(ledger, tid, "salida_solicitada"),
                             "ordenes_cierre": contar(ledger, tid, "orden_enviada", "cierre"),
                             "alertas": [t for _, t in alertas][-2:]}
        # 10 ciclos con todo funcionando; el precio sube +3 R (debería mover el stop a sin pérdidas / trailing)
        px0 = m.precios["ETH"]
        for i in range(10):
            mover(papel, m, "ETH", px0 * (1 + 0.006 * (i + 1)))
            papel.procesar()
            g.conciliar(m.precios)
            g.gestionar(op, m.precios["ETH"], ahora=t_venc + 900 * (i + 1))
        out["tras_10_ciclos"] = {"estado_op": op["estado"], "posicion_en_cuenta": "ETH" in papel.d["posiciones"],
                                 "op_en_estado": tid in {o["trade_id"] for o in estado["posiciones"].values()},
                                 "salida_solicitada": contar(ledger, tid, "salida_solicitada"),
                                 "ordenes_cierre": contar(ledger, tid, "orden_enviada", "cierre"),
                                 "stop_actual": op.get("sl"), "en_breakeven": op.get("en_breakeven"),
                                 "precio_final": m.precios["ETH"],
                                 "avance_r": round((m.precios["ETH"] - op["entrada"]) / op["r_dist"], 2) if op.get("r_dist") else None,
                                 "horas_desde_vencimiento": 10 * 900 / 3600}
        return out
    finally:
        shutil.rmtree(carpeta, ignore_errors=True)


def a_lectura(papel, info):
    info.fallos = 1                                          # solo la primera lectura dentro de cerrar()


def b_ioc_rechazada(papel, info):
    original = papel.order
    estado = {"n": 1}

    def orden(name, is_buy, sz, px, tipo, reduce_only=False, cloid=None, builder=None):
        if estado["n"] > 0 and reduce_only and (tipo.get("limit") or {}).get("tif") == "Ioc":
            estado["n"] -= 1
            return {"status": "ok", "response": {"type": "order", "data": {"statuses": [
                {"error": "Order could not immediately match against any resting orders. asset=1"}]}}}
        return original(name, is_buy, sz, px, tipo, reduce_only, cloid)
    # tres IOC (los tres deslizamientos) rechazadas en el mismo cerrar()
    estado["n"] = 3
    papel.order = orden


if __name__ == "__main__":
    t0 = time.time()
    res = [escenario("A_lectura_fallida_una_vez", a_lectura), escenario("B_ioc_rechazada_en_el_cierre", b_ioc_rechazada)]
    print(json.dumps({"repo": REPO, "segundos": round(time.time() - t0, 1), "resultados": res}, ensure_ascii=False, indent=2))
