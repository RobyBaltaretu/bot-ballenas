"""P07-T05: manifiesto, caducidad y vuelta atrás segura del modelo del cerebro; normalización sin fugas."""
import json
import os
import random
import shutil
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

import cerebro as cb
import cerebro_vivo as cv
import mercado_unificado as mu
from tests.test_cerebro_vivo import modelo


class Caducidad(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.ruta = os.path.join(self.dir, "cerebro_modelo.json")

    def guardar(self, generado):
        doc = {"version": "x", "huella": "h", "modelos": {"1h": dict(modelo(0.2).a_dict(), estado_laboratorio="supera")}}
        if generado is not None:
            doc["generado"] = generado
        with open(self.ruta, "w", encoding="utf-8") as fh:
            json.dump(doc, fh)

    def test_modelo_reciente_carga_con_su_manifiesto(self):
        self.guardar((datetime.now(timezone.utc) - timedelta(days=3)).isoformat())
        c = cv.CerebroVivo({}, self.ruta)
        c.recargar()
        self.assertIsNone(c.error)
        m = c.manifiesto()
        self.assertEqual(m["intervalos"]["1h"]["estado_laboratorio"], "supera")
        self.assertEqual(m["caduca_ts"] - m["generado_ts"], cv.MAX_DIAS_MODELO * 86400)
        self.assertEqual(m["intervalos"]["1h"]["rasgos"], list(mu.RASGOS))

    def test_modelo_caducado_o_sin_fecha_falla_cerrado(self):
        for generado in ((datetime.now(timezone.utc) - timedelta(days=cv.MAX_DIAS_MODELO + 1)).isoformat(), None, "ayer"):
            self.guardar(generado)
            c = cv.CerebroVivo({}, self.ruta)
            c.recargar()
            with self.subTest(generado=generado):
                self.assertEqual(c.modelos, {})
                self.assertTrue(c.error)

    def test_caduca_mientras_corre_sin_cambiar_el_archivo(self):
        self.guardar(datetime.now(timezone.utc).isoformat())
        c = cv.CerebroVivo({}, self.ruta)
        c.recargar()
        self.assertTrue(c.modelos)
        c.reloj = lambda: c.generado_ts + (cv.MAX_DIAS_MODELO + 1) * 86400
        c.recargar()
        self.assertEqual(c.modelos, {})
        self.assertIn("caducado", c.error)


class SinFugas(unittest.TestCase):
    def test_la_normalizacion_solo_usa_el_entrenamiento(self):
        rng = random.Random(1)
        cand = []
        for i in range(400):
            x = rng.gauss(0, 1)
            cand.append({"t": i * 3600.0, "cierre_ts": i * 3600.0 + 60, "r": x + rng.gauss(0, 1), "estrategia": "e",
                         "rasgos": {**dict.fromkeys(mu.RASGOS), "tendencia": x}})
        pl = [(200 * 3600.0, 300 * 3600.0), (300 * 3600.0, 400 * 3600.0)]
        a, _ = cb.walk_forward(cand, pl[:1], 0)
        futuro = [dict(c, rasgos=dict(c["rasgos"], tendencia=c["rasgos"]["tendencia"] * 1000 + 50), r=-c["r"])
                  if c["t"] >= 300 * 3600.0 else c for c in cand]
        b, _ = cb.walk_forward(futuro, pl[:1], 0)
        self.assertEqual([(x["t"], x["prediccion"]) for x in a], [(x["t"], x["prediccion"]) for x in b])
        self.assertTrue(a)


if __name__ == "__main__":
    unittest.main()
