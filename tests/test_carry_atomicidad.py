"""P06-T04: máquina de estados de las dos patas del carry (solo papel). Se inyecta un fallo en cada transición y se
comprueba el ESTADO FINAL: legal, nunca una pata sola sin decirlo y exposición desnuda igual a la diferencia real."""
import os
import tempfile
import unittest

from carry import ejecucion as ej
from carry.papel_spot import ErrorSpot, PapelSpot
from tests.test_carry import C, PerpFalso, libro_spot


class Atomicidad(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.spot = PapelSpot(os.path.join(self.tmp.name, "papel_spot.json"), usdc=500.0)
        self.reg = ej.RegistroCarry(os.path.join(self.tmp.name, "registro", "carry.jsonl"))

    def romper_spot(self, lado):
        original = self.spot.ejecutar

        def ejecutar(coin, l, *a, **k):
            if l == lado:
                raise ErrorSpot("fallo inyectado")
            return original(coin, l, *a, **k)
        self.spot.ejecutar = ejecutar

    def comprobar(self, r, perp, origen, px=100.0):
        self.assertIn(r["estado_par"], ej.ESTADOS_PAR)
        self.assertEqual(ej.ESTADO_DE[r["estado"]], r["estado_par"])
        self.assertIn(r["estado_par"], ej.TRANSICIONES_PAR[origen])
        real = ej.exposicion_desnuda_usd(self.spot.cantidad("BTC"), perp.abierto.get("BTC", 0.0), px)
        self.assertAlmostEqual(r["exposicion_desnuda_usd"], real, delta=0.05)
        if r["estado_par"] == "DESEQUILIBRIO":
            self.assertGreater(r["exposicion_desnuda_usd"], 0)
            self.assertTrue(self.reg.leer()[-1].get("grave"))
            self.assertEqual(r["congelar"], "BTC")
        else:
            self.assertAlmostEqual(r["exposicion_desnuda_usd"], 0.0, delta=0.05)

    def abrir(self, perp):
        return ej.abrir_par("BTC", 100.0, perp, self.spot, libro_spot(), 100.0, C, self.reg, sz_decimales=3, ahora=1000.0)

    def test_fallos_al_abrir(self):
        casos = [("contado no compra", PerpFalso(), "compra", "SIN_PATAS"),
                 ("corto falla, se deshace", PerpFalso(fallo="abrir"), None, "SIN_PATAS"),
                 ("corto falla y no se deshace", PerpFalso(fallo="abrir"), "venta", "DESEQUILIBRIO"),
                 ("corto a medias, se iguala", PerpFalso(relleno=0.5), None, "DOS_PATAS"),
                 ("corto a medias y no se iguala", PerpFalso(relleno=0.5), "venta", "DESEQUILIBRIO"),
                 ("todo bien", PerpFalso(), None, "DOS_PATAS")]
        for nombre, perp, roto, esperado in casos:
            with self.subTest(nombre):
                self.setUp()
                if roto:
                    self.romper_spot(roto)
                r = self.abrir(perp)
                self.assertEqual(r["estado_par"], esperado)
                self.comprobar(r, perp, "SIN_PATAS")

    def test_fallos_al_cerrar(self):
        for nombre, fallo_perp, roto, esperado in (("corto no cierra", "cerrar", None, "DOS_PATAS"),
                                                   ("contado no vende", None, "venta", "DESEQUILIBRIO"),
                                                   ("todo bien", None, None, "CERRADO"),
                                                   ("emergencia", None, None, "CERRADO")):
            with self.subTest(nombre):
                self.setUp()
                perp = PerpFalso()
                pos = self.abrir(perp)["posicion"]
                perp.fallo = fallo_perp
                if roto:
                    self.romper_spot(roto)
                r = ej.cerrar_par(pos, perp, self.spot, libro_spot(), C, self.reg, nombre, sz_decimales=3, ahora=2000.0)
                self.assertEqual(r["estado_par"], esperado)
                self.comprobar(r, perp, "DOS_PATAS")

    def test_desequilibrio_no_tiene_salida_automatica(self):
        self.assertEqual(ej.TRANSICIONES_PAR["DESEQUILIBRIO"], ("DESEQUILIBRIO",))
        self.assertEqual(ej.TRANSICIONES_PAR["CERRADO"], ())


if __name__ == "__main__":
    unittest.main()
