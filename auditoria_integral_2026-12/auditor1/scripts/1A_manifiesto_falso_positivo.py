"""1A: reproduce que manifiesto_datos.construir marca «historia cambiada» sin que cambie ningún dato.
Dos ejecuciones del laboratorio con la MISMA serie sintética y ventana móvil (como el laboratorio: 4 años hasta hoy),
separadas una semana. Ningún precio cambia; solo se mueve la ventana. Uso: python 1A_manifiesto_falso_positivo.py <copia>"""
import sys, json, types, datetime as dtm
sys.path.insert(0, sys.argv[1])
import manifiesto_datos as md

def serie_completa(t0, t1, paso=3600):
    t = list(range(int(t0), int(t1) + 1, paso))
    return {x: (100 + (x // 3600) % 7) for x in t}          # precio determinista: el mismo para cada hora

def mercado(datos, t0, t1):
    ts = [x for x in sorted(datos) if t0 <= x <= t1]
    c = [datos[x] for x in ts]
    ctx = types.SimpleNamespace(t=ts, o=c, h=c, l=c, c=c)
    return types.SimpleNamespace(ctx=ctx, intervalo="1h", moneda="BTC", funding=None)

ts = lambda *a: dtm.datetime(*a, tzinfo=dtm.timezone.utc).timestamp()
datos = serie_completa(ts(2022, 11, 1), ts(2026, 12, 31))
a = md.construir({"1h": [mercado(datos, ts(2022, 11, 29, 3), ts(2026, 11, 29, 3))]})
b = md.construir({"1h": [mercado(datos, ts(2022, 12, 6, 3), ts(2026, 12, 6, 3))]}, anterior=a)
print(json.dumps(b["resumen"]["historia_cambiada"], ensure_ascii=False))
