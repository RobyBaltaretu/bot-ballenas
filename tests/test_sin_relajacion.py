"""CP-E05 y CP-E12 (auditoría 26/11/2026; aplicados el 29/11/2026 por decisión de Roberto): ni «relajación» tras
muchas horas sin operar ni freno por «objetivo diario conseguido»."""
import unittest

from aprendizaje import Memoria
from estrategia import factor_capital
from tests.comunes import config


class SinRelajacion(unittest.TestCase):
    def test_48_h_sin_operar_y_r_esperado_negativo_se_rechaza(self):
        c = config()
        m = Memoria(None, dict(c["aprendizaje"], min_casos_parecidos=3, distancia_max=99), c["salida"], (0, 0, 0))
        rasgos = {"fuerza": 1.0}
        m.datos["registros"] = [{"tipo": "real", "moneda": "ETH", "modulo": "x_4h", "rasgos": rasgos, "resultado_r": -0.05,
                                 "cierre_ts": 1000 + k} for k in range(10)]
        v = m.valorar("ETH", rasgos, ahora=10_000, modulo="x_4h", relajado=True)
        self.assertFalse(v["abrir"])                                    # «relajado» ya no hace nada
        f, motivos, relajar = factor_capital(100, 100, [], c["gestion_capital"], horas_sin_operar=48)
        self.assertEqual((f, relajar), (1.0, False))
        self.assertNotIn("horas_sin_operar_para_relajar", c["gestion_capital"])

    def test_objetivo_diario_no_reduce(self):
        c = config()
        self.assertEqual(c["gestion_capital"]["objetivo_diario_pct"], 0)
        f, motivos, _ = factor_capital(103.5, 103.5, [], c["gestion_capital"], saldo_inicio_dia=100)   # +3,5 % hoy
        self.assertEqual(f, 1.0, motivos)


if __name__ == "__main__":
    unittest.main()
