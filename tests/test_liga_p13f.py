"""P13-F (02/12/2026): correcciones de la revisión de P13 que no tienen ya prueba en test_revision_p13. Sin red.

- H7: la huella de las direccionales usa solo el código que cambia el resultado de una sombra.
- A-14 / H4: el carry no da por comprable una moneda sin lista de aptas y avisa si no tiene la hora del exchange.
- A-15: la condición «congelada» (siempre cierta) ya no existe.
"""
import os
import shutil
import tempfile
import types
import unittest

import liga
import liga_metricas as lm
from tests.test_liga import T0

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class HuellaPorFragmentos(unittest.TestCase):
    def test_todas_las_piezas_materiales_existen(self):
        for lista in (liga.CODIGO_DIRECCIONAL, liga.CODIGO_SELECTOR, liga.CODIGO_BALLENAS, liga.CODIGO_AGRESIVA):
            self.assertEqual(liga.fragmentos_que_faltan(lista, RAIZ), [], "una pieza se renombró: actualiza la lista")

    def test_bot_riesgo_y_papel_enteros_no_cuentan(self):
        for archivo in ("bot.py", "riesgo.py", "papel.py"):
            self.assertNotIn(archivo, liga.CODIGO_DIRECCIONAL)

    def _copia(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        for nombre in {n.partition(":")[0] for n in liga.CODIGO_DIRECCIONAL}:
            shutil.copy(os.path.join(RAIZ, nombre), os.path.join(d, nombre))
        return d

    def test_un_cambio_fuera_de_lo_material_no_cambia_la_huella(self):
        d = self._copia()
        antes = liga.hash_archivos(liga.CODIGO_DIRECCIONAL, d)
        with open(os.path.join(d, "bot.py"), "a", encoding="utf-8") as fh:
            fh.write("\n\ndef funcion_nueva_que_no_toca_las_sombras():\n    return 1\n")
        self.assertEqual(liga.hash_archivos(liga.CODIGO_DIRECCIONAL, d), antes)

    def test_un_cambio_en_lo_material_si_cambia_la_huella(self):
        d = self._copia()
        antes = liga.hash_archivos(liga.CODIGO_DIRECCIONAL, d)
        ruta = os.path.join(d, "bot.py")
        with open(ruta, encoding="utf-8") as fh:
            src = fh.read()
        marca = "    def _sello_liga(self, clave, cand, ahora=None):\n"
        self.assertIn(marca, src)
        with open(ruta, "w", encoding="utf-8") as fh:
            fh.write(src.replace(marca, marca + "        _ = 1\n"))
        self.assertNotEqual(liga.hash_archivos(liga.CODIGO_DIRECCIONAL, d), antes)

    def test_un_fragmento_que_no_existe_cuenta_como_falta(self):
        self.assertEqual(liga.fragmentos_que_faltan(["bot.py:Bot.no_existe"], RAIZ), ["bot.py:Bot.no_existe"])


class PuertaCarry(unittest.TestCase):
    def puerta(self, aptas, l_spot_time=None, l_perp_time=None):
        from carry import logica
        from carry.motor import MotorCarry
        libro = {"levels": [[{"px": "99.9", "sz": "100"}], [{"px": "100.0", "sz": "100"}]]}
        l_spot = dict(libro, **({"time": l_spot_time} if l_spot_time is not None else {}))
        l_perp = dict(libro, **({"time": l_perp_time} if l_perp_time is not None else {}))
        ns = types.SimpleNamespace(cartera={"libre_usd": 200.0, "exposicion_desnuda": {}}, c=logica.CFG_DEFECTO,
                                   _ts_libros=(T0 - 2, T0 - 1), _aptas=aptas,
                                   _politica_oportunidad=lambda: dict(liga.lp.DEFECTO["carry_oportunidad"]))
        return MotorCarry._puerta_oportunidad(ns, "BTC", {"coin": "BTC", "funding_h_pct": 0.05, "base_pct": 0.05},
                                              {"notional_usd": 20.0, "margen_perp_usd": 10.0}, l_spot, l_perp, T0)

    def test_sin_lista_de_aptas_no_es_comprable(self):
        r = self.puerta({})
        self.assertFalse(r["ok"])
        self.assertIn("contado se puede comprar", r["motivo"])

    def test_sin_hora_del_exchange_avisa_y_con_ella_no(self):
        self.assertTrue(self.puerta({"BTC": {}})["avisos"])
        r = self.puerta({"BTC": {}}, l_spot_time=(T0 - 2) * 1000, l_perp_time=(T0 - 1) * 1000)
        self.assertTrue(r["ok"], r["motivo"])
        self.assertEqual(r["avisos"], [])


class SinCondicionTautologica(unittest.TestCase):
    def test_no_hay_condicion_congelada(self):
        m = lm.metricas([], T0)
        ids = {c["id"] for c in lm.condiciones(m, {}, {"preregistro": True, "promocionable": True})}
        self.assertNotIn("congelada", ids)


if __name__ == "__main__":
    unittest.main()
