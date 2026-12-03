"""Prueba prerregistrada (03/12/2026, pedida por Roberto): ruptura de 15 min en BTC y ETH, solo largos, con el stop
mínimo al 2 %. Reglas y criterio en RUPTURA_BTC_ETH_STOP2.md (escrito y subido ANTES de ejecutar esto).

Usa las funciones de la cuenta agresiva (agresiva.logica: detectar_en, plan, nueva_pierna, avanzar, aplicar_funding,
cerrar_mercado, resultado_r) con el mismo orden que agresiva.historia.simular: entrada a la apertura de la vela siguiente
a la señal, funding antes de pasar la vela, cierre por tiempo a las 48 h al cierre de la vela. Una operación por moneda
a la vez. Pierna unitaria (1 000 $ a 1x): el R no depende del tamaño.

Datos: los .zip mensuales del archivo público de Binance (data.binance.vision), ya descargados:
  <carpeta>/klines/<SIMBOLO>-15m-AAAA-MM.zip   y   <carpeta>/funding/<SIMBOLO>-fundingRate-AAAA-MM.zip
Sin red. Uso:
  python -I ruptura_btc_eth_stop2.py <raiz_bot> <carpeta_datos> <salida.json>
"""
import csv
import io
import json
import os
import random
import sys
import zipfile
from datetime import datetime, timezone

RAIZ, DATOS, SALIDA = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, os.path.abspath(RAIZ))
from agresiva import logica  # noqa: E402

Q = 15 * 60_000
DIA = 86_400_000
H = 3_600_000
SIMBOLOS = {"BTC": "BTCUSDT", "ETH": "ETHUSDT"}


def ms(a, m, d):
    return int(datetime(a, m, d, tzinfo=timezone.utc).timestamp() * 1000)


PERIODOS = {"diseno": (ms(2021, 1, 1), ms(2024, 1, 1)), "comprobacion": (ms(2024, 1, 1), ms(2026, 12, 1))}
N_MIN, BOOT, SEMILLA, NIVEL = 100, 5000, 20261203, 0.90


# ------------------------------------------------------------------ datos
def _filas_zip(ruta):
    with zipfile.ZipFile(ruta) as z:
        for nombre in z.namelist():
            if not nombre.endswith(".csv"):
                continue
            with z.open(nombre) as fh:
                for fila in csv.reader(io.TextIOWrapper(fh, encoding="utf-8")):
                    if fila and fila[0][:1].isdigit():          # algunos meses traen cabecera
                        yield fila


def _a_ms(x):
    t = int(float(x))
    return t // 1000 if t > 10**14 else t                     # por si algún mes viene en microsegundos


def cargar_velas(simbolo):
    carpeta = os.path.join(DATOS, "klines")
    velas = {}
    for nombre in sorted(os.listdir(carpeta)):
        if nombre.startswith(simbolo + "-15m-") and nombre.endswith(".zip"):
            for f in _filas_zip(os.path.join(carpeta, nombre)):
                t = _a_ms(f[0])
                velas[t] = {"t": t, "o": float(f[1]), "h": float(f[2]), "l": float(f[3]), "c": float(f[4]),
                            "v": float(f[5])}
    return [velas[t] for t in sorted(velas)]


def cargar_funding(simbolo):
    """{inicio de la vela de 15 min del cobro: tasa}. Binance anota el cobro unos ms después de la hora en punto."""
    carpeta = os.path.join(DATOS, "funding")
    out = {}
    for nombre in sorted(os.listdir(carpeta)):
        if nombre.startswith(simbolo + "-fundingRate-") and nombre.endswith(".zip"):
            for f in _filas_zip(os.path.join(carpeta, nombre)):
                t = _a_ms(f[0])
                t = (t + 30_000) // 60_000 * 60_000 // Q * Q
                out[t] = float(f[-1])
    return out


def huecos(velas):
    return sum(1 for a, b in zip(velas, velas[1:]) if b["t"] - a["t"] != Q)


# ------------------------------------------------------------------ simulación
def config(stop_min, sin_costes=False):
    cambios = {"reglas": ["ruptura_15m"], "reglas_archivadas": {}, "excluir_regla_lado": [["ruptura_15m", -1]],
               "stop_min_pct": stop_min, "stop_max_pct": 3.0, "stop_min_operar_pct": 0}
    if sin_costes:
        cambios.update(comision_taker_pct=0.0, comision_maker_pct=0.0, desliz_pct=0.0)
    return logica.cfg(**cambios)


def simular(coin, velas, funding, c, con_funding=True):
    ind = logica.indicadores(velas)
    ops, abierta, pendiente = [], None, None
    for i, v in enumerate(velas):
        t = v["t"]
        if pendiente is not None and abierta is None:          # entrada a la apertura de esta vela
            if t - pendiente["t"] == Q:                         # solo si la vela siguiente existe (sin huecos)
                entrada = v["o"] * (1 + c["desliz_pct"] / 100)
                pl = logica.plan(1, entrada, pendiente["atr"], c)
                sz = 1000.0 / entrada
                p = logica.nueva_pierna("estudio", 1, entrada, sz, 1, 1, pl, sz * entrada * c["comision_taker_pct"] / 100,
                                        t, 1000.0, reparto=c["reparto_objetivos"])
                abierta = {"p": p, "t_senal": pendiente["t"], "stop_pct": pl["stop_pct"],
                           "en_suelo": pl["stop_pct"] <= c["stop_min_pct"] + 1e-9}
        pendiente = None
        if abierta is not None:
            p = abierta["p"]
            tasa = funding.get(t) if con_funding else None
            if tasa is not None and t > p["abierta_ms"]:
                logica.aplicar_funding(p, v["o"], tasa)
            logica.avanzar(p, v, c)
            if p["sz"] > 0 and t - p["abierta_ms"] >= c["horas_max"] * H:
                logica.cerrar_mercado(p, v["c"], c, t, "tiempo")
            if p["sz"] <= 0:
                ops.append({"coin": coin, "t_senal": abierta["t_senal"], "abierta_ms": p["abierta_ms"],
                            "cerrada_ms": p["cerrada_ms"], "salida": p["salida"], "objetivos": p["toc"],
                            "stop_pct": abierta["stop_pct"], "en_suelo": abierta["en_suelo"], "r": logica.resultado_r(p),
                            "comisiones_r": p["comisiones_usd"] / logica.riesgo_inicial(p),
                            "funding_r": p["funding_usd"] / logica.riesgo_inicial(p)})
                abierta = None
        if abierta is None:
            det = logica.detectar_en(velas, i, ind, c)
            if det and not det.get("filtrada") and det["lado"] == 1:
                pendiente = det
    return ops


# ------------------------------------------------------------------ estadística
def resumen(ops):
    if not ops:
        return {"n": 0}
    rs = [o["r"] for o in ops]
    por_dia = {}
    for o in ops:
        d = o["t_senal"] // DIA
        s = por_dia.setdefault(d, [0.0, 0])
        s[0] += o["r"]
        s[1] += 1
    dias = list(por_dia.values())
    rnd = random.Random(SEMILLA)
    medias = []
    for _ in range(BOOT):
        tot = cnt = 0
        for _ in range(len(dias)):
            s = dias[rnd.randrange(len(dias))]
            tot += s[0]
            cnt += s[1]
        medias.append(tot / cnt)
    medias.sort()
    cola = (1 - NIVEL) / 2
    salidas = {}
    for o in ops:
        salidas[o["salida"]] = salidas.get(o["salida"], 0) + 1
    return {"n": len(ops), "dias": len(dias), "r_medio": sum(rs) / len(rs), "r_total": sum(rs),
            "ic90": [medias[int(cola * BOOT)], medias[int((1 - cola) * BOOT) - 1]],
            "ganadoras_pct": 100 * sum(r > 0 for r in rs) / len(rs),
            "stop_medio_pct": sum(o["stop_pct"] for o in ops) / len(ops),
            "stop_en_suelo_pct": 100 * sum(o["en_suelo"] for o in ops) / len(ops),
            "comisiones_r_medio": sum(o["comisiones_r"] for o in ops) / len(ops),
            "funding_r_medio": sum(o["funding_r"] for o in ops) / len(ops),
            "salidas": dict(sorted(salidas.items()))}


def en_periodo(ops, desde, hasta):
    return [o for o in ops if desde <= o["t_senal"] < hasta]


def anio(t):
    return datetime.fromtimestamp(t / 1000, tz=timezone.utc).year


def bloque(ops):
    out = {"periodos": {k: resumen(en_periodo(ops, *v)) for k, v in PERIODOS.items()}}
    out["por_moneda"] = {k: {pk: resumen([o for o in en_periodo(ops, *pv) if o["coin"] == k]) for pk, pv in PERIODOS.items()}
                         for k in SIMBOLOS}
    out["por_anio"] = {str(a): resumen([o for o in ops if anio(o["t_senal"]) == a])
                       for a in sorted({anio(o["t_senal"]) for o in ops})}
    return out


def main():
    velas = {k: cargar_velas(s) for k, s in SIMBOLOS.items()}
    funding = {k: cargar_funding(s) for k, s in SIMBOLOS.items()}
    datos = {k: {"velas": len(v), "desde": v[0]["t"] if v else None, "hasta": v[-1]["t"] if v else None,
                 "huecos": huecos(v), "cobros_funding": len(funding[k])} for k, v in velas.items()}
    variantes = {
        "stop2": (config(2.0), True),
        "stop2_sin_costes": (config(2.0, sin_costes=True), False),
        "stop08": (config(0.8), True),
        "stop08_sin_costes": (config(0.8, sin_costes=True), False),
    }
    res = {}
    for nombre, (c, con_f) in variantes.items():
        ops = []
        for k in SIMBOLOS:
            ops += simular(k, velas[k], funding[k], c, con_funding=con_f)
        ops.sort(key=lambda o: o["t_senal"])
        res[nombre] = bloque(ops)
    comp = res["stop2"]["periodos"]["comprobacion"]
    criterio = {"n_min": N_MIN, "n": comp.get("n", 0), "r_medio": comp.get("r_medio"),
                "ic90_inferior": (comp.get("ic90") or [None])[0]}
    criterio["pasa"] = bool(comp.get("n", 0) >= N_MIN and comp["r_medio"] > 0 and comp["ic90"][0] > 0)
    out = {"estudio": "ruptura_15m BTC/ETH largos stop mínimo 2 % (prerregistro RUPTURA_BTC_ETH_STOP2.md)",
           "datos": datos, "periodos": {k: [v[0], v[1]] for k, v in PERIODOS.items()},
           "bootstrap": {"remuestreos": BOOT, "semilla": SEMILLA, "nivel": NIVEL, "por": "días de la señal (UTC)"},
           "criterio": criterio, "variantes": res}
    with open(SALIDA, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"datos": datos, "criterio": criterio,
                      "resumen": {n: {p: {k: x.get(k) for k in ("n", "r_medio", "ic90", "ganadoras_pct", "stop_medio_pct")}
                                      for p, x in v["periodos"].items()} for n, v in res.items()}},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
