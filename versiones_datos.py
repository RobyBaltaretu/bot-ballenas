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
from array import array
import math

AQUI = os.path.dirname(os.path.abspath(__file__))
CARPETA = os.path.join(AQUI, "datos_lab_versiones")
VERSION = 1


class _SerieCompacta:
    """Campos que usan el cerebro y la comparación, sin un dict por vela o pago."""

    def __init__(self, registros, funding=False):
        self.funding = funding
        self.t = array("q")
        self.c = array("d")
        self.v = array("d") if not funding else None
        self.tb = array("d") if not funding else None
        for r in registros:
            self.t.append(int(r["time"] if funding else r["t"]))
            self.c.append(float(r["fundingRate"] if funding else r["c"]))
            if not funding:
                self.v.append(float(r.get("v") or 0))
                self.tb.append(float(r["tb"]) if r.get("tb") is not None else math.nan)

    def __len__(self):
        return len(self.t)

    def __iter__(self):
        if self.funding:
            for t, f in zip(self.t, self.c):
                yield {"time": t, "fundingRate": f}
        else:
            for t, c, v, tb in zip(self.t, self.c, self.v, self.tb):
                yield {"t": t, "c": c, "v": v, "tb": None if math.isnan(tb) else tb}


def compactar_externo(externo):
    """Suelta los diccionarios históricos tras guardarlos; conserva los rasgos usados después."""
    externo["series"] = {k: _SerieCompacta(v) for k, v in (externo.get("series") or {}).items()}
    externo["funding"] = {k: _SerieCompacta(v, funding=True)
                           for k, v in (externo.get("funding") or {}).items()}
    return externo


class _LectorJSON:
    """Lee objetos y listas JSON grandes sin descomprimir el archivo entero en RAM."""

    def __init__(self, fh):
        self.fh, self.buf, self.pos, self.fin = fh, "", 0, False
        self.decoder = json.JSONDecoder()

    def _llenar(self):
        bloque = self.fh.read(65536)
        self.buf = self.buf[self.pos:] + bloque
        self.pos = 0
        if not bloque:
            self.fin = True

    def ver(self):
        while True:
            if self.pos >= len(self.buf):
                self._llenar()
                if self.fin:
                    raise ValueError("JSON incompleto")
            while self.pos < len(self.buf) and self.buf[self.pos].isspace():
                self.pos += 1
            if self.pos < len(self.buf):
                return self.buf[self.pos]

    def tomar(self, signo):
        if self.ver() != signo:
            raise ValueError(f"JSON: se esperaba {signo}")
        self.pos += 1

    def valor(self):
        self.ver()
        while True:
            try:
                valor, fin = self.decoder.raw_decode(self.buf, self.pos)
                if fin == len(self.buf) and not self.fin:
                    self._llenar()
                    continue
                self.pos = fin
                return valor
            except json.JSONDecodeError:
                if self.fin:
                    raise
                self._llenar()

    def objeto(self):
        self.tomar("{")
        if self.ver() == "}":
            self.pos += 1
            return
        while True:
            clave = self.valor()
            self.tomar(":")
            yield clave
            if self.ver() == "}":
                self.pos += 1
                return
            self.tomar(",")

    def lista(self):
        self.tomar("[")
        if self.ver() == "]":
            self.pos += 1
            return
        while True:
            yield None
            if self.ver() == "]":
                self.pos += 1
                return
            self.tomar(",")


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
    ext = d.get("externo") or {}
    ruta = os.path.join(carpeta, f"{run_id}.json.gz")
    tmp = ruta + ".tmp"
    # El documento completo duplicaba millones de velas y registros de funding en RAM.
    # Escribimos la misma estructura JSON por partes, sin crear esas copias.
    with gzip.open(tmp, "wt", encoding="utf-8") as fh:
        def volcar(valor):
            json.dump(valor, fh, separators=(",", ":"))

        def volcar_lista(valores):
            fh.write("[")
            for i, valor in enumerate(valores):
                if i:
                    fh.write(",")
                volcar(valor)
            fh.write("]")

        def campo(nombre, valor):
            volcar(nombre)
            fh.write(":")
            volcar(valor)

        fh.write("{")
        for nombre, valor in (
            ("version", VERSION), ("run_id", run_id), ("fin_ms", fin_ms),
            ("hash_datos", vd.hash_datos(d["mercados"].get("1h", []) + d["mercados"].get("4h", []))),
            ("monedas", d["monedas"]), ("u", d["u"]),
            ("inicio_hyperliquid", d.get("inicio_hyperliquid") or {}),
            ("historia_externa", d.get("historia_externa") or {}),
            ("rapido", d.get("rapido", False)), ("ampliar", d.get("ampliar", False)),
        ):
            campo(nombre, valor)
            fh.write(",")
        fh.write('"mercados":{')
        for n_iv, (iv, ms) in enumerate(d["mercados"].items()):
            if n_iv:
                fh.write(",")
            volcar(iv)
            fh.write(":[")
            for n_m, m in enumerate(ms):
                if n_m:
                    fh.write(",")
                fh.write('{"moneda":')
                volcar(m.moneda)
                fh.write(',"velas":')
                volcar(m.ctx.v)
                fh.write("}")
            fh.write("]")
        fh.write('},"funding":{')
        guardadas = set()
        for ms in d["mercados"].values():
            for m in ms:
                if m.moneda in guardadas:
                    continue
                if guardadas:
                    fh.write(",")
                guardadas.add(m.moneda)
                volcar(m.moneda)
                fh.write(":")
                if m.funding is None:
                    fh.write("null")
                else:
                    fh.write("[")
                    for i, (t, f) in enumerate(zip(m.funding.t, m.funding.f)):
                        if i:
                            fh.write(",")
                        volcar({"time": int(round(t * 1000)), "fundingRate": repr(f / 100)})
                    fh.write("]")
        fh.write('},"externo":{"series":{')
        for n, ((m, iv), serie) in enumerate((ext.get("series") or {}).items()):
            if n:
                fh.write(",")
            volcar(f"{m}|{iv}")
            fh.write(":")
            volcar_lista(serie)
        fh.write('},"funding":')
        fh.write("{")
        for n, (moneda, serie) in enumerate((ext.get("funding") or {}).items()):
            if n:
                fh.write(",")
            volcar(moneda)
            fh.write(":")
            volcar_lista(serie)
        fh.write("}")
        fh.write("}}")
    os.replace(tmp, ruta)
    return ruta


def cargar(ruta, compacto=False):
    """(d, fin_ms) como los devolvería laboratorio.preparar_datos con esos mismos datos."""
    import laboratorio as lab
    from senales import SerieFunding
    doc, mercados, funding, externo = {}, {}, {}, {"series": {}, "funding": {}}
    with gzip.open(ruta, "rt", encoding="utf-8") as fh:
        lector = _LectorJSON(fh)
        for campo in lector.objeto():
            if campo == "mercados":
                for iv in lector.objeto():
                    mercados[iv] = []
                    for _ in lector.lista():
                        moneda, velas = None, None
                        for k in lector.objeto():
                            if k == "moneda":
                                moneda = lector.valor()
                            elif k == "velas":
                                velas = [lector.valor() for _ in lector.lista()]
                            else:
                                lector.valor()
                        mercado = lab.Mercado(moneda, iv, velas, None)
                        if compacto:
                            mercado.ctx.vol_usd = array("d", (float(v.get("v") or 0) * cl
                                                               for v, cl in zip(velas, mercado.ctx.c)))
                            mercado.ctx.v = None
                        mercados[iv].append(mercado)
            elif campo == "funding":
                for moneda in lector.objeto():
                    regs = [lector.valor() for _ in lector.lista()] if lector.ver() == "[" else lector.valor()
                    funding[moneda] = SerieFunding(regs) if regs else None
            elif campo == "externo":
                for tipo in lector.objeto():
                    if tipo == "series":
                        for clave in lector.objeto():
                            regs = (lector.valor() for _ in lector.lista())
                            externo["series"][tuple(clave.split("|", 1))] = (
                                _SerieCompacta(regs) if compacto else list(regs))
                    elif tipo == "funding":
                        for moneda in lector.objeto():
                            regs = (lector.valor() for _ in lector.lista())
                            externo["funding"][moneda] = (
                                _SerieCompacta(regs, funding=True) if compacto else list(regs))
                    else:
                        lector.valor()
            else:
                doc[campo] = lector.valor()
    if doc.get("version") != VERSION:
        raise ValueError(f"versión de datos desconocida: {doc.get('version')}")
    for ms in mercados.values():
        for m in ms:
            m.funding = funding.get(m.moneda)
    d = lab.completar_datos(doc["monedas"], mercados, doc["u"], doc["inicio_hyperliquid"], doc["historia_externa"],
                            externo, doc["rapido"], doc["ampliar"])
    if compacto:
        for ms in mercados.values():
            for m in ms:
                del m.ctx.vol_usd
    d["hash_datos_guardado"] = doc["hash_datos"]
    if hash_de(d) != doc["hash_datos"]:
        raise ValueError("los datos cargados no dan el mismo hash que al guardarlos")
    return d, doc["fin_ms"]


def hash_de(d):
    import validacion as vd
    return vd.hash_datos(d["mercados"].get("1h", []) + d["mercados"].get("4h", []))
