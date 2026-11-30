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


if __name__ == "__main__":
    unittest.main()
