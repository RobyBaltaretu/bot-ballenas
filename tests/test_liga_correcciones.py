"""Correcciones de la autorrevisión de P13 (01/12/2026, pedidas por Roberto). Sin red.

H1  Las incidencias (huérfanas, stops, fallos de ejecución, contaminación) solo cuentan dentro de la muestra o del
    nivel de la versión: una huérfana de una versión anterior no bloquea para siempre a la actual.
H2  Los fallos de ejecución se leen de «orden_estado» (lo que escribe el ledger de verdad), atribuidos por trade_id.
H3  De extremo a extremo: con una estrategia en SIMULADO_PROBATORIO, procesar_candidatas abre con 0,25 % y 2x como
    máximo, marca el nivel en la operación y respeta el cupo de una posición por estrategia.
H4  Carry: la sincronía de los dos libros usa su hora real (la del libro o la de lectura); sin hora, se rechaza.
"""
import os
import types
import unittest

import estados_estrategia as ee
import liga
from tests import test_bot as tb
from tests.test_liga import DIA, T0, Base, fuentes, participante, serie, sombra


def iso(ts):
    import datetime as dt
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


class H1IncidenciasPorVersion(Base):
    def test_una_huerfana_anterior_a_la_version_no_bloquea_la_puerta(self):
        lg = self.preparar()
        vid = lg.version_activa("ruptura_4h")
        vieja = {"op-viejo": {"estrategia": "ruptura_4h", "estado": "cerrada", "contabilidad": "incompleta",
                              "cerrada_ts": iso(T0 - 40 * DIA)}}                 # como kPEPE del 23/10
        lg.evaluar(fuentes(serie(vid), ops=vieja), T0 + 95 * DIA)
        v = self.estado(lg)
        self.assertEqual(v["estado"], ee.SIMULADO_PROBATORIO, v["ultima_evaluacion"]["faltan"])

    def test_una_huerfana_dentro_de_la_muestra_si_bloquea(self):
        lg = self.preparar()
        vid = lg.version_activa("ruptura_4h")
        nueva = {"op-nuevo": {"estrategia": "ruptura_4h", "estado": "cerrada", "contabilidad": "incompleta",
                              "cerrada_ts": iso(T0 + 10 * DIA)}}
        lg.evaluar(fuentes(serie(vid), ops=nueva), T0 + 95 * DIA)
        v = self.estado(lg)
        self.assertNotIn(v["estado"], ee.NIVELES_SIMULADOS)
        ids = {c["id"] for c in v["ultima_evaluacion"]["condiciones"] if c["obligatoria"] and not c["cumple"]}
        self.assertIn("contabilidad", ids)

    def test_sin_hora_cuenta_siempre(self):
        self.assertEqual(liga.contar_incidencias([{"tipo": "huerfana", "ts": None}], T0)["huerfanas"], 1)
        self.assertEqual(liga.contar_incidencias([{"tipo": "huerfana", "ts": T0 - 1}], T0)["huerfanas"], 0)

    def test_tras_desbloquear_un_fallo_antiguo_no_vuelve_a_bloquear(self):
        lg = self.preparar()
        vid = lg.version_activa("ruptura_4h")
        regs = serie(vid)
        lg.evaluar(fuentes(regs), T0 + 95 * DIA)                                   # promovida
        huerf = {"op": {"estrategia": "ruptura_4h", "estado": "cerrada", "contabilidad": "incompleta",
                        "cerrada_ts": iso(T0 + 95 * DIA + 60)}}
        lg.evaluar(fuentes(regs, ops=huerf), T0 + 95 * DIA + 120)
        self.assertEqual(self.estado(lg)["estado"], ee.BLOQUEADA)
        lg.evaluar(fuentes(regs, ops=huerf), T0 + 103 * DIA)                       # resuelto el enfriamiento
        self.assertEqual(self.estado(lg)["estado"], ee.SOMBRA)
        lg.evaluar(fuentes(regs, ops=huerf), T0 + 104 * DIA)                       # la vieja ya no bloquea
        self.assertEqual(self.estado(lg)["estado"], ee.SOMBRA)

    def test_la_contaminacion_solo_cuenta_en_la_muestra_de_la_version(self):
        lg = self.preparar()
        vid = lg.version_activa("ruptura_4h")
        regs = serie(vid)
        antigua = sombra(999, 0.5, "otra-version", T0 - 30 * DIA, trade_id="t-viejo")
        ops = {"t-viejo": {"estrategia": "ruptura_4h", "estado": "cerrada", "fills_entrada": [{"px": 1}]}}
        lg.evaluar(fuentes(regs + [antigua], ops=ops), T0 + 95 * DIA)
        self.assertEqual(self.estado(lg)["estado"], ee.SIMULADO_PROBATORIO)


class H2FallosDeEjecucion(Base):
    def test_se_leen_de_orden_estado_y_se_atribuyen_por_trade_id(self):
        ops = {"t1": {"estrategia": "ruptura_4h", "estado": "cerrada"}}
        evs = [{"tipo": "orden_estado", "trade_id": "t1", "estado": "rechazada", "ts": iso(T0)},
               {"tipo": "orden_estado", "trade_id": "t1", "estado": "completada", "ts": iso(T0)}]
        inc = liga.incidencias_ledger(ops, evs)
        self.assertEqual(liga.contar_incidencias(inc["ruptura_4h"], None)["fallos_ejecucion"], 1)

    def test_tres_rechazos_de_una_promovida_la_bloquean(self):
        lg = self.preparar()
        vid = lg.version_activa("ruptura_4h")
        regs = serie(vid)
        lg.evaluar(fuentes(regs), T0 + 95 * DIA)
        self.assertEqual(self.estado(lg)["estado"], ee.SIMULADO_PROBATORIO)
        ops = {f"t{i}": {"estrategia": "ruptura_4h", "estado": "cancelada"} for i in range(3)}
        evs = [{"tipo": "orden_estado", "trade_id": f"t{i}", "estado": "rechazada", "ts": iso(T0 + 95 * DIA + 30)}
               for i in range(3)]
        lg.evaluar(fuentes(regs, ops=ops, eventos=evs), T0 + 95 * DIA + 120)
        v = self.estado(lg)
        self.assertEqual(v["estado"], ee.BLOQUEADA)
        self.assertIn("fallos de ejecución", v["motivo"])


class H3ExtremoAExtremo(tb.BotShadowYSimulado):
    def _bot(self):
        b, ledger = self.nuevo("simulado")
        b.c["estados_estrategia"] = {"por_defecto": "SOMBRA", "estrategias": {}}   # producción: todo en sombra
        b.leer_precios()
        b.conciliacion_ok = b.conciliacion_inicial()
        b.c["ordenes"]["entrada_limite"] = False
        return b, ledger

    def test_en_sombra_no_abre_y_en_probatorio_abre_al_025_y_2x(self):
        b, ledger = self._bot()
        b.procesar_candidatas([self.candidata()])
        self.assertEqual(b.estado["posiciones"], {})                              # sin nivel de la liga: sombra
        b, ledger = self._bot()
        b.liga_niveles = {"ruptura_4h": ee.SIMULADO_PROBATORIO}
        eq = b.equity()[0]
        b.procesar_candidatas([self.candidata()])
        self.assertIn("ETH", b.estado["posiciones"], b.bloqueos)
        op = b.estado["posiciones"]["ETH"]
        self.assertEqual(op["nivel_liga"], ee.SIMULADO_PROBATORIO)
        dec = [e for e in ledger.leer()[0] if e["tipo"] == "decision" and e.get("aprobada")][-1]
        plan = dec["plan"]
        self.assertEqual(plan["estado_estrategia"], ee.SIMULADO_PROBATORIO)
        self.assertLessEqual(plan["riesgo_usd"], eq * 0.0025 * 1.001)             # ≤ 0,25 % del valor
        self.assertGreater(plan["riesgo_usd"], 0)
        self.assertLessEqual(plan["apalancamiento"], 2)

    def test_cupo_de_una_posicion_por_estrategia_en_probatorio(self):
        b, ledger = self._bot()
        b.liga_niveles = {"ruptura_4h": ee.SIMULADO_PROBATORIO}
        b.procesar_candidatas([self.candidata()])
        self.assertIn("ETH", b.estado["posiciones"], b.bloqueos)
        b.procesar_candidatas([self.candidata("SOL", 200.0)])
        self.assertNotIn("SOL", b.estado["posiciones"])
        dec = [e for e in ledger.leer()[0] if e["tipo"] == "decision" and e.get("moneda") == "SOL"][-1]
        self.assertTrue(any("ya tiene" in m for m in dec["motivos"]), dec["motivos"])

    def test_el_nivel_de_la_liga_no_cuenta_en_real(self):
        cfg = {"estados_estrategia": {"por_defecto": "SOMBRA", "estrategias": {}}}
        self.assertEqual(ee.estado_efectivo(cfg, "ruptura_4h", "real", liga={"ruptura_4h": ee.SIMULADO_APROBADO}),
                         ee.SOMBRA)


class H4SincroniaCarry(unittest.TestCase):
    def puerta(self, ts_libros, l_spot_time=None):
        from carry import logica
        from carry.motor import MotorCarry
        libro = {"levels": [[{"px": "99.9", "sz": "100"}], [{"px": "100.0", "sz": "100"}]]}
        l_spot = dict(libro, time=l_spot_time) if l_spot_time is not None else dict(libro)
        ns = types.SimpleNamespace(cartera={"libre_usd": 200.0, "exposicion_desnuda": {}}, c=logica.CFG_DEFECTO,
                                   _ts_libros=ts_libros, _aptas={"BTC": {}},
                                   _politica_oportunidad=lambda: dict(liga.lp.DEFECTO["carry_oportunidad"]))
        op = {"coin": "BTC", "funding_h_pct": 0.05, "base_pct": 0.05}
        tam = {"notional_usd": 20.0, "margen_perp_usd": 10.0}
        return MotorCarry._puerta_oportunidad(ns, "BTC", op, tam, l_spot, dict(libro), T0)

    def test_libros_leidos_a_la_vez_pasan(self):
        r = self.puerta((T0 - 2, T0 - 1))
        self.assertTrue(r["ok"], r["motivo"])

    def test_libros_desfasados_se_rechazan(self):
        r = self.puerta((T0 - 500, T0 - 1))
        self.assertFalse(r["ok"])
        self.assertIn("diferencia", r["motivo"])

    def test_sin_ninguna_hora_se_rechaza(self):
        r = self.puerta((None, None))
        self.assertFalse(r["ok"])

    def test_la_hora_del_libro_manda_sobre_la_de_lectura(self):
        r = self.puerta((T0 - 2, T0 - 1), l_spot_time=(T0 - 900) * 1000)
        self.assertFalse(r["ok"])


def load_tests(loader, estandar, patron):
    """Solo las pruebas definidas aquí: H3 hereda de BotShadowYSimulado y, sin esto, repetiría todas las de test_bot
    (y Base, importada de test_liga, no aporta pruebas propias)."""
    suite = unittest.TestSuite()
    for cls in (H1IncidenciasPorVersion, H2FallosDeEjecucion, H3ExtremoAExtremo, H4SincroniaCarry):
        for nombre in sorted(cls.__dict__):
            if nombre.startswith("test"):
                suite.addTest(cls(nombre))
    return suite


if __name__ == "__main__":
    unittest.main()
