"""Control LIMPIO de entrada al azar para la agresiva v5 (auditor 1, parte 1B).

Los dos controles de entrada aleatoria de 1B_backtest_agresiva.py están condicionados a la señal:
  - «mismo día»: el día se eligió porque hubo ruptura (mira el futuro);
  - «7 días previos»: el precio de la vela elegida está, por construcción, por debajo del máximo de 20 velas que la
    señal rompe después, y la operación simulada puede atravesar esa subida (también sesgado al alza).
Aquí, por cada señal v5 (largo, stop ≥ 2 %), se elige una vela al azar de TODA la historia de la misma moneda en la que
la moneda estaba en el universo (independiente de la hora de la señal), con el mismo lado y el mismo stop %, y se simula
con la misma función. Resultado: R medio de «comprar en cualquier momento con la misma salida».
Uso: python 1B_control_incondicional.py <dir_velas> <bt_agresiva.json> <salida.json> [semilla]
"""
import json
import os
import random
import sys
import types

AQUI = os.path.dirname(os.path.abspath(__file__))
# 1B_backtest_agresiva.py llama a main() al final sin guarda: se carga su código sin esa última llamada.
_src = open(os.path.join(AQUI, "1B_backtest_agresiva.py")).read().rstrip()
assert _src.endswith("main()")
bt = types.ModuleType("bt")
exec(compile(_src[: -len("main()")], "1B_backtest_agresiva.py", "exec"), bt.__dict__)


def resumen(xs, dias, reps=3000, semilla=7):
    """Media, t ingenua e IC 95 % por bootstrap de días (como 1B_analisis_backtest_agresiva.boot)."""
    n = len(xs)
    m = sum(xs) / n
    sd = (sum((x - m) ** 2 for x in xs) / (n - 1)) ** 0.5
    por = {}
    for x, d in zip(xs, dias):
        a = por.setdefault(d, [0.0, 0])
        a[0] += x
        a[1] += 1
    ks = list(por.values())
    rnd = random.Random(semilla)
    meds = []
    for _ in range(reps):
        s = c = 0
        for _ in ks:
            a, b = ks[rnd.randrange(len(ks))]
            s += a
            c += b
        meds.append(s / c)
    meds.sort()
    return {"n": n, "media": round(m, 4), "t_ingenua": round(m / (sd / n ** 0.5), 2),
            "acierto_pct": round(100 * sum(1 for x in xs if x > 0) / n, 1), "dias": len(por),
            "ic95_dias": [round(meds[int(0.025 * reps)], 4), round(meds[int(0.975 * reps)], 4)]}


def main():
    dird, fbt, salida = sys.argv[1:4]
    rnd = random.Random(int(sys.argv[4]) if len(sys.argv) > 4 else 7)
    filas = json.load(open(fbt))["filas"]
    v5 = [f for f in filas if f["lado"] == 1 and f["stop"] >= 2.0]
    monedas = sorted({f["m"] for f in v5})
    # universo (misma regla que el backtest)
    vol = {}
    for m in sorted(x[:-5] for x in os.listdir(dird) if x.endswith(".json")):
        for b in json.load(open(os.path.join(dird, m + ".json"))):
            vol.setdefault(b[0] // bt.DIA, {}).setdefault(m, 0.0)
            vol[b[0] // bt.DIA][m] += b[5]
    universo = {}
    for d in sorted(vol):
        tot = {}
        for dd in range(d - 7, d):
            for m, v in vol.get(dd, {}).items():
                tot.setdefault(m, []).append(v)
        cand = sorted(((sum(v) / 7, m) for m, v in tot.items() if len(v) == 7 and sum(v) / 7 >= 20e6), reverse=True)
        universo[d] = {m for _, m in cand[:25]}
    out = []
    for m in monedas:
        bars = json.load(open(os.path.join(dird, m + ".json")))
        T = [b[0] for b in bars]; O = [b[1] for b in bars]; H = [b[2] for b in bars]
        L = [b[3] for b in bars]; C = [b[4] for b in bars]
        n = len(C)
        validas = [i for i in range(59, n - 1) if m in universo.get(T[i] // bt.DIA, ()) and T[i + 1] - T[i] == bt.Q]
        for f in (x for x in v5 if x["m"] == m):
            i = rnd.choice(validas)
            ent = O[i + 1] * (1 + bt.DESL)
            r = bt.simular(O, H, L, C, i + 1, 1, ent, ent * f["stop"] / 100)
            out.append({"m": m, "t": T[i], "t_senal": f["t"], "r": r, "r_senal": f["r"]})
    res = {"control_incondicional": resumen([x["r"] for x in out], [x["t"] // bt.DIA for x in out]),
           "senales_v5": resumen([x["r_senal"] for x in out], [x["t_senal"] // bt.DIA for x in out])}
    json.dump({"resumen": res, "filas": out}, open(salida, "w"))
    print(json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    main()
