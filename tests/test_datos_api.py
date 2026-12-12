"""F4-04 (A2-S-016): datos.py (antes al 38 %): caché, reintentos, paginación y universo. Sin red: requests.post falso."""

import json
import os
import time
import unittest
from unittest import mock

import datos
import requests
from tests.comunes import ConCarpeta


class Resp:
    def __init__(self, cuerpo, codigo=200):
        self.cuerpo, self.status_code = cuerpo, codigo

    def json(self):
        return self.cuerpo

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code}")


class Base(ConCarpeta):
    def setUp(self):
        super().setUp()
        self.cache = os.path.join(self.dir, "cache")
        for p in (mock.patch.object(datos, "DIR_CACHE", self.cache), mock.patch.object(datos.time, "sleep"),
                  mock.patch("limitador.COMPARTIDO", None)):
            p.start()
            self.addCleanup(p.stop)
        self.api = datos.Api(presupuesto=10_000)

    def con(self, *respuestas):
        p = mock.patch.object(datos.requests, "post", side_effect=list(respuestas))
        m = p.start()
        self.addCleanup(p.stop)
        return m


class Api(Base):
    def test_cache_en_disco(self):
        post = self.con(Resp([1, 2, 3]))
        self.assertEqual(self.api.post({"type": "x"}), [1, 2, 3])
        self.assertEqual(self.api.post({"type": "x"}), [1, 2, 3])          # de la caché
        self.assertEqual(post.call_count, 1)
        sin = datos.Api(usar_cache=False, presupuesto=10_000)
        self.con(Resp([4]))
        self.assertEqual(sin.post({"type": "x"}), [4])

    def test_429_y_error_de_red_reintentan(self):
        post = self.con(Resp({}, 429), requests.ConnectionError("corte"), Resp({"ok": 1}))
        self.assertEqual(self.api.post({"type": "y"}, cache=False), {"ok": 1})
        self.assertEqual(post.call_count, 3)
        self.assertFalse(os.listdir(self.cache))                            # cache=False: no se guarda

    def test_cinco_errores_de_red_lanzan(self):
        self.con(*[requests.ConnectionError("corte")] * 5)
        with self.assertRaises(requests.ConnectionError):
            self.api.post({"type": "z"})

    def test_cinco_429_acaban_en_error(self):
        self.con(*[Resp({}, 429)] * 5)
        with self.assertRaises(RuntimeError):
            self.api.post({"type": "z"})

    def test_limpiar_cache_borra_lo_viejo(self):
        viejo, nuevo = os.path.join(self.cache, "viejo.json"), os.path.join(self.cache, "nuevo.json")
        for r in (viejo, nuevo):
            with open(r, "w") as fh:
                fh.write("[]")
        os.utime(viejo, (time.time() - 10 * 86400,) * 2)
        datos.Api.limpiar_cache(7)
        self.assertFalse(os.path.exists(viejo))
        self.assertTrue(os.path.exists(nuevo))

    def test_presupuesto(self):
        with mock.patch.object(datos, "AQUI", self.dir):
            self.assertEqual(datos.presupuesto_por_defecto(), 1000)
            with open(os.path.join(self.dir, "bot.lock.info"), "w") as fh:
                fh.write("{}")
            self.assertLess(datos.presupuesto_por_defecto(), 1000)
            self.assertGreaterEqual(datos.presupuesto_por_defecto(), 100)

    def test_esperar_respeta_el_presupuesto(self):
        api = datos.Api(presupuesto=50)
        api.historial = [(time.time() - 61, 50)]                            # ya fuera de la ventana
        api._esperar(40)
        self.assertEqual(len(api.historial), 1)

    def test_limitador_compartido(self):
        lim = mock.Mock()
        self.api.compartido = lim
        self.con(Resp([{"t": 1}] * 600))
        self.api.post({"type": "candleSnapshot", "req": {}}, cache=False)
        lim.reservar.assert_called_once()


class Descargas(Base):
    def test_fills_paginados_sin_duplicar(self):
        lote1 = [{"tid": i, "time": 1000 + i, "oid": i} for i in range(3)]
        lote2 = [{"tid": 2, "time": 1002, "oid": 2}, {"tid": 3, "time": 1003, "oid": 3}]
        self.con(Resp(lote1), Resp(lote2), Resp(lote2))
        r = datos.descargar_fills(self.api, "0xballena", 1000, 2000)
        self.assertEqual([f["tid"] for f in r], [0, 1, 2, 3])

    def test_velas_ordenadas(self):
        self.con(Resp([{"t": 3}, {"t": 1}, {"t": 2}]))
        self.assertEqual([v["t"] for v in datos.descargar_velas(self.api, "BTC", "1h", 0, 10)], [1, 2, 3])

    def test_funding_paginado(self):
        pagina = [{"time": i, "fundingRate": "0.0001"} for i in range(500)]
        resto = [{"time": 500 + i, "fundingRate": "0.0001"} for i in range(10)]
        self.con(Resp(pagina), Resp(resto))
        r = datos.descargar_funding(self.api, "BTC", 0, 10_000)
        self.assertEqual(len(r), 510)
        self.con(Resp([]))
        self.assertEqual(datos.descargar_funding(self.api, "BTC", 0, 10), [])

    def test_funding_cacheado_solo_pide_lo_que_falta(self):
        h = 3600_000
        guardado = [{"time": 10 * h + i * h} for i in range(5)]               # 10 h … 14 h
        with open(os.path.join(self.cache, "funding_BTC.json"), "w") as fh:
            json.dump(guardado, fh)
        antes = [{"time": 5 * h}]
        despues = [{"time": 20 * h}]
        post = self.con(Resp(antes), Resp(despues))
        r = datos.descargar_funding_cacheado(self.api, "BTC", 0, 30 * h)
        self.assertEqual([x["time"] // h for x in r], [5, 10, 11, 12, 13, 14, 20])
        self.assertEqual(post.call_count, 2)
        with open(os.path.join(self.cache, "funding_BTC.json")) as fh:
            self.assertEqual(len(json.load(fh)), 7)
        self.con(Resp([{"time": 3}]))
        self.assertEqual(datos.descargar_funding_cacheado(self.api, "ETH", 0, 10), [{"time": 3}])

    def test_universo_sin_retiradas_y_por_volumen(self):
        meta = {"universe": [{"name": "A", "maxLeverage": 5, "szDecimals": 2}, {"name": "B", "isDelisted": True},
                             {"name": "C"}]}
        ctxs = [{"dayNtlVlm": "10"}, {"dayNtlVlm": "999"}, {"dayNtlVlm": "50"}]
        self.con(Resp([meta, ctxs]))
        r = datos.descargar_universo(self.api)
        self.assertEqual([x["moneda"] for x in r], ["C", "A"])
        self.assertEqual(r[1]["max_apalancamiento"], 5)


if __name__ == "__main__":
    unittest.main()
