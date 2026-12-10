"""Control de sensibilidad del comparador: si la implementación independiente se altera a propósito (una regla del Pine
cambiada), la comparación con ops_a del bot DEBE dejar de coincidir. Si siguiera coincidiendo, la prueba de paridad no
probaría nada. Solo lee archivos. Uso: python 1B_mutaciones_paridad.py <tmi_historia.json> <dir_velas> MONEDA...
"""
import importlib.util
import json
import os
import sys

aqui = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("ind", os.path.join(aqui, "1B_tmi_independiente.py"))
ind = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ind)

ops = json.load(open(sys.argv[1]))["ops_a"]
MUT = {
    "maxWait=5": dict(maxWait=5),
    "zoneMove=1.4": dict(zoneMove=1.4),
    "sesiones en UTC fijo (sin horario de verano)": dict(tzLon="UTC", ssLon=(8, 0, 9, 0), tzNyse="UTC",
                                                         ssNyse=(14, 30, 15, 30), tzAsia="UTC", ssAsia=(0, 0, 1, 0)),
    "proxAtr=0.30": dict(proxAtr=0.30),
    "mergeAtr=0.10": dict(mergeAtr=0.10),
}
res = {}
for nombre, cambio in MUT.items():
    p = dict(ind.P)
    p.update(cambio)
    tot = dict(bot=0, aud=0, coinciden_exactas=0)
    for m in sys.argv[3:]:
        bars = [b[:5] for b in json.load(open(os.path.join(sys.argv[2], m + ".json")))]
        mias = {(o["t_ruptura"], o["lado"], o["t_salida"], round(o["r"], 3)) for o in ind.correr(bars, "nuevo", p)}
        suyas = {(o["t_ruptura"], o["lado"], o["t_salida"], round(o["r"], 3)) for o in ops if o["simbolo"] == m}
        tot["bot"] += len(suyas)
        tot["aud"] += len(mias)
        tot["coinciden_exactas"] += len(mias & suyas)
    res[nombre] = tot
    print(nombre, tot, flush=True)
json.dump(res, open(os.path.join(aqui, "..", "resultados", "1B_paridad_mutaciones.json"), "w"), indent=1)
