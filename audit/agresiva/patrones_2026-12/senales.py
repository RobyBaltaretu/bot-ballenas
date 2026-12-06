"""Señales ruptura_15m en largo con la lógica de la cuenta agresiva, rasgos F1..F16 (PRERREGISTRO.md) y salidas E0..E4.
Uso: python senales.py bn|hl salida.jsonl"""
import bisect, json, math, os, statistics, sys
RAIZ = "/home/user/bot-ballenas"
sys.path.insert(0, RAIZ)
from agresiva import logica
from agresiva import historia as hi

FUENTE, SALIDA = sys.argv[1], sys.argv[2]
DIRD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos", FUENTE)
Q, DIA, H = 900_000, 86_400_000, 3_600_000
C0 = logica.cfg()                                    # v5
C_SIN = logica.cfg(stop_min_operar_pct=0)            # P2: cualquier stop
meta = json.load(open(os.path.join(os.path.dirname(DIRD), "hl_meta.json")))
APAL = {a["name"]: int(a.get("maxLeverage", 3)) for a in meta[0]["universe"]}

ARCH = sorted(f[:-5] for f in os.listdir(DIRD) if f.endswith(".json"))


def cargar(coin):
    vs = json.load(open(os.path.join(DIRD, coin + ".json")))
    return [{"t": int(v[0]), "o": v[1], "h": v[2], "l": v[3], "c": v[4], "v": v[5]} for v in vs] if len(vs) > 500 else []


# universo diario: 25 de más volumen en los 7 días anteriores (se carga moneda a moneda para no llenar la memoria)
diarias = {}
for coin in ARCH:
    d = {}
    for v in json.load(open(os.path.join(DIRD, coin + ".json"))):
        k = int(v[0]) // DIA * DIA
        d[k] = d.get(k, 0.0) + v[5]
    if len(d) > 10:
        diarias[coin] = [{"t": k, "v": x} for k, x in sorted(d.items())]
UNIV = hi.universo_por_dia(diarias, 25)
MONEDAS = sorted({c for s_ in UNIV.values() for c in s_})
print(len(UNIV), "días de universo,", len(MONEDAS), "monedas", flush=True)

# ---------------------------------------------------------------- salidas
_obj_original = logica._objetivo
BE_TRAS = {"v": 1}


def _objetivo_var(p, c, t, eventos):
    k = p["toc"]
    stop_antes = p["stop"]
    d = _obj_original(p, c, t, eventos)
    if BE_TRAS["v"] != 1 and k == 0:
        p["stop"] = stop_antes                       # deshace el paso a la entrada del objetivo 1
    if BE_TRAS["v"] == 2 and k == 1 and p["sz"] > 0:
        p["stop"] = p["entrada"]
    return d


logica._objetivo = _objetivo_var
SALIDAS = {
    "E0": (C0, 1),
    "E1": (C0, None),
    "E2": (logica.cfg(objetivos_r=[2.0], reparto_objetivos=[1.0]), 1),
    "E3": (logica.cfg(objetivos_r=[1000.0], reparto_objetivos=[1.0], horas_max=4), 1),
    "E4": (C0, 2),
}


def simular(vs, i, det, coin, c, be):
    BE_TRAS["v"] = be
    sig = vs[i + 1]
    lado = 1
    entrada = sig["o"] * (1 + c["desliz_pct"] / 100)
    pl = logica.plan(lado, entrada, det["atr"], c)
    sz = 1000.0 / entrada
    p = logica.nueva_pierna("gemela", lado, entrada, sz, 1, APAL.get(coin, 3), pl, 1000.0 * c["comision_taker_pct"] / 100,
                            sig["t"], 1000.0)
    fin_t = sig["t"] + c["horas_max"] * H
    j = i + 1
    while j < len(vs) and p["sz"] > 0:
        v = vs[j]
        if v["t"] >= fin_t or (j > i + 1 and v["t"] != vs[j - 1]["t"] + Q):
            logica.cerrar_mercado(p, v["o"], c, v["t"], "tiempo")
            break
        logica.avanzar(p, v, c)
        j += 1
    if p["sz"] > 0:
        logica.cerrar_mercado(p, vs[j - 1]["c"], c, vs[j - 1]["t"], "fin_datos")
    return p, pl, j


# ---------------------------------------------------------------- rasgos
def eficiencia(cl, i, n):
    if i - n < 0:
        return None
    mov = sum(abs(cl[k] - cl[k - 1]) for k in range(i - n + 1, i + 1))
    return abs(cl[i] - cl[i - n]) / mov if mov > 0 else None


btc = cargar("BTC")
btc_pos = {v["t"]: k for k, v in enumerate(btc)} if btc else {}
btc_cl = [v["c"] for v in btc] if btc else []

RUPT, RUPT_ALL = {}, {}
for coin in MONEDAS:
    vs = cargar(coin)
    if not vs:
        continue
    ind = logica.indicadores(vs)
    rup, todas = [], []
    cl, a = ind["cl"], ind["atr"]
    for i in range(logica.MIN_VELAS, len(vs) - 1):
        if a[i] > 0 and logica._ruptura(vs, i, cl, ind["e20"], ind["e50"], a, ind["rsi"]) == 1:
            todas.append(i)
            if coin in UNIV.get(vs[i]["t"] // DIA * DIA, ()):
                rup.append(i)
    RUPT[coin], RUPT_ALL[coin] = rup, todas
SIMULT = {}
for coin, idx in RUPT.items():
    vs_t = None
for coin in RUPT:
    vs = cargar(coin)
    for i in RUPT[coin]:
        t = vs[i]["t"]
        SIMULT[t] = SIMULT.get(t, 0) + 1
print("rupturas en largo en el universo:", sum(len(x) for x in RUPT.values()), flush=True)


def rasgos(coin, vs, i, ind, previas_p2):
    cl, a = ind["cl"], ind["atr"]
    v = vs[i]
    rango = v["h"] - v["l"]
    nivel = max(x["h"] for x in vs[i - 20:i])
    r = {"F1": eficiencia(cl, i, 96), "F3": eficiencia(cl, i, 16), "F4": (cl[i] - nivel) / a[i],
         "F5": (v["c"] - v["o"]) / rango if rango > 0 else None, "F6": (v["h"] - v["c"]) / rango if rango > 0 else None,
         "F7": v["v"] / max(1e-12, sum(x["v"] for x in vs[i - 20:i]) / 20), "F8": (cl[i] - ind["e50"][i]) / a[i],
         "F13": ind["rsi"][i]}
    j = btc_pos.get(v["t"])
    if j is not None and j >= 96:
        r["F2"] = eficiencia(btc_cl, j, 96)
        r["F14"] = (btc_cl[j] / btc_cl[j - 4] - 1) * 100
    if i >= 96 * 31:
        def rg(k):
            w = vs[k - 95:k + 1]
            return (max(x["h"] for x in w) - min(x["l"] for x in w)) / vs[k]["c"]
        base = statistics.median(rg(i - 96 * m) for m in range(1, 31))
        r["F9"] = rg(i) / base if base > 0 else None
    fallidas = 0
    k0 = bisect.bisect_left(RUPT_ALL[coin], i - 96)
    for k in RUPT_ALL[coin][k0:]:
        if k + 4 > i:
            break
        lvl = max(x["h"] for x in vs[k - 20:k])
        fallidas += any(cl[m] < lvl for m in range(k + 1, k + 5))
    r["F10"] = fallidas
    r["F11"] = SIMULT.get(v["t"], 1)
    r["F12"] = a[i] / (sum(a[i - 96:i]) / 96) if i >= 96 else None
    hechas = [x for x in previas_p2 if x[1] <= v["t"] and x[0] >= v["t"] - 7 * DIA]
    r["F16"] = sum(x[2] > 0 for x in hechas) / len(hechas) if hechas else None
    return r


with open(SALIDA, "w") as out:
    n = 0
    for coin in RUPT:
        vs = cargar(coin)
        ind = logica.indicadores(vs)
        libre = {"P1": 0, "P2": 0}
        previas_p2 = []                              # (t_señal, t_cierre, R) de P2
        for i in RUPT[coin]:
            t = vs[i]["t"]
            if i + 1 >= len(vs) or vs[i + 1]["t"] != t + Q or i < 120:
                continue
            det = {"regla": "ruptura_15m", "lado": 1, "precio": ind["cl"][i], "atr": ind["atr"][i], "t": t}
            stop = logica.plan(1, ind["cl"][i], ind["atr"][i], C0)["stop_pct"]
            pob = []
            if t >= libre["P2"]:
                pob.append("P2")
            if stop >= C0["stop_min_operar_pct"] and t >= libre["P1"]:
                pob.append("P1")
            if not pob:
                continue
            fila = {"coin": coin, "t": t, "stop_pct": stop, "pob": pob, "rasgos": rasgos(coin, vs, i, ind, previas_p2)}
            fila["rasgos"]["F15"] = stop
            res = {}
            for nombre, (c, be) in SALIDAS.items():
                if nombre != "E0" and "P1" not in pob:
                    continue
                p, pl, j = simular(vs, i, det, coin, c, be)
                res[nombre] = {"r": logica.resultado_r(p), "salida": p["salida"], "toc": p["toc"],
                               "cerrada": p["cerrada_ms"]}
                if nombre == "E0":
                    d = p["entrada"] - pl["stop"]
                    w = vs[i + 1:max(i + 2, j)]
                    fila["mfe"] = (max(x["h"] for x in w) - p["entrada"]) / d
                    fila["mae"] = (p["entrada"] - min(x["l"] for x in w)) / d
            fila["res"] = res
            fin = res["E0"]["cerrada"] or t
            for k in pob:
                libre[k] = fin
            if "P2" in pob:
                previas_p2.append((t, fin, res["E0"]["r"]))
            out.write(json.dumps(fila) + "\n")
            n += 1
    print("señales:", n, flush=True)
