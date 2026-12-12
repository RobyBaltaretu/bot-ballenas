"""Fase 2 del carry: abrir y cerrar las DOS patas con atomicidad razonable. Todo simulado y con adaptadores.

Orden de apertura: primero el contado (si falla, no hay nada abierto) y después el corto del perpetuo. Si el corto falla,
se deshace el contado; si el deshacer también falla, queda DESEQUILIBRIO y el carry de esa moneda se congela y avisa.
Si el corto se llena a medias, el contado se iguala a lo que realmente se llenó (el perpetuo manda: es la exposición).
Cierre: primero el corto (quita el riesgo de margen) y después se vende el contado.

Adaptador del perpetuo (lo que la fase 3 conectará a papel.py/gestor.py; aquí solo hay uno de prueba):
    perp.abrir_corto(coin, notional_usd, precio_ref) -> {"px", "sz", "comision"}      (lanza ErrorPata si falla)
    perp.cerrar_corto(coin, sz)                      -> {"px", "sz", "comision", "pnl"}
    perp.funding_cobrado(coin, desde_ts)             -> USD cobrados (con signo)
Nada de esto envía órdenes reales ni se conecta a una cuenta.
"""

import json
import os
import time

from carry.papel_spot import ErrorSpot

TOLERANCIA_PATAS = 0.02          # diferencia máxima entre las dos cantidades antes de igualar

# P06-T04: máquina de estados de un par (dos patas). Toda salida de abrir_par/cerrar_par dice su estado y la EXPOSICIÓN
# DESNUDA (USD sin cubrir: |contado − corto| × precio). Solo DOS_PATAS y CERRADO dejan exposición 0; DESEQUILIBRIO la
# deja visible, congela la moneda y avisa.
ESTADOS_PAR = ("SIN_PATAS", "DOS_PATAS", "DESEQUILIBRIO", "CERRADO")
TRANSICIONES_PAR = {"SIN_PATAS": ("SIN_PATAS", "DOS_PATAS", "DESEQUILIBRIO"),
                    "DOS_PATAS": ("DOS_PATAS", "CERRADO", "DESEQUILIBRIO"),
                    "DESEQUILIBRIO": ("DESEQUILIBRIO",),           # solo una persona lo resuelve (moneda congelada)
                    "CERRADO": ()}
ESTADO_DE = {"deshecho": "SIN_PATAS", "abierto": "DOS_PATAS", "desequilibrio": "DESEQUILIBRIO", "cerrado": "CERRADO"}


def exposicion_desnuda_usd(sz_spot, sz_perp, precio):
    """USD sin cobertura: lo que una de las patas tiene de más que la otra, a precio de ahora."""
    try:
        return round(abs(float(sz_spot) - float(sz_perp)) * float(precio), 4)
    except (TypeError, ValueError):
        return None


class ErrorPata(RuntimeError):
    pass


TIPOS_LEDGER = ("carry_apertura", "carry_funding", "carry_cierre", "carry_alerta")
_RESERVADOS_LEDGER = {"v", "id", "ts", "tipo", "trade_id", "origen"}


class RegistroCarry:
    """Eventos del carry en registro/carry.jsonl y, si corre dentro del bot (ledger asignado), también en el ledger
    principal con su tipo propio, origen «simulado» y SIN trade_id (ledger.operaciones() los ignora). Un fallo del
    ledger nunca rompe el carry: queda en ultimo_error_ledger."""

    def __init__(self, ruta, ledger=None):
        self.ruta = ruta
        self.ledger = ledger
        self.ultimo_error_ledger = None

    def anotar(self, tipo, **datos):
        os.makedirs(os.path.dirname(self.ruta), exist_ok=True)
        with open(self.ruta, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(dict(datos, tipo=tipo, ts=time.time()), ensure_ascii=False) + "\n")
        if self.ledger is not None and tipo in TIPOS_LEDGER:
            try:
                self.ledger.registrar(tipo, None, "simulado",
                                      **{("carry_" + k if k in _RESERVADOS_LEDGER else k): v for k, v in datos.items()})
            except Exception as e:  # noqa: BLE001
                self.ultimo_error_ledger = f"{type(e).__name__}: {e}"

    def leer(self):
        try:
            with open(self.ruta, encoding="utf-8") as fh:
                return [json.loads(x) for x in fh if x.strip()]
        except OSError:
            return []


def abrir_par(coin, notional_usd, perp, spot, libro_spot, precio_ref, c, registro, sz_decimales=4, ahora=None):
    """Devuelve {"estado": "abierto"|"deshecho"|"desequilibrio", ...}. Nunca deja una pata sola sin decirlo."""
    ahora = ahora or time.time()
    cantidad = notional_usd / precio_ref
    try:
        f_spot = spot.ejecutar(coin, "compra", cantidad, libro_spot, c["comision_spot_pct"], sz_decimales)
    except ErrorSpot as e:
        registro.anotar("carry_alerta", coin=coin, mensaje=f"no se abre: falló el contado ({e})")
        return {"estado": "deshecho", "motivo": f"contado: {e}", "patas_abiertas": 0, "estado_par": "SIN_PATAS",
                "exposicion_desnuda_usd": 0.0}
    try:
        f_perp = perp.abrir_corto(coin, notional_usd, precio_ref)
    except ErrorPata as e:
        try:                                                    # deshacer el contado
            v = spot.ejecutar(coin, "venta", f_spot["sz"], libro_spot, c["comision_spot_pct"], sz_decimales, max_deslizamiento_pct=5.0)
            registro.anotar("carry_alerta", coin=coin, mensaje=f"no se abre: falló el corto ({e}); contado deshecho",
                            perdida_deshacer_usd=round(f_spot["usd"] + f_spot["comision"] - (v["usd"] - v["comision"]), 4))
            return {"estado": "deshecho", "motivo": f"corto: {e}", "patas_abiertas": 0, "estado_par": "SIN_PATAS",
                    "exposicion_desnuda_usd": 0.0}
        except ErrorSpot as e2:
            registro.anotar("carry_alerta", coin=coin, grave=True,
                            mensaje=f"DESEQUILIBRIO: falló el corto ({e}) y no pude deshacer el contado ({e2}). Carry de {coin} congelado.")
            return {"estado": "desequilibrio", "motivo": f"corto: {e}; deshacer: {e2}", "patas_abiertas": 1, "congelar": coin,
                    "estado_par": "DESEQUILIBRIO", "exposicion_desnuda_usd": exposicion_desnuda_usd(f_spot["sz"], 0, precio_ref)}
    sz_perp = f_perp["sz"]
    com_igualar = 0.0
    if abs(f_spot["sz"] - sz_perp) / max(sz_perp, 1e-12) > TOLERANCIA_PATAS:
        try:                                                    # el perpetuo manda: se iguala el contado a lo llenado
            if f_spot["sz"] > sz_perp:
                ig = spot.ejecutar(coin, "venta", f_spot["sz"] - sz_perp, libro_spot, c["comision_spot_pct"], sz_decimales, max_deslizamiento_pct=5.0)
            else:
                ig = spot.ejecutar(coin, "compra", sz_perp - f_spot["sz"], libro_spot, c["comision_spot_pct"], sz_decimales, max_deslizamiento_pct=5.0)
            com_igualar = float((ig or {}).get("comision") or 0.0)   # F4-02 (A2-S-013): también es coste de abrir
        except ErrorSpot as e:
            registro.anotar("carry_alerta", coin=coin, grave=True, mensaje=f"DESEQUILIBRIO: patas de distinto tamaño y no pude igualarlas ({e}).")
            return {"estado": "desequilibrio", "motivo": f"igualar: {e}", "patas_abiertas": 2, "congelar": coin,
                    "estado_par": "DESEQUILIBRIO",
                    "exposicion_desnuda_usd": exposicion_desnuda_usd(f_spot["sz"], sz_perp, precio_ref)}
    pos = {"coin": coin, "abierta_ts": ahora, "entrada_perp": f_perp["px"], "entrada_spot": f_spot["px"], "sz": sz_perp,
           "notional_usd": notional_usd, "comisiones_apertura": f_perp["comision"] + f_spot["comision"] + com_igualar,
           "deslizamiento_apertura_usd": abs(f_spot["px"] - f_spot["px_ref"]) * f_spot["sz"]}
    registro.anotar("carry_apertura", **pos)
    return {"estado": "abierto", "posicion": pos, "estado_par": "DOS_PATAS", "exposicion_desnuda_usd": 0.0}


def cerrar_par(pos, perp, spot, libro_spot, c, registro, motivo, sz_decimales=4, ahora=None):
    """Cierra primero el corto y luego vende el contado. Si el contado no se vende queda DESEQUILIBRIO (largo sin cubrir)."""
    ahora = ahora or time.time()
    coin = pos["coin"]
    try:
        f_perp = perp.cerrar_corto(coin, pos["sz"])
    except ErrorPata as e:
        registro.anotar("carry_alerta", coin=coin, mensaje=f"no pude cerrar el corto ({e}); sigo con las dos patas abiertas")
        return {"estado": "abierto", "motivo": f"corto: {e}", "estado_par": "DOS_PATAS", "exposicion_desnuda_usd": 0.0}
    try:
        f_spot = spot.ejecutar(coin, "venta", pos["sz"], libro_spot, c["comision_spot_pct"], sz_decimales, max_deslizamiento_pct=5.0)
    except ErrorSpot as e:
        registro.anotar("carry_alerta", coin=coin, grave=True,
                        mensaje=f"DESEQUILIBRIO: cerré el corto pero no pude vender el contado ({e}): queda largo sin cobertura.")
        return {"estado": "desequilibrio", "motivo": f"contado: {e}", "congelar": coin, "estado_par": "DESEQUILIBRIO",
                "exposicion_desnuda_usd": exposicion_desnuda_usd(pos["sz"], 0, f_perp.get("px"))}
    funding = perp.funding_cobrado(coin, pos["abierta_ts"])
    pnl_spot = (f_spot["px"] - pos["entrada_spot"]) * pos["sz"]
    pnl_perp = f_perp.get("pnl", (pos["entrada_perp"] - f_perp["px"]) * pos["sz"])
    comisiones = pos["comisiones_apertura"] + f_perp["comision"] + f_spot["comision"]
    resultado = {"coin": coin, "motivo": motivo, "horas": round((ahora - pos["abierta_ts"]) / 3600, 2), "funding_cobrado_usd": round(funding, 4),
                 "comisiones_usd": round(comisiones, 4), "base_usd": round(pnl_spot + pnl_perp, 4),
                 "pnl_neto_usd": round(funding + pnl_spot + pnl_perp - comisiones, 4)}
    registro.anotar("carry_cierre", **resultado)
    return {"estado": "cerrado", "resultado": resultado, "estado_par": "CERRADO", "exposicion_desnuda_usd": 0.0}
