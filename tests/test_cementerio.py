"""P11-T02: cementerio de hipótesis importado sin alterar los registros, con búsqueda y aviso de duplicados."""
import copy
import json
import os
import unittest

import experimentos as ex

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INV = {"ideas": {
    "a1": {"def": {"disparador": {"tipo": "compresion", "ratio": 0.6, "n": 10}, "filtros": [{"tipo": "eficiencia_alta"}],
                   "salida": "larga", "intervalo": "4h"},
           "descripcion": "[4h] volatilidad comprimida y rompe 10 velas", "estado": "cementerio", "fecha": "2026-10-23",
           "metricas": {"n": 4, "r_medio": 0.1}, "motivo": "pocas operaciones (4): no evaluable"},
    "a2": {"def": {"disparador": {"tipo": "banda"}}, "estado": "aspirante", "descripcion": "viva"}}}
ELEGIDA = {"run_id": "lab-1", "resultados": {"retroceso_4h": {"version": "2", "veredicto": {
    "estado": "no_supera", "t": -1.2, "t_requerido": 3.5,
    "comprobaciones": [{"regla": "media fuera de muestra > 0", "cumple": False}]}},
    "ruptura_4h": {"veredicto": {"estado": "exploratorio"}}}}


class Cementerio(unittest.TestCase):
    def test_importa_lo_rechazado_sin_tocar_los_registros(self):
        inv, ele = copy.deepcopy(INV), copy.deepcopy(ELEGIDA)
        l = ex.importar_cementerio(inv, ele)
        self.assertEqual(inv, INV)
        self.assertEqual(ele, ELEGIDA)
        self.assertEqual(sorted(x["id"] for x in l), ["inv:a1", "lab:retroceso_4h"])
        lab = next(x for x in l if x["id"] == "lab:retroceso_4h")
        self.assertEqual(lab["motivo"], "media fuera de muestra > 0")
        self.assertIn("MATERIALMENTE nueva", lab["reabrir_si"])

    def test_aviso_si_la_idea_nueva_es_la_misma_familia(self):
        l = ex.importar_cementerio(INV, ELEGIDA)
        otra_umbral = {"def": {"disparador": {"tipo": "compresion", "ratio": 0.5, "n": 12},
                               "filtros": [{"tipo": "eficiencia_alta"}], "salida": "larga", "intervalo": "4h"}}
        self.assertTrue(ex.aviso_duplicado(otra_umbral, l))
        nueva = {"def": {"disparador": {"tipo": "rsi"}, "filtros": [], "salida": "corta", "intervalo": "4h"},
                 "nombre": "rsi extremo con salida corta"}
        self.assertIsNone(ex.aviso_duplicado(nueva, l))
        por_nombre = {"nombre": "volatilidad comprimida que rompe velas", "familia": None}
        self.assertEqual(ex.similares(por_nombre, l)[0]["por"], "nombre parecido")

    def test_con_los_registros_reales_de_git(self):
        with open(os.path.join(RAIZ, "investigacion.json"), encoding="utf-8") as fh:
            inv = json.load(fh)
        with open(os.path.join(RAIZ, "estrategia_elegida.json"), encoding="utf-8") as fh:
            ele = json.load(fh)
        l = ex.importar_cementerio(inv, ele)
        self.assertGreaterEqual(len(l), 840)
        self.assertTrue(all(x["motivo"] for x in l))


if __name__ == "__main__":
    unittest.main()
