"""P07-T01: frontera permanente de sombra del cerebro. Ninguna salida del cerebro (sí, no, predicción alta o baja,
abstención o error) cambia la orden, el tamaño o el veto; solo queda registrada. Prueba A/B sobre el mismo mercado."""
import os

from tests import test_bot as tb


class CerebroVariable:
    decide = True

    def __init__(self, abre, prediccion, abstencion=False, error=None):
        self.abre, self.prediccion, self.abstencion, self.error = abre, prediccion, abstencion, error
        self.identidades = {"1h": "a" * 20, "4h": "b" * 20}

    def recargar(self):
        pass

    def decidir(self, cand, motor, ctx_externo=None, ahora=None):
        return {"abrir": self.abre, "prediccion": self.prediccion, "version": "prueba", "rasgos": {},
                "abstencion": self.abstencion, "motivo": f"cerebro prueba ({self.abre}, {self.prediccion})"}

    def resumen(self):
        return {"decide": True}


class FronteraSombra(tb.BotShadowYSimulado):
    def _orden(self, cerebro):
        raiz = self.dir
        self.dir = os.path.join(raiz, f"c{len(os.listdir(raiz))}")
        os.makedirs(self.dir)
        tb.preparar_rutas(self.bot, self.dir)
        try:
            b, ledger = self.nuevo("simulado")
            b.cerebro = cerebro
            b.leer_precios()
            b.conciliacion_ok = b.conciliacion_inicial()
            b.c["ordenes"]["entrada_limite"] = False
            b.procesar_candidatas([self.candidata()])
            dec = [e for e in ledger.leer()[0] if e["tipo"] == "decision"][-1]
            return (dec["aprobada"], dec["plan"]["tam"], dec["plan"]["riesgo_usd"], dec["plan"]["factor"]), dec
        finally:
            self.dir = raiz

    def test_ninguna_salida_del_cerebro_cambia_la_orden(self):
        variantes = [CerebroVariable(True, 2.5), CerebroVariable(False, -3.0), CerebroVariable(True, 0.0),
                     CerebroVariable(False, None, abstencion=True), CerebroVariable(True, 9.9, error="modelo roto")]
        resultados = []
        for c in variantes:
            orden, dec = self._orden(c)
            resultados.append(orden)
            self.assertEqual(dec["cerebro"].get("prediccion"), c.prediccion)       # su opinión queda registrada
        self.assertTrue(resultados[0][0])
        self.assertEqual(len(set(resultados)), 1, resultados)


def load_tests(loader, estandar, patron):
    import unittest
    suite = unittest.TestSuite()
    for nombre in sorted(FronteraSombra.__dict__):
        if nombre.startswith("test"):
            suite.addTest(FronteraSombra(nombre))
    return suite
