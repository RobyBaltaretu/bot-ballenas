"""P08-T05: el modo real es físicamente inaccesible durante la investigación. Recorre las rutas posibles (arranque,
panel, comandos, procesos de investigación, carry) intentando llegar a ejecución real. Sin red y sin claves reales."""
import json
import os
import sys
import unittest
from unittest import mock

import cerrojo_real
import config_panel
from tests.comunes import ConCarpeta, config
from tests.test_bot import ExchangeProhibido, InfoFalsa, SUB, modulos_falsos, preparar_rutas


class EntornoQueNoSeLee(dict):
    """Si alguien intenta leer una clave antes del cerrojo, la prueba lo detecta."""

    def __getitem__(self, k):
        raise AssertionError(f"se leyó {k} antes del cerrojo")

    get = __getitem__


class Arranque(ConCarpeta):
    def setUp(self):
        super().setUp()
        ExchangeProhibido.creados = 0
        self.mods = mock.patch.dict(sys.modules, modulos_falsos(InfoFalsa))
        self.mods.start()
        import bot
        self.bot = bot
        self.rutas = {k: getattr(bot, k) for k in dir(bot) if k.startswith(("RUTA_", "DIR_")) or k == "AQUI"}
        preparar_rutas(bot, self.dir)

    def tearDown(self):
        for k, v in self.rutas.items():
            setattr(self.bot, k, v)
        self.mods.stop()
        super().tearDown()

    def test_el_cerrojo_esta_puesto(self):
        self.assertIs(cerrojo_real.INVESTIGACION, True)

    def test_real_no_arranca_ni_lee_claves(self):
        c = config()
        c["modo"], c["real"] = "real", {"habilitado": True, "subcuenta": SUB}
        InfoFalsa.roles = {}
        with self.assertRaises(self.bot.ErrorArranque) as ctx:
            self.bot.crear_cliente(c, EntornoQueNoSeLee(), {})
        self.assertIn("bloqueado durante la investigación", str(ctx.exception))
        self.assertEqual(ExchangeProhibido.creados, 0)

    def test_simulado_y_shadow_siguen_arrancando(self):
        for modo in ("simulado", "shadow"):
            c = config()
            c["modo"] = modo
            self.bot.crear_cliente(c, EntornoQueNoSeLee(), {})
        self.assertEqual(ExchangeProhibido.creados, 0)

    def test_la_investigacion_se_lanza_sin_credenciales(self):
        entorno = {"PATH": "x", "HL_API_WALLET_KEY": "0x" + "11" * 32, "HL_DIRECCION_CUENTA": "0xabc",
                   "TELEGRAM_TOKEN": "t", "MI_PRIVATE_KEY": "z"}
        b = mock.Mock(estado={}, _en_marcha=lambda: None)
        with mock.patch.dict(os.environ, entorno, clear=False), mock.patch("subprocess.Popen") as popen, \
                mock.patch.object(self.bot.os, "name", "nt"):
            ok, _ = self.bot.Bot._lanzar_aparte(b, ["investigacion.py"], "investigación")
        self.assertTrue(ok)
        env = popen.call_args.kwargs["env"]
        for k in ("HL_API_WALLET_KEY", "HL_DIRECCION_CUENTA", "MI_PRIVATE_KEY"):
            self.assertNotIn(k, env)
        self.assertEqual(env["PATH"], "x")


class Entorno(unittest.TestCase):
    def test_filtra_credenciales_y_conserva_lo_demas(self):
        e = {"HL_API_WALLET_KEY": "a", "hl_x": "b", "WALLET_SEED": "c", "PATH": "p", "TELEGRAM_CHAT_ID": "1"}
        self.assertEqual(cerrojo_real.entorno_investigador(e), {"PATH": "p", "TELEGRAM_CHAT_ID": "1"})
        quitadas = cerrojo_real.limpiar_credenciales(e)
        self.assertEqual(sorted(quitadas), ["HL_API_WALLET_KEY", "WALLET_SEED", "hl_x"])
        self.assertEqual(e, {"PATH": "p", "TELEGRAM_CHAT_ID": "1"})

    def test_el_laboratorio_semanal_limpia_y_lanza_sin_credenciales(self):
        raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(raiz, "laboratorio_semanal.py"), encoding="utf-8") as fh:
            texto = fh.read()
        self.assertIn("cerrojo_real.limpiar_credenciales(os.environ)", texto)
        self.assertIn("env=dict(cerrojo_real.entorno_investigador(os.environ)", texto)
        self.assertNotIn("env=dict(os.environ", texto)


class NingunaOtraRuta(unittest.TestCase):
    def test_el_panel_no_puede_cambiar_el_modo_ni_el_piloto(self):
        cfg = config()
        for ruta, valor in (("modo", "real"), ("real.habilitado", True), ("piloto_real.capital_max_usd", 10_000),
                            ("red", "mainnet")):
            with self.subTest(ruta=ruta), self.assertRaises(config_panel.ErrorCambio):
                config_panel.aplicar_cambios(cfg, {ruta: valor}, entorno={})

    def test_ningun_comando_cambia_el_modo(self):
        import bot
        for cmd in bot.COMANDOS_PERMITIDOS:
            self.assertNotIn("modo", cmd)
            self.assertNotIn("real", cmd)

    def test_el_carry_solo_existe_en_simulado(self):
        import tempfile
        from carry.motor import MotorCarry
        for modo, permitido in (("simulado", True), ("real", False), ("shadow", False)):
            with tempfile.TemporaryDirectory() as d:
                with open(os.path.join(d, "config.json"), "w", encoding="utf-8") as fh:
                    json.dump({"modo": modo}, fh)
                m = MotorCarry.__new__(MotorCarry)
                m.raiz = d
                self.assertEqual(m.modo_permitido(), permitido, modo)


if __name__ == "__main__":
    unittest.main()
