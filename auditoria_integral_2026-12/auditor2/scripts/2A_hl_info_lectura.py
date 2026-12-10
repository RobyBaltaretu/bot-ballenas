"""2A (auditor 2): comprobaciones de SOLO LECTURA contra POST https://api.hyperliquid.xyz/info (tipos públicos permitidos
por el encargo: meta, metaAndAssetCtxs, l2Book, candleSnapshot, fundingHistory). Nunca /exchange, nunca direcciones de
usuario. Pocas peticiones (~10, peso total < 400 de 1200/min) con pausas.

Uso: python 2A_hl_info_lectura.py <ruta_repo_o_copia>   (solo para importar estrategia.redondear_precio)
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

URL = "https://api.hyperliquid.xyz/info"
MONEDAS = ["BTC", "ETH", "SOL", "HYPE", "ZEC", "TRUMP", "NEAR", "XMR", "WLFI", "XRP"]


def post(cuerpo):
    """Con 429 (la IP de salida es compartida) espera 30/60/90 s y reintenta; nunca insiste más de 3 veces."""
    for espera in (30, 60, 90, None):
        req = urllib.request.Request(URL, data=json.dumps(cuerpo).encode(),
                                     headers={"Content-Type": "application/json", "User-Agent": "auditoria-lectura"})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                out = json.loads(r.read())
            time.sleep(2.0)
            return out
        except urllib.error.HTTPError as e:
            if e.code != 429 or espera is None:
                raise
            time.sleep(espera)


def main():
    repo = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
    sys.path.insert(0, repo)
    from estrategia import redondear_precio
    res = {"consultado_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    meta, ctxs = post({"type": "metaAndAssetCtxs"})
    uni = meta["universe"]
    res["universo_perps"] = len(uni)
    res["campos_ctx"] = sorted(ctxs[0].keys())
    filas = []
    for a, x in zip(uni, ctxs):
        if a["name"] not in MONEDAS:
            continue
        mark, mid, orac = float(x["markPx"]), float(x.get("midPx") or 0) or None, float(x["oraclePx"])
        filas.append({"moneda": a["name"], "szDecimals": a["szDecimals"], "maxLeverage": a["maxLeverage"],
                      "marginTableId": a.get("marginTableId"), "funding_predicho_h": float(x["funding"]),
                      "mark_vs_mid_pb": round((mark / mid - 1) * 1e4, 2) if mid else None,
                      "oraculo_vs_mark_pb": round((orac / mark - 1) * 1e4, 2)})
    res["piloto"] = filas
    # Funding: el predicho (ctx.funding, lo que usa papel._funding) frente al último PAGADO (fundingHistory)
    fin = int(time.time() * 1000)
    fh = post({"type": "fundingHistory", "coin": "BTC", "startTime": fin - 60 * 86400 * 1000})
    res["fundingHistory_BTC_60d"] = {"n_devueltos": len(fh), "primero": fh[0]["time"] if fh else None,
                                     "ultimo": fh[-1]["time"] if fh else None,
                                     "horas_cubiertas": round((fh[-1]["time"] - fh[0]["time"]) / 3.6e6, 1) if fh else None}
    comp = []
    for m in ("BTC", "HYPE", "TRUMP"):
        h = post({"type": "fundingHistory", "coin": m, "startTime": fin - 6 * 3600 * 1000})
        pred = next(f["funding_predicho_h"] for f in filas if f["moneda"] == m)
        comp.append({"moneda": m, "pagados_ult_6h": [float(z["fundingRate"]) for z in h][-6:], "predicho_ahora": pred})
    res["funding_predicho_vs_pagado"] = comp
    # Velas de 1 min: tope por respuesta (papel._recuperar_hueco y _funding_perdido piden rangos largos)
    v = post({"type": "candleSnapshot", "req": {"coin": "BTC", "interval": "1m", "startTime": fin - 5 * 86400 * 1000,
                                                "endTime": fin}})
    res["candleSnapshot_1m_5dias"] = {"pedidas_aprox": 5 * 1440, "devueltas": len(v),
                                      "desde": v[0]["t"] if v else None, "hasta": v[-1]["t"] if v else None,
                                      "devuelve_las_mas_recientes": bool(v) and fin - v[-1]["t"] < 5 * 60_000}
    # Libro: niveles visibles y agregado
    for m, sig in (("BTC", None), ("ZEC", None), ("ZEC", 3)):
        c = {"type": "l2Book", "coin": m}
        if sig:
            c["nSigFigs"] = sig
        b = post(c)
        res[f"l2Book_{m}_{sig or 'completo'}"] = {"niveles_bid": len(b["levels"][0]), "niveles_ask": len(b["levels"][1]),
                                                   "mejor_bid": b["levels"][0][0]["px"], "mejor_ask": b["levels"][1][0]["px"]}
    # Redondeo de precios del bot frente a la regla de HL (5 cifras significativas y 6 - szDecimals decimales)
    malos = []
    for f in filas:
        dec = f["szDecimals"]
        for px in (12345.678, 1.234567, 0.0123456, 98765.4321, 3.14159265):
            r = redondear_precio(px, dec)
            s = repr(r)
            decs = len(s.split(".")[1].rstrip("0")) if "." in s and "e" not in s else 0
            entero = float(r).is_integer()
            sig = len(s.replace(".", "").replace("-", "").lstrip("0").rstrip("0")) if "e" not in s else None
            if not entero and (decs > 6 - dec or (sig is not None and sig > 5)):
                malos.append({"moneda": f["moneda"], "px": px, "redondeado": r})
    res["redondear_precio_fuera_de_regla"] = malos
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
