"""P03-T02: foto pública del libro junto a la decisión y error del fill simulado frente a ella (offline)."""
import os
import unittest
from datetime import datetime, timezone

import ejecucion_publica as ep


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def dec(tid, lado, bid, ask, ts_local):
    return {"tipo": "decision", "trade_id": tid, "lado": lado, "aprobada": True,
            "plan": {"libro_publico": {"bid": bid, "ask": ask, "ts_local": ts_local, "ts_libro_ms": None}}}


def fill(tid, px, t):
    return {"tipo": "fill", "trade_id": tid, "rol": "entrada", "px": px, "ts": iso(t), "naturaleza": "FILL_REALISTA"}


class EjecucionPublica(unittest.TestCase):
    def test_error_signo_y_percentiles(self):
        t = 1_795_000_000
        evs = [dec("a", "L", 99.9, 100.0, t), fill("a", 100.05, t + 2),         # largo: 0,05 % peor que el ask
               dec("b", "S", 50.0, 50.1, t), fill("b", 50.0, t + 1),            # corto al bid exacto: 0
               dec("c", "L", 9.99, 10.0, t), fill("c", 9.99, t + 1)]            # largo MEJOR que el ask: optimista
        r = ep.resumen(evs)
        self.assertEqual(r["n"], 3)
        pares = {p["trade_id"]: p for p in ep.emparejar(evs)[0]}
        self.assertAlmostEqual(pares["a"]["error_pct"], 0.05)
        self.assertAlmostEqual(pares["b"]["error_pct"], 0.0)
        self.assertAlmostEqual(pares["c"]["error_pct"], -0.1)
        self.assertEqual(r["mejor_que_el_libro"], 1)
        self.assertEqual(r["error_pct"]["p50"], 0.0)

    def test_foto_caducada_o_sin_fill_se_descarta(self):
        t = 1_795_000_000
        evs = [dec("a", "L", 99.9, 100.0, t), fill("a", 100.0, t + 600),         # 10 min después: caducada
               dec("b", "L", 99.9, 100.0, t),                                     # nunca se llenó
               {"tipo": "decision", "trade_id": "c", "lado": "L", "aprobada": True, "plan": {}}]   # sin foto
        r = ep.resumen(evs)
        self.assertEqual(r["n"], 0)
        self.assertEqual(r["descartes"], {"foto_caducada": 1, "sin_fill": 1})
        self.assertIsNone(r["error_pct"]["p50"])

    def test_solo_lectura_sin_red_ni_exchange(self):
        raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(raiz, "ejecucion_publica.py"), encoding="utf-8") as fh:
            texto = fh.read()
        for prohibido in ("requests", "urllib", "/exchange", "Exchange(", "eth_account", "socket"):
            self.assertNotIn(prohibido, texto.split('"""', 2)[2])


if __name__ == "__main__":
    unittest.main()
