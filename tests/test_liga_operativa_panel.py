"""03/12/2026 (Roberto): la liga enseñaba «Sombra» a ruptura y fuerza aunque operan en simulado por su decisión. El panel
anota en cada fila de la liga si la estrategia abre posiciones hoy (panel.anotar_operativa), sin tocar la liga."""
import unittest

import panel


def fila_liga(pid, familia="direccional", estado="SOMBRA"):
    return {"id": pid, "familia": familia, "estado": estado, "cuenta": "ninguna (sombra)"}


class AnotarOperativa(unittest.TestCase):
    def setUp(self):
        self.ops = {"filas": [
            {"clave": "ruptura_4h", "estado": "SIMULADO_VALIDACION", "opera": True, "activa": True,
             "motivo": "SIMULADO_VALIDACION: opera en simulado con el riesgo normal"},
            {"clave": "retroceso_4h", "estado": "SOMBRA", "opera": False, "activa": False,
             "motivo": "apagada en la configuración (sigue midiéndose en sombra)"},
            {"clave": "momentum_4h", "estado": "RECHAZADO", "opera": False, "activa": True,
             "motivo": "archivada: no superó el laboratorio (sigue midiéndose en sombra)"},
            {"clave": "liquidaciones_1h", "estado": "SOMBRA", "opera": False, "activa": True,
             "motivo": "solo observación hasta que una prueba demuestre que aporta"},
            {"clave": "ballenas_1h", "estado": "SIMULADO_PROBATORIO", "opera": True, "activa": True,
             "motivo": "nivel SIMULADO_PROBATORIO de la liga: 0.25 % por operación"},
            {"clave": "funding_1h", "estado": "SOMBRA", "opera": False, "activa": True,
             "motivo": "SOMBRA: solo sombra (no opera ni consume capital)"},
        ]}
        self.tabla = {"filas": [fila_liga(k) for k in ("ruptura_4h", "retroceso_4h", "momentum_4h", "liquidaciones_1h",
                                                         "ballenas_1h", "funding_1h", "ruptura_4h_regimen")]
                      + [fila_liga("agresiva", "agresiva", "SIMULADO_EXPERIMENTAL"), fila_liga("cerebro_4h", "selector")]}
        panel.anotar_operativa(self.tabla, self.ops)
        self.f = {f["id"]: f for f in self.tabla["filas"]}

    def test_opera_por_decision_aunque_el_peldano_sea_sombra(self):
        f = self.f["ruptura_4h"]
        self.assertEqual(f["estado"], "SOMBRA")                    # la liga no se toca
        self.assertTrue(f["operativa"]["opera"])
        self.assertEqual(f["operativa"]["situacion"], "opera_decision")
        self.assertEqual(f["cuenta"], "principal (simulada)")

    def test_situaciones(self):
        sit = {k: self.f[k]["operativa"]["situacion"] for k in
               ("retroceso_4h", "momentum_4h", "liquidaciones_1h", "ballenas_1h", "funding_1h")}
        self.assertEqual(sit, {"retroceso_4h": "apagada", "momentum_4h": "archivada", "liquidaciones_1h": "observacion",
                               "ballenas_1h": "opera_liga", "funding_1h": "sombra"})
        self.assertEqual(self.f["funding_1h"]["cuenta"], "ninguna (sombra)")

    def test_sin_estrategia_operativa_no_se_anota(self):
        for k in ("ruptura_4h_regimen", "agresiva", "cerebro_4h"):
            self.assertNotIn("operativa", self.f[k])

    def test_datos_liga_no_falla_sin_archivos(self):
        d = panel.datos_liga()
        self.assertIn("filas", d)


if __name__ == "__main__":
    unittest.main()
