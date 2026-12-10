"""3A: ¿laboratorio.con_aprendizaje sigue funcionando tras P01-T08 (Memoria.valorar retirado)?
Se ejecuta en una COPIA privada del repositorio: python 3A_lab_con_aprendizaje.py <ruta_copia>. Sin red."""
import json, sys, traceback
sys.path.insert(0, sys.argv[1])
import os; os.chdir(sys.argv[1])
import laboratorio, configuracion
try:
    c = configuracion.cargar("config.json")
except Exception:  # noqa: BLE001
    c = None
if c is None:
    c = json.load(open("config.json"))
    for k, v in configuracion.DEFECTOS.items():
        if isinstance(v, dict):
            c[k] = dict(v, **(c.get(k) or {}))
        else:
            c.setdefault(k, v)
todos = [{"t": 1000 + i * 3600, "cierre_ts": 1000 + i * 3600 + 1800, "moneda": "BTC", "lado": "L",
          "rasgos": {"x": 0.1 * i}, "r": 0.5 if i % 2 else -1.0} for i in range(40)]
res = {"aprendizaje.activo": c["aprendizaje"].get("activo", True)}
try:
    out = laboratorio.con_aprendizaje("ruptura_4h", todos, 1000 + 20 * 3600, c)
    res["resultado"] = f"OK, {len(out)} filtradas"
except Exception as e:  # noqa: BLE001
    res["resultado"] = f"EXCEPCION {type(e).__name__}: {e}"
    res["traza"] = traceback.format_exc().splitlines()[-4:]
import aprendizaje
res["Memoria_tiene_valorar"] = hasattr(aprendizaje.Memoria, "valorar")
print(json.dumps(res, ensure_ascii=False, indent=1))
