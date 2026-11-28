"""Fase 5 de la auditoría (26/11/2026), estudios dentro del laboratorio: CP-V04 (salidas con las mismas entradas),
CP-A06 (carry con funding de Hyperliquid, con IC) y CP-V03 (cerebro por régimen). Solo informan."""
import random
import unittest

import laboratorio as lab
from senales import MODULOS
from tests.comunes import config

H = 3600


def velas(n, semilla):
    rng, out, px = random.Random(semilla), [], 100.0
    for k in range(n):
        o = px
        px = px * (1 + rng.gauss(0.0002, 0.012))
        out.append({"t": k * 4 * H * 1000, "T": (k + 1) * 4 * H * 1000 - 1, "o": str(o),
                    "h": str(max(o, px) * (1 + abs(rng.gauss(0, 0.004)))),
                    "l": str(min(o, px) * (1 - abs(rng.gauss(0, 0.004)))), "c": str(px), "v": "1000", "n": 10})
    return out


class EstudioSalidas(unittest.TestCase):
    def test_mismas_entradas_dos_salidas(self):
        c = config()
        lab.configurar_globales(c)
        fees = (c["comisiones"]["taker_pct"] / 100, c["comisiones"]["maker_pct"] / 100)
        ms = [lab.Mercado(f"M{k}", "4h", velas(1500, k + 1), None) for k in range(3)]
        params = dict(MODULOS["ruptura"]["defecto"])
        salida = dict(c["salida"], **MODULOS["ruptura"]["salida"])
        r = lab.estudio_salidas("ruptura", params, salida, 30, ms, fees, None, lambda p: {}, 0, 1e12, 0,
                                c["laboratorio"])
        self.assertGreater(r["n"], 20)
        self.assertAlmostEqual(r["diferencia_media"], r["r_actual"] - r["r_solo_tiempo"], places=3)
        self.assertIsNotNone(r["ic_diferencia"])
        # «Solo tiempo + stop» de verdad: ni objetivos ni stop movido.
        self.assertEqual(lab.SALIDA_SOLO_TIEMPO["parcial_activo"], False)
        self.assertGreaterEqual(lab.SALIDA_SOLO_TIEMPO["tp_final_r"], 100)


if __name__ == "__main__":
    unittest.main()
