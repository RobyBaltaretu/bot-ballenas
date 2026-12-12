"""
Campaña en la TESTNET de Hyperliquid (CP-A10, auditoría 26/11/2026). Prueba el código de órdenes del bot (Ejecutor y
Gestor, los mismos que usaría en real) contra la API de verdad, pero en la red de pruebas, donde el dinero es ficticio.
Diez escenarios: entrada límite (ALO) con reserva IOC, stop verificado, objetivos, sustitución del stop, cancelación
ambigua, conciliación, reinicio con posición abierta, cierre, cierre de emergencia y orden por debajo del mínimo.

  python despliegue/campana_testnet.py --simulado    -> los mismos escenarios en la cuenta simulada (precios reales de
                                                        solo lectura, ninguna orden sale del equipo)
  python despliegue/campana_testnet.py --testnet     -> en la testnet. Lo lanza Roberto, con en .env:
        HL_TESTNET_DIRECCION=0x...        (la cuenta de la testnet)
        HL_TESTNET_API_WALLET_KEY=0x...   (la clave de la API wallet creada EN LA TESTNET)
     Nunca usa HL_API_WALLET_KEY ni HL_DIRECCION_CUENTA (las de la red principal) y se niega a conectar a otra URL que
     no sea la de la testnet. La guía paso a paso está en ACCIONES_ROBERTO.md.
Resultado en registro/campana_testnet_<red>_<fecha>.json. No toca el bot en marcha ni sus archivos de estado.
"""

import argparse
import json
import logging
import os
import sys
import tempfile
import time
from datetime import datetime, timezone

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, AQUI)

LOG = logging.getLogger("campana_testnet")


def _plan(moneda, px, lado="L", sl_pct=2.0, tam_usd=15.0, salida=None):
    from ledger import nuevo_trade_id
    return {"trade_id": nuevo_trade_id(), "moneda": moneda, "lado": lado, "tam": round(tam_usd / px, 4),
            "apalancamiento": 2, "sl_pct": sl_pct, "salida": salida, "duracion_min": 600,
            "estrategia": "campana_testnet_1h", "version": "1", "precio_ref": px, "riesgo_usd": tam_usd * sl_pct / 100,
            "motivo": "campaña de pruebas (CP-A10)"}


def _ordenes(gestor, moneda):
    cta = gestor.leer() or {}
    return [o for o in cta.get("ordenes", []) if o["moneda"] == moneda]


def escenarios(gestor_nuevo, precio, moneda, c):
    """Ejecuta los 10 escenarios. gestor_nuevo(estado) crea un Gestor con ese estado (sirve para simular el reinicio);
    precio() da el precio actual. Devuelve [{"escenario", "ok", "detalle"}]. Cada uno sigue aunque falle el anterior."""
    estado = {"posiciones": {}}
    g = gestor_nuevo(estado)
    salida = dict(c["salida"], parcial_activo=True, tp1_r=1.0, tp_final_r=2.0)
    out, op = [], None

    def paso(nombre, fn):
        try:
            ok, detalle = fn()
        except Exception as e:  # noqa: BLE001
            ok, detalle = False, f"{type(e).__name__}: {e}"
        out.append({"escenario": nombre, "ok": bool(ok), "detalle": detalle})
        LOG.info("%s %s · %s", "OK " if ok else "MAL", nombre, detalle)

    def resolver(o):
        """F4-02: la entrada límite puede quedar esperando en el libro; el bot la resuelve en ciclos siguientes. Aquí
        se concilia cada 2 s hasta que se resuelva (y, si el reloj no avanza, como en la cuenta simulada, se vence la
        espera al final)."""
        for i in range(16):
            if not o or o.get("estado") != "entrada_pendiente":
                return o
            if i == 15:
                o["entrada_pendiente"]["hasta"] = 0
            else:
                g.esperar(2)
            g.conciliar({moneda: precio()})
            o = estado["posiciones"].get(moneda)
        return o

    def entrada():
        nonlocal op
        op = resolver(g.abrir(_plan(moneda, precio(), salida=salida)))
        return op is not None and op.get("entrada") is not None, (
            f"entrada a {op.get('entrada')} ({'límite' if (op or {}).get('entrada_maker') else 'IOC de reserva o límite'})"
            if op else "no abrió")

    def stop():
        sts = [o for o in _ordenes(g, moneda) if o["trigger"]]
        return len(sts) == 1 and abs(sts[0]["sz"] - op["tam"]) < 1e-9, f"{len(sts)} stop(s) en la cuenta"

    def objetivos():
        tps = [o for o in _ordenes(g, moneda) if not o["trigger"] and o["reduce_only"]]
        return len(tps) >= 1, f"{len(tps)} objetivo(s) en la cuenta"

    def sustituir():
        s = 1 if op["lado"] == "L" else -1
        nuevo = op["sl"] + s * op["r_dist"] * 0.25
        ok = g.reemplazar_stop(op, nuevo, op["tam"], "campaña: mover el stop")
        sts = [o for o in _ordenes(g, moneda) if o["trigger"]]
        return ok and len(sts) == 1 and abs(sts[0]["trigger_px"] - op["sl"]) / op["sl"] < 1e-3, \
            f"stop en {[x['trigger_px'] for x in sts]} (esperado {op['sl']})"

    def cancelacion_ambigua():
        antes = len(_ordenes(g, moneda))
        r = g.ej.ex.cancel_by_cloid(moneda, "0x" + "0" * 31 + "1")            # una orden que no existe
        return len(_ordenes(g, moneda)) == antes, f"respuesta del exchange: {str(r)[:120]}; órdenes intactas"

    def conciliacion():
        res = g.conciliar({moneda: precio()})
        return res is not None and moneda not in g.ej.congelados, f"congelados: {list(g.ej.congelados)}"

    def reinicio():
        nonlocal g
        g = gestor_nuevo(estado)                                              # mismo estado, objetos nuevos
        res = g.conciliar({moneda: precio()})
        return res is not None and moneda in estado["posiciones"] and moneda not in g.ej.congelados, \
            "tras «reiniciar», la posición sigue siendo del bot y cuadra"

    def cierre():
        ok = g.cerrar(op, "campaña: cierre normal")
        return ok and not _ordenes(g, moneda) and moneda not in ((g.leer() or {}).get("posiciones") or {}), \
            "cerrada, sin órdenes sueltas"

    def emergencia():
        o2 = resolver(g.abrir(_plan(moneda, precio(), salida=salida)))
        if not o2:
            return False, "no abrió la segunda"
        ok = all(g.cerrar(x, "campaña: cierre de emergencia") for x in list(estado["posiciones"].values()))
        return ok and not _ordenes(g, moneda), "todas cerradas y sin órdenes"

    def minimo():
        r = g.ej.ex.order(moneda, True, round(5.0 / precio(), 4), precio(), {"limit": {"tif": "Ioc"}})
        texto = json.dumps(r)
        return "minimum" in texto.lower() or "error" in texto.lower(), texto[:120]

    for nombre, fn in (("1 entrada límite con reserva IOC", entrada), ("2 stop puesto y verificado", stop),
                       ("3 objetivos puestos", objetivos), ("4 sustitución del stop", sustituir),
                       ("5 cancelación ambigua", cancelacion_ambigua), ("6 conciliación", conciliacion),
                       ("7 reinicio con la posición abierta", reinicio), ("8 cierre normal", cierre),
                       ("9 cierre de emergencia", emergencia), ("10 orden por debajo del mínimo", minimo)):
        paso(nombre, fn)
    return out


def _gestores(c, ex, info, cuenta, origen, carpeta, meta, esperar=None):
    from ejecucion import Ejecutor
    from gestor import Gestor
    from ledger import Ledger
    ledger = Ledger(os.path.join(carpeta, "registro"))

    def nuevo(estado):
        extra = {"esperar": esperar} if esperar else {}
        ej = Ejecutor(ex, info, cuenta, ledger, origen, LOG, c["ordenes"], **extra)
        return Gestor(c, ej, info, cuenta, ledger, estado, meta, LOG, origen,
                      lambda t, s="info", tid=None: LOG.info("aviso: %s", t), lambda: None, None, **extra)
    return nuevo


def main(argv=None):
    import configuracion as conf
    from hyperliquid.info import Info
    from hyperliquid.utils import constants
    p = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    red = p.add_mutually_exclusive_group(required=True)
    red.add_argument("--simulado", action="store_true")
    red.add_argument("--testnet", action="store_true")
    p.add_argument("--moneda", default="ETH")
    a = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    c = json.loads(json.dumps(conf.DEFECTOS))
    c.update(modo="simulado", red="testnet" if a.testnet else "mainnet")
    c["ordenes"] = dict(c["ordenes"], entrada_limite=True)
    carpeta = tempfile.mkdtemp(prefix="campana_testnet_")            # nada de esto toca los archivos del bot
    if a.testnet:
        try:
            from dotenv import load_dotenv
            load_dotenv(os.path.join(AQUI, ".env"))
        except ImportError:
            pass
        direccion = os.getenv("HL_TESTNET_DIRECCION", "").strip().lower()
        clave = os.getenv("HL_TESTNET_API_WALLET_KEY", "").strip()
        if not direccion or not clave:
            raise SystemExit("Faltan HL_TESTNET_DIRECCION y HL_TESTNET_API_WALLET_KEY en .env (ver ACCIONES_ROBERTO.md).")
        url = constants.TESTNET_API_URL
        if url != "https://api.hyperliquid-testnet.xyz":
            raise SystemExit("La URL de la testnet no es la esperada: no se conecta a nada.")
        import eth_account
        from hyperliquid.exchange import Exchange
        info = Info(url, skip_ws=True, timeout=20)
        ex = Exchange(eth_account.Account.from_key(clave), url, account_address=direccion)
        cuenta, origen = direccion, "testnet"
    else:
        from papel import CuentaPapel, InfoConPapel
        info_real = Info(constants.MAINNET_API_URL, skip_ws=True, timeout=20)      # solo lectura de precios
        ex = CuentaPapel(info_real, os.path.join(carpeta, "papel.json"), 1000.0, 0.00015, 0.00045, LOG)
        info, cuenta, origen = InfoConPapel(info_real, ex, "simulado"), "simulado", "simulado"
    meta = {x["name"]: x for x in info.meta()["universe"]}

    def precio():
        return float(info.all_mids()[a.moneda])
    res = escenarios(_gestores(c, ex, info, cuenta, origen, carpeta, meta), precio, a.moneda, c)
    ok = sum(r["ok"] for r in res)
    salida = os.path.join(AQUI, "registro", f"campana_testnet_{origen}_{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}.json")
    os.makedirs(os.path.dirname(salida), exist_ok=True)
    with open(salida, "w", encoding="utf-8") as fh:
        json.dump({"red": origen, "moneda": a.moneda, "ts": time.time(), "superados": ok, "total": len(res),
                   "escenarios": res}, fh, ensure_ascii=False, indent=1)
    print(f"\n{ok} de {len(res)} escenarios superados. Detalle: {salida}")
    return 0 if ok == len(res) else 1


if __name__ == "__main__":
    sys.exit(main())
