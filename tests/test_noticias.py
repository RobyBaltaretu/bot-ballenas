"""Noticias cripto (03/12/2026, pedido por Roberto): RSS públicos, texto saneado, enlaces seguros, sin red en las pruebas
(un `get` falso) y «sin efecto» (nada del bot las usa para decidir)."""
import json
import os
import re
import shutil
import tempfile
import time
import unittest
from unittest import mock

import noticias
import noticias_ia
import panel
import promocion

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FUENTE = {"id": "prueba", "nombre": "Prueba", "idioma": "es", "url": "https://ejemplo.invalid/rss"}

RSS = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel><title>Canal</title>
<item><title>Bitcoin supera los 100.000 $ y ETH sube</title><link>https://www.ejemplo.com/noticia-1/</link>
<description><![CDATA[<p>El <b>BTC</b> sube&nbsp;fuerte. <script>alert(1)</script>Más texto.</p>]]></description>
<pubDate>Wed, 02 Dec 2026 10:00:00 GMT</pubDate><category>Mercados</category></item>
<item><title>Enlace peligroso</title><link>javascript:alert(1)</link><description>nada</description></item>
<item><title>Trump habla de cripto &amp; NEAR near the top</title><link>https://ejemplo.com/noticia-2</link>
<description>Texto con &rsquo;comillas&rsquo;</description><pubDate>Wed, 02 Dec 2026 11:00:00 +0000</pubDate></item>
</channel></rss>""".encode("utf-8")

ATOM = b"""<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom"><title>A</title>
<entry><title type="html">Solana en el centro</title><link rel="alternate" href="https://atom.ejemplo.com/a"/>
<id>tag:x,2026:1</id><updated>2026-12-02T12:00:00Z</updated><summary>Resumen de SOL</summary></entry>
</feed>"""


class RespuestaFalsa:
    def __init__(self, cuerpo, status=200):
        self.cuerpo, self.status_code = cuerpo, status

    def iter_content(self, n):
        for i in range(0, len(self.cuerpo), n):
            yield self.cuerpo[i:i + n]


class Analisis(unittest.TestCase):
    def test_rss_saneado(self):
        ns = noticias.parsear(RSS, FUENTE, ahora=1)
        self.assertEqual(len(ns), 2)                                   # el enlace javascript: se descarta
        a = ns[0]
        self.assertEqual(a["titulo"], "Bitcoin supera los 100.000 $ y ETH sube")
        self.assertEqual(a["enlace"], "https://www.ejemplo.com/noticia-1/")
        self.assertNotIn("<", a["resumen"])
        self.assertIn("BTC sube", a["resumen"])
        self.assertEqual(a["publicada_ts"], 1796205600.0)
        self.assertEqual(a["etiquetas"], ["Mercados"])
        self.assertEqual(a["idioma"], "es")
        self.assertIn("’comillas’", ns[1]["resumen"])        # &rsquo; (HTML) no rompe el XML

    def test_atom(self):
        ns = noticias.parsear(ATOM, FUENTE, ahora=1)
        self.assertEqual([(n["titulo"], n["enlace"]) for n in ns], [("Solana en el centro", "https://atom.ejemplo.com/a")])
        self.assertEqual(ns[0]["publicada_ts"], 1796212800.0)

    def test_doctype_y_entidades_rechazados(self):
        malo = b'<?xml version="1.0"?><!DOCTYPE r [<!ENTITY a "aaaa">]><rss><channel><item><title>&a;</title></item></channel></rss>'
        with self.assertRaises(ValueError):
            noticias.parsear(malo, FUENTE)

    def test_doctype_citado_en_un_cdata_no_tumba_el_feed(self):
        rss = RSS.replace(b"<description>nada</description>", b"<description><![CDATA[<!DOCTYPE html> hola]]></description>")
        self.assertEqual(len(noticias.parsear(rss, FUENTE)), 2)

    def test_tamano_maximo(self):
        with self.assertRaises(ValueError):
            noticias.parsear(b"<rss>" + b" " * (noticias.MAX_BYTES + 1) + b"</rss>", FUENTE)

    def test_enlace_seguro(self):
        self.assertEqual(noticias.enlace_seguro("https://a.com/x?y=1"), "https://a.com/x?y=1")
        for malo in ("javascript:alert(1)", "data:text/html,hola", "https://a.com/\"onmouseover", "ftp://a.com", "/relativo",
                     "https://a.com/ x", None, ""):
            with self.subTest(malo=malo):
                self.assertIsNone(noticias.enlace_seguro(malo))

    def test_mismo_articulo_mismo_id(self):
        self.assertEqual(noticias.id_noticia("https://www.a.com/x/"), noticias.id_noticia("https://a.com/x?utm=1"))

    def test_texto_recortado(self):
        self.assertEqual(len(noticias.texto_limpio("a" * 1000, 50)), 50)


class Monedas(unittest.TestCase):
    def test_nombres_y_tickers(self):
        self.assertEqual(noticias.monedas_en("Bitcoin y ethereum suben; $SOL también"), ["BTC", "ETH", "SOL"])

    def test_ticker_solo_en_mayusculas_y_sin_nombres_ambiguos(self):
        self.assertEqual(noticias.monedas_en("prices near the top"), [])
        self.assertEqual(noticias.monedas_en("NEAR sube"), ["NEAR"])
        self.assertNotIn("TRUMP", noticias.monedas_en("Trump habla de aranceles"))   # el nombre no basta
        self.assertEqual(noticias.monedas_en("ONE OP AI"), [])

    def test_universo_con_prefijo_k(self):
        self.assertIn("PEPE", noticias.monedas_en("PEPE se dispara", universo=["kPEPE"]))


class Descarga(unittest.TestCase):
    def setUp(self):
        self.raiz = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.raiz, ignore_errors=True)

    def test_solo_lista_blanca(self):
        with self.assertRaises(ValueError):
            noticias.descargar("https://otro.invalid/rss", get=lambda *a, **k: RespuestaFalsa(RSS))

    def test_tamano_maximo_al_descargar(self):
        url = noticias.FUENTES[0]["url"]
        with self.assertRaises(ValueError):
            noticias.descargar(url, get=lambda *a, **k: RespuestaFalsa(b"x" * (noticias.MAX_BYTES + 10)))

    def test_cabecera_generica(self):
        visto = {}

        def get(url, timeout, headers, stream, **k):
            visto.update(headers)
            return RespuestaFalsa(RSS)
        noticias.descargar(noticias.FUENTES[0]["url"], get=get)
        self.assertEqual(visto["User-Agent"], noticias.AGENTE)
        self.assertNotRegex(json.dumps(visto), r"@|roberto")

    def test_una_fuente_que_falla_no_para_a_las_demas_y_no_se_repiten(self):
        malas = {noticias.FUENTES[1]["url"]}
        apagada = noticias.FUENTES[2]["id"]

        def get(url, **k):
            if url in malas:
                return RespuestaFalsa(b"", status=503)
            return RespuestaFalsa(RSS if url == noticias.FUENTES[0]["url"] else ATOM)
        r = noticias.actualizar(self.raiz, ahora=2e9, get=get, apagadas=(apagada,))
        f = r["fuentes"]
        self.assertEqual(f[noticias.FUENTES[0]["id"]]["estado"], "ok")
        self.assertEqual(f[noticias.FUENTES[1]["id"]]["estado"], "error")
        self.assertIn("503", f[noticias.FUENTES[1]["id"]]["error"])
        self.assertEqual(f[apagada]["estado"], "apagada")
        self.assertEqual(r["nuevas"], 3)                    # 2 del RSS + 1 del Atom (la misma entrada en varias fuentes, una vez)
        r2 = noticias.actualizar(self.raiz, ahora=2e9 + 60, get=get, apagadas=(apagada,))
        self.assertEqual(r2["nuevas"], 0)
        with open(os.path.join(self.raiz, noticias.CARPETA, noticias.ARCHIVO), encoding="utf-8") as fh:
            self.assertEqual(len(fh.readlines()), 3)
        est = noticias.leer_estado(self.raiz)
        self.assertEqual(len(est["noticias"]), 3)
        self.assertEqual(est["noticias"][0]["titulo"], "Solana en el centro")   # la más reciente primero
        self.assertIn("BTC", est["noticias"][2]["monedas"])


class PreciosFalsos:
    def __init__(self, serie):
        self.serie = serie

    def monedas(self):
        return list(self.serie)

    def precio(self, m, ts):
        return self.serie[m].get(int(ts))


class Reaccion(unittest.TestCase):
    def test_antes_y_despues(self):
        t = 1_000_000
        p = PreciosFalsos({"BTC": {t - 3600: 100.0, t: 110.0, t + 3600: 121.0, t + 4 * 3600: 99.0}, "kPEPE": {t: 1.0}})
        r = noticias.reaccion({"publicada_ts": t, "monedas": ["BTC"]}, p, ahora=t + 5 * 3600)
        self.assertEqual(r, {"BTC": {"antes_1h": 10.0, "despues_1h": 10.0, "despues_4h": -10.0}})

    def test_futuro_sin_dato_y_btc_por_defecto(self):
        t = 1_000_000
        p = PreciosFalsos({"BTC": {t - 3600: 100.0, t: 100.0}, "kPEPE": {t: 2.0}})
        r = noticias.reaccion({"publicada_ts": t, "monedas": []}, p, ahora=t + 60)
        self.assertEqual(r, {"BTC": {"antes_1h": 0.0, "despues_1h": None, "despues_4h": None}})
        self.assertIn("PEPE", noticias.reaccion({"publicada_ts": t, "monedas": ["PEPE"]}, p, ahora=t + 60))
        self.assertIsNone(noticias.reaccion({"publicada_ts": t + 999, "monedas": []}, p, ahora=t))


class Panel(unittest.TestCase):
    def setUp(self):
        self.raiz = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.raiz, noticias.CARPETA))
        n = noticias.parsear(RSS, FUENTE, ahora=time.time())
        for x in n:
            x["monedas"] = noticias.monedas_en(x["titulo"])
        with open(os.path.join(self.raiz, noticias.CARPETA, noticias.ESTADO), "w", encoding="utf-8") as fh:
            json.dump({"ts": 5, "noticias": n, "fuentes": {"prueba": {"estado": "ok", "ts": 5, "n": 2}}}, fh)
        with open(os.path.join(self.raiz, "panel_datos.json"), "w", encoding="utf-8") as fh:
            json.dump({"posiciones": [{"moneda": "ETH"}]}, fh)
        with open(os.path.join(self.raiz, "config.json"), "w", encoding="utf-8") as fh:
            json.dump({"piloto_real": {"mercados": ["BTC", "NEAR"]}}, fh)

    def tearDown(self):
        shutil.rmtree(self.raiz, ignore_errors=True)

    def test_datos_noticias(self):
        with mock.patch.object(panel, "AQUI", self.raiz):
            d = panel.datos_noticias()
        self.assertEqual(len(d["noticias"]), 2)
        a = d["noticias"][0]
        self.assertEqual(a["en_posicion"], ["ETH"])
        self.assertEqual(a["en_piloto"], ["BTC"])
        self.assertIsNone(a["reaccion"])                     # sin velas archivadas no hay reacción
        self.assertEqual({f["id"] for f in d["lista_fuentes"]}, {f["id"] for f in noticias.FUENTES})
        self.assertIn("no la prueba", d["nota"])

    def test_hilo_y_ruta(self):
        with open(os.path.join(RAIZ, "panel.py"), encoding="utf-8") as fh:
            texto = fh.read()
        self.assertIn("bucle_noticias", re.findall(r"threading\.Thread\(target=(\w+)", texto))
        self.assertIn('"/api/noticias"', texto)


class GroqFalso:
    """Hace de Groq sin red: guarda lo que se le envía y responde lo que se le diga."""

    class R:
        def __init__(self, status, cuerpo, cabeceras=None):
            self.status_code, self._c, self.headers = status, cuerpo, cabeceras or {}

        def json(self):
            return self._c

    def __init__(self, respuestas):
        self.respuestas, self.enviado = list(respuestas), []

    def __call__(self, url, timeout, headers, json):
        self.enviado.append({"url": url, "headers": headers, "json": json})
        r = self.respuestas.pop(0)
        if isinstance(r, tuple):
            return self.R(*r)
        return self.R(200, {"choices": [{"message": {"content": __import__("json").dumps(r)}}], "usage": {"total_tokens": 900}})


def lista_noticias(n, ahora, monedas=()):
    return [{"id": f"id{i}", "fuente": "coindesk", "fuente_nombre": "CoinDesk", "idioma": "en",
             "titulo": f"Headline {i}", "resumen": "Bitcoin rallies " * 60, "publicada_ts": ahora - 60 * i,
             "monedas": list(monedas) if i == n - 1 else []} for i in range(n)]


def respuesta(ids, **extra):
    return {"noticias": [dict({"id": i, "titulo_es": f"Titular {i}", "resumen_es": "Resumen.", "sesgo": "alcista",
                               "importancia": "media", "monedas": ["btc", "$ETH", "no valida!"], "lectura": "Porque sí."},
                              **extra) for i in ids]}


class AnalistaNoticias(unittest.TestCase):
    CLAVE = "gsk_prueba_no_real_0000"

    def setUp(self):
        self.raiz = tempfile.mkdtemp()
        with open(os.path.join(self.raiz, ".env"), "w", encoding="utf-8") as fh:
            fh.write(f"GROQ_API_KEY={self.CLAVE}\n")
        self.ahora = 2e9
        self.cfg = {"activa": True, "max_consultas_dia": 3, "noticias_por_consulta": 4, "consultas_por_pasada": 1,
                    "horas_max": 24}

    def tearDown(self):
        shutil.rmtree(self.raiz, ignore_errors=True)

    def archivos(self):
        texto = ""
        for base, _, nombres in os.walk(os.path.join(self.raiz, "registro")):
            for n in nombres:
                with open(os.path.join(base, n), encoding="utf-8") as fh:
                    texto += fh.read()
        return texto

    def test_analiza_valida_y_no_guarda_la_clave(self):
        ns = lista_noticias(6, self.ahora, monedas=["SOL"])
        groq = GroqFalso([respuesta(["id5", "id0", "id1", "id2"])])
        r = noticias_ia.analizar(self.raiz, ns, self.cfg, prioridad=["SOL"], ahora=self.ahora, post=groq, dormir=lambda s: None)
        self.assertEqual(r, {"estado": "ok", "consultas": 1, "analizadas": 4, "pendientes": 2})
        env = groq.enviado[0]
        self.assertIn("api.groq.com", env["url"])
        self.assertEqual(env["headers"]["Authorization"], f"Bearer {self.CLAVE}")
        enviadas = json.loads(env["json"]["messages"][1]["content"])["noticias"]
        self.assertEqual(enviadas[0]["id"], "id5")                       # primero la que nombra una moneda «tuya»
        # solo texto público (y la marca «sospechosa», F3-03)
        self.assertEqual(set(enviadas[0]), {"id", "fuente", "idioma", "titulo", "resumen", "sospechosa"})
        # el resumen recortado, más las etiquetas que lo delimitan (F3-03)
        self.assertLessEqual(len(enviadas[0]["resumen"]), noticias_ia.RESUMEN_ENVIADO + len(noticias_ia.externo("")))
        a = noticias_ia.leer_estado(self.raiz)["analisis"]["id5"]
        # F3-02 (A3-I-016): ETH no sale en la noticia («Bitcoin rallies»): se descarta y queda anotado
        self.assertEqual((a["sesgo"], a["importancia"], a["monedas"]), ("alcista", "media", ["BTC"]))
        self.assertEqual(a["tickers_descartados"], ["ETH"])
        self.assertNotIn(self.CLAVE, self.archivos())

    def test_lo_que_no_encaja_se_descarta_y_lo_saltado_no_se_repite(self):
        ns = lista_noticias(3, self.ahora)
        malas = respuesta(["id0"]) | {}
        malas["noticias"] += [{"id": "id1", "titulo_es": "x", "sesgo": "alcistísimo", "importancia": "alta"},
                              {"id": "otra", "titulo_es": "x", "sesgo": "neutral", "importancia": "baja"}]
        noticias_ia.analizar(self.raiz, ns, self.cfg, ahora=self.ahora, post=GroqFalso([malas]))
        hechos = noticias_ia.leer_estado(self.raiz)["analisis"]
        self.assertNotIn("otra", hechos)
        self.assertTrue(hechos["id1"]["sin_respuesta"])                  # sesgo inventado -> no vale
        self.assertTrue(hechos["id2"]["sin_respuesta"])                  # no contestada
        r = noticias_ia.analizar(self.raiz, ns, self.cfg, ahora=self.ahora + 60, post=GroqFalso([]))
        self.assertEqual(r["estado"], "al_dia")                          # no vuelve a pedirlas
        self.assertIsNone(noticias_ia.validar('{"noticias": []}', set()) or None)
        with self.assertRaises(ValueError):
            noticias_ia.validar("no es json", {"id0"})

    def test_tope_diario_y_espera_tras_error(self):
        ns = lista_noticias(40, self.ahora)
        groq = GroqFalso([(500, {"error": {"code": "internal_error", "message": "eco del texto"}})])
        r = noticias_ia.analizar(self.raiz, ns, self.cfg, ahora=self.ahora, post=groq)
        est = noticias_ia.leer_estado(self.raiz)
        self.assertEqual(est["consumo"]["consultas"], 1)                 # el fallo también cuenta
        self.assertEqual(est["ultimo_error"]["error"], "RuntimeError: Groq respondió 500 (internal_error)")
        self.assertEqual(noticias_ia.analizar(self.raiz, ns, self.cfg, ahora=self.ahora + 60, post=GroqFalso([]))["estado"],
                         "esperando_tras_error")
        t = self.ahora + noticias_ia.ESPERA_TRAS_ERROR + 1
        cfg = dict(self.cfg, consultas_por_pasada=3)
        groq = GroqFalso([respuesta([f"id{i}" for i in range(40)])] * 3)
        r = noticias_ia.analizar(self.raiz, ns, cfg, ahora=t, post=groq, dormir=lambda s: None)
        self.assertEqual(r["consultas"], 2)                              # 1 + 2 = tope de 3 al día
        self.assertEqual(noticias_ia.analizar(self.raiz, ns, cfg, ahora=t + 60, post=GroqFalso([]))["estado"], "tope")
        self.assertEqual(noticias_ia.analizar(self.raiz, ns, dict(cfg, horas_max=72, consultas_por_pasada=1), ahora=t + 86400,
                                              post=GroqFalso([respuesta(["id8"])]),
                                              dormir=lambda s: None)["consultas"], 1)   # día nuevo
        self.assertNotIn(r"eco del texto", self.archivos())

    def test_sin_clave_apagada_y_antiguas(self):
        os.remove(os.path.join(self.raiz, ".env"))
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("GROQ_API_KEY", None)
            self.assertEqual(noticias_ia.analizar(self.raiz, lista_noticias(2, self.ahora), self.cfg, ahora=self.ahora,
                                                  post=GroqFalso([]))["estado"], "sin_clave")
            self.assertFalse(noticias_ia.resumen(self.raiz, self.cfg)["configurada"])
        self.assertEqual(noticias_ia.analizar(self.raiz, [], dict(self.cfg, activa=False), post=GroqFalso([]))["estado"],
                         "apagada")
        viejas = lista_noticias(2, self.ahora - 2 * 86400)
        self.assertEqual(noticias_ia.pendientes(viejas, {}, self.ahora, 24), [])

    def test_el_panel_enseña_el_veredicto_sin_la_clave(self):
        ns = lista_noticias(2, self.ahora)
        noticias_ia.analizar(self.raiz, ns, self.cfg, ahora=self.ahora, post=GroqFalso([respuesta(["id0"])]))
        os.makedirs(os.path.join(self.raiz, noticias.CARPETA), exist_ok=True)
        with open(os.path.join(self.raiz, noticias.CARPETA, noticias.ESTADO), "w", encoding="utf-8") as fh:
            json.dump({"ts": 1, "noticias": ns, "fuentes": {}}, fh)
        with mock.patch.object(panel, "AQUI", self.raiz):
            d = panel.limpio(panel.datos_noticias())
        f = {n["id"]: n for n in d["noticias"]}
        self.assertEqual(f["id0"]["ia"]["titulo_es"], "Titular id0")
        self.assertIsNone(f["id1"]["ia"])                                # saltada: no se enseña
        self.assertTrue(d["ia_estado"]["configurada"])
        self.assertNotIn(self.CLAVE, json.dumps(d))


class TopesGroq(unittest.TestCase):
    """04/12/2026 (Roberto: «30 análisis al día son muy pocos»): topes por modelo, por consultas y por tokens, y
    modelo de reserva cuando el principal agota el cupo del día."""
    CLAVE = "gsk_prueba_no_real_1111"
    DIARIO = (429, {"error": {"code": "rate_limit_exceeded", "message": "Rate limit reached for model `openai/gpt-oss-120b` "
                              "in organization `org_secreta123` on tokens per day (TPD): Limit 200000, Used 199900"}},
              {"retry-after": "600"})

    def setUp(self):
        self.raiz = tempfile.mkdtemp()
        with open(os.path.join(self.raiz, ".env"), "w", encoding="utf-8") as fh:
            fh.write(f"GROQ_API_KEY={self.CLAVE}\n")
        self.ahora = 2e9
        self.cfg = {"activa": True, "max_consultas_dia": 300, "max_unidades_dia": 180_000, "noticias_por_consulta": 8,
                    "consultas_por_pasada": 2, "horas_max": 24, "modelos_reserva": ["openai/gpt-oss-20b"]}

    def tearDown(self):
        shutil.rmtree(self.raiz, ignore_errors=True)

    def test_limite_diario_pasa_al_modelo_de_reserva_sin_guardar_el_mensaje(self):
        ns = lista_noticias(20, self.ahora)
        pausas = []
        groq = GroqFalso([self.DIARIO, respuesta([f"id{i}" for i in range(8)])])
        r = noticias_ia.analizar(self.raiz, ns, self.cfg, ahora=self.ahora, post=groq, dormir=pausas.append)
        self.assertEqual((r["consultas"], r["analizadas"]), (2, 8))
        self.assertEqual([e["json"]["model"] for e in groq.enviado], ["openai/gpt-oss-120b", "openai/gpt-oss-20b"])
        self.assertEqual(pausas, [noticias_ia.PAUSA_ENTRE_CONSULTAS])       # un 429 diario no espera retry-after
        est = noticias_ia.leer_estado(self.raiz)
        self.assertNotIn("ultimo_error", est)                               # no es un fallo: no frena 30 min
        uso = est["consumo"]["modelos"]
        self.assertTrue(uso["openai/gpt-oss-120b"]["agotado"])
        self.assertEqual(est["analisis"]["id0"]["modelo"], "openai/gpt-oss-20b")
        texto = json.dumps(est)
        self.assertNotIn("org_secreta123", texto)
        self.assertNotIn(self.CLAVE, texto)
        # la pasada siguiente ya no prueba el principal; al día siguiente vuelve a él
        groq = GroqFalso([respuesta([f"id{i}" for i in range(8, 16)])])
        noticias_ia.analizar(self.raiz, ns, dict(self.cfg, consultas_por_pasada=1), ahora=self.ahora + 900, post=groq)
        self.assertEqual(groq.enviado[0]["json"]["model"], "openai/gpt-oss-20b")
        groq = GroqFalso([respuesta(["x"])])
        manana = [dict(n, id="m" + n["id"]) for n in lista_noticias(3, self.ahora + 86400)]
        noticias_ia.analizar(self.raiz, manana, dict(self.cfg, consultas_por_pasada=1), ahora=self.ahora + 86400, post=groq)
        self.assertEqual(groq.enviado[0]["json"]["model"], "openai/gpt-oss-120b")

    def test_tope_de_unidades_por_modelo(self):
        ns = lista_noticias(60, self.ahora)
        cfg = dict(self.cfg, max_unidades_dia=2000, noticias_por_consulta=4, consultas_por_pasada=4)
        groq = GroqFalso([respuesta([f"id{i}" for i in range(60)])] * 4)     # cada consulta gasta 900
        r = noticias_ia.analizar(self.raiz, ns, cfg, ahora=self.ahora, post=groq, dormir=lambda s: None)
        modelos = [e["json"]["model"] for e in groq.enviado]
        self.assertEqual(modelos, ["openai/gpt-oss-120b"] * 2 + ["openai/gpt-oss-20b"] * 2)   # 900 + 900 + ~900 > 2000
        self.assertEqual(r["consultas"], 4)
        r = noticias_ia.analizar(self.raiz, ns, cfg, ahora=self.ahora + 900, post=GroqFalso([]))
        self.assertEqual(r["estado"], "tope")
        res = noticias_ia.resumen(self.raiz, cfg, ahora=self.ahora + 900)
        self.assertEqual([(m["modelo"], m["consultas"], m["unidades"]) for m in res["modelos"]],
                         [("openai/gpt-oss-120b", 2, 1800), ("openai/gpt-oss-20b", 2, 1800)])
        self.assertEqual((res["consultas_hoy"], res["unidades_hoy"], res["analizadas_hoy"]), (4, 3600, 16))

    def test_cabecera_sin_consultas_restantes_agota_el_modelo(self):
        ns = lista_noticias(30, self.ahora)
        cuerpo = {"choices": [{"message": {"content": json.dumps(respuesta([f"id{i}" for i in range(30)]))}}],
                  "usage": {"total_tokens": 500}}
        groq = GroqFalso([(200, cuerpo, {"x-ratelimit-remaining-requests": "0"}), respuesta(["id12"])])
        noticias_ia.analizar(self.raiz, ns, self.cfg, ahora=self.ahora, post=groq, dormir=lambda s: None)
        self.assertEqual([e["json"]["model"] for e in groq.enviado], ["openai/gpt-oss-120b", "openai/gpt-oss-20b"])
        uso = noticias_ia.leer_estado(self.raiz)["consumo"]["modelos"]["openai/gpt-oss-120b"]
        self.assertEqual((uso["agotado"], uso["restantes"]), (True, 0))

    def test_429_por_minuto_reintenta_una_vez(self):
        por_minuto = (429, {"error": {"code": "rate_limit_exceeded", "message": "tokens per minute (TPM)"}},
                      {"retry-after": "3"})
        groq = GroqFalso([por_minuto, respuesta(["id0"])])
        with mock.patch.object(noticias_ia.time, "sleep") as dormir:
            texto, tokens, restantes = noticias_ia.consultar({"noticias": []}, self.CLAVE, "openai/gpt-oss-120b", groq)
        dormir.assert_called_once_with(5.0)
        self.assertEqual((tokens, restantes), (900, None))

    def test_lotes_dentro_del_limite_por_minuto(self):
        """El lote más grande (8 noticias con el resumen recortado y el contexto de 8 monedas) + la respuesta pedida
        caben en los 8 000 tokens por minuto, y un lote mayor en la config se recorta a 8."""
        n_max = noticias_ia.MAX_NOTICIAS_CONSULTA
        lote = lista_noticias(n_max, self.ahora)
        for n in lote:
            n["titulo"] = "x" * 200
        mercado = {f"MON{i}": {"precio": 12345.678, "cambio_24h_pct": -12.34, "cambio_7d_pct": 23.45,
                               "cambio_30d_pct": -34.56, "rango_30d_pct": 55} for i in range(8)}
        caracteres = len(noticias_ia.INSTRUCCIONES) + len(json.dumps(noticias_ia.peticion(lote, mercado), ensure_ascii=False))
        self.assertLess(caracteres / 3 + noticias_ia.tokens_respuesta(n_max), 8000)   # ~3 caracteres por token, a lo malo
        self.assertEqual(noticias_ia.tokens_respuesta(99), noticias_ia.MAX_TOKENS)
        groq = GroqFalso([respuesta([f"id{i}" for i in range(20)])])
        noticias_ia.analizar(self.raiz, lista_noticias(20, self.ahora),
                             dict(self.cfg, noticias_por_consulta=12, consultas_por_pasada=1), ahora=self.ahora, post=groq)
        self.assertEqual(len(json.loads(groq.enviado[0]["json"]["messages"][1]["content"])["noticias"]), n_max)
        groq = GroqFalso([respuesta(["id0"])])
        noticias_ia.consultar(noticias_ia.peticion(lote[:3]), self.CLAVE, "openai/gpt-oss-120b", groq, n=3)
        self.assertEqual(groq.enviado[0]["json"]["max_tokens"], noticias_ia.tokens_respuesta(3))

    def test_estado_de_antes_se_atribuye_al_modelo_principal(self):
        est = {"modelo": "openai/gpt-oss-120b", "consumo": {"dia": noticias_ia._dia(self.ahora), "consultas": 30,
                                                            "unidades": 50_000}}
        uso = noticias_ia.consumo(est, self.ahora)
        self.assertEqual(uso["modelos"]["openai/gpt-oss-120b"]["consultas"], 30)
        self.assertEqual(noticias_ia.elegir_modelo(uso, ["openai/gpt-oss-120b", "b"], 30, 0), "b")
        self.assertEqual(noticias_ia.modelos_de({"modelos_reserva": ["openai/gpt-oss-120b", "mal nombre!", "b"]},
                                                "openai/gpt-oss-120b"), ["openai/gpt-oss-120b", "b"])

    def test_configuracion_valida_los_topes(self):
        import copy
        import configuracion
        ia = configuracion.DEFECTOS["noticias"]["ia"]
        self.assertGreaterEqual(ia["max_consultas_dia"] * ia["noticias_por_consulta"], 1000)
        self.assertLessEqual(ia["noticias_por_consulta"], noticias_ia.MAX_NOTICIAS_CONSULTA)
        self.assertLess(ia["max_unidades_dia"], 200_000)
        self.assertLess(ia["max_consultas_dia"], 1000)
        with open(os.path.join(RAIZ, "config.json"), encoding="utf-8") as fh:
            base = json.load(fh)
        for malo, campo in (({"modelos_reserva": "openai/gpt-oss-20b"}, "modelos_reserva"),
                            ({"modelos_reserva": ["a b"]}, "modelos_reserva"),
                            ({"max_unidades_dia": -1}, "max_unidades_dia"),
                            ({"consultas_por_pasada": 9}, "consultas_por_pasada"),
                            ({"noticias_por_consulta": 12}, "noticias_por_consulta")):
            c = copy.deepcopy(base)
            c.setdefault("noticias", {})["ia"] = dict(ia, **malo)
            with self.subTest(campo=campo), self.assertRaises(configuracion.ErrorConfig) as e:
                configuracion.validar(c, entorno={})
            self.assertIn(campo, str(e.exception))


class PreciosLineales:
    """Como liga.PreciosArchivo, sin archivos: precio(serie, ts) = base × (1 + pendiente por día)."""

    def __init__(self, series):
        self.series = series                       # {serie: (precio en t0, cambio por día, t0)}

    def monedas(self):
        return sorted(self.series)

    def precio(self, serie, ts):
        if serie not in self.series:
            return None
        base, por_dia, t0 = self.series[serie]
        return base * (1 + por_dia * (ts - t0) / 86400)


def respuesta_v2(ids, **extra):
    return {"noticias": [dict({"id": i, "titulo_es": f"Titular {i}", "resumen_es": "Resumen con cifras.",
                               "sesgo": "alcista", "importancia": "alta", "monedas": ["SOL"],
                               "impacto": {"magnitud": "Moderado", "plazo": "dias"}, "descontado": "parcial",
                               "analisis": "Entrada de dinero institucional.", "postura": "compra",
                               "postura_moneda": "sol", "confianza": "media", "postura_porque": "Flujo nuevo.",
                               "claves": ["ETF de 500 M$", "", "ETF de 500 M$", "Fecha: 10/12"],
                               "riesgo": "Que BTC caiga.", "vigilar": "Flujos del ETF.", "lectura": "Positiva."},
                              **extra) for i in ids]}


class AnalisisSenior(unittest.TestCase):
    """05/12/2026 (Roberto: «el veredicto no determina nada»): análisis de analista sénior con postura, contexto de
    mercado público y un marcador que mide si sus posturas aciertan."""
    CLAVE = "gsk_prueba_no_real_2222"

    def setUp(self):
        self.raiz = tempfile.mkdtemp()
        with open(os.path.join(self.raiz, ".env"), "w", encoding="utf-8") as fh:
            fh.write(f"GROQ_API_KEY={self.CLAVE}\n")
        self.ahora = 2e9
        self.cfg = {"activa": True, "max_consultas_dia": 300, "noticias_por_consulta": 8, "consultas_por_pasada": 1,
                    "horas_max": 24}
        self.precios = PreciosLineales({"BTC": (100_000.0, -0.01, self.ahora), "SOL": (150.0, 0.02, self.ahora),
                                      "kPEPE": (0.01, 0.0, self.ahora)})

    def tearDown(self):
        shutil.rmtree(self.raiz, ignore_errors=True)

    def test_valida_los_campos_nuevos(self):
        a = noticias_ia.validar(json.dumps(respuesta_v2(["a"])), {"a"})["a"]
        self.assertEqual(a["impacto"], {"magnitud": "moderado", "plazo": "dias"})
        self.assertEqual((a["postura"], a["postura_moneda"], a["confianza"]), ("compra", "SOL", "media"))
        self.assertEqual(a["claves"], ["ETF de 500 M$", "Fecha: 10/12"])     # sin vacías ni repetidas
        self.assertEqual((a["descontado"], a["version"]), ("parcial", 2))
        malas = respuesta_v2(["b", "c"], postura="all in", impacto="mucho", descontado="quizá", claves="x")
        malas["noticias"][1].update(postura="esperar", postura_moneda="BTC")
        r = noticias_ia.validar(json.dumps(malas), {"b", "c"})
        self.assertEqual((r["b"]["postura"], r["b"]["postura_moneda"], r["b"]["confianza"]), (None, None, None))
        self.assertEqual((r["b"]["impacto"], r["b"]["descontado"], r["b"]["claves"]), (None, None, []))
        self.assertEqual((r["c"]["postura"], r["c"]["postura_moneda"]), ("esperar", None))   # esperar no lleva moneda
        sin_moneda = noticias_ia.validar(json.dumps(respuesta_v2(["d"], postura_moneda="?", monedas=[])), {"d"})["d"]
        self.assertEqual(sin_moneda["postura_moneda"], "BTC")                 # sin moneda: el mercado en general

    def test_contexto_de_mercado_publico(self):
        lote = [{"id": "x", "monedas": ["SOL", "PEPE", "NOEXISTE"]}]
        m = noticias_ia.contexto_mercado(lote, self.precios, self.ahora)
        self.assertEqual(set(m), {"BTC", "SOL", "PEPE"})                     # kPEPE se encuentra por su serie
        self.assertEqual(m["SOL"]["precio"], 150.0)
        self.assertAlmostEqual(m["SOL"]["cambio_24h_pct"], 2.04, places=2)
        self.assertEqual(m["SOL"]["rango_30d_pct"], 100)                      # sube cada día: en el máximo
        self.assertEqual(m["BTC"]["rango_30d_pct"], 0)
        self.assertIsNone(m["PEPE"]["rango_30d_pct"])                         # plano: sin rango
        self.assertEqual(noticias_ia.contexto_mercado(lote, None, self.ahora), {})

    def test_postura_guarda_su_precio_y_va_al_marcador(self):
        ns = lista_noticias(3, self.ahora, monedas=["SOL"])
        groq = GroqFalso([respuesta_v2(["id0", "id1", "id2"]) | {}])
        groq.respuestas[0]["noticias"][1].update(postura="venta", postura_moneda="BTC", confianza="alta")
        groq.respuestas[0]["noticias"][2].update(postura="esperar")
        noticias_ia.analizar(self.raiz, ns, self.cfg, ahora=self.ahora, post=groq, precios=self.precios)
        enviado = json.loads(groq.enviado[0]["json"]["messages"][1]["content"])
        self.assertEqual(set(enviado), {"noticias", "mercado"})               # texto público y precios públicos
        self.assertEqual(set(enviado["mercado"]), {"BTC", "SOL"})
        est = noticias_ia.leer_estado(self.raiz)
        self.assertEqual(est["analisis"]["id0"]["precio_ref"], {"moneda": "SOL", "serie": "SOL", "precio": 150.0})
        self.assertNotIn("precio_ref", est["analisis"]["id2"])                # esperar no se puntúa
        self.assertEqual([(p["id"], p["postura"]) for p in est["posturas"]], [("id0", "compra"), ("id1", "venta")])
        # 24 h después: SOL +2 % (la compra acierta) y BTC −1 % (la venta acierta); a 72 h aún no se juzga
        m = noticias_ia.marcador(est["posturas"], self.precios, self.ahora + 25 * 3600)
        h24 = m["horizontes"]["24h"]
        self.assertEqual((h24["evaluadas"], h24["aciertos"], h24["acierto_pct"]), (2, 2, 100.0))
        self.assertEqual(h24["siempre_compra_pct"], 50.0)                     # la referencia: solo SOL subió
        self.assertEqual(h24["confianza_alta"]["evaluadas"], 1)
        self.assertGreater(h24["mov_medio_pct"], 1)
        self.assertEqual(m["horizontes"]["72h"], {"evaluadas": 0, "dias": 0, "concluyente": False, "por_modelo": {},
                                                  "confianza_alta": {"evaluadas": 0, "dias": 0, "concluyente": False}})
        self.assertEqual(noticias_ia.marcador(est["posturas"], self.precios, self.ahora)["pendientes"], 2)
        self.assertNotIn(self.CLAVE, json.dumps(est))

    def test_el_panel_enseña_el_marcador(self):
        ns = lista_noticias(1, self.ahora, monedas=["SOL"])
        noticias_ia.analizar(self.raiz, ns, self.cfg, ahora=self.ahora, post=GroqFalso([respuesta_v2(["id0"])]),
                             precios=self.precios)
        os.makedirs(os.path.join(self.raiz, noticias.CARPETA), exist_ok=True)
        with open(os.path.join(self.raiz, noticias.CARPETA, noticias.ESTADO), "w", encoding="utf-8") as fh:
            json.dump({"ts": 1, "noticias": ns, "fuentes": {}}, fh)
        with mock.patch.object(panel, "AQUI", self.raiz):
            d = panel.limpio(panel.datos_noticias())
        self.assertEqual(d["noticias"][0]["ia"]["postura"], "compra")
        self.assertEqual(d["marcador_ia"]["registradas"], 1)
        self.assertIn("decir siempre compra", d["marcador_ia"]["nota"].lower())

    def test_ningun_modulo_de_decision_lee_las_posturas(self):
        for nombre in promocion.ARCHIVOS_CODIGO:
            ruta = os.path.join(RAIZ, nombre)
            if os.path.isfile(ruta):
                with open(ruta, encoding="utf-8") as fh, self.subTest(archivo=nombre):
                    texto = fh.read()
                    self.assertNotIn("ia_estado.json", texto)
                    self.assertNotIn("registro/noticias", texto)


class SinEfecto(unittest.TestCase):
    def test_clasificado_sin_efecto(self):
        self.assertIn("noticias.py", promocion.ARCHIVOS_SIN_EFECTO)
        self.assertIn("noticias_ia.py", promocion.ARCHIVOS_SIN_EFECTO)
        self.assertIn("noticias", promocion.CONFIG_SIN_EFECTO)

    def test_ningun_modulo_de_decision_lo_importa(self):
        for nombre in promocion.ARCHIVOS_CODIGO:
            ruta = os.path.join(RAIZ, nombre)
            if not os.path.isfile(ruta):
                continue
            with open(ruta, encoding="utf-8") as fh:
                with self.subTest(archivo=nombre):
                    self.assertNotRegex(fh.read(), r"(?m)^\s*(import|from)\s+noticias(_ia)?\b")

    def test_la_ia_de_noticias_no_toca_nada_del_bot(self):
        with open(os.path.join(RAIZ, "noticias_ia.py"), encoding="utf-8") as fh:
            texto = fh.read()
        importados = set(re.findall(r"(?m)^\s*(?:import|from)\s+(\w+)", texto))
        # validacion: solo la utilidad estadística común (F2-03, IC por días del marcador); no lee nada del bot.
        self.assertLessEqual(importados, {"json", "os", "re", "time", "datetime", "noticias", "dotenv", "requests",
                                          "validacion", "math"})
        for prohibido in ("hyperliquid", "/exchange", "config.json", "comandos_panel", "promociones", "liga_estado"):
            self.assertNotIn(prohibido, texto)

    def test_fuentes_https_y_unicas(self):
        self.assertEqual(len({f["id"] for f in noticias.FUENTES}), len(noticias.FUENTES))
        for f in noticias.FUENTES:
            self.assertTrue(f["url"].startswith("https://"), f["id"])
            self.assertIn(f["idioma"], ("es", "en"))


if __name__ == "__main__":
    unittest.main()
