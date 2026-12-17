"""Decisiones de Roberto del 17/12/2026: fases 1 y 2 del plan de simplificación (registro_desarrollo/
PLAN_SIMPLIFICACION.md, §13 y §14). La fase 1 apaga con la configuración, sin borrar código; la fase 2 deja las tres
cuentas con sus reglas prerregistradas y separadas. Sin red."""
import json
import logging
import os
import shutil
import tempfile
import unittest

import bot
import estados_estrategia as ee
from configuracion import DEFECTOS, validar

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def config_repo():
    with open(os.path.join(RAIZ, "config.json"), encoding="utf-8") as fh:
        return json.load(fh)


class Fase1Apagado(unittest.TestCase):
    def test_config_json_apaga_lo_que_dice_el_plan(self):
        c = config_repo()
        self.assertEqual(c["modo"], "simulado")
        self.assertFalse(c["liga"]["activa"])
        self.assertFalse(c["ballenas"]["activo"])
        self.assertEqual(c["ballenas"]["modo_senal"], "investigacion")
        self.assertFalse(c["ballenas"]["usar_como_veto"])
        self.assertFalse(c["estrategias"]["ballenas_1h"]["activa"])
        self.assertFalse(c["contexto_externo"]["activo"])
        self.assertFalse(c["carry"]["activa"])                    # decisión 1: pausado, sin borrar nada
        self.assertFalse(c["piramide"]["activa"])
        self.assertFalse(c["exploracion_amplia"]["activa"])
        self.assertFalse(c["cartera_funding"]["activa"])
        self.assertFalse(c["cerebro"]["decide"])
        self.assertEqual(c["cerebro"]["exploracion_simulado"], [])
        self.assertEqual(c["riesgo"]["sl_max_pct"], 8)            # decisiones 5 y 5 bis
        self.assertEqual(c["simulado"]["fuera_del_piloto"], "sombra")
        self.assertNotIn("noticias", c)                           # decisión 6: noticias e inteligencia, como estaban
        self.assertTrue(DEFECTOS["noticias"]["activa"])

    def test_solo_opera_ruptura_en_la_principal(self):
        c = validar(dict(DEFECTOS, **config_repo()), entorno={})
        operan = [k for k in ("ruptura_4h", "fuerza_4h", "momentum_4h", "retroceso_4h", "reversion_4h", "funding_4h",
                              "ballenas_1h", "ruptura_1h", "retroceso_1h", "funding_1h")
                  if ee.puede_operar(ee.estado_efectivo(c, k, "simulado"), "simulado")]
        self.assertEqual(operan, ["ruptura_4h", "momentum_4h"])           # fase 2: momentum a prueba
        for k in operan:                                          # en real, nada sin promoción
            self.assertFalse(ee.puede_operar(ee.estado_efectivo(c, k, "real"), "real"))

    def test_la_config_valida_y_no_toca_el_piloto_real(self):
        c = validar(dict(DEFECTOS, **config_repo()), entorno={})
        self.assertEqual(c["piloto_real"]["riesgo_por_operacion_pct"], 1.0)
        self.assertEqual(c["piloto_real"]["max_posiciones_abiertas"], 3)
        self.assertEqual(bot.claves_sin_efecto(c)[:1], ["aprendizaje.* (memoria por vecinos) solo mide: no cambia "
                                                        "tamaños ni veta (CP-E04, ADR-001)."])


class Fase2Estrategias(unittest.TestCase):
    def test_ruptura_v2_sale_solo_por_stop_o_tiempo(self):
        import laboratorio as L
        from senales import MODULOS
        m = MODULOS["ruptura"]
        self.assertEqual(m["version"], "2")
        self.assertEqual(m["barras_max"], 30)
        for k, v in L.SALIDA_SOLO_TIEMPO.items():                # lo mismo que midió la fase 0
            self.assertEqual(m["salida"][k], v, k)
        self.assertTrue(m["salida"]["sin_objetivo"])               # en vivo no se pone objetivo

    def test_en_vivo_mandan_los_parametros_prerregistrados(self):
        from motor import Motor
        from senales import PARAMS_FIJADOS
        from tests.comunes import config
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        ruta = os.path.join(d, "estrategia_elegida.json")
        otros = {"ruptura_4h": {"params": {"n": 40, "ema": 50, "vol_min": 0.8, "sl_atr": 1.5}, "barras_max": 7,
                                "version": "2", "salida": {"tp1_r": 1.0}},
                 "momentum_4h": {"params": {"lookback": 126, "rebalanceo": 84, "umbral_atr": 4.0, "eficiencia_min": 0.1,
                                            "sl_atr": 4.0}, "barras_max": 83, "version": "2", "salida": {"tp1_r": 2.0}}}
        with open(ruta, "w", encoding="utf-8") as fh:
            json.dump({"resultados": otros}, fh)
        m = Motor(config(), logging.getLogger("prueba"), ruta)
        por = {e["clave"]: e for e in m.estrategias}
        for clave in ("ruptura_4h", "momentum_4h"):
            for k, v in PARAMS_FIJADOS[clave].items():
                self.assertEqual(por[clave]["params"][k], v, (clave, k))
            self.assertTrue(por[clave]["params_fijados"])
        self.assertEqual(por["ruptura_4h"]["barras_max"], 30)
        self.assertEqual(por["momentum_4h"]["barras_max"], 41)          # rebalanceo 42 − 1
        self.assertEqual(por["ruptura_4h"]["salida"]["tp1_r"], 1000.0)  # la salida del laboratorio no la pisa
        self.assertEqual(por["momentum_4h"]["salida"]["tp1_r"], 98)     # momentum conserva la salida de su v2

    def test_momentum_reabierta_a_medio_riesgo_y_fuerza_fuera(self):
        c = validar(dict(DEFECTOS, **config_repo()), entorno={})
        self.assertNotIn("momentum_4h", ee.ARCHIVADAS)
        self.assertIn("fuerza_4h", ee.ARCHIVADAS)
        self.assertEqual(ee.estado_efectivo(c, "fuerza_4h", "simulado"), ee.RECHAZADO)
        self.assertEqual(c["estados_estrategia"]["riesgo_max_pct"], {"momentum_4h": 0.5})
        self.assertEqual(c["riesgo"]["sl_max_pct"], 8)
        self.assertEqual(c["filtros_entrada"]["regimen_btc"]["excluir_estrategias"], [])     # régimen para las dos

    def test_riesgo_max_pct_se_valida(self):
        from configuracion import ErrorConfig
        for malo in ({"momentum_4h": 0}, {"momentum_4h": 9}, {"momentum_4h": "0,5"}, ["momentum_4h"]):
            c = dict(DEFECTOS, **config_repo())
            c["estados_estrategia"] = dict(c["estados_estrategia"], riesgo_max_pct=malo)
            with self.assertRaises(ErrorConfig, msg=repr(malo)):
                validar(c, entorno={})


class Fase2Agresiva(unittest.TestCase):
    def test_v7_dos_lados_con_stop_minimo(self):
        from agresiva import cuenta, logica
        c = logica.cfg()
        self.assertEqual(c["reglas"], ["ruptura_15m"])
        self.assertEqual(c["excluir_regla_lado"], [])
        self.assertEqual(c["reglas_archivadas"], {})
        self.assertEqual(c["stop_min_operar_pct"], 2.0)
        self.assertEqual(c["riesgo_pct"], 5.0)
        self.assertEqual(cuenta.VERSION, 7)
        d = cuenta.estado_nuevo(0, 232.0)
        d["version"] = 6
        nuevos = cuenta.migrar_estado(d, 1.0)
        self.assertEqual([x["version"] for x in nuevos], [7])
        self.assertEqual(d["version"], 7)


class Fase2CuentasSeparadas(unittest.TestCase):
    """Las tres cuentas operan a la vez y por separado: un fallo o una pausa de una no para a las otras."""

    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d, ignore_errors=True)
        with open(os.path.join(self.d, "config.json"), "w", encoding="utf-8") as fh:
            json.dump({"modo": "simulado"}, fh)

    def test_la_agresiva_ya_no_lleva_dentro_el_tmi(self):
        import agresiva.motor as AM
        with open(AM.__file__, encoding="utf-8") as fh:
            fuente = fh.read()
        self.assertNotIn("MotorTMI", fuente)
        self.assertNotIn("agresiva.tmi", fuente)
        self.assertFalse(hasattr(AM.MotorAgresiva, "_tmi"))

    def test_el_tmi_sigue_con_la_agresiva_apagada_y_rota(self):
        """Con agresiva_config.json activo=false (y aunque la agresiva no pudiera ni arrancar), el TMI da su pasada."""
        from agresiva.tmi import motor as TM
        with open(os.path.join(self.d, "agresiva_config.json"), "w", encoding="utf-8") as fh:
            json.dump({"activo": False, "tmi": {"activo": True}}, fh)
        with open(os.path.join(self.d, "papel_agresiva.json"), "w", encoding="utf-8") as fh:
            fh.write("{roto")                                            # la cuenta de la agresiva, ilegible
        llamadas = []

        class Resp:
            status_code = 200

            def __init__(self, datos):
                self.datos = datos

            def json(self):
                return self.datos

        def post(url, json=None, timeout=None):
            llamadas.append(json["type"])
            assert json["type"] in ("metaAndAssetCtxs", "candleSnapshot", "fundingHistory"), json["type"]
            if json["type"] == "metaAndAssetCtxs":
                return Resp([{"universe": [{"name": "BTC", "szDecimals": 5, "maxLeverage": 40}]},
                             [{"markPx": "90000", "funding": "0.00001", "dayNtlVlm": "900000000"}]])
            return Resp([])

        p = TM.ProcesoTMI(self.d, post=post, reloj=lambda: 1_797_000_000.0, esperar=lambda s: None)
        out = p.pasada()
        self.assertEqual(out["estado"], "activo")
        self.assertEqual(p.universo, ["BTC"])
        self.assertIn("metaAndAssetCtxs", llamadas)
        self.assertTrue(os.path.exists(os.path.join(self.d, "tmi_estado.json")))

    def test_el_tmi_apagado_no_consulta_nada_y_fuera_de_simulado_se_para(self):
        from agresiva.tmi import motor as TM

        def post(*a, **k):
            raise AssertionError("no debía consultar la API")

        with open(os.path.join(self.d, "agresiva_config.json"), "w", encoding="utf-8") as fh:
            json.dump({"tmi": {"activo": False}}, fh)
        self.assertEqual(TM.ProcesoTMI(self.d, post=post).pasada()["estado"], "apagado")
        os.remove(os.path.join(self.d, "agresiva_config.json"))
        with open(os.path.join(self.d, "config.json"), "w", encoding="utf-8") as fh:
            json.dump({"modo": "real"}, fh)
        self.assertEqual(TM.ProcesoTMI(self.d, post=post).pasada()["estado"], "parado")

    def test_la_agresiva_sigue_si_el_tmi_esta_roto(self):
        """papel_tmi.json ilegible no afecta a la agresiva: ya no lo abre."""
        import agresiva.motor as AM
        with open(os.path.join(self.d, "papel_tmi.json"), "w", encoding="utf-8") as fh:
            fh.write("{roto")
        with open(os.path.join(self.d, "agresiva_config.json"), "w", encoding="utf-8") as fh:
            json.dump({"activo": False}, fh)
        m = AM.MotorAgresiva(self.d, post=lambda *a, **k: None, reloj=lambda: 1_797_000_000.0, esperar=lambda s: None)
        self.assertEqual(m.pasada()["estado"], "apagado")

    def test_cada_cuenta_tiene_su_vigilante_y_su_servicio(self):
        dep = os.path.join(RAIZ, "despliegue")
        with open(os.path.join(dep, "vigilar_tmi.ps1"), encoding="utf-8") as fh:
            self.assertIn("-m agresiva.tmi.motor", fh.read())
        with open(os.path.join(dep, "bot-ballenas-tmi.service"), encoding="utf-8") as fh:
            self.assertIn("-m agresiva.tmi.motor", fh.read())
        with open(os.path.join(dep, "iniciar_windows.ps1"), encoding="utf-8") as fh:
            lanzador = fh.read()
        self.assertIn("vigilar_tmi.ps1", lanzador)
        self.assertIn("vigilar_agresiva.ps1", lanzador)
        for f in ("instalar_vps.sh", "actualizar_vps.sh", "restaurar.sh"):
            with open(os.path.join(dep, f), encoding="utf-8") as fh:
                self.assertIn("bot-ballenas-tmi", fh.read(), f)


class Fase2Prerregistros(unittest.TestCase):
    T0 = 1_797_552_000.0                                              # 18/12/2026 00:00 UTC

    def ops(self, rs, desde=None):
        t = desde or self.T0
        return [{"t": t + i * 86400, "cierre_ts": t + i * 86400 + 3600, "r": r} for i, r in enumerate(rs)]

    def test_registrados_los_cuatro_con_lo_aprobado(self):
        import preregistro as pr
        P = pr.PRERREGISTROS_VIVOS
        self.assertEqual(set(P), {"ruptura_4h_v2", "momentum_4h_v3", "agresiva_v7", "tmi_original"})
        self.assertEqual(pr.registro_ts(P["ruptura_4h_v2"]), int(self.T0))
        self.assertEqual([P[k]["muestra"] for k in sorted(P)], [200, 300, 300, 150])
        self.assertEqual(P["ruptura_4h_v2"]["cortacircuitos_r"], -0.01)
        self.assertEqual(P["momentum_4h_v3"]["cortacircuitos_r"], -0.15)
        self.assertEqual(P["agresiva_v7"]["cortacircuitos_r"], -0.15)
        self.assertEqual(P["agresiva_v7"]["min_dias"], 30)
        self.assertIsNone(P["tmi_original"]["cortacircuitos_r"])
        from senales import MODULOS, PARAMS_FIJADOS
        self.assertEqual(P["ruptura_4h_v2"]["definicion"]["params"], PARAMS_FIJADOS["ruptura_4h"])
        self.assertEqual(P["momentum_4h_v3"]["definicion"]["params"], PARAMS_FIJADOS["momentum_4h"])
        self.assertEqual(P["ruptura_4h_v2"]["version"], MODULOS["ruptura"]["version"])
        self.assertEqual(P["momentum_4h_v3"]["version"], MODULOS["momentum"]["version"])
        # La huella es estable: cambiar la definición sería otra hipótesis.
        self.assertEqual(pr.huella_vivo("ruptura_4h_v2"), pr.huella(P["ruptura_4h_v2"]))

    def test_acumulando_no_ensena_el_resultado_y_lo_anterior_no_cuenta(self):
        import preregistro as pr
        antes = self.ops([5.0] * 10, desde=self.T0 - 30 * 86400)
        e = pr.estado_vivo("ruptura_4h_v2", antes + self.ops([1.0] * 10), self.T0 + 20 * 86400)
        self.assertEqual(e["estado"], "acumulando")
        self.assertEqual(e["n"], 10)
        self.assertNotIn("r_medio", e)

    def test_cortacircuitos_salta_y_se_queda(self):
        import preregistro as pr
        malas = [-1.0] * 30
        e = pr.estado_vivo("momentum_4h_v3", self.ops(malas), self.T0 + 40 * 86400)
        self.assertEqual(e["estado"], "cortacircuitos")
        self.assertEqual(e["en_operacion"], 30)
        e = pr.estado_vivo("momentum_4h_v3", self.ops(malas + [5.0] * 40), self.T0 + 90 * 86400)
        self.assertEqual(e["estado"], "cortacircuitos")                # ir bien después no lo deshace
        self.assertIsNone(pr.cortacircuitos_principal([], "momentum_4h", self.T0))
        regs = [{"tipo": "real", "modulo": "momentum_4h", "version": "2", "ts": o["t"], "cierre_ts": o["cierre_ts"],
                 "resultado_r": o["r"]} for o in self.ops(malas)]
        self.assertIn("momentum_4h_v3", pr.cortacircuitos_principal(regs, "momentum_4h", self.T0))
        regs_v1 = [dict(r, modulo="ruptura_4h", version="1") for r in regs]            # la v1 no cuenta para la v2
        self.assertIsNone(pr.cortacircuitos_principal(regs_v1, "ruptura_4h", self.T0))

    def test_revision_y_veredicto(self):
        import preregistro as pr
        e = pr.estado_vivo("tmi_original", self.ops([0.1] * 60), self.T0 + 61 * 86400)
        self.assertEqual(e["estado"], "revision")
        self.assertAlmostEqual(e["r_medio"], 0.1)
        rs = [1.0, -0.5] * 75                                           # 150 operaciones a +0,25 R
        e = pr.estado_vivo("tmi_original", self.ops(rs), self.T0 + 200 * 86400)
        self.assertEqual(e["estado"], "incompleto")                     # sin costes al doble no hay «funciona»
        e = pr.estado_vivo("tmi_original", self.ops(rs), self.T0 + 200 * 86400, estres_r=[r - 0.05 for r in rs])
        self.assertEqual(e["estado"], "funciona")
        e = pr.estado_vivo("tmi_original", self.ops([-r for r in rs]), self.T0 + 200 * 86400)
        self.assertIn(e["estado"], ("no_funciona", "cortacircuitos"))
        # la agresiva exige además 30 días distintos
        mismas = [{"t": self.T0 + i * 60, "cierre_ts": self.T0 + i * 60 + 30, "r": 0.2} for i in range(200)]
        self.assertEqual(pr.estado_vivo("agresiva_v7", mismas, self.T0 + 86400)["estado"], "revision")


if __name__ == "__main__":
    unittest.main()
