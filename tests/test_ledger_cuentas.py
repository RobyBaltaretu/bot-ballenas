"""P02-T01: ledgers principal, sombra y carry separados lógicamente. Cada evento lleva cuenta, experimento y
naturaleza; lo hipotético nunca se suma al efectivo ni al PnL principal; los eventos v1 se migran igual al leer."""
import json
import os
import shutil
import tempfile
import unittest

import ledger as lg
from ledger import Ledger


class Cuentas(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.l = Ledger(self.dir)

    def _operacion(self, tid, origen, pnl, estimado=False):
        extra = {"estimado": True} if estimado else {}
        self.l.registrar("senal", tid, origen, moneda="ETH", lado="L", estrategia="x_4h")
        self.l.registrar("fill", tid, origen, rol="entrada", px=100.0, sz=1.0, comision=0.0, fill_id=tid + "e", **extra)
        self.l.registrar("fill", tid, origen, rol="salida", px=100.0 + pnl, sz=1.0, comision=0.0, pnl_cerrado=pnl,
                         fill_id=tid + "s", **extra)
        self.l.registrar("cierre", tid, origen, causa="tp", cierre_id=tid + "c", **extra)

    def test_cada_evento_lleva_cuenta_naturaleza_y_experimento(self):
        ev = self.l.registrar("fill", "t", "simulado", estrategia="x_4h", rol="entrada")
        self.assertEqual((ev["cuenta"], ev["naturaleza"], ev["experimento"]), ("principal", "FILL_REALISTA", "x_4h"))
        self.assertEqual(self.l.registrar("decision", "t", "simulado")["naturaleza"], "INFORMATIVO")
        sh = self.l.registrar("shadow_resultado", "s", "shadow", estimado=True)
        self.assertEqual((sh["cuenta"], sh["naturaleza"]), ("sombra", "HIPOTETICO"))
        ca = self.l.registrar("carry_cierre", None, "simulado")
        self.assertEqual((ca["cuenta"], ca["naturaleza"]), ("carry", "FILL_REALISTA"))

    def test_no_se_puede_forzar_la_naturaleza_ni_inventar_cuentas(self):
        with self.assertRaises(lg.ErrorLedger):
            self.l.registrar("fill", "t", "shadow", naturaleza="FILL_REALISTA")
        with self.assertRaises(lg.ErrorLedger):
            self.l.registrar("fill", "t", "simulado", cuenta="otra")

    def test_lo_hipotetico_nunca_suma_al_principal(self):
        self._operacion("real1", "simulado", 10.0)
        self._operacion("sh1", "shadow", 1000.0, estimado=True)
        self._operacion("est1", "simulado", 500.0, estimado=True)      # un fill estimado contamina la operación
        self.l.registrar("carry_cierre", "carry1", "simulado", pnl_neto=77.0)
        ops, _ = self.l.operaciones()
        self.assertEqual(ops["real1"]["naturaleza"], "FILL_REALISTA")
        self.assertEqual(ops["sh1"]["naturaleza"], "HIPOTETICO")
        self.assertEqual(ops["est1"]["naturaleza"], "HIPOTETICO")
        self.assertEqual(ops["carry1"]["cuenta"], "carry")
        self.assertAlmostEqual(lg.pnl_principal(ops.values()), 10.0)
        self.assertFalse(lg.sumable_al_principal(ops["carry1"]))

    def test_migracion_v1_reproducible(self):
        v1 = [{"v": 1, "id": "a", "ts": "2026-11-01T00:00:00.000Z", "tipo": "fill", "trade_id": "t", "origen": "simulado",
               "estrategia": "x_4h"},
              {"v": 1, "id": "b", "ts": "2026-11-01T00:00:01.000Z", "tipo": "shadow_resultado", "trade_id": "s",
               "origen": "shadow", "estimado": True},
              {"v": 1, "id": "c", "ts": "2026-11-01T00:00:02.000Z", "tipo": "carry_funding", "trade_id": None,
               "origen": "simulado"}]
        with open(self.l.ruta, "w", encoding="utf-8") as fh:
            fh.write("\n".join(json.dumps(e) for e in v1) + "\n")
        antes = open(self.l.ruta, encoding="utf-8").read()
        evs, problemas = self.l.leer()
        self.assertEqual(problemas, [])
        self.assertEqual([(e["cuenta"], e["naturaleza"]) for e in evs],
                         [("principal", "FILL_REALISTA"), ("sombra", "HIPOTETICO"), ("carry", "FILL_REALISTA")])
        self.assertEqual(open(self.l.ruta, encoding="utf-8").read(), antes)        # el archivo no se reescribe
        self.assertEqual(self.l.leer()[0], evs)                                   # misma regla, mismo resultado
        self.assertEqual(lg.resumen_por_cuenta(evs), {("principal", "FILL_REALISTA"): 1, ("sombra", "HIPOTETICO"): 1,
                                                      ("carry", "FILL_REALISTA"): 1})


class PanelSinSombras(unittest.TestCase):
    def test_las_cerradas_del_panel_en_simulado_excluyen_lo_hipotetico(self):
        import panel
        ops = {"a": {"estado": "cerrada", "origen": "simulado", "cuenta": "principal", "naturaleza": "FILL_REALISTA",
                     "cerrada_ts": "2026-11-01T00:00:00Z", "pnl_neto": 5.0, "r_neto": 0.5},
               "b": {"estado": "cerrada", "origen": "simulado", "cuenta": "principal", "naturaleza": "HIPOTETICO",
                     "cerrada_ts": "2026-11-01T00:00:00Z", "pnl_neto": 900.0, "r_neto": 9.0}}
        viejo = panel.CACHE.obtener
        panel.CACHE.obtener = lambda: (ops, [])
        try:
            filas = panel.filas_cerradas("simulado")
        finally:
            panel.CACHE.obtener = viejo
        self.assertEqual([f["pnl_neto"] for f in filas], [5.0])


if __name__ == "__main__":
    unittest.main()
