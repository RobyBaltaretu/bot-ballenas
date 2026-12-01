"""P11-T04: revisiones prefijadas que solo escriben informes; nunca cambian reglas, estados ni parámetros."""
import hashlib
import os
import shutil
import tempfile
import unittest
from datetime import datetime, timezone

import revisiones

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROTEGIDOS = ("config.json", "promociones.json", "preregistro_estado.json", "laboratorio_holdout.json",
              "estrategia_elegida.json", "cerebro_modelo.json", "aprendizaje.json")


def huellas(d):
    out = {}
    for n in PROTEGIDOS:
        ruta = os.path.join(d, n)
        out[n] = hashlib.sha256(open(ruta, "rb").read()).hexdigest() if os.path.exists(ruta) else None
    return out


class Revisiones(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        for n in PROTEGIDOS + ("CONFIGURACION_EFECTIVA.md",):
            if os.path.exists(os.path.join(RAIZ, n)):
                shutil.copy(os.path.join(RAIZ, n), os.path.join(self.dir, n))
        os.makedirs(os.path.join(self.dir, "registro"))

    def test_semanal_y_mensual_solo_escriben_informes(self):
        antes = huellas(self.dir)
        s = revisiones.revision_semanal(self.dir, ahora=1_795_000_000)
        m = revisiones.revision_mensual(self.dir, ahora=1_795_000_000)
        self.assertEqual(huellas(self.dir), antes)                       # nada protegido cambia
        self.assertTrue(os.path.exists(s["ruta"]) and os.path.exists(m["ruta"]))
        self.assertEqual(s["comprobaciones"]["holdout_cadena"], "ok")
        self.assertIs(s["comprobaciones"]["configuracion_efectiva_al_dia"], True)
        self.assertIn("uplift_cerebro", m)
        self.assertIn("presupuesto", m)

    def test_cuando_toca(self):
        lunes = datetime(2026, 11, 30, 9, tzinfo=timezone.utc).timestamp()
        martes = datetime(2026, 12, 1, 9, tzinfo=timezone.utc).timestamp()
        self.assertTrue(revisiones.toca(None, lunes, "semanal"))
        self.assertFalse(revisiones.toca(lunes - 86400, lunes, "semanal"))
        self.assertFalse(revisiones.toca(None, martes, "semanal"))
        self.assertTrue(revisiones.toca(None, martes, "mensual"))               # 1 de diciembre
        self.assertFalse(revisiones.toca(martes - 86400, martes, "mensual"))

    def test_el_codigo_no_escribe_lo_protegido(self):
        with open(os.path.join(RAIZ, "revisiones.py"), encoding="utf-8") as fh:
            texto = fh.read()
        for n in PROTEGIDOS:
            self.assertNotIn(f'"{n}"), "w"', texto)
        self.assertNotIn("guardar_estado", texto)
        self.assertNotIn("promocion.", texto)



class CuadroMensual(unittest.TestCase):
    """P11-T05: cada cifra con fuente; sin puntuación compuesta; lo negativo se ve tal cual."""

    def test_cifras_con_fuente_y_sin_puntuacion(self):
        import json
        from ledger import Ledger
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        L = Ledger(os.path.join(d, "registro"))
        for i, (r, pnl) in enumerate(((-1.0, -10.0), (-1.0, -10.0), (0.5, 5.0))):
            tid = f"op-{i}"
            L.registrar("senal", tid, "simulado", moneda="ETH", lado="L", estrategia="x", precio=100.0)
            L.registrar("fill", tid, "simulado", rol="entrada", px=100.0, sz=1.0, comision=0.1, fill_id=tid + "e")
            L.registrar("proteccion", tid, "simulado", clase="stop", accion="colocado", trigger=90.0)
            L.registrar("fill", tid, "simulado", rol="salida", px=100.0 + pnl, sz=1.0, comision=0.1, pnl_cerrado=pnl,
                        fill_id=tid + "s")
            L.registrar("cierre", tid, "simulado", causa="x", cierre_id=tid + "c")
        q = revisiones.cuadro_mensual(d, desde_ts=0)
        cifras = q["cifras"]
        self.assertTrue(all("fuente" in v for v in cifras.values()))
        self.assertFalse(any("puntuacion" in k or "score" in k for k in cifras))
        self.assertEqual(cifras["operaciones_cerradas"]["valor"], 3)
        self.assertLess(cifras["pnl_neto_usd"]["valor"], 0)                     # lo negativo, tal cual
        self.assertEqual(cifras["horas_roberto"]["valor"], None)
        self.assertIn("panel clásico", cifras["componentes_retirados"]["valor"])
        json.dumps(q, default=str)                                             # serializable para el informe


if __name__ == "__main__":
    unittest.main()
