"""F1-07 (A3-U-002, A1-Q-012, A3-U-010): el panel dice quién decide de verdad. Desde ADR-001 (30/11/2026) abre el
estado de la estrategia y el cerebro solo mide. Datos sintéticos (ninguno es una operación real)."""

import os
import re
import unittest

import bot
import ledger
import replica_piloto
from ledger import Ledger, nuevo_trade_id, opinion_cerebro, via_decision
from tests.comunes import ConCarpeta

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JS = os.path.join(AQUI, "panel_web", "assets", "js")


def leer(*partes):
    with open(os.path.join(AQUI, *partes), encoding="utf-8") as fh:
        return fh.read()


class LaVia(ConCarpeta):
    def test_hype_del_03_12_sale_como_configuracion(self):
        # Como op-20261203081359-2671de (HYPE, ruptura_4h): estado SIMULADO_VALIDACION y el cerebro «en exploración»
        # diciendo que entraría. Antes: vía «cerebro_exploracion».
        lg = Ledger(os.path.join(self.dir, "registro"))
        tid = nuevo_trade_id()
        lg.registrar("decision", tid, "simulado", moneda="HYPE", lado="S", estrategia="ruptura_4h", aprobada=True,
                     motivos=[], plan={"apalancamiento": 2, "estado_estrategia": "SIMULADO_VALIDACION", "explorando": True},
                     cerebro={"prediccion": 0.12, "exploracion": True, "hash_modelo": "abc"},
                     aprendizaje="estrategia SIMULADO_VALIDACION; cerebro (solo mide): entraría")
        lg.registrar("fill", tid, "simulado", moneda="HYPE", lado="S", rol="entrada", px=30.0, sz=1.0, comision=0.0,
                     fill_id="f1", estimado=False)
        op = lg.operaciones()[0][tid]
        self.assertEqual(op["via"], "configuracion")
        self.assertEqual(op["cerebro_habria"], "entraría")
        self.assertIn("configuracion", ledger.VIAS)

    def test_liga_y_promocion(self):
        base = {"aprobada": True, "cerebro": {"exploracion": True, "prediccion": 0.3}}
        self.assertEqual(via_decision(dict(base, plan={"estado_estrategia": "SIMULADO_PROBATORIO",
                                                       "nivel_liga": "SIMULADO_PROBATORIO"})), "liga")
        self.assertEqual(via_decision(dict(base, plan={"estado_estrategia": "PILOTO_REAL"})), "promocion")

    def test_antes_de_adr001_no_cambia(self):
        # Sin estado de la estrategia, el cerebro sí decidía: se conserva la vía de entonces y no hay «habría dicho».
        d = {"aprobada": True, "plan": {"explorando": True}, "cerebro": {"exploracion": True, "prediccion": 0.2}}
        self.assertEqual(via_decision(d), "cerebro_exploracion")
        self.assertIsNone(opinion_cerebro(d))
        self.assertEqual(via_decision({"aprobada": True, "plan": {}, "cerebro": {"prediccion": 0.2}}), "cerebro")

    def test_opinion_con_el_campo_abrir(self):
        d = {"aprobada": True, "plan": {"estado_estrategia": "SIMULADO_VALIDACION"},
             "cerebro": {"abrir": False, "abstencion": True}}
        self.assertEqual(opinion_cerebro(d), "se abstuvo")
        d["cerebro"] = {"abrir": False, "prediccion": -0.1}
        self.assertEqual(opinion_cerebro(d), "no entraría")

    def test_replica_admite_la_via_del_real(self):
        self.assertIn("configuracion", replica_piloto.VIAS_REAL)
        self.assertIn("promocion", replica_piloto.VIAS_REAL)
        self.assertNotIn("liga", replica_piloto.VIAS_REAL)


class ElBot(unittest.TestCase):
    def test_guarda_la_opinion_y_no_marca_exploracion(self):
        src = leer("bot.py")
        self.assertNotIn('plan["explorando"] = True', src)
        self.assertRegex(src, r'"cerebro": \{k: dec\.get\(k\) for k in \([^)]*"abrir"\)')

    def test_validar_config_avisa_de_claves_sin_efecto(self):
        c = {"cerebro": {"decide": True, "exploracion_simulado": ["4h"]}, "exploracion_amplia": {"activa": True},
             "aprendizaje": {"activo": True}}
        avisos = bot.claves_sin_efecto(c)
        self.assertEqual(len(avisos), 4)
        self.assertEqual(bot.claves_sin_efecto({"cerebro": {}, "exploracion_amplia": {"activa": False}}), [])


class LosTextos(unittest.TestCase):
    """Ningún texto del panel dice que el cerebro decide (ESTADO_ACTUAL.md: solo mide) ni da instrucciones caducadas."""

    PROHIBIDO = (r"único que decide", r"decide qué propuestas se operan", r"Decide en este modo",
                 r"quién decide qué se opera", r"Arranca con INICIAR\.bat o con: python -m carry\.motor",
                 r"Se arranca con INICIAR\.bat o python -m carry\.motor", r"tras el laboratorio del (domingo )?22/11",
                 r"Dos estrategias fijadas", r"Giro tras exceso: RSI", r"Objetivo y analista", r"Noticias cripto",
                 r"Es una hipótesis de investigación: solo registra, no opera por defecto")

    def textos(self):
        archivos = [os.path.join("taller.py"), os.path.join("panel_web", "index.html")]
        for raiz, _, nombres in os.walk(JS):
            archivos += [os.path.relpath(os.path.join(raiz, n), AQUI) for n in nombres if n.endswith(".js")]
        return {a: leer(a) for a in archivos}

    def test_sin_textos_obsoletos(self):
        for archivo, s in self.textos().items():
            for patron in self.PROHIBIDO:
                self.assertIsNone(re.search(patron, s), f"{archivo}: «{patron}»")

    def test_los_iconos_de_mas_existen(self):
        s = leer("panel_web", "assets", "js", "vistas", "mas.js")
        bloque = s[s.index("const ICONOS = {"):s.index("};", s.index("const ICONOS = {"))]
        definidos = set(re.findall(r"^\s+(\w+):", bloque, re.M))
        usados = set(re.findall(r'enlace\("#/[^"]*", "(\w+)"', s)) | set(re.findall(r'icono\("(\w+)"\)', s))
        self.assertTrue(usados)
        self.assertLessEqual(usados, definidos, f"faltan: {usados - definidos}")


if __name__ == "__main__":
    unittest.main()
