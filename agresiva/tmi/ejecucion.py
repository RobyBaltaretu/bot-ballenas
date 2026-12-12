"""Capa B: lo que una cuenta podría EJECUTAR de verdad con las órdenes del indicador. Cuenta ficticia propia
(papel_tmi.json), aparte de la agresiva, de su gemela y de la cuenta principal: ninguna otra estrategia toca sus
posiciones ni sus órdenes.

Reglas (ninguna orden se llena hacia atrás):
  - Al cierre de la vela de ruptura (STOP_ORDER_PLACED) se deja una orden STOP de entrada en el disparo del indicador,
    con su stop de protección. Solo cuentan las velas que empiezan DESPUÉS de ese cierre.
  - Las velas de ejecución (1 min en vivo; en la historia, la propia vela de 15 min) se recorren como en la agresiva:
    alcista o→l→h→c, bajista o→h→l→c. Una orden stop (entrada o protección) se dispara al tocar su precio y se llena con
    deslizamiento y comisión de tomador; si la vela ya abre más allá, a la apertura. Una orden límite (1R parcial y
    objetivo) solo se llena si el precio la CRUZA, a su precio y con comisión de creador.
  - El objetivo, el 1R y el nivel previo los calcula el indicador al CIERRE de la vela de entrada: hasta entonces solo
    está puesto el stop de protección. El paso del stop a la entrada se hace al cruzar el 1R (con el parcial) o al
    tocar el nivel previo, con las velas siguientes.
  - Lo que el indicador decide al cierre de una vela de 15 min (cancelar por «nipple wick», cerrar por «too fast» o por
    tiempo, cerrar porque la vela cerró más allá del stop) se ejecuta A MERCADO a ese cierre. Si la orden stop se llenó
    y el indicador cancela la operación (rotura sin mecha previa), la posición se cierra a ese cierre: es una entrada que
    ninguna orden real habría podido evitar y cuenta como «ejecutada_divergente».
  - Tamaño: riesgo_pct % del valor de la cuenta hasta el stop (con comisiones), redondeado a los decimales de la moneda;
    nada por debajo de min_orden_usd; apalancamiento ≤ el de la moneda y de forma que la liquidación quede más allá del
    stop. Controles globales de la agresiva (topes de abiertas y de margen, freno diario, pausa por caída y quiebra):
    lo que no pasa queda «rechazada_global».
"""

import math
import time

from agresiva import logica

CFG_B = {
    "cuenta_inicial_usd": 232.0,
    "riesgo_pct": 0.5,            # el único número de riesgo que da el repositorio original (agent/AGENT_PROMPT.md)
    "apalancamiento": 10,
    "max_abiertas": logica.CFG_DEFECTO["max_abiertas"],
    "margen_total_max_pct": logica.CFG_DEFECTO["margen_total_max_pct"],
    "min_orden_usd": logica.CFG_DEFECTO["min_orden_usd"],
    "comision_taker_pct": logica.CFG_DEFECTO["comision_taker_pct"],
    "comision_maker_pct": logica.CFG_DEFECTO["comision_maker_pct"],
    "desliz_pct": logica.CFG_DEFECTO["desliz_pct"],
    "freno_caida_pct": logica.CFG_DEFECTO["freno_caida_pct"],
    "pausa_freno_h": logica.CFG_DEFECTO["pausa_freno_h"],
    "freno_diario_pct": logica.CFG_DEFECTO["freno_diario_pct"],
    "quiebra_pct": logica.CFG_DEFECTO["quiebra_pct"],
    # "al_armar": la orden stop se deja al llegar STOP_ORDER_PLACED, como dice el paquete (order.active); si se llena sin
    #   mecha previa, el indicador la cancela al cierre y la posición se cierra a mercado (ejecutada_divergente).
    # "tras_mecha": la orden solo se deja tras una vela CERRADA con la mecha del rubber band; las entradas en las que la
    #   mecha y la rotura caen en la misma vela no se pueden ejecutar (no se sabe en tiempo real) y quedan no_ejecutadas.
    "politica_orden": "al_armar",
}
DIA_MS = 86_400_000
MAX_SENALES = 300
MAX_CERRADAS = 2000


def cfg_b(**cambios):
    out = dict(CFG_B)
    for k, v in cambios.items():
        if k not in CFG_B:
            raise ValueError(f"ajuste desconocido de la ejecución: {k}")
        out[k] = v
    return out


def estado_nuevo(ahora_ms, inicial):
    return {"version": 1, "creada_ms": int(ahora_ms), "inicial_usd": inicial, "saldo_usd": inicial, "pico_usd": inicial,
            "caida_max_pct": 0.0, "estado": "activa", "motivo_pausa": None, "pausa_hasta_ms": 0, "freno50_usado": False,
            "dia": None, "equity_dia": None, "sin_entradas_hasta_ms": 0, "ordenes": {}, "abiertas": {}, "cerradas": [],
            "senales": [], "curva": [], "contadores": {"descartadas": 0, "validas": 0, "rechazadas_global": 0,
                                                       "no_ejecutadas": 0, "ejecutadas": 0, "divergentes": 0},
            "ids_vistos": [], "esperando": {}}


def _camino(o, h, l, c):
    return [o, l, h, c] if c >= o else [o, h, l, c]


class CuentaTMI:
    def __init__(self, d, c=None, max_cerradas=MAX_CERRADAS):
        self.d = d
        self.c = c or cfg_b()
        self.max_cerradas = max_cerradas          # None = sin recorte (historia)

    # ------------------------------------------------------------ valoración
    def upnl(self, coin, marca):
        p = self.d["abiertas"].get(coin)
        if not p or marca is None:
            return 0.0
        return p["lado"] * (marca - p["entrada"]) * p["sz"]

    def equity(self, marcas):
        return self.d["saldo_usd"] + sum(self.upnl(k, (marcas or {}).get(k, p["entrada"])) for k, p in self.d["abiertas"].items())

    def margen_usado(self):
        return sum(p["sz"] * p["entrada"] / p["apal"] for p in self.d["abiertas"].values())

    # ------------------------------------------------------------ registro de señales
    def _senal(self, fila):
        self.d["senales"].append(fila)
        if len(self.d["senales"]) > MAX_SENALES:
            del self.d["senales"][: len(self.d["senales"]) - MAX_SENALES]
        return fila

    def descartada(self, coin, t_ms, lado, motivo):
        self.d["contadores"]["descartadas"] += 1
        return self._senal({"tipo": "senal", "estado": "descartada", "coin": coin, "t": int(t_ms), "lado": lado,
                            "motivo": motivo})

    # ------------------------------------------------------------ colocar la orden stop
    def colocar(self, coin, arm, mercado, ahora_ms, marcas, contar=True):
        """arm: {lado, trig, stop, t_ruptura, t_activa}. mercado: {sz_dec, apal_max}. Devuelve la fila de la señal."""
        sid = f"tmi-{coin}-{int(arm['t_ruptura'])}"
        if sid in self.d["ids_vistos"]:
            return {"estado": "duplicada", "id": sid}
        self.d["ids_vistos"] = (self.d["ids_vistos"] + [sid])[-500:]
        if contar:
            self.d["contadores"]["validas"] += 1
        fila = {"tipo": "senal", "id": sid, "coin": coin, "t": int(arm["t_ruptura"]), "lado": arm["lado"],
                "disparo": arm["trig"], "stop": arm["stop"]}
        motivo = self._bloqueo(ahora_ms, marcas)
        dist = abs(arm["trig"] - arm["stop"])
        if motivo is None and (dist <= 0 or not arm["trig"]):
            motivo = "sin distancia al stop"
        if motivo is None and coin in self.d["abiertas"]:
            motivo = "ya hay una posición del indicador en esta moneda"
        if motivo is None and len(self.d["abiertas"]) + len(self.d["ordenes"]) >= self.c["max_abiertas"]:
            motivo = f"tope de {self.c['max_abiertas']} órdenes y posiciones a la vez"
        tam = None
        if motivo is None:
            tam = self._tamano(arm["trig"], dist, mercado, marcas, lado=arm["lado"])
            if not tam["ok"]:
                motivo = tam["motivo"]
        if motivo:
            self.d["contadores"]["rechazadas_global"] += 1
            return self._senal(dict(fila, estado="rechazada_global", motivo=motivo))
        orden = {"id": sid, "coin": coin, "lado": arm["lado"], "trig": arm["trig"], "stop": arm["stop"], "sz": tam["sz"],
                 "apal": tam["apal"], "riesgo_usd": tam["riesgo_usd"], "t_desde": int(arm["t_activa"]),
                 "t_ruptura": int(arm["t_ruptura"]), "colocada_ms": int(ahora_ms)}
        self.d["ordenes"][coin] = orden
        return self._senal(dict(fila, estado="valida", sz=tam["sz"], apal=tam["apal"], riesgo_usd=round(tam["riesgo_usd"], 4),
                                notional_usd=round(tam["sz"] * arm["trig"], 4)))

    def _bloqueo(self, ahora_ms, marcas):
        d = self.d
        if d["estado"] == "quebrada":
            return "cuenta quebrada"
        if d["estado"] == "pausa" and ahora_ms < d["pausa_hasta_ms"]:
            return d["motivo_pausa"] or "pausa"
        if ahora_ms < d.get("sin_entradas_hasta_ms", 0):
            return f"freno diario ({self.c['freno_diario_pct']:g} % perdido hoy)"
        return None

    def _tamano(self, px, dist, mercado, marcas, lado=None):
        c = self.c
        eq = self.equity(marcas)
        riesgo = eq * c["riesgo_pct"] / 100
        if riesgo <= 0:
            return {"ok": False, "motivo": "cuenta sin saldo"}
        stop_frac = dist / px
        notional = riesgo / (stop_frac + 2 * c["comision_taker_pct"] / 100)
        apal_max = mercado.get("apal_max", 1)
        # F2-06 (A1-G-102): la liquidación, con el margen de MANTENIMIENTO de Hyperliquid (mitad del inicial al máximo de
        # la moneda), tiene que quedar al menos un 10 % más lejos que el stop (antes: 0,8/apal, sin mantenimiento).
        apal = logica.apal_con_stop(max(1, int(min(c["apalancamiento"], apal_max))), apal_max, stop_frac * 100, lado)
        tope = eq * c["margen_total_max_pct"] / 100 - self.margen_usado() - self._margen_ordenes()
        if tope <= 0:
            return {"ok": False, "motivo": f"margen comprometido al máximo ({c['margen_total_max_pct']:g} %)"}
        if notional / apal > tope:
            notional = tope * apal
        sz = logica.bajar(notional / px, mercado.get("sz_dec", 3))
        if sz * px < c["min_orden_usd"]:
            return {"ok": False, "motivo": f"orden de menos de {c['min_orden_usd']:g} $ (mínimo de Hyperliquid)"}
        return {"ok": True, "sz": sz, "apal": apal, "riesgo_usd": sz * dist}

    def _margen_ordenes(self):
        return sum(o["sz"] * o["trig"] / o["apal"] for o in self.d["ordenes"].values())

    # ------------------------------------------------------------ velas de ejecución
    def subvela(self, coin, t, o, h, l, c, fin_ms=None):
        """Pasa una vela de ejecución (1 min en vivo, 15 min en la historia) por la orden y la posición de la moneda."""
        ev = []
        orden = self.d["ordenes"].get(coin)
        if orden and t < orden["t_desde"]:
            orden = None                            # la orden aún no existía cuando empezó esta vela
        if not orden and coin not in self.d["abiertas"]:
            return ev
        tf = fin_ms if fin_ms is not None else t
        cam = _camino(o, h, l, c)
        # apertura de la vela
        if orden:
            lado = orden["lado"]
            if lado * (cam[0] - orden["trig"]) >= 0:
                ev.append(self._llenar(coin, orden, cam[0], t, hueco=True))
                orden = None
        self._gestion_punto(coin, cam[0], t, ev, hueco=True)
        for a, b in zip(cam, cam[1:]):
            if orden:
                lado = orden["lado"]
                if lado * (a - orden["trig"]) < 0 <= lado * (b - orden["trig"]):
                    ev.append(self._llenar(coin, orden, orden["trig"], t, hueco=False))
                    a = orden["trig"]
                    orden = None
            self._gestion_tramo(coin, a, b, t, ev)
        p = self.d["abiertas"].get(coin)
        if p:
            p["ultimo_ms"] = int(tf)
        return ev

    def _llenar(self, coin, orden, px, t, hueco):
        c = self.c
        lado = orden["lado"]
        fill = px * (1 + lado * c["desliz_pct"] / 100)
        com = orden["sz"] * fill * c["comision_taker_pct"] / 100
        del self.d["ordenes"][coin]
        self.d["saldo_usd"] -= com
        p = {"id": orden["id"], "coin": coin, "lado": lado, "entrada": fill, "disparo": orden["trig"], "sz": orden["sz"],
             "sz0": orden["sz"], "apal": orden["apal"], "stop": orden["stop"], "stop0": orden["stop"],
             "riesgo_usd": orden["riesgo_usd"], "t_entrada": int(t), "t_ruptura": orden["t_ruptura"], "plan": False,
             "eP_A": None, "r1": None, "tgt": None, "preLvl": None, "be": False, "parcial": False, "pnl_usd": -com,
             "comisiones_usd": com, "funding_usd": 0.0, "eventos": [{"tipo": "entrada", "px": fill, "t": int(t),
                                                                      "hueco": hueco}]}
        self.d["abiertas"][coin] = p
        return {"tipo": "tmi_entrada", "coin": coin, "id": p["id"], "px": fill, "sz": p["sz"], "t": int(t), "hueco": hueco}

    def _cerrar(self, coin, q, px, maker, t, motivo):
        p = self.d["abiertas"][coin]
        c = self.c
        q = min(q, p["sz"])
        pnl = p["lado"] * (px - p["entrada"]) * q
        com = q * px * (c["comision_maker_pct"] if maker else c["comision_taker_pct"]) / 100
        p["sz"] -= q
        if p["sz"] <= p["sz0"] * 1e-9:
            p["sz"] = 0.0
        p["pnl_usd"] += pnl - com
        p["comisiones_usd"] += com
        self.d["saldo_usd"] += pnl - com
        e = {"tipo": motivo, "px": px, "sz": q, "pnl_usd": pnl - com, "t": int(t)}
        p["eventos"].append(e)
        if p["sz"] == 0:
            return self._archivar(coin, motivo, px, t)
        return dict(e, tipo="tmi_" + motivo, coin=coin, id=p["id"])

    def _archivar(self, coin, motivo, px, t):
        p = self.d["abiertas"].pop(coin)
        r = p["pnl_usd"] / p["riesgo_usd"] if p["riesgo_usd"] else None
        fila = {"id": p["id"], "coin": coin, "lado": p["lado"], "t_ruptura": p["t_ruptura"], "t_entrada": p["t_entrada"],
                "t_salida": int(t), "entrada": p["entrada"], "disparo": p["disparo"], "salida_px": px, "salida": motivo,
                "sz0": p["sz0"], "apal": p["apal"], "riesgo_usd": p["riesgo_usd"], "pnl_usd": round(p["pnl_usd"], 6),
                "comisiones_usd": round(p["comisiones_usd"], 6), "funding_usd": round(p["funding_usd"], 6),
                "r": None if r is None else round(r, 4), "parcial": p["parcial"], "be": p["be"],
                "divergente": bool(p.get("divergente")), "r_indicador": p.get("r_indicador"),
                "motivo_indicador": p.get("motivo_indicador"), "eventos": p["eventos"]}
        self.d["cerradas"].append(fila)
        if self.max_cerradas and len(self.d["cerradas"]) > self.max_cerradas:
            del self.d["cerradas"][: len(self.d["cerradas"]) - self.max_cerradas]
        return dict(fila, tipo="tmi_cierre")

    def _stop(self, coin, px, t, hueco):
        p = self.d["abiertas"][coin]
        motivo = "stop_entrada" if p["be"] else "stop"
        fill = px * (1 - p["lado"] * self.c["desliz_pct"] / 100)
        return self._cerrar(coin, p["sz"], fill, False, t, motivo)

    def _gestion_punto(self, coin, px, t, ev, hueco):
        """Apertura de la vela: stop ya cruzado (se llena a la apertura) u órdenes límite ya cruzadas (a su precio)."""
        p = self.d["abiertas"].get(coin)
        if not p:
            return
        if p["lado"] * (px - p["stop"]) <= 0:
            ev.append(self._stop(coin, px, t, hueco))
            return
        if p["plan"]:
            self._favorables(coin, None, px, t, ev)

    def _gestion_tramo(self, coin, a, b, t, ev):
        p = self.d["abiertas"].get(coin)
        if not p or a == b:
            return
        f = lambda x: p["lado"] * x
        if f(b) < f(a):
            if f(b) <= f(p["stop"]) < f(a) or f(a) <= f(p["stop"]):
                ev.append(self._stop(coin, p["stop"] if f(a) > f(p["stop"]) else a, t, False))
        elif p["plan"]:
            self._favorables(coin, a, b, t, ev)

    def _favorables(self, coin, a, b, t, ev):
        """Niveles a favor entre a y b (a=None: la vela ya abre en b), en el orden en que el precio los alcanza."""
        p = self.d["abiertas"][coin]
        f = lambda x: p["lado"] * x
        niveles = []
        if not p["be"] and p["preLvl"] is not None:
            niveles.append((f(p["preLvl"]), "previo", p["preLvl"]))
        if not p["parcial"] and p["r1"] is not None and p.get("parcial_pct", 0) > 0:
            niveles.append((f(p["r1"]), "parcial", p["r1"]))
        if p["tgt"] is not None:
            niveles.append((f(p["tgt"]), "objetivo", p["tgt"]))
        for _, tipo, nivel in sorted(niveles):
            if coin not in self.d["abiertas"]:
                return
            if tipo == "previo":
                toca = f(b) >= f(nivel)
            else:                                  # orden límite: solo si el precio la cruza
                toca = f(b) > f(nivel) and (a is None or f(a) <= f(nivel))
            if not toca:
                continue
            if tipo == "previo":
                self._a_entrada(p, t, "nivel_previo")
            elif tipo == "parcial":
                q = logica.bajar(p["sz0"] * p["parcial_pct"] / 100, p.get("sz_dec", 8))
                if q * nivel < self.c["min_orden_usd"] or q <= 0:
                    p["parcial"] = True
                    p["eventos"].append({"tipo": "parcial_omitida", "t": int(t), "motivo": "menos del mínimo de la orden"})
                else:
                    p["parcial"] = True
                    ev.append(self._cerrar(coin, q, nivel, True, t, "parcial_1r"))
                if coin in self.d["abiertas"]:
                    self._a_entrada(p, t, "1R")
            else:
                ev.append(self._cerrar(coin, p["sz"], nivel, True, t, "objetivo"))

    @staticmethod
    def _a_entrada(p, t, por):
        if not p["be"]:
            p["be"] = True
            p["stop"] = p["eP_A"]
            p["eventos"].append({"tipo": "stop_a_entrada", "t": int(t), "por": por, "stop": p["stop"]})

    # ------------------------------------------------------------ cierre de la vela de 15 min
    def cierre_15m(self, coin, eventos_a, ind_s, vela, fin_ms, mercado, marcas, ahora_ms=None, parcial_pct=50.0):
        """Concilia con lo que el indicador decidió al cierre de la vela. `ind_s` es el estado del indicador tras la vela."""
        ev = []
        nombres = {e["evento"]: e for e in eventos_a}
        cierre = vela[4]
        p = self.d["abiertas"].get(coin)
        orden = self.d["ordenes"].get(coin)
        salida_a = nombres.get("EXIT") or nombres.get("_EXIT")
        op_a = (salida_a or {}).get("operacion")
        sid = f"tmi-{coin}-{int(ind_s['bT'])}" if ind_s.get("bT") is not None else None
        hecha = self._cerrada(sid)
        esperando = self.d.setdefault("esperando", {})
        if sid and esperando.get(coin) == sid and ("ENTRY" in nombres or "STOP_ORDER_CANCELLED" in nombres):
            del esperando[coin]
            self.d["contadores"]["no_ejecutadas"] += 1
            motivo = ("la mecha y la rotura cayeron en la misma vela: en tiempo real no se puede saber"
                      if "ENTRY" in nombres else "cancelada por el indicador antes de la mecha: "
                      + nombres["STOP_ORDER_CANCELLED"]["paquete"]["trade"]["note"])
            self._senal({"tipo": "senal", "id": sid, "coin": coin, "t": int(vela[0]), "lado": ind_s.get("sd"),
                         "estado": "no_ejecutada", "motivo": motivo})
        if "ENTRY" in nombres:
            if (p and p["id"] == sid and not p["plan"]) or hecha:
                src = op_a or {"entrada": ind_s["eP"], "r1": ind_s["r1"], "objetivo": ind_s["tgt"], "nivel_previo": ind_s["preLvl"]}
                if p and p["id"] == sid:
                    p.update(plan=True, eP_A=src["entrada"], r1=src["r1"], tgt=src["objetivo"], preLvl=src["nivel_previo"],
                             parcial_pct=parcial_pct, sz_dec=mercado.get("sz_dec", 8), entrada_indicador=src["entrada"])
                entrada = p["entrada"] if (p and p["id"] == sid) else hecha["entrada"]
                self.d["contadores"]["ejecutadas"] += 1
                self._senal({"tipo": "senal", "id": sid, "coin": coin, "t": int(vela[0]), "lado": ind_s["sd"],
                             "estado": "ejecutada", "entrada": entrada, "entrada_indicador": src["entrada"]})
            elif orden and orden["id"] == sid:
                del self.d["ordenes"][coin]
                self.d["contadores"]["no_ejecutadas"] += 1
                self._senal({"tipo": "senal", "id": sid, "coin": coin, "t": int(vela[0]), "lado": orden["lado"],
                             "estado": "no_ejecutada", "motivo": "el indicador entró pero la orden no se disparó con las velas de ejecución"})
        if "STOP_ORDER_CANCELLED" in nombres:
            nota = nombres["STOP_ORDER_CANCELLED"]["paquete"]["trade"]["note"]
            if orden and coin in self.d["ordenes"] and orden["id"] == sid:
                del self.d["ordenes"][coin]
                self.d["contadores"]["no_ejecutadas"] += 1
                self._senal({"tipo": "senal", "id": sid, "coin": coin, "t": int(vela[0]), "lado": orden["lado"],
                             "estado": "no_ejecutada", "motivo": "cancelada por el indicador: " + nota})
            p = self.d["abiertas"].get(coin)
            divergente = None
            if p and p["id"] == sid and not p["plan"]:
                p["divergente"] = True
                p["motivo_indicador"] = "cancelada: " + nota
                ev.append(self._cerrar(coin, p["sz"], cierre * (1 - p["lado"] * self.c["desliz_pct"] / 100), False, fin_ms,
                                       "cierre_divergente"))
                divergente = p
            elif hecha and not hecha.get("divergente"):
                hecha["divergente"], hecha["motivo_indicador"] = True, "cancelada: " + nota
                divergente = hecha
            if divergente:
                self.d["contadores"]["divergentes"] += 1
                self._senal({"tipo": "senal", "id": sid, "coin": coin, "t": int(vela[0]), "lado": divergente["lado"],
                             "estado": "ejecutada_divergente", "motivo": "la orden se llenó pero el indicador canceló: " + nota})
        p = self.d["abiertas"].get(coin)
        if p and "BREAKEVEN" in nombres and p["plan"]:
            self._a_entrada(p, fin_ms, "indicador")
        if p and salida_a:
            p["r_indicador"] = op_a["r"] if op_a else None
            p["motivo_indicador"] = op_a["motivo"] if op_a else None
            ev.append(self._cerrar(coin, p["sz"], cierre * (1 - p["lado"] * self.c["desliz_pct"] / 100), False, fin_ms,
                                   "cierre_indicador"))
        elif salida_a and op_a:
            # la posición ya se cerró con sus propias órdenes: se anota el R del indicador en su fila cerrada
            fila = self._cerrada(f"tmi-{coin}-{int(op_a['t_ruptura'])}")
            if fila:
                fila["r_indicador"], fila["motivo_indicador"] = op_a["r"], op_a["motivo"]
        arm = None
        if ind_s.get("bT") is not None:
            arm = {"lado": ind_s["sd"], "trig": ind_s["trig"], "stop": ind_s["bLo"] if ind_s["sd"] == 1 else ind_s["bHi"],
                   "t_ruptura": ind_s["bT"], "t_activa": fin_ms}
        cuando = ahora_ms if ahora_ms is not None else fin_ms
        if "STOP_ORDER_PLACED" in nombres:
            if self.c["politica_orden"] == "tras_mecha":
                self.d["contadores"]["validas"] += 1
                esperando[coin] = sid
                ev.append(dict(self._senal({"tipo": "senal", "id": sid, "coin": coin, "t": int(vela[0]), "lado": ind_s["sd"],
                                            "estado": "valida", "motivo": "esperando la mecha del rubber band",
                                            "disparo": ind_s["trig"], "stop": arm["stop"]}), tipo="tmi_senal"))
            else:
                ev.append(dict(self.colocar(coin, arm, mercado, cuando, marcas), tipo="tmi_senal"))
        if "_MECHA" in nombres and self.c["politica_orden"] == "tras_mecha" and esperando.get(coin) == sid:
            del esperando[coin]
            ev.append(dict(self.colocar(coin, arm, mercado, cuando, marcas, contar=False), tipo="tmi_senal"))
        for e in eventos_a:
            if e["evento"] == "_DESCARTE":
                ev.append(dict(self.descartada(coin, e["t"], e["lado"], e["motivo"]), tipo="tmi_senal"))
        return ev

    def _cerrada(self, sid):
        if sid is None:
            return None
        for fila in reversed(self.d["cerradas"][-50:]):
            if fila["id"] == sid:
                return fila
        return None

    # ------------------------------------------------------------ funding
    def funding(self, coin, precio, tasa, t_ms):
        p = self.d["abiertas"].get(coin)
        if not p or p["sz"] <= 0:
            return 0.0
        pago = -p["lado"] * p["sz"] * precio * tasa
        p["funding_usd"] += pago
        p["pnl_usd"] += pago
        self.d["saldo_usd"] += pago
        return pago

    # ------------------------------------------------------------ frenos (los de la agresiva, en esta cuenta)
    def frenos(self, ahora_ms, marcas, cierres=None):
        d, c = self.d, self.c
        ev = []
        eq = self.equity(marcas)
        dia = int(ahora_ms // DIA_MS)
        if d["dia"] != dia:
            d["dia"], d["equity_dia"] = dia, eq
        d["pico_usd"] = max(d["pico_usd"], eq)
        if d["pico_usd"] > 0:
            d["caida_max_pct"] = max(d["caida_max_pct"], (1 - eq / d["pico_usd"]) * 100)
        if d["estado"] == "quebrada":
            return ev
        if d["estado"] == "pausa" and ahora_ms >= d["pausa_hasta_ms"]:
            d["estado"], d["motivo_pausa"] = "activa", None
            ev.append({"tipo": "tmi_fin_pausa", "t": int(ahora_ms)})
        if eq < d["inicial_usd"] * c["quiebra_pct"] / 100:
            for coin in list(d["abiertas"]):
                px = (marcas or {}).get(coin) or (cierres or {}).get(coin) or d["abiertas"][coin]["entrada"]
                ev.append(self._cerrar(coin, d["abiertas"][coin]["sz"], px * (1 - d["abiertas"][coin]["lado"] * c["desliz_pct"] / 100),
                                       False, ahora_ms, "quiebra"))
            d["ordenes"].clear()
            d["estado"] = "quebrada"
            ev.append({"tipo": "tmi_quiebra", "t": int(ahora_ms), "equity_usd": round(eq, 4)})
            return ev
        if not d["freno50_usado"] and eq < d["inicial_usd"] * (1 - c["freno_caida_pct"] / 100):
            d["freno50_usado"] = True
            d["estado"], d["pausa_hasta_ms"] = "pausa", int(ahora_ms + c["pausa_freno_h"] * 3_600_000)
            d["motivo_pausa"] = f"pausa de {c['pausa_freno_h']} h por perder el {c['freno_caida_pct']:g} %"
            d["ordenes"].clear()
            ev.append({"tipo": "tmi_pausa", "t": int(ahora_ms), "equity_usd": round(eq, 4)})
        if d["equity_dia"] and eq < d["equity_dia"] * (1 - c["freno_diario_pct"] / 100) and ahora_ms >= d.get("sin_entradas_hasta_ms", 0):
            d["sin_entradas_hasta_ms"] = (dia + 1) * DIA_MS
            ev.append({"tipo": "tmi_freno_diario", "t": int(ahora_ms), "equity_usd": round(eq, 4)})
        return ev

    def reiniciar(self, ahora_ms):
        """Etapa nueva tras una quiebra (en vivo solo a mano; en la historia, para seguir midiendo como la agresiva).
        Vuelve al saldo inicial; cierres, señales y contadores se conservan y la etapa queda contada."""
        d = self.d
        etapa = d.setdefault("etapas", [])
        etapa.append({"n": len(etapa) + 1, "inicio_ms": d.get("etapa_inicio_ms", d["creada_ms"]), "fin_ms": int(ahora_ms),
                      "final_usd": round(d["saldo_usd"], 4), "estado_final": d["estado"]})
        nuevo = estado_nuevo(ahora_ms, d["inicial_usd"])
        for k in ("saldo_usd", "pico_usd", "estado", "motivo_pausa", "pausa_hasta_ms", "freno50_usado", "dia",
                  "equity_dia", "sin_entradas_hasta_ms"):
            d[k] = nuevo[k]
        d["etapa_inicio_ms"] = int(ahora_ms)
        d["ordenes"].clear()
        return etapa[-1]

    def anotar_curva(self, ahora_ms, marcas, cada_ms=900_000):
        cur = self.d["curva"]
        if cur and ahora_ms - cur[-1][0] < cada_ms:
            return
        cur.append([int(ahora_ms), round(self.equity(marcas), 4)])
        if len(cur) > 20000:
            del cur[: len(cur) - 20000]


def ahora_ms():
    return int(time.time() * 1000)


def resumen(filas, clave="r"):
    rs = [f[clave] for f in filas if f.get(clave) is not None]
    if not rs:
        return {"n": 0}
    m = sum(rs) / len(rs)
    sd = math.sqrt(sum((x - m) ** 2 for x in rs) / (len(rs) - 1)) if len(rs) > 1 else 0.0
    return {"n": len(rs), "r_media": round(m, 4), "r_total": round(sum(rs), 3),
            "acierto_pct": round(sum(1 for x in rs if x > 0.05) / len(rs) * 100, 1),
            "t": round(m / (sd / math.sqrt(len(rs))), 2) if sd > 0 else None}
