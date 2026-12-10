"""1A_backtest.py — Auditor 1, parte 1A. Backtest PROPIO y reproducible de ruptura_4h y fuerza_4h.

Usa las funciones de señal del bot (senales.m_ruptura / m_fuerza / puntos_fuerza / btc_alcista_en), su gestión de
salida (estrategia.SimSalida) y su filtro de costes (riesgo.costes_excesivos) importadas desde una COPIA privada del
repositorio (commit 8c7a665). Datos: velas de 15 min de Binance (perpetuos USDT) agregadas a 4 h por 1A_prep_datos.py y
funding de Binance (8 h). Sin red. No escribe nada en el repositorio salvo en la carpeta de resultados que se le pase.

Uso:
  python 1A_backtest.py <copia_repo> <dir_agg_4h> <dir_funding> <dir_resultados>

Criterios FIJADOS ANTES de ver resultados (copiados al informe):
  H1  ruptura_4h tal como se opera hoy en simulado (parámetros del laboratorio 29/11, 10 mercados del piloto y los
      filtros de producción reproducibles) tiene R medio neto > 0.
  H2  fuerza_4h tal como se opera hoy tiene R medio neto > 0.
  H3  ruptura_4h como la valida el laboratorio (universo amplio, sin filtros de producción) tiene R medio > 0.
  H4  fuerza_4h como la valida el laboratorio tiene R medio > 0.
  H5  la salida actual de ruptura rinde lo mismo que «solo stop + tiempo» (diferencia emparejada = 0).
  Contraste: una cola, alfa 0,05, corrección de Holm sobre H1..H5 (y Bonferroni sobre TODAS las variantes probadas
  para la rejilla). Unidad independiente: el DÍA de entrada (t por días e IC bootstrap por bloques de días).
  Con menos de 30 operaciones o 20 días distintos: «inconcluyente».
"""
import bisect
import json
import math
import os
import random
import sys
from datetime import datetime, timezone

COPIA, DIR_AGG, DIR_FUND, DIR_RES = sys.argv[1:5]
sys.path.insert(0, COPIA)
os.chdir(COPIA)                                   # el bot lee config.json relativo; trabajamos en la COPIA

import configuracion as conf                       # noqa: E402
import senales as sn                               # noqa: E402
import validacion as vd                            # noqa: E402
from estrategia import SimSalida                   # noqa: E402
from riesgo import costes_excesivos                # noqa: E402

TF = 4 * 3600
PILOTO = ["BTC", "ETH", "SOL", "HYPE", "ZEC", "TRUMP", "NEAR", "XMR", "WLFI", "XRP"]
SEMILLA = 20261210
ITER_BOOT = 2000
BLOQUE_DIAS = 10

C, _ = conf.migrar(conf.cargar("config.json"))
C = conf.validar(C, entorno={})
FEE_T = C["comisiones"]["taker_pct"] / 100
FEE_M = C["comisiones"]["maker_pct"] / 100
SL_MIN, SL_MAX = C["riesgo"]["sl_min_pct"], C["riesgo"]["sl_max_pct"]
FUND_MAX = C["filtros_entrada"]["funding_max_en_contra_pct"]
VOLEXT = C["riesgo"].get("volatilidad_extrema_atr", 4)

EL = json.load(open("estrategia_elegida.json"))["resultados"]
P_RUP = EL["ruptura_4h"]["params"]
S_RUP = EL["ruptura_4h"]["salida"]
P_FUE = EL["fuerza_4h"]["params"]
S_FUE = EL["fuerza_4h"]["salida"]
SAL_TIEMPO = dict(S_RUP, parcial_activo=False, tp1_r=98, tp_final_r=99, trailing_r=99, breakeven_tras_r=99,
                  sin_objetivo=True)


# ------------------------------------------------------------------ datos
class Mercado:
    def __init__(self, moneda, d, fund):
        self.moneda = moneda
        velas = [{"t": t, "o": o, "h": h, "l": l, "c": c}
                 for t, o, h, l, c in zip(d["t"], d["o"], d["h"], d["l"], d["c"])]
        self.ctx = sn.Contexto(velas)
        self.v = d["v"]
        self.volext = d["volext"]
        self.idx = {t: i for i, t in enumerate(self.ctx.t)}
        self.fund = fund


class Funding:
    """Funding de Binance: registros [ts_ms, tasa del periodo]. suma(t0,t1) en % pagado por el largo en (t0,t1];
    por_hora(t, 8) = media de las tasas de las últimas 8 h pasadas a % por hora (intervalo de cada registro)."""

    def __init__(self, regs):
        regs = sorted(regs)
        self.t = [r[0] / 1000 for r in regs]
        self.f = [r[1] * 100 for r in regs]
        self.fh = []
        for k in range(len(regs)):
            h = 8.0 if k == 0 else max(1.0, min(8.0, round((self.t[k] - self.t[k - 1]) / 3600)))
            self.fh.append(self.f[k] / h)
        self.acum = [0.0]
        for v in self.f:
            self.acum.append(self.acum[-1] + v)

    def suma(self, t0, t1):
        return self.acum[bisect.bisect_right(self.t, t1)] - self.acum[bisect.bisect_right(self.t, t0)]

    def por_hora(self, t, horas=8):
        j = bisect.bisect_right(self.t, t)
        i = bisect.bisect_right(self.t, t - horas * 3600)
        if j <= i:
            j2 = bisect.bisect_right(self.t, t)
            return self.fh[j2 - 1] if j2 > 0 else None
        return sum(self.fh[i:j]) / (j - i)


def cargar():
    ms = {}
    for nombre in sorted(os.listdir(DIR_AGG)):
        m = nombre[:-5]
        d = json.load(open(os.path.join(DIR_AGG, nombre)))
        if len(d["t"]) < 400:
            continue
        pf = os.path.join(DIR_FUND, nombre)
        fund = Funding(json.load(open(pf))) if os.path.exists(pf) else None
        ms[m] = Mercado(m, d, fund)
    return ms


# ------------------------------------------------------------------ simulación de una entrada (igual que el lab)
def simular(mk, j, lado, sl_pct, salida, bm, mult=1.0, politica="peor"):
    ctx = mk.ctx
    if j >= len(ctx):
        return None
    sg = 1 if lado == "L" else -1
    atr_rel = ctx.atr[j - 1] / ctx.c[j - 1] if ctx.c[j - 1] else 0.0
    desl = (0.0002 + 0.05 * atr_rel) * mult                      # laboratorio.deslizamiento_vela
    entrada = ctx.o[j] * (1 + sg * desl)
    s = SimSalida(lado, entrada, sl_pct, salida, ctx.t[j] + bm * TF, FEE_T * mult, FEE_T * mult, FEE_M * mult,
                  desl_mercado=desl, politica_intrabar=politica)
    k = j
    n = len(ctx)
    while k < n:
        if s.paso(ctx.h[k], ctx.l[k], ctx.c[k], ctx.t[k] + TF, ctx.o[k] if k > j else None):
            break
        k += 1
    if not s.cerrada:
        return None
    r = s.resultado_r()
    fr = sg * mk.fund.suma(ctx.t[j], s.cierre_ts) / sl_pct if mk.fund else 0.0
    return {"r": round(r - fr, 4), "r_bruto_sin_funding": r, "funding_r": round(fr, 4),
            "comisiones_r": round(getattr(s, "comisiones_r", 0.0), 4),
            "desl_r": round(getattr(s, "deslizamiento_r", 0.0) + desl * 100 / sl_pct, 4),
            "cierre_ts": s.cierre_ts, "k": k, "motivo": s.motivo, "ambigua": s.ambiguas > 0,
            "entrada": entrada}


# ------------------------------------------------------------------ universo point-in-time
def universo(ms, n=40):
    vols = {}
    for m, mk in ms.items():
        vols[m] = [(t, v) for t, v in zip(mk.ctx.t, mk.v)]
    return vd.universo_en_el_tiempo(vols, n)


# ------------------------------------------------------------------ señales
def senales_ruptura(ms, params, en_univ, btc):
    out = []
    for m, mk in ms.items():
        ctx = mk.ctx
        for i in range(60, len(ctx) - 1):
            t = ctx.t[i]
            piloto = m in PILOTO
            if not (piloto or en_univ(m, t)):
                continue
            s = sn.m_ruptura(ctx, i, params)
            if not s:
                continue
            out.append(etiquetar(mk, i, s, en_univ, btc))
    return out


def etiquetar(mk, i, s, en_univ, btc):
    ctx, m = mk.ctx, mk.moneda
    t = ctx.t[i]
    lado = s["lado"]
    sg = 1 if lado == "L" else -1
    reg = sn.btc_alcista_en(btc, t, 200)
    fc = mk.fund.por_hora(t + TF) if mk.fund else None
    ve = mk.volext[i]
    return {"moneda": m, "i": i, "t": t + TF, "t_senal": t, "lado": lado, "sl_pct": s["sl_pct"], "fuerza": s["fuerza"],
            "piloto": m in PILOTO, "univ": bool(en_univ(m, t)),
            "sl_ok": SL_MIN <= s["sl_pct"] <= SL_MAX, "coste_ok": not costes_excesivos(C, s["sl_pct"]),
            "reg": reg, "reg_ok": (reg is True and lado == "L") or (reg is False and lado == "S"),
            "fund_contra": None if fc is None else sg * fc,
            "fund_ok": fc is None or sg * fc <= FUND_MAX,
            "volext": ve, "volext_ok": ve is None or ve <= VOLEXT}


def tabla_fuerza(ms, lookback, en_univ):
    """Ranking como senales.rangos_fuerza pero SOLO entre las monedas del universo point-in-time en cada vela
    (el bot en vivo rankea las ~45 monedas de su universo de ese momento)."""
    por_t = {}
    for m, mk in ms.items():
        ctx = mk.ctx
        for i, t in enumerate(ctx.t):
            if not en_univ(m, t):
                continue
            pf = sn.puntos_fuerza(ctx, i, lookback)
            if pf is not None:
                por_t.setdefault(t, []).append((pf, m, i))
    puesto = {}
    for t, filas in por_t.items():
        if len(filas) < 6:
            continue
        filas.sort(reverse=True)
        n = len(filas)
        for pos, (pf, m, i) in enumerate(filas):
            puesto[(m, i)] = (pos, n - 1 - pos, pf)
    return puesto


class Desfase:
    """Contexto con la hora desplazada 'fase' velas: solo cambia QUÉ vela es la de rebalanceo (sensibilidad a la fase)."""

    def __init__(self, ctx, fase):
        self.t = [x + fase * TF for x in ctx.t]
        self.atr, self.c = ctx.atr, ctx.c


def senales_fuerza(ms, params, en_univ, btc, puesto, fase=0):
    out = []
    for m, mk in ms.items():
        ctx = mk.ctx
        cx = Desfase(ctx, fase) if fase else ctx
        for i in range(1, len(ctx) - 1):
            a, b = puesto.get((m, i)), puesto.get((m, i - 1))
            if not (a and b):
                continue
            extra = {"arriba": a[0], "abajo": a[1], "puntos": a[2], "arriba_prev": b[0], "abajo_prev": b[1]}
            s = sn.m_fuerza(cx, i, params, extra)
            if not s:
                continue
            e = etiquetar(mk, i, s, en_univ, btc)
            e["rebalanceo"] = int((ctx.t[i] // TF + fase) // params["rebalanceo"])
            out.append(e)
    return out


# ------------------------------------------------------------------ resultados de cada señal
def resolver(ms, sens, salida, bm, mult=1.0, politica="peor", opuesto=True):
    for e in sens:
        mk = ms[e["moneda"]]
        res = simular(mk, e["i"] + 1, e["lado"], e["sl_pct"], salida, bm, mult, politica)
        e["res"] = res
        if opuesto:
            o = simular(mk, e["i"] + 1, "S" if e["lado"] == "L" else "L", e["sl_pct"], salida, bm, mult, politica)
            e["r_opuesto"] = o["r"] if o else None
    return sens


def tomar(sens, filtro, clave="res"):
    """Una operación por moneda a la vez (como laboratorio.simular): una señal que pasa el filtro se toma solo si la
    anterior de esa moneda ya cerró."""
    por = {}
    for e in sens:
        if e.get(clave) is None or not filtro(e):
            continue
        por.setdefault(e["moneda"], []).append(e)
    out = []
    for m, lst in por.items():
        lst.sort(key=lambda x: x["i"])
        ocupado = -1
        for e in lst:
            if e["i"] <= ocupado:
                continue
            res = e[clave]
            out.append({"t": e["t"], "moneda": m, "lado": e["lado"], "r": res["r"], "cierre_ts": res["cierre_ts"],
                        "sl_pct": e["sl_pct"], "fuerza": e["fuerza"], "motivo": res["motivo"],
                        "funding_r": res["funding_r"], "comisiones_r": res["comisiones_r"], "desl_r": res["desl_r"],
                        "ambigua": res["ambigua"], "reg": e["reg"], "r_opuesto": e.get("r_opuesto"),
                        "rebalanceo": e.get("rebalanceo"), "piloto": e["piloto"]})
            ocupado = res["k"]
    out.sort(key=lambda x: x["t"])
    return out


# ------------------------------------------------------------------ métricas
def media(xs):
    return sum(xs) / len(xs) if xs else None


def t_dias(trs):
    d = vd.serie_diaria(trs)
    xs = list(d.values())
    return vd.estadistico_t(xs) if len(xs) >= 3 else None, len(xs)


def boot_dias(trs, desde, hasta, it=ITER_BOOT, bloque=BLOQUE_DIAS, semilla=SEMILLA):
    """IC 95 % del R medio por operación con bootstrap de bloques MÓVILES de días de calendario (incluye días vacíos)."""
    if len(trs) < 2:
        return None
    d0, d1 = int(desde // 86400), int(hasta // 86400)
    s = {}
    n = {}
    for t in trs:
        d = int(t["t"] // 86400)
        s[d] = s.get(d, 0.0) + t["r"]
        n[d] = n.get(d, 0) + 1
    dias = list(range(d0, d1 + 1))
    S = [s.get(d, 0.0) for d in dias]
    N = [n.get(d, 0) for d in dias]
    L = len(dias)
    rng = random.Random(semilla)
    est = []
    for _ in range(it):
        tot_s = tot_n = 0.0
        k = 0
        while k < L:
            a = rng.randrange(0, max(1, L - bloque + 1))
            tot_s += sum(S[a:a + bloque])
            tot_n += sum(N[a:a + bloque])
            k += bloque
        if tot_n:
            est.append(tot_s / tot_n)
    est.sort()
    if not est:
        return None
    return [round(est[int(0.025 * len(est))], 4), round(est[int(0.975 * len(est)) - 1], 4)]


def caida_r(trs):
    acum = pico = cmax = 0.0
    for t in sorted(trs, key=lambda x: x["cierre_ts"]):
        acum += t["r"]
        pico = max(pico, acum)
        cmax = max(cmax, pico - acum)
    return cmax


def racha(trs):
    mx = act = 0
    for t in sorted(trs, key=lambda x: x["cierre_ts"]):
        act = act + 1 if t["r"] < 0 else 0
        mx = max(mx, act)
    return mx


def p_una_cola(t, gl):
    if t is None or gl < 1:
        return None
    return 1 - vd.t_cdf(t, gl)


def resumen(trs, desde=None, hasta=None, boot=True):
    n = len(trs)
    if n == 0:
        return {"n": 0}
    rs = [t["r"] for t in trs]
    gan = [x for x in rs if x > 0]
    per = [x for x in rs if x <= 0]
    t_op = vd.estadistico_t(rs) if n >= 3 else None
    td, ndias = t_dias(trs)
    desde = desde if desde is not None else min(t["t"] for t in trs)
    hasta = hasta if hasta is not None else max(t["t"] for t in trs)
    out = {"n": n, "dias": ndias, "r_medio": round(media(rs), 4), "r_mediana": round(sorted(rs)[n // 2], 4),
           "acierto_pct": round(len(gan) / n * 100, 1),
           "pf": round(sum(gan) / -sum(per), 3) if per and sum(per) < 0 else None,
           "ganancia_media_r": round(media(gan), 3) if gan else None,
           "perdida_media_r": round(media(per), 3) if per else None,
           "r_total": round(sum(rs), 2), "t_op": round(t_op, 2) if t_op is not None else None,
           "t_dias": round(td, 2) if td is not None else None,
           "p_dias_una_cola": round(p_una_cola(td, ndias - 1), 4) if td is not None else None,
           "caida_max_r": round(caida_r(trs), 2), "racha_perdidas_max": racha(trs),
           "comisiones_r_medio": round(media([t["comisiones_r"] for t in trs]), 4),
           "desl_r_medio": round(media([t["desl_r"] for t in trs]), 4),
           "funding_r_medio": round(media([t["funding_r"] for t in trs]), 4),
           "ambiguas_pct": round(sum(1 for t in trs if t["ambigua"]) / n * 100, 1),
           "largos_pct": round(sum(1 for t in trs if t["lado"] == "L") / n * 100, 1),
           "duracion_media_h": round(media([(t["cierre_ts"] - t["t"]) / 3600 for t in trs]), 1),
           "conclusion": "inconcluyente (n < 30 o < 20 días)" if (n < 30 or ndias < 20) else None}
    if boot:
        out["ic95_r_medio_boot_dias"] = boot_dias(trs, desde, hasta)
    return out


def por_grupo(trs, clave):
    g = {}
    for t in trs:
        g.setdefault(clave(t), []).append(t)
    return {str(k): resumen(v, boot=False) for k, v in sorted(g.items(), key=lambda x: str(x[0]))}


def anio(t):
    return datetime.fromtimestamp(t["t"], timezone.utc).year


def aleatoria(trs, iteraciones=1000, semilla=SEMILLA):
    """Misma entrada, stop, salida y costes; lado al azar (usa el R del lado opuesto ya simulado)."""
    pares = [(t["r"], t["r_opuesto"]) for t in trs if t.get("r_opuesto") is not None]
    if len(pares) < 10:
        return None
    real = media([a for a, _ in pares])
    rng = random.Random(semilla)
    ms_ = []
    for _ in range(iteraciones):
        ms_.append(media([a if rng.random() < 0.5 else b for a, b in pares]))
    ms_.sort()
    return {"n": len(pares), "r_real": round(real, 4), "r_azar_media": round(media(ms_), 4),
            "r_azar_p5": round(ms_[int(0.05 * len(ms_))], 4), "r_azar_p95": round(ms_[int(0.95 * len(ms_))], 4),
            "p_azar_mejor_o_igual": round(sum(1 for x in ms_ if x >= real) / len(ms_), 4),
            "r_lado_opuesto": round(media([b for _, b in pares]), 4)}


def cartera(trs, riesgo_pct=1.0, max_pos=3, abierto_pct=3.0, equity=232.0):
    """Cartera con los límites del piloto (1 % / 3 % / 3 posiciones, una por moneda): curva diaria realizada."""
    abiertas, saldo = [], equity
    puntos = {}
    hechas = []
    for t in sorted(trs, key=lambda x: (x["t"], -x["fuerza"])):
        for a in sorted([a for a in abiertas if a["cierre_ts"] <= t["t"]], key=lambda a: a["cierre_ts"]):
            abiertas.remove(a)
            saldo *= 1 + riesgo_pct / 100 * a["r"]
            puntos[int(a["cierre_ts"] // 86400)] = saldo
        if len(abiertas) >= max_pos or any(a["moneda"] == t["moneda"] for a in abiertas) or \
                (len(abiertas) + 1) * riesgo_pct > abierto_pct:
            continue
        abiertas.append(t)
        hechas.append(t)
    for a in sorted(abiertas, key=lambda a: a["cierre_ts"]):
        saldo *= 1 + riesgo_pct / 100 * a["r"]
        puntos[int(a["cierre_ts"] // 86400)] = saldo
    if not hechas:
        return {"operaciones": 0}
    d0 = int(min(t["t"] for t in hechas) // 86400)
    d1 = max(puntos) if puntos else d0
    serie, v = [], equity
    for d in range(d0, d1 + 1):
        v = puntos.get(d, v)
        serie.append(v)
    rets = [serie[k] / serie[k - 1] - 1 for k in range(1, len(serie))]
    pico, cmax = serie[0], 0.0
    for x in serie:
        pico = max(pico, x)
        cmax = max(cmax, 1 - x / pico)
    anos = len(serie) / 365.25
    cagr = (serie[-1] / equity) ** (1 / anos) - 1 if anos > 0 and serie[-1] > 0 else None
    m = media(rets) if rets else 0
    sd = math.sqrt(sum((x - m) ** 2 for x in rets) / (len(rets) - 1)) if len(rets) > 1 else 0
    neg = [x for x in rets if x < 0]
    sdn = math.sqrt(sum(x * x for x in neg) / len(rets)) if rets else 0
    return {"operaciones": len(hechas), "candidatas": len(trs), "final_usd": round(serie[-1], 2),
            "rentabilidad_pct": round((serie[-1] / equity - 1) * 100, 2),
            "cagr_pct": round(cagr * 100, 2) if cagr is not None else None,
            "caida_max_pct": round(cmax * 100, 2), "sharpe_anual": round(m / sd * math.sqrt(365), 3) if sd else None,
            "sortino_anual": round(m / sdn * math.sqrt(365), 3) if sdn else None,
            "calmar": round(cagr / cmax, 3) if cagr is not None and cmax else None,
            "anos": round(anos, 2), "nota": "solo resultados realizados, riesgo fijo por operación (aproximación)"}


def montecarlo(rs, n_ops, riesgo_pct, iteraciones=5000, semilla=SEMILLA):
    """Remuestreo con reemplazo de R por operación: distribución de un año de n_ops operaciones."""
    if len(rs) < 10 or n_ops < 1:
        return None
    rng = random.Random(semilla)
    finales, caidas, rachas10 = [], [], 0
    for _ in range(iteraciones):
        v = pico = 1.0
        cmax, act, mx = 0.0, 0, 0
        for _ in range(n_ops):
            r = rng.choice(rs)
            v *= 1 + riesgo_pct / 100 * r
            pico = max(pico, v)
            cmax = max(cmax, 1 - v / pico)
            act = act + 1 if r < 0 else 0
            mx = max(mx, act)
        finales.append(v - 1)
        caidas.append(cmax)
        rachas10 += mx >= 10
    finales.sort()
    caidas.sort()
    q = lambda xs, p: round(xs[int(p * (len(xs) - 1))] * 100, 2)      # noqa: E731
    return {"ops_por_ano": n_ops, "riesgo_pct": riesgo_pct, "rent_p5": q(finales, .05), "rent_p50": q(finales, .5),
            "rent_p95": q(finales, .95), "p_perder_pct": round(sum(1 for x in finales if x < 0) / len(finales) * 100, 1),
            "caida_p50": q(caidas, .5), "caida_p95": q(caidas, .95),
            "p_caida_20_pct": round(sum(1 for x in caidas if x >= 0.20) / len(caidas) * 100, 1),
            "p_racha_10_perdidas_pct": round(rachas10 / iteraciones * 100, 1)}


def holm(ps):
    orden = sorted((p, k) for k, p in ps.items() if p is not None)
    m = len(orden)
    out, maximo = {}, 0.0
    for idx, (p, k) in enumerate(orden):
        adj = min(1.0, (m - idx) * p)
        maximo = max(maximo, adj)
        out[k] = round(maximo, 4)
    return out


def comprar_mantener(btc, desde, hasta):
    ctx = btc.ctx
    ks = [k for k in range(len(ctx)) if desde <= ctx.t[k] < hasta]
    if not ks:
        return None
    p0, p1 = ctx.c[ks[0]], ctx.c[ks[-1]]
    pico, cmax = p0, 0.0
    for k in ks:
        pico = max(pico, ctx.c[k])
        cmax = max(cmax, 1 - ctx.c[k] / pico)
    anos = (ctx.t[ks[-1]] - ctx.t[ks[0]]) / (365.25 * 86400)
    cagr = (p1 / p0) ** (1 / anos) - 1
    return {"rentabilidad_pct": round((p1 / p0 - 1) * 100, 2), "cagr_pct": round(cagr * 100, 2),
            "caida_max_pct": round(cmax * 100, 2), "calmar": round(cagr / cmax, 3) if cmax else None}


def guardar_csv(nombre, trs):
    campos = ["t", "moneda", "lado", "r", "cierre_ts", "sl_pct", "motivo", "funding_r", "comisiones_r", "desl_r",
              "ambigua", "reg", "r_opuesto", "piloto"]
    with open(os.path.join(DIR_RES, nombre), "w") as fh:
        fh.write("fecha_entrada_utc," + ",".join(campos) + "\n")
        for t in trs:
            f = datetime.fromtimestamp(t["t"], timezone.utc).strftime("%Y-%m-%d %H:%M")
            fh.write(f + "," + ",".join(str(t.get(c)) for c in campos) + "\n")


# ------------------------------------------------------------------ principal
def main():
    os.makedirs(DIR_RES, exist_ok=True)
    ms = cargar()
    btc_mk = ms["BTC"]
    btc = btc_mk.ctx
    en_univ = universo(ms, 40)
    desde = min(mk.ctx.t[0] for mk in ms.values()) + 60 * TF
    hasta = btc.t[-1]
    out = {"meta": {"monedas_con_datos": len(ms), "desde": datetime.fromtimestamp(btc.t[0], timezone.utc).isoformat(),
                    "hasta": datetime.fromtimestamp(hasta, timezone.utc).isoformat(),
                    "params_ruptura": P_RUP, "salida_ruptura": S_RUP, "params_fuerza": P_FUE, "salida_fuerza": S_FUE,
                    "comisiones": [FEE_T, FEE_M], "sl_min_max": [SL_MIN, SL_MAX], "funding_max_contra_pct_h": FUND_MAX,
                    "volatilidad_extrema_atr": VOLEXT, "universo": "40 de más volumen (30 días) en cada día, Binance",
                    "semilla": SEMILLA}}
    filtros = {
        "lab": lambda e: e["univ"] and e["sl_ok"] and e["coste_ok"],
        "lab_piloto": lambda e: e["piloto"] and e["sl_ok"] and e["coste_ok"],
        "prod": lambda e: e["piloto"] and e["sl_ok"] and e["coste_ok"] and e["reg_ok"] and e["fund_ok"] and e["volext_ok"],
        "prod_sin_regimen": lambda e: e["piloto"] and e["sl_ok"] and e["coste_ok"] and e["fund_ok"] and e["volext_ok"],
        "prod_sin_funding": lambda e: e["piloto"] and e["sl_ok"] and e["coste_ok"] and e["reg_ok"] and e["volext_ok"],
        "prod_sin_volext": lambda e: e["piloto"] and e["sl_ok"] and e["coste_ok"] and e["reg_ok"] and e["fund_ok"],
        "prod_sin_slmax": lambda e: e["piloto"] and e["coste_ok"] and e["reg_ok"] and e["fund_ok"] and e["volext_ok"],
        "prod_univ_amplio": lambda e: e["univ"] and e["sl_ok"] and e["coste_ok"] and e["reg_ok"] and e["fund_ok"] and e["volext_ok"],
        "lab_mas_regimen": lambda e: e["univ"] and e["sl_ok"] and e["coste_ok"] and e["reg_ok"],
        "lab_mas_volext": lambda e: e["univ"] and e["sl_ok"] and e["coste_ok"] and e["volext_ok"],
        "lab_mas_funding": lambda e: e["univ"] and e["sl_ok"] and e["coste_ok"] and e["fund_ok"],
        "lab_sin_slmax": lambda e: e["univ"] and e["coste_ok"],
    }
    pvals = {}
    # ======================= ruptura_4h
    print("ruptura: señales", flush=True)
    sr = senales_ruptura(ms, P_RUP, en_univ, btc)
    resolver(ms, sr, S_RUP, 30)
    rup = {"senales": len(sr)}
    listas = {}
    for k, f in filtros.items():
        trs = tomar(sr, f)
        listas[k] = trs
        rup[k] = resumen(trs, desde, hasta)
        rup[k]["por_ano"] = por_grupo(trs, anio)
        rup[k]["por_lado"] = por_grupo(trs, lambda t: t["lado"])
        rup[k]["por_regimen_btc"] = por_grupo(trs, lambda t: {True: "alcista", False: "bajista"}.get(t["reg"], "?"))
        rup[k]["azar"] = aleatoria(trs)
    rup["prod"]["por_moneda"] = por_grupo(listas["prod"], lambda t: t["moneda"])
    rup["lab"]["por_salida"] = por_grupo(listas["lab"], lambda t: t["motivo"])
    rup["prod"]["por_salida"] = por_grupo(listas["prod"], lambda t: t["motivo"])
    guardar_csv("1A_bt_ruptura_prod.csv", listas["prod"])
    guardar_csv("1A_bt_ruptura_lab.csv", listas["lab"])
    pvals["H1_ruptura_prod"] = rup["prod"].get("p_dias_una_cola")
    pvals["H3_ruptura_lab"] = rup["lab"].get("p_dias_una_cola")
    # Descartes por filtro en producción (señales del piloto con sl/costes en regla)
    base_p = [e for e in sr if e["piloto"] and e["sl_ok"] and e["coste_ok"]]
    rup["descartes_filtros_piloto"] = {"senales_piloto": sum(1 for e in sr if e["piloto"]),
                                       "fuera_sl": sum(1 for e in sr if e["piloto"] and not e["sl_ok"]),
                                       "regimen": sum(1 for e in base_p if not e["reg_ok"]),
                                       "funding": sum(1 for e in base_p if not e["fund_ok"]),
                                       "volext": sum(1 for e in base_p if not e["volext_ok"])}
    # Salida: actual frente a solo stop + tiempo (mismas entradas)
    print("ruptura: salidas", flush=True)
    sr_t = [dict(e) for e in sr]
    resolver(ms, sr_t, SAL_TIEMPO, 30, opuesto=False)
    for k in ("lab", "prod"):
        a = tomar(sr, filtros[k])
        claves = {(t["moneda"], t["t"]) for t in a}
        b_map = {(e["moneda"], e["t"]): e["res"] for e in sr_t if e["res"]}
        dif = [b_map[(t["moneda"], t["t"])]["r"] - t["r"] for t in a if (t["moneda"], t["t"]) in b_map]
        pseudo = [dict(t, r=d) for t, d in zip(a, dif)]
        rup["salida_" + k] = {"actual": resumen(a, desde, hasta, boot=False),
                              "solo_stop_tiempo_mismas_entradas": resumen(
                                  [dict(t, r=b_map[(t["moneda"], t["t"])]["r"]) for t in a if (t["moneda"], t["t"]) in b_map],
                                  desde, hasta, boot=False),
                              "diferencia_tiempo_menos_actual": resumen(pseudo, desde, hasta)}
        _ = claves
    pvals["H5_salida_igual"] = None
    d = rup["salida_lab"]["diferencia_tiempo_menos_actual"]
    if d.get("t_dias") is not None:
        pvals["H5_salida_igual"] = round(2 * (1 - vd.t_cdf(abs(d["t_dias"]), d["dias"] - 1)), 4)
    # Costes x2 y política intrabar favorable
    print("ruptura: estrés", flush=True)
    for nombre, mult, pol in (("costes_x2", 2.0, "peor"), ("intrabar_favorable", 1.0, "favorable")):
        s2 = [dict(e) for e in sr]
        resolver(ms, s2, S_RUP, 30, mult, pol, opuesto=False)
        rup[nombre] = {k: resumen(tomar(s2, filtros[k]), desde, hasta, boot=False) for k in ("lab", "prod")}
    # Rejilla completa (sensibilidad / meseta) y walk-forward
    print("ruptura: rejilla", flush=True)
    rejilla = sn.combinaciones(sn.MODULOS["ruptura"]["rejilla"])
    filas = []
    por_combo = {}
    for p in rejilla:
        s3 = senales_ruptura(ms, p, en_univ, btc)
        sal = dict(C["salida"], **sn.MODULOS["ruptura"]["salida"])
        resolver(ms, s3, sal, 30, opuesto=False)
        lab_t = tomar(s3, filtros["lab"])
        prod_t = tomar(s3, filtros["prod"])
        por_combo[json.dumps(p, sort_keys=True)] = (lab_t, prod_t)
        filas.append({"params": p, "lab": resumen(lab_t, desde, hasta, boot=False),
                      "prod": resumen(prod_t, desde, hasta, boot=False)})
    rup["rejilla"] = filas
    rup["walk_forward"] = walk_forward(por_combo, desde, hasta)
    out["ruptura_4h"] = rup
    # ======================= fuerza_4h
    print("fuerza: señales", flush=True)
    puesto = tabla_fuerza(ms, P_FUE["lookback"], en_univ)
    sf = senales_fuerza(ms, P_FUE, en_univ, btc, puesto)
    resolver(ms, sf, S_FUE, sn.barras_max("fuerza", P_FUE))
    fue = {"senales": len(sf)}
    lf = {}
    for k, f in filtros.items():
        trs = tomar(sf, f)
        lf[k] = trs
        fue[k] = resumen(trs, desde, hasta)
        fue[k]["n_efectivo_rebalanceos"] = len({t["rebalanceo"] for t in trs})
        fue[k]["por_ano"] = por_grupo(trs, anio)
        fue[k]["por_lado"] = por_grupo(trs, lambda t: t["lado"])
        fue[k]["azar"] = aleatoria(trs)
    guardar_csv("1A_bt_fuerza_prod.csv", lf["prod"])
    guardar_csv("1A_bt_fuerza_lab.csv", lf["lab"])
    pvals["H2_fuerza_prod"] = fue["prod"].get("p_dias_una_cola")
    pvals["H4_fuerza_lab"] = fue["lab"].get("p_dias_una_cola")
    # Neutralidad: rebalanceos con largos y cortos a la vez
    for k in ("lab", "prod"):
        reb = {}
        for t in lf[k]:
            reb.setdefault(t["rebalanceo"], set()).add(t["lado"])
        fue[k]["rebalanceos_con_ambos_lados_pct"] = round(sum(1 for v in reb.values() if len(v) == 2) / len(reb) * 100, 1) if reb else None
    # Fase del rebalanceo (sensibilidad: misma regla, otra vela de rebalanceo)
    print("fuerza: fases", flush=True)
    fases = []
    for fase in range(0, P_FUE["rebalanceo"], 7):
        s4 = senales_fuerza(ms, P_FUE, en_univ, btc, puesto, fase)
        resolver(ms, s4, S_FUE, sn.barras_max("fuerza", P_FUE), opuesto=False)
        fases.append({"fase_velas": fase, "lab": resumen(tomar(s4, filtros["lab"]), desde, hasta, boot=False),
                      "prod": resumen(tomar(s4, filtros["prod"]), desde, hasta, boot=False)})
    fue["fases"] = fases
    s5 = [dict(e) for e in sf]
    resolver(ms, s5, S_FUE, sn.barras_max("fuerza", P_FUE), 2.0, "peor", opuesto=False)
    fue["costes_x2"] = {k: resumen(tomar(s5, filtros[k]), desde, hasta, boot=False) for k in ("lab", "prod")}
    print("fuerza: rejilla", flush=True)
    filas = []
    for p in sn.combinaciones(sn.MODULOS["fuerza"]["rejilla"]):
        pu = tabla_fuerza(ms, p["lookback"], en_univ) if p["lookback"] != P_FUE["lookback"] else puesto
        s6 = senales_fuerza(ms, p, en_univ, btc, pu)
        sal = dict(C["salida"], **sn.MODULOS["fuerza"]["salida"])
        resolver(ms, s6, sal, sn.barras_max("fuerza", p), opuesto=False)
        filas.append({"params": p, "lab": resumen(tomar(s6, filtros["lab"]), desde, hasta, boot=False),
                      "prod": resumen(tomar(s6, filtros["prod"]), desde, hasta, boot=False)})
    fue["rejilla"] = filas
    out["fuerza_4h"] = fue
    # ======================= cartera conjunta (lo que opera el simulado hoy) y referencias
    junto = sorted(listas["prod"] + lf["prod"], key=lambda t: t["t"])
    out["cartera_prod_piloto"] = cartera(junto)
    out["cartera_lab_ruptura_1pct_3pos"] = cartera(listas["lab"])
    out["cartera_lab_fuerza_1pct_3pos"] = cartera(lf["lab"])
    rcfg = {"riesgo_por_operacion_pct": 1.0, "riesgo_abierto_max_pct": 3.0, "max_posiciones_abiertas": 3,
            "max_mismo_lado": 4, "max_operaciones_dia": 12, "perdida_diaria_max_pct": 6, "perdida_semanal_max_pct": 12,
            "drawdown_max_pct": 25}
    out["cartera_produccion_bot"] = vd.cartera_produccion(junto, rcfg)
    out["comprar_mantener_btc"] = comprar_mantener(btc_mk, desde, hasta)
    out["btc_ema200_bot"] = vd.cartera_tendencia_btc(btc, desde, hasta)
    anos = (hasta - desde) / (365.25 * 86400)
    out["montecarlo"] = {
        "prod_conjunta_1pct": montecarlo([t["r"] for t in junto], max(1, int(len(junto) / anos)), 1.0),
        "lab_ruptura_1pct": montecarlo([t["r"] for t in listas["lab"]], max(1, int(len(listas["lab"]) / anos)), 1.0),
        "lab_ruptura_3pct": montecarlo([t["r"] for t in listas["lab"]], max(1, int(len(listas["lab"]) / anos)), 3.0)}
    out["operaciones_por_ano"] = {"ruptura_prod": round(len(listas["prod"]) / anos, 1),
                                  "fuerza_prod": round(len(lf["prod"]) / anos, 1),
                                  "ruptura_lab": round(len(listas["lab"]) / anos, 1),
                                  "fuerza_lab": round(len(lf["lab"]) / anos, 1)}
    out["contrastes"] = {"p_una_cola_por_dias": pvals, "holm": holm(pvals),
                         "variantes_probadas": len(filtros) * 2 + 16 * 2 + 24 * 2 + len(range(0, 84, 7)) * 2,
                         "nota": "H5 es bilateral; las demás, una cola (R > 0)"}
    json.dump(out, open(os.path.join(DIR_RES, "1A_backtest_resumen.json"), "w"), indent=1, ensure_ascii=False)
    print("hecho", flush=True)


def walk_forward(por_combo, desde, hasta, ent_dias=365, prueba_dias=182, min_ops=30):
    """Elige cada semestre la combinación con mejor R medio en los 365 días anteriores (n ≥ 30) y la prueba en los
    182 siguientes; concatena las pruebas. Una versión para la población del laboratorio y otra para la de producción."""
    out = {}
    for idx, nombre in ((0, "lab"), (1, "prod")):
        t0 = desde + ent_dias * 86400
        oos, elecciones = [], []
        while t0 < hasta:
            t1 = min(t0 + prueba_dias * 86400, hasta)
            mejor, mejor_r = None, None
            for k, v in por_combo.items():
                ent = [t for t in v[idx] if t0 - ent_dias * 86400 <= t["t"] and t["cierre_ts"] <= t0]
                if len(ent) < min_ops:
                    continue
                r = media([t["r"] for t in ent])
                if mejor_r is None or r > mejor_r:
                    mejor, mejor_r = k, r
            if mejor is not None:
                prueba = [t for t in por_combo[mejor][idx] if t0 <= t["t"] < t1]
                oos += prueba
                elecciones.append({"desde": datetime.fromtimestamp(t0, timezone.utc).date().isoformat(),
                                   "params": json.loads(mejor), "r_entrenamiento": round(mejor_r, 4),
                                   "prueba": resumen(prueba, boot=False)})
            t0 = t1
        out[nombre] = {"elecciones": elecciones, "oos_concatenado": resumen(oos, boot=True) if oos else {"n": 0}}
    return out


if __name__ == "__main__":
    main()
