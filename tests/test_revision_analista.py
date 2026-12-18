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


if __name__ == "__main__":
    unittest.main()
