"""F2-06 (auditoría integral de diciembre): agresiva y TMI.

- A1-G-111 / A1-G-102: la liquidación nunca antes del stop (agresiva y cuenta del TMI);
- A2-S-011: un corte de red o una respuesta rota son ErrorApi (no tumban la pasada);
- A1-G-107: controles (lado contrario y moneda al azar) con el mismo stop, y su comparación en el panel;
- A1-G-103: caída máxima de la capa B por etapa (≤ 100 %);
- A1-G-104: R:R con el objetivo del indicador y niveles antes de 1R;
- A1-G-106 / A1-G-110: historia con el universo de Hyperliquid y sin techo de stop;
- A1-G-109: cada versión de reglas juzgada solo con datos posteriores;
- A1-G-115: medida de la divergencia del TMI con historia completa y cortada.
Sin red."""

import json
import os
import tempfile
import unittest
from unittest import mock

import requests

from agresiva import historia as H
from agresiva import logica as L
from agresiva import motor as M
from agresiva.cuenta import Cuenta, estado_nuevo
from agresiva.tmi import analista as AN
from agresiva.tmi import divergencia as DV
from agresiva.tmi import ejecucion as EJ
from agresiva.tmi import historia as TH
from tests import test_agresiva as TA

Q = L.QUINCE_MIN_MS
DIA = 86_400_000


class LiquidacionMasAllaDelStop(unittest.TestCase):
    """A1-G-111: con 20x y un stop del 2,6–3 % la liquidación (≈ 2,56 %) llegaba ANTES que el stop."""

    def test_apal_con_stop_deja_la_liquidacion_mas_lejos(self):
        for apal_max in (3, 5, 10, 20, 25, 40, 50):
            for stop in (0.8, 1.5, 2.0, 2.6, 3.0, 4.5):
                for lado in (1, -1):
                    a = L.apal_con_stop(20, apal_max, stop, lado)
                    self.assertGreaterEqual(a, 1)
                    if a > 1:
                        self.assertGreater(L.distancia_liquidacion_pct(a, apal_max, lado), stop * L.LIQ_MARGEN_STOP,
                                           (apal_max, stop, lado, a))
                        liq = L.precio_liquidacion(lado, 100.0, a, apal_max)
                        stop_px = 100.0 * (1 - lado * stop / 100)
                        self.assertGreater(lado * (stop_px - liq), 0, "la liquidación tiene que quedar más allá del stop")

    def test_tamano_agresiva_con_20x_y_stop_del_3(self):
        c = L.cfg()
        t = L.tamano_agresiva(232, 232, 0, 10.0, 3.0, 2, 20, [], c, lado=1)    # moneda de 20x máximo: liq. a ≈ 2,56 %
        self.assertTrue(t["ok"])
        self.assertLess(t["apal"], 20)                          # antes se quedaba en 20x
        self.assertGreater(L.distancia_liquidacion_pct(t["apal"], 20, 1), 3.0)
        self.assertAlmostEqual(t["riesgo_pct"], 5.0, delta=0.05)  # el riesgo no cambia: solo el margen

    def test_tmi_usa_el_mantenimiento(self):
        """A1-G-102: antes 0,8/apal sin mantenimiento; con 10x y un stop del 7 % la liquidación caía dentro del stop."""
        cu = EJ.CuentaTMI(EJ.estado_nuevo(1_800_000_000_000, 232.0))
        for lado in (1, -1):
            tam = cu._tamano(100.0, 7.0, {"apal_max": 10, "sz_dec": 3}, {}, lado=lado)
            self.assertTrue(tam["ok"], tam)
            self.assertGreater(L.distancia_liquidacion_pct(tam["apal"], 10, lado), 7.0 * L.LIQ_MARGEN_STOP)


class RedRota(unittest.TestCase):
    """A2-S-011."""

    def test_timeout_es_error_api(self):
        def post(*a, **k):
            raise requests.Timeout("lento")
        with self.assertRaises(M.ErrorApi):
            M._info({"type": "metaAndAssetCtxs"}, post)

    def test_respuesta_no_json_es_error_api(self):
        class R:
            status_code = 200

            def json(self):
                raise ValueError("no es JSON")
        with self.assertRaises(M.ErrorApi):
            M._info({"type": "metaAndAssetCtxs"}, lambda *a, **k: R())

    def test_binance_cortada_es_error_api(self):
        def get(*a, **k):
            raise requests.ConnectionError("sin red")
        with self.assertRaises(M.ErrorApi):
            M.velas_binance_1m("BTCUSDT", 0, 60_000 * 10, get)


class Controles(unittest.TestCase):
    """A1-G-107: dos piernas de control por señal operable, con el MISMO stop en %."""

    def setUp(self):
        self.c = L.cfg()
        self.cuenta = Cuenta(estado_nuevo(1_800_000_000.0, 232.0), self.c)
        self.det = {"regla": "ruptura_15m", "lado": 1, "precio": 100.0, "atr": 1.0, "t": 10 * Q, "stop_pct": 2.5,
                    "pasa_filtros": True, "filtro": None}

    def test_contrario_con_el_lado_opuesto_y_el_mismo_stop(self):
        base = self.cuenta.abrir_referencia("BTC", self.det, 11 * Q)
        ctr = self.cuenta.abrir_referencia("BTC", self.det, 11 * Q, control="contrario", base=base)
        self.assertTrue(ctr["id"].startswith("CTR-"))
        self.assertEqual(ctr["lado"], -1)
        self.assertEqual((ctr["control"], ctr["base_id"]), ("contrario", base["id"]))
        self.assertEqual(ctr["stop_pct"], base["stop_pct"])
        p = ctr["p"]
        self.assertAlmostEqual(abs(p["stop"] - p["entrada"]) / p["entrada"] * 100, base["stop_pct"], places=6)
        self.assertGreater(p["stop"], p["entrada"])              # corto: stop por encima

    def test_azar_en_otra_moneda_con_el_mismo_lado(self):
        base = self.cuenta.abrir_referencia("BTC", self.det, 11 * Q)
        det = dict(self.det, precio=3.0)
        aza = self.cuenta.abrir_referencia("ETH", det, 11 * Q, control="azar", base=base)
        self.assertTrue(aza["id"].startswith("AZA-ETH-"))
        self.assertEqual((aza["coin"], aza["lado"], aza["stop_pct"]), ("ETH", 1, 2.5))

    def test_la_fila_cerrada_lleva_el_control(self):
        base = self.cuenta.abrir_referencia("BTC", self.det, 11 * Q)
        self.cuenta.abrir_referencia("BTC", self.det, 11 * Q, control="contrario", base=base)
        velas = [{"t": 11 * Q, "o": 100, "h": 100.2, "l": 90, "c": 91, "v": 1}]          # cae: el largo salta, el corto gana
        filas = self.cuenta.avanzar_referencias("BTC", velas, 12 * Q)
        ctr = [f for f in filas if f.get("control")]
        self.assertEqual(len(ctr), 1)
        self.assertEqual(ctr[0]["base_id"], base["id"])
        ref = [f for f in filas if not f.get("control")][0]
        self.assertLess(ref["r"], 0)

    def test_el_motor_abre_el_contrario_y_anota_control_cerrado(self):
        TA.setUpModule()
        self.addCleanup(TA.tearDownModule)
        with tempfile.TemporaryDirectory() as raiz:
            with open(os.path.join(raiz, "config.json"), "w", encoding="utf-8") as fh:
                json.dump({"modo": "simulado"}, fh)
            ahora = 1_800_000_000.0 + 30
            api = TA.ApiFalsa(int(ahora * 1000))
            m = M.MotorAgresiva(raiz, post=api, reloj=lambda: ahora, esperar=lambda s: None, get=api.get)
            m.pasada()
            refs = m.cuenta.d.get("referencias") or {}
            ctr = [x for x in refs.values() if x.get("control") == "contrario"]
            self.assertEqual(len(ctr), 1, list(refs))
            base = refs[ctr[0]["base_id"]]
            self.assertEqual(ctr[0]["lado"], -base["lado"])
            # Cierre de la pierna de control: el registro la anota aparte (la liga no la cuenta como referencia).
            fin = ctr[0]["t_senal"] + 2 * Q
            vela = {"t": ctr[0]["t_senal"] + Q, "o": base["p"]["entrada"], "h": base["p"]["entrada"] * 1.2,
                    "l": base["p"]["entrada"] * 0.8, "c": base["p"]["entrada"]}
            m._referencias("BTC", [vela], fin, detectar=False)
            with open(os.path.join(raiz, "registro", "agresiva.jsonl"), encoding="utf-8") as fh:
                tipos = [json.loads(x)["tipo"] for x in fh]
            self.assertIn("control_cerrado", tipos)

    def test_el_panel_compara_la_senal_con_sus_controles(self):
        import panel
        refs = [{"id": f"REF-{i}", "pasa_filtros": True, "r": 1.0, "t_senal": i * DIA} for i in range(5)]
        ctrs = [{"id": f"CTR-{i}", "control": "contrario", "base_id": f"REF-{i}", "r": -0.5} for i in range(5)]
        ctrs += [{"id": f"AZA-{i}", "control": "azar", "base_id": f"REF-{i}", "r": 0.25} for i in range(3)]
        x = panel.controles_agresiva(refs, ctrs)
        self.assertEqual(x["senal"]["n"], 5)
        self.assertEqual(x["contrario"]["n"], 5)
        self.assertAlmostEqual(x["senal_menos_contrario"]["r_media"], 1.5)
        self.assertEqual(x["azar"]["n"], 3)
        self.assertAlmostEqual(x["senal_menos_azar"]["r_media"], 0.75)
        self.assertIn("ic_dias", x["senal_menos_azar"])


class CaidaPorEtapa(unittest.TestCase):
    """A1-G-103: la caída de la capa B salía 182,8 % (medida sobre todas las etapas juntas)."""

    def test_nunca_pasa_del_100(self):
        class C:
            d = {"inicial_usd": 100.0, "creada_ms": 0, "etapa_inicio_ms": 30,
                 "etapas": [{"n": 1, "inicio_ms": 0, "fin_ms": 10}, {"n": 2, "inicio_ms": 10, "fin_ms": 30}],
                 "cerradas": [{"t_salida": 1, "pnl_usd": 50.0}, {"t_salida": 2, "pnl_usd": -140.0},
                              {"t_salida": 11, "pnl_usd": -95.0}, {"t_salida": 31, "pnl_usd": -20.0}]}
        etapas = TH.caidas_por_etapa(C())
        self.assertEqual([e["operaciones"] for e in etapas], [2, 1, 1])
        self.assertTrue(all(e["caida_max_pct"] <= 100 for e in etapas))
        self.assertAlmostEqual(etapas[0]["caida_max_pct"], 93.33, places=2)     # 150 → 10
        self.assertAlmostEqual(etapas[1]["caida_max_pct"], 95.0)
        self.assertAlmostEqual(etapas[2]["caida_max_pct"], 20.0)


class RRObjetivo(unittest.TestCase):
    """A1-G-104."""

    def test_con_la_operacion_abierta_usa_el_objetivo_del_indicador(self):
        pk = {"bias": {"session": "BUY"}, "trade": {"entry": 100.0, "stop": 98.0, "target": 105.0, "target_source": "H4"},
              "order": {"price": 100.0, "stop_loss": 98.0}, "zone": {"next_ceiling": 100.5}}
        with mock.patch.object(AN, "_lado", return_value=1):
            rr, obj, nota = AN.rr_objetivo(pk)
        self.assertEqual((rr, obj), (2.5, 105.0))
        self.assertIn("indicador", nota)

    def test_nivel_antes_de_1r_no_da_un_recorrido_menor(self):
        pk = {"order": {"price": 100.0, "stop_loss": 98.0}, "zone": {"next_ceiling": 101.0}}
        with mock.patch.object(AN, "_lado", return_value=1):
            rr, obj, nota = AN.rr_objetivo(pk)
        self.assertEqual(rr, 1.0)
        self.assertAlmostEqual(obj, 102.0)


class HistoriaUniversoYTecho(unittest.TestCase):
    """A1-G-106 y A1-G-110."""

    def test_minimo_de_volumen_con_hyperliquid(self):
        diarias = {"A": [{"t": k * DIA, "v": 30e6} for k in range(10)],
                   "B": [{"t": k * DIA, "v": 10e6} for k in range(10)]}
        sin_min = H.universo_por_dia(diarias, 5)
        con_min = H.universo_por_dia(diarias, 5, min_vol_dia=20e6)
        self.assertEqual(sin_min[8 * DIA], {"A", "B"})
        self.assertEqual(con_min[8 * DIA], {"A"})

    def test_velas_diarias_de_hl_en_dolares(self):
        v = H.diarias_hl([{"t": 2 * DIA, "o": "1", "h": "2", "l": "1", "c": "2", "v": "1000"},
                          {"t": DIA, "c": "4", "v": "10"}, {"t": "roto"}])
        self.assertEqual(v, [{"t": DIA, "v": 40.0}, {"t": 2 * DIA, "v": 2000.0}])

    def test_velas_hl_dia_solo_pide_info_publica(self):
        llamadas = []

        class R:
            status_code = 200

            def json(self):
                return [{"t": DIA * k, "c": "2", "v": "5"} for k in range(3)]

        def post(url, json=None, timeout=0):
            llamadas.append((url, json["type"], json["req"]["interval"]))
            return R()
        with tempfile.TemporaryDirectory() as d, mock.patch.object(H.time, "sleep"):
            v = H.velas_hl_dia("BTC", 0, 3 * DIA, post=post, carpeta=d)
        self.assertEqual(llamadas, [(M.URL_INFO, "candleSnapshot", "1d")])
        self.assertEqual([x["v"] for x in v], [10.0, 10.0, 10.0])

    def test_archivos_y_sin_techo(self):
        self.assertEqual(M.archivo_historia(), "agresiva_historia.json")
        self.assertEqual(M.archivo_historia("hl"), "agresiva_historia_hl.json")
        self.assertEqual(M.archivo_historia(sin_techo=True), "agresiva_historia_sin_techo.json")
        self.assertEqual(M.archivo_historia("hl", True), "agresiva_historia_hl_sin_techo.json")
        c = L.cfg()
        st = H.sin_techo(c)
        self.assertEqual(c["stop_max_pct"], L.CFG_DEFECTO["stop_max_pct"])       # la original no se toca
        self.assertGreater(L.plan(1, 100.0, 5.0, st)["stop_pct"], L.plan(1, 100.0, 5.0, c)["stop_pct"])

    def test_el_informe_dice_el_universo(self):
        cuenta = Cuenta(estado_nuevo(1_800_000_000.0, 232.0), L.cfg())
        out = H.informe(cuenta, [], {}, L.cfg(), 1, 0, DIA, universo={0: {"BTC"}}, fuente_universo="hl", sin_techo_stop=True)
        self.assertEqual(out["fuente_universo"], "hl")
        self.assertTrue(out["sin_techo_stop"])
        self.assertTrue(any("Hyperliquid" in x for x in out["limitaciones"]))
        self.assertTrue(any("SIN techo" in x for x in out["limitaciones"]))
        resumen = M._resumen_historia(out)
        self.assertEqual(resumen["fuente_universo"], "hl")
        self.assertNotIn("etapas", resumen)


class PorVersion(unittest.TestCase):
    """A1-G-109: cada versión, solo con lo abierto después de registrarla."""

    def test_cada_version_con_sus_operaciones(self):
        fila = lambda ms, r: {"abierta_ms": ms, "gemela": {"r": r, "pnl_usd": r, "objetivos_tocados": 0, "salida": "stop",
                                                           "comisiones_usd": 0, "funding_usd": 0}, "agresiva": None}
        cer = [fila(5_000, 1.0), fila(15_000, -1.0), fila(16_000, -1.0), fila(40_000, 2.0)]
        out = M.por_version(cer, [{"ts": 10, "version": 2, "texto": ""}, {"ts": 30, "version": 3, "texto": ""}],
                            creado=1, version_actual=3)
        self.assertEqual([(x["version"], x["gemela"]["n"]) for x in out], [(1, 1), (2, 2), (3, 1)])
        self.assertEqual(out[1]["gemela"]["r_media"], -1.0)
        self.assertEqual((out[1]["registrada"], out[1]["hasta"]), (10.0, 30.0))
        self.assertIsNone(out[2]["hasta"])

    def test_cuenta_que_nacio_en_la_version_actual(self):
        out = M.por_version([], [], creado=100, version_actual=6)
        self.assertEqual([(x["version"], x["registrada"]) for x in out], [(6, 100.0)])
        self.assertTrue(M.por_version([], [], version_actual=6)[0]["sin_registro"])


class DivergenciaTMI(unittest.TestCase):
    """A1-G-115: la herramienta que mide historia completa frente a cortada."""

    def test_agregar_solo_velas_completas(self):
        filas = [[k * Q, 1 + k, 2 + k, 0.5 + k, 1.5 + k] for k in range(10)]          # 2,5 h de velas de 15 min
        h = DV.agregar(filas, 3_600_000)
        self.assertEqual(len(h), 2)
        self.assertEqual(h[0], [0, 1, 5, 0.5, 4.5])
        self.assertEqual(h[1][0], 3_600_000)

    def test_comparar(self):
        a = [{"t_entrada": 1, "lado": 1, "t_salida": 5, "r": 1.0}, {"t_entrada": 2, "lado": -1, "t_salida": 6, "r": -1.0}]
        b = [{"t_entrada": 1, "lado": 1, "t_salida": 5, "r": 1.0}, {"t_entrada": 3, "lado": 1, "t_salida": 7, "r": 0.5}]
        x = DV.comparar(a, b)
        self.assertEqual((x["coinciden"], x["coinciden_y_misma_salida"], x["solo_completa"], x["solo_cortada"]), (1, 1, 1, 1))
        self.assertAlmostEqual(x["distintas_pct"], 66.7)

    def test_cortada_siembra_y_corre(self):
        """La versión cortada siembra D/W/4 h/1 h con las velas anteriores al corte y repasa desde inicio_repaso."""
        import math
        filas = []
        for k in range(6200):
            p = 100 + 5 * math.sin(k / 40) + k * 0.002
            filas.append([k * Q, p, p + 0.4, p - 0.4, p + 0.1])
        corte = filas[5600][0]
        x = DV.medir(filas, [corte], semanas_despues=1)[0]
        for k in ("completa", "cortada", "coinciden", "solo_completa", "solo_cortada"):
            self.assertGreaterEqual(x[k], 0)
        self.assertEqual(x["hasta"], corte + 7 * DIA)

if __name__ == "__main__":
    unittest.main()
