"""F1-05 (A3-U-003, A3-U-022): «¿por qué no está operando?». Agregado de motivos con descartes sintéticos (ninguno es
una operación real). Solo presentación: no cambia ninguna regla."""

import unittest

import panel

AHORA = 1_800_000_000.0
DIA = 86400.0


def rech(t, motivos, origen="simulado"):
    return {"origen": origen, "estado": "rechazada", "abierta_ts": t, "decision": {"motivos": motivos}}


def entrada(t, estado="cerrada"):
    return {"origen": "simulado", "estado": estado, "abierta_ts": t}


class PorQueNoOpera(unittest.TestCase):
    def ops(self):
        lista = [
            entrada(AHORA - 9 * DIA),
            rech(AHORA - 3600, ["stop 0.2 fuera de límites (0.003–0.12)"]),
            rech(AHORA - 7200, ["stop 0.15 fuera de límites (0.003–0.12)", "contra el régimen de BTC (bajista frente a su media de 200 velas)"]),
            rech(AHORA - 2 * DIA, ["PAXG no está en los mercados del piloto: en simulado solo se opera donde operará el real"]),
            rech(AHORA - 2 * DIA, ["funding 0.02%/h en contra"]),
            rech(AHORA - 3 * DIA, ["contra el régimen de BTC (alcista frente a su media de 200 velas)"]),
            # Por diseño: no cuentan como rechazos de estrategias operables aunque traigan otro motivo además.
            rech(AHORA - 1800, ["estrategia apagada: se sigue en sombra para seguir aprendiendo (no opera)",
                                "funding 0.01%/h en contra"]),
            rech(AHORA - 1800, ["estado SOMBRA en modo simulado: solo sombra (no opera ni consume capital)"]),
            rech(AHORA - 1800, ["módulo ballenas: solo observación (P&L sin ablación superada)"]),
            rech(AHORA - 10 * DIA, ["stop 0.3 fuera de límites (0.003–0.12)"]),          # fuera de los 7 días
            rech(AHORA - 3600, ["stop 0.3 fuera de límites (0.003–0.12)"], origen="real"),  # otro modo
        ]
        return {f"t{i}": o for i, o in enumerate(lista)}

    def test_ultima_entrada_y_motivos_principales(self):
        r = panel.por_que_no_opera("simulado", self.ops(), ahora=AHORA, operando=True)
        self.assertEqual(r["ultima_entrada_ts"], AHORA - 9 * DIA)
        self.assertEqual(r["dias_sin_entradas"], 9.0)
        v24, v7 = r["ventanas"]["24h"], r["ventanas"]["7d"]
        self.assertEqual(v24["rechazadas_operables"], 2)
        self.assertEqual(v24["entradas"], 0)
        self.assertEqual(v24["motivos"][0], ["stop más lejos de lo permitido (el límite validado, funcionando)", 2])
        self.assertEqual(v24["sombra"], 3)
        self.assertEqual(v7["rechazadas_operables"], 5)
        self.assertEqual(dict(map(tuple, v7["motivos"])),
                         {"stop más lejos de lo permitido (el límite validado, funcionando)": 2, "contra el régimen de BTC": 2,
                          "fuera de los mercados del piloto": 1, "funding en contra": 1})
        # Los de sombra no se cuelan entre los motivos operables (el funding de la apagada no suma).
        self.assertEqual(dict(map(tuple, v7["motivos_sombra"]))["estrategia apagada"], 1)

    def test_aviso_ambar_solo_con_entradas_permitidas_y_bot_vivo(self):
        ops = self.ops()
        self.assertTrue(panel.por_que_no_opera("simulado", ops, ahora=AHORA, operando=True)["aviso"])
        self.assertFalse(panel.por_que_no_opera("simulado", ops, ahora=AHORA, operando=False)["aviso"])
        self.assertFalse(panel.por_que_no_opera("simulado", ops, ahora=AHORA, operando=True, vivo=False)["aviso"])
        ops["nueva"] = entrada(AHORA - DIA, estado="abierta")
        r = panel.por_que_no_opera("simulado", ops, ahora=AHORA, operando=True)
        self.assertFalse(r["aviso"])
        self.assertEqual(r["ventanas"]["24h"]["entradas"], 1)

    def test_motivo_corto_y_clasificacion(self):
        self.assertEqual(panel.motivo_corto("contra el régimen de BTC (bajista frente a su media de 200 velas)"),
                         ("operable", "contra el régimen de BTC"))
        self.assertEqual(panel.clasificar_descarte(["solo investigación: hipótesis sin validar (no opera)"])[0], "sombra")
        self.assertEqual(panel.clasificar_descarte([]), ("operable", ["sin motivo"]))
        g, frases = panel.clasificar_descarte(["máximo de posiciones abiertas (3)", "correlada 0.9 con SOL ya abierta"])
        self.assertEqual((g, frases), ("operable", ["sin hueco: posiciones o riesgo al máximo"]))

    def test_fila_de_descarte_lleva_su_motivo(self):
        f = panel.fila_operacion({"trade_id": "x", "estado": "rechazada",
                                  "decision": {"motivos": ["stop 0.2 fuera de límites (0.003–0.12)"]}})
        self.assertEqual(f["descarte"], {"grupo": "operable", "motivos": ["stop más lejos de lo permitido (el límite validado, funcionando)"]})
        self.assertNotIn("descarte", panel.fila_operacion({"trade_id": "y", "estado": "cerrada"}))


    def test_panel_lo_pinta(self):
        import os
        raiz = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "panel_web", "assets", "js", "vistas")
        with open(os.path.join(raiz, "inicio.js"), encoding="utf-8") as fh:
            ini = fh.read()
        with open(os.path.join(raiz, "operaciones.js"), encoding="utf-8") as fh:
            ops = fh.read()
        self.assertIn("atenciones(d)", ini)                         # 18/12/2026: «Requiere atención» del resumen
        with open(os.path.join(raiz, "cuenta.js"), encoding="utf-8") as fh:
            cuenta = fh.read()
        self.assertIn('"Por qué no entra"', cuenta)                 # y, por cuenta, sus descartes de 7 días
        with open(os.path.join(os.path.dirname(raiz), "atenciones.js"), encoding="utf-8") as fh:
            self.assertIn("pq?.aviso", fh.read())                   # F5-01: la lista de avisos, en su propio módulo
        self.assertIn("cabeceraDescartes(cargar)", ops)
        self.assertIn("descarte: grupoDescarte", ops)
        self.assertIn("f.descarte ?", ops)
        self.assertIn('"por_que_no"', open(panel.__file__, encoding="utf-8").read())


if __name__ == "__main__":
    unittest.main()
