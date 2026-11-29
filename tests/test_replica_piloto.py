"""Réplica del piloto real (replica_piloto.py, 29/11/2026): solo mide qué habría podido abrir el piloto real con las
operaciones del simulado. Sin red."""
import unittest

import replica_piloto as rp
from riesgo import TECHOS_REAL

PILOTO = {"capital_max_usd": 232, "riesgo_por_operacion_pct": 1.0, "riesgo_abierto_max_pct": 3.0,
          "max_posiciones_abiertas": 3, "perdida_max_usd": 46, "apalancamiento_max": 2,
          "mercados": ["BTC", "ETH", "SOL"]}
H = 3600.0
T0 = 1_800_000_000.0 - (1_800_000_000.0 % 86400)  # medianoche UTC


def op(i, moneda="BTC", r=1.0, abre=0.0, cierra=1.0, via="memoria", estrategia="ruptura_4h", estado="cerrada",
       stop_pct=2.0, origen="simulado"):
    pe, te = 100.0, 1.0
    return {"trade_id": f"op-{i}", "origen": origen, "moneda": moneda, "lado": "L", "estrategia": estrategia,
            "via": via, "estado": estado, "abierta_ts": T0 + abre * H,
            "cerrada_ts": (T0 + cierra * H) if estado == "cerrada" else None,
            "r_neto": r if estado == "cerrada" else None, "pnl_neto": r * 2.0 if estado == "cerrada" else None,
            "precio_medio_entrada": pe, "tam_entrada": te, "riesgo_inicial_usd": pe * te * stop_pct / 100}


class Limites(unittest.TestCase):
    def test_gana_el_mas_prudente(self):
        lim = rp.limites(dict(PILOTO, riesgo_por_operacion_pct=3.0, max_posiciones_abiertas=6), TECHOS_REAL)
        self.assertEqual(lim["riesgo_pct"], TECHOS_REAL["riesgo_por_operacion_pct"])
        self.assertEqual(lim["max_posiciones"], TECHOS_REAL["max_posiciones_abiertas"])
        self.assertEqual(lim["perdida_diaria_pct"], TECHOS_REAL["perdida_diaria_max_pct"])


class Niveles(unittest.TestCase):
    def test_universo_separa_mercados_y_origen(self):
        ops = [op(1, "BTC"), op(2, "WLD", r=-1.0), op(3, "ETH", r=0.5, origen="real"), op(4, "SOL", r=-0.5)]
        d = rp.calcular(ops, PILOTO, TECHOS_REAL)
        self.assertEqual(d["universo"]["cerradas"], 2)                # BTC y SOL; el de origen real no cuenta
        self.assertEqual(d["fuera_universo"]["cerradas"], 1)
        self.assertEqual(d["simulado_total"]["cerradas"], 3)
        self.assertAlmostEqual(d["universo"]["r_total"], 0.5)

    def test_desde_la_puesta_a_cero(self):
        ops = [op(1, abre=0, cierra=1), op(2, abre=10, cierra=11)]
        d = rp.calcular(ops, PILOTO, TECHOS_REAL, desde=T0 + 5 * H)
        self.assertEqual(d["universo"]["cerradas"], 1)

    def test_max_posiciones(self):
        ops = [op(i, abre=i * 0.1, cierra=10) for i in range(5)]
        d = rp.calcular(ops, PILOTO, TECHOS_REAL)
        self.assertEqual(d["con_limites"]["cerradas"], 3)
        self.assertEqual(d["con_limites"]["descartadas"]["sin_hueco"], 2)

    def test_hueco_libre_tras_cerrar(self):
        ops = [op(i, abre=i * 0.1, cierra=1) for i in range(3)] + [op(9, abre=2, cierra=3)]
        d = rp.calcular(ops, PILOTO, TECHOS_REAL)
        self.assertEqual(d["con_limites"]["cerradas"], 4)

    def test_pnl_escalado_al_capital_del_piloto(self):
        d = rp.calcular([op(1, r=1.5)], PILOTO, TECHOS_REAL)
        self.assertAlmostEqual(d["con_limites"]["pnl_usd"], round(1.5 * 232 * 0.01, 2))

    def test_stop_corto_reduce_por_apalancamiento(self):
        # stop a 0,25 %: el 1 % de riesgo exigiría 4× > 2× → riesgo efectivo 0,5 %
        d = rp.calcular([op(1, r=1.0, stop_pct=0.25)], PILOTO, TECHOS_REAL)
        cl = d["con_limites"]
        self.assertEqual(cl["reducidas_apalancamiento"], 1)
        self.assertAlmostEqual(cl["operaciones"][0]["riesgo_pct"], 0.5)
        self.assertAlmostEqual(cl["pnl_usd"], round(232 * 0.005, 2))

    def test_freno_por_perdida_del_dia(self):
        # 3 pérdidas de −1 R (−2,32 $ cada una) el mismo día = −6,96 $ ≥ 3 % de 232 → la cuarta no entra
        ops = [op(i, r=-1.0, abre=i, cierra=i + 0.5) for i in range(3)] + [op(9, abre=5, cierra=6)]
        d = rp.calcular(ops, PILOTO, TECHOS_REAL)
        self.assertEqual(d["con_limites"]["descartadas"]["perdida_diaria"], 1)
        ops.append(op(10, abre=30, cierra=31))                      # al día siguiente vuelve a operar
        d = rp.calcular(ops, PILOTO, TECHOS_REAL)
        self.assertEqual(d["con_limites"]["cerradas"], 4)

    def test_parada_por_perdida_maxima(self):
        piloto = dict(PILOTO, perdida_max_usd=5)
        ops = [op(i, r=-1.0, abre=i * 30, cierra=i * 30 + 1) for i in range(4)]
        d = rp.calcular(ops, piloto, TECHOS_REAL)
        cl = d["con_limites"]
        self.assertEqual(cl["cerradas"], 3)                         # −6,96 $ tras la tercera ≤ −5 $
        self.assertEqual(cl["descartadas"]["piloto_parado"], 1)
        self.assertIsNotNone(cl["parado_ts"])

    def test_abierta_ocupa_hueco(self):
        ops = [op(i, abre=i * 0.1, estado="abierta") for i in range(3)] + [op(9, abre=50, cierra=51)]
        d = rp.calcular(ops, PILOTO, TECHOS_REAL)
        self.assertEqual(d["con_limites"]["abiertas"], 3)
        self.assertEqual(d["con_limites"]["descartadas"]["sin_hueco"], 1)

    def test_reglas_real_sin_promovidas_no_opera_nada(self):
        ops = [op(1), op(2, via="cerebro_exploracion", abre=2, cierra=3)]
        d = rp.calcular(ops, PILOTO, TECHOS_REAL, promovidas=[])
        rr = d["reglas_real"]
        self.assertEqual(rr["cerradas"], 0)
        self.assertEqual(rr["fuera_por_via"], 1)
        self.assertEqual(rr["fuera_por_promocion"], 1)

    def test_reglas_real_solo_vias_del_real(self):
        ops = [op(1, via="memoria"), op(2, via="exploracion_amplia", abre=2, cierra=3),
               op(3, via="cartera_funding", abre=4, cierra=5), op(4, via="cerebro", abre=6, cierra=7)]
        d = rp.calcular(ops, PILOTO, TECHOS_REAL, promovidas=["ruptura_4h"])
        self.assertEqual(d["reglas_real"]["cerradas"], 2)
        self.assertEqual(set(d["reglas_real"]["por_via"]), {"memoria", "cerebro"})

    def test_mercados_comodin(self):
        d = rp.calcular([op(1, "WLD")], dict(PILOTO, mercados=["*"]), TECHOS_REAL)
        self.assertEqual(d["universo"]["cerradas"], 1)

    def test_fechas_en_texto_iso(self):
        o = op(1)
        o["abierta_ts"], o["cerrada_ts"] = "2026-10-23T12:01:27.633Z", "2026-10-23T14:49:37.906Z"
        d = rp.calcular([o], PILOTO, TECHOS_REAL)
        self.assertEqual(d["con_limites"]["cerradas"], 1)

    def test_no_cambia_las_operaciones(self):
        ops = [op(1), op(2, abre=2, cierra=3)]
        antes = [dict(o) for o in ops]
        rp.calcular(ops, PILOTO, TECHOS_REAL, promovidas=["ruptura_4h"])
        self.assertEqual(ops, antes)


class SinEfecto(unittest.TestCase):
    def test_clasificado_sin_efecto_y_sin_uso_en_decisiones(self):
        import os
        import promocion
        self.assertIn("replica_piloto.py", promocion.ARCHIVOS_SIN_EFECTO)
        raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        for nombre in promocion.ARCHIVOS_CODIGO:
            ruta = os.path.join(raiz, nombre)
            if os.path.exists(ruta):
                with open(ruta, encoding="utf-8") as f:
                    texto = f.read()
                self.assertNotIn("import replica_piloto", texto, nombre)
                self.assertNotIn("from replica_piloto", texto, nombre)


if __name__ == "__main__":
    unittest.main()
