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


class ReferenciaDeLaAgresiva(unittest.TestCase):
    """A-03: piernas de referencia de la agresiva (ruptura_15m sin filtros). Solo miden: no tocan la cuenta."""

    def cfg(self, **k):
        from agresiva import logica as L
        base = dict(reglas=["ruptura_15m"], excluir_regla_lado=[["ruptura_15m", -1]], stop_min_operar_pct=2.0)
        base.update(k)
        return L.cfg(**base)

    def test_detecta_la_regla_base_aunque_los_filtros_la_descarten(self):
        from agresiva import logica as L
        from tests.test_agresiva import serie_ruptura
        velas = serie_ruptura()
        abierta = L.detectar_referencia(velas, self.cfg(excluir_regla_lado=[], stop_min_operar_pct=0))
        self.assertEqual((abierta["lado"], abierta["pasa_filtros"]), (1, True))
        excluida = L.detectar_referencia(velas, self.cfg(excluir_regla_lado=[["ruptura_15m", 1]], stop_min_operar_pct=0))
        self.assertEqual((excluida["pasa_filtros"], excluida["filtro"]), (False, "lado excluido"))
        apagada = L.detectar_referencia(velas, self.cfg(reglas=["giro_15m"], excluir_regla_lado=[], stop_min_operar_pct=0))
        self.assertEqual((apagada["pasa_filtros"], apagada["filtro"]), (False, "regla apagada"))

    def test_la_referencia_se_cierra_en_r_y_no_toca_la_cuenta(self):
        import copy
        from agresiva import cuenta as C
        from agresiva import logica as L
        c = self.cfg()
        cu = C.Cuenta(C.estado_nuevo(T0, 232.0), c)
        antes = copy.deepcopy({k: v for k, v in cu.d.items() if k != "referencias"})
        det = {"regla": "ruptura_15m", "lado": 1, "precio": 100.0, "atr": 1.5, "t": 0, "stop_pct": 2.25,
               "pasa_filtros": False, "filtro": "stop corto"}
        self.assertIsNotNone(cu.abrir_referencia("BTC", det, 1000))
        self.assertIsNone(cu.abrir_referencia("BTC", det, 1000))                   # la misma señal no se repite
        stop = cu.d["referencias"]["REF-BTC-0"]["p"]["stop"]
        vela = {"t": L.QUINCE_MIN_MS, "o": 100.0, "h": 100.2, "l": stop - 1, "c": stop - 0.5}
        filas = cu.avanzar_referencias("BTC", [vela], 2 * L.QUINCE_MIN_MS)
        self.assertEqual(len(filas), 1)
        self.assertLess(filas[0]["r"], -1.0)                                       # stop + costes
        self.assertFalse(filas[0]["pasa_filtros"])
        self.assertEqual({k: v for k, v in cu.d.items() if k != "referencias"}, antes)
        self.assertEqual(cu.d["referencias"], {})

    def test_sin_velas_caduca_sin_resultado(self):
        from agresiva import cuenta as C
        c = self.cfg()
        cu = C.Cuenta(C.estado_nuevo(T0, 232.0), c)
        cu.abrir_referencia("BTC", {"regla": "ruptura_15m", "lado": 1, "precio": 100.0, "atr": 1.5, "t": 0}, 0)
        filas = cu.caducar_referencias((c["horas_max"] + 7) * 3_600_000)
        self.assertEqual((len(filas), filas[0]["r"], filas[0]["salida"]), (1, None, "sin_datos"))
