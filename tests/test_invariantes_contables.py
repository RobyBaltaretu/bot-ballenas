"""P02-T06: invariantes contables de la cuenta simulada, con pruebas de propiedades (secuencias aleatorias con semilla
fija: reproducibles) y el cierre incompleto, que queda desconocido sin inventar un valor."""
import os
import random

from ledger import Ledger
from tests.comunes import ConCarpeta, MercadoFalso, mover, nuevo_papel

TOL = 1e-6
MONEDAS = ("BTC", "ETH", "SOL")


def comprobar(prueba, papel, mercado, contexto):
    d = papel.d
    est = papel.user_state()
    mids = {m: mercado.precios[m] for m in MONEDAS}
    # 1) patrimonio = efectivo + resultado no realizado de las posiciones (el margen no es un coste)
    no_real = sum(p["szi"] * (mids[m] - p["entrada"]) for m, p in d["posiciones"].items())
    prueba.assertAlmostEqual(float(est["marginSummary"]["accountValue"]), d["efectivo"] + no_real, delta=TOL, msg=contexto)
    # 2) sin doble conteo: lo que ha cambiado el efectivo es exactamente PnL cerrado − comisiones + funding
    cerrado = sum(float(f["closedPnl"]) for f in d["fills"])
    comisiones = sum(float(f["fee"]) for f in d["fills"])
    funding = sum(float(f.get("usdc", f.get("delta", {}).get("usdc", 0)) or 0) for f in d["funding"])
    prueba.assertAlmostEqual(d["efectivo"] - d["saldo_inicial"], cerrado - comisiones + funding, delta=1e-4, msg=contexto)
    # 3) toda posición se deriva de fills
    for m in MONEDAS:
        neto = sum(float(f["sz"]) * (1 if f["side"] == "B" else -1) for f in d["fills"] if f["coin"] == m)
        prueba.assertAlmostEqual(d["posiciones"].get(m, {"szi": 0.0})["szi"], neto, delta=1e-9, msg=f"{contexto} {m}")


class InvariantesPapel(ConCarpeta):
    def test_propiedades_en_secuencias_aleatorias(self):
        for semilla in range(6):
            carpeta = os.path.join(self.dir, f"s{semilla}")
            os.makedirs(carpeta)
            mercado = MercadoFalso()
            papel, _ = nuevo_papel(carpeta, mercado, saldo=100_000.0)
            for m in MONEDAS:
                papel.update_leverage(3, m)
            rng = random.Random(semilla)
            for paso in range(40):
                m = rng.choice(MONEDAS)
                if rng.random() < 0.6:
                    px = mercado.precios[m]
                    compra = rng.random() < 0.5
                    sz = round(rng.uniform(0.01, 0.5) * (1 if m != "BTC" else 0.02), 4)
                    papel.order(m, compra, sz, px * (1.02 if compra else 0.98), {"limit": {"tif": "Ioc"}})
                else:
                    mover(papel, mercado, m, mercado.precios[m] * rng.uniform(0.97, 1.03))
                comprobar(self, papel, mercado, f"semilla {semilla}, paso {paso}")
            self.assertGreater(len(papel.d["fills"]), 10, semilla)          # la secuencia de verdad opera
            self.assertTrue(any(float(f["closedPnl"]) != 0 for f in papel.d["fills"]), semilla)
            # 4) reiniciar no cambia nada: se relee del disco
            otra, _ = nuevo_papel(carpeta, mercado, saldo=100_000.0)
            self.assertAlmostEqual(otra.d["efectivo"], papel.d["efectivo"], delta=TOL)
            self.assertEqual(otra.d["posiciones"], papel.d["posiciones"])
            comprobar(self, otra, mercado, f"semilla {semilla}, tras reiniciar")

    def test_el_invariante_detecta_un_doble_conteo(self):
        mercado = MercadoFalso()
        papel, _ = nuevo_papel(self.dir, mercado)
        papel.order("ETH", True, 0.1, 4100.0, {"limit": {"tif": "Ioc"}})
        papel.order("ETH", False, 0.1, 3900.0, {"limit": {"tif": "Ioc"}})
        papel.d["efectivo"] += float(papel.d["fills"][-1]["closedPnl"]) + 1.0    # alguien suma el PnL dos veces
        with self.assertRaises(AssertionError):
            comprobar(self, papel, mercado, "doble conteo")


class CierreIncompleto(ConCarpeta):
    def test_cierre_sin_fills_atribuibles_queda_desconocido(self):
        L = Ledger(os.path.join(self.dir, "r"))
        L.registrar("senal", "t", "simulado", moneda="ETH", lado="L", estrategia="x", precio=100.0)
        L.registrar("fill", "t", "simulado", rol="entrada", px=100.0, sz=1.0, comision=0.05, fill_id="e")
        L.registrar("proteccion", "t", "simulado", clase="stop", accion="colocado", trigger=98.0)
        L.registrar("fill", "t", "simulado", rol="salida", px=110.0, sz=1.0, comision=0.05, pnl_cerrado=10.0, fill_id="s")
        L.registrar("cierre", "t", "simulado", causa="huerfana", contabilidad="incompleta", cierre_id="c")
        op = L.operaciones()[0]["t"]
        self.assertEqual(op["estado"], "cerrada")
        self.assertIsNone(op["pnl_neto"])          # no se inventa con los fills que hay
        self.assertIsNone(op["r_neto"])
        self.assertIsNone(op["r_bruto"])
