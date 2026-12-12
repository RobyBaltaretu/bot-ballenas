"""F3-02 (A3-I-004, A3-U-013, A3-I-005, A3-I-016, A3-I-017): la IA de noticias e inteligencia, medida y acotada.

- El índice de riesgo informativo no se infla con muchos sucesos medianos y dice que no está calibrado.
- «Crítico» exige verificación (2 fuentes independientes, una oficial o un dato medido).
- Lo que dice la IA se coteja con lo que recibió: tickers inventados fuera, cifras sin respaldo marcadas.
- Groq recibe un JSON Schema estricto si el modelo lo admite (y se vuelve a json_object si lo rechaza).
- El cupo del día se reparte en franjas.
- La evaluación se separa por modelo y el panel no enseña «COMPRA» como una orden.
Nada de esto decide operaciones: son pruebas de presentación y de validación."""
import copy
import json
import os
import shutil
import tempfile
import unittest

import configuracion
import inteligencia as I
import noticias_ia as N
from tests.test_noticias import GroqFalso, lista_noticias, respuesta

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AHORA = 1_800_000_000


def evento(i, impacto, cred=70, edad_h=1):
    return {"id": f"e{i}", "estado": "nuevo", "primera_publicacion_ts": AHORA - edad_h * 3600,
            "puntuaciones": {"impacto": impacto, "sistemico": 0, "credibilidad": cred}}


class IndiceRiesgo(unittest.TestCase):
    def test_muchos_moderados_no_hacen_un_riesgo_alto(self):
        evs = {f"e{i}": evento(i, 45) for i in range(200)}
        c = I.contexto_riesgo(evs, AHORA)
        self.assertLess(c["riesgo_informativo"], 40)                  # antes: 70 («alto») con 0 críticos
        self.assertFalse(c["calibrado"])
        self.assertIn("0,6", c["formula"])

    def test_uno_maximo_pesa_y_tres_maximos_llegan_a_100(self):
        uno = I.contexto_riesgo({"a": evento(0, 100, 100)}, AHORA)
        self.assertEqual(uno["riesgo_informativo"], 60)
        tres = I.contexto_riesgo({f"e{i}": evento(i, 100, 100) for i in range(3)}, AHORA)
        self.assertEqual(tres["riesgo_informativo"], 100)
        self.assertEqual(I.contexto_riesgo({}, AHORA)["riesgo_informativo"], 0)


class NivelCritico(unittest.TestCase):
    def test_critico_exige_verificacion(self):
        una = {"independientes": 1, "oficial": False}
        self.assertEqual(I.nivel_verificado(95, una), "alto")
        self.assertEqual(I.nivel_verificado(95, {"independientes": 2, "oficial": False}), "critico")
        self.assertEqual(I.nivel_verificado(95, {"independientes": 0, "oficial": True}), "critico")
        self.assertEqual(I.nivel_verificado(95, una, medido=True), "critico")
        self.assertEqual(I.nivel_verificado(65, una), "alto")           # por debajo de crítico no cambia nada
        self.assertEqual(I.nivel_verificado(45, una), "moderado")


class Cotejo(unittest.TestCase):
    NOTICIA = {"id": "n1", "titulo": "Bitcoin rises as ETF takes 500 million", "resumen": "Inflows grew 3.21 %."}

    def validar(self, extra):
        d = {"id": "n1", "titulo_es": "Sube", "sesgo": "alcista", "importancia": "alta", **extra}
        return N.validar(json.dumps({"noticias": [d]}), {"n1"}, {"n1": N.permitidos_de(self.NOTICIA)},
                         {"n1": N.numeros(self.NOTICIA["titulo"] + " " + self.NOTICIA["resumen"])})["n1"]

    def test_ticker_inventado_fuera_y_postura_sin_moneda_valida_fuera(self):
        a = self.validar({"monedas": ["FAKECOIN", "BTC"], "postura": "compra", "postura_moneda": "FAKECOIN"})
        self.assertEqual(a["monedas"], ["BTC"])
        self.assertEqual(a["tickers_descartados"], ["FAKECOIN"])
        self.assertIsNone(a.get("postura"))

    def test_las_monedas_por_nombre_cuentan(self):
        self.assertIn("BTC", N.tickers_en("Bitcoin rallies"))
        self.assertIn("ETH", N.tickers_en("Ethereum upgrade"))

    def test_cifras_sin_respaldo_se_marcan(self):
        a = self.validar({"monedas": ["BTC"], "claves": ["El ETF recibió 987 millones", "Entraron 500 millones",
                                                         "Subida del 3,2 %", "Hay 2 fondos"]})
        self.assertEqual(a["claves_sin_verificar"], ["El ETF recibió 987 millones"])

    def test_informe_coteja_activos_y_hechos_con_sus_fuentes(self):
        paquete = {"evento": {"titulo": "Solana outage"},
                   "fuentes": [{"ref": "F1", "titular": "Solana halts for 4 hours", "resumen": "Losses of 120 million"}],
                   "mercado": {"BTC": {"precio": 90000}}}
        inf = {"titulo_es": "Parón", "resumen_es": "Parón de Solana", "que_ocurrio": "Se paró",
               "hechos": [{"texto": "Pérdidas de 120 millones", "fuentes": ["F1"]},
                          {"texto": "Pérdidas de 900 millones", "fuentes": ["F1"]}],
               "activos": [{"ticker": "SOL", "relacion": "directo", "direccion": "bajista", "intensidad": "alta"},
                           {"ticker": "DOGE", "relacion": "indirecto", "direccion": "bajista", "intensidad": "baja"}],
               "conclusion": {"texto": "Riesgo de red."}}
        r = N.validar_informe(json.dumps(inf), ["F1"], N.cotejo_informe(paquete))
        self.assertEqual([a["ticker"] for a in r["activos"]], ["SOL"])
        self.assertEqual(r["tickers_descartados"], ["DOGE"])
        self.assertEqual([h["verificado"] for h in r["hechos"]], [True, False])
        self.assertEqual(r["hechos"][1]["cifras_sin_verificar"], ["900"])


class EsquemaEstricto(unittest.TestCase):
    def setUp(self):
        N._ESQUEMA_RECHAZADO.clear()

    def tearDown(self):
        N._ESQUEMA_RECHAZADO.clear()

    def capturar(self, respuestas):
        enviado = []
        falso = GroqFalso(respuestas)

        def post(url, timeout, headers, json):
            enviado.append(copy.deepcopy(json))
            return falso(url, timeout, headers, json)
        return post, enviado

    def test_esquemas_validos_para_groq(self):
        for esq in (N._esquema_noticias(), N._esquema_informe()):
            self.assertTrue(esq["strict"])
            pila = [esq["schema"]]
            while pila:                                              # todo objeto: required completo y sin extras
                s = pila.pop()
                if s.get("type") == "object" or "object" in (s.get("type") or ()):
                    self.assertFalse(s["additionalProperties"])
                    self.assertEqual(set(s["required"]), set(s["properties"]))
                    pila.extend(s["properties"].values())
                if s.get("items"):
                    pila.append(s["items"])

    def test_modelo_estricto_usa_json_schema_y_vuelve_a_json_object_si_lo_rechaza(self):
        post, enviado = self.capturar([{"noticias": []}])
        N.consultar({"x": 1}, "k", "openai/gpt-oss-120b", post, esquema=N._esquema_noticias())
        self.assertEqual(enviado[0]["response_format"]["type"], "json_schema")
        post, enviado = self.capturar([(400, {"error": {"message": "schema"}}), {"noticias": []}])
        N.consultar({"x": 1}, "k", "openai/gpt-oss-20b", post, esquema=N._esquema_noticias())
        self.assertEqual([e["response_format"]["type"] for e in enviado], ["json_schema", "json_object"])
        post, enviado = self.capturar([{"noticias": []}])                 # rechazado: un tiempo sin pedirlo
        N.consultar({"x": 1}, "k", "openai/gpt-oss-20b", post, esquema=N._esquema_noticias())
        self.assertEqual(enviado[0]["response_format"]["type"], "json_object")

    def test_modelo_no_estricto_usa_json_object(self):
        post, enviado = self.capturar([{"noticias": []}])
        N.consultar({"x": 1}, "k", "otro/modelo", post, esquema=N._esquema_noticias())
        self.assertEqual(enviado[0]["response_format"], {"type": "json_object"})


class CupoPorFranjas(unittest.TestCase):
    def test_tope_por_franja(self):
        dia = AHORA - AHORA % 86400
        self.assertEqual([N.tope_franja(300, dia + h * 3600, 4) for h in (0, 7, 13, 23)], [75, 150, 225, 300])
        self.assertEqual(N.tope_franja(300, dia, 1), 300)
        self.assertEqual(N.tope_franja(0, dia, 4), 0)                     # 0 = sin tope, como antes

    def test_analizar_no_gasta_el_dia_a_primera_hora(self):
        raiz = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, raiz, True)
        with open(os.path.join(raiz, ".env"), "w", encoding="utf-8") as fh:
            fh.write("GROQ_API_KEY=gsk_prueba_no_real_9999\n")
        ahora = AHORA - AHORA % 86400 + 1800                               # 00:30 UTC
        cfg = {"activa": True, "max_consultas_dia": 8, "noticias_por_consulta": 1, "consultas_por_pasada": 5,
               "horas_max": 24, "franjas": 4, "modelos_reserva": []}
        groq = GroqFalso([respuesta([f"id{i}"]) for i in range(5)])
        N.analizar(raiz, lista_noticias(5, ahora), cfg, ahora=ahora, post=groq, dormir=lambda s: None)
        self.assertEqual(len(groq.enviado), 2)                             # 8 / 4 franjas: 2 a primera hora

    def test_config_franjas(self):
        self.assertEqual(configuracion.DEFECTOS["noticias"]["ia"]["franjas"], 4)


class PorModelo(unittest.TestCase):
    def test_marcador_separa_por_modelo(self):
        class P:
            def precio(self, m, t):
                return 110.0 if t > AHORA else 100.0
        posturas = [{"id": "a", "ts": AHORA, "postura": "compra", "moneda": "SOL", "precio": 100.0, "modelo": "m1"},
                    {"id": "b", "ts": AHORA, "postura": "venta", "moneda": "SOL", "precio": 100.0, "modelo": "m2"}]
        h24 = N.marcador(posturas, P(), AHORA + 25 * 3600)["horizontes"]["24h"]
        self.assertEqual(h24["por_modelo"]["m1"]["aciertos"], 1)
        self.assertEqual(h24["por_modelo"]["m2"]["aciertos"], 0)

    def test_la_prediccion_guarda_el_modelo(self):
        class P:
            def precio(self, m, t):
                return 100.0
        pr = I.prediccion({"id": "e", "fuentes": []}, {"ts": AHORA, "modelo": "openai/gpt-oss-20b", "activos": []}, P())
        self.assertEqual(pr["modelo"], "openai/gpt-oss-20b")


class Panel(unittest.TestCase):
    def leer(self, nombre):
        with open(os.path.join(RAIZ, "panel_web", "assets", "js", "vistas", nombre), encoding="utf-8") as fh:
            return fh.read()

    def test_la_postura_es_una_opinion_con_su_acierto(self):
        js = self.leer("noticias.js")
        self.assertNotIn("▲ COMPRA", js)
        self.assertNotIn("▼ VENTA", js)
        self.assertIn("opinión alcista de la IA (sin evidencia)", js)
        self.assertIn("postura-atenuada", js)
        self.assertIn("aciertoPostura(MARCADOR)", js)
        self.assertIn("(sin verificar)", js)

    def test_inteligencia_marca_la_opinion_y_el_indice_heuristico(self):
        js = self.leer("inteligencia.js")
        self.assertIn("Opinión de la IA (sin evidencia de que acierte)", js)
        self.assertIn("puntuación heurística (sin calibrar)", js)
        self.assertIn("k-heuristico", js)
        self.assertIn("cifra sin verificar", js)
        self.assertIn("e.por_modelo", js)


if __name__ == "__main__":
    unittest.main()
