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

        def get(url, timeout, headers, stream):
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


class SinEfecto(unittest.TestCase):
    def test_clasificado_sin_efecto(self):
        self.assertIn("noticias.py", promocion.ARCHIVOS_SIN_EFECTO)
        self.assertIn("noticias", promocion.CONFIG_SIN_EFECTO)

    def test_ningun_modulo_de_decision_lo_importa(self):
        for nombre in promocion.ARCHIVOS_CODIGO:
            ruta = os.path.join(RAIZ, nombre)
            if not os.path.isfile(ruta):
                continue
            with open(ruta, encoding="utf-8") as fh:
                with self.subTest(archivo=nombre):
                    self.assertNotRegex(fh.read(), r"(?m)^\s*(import|from)\s+noticias\b")

    def test_fuentes_https_y_unicas(self):
        self.assertEqual(len({f["id"] for f in noticias.FUENTES}), len(noticias.FUENTES))
        for f in noticias.FUENTES:
            self.assertTrue(f["url"].startswith("https://"), f["id"])
            self.assertIn(f["idioma"], ("es", "en"))


if __name__ == "__main__":
    unittest.main()
