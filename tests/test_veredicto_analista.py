"""Veredicto de la prueba de dos semanas y analista (Groq siempre simulado: ninguna prueba llega a la red)."""

import json
import os
import tempfile
import unittest

import investigacion
import veredicto as vd

DENTRO = vd.INICIO_TS + 86400                       # jueves 05/11/2026
LUNES = vd.INICIO_TS + 5 * 86400 + 12 * 3600        # lunes 09/11/2026 12:00 UTC
GENERADO = "2026-11-08T08:00:00+00:00"
IDEA = {"disparador": {"tipo": "ruptura", "n": 20}, "filtros": [{"tipo": "a_favor_btc"}], "salida": "media", "sl_atr": 2.0, "intervalo": "4h"}


def lab(estado="no_supera", carry=None, generado=GENERADO):
    # F2-05: el veredicto juzga la regla que opera el carry (regla_operada) con la rentabilidad por calendario
    return {"generado": generado, "investigacion": {"carry_realista": {"regla_operada": {"holdout": carry or {}}}},
            "resultados": {"a_4h": {"estado_evaluacion": estado, "holdout": {"r_medio": 0.2}, "fuera_de_muestra": {"r_medio": 0.3}}}}


def op(r, estrategia="a_4h", ts=DENTRO):
    return {"estrategia": estrategia, "cerrada_ts": ts, "pnl_neto": r, "r_neto": r, "moneda": "ETH"}


class Veredicto(unittest.TestCase):
    def test_sin_nada_no_vale(self):
        self.assertEqual(vd.evaluar(lab(), [], ahora=DENTRO)["resultado"], "no_vale")

    def test_supera_el_laboratorio_va_adelante(self):
        self.assertEqual(vd.evaluar(lab("supera"), [], ahora=DENTRO)["resultado"], "adelante")

    def test_un_laboratorio_anterior_a_la_prueba_no_cuenta(self):
        v = vd.evaluar(lab("supera", generado="2026-11-01T07:00:00+00:00"), [], ahora=DENTRO, per=vd.periodo(0))
        self.assertEqual(v["resultado"], "pendiente")
        self.assertEqual(v["criterios"][0]["estado"], "pendiente")
        # Si la prueba acaba sin un laboratorio válido, no hay nada que avale seguir.
        self.assertEqual(vd.evaluar(lab("supera", generado="2026-11-01T07:00:00+00:00"), [], ahora=vd.FIN_TS,
                                    per=vd.periodo(0))["resultado"], "no_vale")

    def test_en_vivo_claramente_peor_lo_contradice(self):
        self.assertEqual(vd.evaluar(lab("supera"), [op(-1.0)] * 20, ahora=DENTRO)["resultado"], "no_vale")

    def test_pocas_operaciones_no_contradicen(self):
        self.assertEqual(vd.evaluar(lab("supera"), [op(-1.0)] * 5, ahora=DENTRO)["resultado"], "adelante")

    def test_carry_que_aguanta_cambia_de_rumbo(self):
        carry = {"rentab_anual_calendario_pct": 7.4, "t": 8.9, "n": 98}
        v = vd.evaluar(lab(carry=carry), [], ahora=DENTRO)
        self.assertEqual(v["resultado"], "cambiar_de_rumbo")
        self.assertEqual(v["objetivo"]["capital_eur_con_carry"], [48649, 64865])

    def test_provisional_hasta_el_final(self):
        self.assertTrue(vd.evaluar(lab(), [], ahora=DENTRO)["provisional"])
        self.assertFalse(vd.evaluar(lab(), [], ahora=vd.FIN_TS, per=vd.periodo(0))["provisional"])

    def test_semanas_y_objetivo(self):
        s = vd.evaluar(lab(), [op(30.0)], latente=-5.0, saldo=230, ahora=DENTRO)["semanas"]
        self.assertEqual((s[0]["cerradas_usd"], s[0]["total_usd"]), (30.0, 25.0))     # la semana en curso suma las abiertas
        self.assertTrue(s[0]["en_positivo"])
        self.assertTrue(s[0]["llega_al_objetivo"])
        self.assertFalse(s[1]["empezada"])

    def test_operaciones_de_antes_no_cuentan(self):
        v = vd.evaluar(lab(), [op(5.0, ts=vd.INICIO_TS - 1)], ahora=DENTRO, per=vd.periodo(0))
        self.assertEqual(v["en_vivo"], {})


class Periodos(unittest.TestCase):
    """Semanas de lunes a domingo desde el 02/11 y periodos de dos semanas que se renuevan solos (Roberto, 28/11). La
    prueba original (04/11-18/11) es el periodo 0."""
    P2 = vd.ANCLA_TS + 20 * 86400                    # domingo 22/11/2026: periodo 2 (16/11-29/11)

    def test_semanas_y_periodos_empiezan_en_lunes(self):
        from datetime import datetime, timezone
        for n in (1, 2, 3, 7):
            p = vd.periodo(n)
            self.assertEqual(datetime.fromtimestamp(p["inicio"], timezone.utc).weekday(), 0)      # lunes
            self.assertEqual(p["fin"] - p["inicio"], 14 * 86400)
        self.assertEqual(datetime.fromtimestamp(vd.periodo(1)["inicio"], timezone.utc).strftime("%d/%m"), "02/11")
        self.assertEqual(datetime.fromtimestamp(vd.periodo(2)["inicio"], timezone.utc).strftime("%d/%m"), "16/11")
        self.assertEqual(datetime.fromtimestamp(vd.periodo(3)["inicio"], timezone.utc).strftime("%d/%m"), "30/11")
        self.assertEqual(vd.periodo_de(DENTRO)["n"], 1)
        self.assertEqual(vd.periodo_de(self.P2)["n"], 2)
        self.assertEqual(vd.periodo_de(vd.periodo(3)["inicio"])["n"], 3)
        domingo = datetime(2026, 11, 29, 23, 59, tzinfo=timezone.utc).timestamp()
        lunes = datetime(2026, 11, 30, 0, 0, tzinfo=timezone.utc).timestamp()
        self.assertEqual((vd.semana_de(domingo)[0], vd.semana_de(lunes)[0]), (4, 5))
        v = vd.evaluar(lab(), [], ahora=self.P2)
        self.assertEqual((v["periodo"], v["inicio"], v["terminada"], v["dias_restantes"]), (2, vd.periodo(2)["inicio"], False, 8.0))
        self.assertEqual([s["semana"] for s in v["semanas"]], [3, 4])
        self.assertTrue(vd.periodo(0)["prueba"])

    def test_todas_las_semanas_desde_el_2_11(self):
        lunes_23 = vd.ANCLA_TS + 21 * 86400
        ops = [op(10.0, ts=vd.ANCLA_TS + 3600), op(-2.0, ts=lunes_23 - 1), op(5.0, ts=lunes_23 + 1)]   # dom 22 / lun 23
        ss = vd.semanas_desde(ops, latente=1.0, ahora=lunes_23 + 86400)
        self.assertEqual([s["semana"] for s in ss], [4, 3, 2, 1])
        self.assertEqual((ss[0]["cerradas_usd"], ss[0]["total_usd"], ss[0]["en_curso"]), (5.0, 6.0, True))
        self.assertEqual(ss[1]["cerradas_usd"], -2.0)                  # el domingo cuenta en la semana que acaba
        self.assertEqual(ss[3]["cerradas_usd"], 10.0)

    def test_cada_periodo_cuenta_sus_operaciones_y_su_laboratorio(self):
        lab22 = lab("supera", generado="2026-11-22T08:00:00+00:00")
        v = vd.evaluar(lab22, [op(1.0, ts=DENTRO), op(2.0, ts=self.P2)], ahora=self.P2)
        self.assertEqual(v["en_vivo"]["a_4h"]["n"], 1)            # la del periodo 1 ya no cuenta
        self.assertEqual(v["resultado"], "adelante")
        self.assertEqual(v["semanas"][0]["desde"], vd.periodo(2)["inicio"])
        # El laboratorio de la semana antes del inicio cuenta; uno de antes, no.
        self.assertTrue(vd.evaluar(lab("supera", generado="2026-11-08T08:00:00+00:00"), [], ahora=self.P2)["lab_vigente"])
        self.assertFalse(vd.evaluar(lab("supera", generado="2026-11-01T08:00:00+00:00"), [], ahora=self.P2)["lab_vigente"])

    def test_cada_periodo_elige_su_laboratorio(self):
        viejos = [lab(generado="2026-11-08T08:00:00+00:00"), lab(generado="2026-11-15T09:00:00+00:00")]
        actual = lab(generado="2026-11-22T08:00:00+00:00")
        self.assertEqual(vd.elegir_lab(vd.periodo(1), actual, viejos)["generado"], "2026-11-15T09:00:00+00:00")
        self.assertEqual(vd.elegir_lab(vd.periodo(2), actual, viejos)["generado"], "2026-11-22T08:00:00+00:00")
        self.assertEqual(vd.elegir_lab(vd.periodo(5), actual, viejos), actual)       # ninguno vale: el vigente
        self.assertFalse(vd.evaluar(actual, [], ahora=vd.periodo(5)["inicio"] + 99, per=vd.periodo(5))["lab_vigente"])

    def test_un_laboratorio_posterior_no_juzga_un_periodo_cerrado(self):
        per = vd.periodo(2)
        tarde = lab("supera", generado="2026-12-06T08:00:00+00:00")
        self.assertEqual(vd.evaluar(tarde, [], ahora=per["fin"], per=per)["resultado"], "sin_laboratorio")

    def test_archiva_solo_una_vez_y_con_su_laboratorio(self):
        with tempfile.TemporaryDirectory() as d:
            lab15 = lab(generado="2026-11-15T09:00:00+00:00", carry={"rentab_anual_calendario_pct": 7.0, "t": 9.0, "n": 99})
            self.assertEqual(vd.archivar(d, lab15, [], ahora=DENTRO), [])               # nada terminado aún
            self.assertTrue(vd.historial_labs(d))                                       # pero el laboratorio queda guardado
            lab22 = lab(generado="2026-11-22T08:00:00+00:00")                            # sin carry
            self.assertEqual(vd.archivar(d, lab22, [op(1.0)], ahora=self.P2), [0, 1])   # la prueba y el periodo 1
            self.assertEqual(vd.archivar(d, lab22, [], ahora=self.P2), [])               # no se repite
            h = {p["periodo"]: p for p in vd.historial(d)}
            self.assertEqual(h[1]["lab_generado"], "2026-11-15T09:00:00+00:00")         # SU laboratorio, no el de hoy
            self.assertEqual(h[1]["resultado"], "cambiar_de_rumbo")
            self.assertTrue(h[0]["prueba"])
            fin2 = vd.periodo(2)["fin"]
            self.assertEqual(vd.archivar(d, lab22, [op(-1.0, ts=self.P2)], ahora=fin2 + 600), [2])
            h = {p["periodo"]: p for p in vd.historial(d)}
            self.assertFalse(h[2]["archivado_tarde"])
            self.assertEqual(h[2]["en_vivo"]["a_4h"]["n"], 1)
            self.assertEqual(len(vd.historial_labs(d)), 2)


def op_cerrada(tid="op-1", r=-1.0, estrategia="a_4h", **extra):
    return dict({"trade_id": tid, "moneda": "ETH", "lado": "L", "estrategia": estrategia, "pnl_neto": r, "r_neto": r, "alertas": [],
                 "eventos": [{"tipo": "decision", "cerebro": {"prediccion": 0.2, "faltan": []}}]}, **extra)


class SeriesExternas(unittest.TestCase):
    """Se decide al cerrar la vela: nunca con una vela leída antes de que cerrara."""
    H = 3600

    def contexto(self, lector):
        import contexto_externo as ce
        c = ce.ContextoExterno.__new__(ce.ContextoExterno)
        c.bloqueo, c.lectores, c.recientes = __import__("threading").Lock(), [lector], {}
        c.datos = {"ETH": {"fuentes": {"binance": {"simbolo": "ETHUSDT"}}}}
        return c

    def lector(self, fallo=False):
        H, prueba = self.H, self

        class Lector:
            nombre = "binance"
            lecturas = 0

            def recientes(self, simbolo):
                Lector.lecturas += 1
                if fallo:
                    raise OSError("sin red")
                return {"1h": [{"t": k * H * 1000, "c": 1.0, "v": 1.0, "tb": 1.0} for k in range(prueba.CIERRE - 3, prueba.CIERRE)],
                        "funding": []}
        return Lector()

    CIERRE = 500000

    def test_lectura_anterior_al_cierre_se_repite(self):
        lec = self.lector()
        c = self.contexto(lec)
        ahora = self.CIERRE * self.H + 30
        c.recientes["ETH"] = {"ts": ahora - 60, "1h": [{"t": (self.CIERRE - 1) * self.H * 1000, "c": 9.0, "v": 1.0}], "funding": []}
        velas, _ = c.series_cerebro("ETH", "1h", 1200, ahora)
        self.assertEqual(lec.lecturas, 1)
        self.assertEqual(velas[-1]["t"], (self.CIERRE - 1) * self.H * 1000)
        self.assertEqual(velas[-1]["c"], 1.0)                  # la buena, no la parcial

    def test_si_no_se_puede_releer_la_vela_parcial_no_se_usa(self):
        c = self.contexto(self.lector(fallo=True))
        ahora = self.CIERRE * self.H + 30
        c.recientes["ETH"] = {"ts": ahora - 60, "1h": [{"t": (self.CIERRE - 1) * self.H * 1000, "c": 9.0, "v": 1.0}], "funding": []}
        self.assertIsNone(c.series_cerebro("ETH", "1h", 1200, ahora)[0])


class Limites(unittest.TestCase):
    def test_el_apalancamiento_de_simulado_no_llega_al_piloto_real(self):
        from riesgo import APALANCAMIENTO_MAX_PILOTO, TECHOS_REAL, limites_efectivos
        from tests.comunes import config
        techo = TECHOS_REAL["apalancamiento_max"]                 # CP-M09: el techo duro del real (2×) manda siempre
        c = config()
        c["riesgo"]["apalancamiento_max"] = 5
        self.assertEqual(limites_efectivos(c)["apalancamiento_max"], 5)
        c["modo"] = "real"
        self.assertEqual(limites_efectivos(c)["apalancamiento_max"], min(APALANCAMIENTO_MAX_PILOTO, techo))
        c["piloto_real"]["apalancamiento_max"] = 5                 # solo si el piloto lo permite expresamente...
        self.assertEqual(limites_efectivos(c)["apalancamiento_max"], min(5, techo))   # ...y nunca por encima del techo
        c["piloto_real"]["apalancamiento_max"] = 10                # y nunca más que el general (ni que el techo)
        self.assertEqual(limites_efectivos(c)["apalancamiento_max"], min(5, techo))

    def test_mercados_del_piloto_admite_todo_el_universo(self):
        from bot import mercado_en_piloto
        from tests.comunes import config
        c = config()
        self.assertEqual(c["piloto_real"]["mercados"], ["BTC", "ETH"])        # por defecto, prudente
        self.assertEqual(c["piloto_real"]["apalancamiento_max"], 3)
        self.assertTrue(mercado_en_piloto(c, "BTC"))
        self.assertFalse(mercado_en_piloto(c, "kPEPE"))
        c["piloto_real"]["mercados"] = ["*"]
        self.assertTrue(mercado_en_piloto(c, "kPEPE"))


class ListonPorFamilias(unittest.TestCase):
    def test_variantes_de_una_familia_no_suben_el_liston(self):
        import tempfile
        import validacion as vd
        with tempfile.TemporaryDirectory() as d:
            rv = vd.RegistroVariantes(os.path.join(d, "v.json"))
            ideas = {f"inv:{k}": {"disparador": {"tipo": "rsi", "n": k}, "intervalo": "1h"} for k in range(200)}
            rv.añadir(list(ideas), familias={i: vd.familia_idea(x) for i, x in ideas.items()})
            self.assertEqual((rv.total(), rv.efectivas()), (200, 1))
            nueva = {"disparador": {"tipo": "banda"}, "intervalo": "4h"}           # un TIPO nuevo sí cuenta
            rv.añadir(["inv:nueva"], familias={"inv:nueva": vd.familia_idea(nueva)})
            self.assertEqual(rv.efectivas(), 2)
            rv.añadir(["lab:abc", "lab:def", "cerebro:v1:x"])                 # sin familia: antiguas + cerebro
            self.assertEqual(rv.efectivas(), 4)
            rv.guardar()
            self.assertEqual(vd.RegistroVariantes(os.path.join(d, "v.json")).efectivas(), 4)
            self.assertLess(vd.t_requerido(rv.efectivas(), n_ops=60), vd.t_requerido(rv.total(), n_ops=60))


class FamiliasFinas(unittest.TestCase):
    """CP-M20 (auditoría 26/11/2026): dos ideas que solo difieren en el filtro son familias distintas para el listón de
    la investigación; el del laboratorio sigue por familias gruesas (decisión de Roberto del 19/11)."""

    def test_ideas_que_difieren_solo_en_filtro(self):
        import validacion as vd
        a = dict(IDEA, filtros=[{"tipo": "a_favor_btc"}])
        b = dict(IDEA, filtros=[{"tipo": "eficiencia_alta", "min": 0.4}])
        c = dict(IDEA, filtros=[{"tipo": "a_favor_btc"}], sl_atr=3.0)            # solo cambia un umbral
        self.assertEqual(vd.familia_idea(a), vd.familia_idea(b))                   # gruesa: la misma
        self.assertNotEqual(vd.familia_idea_fina(a), vd.familia_idea_fina(b))      # fina: distintas
        self.assertEqual(vd.familia_idea_fina(a), vd.familia_idea_fina(c))
        with tempfile.TemporaryDirectory() as d:
            rv = vd.RegistroVariantes(os.path.join(d, "v.json"))
            ideas = {"inv:a": a, "inv:b": b, "inv:c": c}
            rv.añadir(list(ideas), familias={i: vd.familia_idea(x) for i, x in ideas.items()},
                      familias_finas={i: vd.familia_idea_fina(x) for i, x in ideas.items()})
            rv.añadir(["lab:1", "lab:2"], familias={"lab:1": "lab:ruptura@4h", "lab:2": "lab:ruptura@4h"})
            self.assertEqual(rv.efectivas(), 2)                    # laboratorio: ruptura@4h + inv:ruptura@4h
            self.assertEqual(rv.efectivas(fina=True), 3)           # investigación: dos familias finas + la del lab
            rv.guardar()
            self.assertEqual(vd.RegistroVariantes(os.path.join(d, "v.json")).efectivas(fina=True), 3)


class EstudioSalidas(unittest.TestCase):
    def test_resumen(self):
        filas = [{"disparo": "a", "salida": "corta", "n": 10, "r_senal": -0.2, "r_aleatoria": -0.1},
                 {"disparo": "a", "salida": "larga", "n": 30, "r_senal": 0.2, "r_aleatoria": 0.1},
                 {"disparo": "b", "salida": "corta", "n": 10, "r_senal": 0.0, "r_aleatoria": -0.1},
                 {"disparo": "b", "salida": "larga", "n": 30, "r_senal": 0.0, "r_aleatoria": 0.1}]
        r = investigacion.resumir_estudio(filas)
        self.assertEqual(r["por_salida"]["larga"]["ops"], 60)
        self.assertEqual(r["por_salida"]["larga"]["r_senal"], 0.1)
        self.assertEqual(r["rango_entre_salidas_aleatoria"], 0.2)
        self.assertEqual(r["rango_entre_disparos_senal"], 0.0)
        self.assertEqual(investigacion.resumir_estudio([])["rango_entre_salidas_senal"], None)

    def test_las_entradas_del_estudio_son_de_la_gramatica(self):
        for d in investigacion.ESTUDIO_DISPAROS:
            self.assertTrue(investigacion.idea_valida({"disparador": d, "filtros": [], "salida": "media", "sl_atr": 2.0, "intervalo": "4h"}), d)


class EstudioRegimen(unittest.TestCase):
    def par(self, iv, sin, con):
        return {"intervalo": iv, "disparo": "x", "n_sin": 50, "n_con": 40, "r_sin": sin, "r_con": con}

    def test_mejora_consistente(self):
        r = investigacion.resumir_regimen([self.par("4h", -0.1, 0.1)] * 10)
        self.assertEqual((r["pares"], r["mejora_en"]), (10, 10))
        self.assertLess(r["p_signos"], 0.01)
        # F2-03: la prueba de signos sola no valida el filtro (los pares no son independientes)
        self.assertIn("CRITERIO", r["lectura"])
        self.assertFalse(r["validado"])

    def test_mezcla_no_se_lleva_a_investigacion(self):
        filas = [self.par("1h", -0.1, 0.1), self.par("1h", 0.1, -0.1)] * 3
        r = investigacion.resumir_regimen(filas)
        self.assertEqual(r["mejora_en"], 3)
        self.assertGreater(r["p_signos"], 0.5)
        self.assertIn("no validado", r["lectura"])
        self.assertEqual(r["por_intervalo"]["1h"]["pares"], 6)

    def test_sin_pares(self):
        self.assertEqual(investigacion.resumir_regimen([])["pares"], 0)


class ContraMercado(unittest.TestCase):
    @staticmethod
    def f(lado, bruto, com=0.1):
        return {"lado": lado, "pnl_bruto": bruto, "comisiones": com, "pnl_neto": bruto - com}

    def test_ganar_en_cortos_con_mercado_a_la_baja_es_mercado(self):
        # Cuatro cortos que ganan y un largo que pierde: todo corto habría ganado más.
        r = vd.contra_mercado([self.f("S", 2), self.f("S", 2), self.f("S", 2), self.f("S", 2), self.f("L", -3)])
        self.assertEqual((r["cortos"], r["largos"]), (4, 1))
        self.assertAlmostEqual(r["bot_usd"], 4.5)
        self.assertAlmostEqual(r["todo_corto_usd"], 10.5)
        self.assertFalse(r["mejor_que_todo_corto"])
        self.assertIn("caída del mercado", r["lectura"])

    def test_elegir_bien_la_direccion_suma(self):
        r = vd.contra_mercado([self.f("S", 2), self.f("L", 2)])        # el largo gana: el mercado subió en esa
        self.assertTrue(r["mejor_que_todo_corto"])
        self.assertIn("sumó", r["lectura"])

    def test_sin_datos_y_en_evaluar(self):
        self.assertEqual(vd.contra_mercado([])["n"], 0)
        v = vd.evaluar(lab(), [dict(op(1.0), lado="S", pnl_bruto=1.1, comisiones=0.1)], ahora=DENTRO)
        self.assertEqual(v["contra_mercado"]["n"], 1)
        # No cambia el veredicto ni los criterios de la prueba.
        self.assertEqual([c["clave"] for c in v["criterios"]], ["laboratorio", "vivo", "carry"])


class Gramatica(unittest.TestCase):
    def test_idea_valida(self):
        self.assertTrue(investigacion.idea_valida(IDEA))
        for mala in ({}, dict(IDEA, sl_atr=9), dict(IDEA, extra=1), dict(IDEA, filtros=[{"tipo": "x"}]),
                     dict(IDEA, disparador={"tipo": "ruptura", "n": 7}), dict(IDEA, disparador={"tipo": "ruptura"}),
                     dict(IDEA, disparador={"tipo": "cruce_medias", "rapida": 20, "lenta": 30, "x": 1})):
            self.assertFalse(investigacion.idea_valida(mala), mala)


