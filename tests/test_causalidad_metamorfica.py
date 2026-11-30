"""P04-T05: pruebas metamórficas de causalidad. Se ALTERA el futuro (desde la vela K, mismas horas, precios y
volúmenes distintos) y se comparan las huellas de todo lo que ya había ocurrido antes: operaciones simuladas del
laboratorio ya cerradas, universo point-in-time, particiones y señales. Complementa tests/test_lookahead.py (que corta
la historia en vez de alterarla). Sin red."""
import hashlib
import json
import random
import unittest

import laboratorio as lab
import validacion as vd
from senales import MODULOS, combinaciones
from tests.test_lookahead import velas

K = 380                                    # desde esta vela el «futuro» se reescribe


def futuro_alterado(v, k=K, semilla=99):
    rng = random.Random(semilla)
    out = [dict(x) for x in v[:k]]
    p = v[k - 1]["c"]
    for x in v[k:]:
        o = p
        p = max(0.01, p * (1 + rng.gauss(-0.01, 0.05)))             # otro camino, mucho más volátil
        out.append(dict(x, o=o, h=max(o, p) * 1.02, l=min(o, p) * 0.98, c=p, v=x["v"] * rng.uniform(0.1, 10)))
    return out


def huella(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()


SALIDA = {"tp1_r": 1.0, "tp_final_r": 2.5, "trailing_r": 1.0, "parcial_activo": True, "parcial_pct": 50,
          "breakeven_tras_r": 1.0, "precio_trailing": "cierre"}


class Causalidad(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v = velas(n=520)
        cls.w = futuro_alterado(cls.v)
        cls.t_k = cls.v[K]["t"] / 1000

    def test_operaciones_cerradas_antes_del_cambio_son_identicas(self):
        a_mer, b_mer = lab.Mercado("ETH", "4h", self.v, None), lab.Mercado("ETH", "4h", self.w, None)
        comprobadas = 0
        for nombre, m in MODULOS.items():
            for params in combinaciones(m["rejilla"])[::7][:4]:
                try:
                    a = lab.simular(a_mer, nombre, params, SALIDA, 40, (0.00045, 0.00015))
                    b = lab.simular(b_mer, nombre, params, SALIDA, 40, (0.00045, 0.00015))
                except (KeyError, TypeError, ValueError):
                    continue                                        # módulos que necesitan datos extra (fuerza)
                pasado_a = [t for t in a if t["cierre_ts"] < self.t_k]
                pasado_b = [t for t in b if t["cierre_ts"] < self.t_k]
                with self.subTest(modulo=nombre, params=params):
                    self.assertEqual(huella(pasado_a), huella(pasado_b))
                comprobadas += len(pasado_a)
        self.assertGreater(comprobadas, 20)                         # la prueba de verdad compara operaciones

    def test_universo_y_particiones_del_pasado_no_cambian(self):
        def vols(vs):
            return {"ETH": [(x["t"] / 1000, x["v"] * x["c"]) for x in vs],
                    "BTC": [(x["t"] / 1000, 500.0) for x in vs]}
        ua = vd.universo_en_el_tiempo(vols(self.v), 1, 10 * 86400)
        ub = vd.universo_en_el_tiempo(vols(self.w), 1, 10 * 86400)
        dias_pasados = [d for d in ua.miembros if (d + 1) * 86400 <= self.t_k]
        self.assertTrue(dias_pasados)
        self.assertEqual(huella({d: sorted(ua.miembros[d]) for d in dias_pasados}),
                         huella({d: sorted(ub.miembros[d]) for d in dias_pasados}))
        t0, t1 = self.v[0]["t"] / 1000, self.v[-1]["t"] / 1000
        self.assertEqual(vd.particionar(t0, t1), vd.particionar(self.w[0]["t"] / 1000, self.w[-1]["t"] / 1000))

    def test_la_prueba_detecta_una_fuga_sembrada(self):
        """Control: un rasgo que mira la vela siguiente cambia en el pasado (vela K-1) al alterar el futuro; uno que
        solo usa la vela actual, no. Si la comparación no viera esta diferencia, no serviría de nada."""
        honesto = lambda vs: [round(vs[i]["c"], 9) for i in range(K)]                 # noqa: E731
        con_fuga = lambda vs: [round(vs[i + 1]["c"], 9) for i in range(K)]            # noqa: E731  usa i+1
        self.assertEqual(huella(honesto(self.v)), huella(honesto(self.w)))
        self.assertNotEqual(huella(con_fuga(self.v)), huella(con_fuga(self.w)))


if __name__ == "__main__":
    unittest.main()
