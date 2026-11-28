"""CP-A08 (auditoría 26/11/2026): salida por funding extremo durante la operación. Antes el funding solo se miraba al
entrar; ahora, si el funding EN CONTRA pasa de riesgo.salida_funding_extremo_pct_h (0,05 %/h) durante
salida_funding_extremo_horas (3 h) seguidas, la posición se cierra."""
import time

from tests.comunes import mover
from tests.test_gestor import Base

H = 3600


class FundingExtremo(Base):
    def test_funding_sintetico_en_contra_cierra_tras_3_horas(self):
        op = self.gestor.abrir(self.plan(lado="L"))
        t0 = time.time()
        self.gestor.funding_actual = {"ETH": 0.08}                     # un largo paga 0,08 %/h
        px = self.m.precios["ETH"]
        self.gestor.gestionar(op, px, ahora=t0)
        self.assertEqual(op["estado"], "abierta")
        self.gestor.gestionar(op, px, ahora=t0 + 2 * H)
        self.assertEqual(op["estado"], "abierta")                      # aún no lleva 3 h
        self.gestor.gestionar(op, px, ahora=t0 + 3 * H + 1)
        self.assertNotIn("ETH", self.papel.d["posiciones"])
        self.assertIn("funding extremo en contra", op.get("causa_salida") or op.get("causa_pendiente") or "")

    def test_si_baja_el_reloj_vuelve_a_empezar_y_a_favor_no_cuenta(self):
        op = self.gestor.abrir(self.plan(lado="S"))
        t0 = time.time()
        px = self.m.precios["ETH"]
        self.gestor.funding_actual = {"ETH": 0.08}                     # un corto COBRA: no es en contra
        self.gestor.gestionar(op, px, ahora=t0 + 5 * H)
        self.assertNotIn("funding_extremo_desde", op)
        self.gestor.funding_actual = {"ETH": -0.06}                    # ahora el corto paga
        self.gestor.gestionar(op, px, ahora=t0)
        self.gestor.funding_actual = {"ETH": -0.01}                    # baja: el reloj se reinicia
        self.gestor.gestionar(op, px, ahora=t0 + 2 * H)
        self.gestor.funding_actual = {"ETH": -0.06}
        self.gestor.gestionar(op, px, ahora=t0 + 4 * H)
        self.assertEqual(op["estado"], "abierta")                      # solo 0 h seguidas desde que volvió
        mover(self.papel, self.m, "ETH", px)
        self.assertIn("ETH", self.papel.d["posiciones"])

    def test_con_umbral_0_no_se_usa(self):
        self.c["riesgo"]["salida_funding_extremo_pct_h"] = 0
        op = self.gestor.abrir(self.plan(lado="L"))
        self.gestor.funding_actual = {"ETH": 1.0}
        self.gestor.gestionar(op, self.m.precios["ETH"], ahora=time.time() + 5 * H)            # (10 h sería el tiempo máximo)
        self.assertEqual(op["estado"], "abierta")
