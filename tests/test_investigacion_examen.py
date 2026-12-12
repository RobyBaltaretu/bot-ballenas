"""F4-04 (A2-S-016): la investigación (antes al 41 %): todos los disparadores y filtros de la gramática, sin mirar al
futuro, y el examen de una idea con datos sintéticos (sin red). No se juzga si una idea gana: solo que el camino corre."""

import itertools
import os
import random
import unittest

import investigacion as inv
import laboratorio as lab
from senales import Contexto
from tests.comunes import ConCarpeta, config

H = 3600 * 1000


def paseo(n, semilla=7, inicio=100.0, paso_ms=H):
    """Paseo aleatorio con rachas (para que haya rupturas, cruces y velas grandes)."""
    rng = random.Random(semilla)
    out, px, deriva = [], inicio, 0.0
    for i in range(n):
        if i % 50 == 0:
            deriva = rng.choice((-0.004, 0.0, 0.004))
        o = px
        px = max(1.0, px * (1 + deriva + rng.gauss(0, 0.012)))
        h, lo = max(o, px) * (1 + abs(rng.gauss(0, 0.004))), min(o, px) * (1 - abs(rng.gauss(0, 0.004)))
        out.append({"t": i * paso_ms, "o": str(o), "h": str(h), "l": str(lo), "c": str(px), "v": "10"})
    return out


def combinaciones(gramatica):
    for tipo, params in gramatica.items():
        claves = list(params)
        for valores in itertools.product(*(params[k] for k in claves)):
            yield dict({"tipo": tipo}, **dict(zip(claves, valores)))


class Gramatica(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v = paseo(700)
        cls.ctx = Contexto(cls.v)

    def test_cada_disparador_da_senales_de_los_dos_lados(self):
        for tipo in inv.DISPARADORES:
            lados = set()
            for p in combinaciones({tipo: inv.DISPARADORES[tipo]}):
                if p["tipo"] == "cruce_medias" and p["rapida"] >= p["lenta"]:
                    continue
                for i in range(210, len(self.ctx)):
                    lado = inv._disparo(p, self.ctx, i)
                    if lado:
                        lados.add(lado)
            with self.subTest(tipo):
                self.assertTrue(lados, f"{tipo} no da ninguna señal en 700 velas")

    def test_filtros(self):
        defn_base = {"disparador": {"tipo": "vela_grande", "k": 1.5, "modo": "seguir"}, "sl_atr": 2.0,
                     "salida": "media", "intervalo": "1h"}
        sin = sum(1 for i in range(205, len(self.ctx)) if inv.detectar(dict(defn_base, filtros=[]), self.ctx, i))
        self.assertGreater(sin, 0)
        for f in combinaciones(inv.FILTROS):
            defn = dict(defn_base, filtros=[f])
            n = sum(1 for i in range(205, len(self.ctx)) if inv.detectar(defn, self.ctx, i, btc_alcista=True))
            with self.subTest(f["tipo"]):
                self.assertLessEqual(n, sin)
        # a_favor_btc sin saber el régimen: nunca entra
        defn = dict(defn_base, filtros=[{"tipo": "a_favor_btc"}])
        self.assertEqual(sum(1 for i in range(205, len(self.ctx)) if inv.detectar(defn, self.ctx, i, None)), 0)

    def test_sin_mirar_al_futuro(self):
        rng = random.Random(3)
        for idea in inv.generar(rng, set(), 25):
            defn = idea["def"]
            for i in (260, 400, 650):
                corto = Contexto(self.v[:i + 1])
                with self.subTest(idea=idea["id"], i=i):
                    self.assertEqual(inv.detectar(defn, self.ctx, i, True), inv.detectar(defn, corto, i, True))

    def test_antes_de_205_velas_no_hay_senal(self):
        defn = {"disparador": {"tipo": "vela_grande", "k": 0.1, "modo": "seguir"}, "filtros": [], "sl_atr": 2.0}
        self.assertIsNone(inv.detectar(defn, self.ctx, 100))

    def test_salida_de(self):
        salida, barras = inv.salida_de({"salida": "corta"}, {"tp1_r": 5, "otra": 1})
        self.assertEqual((salida["tp1_r"], salida["otra"], barras), (1.0, 1, 12))


class Examen(ConCarpeta):
    def setUp(self):
        super().setUp()
        self.c = config()
        self.lab_cfg = self.c["laboratorio"]
        lab.configurar_globales(self.c) if hasattr(lab, "configurar_globales") else None
        mercados = [lab.Mercado(m, "1h", paseo(1500, semilla=s, inicio=50.0 + s), []) for s, m in
                    ((1, "AAA"), (2, "BBB"), (3, "CCC"))]
        btc = lab.Mercado("BTC", "1h", paseo(1500, semilla=9, inicio=30000.0), [])
        self.datos = {"mercados": {"1h": mercados, "4h": []}, "btc": {"1h": btc, "4h": None},
                      "filtro_universo": {"1h": None, "4h": None}, "veteranas": {"AAA"}}
        self.fees = (self.c["comisiones"]["taker_pct"] / 100, self.c["comisiones"]["maker_pct"] / 100)

    def defn(self, **k):
        return dict({"disparador": {"tipo": "ruptura", "n": 20}, "filtros": [], "sl_atr": 2.0, "salida": "corta",
                     "intervalo": "1h"}, **k)

    def test_simular_idea_da_operaciones_ordenadas_y_sin_solapes(self):
        trades, salida, barras = inv.simular_idea(self.defn(), self.datos["mercados"]["1h"], self.datos["btc"]["1h"],
                                                  self.c, self.fees)
        self.assertGreater(len(trades), 20)
        self.assertEqual([t["t"] for t in trades], sorted(t["t"] for t in trades))
        for m in ("AAA", "BBB", "CCC"):
            propias = [t for t in trades if t["moneda"] == m]
            for a, b in zip(propias, propias[1:]):
                self.assertLessEqual(a["cierre_ts"], b["t"])                  # una operación por moneda a la vez
        self.assertEqual(barras, 12)
        filtrado, _, _ = inv.simular_idea(self.defn(), self.datos["mercados"]["1h"], None, self.c, self.fees,
                                          filtro_universo=lambda m, t: m == "AAA")
        self.assertTrue(filtrado and all(t["moneda"] == "AAA" for t in filtrado))

    def test_examinar_devuelve_un_veredicto_con_motivo(self):
        for defn in (self.defn(), self.defn(intervalo="4h"),
                     self.defn(disparador={"tipo": "vela_grande", "k": 1.5, "modo": "seguir"}, salida="larga")):
            estado, met = inv.examinar(defn, self.datos, self.c, self.fees, 1000, self.lab_cfg)
            with self.subTest(defn=defn["disparador"]["tipo"], iv=defn["intervalo"]):
                self.assertIn(estado, ("aspirante", "cementerio"))
                if estado == "cementerio":
                    self.assertTrue(met.get("motivo"))

    def test_escribir_informe(self):
        resumen = {"fecha": "2026-12-12", "probadas_hoy": 3, "probadas_total": 1101, "t_requerido": 3.97,
                   "cementerio": 2, "cambios": ["x pasa a aspirante"],
                   "aspirantes": {"x": {"descripcion": "ruptura 20", "t_lab": 4.1, "r_lab": 0.2, "estado": "acumulando",
                                        "shadow": {"n": 3, "r_medio": 0.1}}}}
        reg = {"ideas": {"a": {"estado": "cementerio", "descripcion": "idea a", "motivo": "pocas", "fecha": "2026-12-01"},
                         "x": {"estado": "aspirante", "descripcion": "ruptura 20"}}}
        with unittest.mock.patch.object(inv, "DIR_REGISTRO", self.dir):
            inv.escribir_informe(resumen, reg)
            inv.escribir_informe(dict(resumen, aspirantes={}, cambios=[]), reg)
        with open(os.path.join(self.dir, "investigacion_informe.md"), encoding="utf-8") as fh:
            md = fh.read()
        self.assertIn("Ninguna", md)
        self.assertIn("idea a → pocas", md)
        self.assertTrue(os.path.exists(os.path.join(self.dir, "investigacion_informe.json")))


import unittest.mock  # noqa: E402

if __name__ == "__main__":
    unittest.main()
