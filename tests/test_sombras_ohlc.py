"""CP-M02 (auditoría 26/11/2026): las sombras se simulan con velas de 1 h (alto/bajo/cierre, política «peor»), entrada
al mid empeorado media horquilla con comisión tomadora y deslizamiento en las salidas a mercado. Antes: un precio suelto
cada ~15 s, entrada al mid con comisión creadora y stop lleno exacto (la auditoría midió +0,12 R de sesgo)."""
import unittest

from aprendizaje import MEDIA_HORQUILLA, Memoria, avanzar_ohlc, sim_sombra
from tests.comunes import config

T0 = 1_795_000_000 - 1_795_000_000 % 3600          # inicio de una hora
SALIDA = {"parcial_activo": False, "tp1_r": 1.0, "parcial_pct": 50, "tp_final_r": 2.0, "trailing_r": 1.0,
          "breakeven_tras_r": 9.0, "mover_stop_min_r": 0.25}
COSTES = (0.00015, 0.00045, 0.00015)               # (entrada, tomadora, creadora)


def plan(precio=100.0):
    return {"precio": precio, "sl_pct": 2.0, "salida": SALIDA, "duracion_min": 24 * 60, "estrategia": "x_4h"}


class SombrasOHLC(unittest.TestCase):
    def setUp(self):
        c = config()
        self.m = Memoria(None, c["aprendizaje"], c["salida"], COSTES, desl_mercado=0.0005)

    def abrir(self):
        return self.m.abrir_sombra("ETH", "L", {}, [], plan(), ["descartada"], ts=T0 + 30)

    def test_entrada_y_costes_como_una_ioc(self):
        r = self.abrir()
        self.assertAlmostEqual(r["entrada"], 100.0)                   # el registro guarda el precio de la señal
        self.assertAlmostEqual(r["sim"]["entrada"], 100.0 * (1 + MEDIA_HORQUILLA))
        self.assertEqual(r["sim"]["fee_entrada"], COSTES[1])         # tomadora, no creadora
        self.assertEqual(r["sim"]["desl_mercado"], 0.0005)
        self.assertEqual(r["muestreo"], "ohlc_1h")

    def test_una_mecha_que_toca_el_stop_entre_dos_muestras_cierra(self):
        r = self.abrir()
        # El precio de cada pasada nunca baja de 99, pero la vela de las 1 h mete una mecha a 97 (stop ≈ 98,05).
        velas = [(T0 + 3600, 100.0, 100.5, 97.0, 99.5)]
        self.assertEqual(self.m.actualizar_sombras({"ETH": 99.5}, ahora=T0 + 2 * 3600 + 5, velas=lambda _: velas), [r])
        self.assertEqual(r["cierre"], "stop-loss")
        self.assertLess(r["resultado_r"], -1.0)                       # stop con deslizamiento y comisiones
        self.assertEqual(r["cierre_ts"], T0 + 2 * 3600)
        # Con el método antiguo (solo el precio), la misma sombra seguiría abierta.
        vieja = sim_sombra("L", 100.0, 2.0, SALIDA, T0 + 86400, COSTES)
        self.assertFalse(vieja.paso(99.5, 99.5, 99.5, T0 + 2 * 3600))

    def test_la_vela_de_la_senal_y_la_abierta_no_se_usan(self):
        r = self.abrir()
        velas = [(T0, 100.0, 100.0, 90.0, 100.0),                 # empezó antes de la señal: no cuenta
                 (T0 + 3600, 100.0, 100.4, 99.6, 100.1),
                 (T0 + 7200, 100.0, 100.0, 90.0, 95.0)]           # aún abierta a esta hora
        self.assertEqual(self.m.actualizar_sombras({}, ahora=T0 + 7200 + 600, velas=lambda _: velas), [])
        self.assertEqual(r["ohlc_hasta"], T0 + 3600)
        self.assertIsNone(r["resultado_r"])

    def test_objetivo_tocado_por_mecha_y_tiempo_maximo(self):
        r = self.abrir()
        velas = [(T0 + 3600, 100.0, 104.5, 99.5, 101.0)]           # objetivo a 2 R ≈ 104,0
        self.m.actualizar_sombras({}, ahora=T0 + 3 * 3600, velas=lambda _: velas)
        self.assertEqual(r["cierre"], "objetivo final")
        cerrada, _, _ = avanzar_ohlc(sim_sombra("L", 100.0, 2.0, SALIDA, T0 + 3600, COSTES),
                                     [(T0 + 3600, 100.0, 100.2, 99.9, 100.1)], T0, T0 + 9999)
        self.assertTrue(cerrada)                                     # tiempo máximo con la vela que lo cruza

    def test_sin_velas_sigue_con_el_precio_y_lo_dice(self):
        r = self.abrir()
        self.m.actualizar_sombras({"ETH": 100.2}, ahora=T0 + 600, velas=lambda _: None)
        self.assertEqual(r["muestreo"], "mixto")
        self.m.actualizar_sombras({"ETH": 90.0}, ahora=T0 + 900)
        self.assertEqual(r["cierre"], "stop-loss")

    def test_una_sombra_antigua_sigue_con_ohlc_desde_la_ultima_vela(self):
        r = self.abrir()
        del r["ohlc_hasta"]
        r["muestreo"] = "puntual"
        ahora = T0 + 10 * 3600 + 60
        velas = [(T0 + h * 3600, 100.0, 100.3, 99.7, 100.0) for h in range(1, 10)]
        self.m.actualizar_sombras({}, ahora=ahora, velas=lambda _: velas)
        self.assertEqual(r["muestreo"], "mixto")
        self.assertEqual(r["ohlc_hasta"], T0 + 9 * 3600)              # solo repasa la última vela cerrada


if __name__ == "__main__":
    unittest.main()
