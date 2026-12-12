"""Fase 3 del carry: el motor SIMULADO que lo une todo. Dinero ficticio con precios, libros y funding REALES (solo lectura
de la API pública de Hyperliquid). No envía órdenes, no firma, no usa claves ni cuenta: no existe código de orden real en este
paquete (una prueba lo exige) y se niega a funcionar si config.json no está en modo simulado.

Desde el 29/11/2026 corre DENTRO del bot, en su propio hilo (HiloCarry, lo arranca bot.py en simulado si
config.json → carry.activa y carry.en_bot). Sigue sin tocar papel.py, el riesgo ni las estrategias: tiene su cuenta
ficticia propia y no compite con el cerebro. Sus eventos van también al ledger principal (carry_apertura, carry_funding,
carry_cierre, carry_alerta; sin trade_id). `python -m carry.motor` sigue funcionando como proceso aparte (por ejemplo con
carry.en_bot=false); el bloqueo carry.lock impide que corran dos a la vez. Cada pasada (por defecto cada 10 min):
  1. acredita el funding real cobrado por los cortos abiertos,
  2. mira si alguna posición debe cerrarse (carry.logica.evaluar_salida) y la cierra (primero el corto, luego el contado),
  3. busca la mejor oportunidad (carry.logica.oportunidades), la dimensiona (tamano) y abre las dos patas (abrir_par),
  4. escribe carry_estado.json (lo lee el panel) y registro/carry.jsonl (lo que ha hecho y por qué).

Ajustes: bloque "carry" de config.json (configuracion.DEFECTOS) con cualquier clave de logica.CFG_DEFECTO y además
cuenta_simulada_usd (por defecto 200), intervalo_s (600), activa (true) y en_bot (true). Si config.json no tiene ese
bloque se usa carry_config.json (el formato antiguo, con «activo»).
Con menos de 30 operaciones cerradas nada de lo que muestre es concluyente.
"""

import calendar
import json
import os
import sys
import threading
import time

import requests

from carry import logica, terreno
from carry.ejecucion import RegistroCarry, abrir_par, cerrar_par
from carry.papel_perp import PerpCortoPapel
from carry.papel_spot import PapelSpot
from compat import reemplazar

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CUENTA_DEFECTO_USD = 200.0
INTERVALO_DEFECTO_S = 600
HORAS_HISTORIA = 80
TTL_FUNDING_S = 55 * 60
TTL_TERRENO_S = 24 * 3600
MAX_CERRADAS = 200


def libro_simple(l2):
    """l2Book de Hyperliquid -> {"compras": [(px, sz)], "ventas": [(px, sz)]} (vacío si la respuesta no vale)."""
    try:
        compras, ventas = l2["levels"]
        return {"compras": [(float(x["px"]), float(x["sz"])) for x in compras],
                "ventas": [(float(x["px"]), float(x["sz"])) for x in ventas]}
    except (KeyError, TypeError, ValueError):
        return {"compras": [], "ventas": []}


def _escribir_json(ruta, datos):
    os.makedirs(os.path.dirname(ruta) or ".", exist_ok=True)
    tmp = ruta + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(datos, fh, ensure_ascii=False, indent=1)
    reemplazar(tmp, ruta)


def _leer_json(ruta, defecto):
    try:
        with open(ruta, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return defecto


class MotorCarry:
    def __init__(self, raiz=AQUI, post=requests.post, reloj=time.time, esperar=time.sleep, ledger=None, huella=None):
        self.raiz = raiz
        self.huella = huella              # promocion.huella_carry: se guarda en cada posición y cierre
        self.post = post
        self.reloj = reloj
        self.esperar = esperar
        self.ruta_cartera = os.path.join(raiz, "papel_carry.json")
        self.ruta_estado = os.path.join(raiz, "carry_estado.json")
        self.registro = RegistroCarry(os.path.join(raiz, "registro", "carry.jsonl"), ledger=ledger)
        self.spot = PapelSpot(os.path.join(raiz, "papel_spot.json"))
        self._cache_funding = {}          # coin -> (ts, registros)
        self._ultimas_oportunidades = {"entrar": [], "descartadas": {}}
        self.recargar_config()
        self.cartera = _leer_json(self.ruta_cartera, None) or {
            "version": 1, "creado": self.reloj(), "cuenta_inicial_usd": self.extra["cuenta_simulada_usd"],
            "libre_usd": self.extra["cuenta_simulada_usd"], "perp": {}, "posiciones": {}, "cerradas": [], "congeladas": {}}
        self.perp = PerpCortoPapel(self.cartera, self.c["comision_perp_pct"], self.c["apalancamiento_perp"])

    # ------------------------------------------------------------ configuración y seguridad
    def recargar_config(self):
        """config.json → "carry" manda; sin ese bloque, carry_config.json (formato antiguo)."""
        cfg = _leer_json(os.path.join(self.raiz, "config.json"), {}) or {}
        bloque = cfg.get("carry") if isinstance(cfg, dict) else None
        if isinstance(bloque, dict):
            propia, self.origen_config = dict(bloque), "config.json"
        else:
            propia, self.origen_config = dict(_leer_json(os.path.join(self.raiz, "carry_config.json"), {}) or {}), "carry_config.json"
        activa, activo = propia.pop("activa", None), propia.pop("activo", None)     # «activo» = formato antiguo
        activo = activa if activa is not None else (activo if activo is not None else True)
        en_bot = propia.pop("en_bot", True)
        self.extra = {"cuenta_simulada_usd": float(propia.pop("cuenta_simulada_usd", CUENTA_DEFECTO_USD)),
                      "intervalo_s": int(propia.pop("intervalo_s", INTERVALO_DEFECTO_S)),
                      "activo": bool(activo), "en_bot": bool(en_bot)}
        self.c = logica.cfg(**{k: v for k, v in propia.items() if k in logica.CFG_DEFECTO})

    def modo_permitido(self):
        """Solo con el bot en modo simulado. Cualquier otra cosa (real, shadow, ilegible) = parado."""
        return (_leer_json(os.path.join(self.raiz, "config.json"), {}) or {}).get("modo") == "simulado"

    # ------------------------------------------------------------ lectura pública
    def _info(self, carga):
        return terreno._info(carga, self.post)

    def _precios_funding(self, coin, registros, ahora):
        """F4-02 (A2-S-013): {ms del pago: precio} para los pagos pendientes de más de 30 min (tras un parón puede haber
        varias horas): apertura de la vela de 1 h del perpetuo que empieza en cada pago. El de la hora en curso se
        valora con la marca de ahora. Si falla la consulta, {} (se valora con la marca, como antes)."""
        viejos = [r["time"] for r in self.perp.pendientes(self.cartera["perp"].get(coin), registros)
                  if r["time"] < (ahora - 1800) * 1000]
        if not viejos:
            return {}
        try:
            velas = self._info({"type": "candleSnapshot", "req": {"coin": coin, "interval": "1h",
                                "startTime": int(min(viejos) - 3600_000), "endTime": int(max(viejos) + 3600_000)}})
        except Exception:  # noqa: BLE001
            return {}
        out = {}
        for t in viejos:
            hora = t - t % 3600_000
            v = next((x for x in velas or () if int(x.get("t", -1)) == hora), None)
            if v and float(v.get("o") or 0) > 0:
                out[t] = float(v["o"])
        return out

    def _terreno(self, ahora):
        ruta = terreno.RUTA_SALIDA if self.raiz == AQUI else os.path.join(self.raiz, "datos_mercado", "spot_hl.json")
        datos = _leer_json(ruta, {})
        viejo = not datos.get("aptas") or ahora - _epoch(datos.get("generado")) > TTL_TERRENO_S
        if viejo:
            try:
                datos = terreno.generar(self.post, ahora)
                terreno.guardar(datos, ruta)
            except Exception as e:                      # sin red o API caída: se sigue con lo que haya
                self.registro.anotar("carry_alerta", mensaje=f"no pude actualizar el contado verificado ({type(e).__name__}: {e})")
        return datos.get("aptas") or {}

    def _contexto_perp(self):
        meta, ctxs = self._info({"type": "metaAndAssetCtxs"})
        marcas, dec = {}, {}
        for m, c in zip(meta["universe"], ctxs):
            marcas[m["name"]] = float(c["markPx"])
            dec[m["name"]] = int(m.get("szDecimals", 4))
        return marcas, dec

    def _mids_contado(self):
        """P06-T02: precios de contado de AHORA (pública, solo lectura). Antes la base usaba el mid del archivo de terreno,
        que puede tener hasta 24 h, contra la marca del perpetuo de ahora: una base de dos momentos distintos."""
        try:
            _, ctxs = self._info({"type": "spotMetaAndAssetCtxs"})
        except Exception as e:  # noqa: BLE001
            self.registro.anotar("carry_alerta", mensaje=f"no pude leer el contado ahora ({e}): sin base en esta pasada")
            return {}
        out = {}
        for c in ctxs or []:
            try:
                if isinstance(c, dict) and c.get("coin") and float(c.get("midPx") or 0) > 0:
                    out[c["coin"]] = float(c["midPx"])
            except (TypeError, ValueError):
                continue
        return out

    def _registros_funding(self, coin, ahora):
        previo = self._cache_funding.get(coin)
        if previo and ahora - previo[0] < TTL_FUNDING_S:
            return previo[1]
        reg = self._info({"type": "fundingHistory", "coin": coin, "startTime": int((ahora - HORAS_HISTORIA * 3600) * 1000)})
        self._cache_funding[coin] = (ahora, reg)
        self.esperar(0.2)
        return reg

    def _libros(self, coin, par):
        """Los dos libros y, en self._ts_libros, cuándo se leyó cada uno (para medir la sincronía real, P13 H4)."""
        sp = self._info({"type": "l2Book", "coin": par})
        t_sp = self.reloj()
        pp = self._info({"type": "l2Book", "coin": coin})
        self._ts_libros = (t_sp, self.reloj())
        return sp, pp

    # ------------------------------------------------------------ dinero
    def _recoger_contado(self):
        """Lo que haya quedado como USDC en la cuenta de contado vuelve a la cartera."""
        sobra = self.spot.d["usdc"]
        if sobra > 1e-9:
            self.spot.traspasar(-sobra, "devuelto a la cartera del carry")
            self.cartera["libre_usd"] += sobra

    def _equity(self, marcas, mids):
        total = self.cartera["libre_usd"] + self.spot.d["usdc"]
        for coin, p in self.cartera["perp"].items():
            marca = marcas.get(coin, p["entrada"])
            total += p["margen_usd"] + (p["entrada"] - marca) * p["sz"]
        for coin, q in self.spot.d["monedas"].items():
            total += q * mids.get(coin, 0.0)
        return total

    def _guardar(self):
        for k in [k for k in self.cartera if k.startswith("_")]:
            del self.cartera[k]
        del self.cartera["cerradas"][:-MAX_CERRADAS]
        _escribir_json(self.ruta_cartera, self.cartera)

    # ------------------------------------------------------------ una pasada
    def pasada(self):
        ahora = self.reloj()
        self.recargar_config()
        if not self.extra["activo"]:
            return self._estado(ahora, "apagado", f"{self.origen_config}: el carry está desactivado (activa=false)")
        if not self.modo_permitido():
            return self._estado(ahora, "parado", "el bot no está en modo simulado: el carry solo funciona con dinero ficticio")
        aptas = self._terreno(ahora)
        if not aptas:
            return self._estado(ahora, "sin_datos", "no hay monedas de contado verificadas (python -m carry.terreno)")
        marcas, dec = self._contexto_perp()
        self.perp.sz_decimales = dec
        self.perp.comision_pct, self.perp.apalancamiento = self.c["comision_perp_pct"], max(1, self.c["apalancamiento_perp"])
        self._recoger_contado()

        hist, bases, mids = {}, {}, {}
        ahora_contado = self._mids_contado()
        for coin, t in sorted(aptas.items()):
            reg = self._registros_funding(coin, ahora)
            hist[coin] = [float(r["fundingRate"]) * 100 for r in sorted(reg, key=lambda x: x["time"])]
            fresco = ahora_contado.get(t["par"])
            mids[coin] = fresco or t["mid"]                    # para valorar; la base, solo con precios del mismo momento
            if coin in marcas and fresco:
                b = logica.base_pct(fresco, marcas[coin])
                if b is not None:
                    bases[coin] = b
        for coin in list(self.cartera["perp"]):                           # funding real cobrado
            if coin in marcas:
                regs = self._cache_funding.get(coin, (0, []))[1]
                cobro = self.perp.acreditar_funding(coin, regs, marcas[coin],
                                                    self._precios_funding(coin, regs, ahora))
                if abs(cobro) > 0:
                    self.cartera["posiciones"][coin]["funding_usd"] = self.cartera["perp"][coin]["funding_usd"]
                    self.registro.anotar("carry_funding", coin=coin, usd=round(cobro, 6),
                                         acumulado_usd=round(self.cartera["perp"][coin]["funding_usd"], 6))
        cierres = self._salidas(ahora, aptas, hist, bases, marcas)
        apertura = self._entradas(ahora, aptas, hist, bases, marcas, mids)
        self._recoger_contado()
        self._guardar()
        return self._estado(ahora, "activo", None, aptas=aptas, hist=hist, bases=bases, marcas=marcas, mids=mids,
                            cierres=cierres, apertura=apertura)

    def _salidas(self, ahora, aptas, hist, bases, marcas):
        hechos = []
        for coin, pos in list(self.cartera["posiciones"].items()):
            if coin in self.cartera["congeladas"] or coin not in aptas:
                continue
            t = aptas[coin]
            try:
                l_spot, l_perp = self._libros(coin, t["par"])
            except Exception as e:
                self.registro.anotar("carry_alerta", coin=coin, mensaje=f"no pude leer los libros para evaluar la salida ({e})")
                continue
            horq = terreno.resumen_libro(l_spot, t["mid"])[0]
            salir, motivo = logica.evaluar_salida(
                pos, {"funding_hist": hist.get(coin), "base_pct": bases.get(coin), "precio_perp": marcas.get(coin),
                      "horquilla_spot_pct": horq}, self.c, ahora)
            if not salir:
                continue
            self.perp.libro = libro_simple(l_perp)
            r = cerrar_par(pos, self.perp, self.spot, libro_simple(l_spot), self.c, self.registro, motivo,
                           t.get("sz_decimals", 4), ahora)
            self._recoger_contado()
            if r["estado"] == "cerrado":
                # P13: funding PREVISTO al entrar (tasa anual de entrada × horas × nocional) para medirlo frente al
                # realizado en la liga. Sin tasa de entrada, None (no se inventa).
                fa = pos.get("funding_anual_entrada_pct")
                previsto = (fa / 100 / 8760 * r["resultado"]["horas"] * pos.get("notional_usd", 0)) if fa is not None else None
                self.cartera["cerradas"].append(dict(r["resultado"], ts=ahora, capital_usd=pos.get("capital_usd"),
                                                     huella=pos.get("huella"), funding_anual_entrada_pct=fa,
                                                     base_entrada_pct=pos.get("base_entrada_pct"),
                                                     funding_previsto_usd=None if previsto is None else round(previsto, 6)))
                del self.cartera["posiciones"][coin]
                hechos.append(r["resultado"])
            elif r["estado"] == "desequilibrio":
                self.cartera["congeladas"][coin] = r["motivo"]
                self.cartera.setdefault("exposicion_desnuda", {})[coin] = r.get("exposicion_desnuda_usd")
        return hechos

    def _entradas(self, ahora, aptas, hist, bases, marcas, mids):
        self._aptas = aptas
        ops = logica.oportunidades(hist, bases, aptas, self.c, abiertas=tuple(self.cartera["posiciones"]) + tuple(self.cartera["congeladas"]))
        self._ultimas_oportunidades = ops
        if not ops["entrar"]:
            return None
        cuenta = self._equity(marcas, mids)
        abiertas = [{"coin": k, "capital_usd": v.get("capital_usd", 0)} for k, v in self.cartera["posiciones"].items()]
        for op in ops["entrar"]:
            coin, t = op["coin"], aptas[op["coin"]]
            tam = logica.tamano(cuenta, abiertas, coin, self.c)
            if not tam["ok"]:
                self._ultimo_motivo_tamano = tam["motivo"]
                continue
            nec = tam["notional_usd"] * 1.01
            if self.cartera["libre_usd"] < nec + tam["margen_perp_usd"] * 1.02:
                continue
            try:
                l_spot, l_perp = self._libros(coin, t["par"])
            except Exception as e:
                self.registro.anotar("carry_alerta", coin=coin, mensaje=f"no pude leer los libros para abrir ({e})")
                continue
            # P13 §14: puerta de la OPORTUNIDAD (dos patas, libros válidos y frescos, profundidad, neto adverso...).
            puerta = self._puerta_oportunidad(coin, op, tam, l_spot, l_perp, ahora)
            self._ultima_puerta = puerta
            if not puerta["ok"]:
                self.registro.anotar("carry_oportunidad_rechazada", coin=coin, motivo=puerta["motivo"],
                                     condiciones=puerta["condiciones"])
                continue
            self.cartera["libre_usd"] -= nec
            self.spot.traspasar(nec, "dinero simulado para comprar el contado del carry")
            self.perp.libro = libro_simple(l_perp)
            r = abrir_par(coin, tam["notional_usd"], self.perp, self.spot, libro_simple(l_spot), t["mid"], self.c, self.registro,
                          t.get("sz_decimals", 4), ahora)
            self._recoger_contado()
            if r["estado"] == "abierto":
                pos = dict(r["posicion"], apalancamiento=tam["apalancamiento"], capital_usd=tam["capital_usd"],
                           funding_anual_entrada_pct=op["funding_anual_pct"], base_entrada_pct=op["base_pct"], funding_usd=0.0,
                           abierta_ms=int(ahora * 1000), huella=self.huella)
                self.cartera["posiciones"][coin] = pos
                self.cartera["perp"][coin]["abierta_ms"] = int(ahora * 1000)
                return {"coin": coin, "notional_usd": tam["notional_usd"]}
            if r["estado"] == "desequilibrio":
                self.cartera["congeladas"][coin] = r["motivo"]
                self.cartera.setdefault("exposicion_desnuda", {})[coin] = r.get("exposicion_desnuda_usd")
                return {"coin": coin, "error": r["motivo"]}
        return None

    # ------------------------------------------------------------ estado para el panel
    def _politica_oportunidad(self):
        """liga.carry_oportunidad de config.json; sin ella, la de liga_politica.DEFECTO."""
        import liga_politica
        cfg = _leer_json(os.path.join(self.raiz, "config.json"), {}) or {}
        pol = dict(liga_politica.DEFECTO["carry_oportunidad"])
        pol.update(((cfg.get("liga") or {}) if isinstance(cfg, dict) else {}).get("carry_oportunidad") or {})
        return pol

    def _puerta_oportunidad(self, coin, op, tam, l_spot, l_perp, ahora):
        from carry import politica
        ls, lpp = libro_simple(l_spot), libro_simple(l_perp)

        leidos = getattr(self, "_ts_libros", (None, None))

        def ts(l2, leido):
            """Hora del libro: la que trae Hyperliquid («time») o, si no, cuándo se leyó. Sin ninguna, None (la puerta
            lo rechaza: sin hora no hay sincronía demostrable)."""
            t = (l2 or {}).get("time") if isinstance(l2, dict) else None
            return t / 1000 if isinstance(t, (int, float)) else leido
        mejor_compra = ls["compras"][0][0] if ls["compras"] else None
        mejor_venta_perp = lpp["compras"][0][0] if lpp["compras"] else None
        base = logica.base_pct(mejor_compra, mejor_venta_perp) if mejor_compra and mejor_venta_perp else None
        datos = {"coin": coin, "ahora": ahora, "notional_usd": tam["notional_usd"],
                 "capital_libre_usd": self.cartera["libre_usd"], "margen_perp_usd": tam.get("margen_perp_usd", 0.0),
                 "exposicion_desnuda_usd": sum(float(x or 0) for x in
                                               (self.cartera.get("exposicion_desnuda") or {}).values()),
                 # «Comprable»: contado verificado por el terreno (carry.terreno, aptas) y con ventas en su libro.
                 "spot": {"existe": bool(ls["compras"] or ls["ventas"]),
                          # A-14: sin lista de aptas, NINGUNA es comprable (cerrado por defecto).
                          "comprable": bool(ls["ventas"]) and coin in (getattr(self, "_aptas", None) or {}),
                          "libro": ls, "ts": ts(l_spot, leidos[0])},
                 "perp": {"existe": bool(lpp["compras"] or lpp["ventas"]), "libro": lpp, "ts": ts(l_perp, leidos[1])},
                 # H4: ¿las dos horas son las del exchange? Si no, se usa la de lectura y la puerta lo avisa.
                 "hora_exchange": all(isinstance((x or {}).get("time"), (int, float)) for x in (l_spot, l_perp)),
                 "funding_h_pct": op.get("funding_h_pct"), "funding_valido": op.get("funding_h_pct") is not None,
                 "base_pct": op.get("base_pct") if op.get("base_pct") is not None else base,
                 "base_calculada": op.get("base_pct") is not None or base is not None}
        return politica.evaluar_oportunidad(datos, self._politica_oportunidad(), self.c)

    def _estado(self, ahora, estado, motivo, aptas=None, hist=None, bases=None, marcas=None, mids=None, cierres=None, apertura=None):
        marcas, mids, bases = marcas or {}, mids or {}, bases or {}
        posiciones = []
        for coin, p in self.cartera["posiciones"].items():
            marca, mid = marcas.get(coin, p["entrada_perp"]), mids.get(coin, p["entrada_spot"])
            base_usd = (p["entrada_perp"] - marca) * p["sz"] + (mid - p["entrada_spot"]) * p["sz"]
            recientes = (hist or {}).get(coin, [])[-12:]
            posiciones.append({
                "coin": coin, "abierta_ts": p["abierta_ts"], "horas": round((ahora - p["abierta_ts"]) / 3600, 1), "sz": p["sz"],
                "notional_usd": p["notional_usd"], "capital_usd": p.get("capital_usd"), "entrada_perp": p["entrada_perp"],
                "entrada_spot": p["entrada_spot"], "marca_perp": marca, "precio_spot": mid, "base_pct": bases.get(coin),
                "funding_usd": round(p.get("funding_usd", 0.0), 4), "comisiones_usd": round(p["comisiones_apertura"], 4),
                "base_usd": round(base_usd, 4), "congelada": self.cartera["congeladas"].get(coin),
                "funding_anual_actual_pct": round(sum(recientes) / len(recientes) * logica.HORAS_ANIO, 2) if recientes else None,
                "neto_estimado_usd": round(p.get("funding_usd", 0.0) + base_usd - p["comisiones_apertura"], 4),
                "distancia_liquidacion_pct": round((p["entrada_perp"] * (1 + logica.distancia_liquidacion_pct(p["apalancamiento"], self.c) / 100) - marca) / marca * 100, 1)})
        ops = getattr(self, "_ultimas_oportunidades", {"entrar": [], "descartadas": {}, "evaluaciones": [], "resumen": {}})
        radar = []
        for coin in sorted(hist or {}):
            f = logica.funding_esperado(hist[coin], self.c)
            if f:
                radar.append({"coin": coin, "funding_anual_pct": round(f["anual_pct"], 2), "positivas_pct": round(f["positivas_pct"], 1),
                              "base_pct": None if bases.get(coin) is None else round(bases[coin], 4),
                              "horas_amortizacion": None if f["h_pct"] <= 0 else round(logica.horas_amortizacion(f["h_pct"], self.c), 1)})
        cer = self.cartera["cerradas"]
        equity = self._equity(marcas, mids)
        out = {"ts": ahora, "estado": estado, "motivo": motivo, "simulado": True, "intervalo_s": self.extra["intervalo_s"],
               "config_desde": getattr(self, "origen_config", None), "huella": self.huella,
               "cuenta": {"inicial_usd": round(self.cartera["cuenta_inicial_usd"], 2), "equity_usd": round(equity, 2),
                          "libre_usd": round(self.cartera["libre_usd"], 2),
                          "rendimiento_usd": round(equity - self.cartera["cuenta_inicial_usd"], 2)},
               "posiciones": posiciones, "radar": radar, "oportunidades": ops["entrar"], "descartadas": ops["descartadas"],
               "ultima_puerta": getattr(self, "_ultima_puerta", None),     # P13 §14 y H4: condiciones y avisos
               # P06-T01: evaluación estructurada de cada moneda y recuento (sin oportunidad frente a datos inválidos).
               "evaluaciones": ops.get("evaluaciones", []), "resumen_evaluaciones": ops.get("resumen", {}),
               "congeladas": self.cartera["congeladas"], "cerradas": cer[-20:],
               # P06-T04: exposición sin cubrir de las monedas en desequilibrio (visible siempre).
               "exposicion_desnuda": self.cartera.get("exposicion_desnuda", {}),
               "exposicion_desnuda_usd": round(sum(v or 0 for v in (self.cartera.get("exposicion_desnuda") or {}).values()), 4),
               "resumen": {"n_cerradas": len(cer), "pnl_neto_usd": round(sum(x["pnl_neto_usd"] for x in cer), 4),
                           "funding_cobrado_usd": round(sum(x["funding_cobrado_usd"] for x in cer) + sum(x["funding_usd"] for x in posiciones), 4),
                           "comisiones_usd": round(sum(x["comisiones_usd"] for x in cer), 4)},
               "criterios": dict({k: self.c[k] for k in ("funding_min_anual_pct", "horas_amortizacion_max", "positivas_min_pct",
                                                         "base_max_pct", "capital_max_pct", "max_posiciones",
                                                         "apalancamiento_perp", "horas_max", "horizonte_neto_h")},
                                 # F2-05 (A3-U-024): el listón que de verdad abre la puerta (neto adverso a 72 h > 0)
                                 funding_minimo_neto_anual_pct=round(logica.funding_minimo_neto_anual_pct(self.c), 1),
                                 criterio_neto=logica.CRITERIO_NETO["id"]),
               "coste_ida_vuelta_pct": logica.coste_ida_vuelta_pct(self.c),
               "monedas_verificadas": sorted(aptas) if aptas else [],
               "ultima_apertura": apertura, "ultimos_cierres": cierres or []}
        _escribir_json(self.ruta_estado, out)
        return out


def _epoch(txt):
    try:
        return float(calendar.timegm(time.strptime(txt, "%Y-%m-%dT%H:%M:%SZ")))
    except (TypeError, ValueError):
        return 0.0


class HiloCarry:
    """El carry dentro del proceso del bot (29/11/2026): un hilo propio que toma carry.lock y hace una pasada cada
    intervalo_s. Si el bloqueo lo tiene otro proceso (un `python -m carry.motor` que siga en marcha), no hace nada y lo
    vuelve a intentar en la siguiente vuelta. Un fallo de una pasada nunca para el hilo ni el bot.
    evaluar(cerradas) -> dict opcional (el bot pasa promocion.estado_carry) para la etapa de promoción."""

    def __init__(self, raiz=AQUI, ledger=None, parar=None, huella=None, evaluar=None, crear=None):
        from instancia import _Bloqueo
        self.raiz, self.ledger, self.huella, self.evaluar = raiz, ledger, huella, evaluar
        self.parar = parar if parar is not None else threading.Event()
        self.crear = crear or (lambda: MotorCarry(raiz, ledger=ledger, huella=huella))
        self.bloqueo = _Bloqueo(os.path.join(raiz, "carry.lock"))
        self.motor = None
        self.hilo = None
        self.ultimo = None
        self.promocion = None
        self.estado = {"estado": "sin_arrancar", "motivo": None, "ts": None}

    def iniciar(self):
        self.hilo = threading.Thread(target=self._correr, name="carry", daemon=True)
        self.hilo.start()
        return self

    def _tomar(self):
        from instancia import InstanciaDuplicada
        try:
            self.bloqueo.tomar()
            return True
        except InstanciaDuplicada as e:
            self.estado = {"estado": "otro_proceso", "ts": time.time(),
                           "motivo": f"ya hay un motor de carry aparte en marcha ({e}); lo vuelvo a intentar en la siguiente vuelta"}
            return False
        except Exception as e:  # noqa: BLE001  (RA-09: disco lleno, permisos… al crear o abrir carry.lock)
            self.estado = {"estado": "fallo", "ts": time.time(),
                           "motivo": f"no pude tomar carry.lock ({type(e).__name__}: {e}); lo vuelvo a intentar en la siguiente vuelta"}
            return False

    def vuelta(self):
        """Una vuelta: toma el bloqueo si aún no lo tiene y, si lo tiene, hace una pasada. Devuelve la espera."""
        if self.motor is None:
            if not self._tomar():
                return INTERVALO_DEFECTO_S
            try:
                self.motor = self.crear()
            except Exception as e:  # noqa: BLE001
                self.soltar()
                self.estado = {"estado": "fallo", "ts": time.time(), "motivo": f"no pude crear el motor: {type(e).__name__}: {e}"}
                return INTERVALO_DEFECTO_S
        try:
            r = self.motor.pasada()
            self.ultimo = r
            self.estado = {"estado": r["estado"], "motivo": r.get("motivo"), "ts": r.get("ts")}
        except Exception as e:  # noqa: BLE001  (un fallo de red o de datos no debe parar el carry ni el bot)
            self.estado = {"estado": "fallo", "ts": time.time(), "motivo": f"fallo en la pasada: {type(e).__name__}: {e}"}
            try:
                self.motor.registro.anotar("carry_alerta", mensaje=self.estado["motivo"])
            except Exception:  # noqa: BLE001
                pass
        if self.evaluar is not None:
            try:
                self.promocion = self.evaluar(list(self.motor.cartera.get("cerradas") or []))
            except Exception as e:  # noqa: BLE001
                self.promocion = {"error": f"{type(e).__name__}: {e}"}
        return max(60, int(self.motor.extra.get("intervalo_s") or INTERVALO_DEFECTO_S))

    def _correr(self):
        while not self.parar.is_set():
            try:
                espera = self.vuelta()
            except Exception as e:  # noqa: BLE001  (RA-09: el hilo nunca muere por un fallo; lo reintenta)
                self.estado = {"estado": "fallo", "ts": time.time(),
                               "motivo": f"fallo en la vuelta: {type(e).__name__}: {e}; lo vuelvo a intentar"}
                espera = INTERVALO_DEFECTO_S
            if self.parar.wait(espera):
                break
        self.soltar()

    def detener(self, espera_s=30.0):
        """F4-02 (A2-S-012): para el hilo y ESPERA a que termine la pasada en curso (el contado y la cartera se guardan
        en dos archivos: cortar entre los dos dejaría el contado comprado sin la pata en la cartera). Devuelve True si
        el hilo ha terminado."""
        self.parar.set()
        if self.hilo is not None and self.hilo.is_alive() and self.hilo is not threading.current_thread():
            self.hilo.join(espera_s)
        return not (self.hilo is not None and self.hilo.is_alive())

    def soltar(self):
        try:
            self.bloqueo.soltar()
        except Exception:  # noqa: BLE001
            pass

    def resumen(self):
        """Lo esencial para panel_datos.json (el detalle sigue en carry_estado.json → /api/carry)."""
        u = self.ultimo or {}
        return {"en_bot": True, "vivo": bool(self.hilo is not None and self.hilo.is_alive()),
                "estado": self.estado.get("estado"), "motivo": self.estado.get("motivo"),
                "ts": self.estado.get("ts"), "cuenta": u.get("cuenta"), "abiertas": len(u.get("posiciones") or []),
                "resumen": u.get("resumen"), "monedas_verificadas": u.get("monedas_verificadas"),
                "huella": self.huella, "promocion": self.promocion,
                "error_ledger": getattr(getattr(self.motor, "registro", None), "ultimo_error_ledger", None)}


def bucle(raiz=AQUI):
    from instancia import InstanciaDuplicada, _Bloqueo
    bloqueo = _Bloqueo(os.path.join(raiz, "carry.lock"))
    try:
        bloqueo.tomar()
    except InstanciaDuplicada:
        print("Ya hay un motor de carry en marcha.")
        return 1
    motor = MotorCarry(raiz)
    print("Carry SIMULADO en marcha (dinero ficticio, solo lectura de la API pública). Ctrl+C para parar.")
    while True:
        try:
            r = motor.pasada()
            print(time.strftime("%H:%M:%S"), r["estado"], f"· {len(r['posiciones'])} abiertas · equity {r['cuenta']['equity_usd']} $", flush=True)
        except KeyboardInterrupt:
            return 0
        except Exception as e:                                   # un fallo de red o de datos no debe parar el motor
            motor.registro.anotar("carry_alerta", mensaje=f"fallo en la pasada: {type(e).__name__}: {e}")
            print("fallo en la pasada:", type(e).__name__, e, flush=True)
        try:
            time.sleep(motor.extra["intervalo_s"])
        except KeyboardInterrupt:
            return 0


if __name__ == "__main__":
    sys.exit(bucle())

