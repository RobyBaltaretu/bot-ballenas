"""The Mathematical Indicator (tmi_15m) en vivo, SIMULADO.

Desde el 17/12/2026 corre en su PROPIO proceso (agresiva/tmi/motor.py, `python -m agresiva.tmi.motor`), aparte de la
cuenta agresiva: un fallo, una pausa o el apagado de una no paran a la otra. Cuenta, órdenes, posiciones y registros PROPIOS:
  papel_tmi.json          cuenta ficticia del indicador (capa B) + estado de cada gráfico (capa A) para reanudar;
  tmi_estado.json         lo que lee el panel (/api/agresiva → «tmi»);
  registro/tmi.jsonl      paquetes del indicador (PACKET_SCHEMA) y eventos de la cuenta, cada uno con su id (sin duplicados);
  registro/tmi_analista.jsonl  explicaciones del analista y sus divergencias (el analista nunca toca las señales).

Datos: solo consultas públicas de lectura (/info: candleSnapshot y fundingHistory) por la puerta de la agresiva.
Hyperliquid solo sirve las últimas 5000 velas de cada intervalo, así que cada gráfico se prepara así (calentamiento):
  - D y W con velas diarias cerradas, H (4 h) y O (1 h) con sus velas cerradas, todas anteriores al inicio del repaso;
  - repaso con las velas de 15 min desde un lunes 00:00 UTC dentro de las últimas 4800 (≈ 50 días): ahí nacen niveles,
    zonas y escalera. Lo que TradingView arrastre de antes de ese lunes (niveles muy antiguos) no está: es una diferencia
    inevitable (informe, sección 6). Las señales del repaso NO se operan: la cuenta solo actúa desde que el gráfico está listo.

Ejecución (capa B, ejecucion.CuentaTMI): velas de 1 min CERRADAS posteriores a cada orden; las decisiones del indicador se
aplican al cierre de su vela de 15 min, en orden. Una orden nunca se llena con una vela que empezó antes de colocarla.

Ajustes en agresiva_config.json → "tmi": {"activo": true|false, "max_monedas": 20, "semillas_por_pasada": 1, y cualquier
clave de ejecucion.CFG_B}. Las reglas del indicador NO se ajustan: preset ORIGINAL (preset.py).
"""

import hashlib
import json
import os
import time

from agresiva.tmi import analista as AN
from agresiva.tmi import ejecucion as EJ
from agresiva.tmi import preset as P
from agresiva.tmi.indicador import Indicador

Q = 900_000
MIN = 60_000
HORA = 3_600_000
DIA = 86_400_000
VELAS_REPASO = 4800          # Hyperliquid solo sirve las últimas 5000 velas de cada intervalo
VELAS_D, VELAS_H, VELAS_O = 400, 200, 200
GUARDA_V15 = 96               # velas de 15 min guardadas por moneda para el gráfico del panel (24 h)
CFG_VIVO = {"activo": True, "max_monedas": 20, "semillas_por_pasada": 1}
PUBLICOS = ("SESSION_BIAS", "STOP_ORDER_PLACED", "STOP_ORDER_CANCELLED", "ENTRY", "BREAKEVEN", "TOO_FAST_TAKE_PROFIT",
            "EXIT", "BAR_CLOSE")
MAX_IDS = 5000


def _leer(ruta, defecto):
    try:
        with open(ruta, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return defecto


def _escribir(ruta, datos):
    from compat import reemplazar
    os.makedirs(os.path.dirname(ruta) or ".", exist_ok=True)
    tmp = ruta + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(datos, fh, ensure_ascii=False, separators=(",", ":"))
    reemplazar(tmp, ruta)


def huella_indicador(c):
    """Si cambia la configuración del indicador, los gráficos se vuelven a preparar (nunca se mezclan estados)."""
    return hashlib.sha256(json.dumps(c, sort_keys=True).encode()).hexdigest()[:16]


def inicio_repaso(fin_ms):
    """El primer lunes 00:00 UTC con, como mucho, VELAS_REPASO velas de 15 min hasta fin_ms."""
    t0 = fin_ms - VELAS_REPASO * Q
    dia = -(-t0 // DIA)                              # primer día completo
    dia += (-(dia + 3)) % 7                          # 1970-01-05 (día 4) fue lunes: (4 + 3) % 7 == 0
    return dia * DIA


def semanas(diarias):
    """Velas diarias [t,o,h,l,c] → semanales (lunes 00:00 UTC). Solo semanas COMPLETAS (7 días)."""
    out, cur, n = [], None, 0
    for t, o, h, l, c in diarias:
        ini = (t // DIA - ((t // DIA + 3) % 7)) * DIA
        if cur is None or cur[0] != ini:
            if cur is not None and n == 7:
                out.append(cur)
            cur, n = [ini, o, h, l, c], 0
        else:
            cur[2], cur[3], cur[4] = max(cur[2], h), min(cur[3], l), c
        n += 1
    if cur is not None and n == 7:
        out.append(cur)
    return out


def _filas(lista):
    return [[int(x["t"]), float(x["o"]), float(x["h"]), float(x["l"]), float(x["c"])] for x in sorted(lista or [], key=lambda x: x["t"])]


def resumen_historia(x):
    """tmi_historia.json sin las listas por operación (el panel solo necesita los resúmenes)."""
    if not isinstance(x, dict):
        return None
    return {k: v for k, v in x.items() if k not in ("cerradas_b", "ops_a", "senales_b")}


class Diario:
    """registro/*.jsonl con id por línea: tras un corte entre escribir y guardar el estado, la misma línea no se repite."""

    def __init__(self, ruta):
        self.ruta = ruta
        self.ids = set()
        try:
            with open(ruta, "rb") as fh:                    # solo la cola: el archivo crece y no se lee entero
                fh.seek(0, os.SEEK_END)
                fh.seek(max(0, fh.tell() - 4_000_000))
                cola = fh.read().decode("utf-8", "replace").splitlines()[-MAX_IDS:]
            for linea in cola:
                try:
                    self.ids.add(json.loads(linea).get("id"))
                except ValueError:
                    continue
        except OSError:
            pass

    def anotar(self, id_, tipo, **datos):
        if id_ in self.ids:
            return False
        os.makedirs(os.path.dirname(self.ruta), exist_ok=True)
        fila = dict({"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "tipo": tipo}, **datos)
        fila["id"] = id_                                   # el id de la línea manda (el de la señal va en «senal»)
        with open(self.ruta, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(fila, ensure_ascii=False) + "\n")
        self.ids.add(id_)
        if len(self.ids) > 4 * MAX_IDS:
            self.ids = set(list(self.ids)[-MAX_IDS:])
        return True


class MotorTMI:
    def __init__(self, raiz, info, esperar=time.sleep, reloj=time.time, c_ind=None):
        self.raiz, self.info, self.esperar, self.reloj = raiz, info, esperar, reloj
        self.c_ind = c_ind or P.cfg()                # preset ORIGINAL, sin cambios
        self.huella = huella_indicador(self.c_ind)
        self.ruta = os.path.join(raiz, "papel_tmi.json")
        self.ruta_estado = os.path.join(raiz, "tmi_estado.json")
        self.diario = Diario(os.path.join(raiz, "registro", "tmi.jsonl"))
        self.diario_an = Diario(os.path.join(raiz, "registro", "tmi_analista.jsonl"))
        self.recargar_config()
        d = _leer(self.ruta, None)
        if not d or d.get("huella_indicador") != self.huella:
            viejo = d
            d = {"huella_indicador": self.huella, "cuenta": EJ.estado_nuevo(self.reloj() * 1000, self.cb["cuenta_inicial_usd"]),
                 "graficos": {}, "visto_1m": {}, "funding_hasta": {}}
            if viejo:                                  # otra configuración del indicador: se guarda la cuenta, no el estado
                d["cuenta"] = viejo.get("cuenta") or d["cuenta"]
        self.d = d
        self.cuenta = EJ.CuentaTMI(d["cuenta"], self.cb)
        self.ind = {coin: Indicador(self.c_ind, estado=g["s"], simbolo=coin, decimales=g.get("dec", 8))
                    for coin, g in d["graficos"].items() if g.get("listo")}
        self.v15 = {}
        self.paquetes, self.analisis, self.alertas = [], [], []
        self.contadores = {"divergencias_analista": 0, "analista_no_disponible": 0}

    def recargar_config(self):
        propia = (_leer(os.path.join(self.raiz, "agresiva_config.json"), {}) or {}).get("tmi") or {}
        self.cv = dict(CFG_VIVO, **{k: v for k, v in propia.items() if k in CFG_VIVO})
        self.cb = EJ.cfg_b(**{k: v for k, v in propia.items() if k in EJ.CFG_B})
        if hasattr(self, "cuenta"):
            self.cuenta.c = self.cb

    def _alerta(self, mensaje):
        self.alertas = (self.alertas + [{"ts": self.reloj(), "mensaje": mensaje}])[-10:]
        self.diario.anotar(f"alerta-{int(self.reloj())}-{len(self.alertas)}", "tmi_alerta", mensaje=mensaje)

    # ------------------------------------------------------------ lectura de velas (solo /info público)
    def _velas(self, coin, iv, desde, hasta, pausa):
        out = self.info({"type": "candleSnapshot", "req": {"coin": coin, "interval": iv, "startTime": int(desde),
                                                           "endTime": int(hasta)}})
        self.esperar(pausa)
        return _filas(out)

    # ------------------------------------------------------------ preparar un gráfico (calentamiento)
    def preparar(self, coin, fin_ms, mercado, pausa=0.0):
        ini = inicio_repaso(fin_ms)
        dec = max(0, 6 - int(mercado.get("sz_dec", 0)))          # decimales de precio de Hyperliquid (perpetuos)
        ind = Indicador(self.c_ind, simbolo=coin, decimales=dec)
        d1 = [v for v in self._velas(coin, "1d", ini - VELAS_D * DIA, ini, pausa) if v[0] + DIA <= ini]
        ind.sembrar("D", d1)
        ind.sembrar("W", semanas(d1))
        ind.sembrar("H", [v for v in self._velas(coin, "4h", ini - VELAS_H * 4 * HORA, ini, pausa) if v[0] + 4 * HORA <= ini])
        if ind.oOk:
            ind.sembrar("O", [v for v in self._velas(coin, "1h", ini - VELAS_O * HORA, ini, pausa) if v[0] + HORA <= ini])
        repaso = [v for v in self._velas(coin, "15m", ini, fin_ms, pausa) if v[0] + Q <= fin_ms]
        for v in repaso:
            ind.paso(*v)                              # calentamiento: sus señales no se operan
        self.ind[coin] = ind
        self.v15[coin] = repaso[-GUARDA_V15:]
        self.d["graficos"][coin] = {"listo": True, "dec": dec, "s": ind.s, "desde": ini, "repaso": len(repaso)}
        self.diario.anotar(f"preparado-{coin}-{ini}-{ind.s['t']}", "tmi_grafico_preparado", coin=coin, desde=ini,
                           velas_repaso=len(repaso), velas_d=len(d1))
        return ind

    # ------------------------------------------------------------ una pasada
    def pasada(self, ahora_s, mercado, marcas, universo, velas15_agresiva=None, pausa=3.0):
        self.recargar_config()
        if not self.cv["activo"]:
            return self._estado(ahora_s, "apagado", "agresiva_config.json → tmi.activo = false", marcas)
        if (_leer(os.path.join(self.raiz, "config.json"), {}) or {}).get("modo") != "simulado":
            return self._estado(ahora_s, "parado", "el bot no está en modo simulado: el indicador solo opera en PAPER", marcas)
        fin = int(ahora_s * 1000)
        ahora_ms = fin
        uni = [c for c in (universo or []) if c in mercado][: int(self.cv["max_monedas"])]
        activas = set(self.cuenta.d["ordenes"]) | set(self.cuenta.d["abiertas"])
        for coin in list(self.ind):                    # fuera del universo y sin nada abierto: se suelta el gráfico
            if coin not in uni and coin not in activas:
                del self.ind[coin]
                self.d["graficos"].pop(coin, None)
                self.v15.pop(coin, None)
        for coin, ind in list(self.ind.items()):       # demasiado tiempo parado: ya no hay velas para seguir
            if ind.s["t"] is not None and ind.s["t"] < fin - (VELAS_REPASO - 10) * Q and coin not in activas:
                del self.ind[coin]
                self.d["graficos"].pop(coin, None)
                self._alerta(f"{coin}: el gráfico llevaba demasiado parado; se vuelve a preparar")
        nuevos = 0
        eventos_b = []
        try:
            for coin in uni:
                if coin not in self.ind and nuevos < int(self.cv["semillas_por_pasada"]):
                    nuevos += 1
                    self.preparar(coin, fin, mercado[coin], pausa)
            for coin in sorted(self.ind):
                try:
                    eventos_b += self._moneda(coin, fin, ahora_ms, mercado, marcas, uni, velas15_agresiva or {}, pausa)
                except Exception as e:                 # noqa: BLE001 — una moneda no bloquea a las demás
                    if type(e).__name__ == "ErrorLimite":
                        raise
                    self._alerta(f"{coin}: {type(e).__name__}: {e}")
            eventos_b += self._funding(fin, marcas, pausa)
        except Exception as e:                         # noqa: BLE001 — límite de la API: se sigue en la próxima pasada
            self._alerta(f"pasada incompleta: {type(e).__name__}: {e}")
        for e in self.cuenta.frenos(ahora_ms, marcas):
            eventos_b.append(e)
        self.cuenta.anotar_curva(ahora_ms, marcas)
        for e in eventos_b:
            self._anotar_b(e)
        for coin, ind in self.ind.items():
            self.d["graficos"][coin]["s"] = ind.s
        _escribir(self.ruta, self.d)
        return self._estado(ahora_s, "activo", None, marcas)

    def _moneda(self, coin, fin, ahora_ms, mercado, marcas, uni, v15_ag, pausa):
        ind = self.ind[coin]
        desde = (ind.s["t"] + Q) if ind.s["t"] is not None else fin - Q
        ultima = fin // Q * Q - Q                      # la última vela de 15 min cerrada
        if desde > ultima:
            nuevas = []
        else:
            ag = [[v["t"], v["o"], v["h"], v["l"], v["c"]] for v in (v15_ag.get(coin) or []) if v["t"] >= desde]
            if ag and ag[0][0] == desde and ag[-1][0] == ultima:
                nuevas = ag                            # las mismas velas que acaba de leer la agresiva: sin consulta extra
            else:
                nuevas = [v for v in self._velas(coin, "15m", desde, fin, pausa) if v[0] + Q <= fin and v[0] >= desde]
        ev = []
        un_min = None
        for v in nuevas:
            if self._activa(coin):
                if un_min is None:
                    un_min = self._velas_1m(coin, fin, pausa)
                ev += self._ejecutar_1m(coin, un_min, v[0] + Q, v)
            evs = ind.paso(*v)
            self.v15[coin] = (self.v15.get(coin, []) + [v])[-GUARDA_V15:]
            if not evs:
                continue
            self._paquetes(coin, evs, mercado[coin].get("sz_dec", 4))
            if coin not in uni:                         # fuera del universo: no se arman órdenes nuevas (como en la historia)
                evs = [e for e in evs if e["evento"] not in ("STOP_ORDER_PLACED", "_DESCARTE", "_MECHA")]
            antes = coin in self.cuenta.d["ordenes"]
            ev += self.cuenta.cierre_15m(coin, evs, ind.s, v, v[0] + Q, mercado[coin], marcas, ahora_ms)
            if coin in self.cuenta.d["ordenes"] and not antes:
                self.d["visto_1m"][coin] = v[0] + Q    # la orden solo ve velas posteriores a su colocación
        if self._activa(coin):
            if un_min is None:
                un_min = self._velas_1m(coin, fin, pausa)
            ev += self._ejecutar_1m(coin, un_min, fin, None)
        else:
            self.d["visto_1m"].pop(coin, None)
        return ev

    def _activa(self, coin):
        return coin in self.cuenta.d["ordenes"] or coin in self.cuenta.d["abiertas"]

    def _velas_1m(self, coin, fin, pausa):
        desde = self.d["visto_1m"].get(coin) or (fin // MIN * MIN - 15 * MIN)
        return [v for v in self._velas(coin, "1m", desde, fin, pausa) if v[0] + MIN <= fin]

    def _ejecutar_1m(self, coin, velas, hasta, vela15):
        """Velas de 1 min cerradas con inicio en [visto, hasta). Si falta un tramo (más viejo que lo que sirve
        Hyperliquid), se usa la propia vela de 15 min como vela de ejecución (como en la historia) y se anota."""
        visto = self.d["visto_1m"].get(coin) or 0
        ev = []
        tramo = [v for v in velas if visto <= v[0] and v[0] + MIN <= hasta]
        if vela15 is not None and visto <= vela15[0] and (not tramo or tramo[0][0] > vela15[0]):
            tramo = [vela15]
            self._alerta(f"{coin}: faltan velas de 1 min de {time.strftime('%d/%m %H:%M', time.gmtime(vela15[0] / 1000))};"
                         " se ejecuta con la vela de 15 min")
        for v in tramo:
            paso = Q if (vela15 is not None and v is vela15) else MIN
            ev += self.cuenta.subvela(coin, v[0], v[1], v[2], v[3], v[4], v[0] + paso)
            self.d["visto_1m"][coin] = v[0] + paso
        return ev

    def _funding(self, fin, marcas, pausa):
        ev = []
        for coin, p in list(self.cuenta.d["abiertas"].items()):
            hasta = self.d["funding_hasta"].get(coin) or p["t_entrada"]
            if fin < hasta // HORA * HORA + HORA + MIN:
                continue
            filas = self.info({"type": "fundingHistory", "coin": coin, "startTime": int(hasta) + 1})
            self.esperar(pausa)
            for x in sorted(filas or [], key=lambda x: x["time"]):
                t = int(x["time"])
                if t > hasta and t > p["t_entrada"] and coin in self.cuenta.d["abiertas"]:
                    pago = self.cuenta.funding(coin, marcas.get(coin) or p["entrada"], float(x["fundingRate"]), t)
                    ev.append({"tipo": "tmi_funding", "coin": coin, "id": p["id"], "t": t, "tasa": float(x["fundingRate"]),
                               "pago_usd": round(pago, 6)})
                    hasta = t
            self.d["funding_hasta"][coin] = hasta
        for coin in list(self.d["funding_hasta"]):
            if coin not in self.cuenta.d["abiertas"]:
                del self.d["funding_hasta"][coin]
        return ev

    # ------------------------------------------------------------ registros
    def _paquetes(self, coin, evs, sz_dec=4):
        cuenta = self.cuenta.equity(None)
        for e in evs:
            if e["evento"] not in PUBLICOS:
                continue
            pk = e["paquete"]
            if self.diario.anotar(f"{coin}-{e['t']}-{e['evento']}", "tmi_paquete", coin=coin, evento=e["evento"],
                                  t=e["t"], paquete=pk):
                if e["evento"] != "BAR_CLOSE":
                    self.paquetes = (self.paquetes + [{"coin": coin, "t": e["t"], "evento": e["evento"],
                                                       "paquete": pk}])[-40:]
            try:                                   # el analista solo explica: si falla, la señal sigue igual
                a = AN.analizar(pk, cuenta_usd=cuenta, riesgo_pct=self.cb["riesgo_pct"], sz_dec=sz_dec)
            except Exception as ex:                # noqa: BLE001 — cualquier fallo del analista se anota y se sigue
                self.contadores["analista_no_disponible"] += 1
                self.diario_an.anotar(f"an-{coin}-{e['t']}-{e['evento']}", "tmi_analista_no_disponible", coin=coin,
                                      evento=e["evento"], error=f"{type(ex).__name__}: {ex}")
                continue
            div = AN.divergencia(e["evento"], a)
            if div:
                self.contadores["divergencias_analista"] += 1
            self.diario_an.anotar(f"an-{coin}-{e['t']}-{e['evento']}", "tmi_analista", coin=coin, evento=e["evento"],
                                  t=e["t"], analisis=a, divergencia=div)
            if e["evento"] != "BAR_CLOSE":
                self.analisis = (self.analisis + [{"coin": coin, "t": e["t"], "evento": e["evento"], "decision": a["decision"],
                                                   "resumen": a["plain_english"], "divergencia": div}])[-40:]

    def _anotar_b(self, e):
        tipo = e.get("tipo", "tmi_evento")
        clave = e.get("id") or e.get("coin") or ""
        datos = {k: v for k, v in e.items() if k not in ("tipo", "eventos", "id")}
        if e.get("id"):
            datos["senal"] = e["id"]
        self.diario.anotar(f"{tipo}-{clave}-{e.get('t')}-{e.get('estado', '')}", tipo, **datos)

    # ------------------------------------------------------------ estado para el panel
    def _estado(self, ahora_s, estado, motivo, marcas):
        cu = self.cuenta.d
        abiertas = []
        for coin, p in cu["abiertas"].items():
            m = (marcas or {}).get(coin)
            abiertas.append({k: p.get(k) for k in ("id", "coin", "lado", "entrada", "disparo", "stop", "stop0", "sz", "sz0",
                                                    "apal", "riesgo_usd", "t_entrada", "r1", "tgt", "preLvl", "be",
                                                    "parcial", "pnl_usd", "funding_usd", "eventos")}
                            | {"marca": m, "r_abierta": round((self.cuenta.upnl(coin, m) + p["pnl_usd"]) / p["riesgo_usd"], 3)
                               if (m and p["riesgo_usd"]) else None, "velas": self.v15.get(coin, [])[-GUARDA_V15:]})
        graficos = {}
        for coin, ind in self.ind.items():
            s = ind.s
            graficos[coin] = {"estado": ind.status_now(), "sesgo": {1: "BUY", -1: "SELL"}.get(s["sBias"], "NONE"),
                              "porque": s["sWhy"], "modo": "PULLBACK" if s["sMode"] == 2 else "BREAKOUT",
                              "ultima_vela": s["t"], "ultimo_descarte": s["lastSkip"],
                              "registro": {"operaciones": s["nTr"], "ganadas": s["nW"], "perdidas": s["nL"],
                                           "neto_r": round(s["sumR"], 2)}}
        out = {"id": P.ID_ESTRATEGIA, "nombre": P.NOMBRE, "schema": P.SCHEMA, "ts": ahora_s, "estado": estado,
               "motivo": motivo, "simulado": True, "modo": "PAPER", "referencia": P.REFERENCIA, "preset": "ORIGINAL",
               "diferencias_preset": P.diferencias(self.c_ind), "config_ejecucion": self.cb, "config_vivo": self.cv,
               "cuenta": {"inicial_usd": cu["inicial_usd"], "saldo_usd": round(cu["saldo_usd"], 4),
                          "equity_usd": round(self.cuenta.equity(marcas), 4), "caida_max_pct": round(cu["caida_max_pct"], 2),
                          "estado": cu["estado"], "motivo_pausa": cu["motivo_pausa"], "contadores": cu["contadores"]},
               "resumen": EJ.resumen(cu["cerradas"]), "resumen_indicador": EJ.resumen(cu["cerradas"], "r_indicador"),
               "ordenes": list(cu["ordenes"].values()), "abiertas": abiertas, "cerradas": cu["cerradas"][-50:][::-1],
               "senales": cu["senales"][-60:][::-1], "graficos": graficos, "paquetes": self.paquetes[::-1],
               "analista": self.analisis[::-1], "contadores_analista": self.contadores, "alertas": self.alertas[::-1],
               "curva": cu["curva"][-500:], "prerregistro": self._prerregistro(ahora_s),
               "historia": resumen_historia(_leer(os.path.join(self.raiz, "tmi_historia.json"), None))}
        _escribir(self.ruta_estado, out)
        return out

    def _prerregistro(self, ahora_s):
        """Estado del prerregistro en vivo (preregistro.PRERREGISTROS_VIVOS["tmi_original"], 17/12/2026). Solo informa:
        el TMI no tiene cortacircuitos propio (sus frenos de cuenta ya existen). Un fallo aquí no para nada."""
        try:
            import preregistro
            ops = [{"t": f["t_entrada"] / 1000, "cierre_ts": f["t_salida"] / 1000, "r": f.get("r"),
                    "costes_r": preregistro.costes_r(f.get("comisiones_usd"), f.get("funding_usd"), f.get("riesgo_usd"))}
                   for f in self.cuenta.d.get("cerradas") or [] if f.get("t_entrada") and f.get("t_salida")]
            return preregistro.estado_vivo("tmi_original", ops, ahora_s)
        except Exception as e:             # noqa: BLE001
            return {"estado": "error", "motivo": f"{type(e).__name__}: {e}"}

    def parado(self, ahora_s, motivo):
        return self._estado(ahora_s, "parado", motivo, {})
