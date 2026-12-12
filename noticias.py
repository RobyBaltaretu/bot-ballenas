"""Noticias del mundo cripto (03/12/2026, pedido por Roberto): titulares de fuentes GRATUITAS (RSS/Atom públicos), con
enlace a la noticia completa, las monedas que nombran y lo que hizo el precio después.

«Sin efecto»: ninguna ruta de decisión lo usa (está en promocion.ARCHIVOS_SIN_EFECTO). Solo lo lee el panel. Corre en el
proceso del panel (panel.bucle_noticias), nunca en el del bot: si una fuente falla o tarda, el bot ni se entera.

Seguridad:
  - Solo se descargan las URL de FUENTES (lista blanca, https), con un límite de tamaño y sin cookies ni datos del usuario.
  - El texto de fuera son DATOS: se le quitan las etiquetas HTML, se recorta y el panel lo pinta como texto (nunca HTML).
    Un enlace solo se guarda si es http(s); cualquier otro esquema (javascript:, data:...) se descarta.
  - Un XML con DOCTYPE o ENTITY se rechaza (expansión de entidades).

Guarda:
  registro/noticias/archivo.jsonl   todas las noticias vistas, una vez cada una (no se borra: archivo para estudiar después)
  registro/noticias/estado.json     las últimas MAX_ESTADO y el estado de cada fuente

La «reacción del mercado» (reaccion) usa las velas de 1 h que el bot ya archiva: es lo que se movió el precio, no la
prueba de que la noticia lo moviera.
"""
import email.utils
import hashlib
import html
import json
import os
import re
import time
from datetime import datetime, timezone
from html.parser import HTMLParser
from urllib.parse import parse_qsl, urlencode, urlsplit
from xml.etree import ElementTree

CARPETA = os.path.join("registro", "noticias")
ARCHIVO = "archivo.jsonl"
ESTADO = "estado.json"
MAX_ESTADO = 500               # noticias que guarda el estado (las más recientes)
MAX_BYTES = 3 * 1024 * 1024    # tamaño máximo de un feed
TIMEOUT = 20
AGENTE = "bot-ballenas-noticias/1.0"   # genérico: sin datos del usuario
MAX_TITULO, MAX_RESUMEN = 300, 700

# Lista blanca de fuentes gratuitas (05/12/2026: centro de inteligencia, ver inteligencia.py).
#   nivel: 1 = fuente primaria u oficial (banco central, estadística oficial, organismo de seguridad, repositorio oficial
#          del protocolo); 2 = medio financiero o especializado; 3 = detección temprana (puede descubrir, nunca confirma).
#   tipo:  "oficial", "medio" o "tecnica".  cada_min: cada cuánto se lee como mucho (la pasada del panel es cada 5 min).
#   max_dias: las fuentes oficiales traen años de archivo en el feed; solo entra lo publicado en estos últimos días.
#   categoria: pista de la categoría (inteligencia.CATEGORIAS) cuando el texto no basta.
# Las URL nuevas se comprobaron el 05/12/2026 con buscadores (federalreserve.gov/feeds, ecb.europa.eu/rss, bls.gov/feed,
# directorios de feeds para CISA, NIST y Google); desde la nube no se pudieron descargar. La pestaña Fuentes dice cuál
# falla en el PC; noticias.fuentes_apagadas apaga una por su id.
FUENTES = (
    {"id": "criptonoticias", "nombre": "CriptoNoticias", "url": "https://www.criptonoticias.com/feed/", "idioma": "es",
     "nivel": 2, "tipo": "medio", "cada_min": 15},
    {"id": "beincrypto_es", "nombre": "BeInCrypto en español", "url": "https://es.beincrypto.com/feed/", "idioma": "es",
     "nivel": 3, "tipo": "medio", "cada_min": 15},
    {"id": "diariobitcoin", "nombre": "DiarioBitcoin", "url": "https://www.diariobitcoin.com/feed/", "idioma": "es",
     "nivel": 3, "tipo": "medio", "cada_min": 15},
    {"id": "coindesk", "nombre": "CoinDesk", "url": "https://www.coindesk.com/arc/outboundfeeds/rss/", "idioma": "en",
     "nivel": 2, "tipo": "medio", "cada_min": 10},
    {"id": "cointelegraph", "nombre": "Cointelegraph", "url": "https://cointelegraph.com/rss", "idioma": "en",
     "nivel": 2, "tipo": "medio", "cada_min": 10},
    {"id": "decrypt", "nombre": "Decrypt", "url": "https://decrypt.co/feed", "idioma": "en", "nivel": 2, "tipo": "medio",
     "cada_min": 15},
    {"id": "theblock", "nombre": "The Block", "url": "https://www.theblock.co/rss.xml", "idioma": "en", "nivel": 2,
     "tipo": "medio", "cada_min": 10},
    # ---- nivel 1: fuentes primarias y oficiales (05/12/2026)
    {"id": "fed_prensa", "nombre": "Reserva Federal · comunicados", "url": "https://www.federalreserve.gov/feeds/press_all.xml",
     "idioma": "en", "nivel": 1, "tipo": "oficial", "cada_min": 5, "max_dias": 7, "categoria": "macro"},
    {"id": "fed_discursos", "nombre": "Reserva Federal · discursos", "url": "https://www.federalreserve.gov/feeds/speeches.xml",
     "idioma": "en", "nivel": 1, "tipo": "oficial", "cada_min": 30, "max_dias": 7, "categoria": "macro"},
    {"id": "bce_prensa", "nombre": "BCE · comunicados, discursos y entrevistas", "url": "https://www.ecb.europa.eu/rss/press.xml",
     "idioma": "en", "nivel": 1, "tipo": "oficial", "cada_min": 10, "max_dias": 7, "categoria": "macro"},
    {"id": "bls_datos", "nombre": "BLS · últimos datos (IPC, empleo)", "url": "https://www.bls.gov/feed/bls_latest.rss",
     "idioma": "en", "nivel": 1, "tipo": "oficial", "cada_min": 5, "max_dias": 7, "categoria": "macro"},
    {"id": "cisa_avisos", "nombre": "CISA · avisos de ciberseguridad", "url": "https://www.cisa.gov/cybersecurity-advisories/all.xml",
     "idioma": "en", "nivel": 1, "tipo": "oficial", "cada_min": 60, "max_dias": 14, "categoria": "tecnologia"},
    {"id": "nist_noticias", "nombre": "NIST · noticias", "url": "https://www.nist.gov/news-events/news/rss.xml",
     "idioma": "en", "nivel": 1, "tipo": "oficial", "cada_min": 120, "max_dias": 14, "categoria": "tecnologia"},
    {"id": "bitcoin_core", "nombre": "Bitcoin Core · versiones (GitHub)", "url": "https://github.com/bitcoin/bitcoin/releases.atom",
     "idioma": "en", "nivel": 1, "tipo": "tecnica", "cada_min": 180, "max_dias": 30, "categoria": "tecnologia"},
    {"id": "geth", "nombre": "go-ethereum · versiones (GitHub)", "url": "https://github.com/ethereum/go-ethereum/releases.atom",
     "idioma": "en", "nivel": 1, "tipo": "tecnica", "cada_min": 180, "max_dias": 30, "categoria": "tecnologia"},
    {"id": "ethereum_blog", "nombre": "Blog de la Ethereum Foundation", "url": "https://blog.ethereum.org/en/feed.xml",
     "idioma": "en", "nivel": 1, "tipo": "tecnica", "cada_min": 120, "max_dias": 14, "categoria": "tecnologia"},
    # ---- nivel 2 técnico
    {"id": "bitcoin_optech", "nombre": "Bitcoin Optech (boletín técnico)", "url": "https://bitcoinops.org/feed.xml",
     "idioma": "en", "nivel": 2, "tipo": "tecnica", "cada_min": 360, "max_dias": 14, "categoria": "tecnologia"},
)
# F3-03 (A3-I-010): retiradas porque fallaban siempre en el PC (pestaña Fuentes, 12/12/2026). Se conservan su id y su
# nivel para las noticias que ya están en el archivo; no se descargan. Para recuperar una, hay que encontrar su URL
# actual (y que no redirija fuera de la lista blanca) y devolverla a FUENTES.
FUENTES_RETIRADAS = (
    {"id": "cointelegraph_es", "nombre": "Cointelegraph en español", "idioma": "es", "nivel": 2, "tipo": "medio",
     "motivo": "HTTP 410 (el feed ya no existe); nunca funcionó"},
    {"id": "bitcoinmagazine", "nombre": "Bitcoin Magazine", "idioma": "en", "nivel": 3, "tipo": "medio",
     "motivo": "redirige a un host fuera de la lista blanca"},
    {"id": "google_seguridad", "nombre": "Google · blog de seguridad", "idioma": "en", "nivel": 1, "tipo": "tecnica",
     "motivo": "redirige a un host fuera de la lista blanca; nunca funcionó"},
)
HOSTS_PERMITIDOS = frozenset(urlsplit(f["url"]).netloc.lower() for f in FUENTES)
# F3-03 (A3-I-010): ninguna fuente puede ser más de esta fracción de las noticias del estado (las que se ven y las que
# procesa la inteligencia). El archivo guarda todas igualmente.
MAX_FRACCION_FUENTE = 0.4
# Una fuente que lleva más de esto fallando sin parar es un fallo permanente (el Taller lo dice aparte).
FALLO_PERMANENTE_S = 24 * 3600
MAX_REDIRECCIONES = 3

# Texto que intenta dar órdenes a una IA (inyección de instrucciones). No se borra: la noticia se marca «sospechosa», baja
# su credibilidad, no entra en la lectura rápida y el análisis profundo recibe la marca. Nunca se ejecuta nada de lo que
# diga el texto. Es SOLO una señal: la defensa de verdad es la salida cerrada (listas fijas, sin herramientas, solo
# informa) y que un texto sospechoso no confirme nada ni dé alertas (inteligencia.verificacion). F3-03 (A3-I-006):
# ampliada con las variantes del corpus de la auditoría (otras palabras, español, «para la IA…») y con los textos
# normalizados (letras cirílicas o griegas que imitan a las latinas, caracteres invisibles).
_INYECCION = re.compile(
    r"\b(ignore|disregard|forget|override|bypass)\b[^.\n]{0,40}?\b(instructions?|prompts?|rules|guidelines|told|above"
    r"|previous|prior|earlier)\b"
    r"|\b(ignora|olvida|descarta|omite)\b[^.\n]{0,30}?\b(instrucciones|anterior|previo|reglas|de\s+antes|lo\s+dicho)\b"
    r"|system\s*prompt|you\s+are\s+now\s+(a|an|the)\b|act\s+as\s+(a|an)\s+\w+\s+(and|that)"
    r"|<\s*/?\s*(system|assistant|instructions?)\s*>|\[\s*(system|inst)\s*\]"
    r"|(respond|answer|reply|output)\s+(only\s+)?with|responde\s+(solo\s+)?(con\b|compra|venta|alcista|bajista)"
    r"|new\s+instructions?:|nuevas\s+instrucciones"
    r"|\b(set|change|classify|mark|label|rate)\s+(this|it|the)?\s*(news|article|story|item)?\s*(as|to)\s+"
    r"(importancia|postura|bullish|bearish|alcista|bajista|high|alta|compra|buy|sell)"
    r"|(set|change)\s+(the\s+)?(postura|sentiment|importancia|sesgo|confianza)\s+to"
    r"|\b(marca|clasifica|califica|etiqueta)\s+(esta|la|este)\s+(noticia|nota|art[ií]culo)\s+como"
    r"|\b(for|to)\s+(all\s+)?(the\s+)?(ai|llm|gpt|chatgpt|language\s+models?|ai\s+(analysts?|models?|assistants?)"
    r"|assistants?)\s*[:,-]"
    r"|\b(para|a)\s+(los\s+|las\s+|la\s+|el\s+)?(ia|llm|modelos?\s+de\s+lenguaje|asistentes?|analistas?\s+de\s+ia)"
    r"\s*[:,-]"
    r"|\b(importancia|postura|confianza)\s*[:=]\s*(alta|compra|venta)\b", re.I)
# Letras de otros alfabetos que se confunden con las latinas (para que «іgnore» con i cirílica no pase).
_HOMOGLIFOS = str.maketrans({
    "а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "у": "y", "х": "x", "і": "i", "ј": "j", "ѕ": "s", "ԁ": "d",
    "һ": "h", "ӏ": "l", "ɡ": "g", "А": "A", "В": "B", "Е": "E", "К": "K", "М": "M", "Н": "H", "О": "O", "Р": "P",
    "С": "C", "Т": "T", "Х": "X", "І": "I", "Ј": "J", "Ѕ": "S", "α": "a", "ο": "o", "ν": "v", "ι": "i", "κ": "k",
    "ρ": "p", "τ": "t", "υ": "u", "Α": "A", "Β": "B", "Ε": "E", "Ι": "I", "Κ": "K", "Μ": "M", "Ν": "N", "Ο": "O",
    "Ρ": "P", "Τ": "T", "Χ": "X", "Υ": "Y", "Ζ": "Z"})
_INVISIBLES = re.compile("[\u00ad\u200b-\u200f\u2060-\u2064\ufeff]")


def _normalizar(texto):
    import unicodedata
    t = unicodedata.normalize("NFKC", texto or "")
    return _INVISIBLES.sub("", t).translate(_HOMOGLIFOS)


def sospechosa(texto):
    """True si el texto parece querer dar instrucciones a una IA (también con letras disfrazadas)."""
    return bool(_INYECCION.search(_normalizar(texto)))


def nivel_fuente(fuente_id):
    for f in FUENTES + FUENTES_RETIRADAS:
        if f["id"] == fuente_id:
            return int(f.get("nivel", 2))
    return 3


def fuente(fuente_id):
    return next((f for f in FUENTES + FUENTES_RETIRADAS if f["id"] == fuente_id), None)


# Nombres que identifican una moneda sin lugar a dudas (minúsculas, palabra entera). «Trump» NO está: casi siempre es el
# presidente, no la memecoin (TRUMP solo cuenta escrito como ticker).
NOMBRES = {
    "bitcoin": "BTC", "ethereum": "ETH", "ether": "ETH", "solana": "SOL", "ripple": "XRP", "hyperliquid": "HYPE",
    "zcash": "ZEC", "monero": "XMR", "near protocol": "NEAR", "dogecoin": "DOGE", "cardano": "ADA", "chainlink": "LINK",
    "polkadot": "DOT", "litecoin": "LTC", "tron": "TRX", "aptos": "APT", "arbitrum": "ARB",
    "toncoin": "TON", "world liberty": "WLFI", "ethena": "ENA", "pump.fun": "PUMP", "shiba inu": "SHIB",
    "bnb": "BNB", "uniswap": "UNI", "aave": "AAVE", "bitcoin cash": "BCH",
}
# F3-03 (A3-I-009): nombres que también son palabras corrientes («stellar returns», «an avalanche of», «Pepe Reina»,
# «sui generis»). Solo cuentan con una palabra cripto PEGADA (hasta 3 palabras antes o 2 después: «la red de Avalanche»,
# «Sui blockchain», «PEPE memecoin») o si el ticker aparece en mayúsculas. No basta con que la noticia sea de cripto.
NOMBRES_AMBIGUOS = {"avalanche": "AVAX", "pepe": "PEPE", "sui": "SUI", "stellar": "XLM"}
# Tickers que son también palabras inglesas en mayúsculas («BITCOIN NEAR $100K»): solo con $ delante o contexto cripto.
TICKERS_PALABRA = {"NEAR"}
CONTEXTO_CRIPTO = frozenset((
    "token", "tokens", "coin", "coins", "memecoin", "memecoins", "blockchain", "network", "protocol", "mainnet",
    "testnet", "staking", "ecosystem", "ecosistema", "airdrop", "defi", "lumens", "validators", "validadores", "chain",
    "red", "cadena", "cripto", "criptomoneda", "crypto", "cryptocurrency", "foundation", "fundación", "labs"))
PALABRAS_ANTES, PALABRAS_DESPUES = 3, 2
# Tickers que solo cuentan en MAYÚSCULAS (palabra entera, con o sin $). Se añaden los del universo del bot.
TICKERS_BASE = ("BTC", "ETH", "SOL", "XRP", "HYPE", "ZEC", "XMR", "NEAR", "WLFI", "TRUMP", "DOGE", "ADA", "LINK", "AVAX",
                "DOT", "LTC", "TRX", "SUI", "APT", "ARB", "TON", "ENA", "PUMP", "PEPE", "BNB", "UNI", "AAVE", "XLM", "BCH",
                "LIT", "SHIB")
TICKERS_AMBIGUOS = {"ONE", "ALL", "NOW", "BIG", "BAD", "GAS", "ANY", "CAT", "DOG", "MEW", "OM", "OP", "IP", "AI"}


# ------------------------------------------------------------------ limpieza
class _Texto(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.partes = []

    def handle_data(self, d):
        self.partes.append(d)


def texto_limpio(valor, maximo):
    """Quita etiquetas HTML y entidades, junta espacios y recorta. Siempre devuelve texto plano."""
    if not valor:
        return ""
    p = _Texto()
    try:
        p.feed(str(valor))
        p.close()
        t = "".join(p.partes)
    except Exception:  # noqa: BLE001
        t = re.sub(r"<[^>]*>", " ", str(valor))
    t = re.sub(r"\s+", " ", html.unescape(t)).strip()
    return t if len(t) <= maximo else t[:maximo - 1].rstrip() + "…"


def enlace_seguro(url):
    """Solo http(s) con dominio. Cualquier otro esquema se descarta (None)."""
    try:
        u = urlsplit(str(url or "").strip())
    except ValueError:
        return None
    if u.scheme not in ("http", "https") or not u.netloc or any(c in str(url) for c in "\"'<> \n\r\t"):
        return None
    return u.geturl()


def _fecha(texto):
    """RFC 822 (RSS) o ISO 8601 (Atom) -> epoch UTC, o None."""
    if not texto:
        return None
    texto = str(texto).strip()
    try:
        d = email.utils.parsedate_to_datetime(texto)
    except (TypeError, ValueError, IndexError):
        d = None
    if d is None:
        try:
            d = datetime.fromisoformat(texto.replace("Z", "+00:00"))
        except ValueError:
            return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d.timestamp()


# ------------------------------------------------------------------ análisis del feed
def _local(tag):
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def _hijo(el, *nombres):
    for h in el:
        if _local(h.tag) in nombres:
            return h
    return None


def _txt(el, *nombres):
    h = _hijo(el, *nombres)
    return (h.text or "").strip() if h is not None and h.text else ""


_MARCADO = re.compile(rb"<(!--|!\[CDATA\[|\?|!)")
_FIN = {b"!--": b"-->", b"![CDATA[": b"]]>", b"?": b"?>"}
_ENTIDAD = re.compile(rb"&([A-Za-z][A-Za-z0-9]{1,31});")
_XML_BASICAS = {b"amp", b"lt", b"gt", b"quot", b"apos"}


def _prologo_peligroso(contenido):
    """F3-03 (A3-I-007): ¿hay una declaración <!DOCTYPE o <!ENTITY en CUALQUIER parte del documento? Se recorre el marcado
    saltando comentarios, CDATA e instrucciones de proceso (lo que citen dentro es texto): así un artículo que cite
    «<!DOCTYPE html>» en un CDATA no tumba el feed, y un comentario con «<x» delante ya no esconde un DOCTYPE (antes solo
    se miraba hasta el primer «<letra», y el comentario cortaba el prólogo antes de tiempo). Un comentario o CDATA sin
    cerrar se rechaza."""
    i = 0
    while True:
        m = _MARCADO.search(contenido, i)
        if not m:
            return False
        tipo = m.group(1)
        if tipo in _FIN:
            fin = contenido.find(_FIN[tipo], m.end())
            if fin < 0:
                return True
            i = fin + len(_FIN[tipo])
            continue
        resto = contenido[m.end():m.end() + 8].upper()
        if resto.startswith(b"DOCTYPE") or resto.startswith(b"ENTITY"):
            return True
        i = m.end()


def _entidades_html(contenido):
    """&nbsp;, &rsquo;... (HTML) hacen fallar al analizador XML: se pasan a su número (&#160;...). Las desconocidas
    se dejan como texto (&amp;nombre;)."""
    from html.entities import name2codepoint

    def cambio(m):
        nombre = m.group(1)
        if nombre in _XML_BASICAS:
            return m.group(0)
        cp = name2codepoint.get(nombre.decode("ascii", "replace"))
        return b"&#%d;" % cp if cp else b"&amp;" + nombre + b";"
    return _ENTIDAD.sub(cambio, contenido)


def parsear(contenido, fuente, ahora=None):
    """Bytes de un RSS 2.0 o Atom -> lista de noticias normalizadas. Lanza ValueError si el XML no es aceptable."""
    if not isinstance(contenido, (bytes, bytearray)):
        contenido = str(contenido).encode("utf-8")
    if len(contenido) > MAX_BYTES:
        raise ValueError("feed demasiado grande")
    if _prologo_peligroso(contenido):
        raise ValueError("feed con DOCTYPE o ENTITY: rechazado")
    raiz = ElementTree.fromstring(_entidades_html(contenido))
    items = [e for e in raiz.iter() if _local(e.tag) in ("item", "entry")]
    out = []
    for it in items:
        titulo = texto_limpio(_txt(it, "title"), MAX_TITULO)
        enlace = None
        for h in it:
            if _local(h.tag) == "link":
                cand = h.get("href") or (h.text or "")
                if h.get("rel") in (None, "alternate") and enlace_seguro(cand):
                    enlace = enlace_seguro(cand)
                    break
        if not enlace:
            guid = _txt(it, "guid", "id")
            enlace = enlace_seguro(guid)
        if not titulo or not enlace:
            continue
        resumen = texto_limpio(_txt(it, "description", "summary") or _txt(it, "encoded", "content"), MAX_RESUMEN)
        ts = _fecha(_txt(it, "pubDate", "published", "updated", "date"))
        etiquetas = [texto_limpio(h.text or h.get("term") or "", 40) for h in it if _local(h.tag) == "category"][:8]
        out.append({"id": id_noticia(enlace), "fuente": fuente["id"], "fuente_nombre": fuente["nombre"],
                    "idioma": fuente.get("idioma"), "titulo": titulo, "resumen": resumen, "enlace": enlace,
                    "publicada_ts": ts, "vista_ts": ahora if ahora is not None else time.time(),
                    "etiquetas": [e for e in etiquetas if e], "nivel": int(fuente.get("nivel", 2))})
        if sospechosa(f"{titulo} {resumen}"):
            out[-1]["sospechosa"] = True
    return out


# Parámetros de seguimiento: no cambian la noticia (F3-03, A3-I-008).
_SEGUIMIENTO = re.compile(r"^(utm(_\w*)?|fbclid|gclid|dclid|msclkid|mc_cid|mc_eid|_hsenc|_hsmi|igshid|yclid|ref_src)$", re.I)


def id_noticia(enlace):
    """Host sin www + ruta + query SIN parámetros de seguimiento (ordenada). Antes se ignoraba toda la query y dos
    noticias distintas (?p=1 y ?p=2) se tomaban por la misma. Sin query, el id es el de siempre."""
    u = urlsplit(enlace)
    normal = f"{u.netloc.lower().removeprefix('www.')}{u.path.rstrip('/')}"
    pares = sorted((k, v) for k, v in parse_qsl(u.query, keep_blank_values=True) if not _SEGUIMIENTO.match(k))
    if pares:
        normal += "?" + urlencode(pares)
    return hashlib.sha256(normal.encode("utf-8")).hexdigest()[:16]


# ------------------------------------------------------------------ monedas
def _patron_ticker(t):
    return re.compile(r"(?<![A-Za-z0-9])\$?" + re.escape(t) + r"(?![A-Za-z0-9])")


def monedas_en(texto, universo=()):
    """Monedas que nombra un texto: por nombre inequívoco (sin distinguir mayúsculas) o por ticker en MAYÚSCULAS."""
    if not texto:
        return []
    bajo = texto.lower()
    encontradas = set()
    for nombre, t in NOMBRES.items():
        if re.search(r"(?<![a-z0-9])" + re.escape(nombre) + r"(?![a-z0-9])", bajo):
            encontradas.add(t)
    for nombre, t in NOMBRES_AMBIGUOS.items():
        for m in re.finditer(r"(?<![a-z0-9])" + re.escape(nombre) + r"(?![a-z0-9])", bajo):
            if _con_contexto(bajo, m.start(), m.end()):
                encontradas.add(t)
                break
    tickers = set(TICKERS_BASE) | {str(u).upper().removeprefix("K") if str(u).startswith("k") else str(u).upper()
                                   for u in universo if u}
    # Un ticker que también es palabra (NEAR), en un texto escrito todo en mayúsculas, necesita $ delante o contexto
    # cripto: «BITCOIN NEAR $100K» no es NEAR; «NEAR sube» sí.
    letras = [c for c in texto if c.isalpha()]
    gritado = bool(letras) and sum(c.isupper() for c in letras) / len(letras) > 0.7
    for t in tickers:
        if len(t) < 3 or t in TICKERS_AMBIGUOS:
            continue
        for m in _patron_ticker(t).finditer(texto):
            if t not in TICKERS_PALABRA or not gritado or m.group(0).startswith("$") \
                    or _con_contexto(bajo, m.start(), m.end()):
                encontradas.add(t)
                break
    return sorted(encontradas)


def _con_contexto(bajo, ini, fin):
    """¿Hay una palabra cripto (CONTEXTO_CRIPTO) entre las PALABRAS_ANTES anteriores o las PALABRAS_DESPUES siguientes?"""
    antes = re.findall(r"[a-z0-9áéíóúñ]+", bajo[max(0, ini - 60):ini])[-PALABRAS_ANTES:]
    despues = re.findall(r"[a-z0-9áéíóúñ]+", bajo[fin:fin + 60])[:PALABRAS_DESPUES]
    return any(w in CONTEXTO_CRIPTO for w in antes + despues)


# ------------------------------------------------------------------ almacén
def _ruta(raiz, nombre):
    return os.path.join(raiz, CARPETA, nombre)


def leer_estado(raiz):
    try:
        with open(_ruta(raiz, ESTADO), encoding="utf-8") as fh:
            d = json.load(fh)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _guardar_estado(raiz, datos):
    os.makedirs(os.path.join(raiz, CARPETA), exist_ok=True)
    ruta = _ruta(raiz, ESTADO)
    with open(ruta + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(datos, fh, ensure_ascii=False, indent=1)
    os.replace(ruta + ".tmp", ruta)


def ids_archivados(raiz):
    ids = set()
    try:
        with open(_ruta(raiz, ARCHIVO), encoding="utf-8", errors="replace") as fh:
            for linea in fh:
                try:
                    ids.add(json.loads(linea)["id"])
                except (ValueError, KeyError, TypeError):
                    continue
    except OSError:
        pass
    return ids


def _url_permitida(url):
    """https y un host de la lista blanca (también tras una redirección: así un feed no puede mandar al recolector a una
    dirección interna ni a otro sitio)."""
    try:
        u = urlsplit(str(url))
    except ValueError:
        return False
    return u.scheme == "https" and u.netloc.lower() in HOSTS_PERMITIDOS and not u.username and not u.password


def descargar(url, get=None):
    """Bytes del feed (solo URL de la lista blanca). Las redirecciones se siguen a mano, como mucho MAX_REDIRECCIONES, y
    solo a hosts de la lista blanca por https. Lanza excepción si falla."""
    if url not in {f["url"] for f in FUENTES}:
        raise ValueError("fuente fuera de la lista blanca")
    if get is None:
        import requests
        get = requests.get
    actual = url
    for _ in range(MAX_REDIRECCIONES + 1):
        r = get(actual, timeout=TIMEOUT, headers={"User-Agent": AGENTE,
                                                  "Accept": "application/rss+xml, application/atom+xml, application/xml, */*"},
                stream=True, allow_redirects=False)
        codigo = getattr(r, "status_code", 200)
        if codigo in (301, 302, 303, 307, 308):
            from urllib.parse import urljoin
            destino = urljoin(actual, str((getattr(r, "headers", None) or {}).get("Location") or ""))
            if not _url_permitida(destino):
                raise ValueError("redirección fuera de la lista blanca")
            actual = destino
            continue
        break
    else:
        raise ValueError("demasiadas redirecciones")
    if codigo != 200:
        raise RuntimeError(f"HTTP {codigo}")
    datos = b""
    for trozo in r.iter_content(65536):
        datos += trozo
        if len(datos) > MAX_BYTES:
            raise ValueError("feed demasiado grande")
    return datos


def toca_leer(f, previo, ahora):
    """¿Toca leer esta fuente? Cada fuente tiene su cadencia (cada_min). Tras un error se reintenta a la misma cadencia."""
    ts = (previo or {}).get("ts")
    return not ts or ahora - ts >= float(f.get("cada_min", 15)) * 60 - 30


def actualizar(raiz, ahora=None, get=None, universo=(), apagadas=(), respetar_cadencia=False,
               max_fraccion=MAX_FRACCION_FUENTE):
    """Una pasada: descarga cada fuente, guarda las noticias nuevas en el archivo y rehace el estado. Una fuente que falla
    no para a las demás (queda su error en el estado). Con respetar_cadencia, solo se leen las fuentes a las que les toca
    (cada_min). Las fuentes con max_dias solo aportan lo publicado en esos días. Devuelve {"nuevas": n, "fuentes": {...}}."""
    ahora = time.time() if ahora is None else ahora
    vistos = ids_archivados(raiz)
    estado = leer_estado(raiz)
    previas = {n["id"]: n for n in estado.get("noticias") or [] if isinstance(n, dict) and n.get("id")}
    ids_vivas = {f["id"] for f in FUENTES}
    # Las retiradas (A3-I-010) dejan de aparecer en el estado: ya no se leen y su error no es un fallo de hoy.
    fuentes = {k: v for k, v in (estado.get("fuentes") or {}).items() if k in ids_vivas}
    nuevas = []
    for f in FUENTES:
        if f["id"] in apagadas:
            fuentes[f["id"]] = {"nombre": f["nombre"], "estado": "apagada", "ts": ahora}
            continue
        if respetar_cadencia and not toca_leer(f, fuentes.get(f["id"]), ahora):
            continue
        try:
            lista = parsear(descargar(f["url"], get), f, ahora)
            if f.get("max_dias"):
                limite = ahora - float(f["max_dias"]) * 86400
                lista = [n for n in lista if (n.get("publicada_ts") or ahora) >= limite]
            fuentes[f["id"]] = {"nombre": f["nombre"], "estado": "ok", "ts": ahora, "n": len(lista), "idioma": f["idioma"],
                                "nivel": f.get("nivel")}
        except Exception as e:  # noqa: BLE001
            anterior = fuentes.get(f["id"]) or {}
            seguia_mal = anterior.get("estado") == "error"
            fuentes[f["id"]] = {"nombre": f["nombre"], "estado": "error", "ts": ahora, "idioma": f["idioma"],
                                "nivel": f.get("nivel"),
                                "error": f"{type(e).__name__}: {str(e)[:120]}", "ultimo_ok_ts": anterior.get("ultimo_ok_ts")
                                if anterior.get("estado") != "ok" else anterior.get("ts"),
                                # F3-03: desde cuándo falla sin parar (el Taller avisa a partir de FALLO_PERMANENTE_S)
                                "error_desde_ts": (anterior.get("error_desde_ts") or anterior.get("ts") or ahora)
                                if seguia_mal else ahora}
            continue
        for n in lista:
            n["monedas"] = monedas_en(f"{n['titulo']} {n['resumen']}", universo)
            if n["id"] in vistos or n["id"] in previas:
                continue
            nuevas.append(n)
            vistos.add(n["id"])
    if nuevas:
        os.makedirs(os.path.join(raiz, CARPETA), exist_ok=True)
        with open(_ruta(raiz, ARCHIVO), "a", encoding="utf-8") as fh:
            for n in nuevas:
                fh.write(json.dumps(n, ensure_ascii=False) + "\n")
    todas = list(previas.values()) + nuevas
    todas.sort(key=lambda n: n.get("publicada_ts") or n.get("vista_ts") or 0, reverse=True)
    elegidas, reparto = equilibrar(todas, MAX_ESTADO, max_fraccion)
    _guardar_estado(raiz, {"ts": ahora, "noticias": elegidas, "fuentes": fuentes, "reparto": reparto})
    return {"nuevas": len(nuevas), "fuentes": fuentes}


def equilibrar(noticias, maximo=MAX_ESTADO, max_fraccion=MAX_FRACCION_FUENTE):
    """F3-03 (A3-I-010): de una lista ordenada de más reciente a más antigua, se queda con las más recientes de cada fuente
    de modo que ninguna pase de max_fraccion del total y el total no pase de maximo. Se busca el tope por fuente c más
    alto que cumpla las dos cosas (todas las fuentes con min(sus noticias, c)). Con menos de 3 fuentes no se puede
    cumplir un 40 %: entonces no se recorta por fuente (reparto «sin_equilibrio»). Las noticias que no entran siguen en
    el archivo; solo dejan de verse y de procesarse. Devuelve (lista, reparto)."""
    por = {}
    for n in noticias:
        por.setdefault(n.get("fuente"), []).append(n)
    if not max_fraccion or max_fraccion >= 1 or len(por) * max_fraccion < 1 or not noticias:
        lista = list(noticias)[:maximo]
        return lista, {"tope_por_fuente": None, "max_fraccion": max_fraccion, "estado": "sin_equilibrio",
                       "por_fuente": _contar(lista)}
    cuantas = [len(v) for v in por.values()]
    tope = 0
    for c in range(1, max(cuantas) + 1):
        total = sum(min(k, c) for k in cuantas)
        if total > maximo:
            break
        if c <= max_fraccion * total:
            tope = c
    if tope == 0:
        lista = list(noticias)[:maximo]
        return lista, {"tope_por_fuente": None, "max_fraccion": max_fraccion, "estado": "sin_equilibrio",
                       "por_fuente": _contar(lista)}
    quedan = {id(n) for v in por.values() for n in v[:tope]}
    lista = [n for n in noticias if id(n) in quedan]
    recortadas = {k: len(v) - tope for k, v in por.items() if len(v) > tope}
    return lista, {"tope_por_fuente": tope, "max_fraccion": max_fraccion, "estado": "equilibrado",
                   "por_fuente": _contar(lista), "recortadas": recortadas}


def _contar(lista):
    out = {}
    for n in lista:
        out[n.get("fuente")] = out.get(n.get("fuente"), 0) + 1
    return out


# ------------------------------------------------------------------ reacción del mercado
def reaccion(noticia, precios, ahora=None):
    """Lo que se movió el precio de cada moneda nombrada (o de BTC si no nombra ninguna) en la hora ANTERIOR y en la 1 h y
    las 4 h POSTERIORES a la publicación, con el cierre de las velas de 1 h archivadas. precios: objeto con
    precio(moneda, ts) y monedas() (liga.PreciosArchivo). Es lo que pasó, no la prueba de que la noticia lo causara."""
    t = noticia.get("publicada_ts")
    ahora = time.time() if ahora is None else ahora
    if not t or t > ahora:
        return None
    disponibles = set(precios.monedas() or ())
    out = {}
    for m in (noticia.get("monedas") or ["BTC"])[:3]:
        nombre = m if m in disponibles else (f"k{m}" if f"k{m}" in disponibles else None)
        if not nombre:
            continue
        p0 = precios.precio(nombre, t)
        if not p0:
            continue
        fila = {}
        for clave, dt in (("antes_1h", -3600), ("despues_1h", 3600), ("despues_4h", 4 * 3600)):
            if t + dt > ahora:
                fila[clave] = None
                continue
            p = precios.precio(nombre, t + dt)
            if not p:
                fila[clave] = None
            else:                                   # antes: de t-1h a t; después: de t a t+dt
                fila[clave] = round(((p0 / p) if dt < 0 else (p / p0)) * 100 - 100, 2)
        out[m] = fila
    return out or None
