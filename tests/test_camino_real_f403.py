"""F4-03: lo que solo importa en real (A2-E-009, A2-E-011, A2-S-006, A2-S-009 y A2-S-024). Sin red ni claves: un Exchange
falso, la cuenta simulada y requests.post sustituido."""

import io
import logging
import os
import shutil
import tempfile
import unittest
from unittest import mock

import notificaciones
import promocion
from ejecucion import Ejecutor
from ledger import Ledger
from tests.comunes import LOG, ConCarpeta, MercadoFalso, config, nuevo_papel

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# ------------------------------------------------------------------ A2-E-009
class ExchangeConTimeout(unittest.TestCase):
    def test_el_cliente_firmante_tiene_timeout_finito(self):
        import bot
        recibido = {}

        class ExchangeFalso:
            def __init__(self, wallet, base_url=None, vault_address=None, timeout=None, **k):
                recibido.update(wallet=wallet, url=base_url, vault=vault_address, timeout=timeout)

        bot.crear_exchange("agente", "https://api.hyperliquid-testnet.xyz", "0xcuenta", clase=ExchangeFalso)
        self.assertIsNotNone(recibido["timeout"])
        self.assertGreater(recibido["timeout"], 0)
        self.assertLessEqual(recibido["timeout"], 60)
        self.assertEqual(recibido["vault"], "0xcuenta")

    def test_crear_cliente_usa_crear_exchange(self):
        import inspect

        import bot
        fuente = inspect.getsource(bot.crear_cliente)
        self.assertIn("crear_exchange(", fuente)
        self.assertNotIn("Exchange(agente", fuente)


# ------------------------------------------------------------------ A2-E-011
class FundingPaginado(ConCarpeta):
    def setUp(self):
        super().setUp()
        self.c = config()
        self.m = MercadoFalso()
        self.papel, self.info = nuevo_papel(self.dir, self.m)
        self.ej = Ejecutor(self.papel, self.info, "simulado", Ledger(os.path.join(self.dir, "registro")), "simulado",
                           LOG, self.c["ordenes"], esperar=lambda s: None)

    def pagos(self, n, monedas=("BTC", "ETH", "SOL")):
        regs = []
        for i in range(n):
            m = monedas[i % len(monedas)]
            regs.append({"time": 1_000_000 + (i // len(monedas)) * 3600_000, "hash": None, "simulado": True,
                         "delta": {"type": "funding", "coin": m, "usdc": "-0.01", "szi": "1", "fundingRate": "0.0001"}})
        self.papel.d["funding"] = regs
        return regs

    def test_la_cuenta_simulada_tiene_el_tope_de_la_api(self):
        self.pagos(1200)
        self.assertEqual(len(self.papel.user_funding_history(0)), 500)

    def test_el_funding_no_depende_del_numero_de_pagos(self):
        for n in (10, 499, 500, 501, 1200, 1501):
            with self.subTest(n=n):
                regs = self.pagos(n)
                r = self.ej.funding(0)
                self.assertEqual(len(r), n)
                self.assertAlmostEqual(sum(float(x["delta"]["usdc"]) for x in r), -0.01 * n)
                self.assertEqual([x["time"] for x in r], sorted(x["time"] for x in regs))

    def test_respeta_el_final_del_intervalo(self):
        self.pagos(1500)
        hasta = 1_000_000 + 300 * 3600_000
        r = self.ej.funding(0, hasta)
        self.assertEqual(len(r), 301 * 3)
        self.assertTrue(all(x["time"] <= hasta for x in r))


# ------------------------------------------------------------------ A2-S-006 / A2-S-024 Telegram
class Resp:
    def __init__(self, cuerpo, codigo=200):
        self.cuerpo, self.status_code = cuerpo, codigo

    def json(self):
        return self.cuerpo


TOKEN = "123456789:" + "A" * 35              # inventado


class TelegramRespuestas(unittest.TestCase):
    def nuevo(self):
        buf = io.StringIO()
        log = logging.getLogger(f"prueba.tg.{id(buf)}")
        log.propagate = False
        log.setLevel(logging.DEBUG)
        log.addHandler(logging.StreamHandler(buf))
        with mock.patch.object(notificaciones.threading, "Thread"):          # sin hilo de envío en las pruebas
            tg = notificaciones.Telegram(TOKEN, "42", log)
        return tg, buf

    def test_un_rechazo_queda_en_el_log_y_degrada(self):
        tg, buf = self.nuevo()
        resp = Resp({"ok": False, "error_code": 401, "description": f"Unauthorized bot{TOKEN}"}, 401)
        with mock.patch.object(notificaciones.requests, "post", return_value=resp) as post:
            self.assertFalse(tg._enviar_uno("hola", dormir=lambda s: None))
        self.assertEqual(post.call_count, 1)                   # un 401 no se reintenta
        self.assertEqual(tg.fallos, 1)
        self.assertIn("no se pudo enviar", buf.getvalue())
        self.assertNotIn(TOKEN, buf.getvalue())
        estado, detalle = tg.estado()
        self.assertEqual(estado, "degradado")
        self.assertNotIn(TOKEN, detalle)

    def test_ok_false_con_200_tambien_es_rechazo(self):
        tg, _ = self.nuevo()
        with mock.patch.object(notificaciones.requests, "post",
                               return_value=Resp({"ok": False, "description": "Bad Request: chat not found"}, 200)):
            self.assertFalse(tg._enviar_uno("hola", dormir=lambda s: None))
        self.assertEqual(tg.estado()[0], "degradado")

    def test_429_espera_lo_que_dice_telegram_y_reintenta(self):
        tg, _ = self.nuevo()
        esperas = []
        respuestas = [Resp({"ok": False, "error_code": 429, "parameters": {"retry_after": 7}}, 429),
                      Resp({"ok": True, "result": {}})]
        with mock.patch.object(notificaciones.requests, "post", side_effect=respuestas):
            self.assertTrue(tg._enviar_uno("hola", dormir=esperas.append))
        self.assertEqual(esperas, [7.0])
        self.assertEqual(tg.estado()[0], "correcto")

    def test_un_envio_bueno_despues_limpia_el_estado(self):
        tg, _ = self.nuevo()
        with mock.patch.object(notificaciones.requests, "post", return_value=Resp({"ok": False}, 400)):
            tg._enviar_uno("a", dormir=lambda s: None)
        self.assertEqual(tg.estado()[0], "degradado")
        with mock.patch.object(notificaciones.requests, "post", return_value=Resp({"ok": True, "result": {}})):
            tg._enviar_uno("b", dormir=lambda s: None)
        self.assertEqual(tg.estado()[0], "correcto")

    def test_comandos_solo_de_tu_chat(self):
        tg, _ = self.nuevo()
        actualizaciones = {"ok": True, "result": [
            {"update_id": 1, "message": {"chat": {"id": 42}, "text": "/pausa"}},
            {"update_id": 2, "message": {"chat": {"id": 666}, "text": "/cerrartodo"}},
            {"update_id": 3, "message": {"chat": {"id": "42"}, "text": "/Estado@mibot arg"}},
            {"update_id": 4, "message": {"chat": {}, "text": "/cerrarbot"}},
        ]}
        with mock.patch.object(notificaciones.requests, "post", return_value=Resp(actualizaciones)):
            self.assertEqual(tg.comandos(), ["/pausa", "/estado arg"])
        self.assertEqual(tg.offset, 5)

    def test_comandos_con_rechazo_queda_anotado(self):
        tg, _ = self.nuevo()
        with mock.patch.object(notificaciones.requests, "post", return_value=Resp({"ok": False}, 401)):
            self.assertEqual(tg.comandos(), [])
        self.assertEqual(tg.fallos, 1)

    def test_la_mutacion_del_filtro_de_chat_esta_registrada(self):
        import tests.mutaciones as mut
        self.assertTrue(any(m[1] == "notificaciones.py" and "chat_id" in m[2] for m in mut.MUTACIONES))


# ------------------------------------------------------------------ A2-S-009 huella con dependencias
class HuellaDependencias(ConCarpeta):
    def setUp(self):
        super().setUp()
        for f in promocion.ARCHIVOS_CODIGO + promocion.ARCHIVOS_DEPENDENCIAS:
            shutil.copy(os.path.join(RAIZ, f), os.path.join(self.dir, f))
        self.ruta = os.path.join(self.dir, "requirements-bloqueado.txt")
        with open(self.ruta, encoding="utf-8") as fh:
            self.original = fh.read()
        self.base = promocion.hash_codigo(self.dir)

    def escribir(self, texto):
        with open(self.ruta, "w", encoding="utf-8") as fh:
            fh.write(texto)

    def test_cambiar_la_version_del_sdk_cambia_la_huella(self):
        self.assertIn("hyperliquid-python-sdk==", self.original)
        self.escribir(self.original.replace("hyperliquid-python-sdk==0.24.0", "hyperliquid-python-sdk==0.25.0"))
        self.assertNotEqual(promocion.hash_codigo(self.dir), self.base)

    def test_reordenar_o_comentar_no_la_cambia(self):
        lineas = self.original.splitlines()
        self.escribir("# comentario nuevo\n" + "\r\n".join(reversed(lineas)) + "\n\n")
        self.assertEqual(promocion.hash_codigo(self.dir), self.base)

    def test_sin_el_archivo_falla_cerrado(self):
        os.remove(self.ruta)
        with self.assertRaises(promocion.ErrorHuella):
            promocion.hash_codigo(self.dir)


if __name__ == "__main__":
    unittest.main()
