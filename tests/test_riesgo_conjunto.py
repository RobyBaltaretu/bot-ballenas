"""P08-T02: riesgo conjunto con varias posiciones. Un escenario por barrera agregada en el que SOLO esa barrera
bloquea: si alguien elimina una barrera, su escenario deja pasar la entrada y la prueba falla (prueba de mutación)."""
import copy
import unittest

import riesgo
from tests.comunes import config

EQ = 1000.0


def lim(**cambios):
    r = dict(config()["riesgo"], max_posiciones_abiertas=50, max_mismo_lado=50, riesgo_abierto_max_pct=100,
             exposicion_max_mercado_pct=10_000, exposicion_bruta_max_pct=10_000, exposicion_neta_max_pct=10_000,
             exposicion_beta_btc_max_pct=10_000)
    r.update(cambios)
    return r


def pos(moneda, lado="L", notional=100.0, riesgo_usd=5.0):
    return {"moneda": moneda, "lado": lado, "notional": notional, "riesgo_usd": riesgo_usd}


NUEVA = pos("SOL", "L", 100.0, 5.0)
ESCENARIOS = {
    "máximo de posiciones": (lim(max_posiciones_abiertas=3), [pos("BTC"), pos("ETH", "S"), pos("XRP", "S")], [], None),
    "misma dirección": (lim(max_mismo_lado=2), [pos("BTC"), pos("ETH")], [], None),
    "riesgo desconocido": (lim(), [pos("BTC", riesgo_usd=None)], [], None),
    "riesgo abierto total": (lim(riesgo_abierto_max_pct=3), [pos("BTC", riesgo_usd=20), pos("ETH", "S", riesgo_usd=10)], [], None),
    "exposición en SOL": (lim(exposicion_max_mercado_pct=15), [], [pos("SOL", "L", 80.0)], None),
    "exposición bruta": (lim(exposicion_bruta_max_pct=35), [pos("BTC", "L", 100), pos("ETH", "S", 100)],
                         [pos("XRP", "S", 100)], None),
    "exposición neta": (lim(exposicion_neta_max_pct=25), [pos("BTC", "L", 100), pos("ETH", "L", 100)], [], None),
    "exposición a BTC": (lim(exposicion_beta_btc_max_pct=20), [pos("BTC", "L", 100), pos("ETH", "S", 50)], [],
                          {"BTC": 1.0, "ETH": 1.2, "SOL": 1.8}),
}


class RiesgoConjunto(unittest.TestCase):
    def test_cada_barrera_bloquea_su_escenario_y_solo_ella(self):
        c = config()
        for nombre, (r, abiertas, externas, betas) in ESCENARIOS.items():
            with self.subTest(barrera=nombre):
                motivos = riesgo.comprobar_agregados(NUEVA, abiertas, externas, EQ, c, r, betas)
                self.assertEqual(len(motivos), 1, motivos)
                self.assertIn(nombre.split()[0].lower(), motivos[0].lower())

    def test_sin_ninguna_barrera_tocada_se_puede(self):
        self.assertEqual(riesgo.comprobar_agregados(NUEVA, [pos("BTC")], [], EQ, config(), lim(), {"BTC": 1, "SOL": 1}), [])

    def test_cuenta_desconocida_falla_cerrado(self):
        for eq in (0, None, -5):
            self.assertIn("valor de la cuenta desconocido", riesgo.comprobar_agregados(NUEVA, [], [], eq, config(), lim()))

    def test_salto_conjunto_se_conserva(self):
        import tests.test_riesgo_desconocido as trd
        self.assertTrue(any(n.startswith("test") and "salto" in n.lower() for c in vars(trd).values()
                            if isinstance(c, type) for n in vars(c)))


if __name__ == "__main__":
    unittest.main()
