"""
Datos del laboratorio versionados (CP-A13, auditoría 26/11/2026). Solo guarda y lee: no decide nada.

La caché de descargas (datos_backtest/) borra lo que tiene más de 7 días, así que una ejecución del laboratorio no se
podía repetir con sus datos. Ahora cada ejecución guarda, comprimidos, los datos EXACTOS que usó (velas de cada moneda
e intervalo tal como quedaron tras juntar Hyperliquid, la historia externa y el archivo propio; funding; series y
funding externos del cerebro; universo) en datos_lab_versiones/<run_id>.json.gz, con su hash_datos.

Repetir:  python laboratorio.py --desde-version datos_lab_versiones/<run_id>.json.gz
Los veredictos de estrategias y del cerebro salen de estos datos (y de la semilla fija), así que se reproducen. Lo que
el laboratorio descarga APARTE (fills de ballenas, contado del carry) sigue yendo por la caché: no queda versionado.
Disco: unos 80 MB por ejecución (semanal, ~4 GB al año; medido el 29/11). Estos archivos no se borran nunca (y van en la copia de seguridad).
"""

import gzip
import json
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
CARPETA = os.path.join(AQUI, "datos_lab_versiones")
VERSION = 1


def _regs_funding(serie):
    """SerieFunding -> registros como los da Hyperliquid (la serie guarda % por hora y segundos)."""
    if serie is None:
        return None
    return [{"time": int(round(t * 1000)), "fundingRate": repr(f / 100)} for t, f in zip(serie.t, serie.f)]


def guardar(run_id, d, fin_ms, carpeta=None):
    """Guarda los datos de una ejecución. Devuelve la ruta."""
    import validacion as vd
    carpeta = carpeta or CARPETA
    os.makedirs(carpeta, exist_ok=True)
    funding = {}
    mercados = {}
    for iv, ms in d["mercados"].items():
        mercados[iv] = []
        for m in ms:
            mercados[iv].append({"moneda": m.moneda, "velas": m.ctx.v})
            if m.moneda not in funding:
                funding[m.moneda] = _regs_funding(m.funding)
    ext = d.get("externo") or {}
    doc = {"version": VERSION, "run_id": run_id, "fin_ms": fin_ms,
           "hash_datos": vd.hash_datos(d["mercados"].get("1h", []) + d["mercados"].get("4h", [])),
           "monedas": d["monedas"], "u": d["u"], "inicio_hyperliquid": d.get("inicio_hyperliquid") or {},
           "historia_externa": d.get("historia_externa") or {}, "rapido": d.get("rapido", False),
           "ampliar": d.get("ampliar", False), "mercados": mercados, "funding": funding,
           "externo": {"series": {f"{m}|{iv}": v for (m, iv), v in (ext.get("series") or {}).items()},
                       "funding": ext.get("funding") or {}}}
    ruta = os.path.join(carpeta, f"{run_id}.json.gz")
    tmp = ruta + ".tmp"
    with gzip.open(tmp, "wt", encoding="utf-8") as fh:
        json.dump(doc, fh, separators=(",", ":"))
    os.replace(tmp, ruta)
    return ruta


def cargar(ruta):
    """(d, fin_ms) como los devolvería laboratorio.preparar_datos con esos mismos datos."""
    import laboratorio as lab
    from senales import SerieFunding
    with gzip.open(ruta, "rt", encoding="utf-8") as fh:
        doc = json.load(fh)
    if doc.get("version") != VERSION:
        raise ValueError(f"versión de datos desconocida: {doc.get('version')}")
    funding = {m: (SerieFunding(regs) if regs else None) for m, regs in doc["funding"].items()}
    mercados = {iv: [lab.Mercado(x["moneda"], iv, x["velas"], funding.get(x["moneda"])) for x in lista]
                for iv, lista in doc["mercados"].items()}
    ext = doc.get("externo") or {}
    externo = {"series": {tuple(k.split("|", 1)): v for k, v in (ext.get("series") or {}).items()},
               "funding": ext.get("funding") or {}}
    d = lab.completar_datos(doc["monedas"], mercados, doc["u"], doc["inicio_hyperliquid"], doc["historia_externa"],
                            externo, doc["rapido"], doc["ampliar"])
    d["hash_datos_guardado"] = doc["hash_datos"]
    if hash_de(d) != doc["hash_datos"]:
        raise ValueError("los datos cargados no dan el mismo hash que al guardarlos")
    return d, doc["fin_ms"]


def hash_de(d):
    import validacion as vd
    return vd.hash_datos(d["mercados"].get("1h", []) + d["mercados"].get("4h", []))
