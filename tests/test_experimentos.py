"""P11-T01: ficha obligatoria por experimento; lo desconocido no se inventa y una ficha incompleta no se agenda."""
import unittest

import experimentos as ex


class Fichas(unittest.TestCase):
    def test_laboratorio_completo_e_investigacion_congelada(self):
        self.assertEqual(ex.faltan("laboratorio_semanal"), [])
        self.assertEqual(ex.puede_agendarse("laboratorio_semanal"), (True, "ficha completa"))
        ok, motivo = ex.puede_agendarse("investigacion_nocturna")
        self.assertFalse(ok)
        self.assertIn("ADR-002", motivo)
        self.assertEqual(sorted(ex.faltan("investigacion_nocturna")), ["abandono", "hipotesis_economica"])

    def test_sin_ficha_o_incompleta_no_se_agenda(self):
        self.assertFalse(ex.puede_agendarse("idea_nueva")[0])
        self.assertEqual(ex.faltan("idea_nueva"), list(ex.CAMPOS))
        fichas = {"x": dict(ex.FICHAS["laboratorio_semanal"], abandono=ex.DESCONOCIDO)}
        ok, motivo = ex.puede_agendarse("x", fichas)
        self.assertFalse(ok)
        self.assertIn("abandono", motivo)

    def test_lo_desconocido_se_escribe_como_tal(self):
        for clave, f in ex.FICHAS.items():
            for campo in ex.CAMPOS:
                self.assertIn(campo, f, f"{clave}.{campo}: si no se sabe, se escribe DESCONOCIDO")



class Presupuesto(unittest.TestCase):
    """P11-T03: presupuesto medido; lo no medido se dice; exceder pide decisión (no para nada solo)."""

    def test_mide_y_marca_lo_no_medido(self):
        import json
        import os
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "registro"))
            with open(os.path.join(d, "registro", "laboratorio_semanal.jsonl"), "w", encoding="utf-8") as fh:
                fh.write(json.dumps({"duracion_min": 300.0}) + "\n")
            with open(os.path.join(d, "config.json"), "w", encoding="utf-8") as fh:
                json.dump({"carry": {"activa": False}}, fh)
            filas = {f["recurso"]: f for f in ex.medir_presupuesto(d)}
        self.assertEqual(filas["laboratorio_min_semana"]["consumo"], 300.0)
        self.assertIn("EXCEDIDO", filas["laboratorio_min_semana"]["estado"])
        self.assertEqual(filas["horas_roberto_mes"]["estado"], "no medido")
        self.assertEqual(filas["experimentos_activos"]["consumo"], 1)                 # solo el laboratorio
        self.assertEqual(filas["capital_real_usd"]["estado"], "dentro")

    def test_sin_registros_no_se_inventa(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            filas = {f["recurso"]: f for f in ex.medir_presupuesto(d)}
        self.assertIsNone(filas["laboratorio_min_semana"]["consumo"])
        self.assertEqual(filas["laboratorio_min_semana"]["estado"], "no medido")


if __name__ == "__main__":
    unittest.main()
