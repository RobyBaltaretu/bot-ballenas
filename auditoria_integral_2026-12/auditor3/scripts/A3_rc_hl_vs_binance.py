"""A3_rc_hl_vs_binance.py — Auditor 3, revisión cruzada. ¿Vale Binance como sustituto de Hyperliquid en los backtests
de A1 (1A_backtest.py, 1B_backtest_agresiva.py)? Compara, en el periodo en que hay velas de 15 min de LOS DOS
mercados (HL: 5 000 velas públicas de candleSnapshot ≈ 52 días; Binance USDT-M), los 10 mercados del piloto:
  1) rentabilidad de 4 h (correlación) y diferencia de cierres;
  2) extremos de cada vela de 4 h (máximo/mínimo) en pb: lo que decide si salta un stop;
  3) acuerdo en «¿salta un stop a X % de la apertura?» (largo y corto) por vela de 4 h y de 15 min;
  4) señales de senales.m_ruptura (parámetros del laboratorio 29/11) calculadas con cada fuente.
Solo lectura; sin red. Importa senales.py de una COPIA privada del repositorio.
Uso: python A3_rc_hl_vs_binance.py <copia_repo> <dir_hl_15m> <dir_bn_15m> <salida.json>
"""
import json, os, statistics, sys

COPIA, DHL, DBN, SAL = sys.argv[1:5]
sys.path.insert(0, COPIA)
import senales as sn  # noqa: E402

PILOTO = ["BTC", "ETH", "SOL", "HYPE", "ZEC", "TRUMP", "NEAR", "XMR", "WLFI", "XRP"]
M15, H4 = 15 * 60 * 1000, 4 * 3600 * 1000
P = json.load(open(os.path.join(COPIA, "estrategia_elegida.json")))["resultados"]["ruptura_4h"]["params"]


def cargar(p):
    return {int(r[0]): r for r in json.load(open(p))}


def agrupar(f, ts):
    out = {}
    for t in ts:
        k = t // H4 * H4
        out.setdefault(k, []).append(f[t])
    velas = {}
    for k, rs in out.items():
        if len(rs) != 16:
            continue
        rs.sort(key=lambda r: r[0])
        velas[k] = (rs[0][1], max(r[2] for r in rs), min(r[3] for r in rs), rs[-1][4])
    return velas


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * len(xs)))] if xs else None


res = {"params_ruptura": P, "mercados": {}}
tot = {"stop4h": {}, "stop15": {}}
for m in PILOTO:
    hl, bn = cargar(os.path.join(DHL, m + ".json")), cargar(os.path.join(DBN, m + ".json"))
    comunes = sorted(set(hl) & set(bn))
    if len(comunes) < 500:
        res["mercados"][m] = {"comunes_15m": len(comunes)}
        continue
    a, b = agrupar(hl, comunes), agrupar(bn, comunes)
    ks = sorted(set(a) & set(b))
    ra, rb, dc, dh, dl = [], [], [], [], []
    for k0, k1 in zip(ks, ks[1:]):
        if k1 - k0 == H4:
            ra.append(a[k1][3] / a[k0][3] - 1)
            rb.append(b[k1][3] / b[k0][3] - 1)
    for k in ks:
        dc.append((a[k][3] / b[k][3] - 1) * 1e4)
        dh.append((a[k][1] / a[k][0] - b[k][1] / b[k][0]) * 1e4)   # recorrido al alza desde la apertura propia
        dl.append((b[k][2] / b[k][0] - a[k][2] / a[k][0]) * 1e4)   # >0: HL baja MÁS que Binance desde su apertura
    corr = statistics.correlation(ra, rb) if len(ra) > 10 else None
    # acuerdo de stops: stop a s % de la apertura de cada vela (largo: mínimo; corto: máximo)
    def acuerdo(vh, vb, claves, tag):
        for s in (0.5, 1.0, 2.0, 3.0):
            d = tot[tag].setdefault(str(s), {"n": 0, "solo_hl": 0, "solo_bn": 0, "ambos": 0})
            for k in claves:
                for lado in ("L", "S"):
                    if lado == "L":
                        x = vh[k][2] <= vh[k][0] * (1 - s / 100)
                        y = vb[k][2] <= vb[k][0] * (1 - s / 100)
                    else:
                        x = vh[k][1] >= vh[k][0] * (1 + s / 100)
                        y = vb[k][1] >= vb[k][0] * (1 + s / 100)
                    d["n"] += 1
                    d["ambos"] += x and y
                    d["solo_hl"] += x and not y
                    d["solo_bn"] += y and not x
    acuerdo(a, b, ks, "stop4h")
    v15a = {t: (hl[t][1], hl[t][2], hl[t][3], hl[t][4]) for t in comunes}
    v15b = {t: (bn[t][1], bn[t][2], bn[t][3], bn[t][4]) for t in comunes}
    acuerdo(v15a, v15b, comunes, "stop15")
    # señales de ruptura con cada fuente (solo velas de 4 h consecutivas y completas en las dos)
    def ctx(v):
        return sn.Contexto([{"t": k, "o": v[k][0], "h": v[k][1], "l": v[k][2], "c": v[k][3]} for k in ks])
    ca, cb = ctx(a), ctx(b)
    sa, sb = {}, {}
    for i in range(len(ks)):
        x, y = sn.m_ruptura(ca, i, P), sn.m_ruptura(cb, i, P)
        if x:
            sa[ks[i]] = (x["lado"], round(x["sl_pct"], 3))
        if y:
            sb[ks[i]] = (y["lado"], round(y["sl_pct"], 3))
    evaluables = max(0, len(ks) - (max(P["n"], P["ema"]) + 5))
    res["mercados"][m] = {
        "comunes_15m": len(comunes), "desde": min(comunes), "hasta": max(comunes), "velas_4h": len(ks),
        "velas_4h_evaluables_ruptura": evaluables,
        "corr_rent_4h": round(corr, 4) if corr is not None else None,
        "dif_cierre_pb_mediana": round(statistics.median(dc), 2), "dif_cierre_pb_p95_abs": round(pct([abs(x) for x in dc], .95), 2),
        "exceso_max_hl_pb": {"p50": round(pct(dh, .5), 2), "p95": round(pct(dh, .95), 2)},
        "exceso_min_hl_pb": {"p50": round(pct(dl, .5), 2), "p95": round(pct(dl, .95), 2)},
        "senales_hl": len(sa), "senales_bn": len(sb), "iguales": sum(1 for k in sa if sb.get(k, (None,))[0] == sa[k][0]),
        "solo_hl": sorted(k for k in sa if k not in sb), "solo_bn": sorted(k for k in sb if k not in sa),
    }
res["acuerdo_stops"] = tot
sh = sum(v.get("senales_hl", 0) for v in res["mercados"].values())
sb_ = sum(v.get("senales_bn", 0) for v in res["mercados"].values())
ig = sum(v.get("iguales", 0) for v in res["mercados"].values())
res["senales_total"] = {"hl": sh, "bn": sb_, "iguales": ig, "jaccard": round(ig / max(1, sh + sb_ - ig), 3)}
json.dump(res, open(SAL, "w"), indent=1, default=str)
print(json.dumps({k: v for k, v in res.items() if k != "mercados"}, indent=1))
for m, v in res["mercados"].items():
    print(m, {k: v.get(k) for k in ("comunes_15m", "velas_4h_evaluables_ruptura", "corr_rent_4h", "dif_cierre_pb_p95_abs", "exceso_min_hl_pb", "exceso_max_hl_pb", "senales_hl", "senales_bn", "iguales")})
