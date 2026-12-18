"""Simplificación, fase 3 (18/12/2026, decisión de Roberto): riesgo simple en simulado.

En simulado/shadow, con riesgo.reglas_simples, una entrada pasa solo las 7 reglas de riesgo.REGLAS_SIMPLES y la regla
de la estrategia. Funding en contra, volatilidad extrema, avance desde la señal, enfriamiento, costes frente al riesgo,
exposición (misma dirección, por mercado, bruta, neta y beta), correlación, salto conjunto, parada experimental y los
factores de capital dejan de decidir. En real nada cambia.
"""
import json
import os
import time
import unittest
from unittest import mock

import configuracion as conf
import riesgo
from tests.comunes import config
from tests.test_bot import BotShadowYSimulado

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _decisiones(ledger):
    return [e for e in ledger.leer()[0] if e["tipo"] == "decision"]


class Fase3Bot(BotShadowYSimulado):
    """Reutiliza el montaje de BotShadowYSimulado (load_tests solo carga las pruebas de esta clase)."""

    def preparado(self, simple):
        # Cada llamada en su propia carpeta (estado, papel y ledger nuevos).
        import tempfile
        self.dir = tempfile.mkdtemp(prefix="fase3_", dir=self._raiz_fase3())
        from tests.test_bot import preparar_rutas
        preparar_rutas(self.bot, self.dir)
        b, ledger = self.nuevo("simulado")
        b.c["riesgo"]["reglas_simples"] = simple
        b.leer_precios()
        b.conciliacion_ok = b.conciliacion_inicial()
        b.c["ordenes"]["entrada_limite"] = False
        return b, ledger

    def _raiz_fase3(self):
        if not getattr(self, "_raiz", None):
            self._raiz = self.dir
        return self._raiz

    def muros(self, b):
        """Una señal que hoy pararían los muros del §5.3: funding en contra, avance desde la señal, enfriamiento,
        factor de vigilancia y parada experimental."""
        b.motor.funding_contra_vivo = lambda *a, **k: 1.0          # 1 %/h en contra
        b.estado["enfriamiento"]["ETH"] = time.time() + 3600
        b.estado["factor_estrategia"] = {"ruptura_4h": 0.5}
        b._parada_experimental = lambda eq: {"activa": True, "motivos": {"x": "prueba"}, "reconocidos": set()}
        cand = self.candidata()
        cand["precio_senal"] = 4000.0 * (1 - 0.015)                # el precio ya avanzó 0,75 R (stop 2 %)
        return cand

    def test_simple_quita_los_muros_y_el_riesgo_es_fijo(self):
        b, ledger = self.preparado(simple=True)
        b.procesar_candidatas([self.muros(b)])
        dec = _decisiones(ledger)[-1]
        self.assertTrue(dec["aprobada"], dec["motivos"])
        self.assertTrue(dec["reglas_simples"])
        self.assertIsNone(dec["regla"])
        self.assertEqual(dec["plan"]["factor"], 1.0)               # regla 1: riesgo fijo, sin factores
        self.assertIn("ETH", b.estado["posiciones"])
        self.assertEqual(b.bloqueos, [])                            # la parada experimental no se publica

    def test_sin_reglas_simples_los_muros_siguen(self):
        b, ledger = self.preparado(simple=False)
        b.procesar_candidatas([self.muros(b)])
        dec = _decisiones(ledger)[-1]
        self.assertFalse(dec["aprobada"])
        self.assertFalse(dec["reglas_simples"])
        texto = " ".join(dec["motivos"])
        self.assertTrue("parada experimental" in texto or "funding" in texto or "avanzó" in texto, texto)

    def test_cada_muro_por_separado_ya_no_para(self):
        casos = {
            "funding": lambda b, c: setattr(b.motor, "funding_contra_vivo", lambda *a, **k: 1.0),
            "avance": lambda b, c: c.update(precio_senal=4000.0 * (1 - 0.015)),
            "enfriamiento": lambda b, c: b.estado["enfriamiento"].update(ETH=time.time() + 3600),
            "parada": lambda b, c: setattr(b, "_parada_experimental",
                                           lambda eq: {"activa": True, "motivos": {"x": "prueba"}}),
        }
        for nombre, poner in casos.items():
            for simple in (True, False):
                with self.subTest(muro=nombre, simple=simple):
                    b, ledger = self.preparado(simple)
                    cand = self.candidata()
                    poner(b, cand)
                    b.procesar_candidatas([cand])
                    self.assertEqual(_decisiones(ledger)[-1]["aprobada"], simple, _decisiones(ledger)[-1]["motivos"])

    def test_la_regla_que_para_queda_en_la_decision(self):
        b, ledger = self.preparado(simple=True)
        cand = dict(self.candidata(), sl_pct=30.0)                  # stop fuera de límites
        b.procesar_candidatas([cand])
        dec = _decisiones(ledger)[-1]
        self.assertFalse(dec["aprobada"])
        self.assertEqual(dec["regla"], 5, dec["motivos"])
        # ledger.operaciones conserva la regla para la portada
        ops = ledger.operaciones()[0]
        op = next(o for o in ops.values() if o.get("estado") == "rechazada")
        self.assertEqual(op["decision"]["regla"], 5)

    def test_sigue_una_por_moneda_y_maximo_de_posiciones(self):
        b, ledger = self.preparado(simple=True)
        b.c["riesgo"]["max_posiciones_abiertas"] = 1
        b.procesar_candidatas([self.candidata()])
        b.procesar_candidatas([self.candidata()])
        self.assertEqual(_decisiones(ledger)[-1]["regla"], 4, _decisiones(ledger)[-1]["motivos"])
        b.procesar_candidatas([self.candidata("BTC", 100_000.0)])
        dec = _decisiones(ledger)[-1]
        self.assertFalse(dec["aprobada"])
        self.assertEqual(dec["regla"], 2, dec["motivos"])

    def test_en_real_nunca_hay_reglas_simples(self):
        b, _ = self.preparado(simple=True)
        self.assertTrue(b._reglas_simples())
        b.modo = "real"
        self.assertFalse(b._reglas_simples())
        b.modo = "shadow"
        self.assertTrue(b._reglas_simples())


class RiesgoSimple(unittest.TestCase):
    def setUp(self):
        self.c = config()
        self.r = dict(self.c["riesgo"], max_posiciones_abiertas=3, riesgo_abierto_max_pct=3.0, max_mismo_lado=1,
                      exposicion_max_mercado_pct=1, exposicion_bruta_max_pct=1, exposicion_neta_max_pct=1,
                      exposicion_beta_btc_max_pct=1)
        self.abierta = {"moneda": "BTC", "lado": "L", "notional": 500.0, "riesgo_usd": 2.0}
        self.nueva = {"moneda": "ETH", "lado": "L", "notional": 500.0, "riesgo_usd": 2.0}

    def test_agregados_simples_solo_posiciones_y_riesgo_abierto(self):
        completo = riesgo.comprobar_agregados(self.nueva, [self.abierta], [], 230.0, self.c, self.r, {"BTC": 1, "ETH": 1})
        self.assertTrue(any("misma dirección" in m for m in completo))
        self.assertTrue(any("exposición" in m for m in completo))
        self.assertEqual(riesgo.comprobar_agregados(self.nueva, [self.abierta], [], 230.0, self.c, self.r,
                                                    {"BTC": 1, "ETH": 1}, simple=True), [])
        lleno = riesgo.comprobar_agregados(self.nueva, [self.abierta] * 3, [], 230.0, self.c, self.r, simple=True)
        self.assertTrue(any("máximo de posiciones" in m for m in lleno))
        mucho = riesgo.comprobar_agregados(dict(self.nueva, riesgo_usd=6.0), [self.abierta], [], 230.0, self.c,
                                           self.r, simple=True)
        self.assertTrue(any("riesgo abierto total" in m for m in mucho))
        sin_riesgo = dict(self.abierta)
        sin_riesgo.pop("riesgo_usd")
        self.assertTrue(any("riesgo desconocido" in m for m in riesgo.comprobar_agregados(
            self.nueva, [sin_riesgo], [], 230.0, self.c, self.r, simple=True)))

    def test_bloqueos_simples_solo_frenos_de_perdida(self):
        r = dict(self.c["riesgo"], perdida_diaria_max_pct=3, perdida_semanal_max_pct=6, drawdown_max_pct=20,
                 max_operaciones_dia=1)
        estado = {"saldo_inicio_dia": 100.0, "saldo_inicio_semana": 100.0, "saldo_maximo": 100.0, "ops_hoy": 5,
                  "pausa_hasta": 10 ** 12}
        self.assertTrue(riesgo.bloqueos_duros(estado, 99.0, self.c, r, ahora=1.0))
        self.assertEqual(riesgo.bloqueos_duros(estado, 99.0, self.c, r, ahora=1.0, simple=True), [])
        for eq, texto in ((96.9, "pérdida del día"), (93.9, "pérdida de la semana")):
            self.assertTrue(any(texto in m for m in riesgo.bloqueos_duros(estado, eq, self.c, r, 1.0, simple=True)))
        caida = dict(estado, saldo_maximo=125.0)
        self.assertTrue(any("caída desde el máximo" in m
                            for m in riesgo.bloqueos_duros(caida, 99.0, self.c, r, 1.0, simple=True)))

    def test_regla_de(self):
        casos = {
            "stop 30.00% fuera de límites (0.25–8%)": 5,
            "entradas bloqueadas: posiciones del bot sin stop verificado: ETH": 5,
            "entradas bloqueadas: pérdida del día -3.2% (límite −3%)": 6,
            "entradas bloqueadas: pausa manual": 6,
            "ya hay una posición en esa moneda": 4,
            "máximo de posiciones abiertas (3)": 2,
            "riesgo abierto total 3.4% > 3.0%": 3,
            "horquilla 0.300% demasiado ancha": 7,
            "liquidez insuficiente: 100 USD en el libro": 7,
            "entradas bloqueadas: datos de precios obsoletos o no disponibles": 7,
            "contra el régimen de BTC (alcista frente a su media de 200 velas)": 0,
            "ETH no está en los mercados del piloto: en simulado solo se opera donde operará el real": 0,
            "tamaño mínimo excede riesgo": 1,
            "algo que no encaja": None,
        }
        for motivo, n in casos.items():
            self.assertEqual(riesgo.regla_de(motivo), n, motivo)
        self.assertEqual(sorted(riesgo.REGLAS_SIMPLES), list(range(8)))


class ConfigYLaboratorio(unittest.TestCase):
    def test_defecto_apagado_y_validacion(self):
        self.assertIs(conf.DEFECTOS["riesgo"]["reglas_simples"], False)
        c = config()
        c["riesgo"]["reglas_simples"] = "si"
        with self.assertRaises(conf.ErrorConfig):
            conf.validar(c, entorno={})

    def test_config_json_de_la_fase3(self):
        with open(os.path.join(AQUI, "config.json"), encoding="utf-8") as fh:
            r = json.load(fh)["riesgo"]
        self.assertIs(r["reglas_simples"], True)
        self.assertEqual((r["perdida_diaria_max_pct"], r["perdida_semanal_max_pct"], r["drawdown_max_pct"]),
                         (3, 6, 20))

    def test_filtro_de_produccion_del_laboratorio_sigue_al_bot(self):
        import laboratorio
        normal = laboratorio.FiltroProduccion(config(), "ruptura_4h")
        self.assertIsNotNone(normal.funding_max)
        simple = laboratorio.FiltroProduccion(config(riesgo__reglas_simples=True), "ruptura_4h")
        self.assertIsNone(simple.funding_max)
        self.assertFalse(simple.vol_max)
        self.assertEqual(simple.regimen, normal.regimen)           # el régimen es regla de la estrategia: sigue


class PortadaDiceLaRegla(unittest.TestCase):
    def test_por_que_no_opera_antepone_la_regla(self):
        import panel
        ahora = time.time()
        ops = {"a": {"origen": "simulado", "estado": "rechazada", "abierta_ts": None,
                     "eventos": [{"ts": ahora - 60}],
                     "decision": {"motivos": ["máximo de posiciones abiertas (3)"], "regla": 2}},
               "b": {"origen": "simulado", "estado": "rechazada", "abierta_ts": None,
                     "eventos": [{"ts": ahora - 60}],
                     "decision": {"motivos": ["horquilla 0.300% demasiado ancha"]}}}
        with mock.patch.object(panel, "a_epoch", side_effect=lambda x: x):
            out = panel.por_que_no_opera("simulado", ops, ahora=ahora)
        frases = [f for f, _ in out["ventanas"]["24h"]["motivos"]]
        self.assertTrue(any(f.startswith("regla 2 · ") for f in frases), frases)
        self.assertIn("horquilla demasiado ancha", frases)


def load_tests(loader, tests, pattern):
    """Solo las pruebas de este archivo (Fase3Bot hereda el montaje de BotShadowYSimulado, no sus pruebas)."""
    suite = unittest.TestSuite()
    for clase in (Fase3Bot, RiesgoSimple, ConfigYLaboratorio, PortadaDiceLaRegla):
        for nombre in sorted(n for n in vars(clase) if n.startswith("test_")):
            suite.addTest(clase(nombre))
    return suite


if __name__ == "__main__":
    unittest.main()
