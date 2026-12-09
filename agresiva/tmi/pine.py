"""Primitivas de Pine Script v6 que usa el indicador, en Python puro y con estado serializable (dict/listas).

Convenciones:
  - `na` es None. Toda comparación con None da False, como en Pine (con bool no puede haber na).
  - Las velas son listas [t_apertura_ms, o, h, l, c].
  - Los marcos temporales se alinean en UTC, que es como TradingView alinea los de cripto (sesión 24x7, zona Etc/UTC):
    D a las 00:00, 240 a las 00/04/08…, 60 en punto y W desde el lunes a las 00:00.

Comportamientos medidos en TradingView que se reproducen (documentados por pynecore 6.16.3, un intérprete de Pine de
código abierto que los midió contra TradingView; aquí no se copia su código, solo el comportamiento):
  - ta.rma: semilla = SMA de las primeras `length` entradas; después (prev * (length - 1) + x) / length.
  - ta.atr(length) = ta.rma(ta.tr(true), length): en la primera vela el rango verdadero es high - low.
  - ta.pivothigh/pivotlow(src, L, L): la vela central es pivote si es el extremo de la ventana de 2L+1 velas y, entre
    iguales, gana la MÁS NUEVA (central > todas las posteriores y >= todas las anteriores).
  - time(tf, "HHMM-HHMM", tz): la vela está en la sesión si su hora de apertura cae en [inicio, fin) leída en la zona
    horaria de la sesión (con su horario de verano); una sesión sin días vale todos los días.
"""

import datetime as _dt
try:
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
except ImportError:                       # pragma: no cover
    ZoneInfo, ZoneInfoNotFoundError = None, Exception

MIN_MS = 60_000
DIA_MS = 86_400_000
_MIN = {"1": 1, "5": 5, "15": 15, "30": 30, "60": 60, "120": 120, "240": 240, "D": 1440, "1D": 1440, "W": 10080, "1W": 10080}


def minutos(tf):
    if tf not in _MIN:
        raise ValueError(f"marco temporal no soportado: {tf}")
    return _MIN[tf]


def tf_ok(tf, chart_tf):
    """f_tfOk: el marco pedido es MAYOR que el del gráfico."""
    return minutos(tf) > minutos(chart_tf)


def tf_label(tf):
    """f_tfLabel (línea 290)."""
    m = minutos(tf)
    if m < 60:
        return f"{m}m"
    if m < 1440:
        return f"{round(m / 60)}H"
    if m == 1440:
        return "D"
    if m < 10080:
        return f"{round(m / 1440)}D"
    if m == 10080:
        return "W"
    return f"{round(m / 10080)}W"


def inicio_tf(t_ms, tf):
    """Apertura (ms) de la vela de marco `tf` que contiene t_ms, alineada en UTC (semana desde el lunes)."""
    m = minutos(tf)
    if m == 10080:
        d = t_ms // DIA_MS
        return (d - (d + 3) % 7) * DIA_MS          # 01/01/1970 fue jueves: (d + 3) % 7 == 0 los lunes
    paso = m * MIN_MS
    return t_ms - t_ms % paso


def dia_utc(t_ms):
    return t_ms // DIA_MS


# ---------------------------------------------------------------- medias y rango verdadero
def rma_nuevo():
    return {"n": 0, "suma": 0.0, "v": None}


def rma_paso(st, x, length):
    """ta.rma con semilla SMA. Devuelve el valor (None hasta tener `length` entradas)."""
    if x is None:
        return st["v"]
    if st["v"] is None:
        st["n"] += 1
        st["suma"] += x
        if st["n"] >= length:
            st["v"] = st["suma"] / length
        return st["v"]
    st["v"] = (st["v"] * (length - 1) + x) / length
    return st["v"]


def atr_nuevo():
    return {"rma": rma_nuevo(), "pc": None}


def atr_paso(st, h, l, c, length=14):
    """ta.atr(length) sobre la vela (h, l, c); `pc` es el cierre anterior."""
    tr = (h - l) if st["pc"] is None else max(h - l, abs(h - st["pc"]), abs(l - st["pc"]))
    st["pc"] = c
    return rma_paso(st["rma"], tr, length)


# ---------------------------------------------------------------- pivotes
def pivote_alto(vals, L):
    """ta.pivothigh(src, L, L) evaluado en la última vela: `vals` son las 2L+1 últimas (de antigua a nueva)."""
    if len(vals) < 2 * L + 1:
        return None
    w = vals[-(2 * L + 1):]
    c = w[L]
    if any(v is None for v in w):
        return None
    if all(c >= v for v in w[:L]) and all(c > v for v in w[L + 1:]):
        return c
    return None


def pivote_bajo(vals, L):
    if len(vals) < 2 * L + 1:
        return None
    w = vals[-(2 * L + 1):]
    c = w[L]
    if any(v is None for v in w):
        return None
    if all(c <= v for v in w[:L]) and all(c < v for v in w[L + 1:]):
        return c
    return None


def escalera_nueva():
    return {"h1": None, "h2": None, "l1": None, "l2": None}


def escalera_paso(st, altos, bajos, L):
    """f_stair (línea 353) en la última vela. `altos`/`bajos`: highs y lows hasta esa vela (antigua → nueva)."""
    ph = pivote_alto(altos, L)
    pl = pivote_bajo(bajos, L)
    if ph is not None:
        st["h2"], st["h1"] = st["h1"], ph
    if pl is not None:
        st["l2"], st["l1"] = st["l1"], pl
    if st["h2"] is None or st["l2"] is None:
        return None
    if st["h1"] > st["h2"] and st["l1"] > st["l2"]:
        return 1
    if st["h1"] < st["h2"] and st["l1"] < st["l2"]:
        return -1
    return 0


def giro_cuerpo(velas, n):
    """f_bodyPiv(n) (línea 334) en la última vela de `velas` (antigua → nueva). Devuelve (techo, suelo) o None.
    Techo: n velas verdes y después n rojas (las n más nuevas rojas), en el cuerpo más alto. Suelo, al revés."""
    if len(velas) < 2 * n:
        return None, None
    es_res = es_sup = True
    hi_b = lo_b = None
    for i in range(2 * n):
        _, o, _, _, c = velas[-1 - i]
        verde, roja = c > o, c < o
        if i < n:
            es_res = es_res and roja
            es_sup = es_sup and verde
        else:
            es_res = es_res and verde
            es_sup = es_sup and roja
        hi_b = max(o, c) if hi_b is None else max(hi_b, o, c)
        lo_b = min(o, c) if lo_b is None else min(lo_b, o, c)
    return (hi_b if es_res else None), (lo_b if es_sup else None)


# ---------------------------------------------------------------- zonas horarias
def _domingo(anio, mes, n):
    """n-ésimo domingo del mes (n = -1: el último)."""
    if n > 0:
        d = _dt.date(anio, mes, 1)
        d += _dt.timedelta(days=(6 - d.weekday()) % 7)
        return d + _dt.timedelta(weeks=n - 1)
    d = _dt.date(anio + (mes == 12), mes % 12 + 1, 1) - _dt.timedelta(days=1)
    return d - _dt.timedelta(days=(d.weekday() - 6) % 7)


class ZonaFija(_dt.tzinfo):
    """Respaldo para Windows sin base de zonas (sin el paquete tzdata, zoneinfo no encuentra ninguna zona; por lo mismo
    calendario_macro.py no la usa). Solo las tres zonas del preset ORIGINAL, con la regla de cambio de hora vigente:
    Japón sin horario de verano; Reino Unido último domingo de marzo → último de octubre, a la 01:00 UTC (regla de la UE
    desde 1996); Nueva York segundo domingo de marzo → primer domingo de noviembre, a las 02:00 locales (desde 2007).
    Recibe horas LOCALES (datetime(..., tzinfo=zona)); las horas ambiguas del cambio no caen en ninguna sesión."""

    REGLAS = {"Asia/Tokyo": (9, None), "Europe/London": (0, "ue"), "America/New_York": (-5, "eeuu")}

    def __init__(self, nombre):
        if nombre not in self.REGLAS:
            raise ValueError(f"zona sin regla de respaldo: {nombre}")
        self.nombre = nombre
        self.base, self.regla = self.REGLAS[nombre]

    def _verano(self, dt):
        if self.regla is None:
            return False
        local = dt.replace(tzinfo=None)
        if self.regla == "ue":                 # 01:00 UTC = 01:00 locales en marzo y 02:00 locales en octubre
            ini = _dt.datetime.combine(_domingo(local.year, 3, -1), _dt.time(1))
            fin = _dt.datetime.combine(_domingo(local.year, 10, -1), _dt.time(2))
        else:
            ini = _dt.datetime.combine(_domingo(local.year, 3, 2), _dt.time(2))
            fin = _dt.datetime.combine(_domingo(local.year, 11, 1), _dt.time(2))
        return ini <= local < fin

    def utcoffset(self, dt):
        return _dt.timedelta(hours=self.base + (1 if self._verano(dt) else 0))

    def dst(self, dt):
        return _dt.timedelta(hours=1 if self._verano(dt) else 0)

    def tzname(self, dt):
        return self.nombre


def zona(nombre):
    """ZoneInfo si el sistema tiene la base de zonas; si no, la regla fija de ZonaFija."""
    if ZoneInfo is not None:
        try:
            return ZoneInfo(nombre)
        except (ZoneInfoNotFoundError, ValueError, OSError):
            pass
    return ZonaFija(nombre)


# ---------------------------------------------------------------- sesiones
class Sesiones:
    """time(timeframe.period, "HHMM-HHMM", tz) para varias sesiones, con caché por día UTC."""

    def __init__(self, sesiones):
        # sesiones: [(indice, "HHMM-HHMM", "Zona/Horaria")] en el orden de prioridad del Pine
        self.sesiones = [(i, self._partir(s), zona(tz)) for i, s, tz in sesiones]
        self._cache = {}

    @staticmethod
    def _partir(s):
        a, b = s.split("-")
        return (int(a[:2]), int(a[2:])), (int(b[:2]), int(b[2:]))

    def _ventanas(self, dia):
        v = self._cache.get(dia)
        if v is not None:
            return v
        v = []
        base = _dt.date(1970, 1, 1) + _dt.timedelta(days=dia)
        for i, ((h0, m0), (h1, m1)), tz in self.sesiones:
            for k in (-1, 0, 1):
                d = base + _dt.timedelta(days=k)
                ini = _dt.datetime(d.year, d.month, d.day, h0, m0, tzinfo=tz)
                d_fin = d if (h1, m1) > (h0, m0) else d + _dt.timedelta(days=1)
                fin = _dt.datetime(d_fin.year, d_fin.month, d_fin.day, h1, m1, tzinfo=tz)
                v.append((i, int(ini.timestamp() * 1000), int(fin.timestamp() * 1000)))
        if len(self._cache) > 4000:
            self._cache.clear()
        self._cache[dia] = v
        return v

    def indice(self, t_ms):
        """Índice de la primera sesión (por prioridad) que contiene la apertura de la vela; 0 si ninguna."""
        dentro = {i for i, a, b in self._ventanas(dia_utc(t_ms)) if a <= t_ms < b}
        for i, _, _ in self.sesiones:
            if i in dentro:
                return i
        return 0
