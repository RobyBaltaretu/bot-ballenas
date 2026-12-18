"""Veredicto de los prerregistros en vivo (18/12/2026): «> 0 con costes al doble» y «mejor que su referencia» ya se
calculan; antes quedaban siempre sin dato y el veredicto final solo podía ser «incompleto»."""

import json
import os
import shutil
import tempfile
import unittest

import preregistro as pr

DESDE = pr.registro_ts(pr.PRERREGISTROS_VIVOS["tmi_original"])
AHORA = DESDE + 400 * 86400


def ops(n, r, costes=0.05, paso=86400):
    return [{"t": DESDE + i * paso + 60, "cierre_ts": DESDE + i * paso + 3600, "r": r, "costes_r": costes,
             "lado": "L", "sl_pct": 2.0} for i in range(n)]


def comprobacion(e, texto):
    return [c for c in e["comprobaciones"] if texto in c["regla"]][0]


class CostesR(unittest.TestCase):
    def test_comisiones_y_funding_pagado(self):
        self.assertAlmostEqual(pr.costes_r(0.5, -0.5, 10.0), 0.1)
        self.assertAlmostEqual(pr.costes_r(0.5, +2.0, 10.0), 0.05)       # el cobrado no resta costes
        self.assertIsNone(pr.costes_r(0.5, 0.0, 0))
        self.assertIsNone(pr.costes_r(None, 0.0, 10))


class Veredicto(unittest.TestCase):
    def test_tmi_funciona_con_costes_y_referencia_cero(self):
        # 150 operaciones; R alterno con media +0,3 y costes 0,05: todo se cumple (la referencia del TMI es no operar).
        o = ops(150, 0.0)
        for i, x in enumerate(o):
            x["r"] = 0.8 if i % 2 else -0.2
        e = pr.estado_vivo("tmi_original", o, AHORA)
        self.assertEqual(e["estado"], "funciona", e)
        self.assertTrue(comprobacion(e, "costes al doble")["cumple"])
        self.assertAlmostEqual(comprobacion(e, "costes al doble")["valor"], 0.25)
        self.assertTrue(e["definitivo"])

    def test_los_costes_al_doble_pueden_tumbarlo(self):
        o = ops(150, 0.0, costes=0.4)
        for i, x in enumerate(o):
            x["r"] = 0.6 if i % 2 else 0.0                      # +0,3 de media; con los costes otra vez, −0,1
        e = pr.estado_vivo("tmi_original", o, AHORA)
        self.assertFalse(comprobacion(e, "costes al doble")["cumple"])
        self.assertEqual(e["estado"], "no_funciona")

    def test_sin_costes_de_alguna_operacion_queda_incompleto(self):
        o = ops(150, 0.0)
        for i, x in enumerate(o):
            x["r"] = 0.8 if i % 2 else -0.2
        o[10]["costes_r"] = None
        e = pr.estado_vivo("tmi_original", o, AHORA)
        self.assertIsNone(comprobacion(e, "costes al doble")["cumple"])
        self.assertEqual(e["estado"], "incompleto")
        self.assertFalse(e["definitivo"])

    def test_principal_con_referencia_de_mercado(self):
        o = ops(300, 0.0)
        for i, x in enumerate(o):
            x["r"] = 0.9 if i % 2 else -0.3
        e = pr.estado_vivo("ruptura_4h_v2", o, AHORA, referencia_fn=lambda op: 0.1)
        self.assertEqual(comprobacion(e, "referencia")["valor"], 0.1)
        self.assertEqual(e["estado"], "funciona")
        e = pr.estado_vivo("ruptura_4h_v2", o, AHORA, referencia_fn=lambda op: 0.5)     # el mercado gana más
        self.assertEqual(e["estado"], "no_funciona")
        e = pr.estado_vivo("ruptura_4h_v2", o, AHORA, referencia_fn=lambda op: None)    # sin velas: sin decidir
        self.assertEqual(e["estado"], "incompleto")

    def test_agresiva_con_las_referencias_de_la_ventana(self):
        o = ops(200, 0.0, paso=43200)
        for i, x in enumerate(o):
            x["r"] = 0.9 if i % 2 else -0.3
        llamadas = []

        def refs():
            llamadas.append(1)
            fuera = [{"t": DESDE - 10, "r": 5.0}, {"t": o[-1]["cierre_ts"] + 10, "r": 5.0}]
            return fuera + [{"t": DESDE + k * 3600, "r": 0.05} for k in range(40)]
        e = pr.estado_vivo("agresiva_v7", o, AHORA, referencias=refs)
        self.assertEqual(comprobacion(e, "referencia")["valor"], 0.05)        # las de fuera de la ventana no cuentan
        self.assertEqual(e["estado"], "funciona")
        self.assertEqual(llamadas, [1])
        pocas = pr.estado_vivo("agresiva_v7", o, AHORA, referencias=[{"t": DESDE + 5, "r": 0.0}] * 5)
        self.assertEqual(pocas["estado"], "incompleto")

    def test_antes_de_la_muestra_no_se_lee_la_referencia(self):
        llamadas = []
        e = pr.estado_vivo("agresiva_v7", ops(10, 0.2), AHORA,
                           referencias=lambda: llamadas.append(1) or [])
        self.assertNotIn(e["estado"], ("funciona", "no_funciona", "incompleto"))
        self.assertEqual(llamadas, [])

    def test_ops_principal_lleva_costes_lado_y_stop(self):
        regs = [{"tipo": "real", "modulo": "ruptura_4h", "version": "2", "ts": 1, "cierre_ts": 2, "resultado_r": 0.5,
                 "costes_r": 0.04, "lado": "L", "sl_pct": 3.0}]
        o = pr.ops_principal(regs, "ruptura_4h_v2")[0]
        self.assertEqual((o["costes_r"], o["lado"], o["sl_pct"]), (0.04, "L", 3.0))


class Referencias(unittest.TestCase):
    def test_referencia_de_mercado_paga_los_mismos_costes(self):
        class Precios:
            def precio(self, m, t):
                return 100.0 if t < 1000 else 101.0           # todo el universo sube un 1 %
        ref = pr.referencia_mercado(Precios(), [f"M{i}" for i in range(6)])
        largo = ref({"t": 500, "cierre_ts": 2000, "sl_pct": 2.0, "lado": "L", "costes_r": 0.1})
        corto = ref({"t": 500, "cierre_ts": 2000, "sl_pct": 2.0, "lado": "C", "costes_r": 0.1})
        self.assertAlmostEqual(largo, 0.5 - 0.1)
        self.assertAlmostEqual(corto, -0.5 - 0.1)

    def test_memoria_guarda_los_costes_al_cerrar(self):
        import aprendizaje
        d = tempfile.mkdtemp()
        try:
            m = aprendizaje.Memoria(os.path.join(d, "a.json"), {}, {}, (0.00045, 0.00045, 0.00015))
            m.datos["registros"].append({"id": "x", "tipo": "real", "resultado_r": None})
            m.cerrar_real("x", 0.5, "stop", ts=10, pnl_usd=1.0, costes_r=0.0412341)
            self.assertEqual(m.datos["registros"][0]["costes_r"], 0.041234)
            m.datos["registros"].append({"id": "y", "tipo": "real", "resultado_r": None})
            m.cerrar_real("y", 0.5, "stop", ts=10)
            self.assertNotIn("costes_r", m.datos["registros"][1])
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_la_agresiva_lee_sus_referencias_del_registro(self):
        from agresiva import motor
        d = tempfile.mkdtemp()
        try:
            os.makedirs(os.path.join(d, "registro"))
            ruta = os.path.join(d, "registro", "agresiva.jsonl")
            with open(ruta, "w", encoding="utf-8") as fh:
                for e in ({"tipo": "referencia_cerrada", "t_senal": 1_800_000_000_000, "r": 0.4},
                          {"tipo": "control_cerrado", "t_senal": 1_800_000_000_000, "r": 9.0},
                          {"tipo": "referencia_cerrada", "t_senal": 1_800_000_000_000, "r": None}):
                    fh.write(json.dumps(e) + "\n")
                fh.write("linea rota\n")
            falso = type("M", (), {"registro": motor.Registro(ruta)})()
            self.assertEqual(motor.MotorAgresiva._referencias_cerradas(falso), [{"t": 1_800_000_000, "r": 0.4}])
        finally:
            shutil.rmtree(d, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
