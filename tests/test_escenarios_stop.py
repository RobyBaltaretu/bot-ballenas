"""P03-T04: escenarios deterministas de gaps, marca, mechas y stops, con política conservadora y sin información
posterior. Muchos ya tenían prueba propia: este archivo los registra (si una se borra o renombra, falla) y añade los
que faltaban: causalidad (cambiar el futuro no cambia el pasado) y falta de precio."""
import copy
import importlib
import unittest

from aprendizaje import Memoria, avanzar_ohlc
from estrategia import SimSalida
from tests.comunes import config

# Política conservadora documentada -> prueba que la demuestra.
COBERTURA = {
    "stop y objetivo en la misma vela: cuenta el stop": "tests.test_simsalida_intrabar.Intrabar.test_stop_inicial_y_objetivo_en_la_misma_vela_cuenta_el_stop",
    "hueco de apertura más allá del stop: se ejecuta a la apertura (peor)": "tests.test_simsalida_intrabar.Intrabar.test_hueco_de_apertura_ejecuta_peor_que_el_stop",
    "mecha de 1 min que cruza el stop y vuelve: cierra": "tests.test_stop_mecha.StopPorMecha.test_mecha_que_cruza_el_stop_y_vuelve_cierra",
    "hueco en la cuenta simulada: se llena a la apertura": "tests.test_stop_mecha.StopPorMecha.test_hueco_se_llena_a_la_apertura",
    "stop activado por la marca, no por el mid": "tests.test_simulacion_riesgo.Papel.test_stop_se_activa_con_la_marca_no_con_el_mid",
    "stop ejecutado contra el libro, peor que el trigger": "tests.test_simulacion_riesgo.Papel.test_stop_se_ejecuta_peor_que_el_trigger_contra_el_libro",
    "liquidación estimada antes que el stop": "tests.test_simulacion_riesgo.Papel.test_liquidacion_estimada",
    "sin historia no se inventa": "tests.test_simulacion_riesgo.FundingHorasPerdidas.test_sin_historia_no_se_inventa",
}

SALIDA = {"tp1_r": 1.0, "tp_final_r": 2.5, "trailing_r": 1.0, "parcial_activo": True, "parcial_pct": 50,
          "breakeven_tras_r": 1.0, "precio_trailing": "cierre"}
VELAS = [(100.5, 99.5, 100.2), (101.5, 99.8, 101.0), (102.2, 100.8, 101.9), (103.0, 101.5, 102.5),
         (104.0, 102.0, 103.5), (106.0, 103.0, 105.5)]


def sim():
    return SimSalida("L", 100.0, 2.0, SALIDA, 10**12, 0.00015, 0.00045, 0.00015, desl_mercado=0.0005)


class Cobertura(unittest.TestCase):
    def test_cada_regla_tiene_su_prueba(self):
        faltan = []
        for regla, ruta in COBERTURA.items():
            mod, cls, metodo = ruta.rsplit(".", 2)
            try:
                clase = getattr(importlib.import_module(mod), cls)
                if not hasattr(clase, metodo):
                    faltan.append(regla)
            except (ImportError, AttributeError):
                faltan.append(regla)
        self.assertEqual(faltan, [])


class Causalidad(unittest.TestCase):
    def test_cambiar_velas_futuras_no_cambia_el_estado_pasado(self):
        for k in range(1, len(VELAS)):
            a, b = sim(), sim()
            for i, (h, l, c) in enumerate(VELAS[:k]):
                a.paso(h, l, c, 1000 + i)
            futuro = copy.deepcopy(VELAS)
            for i in range(k, len(futuro)):
                futuro[i] = (1.0, 0.5, 0.7)                           # un futuro desastroso
            for i, (h, l, c) in enumerate(futuro[:k]):
                b.paso(h, l, c, 1000 + i)
            self.assertEqual(a.a_dict(), b.a_dict(), k)

    def test_la_vela_abierta_no_se_usa(self):
        s = sim()
        velas = [(0, 100.0, 100.5, 99.5, 100.2), (3600, 100.2, 100.4, 50.0, 60.0)]   # la 2.ª aún no ha cerrado
        cerrada, _, ultima = avanzar_ohlc(s, velas, desde=-1, ahora=3600 + 1800)
        self.assertFalse(cerrada)
        self.assertEqual(ultima, 0)


class FaltaDePrecio(unittest.TestCase):
    def test_sombra_sin_mid_ni_velas_no_cambia(self):
        c = config()
        m = Memoria(None, c["aprendizaje"], c["salida"], (0, 0, 0))
        plan = {"precio": 100.0, "sl_pct": 2.0, "salida": SALIDA, "duracion_min": 600, "estrategia": "x"}
        r = m.abrir_sombra("ETH", "L", {}, [], plan, [], ts=1000)
        antes = copy.deepcopy(r)
        self.assertEqual(m.actualizar_sombras({}, ahora=5000, velas=lambda moneda: []), [])
        self.assertEqual(m.actualizar_sombras({"BTC": "1"}, ahora=6000), [])
        self.assertEqual(r, antes)                                    # ni avanza ni se inventa un cierre


if __name__ == "__main__":
    unittest.main()
