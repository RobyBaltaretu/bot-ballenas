"""Compara, moneda a moneda, las operaciones de la implementación independiente del auditor (1B_tmi_independiente.py)
con las ops_a del backtest del bot (scratchpad/tmi/tmi_historia.json). Solo lee archivos.
Uso: python 1B_comparar_paridad.py <tmi_historia.json> <dir_velas> <salida.json> [empate] MONEDA...
"""
import json
import os
import sys
import importlib.util

aqui = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("ind", os.path.join(aqui, "1B_tmi_independiente.py"))
ind = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ind)

hist, dird, salida, empate = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
monedas = sys.argv[5:]
def norm(m):
    """Etiqueta del bot (texto del Pine) -> etiqueta corta del auditor."""
    if m.startswith("rest out at breakeven") or m == "Breakeven":
        return "Breakeven"
    if m.startswith("Target"):
        return "Target"
    if m.startswith("Too fast"):
        return "Too fast"
    return m


ops_bot = json.load(open(hist))["ops_a"]
res = {"empate_pivote": empate, "monedas": {}, "total": {}}
tot = dict(bot=0, aud=0, coinciden=0, solo_bot=0, solo_aud=0, campos_distintos=0)
ejemplos = []
for m in monedas:
    bars = [b[:5] for b in json.load(open(os.path.join(dird, m + ".json")))]
    mias = ind.correr(bars, empate)
    suyas = [o for o in ops_bot if o["simbolo"] == m]
    km = {(o["t_ruptura"], o["lado"]): o for o in mias}
    ks = {(o["t_ruptura"], o["lado"]): o for o in suyas}
    com = set(km) & set(ks)
    dif = 0
    for k in sorted(com):
        a, b = km[k], ks[k]
        malos = []
        for c in ("t_entrada", "t_salida"):
            if a[c] != b[c]:
                malos.append(c)
        if a["motivo"] != norm(b["motivo"]):
            malos.append("motivo")
        for c in ("entrada", "stop", "salida"):
            if abs(a[c] - b[c]) > 1e-9 * max(1, abs(b[c])):
                malos.append(c)
        if abs(a["r"] - b["r"]) > 1e-3:
            malos.append("r")
        if malos:
            dif += 1
            if len(ejemplos) < 40:
                ejemplos.append({"moneda": m, "clave": k, "campos": malos, "aud": a, "bot": b})
    sb = sorted(set(ks) - set(km))
    sa = sorted(set(km) - set(ks))
    for k in sb[:5]:
        ejemplos.append({"moneda": m, "solo_bot": ks[k]})
    for k in sa[:5]:
        ejemplos.append({"moneda": m, "solo_aud": km[k]})
    r = dict(bot=len(suyas), aud=len(mias), coinciden=len(com), solo_bot=len(sb), solo_aud=len(sa),
             campos_distintos=dif, r_bot=round(sum(o["r"] for o in suyas), 4), r_aud=round(sum(o["r"] for o in mias), 4))
    res["monedas"][m] = r
    for c in tot:
        tot[c] += r[c]
    print(m, r, flush=True)
res["total"] = tot
res["ejemplos"] = ejemplos
json.dump(res, open(salida, "w"), indent=1, default=str)
print("TOTAL", tot)
