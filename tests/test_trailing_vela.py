"""CP-M04 (auditoría 26/11/2026): el stop dinámico en vivo se mueve como en el laboratorio. Solo al cerrar una vela del
intervalo de la estrategia y con el extremo favorable de las velas cerradas; vale desde la vela siguiente. Antes, en
vivo se movía cada ~15 s con el precio medio, y el laboratorio (SimSalida) lo hacía vela a vela."""
import unittest

from estrategia import SimSalida
from gestor import intervalo_op
from tests.comunes import MercadoFalso, config, mover
from tests.test_gestor import Base

H = 3600


class ConVelas(MercadoFalso):
    def __init__(self):
        super().__init__()
        self.velas = []
        self.peticiones = 0

    def candles_snapshot(self, moneda, intervalo, desde, hasta):
        if intervalo != "1h":
            return []                                   # las de 1 min (mechas del simulador) no son de esta prueba
        self.peticiones += 1
        return [v for v in self.velas if desde <= v["t"] <= hasta]


class TrailingPorVela(Base):
    def setUp(self):
        super().setUp()
        self.m = ConVelas()
        from tests.comunes import nuevo_papel
        self.papel, self.info = nuevo_papel(self.dir, self.m)
        self.c = config(ordenes__entrada_limite=False, salida__parcial_activo=False, salida__trailing_sin_parcial=True,
                        salida__breakeven_tras_r=1.0, salida__trailing_r=1.0, salida__tp_final_r=50.0,
                        salida__mover_stop_min_r=0.25)
        self.gestor = self.nuevo_gestor()
        plan = self.plan(tam=0.05)
        plan.update(salida=dict(self.c["salida"]), duracion_min=100 * 60)
        self.op = self.gestor.abrir(plan)
        ab = self.op["abierta_ts"]
        self.c0 = -(-(ab - 900) // H) * H                 # primera vela de 1 h que cuenta (empieza tras la entrada)

    def vela(self, k, h, l, c):
        """Vela k (en R respecto a la entrada) como la daría Hyperliquid."""
        e, r = self.op["entrada"], self.op["r_dist"]
        v = {"t": int((self.c0 + k * H) * 1000), "o": e + c * r, "h": e + h * r, "l": e + l * r, "c": e + c * r}
        self.m.velas.append({k2: (str(x) if k2 != "t" else x) for k2, x in v.items()})
        return v

    def lab(self):
        cs = self.op["salida"]
        tk = self.c["comisiones"]["taker_pct"] / 100
        return SimSalida("L", self.op["entrada"], self.op["r_dist"] / self.op["entrada"] * 100, cs, 1e12, tk, tk,
                         self.c["comisiones"]["maker_pct"] / 100)

    SERIE = [(0.6, -0.3, 0.4), (1.3, 0.2, 1.0), (2.0, 1.1, 1.8), (2.1, 1.5, 1.9), (2.6, 1.7, 2.4)]

    def test_misma_serie_mismo_stop_que_el_laboratorio(self):
        sim = self.lab()
        for k, (h, l, c) in enumerate(self.SERIE):
            v = self.vela(k, h, l, c)
            mover(self.papel, self.m, "ETH", v["c"])
            self.gestor.gestionar(self.op, v["c"], ahora=self.c0 + (k + 1) * H + 5)
            self.assertFalse(sim.paso(v["h"], v["l"], v["c"], self.c0 + (k + 1) * H, apertura=v["o"]))
            self.assertAlmostEqual(self.op["sl"], sim.sl, delta=0.05, msg=f"vela {k}")      # el vivo redondea al tick (0,1)
        self.assertAlmostEqual((self.op["sl"] - self.op["entrada"]) / self.op["r_dist"], 1.6, delta=0.001)
        self.assertEqual(intervalo_op(self.op), "1h")

    def test_entre_cierres_el_precio_no_mueve_el_stop(self):
        for k, (h, l, c) in enumerate(self.SERIE[:3]):
            v = self.vela(k, h, l, c)
            mover(self.papel, self.m, "ETH", v["c"])
            self.gestor.gestionar(self.op, v["c"], ahora=self.c0 + (k + 1) * H + 5)
        sl = self.op["sl"]
        pico = self.op["entrada"] + 3.0 * self.op["r_dist"]       # subida fuerte a mitad de la vela siguiente
        mover(self.papel, self.m, "ETH", pico)
        n = self.m.peticiones
        self.gestor.gestionar(self.op, pico, ahora=self.c0 + 3 * H + 1800)
        self.assertEqual(self.op["sl"], sl)                        # antes, el stop habría subido a 2 R ya
        self.assertEqual(self.m.peticiones, n)                     # y no se piden velas hasta que cierre otra

    def test_la_vela_anterior_a_la_entrada_no_cuenta(self):
        e, r = self.op["entrada"], self.op["r_dist"]
        self.m.velas.append({"t": int((self.c0 - H) * 1000), "o": str(e), "h": str(e + 5 * r), "l": str(e), "c": str(e)})
        self.vela(0, 0.5, -0.2, 0.3)
        self.gestor.gestionar(self.op, e + 0.3 * r, ahora=self.c0 + H + 5)
        self.assertAlmostEqual(self.op["mejor_vela"], e + 0.5 * r)
        self.assertFalse(self.op.get("en_breakeven"))


if __name__ == "__main__":
    unittest.main()
