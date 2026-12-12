"""Centro de inteligencia de mercado (05/12/2026, pedido por Roberto): convierte los titulares que ya descarga
noticias.py, los datos de mercado que ya graba el bot y unas pocas fuentes públicas más en ACONTECIMIENTOS contrastados,
puntuados, seguidos en el tiempo y evaluados a posteriori.

«Sin efecto» (promocion.ARCHIVOS_SIN_EFECTO): corre en el proceso del panel (panel.bucle_noticias), solo lee archivos y
escribe en registro/noticias/. Ningún módulo de decisión lo importa ni lee lo que escribe (prueba). MODO OBSERVACIÓN: lo
que propone (restricciones de riesgo, conflictos con posiciones) se guarda y se enseña; NO se aplica. Integrarlo en
decisiones exigiría backtesting temporalmente correcto, simulado, fuera de muestra, comparación con el bot sin noticias y
aprobación expresa de Roberto (CLAUDE.md).

Flujo de cada pasada (procesar):
  1. descubrimiento: noticias.actualizar (RSS por niveles), anomalías de los datos grabados (datos_mercado: precio, interés
     abierto y funding por minuto; operaciones grandes), precio de las stablecoins (DefiLlama, API pública) y calendario
     FOMC/IPC (calendario_macro.json);
  2. clasificación determinista de cada noticia (categoría, entidades, tipo de hecho, rumor, desmentido, ruido) y su
     relevancia 0-100: solo lo relevante va a la IA (ahorro de coste);
  3. agrupación por acontecimiento (una noticia en diez medios = un acontecimiento con diez fuentes) y fusión de duplicados;
  4. verificación (niveles de fuente, fuentes independientes, desmentidos), estado y siete puntuaciones con criterios
     escritos (CRITERIOS);
  5. el análisis profundo de la IA lo pide este módulo (pide_informe) y lo hace noticias_ia.informar; cada versión se
     guarda aparte (nunca se sobrescribe el análisis original);
  6. alertas con deduplicación, enfriamiento, agrupación y tope por hora;
  7. contexto de riesgo en sombra y conflictos con las posiciones abiertas (solo se apuntan);
  8. evaluación retrospectiva (evaluar): cada análisis congela su predicción y su precio; se compara después a 5 min,
     15 min, 1 h, 4 h, 24 h, 72 h, 7 d y 30 d, frente a referencias sencillas.

Guarda en registro/noticias/: acontecimientos.json (activos), acontecimientos_archivo.jsonl (archivados), cambios.jsonl
(cada cambio de estado o de puntuación de nivel), alertas.jsonl, predicciones.jsonl (congeladas), conflictos.jsonl,
contexto_riesgo.json y evaluacion.json. Nada se borra salvo lo que pasa del estado activo al archivo.
"""
import json
import math
import os
import re
import statistics
import time
import unicodedata
from datetime import datetime, timezone

import noticias
import validacion as vd

CARPETA = noticias.CARPETA
ESTADO = "acontecimientos.json"
ARCHIVO = "acontecimientos_archivo.jsonl"
CAMBIOS = "cambios.jsonl"
ALERTAS = "alertas.jsonl"
PREDICCIONES = "predicciones.jsonl"
CONFLICTOS = "conflictos.jsonl"
CONTEXTO = "contexto_riesgo.json"
EVALUACION = "evaluacion.json"
VERSION = 1

MAX_ACTIVOS = 400               # acontecimientos en el estado activo
MAX_HISTORIAL = 60              # entradas del historial de cada acontecimiento
MAX_FUENTES_EVENTO = 40
VENTANA_AGRUPAR_H = 48          # una noticia solo se une a un acontecimiento con actividad en estas horas
RESUELTO_TRAS_H = 72            # sin novedades en estas horas -> resuelto
ARCHIVAR_TRAS_D = 14            # sin novedades en estos días -> archivo
MAX_EDAD_NOTICIA_D = 7          # noticias más viejas no crean acontecimientos

CATEGORIAS = {
    "macro": "Macroeconomía",
    "tecnologia": "Riesgo tecnológico y criptográfico",
    "institucional": "Flujos institucionales",
    "regulacion": "Regulación y geopolítica",
    "onchain": "On-chain y ballenas",
    "derivados": "Derivados y microestructura",
    "sistemico": "Riesgo sistémico",
    "mercado": "Mercado cripto (general)",
}
NIVELES_IMPACTO = ((80, "critico"), (60, "alto"), (40, "moderado"), (20, "bajo"), (0, "irrelevante"))
ESTADOS = ("detectado", "en_verificacion", "confirmado", "en_seguimiento", "actualizado", "desmentido", "resuelto",
           "archivado")
HORIZONTES_EVAL = (("5m", 300), ("15m", 900), ("1h", 3600), ("4h", 14400), ("24h", 86400), ("72h", 259200),
                   ("7d", 604800), ("30d", 2592000))
MIN_CASOS = 30                  # F2-03: concluyente solo con 30 DÍAS distintos (vd.MIN_DIAS_CONCLUYENTE), no 30 casos

# Criterios de las puntuaciones (se enseñan en el panel). Son reglas fijadas de antemano, NO calibradas: la pestaña
# Evaluación comprueba si los niveles de impacto separan de verdad movimientos más grandes (calibración por nivel).
CRITERIOS = {
    "relevancia": "Reglas por categoría (palabras y entidades con peso, hasta 60) + monedas nombradas (BTC/ETH 15, otra "
                  "10) + entidades reconocidas (5 cada una, hasta 15) + nivel de la fuente (oficial 10, medio 5) + 5 por "
                  "cada fuente independiente más (hasta 15); −30 si parece ruido (predicciones de precio, patrocinado, "
                  "listas, guías).",
    "credibilidad": "Mejor fuente: oficial 85, medio especializado 60, detección temprana 35; dato medido por el bot 90. "
                    "+5 por fuente independiente más (hasta +20). −15 si todo son rumores sin fuente oficial, −20 si el "
                    "texto intenta dar órdenes a una IA, −45 si una fuente de nivel 1-2 lo desmiente. Credibilidad NO es "
                    "certeza del impacto.",
    "novedad": "100 al detectarse (50 si estaba en el calendario o era conocido), bajando en línea recta hasta 10 a las "
               "72 h de la primera publicación.",
    "urgencia": "Base por tipo (riesgo sistémico o ataque confirmado 85, dato macro o anomalía de mercado 70, "
                "regulación 50, institucional 45, amenaza teórica 15...) × frescura (1 en la primera hora, 0,8 hasta 6 h, "
                "0,5 hasta 24 h, 0,2 después) + 10 si la IA ve efecto inmediato o intradía.",
    "impacto": "Previa por categoría y tipo de hecho (p. ej. ataque confirmado 70, decisión oficial 55 y +10 si es de "
               "tipos, IPC o empleo, intención de compra 25, amenaza teórica 20; un dato de mercado medido 35-75 según su "
               "fuerza), +10/+20 por cifras de 100 M$/1.000 M$, ×0,8 si no toca BTC/ETH. Con "
               "análisis de la IA: media de la previa y la intensidad máxima que da la IA (baja 25, moderada 50, alta 75, "
               "crítica 90). Niveles: 0-19 irrelevante, 20-39 bajo, 40-59 moderado, 60-79 alto, 80-100 crítico.",
    "confianza": "Solo con análisis de la IA: su confianza (baja 30, media 55, alta 80) × raíz de la credibilidad/100. "
                 "Sin análisis, 0. No es una probabilidad.",
    "sistemico": "Riesgo de contagio: suspensión de retiradas o insolvencia 85, contagio 80, depeg de una stablecoin "
                 "grande 45-90 según la desviación, hackeo de 100 M$ o más 70 (20-100 M$: 50); si no, la fuerza de la "
                 "categoría sistémica.",
}


# ------------------------------------------------------------------ utilidades
def _ruta(raiz, nombre):
    return os.path.join(raiz, CARPETA, nombre)


def normal(texto):
    """minúsculas y sin acentos (las reglas se escriben sin tildes)."""
    t = unicodedata.normalize("NFKD", str(texto or "").lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def _anexar(raiz, nombre, filas):
    if not filas:
        return
    os.makedirs(os.path.join(raiz, CARPETA), exist_ok=True)
    with open(_ruta(raiz, nombre), "a", encoding="utf-8") as fh:
        for f in filas:
            fh.write(json.dumps(f, ensure_ascii=False) + "\n")


def _leer_jsonl(ruta):
    out = []
    try:
        with open(ruta, "rb") as fh:
            datos = fh.read()
    except OSError:
        return out
    for linea in datos.decode("utf-8", "replace").splitlines():
        try:
            x = json.loads(linea)
        except ValueError:
            continue
        if isinstance(x, dict):
            out.append(x)
    return out


def leer_json(raiz, nombre, defecto=None):
    try:
        with open(_ruta(raiz, nombre), "rb") as fh:
            d = json.loads(fh.read().decode("utf-8-sig"))
        return d if isinstance(d, dict) else (defecto if defecto is not None else {})
    except (OSError, ValueError):
        return defecto if defecto is not None else {}


def _guardar(raiz, nombre, datos):
    os.makedirs(os.path.join(raiz, CARPETA), exist_ok=True)
    ruta = _ruta(raiz, nombre)
    with open(ruta + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(datos, fh, ensure_ascii=False)
    try:
        import compat
        compat.reemplazar(ruta + ".tmp", ruta)
    except ImportError:
        os.replace(ruta + ".tmp", ruta)


def nivel_impacto(valor):
    for umbral, nombre in NIVELES_IMPACTO:
        if (valor or 0) >= umbral:
            return nombre
    return "irrelevante"


def _clamp(x, lo=0, hi=100):
    return int(round(max(lo, min(hi, x))))


# ------------------------------------------------------------------ reglas de clasificación
def _r(p):
    return re.compile(p)


# (patrón sobre el texto normalizado, peso). Las palabras cortas llevan límites de palabra para no casar dentro de otras.
REGLAS = {
    "macro": [
        (_r(r"\b(fomc|federal reserve|reserva federal|powell|the fed|la fed)\b"), 25),
        (_r(r"\b(rate (cut|hike|decision)s?|interest rates?|tipos de interes|bajada de tipos|subida de tipos|"
            r"basis points|puntos basicos|monetary policy|politica monetaria)\b"), 20),
        (_r(r"\b(cpi|inflation|inflacion|pce|ppi|ipc|consumer price)\b"), 20),
        (_r(r"\b(nonfarm|payrolls?|jobs report|unemployment|desempleo|empleo|jobless claims)\b"), 15),
        (_r(r"\b(ecb|bce|lagarde|bank of japan|boj|banco de japon|bank of england|central bank|banco central)\b"), 18),
        (_r(r"\b(quantitative (easing|tightening)|balance sheet|balance de la fed|liquidity|liquidez|repo market)\b"), 15),
        (_r(r"\b(treasury yields?|bond yields?|rendimientos? del bono|10-year|dxy|dollar index|indice del dolar)\b"), 15),
        (_r(r"\b(recession|recesion|gdp|pib|bank failures?|banking crisis|crisis bancaria|sovereign debt|"
            r"deuda soberana|debt ceiling|techo de deuda|government shutdown)\b"), 15),
        (_r(r"\b(nasdaq|s&p 500|sp500|wall street|equities|bolsa)\b"), 6),
    ],
    "tecnologia": [
        (_r(r"\b(quantum|cuantic[ao]s?|qubits?|shor|grover)\b"), 25),
        (_r(r"\b(post-quantum|poscuantic[ao]|post quantum|pqc|ml-kem|ml-dsa|slh-dsa|kyber|dilithium)\b"), 25),
        (_r(r"\b(vulnerabilit(y|ies)|vulnerabilidad(es)?|cve-\d{4}|zero-day|dia cero|security flaw|fallo de seguridad|"
            r"security advisory|aviso de seguridad)\b"), 25),
        (_r(r"\b(ecdsa|schnorr|sha-256|elliptic curve|curva eliptica|cryptograph(y|ic)|criptografi[ac]a?)\b"), 15),
        (_r(r"\b(bip-?\d+|eip-?\d+|hard ?fork|soft ?fork|network upgrade|actualizacion de la red|mainnet upgrade|"
            r"pectra|fusaka|glamsterdam|taproot|op_cat|covenants?)\b"), 18),
        (_r(r"\b(consensus (bug|failure)|chain (halt|halted|split|reorg)|reorg|network outage|caida de la red|"
            r"block production (halted|stopped)|validators? (offline|slashed)|slashing)\b"), 25),
        (_r(r"\b(bridge (exploit|hack|attack)|smart contract (bug|exploit)|reentrancy|oracle (manipulation|attack))\b"), 25),
        (_r(r"\b(nist|nsa|cisa|cloudflare|ibm quantum|google quantum|willow|microsoft quantum)\b"), 12),
        (_r(r"\b(release|version|v\d+\.\d+(\.\d+)?|rc\d)\b"), 4),
    ],
    "institucional": [
        (_r(r"\b(spot (bitcoin|ether|ethereum|solana|xrp)? ?etfs?|etfs?|exchange-traded)\b"), 20),
        (_r(r"\b(inflows?|outflows?|entradas netas|salidas netas|net flows?|flujos)\b"), 15),
        (_r(r"\b(blackrock|ibit|fidelity|fbtc|grayscale|gbtc|ark invest|bitwise|vaneck|franklin templeton)\b"), 15),
        (_r(r"\b(microstrategy|strategy inc|mstr|saylor|metaplanet|semler|tesla|treasury compan(y|ies)|"
            r"empresas? de tesoreria|corporate treasury|tesoreria corporativa)\b"), 18),
        (_r(r"\b(convertible notes?|bonos convertibles|debt offering|refinanc\w*|preferred stock|acciones preferentes|"
            r"margin call|forced sell\w*|venta forzada)\b"), 15),
        (_r(r"\b(custod(y|ian|io)|coinbase prime|anchorage|bny mellon|state street)\b"), 10),
        (_r(r"\b(13f|s-1|19b-4|etf (filing|application|approval)|solicitud de etf)\b"), 15),
        (_r(r"\b(bought|buys|acquired|acquires|purchased|adds|added|sold|sells|compra|compro|vende|vendio|adquiere|"
            r"adquirio|anade) .{0,25}\b\d[\d.,]* (btc|bitcoin|bitcoins|eth|ether|sol)\b"), 18),
    ],
    "regulacion": [
        (_r(r"\b(sec|cftc|esma|fca|finma|mica|occ|fdic|doj|department of justice|tesoro de ee\.? ?uu\.?|"
            r"us treasury|ofac)\b"), 18),
        (_r(r"\b(regulat\w*|regulaci\w*|regulador\w*|legislation|legislacion|bill|proyecto de ley|ley|law)\b"), 8),
        (_r(r"\b(lawsuit|demanda|sued|court|tribunal|judge|juez|indict\w*|charged|acusad[oa]s?|settlement|"
            r"acuerdo judicial|subpoena)\b"), 15),
        (_r(r"\b(ban(s|ned)?|prohib\w*|restrict\w*|sanctions?|sanciones?)\b"), 15),
        (_r(r"\b(tariffs?|aranceles?|trade war|guerra comercial|executive order|orden ejecutiva)\b"), 15),
        (_r(r"\b(strategic bitcoin reserve|reserva estrategica|stablecoin (bill|law|act)|genius act|clarity act|"
            r"market structure bill)\b"), 22),
        (_r(r"\b(war|guerra|invasion|missile|misiles|conflict|conflicto|geopolitic\w*)\b"), 10),
    ],
    "onchain": [
        (_r(r"\b(whales?|ballenas?|whale alert|lookonchain|arkham|on-chain|onchain|en cadena)\b"), 15),
        (_r(r"\b(transfer(s|red)?|transferred|moves?|moved|movio|movida|sends?|sent|deposit(s|ed|o)?) .{0,60}\b(to|a|hacia) (binance|coinbase|kraken|okx|"
            r"bybit|bitfinex|an? exchange|un exchange|exchanges)\b"), 20),
        (_r(r"\b(exchange reserves?|reservas? de (los )?exchanges?|exchange (inflows?|outflows?))\b"), 15),
        (_r(r"\b(miners?|mineros?|hashrate|hash rate|dificultad de minado|difficulty adjustment)\b"), 12),
        (_r(r"\b(dormant|inactiv[ao]s?|satoshi-era|era de satoshi|mt\.? ?gox|silk road|government(-linked)? (wallets?|addresses?)|"
            r"wallets? del gobierno|(german|us|u\.s\.|uk|british|bhutan(ese)?|chinese|salvadoran) government|"
            r"gobierno (aleman|de ee\.? ?uu\.?|britanico|de butan|chino))\b"), 18),
        (_r(r"\b(minted|mint|acuna\w*|burned|burn|quema\w*|token unlock|unlocks?|desbloqueos?)\b"), 12),
        (_r(r"\b(staking|unstaking|validators? queue|cola de salida)\b"), 8),
    ],
    "derivados": [
        (_r(r"\b(liquidat\w*|liquidaci\w*|liquidad[oa]s)\b"), 20),
        (_r(r"\b(open interest|interes abierto)\b"), 18),
        (_r(r"\b(funding rates?|tasas? de financiacion|tasa de funding)\b"), 18),
        (_r(r"\b(short squeeze|long squeeze|squeeze)\b"), 18),
        (_r(r"\b(options? expir\w*|vencimiento de opciones|deribit|max pain|implied volatility|volatilidad implicita)\b"), 15),
        (_r(r"\b(cme|basis trade|perpetuals?|perpetuos|leverage|apalancamiento)\b"), 8),
    ],
    "sistemico": [
        (_r(r"\b(insolven\w*|bankrupt\w*|quiebra|chapter 11|bancarrota)\b"), 30),
        (_r(r"\b(withdrawals? (halted|paused|suspended|frozen)|(halts?|pauses?|suspends?|freezes?) withdrawals?|"
            r"retiradas? (suspendid|congelad|pausad)\w*|suspende (los |las )?retiros?)\b"), 35),
        (_r(r"\b(depeg\w*|de-peg\w*|pierde (la|su) paridad|loses? (its |the )?(dollar |usd )?peg|lost (its )?(dollar )?peg|"
            r"desanclaje|stablecoin (collaps\w*|crash\w*)|death spiral|espiral de la muerte)\b"), 30),
        (_r(r"\b(plunges?|plummets?|crash(es|ed)?|se desploma\w*|desplome) \d+ ?%"), 15),
        (_r(r"\b(hack(ed|eo|s)?|hacker|exploit(ed)?|drained|stolen|robad[oa]s?|robo)\b"), 22),
        (_r(r"\b(contagion|contagio|bank run|corrida bancaria|run on)\b"), 25),
        (_r(r"\b(fraud|fraude|ponzi|rug ?pull|exit scam|estafa)\b"), 20),
        (_r(r"\b(collaps\w*|colapso|proof of reserves|prueba de reservas)\b"), 15),
    ],
}

ENTIDADES = {
    "Reserva Federal": r"\b(federal reserve|fomc|powell|reserva federal|the fed|la fed)\b",
    "BCE": r"\b(ecb|bce|lagarde|banco central europeo|european central bank)\b",
    "Banco de Japón": r"\b(bank of japan|boj|banco de japon)\b",
    "BLS": r"\b(bureau of labor statistics|bls)\b",
    "SEC": r"\bsec\b|securities and exchange commission",
    "CFTC": r"\bcftc\b", "ESMA": r"\besma\b", "NSA": r"\bnsa\b", "NIST": r"\bnist\b", "CISA": r"\bcisa\b",
    "BlackRock": r"\b(blackrock|ibit)\b", "Fidelity": r"\bfidelity\b", "Grayscale": r"\bgrayscale\b",
    "Strategy": r"\b(microstrategy|strategy inc|mstr|saylor)\b", "Metaplanet": r"\bmetaplanet\b",
    "Binance": r"\bbinance\b", "Coinbase": r"\bcoinbase\b", "Kraken": r"\bkraken\b", "OKX": r"\bokx\b",
    "Bybit": r"\bbybit\b", "Tether": r"\b(tether|usdt)\b", "Circle": r"\b(circle|usdc)\b",
    "Hyperliquid": r"\bhyperliquid\b", "Google": r"\bgoogle\b", "IBM": r"\bibm\b", "Microsoft": r"\bmicrosoft\b",
    "Cloudflare": r"\bcloudflare\b", "Ethereum Foundation": r"\bethereum foundation\b",
    "Gobierno de EE. UU.": r"\b(white house|casa blanca|us government|gobierno de ee\.? ?uu\.?|trump administration)\b",
    "Mt. Gox": r"\bmt\.? ?gox\b", "FTX": r"\bftx\b", "Celsius": r"\bcelsius network\b|\bcelsius\b",
    "Terra": r"\b(terra|terraform labs|ust|luna)\b", "Bitfinex": r"\bbitfinex\b", "Bitget": r"\bbitget\b",
    "KuCoin": r"\bkucoin\b", "Upbit": r"\bupbit\b", "Bithumb": r"\bbithumb\b", "HTX": r"\b(htx|huobi)\b",
}
ENTIDADES_RE = {k: re.compile(v) for k, v in ENTIDADES.items()}

RUIDO = re.compile(r"\b(price prediction|prediccion de precio|pronostico de precio|sponsored|patrocinad[oa]|press release"
                   r" by|top \d+|best (crypto|coins?)|how to buy|como comprar|airdrop guide|guia|quiz|podcast|"
                   r"weekly recap|resumen semanal|could (soar|explode|10x)|100x)\b")
RUMOR = re.compile(r"\b(rumou?rs?|rumores?|reportedly|unconfirmed|sin confirmar|segun fuentes|according to sources|"
                   r"people familiar|sources say|speculat\w*|especula\w*|allegedly|presuntamente|supuestamente)\b")
DESMENTIDO = re.compile(r"\b(denies|denied|deny|debunk\w*|desmient\w*|niega|negado|fake news|bulo|not true|no es cierto|"
                        r"false (claim|report|rumou?r)|falso|hoax)\b")
TIPOS_HECHO = {
    "tecnologia": (("ataque_confirmado", re.compile(r"\b(exploited|hacked|drained|stolen|attack(ed)? (on|against)|"
                                                    r"hackeo|robo|robad[oa]s?|ataque confirmado|funds (lost|stolen))\b")),
                   ("vulnerabilidad_explotable", re.compile(r"\b(critical (vulnerability|bug|flaw)|cve-\d{4}|zero-day|"
                                                            r"actively exploited|patch(ed)? (now|urgently)|"
                                                            r"vulnerabilidad critica|parche urgente|remote code execution)\b")),
                   ("demostracion_experimental", re.compile(r"\b(demonstrat\w*|proof of concept|poc|researchers "
                                                            r"(broke|cracked|factored|solved)|experiment\w*|demostr\w*|"
                                                            r"break(s)? (a )?\d+-bit|logical qubits)\b")),
                   ("amenaza_teorica", re.compile(r"\b(could|may|might|would|threat|warn\w*|risk|advier\w*|amenaza|"
                                                  r"podria|future|futuro|roadmap|prepare|migrat\w*|migracion)\b"))),
    "institucional": (("operacion_confirmada", re.compile(r"\b(bought|acquired|purchased|sold|added|compro|vendio|"
                                                          r"adquirio|anade|compra \d|vende \d|inflows? of|outflows? of)\b")),
                      ("autorizacion", re.compile(r"\b(approv\w*|authoriz\w*|aprueba\w*|aprobacion|autoriza\w*|"
                                                  r"green ?light)\b")),
                      ("intencion", re.compile(r"\b(plans? to|intends?|considering|filed|files for|seeks?|solicita\w*|"
                                               r"planea|propone|may (buy|sell)|weighs)\b")),
                      ("movimiento_onchain_no_identificado", re.compile(r"\b(transfer(s|red)?|transferred|moves?|moved|sends?|sent|wallet|on-chain|"
                                                                        r"onchain|movio)\b"))),
}
TIPOS_HECHO["sistemico"] = (TIPOS_HECHO["tecnologia"][0],
                            ("suspension_confirmada", re.compile(r"\b(halts?|halted|suspends?|suspended|pauses?|paused|"
                                                                 r"freezes?|frozen|suspende\w*|congela\w*|pausa\w*|"
                                                                 r"files? for bankruptcy|declara\w* en quiebra)\b")),
                            TIPOS_HECHO["tecnologia"][1])
# Un movimiento en cadena sin dueño confirmado ni venta: «movimiento on-chain no identificado» (no es una venta).
TIPOS_HECHO["onchain"] = (TIPOS_HECHO["institucional"][3],)
# Una alerta sobre computación cuántica nunca pasa de «demostración» por las palabras: «ataque confirmado» exige un robo.
TRANSFERENCIA_EXCHANGE = REGLAS["onchain"][1][0]


def _cantidad_usd(texto):
    """Mayor cifra en dólares del texto: «$1.2 billion», «300 million», «1.200 millones de dólares». None si no hay."""
    t = normal(texto).replace(",", "")
    mejor = None
    for m in re.finditer(r"\$?\s?(\d+(?:\.\d+)?)\s?(billion|bn|b\b|million|m\b|mil millones|millones)", t):
        try:
            v = float(m.group(1))
        except ValueError:
            continue
        unidad = m.group(2)
        v *= 1e9 if unidad in ("billion", "bn", "b", "mil millones") else 1e6
        mejor = max(mejor or 0, v)
    return mejor


def clasificar(n, seguidas=()):
    """Clasificación determinista de una noticia (dict de noticias.py). Nada de IA: reglas fijas, iguales para todas."""
    texto = normal(f"{n.get('titulo', '')} {n.get('resumen', '')}")
    titulo = normal(n.get("titulo", ""))
    puntos = {}
    for cat, reglas in REGLAS.items():
        p = 0
        for patron, peso in reglas:
            if patron.search(titulo):
                p += peso * 1.3            # lo del titular pesa más que lo del resumen
            elif patron.search(texto):
                p += peso
        if p:
            puntos[cat] = min(60, int(round(p)))
    fuente = noticias.fuente(n.get("fuente")) or {}
    if not puntos and fuente.get("categoria"):
        puntos[fuente["categoria"]] = 10           # una fuente oficial temática sin palabras clave
    categoria = max(puntos, key=puntos.get) if puntos else "mercado"
    entidades = [k for k, r in ENTIDADES_RE.items() if r.search(texto)]
    monedas = list(n.get("monedas") or [])
    tipo = None
    for cat in (categoria,) + tuple(c for c in puntos if c != categoria):
        for nombre, patron in TIPOS_HECHO.get(cat, ()):
            if patron.search(texto):
                tipo = nombre
                break
        if tipo:
            break
    if tipo == "ataque_confirmado" and "tecnologia" in puntos and re.search(r"\b(quantum|cuantic)", texto) \
            and not re.search(r"\b(stolen|drained|robad|funds lost)\b", texto):
        tipo = "demostracion_experimental"         # cuántica: sin robo de fondos no hay ataque confirmado
    if not tipo and categoria == "macro":
        tipo = "decision_oficial" if re.search(r"\b(decid\w*|decision|statement|comunicado|announces?|anuncia)\b",
                                               texto) else "dato_o_declaracion"
    nivel = int(n.get("nivel") or noticias.nivel_fuente(n.get("fuente")))
    ruido = bool(RUIDO.search(texto))
    rel = max(puntos.values()) if puntos else 0
    if monedas:
        rel += 15 if {"BTC", "ETH"} & set(monedas) else 10
    rel += min(15, 5 * len(entidades))
    rel += {1: 10, 2: 5}.get(nivel, 0)
    if set(seguidas) & set(monedas):
        rel += 5
    if ruido:
        rel -= 30
    return {"categoria": categoria, "categorias": puntos, "entidades": entidades[:8], "tipo_hecho": tipo,
            "rumor": bool(RUMOR.search(texto)), "desmentido": bool(DESMENTIDO.search(texto)),
            "transferencia_exchange": bool(TRANSFERENCIA_EXCHANGE.search(texto)), "ruido": ruido,
            "sospechosa": bool(n.get("sospechosa")), "nivel": nivel, "usd": _cantidad_usd(texto),
            "relevancia": _clamp(rel), "monedas": monedas[:8]}


# ------------------------------------------------------------------ agrupación
STOP = set("""the a an of to in on for and or with by from at as is are was were be been has have had its it this that
these those after before over under into amid about than more most new says said will would could may might can not no
but if so up down out off per via vs week day today year el la los las de del en y o con por para un una unos unas que se
su sus al lo como mas pero sobre tras ante entre hasta desde este esta estos estas ese esa hoy ayer dia semana ano años
segun hace muy ya sin""".split())


# Sinónimos frecuentes en titulares: el mismo hecho contado con otro verbo cuenta igual al agrupar.
SINONIMOS = {}
for _canon, _ws in (("suspend", "halt halts halted suspend suspends suspended pause pauses paused freeze freezes froze "
                                "frozen suspende suspenden suspendido congela congelan pausa pausan"),
                    ("hack", "hack hacks hacked hackeo hackeado exploit exploits exploited drain drained stolen robo "
                             "robados heist breach"),
                    ("withdrawal", "withdrawal withdrawals retiro retiros retirada retiradas"),
                    ("approve", "approve approves approved approval aprueba aprobado aprobacion"),
                    ("bankrupt", "bankruptcy bankrupt insolvent insolvency quiebra insolvencia"),
                    ("depeg", "depeg depegs depegged peg paridad desanclaje desancla")):
    for _w in _ws.split():
        SINONIMOS[_w] = _canon


def tokens(texto):
    out = set()
    for w in re.findall(r"[a-z0-9$][a-z0-9.\-]*", normal(texto)):
        w = w.strip(".-")
        if len(w) < 3 and not w.isdigit():
            continue
        if w in STOP:
            continue
        if w in SINONIMOS:
            out.add(SINONIMOS[w])
            continue
        if len(w) > 4 and w.endswith("s") and not w.endswith("ss"):
            w = w[:-1]
        out.add(SINONIMOS.get(w, w))
    return out


def similitud(a, b):
    a, b = set(a), set(b)
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def _comparten(ev, c):
    return bool(set(ev.get("monedas") or ()) & set(c.get("monedas") or ())) or \
        bool(set(ev.get("entidades") or ()) & set(c.get("entidades") or ()))


def _mismo_acontecimiento(ev, toks, c, ts):
    if ev.get("origen") != "noticias":
        return False
    if ts and abs(ts - (ev.get("actualizado_ts") or 0)) > VENTANA_AGRUPAR_H * 3600:
        return False
    s = similitud(ev.get("tokens") or (), toks)
    if s >= 0.4:
        return True
    cerca = ts and abs(ts - (ev.get("primera_publicacion_ts") or ts)) <= 12 * 3600
    if s >= 0.22 and cerca and _comparten(ev, c) and c["categoria"] == ev.get("categoria"):
        return True
    return _misma_cifra(ev, c, ts)


def _misma_cifra(ev, c, ts):
    """Misma noticia en otro idioma: comparten entidad, categoría y una cifra en dólares casi igual (±5 %), con menos
    de 6 h de diferencia."""
    u1, u2 = ev.get("usd") or 0, c.get("usd") or 0
    return bool(u1 and u2 and abs(u1 - u2) <= 0.05 * max(u1, u2) and c["categoria"] == ev.get("categoria")
                and set(ev.get("entidades") or ()) & set(c.get("entidades") or ())
                and ts and abs(ts - (ev.get("primera_publicacion_ts") or ts)) <= 6 * 3600)


def _fuente_de(n, c):
    return {"id": n["id"], "fuente": n.get("fuente"), "fuente_nombre": n.get("fuente_nombre"), "nivel": c["nivel"],
            "titulo": n.get("titulo"), "enlace": n.get("enlace"), "publicada_ts": n.get("publicada_ts"),
            "vista_ts": n.get("vista_ts"), "rumor": c["rumor"], "desmentido": c["desmentido"],
            "sospechosa": c["sospechosa"], "idioma": n.get("idioma")}


def _nuevo_evento(n, c, toks, ahora):
    ts = n.get("publicada_ts") or n.get("vista_ts") or ahora
    return {"id": f"ev-{n['id']}", "origen": "noticias", "titulo": n.get("titulo"), "categoria": c["categoria"],
            "categorias": dict(c["categorias"]), "monedas": list(c["monedas"]), "entidades": list(c["entidades"]),
            "tipo_hecho": c["tipo_hecho"], "transferencia_exchange": c["transferencia_exchange"], "usd": c["usd"],
            "relevancia_noticias": c["relevancia"], "fuentes": [_fuente_de(n, c)], "tokens": sorted(toks)[:60],
            "creado_ts": ahora, "actualizado_ts": ahora, "primera_publicacion_ts": ts,
            "deteccion_ts": n.get("vista_ts") or ahora, "estado": "detectado",
            "historial": [{"ts": ahora, "estado": "detectado", "motivo": f"primera fuente: {n.get('fuente_nombre')}"}]}


def _unir(ev, n, c, toks, ahora):
    if any(f["id"] == n["id"] for f in ev["fuentes"]):
        return False
    if len(ev["fuentes"]) < MAX_FUENTES_EVENTO:
        ev["fuentes"].append(_fuente_de(n, c))
    ev["tokens"] = sorted(set(ev.get("tokens") or ()) | toks)[:80]
    for m in c["monedas"]:
        if m not in ev["monedas"]:
            ev["monedas"].append(m)
    for e in c["entidades"]:
        if e not in ev["entidades"]:
            ev["entidades"].append(e)
    for k, v in c["categorias"].items():
        ev["categorias"][k] = max(ev["categorias"].get(k, 0), v)
    ev["categoria"] = max(ev["categorias"], key=ev["categorias"].get) if ev["categorias"] else ev["categoria"]
    ev["relevancia_noticias"] = max(ev.get("relevancia_noticias") or 0, c["relevancia"])
    ev["usd"] = max(ev.get("usd") or 0, c["usd"] or 0) or None
    if c["transferencia_exchange"]:
        ev["transferencia_exchange"] = True
    orden = ("ataque_confirmado", "operacion_confirmada", "vulnerabilidad_explotable", "autorizacion",
             "demostracion_experimental", "intencion", "decision_oficial", "movimiento_onchain_no_identificado",
             "amenaza_teorica", "dato_o_declaracion")
    actual, nuevo = ev.get("tipo_hecho"), c["tipo_hecho"]
    if nuevo and (not actual or (nuevo in orden and actual in orden and orden.index(nuevo) < orden.index(actual))):
        ev["tipo_hecho"] = nuevo
    ev["actualizado_ts"] = ahora
    ev["historial"].append({"ts": ahora, "estado": ev["estado"], "motivo": f"nueva fuente: {n.get('fuente_nombre')}"
                                                                         + (" (oficial)" if c["nivel"] == 1 else "")})
    return True


def agrupar(eventos, lista, clasif, ahora, ia=None):
    """Asigna cada noticia nueva a un acontecimiento (o crea uno). Devuelve los ids de las noticias asignadas ahora."""
    asignadas = set()
    vistas = {f["id"] for ev in eventos.values() for f in ev.get("fuentes") or ()}
    nuevas = [n for n in lista if isinstance(n, dict) and n.get("id") and n["id"] not in vistas and n["id"] in clasif]
    nuevas.sort(key=lambda n: n.get("publicada_ts") or n.get("vista_ts") or 0)
    for n in nuevas:
        c = clasif[n["id"]]
        ts = n.get("publicada_ts") or n.get("vista_ts") or ahora
        if ts < ahora - MAX_EDAD_NOTICIA_D * 86400:
            continue
        toks = tokens(n.get("titulo")) | tokens((((ia or {}).get(n["id"]) or {}).get("titulo_es")) or "")
        mejor, mejor_s = None, 0.0
        for ev in eventos.values():
            if _mismo_acontecimiento(ev, toks, c, ts):
                s = similitud(ev.get("tokens") or (), toks)
                if s > mejor_s:
                    mejor, mejor_s = ev, s
        if mejor is not None:
            _unir(mejor, n, c, toks, ahora)
        else:
            ev = _nuevo_evento(n, c, toks, ahora)
            eventos[ev["id"]] = ev
        asignadas.add(n["id"])
    return asignadas


def fusionar(eventos, ahora, ia=None):
    """Une acontecimientos que resultaron ser el mismo (p. ej. un titular en inglés y otro en español cuando ya hay
    traducción). El más antiguo se queda; el otro desaparece y queda anotado en el historial. Devuelve [(quedan, se van)]."""
    hechas = []
    lista = sorted((e for e in eventos.values() if e.get("origen") == "noticias" and e.get("estado") not in
                    ("resuelto", "archivado")), key=lambda e: e.get("creado_ts") or 0)
    for ev in lista:
        trad = " ".join(((ia or {}).get(f["id"]) or {}).get("titulo_es") or "" for f in ev["fuentes"][:3])
        if trad:
            ev["tokens"] = sorted(set(ev.get("tokens") or ()) | tokens(trad))[:80]
    quitados = set()
    for i, a in enumerate(lista):
        if a["id"] in quitados:
            continue
        for b in lista[i + 1:]:
            if b["id"] in quitados:
                continue
            if abs((b.get("primera_publicacion_ts") or 0) - (a.get("primera_publicacion_ts") or 0)) > 24 * 3600:
                continue
            if (similitud(a.get("tokens"), b.get("tokens")) >= 0.45 and (_comparten(a, b) or a["categoria"] == b["categoria"])) \
                    or _misma_cifra(a, b, b.get("primera_publicacion_ts")):
                for f in b["fuentes"]:
                    if all(f["id"] != g["id"] for g in a["fuentes"]) and len(a["fuentes"]) < MAX_FUENTES_EVENTO:
                        a["fuentes"].append(f)
                for k in ("monedas", "entidades"):
                    a[k] = list(dict.fromkeys(list(a.get(k) or ()) + list(b.get(k) or ())))
                a["relevancia_noticias"] = max(a.get("relevancia_noticias") or 0, b.get("relevancia_noticias") or 0)
                a["tokens"] = sorted(set(a["tokens"]) | set(b["tokens"]))[:80]
                a["actualizado_ts"] = ahora
                a["historial"].append({"ts": ahora, "estado": a["estado"], "motivo": f"fusionado con {b['id']}"})
                quitados.add(b["id"])
                hechas.append((a["id"], b["id"]))
    for q in quitados:
        eventos.pop(q, None)
    return hechas


# ------------------------------------------------------------------ datos de mercado que ya graba el bot (sin red)
def _dia(ts):
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d")


class DatosGrabados:
    """Lee datos_mercado/<prefijo>_<día>.jsonl (los graba mercado.py en el proceso del bot): «ctx» = por minuto y moneda
    [interés abierto en $, precio, funding por hora]; «flujo» = por minuto [compra grande, venta grande, compra, venta]
    en $. Carga por días, a demanda, y cachea. Solo lectura, sin red."""

    def __init__(self, carpeta):
        self.carpeta = carpeta
        self._dias = {}

    def _cargar(self, prefijo, dia):
        k = (prefijo, dia)
        if k not in self._dias:
            series = {}
            for x in _leer_jsonl(os.path.join(self.carpeta, f"{prefijo}_{dia}.jsonl")):
                t, d = x.get("t"), x.get("d")
                if not isinstance(t, (int, float)) or not isinstance(d, dict):
                    continue
                for m, v in d.items():
                    if isinstance(v, list):
                        series.setdefault(m, []).append((float(t), v))
            for m in series:
                series[m].sort(key=lambda z: z[0])
            self._dias[k] = series
        return self._dias[k]

    def serie(self, prefijo, moneda, t0, t1):
        out = []
        d = int(t0 // 86400)
        while d * 86400 <= t1:
            dia = datetime.fromtimestamp(d * 86400, tz=timezone.utc).strftime("%Y-%m-%d")
            out.extend(p for p in self._cargar(prefijo, dia).get(moneda, ()) if t0 <= p[0] <= t1)
            d += 1
        return out

    def monedas(self, prefijo, ts):
        return sorted(self._cargar(prefijo, _dia(ts)).keys())

    def ctx(self, moneda, ts, tolerancia=600):
        """[oi_usd, precio, funding] del último minuto grabado en ts (None si no hay en `tolerancia` segundos)."""
        s = self.serie("ctx", moneda, ts - tolerancia, ts)
        return s[-1][1] if s else None

    def precio(self, moneda, ts, tolerancia=600):
        v = self.ctx(moneda, ts, tolerancia)
        try:
            return float(v[1]) if v else None
        except (TypeError, ValueError, IndexError):
            return None


def _serie_nombre(moneda, disponibles):
    return moneda if moneda in disponibles else (f"k{moneda}" if f"k{moneda}" in disponibles else None)


class Precios:
    """Precio de una moneda en un instante: primero los datos por minuto (datos_mercado), si no las velas de 1 h
    archivadas (liga.PreciosArchivo). Nunca devuelve un precio posterior a ts (sin mirar al futuro)."""

    def __init__(self, horas=None, minuto=None):
        self.horas, self.minuto = horas, minuto
        self._monedas_h = None

    def precio(self, moneda, ts, preferir_minuto=True):
        if self.minuto is not None and preferir_minuto:
            p = self.minuto.precio(moneda, ts) or self.minuto.precio(f"k{moneda}", ts)
            if p:
                return p
        if self.horas is not None:
            if self._monedas_h is None:
                try:
                    self._monedas_h = set(self.horas.monedas() or ())
                except Exception:  # noqa: BLE001
                    self._monedas_h = set()
            nombre = _serie_nombre(moneda, self._monedas_h)
            if nombre:
                try:
                    return self.horas.precio(nombre, ts)
                except Exception:  # noqa: BLE001
                    return None
        return None


def _std(xs):
    return statistics.pstdev(xs) if len(xs) >= 2 else None


def anomalias(datos, ahora, cfg=None, monedas=None):
    """Anomalías de mercado medidas con lo que graba el bot (sin red). No son noticias: son datos. Devuelve una lista de
    {clave, moneda, tipo, ...}. Criterios (cfg, con defectos):
      movimiento: |variación 1 h| ≥ z_min (4) desviaciones típicas de las variaciones horarias de las últimas 48 h y
                  ≥ 1,5 % (BTC/ETH) o 3 % (resto);
      interés abierto: |cambio en 1 h| ≥ 8 % con al menos 5 M$ de interés abierto;
      funding: |tasa por hora| ≥ 0,05 % (lo mismo que usa la salida por funding extremo del bot);
      ballenas: compras o ventas grandes NETAS en la última hora ≥ máx(5 M$, 5 × la mediana horaria de 48 h)."""
    cfg = dict(cfg or {})
    z_min = float(cfg.get("z_min", 4.0))
    oi_min = float(cfg.get("oi_cambio_min_pct", 8.0)) / 100
    fund_min = float(cfg.get("funding_min_pct_h", 0.05)) / 100
    out = []
    try:
        todas = monedas or datos.monedas("ctx", ahora)
    except Exception:  # noqa: BLE001
        return out
    for m in todas:
        s = datos.serie("ctx", m, ahora - 49 * 3600, ahora)
        if len(s) < 120 or ahora - s[-1][0] > 900:
            continue
        try:
            oi1, p1, f1 = (float(x) for x in s[-1][1][:3])
        except (TypeError, ValueError):
            continue
        base = m[1:] if m.startswith("k") and m[1:].isupper() else m
        # muestras horarias para la volatilidad típica
        horarias, j = [], len(s) - 1
        objetivo = s[-1][0]
        while j >= 0 and objetivo >= s[0][0]:
            while j > 0 and s[j][0] > objetivo:
                j -= 1
            horarias.append((s[j][0], float(s[j][1][1]), float(s[j][1][0])))
            objetivo -= 3600
        horarias.reverse()
        if len(horarias) < 25:
            continue
        rets = [horarias[i][1] / horarias[i - 1][1] - 1 for i in range(1, len(horarias)) if horarias[i - 1][1]]
        p0, oi0 = horarias[-2][1], horarias[-2][2]
        ret = p1 / p0 - 1 if p0 else 0.0
        sd = _std(rets[:-1])
        minimo = 0.015 if base in ("BTC", "ETH") else 0.03
        hora = int(ahora // 3600)
        if sd and abs(ret) >= minimo and abs(ret) / sd >= z_min:
            out.append({"clave": f"an-{base}-mov-{hora // 6}", "moneda": base, "tipo": "movimiento", "valor": ret,
                        "z": round(abs(ret) / sd, 1), "precio": p1, "ts": ahora})
        if oi0 and oi1 >= 5e6:
            d = oi1 / oi0 - 1
            if abs(d) >= oi_min:
                out.append({"clave": f"an-{base}-oi-{hora // 6}", "moneda": base, "tipo": "interes_abierto", "valor": d,
                            "ret": ret, "oi_usd": oi1, "precio": p1, "ts": ahora})
        if abs(f1) >= fund_min:
            out.append({"clave": f"an-{base}-fund-{hora // 6}", "moneda": base, "tipo": "funding", "valor": f1,
                        "precio": p1, "ts": ahora})
        fl = datos.serie("flujo", m, ahora - 49 * 3600, ahora)
        if len(fl) >= 120:
            por_hora = {}
            for t, v in fl:
                try:
                    por_hora[int(t // 3600)] = por_hora.get(int(t // 3600), 0.0) + float(v[0]) - float(v[1])
                except (TypeError, ValueError, IndexError):
                    continue
            ultima = sum(float(v[0]) - float(v[1]) for t, v in fl if t > ahora - 3600)
            previas = [abs(x) for h, x in por_hora.items() if h < int((ahora - 3600) // 3600)]
            tipica = statistics.median(previas) if len(previas) >= 12 else None
            if tipica is not None and abs(ultima) >= max(5e6, 5 * tipica):
                out.append({"clave": f"an-{base}-ballenas-{hora // 6}", "moneda": base, "tipo": "ballenas",
                            "valor": ultima, "tipica": tipica, "precio": p1, "ts": ahora})
    return out


TEXTO_ANOMALIA = {
    "movimiento": lambda a: (f"{a['moneda']}: movimiento extraordinario de {a['valor'] * 100:+.1f} % en 1 h "
                             f"({a['z']} veces lo habitual)"),
    "interes_abierto": lambda a: (f"{a['moneda']}: el interés abierto {'cae' if a['valor'] < 0 else 'sube'} "
                                  f"{abs(a['valor']) * 100:.1f} % en 1 h con el precio {a['ret'] * 100:+.1f} %"),
    "funding": lambda a: (f"{a['moneda']}: funding anómalo de {a['valor'] * 100:+.3f} %/h "
                          f"({'pagan los largos' if a['valor'] > 0 else 'pagan los cortos'})"),
    "ballenas": lambda a: (f"{a['moneda']}: {'compras' if a['valor'] > 0 else 'ventas'} grandes netas de "
                           f"{abs(a['valor']) / 1e6:.1f} M$ en 1 h ({abs(a['valor']) / max(a['tipica'], 1):.0f}× lo habitual)"),
}


def lectura_anomalia(a):
    """Lectura prudente de cada anomalía (no es la causa: es lo que suele significar)."""
    if a["tipo"] == "interes_abierto":
        if a["valor"] < 0 and a.get("ret", 0) < 0:
            return "Cae el precio y se cierran posiciones: probable liquidación de largos."
        if a["valor"] < 0 and a.get("ret", 0) > 0:
            return "Sube el precio y se cierran posiciones: probable cierre forzado de cortos (posible short squeeze)."
        return "Entra apalancamiento nuevo: más riesgo de movimientos bruscos en cualquier sentido."
    if a["tipo"] == "funding":
        return ("Los largos pagan mucho por mantenerse: exceso de largos, riesgo de «long squeeze»." if a["valor"] > 0 else
                "Los cortos pagan mucho: exceso de cortos, riesgo de «short squeeze».")
    if a["tipo"] == "ballenas":
        return ("Operaciones grandes agresivas en el exchange en el que opera el bot. No identifica quién ni por qué, y "
                "parte puede ser cobertura.")
    return "Movimiento fuera de lo normal. Puede tener una noticia detrás o no: se busca coincidencia en el tiempo."


def evento_anomalia(a, ahora):
    texto = TEXTO_ANOMALIA[a["tipo"]](a)
    cat = "onchain" if a["tipo"] == "ballenas" else "derivados"
    fuerza = {"movimiento": min(1.0, (a.get("z") or 4) / 8), "interes_abierto": min(1.0, abs(a["valor"]) / 0.25),
              "funding": min(1.0, abs(a["valor"]) / 0.002), "ballenas": min(1.0, abs(a["valor"]) / 5e7)}[a["tipo"]]
    tope = 75 if a["tipo"] == "movimiento" else 65    # un dato de mercado solo no llega a «crítico»
    return {"id": a["clave"], "origen": "anomalia", "titulo": texto, "titulo_es": texto, "categoria": cat,
            "categorias": {cat: 40}, "monedas": [a["moneda"]], "entidades": ["Hyperliquid"],
            "tipo_hecho": "dato_medido", "relevancia_noticias": _clamp(45 + 40 * fuerza),
            "impacto_base": _clamp(35 + (tope - 35) * fuerza), "anomalia": a,
            "lectura": lectura_anomalia(a),
            "fuentes": [{"id": a["clave"], "fuente": "datos_bot", "fuente_nombre": "Datos medidos por el bot (exchange)",
                         "nivel": 1, "titulo": texto, "enlace": None, "publicada_ts": a["ts"], "vista_ts": ahora,
                         "rumor": False, "desmentido": False, "sospechosa": False}],
            "tokens": [], "creado_ts": ahora, "actualizado_ts": ahora, "primera_publicacion_ts": a["ts"],
            "deteccion_ts": ahora, "estado": "confirmado",
            "historial": [{"ts": ahora, "estado": "confirmado", "motivo": "dato medido"}]}


# ------------------------------------------------------------------ stablecoins (DefiLlama, API pública sin clave)
URL_STABLECOINS = "https://stablecoins.llama.fi/stablecoins?includePrices=true"
MAX_BYTES_STABLE = 12 * 1024 * 1024


def descargar_stablecoins(get=None):
    """JSON público de DefiLlama (lista blanca: solo URL_STABLECOINS, sin redirecciones). Lanza excepción si falla."""
    if get is None:
        import requests
        get = requests.get
    r = get(URL_STABLECOINS, timeout=30, headers={"User-Agent": noticias.AGENTE, "Accept": "application/json"},
            stream=True, allow_redirects=False)
    if getattr(r, "status_code", 200) != 200:
        raise RuntimeError(f"HTTP {r.status_code}")
    datos = b""
    for trozo in r.iter_content(65536):
        datos += trozo
        if len(datos) > MAX_BYTES_STABLE:
            raise ValueError("respuesta demasiado grande")
    return json.loads(datos.decode("utf-8"))


def stablecoins_de(d, circulante_min=5e8):
    """Las stablecoins ligadas al dólar con al menos `circulante_min` en circulación: [{simbolo, nombre, precio,
    circulante}]. Se lee campo a campo (si el esquema cambia, se descarta lo que no encaje)."""
    out = []
    for a in (d or {}).get("peggedAssets") or []:
        if not isinstance(a, dict) or a.get("pegType") != "peggedUSD":
            continue
        try:
            precio = float(a.get("price"))
            circ = float(((a.get("circulating") or {}).get("peggedUSD")) or 0)
        except (TypeError, ValueError):
            continue
        sim = re.sub(r"[^A-Za-z0-9]", "", str(a.get("symbol") or ""))[:12]
        if not sim or circ < circulante_min or not 0.2 < precio < 5:
            continue
        out.append({"simbolo": sim.upper(), "nombre": noticias.texto_limpio(a.get("name"), 40), "precio": precio,
                    "circulante": circ})
    out.sort(key=lambda x: -x["circulante"])
    return out[:20]


def evento_depeg(s, ahora, aviso_pct):
    desv = (s["precio"] - 1) * 100
    if abs(desv) < aviso_pct:
        return None
    texto = (f"{s['simbolo']} se desvía de su paridad con el dólar: {s['precio']:.4f} $ ({desv:+.2f} %), "
             f"{s['circulante'] / 1e9:.1f} mil M$ en circulación")
    return {"id": f"dp-{s['simbolo']}-{_dia(ahora)}", "origen": "stablecoin", "titulo": texto, "titulo_es": texto,
            "categoria": "sistemico", "categorias": {"sistemico": 50}, "monedas": [s["simbolo"]],
            "entidades": [{"USDT": "Tether", "USDC": "Circle"}.get(s["simbolo"], s["simbolo"])], "tipo_hecho": "dato_medido",
            "relevancia_noticias": _clamp(50 + abs(desv) * 15), "depeg": dict(s, desvio_pct=round(desv, 3)),
            "lectura": "Precio agregado de DefiLlama: contrástalo con el exchange antes de sacar conclusiones. Un depeg de "
                       "una stablecoin grande puede arrastrar a todo el mercado (USDC, marzo de 2023; UST, mayo de 2022).",
            "fuentes": [{"id": f"defillama-{s['simbolo']}", "fuente": "defillama", "fuente_nombre": "DefiLlama (precio agregado)",
                         "nivel": 2, "titulo": texto, "enlace": "https://defillama.com/stablecoins", "publicada_ts": ahora,
                         "vista_ts": ahora, "rumor": False, "desmentido": False, "sospechosa": False}],
            "tokens": [], "creado_ts": ahora, "actualizado_ts": ahora, "primera_publicacion_ts": ahora,
            "deteccion_ts": ahora, "estado": "confirmado",
            "historial": [{"ts": ahora, "estado": "confirmado", "motivo": "dato medido (DefiLlama)"}]}


# ------------------------------------------------------------------ calendario
NOMBRES_CITA = {"fomc": "Decisión de tipos de la Reserva Federal (FOMC)", "cpi": "IPC de EE. UU. (BLS)"}


def catalizadores(ahora, dias=30, ruta=None):
    """Próximas citas del calendario macro (FOMC e IPC, calendario_macro.json, copiado de las fuentes oficiales). Sin
    consenso del mercado: no hay una fuente gratuita y fiable integrada (se dice en cada cita)."""
    try:
        import calendario_macro
        citas = calendario_macro.cargar(ruta)
    except Exception:  # noqa: BLE001
        return []
    out = []
    for ts, tipo, fecha in citas:
        if ahora - 6 * 3600 <= ts <= ahora + dias * 86400:
            out.append({"ts": ts, "tipo": tipo, "fecha": fecha, "nombre": NOMBRES_CITA.get(tipo, tipo),
                        "fuente": "federalreserve.gov" if tipo == "fomc" else "bls.gov",
                        "consenso": None, "nota": "Sin consenso del mercado integrado: la sorpresa frente a lo esperado no "
                                                  "se puede medir con datos del bot."})
    return out


def cobertura_calendario(ahora, dias=45, ruta=None):
    """F3-03 (A3-I-015): ¿cubre el calendario macro los próximos `dias`? Las fechas son una copia a mano de
    federalreserve.gov y bls.gov (calendario_macro.json): cuando se acaban, catalizadores() devuelve menos citas o
    ninguna sin que sea verdad que no haya citas. Devuelve {"cubre", "hasta", "ultima": {tipo: fecha}, "aviso"}; el
    aviso dice qué falta y que hay que copiar las fechas nuevas de las fuentes oficiales (no se inventan)."""
    try:
        import calendario_macro
        citas = calendario_macro.cargar(ruta)
    except Exception as e:  # noqa: BLE001
        return {"cubre": False, "hasta": None, "ultima": {}, "estado": "sin_datos",
                "aviso": f"Calendario sin datos: no se pudo leer calendario_macro.json ({type(e).__name__})."}
    ultima = {}
    for ts, tipo, fecha in citas:
        if tipo not in ultima or ts > ultima[tipo][0]:
            ultima[tipo] = (ts, fecha)
    horizonte = ahora + dias * 86400
    faltan = [t for t in ("fomc", "cpi") if t not in ultima or ultima[t][0] < horizonte]
    hasta = min((ultima[t][0] for t in ("fomc", "cpi") if t in ultima), default=None)
    out = {"cubre": not faltan, "hasta": hasta, "ultima": {t: f for t, (_, f) in ultima.items()},
           "estado": "cubre" if not faltan else "sin_datos", "aviso": None}
    if faltan:
        partes = [f"{NOMBRES_CITA.get(t, t)} (última fecha copiada: {ultima[t][1] if t in ultima else 'ninguna'})"
                  for t in faltan]
        out["aviso"] = (f"Calendario sin datos para los próximos {dias} días: " + "; ".join(partes) + ". Hay que copiar "
                        "las fechas nuevas de federalreserve.gov y bls.gov en calendario_macro.json; no se inventan.")
    return out


def cita_cercana(ts, citas_todas, antes_h=12, despues_h=6):
    for t, tipo, fecha in citas_todas:
        if t - antes_h * 3600 <= ts <= t + despues_h * 3600:
            return {"tipo": tipo, "fecha": fecha, "ts": t, "nombre": NOMBRES_CITA.get(tipo, tipo)}
    return None


# ------------------------------------------------------------------ verificación, puntuaciones y estado
BASE_CRED = {1: 85, 2: 60, 3: 35}
PREVIA_IMPACTO = {"ataque_confirmado": 70, "vulnerabilidad_explotable": 55, "demostracion_experimental": 35,
                  "amenaza_teorica": 20, "operacion_confirmada": 45, "autorizacion": 50, "intencion": 25,
                  "movimiento_onchain_no_identificado": 25, "decision_oficial": 55, "dato_o_declaracion": 40}
PREVIA_CATEGORIA = {"macro": 45, "tecnologia": 30, "institucional": 35, "regulacion": 40, "onchain": 30,
                    "derivados": 40, "sistemico": 55, "mercado": 20}
URGENCIA_BASE = {"sistemico": 85, "derivados": 70, "macro": 65, "regulacion": 50, "institucional": 45, "onchain": 45,
                 "tecnologia": 35, "mercado": 25}
INTENSIDAD = {"baja": 25, "moderada": 50, "alta": 75, "critica": 90}
IMPORTANCIA_LITE = {"alta": 70, "media": 45, "baja": 15}
MAGNITUD_LITE = {"fuerte": 80, "moderado": 50, "leve": 25, "nulo": 5}
CONFIANZA = {"baja": 30, "media": 55, "alta": 80}


def ia_ligera(ev, analisis):
    """El análisis por noticia (noticias_ia, versión 2) más importante de las fuentes del acontecimiento."""
    mejor = None
    for f in ev.get("fuentes") or ():
        a = (analisis or {}).get(f["id"])
        if not a or a.get("sin_respuesta"):
            continue
        if mejor is None or IMPORTANCIA_LITE.get(a.get("importancia"), 0) > IMPORTANCIA_LITE.get(mejor.get("importancia"), 0):
            mejor = a
    return mejor


def ultimo_informe(ev_id, informes):
    vs = (informes or {}).get(ev_id) or []
    return vs[-1] if vs else None


def verificacion(ev, informe=None):
    """Hechos sobre las fuentes, sin IA: nivel mejor, fuentes independientes, rumor, desmentido creíble."""
    fs = ev.get("fuentes") or []
    nivel = min((f.get("nivel") or 3) for f in fs) if fs else 3
    indep = len({f.get("fuente") for f in fs if (f.get("nivel") or 3) <= 2})
    todas_rumor = bool(fs) and all(f.get("rumor") for f in fs)
    desmentido = any(f.get("desmentido") and (f.get("nivel") or 3) <= 2 for f in fs) or \
        bool(informe and informe.get("verificacion") == "desmentido")
    sospechosa = any(f.get("sospechosa") for f in fs)
    # F3-03 (A3-I-006): lo mismo contando solo los textos que NO parecen dar órdenes a una IA. Un texto con instrucciones
    # no confirma nada ni puede llevar por sí solo a «crítico» ni a una alerta.
    limpias = [f for f in fs if not f.get("sospechosa")]
    return {"nivel": nivel, "independientes": indep, "fuentes": len({f.get("fuente") for f in fs}),
            "todas_rumor": todas_rumor, "desmentido": desmentido, "sospechosa": sospechosa,
            "oficial": nivel == 1,
            "solo_sospechosas": bool(fs) and not limpias,
            "independientes_limpias": len({f.get("fuente") for f in limpias if (f.get("nivel") or 3) <= 2}),
            "oficial_limpia": any((f.get("nivel") or 3) == 1 for f in limpias)}


def puntuar(ev, ahora, lite=None, informe=None, cita=None):
    """Las siete puntuaciones (0-100) con los criterios de CRITERIOS. Devuelve (puntuaciones, verificación)."""
    v = verificacion(ev, informe)
    medido = ev.get("origen") in ("anomalia", "stablecoin")
    edad_h = max(0.0, (ahora - (ev.get("primera_publicacion_ts") or ahora)) / 3600)
    # relevancia
    rel = (ev.get("relevancia_noticias") or 0) + min(15, 5 * max(0, v["fuentes"] - 1))
    # credibilidad
    cred = 90 if medido else BASE_CRED.get(v["nivel"], 35) + min(20, 5 * max(0, v["fuentes"] - 1))
    if v["todas_rumor"] and not v["oficial"]:
        cred -= 15
    if v["sospechosa"]:
        cred -= 20
    if v["desmentido"]:
        cred -= 45
    if ev.get("origen") == "stablecoin":
        cred = 70                     # precio agregado de un tercero: hay que contrastarlo
    # novedad
    conocido = bool(cita) or (informe or {}).get("descontado", {}).get("estado") in ("conocido", "programado")
    nov = (50 if conocido else 100) * max(0.1, 1 - edad_h / 72)
    # urgencia
    tipo = ev.get("tipo_hecho")
    base_u = 85 if tipo == "ataque_confirmado" else 15 if tipo == "amenaza_teorica" else URGENCIA_BASE.get(ev["categoria"], 25)
    fres = 1.0 if edad_h < 1 else 0.8 if edad_h < 6 else 0.5 if edad_h < 24 else 0.2
    urg = base_u * fres
    if informe and any(h.get("horizonte") in ("inmediato", "intradia") for h in informe.get("horizontes") or ()):
        urg += 10
    # impacto
    previa = PREVIA_IMPACTO.get(tipo, PREVIA_CATEGORIA.get(ev["categoria"], 20))
    if medido:
        previa = ev.get("impacto_base") or (ev.get("relevancia_noticias") or 50)
    elif ev["categoria"] == "macro" and (ev.get("categorias") or {}).get("macro", 0) >= 45:
        previa += 10                      # decisión o dato macro de primera línea (tipos, IPC, empleo)
    usd = ev.get("usd") or 0
    previa += 20 if usd >= 1e9 else 10 if usd >= 1e8 else 0
    if ev.get("monedas") and not {"BTC", "ETH"} & set(ev["monedas"]) and ev["categoria"] not in ("macro", "sistemico"):
        previa *= 0.8
    if informe and informe.get("activos"):
        ia_imp = max(INTENSIDAD.get(a.get("intensidad"), 0) for a in informe["activos"])
        imp = (previa + ia_imp) / 2
    elif lite:
        ia_imp = max(IMPORTANCIA_LITE.get(lite.get("importancia"), 0),
                     MAGNITUD_LITE.get((lite.get("impacto") or {}).get("magnitud"), 0))
        imp = (previa + ia_imp) / 2
    else:
        imp = previa
    if v["desmentido"]:
        imp *= 0.5
    # confianza del análisis
    conf_txt = (informe or {}).get("confianza") or (lite or {}).get("confianza")
    conf = CONFIANZA.get(conf_txt, 0) * math.sqrt(max(0, cred) / 100) if (informe or lite) else 0
    # riesgo sistémico
    texto = normal(" ".join(f.get("titulo") or "" for f in ev.get("fuentes") or ()))
    sis = min(100, (ev.get("categorias") or {}).get("sistemico", 0) * 1.3)
    if re.search(r"withdrawals? (halted|paused|suspended|frozen)|(halts?|pauses?|suspends?) withdrawals?|"
                 r"retiradas? (suspendid|congelad|pausad)|insolven|bankrupt|quiebra", texto):
        sis = max(sis, 85)
    if re.search(r"contagion|contagio|bank run", texto):
        sis = max(sis, 80)
    if ev.get("origen") == "stablecoin":
        d = abs((ev.get("depeg") or {}).get("desvio_pct") or 0)
        sis = max(sis, 90 if d >= 3 else 70 if d >= 1 else 45)
    if re.search(r"hack|exploit|drained|stolen|robad|hackeo", texto):
        sis = max(sis, 70 if usd >= 1e8 else 50 if usd >= 2e7 else sis)
    if v["desmentido"]:
        sis *= 0.4
    p = {"relevancia": _clamp(rel), "credibilidad": _clamp(cred), "novedad": _clamp(nov), "urgencia": _clamp(urg),
         "impacto": _clamp(imp), "confianza": _clamp(conf), "sistemico": _clamp(sis)}
    return p, v


def decidir_estado(ev, v, informe, ahora):
    """Estado del acontecimiento con reglas fijas (ESTADOS). Devuelve (estado, motivo)."""
    if v["desmentido"]:
        return "desmentido", "una fuente de nivel 1-2 o el análisis lo desmienten"
    if ahora - (ev.get("actualizado_ts") or ahora) > RESUELTO_TRAS_H * 3600:
        return "resuelto", f"sin novedades en {RESUELTO_TRAS_H} h"
    medido = ev.get("origen") in ("anomalia", "stablecoin")
    confirmado = medido or v["oficial"] or (v["independientes"] >= 2 and not v["todas_rumor"]) or \
        bool(informe and informe.get("verificacion") == "confirmado" and v["nivel"] <= 2)
    if not confirmado:
        if v["todas_rumor"] or v["nivel"] >= 3 or v["sospechosa"]:
            return "en_verificacion", "solo rumores, fuentes de detección temprana o texto sospechoso"
        return "detectado", "una sola fuente, sin confirmación oficial"
    if informe:
        if (informe.get("version") or 1) > 1 and ahora - (informe.get("ts") or 0) < 6 * 3600:
            return "actualizado", f"análisis actualizado: {informe.get('motivo') or 'información nueva'}"
        return "en_seguimiento", "confirmado y con análisis: se vigila lo que dice «qué vigilar»"
    return "confirmado", ("dato medido" if medido else "fuente oficial" if v["oficial"] else
                          "dos o más fuentes independientes")


def motivo_informe(ev, p, v, informe, ahora, cfg, precios=None):
    """¿Hace falta un análisis profundo (nuevo o actualizado)? None o el motivo. Solo para acontecimientos que lo
    merecen (umbral) y con un tope de versiones por día."""
    umbral = float((cfg or {}).get("umbral_informe", 60))
    if ev.get("estado") in ("resuelto", "archivado"):
        return None
    if max(p["relevancia"], p["impacto"], p["sistemico"]) < umbral:
        return None
    if informe is None:
        return "primer análisis"
    if ahora - (informe.get("ts") or 0) < 2 * 3600:
        return None
    versiones_hoy = sum(1 for x in ev.get("versiones_ts") or () if x > ahora - 86400)
    if versiones_hoy >= int((cfg or {}).get("versiones_dia", 2)):
        return None
    if p["impacto"] < 60 and p["sistemico"] < 60:
        return None                        # solo se reanaliza lo alto o crítico
    ultima = informe.get("ts") or 0
    nuevas = [f for f in ev.get("fuentes") or () if (f.get("vista_ts") or 0) > ultima]
    if any((f.get("nivel") or 3) == 1 for f in nuevas):
        return "nueva fuente oficial"
    if v["desmentido"] and informe.get("verificacion") != "desmentido":
        return "desmentido"
    if ev.get("estado") == "confirmado" and informe.get("verificacion") in ("no_confirmado", "parcial"):
        return "confirmación"
    n_antes = informe.get("n_fuentes") or 1
    if len(ev.get("fuentes") or ()) >= max(2 * n_antes, n_antes + 3):
        return "muchas fuentes nuevas"
    if precios is not None and informe.get("precios"):
        for m, p0 in list(informe["precios"].items())[:2]:
            p1 = precios.precio(m, ahora)
            if p0 and p1 and abs(p1 / p0 - 1) >= (0.05 if m in ("BTC", "ETH") else 0.10):
                return f"el precio de {m} se ha movido {(p1 / p0 - 1) * 100:+.1f} %"
    if any((r.get("ts") or 0) > ultima for r in ev.get("relacionados") or ()):
        return "anomalía de mercado relacionada"
    return None


# ------------------------------------------------------------------ alertas
def _firma_alerta(ev):
    return f"{ev['estado']}|{ev['nivel_impacto']}|{ev['verificacion']['nivel']}"


ORDEN_NIVEL = {"irrelevante": 0, "bajo": 1, "moderado": 2, "alto": 3, "critico": 4}


def _cambio_material(firma_antes, firma):
    """Dentro del enfriamiento solo se vuelve a avisar si: pasa a confirmado o desmentido, sube el nivel de impacto o
    aparece una fuente oficial (nivel 1)."""
    try:
        e0, n0, f0 = str(firma_antes).split("|")
        e1, n1, f1 = str(firma).split("|")
    except ValueError:
        return True
    return (e1 != e0 and e1 in ("confirmado", "desmentido")) or ORDEN_NIVEL.get(n1, 0) > ORDEN_NIVEL.get(n0, 0) or \
        (f1 == "1" and f0 != "1")


def alertas_de(eventos, previas, ahora, cfg=None):
    """Alertas nuevas. Un acontecimiento da UNA alerta (no una por medio); vuelve a avisar solo si cambia algo material
    (estado, nivel de impacto o llega una fuente oficial) y pasado el enfriamiento. Por encima del tope por hora, las
    sobrantes se agrupan en un único resumen. previas: {id: {"ts", "firma"}} (se actualiza)."""
    cfg = dict(cfg or {})
    if not cfg.get("activas", True):
        return []
    imp_min = float(cfg.get("impacto_min", 80))
    sis_min = float(cfg.get("sistemico_min", 70))
    cred_min = float(cfg.get("credibilidad_min", 50))
    enfriar = float(cfg.get("enfriamiento_h", 6)) * 3600
    tope = int(cfg.get("max_por_hora", 6))
    candidatas = []
    for ev in eventos.values():
        p = ev.get("puntuaciones") or {}
        if ev.get("estado") in ("resuelto", "archivado"):
            continue
        grave = (p.get("impacto", 0) >= imp_min or p.get("sistemico", 0) >= sis_min) and p.get("credibilidad", 0) >= cred_min
        if (ev.get("verificacion") or {}).get("solo_sospechosas") and ev.get("origen") not in ("anomalia", "stablecoin"):
            grave = False          # F3-03 (A3-I-006): un texto con instrucciones no da alertas por sí solo
        desmentida = ev.get("estado") == "desmentido" and ev["id"] in previas
        if not grave and not desmentida:
            continue
        firma = _firma_alerta(ev)
        antes = previas.get(ev["id"])
        if antes and antes.get("firma") == firma:
            continue
        if antes and ahora - (antes.get("ts") or 0) < enfriar and not _cambio_material(antes.get("firma"), firma):
            continue
        candidatas.append((p.get("sistemico", 0) + p.get("impacto", 0), ev, "actualización" if antes else "nueva", firma))
    candidatas.sort(key=lambda x: -x[0])
    ultima_hora = sum(1 for x in previas.values() if ahora - (x.get("ts") or 0) < 3600 and not x.get("resumen"))
    hueco = max(0, tope - ultima_hora)
    out = []
    for _, ev, clase, firma in candidatas[:hueco]:
        p = ev["puntuaciones"]
        out.append({"ts": ahora, "evento": ev["id"], "clase": clase, "nivel": ev["nivel_impacto"],
                    "estado": ev["estado"], "categoria": ev["categoria"], "monedas": ev.get("monedas")[:4],
                    "titulo": ev.get("titulo_es") or ev.get("titulo"), "impacto": p["impacto"],
                    "sistemico": p["sistemico"], "credibilidad": p["credibilidad"],
                    "fuentes": len(ev.get("fuentes") or ())})
        previas[ev["id"]] = {"ts": ahora, "firma": firma}
    resto = candidatas[hueco:]
    if resto:
        out.append({"ts": ahora, "evento": None, "clase": "resumen", "nivel": "agrupado",
                    "titulo": f"{len(resto)} acontecimientos más de impacto alto en la última hora (tope de alertas)",
                    "eventos": [ev["id"] for _, ev, _, _ in resto[:10]]})
        for _, ev, _, firma in resto:
            previas[ev["id"]] = {"ts": ahora, "firma": firma, "resumen": True}
    return out


def enviar_telegram(raiz, alertas):
    """Opcional (noticias.inteligencia.alertas.telegram, apagado por defecto): manda las alertas por Telegram con
    TELEGRAM_TOKEN y TELEGRAM_CHAT_ID de .env. Los valores nunca se guardan ni se escriben."""
    if not alertas:
        return 0
    try:
        from dotenv import dotenv_values
        env = dotenv_values(os.path.join(raiz, ".env"))
    except Exception:  # noqa: BLE001
        env = {}
    bot, chat = (env.get("TELEGRAM_TOKEN") or "").strip(), (env.get("TELEGRAM_CHAT_ID") or "").strip()
    if not bot or not chat:
        return 0
    import requests
    n = 0
    for a in alertas:
        texto = (f"🛰 Noticias · {a.get('clase')} · {a.get('nivel')}\n{a.get('titulo')}\n"
                 f"Impacto {a.get('impacto', '—')} · sistémico {a.get('sistemico', '—')} · "
                 f"credibilidad {a.get('credibilidad', '—')}. Solo informa: no decide operaciones.")
        try:
            requests.post(f"https://api.telegram.org/bot{bot}/sendMessage", timeout=15,
                          json={"chat_id": chat, "text": texto[:3500], "disable_web_page_preview": True})
            n += 1
        except Exception:  # noqa: BLE001
            break
    return n


# ------------------------------------------------------------------ contexto de mercado de un acontecimiento
def _var(p, p0):
    return round((p / p0 - 1) * 100, 2) if p and p0 else None


def contexto_moneda(m, precios, datos, ahora, desde=None):
    """Datos públicos de mercado de una moneda en `ahora` (nunca posteriores): precio, variaciones, posición en el rango
    de 30 días, funding por hora e interés abierto (datos_mercado). desde: publicación del acontecimiento."""
    p = precios.precio(m, ahora)
    if not p:
        return None
    fila = {"precio": p, "cambio_1h_pct": _var(p, precios.precio(m, ahora - 3600)),
            "cambio_24h_pct": _var(p, precios.precio(m, ahora - 86400, preferir_minuto=False)),
            "cambio_7d_pct": _var(p, precios.precio(m, ahora - 7 * 86400, preferir_minuto=False)),
            "cambio_30d_pct": _var(p, precios.precio(m, ahora - 30 * 86400, preferir_minuto=False))}
    muestras = [x for x in (precios.precio(m, ahora - h * 3600, preferir_minuto=False) for h in range(0, 721, 12)) if x]
    if len(muestras) >= 10:
        lo, hi = min(muestras + [p]), max(muestras + [p])
        fila["rango_30d_pct"] = round((p - lo) / (hi - lo) * 100) if hi > lo else None
        fila["minimo_30d"], fila["maximo_30d"] = lo, hi
    if desde and desde < ahora:
        p0 = precios.precio(m, desde)
        fila["precio_al_publicarse"] = p0
        fila["cambio_desde_publicacion_pct"] = _var(p, p0)
        fila["cambio_1h_antes_de_publicar_pct"] = _var(p0, precios.precio(m, desde - 3600))
    if datos is not None:
        c = datos.ctx(m, ahora) or datos.ctx(f"k{m}", ahora)
        c0 = datos.ctx(m, ahora - 86400) or datos.ctx(f"k{m}", ahora - 86400)
        try:
            if c:
                fila["funding_h_pct"] = round(float(c[2]) * 100, 4)
                fila["interes_abierto_musd"] = round(float(c[0]) / 1e6, 1)
            if c and c0 and float(c0[0]):
                fila["interes_abierto_24h_pct"] = round((float(c[0]) / float(c0[0]) - 1) * 100, 1)
        except (TypeError, ValueError, IndexError):
            pass
    return fila


def reaccion(ev, precios, ahora):
    """Lo que hizo el precio alrededor de la primera publicación: 1 h antes y 15 min, 1 h, 4 h y 24 h después (solo lo ya
    ocurrido). Coincidencia en el tiempo, no causa."""
    t = ev.get("primera_publicacion_ts")
    if not t or t > ahora:
        return None
    monedas = (ev.get("monedas") or [])[:3] or ["BTC"]
    out = {}
    for m in monedas:
        p0 = precios.precio(m, t)
        if not p0:
            continue
        fila = {"antes_1h": _var(p0, precios.precio(m, t - 3600))}
        for k, dt in (("despues_15m", 900), ("despues_1h", 3600), ("despues_4h", 14400), ("despues_24h", 86400)):
            fila[k] = _var(precios.precio(m, t + dt), p0) if t + dt <= ahora else None
        out[m] = fila
    return out or None


def tendencia_btc(raiz, ahora):
    """BTC frente a su media exponencial de 200 velas de 4 h (velas archivadas, sin red). None si no hay datos."""
    try:
        import archivo
        velas = [v for v in archivo.leer_velas(os.path.join(raiz, "datos_archivo"), "BTC", "4h")
                 if v.get("c") is not None and int(v["t"]) / 1000 + 14400 <= ahora]
    except Exception:  # noqa: BLE001
        return None
    if len(velas) < 200:
        return None
    k, ema = 2 / 201, None
    for v in velas:
        c = float(v["c"])
        ema = c if ema is None else ema + k * (c - ema)
    c = float(velas[-1]["c"])
    return {"precio": c, "ema200_4h": round(ema, 2), "por_encima": c > ema}


# ------------------------------------------------------------------ contexto de riesgo (SOMBRA) y conflictos
def _direccion_evento(ev, informe, lite):
    """{moneda: dirección} según el análisis profundo o, si no hay, el ligero (sesgo para sus monedas)."""
    out = {}
    if informe:
        for a in informe.get("activos") or ():
            out[a["ticker"]] = a.get("direccion")
    elif lite and lite.get("sesgo") in ("alcista", "bajista", "mixto", "neutral"):
        for m in (lite.get("monedas") or ev.get("monedas") or [])[:4]:
            out[m] = lite["sesgo"]
    return out


PESO_MAX_RIESGO = 0.8          # peso de un acontecimiento con impacto 100, credibilidad 100 y menos de 6 h
PONDERACION_RIESGO = (0.6, 0.25, 0.15)   # los 3 de más peso: uno máximo solo = 60 («alto»), tres máximos = 100
FORMULA_RIESGO = ("0,6 × el de más peso + 0,25 × el segundo + 0,15 × el tercero (los demás no suman); peso = 0,8 × (máx(impacto, sistémico)/100)² × "
                  "credibilidad/100 × frescura (1 / 0,7 / 0,4 / 0,1 según edad < 6 h / 24 h / 72 h / más); 100 = tres "
                  "acontecimientos máximos a la vez.")


def nivel_verificado(valor, v, medido=False):
    """F3-02 (A3-I-005): «crítico» exige verificación (2 fuentes independientes, 1 oficial o un dato medido); sin
    ella, como mucho «alto». La puntuación sola no basta para el nivel más alto (ni para su alerta)."""
    nivel = nivel_impacto(valor)
    v = v or {}
    # F3-03 (A3-I-006): solo cuentan las fuentes sin texto sospechoso (si la verificación lo trae).
    oficial = v.get("oficial_limpia", v.get("oficial"))
    indep = v.get("independientes_limpias", v.get("independientes", 0))
    if nivel == "critico" and not (medido or oficial or indep >= 2):
        return "alto"
    return nivel


def contexto_riesgo(eventos, ahora, posiciones=(), proximos=(), mercado=None):
    """Lo que vería el «cerebro» si algún día usara las noticias. HOY NO LO USA NADIE: es una propuesta en sombra."""
    activos = [e for e in eventos.values() if e.get("estado") not in ("resuelto", "archivado", "desmentido")]
    pesos = []
    for e in activos:
        p = e.get("puntuaciones") or {}
        edad_h = (ahora - (e.get("primera_publicacion_ts") or ahora)) / 3600
        fres = 1 if edad_h < 6 else 0.7 if edad_h < 24 else 0.4 if edad_h < 72 else 0.1
        w = 0.8 * (max(p.get("impacto", 0), p.get("sistemico", 0)) / 100) ** 2 * p.get("credibilidad", 0) / 100 * fres
        if w > 0.05:
            pesos.append(w)
    pesos.sort(reverse=True)
    # F3-02 (A3-I-005): antes 1 - ∏(1 - w) de los 10 mayores, que con muchos moderados llegaba a «alto» sin ningún
    # crítico. Ahora una media ponderada de los 3 mayores frente al peso máximo: muchos medianos no suman uno grande.
    riesgo = _clamp(100 * sum(w * k for w, k in zip(pesos[:3], PONDERACION_RIESGO)) / PESO_MAX_RIESGO)
    por_moneda = {}
    for e in activos:
        p = e.get("puntuaciones") or {}
        if p.get("impacto", 0) < 40:
            continue
        for m, d in (e.get("direcciones") or {}).items():
            x = por_moneda.setdefault(m, {"moneda": m, "acontecimientos": 0, "impacto_max": 0, "alcistas": 0,
                                          "bajistas": 0})
            x["acontecimientos"] += 1
            x["impacto_max"] = max(x["impacto_max"], p.get("impacto", 0))
            x["alcistas"] += d == "alcista"
            x["bajistas"] += d == "bajista"
    criticos = [e["id"] for e in activos if e.get("nivel_impacto") == "critico"]
    propuestas = []
    if riesgo >= 70:
        propuestas.append("Riesgo informativo muy alto: revisar exposición y no abrir posiciones grandes hasta que se "
                          "aclare (PROPUESTA, no aplicada).")
    for e in activos:
        p = e.get("puntuaciones") or {}
        if p.get("sistemico", 0) >= 70 and p.get("credibilidad", 0) >= 50:
            propuestas.append(f"Riesgo sistémico en {', '.join(e.get('monedas')[:3]) or 'el mercado'}: "
                              f"«{(e.get('titulo_es') or e.get('titulo') or '')[:90]}» (PROPUESTA, no aplicada).")
    conflictos = []
    for pos in posiciones or ():
        m, lado = str(pos.get("moneda") or ""), str(pos.get("lado") or "").lower()
        m = m[1:] if m.startswith("k") and m[1:].isupper() else m
        for e in activos:
            p = e.get("puntuaciones") or {}
            d = (e.get("direcciones") or {}).get(m)
            if p.get("impacto", 0) < 60 or p.get("credibilidad", 0) < 50 or d not in ("alcista", "bajista"):
                continue
            largo = lado in ("largo", "long", "buy", "compra", "b")
            if (largo and d == "bajista") or (not largo and d == "alcista"):
                conflictos.append({"moneda": m, "lado": "largo" if largo else "corto", "evento": e["id"],
                                   "direccion": d, "impacto": p.get("impacto"),
                                   "titulo": (e.get("titulo_es") or e.get("titulo") or "")[:160]})
    return {"ts": ahora, "modo": "sombra", "riesgo_informativo": riesgo, "calibrado": False,
            "formula": FORMULA_RIESGO,
            "nivel": nivel_impacto(riesgo), "activos": len(activos), "criticos": criticos,
            "monedas": sorted(por_moneda.values(), key=lambda x: (-x["impacto_max"], -x["acontecimientos"]))[:12],
            "proximos": list(proximos)[:6], "mercado": mercado, "propuestas": propuestas[:6], "conflictos": conflictos,
            "nota": "Modo observación: nada de esto se aplica. Ninguna noticia, puntuación ni respuesta de la IA abre, "
                    "cierra o cambia una operación. Integrarlo exigiría backtesting, simulado, fuera de muestra, "
                    "comparación con el bot sin noticias y la aprobación expresa de Roberto."}


# ------------------------------------------------------------------ predicciones (congeladas al analizar)
def prediccion(ev, informe, precios):
    """Lo que dijo el análisis en su momento, con el precio CONOCIDO entonces (precio ≤ ts del análisis)."""
    ts = informe.get("ts")
    activos = [{"ticker": a["ticker"], "direccion": a.get("direccion"), "intensidad": a.get("intensidad"),
                "relacion": a.get("relacion")} for a in informe.get("activos") or ()]
    precios_ref = {}
    for a in activos + [{"ticker": "BTC"}]:
        if a["ticker"] not in precios_ref:
            p = precios.precio(a["ticker"], ts)
            if p:
                precios_ref[a["ticker"]] = p
    fs = ev.get("fuentes") or []
    principal = min(fs, key=lambda f: ((f.get("nivel") or 3), f.get("publicada_ts") or 0)) if fs else {}
    p = ev.get("puntuaciones") or {}
    return {"evento": ev["id"], "version": informe.get("version") or 1, "ts_analisis": ts,
            "ts_publicacion": ev.get("primera_publicacion_ts"), "ts_deteccion": ev.get("deteccion_ts"),
            "categoria": ev.get("categoria"), "origen": ev.get("origen"), "fuente_principal": principal.get("fuente"),
            "nivel_fuente": principal.get("nivel"), "fuentes": [f.get("fuente") for f in fs][:10],
            "impacto": p.get("impacto"), "nivel_impacto": ev.get("nivel_impacto"), "confianza": informe.get("confianza"),
            "credibilidad": p.get("credibilidad"), "activos": activos,
            "horizontes": [h.get("horizonte") for h in informe.get("horizontes") or ()],
            "precios": precios_ref, "unidades": informe.get("unidades"), "modelo": informe.get("modelo")}


# ------------------------------------------------------------------ una pasada
def _transicion(raiz, ev, estado, motivo, ahora, cambios):
    if ev.get("estado") == estado:
        return
    ev["historial"].append({"ts": ahora, "estado": estado, "motivo": motivo})
    ev["historial"] = ev["historial"][-MAX_HISTORIAL:]
    cambios.append({"ts": ahora, "evento": ev["id"], "de": ev.get("estado"), "a": estado, "motivo": motivo})
    ev["estado"] = estado


def procesar(raiz, ahora=None, cfg=None, precios_h=None, datos=None, seguidas=(), posiciones=(), get=None, red=True,
             analisis=None, informes=None):
    """Una pasada completa (sin IA). Devuelve {"relevantes": ids de noticias para la IA ligera, "pide_informe": [ids de
    acontecimientos por prioridad], ...}. analisis/informes: lo que ya guardó noticias_ia (si None, se lee)."""
    ahora = time.time() if ahora is None else ahora
    cfg = dict(cfg or {})
    if analisis is None or informes is None:
        import noticias_ia
        est_ia = noticias_ia.leer_estado(raiz)
        analisis = est_ia.get("analisis") or {} if analisis is None else analisis
        informes = est_ia.get("informes") or {} if informes is None else informes
    est = leer_json(raiz, ESTADO, {})
    eventos = est.get("eventos") if isinstance(est.get("eventos"), dict) else {}
    lista = [n for n in (noticias.leer_estado(raiz).get("noticias") or []) if isinstance(n, dict) and n.get("id")]
    clasif = {n["id"]: clasificar(n, seguidas) for n in lista}
    precios = Precios(precios_h, datos)
    cambios = []
    agrupar(eventos, lista, clasif, ahora, analisis)
    fusionar(eventos, ahora, analisis)
    # anomalías medidas
    nuevas_anom = []
    if datos is not None and cfg.get("anomalias", {}).get("activas", True):
        for a in anomalias(datos, ahora, cfg.get("anomalias")):
            if a["clave"] in eventos:
                ev = eventos[a["clave"]]
                nuevo = evento_anomalia(a, ahora)
                ev["anomalia"], ev["actualizado_ts"] = a, ahora
                ev["titulo"] = ev["titulo_es"] = nuevo["titulo"]
                ev["impacto_base"] = max(ev.get("impacto_base") or 0, nuevo["impacto_base"])
                ev["relevancia_noticias"] = max(ev.get("relevancia_noticias") or 0, nuevo["relevancia_noticias"])
            else:
                eventos[a["clave"]] = evento_anomalia(a, ahora)
                nuevas_anom.append(eventos[a["clave"]])
    # stablecoins
    sc_cfg = dict(cfg.get("stablecoins") or {})
    sc = est.get("stablecoins") or {}
    if red and sc_cfg.get("activa", True) and ahora - (sc.get("ts") or 0) >= float(sc_cfg.get("cada_min", 15)) * 60 - 30:
        try:
            filas = stablecoins_de(descargar_stablecoins(get), float(sc_cfg.get("circulante_min_musd", 500)) * 1e6)
            sc = {"ts": ahora, "estado": "ok", "filas": filas}
        except Exception as e:  # noqa: BLE001
            sc = {"ts": ahora, "estado": "error", "error": f"{type(e).__name__}: {str(e)[:120]}",
                  "filas": sc.get("filas") or [], "ultimo_ok_ts": sc.get("ultimo_ok_ts") if sc.get("estado") != "ok"
                  else sc.get("ts")}
    if sc.get("estado") == "ok" and sc.get("ts") == ahora:
        for s in sc.get("filas") or ():
            dp = evento_depeg(s, ahora, float(sc_cfg.get("desvio_aviso_pct", 0.5)))
            if dp is None:
                continue
            if dp["id"] in eventos:
                ev = eventos[dp["id"]]
                ev["depeg"], ev["actualizado_ts"], ev["titulo"], ev["titulo_es"] = dp["depeg"], ahora, dp["titulo"], dp["titulo"]
            else:
                eventos[dp["id"]] = dp
    # coincidencias en el tiempo entre anomalías y noticias
    for a in nuevas_anom:
        t = a["primera_publicacion_ts"]
        m = a["monedas"][0]
        for ev in eventos.values():
            if ev.get("origen") != "noticias":
                continue
            tp = ev.get("primera_publicacion_ts") or 0
            general = ev.get("categoria") in ("macro", "sistemico", "regulacion") and m in ("BTC", "ETH")
            if t - 6 * 3600 <= tp <= t + 3600 and (m in (ev.get("monedas") or ()) or general):
                ev.setdefault("relacionados", []).append({"id": a["id"], "ts": t, "titulo": a["titulo"], "tipo": "anomalia"})
                a.setdefault("relacionados", []).append({"id": ev["id"], "ts": tp, "titulo": ev.get("titulo"),
                                                         "tipo": "noticia"})
    # calendario
    try:
        import calendario_macro
        citas = calendario_macro.cargar()
    except Exception:  # noqa: BLE001
        citas = []
    # puntuar, estado, informe
    pide = []
    nuevas_pred = []
    registradas = set(est.get("predicciones_registradas") or [])
    for ev in list(eventos.values()):
        lite = ia_ligera(ev, analisis)
        inf = ultimo_informe(ev["id"], informes)
        cita = cita_cercana(ev.get("primera_publicacion_ts") or ahora, citas) if ev.get("categoria") == "macro" else None
        ev["programado"] = cita
        p, v = puntuar(ev, ahora, lite, inf, cita)
        nivel = nivel_verificado(p["impacto"], v, ev.get("origen") in ("anomalia", "stablecoin"))
        if ev.get("nivel_impacto") and ev["nivel_impacto"] != nivel:
            cambios.append({"ts": ahora, "evento": ev["id"], "nivel_de": ev["nivel_impacto"], "nivel_a": nivel})
        ev["puntuaciones"], ev["verificacion"], ev["nivel_impacto"] = p, v, nivel
        estado, motivo = decidir_estado(ev, v, inf, ahora)
        _transicion(raiz, ev, estado, motivo, ahora, cambios)
        if inf:
            ev["titulo_es"] = inf.get("titulo_es") or ev.get("titulo_es")
            ev["resumen_es"] = inf.get("resumen_es")
            ev["informe_version"] = inf.get("version") or 1
            ev["ultimo_informe_ts"] = inf.get("ts")
            ev["versiones_ts"] = [x.get("ts") for x in (informes.get(ev["id"]) or [])][-10:]
        elif lite and ev.get("origen") == "noticias":
            ev["titulo_es"] = lite.get("titulo_es")
            ev["resumen_es"] = lite.get("resumen_es")
        ev["direcciones"] = _direccion_evento(ev, inf, lite)
        ev["horizonte"] = ((inf or {}).get("horizontes") or [{}])[0].get("horizonte") if inf else \
            {"horas": "intradia", "dias": "corto", "semanas": "medio", "largo": "largo"}.get(
                ((lite or {}).get("impacto") or {}).get("plazo"))
        ev["reaccion"] = reaccion(ev, precios, ahora)
        m = motivo_informe(ev, p, v, inf, ahora, cfg, precios)
        ev["pide_informe"] = m
        if m:
            pide.append((max(p["impacto"], p["sistemico"]) + p["urgencia"] / 2, ev["id"]))
        for x in informes.get(ev["id"]) or ():
            clave = f"{ev['id']}#{x.get('version') or 1}"
            if clave not in registradas and x.get("ts"):
                nuevas_pred.append(prediccion(ev, x, precios))
                registradas.add(clave)
    # archivo
    archivar = [e for e in eventos.values() if ahora - (e.get("actualizado_ts") or ahora) > ARCHIVAR_TRAS_D * 86400]
    resueltos = sorted((e for e in eventos.values() if e.get("estado") == "resuelto" and e not in archivar),
                       key=lambda e: e.get("actualizado_ts") or 0)
    sobran = max(0, len(eventos) - len(archivar) - MAX_ACTIVOS)
    archivar += resueltos[:sobran]
    for e in archivar:
        _transicion(raiz, e, "archivado", "sin novedades" if e not in resueltos else "límite de activos", ahora, cambios)
        eventos.pop(e["id"], None)
    _anexar(raiz, ARCHIVO, archivar)
    _anexar(raiz, CAMBIOS, cambios)
    _anexar(raiz, PREDICCIONES, nuevas_pred)
    # alertas
    previas = {k: v for k, v in (est.get("alertas_previas") or {}).items() if ahora - (v.get("ts") or 0) < 7 * 86400}
    nuevas_alertas = alertas_de(eventos, previas, ahora, cfg.get("alertas"))
    _anexar(raiz, ALERTAS, nuevas_alertas)
    if nuevas_alertas and (cfg.get("alertas") or {}).get("telegram") and red:
        enviar_telegram(raiz, [a for a in nuevas_alertas if a.get("clase") != "resumen"])
    # contexto en sombra
    proximos = [c for c in catalizadores(ahora, 7)]
    ctx = contexto_riesgo(eventos, ahora, posiciones, proximos, tendencia_btc(raiz, ahora))
    if ctx.get("mercado") is not None:
        b = contexto_moneda("BTC", precios, None, ahora) or {}
        ctx["mercado"].update({k: b.get(k) for k in ("cambio_24h_pct", "cambio_7d_pct")})
    vistos = {k: v for k, v in (est.get("conflictos_vistos") or {}).items() if ahora - v < 7 * 86400}
    nuevos_conf = []
    for c in ctx["conflictos"]:
        k = f"{c['moneda']}|{c['lado']}|{c['evento']}"
        if k not in vistos:
            vistos[k] = ahora
            nuevos_conf.append(dict(c, ts=ahora, modo="sombra"))
    _anexar(raiz, CONFLICTOS, nuevos_conf)
    _guardar(raiz, CONTEXTO, ctx)
    ids_lista = {n["id"] for n in lista}
    umbral_ia = float(cfg.get("umbral_ia", 30))
    # Lo que parece dar órdenes a una IA no va a la lectura rápida (en el análisis profundo va marcado «sospechosa»).
    relevantes = {i for i, c in clasif.items() if c["relevancia"] >= umbral_ia and not c["ruido"] and not c["sospechosa"]}
    pide.sort(reverse=True)
    _guardar(raiz, ESTADO, {"version": VERSION, "ts": ahora, "eventos": eventos,
                            "clasificacion": {i: c for i, c in clasif.items() if i in ids_lista},
                            "alertas_previas": previas, "stablecoins": sc, "conflictos_vistos": vistos,
                            "predicciones_registradas": sorted(registradas)[-5000:]})
    return {"eventos": len(eventos), "relevantes": relevantes, "pide_informe": [i for _, i in pide],
            "alertas": len(nuevas_alertas), "cambios": len(cambios), "archivados": len(archivar)}


def para_informe(raiz, ev_id, ahora=None, precios_h=None, datos=None, max_fuentes=6):
    """Lo que la IA necesita para el análisis profundo de un acontecimiento, SOLO con datos disponibles en `ahora`:
    fuentes (F1..Fn: medio, nivel, fecha, titular y resumen públicos), clasificación determinista, verificación,
    calendario, anomalías relacionadas y contexto de mercado. None si no existe."""
    ahora = time.time() if ahora is None else ahora
    est = leer_json(raiz, ESTADO, {})
    ev = (est.get("eventos") or {}).get(ev_id)
    if not ev:
        return None
    textos = {n["id"]: n for n in (noticias.leer_estado(raiz).get("noticias") or []) if isinstance(n, dict) and n.get("id")}
    fs = sorted(ev.get("fuentes") or (), key=lambda f: ((f.get("nivel") or 3), f.get("publicada_ts") or 0))[:max_fuentes]
    fuentes = []
    for i, f in enumerate(fs, 1):
        n = textos.get(f["id"]) or {}
        if (f.get("publicada_ts") or 0) > ahora:
            continue
        fuentes.append({"ref": f"F{i}", "id": f["id"], "medio": f.get("fuente_nombre"), "nivel": f.get("nivel"),
                        "fecha_utc": datetime.fromtimestamp(f["publicada_ts"], tz=timezone.utc).strftime("%Y-%m-%d %H:%M")
                        if f.get("publicada_ts") else None,
                        "titular": f.get("titulo"), "resumen": (n.get("resumen") or "")[:450],
                        "sospechosa": bool(f.get("sospechosa")), "enlace": f.get("enlace")})
    precios = Precios(precios_h, datos)
    monedas = list(dict.fromkeys((ev.get("monedas") or [])[:5] + ["BTC"]))
    mercado = {}
    for m in monedas:
        c = contexto_moneda(m, precios, datos, ahora, ev.get("primera_publicacion_ts"))
        if c:
            mercado[m] = c
    extra = {"categoria": CATEGORIAS.get(ev.get("categoria")), "tipo_hecho_detectado": ev.get("tipo_hecho"),
             "verificacion": ev.get("verificacion"), "estado": ev.get("estado"),
             "transferencia_a_exchange": bool(ev.get("transferencia_exchange")),
             "cifra_usd": ev.get("usd"), "programado": ev.get("programado"),
             "consenso": "no disponible: el bot no tiene una fuente gratuita fiable de previsiones del mercado",
             "relacionados": [r.get("titulo") for r in (ev.get("relacionados") or [])][:4],
             "lectura_dato": ev.get("lectura"), "anomalia": ev.get("anomalia"), "depeg": ev.get("depeg")}
    return {"evento": {"id": ev["id"], "origen": ev.get("origen"), "titulo": ev.get("titulo"),
                       "n_fuentes": len(ev.get("fuentes") or ()), "motivo": ev.get("pide_informe")},
            "fuentes": fuentes, "mercado": mercado, "extra": extra}


# ------------------------------------------------------------------ evaluación retrospectiva
HORIZONTE_PREVISTO = {"inmediato": "15m", "intradia": "4h", "corto": "72h", "medio": "30d"}


def _ic_pct(valores, dias):
    r = vd.ic_por_bloques(valores, dias, nivel=0.90)
    return [round(r["inferior"] * 100, 2), round(r["superior"] * 100, 2)] if r and r["inferior"] is not None else None


def _resumen(filas):
    """F2-03 (A3-I-004): los casos del mismo día (y del mismo acontecimiento) no son independientes. La unidad es el día
    UTC del análisis: IC por bloques de días y «concluyente» solo con MIN_CASOS días distintos."""
    n = len(filas)
    if not n:
        return {"n": 0, "dias": 0, "concluyente": False}
    ac = sum(1 for f in filas if f["favor"] > 0)
    dias = [f.get("dia") for f in filas]
    n_dias = len({d for d in dias if d is not None})
    acierto = [1.0 if f["favor"] > 0 else 0.0 for f in filas]
    frente = [(1.0 if f["favor"] > 0 else 0.0) - (1.0 if f["ret"] > 0 else 0.0) for f in filas]
    out = {"n": n, "dias": n_dias, "acontecimientos": len({f.get("evento") for f in filas if f.get("evento")}),
           "acierto_pct": round(ac / n * 100, 1),
           "siempre_alcista_pct": round(sum(1 for f in filas if f["ret"] > 0) / n * 100, 1),
           "mov_favor_pct": round(statistics.mean(f["favor"] for f in filas) * 100, 3),
           "ic_acierto_pct": _ic_pct(acierto, dias),
           "frente_siempre_alcista_pp": round(sum(frente) / n * 100, 1),
           "ic_frente_siempre_alcista_pp": _ic_pct(frente, dias),
           "ic_mov_favor_pct": _ic_pct([f["favor"] for f in filas], dias),
           "ic_unidad": "día UTC del análisis", "concluyente": n_dias >= MIN_CASOS}
    aj = [f["ajustado"] for f in filas if f.get("ajustado") is not None]
    if aj:
        out["mov_favor_ajustado_pct"] = round(statistics.mean(aj) * 100, 3)
    return out


def _tipica_24h(m, precios, ts, cache):
    """Mediana de |variación de 24 h| de la moneda en los 30 días ANTERIORES a ts (referencia de «movimiento normal»)."""
    k = (m, int(ts // 86400))
    if k not in cache:
        xs = []
        for d in range(1, 31):
            a, b = precios.precio(m, ts - (d + 1) * 86400, False), precios.precio(m, ts - d * 86400, False)
            if a and b:
                xs.append(abs(b / a - 1))
        cache[k] = statistics.median(xs) if len(xs) >= 10 else None
    return cache[k]


def evaluar(raiz, precios_h=None, datos=None, ahora=None, unidades_dias=None):
    """¿Sirven los análisis? Compara cada predicción congelada con lo que pasó DESPUÉS (precios posteriores al análisis,
    nunca anteriores ni recalculados). Con menos de MIN_CASOS casos nada es concluyente. Lo que el mercado hizo después
    no prueba que la noticia lo causara."""
    ahora = time.time() if ahora is None else ahora
    precios = Precios(precios_h, datos)
    preds = _leer_jsonl(_ruta(raiz, PREDICCIONES))
    por_h = {h: [] for h, _ in HORIZONTES_EVAL}
    en_su_h, grupos_cat, grupos_fuente, grupos_activo, conf, imp_abs = [], {}, {}, {}, {}, {}
    grupos_modelo = {}
    fp_altos, fp = 0, 0
    cache = {}
    lat_det, lat_an, lat_fuente = [], [], {}
    for pr in preds:
        ts = pr.get("ts_analisis")
        if not ts:
            continue
        if pr.get("ts_publicacion") and pr.get("ts_deteccion") and pr.get("origen") == "noticias":
            d = (pr["ts_deteccion"] - pr["ts_publicacion"]) / 60
            if 0 <= d < 7 * 1440:
                lat_det.append(d)
                lat_fuente.setdefault(pr.get("fuente_principal") or "?", []).append(d)
        if pr.get("ts_deteccion"):
            a = (ts - pr["ts_deteccion"]) / 60
            if 0 <= a < 7 * 1440:
                lat_an.append(a)
        btc0 = (pr.get("precios") or {}).get("BTC")
        for act in pr.get("activos") or ():
            m, d = act.get("ticker"), act.get("direccion")
            p0 = (pr.get("precios") or {}).get(m)
            if not p0:
                continue
            for h, seg in HORIZONTES_EVAL:
                if ts + seg > ahora:
                    continue
                p1 = precios.precio(m, ts + seg, preferir_minuto=seg <= 14400)
                if not p1 or (seg < 3600 and datos is None):
                    continue
                ret = p1 / p0 - 1
                if h == "24h":
                    nivel = pr.get("nivel_impacto") or "?"
                    imp_abs.setdefault(nivel, []).append((abs(ret), vd.dia_utc(ts)))
                    if nivel in ("alto", "critico"):
                        tip = _tipica_24h(m, precios, ts, cache)
                        if tip is not None:
                            fp_altos += 1
                            fp += abs(ret) < tip
                if d not in ("alcista", "bajista"):
                    continue
                favor = ret if d == "alcista" else -ret
                ajustado = None
                if m != "BTC" and btc0:
                    b1 = precios.precio("BTC", ts + seg, preferir_minuto=seg <= 14400)
                    if b1:
                        rb = b1 / btc0 - 1
                        ajustado = (ret - rb) * (1 if d == "alcista" else -1)
                fila = {"ret": ret, "favor": favor, "ajustado": ajustado, "dia": vd.dia_utc(ts), "evento": pr.get("evento")}
                por_h[h].append(fila)
                if h == "24h":
                    grupos_cat.setdefault(pr.get("categoria") or "?", []).append(fila)
                    grupos_fuente.setdefault(pr.get("fuente_principal") or "?", []).append(fila)
                    grupos_activo.setdefault(m, []).append(fila)
                    conf.setdefault(pr.get("confianza") or "?", []).append(fila)
                    grupos_modelo.setdefault(pr.get("modelo") or "sin anotar", []).append(fila)
                hp = HORIZONTE_PREVISTO.get((pr.get("horizontes") or [None])[0])
                if hp == h:
                    en_su_h.append(fila)
    # falsos negativos: movimientos extraordinarios medidos sin un acontecimiento de noticias de impacto moderado o
    # más alrededor (6 h antes a 1 h después)
    todos = list((leer_json(raiz, ESTADO, {}).get("eventos") or {}).values()) + \
        [e for e in _leer_jsonl(_ruta(raiz, ARCHIVO)) if e.get("primera_publicacion_ts", 0) > ahora - 60 * 86400]
    movs = [e for e in todos if e.get("origen") == "anomalia" and (e.get("anomalia") or {}).get("tipo") == "movimiento"]
    noticias_imp = [e for e in todos if e.get("origen") == "noticias" and
                    (e.get("puntuaciones") or {}).get("impacto", 0) >= 40]
    sin_aviso = 0
    for a in movs:
        t, m = a.get("primera_publicacion_ts") or 0, (a.get("monedas") or [""])[0]
        if not any(t - 6 * 3600 <= (e.get("primera_publicacion_ts") or 0) <= t + 3600 and
                   (m in (e.get("monedas") or ()) or (m in ("BTC", "ETH") and e.get("categoria") in
                                                      ("macro", "sistemico", "regulacion"))) for e in noticias_imp):
            sin_aviso += 1
    # coste
    informes_30 = [p for p in preds if (p.get("ts_analisis") or 0) > ahora - 30 * 86400]
    relevantes_30 = [e for e in todos if (e.get("creado_ts") or 0) > ahora - 30 * 86400 and
                     (e.get("puntuaciones") or {}).get("impacto", 0) >= 40]
    unid = sum(int(p.get("unidades") or 0) for p in informes_30)
    unid_total = sum(int(x.get("unidades") or 0) for x in (unidades_dias or []))
    mediana = lambda xs: round(statistics.median(xs), 1) if xs else None
    return {
        "ts": ahora, "predicciones": len(preds), "min_casos": MIN_CASOS,
        "por_horizonte": {h: _resumen(por_h[h]) for h, _ in HORIZONTES_EVAL},
        "en_su_horizonte": _resumen(en_su_h),
        "por_categoria": {k: _resumen(v) for k, v in grupos_cat.items()},
        "por_fuente": {k: _resumen(v) for k, v in grupos_fuente.items()},
        "por_activo": dict(sorted(((k, _resumen(v)) for k, v in grupos_activo.items()), key=lambda kv: -kv[1]["n"])[:15]),
        "calibracion_confianza": {k: _resumen(v) for k, v in conf.items()},
        "por_modelo": {k: _resumen(v) for k, v in grupos_modelo.items()},
        "calibracion_impacto": {k: {"n": len(v), "dias": len({d for _, d in v}),
                                    "mov_abs_medio_pct": round(statistics.mean(x for x, _ in v) * 100, 2),
                                    "concluyente": len({d for _, d in v}) >= MIN_CASOS} for k, v in imp_abs.items()},
        "falsos_positivos": {"altos_o_criticos": fp_altos, "sin_movimiento": fp,
                             "tasa_pct": round(fp / fp_altos * 100, 1) if fp_altos else None,
                             "criterio": "Impacto alto o crítico y, a 24 h, un movimiento menor que la mediana de los 30 "
                                         "días anteriores de esa moneda."},
        "falsos_negativos": {"movimientos": len(movs), "sin_aviso": sin_aviso,
                             "tasa_pct": round(sin_aviso / len(movs) * 100, 1) if movs else None,
                             "criterio": "Movimiento extraordinario medido (anomalía) sin ningún acontecimiento de "
                                         "noticias de impacto moderado o más de 6 h antes a 1 h después."},
        "latencia": {"deteccion_min": mediana(lat_det), "analisis_min": mediana(lat_an),
                     "por_fuente": {k: mediana(v) for k, v in lat_fuente.items()}},
        "brier": {"aplica": False, "motivo": "La IA no da probabilidades: se decidió no pedir porcentajes que no están "
                                             "calibrados. Sin probabilidades no hay puntuación de Brier."},
        "coste": {"informes_30d": len(informes_30), "unidades_informes_30d": unid,
                  "unidades_ia_30d": unid_total or None, "acontecimientos_relevantes_30d": len(relevantes_30),
                  "unidades_por_acontecimiento": round((unid_total or unid) / len(relevantes_30)) if relevantes_30 else None},
        "nota": "Precios de después del análisis (por minuto hasta 4 h si hay datos grabados; velas de 1 h después). "
                "«Siempre alcista» es la referencia: si no se supera, las direcciones no aportan. «Ajustado» descuenta lo "
                "que hizo BTC. Coincidencia en el tiempo no es causa. Los casos del mismo día no son independientes: el IC "
                "remuestrea días y nada es concluyente con menos de 30 días distintos.",
    }
