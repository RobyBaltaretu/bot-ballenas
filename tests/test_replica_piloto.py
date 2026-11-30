"""Réplica del piloto real (replica_piloto.py, 29/11/2026; dimensionado del real desde el 30/11, RA-03): solo mide qué
habría podido abrir el piloto real con las operaciones del simulado. Sin red."""
import json
import unittest
from datetime import datetime, timezone

import replica_piloto as rp
import riesgo
from riesgo import TECHOS_REAL
from tests.comunes import config

PILOTO = {"capital_max_usd": 232, "riesgo_por_operacion_pct": 1.0, "riesgo_abierto_max_pct": 3.0,
          "max_posiciones_abiertas": 3, "perdida_max_usd": 46, "apalancamiento_max": 2,
          "mercados": ["BTC", "ETH", "SOL"]}
TODO = dict(PILOTO, mercados=["*"])
MONEDAS = ["BTC", "ETH", "SOL", "AVAX", "LINK"]
H = 3600.0
T0 = 1_800_000_000.0 - (1_800_000_000.0 % 86400)  # medianoche UTC
# horas desde T0 hasta el primer lunes 00:00 UTC (semana ISO)
LUNES = ((7 - datetime.fromtimestamp(T0, timezone.utc).weekday()) % 7) * 24


def op(i, moneda="BTC", r=1.0, abre=0.0, cierra=1.0, via="memoria", estrategia="ruptura_4h", estado="cerrada",
       stop_pct=2.0, origen="simulado"):
    pe, te = 100.0, 1.0
    return {"trade_id": f"op-{i}", "origen": origen, "moneda": moneda, "lado": "L", "estrategia": estrategia,
            "via": via, "estado": estado, "abierta_ts": T0 + abre * H,
            "cerrada_ts": (T0 + cierra * H) if estado == "cerrada" else None,
            "r_neto": r if estado == "cerrada" else None, "pnl_neto": r * 2.0 if estado == "cerrada" else None,
            "precio_medio_entrada": pe, "tam_entrada": te, "riesgo_inicial_usd": pe * te * stop_pct / 100}


def dim_real(stop_pct, capital=232.0):
    """Lo que dimensionaría el real con el piloto de las pruebas."""
    c, r = rp.contexto_real(PILOTO, TECHOS_REAL)
    return riesgo.dimensionar(capital, capital, 100.0, stop_pct, rp.SZ_DECIMALES, rp.APAL_MAX_MERCADO, c, limites=r)


class Limites(unittest.TestCase):
    def test_gana_el_mas_prudente(self):
        lim = rp.limites(dict(PILOTO, riesgo_por_operacion_pct=3.0, max_posiciones_abiertas=6), TECHOS_REAL)
        self.assertEqual(lim["riesgo_pct"], TECHOS_REAL["riesgo_por_operacion_pct"])
        self.assertEqual(lim["max_posiciones"], TECHOS_REAL["max_posiciones_abiertas"])
        self.assertEqual(lim["perdida_diaria_pct"], TECHOS_REAL["perdida_diaria_max_pct"])

    def test_contexto_en_real_con_los_techos(self):
        c, r = rp.contexto_real(dict(PILOTO, riesgo_por_operacion_pct=3.0), TECHOS_REAL, config())
        self.assertEqual(c["modo"], "real")
        self.assertEqual(r["riesgo_por_operacion_pct"], 1.0)
        self.assertEqual(r["apalancamiento_max"], 2)
        self.assertEqual(r["perdida_diaria_max_pct"], TECHOS_REAL["perdida_diaria_max_pct"])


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
        ops = [op(i, MONEDAS[i], abre=i * 0.1, cierra=10) for i in range(5)]
        d = rp.calcular(ops, TODO, TECHOS_REAL)
        self.assertEqual(d["con_limites"]["cerradas"], 3)
        self.assertEqual(d["con_limites"]["descartadas"]["sin_hueco"], 2)

    def test_hueco_libre_tras_cerrar(self):
        ops = [op(i, MONEDAS[i], abre=i * 0.1, cierra=1) for i in range(3)] + [op(9, "DOGE", abre=2, cierra=3)]
        d = rp.calcular(ops, TODO, TECHOS_REAL)
        self.assertEqual(d["con_limites"]["cerradas"], 4)

    def test_misma_moneda_no_cabe_por_exposicion(self):
        # el real lleva una operación por moneda; dos de ~100 $ en BTC aún caben (100 % del valor), la tercera no
        ops = [op(i, "BTC", abre=i * 0.1, cierra=10) for i in range(3)]
        d = rp.calcular(ops, PILOTO, TECHOS_REAL)
        self.assertEqual(d["con_limites"]["descartadas"]["exposicion"], 1)

    def test_pnl_con_el_tamano_del_real(self):
        d = rp.calcular([op(1, r=1.5)], PILOTO, TECHOS_REAL)
        self.assertAlmostEqual(d["con_limites"]["pnl_usd"], round(1.5 * dim_real(2.0)["riesgo_stop_usd"], 2))
        self.assertLess(d["con_limites"]["operaciones"][0]["riesgo_pct"], 1.0)   # los costes también restan

    def test_stop_corto_limitado_por_el_margen(self):
        # stop a 0,25 %: el margen máximo por operación (35 % × 2×) deja el riesgo en 0,7 × 0,25 = 0,175 %
        d = rp.calcular([op(1, r=1.0, stop_pct=0.25)], PILOTO, TECHOS_REAL)
        cl = d["con_limites"]
        self.assertEqual(cl["reducidas_apalancamiento"], 1)
        self.assertEqual(cl["operaciones"][0]["limitado_por"], "margen")
        self.assertAlmostEqual(cl["operaciones"][0]["riesgo_pct"], 0.175, places=2)
        self.assertAlmostEqual(cl["pnl_usd"], round(dim_real(0.25)["riesgo_stop_usd"], 2))

    def test_stop_fuera_de_limites_no_entra(self):
        d = rp.calcular([op(1, stop_pct=0.1)], PILOTO, TECHOS_REAL)          # sl_min_pct 0,25 %
        self.assertEqual(d["con_limites"]["descartadas"]["tamano"], 1)
        self.assertEqual(d["con_limites"]["cerradas"], 0)

    def test_freno_por_perdida_del_dia(self):
        # dos pérdidas de −2 R (≈ −4,1 $ cada una) el mismo día pasan del 3 % de 232 → la tercera no entra
        ops = [op(i, r=-2.0, abre=i, cierra=i + 0.5) for i in range(2)] + [op(9, abre=5, cierra=6)]
        d = rp.calcular(ops, PILOTO, TECHOS_REAL)
        self.assertEqual(d["con_limites"]["descartadas"]["perdida_diaria"], 1)
        ops.append(op(10, abre=30, cierra=31))                      # al día siguiente vuelve a operar
        d = rp.calcular(ops, PILOTO, TECHOS_REAL)
        self.assertEqual(d["con_limites"]["cerradas"], 3)

    def test_freno_por_perdida_de_la_semana(self):
        c = config(riesgo__perdida_semanal_max_pct=4)
        lun = LUNES
        ops = [op(1, r=-2.5, abre=lun, cierra=lun + 1),            # lunes ≈ −2,2 % (no llega al freno del día)
               op(2, r=-2.5, abre=lun + 24, cierra=lun + 25),      # martes: la semana pasa del −4 %
               op(3, abre=lun + 48, cierra=lun + 49),              # miércoles: frenada
               op(4, abre=lun + 7 * 24, cierra=lun + 7 * 24 + 1)]  # lunes siguiente: vuelve a operar
        d = rp.calcular(ops, PILOTO, TECHOS_REAL, cfg=c)
        self.assertEqual(d["con_limites"]["descartadas"]["perdida_semanal"], 1)
        self.assertEqual(d["con_limites"]["descartadas"]["perdida_diaria"], 0)
        self.assertEqual(d["con_limites"]["cerradas"], 3)
        self.assertEqual(d["limites"]["perdida_semanal_pct"], 4)

    def test_freno_por_caida_desde_el_maximo(self):
        c = config(riesgo__drawdown_max_pct=3)
        piloto = dict(PILOTO, perdida_max_usd=1000)
        ops = [op(1, r=3.0, abre=0, cierra=1),                      # sube a ≈ 238 $
               op(2, "ETH", r=-4.0, abre=24, cierra=25),           # cae ≈ 3,5 % desde el máximo
               op(3, "SOL", abre=48, cierra=49)]                   # frenada por la caída
        d = rp.calcular(ops, piloto, TECHOS_REAL, cfg=c)
        self.assertEqual(d["con_limites"]["descartadas"]["caida_maxima"], 1)
        self.assertEqual(d["con_limites"]["cerradas"], 2)

    def test_maximo_de_operaciones_del_dia(self):
        c = config(riesgo__max_operaciones_dia=2)
        ops = [op(i, r=0.5, abre=i, cierra=i + 0.5) for i in range(3)] + [op(9, abre=30, cierra=31)]
        d = rp.calcular(ops, PILOTO, TECHOS_REAL, cfg=c)
        self.assertEqual(d["con_limites"]["descartadas"]["max_operaciones_dia"], 1)
        self.assertEqual(d["con_limites"]["cerradas"], 3)

    def test_pausa_tras_perdidas_seguidas(self):
        c = config(riesgo__pausa_tras_perdidas_seguidas=2, riesgo__minutos_pausa_tras_racha=120)
        ops = [op(1, r=-0.5, abre=0, cierra=1), op(2, r=-0.5, abre=1.5, cierra=2),
               op(3, abre=2.5, cierra=3),                          # dentro de la pausa de 2 h
               op(4, abre=5, cierra=6)]                            # pasada la pausa
        d = rp.calcular(ops, PILOTO, TECHOS_REAL, cfg=c)
        self.assertEqual(d["con_limites"]["descartadas"]["pausa_racha"], 1)
        self.assertEqual(d["con_limites"]["cerradas"], 3)

    def test_parada_por_perdida_maxima(self):
        piloto = dict(PILOTO, perdida_max_usd=5)
        ops = [op(i, r=-1.0, abre=i * 30, cierra=i * 30 + 1) for i in range(4)]
        d = rp.calcular(ops, piloto, TECHOS_REAL)
        cl = d["con_limites"]
        self.assertEqual(cl["cerradas"], 3)                         # ≈ −6,2 $ tras la tercera ≤ −5 $
        self.assertEqual(cl["descartadas"]["piloto_parado"], 1)
        self.assertIsNotNone(cl["parado_ts"])

    def test_parada_cierra_lo_abierto(self):
        piloto = dict(PILOTO, perdida_max_usd=3)
        ops = [op(1, "ETH", abre=0, estado="abierta"),
               op(2, "BTC", r=-1.0, abre=1, cierra=2), op(3, "SOL", r=-1.0, abre=3, cierra=4)]
        d = rp.calcular(ops, piloto, TECHOS_REAL)
        cl = d["con_limites"]
        self.assertEqual(cl["parado_ts"], T0 + 4 * H)
        self.assertEqual(cl["abiertas"], 0)
        self.assertEqual(cl["cerradas_por_parada"], 1)
        self.assertEqual(cl["sin_resultado"], 1)                    # su resultado no se conoce
        eth = next(o for o in cl["operaciones"] if o["moneda"] == "ETH")
        self.assertEqual((eth["estado"], eth["cerrada_ts"], eth["cerrada_por"]),
                         ("cerrada", T0 + 4 * H, "parada_piloto"))

    def test_abierta_ocupa_hueco(self):
        ops = [op(i, MONEDAS[i], abre=i * 0.1, estado="abierta") for i in range(3)] + [op(9, "BTC", abre=50, cierra=51)]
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
        d = rp.calcular([op(1, "WLD")], TODO, TECHOS_REAL)
        self.assertEqual(d["universo"]["cerradas"], 1)

    def test_fechas_en_texto_iso(self):
        o = op(1)
        o["abierta_ts"], o["cerrada_ts"] = "2026-10-23T12:01:27.633Z", "2026-10-23T14:49:37.906Z"
        d = rp.calcular([o], PILOTO, TECHOS_REAL)
        self.assertEqual(d["con_limites"]["cerradas"], 1)

    def test_no_cambia_las_operaciones_ni_la_config(self):
        ops = [op(1), op(2, abre=2, cierra=3)]
        antes = [dict(o) for o in ops]
        c = config()
        c_antes = json.dumps(c, sort_keys=True)
        rp.calcular(ops, PILOTO, TECHOS_REAL, promovidas=["ruptura_4h"], cfg=c)
        self.assertEqual(ops, antes)
        self.assertEqual(json.dumps(c, sort_keys=True), c_antes)            # sigue en simulado

    def test_config_incompleta_como_la_del_panel(self):
        # el panel pasa config.json sin los valores por defecto: lo que falta sale de configuracion.DEFECTOS
        c = {"modo": "simulado", "riesgo": {"drawdown_max_pct": 3}}
        piloto = dict(PILOTO, perdida_max_usd=1000)
        ops = [op(1, r=3.0, abre=0, cierra=1), op(2, "ETH", r=-4.0, abre=24, cierra=25), op(3, "SOL", abre=48, cierra=49)]
        d = rp.calcular(ops, piloto, TECHOS_REAL, cfg=c)
        self.assertEqual(d["con_limites"]["descartadas"]["caida_maxima"], 1)
        self.assertEqual(c, {"modo": "simulado", "riesgo": {"drawdown_max_pct": 3}})

    def test_dice_lo_que_no_replica(self):
        d = rp.calcular([], PILOTO, TECHOS_REAL)
        self.assertTrue(d["no_replica"])
        self.assertIn("REALIZADO", d["nota"])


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
