"""
Conciliación del PnL atribuido frente al valor de la cuenta (CP-A14, auditoría 26/11/2026). Solo informa.

Cada hora el bot guarda una foto {ts, valor de la cuenta, PnL no realizado}. Con dos fotos separadas ~24 h:
  cambio del valor de la cuenta  =?  Σ (pnl_cerrado − comisión) de los fills del ledger en la ventana
                                     + Σ funding del ledger pagado en la ventana (ts_pago)
                                     + cambio del PnL no realizado
Si la diferencia pasa de la tolerancia, algo movió la cuenta sin quedar atribuido (un fill que el ledger no tiene, una
operación a mano, un ajuste del simulado...): el bot abre un incidente y avisa. Nunca pausa ni bloquea nada.
Limitación conocida: el funding de una operación se escribe en el ledger al cerrarla; el de las abiertas que aún no se
ha escrito queda como diferencia (céntimos), y por eso la tolerancia tiene un mínimo en dólares.
"""

from datetime import datetime, timezone

VENTANA_S = 24 * 3600
TOLERANCIA_USD = 1.0         # mínimo absoluto
TOLERANCIA_PCT = 0.5         # % del valor de la cuenta


def _ts(texto):
    try:
        return datetime.fromisoformat(str(texto).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def atribuido(eventos, t0, t1):
    """(fills, funding) atribuidos por el ledger entre t0 y t1 (segundos)."""
    fills = funding = 0.0
    for e in eventos:
        if e.get("tipo") == "fill":
            t = (e.get("ts_exchange") or 0) / 1000 or _ts(e.get("ts"))
            if t is not None and t0 <= t < t1:
                fills += float(e.get("pnl_cerrado") or 0) - float(e.get("comision") or 0)
        elif e.get("tipo") == "funding":
            t = _ts(e.get("ts_pago") or e.get("ts"))
            if t is not None and t0 <= t < t1:
                funding += float(e.get("usd") or 0)          # > 0 = cobrado (así lo suma el cierre al pnl neto)
    return fills, funding


def elegir_foto(fotos, ahora, ventana_s=VENTANA_S, holgura_s=2 * 3600):
    """La foto más reciente con al menos 24 h (y no más de 26 h) de antigüedad, o None."""
    validas = [f for f in fotos if ventana_s <= ahora - f["ts"] <= ventana_s + holgura_s]
    return max(validas, key=lambda f: f["ts"]) if validas else None


def comprobar(foto0, foto1, eventos, ajustes_ts=(), tol_usd=TOLERANCIA_USD, tol_pct=TOLERANCIA_PCT):
    """Compara el cambio del valor de la cuenta con lo atribuido entre dos fotos. Devuelve un dict con «estado»:
    «ok», «diferencia» (fuera de tolerancia) o «sin_juicio» (hubo un ajuste de capital en la ventana)."""
    t0, t1 = foto0["ts"], foto1["ts"]
    base = {"desde": t0, "hasta": t1}
    if any(t0 <= a < t1 for a in ajustes_ts):
        return dict(base, estado="sin_juicio", texto="hubo un ajuste de capital (puesta a cero o rebase) en la ventana")
    fills, funding = atribuido(eventos, t0, t1)
    cambio = foto1["valor"] - foto0["valor"]
    upnl = foto1["upnl"] - foto0["upnl"]
    total = fills + funding + upnl
    dif = cambio - total
    tol = max(tol_usd, abs(foto1["valor"]) * tol_pct / 100)
    estado = "diferencia" if abs(dif) > tol else "ok"
    return dict(base, estado=estado, cambio_valor=round(cambio, 4), fills=round(fills, 4), funding=round(funding, 4),
                cambio_no_realizado=round(upnl, 4), atribuido=round(total, 4), diferencia=round(dif, 4),
                tolerancia=round(tol, 4),
                texto=(f"en 24 h la cuenta cambió {cambio:+.2f} $ y lo atribuido suma {total:+.2f} $ "
                       f"(diferencia {dif:+.2f} $, tolerancia {tol:.2f} $)"))
