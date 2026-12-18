"""Panel de tres cuentas (simplificación, 18/12/2026): `cuentas_panel` reúne principal, agresiva y TMI en un mismo modelo
y `/api/cuenta?id=…` lo sirve. Solo lectura: nada aquí decide ni escribe."""

import json
import os
import unittest

import cuentas_panel as cp
import panel
from tests import test_panel_observabilidad as obs

AHORA = 1_800_000_000          # 2027-01-15


class Utilidades(unittest.TestCase):
    def test_seg_acepta_segundos_milisegundos_e_iso(self):
        self.assertEqual(cp._seg(1_700_000_000), 1_700_000_000)
        self.assertEqual(cp._seg(1_700_000_000_000), 1_700_000_000)
        self.assertEqual(cp._seg("2026-12-18T00:00:00Z"), cp._seg("2026-12-18T00:00:00+00:00"))
        self.assertIsNone(cp._seg("no es fecha"))
        self.assertIsNone(cp._seg(None))

    def test_reducir_curva_reparte_por_tiempo(self):
        # 100 puntos diarios antiguos + 10 000 recientes cada minuto: la parte antigua no puede quedar en 1 o 2 puntos.
        diaria = [[i * 86400, 100 + i] for i in range(100)]
        reciente = [[100 * 86400 + i * 60, 300.0] for i in range(10_000)]
        r = cp.reducir_curva(diaria + reciente, 60)
        self.assertLessEqual(len(r), 62)
        self.assertEqual(r[0], [0.0, 100.0])
        self.assertEqual(r[-1][0], float(reciente[-1][0]))
        antiguos = [p for p in r if p[0] < 100 * 86400]
        self.assertGreater(len(antiguos), 40)
        self.assertEqual([p[0] for p in r], sorted(p[0] for p in r))

    def test_estadistica(self):
        e = cp.estadistica([{"r": 1.0, "pnl_usd": 2.0}, {"r": -0.5, "pnl_usd": -1.0}, {"r": None, "pnl_usd": 0.5}])
        self.assertEqual(e["n"], 3)
        self.assertEqual(e["con_r"], 2)
        self.assertAlmostEqual(e["pnl_usd"], 1.5)
        self.assertAlmostEqual(e["r_media"], 0.25)

    def test_freno_marca_aviso_y_limite(self):
        self.assertEqual(cp._freno("x", -1.0, -10, "%")["estado"], "ok")
        self.assertEqual(cp._freno("x", -7.5, -10, "%")["estado"], "aviso")
        self.assertEqual(cp._freno("x", -10.0, -10, "%")["estado"], "mal")


class Principal(unittest.TestCase):
    def datos(self, **extra):
        pd = {"ts": AHORA - 30, "modo": "simulado", "saldo": 250.0, "saldo_inicial": 232.0, "saldo_maximo": 260.0,
              "saldo_inicio_dia": 248.0, "historial_saldo": [[AHORA - 3600, 249.0], [AHORA - 60, 250.0]],
              "posiciones": [{"trade_id": "op-1", "moneda": "BTC", "lado": "L", "estrategia": "ruptura_4h",
                              "entrada": 100.0, "sl": 95.0, "tpf": 110.0, "precio_mark": 102.0,
                              "pnl_no_realizado": 2.0, "riesgo_usd": 2.5, "abierta_ts": AHORA - 7200}],
              "limites": {"dia": {"valor_pct": 0.8, "limite_pct": -3}, "riesgo_abierto": {"valor_pct": 1.0, "limite_pct": 3}},
              "limites_vigentes": {"riesgo_por_operacion_pct": 1.0, "max_posiciones": 3},
              "prerregistros": {"ruptura_4h_v2": {"clave": "ruptura_4h_v2", "n": 4, "muestra": 300, "estado": "acumulando"}}}
        pd.update(extra)
        return pd

    def test_modelo_completo(self):
        ops = [{"trade_id": "op-0", "moneda": "ETH", "lado": "C", "estrategia": "ruptura_4h", "pnl_neto": -1.2,
                "r_neto": -0.5, "causa_salida": "stop", "abierta_ts": "2026-12-10T00:00:00Z",
                "cerrada_ts": "2026-12-11T00:00:00Z"}]
        pqn = {"ventanas": {"7d": {"motivos": [["regla 0 · contra el régimen de BTC", 3], ["contra el régimen de BTC", 2]],
                                   "motivos_sombra": [["estrategia apagada", 9]], "sombra": 9}}}
        cfg = {"estados_estrategia": {"estrategias": {"ruptura_4h": "SIMULADO_VALIDACION"}, "riesgo_max_pct": {"ruptura_4h": 1.0}}}
        c = cp.principal(self.datos(), ops, pqn, cfg, ahora=AHORA, bot_vivo=True,
                         curva_diaria=[{"ts": "2026-10-28T22:44:56Z", "equity": 232}])
        self.assertEqual(c["id"], "principal")
        self.assertEqual(c["estado"]["codigo"], "activa")
        self.assertEqual(c["valor"], 250.0)
        self.assertEqual(c["rend_usd"], 18.0)
        self.assertEqual(c["hoy_usd"], 2.0)
        self.assertEqual(c["curva"][0][1], 232)                     # la curva diaria va delante de historial_saldo
        self.assertEqual(c["abiertas"][0]["r"], 0.8)
        self.assertEqual(c["abiertas"][0]["href"], "#/operacion/op-1")
        self.assertEqual(c["cerradas"][0]["hasta"], cp._seg("2026-12-11T00:00:00Z"))
        self.assertEqual([e["clave"] for e in c["estrategias"]], ["ruptura_4h"])
        self.assertEqual(c["estrategias"][0]["prerregistro"]["n"], 4)
        # el mismo motivo con y sin «regla N ·» se junta
        self.assertEqual(c["descartes"][0], ["regla 0 · contra el régimen de BTC", 5])
        self.assertEqual(c["sombra"]["n"], 9)
        self.assertTrue(c["reglas"][0].startswith("0."))
        posiciones = [f for f in c["frenos"] if f["nombre"] == "Posiciones abiertas"][0]
        self.assertEqual(posiciones["explicacion"], "Como mucho 3.")

    def test_estados(self):
        self.assertEqual(cp.principal({}, [])["estado"]["codigo"], "sin_datos")
        self.assertEqual(cp.principal(self.datos(), [], bot_vivo=False)["estado"]["codigo"], "parada")
        c = cp.principal(self.datos(bloqueos=["pausa manual"]), [], bot_vivo=True)
        self.assertEqual(c["estado"]["codigo"], "pausa")
        self.assertIn("pausa manual", c["estado"]["motivo"])

    def test_resumen_no_lleva_la_historia(self):
        r = cp.resumen(cp.principal(self.datos(), [], ahora=AHORA))
        self.assertNotIn("cerradas", r)
        self.assertEqual(r["prerregistros"][0]["estrategia"], "Ruptura 4 h")
        self.assertLessEqual(len(r["curva"]), 90)


class Agresiva(unittest.TestCase):
    def test_solo_la_pierna_de_la_cuenta(self):
        ag = {"ts": AHORA, "estado": "activo",
              "agresiva": {"equity_usd": 200.0, "inicial_usd": 232.0, "pico_usd": 250.0, "equity_dia_usd": 210.0},
              "criterios": {"riesgo_pct": 5, "freno_diario_pct": 15, "freno_caida_pct": 50, "quiebra_pct": 10, "max_abiertas": 3},
              "abiertas": [{"id": "s1", "coin": "SOL", "lado": 1, "regla": "ruptura_15m", "abierta_ms": AHORA * 1000,
                            "agresiva": {"entrada": 10, "stop": 9.8, "objetivos": [10.1, 10.3], "r_actual": 0.4, "apal": 20},
                            "velas": {"15m": [[1, 1, 1, 1, 1]]}},
                           {"id": "s2", "coin": "ETH", "lado": -1, "regla": "ruptura_15m", "gemela": {"entrada": 1}}],
              "cerradas": [{"id": "s0", "coin": "BTC", "lado": 1, "regla": "ruptura_15m",
                            "agresiva": {"pnl_usd": -3.0, "r": -1.0, "salida": "stop", "cerrada_ms": (AHORA - 100) * 1000}}],
              "descartadas": [{"t": AHORA - 60, "motivo": "stop corto: 1,1 %"}, {"t": AHORA - 30 * 86400, "motivo": "viejo"}]}
        c = cp.agresiva(ag, ahora=AHORA)
        self.assertEqual([a["id"] for a in c["abiertas"]], ["s1"])          # la gemela no es esta cuenta
        self.assertEqual(c["abiertas"][0]["objetivo"], 10.3)
        self.assertEqual(c["abiertas"][0]["velas_seg"], 900000)
        self.assertEqual(c["stats"]["n"], 1)
        self.assertEqual(c["descartes"], [["stop corto", 1]])               # solo los últimos 7 días
        dia = [f for f in c["frenos"] if f["nombre"] == "Pérdida del día"][0]
        self.assertAlmostEqual(dia["valor"], -4.76, places=2)
        self.assertEqual(c["hoy_usd"], -10.0)


class Tmi(unittest.TestCase):
    def test_cuenta_tmi(self):
        t = {"ts": AHORA, "estado": "activo", "cuenta": {"equity_usd": 231.0, "inicial_usd": 232.0},
             "config_ejecucion": {"riesgo_pct": 0.5, "max_abiertas": 3, "freno_diario_pct": 15, "freno_caida_pct": 50},
             "curva": [[AHORA - 2 * 86400, 232.0], [AHORA - 100, 231.0]],
             "cerradas": [{"id": "t1", "coin": "XMR", "lado": 1, "r": -1.1, "pnl_usd": -1.2, "t_salida": AHORA - 50}],
             "senales": [{"coin": "XMR", "lado": 1, "t": AHORA - 10, "estado": "descartada", "motivo": "sin hueco"}]}
        c = cp.tmi(t, ahora=AHORA)
        self.assertEqual(c["valor"], 231.0)
        self.assertEqual(c["pico"], 232.0)
        self.assertEqual(c["descartes"], [["sin hueco", 1]])
        self.assertEqual(c["sombra"]["senales"][0]["moneda"], "XMR")


class Endpoint(obs.Panel):
    def test_api_cuenta(self):
        with open(os.path.join(self.dir, "tmi_estado.json"), "w", encoding="utf-8") as fh:
            json.dump({"ts": 1, "estado": "activo", "cuenta": {"equity_usd": 230.0, "inicial_usd": 232.0}}, fh)
        for id_ in ("principal", "agresiva", "tmi"):
            st, cuerpo, _ = self.get(f"/api/cuenta?id={id_}")
            self.assertEqual(st, 200, id_)
            self.assertEqual(json.loads(cuerpo)["id"], id_)
        self.assertEqual(self.get("/api/cuenta?id=otra")[0], 404)
        st, cuerpo, _ = self.get("/api/cuenta")                         # sin id: la principal
        self.assertEqual((st, json.loads(cuerpo)["id"]), (200, "principal"))

    def test_datos_lleva_las_tres_cuentas(self):
        st, cuerpo, _ = self.get("/api/datos")
        self.assertEqual(st, 200)
        cuentas = json.loads(cuerpo)["cuentas"]
        self.assertEqual([c["id"] for c in cuentas], ["principal", "agresiva", "tmi"])

    def test_solo_lectura(self):
        antes = sorted(os.listdir(self.dir))
        self.get("/api/cuenta?id=principal")
        self.assertEqual(sorted(os.listdir(self.dir)), antes)
        self.assertIn("cuentas_panel.py", __import__("promocion").ARCHIVOS_SIN_EFECTO)


if __name__ == "__main__":
    unittest.main()
