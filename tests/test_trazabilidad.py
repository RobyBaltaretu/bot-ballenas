"""P02-T02: ficha de trazabilidad por señal, reconstruida offline del ledger, con esquema versionado e IDs idempotentes."""
import json
import shutil
import tempfile
import unittest

import trazabilidad as tz
from ledger import Ledger


class Trazabilidad(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.l = Ledger(self.dir)

    def _completa(self, tid="op-1", con_stop=True):
        L = self.l
        L.registrar("senal", tid, "simulado", moneda="ETH", lado="L", estrategia="ruptura_4h", version="3",
                    motivo="ruptura", precio=100.0, sl_pct=2.0, huella_estrategia="abc123",
                    contexto={"vela_ts": 1_795_000_000, "btc_alcista": True, "rasgos": {"fuerza": 1.2, "base_pct": -0.1},
                              "externos": {"ballenas_frescas": False}})
        L.registrar("decision", tid, "simulado", moneda="ETH", lado="L", estrategia="ruptura_4h", aprobada=True,
                    motivos=[], plan={"estado_estrategia": "SIMULADO_VALIDACION"}, cerebro={"abrir": False},
                    campo_del_futuro=42)
        L.registrar("fill", tid, "simulado", rol="entrada", px=100.5, sz=2.0, comision=0.1, fill_id=tid + "-e")
        if con_stop:
            L.registrar("proteccion", tid, "simulado", clase="stop", accion="colocado", trigger=98.5)
        L.registrar("fill", tid, "simulado", rol="salida", px=104.5, sz=2.0, comision=0.1, pnl_cerrado=8.0,
                    fill_id=tid + "-s")
        L.registrar("cierre", tid, "simulado", causa="tp_final", cierre_id=tid + "-c")

    def test_reconstruye_todas_las_cifras_de_una_operacion(self):
        self._completa()
        f = tz.fichas(self.l.leer()[0])["op-1"]
        self.assertEqual(tz.validar(f), [])
        self.assertEqual((f["estrategia"], f["version_estrategia"], f["huella_estrategia"]), ("ruptura_4h", "3", "abc123"))
        self.assertEqual((f["cuenta"], f["naturaleza"], f["estado_estrategia"]),
                         ("principal", "FILL_REALISTA", "SIMULADO_VALIDACION"))
        self.assertEqual(f["t_informacion"], 1_795_000_000)
        self.assertEqual((f["precio_teorico"], f["precio_ejecutado"]), (100.0, 100.5))
        self.assertAlmostEqual(f["deslizamiento_pct"], 0.5)
        self.assertAlmostEqual(f["comisiones_usd"], 0.2)
        self.assertAlmostEqual(f["pnl_neto_usd"], 7.8)                      # 8 − 0,2 de comisiones
        self.assertAlmostEqual(f["riesgo_inicial_usd"], 4.0)                # |100,5 − 98,5| × 2
        self.assertAlmostEqual(f["r_neto"], 1.95)
        self.assertEqual(f["base_pct"], -0.1)
        self.assertIs(f["cerebro_habria_abierto"], False)
        self.assertFalse(f["incompleta"])
        self.assertEqual(f["extra"], {"decision.campo_del_futuro": 42})      # campo desconocido: se conserva

    def test_eventos_duplicados_cuentan_una_vez(self):
        self._completa()
        with open(self.l.ruta, encoding="utf-8") as fh:
            lineas = fh.read().splitlines()
        with open(self.l.ruta, "a", encoding="utf-8") as fh:              # todo el ledger escrito dos veces
            fh.write("\n".join(lineas) + "\n")
        f = tz.fichas(self.l.leer()[0])["op-1"]
        self.assertAlmostEqual(f["pnl_neto_usd"], 7.8)
        self.assertAlmostEqual(f["comisiones_usd"], 0.2)

    def test_cierre_sin_riesgo_queda_incompleto_y_sin_inventar_r(self):
        self._completa(con_stop=False)
        evs = [e for e in self.l.leer()[0] if not (e["tipo"] == "senal")]   # tampoco hay señal con sl
        f = tz.fichas(evs)["op-1"]
        self.assertIsNone(f["r_neto"])
        self.assertTrue(f["incompleta"])
        self.assertIsNone(f["precio_teorico"])
        self.assertEqual(tz.validar(f), [])

    def test_reinicio_da_la_misma_ficha(self):
        self._completa()
        a = tz.fichas(self.l.leer()[0])
        b = tz.fichas(Ledger(self.dir).leer()[0])                            # «otro proceso» tras reiniciar
        self.assertEqual(json.dumps(a, sort_keys=True), json.dumps(b, sort_keys=True))

    def test_validar_detecta_tipos_y_campos(self):
        self._completa()
        f = dict(tz.fichas(self.l.leer()[0])["op-1"], r_neto="1.9", inventado=1)
        f.pop("lado")
        p = tz.validar(f)
        self.assertIn("falta lado", p)
        self.assertIn("r_neto: tipo str no admitido", p)
        self.assertIn("campo fuera del esquema: inventado", p)


if __name__ == "__main__":
    unittest.main()
