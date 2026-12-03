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
from urllib.parse import urlsplit
from xml.etree import ElementTree

CARPETA = os.path.join("registro", "noticias")
ARCHIVO = "archivo.jsonl"
ESTADO = "estado.json"
MAX_ESTADO = 300               # noticias que guarda el estado (las más recientes)
MAX_BYTES = 3 * 1024 * 1024    # tamaño máximo de un feed
TIMEOUT = 20
AGENTE = "bot-ballenas-noticias/1.0"   # genérico: sin datos del usuario
MAX_TITULO, MAX_RESUMEN = 300, 700

# Lista blanca de fuentes gratuitas. Primero las que escriben en español.
FUENTES = (
    {"id": "cointelegraph_es", "nombre": "Cointelegraph en español", "url": "https://es.cointelegraph.com/rss", "idioma": "es"},
    {"id": "criptonoticias", "nombre": "CriptoNoticias", "url": "https://www.criptonoticias.com/feed/", "idioma": "es"},
    {"id": "beincrypto_es", "nombre": "BeInCrypto en español", "url": "https://es.beincrypto.com/feed/", "idioma": "es"},
    {"id": "diariobitcoin", "nombre": "DiarioBitcoin", "url": "https://www.diariobitcoin.com/feed/", "idioma": "es"},
    {"id": "coindesk", "nombre": "CoinDesk", "url": "https://www.coindesk.com/arc/outboundfeeds/rss/", "idioma": "en"},
    {"id": "cointelegraph", "nombre": "Cointelegraph", "url": "https://cointelegraph.com/rss", "idioma": "en"},
    {"id": "decrypt", "nombre": "Decrypt", "url": "https://decrypt.co/feed", "idioma": "en"},
    {"id": "theblock", "nombre": "The Block", "url": "https://www.theblock.co/rss.xml", "idioma": "en"},
    {"id": "bitcoinmagazine", "nombre": "Bitcoin Magazine", "url": "https://bitcoinmagazine.com/.rss/full/", "idioma": "en"},
)

# Nombres que identifican una moneda sin lugar a dudas (minúsculas, palabra entera). «Trump» NO está: casi siempre es el
# presidente, no la memecoin (TRUMP solo cuenta escrito como ticker).
NOMBRES = {
    "bitcoin": "BTC", "ethereum": "ETH", "ether": "ETH", "solana": "SOL", "ripple": "XRP", "hyperliquid": "HYPE",
    "zcash": "ZEC", "monero": "XMR", "near protocol": "NEAR", "dogecoin": "DOGE", "cardano": "ADA", "chainlink": "LINK",
    "avalanche": "AVAX", "polkadot": "DOT", "litecoin": "LTC", "tron": "TRX", "aptos": "APT", "arbitrum": "ARB",
    "toncoin": "TON", "world liberty": "WLFI", "ethena": "ENA", "pump.fun": "PUMP", "pepe": "PEPE", "shiba inu": "SHIB",
    "bnb": "BNB", "sui": "SUI", "uniswap": "UNI", "aave": "AAVE", "stellar": "XLM", "bitcoin cash": "BCH",
}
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


_ELEMENTO = re.compile(rb"<[A-Za-z_]")
_ENTIDAD = re.compile(rb"&([A-Za-z][A-Za-z0-9]{1,31});")
_XML_BASICAS = {b"amp", b"lt", b"gt", b"quot", b"apos"}


def _prologo_peligroso(contenido):
    """DOCTYPE o ENTITY antes del primer elemento (solo ahí se pueden declarar entidades). Un artículo que cite
    «<!DOCTYPE html>» dentro de un CDATA no tumba el feed."""
    m = _ELEMENTO.search(contenido)
    prologo = (contenido[:m.start()] if m else contenido).upper()
    return b"<!DOCTYPE" in prologo or b"<!ENTITY" in prologo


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
                    "etiquetas": [e for e in etiquetas if e]})
    return out


def id_noticia(enlace):
    u = urlsplit(enlace)
    normal = f"{u.netloc.lower().removeprefix('www.')}{u.path.rstrip('/')}"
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
    tickers = set(TICKERS_BASE) | {str(u).upper().removeprefix("K") if str(u).startswith("k") else str(u).upper()
                                   for u in universo if u}
    for t in tickers:
        if len(t) < 3 or t in TICKERS_AMBIGUOS:
            continue
        if _patron_ticker(t).search(texto):
            encontradas.add(t)
    return sorted(encontradas)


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


def descargar(url, get=None):
    """Bytes del feed (solo URL de la lista blanca). Lanza excepción si falla."""
    if url not in {f["url"] for f in FUENTES}:
        raise ValueError("fuente fuera de la lista blanca")
    if get is None:
        import requests
        get = requests.get
    r = get(url, timeout=TIMEOUT, headers={"User-Agent": AGENTE, "Accept": "application/rss+xml, application/xml, */*"},
            stream=True)
    if getattr(r, "status_code", 200) != 200:
        raise RuntimeError(f"HTTP {r.status_code}")
    datos = b""
    for trozo in r.iter_content(65536):
        datos += trozo
        if len(datos) > MAX_BYTES:
            raise ValueError("feed demasiado grande")
    return datos


def actualizar(raiz, ahora=None, get=None, universo=(), apagadas=()):
    """Una pasada: descarga cada fuente, guarda las noticias nuevas en el archivo y rehace el estado. Una fuente que falla
    no para a las demás (queda su error en el estado). Devuelve {"nuevas": n, "fuentes": {...}}."""
    ahora = time.time() if ahora is None else ahora
    vistos = ids_archivados(raiz)
    estado = leer_estado(raiz)
    previas = {n["id"]: n for n in estado.get("noticias") or [] if isinstance(n, dict) and n.get("id")}
    fuentes = dict(estado.get("fuentes") or {})
    nuevas = []
    for f in FUENTES:
        if f["id"] in apagadas:
            fuentes[f["id"]] = {"nombre": f["nombre"], "estado": "apagada", "ts": ahora}
            continue
        try:
            lista = parsear(descargar(f["url"], get), f, ahora)
            fuentes[f["id"]] = {"nombre": f["nombre"], "estado": "ok", "ts": ahora, "n": len(lista), "idioma": f["idioma"]}
        except Exception as e:  # noqa: BLE001
            anterior = fuentes.get(f["id"]) or {}
            fuentes[f["id"]] = {"nombre": f["nombre"], "estado": "error", "ts": ahora, "idioma": f["idioma"],
                                "error": f"{type(e).__name__}: {str(e)[:120]}", "ultimo_ok_ts": anterior.get("ultimo_ok_ts")
                                if anterior.get("estado") != "ok" else anterior.get("ts")}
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
    _guardar_estado(raiz, {"ts": ahora, "noticias": todas[:MAX_ESTADO], "fuentes": fuentes})
    return {"nuevas": len(nuevas), "fuentes": fuentes}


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
