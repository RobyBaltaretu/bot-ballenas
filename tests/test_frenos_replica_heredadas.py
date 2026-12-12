"""F2-07 (auditoría integral de diciembre): la réplica del piloto aplica los frenos del real (pérdida diaria 3 % y tope
de pérdida) y MIDE un salto fijo del 20 % (A1-Q-009); los descartes por hueco ocupado por posiciones heredadas de vías
o estrategias archivadas se distinguen en el ledger y en el panel (A1-Q-008). Nada de esto cambia qué se abre en la
cuenta simulada. Sin red."""

import unittest
from unittest import mock

import panel
import replica_piloto as rp
from riesgo import TECHOS_REAL
from tests import test_replica_piloto as trp
from tests.comunes import config


class FrenosEnLaReplica(unittest.TestCase):
    def test_nivel_2_aplica_perdida_diaria_y_tope(self):
        lim = rp.limites(trp.PILOTO, TECHOS_REAL)
        self.assertEqual(lim["perdida_diaria_pct"], min(TECHOS_REAL["perdida_diaria_max_pct"],
                                                         trp.PILOTO.get("perdida_diaria_max_pct", 99)))
        self.assertEqual(lim["perdida_max_usd"], trp.PILOTO["perdida_max_usd"])
        self.assertIn("perdida_diaria", rp.DESCARTES)
        self.assertIn("piloto_parado", rp.DESCARTES)

    def test_salto_fijo_del_20_se_mide(self):
        # Tres largos abiertos a la vez con stops cortos: el salto del 20 % pasa del límite de desplome (20 %).
        ops = [trp.op(i, moneda=m, abre=i, cierra=50 + i, stop_pct=0.6) for i, m in enumerate(("BTC", "ETH", "SOL"))]
        d = rp.calcular({o["trade_id"]: o for o in ops}.values(), trp.PILOTO, TECHOS_REAL, cfg=config())
        s = d["con_limites"]["salto_fijo"]
        self.assertEqual(s["salto_pct"], 20.0)
        self.assertEqual(s["limite_pct"], 20)
        self.assertGreater(s["peor_perdida_pct"], 20)
        self.assertGreaterEqual(s["aperturas_por_encima"], 1)
        # Solo mide: no hay ningún descarte por este escenario (los que haya son de los límites del real de siempre).
        self.assertGreaterEqual(d["con_limites"]["cerradas"], 2)
        self.assertFalse(any("salto" in k for k in d["con_limites"]["descartadas"]))
        self.assertIn("salto_fijo", d["reglas_real"])

    def test_sin_posiciones_el_salto_es_cero(self):
        d = rp.calcular([], trp.PILOTO, TECHOS_REAL, cfg=config())
        self.assertEqual(d["con_limites"]["salto_fijo"]["peor_perdida_pct"], 0.0)


class HuecosHeredados(unittest.TestCase):
    def bot(self, posiciones, modo="simulado"):
        import bot as B
        b = B.Bot.__new__(B.Bot)
        b.c = config()
        b.modo = modo
        b.liga_niveles = {}
        b.estado = {"posiciones": posiciones}
        return b

    def test_identifica_las_heredadas(self):
        pos = {"a": {"moneda": "TRUMP", "estrategia": "cartera_funding", "cartera_funding": True},
               "b": {"moneda": "PONS", "estrategia": "retroceso_4h"},
               "c": {"moneda": "HYPE", "estrategia": "ruptura_4h"},
               "d": {"moneda": "ZEC", "estrategia": "x_4h", "exploracion_amplia": True}}
        b = self.bot(pos)
        with mock.patch("estados_estrategia.estado_efectivo", side_effect=lambda c, k, m, **kw:
                        "SIMULADO_VALIDACION" if k == "ruptura_4h" else "SOMBRA"):
            h = {x["moneda"]: x["motivo"] for x in b._heredadas()}
        self.assertEqual(set(h), {"TRUMP", "PONS", "ZEC"})
        self.assertIn("cartera de funding", h["TRUMP"])
        self.assertIn("archivada", h["PONS"])

    def test_en_real_no_se_marcan_las_promovidas(self):
        b = self.bot({"c": {"moneda": "BTC", "estrategia": "ruptura_4h"}}, modo="real")
        self.assertEqual(b._heredadas(), [])

    def test_el_panel_lo_agrupa_aparte(self):
        txt = "máximo de posiciones abiertas (3) · hueco ocupado por posiciones heredadas: TRUMP (cartera de funding archivada)"
        self.assertEqual(panel.motivo_corto(txt), ("operable", "sin hueco: ocupado por posiciones heredadas"))
        self.assertEqual(panel.motivo_corto("máximo de posiciones abiertas (3)")[1], "sin hueco: posiciones o riesgo al máximo")


if __name__ == "__main__":
    unittest.main()
