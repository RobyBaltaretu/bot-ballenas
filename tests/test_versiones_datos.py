"""CP-A13 (auditoría 26/11/2026): los datos exactos de cada ejecución del laboratorio se guardan y, al cargarlos,
dan el mismo hash_datos y los mismos resultados de simulación (re-ejecución reproducible)."""
import os
import unittest

import laboratorio as lab
import mercado_unificado as mu
import validacion as vd
import versiones_datos as vdat
from senales import MODULOS, SerieFunding
from tests.comunes import ConCarpeta, config

H = 3600


def velas(n, iv_s, semilla):
    """Camino aleatorio con semilla fija (da señales de ruptura de sobra)."""
    import random
    rng, out, px = random.Random(semilla), [], 100.0
    for k in range(n):
        o = px
        px = px * (1 + rng.gauss(0.0002, 0.012))
        out.append({"t": k * iv_s * 1000, "T": (k + 1) * iv_s * 1000 - 1, "o": str(o),
                    "h": str(max(o, px) * (1 + abs(rng.gauss(0, 0.004)))),
                    "l": str(min(o, px) * (1 - abs(rng.gauss(0, 0.004)))), "c": str(px), "v": "1000", "n": 10})
    return out


class Versiones(ConCarpeta):
    def datos(self):
        regs = [{"time": k * H * 1000, "fundingRate": "0.0000125"} for k in range(2000)]
        mercados = {"1h": [], "4h": []}
        for i, m in enumerate(("BTC", "ETH", "SOL")):
            f = SerieFunding(regs)
            mercados["1h"].append(lab.Mercado(m, "1h", velas(1500, H, i + 1), f))
            mercados["4h"].append(lab.Mercado(m, "4h", velas(600, 4 * H, i + 11), f))
        u = config()["universo"]
        externo = {"series": {("ETH", "4h"): velas(50, 4 * H, 99)}, "funding": {"ETH": regs[:10]}}
        return lab.completar_datos(["BTC", "ETH", "SOL"], mercados, u, {"1h": {}, "4h": {}}, {}, externo, False, False)

    def test_guardar_y_cargar_reproduce(self):
        d = self.datos()
        ruta = vdat.guardar("lab-prueba", d, 600 * 4 * H * 1000, carpeta=self.dir)
        self.assertTrue(os.path.exists(ruta))
        d2, fin = vdat.cargar(ruta)
        self.assertEqual(fin, 600 * 4 * H * 1000)
        self.assertEqual(vdat.hash_de(d2), vd.hash_datos(d["mercados"]["1h"] + d["mercados"]["4h"]))
        self.assertEqual(d2["veteranas"], d["veteranas"])
        self.assertEqual(d2["externo"]["series"].keys(), d["externo"]["series"].keys())
        # La misma simulación sobre los datos originales y los cargados da las mismas operaciones.
        c = config()
        lab.configurar_globales(c)
        nombre = next(n for n in MODULOS if n == "ruptura")
        params = dict(MODULOS[nombre]["defecto"])
        salida = dict(c["salida"], **MODULOS[nombre]["salida"])
        fees = (c["comisiones"]["taker_pct"] / 100, c["comisiones"]["maker_pct"] / 100)
        total = 0
        for m1, m2 in zip(d["mercados"]["1h"], d2["mercados"]["1h"]):
            a = lab.simular(m1, nombre, params, salida, 30, fees, None, None)
            b = lab.simular(m2, nombre, params, salida, 30, fees, None, None)
            self.assertEqual(a, b)
            self.assertEqual(m1.funding.f, m2.funding.f)
            total += len(a)
        self.assertGreater(total, 0)                         # había operaciones que comparar

    def test_carga_compacta_conserva_universo_y_hash(self):
        d = self.datos()
        ruta = vdat.guardar("lab-compacto", d, 1, carpeta=self.dir)
        dc, _ = vdat.cargar(ruta, compacto=True)
        self.assertEqual(vdat.hash_de(dc), vdat.hash_de(d))
        for iv in ("1h", "4h"):
            self.assertEqual(dc["cobertura_universo"][iv], d["cobertura_universo"][iv])
            self.assertTrue(all(m.ctx.v is None for m in dc["mercados"][iv]))
        clave = ("ETH", "4h")
        self.assertEqual(mu.SerieExterna(dc["externo"]["series"][clave]).t,
                         mu.SerieExterna(d["externo"]["series"][clave]).t)
        self.assertEqual(mu.SerieExterna(dc["externo"]["series"][clave]).c,
                         mu.SerieExterna(d["externo"]["series"][clave]).c)

    def test_un_archivo_alterado_se_rechaza(self):
        import gzip
        import json
        d = self.datos()
        ruta = vdat.guardar("lab-prueba", d, 1, carpeta=self.dir)
        with gzip.open(ruta, "rt", encoding="utf-8") as fh:
            doc = json.load(fh)
        doc["mercados"]["4h"][0]["velas"][-1]["c"] = "999"
        with gzip.open(ruta, "wt", encoding="utf-8") as fh:
            json.dump(doc, fh)
        with self.assertRaises(ValueError):
            vdat.cargar(ruta)


if __name__ == "__main__":
    unittest.main()
