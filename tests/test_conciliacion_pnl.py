"""CP-A14 (auditoría 26/11/2026): conciliación del PnL atribuido frente al valor de la cuenta en 24 h. Solo avisa."""
import unittest

import conciliacion_pnl as cp
from ledger import iso_ms

H = 3600
T0 = 1_795_000_000


def fill(t, pnl, com):
    return {"tipo": "fill", "ts": iso_ms(t * 1000), "ts_exchange": int(t * 1000), "pnl_cerrado": pnl, "comision": com}


def funding(t_pago, usd):
    return {"tipo": "funding", "ts": iso_ms((t_pago + 10 * H) * 1000), "ts_pago": iso_ms(t_pago * 1000), "usd": usd}


class Conciliacion(unittest.TestCase):
    F0 = {"ts": T0, "valor": 250.0, "upnl": 2.0}

    def eventos(self):
        return [fill(T0 + H, 3.0, 0.1), fill(T0 + 2 * H, 0.0, 0.05), funding(T0 + 3 * H, -0.02),
                fill(T0 - H, 50.0, 0.0)]                                     # anterior a la ventana: no cuenta

    def test_cuadra(self):
        # +3 − 0,1 − 0,05 − 0,02 = +2,83 realizado; no realizado de 2 a 1 (−1): la cuenta debe subir +1,83.
        f1 = {"ts": T0 + 24 * H, "valor": 251.83, "upnl": 1.0}
        r = cp.comprobar(self.F0, f1, self.eventos())
        self.assertEqual(r["estado"], "ok")
        self.assertAlmostEqual(r["atribuido"], 1.83)
        self.assertAlmostEqual(r["diferencia"], 0.0)

    def test_diferencia_sintetica_es_incidente(self):
        f1 = {"ts": T0 + 24 * H, "valor": 246.83, "upnl": 1.0}             # 5 $ que nadie explica
        r = cp.comprobar(self.F0, f1, self.eventos())
        self.assertEqual(r["estado"], "diferencia")
        self.assertAlmostEqual(r["diferencia"], -5.0)

    def test_un_ajuste_de_capital_no_se_juzga(self):
        f1 = {"ts": T0 + 24 * H, "valor": 232.0, "upnl": 0.0}
        self.assertEqual(cp.comprobar(self.F0, f1, self.eventos(), ajustes_ts=[T0 + 5 * H])["estado"], "sin_juicio")

    def test_elegir_la_foto_de_hace_24_horas(self):
        fotos = [{"ts": T0 + k * H, "valor": 1, "upnl": 0} for k in range(30)]
        self.assertEqual(cp.elegir_foto(fotos, T0 + 30 * H)["ts"], T0 + 6 * H)
        self.assertIsNone(cp.elegir_foto(fotos[:2], T0 + 40 * H))           # ninguna entre 24 y 26 h


class EnElBot(unittest.TestCase):
    def test_el_bot_avisa_sin_bloquear(self):
        import time
        from tests.test_bot import BotShadowYSimulado
        caso = BotShadowYSimulado("test_curva_de_valor_diaria")
        caso.setUp()
        self.addCleanup(caso.tearDown)
        b, _ = caso.nuevo("simulado")
        b.leer_precios()
        b.conciliacion_ok = b.conciliacion_inicial()
        ahora = time.time()
        valor = b.gestor.ultima_cuenta["equity"]
        b.estado["pnl_fotos"] = [{"ts": ahora - 24 * H - 60, "valor": valor + 20.0, "upnl": 0.0}]   # faltan 20 $
        antes = b.bloqueos_entrada(valor)
        b._conciliar_pnl(ahora=ahora)
        self.assertEqual(b.conciliacion_pnl["estado"], "diferencia")
        self.assertTrue(any(i["clave"] == "pnl_24h" and i["estado"] == "activo" for i in b.sistema.incidentes))
        self.assertTrue(any("Conciliación de 24 h" in a[2] for a in b.alertas))
        self.assertEqual(b.bloqueos_entrada(valor), antes)


if __name__ == "__main__":
    unittest.main()
