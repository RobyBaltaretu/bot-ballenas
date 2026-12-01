"""P01-T01: estados formales de estrategia. Cerrados por defecto; nada salta a real; SOMBRA/RECHAZADO nunca operan.
Las pruebas de integración con el bot están en tests/test_bot.py (BotShadowYSimulado.test_estado_*)."""
import copy
import itertools
import unittest

import configuracion as conf
import estados_estrategia as ee
from tests.comunes import config


class Transiciones(unittest.TestCase):
    def test_todas_las_transiciones_estan_cerradas_salvo_las_listadas(self):
        legales = {(o, d) for o, ds in ee.TRANSICIONES.items() for d in ds}
        for o, d in itertools.product(ee.ESTADOS, ee.ESTADOS):
            with self.subTest(origen=o, destino=d):
                if (o, d) not in legales:
                    with self.assertRaises(ee.TransicionIlegal):
                        ee.transicion(o, d, aprobacion_humana=True)
                else:
                    self.assertEqual(ee.transicion(o, d, aprobacion_humana=True), d)

    def test_no_se_puede_saltar_a_real(self):
        for o in (ee.INVESTIGACION, ee.SOMBRA, ee.SIMULADO_VALIDACION, ee.RECHAZADO):
            with self.subTest(origen=o), self.assertRaises(ee.TransicionIlegal):
                ee.transicion(o, ee.PILOTO_REAL, aprobacion_humana=True)

    def test_testnet_y_real_exigen_aprobacion_humana(self):
        for o, d in ((ee.SIMULADO_VALIDACION, ee.CANDIDATO_TESTNET), (ee.CANDIDATO_TESTNET, ee.PILOTO_REAL)):
            for apr in (False, None, "si", 1):
                with self.subTest(destino=d, aprobacion=apr), self.assertRaises(ee.TransicionIlegal):
                    ee.transicion(o, d, aprobacion_humana=apr)

    def test_estado_desconocido(self):
        with self.assertRaises(ee.TransicionIlegal):
            ee.transicion("REAL", ee.SOMBRA)


class QuienOpera(unittest.TestCase):
    def test_solo_validacion_y_niveles_de_la_liga_en_simulado_y_piloto_en_real(self):
        # P13: los niveles simulados de la liga operan SOLO en simulado/shadow; en real, solo PILOTO_REAL.
        simulados = (ee.SIMULADO_VALIDACION,) + ee.NIVELES_SIMULADOS
        for estado, modo in itertools.product(ee.ESTADOS, ("simulado", "shadow", "real", "testnet")):
            esperado = (estado in simulados and modo in ("simulado", "shadow")) or \
                       (estado == ee.PILOTO_REAL and modo == "real")
            with self.subTest(estado=estado, modo=modo):
                self.assertEqual(ee.puede_operar(estado, modo), esperado)

    def test_sombra_y_rechazado_nunca_operan(self):
        for modo in ("simulado", "shadow", "real", "testnet"):
            self.assertFalse(ee.puede_operar(ee.SOMBRA, modo))
            self.assertFalse(ee.puede_operar(ee.RECHAZADO, modo))


class EstadoEfectivo(unittest.TestCase):
    def test_por_defecto_de_produccion_es_sombra(self):
        self.assertEqual(conf.DEFECTOS["estados_estrategia"]["por_defecto"], ee.SOMBRA)
        self.assertEqual(ee.estado_efectivo(conf.DEFECTOS, "ruptura_4h", "simulado"), ee.SOMBRA)
        self.assertEqual(ee.estado_efectivo({}, "ruptura_4h", "simulado"), ee.SOMBRA)

    def test_real_sin_promocion_es_sombra_y_con_promocion_piloto(self):
        c = {"estados_estrategia": {"por_defecto": ee.SIMULADO_VALIDACION, "estrategias": {}}}
        self.assertEqual(ee.estado_efectivo(c, "x", "real"), ee.SOMBRA)
        self.assertEqual(ee.estado_efectivo(c, "x", "real", autorizada_real="True"), ee.SOMBRA)
        self.assertEqual(ee.estado_efectivo(c, "x", "real", autorizada_real=True), ee.PILOTO_REAL)

    def test_rechazado_no_vuelve_ni_con_promocion(self):
        c = {"estados_estrategia": {"por_defecto": ee.SOMBRA, "estrategias": {"x": ee.RECHAZADO}}}
        self.assertEqual(ee.estado_efectivo(c, "x", "real", autorizada_real=True), ee.RECHAZADO)

    def test_un_estado_no_configurable_cae_a_sombra(self):
        c = {"estados_estrategia": {"por_defecto": ee.PILOTO_REAL, "estrategias": {"x": ee.CANDIDATO_TESTNET}}}
        self.assertEqual(ee.estado_configurado(c, "x"), ee.SOMBRA)
        self.assertEqual(ee.estado_configurado(c, "y"), ee.SOMBRA)


class Configuracion(unittest.TestCase):
    def test_config_no_puede_declarar_testnet_ni_real(self):
        for campo in ("por_defecto", "estrategia"):
            for est in (ee.PILOTO_REAL, ee.CANDIDATO_TESTNET, "REAL", "operar"):
                c = copy.deepcopy(config())
                if campo == "por_defecto":
                    c["estados_estrategia"]["por_defecto"] = est
                else:
                    c["estados_estrategia"]["estrategias"]["ruptura_4h"] = est
                with self.subTest(campo=campo, estado=est), self.assertRaises(conf.ErrorConfig):
                    conf.validar(c, entorno={})

    def test_config_acepta_los_configurables(self):
        for est in ee.ESTADOS_CONFIGURABLES:
            c = copy.deepcopy(config())
            c["estados_estrategia"]["estrategias"]["ruptura_4h"] = est
            self.assertEqual(conf.validar(c, entorno={})["estados_estrategia"]["estrategias"]["ruptura_4h"], est)

    def test_el_panel_no_puede_cambiar_estados(self):
        import config_panel as cp
        self.assertIn("estados_estrategia", cp.PROHIBIDOS)
        cfg = config()
        for ruta in ("estados_estrategia.por_defecto", "estados_estrategia.estrategias.ruptura_4h",
                     "estados_estrategia"):
            for valor in (ee.SIMULADO_VALIDACION, ee.PILOTO_REAL, {"por_defecto": ee.PILOTO_REAL}):
                with self.subTest(ruta=ruta, valor=valor), self.assertRaises(cp.ErrorCambio):
                    cp.aplicar_cambios(cfg, {ruta: valor}, entorno={})



class Archivadas(unittest.TestCase):
    """P05-T01: las estrategias negativas están archivadas; ninguna configuración heredada las reactiva."""

    def test_siempre_rechazadas(self):
        c = {"estados_estrategia": {"por_defecto": ee.SIMULADO_VALIDACION, "estrategias": {}}}
        for clave in ee.ARCHIVADAS:
            for modo in ("simulado", "shadow", "real"):
                with self.subTest(clave=clave, modo=modo):
                    self.assertEqual(ee.estado_efectivo(c, clave, modo, autorizada_real=True), ee.RECHAZADO)
        self.assertEqual(ee.estado_efectivo(c, "ruptura_4h", "simulado"), ee.SIMULADO_VALIDACION)

    def test_la_configuracion_no_puede_reactivarlas(self):
        for clave in ("momentum_4h", "ruptura_1h", "retroceso_4h"):
            for est in (ee.SOMBRA, ee.SIMULADO_VALIDACION, ee.INVESTIGACION):
                c = copy.deepcopy(config())
                c["estados_estrategia"]["estrategias"][clave] = est
                with self.subTest(clave=clave, estado=est), self.assertRaises(conf.ErrorConfig):
                    conf.validar(c, entorno={})
        c = copy.deepcopy(config())
        c["estados_estrategia"]["estrategias"]["momentum_4h"] = ee.RECHAZADO          # declararla rechazada, sí
        conf.validar(c, entorno={})

    def test_estan_en_el_cementerio(self):
        import json
        import os
        import experimentos
        raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(raiz, "estrategia_elegida.json"), encoding="utf-8") as fh:
            lapidas = {x["id"] for x in experimentos.importar_cementerio({}, json.load(fh))}
        for clave in ("retroceso_4h", "reversion_4h", "funding_4h", "fuerza_4h", "momentum_4h"):
            self.assertIn(f"lab:{clave}", lapidas)


class LigaSoloSimulado(unittest.TestCase):
    """P13: la liga nunca llega sola a testnet ni a real (pruebas 25 y 26)."""

    def test_ninguna_transicion_automatica_va_a_testnet_ni_a_real(self):
        for origen, destinos in ee.TRANSICIONES_AUTOMATICAS.items():
            for d in destinos:
                self.assertNotIn(d, (ee.CANDIDATO_TESTNET, ee.PILOTO_REAL))
                self.assertNotIn("real", ee.OPERA_EN.get(d, ()))
        for origen, d in itertools.product(ee.ESTADOS, (ee.CANDIDATO_TESTNET, ee.PILOTO_REAL)):
            with self.subTest(origen=origen, destino=d), self.assertRaises(ee.TransicionIlegal):
                ee.transicion_automatica(origen, d)

    def test_doble_barrera_aunque_se_anada_el_destino_a_la_tabla(self):
        orig = ee.TRANSICIONES_AUTOMATICAS[ee.SIMULADO_APROBADO]
        try:
            ee.TRANSICIONES_AUTOMATICAS[ee.SIMULADO_APROBADO] = orig + (ee.CANDIDATO_TESTNET, ee.PILOTO_REAL)
            for d in (ee.CANDIDATO_TESTNET, ee.PILOTO_REAL):
                with self.assertRaises(ee.TransicionIlegal):
                    ee.transicion_automatica(ee.SIMULADO_APROBADO, d)
        finally:
            ee.TRANSICIONES_AUTOMATICAS[ee.SIMULADO_APROBADO] = orig

    def test_no_se_salta_etapas(self):
        with self.assertRaises(ee.TransicionIlegal):
            ee.transicion_automatica(ee.SOMBRA, ee.SIMULADO_CONFIRMATORIO)
        with self.assertRaises(ee.TransicionIlegal):
            ee.transicion_automatica(ee.SOMBRA, ee.SIMULADO_APROBADO)
        self.assertEqual(ee.transicion_automatica(ee.SOMBRA, ee.SIMULADO_PROBATORIO), ee.SIMULADO_PROBATORIO)

    def test_el_nivel_de_la_liga_no_cuenta_en_real_ni_contra_la_configuracion(self):
        cfg = {"estados_estrategia": {"por_defecto": "SOMBRA", "estrategias": {"x_4h": "RECHAZADO"}}}
        liga = {"ruptura_4h": ee.SIMULADO_PROBATORIO, "x_4h": ee.SIMULADO_APROBADO, "momentum_4h": ee.SIMULADO_APROBADO}
        self.assertEqual(ee.estado_efectivo(cfg, "ruptura_4h", "simulado", liga=liga), ee.SIMULADO_PROBATORIO)
        self.assertEqual(ee.estado_efectivo(cfg, "ruptura_4h", "real", liga=liga), ee.SOMBRA)
        self.assertEqual(ee.estado_efectivo(cfg, "x_4h", "simulado", liga=liga), ee.RECHAZADO)
        self.assertEqual(ee.estado_efectivo(cfg, "momentum_4h", "simulado", liga=liga), ee.RECHAZADO)   # archivada
        # Un estado no simulado de la liga (BLOQUEADA, etiqueta...) nunca opera.
        self.assertEqual(ee.estado_efectivo(cfg, "ruptura_4h", "simulado", liga={"ruptura_4h": "CANDIDATA_TESTNET"}),
                         ee.SOMBRA)


if __name__ == "__main__":
    unittest.main()
