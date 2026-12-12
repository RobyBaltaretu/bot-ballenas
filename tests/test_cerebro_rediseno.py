"""F3-01 (auditoría integral de diciembre; Roberto: «rediseñarlo y juzgarlo»): el cerebro sin indicadores de «falta»
(A3-I-003), sin el funding repetido en dos rasgos (A3-I-014), con el modelo desplegado entrenado SIN el holdout
(A3-I-003), juzgado por estrategia con IC por días y con una regla de retirada aplicada sin intervención manual
(A3-I-002)."""

import json
import os
import random
import tempfile
import types
import unittest

from tests import comunes  # noqa: F401

import cerebro as cb
import cerebro_vivo as cv
import laboratorio as L
import mercado_unificado as mu
import validacion as vd
from senales import Contexto, SerieFunding
from tests.comunes import config

H4 = 4 * 3600
DIA = 86400


class RasgosLimpios(unittest.TestCase):
    def test_el_funding_no_entra_dos_veces(self):
        self.assertNotIn("dif_funding8h", mu.RASGOS)
        self.assertIn("funding8h", mu.RASGOS)
        self.assertGreaterEqual(mu.VERSION_RASGOS, 2)

    def test_sin_indicadores_de_falta(self):
        """Antes cada rasgo llevaba un indicador «falta» y el modelo aprendía que faltar datos SUMABA."""
        m = cb.Modelo(("tendencia", "flujo1"), ["a"])
        m.media, m.desv = {"tendencia": 0.0, "flujo1": 0.0}, {"tendencia": 1.0, "flujo1": 1.0}
        self.assertEqual(len(m._vector({"tendencia": 1.0, "flujo1": None}, "a")), 1 + 2 + 1)
        rng = random.Random(4)
        filas = []
        for k in range(300):
            falta = k < 100                                  # lo antiguo, sin dato externo, salió mejor (efecto de periodo)
            filas.append(({"tendencia": rng.gauss(0, 1), "flujo1": None if falta else rng.gauss(0, 1)}, "a",
                          (1.0 if falta else -0.2) + rng.gauss(0, 0.3)))
        m = cb.Modelo(("tendencia", "flujo1"), ["a"]).entrenar(filas)
        self.assertEqual(len(m.w), 1 + 2 + 1)
        # Sin dato vale 0 (ni a favor ni en contra): la predicción no puede subir por «faltar».
        con = m.predecir({"tendencia": 0.0, "flujo1": m.media["flujo1"]}, "a")      # en su media: z = 0
        sin = m.predecir({"tendencia": 0.0, "flujo1": None}, "a")
        self.assertAlmostEqual(con, sin)

    def test_modelo_guardado_con_indicadores_de_falta_no_carga(self):
        d = {"rasgos": list(mu.RASGOS), "estrategias": ["a"], "media": {k: 0 for k in mu.RASGOS},
             "desv": {k: 1 for k in mu.RASGOS}, "w": [0.0] * (1 + 2 * len(mu.RASGOS) + 1), "n": 100}
        self.assertIsNone(cb.Modelo.desde_dict(d))
        d["w"] = [0.0] * (1 + len(mu.RASGOS) + 1)
        self.assertIsNotNone(cb.Modelo.desde_dict(d))


class Correlaciones(unittest.TestCase):
    def test_detecta_pares_colineales(self):
        rng = random.Random(2)
        cand = []
        for _ in range(200):
            a = rng.gauss(0, 1)
            cand.append({"rasgos": {"x": a, "y": a + rng.gauss(0, 0.05), "z": rng.gauss(0, 1)}})
        out = cb.correlaciones(cand, ("x", "y", "z"))
        self.assertEqual(out["por_encima"], ["x~y"])
        self.assertGreater(out["max_abs"], 0.9)
        self.assertLess(abs(out["pares"]["x~z"]), 0.3)


class PorEstrategiaYJuicio(unittest.TestCase):
    def base(self, n_dias=60, por_dia=4, semilla=5):
        rng = random.Random(semilla)
        out = []
        for d in range(n_dias):
            for k in range(por_dia):
                for est in ("buena", "mala"):
                    out.append({"moneda": f"M{k}", "t": d * DIA + k * 600, "estrategia": est, "r": rng.gauss(0, 1)})
        return out

    def test_aporta_en_una_y_no_en_otra(self):
        base = self.base()
        # En «buena» el cerebro elige las ganadoras; en «mala», al azar.
        rng = random.Random(9)
        sel = [c for c in base if (c["estrategia"] == "buena" and c["r"] > 0) or (c["estrategia"] == "mala" and rng.random() < 0.5)]
        x = cb.por_estrategia(sel, base, vd.dia_utc, vd.ic_por_bloques)
        self.assertEqual(x["buena"]["estado"], "aporta")
        self.assertGreater(x["buena"]["ic_mejora"]["inferior"], 0)
        self.assertEqual(x["mala"]["estado"], "no_aporta")
        self.assertIn("r_medio_rechazadas", x["mala"])
        self.assertEqual(cb.juicio("supera", x)["estado"], "vigente")
        self.assertEqual(cb.juicio("supera", x)["aporta_en"], ["buena"])

    def test_pocos_dias_no_evaluable(self):
        base = self.base(n_dias=10)
        sel = [c for c in base if c["r"] > 0]
        x = cb.por_estrategia(sel, base, vd.dia_utc, vd.ic_por_bloques)
        self.assertTrue(all(f["estado"] == "no_evaluable" for f in x.values()))
        self.assertEqual(cb.juicio("supera", x)["estado"], "no_evaluable")

    def test_regla_de_retirada(self):
        aporta = {"a": {"estado": "aporta"}}
        no = {"a": {"estado": "no_aporta"}, "b": {"estado": "no_evaluable"}}
        self.assertEqual(cb.juicio("no_supera", aporta)["estado"], "archivado")     # si no supera, se archiva
        self.assertEqual(cb.juicio("supera", no)["estado"], "archivado")            # supera pero no aporta en ninguna
        self.assertEqual(cb.juicio("no_supera", {})["estado"], "archivado")
        self.assertEqual(cb.juicio("supera", {"x": {"error": "bloque caído"}, "a": {"estado": "aporta"}})["estado"],
                         "vigente")
        self.assertEqual(cb.juicio(None, {"a": {"error": "x"}})["estado"], "no_evaluable")


class ModeloSinHoldout(unittest.TestCase):
    def test_el_modelo_desplegado_no_contiene_el_holdout(self):
        random.seed(1)
        n = 1500
        ms, oos = [], {}
        for mon in ("AAA", "BBB"):
            p, velas = 100.0, []
            for k in range(n):
                p *= 1 + random.gauss(0, 0.01)
                velas.append({"t": k * H4 * 1000, "o": p, "h": p * 1.01, "l": p * .99, "c": p, "v": 10})
            ms.append(types.SimpleNamespace(moneda=mon, ctx=Contexto(velas), idx_t={v["t"] / 1000: i for i, v in enumerate(velas)},
                                            funding=SerieFunding([{"time": k * 3600_000, "fundingRate": "0.0001"}
                                                                  for k in range(n * 4)])))
            for k in range(100, n - 10, 5):
                oos.setdefault("ruptura_4h", []).append({"t": k * H4, "cierre_ts": k * H4 + 2 * H4, "r": random.gauss(0.05, 1),
                                                         "moneda": mon, "lado": "L", "sl_pct": 1})
        c = config()
        pa = vd.particionar(0, n * H4, 5, 0.15)
        pa = {"pliegues": pa["pliegues"][1:], "holdout": pa["holdout"]}
        d = {"inicio_hyperliquid": {"4h": {"AAA": 0, "BBB": 0}}, "externo": {}}
        reg = vd.RegistroHoldout(os.path.join(tempfile.mkdtemp(), "h.json"))
        out = L.evaluar_cerebro("4h", d, ms, oos, {}, pa, 8 * 3600, reg, 10, c["laboratorio"], c)
        mod = out["_modelo"]
        self.assertTrue(mod["holdout_excluido"])
        self.assertLess(mod["entrenado_hasta"], pa["holdout"][0])
        total = sum(1 for v in oos["ruptura_4h"])
        self.assertLess(mod["n"], total)
        self.assertIn("juicio", out)
        self.assertIn(out["juicio"]["estado"], ("vigente", "archivado", "no_evaluable"))
        self.assertEqual(mod["archivado"], out["juicio"]["estado"] == "archivado")
        self.assertIn("por_estrategia", out["cerebro_con_todo"])
        self.assertIn("ruptura_4h", out["cerebro_con_todo"]["por_estrategia"])
        self.assertIn("correlaciones", out)
        self.assertEqual(len(mod["w"]), 1 + len(mod["rasgos"]) + len(mod["estrategias"]))


class ArchivadoEnVivo(unittest.TestCase):
    def modelo(self, archivado):
        rasgos = list(mu.RASGOS)
        return {"version": "cerebro-x", "generado": "2099-01-01T00:00:00Z", "version_rasgos": mu.VERSION_RASGOS,
                "modelos": {"4h": {"rasgos": rasgos, "estrategias": ["ruptura_4h"], "media": {k: 0 for k in rasgos},
                                   "desv": {k: 1 for k in rasgos}, "w": [1.0] + [0.0] * len(rasgos) + [0.0], "n": 100,
                                   "estado_laboratorio": "supera", "archivado": archivado,
                                   "juicio": {"estado": "archivado" if archivado else "vigente", "motivo": "no aporta"}}}}

    def test_archivado_no_decide_en_real_y_se_ve_en_el_resumen(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = os.path.join(d, "cerebro_modelo.json")
            with open(ruta, "w", encoding="utf-8") as fh:
                json.dump(self.modelo(True), fh)
            cer = cv.CerebroVivo({}, ruta, modo="real")
            cer.reloj = lambda: 4_000_000_000 - 86400
            self.assertIsNone(cer.error)
            dec = cer.decidir({"intervalo": "4h", "moneda": "BTC", "lado": "L", "estrategia": "ruptura_4h"}, None)
            self.assertFalse(dec["abrir"])
            self.assertIn("archivado", dec["motivo"])
            self.assertTrue(cer.resumen()["modelos"]["4h"]["archivado"])


if __name__ == "__main__":
    unittest.main()
