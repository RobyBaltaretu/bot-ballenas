"""¿Da ZonaFija (respaldo de pine.py en Windows sin tzdata) las mismas ventanas de sesión que zoneinfo? Usa una COPIA de
agresiva/tmi/pine.py. Uso: python 1B_zonafija_vs_zoneinfo.py <ruta_copia_pine.py>"""
import datetime as dt
import importlib.util
import sys
from zoneinfo import ZoneInfo

spec = importlib.util.spec_from_file_location("pc", sys.argv[1])
pc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pc)
SES = [(1, "0900-1000", "Asia/Tokyo"), (2, "0800-0900", "Europe/London"), (4, "0930-1030", "America/New_York")]
dif = 0
dias = 0
for d in range(19358, 20820):          # 2023-01-01 .. 2027-01-01
    dias += 1
    base = dt.date(1970, 1, 1) + dt.timedelta(days=d)
    for i, s, tz in SES:
        h0, m0, h1, m1 = int(s[:2]), int(s[2:4]), int(s[5:7]), int(s[7:9])
        for z in (ZoneInfo(tz),):
            a = dt.datetime(base.year, base.month, base.day, h0, m0, tzinfo=z).timestamp()
            f = pc.ZonaFija(tz)
            b = dt.datetime(base.year, base.month, base.day, h0, m0, tzinfo=f).timestamp()
            if a != b:
                dif += 1
                print("distinto", base, tz, a, b)
print("dias", dias, "ventanas distintas", dif)
