"""F1-06 (A3-U-001, A1-Q-007, A3-U-008, A3-U-007, A3-U-019): «¿cuánto gana?» tiene una sola respuesta. Inicio, Historial,
«Por vía» e informe cuentan las mismas operaciones con la misma regla (ledger.resumen_cuenta) y cuadran con el saldo;
el precio y el deslizamiento de entrada se calculan sin la ampliación. Datos sintéticos (ninguna operación real)."""

import json
import os
import time
from datetime import datetime, timezone

import panel
from ledger import Ledger, resumen_cuenta
from tests.test_panel_observabilidad import Panel


def load_tests(loader, tests, pattern):
    # Solo las pruebas propias: las heredadas de Panel no cuentan con las operaciones de más de este escenario.
    import unittest
    return unittest.TestSuite(UnaSolaCifra(n) for n in sorted(vars(UnaSolaCifra)) if n.startswith("test_"))


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


class UnaSolaCifra(Panel):
    def setUp(self):
        super().setUp()
        lg = Ledger(os.path.join(self.dir, "registro"))
        # Antes de la puesta a cero (no está en el saldo actual): no cuenta en ninguna vista.
        antes = time.time() - 2 * 86400
        with open(lg.ruta, "a", encoding="utf-8") as fh:
            for i, (tipo, extra) in enumerate((("senal", {"moneda": "BTC", "lado": "L", "estrategia": "x", "precio": 10.0}),
                                                ("decision", {"aprobada": True, "motivos": []}),
                                                ("fill", {"rol": "entrada", "px": 10.0, "sz": 1.0, "comision": 0.0}),
                                                ("cierre", {"causa": "objetivo", "pnl_bruto": 10.0}))):
                nat = "INFORMATIVO" if tipo in ("senal", "decision") else "FILL_REALISTA"
                fh.write(json.dumps(dict({"v": 2, "id": f"viejo{i}", "ts": iso(antes + i), "tipo": tipo,
                                          "trade_id": "op-vieja", "origen": "simulado", "cuenta": "principal",
                                          "naturaleza": nat, "experimento": None}, **extra)) + "\n")
        os.makedirs(os.path.join(self.dir, "archivo_reinicios",
                                 time.strftime("%Y%m%dT%H%M%SZ", time.gmtime(time.time() - 86400))))
        # XMR ampliada: entrada 0,081 a 453,35 y ampliación 0,04 a 406,10 (como op-20261126160220-6f8b7a).
        lg.registrar("senal", "op-xmr", "simulado", moneda="XMR", lado="L", estrategia="ruptura_4h", precio=452.26)
        lg.registrar("decision", "op-xmr", "simulado", aprobada=True, motivos=[])
        lg.registrar("fill", "op-xmr", "simulado", rol="entrada", px=453.35, sz=0.081, comision=0.01)
        lg.registrar("proteccion", "op-xmr", "simulado", clase="stop", accion="colocado", trigger=420.0, riesgo_usd=2.7)
        lg.registrar("fill", "op-xmr", "simulado", rol="ampliacion", px=406.10, sz=0.04, comision=0.01)
        lg.registrar("cierre", "op-xmr", "simulado", causa="stop", pnl_bruto=5.0)
        # Resultado desconocido: cuenta en n, no en el neto.
        lg.registrar("fill", "op-inc", "simulado", rol="entrada", px=1.0, sz=1.0, comision=0.0)
        lg.registrar("cierre", "op-inc", "simulado", causa="huérfana", contabilidad="incompleta")
        # Entrada que nunca se llenó: «no ejecutada», fuera de los KPIs.
        lg.registrar("senal", "op-nada", "simulado", moneda="SOL", lado="S", estrategia="ruptura_4h", precio=100.0)
        lg.registrar("decision", "op-nada", "simulado", aprobada=True, motivos=[])
        lg.registrar("cierre", "op-nada", "simulado", causa="entrada sin ejecutar")
        # Abierta (entrada completada): en la vista es «abierta», no «completada».
        lg.registrar("fill", "op-abierta", "simulado", rol="entrada", px=2.0, sz=1.0, comision=0.0)
        # Con un fill estimado: hipotética, aparte (P02-T01), pero el saldo simulado sí la recogió.
        lg.registrar("fill", "op-est", "simulado", rol="entrada", px=3.0, sz=1.0, comision=0.0, estimado=True)
        lg.registrar("cierre", "op-est", "simulado", causa="stop", pnl_bruto=1.5)
        panel.CACHE = panel.CacheLedger()
        # op-1 (de la base): −1,00 − 0,05; op-xmr: +5,00 − 0,02; op-est: +1,50 (aparte).
        self.neto_esperado = round(-1.05 + 4.98, 4)
        self.saldo_menos_inicial = round(self.neto_esperado + 1.5, 4)

    def test_las_cuatro_vistas_dan_lo_mismo_y_cuadran_con_el_saldo(self):
        inicio = json.loads(self.get("/api/datos")[1])["cerradas"]["Todo"]
        vias = json.loads(self.get("/api/vias")[1])["total"]
        informe = json.loads(self.get("/api/objetivo")[1])["analista"]
        hist = json.loads(self.get("/api/operaciones?origen=simulado&ambito=puesta&solo_ejecutadas=1")[1])["resumen"]
        ns = {"inicio": inicio["n"], "vias": vias["n"], "informe": informe["cerradas"], "historial": hist["cerradas"]}
        netos = {"inicio": inicio["pnl"], "vias": vias["pnl"], "informe": informe["total"]["pnl_usd"],
                 "historial": hist["pnl_neto"]}
        self.assertEqual(set(ns.values()), {3}, ns)                        # op-1, op-xmr y la de resultado desconocido
        for k, v in netos.items():
            self.assertAlmostEqual(v, self.neto_esperado, places=2, msg=k)
        self.assertEqual((inicio["desconocidas"], vias["desconocidas"], hist["desconocidas"]), (1, 1, 1))
        self.assertEqual((inicio["no_ejecutadas"], hist["no_ejecutadas"]), (1, 1))
        self.assertEqual((inicio["hipoteticas"], inicio["pnl_hipotetico"]), (1, 1.5))
        self.assertAlmostEqual(inicio["pnl"] + inicio["pnl_hipotetico"], self.saldo_menos_inicial, places=4)
        self.assertIsNotNone(inicio["desde"])                                # el ámbito va con la cifra

    def test_todo_el_registro_incluye_lo_anterior_a_la_puesta(self):
        hist = json.loads(self.get("/api/operaciones?origen=simulado&solo_ejecutadas=1")[1])["resumen"]
        self.assertEqual(hist["cerradas"], 4)
        self.assertAlmostEqual(hist["pnl_neto"], self.neto_esperado + 10.0, places=2)

    def test_entrada_original_sin_la_ampliacion(self):
        ops, _ = panel.CACHE.obtener()
        op = ops["op-xmr"]
        self.assertAlmostEqual(op["precio_entrada_original"], 453.35)
        self.assertAlmostEqual(op["tam_entrada_original"], 0.081)
        self.assertAlmostEqual(op["precio_medio_entrada"], (453.35 * 0.081 + 406.10 * 0.04) / 0.121, places=6)
        self.assertAlmostEqual(op["deslizamiento_entrada_pct"] * 100, 24.1, delta=0.3)     # ≈ 24 pb (A1-Q-007)
        fila = next(f for f in json.loads(self.get("/api/operaciones?origen=simulado")[1])["filas"]
                    if f["trade_id"] == "op-xmr")
        self.assertAlmostEqual(fila["precio_entrada_original"], 453.35)
        import replica_piloto
        self.assertAlmostEqual(replica_piloto._distancia_stop(op), 2.7 / (453.35 * 0.081))

    def test_estados_de_la_vista(self):
        filas = {f["trade_id"]: f for f in json.loads(self.get("/api/operaciones?origen=simulado")[1])["filas"]}
        self.assertEqual(filas["op-abierta"]["estado_vista"], "abierta")
        self.assertEqual(filas["op-nada"]["estado_vista"], "no_ejecutada")
        self.assertEqual(filas["op-xmr"]["estado_vista"], "cerrada")
        solo = json.loads(self.get("/api/operaciones?origen=simulado&estado=no_ejecutada")[1])["filas"]
        self.assertEqual([f["trade_id"] for f in solo], ["op-nada"])

    def test_resumen_cuenta_directo(self):
        ops, _ = panel.CACHE.obtener()
        r = resumen_cuenta(ops.values(), "real")
        self.assertEqual(r["n"], 0)                                          # otro modo no se mezcla

    def test_grafico_y_resultado_sin_caida_falsa(self):
        raiz = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "panel_web", "assets", "js")
        with open(os.path.join(raiz, "formato.js"), encoding="utf-8") as fh:
            fmt = fh.read()
        with open(os.path.join(raiz, "grafico.js"), encoding="utf-8") as fh:
            gra = fh.read()
        with open(os.path.join(raiz, "vistas", "cuenta.js"), encoding="utf-8") as fh:
            cuenta = fh.read()
        self.assertIn("Math.abs(Number(v)) < 0.5 * 10 ** -dec", fmt)
        self.assertIn("rangoMin > 0 && max - min < rangoMin", gra)
        self.assertIn("rangoMin:", cuenta)
        # 18/12/2026: la curva de cada cuenta termina en la cifra que se enseña (cuentas_panel._cuenta).
        import cuentas_panel
        c = cuentas_panel.principal({"ts": 1000, "saldo": 269.814, "saldo_inicial": 232,
                                     "historial_saldo": [[100, 268.0], [900, 269.80]]}, [])
        self.assertEqual(c["curva"][-1], [1000, 269.81])
        self.assertEqual(c["valor"], 269.81)


if __name__ == "__main__":
    import unittest
    unittest.main()
