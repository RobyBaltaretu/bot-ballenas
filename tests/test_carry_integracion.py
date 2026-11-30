"""Carry dentro del bot (29/11/2026): configuración en config.json, eventos en el ledger sin trade_id, hilo con su
bloqueo, huella y etapas propias en promoción. Todo con API falsa y carpetas temporales: sin red ni órdenes."""

import json
import os
import tempfile
import threading
import types
import unittest
from unittest import mock

import bot
import configuracion as conf
import promocion
from carry import motor as cm
from carry.ejecucion import RegistroCarry
from ledger import Ledger
from tests.comunes import config
from tests.test_carry_motor import ApiFalsa


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.raiz = self.tmp.name
        self.ahora = 1_800_000_000.0
        os.makedirs(os.path.join(self.raiz, "datos_mercado"))
        import time
        self.escribir("datos_mercado/spot_hl.json", {
            "generado": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(self.ahora)),
            "aptas": {"BTC": {"par": "UBTC/USDC", "token": "UBTC", "sz_decimals": 5, "mid": 100020.0, "vol_24h_usd": 5e7}}})

    def escribir(self, nombre, datos):
        with open(os.path.join(self.raiz, nombre), "w", encoding="utf-8") as fh:
            json.dump(datos, fh)

    def motor(self, ledger=None, huella=None, **api):
        self.api = ApiFalsa(self.ahora, **api)
        self.reloj = [self.ahora]
        return cm.MotorCarry(self.raiz, post=self.api, reloj=lambda: self.reloj[0], esperar=lambda s: None,
                             ledger=ledger, huella=huella)


class Configuracion(Base):
    def test_el_bloque_de_config_json_manda(self):
        self.escribir("config.json", {"modo": "simulado", "carry": {"activa": True, "cuenta_simulada_usd": 500,
                                                                     "funding_min_anual_pct": 30, "intervalo_s": 300}})
        self.escribir("carry_config.json", {"cuenta_simulada_usd": 50, "funding_min_anual_pct": 5})
        m = self.motor()
        self.assertEqual(m.origen_config, "config.json")
        self.assertEqual(m.extra["cuenta_simulada_usd"], 500.0)
        self.assertEqual(m.extra["intervalo_s"], 300)
        self.assertEqual(m.c["funding_min_anual_pct"], 30)

    def test_sin_bloque_usa_carry_config_json(self):
        self.escribir("config.json", {"modo": "simulado"})
        self.escribir("carry_config.json", {"activo": False, "funding_min_anual_pct": 25})
        m = self.motor()
        self.assertEqual(m.origen_config, "carry_config.json")
        self.assertFalse(m.extra["activo"])
        self.assertEqual(m.c["funding_min_anual_pct"], 25)
        self.assertEqual(m.pasada()["estado"], "apagado")

    def test_activa_false_en_config_json_apaga(self):
        self.escribir("config.json", {"modo": "simulado", "carry": {"activa": False}})
        r = self.motor().pasada()
        self.assertEqual(r["estado"], "apagado")
        self.assertIn("config.json", r["motivo"])

    def test_defectos_iguales_a_la_logica_y_validados(self):
        from carry import logica
        cc = conf.DEFECTOS["carry"]
        for k, v in cc.items():
            if k in logica.CFG_DEFECTO:
                self.assertEqual(v, logica.CFG_DEFECTO[k], k)
        c = config()
        c["carry"] = dict(c["carry"], max_posiciones=0)
        with self.assertRaises(conf.ErrorConfig):
            conf.validar(c, entorno={})

    def test_el_carry_no_cambia_la_huella_de_las_estrategias(self):
        self.assertIn("carry", promocion.CONFIG_SIN_EFECTO)
        a, b = config(), config()
        b["carry"] = dict(b["carry"], funding_min_anual_pct=40)
        self.assertEqual(promocion.config_decisiva(a), promocion.config_decisiva(b))


class Ledger_(Base):
    def test_apertura_y_funding_van_al_ledger_sin_trade_id(self):
        self.escribir("config.json", {"modo": "simulado"})
        led = Ledger(os.path.join(self.raiz, "registro"))
        m = self.motor(ledger=led, huella="carry-abc")
        r = m.pasada()
        self.assertEqual(len(r["posiciones"]), 1)
        self.assertEqual(m.cartera["posiciones"]["BTC"]["huella"], "carry-abc")
        self.reloj[0] += 3 * 3600                    # pasan horas: se cobra funding
        m._cache_funding.clear()
        self.api.ahora = self.reloj[0]
        m.pasada()
        eventos, problemas = led.leer()
        tipos = [e["tipo"] for e in eventos]
        self.assertIn("carry_apertura", tipos)
        self.assertIn("carry_funding", tipos)
        for e in eventos:
            self.assertIsNone(e["trade_id"])
            self.assertEqual(e["origen"], "simulado")
        ops, _ = led.operaciones()
        self.assertEqual(ops, {})                   # no se mezclan con las operaciones de las estrategias

    def test_un_fallo_del_ledger_no_rompe_el_carry(self):
        class Roto:
            def registrar(self, *a, **k):
                raise RuntimeError("disco lleno")
        reg = RegistroCarry(os.path.join(self.raiz, "registro", "carry.jsonl"), ledger=Roto())
        reg.anotar("carry_alerta", mensaje="x", ts=1, id=2)
        self.assertIn("disco lleno", reg.ultimo_error_ledger)
        self.assertEqual(reg.leer()[0]["mensaje"], "x")

    def test_campos_reservados_se_renombran(self):
        led = Ledger(os.path.join(self.raiz, "registro"))
        reg = RegistroCarry(os.path.join(self.raiz, "registro", "carry.jsonl"), ledger=led)
        reg.anotar("carry_cierre", coin="BTC", id="mio", origen="x", pnl_neto_usd=1.0)
        ev = led.leer()[0][-1]
        self.assertEqual((ev["carry_id"], ev["carry_origen"], ev["origen"]), ("mio", "x", "simulado"))
        self.assertIsNone(reg.ultimo_error_ledger)

    def test_tipos_del_carry_en_el_ledger(self):
        import ledger
        for t in ("carry_apertura", "carry_funding", "carry_cierre", "carry_alerta"):
            self.assertIn(t, ledger.TIPOS)


class Hilo(Base):
    def test_una_vuelta_hace_la_pasada_y_evalua_la_promocion(self):
        self.escribir("config.json", {"modo": "simulado"})
        vistos = []
        h = cm.HiloCarry(self.raiz, crear=lambda: self.motor(huella="carry-x"),
                         evaluar=lambda cerradas: vistos.append(cerradas) or {"etapa": "paper"})
        try:
            espera = h.vuelta()
            self.assertEqual(espera, 600)
            self.assertEqual(h.estado["estado"], "activo")
            self.assertEqual(h.promocion, {"etapa": "paper"})
            res = h.resumen()
            self.assertTrue(res["en_bot"])
            self.assertEqual(res["abiertas"], 1)
        finally:
            h.soltar()

    def test_si_otro_proceso_tiene_el_bloqueo_espera(self):
        from instancia import _Bloqueo
        otro = _Bloqueo(os.path.join(self.raiz, "carry.lock")).tomar()
        try:
            creados = []
            h = cm.HiloCarry(self.raiz, crear=lambda: creados.append(1))
            h.vuelta()
            self.assertEqual(h.estado["estado"], "otro_proceso")
            self.assertEqual(creados, [])
        finally:
            otro.soltar()

    def test_un_fallo_en_la_pasada_no_para_el_hilo(self):
        class Malo:
            extra = {"intervalo_s": 120}
            cartera = {"cerradas": []}
            registro = RegistroCarry(os.path.join(self.raiz, "registro", "carry.jsonl"))

            def pasada(self):
                raise ValueError("API rara")
        h = cm.HiloCarry(self.raiz, crear=Malo)
        try:
            self.assertEqual(h.vuelta(), 120)
            self.assertEqual(h.estado["estado"], "fallo")
            self.assertIn("API rara", h.estado["motivo"])
        finally:
            h.soltar()

    def test_el_hilo_para_con_el_evento_y_suelta_el_bloqueo(self):
        parar = threading.Event()

        class Quieto:
            extra = {"intervalo_s": 600}
            cartera = {"cerradas": []}

            def pasada(self):
                parar.set()
                return {"estado": "activo", "ts": 1}
        h = cm.HiloCarry(self.raiz, parar=parar, crear=Quieto).iniciar()
        h.hilo.join(5)
        self.assertFalse(h.hilo.is_alive())
        from instancia import _Bloqueo
        _Bloqueo(os.path.join(self.raiz, "carry.lock")).tomar().soltar()      # libre otra vez

    def test_oserror_al_tomar_el_bloqueo_deja_fallo_y_reintenta(self):
        """RA-09: un OSError al crear o abrir carry.lock (disco lleno, permisos) no sale de vuelta(): estado «fallo» y la
        siguiente vuelta lo reintenta."""
        import instancia
        self.escribir("config.json", {"modo": "simulado"})
        h = cm.HiloCarry(self.raiz, crear=lambda: self.motor(huella="carry-x"))
        try:
            with mock.patch.object(instancia._Bloqueo, "tomar", side_effect=[OSError("disco lleno"), None]):
                self.assertEqual(h.vuelta(), cm.INTERVALO_DEFECTO_S)
                self.assertEqual(h.estado["estado"], "fallo")
                self.assertIn("disco lleno", h.estado["motivo"])
                self.assertIsNone(h.motor)
                h.vuelta()                                                   # reintento: ahora sí
            self.assertEqual(h.estado["estado"], "activo")
            self.assertIsNotNone(h.motor)
        finally:
            h.soltar()

    def test_el_hilo_sigue_vivo_con_oserror_al_tomar(self):
        import instancia
        parar = threading.Event()
        h = cm.HiloCarry(self.raiz, parar=parar, crear=lambda: self.fail("no debe crear el motor sin bloqueo"))
        try:
            with mock.patch.object(instancia._Bloqueo, "tomar", side_effect=OSError("permiso denegado")):
                h.iniciar()
                for _ in range(100):
                    if h.estado["estado"] == "fallo":
                        break
                    threading.Event().wait(0.02)
                self.assertEqual(h.estado["estado"], "fallo")
                self.assertTrue(h.hilo.is_alive())
                self.assertTrue(h.resumen()["vivo"])
        finally:
            parar.set()
            h.hilo.join(5)
        self.assertFalse(h.resumen()["vivo"])

    def test_una_excepcion_en_la_vuelta_no_mata_el_hilo(self):
        parar = threading.Event()
        h = cm.HiloCarry(self.raiz, parar=parar)
        llamadas = []

        def vuelta():
            llamadas.append(1)
            raise RuntimeError("inesperado")
        h.vuelta = vuelta
        try:
            h.iniciar()
            for _ in range(100):
                if llamadas and h.estado["estado"] == "fallo":
                    break
                threading.Event().wait(0.02)
            self.assertTrue(h.hilo.is_alive())
            self.assertEqual(h.estado["estado"], "fallo")
            self.assertIn("inesperado", h.estado["motivo"])
        finally:
            parar.set()
            h.hilo.join(5)

    def test_resumen_dice_si_el_hilo_esta_vivo(self):
        h = cm.HiloCarry(self.raiz)
        self.assertFalse(h.resumen()["vivo"])                               # sin arrancar

    def test_el_panel_muestra_si_el_hilo_esta_vivo(self):
        import panel
        self.escribir("carry_estado.json", {"ts": 1, "estado": "activo"})
        self.escribir("panel_datos.json", {"carry": {"en_bot": True, "vivo": False, "estado": "fallo",
                                                     "motivo": "no pude tomar carry.lock", "ts": 2, "cuenta": {}}})
        viejo = panel.AQUI
        try:
            panel.AQUI = self.raiz
            d = panel.datos_carry()
        finally:
            panel.AQUI = viejo
        self.assertEqual(d["estado"], "activo")                             # la última pasada sigue ahí
        self.assertEqual(d["hilo"], {"en_bot": True, "vivo": False, "estado": "fallo",
                                     "motivo": "no pude tomar carry.lock", "ts": 2})


class EnElBot(unittest.TestCase):
    def falso(self, modo="simulado", **carry):
        c = config()
        c["carry"] = dict(c["carry"], **carry)
        return types.SimpleNamespace(c=c, modo=modo, ledger=None, parar=threading.Event())

    def test_no_arranca_en_real_ni_shadow(self):
        for modo in ("real", "shadow"):
            f = self.falso(modo)
            self.assertIsNone(bot.Bot.iniciar_carry(f))
            self.assertIn("simulado", f.carry_motivo)

    def test_no_arranca_si_esta_apagado_o_fuera_del_bot(self):
        f = self.falso(activa=False)
        self.assertIsNone(bot.Bot.iniciar_carry(f))
        f = self.falso(en_bot=False)
        self.assertIsNone(bot.Bot.iniciar_carry(f))
        self.assertIn("en_bot", bot.Bot.resumen_carry(f)["motivo"])

    def test_en_simulado_arranca_el_hilo_con_el_ledger_y_la_huella(self):
        creados = []

        class HiloFalso:
            def __init__(self, raiz, **k):
                creados.append(k)

            def iniciar(self):
                return self

            def resumen(self):
                return {"en_bot": True}
        f = self.falso()
        with mock.patch.object(cm, "HiloCarry", HiloFalso):
            h = bot.Bot.iniciar_carry(f)
        self.assertIsInstance(h, HiloFalso)
        self.assertIs(creados[0]["parar"], f.parar)
        self.assertTrue(creados[0]["huella"].startswith("carry-"))
        self.assertEqual(creados[0]["evaluar"]([])["etapa"], "paper")
        self.assertEqual(bot.Bot.resumen_carry(f), {"en_bot": True})


class Promocion(unittest.TestCase):
    def test_huella_cambia_con_la_config_del_carry(self):
        a, b = config(), config()
        b["carry"] = dict(b["carry"], funding_min_anual_pct=40)
        ha, hb = promocion.huella_carry(a), promocion.huella_carry(b)
        self.assertTrue(ha.startswith("carry-"))
        self.assertNotEqual(ha, hb)
        self.assertEqual(ha, promocion.huella_carry(config()))

    def test_huella_sin_codigo_es_none(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertIsNone(promocion.huella_carry_segura(config(), carpeta=d))

    def cierres(self, n, huella="carry-h", pnl=0.5, cada_dias=1.6):
        t0 = 1_800_000_000
        return [{"ts": t0 + i * cada_dias * 86400, "pnl_neto_usd": pnl, "huella": huella} for i in range(n)]

    def test_paper_hasta_cumplir_y_solo_con_la_misma_huella(self):
        e = promocion.estado_carry("carry-h", self.cierres(10))
        self.assertEqual(e["etapa"], "paper")
        e = promocion.estado_carry("carry-h", self.cierres(30))
        self.assertEqual(e["etapa"], "apta_revision", e["requisitos"])
        e = promocion.estado_carry("carry-otra", self.cierres(30))
        self.assertEqual((e["etapa"], e["cierres_validos"], e["cierres_otra_huella"]), ("paper", 0, 30))
        e = promocion.estado_carry("carry-h", self.cierres(30, pnl=-0.1))
        self.assertEqual(e["etapa"], "paper")
        self.assertEqual(promocion.estado_carry(None, self.cierres(30))["etapa"], "paper")

    def test_el_carry_nunca_es_real(self):
        with tempfile.TemporaryDirectory() as d:
            reg = promocion.Registro(os.path.join(d, "promociones.json"))
            self.assertFalse(reg.autorizada_real("carry", "x" * 40))
            for etapa in promocion.ETAPAS:
                with self.assertRaises(ValueError):
                    reg.aprobar("carry", etapa, "Roberto", "x" * 40)
        self.assertNotIn("real_habilitado", promocion.ETAPAS_CARRY)


if __name__ == "__main__":
    unittest.main()
