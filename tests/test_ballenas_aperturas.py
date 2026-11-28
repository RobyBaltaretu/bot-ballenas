"""CP-A15 (auditoría 26/11/2026): el flujo de ballenas se infería por diferencia de fotos y una cobertura de un corto
contaba como compra (flujo largo). Hecha sin reducir la operativa: la señal que se opera sigue igual y una señal
paralela con solo las APERTURAS («ballenas_aperturas_1h») va en sombra; cada señal guarda cuánto de su flujo abre."""
import unittest

from ballenas import FlujoBallenas, parte_apertura

CFG = {"ventana_min": 60, "aumento_min_usd": 50_000, "flujo_min_usd": 100_000, "contra_max_fraccion": 0.5}


class Aperturas(unittest.TestCase):
    def test_parte_que_abre(self):
        self.assertEqual(parte_apertura(-10, -6), 0.0)      # cubrir un corto: compra, pero no abre nada
        self.assertEqual(parte_apertura(0, 5), 5)
        self.assertEqual(parte_apertura(5, 8), 3)
        self.assertEqual(parte_apertura(8, 5), 0.0)
        self.assertEqual(parte_apertura(-2, 3), 3)          # se da la vuelta: abre +3
        self.assertEqual(parte_apertura(4, 0), 0)

    def test_cubrir_un_corto_no_genera_senal_larga(self):
        f = FlujoBallenas()
        precios = {"ETH": 4000.0}
        for b in ("b1", "b2"):
            f.foto(1000, b, {"ETH": -100.0}, precios)                 # dos ballenas cortas de 400k
            f.foto(1600, b, {"ETH": -40.0}, precios)                  # cubren 240k cada una
        self.assertIsNotNone(f.senal("ETH", 1700, CFG))             # el flujo bruto (el que se opera) lo ve largo
        self.assertEqual(f.senal("ETH", 1700, CFG)["lado"], "L")
        self.assertIsNone(f.senal("ETH", 1700, CFG, aperturas=True))  # con aperturas no hay señal
        self.assertEqual(f.flujo("ETH", "L", 1700, 3600, aperturas=True), 0.0)

    def test_abrir_de_verdad_si_cuenta(self):
        f = FlujoBallenas()
        precios = {"ETH": 4000.0}
        for b in ("b1", "b2"):
            f.foto(1000, b, {"ETH": 0.0001}, precios)
            f.foto(1600, b, {"ETH": 60.0}, precios)                   # abren 240k largos cada una
        s = f.senal("ETH", 1700, CFG, aperturas=True)
        self.assertEqual(s["lado"], "L")

    def test_laboratorio_con_start_position_y_dir(self):
        f = FlujoBallenas()
        f.desde_fills("b1", [{"coin": "ETH", "sz": "10", "side": "B", "px": "4000", "time": 1_000_000, "startPosition": "-10"},
                             {"coin": "ETH", "sz": "5", "side": "B", "px": "4000", "time": 1_001_000, "dir": "Open Long"},
                             {"coin": "ETH", "sz": "5", "side": "A", "px": "4000", "time": 1_002_000, "dir": "Close Long"}])
        f.preparar_indice()
        self.assertEqual(f.flujo("ETH", "L", 1_003, 3600), 40_000.0)                  # bruto: +40k +20k −20k
        self.assertEqual(f.flujo("ETH", "L", 1_003, 3600, aperturas=True), 20_000.0)  # solo el «Open Long»


class EnElMotor(unittest.TestCase):
    def test_la_senal_operada_no_cambia_y_la_de_aperturas_va_en_sombra(self):
        import os
        import tempfile
        from motor import Motor
        from tests.comunes import LOG, config

        class Ctx:
            atr, c = [10.0] * 200, [4000.0] * 200

            def __len__(self):
                return 200

        with tempfile.TemporaryDirectory() as d:
            c = config()
            c["ballenas"].update(CFG)
            m = Motor(c, LOG, os.path.join(d, "estrategia_elegida.json"))
            m.monedas = ["ETH"]
            m.info_lab["ballenas_predictivas"] = []                              # todas cuentan
            m.contexto = lambda info, mon, iv: Ctx()
            m.rasgos = lambda *a, **k: {"fuerza": 1.0}
            f = FlujoBallenas()
            import time
            t = time.time()
            for b in ("b1", "b2"):
                f.foto(t - 600, b, {"ETH": -100.0}, {"ETH": 4000.0})
                f.foto(t - 60, b, {"ETH": -40.0}, {"ETH": 4000.0})
            cands = m.senales_ballenas(None, f)
        self.assertEqual([x["estrategia"] for x in cands], ["ballenas_1h"])          # la de siempre, igual
        self.assertEqual(cands[0]["evidencia_ballenas"]["aperturas_usd"], 0)          # y se ve que no abría nada
        self.assertEqual(cands[0]["rasgos"]["flujo_aperturas"], 0.0)


if __name__ == "__main__":
    unittest.main()
