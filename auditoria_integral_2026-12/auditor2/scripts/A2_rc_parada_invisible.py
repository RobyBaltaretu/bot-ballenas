"""Revisión cruzada (auditor 2): con la parada experimental ACTIVA, bloqueos_entrada() devuelve [] y panel_datos dice
operando = true, aunque toda candidata se rechaza con «parada experimental activa».

Uso (sobre una COPIA privada del repositorio): python A2_rc_parada_invisible.py <ruta_copia_repo>
Usa el mismo montaje que tests/test_parada_experimental.py (bot simulado con Info falsa, sin red).
"""
import json
import os
import sys
import unittest

REPO = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
sys.path.insert(0, REPO)
os.chdir(REPO)
import tests  # noqa: E402,F401  (corta la red, CP-M19)
import parada_experimental as pe  # noqa: E402
from tests import test_bot as tb  # noqa: E402

RES = {}


class Repro(tb.BotShadowYSimulado):
    def test_parada_invisible(self):
        b, ledger = self.nuevo("simulado")
        b.leer_precios()
        b.conciliacion_ok = b.conciliacion_inicial()
        b.c["ordenes"]["entrada_limite"] = False
        # motivo 'error' = ejecución degradada (lo que provoca un corte de red de ~75 s, A2-E-008)
        pe.activar(ledger, "simulado", {"error": "error operativo: 5 errores seguidos con el exchange (simulado)"})
        b._parada = None                                   # que el bot relea la parada del ledger
        eq = b.equity()[0]
        RES["parada_activa"] = b._parada_experimental(eq)["activa"]
        RES["bloqueos_entrada"] = b.bloqueos_entrada(eq)
        b.procesar_candidatas([self.candidata()])
        dec = [e for e in ledger.leer()[0] if e["tipo"] == "decision"][-1]
        RES["motivos_decision"] = dec["motivos"]
        RES["posiciones_abiertas"] = len(b.estado["posiciones"])
        b.escribir_panel()
        with open(os.path.join(b.base if hasattr(b, "base") else ".", "panel_datos.json"), encoding="utf-8") as fh:
            pd = json.load(fh)
        bot = pd.get("bot", pd)
        RES["panel_operando"] = bot.get("operando")
        RES["panel_bloqueos"] = bot.get("bloqueos")
        RES["panel_tiene_clave_parada"] = any("parada" in k for k in bot)


if __name__ == "__main__":
    r = unittest.TextTestRunner(stream=open(os.devnull, "w")).run(unittest.defaultTestLoader.loadTestsFromTestCase(Repro))
    RES["errores"] = [str(e[1])[-600:] for e in r.errors + r.failures]
    print(json.dumps(RES, ensure_ascii=False, indent=1))
