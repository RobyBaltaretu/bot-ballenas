"""CP-M14 (auditoría 26/11/2026): «funding_contra» tenía dos definiciones con el mismo nombre (laboratorio: media de
8 h; vivo: la tasa de ese instante). Ahora las dos usan senales.funding_contra."""
import inspect
import os
import unittest

import laboratorio
from motor import Motor
from senales import SerieFunding, funding_contra
from tests.comunes import LOG, ConCarpeta, config

H = 3600
T0 = 1_800_000_000 // H * H


def serie(tasas):
    """Funding por hora (fracción) terminando en T0."""
    n = len(tasas)
    return [{"time": (T0 - (n - 1 - k) * H) * 1000, "fundingRate": str(x)} for k, x in enumerate(tasas)]


class FundingContra(ConCarpeta):
    def test_definicion_unica_igual_en_laboratorio_y_en_vivo(self):
        regs = serie([0.0001] * 8 + [0.0002] * 4 + [0.0009])            # la última hora se dispara
        sf = SerieFunding(regs)
        m = Motor(config(), LOG, os.path.join(self.dir, "estrategia_elegida.json"))
        m.funding_hist["ETH"] = (T0, sf, regs)
        m.funding_actual["ETH"] = 0.09                                    # la tasa de ahora (% por hora)
        lab = funding_contra(1, sf, T0)
        esperado = sum(float(r["fundingRate"]) * 100 for r in regs if T0 - 8 * H < r["time"] / 1000 <= T0) / 8
        self.assertAlmostEqual(lab, esperado, places=12)
        self.assertAlmostEqual(m.funding_contra_vivo("ETH", "L", T0), lab, places=12)
        self.assertAlmostEqual(m.funding_contra_vivo("ETH", "S", T0), -lab, places=12)
        self.assertNotAlmostEqual(m.funding_contra_vivo("ETH", "L", T0), 0.09)   # ya no es la tasa de ahora
        # El laboratorio calcula el rasgo con la misma función.
        self.assertIn("funding_contra(sg, mercado.funding", inspect.getsource(laboratorio))

    def test_sin_historia_usa_la_tasa_de_ahora(self):
        m = Motor(config(), LOG, os.path.join(self.dir, "estrategia_elegida.json"))
        m.funding_actual["SOL"] = 0.004
        self.assertAlmostEqual(m.funding_contra_vivo("SOL", "S", T0), -0.004)
        self.assertIsNone(funding_contra(1, None, T0))


if __name__ == "__main__":
    unittest.main()
