"""Preset ORIGINAL: los valores por defecto del Pine original, sin tocar ninguno.

Cada clave lleva el nombre de la variable del Pine y la línea donde se define (commit REFERENCIA). Las entradas que solo
dibujan (colores, cajas, aura, panel) no cambian ninguna señal: se listan en SOLO_VISUAL para dejar constancia, y el
motor las ignora.
"""

REFERENCIA = {
    "repositorio": "https://github.com/roan-maverick/tradingview-mathematical-indicator",
    "commit": "8a537190d1e3ed9f59835ed5e6c7f6f87d1cb65d",
    "fecha_commit": "2026-11-21",
    "archivo": "mathematical-indicator.pine",
    "lineas": 1444,
    "licencia": "MIT (c) 2026 roan-maverick",
}

ID_ESTRATEGIA = "tmi_15m"
NOMBRE = "The Mathematical Indicator"
SCHEMA = "mathematical-indicator/v1"

TIE_STORY = "Tell the story: daily level → weekly staircase → daily candle"
TIE_DAILY = "Daily candle wins"
TIE_SKIP = "Stand aside"
EX_LEVEL = "1R → breakeven, rest to the next level"
EX_1R = "1:1 only"
PK_EVENTS = "Setups and trade updates"
PK_EVERY = "Every bar close"
PK_OFF = "Off"

ORIGINAL = {
    # gráfico: el indicador se diseñó para 5-15 min; la agresiva opera velas de 15 min
    "chart_tf": "15",
    # 02 Sesiones (líneas 87-103)
    "onAsia": True, "ssAsia": "0900-1000", "tzAsia": "Asia/Tokyo",
    "onLon": True, "ssLon": "0800-0900", "tzLon": "Europe/London",
    "onNy": False, "ssNy": "0830-0930", "tzNy": "America/New_York",
    "onNyse": True, "ssNyse": "0930-1030", "tzNyse": "America/New_York",
    "onPow": False, "ssPow": "1500-1600", "tzPow": "America/New_York",
    "maxTradesSess": 2, "maxHoldMin": 240,
    # 03 Story (106-110)
    "tfDay": "D", "tf4h": "240", "tfWeek": "W", "stairLen": 2, "tieMode": TIE_STORY,
    # 04 Niveles (113-124)
    "lvlD": True, "lvl4": True, "lvl1": True, "tfL3": "60", "lvl15": True, "tfL4": "15", "lvlC": True,
    "pivHtf": 1, "pivLtf": 2, "keepLvl": 3, "mergeAtr": 0.15, "showBroken": True,
    # 05 Zonas limpias (127-132)
    "zoneOn": True, "tfZone": "15", "zoneRun": 3, "zoneMove": 1.5, "zoneReq": True, "keepZones": 8,
    # 06 Posición (135-136)
    "proxAtr": 0.25, "blockCeil": True,
    # 07 Ruptura o retroceso (139-142)
    "modeOn": True, "trendBody": 60.0, "trendSize": 1.0, "pbDepth": 38.2,
    # 08 El disparo (145-155)
    "minRangeBars": 3, "maxRangeBars": 20, "minOpp": 2, "minRangeAtr": 0.5, "maxRangeAtr": 4.0,
    "minBodyPct": 50.0, "maxBreakPct": 50.0, "wickAtr": 0.10, "wickPct": 20.0, "maxWait": 6, "bufTicks": 0,
    # 09 Salidas (158-164)
    "exitPlan": EX_LEVEL, "partPct": 50.0, "maxR": 3.0, "fastOn": True, "fastR": 1.5, "fastBars": 3, "fastExit": True,
    # 12 Paquete (184-185)
    "botMode": PK_EVENTS, "botTag": "",
}

# Entradas del Pine que solo cambian dibujos o el panel de TradingView (no las señales): 69-72, 75-84, 167-181.
SOLO_VISUAL = ["glowOn", "colorEvents", "biasCandles", "tintWindow", "cBuy", "cCyan", "cSell", "cMagenta", "cPurple",
               "cIndigo", "cGold", "cAmber", "cSilver", "cGrey", "showAura", "auraLen", "auraWidth", "showSetups",
               "showTrades", "showBanner", "showCancels", "keepFx", "showPanel", "panelModeIn", "panelPosIn", "panelSizeIn",
               "showRecord"]

# Rangos de las entradas tal como los limita el Pine (minval/maxval): un ajuste fuera de rango se rechaza.
RANGOS = {
    "maxTradesSess": (1, 5), "maxHoldMin": (0, 2880), "stairLen": (1, 5), "pivHtf": (1, 3), "pivLtf": (1, 4),
    "keepLvl": (1, 8), "mergeAtr": (0, 1), "zoneRun": (2, 10), "zoneMove": (0.2, 10), "keepZones": (1, 30),
    "proxAtr": (0, 2), "trendBody": (30, 95), "trendSize": (0.2, 3), "pbDepth": (10, 90), "minRangeBars": (2, 30),
    "maxRangeBars": (3, 60), "minOpp": (1, 10), "minRangeAtr": (0, 5), "maxRangeAtr": (0.5, 15), "minBodyPct": (0, 100),
    "maxBreakPct": (10, 300), "wickAtr": (0, 2), "wickPct": (0, 90), "maxWait": (1, 30), "bufTicks": (0, 500),
    "partPct": (0, 100), "maxR": (1, 10), "fastR": (0.5, 5), "fastBars": (2, 10),
}


def cfg(**cambios):
    """El preset ORIGINAL con los cambios pedidos. Rechaza claves desconocidas y valores fuera del rango del Pine."""
    out = dict(ORIGINAL)
    for k, v in cambios.items():
        if k not in ORIGINAL:
            raise ValueError(f"entrada desconocida del indicador: {k}")
        if k in RANGOS:
            lo, hi = RANGOS[k]
            if not (lo <= v <= hi):
                raise ValueError(f"{k}={v} fuera del rango del Pine [{lo}, {hi}]")
        out[k] = v
    return out


def diferencias(c):
    """Claves en las que una configuración se aparta del preset ORIGINAL (vacío = ORIGINAL)."""
    return {k: c.get(k) for k in ORIGINAL if c.get(k) != ORIGINAL[k]}
