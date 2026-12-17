"""F2-09 · Preregistro, ballenas, manifiesto, docstrings y tramos de stop (auditoría integral de diciembre de 2026).

A1-Q-013 fe de erratas del prerregistro y ventaja mínima detectable · A1-Q-015 universo de ballenas declarado y foto
diaria del ranking · A1-Q-017 manifiesto sin avisos falsos · A1-Q-018 ficha de la cartera de funding frente al estudio B ·
A1-Q-020 ronda de investigación y fichas · A1-Q-022 R por tramo de stop y lo que descarta sl_max.
"""
import gzip
import json
import os
import shutil
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

import experimentos as ex
import investigacion as inv
import laboratorio as lab
import manifiesto_datos as md
import preregistro as pr
import seleccion as sel
import senales


class Preregistro(unittest.TestCase):
    def test_publica_la_salida_real_y_la_ventaja_minima(self):
        pub = pr.publicacion_formal("ruptura_4h_regimen")
        sal = senales.MODULOS["ruptura"]["salida"]
        real = pub["fe_de_erratas"]["salida_real"]
        # Ruptura v2 (17/12/2026): solo stop o tiempo máximo.
        self.assertFalse(sal["parcial_activo"])
        self.assertIn("sin cierre parcial", real)
        self.assertIn("sin objetivo final", real)
        self.assertIn("sin stop a sin pérdidas ni trailing", real)
        self.assertNotIn("trailing 1", real)
        self.assertIn(f"{senales.MODULOS['ruptura']['barras_max']} velas", real)
        self.assertIn("salida estándar del bot", pub["fe_de_erratas"]["texto_original"])
        self.assertAlmostEqual(pub["ventaja_minima_detectable_r"], 0.72, places=2)
        self.assertIn("no basta para archivar", pub["nota_potencia"])

    def test_no_cambia_ni_el_prerregistro_ni_la_hipotesis(self):
        p = pr.PRERREGISTRO_RUPTURA_REGIMEN
        self.assertEqual(pr.id_prerregistro(p), "pre-2132d40c36e5")
        self.assertEqual(pr.huella(pr.HIPOTESIS["ruptura_4h_regimen"]), p["definicion_huella"])

    def test_el_estado_lleva_la_publicacion(self):
        estado = {"hipotesis": {}}
        r = pr.evaluar("ruptura_4h_regimen", [], 2_000_000_000, lambda m: [], estado)
        self.assertEqual(r["estado"], "acumulando")
        self.assertIn("ventaja_minima_detectable_r", r)
        self.assertIn("fe_de_erratas", r)
        otra = pr.evaluar("fuerza_4h", [], 2_000_000_000, lambda m: [], {"hipotesis": {}})
        self.assertNotIn("fe_de_erratas", otra)

    def test_el_laboratorio_pasa_su_salida(self):
        with open(lab.__file__, encoding="utf-8") as fh:
            self.assertIn('salida_global=c["salida"]', fh.read())


class Ballenas(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    @staticmethod
    def filas():
        perf = [["day", {"pnl": "1", "roi": "0", "vlm": "1"}], ["month", {"pnl": "10", "roi": "0.1", "vlm": "100"}],
                ["allTime", {"pnl": "900000", "roi": "1", "vlm": "1000"}]]
        return [{"ethAddress": "0xA", "accountValue": "2000000", "windowPerformances": perf, "displayName": "x"},
                {"ethAddress": "0xB", "accountValue": "50000", "windowPerformances": perf}]

    def test_foto_diaria_del_ranking(self):
        t = datetime(2026, 12, 12, 10, tzinfo=timezone.utc).timestamp()
        ruta = sel.guardar_ranking(self.filas(), self.dir, t)
        self.assertTrue(ruta.endswith("2026-12-12.json.gz"))
        with gzip.open(ruta, "rt", encoding="utf-8") as fh:
            d = json.load(fh)
        self.assertEqual([f["ethAddress"] for f in d["filas"]], ["0xA"])        # solo ≥ 100 k$
        self.assertNotIn("displayName", d["filas"][0])
        self.assertIsNone(sel.guardar_ranking(self.filas(), self.dir, t + 3600))  # una al día, no sobrescribe
        self.assertIsNone(sel.guardar_ranking([], self.dir, t + 86400))           # sin filas, nada
        self.assertEqual(sel.rankings_guardados(self.dir), ["2026-12-12"])

    def test_elegir_ballenas_guarda_la_foto(self):
        c = {"seleccion_automatica": True, "filtros_ballenas": {}, "refrescar_ballenas_horas": 12}
        sel.elegir_ballenas(c, lambda cuerpo, peso: [], self.filas, ["BTC"], archivar_en=self.dir)
        self.assertEqual(len(sel.rankings_guardados(self.dir)), 1)

    def test_el_veredicto_declara_el_universo(self):
        inicio = datetime(2026, 11, 1, tzinfo=timezone.utc).timestamp() * 1000
        sin = sel.universo_ballenas(inicio, self.dir)
        self.assertTrue(sin["sesgado_por_supervivencia"])
        self.assertIsNone(sin["point_in_time_desde"])
        self.assertIn("ranking de HOY", sin["seleccion"])
        sel.guardar_ranking(self.filas(), self.dir, datetime(2026, 12, 12, tzinfo=timezone.utc).timestamp())
        con = sel.universo_ballenas(inicio, self.dir)
        self.assertEqual(con["point_in_time_desde"], "2026-12-12")
        self.assertFalse(con["historia_suficiente"])
        self.assertIn("no sirve para reactivarlas", con["nota"])

    def test_el_laboratorio_lo_anota(self):
        with open(lab.__file__, encoding="utf-8") as fh:
            src = fh.read()
        self.assertIn('"universo": universo_ballenas(', src)
        self.assertIn('archivar_en=os.path.join(DIR_ARCHIVO, "ranking_ballenas")', src)


def mercado_horario(desde, hasta, cambiar=None):
    velas, t = [], desde
    while t < hasta:
        c = 100.0 + (int(t.timestamp()) // 14400) % 50          # el precio depende de la hora, no de la ventana
        if cambiar is not None and t == cambiar:
            c += 1
        velas.append({"t": int(t.timestamp()) * 1000, "o": c, "h": c + 1, "l": c - 1, "c": c, "v": 1})
        t = t + timedelta(hours=4)
    return lab.Mercado("BTC", "4h", velas, None)


class Manifiesto(unittest.TestCase):
    def test_ventana_movil_sin_falsos_avisos(self):
        """El caso de la auditoría: misma serie, ventana [29/11/2022, 29/11/2026] y una semana después."""
        a = datetime(2022, 11, 29, tzinfo=timezone.utc)
        b = datetime(2026, 11, 29, tzinfo=timezone.utc)
        antes = md.construir({"4h": [mercado_horario(a, b)]})
        despues = md.construir({"4h": [mercado_horario(a + timedelta(days=7), b + timedelta(days=7))]}, antes)
        self.assertEqual(despues["resumen"]["historia_cambiada"], [])

    def test_una_alteracion_deliberada_se_detecta(self):
        a = datetime(2022, 11, 29, tzinfo=timezone.utc)
        b = datetime(2026, 11, 29, tzinfo=timezone.utc)
        antes = md.construir({"4h": [mercado_horario(a, b)]})
        cambio = datetime(2024, 6, 10, tzinfo=timezone.utc)
        despues = md.construir({"4h": [mercado_horario(a + timedelta(days=7), b + timedelta(days=7), cambio)]}, antes)
        self.assertEqual(despues["resumen"]["historia_cambiada"], [{"serie": "BTC|4h", "meses": ["2024-06"]}])


class Investigacion(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_congelada_no_borra_las_ideas_del_analista(self):
        ruta = os.path.join(self.dir, "ideas_pendientes.jsonl")
        with open(ruta, "w", encoding="utf-8") as fh:
            fh.write("{}\n")
        self.assertEqual(inv.pendientes_del_analista(True, set(), ruta), [])
        self.assertTrue(os.path.exists(ruta))
        inv.pendientes_del_analista(False, set(), ruta)
        self.assertFalse(os.path.exists(ruta))                    # sin congelar se leen (y se consumen) como antes

    def test_sin_ideas_no_se_marca_el_holdout(self):
        reg = mock.Mock()
        self.assertFalse(inv.marcar_holdout_visto(reg, 0, 123.0))
        reg.marcar.assert_not_called()
        self.assertTrue(inv.marcar_holdout_visto(reg, 3, 123.0))
        self.assertEqual(reg.marcar.call_count, 2)

    def test_docstrings_y_fichas(self):
        self.assertIn("costes ×2", inv.__doc__)
        self.assertNotIn("×1,5", inv.__doc__)
        self.assertIn("acumulativo", ex.FICHAS["laboratorio_semanal"]["holdout"])
        self.assertNotIn("un solo uso", json.dumps(ex.FICHAS, ensure_ascii=False))

    def test_ficha_de_la_cartera_de_funding_frente_al_estudio_b(self):
        f = ex.FICHAS["cartera_funding"]
        self.assertIn("NO es el estudio B", f["relacion_con_estudio_b"])
        self.assertTrue(f["congelada"])
        self.assertIn("estudio_b_factor_funding_hl", ex.FICHAS)
        self.assertFalse(ex.puede_agendarse("estudio_b_factor_funding_hl")[0])   # pendiente del prerregistro de Roberto


class TramosStop(unittest.TestCase):
    def test_por_tramo_y_descartadas_por_sl_max(self):
        oos = [{"sl_pct": 3.0, "r": 0.5}, {"sl_pct": 5.0, "r": -0.2}, {"sl_pct": 5.5, "r": 0.4},
               {"sl_pct": 11.0, "r": -1.0}]
        sin_limite = oos + [{"t": 1, "sl_pct": 14.0, "r": -0.6}, {"t": 2, "sl_pct": 21.0, "r": 0.2}]
        vistos = []

        def simular(*a, **k):
            vistos.append(lab.SL_MAX_PCT)
            return [dict(t, t=t.get("t", 0)) for t in sin_limite]

        with mock.patch.object(lab, "SL_MAX_PCT", 12.0), \
                mock.patch.object(lab, "extras_modulo", return_value={"BTC": lambda i: None}), \
                mock.patch.object(lab, "simular", side_effect=simular), \
                mock.patch.object(lab.vd, "en_tramo_purgado", side_effect=lambda tr, a, b, e=0: tr):
            m = mock.Mock(moneda="BTC")
            res = lab.estudio_tramos_stop("ruptura", {}, {}, 30, [m], (0, 0), None, {}, 0, 10, 0, oos)
            self.assertEqual(lab.SL_MAX_PCT, 12.0)                      # el límite vuelve a su valor
        self.assertEqual(vistos, [lab.SL_SIN_LIMITE_INFORME])           # se midió sin el límite
        self.assertEqual(res["sl_max_pct"], 12.0)
        self.assertEqual(res["operadas_por_tramo"]["4-6 %"]["n"], 2)
        self.assertEqual(res["operadas_por_tramo"]["10-12 %"]["r_medio"], -1.0)
        d = res["descartadas_por_sl_max"]
        self.assertEqual(d["n"], 2)
        self.assertAlmostEqual(d["r_medio"], -0.2)
        self.assertEqual(set(d["por_tramo"]), {"12-15 %", "20-25 %"})

    def test_el_laboratorio_lo_guarda_por_estrategia(self):
        with open(lab.__file__, encoding="utf-8") as fh:
            src = fh.read()
        self.assertIn('resultados[clave]["tramos_stop"] = informativo(', src)
        self.assertNotIn("SL_MIN_PCT, SL_MAX_PCT = 0.25, 8.0", src)          # el 8 fijo y desfasado ya no está
        self.assertIn('conf.DEFECTOS["riesgo"]["sl_max_pct"]', src)


if __name__ == "__main__":
    unittest.main()
