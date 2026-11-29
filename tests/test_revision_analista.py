"""Revisión del analista (29/11/2026): pruebas que demuestran los hallazgos de revision_analista/INFORME.md.

- RA-01 (media): la barrera de red de tests/__init__.py se salta con un proxy HTTPS «local» (variable HTTPS_PROXY en
  127.0.0.1): la conexión va al proxy, que la barrera permite, y el proxy sale a internet.
- RA-02 (media): las barreras del carry contra el real (Registro.aprobar("carry") y autorizada_real("carry")) no
  tenían ninguna prueba que las ejercite de verdad: se podían borrar y las 968 pruebas seguían en verde.
- RA-03 (media): la réplica del piloto real permite operaciones más grandes que las que dejaría abrir el real con
  stops cortos: no aplica el margen máximo por operación (riesgo.margen_max_por_operacion_pct) que sí aplica
  riesgo.dimensionar.
"""
import copy
import os
import tempfile
import unittest

import requests

import promocion
import replica_piloto
from riesgo import TECHOS_REAL, dimensionar, limites_efectivos
from tests import RedProhibida
import tests
from tests.comunes import config


class BarreraDeRedConProxy(unittest.TestCase):
    """RA-01: con HTTPS_PROXY apuntando a la propia máquina, una petición HTTPS a internet debe seguir bloqueada."""

    def setUp(self):
        self.n = len(tests.intentos)
        self.antes = {k: os.environ.get(k) for k in ("HTTPS_PROXY", "https_proxy", "NO_PROXY", "no_proxy")}
        os.environ["HTTPS_PROXY"] = os.environ["https_proxy"] = "http://127.0.0.1:9"     # puerto cerrado
        os.environ.pop("NO_PROXY", None)
        os.environ.pop("no_proxy", None)

    def tearDown(self):
        for k, v in self.antes.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        del tests.intentos[self.n:]

    def test_proxy_local_no_abre_la_red(self):
        with self.assertRaises(RedProhibida):
            requests.post("https://api.hyperliquid.xyz/info", json={"type": "allMids"}, timeout=1)


class BarrerasDelCarry(unittest.TestCase):
    """RA-02: estas dos pruebas pasan con el código actual y FALLAN si se quitan las comprobaciones de «carry» de
    promocion.Registro.aprobar y promocion.Registro.autorizada_real (comprobado con mutaciones a mano)."""

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.reg = promocion.Registro(os.path.join(self.dir, "promociones.json"))
        self.huella = "0" * promocion.LARGO_HUELLA          # huella bien formada: el formato no lo salva

    def test_autorizada_real_carry_es_falso_aunque_el_registro_diga_real(self):
        self.reg.d["estrategias"]["carry"] = {"etapa": "real_habilitado", "huella": self.huella, "historial": [],
                                              "evidencias": []}
        self.assertFalse(self.reg.autorizada_real("carry", self.huella))

    def test_aprobar_carry_siempre_lanza_error(self):
        for etapa in ("shadow", "paper", "real_habilitado"):
            with self.assertRaises(ValueError):
                self.reg.aprobar("carry", etapa, "Roberto", self.huella)
        self.assertNotIn("carry", self.reg.d["estrategias"])


class ReplicaPilotoMargen(unittest.TestCase):
    """Marcada expectedFailure para no poner la batería en rojo: documenta el hallazgo. Cuando se arregle la réplica,
    unittest la dará como «unexpected success» y habrá que quitar la marca.

    RA-03: con un stop del 1 %, el real (riesgo.dimensionar en modo real) no puede pasar del margen máximo por
    operación (35 % × 2× = 70 % del capital de nocional, ≈ 0,7 % de riesgo); la réplica le asigna el 1 % entero."""

    @unittest.expectedFailure
    def test_riesgo_de_la_replica_no_supera_lo_que_dimensiona_el_real(self):
        c = config()
        c["modo"] = "real"
        c["piloto_real"] = {"capital_max_usd": 232, "riesgo_por_operacion_pct": 1.0, "riesgo_abierto_max_pct": 3.0,
                            "max_posiciones_abiertas": 3, "perdida_max_usd": 46, "apalancamiento_max": 2,
                            "mercados": ["BTC", "ETH", "SOL"]}
        lim = limites_efectivos(c)
        capital, distancia = 232.0, 0.01
        dim = dimensionar(capital, capital, 100.0, distancia * 100, 4, 40, c, limites=lim)
        self.assertTrue(dim["ok"], dim)
        riesgo_real_pct = dim["riesgo_stop_usd"] / capital * 100            # lo que se pierde al saltar el stop

        op = {"origen": "simulado", "trade_id": "op-x", "moneda": "BTC", "lado": "L", "estrategia": "ruptura_4h",
              "via": "cerebro", "estado": "cerrada", "abierta_ts": 1_800_000_000, "cerrada_ts": 1_800_010_000,
              "r_neto": -1.0, "pnl_neto": -1.0, "precio_medio_entrada": 100.0, "tam_entrada": 1.0,
              "riesgo_inicial_usd": 100.0 * distancia}
        res = replica_piloto.calcular([op], c["piloto_real"], copy.deepcopy(TECHOS_REAL))
        riesgo_replica_pct = res["con_limites"]["operaciones"][0]["riesgo_pct"]
        self.assertLessEqual(riesgo_replica_pct, riesgo_real_pct * 1.05,
                             f"la réplica arriesga {riesgo_replica_pct:.2f} % y el real solo {riesgo_real_pct:.2f} %")


if __name__ == "__main__":
    unittest.main()
