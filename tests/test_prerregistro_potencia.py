"""P04-T04: prerregistro con esquema obligatorio y potencia calculada con supuestos visibles."""
import unittest

import preregistro as pr

BASE = {"hipotesis": "la ruptura a favor del régimen de BTC captura tendencia", "metrica_principal": "r_neto_medio",
        "ventaja_minima_r": 0.10, "desviacion_r": 1.336, "alfa": 0.05, "potencia": 0.8, "duracion_min_dias": 20,
        "costes": "central", "stop": "2,5 ATR", "criterio_exito": "t por días ≥ umbral y media > 0 con costes x2",
        "criterio_abandono": "media ≤ 0 al llegar a n, o 3 meses sin n", "supuestos": "σ de la auditoría (32 cierres)"}


class Potencia(unittest.TestCase):
    def test_reproduce_las_cifras_de_la_auditoria(self):
        # Con σ ≈ 1,336 R: detectar +0,10 R exige ~1.103 operaciones y con 32 el efecto detectable es ~0,587 R.
        self.assertAlmostEqual(pr.n_para_potencia(0.10, 1.336), 1103, delta=3)
        self.assertAlmostEqual(pr.ventaja_minima_detectable(32, 1.336), 0.587, places=2)

    def test_mas_ventaja_menos_muestra(self):
        self.assertLess(pr.n_para_potencia(0.3, 1.336), pr.n_para_potencia(0.1, 1.336))
        self.assertGreater(pr.n_para_potencia(0.1, 1.336, alfa=0.01), pr.n_para_potencia(0.1, 1.336, alfa=0.05))
        with self.assertRaises(ValueError):
            pr.n_para_potencia(0.0, 1.0)


class Esquema(unittest.TestCase):
    def test_completo_se_admite_y_publica_su_potencia(self):
        self.assertEqual(pr.validar_prerregistro(BASE), [])
        f = pr.ficha_potencia(BASE)
        self.assertTrue(f["id"].startswith("pre-"))
        self.assertGreater(f["n_requerido"], 1000)

    def test_sin_criterio_de_abandono_se_rechaza(self):
        for vacio in (None, "", "   "):
            d = dict(BASE, criterio_abandono=vacio)
            self.assertIn("falta criterio_abandono", pr.validar_prerregistro(d))

    def test_cambiar_cualquier_cosa_es_otro_experimento(self):
        base = pr.id_prerregistro(BASE)
        for campo, valor in (("ventaja_minima_r", 0.11), ("stop", "3 ATR"), ("costes", "adverso"), ("alfa", 0.04)):
            self.assertNotEqual(pr.id_prerregistro(dict(BASE, **{campo: valor})), base, campo)

    def test_muestra_insuficiente_y_costes_desconocidos(self):
        self.assertTrue(any("n_requerido" in p for p in pr.validar_prerregistro(dict(BASE, n_requerido=30))))
        self.assertTrue(any("escenario" in p for p in pr.validar_prerregistro(dict(BASE, costes="gratis"))))
        self.assertTrue(any("tipo" in p for p in pr.validar_prerregistro(dict(BASE, duracion_min_dias="20"))))


if __name__ == "__main__":
    unittest.main()
