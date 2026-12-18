"""
Memoria del bot reducida al PROBADOR mínimo (P01-T08, 30/11/2026). Nunca opera, veta ni dimensiona.

Guarda cada señal que el bot estudia con su estrategia, sus rasgos y el veredicto (solo medido) del cerebro, y su
resultado en "R" cuando se conoce (+2 R = ganó el doble de lo que arriesgaba, -1 R = saltó el stop-loss):
  - real:      operaciones que el bot abrió de verdad (en simulado: dinero ficticio).
  - sombra:    señales que NO se operaron, seguidas "en papel" con la misma gestión de salida (estrategia.SimSalida).
  - shadow:    intenciones del modo shadow.
  - aspirante: ideas de investigación en observación.
Con eso el probador compara, por estrategia y por veredicto del cerebro (aceptadas frente a rechazadas), resultados
de señales comparables.

Retirado en P01-T08 (vía memoria: n=7, −0,822 R, IC95 negativo): los vecinos más cercanos (valorar), la reputación que
vetaba ballenas y la lectura de los casos del laboratorio (aprendizaje_lab.json, que solo usaban los vecinos).

Esquema versionado (VERSION_ESQUEMA). La migración NO destruye nada: los registros antiguos se conservan con todos sus
campos (los obsoletos, en CAMPOS_OBSOLETOS, simplemente ya no se leen) y lo que sobra de MAX_REGISTROS se archiva en
aprendizaje_archivo.jsonl en vez de borrarse.
"""

import json
import os
import time
import uuid

from compat import reemplazar
from estrategia import SimSalida

MAX_REGISTROS = 5000
VERSION_ESQUEMA = 2
# Campos que los registros antiguos pueden traer y que ya no se leen (se conservan tal cual).
CAMPOS_OBSOLETOS = ("juicio_aprendizaje", "explorando", "exploracion_amplia", "cartera_funding", "ballenas")


def _cargar(ruta):
    try:
        with open(ruta, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {"registros": []}


def ruta_archivo(ruta):
    """Donde van los registros cerrados que exceden MAX_REGISTROS (nunca se borran)."""
    base, _ = os.path.splitext(ruta)
    return base + "_archivo.jsonl"


def migrar(datos):
    """Devuelve (datos, cambios). No borra registros ni campos: solo fija la versión del esquema."""
    cambios = []
    datos = dict(datos or {})
    datos.setdefault("registros", [])
    v = datos.get("version_esquema", 1)
    if v < VERSION_ESQUEMA:
        cambios.append(f"esquema {v} -> {VERSION_ESQUEMA}: sin borrar nada; campos obsoletos conservados")
        datos["version_esquema"] = VERSION_ESQUEMA
        datos.setdefault("migraciones", []).append({"desde": v, "hasta": VERSION_ESQUEMA, "ts": time.time()})
    return datos, cambios


def ruta_lab(ruta):
    """Los casos del laboratorio van en un archivo aparte (aprendizaje_lab.json): así el laboratorio puede
    ejecutarse con el bot en marcha sin que uno pise lo que escribe el otro."""
    base, ext = os.path.splitext(ruta)
    return base + "_lab" + ext


# CP-M02 (auditoría 26/11): las sombras se simulan como una operación de verdad. Entrada: el mid de la señal empeorado
# media horquilla típica y comisión TOMADORA (como una IOC); salidas a mercado con deslizamiento; y el precio avanza con
# las velas CERRADAS de 1 h (alto, bajo y cierre, política «peor»), no con un precio suelto cada ~15 s.
MEDIA_HORQUILLA = 0.0005
SEG_VELA = 3600


def sim_sombra(lado, precio, sl_pct, salida, limite_ts, costes, desl=0.0):
    """La simulación con la que nace una sombra (función pura: la usa también la comprobación contra la auditoría)."""
    s = 1 if lado == "L" else -1
    _, taker, maker = costes
    return SimSalida(lado, precio * (1 + s * MEDIA_HORQUILLA), sl_pct, salida, limite_ts, taker, taker, maker,
                     desl_mercado=desl)


def avanzar_ohlc(sim, velas, desde, ahora):
    """Pasa por la simulación las velas de 1 h CERRADAS que empiezan después de «desde». velas: [(t_inicio_s, o, h, l, c)]
    ordenadas. Devuelve (cerrada, hora_de_cierre, t_inicio de la última vela usada)."""
    ultima = desde
    for t, o, h, l, c in velas:
        if t <= desde:
            continue
        if t + SEG_VELA > ahora:
            break                                         # vela aún abierta: se verá cuando cierre
        ultima = t
        if sim.paso(h, l, c, t + SEG_VELA, apertura=o):
            return True, t + SEG_VELA, ultima
    return False, None, ultima


def costes_sombra(r, sim, cierre_ts, desl_entrada_r):
    """P13: desglose de costes de una sombra en R, con el MISMO modelo que la simulación. El funding se ESTIMA con la
    tasa en contra registrada en la señal (media de 8 h) por las horas abiertas; a favor no se resta (como
    modelo_costes). resultado_r ya descuenta comisiones y deslizamiento; el funding se descuenta en la liga."""
    sl = r.get("sl_pct") or 0
    fc = (r.get("liga") or {}).get("funding_contra_pct_h")
    horas = max(0.0, ((cierre_ts or r["ts"]) - r["ts"]) / 3600)
    funding = (max(0.0, fc) * horas / sl) if (fc is not None and sl) else None
    return {"comisiones_r": round(getattr(sim, "comisiones_r", 0.0), 6),
            "deslizamiento_r": round(getattr(sim, "deslizamiento_r", 0.0) + desl_entrada_r, 6),
            "funding_r": None if funding is None else round(funding, 6), "adicionales_r": 0.0,
            "funding_modelo": "tasa en contra de la señal × horas (estimado)", "horas": round(horas, 2)}


class Memoria:
    def __init__(self, ruta, cfg_aprendizaje, cfg_salida, costes, desl_mercado=0.0):
        """costes = (fee_entrada, fee_taker, fee_maker) en fracción. desl_mercado: deslizamiento de las salidas a mercado
        de las sombras (fracción; riesgo.deslizamiento_estimado_pct)."""
        self.ruta = ruta
        self.cfg = cfg_aprendizaje
        self.cfg_salida = cfg_salida
        self.costes = costes
        self.desl_mercado = desl_mercado
        self.datos, self.migracion = migrar(_cargar(ruta) if ruta else {"registros": []})

    # ------------------------------------------------------------ persistencia
    def guardar(self):
        if not self.ruta:
            return
        regs = self.datos["registros"]
        if len(regs) > MAX_REGISTROS:
            abiertos = [r for r in regs if r["resultado_r"] is None]
            cerrados = [r for r in regs if r["resultado_r"] is not None]
            cerrados.sort(key=lambda r: r["cierre_ts"])
            quedan = MAX_REGISTROS - len(abiertos)
            sobran, cerrados = cerrados[:-quedan] if quedan > 0 else cerrados, cerrados[-quedan:] if quedan > 0 else []
            with open(ruta_archivo(self.ruta), "a", encoding="utf-8") as fh:       # P01-T08: archivar, no borrar
                for r in sobran:
                    fh.write(json.dumps(r, ensure_ascii=False) + "\n")
            self.datos["registros"] = cerrados + abiertos
        tmp = self.ruta + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.datos, f)
        reemplazar(tmp, self.ruta)

    def cerrados(self, ahora=None, con_lab=False):
        """Registros cerrados. con_lab se acepta por compatibilidad: los casos del laboratorio ya no se leen."""
        return [r for r in self.datos["registros"] if r["resultado_r"] is not None and r.get("tipo") != "backtest"
                and (ahora is None or r["cierre_ts"] <= ahora)]

    # ------------------------------------------------------------- registros
    def _nuevo(self, tipo, moneda, lado, rasgos, ballenas, plan, motivos, ts):
        r = {
            "id": uuid.uuid4().hex[:10], "tipo": tipo, "moneda": moneda, "lado": lado,
            "modulo": plan.get("estrategia"), "version": plan.get("version"),
            # origen del dato (real / simulado / shadow / backtest) y fuente: así nunca se mezclan sin etiqueta
            "origen": plan.get("origen"), "fuente": plan.get("fuente", tipo), "trade_id": plan.get("trade_id"),
            "ts": ts, "rasgos": rasgos, "ballenas": ballenas, "motivos_descarte": motivos,
            "entrada": plan["precio"], "sl_pct": plan["sl_pct"],
            "resultado_r": None, "cierre": None, "cierre_ts": None, "sim": None,
        }
        if plan.get("aprendizaje"):
            r["juicio_aprendizaje"] = plan["aprendizaje"]
        if plan.get("explorando"):
            r["explorando"] = True   # abierta en simulado aunque el aprendizaje no la veía clara
        if plan.get("exploracion_amplia"):
            r["exploracion_amplia"] = True
        if plan.get("cartera_funding"):
            r["cartera_funding"] = True
        if plan.get("liga"):
            r["liga"] = dict(plan["liga"])     # P13: versión, experimento, tiempos y antigüedad de datos de la propuesta
        if plan.get("cerebro"):
            c = plan["cerebro"]
            r["cerebro"] = {"abrir": c.get("abrir"), "prediccion": c.get("prediccion"), "exploracion": c.get("exploracion"),
                            "abstencion": bool(c.get("abstencion"))}
        self.datos["registros"].append(r)
        return r

    def registrar_real(self, moneda, lado, rasgos, ballenas, plan, ts=None):
        return self._nuevo("real", moneda, lado, rasgos, ballenas, plan, [], ts or time.time())["id"]

    def cerrar_real(self, id_reg, resultado_r, motivo, ts=None, pnl_usd=None, costes_r=None):
        """costes_r (18/12/2026): comisiones y funding pagado en R, para el «costes al doble» de los prerregistros."""
        for r in self.datos["registros"]:
            if r["id"] == id_reg:
                r["resultado_r"], r["cierre"], r["cierre_ts"] = round(resultado_r, 3), motivo, ts or time.time()
                if pnl_usd is not None:
                    r["pnl_usd"] = round(pnl_usd, 4)
                if costes_r is not None:
                    r["costes_r"] = round(costes_r, 6)
                return

    def hay_sombra_abierta(self, moneda, lado, modulo=None):
        """¿Ya hay una sombra abierta en esa moneda y lado? Con «modulo», solo de ESA estrategia (P13: cada estrategia
        de la liga genera su propia evidencia aunque otra ya siga la misma moneda)."""
        return any(r["tipo"] in ("sombra", "shadow") and r["resultado_r"] is None and r["moneda"] == moneda
                   and r["lado"] == lado and (modulo is None or r.get("modulo") == modulo)
                   for r in self.datos["registros"])

    def abrir_sombra(self, moneda, lado, rasgos, ballenas, plan, motivos, ts=None, tipo="sombra"):
        """Sigue en papel una señal descartada ('sombra') o una intención del modo shadow ('shadow').
        El resultado es MODELADO (SimSalida con precios reales), nunca una ejecución."""
        if tipo == "aspirante":
            if any(r["tipo"] == "aspirante" and r["resultado_r"] is None and r["moneda"] == moneda
                   and r.get("modulo") == plan.get("estrategia") for r in self.datos["registros"]):
                return None
        elif self.hay_sombra_abierta(moneda, lado, plan.get("estrategia") if plan.get("liga") else None):
            return None
        # H6 (revisión de P13): antes de P13 había UNA sombra por moneda y lado y las archivadas no llegaban a sombra.
        # Las que solo existen por la liga se marcan «solo_liga»: la liga las usa; el probador y las comparaciones del
        # cerebro no, para no cambiarles la población a mitad de serie.
        solo_liga = tipo == "sombra" and (bool(plan.get("solo_liga")) or
                                          (plan.get("liga") is not None and self.hay_sombra_abierta(moneda, lado)))
        ts = ts or time.time()
        r = self._nuevo(tipo, moneda, lado, rasgos, ballenas, plan, motivos, ts)
        if solo_liga:
            r["solo_liga"] = True
        sim = sim_sombra(lado, plan["precio"], plan["sl_pct"], plan.get("salida") or self.cfg_salida,
                         ts + plan["duracion_min"] * 60, self.costes, self.desl_mercado)
        r["sim"] = sim.a_dict()
        r["muestreo"], r["ohlc_hasta"] = "ohlc_1h", ts
        return r

    @staticmethod
    def desl_entrada_r(r):
        """Media horquilla pagada al entrar (la sombra entra al mid empeorado MEDIA_HORQUILLA), en R."""
        sl = r.get("sl_pct") or 0
        return MEDIA_HORQUILLA * 100 / sl if sl else 0.0

    def actualizar_sombras(self, mids, ahora=None, velas=None):
        """Avanza las operaciones en papel. Devuelve las que se cerraron en este paso.
        velas(moneda) -> [(t_inicio_s, o, h, l, c)] de 1 h cerradas (las que el bot ya archiva): con ellas se simula con
        OHLC (muestreo «ohlc_1h»). Sin velas de esa moneda se usa el precio de ahora (muestreo «puntual», que no ve los
        extremos entre ciclos). Las sombras abiertas antes de CP-M02 siguen con OHLC desde la última vela cerrada
        («mixto»)."""
        ahora = ahora or time.time()
        cerradas = []
        for r in self.datos["registros"]:
            if r["tipo"] not in ("sombra", "shadow", "aspirante") or r["resultado_r"] is not None:
                continue
            m = r["moneda"]
            vs = velas(m) if velas else None
            sim = SimSalida.desde_dict(r["sim"])
            if vs:
                if "ohlc_hasta" not in r:                  # sombra antigua: OHLC desde la última vela cerrada
                    r["ohlc_hasta"], r["muestreo"] = (ahora // SEG_VELA - 2) * SEG_VELA, "mixto"
                cerrada, cuando, r["ohlc_hasta"] = avanzar_ohlc(sim, vs, r["ohlc_hasta"], ahora)
            elif m in mids:
                if r.get("muestreo") == "ohlc_1h":
                    r["muestreo"] = "mixto"
                r.setdefault("muestreo", "puntual")
                px = float(mids[m])
                cerrada, cuando = sim.paso(px, px, px, ahora), ahora
                if "ohlc_hasta" in r:
                    r["ohlc_hasta"] = max(r["ohlc_hasta"], (ahora // SEG_VELA - 1) * SEG_VELA)
            else:
                continue
            if cerrada:
                r["resultado_r"], r["cierre"], r["cierre_ts"] = sim.resultado_r(), sim.motivo, cuando
                if r.get("liga") is not None:
                    r["liga_costes"] = costes_sombra(r, sim, cuando, self.desl_entrada_r(r))
                r["sim"] = None
                cerradas.append(r)
            else:
                r["sim"] = sim.a_dict()
        return cerradas

    # ------------------------------------------------------- reputación ballenas (solo describe)
    def reputacion(self, ballena, ahora=None):
        res = [r["resultado_r"] for r in self.cerrados(ahora) if ballena in (r.get("ballenas") or [])]
        return len(res), (sum(res) / len(res) if res else 0.0)

    def probador(self):
        """Probador en vivo: por estrategia, resultado de TODAS sus propuestas (operadas y seguidas en sombra), y
        si el cerebro acierta al filtrar (aceptadas frente a rechazadas, ya cerradas). Solo lectura."""
        def st(rs):
            rs = [x for x in rs if x is not None]
            return {"n": len(rs), "r_medio": round(sum(rs) / len(rs), 3) if rs else None,
                    "ganan_pct": round(sum(1 for x in rs if x > 0) / len(rs) * 100, 1) if rs else None}
        regs = [r for r in self.datos["registros"] if r["tipo"] in ("real", "sombra") and r.get("cerebro")
                and not r.get("solo_liga")]                    # H6: misma población que antes de P13
        por = {}
        for r in regs:
            e = por.setdefault(r.get("modulo") or "?", {"operadas": [], "sombra": [], "abiertas": 0, "exploracion": []})
            if r["resultado_r"] is None:
                e["abiertas"] += 1
                continue
            (e["operadas"] if r["tipo"] == "real" else e["sombra"]).append(r["resultado_r"])
            if r.get("exploracion_amplia"):
                e["exploracion"].append(r["resultado_r"])
        estr = {k: {"operadas": st(v["operadas"]), "sombra": st(v["sombra"]), "todas": st(v["operadas"] + v["sombra"]),
                    "exploracion": st(v["exploracion"]), "abiertas": v["abiertas"]} for k, v in sorted(por.items())}
        cerr = [r for r in regs if r["resultado_r"] is not None and r["cerebro"].get("prediccion") is not None]
        # Las abstenciones (sin datos externos, sin modelo...) no son un «no» del cerebro: se cuentan aparte.
        juzg = [r for r in cerr if not r["cerebro"].get("abstencion")]
        return {"estrategias": estr,
                "cerebro": {"aceptadas": st([r["resultado_r"] for r in juzg if r["cerebro"].get("abrir")]),
                            "rechazadas": st([r["resultado_r"] for r in juzg if not r["cerebro"].get("abrir")]),
                            "abstenciones": st([r["resultado_r"] for r in cerr if r["cerebro"].get("abstencion")])},
                "desde": min((r["ts"] for r in regs), default=None)}

    def resumen(self, tipo="real"):
        res = [r["resultado_r"] for r in self.cerrados() if r["tipo"] == tipo]
        if not res:
            return 0, 0.0, 0.0
        return len(res), sum(1 for x in res if x > 0) / len(res) * 100, sum(res) / len(res)


def evaluar_filtro(registros, min_por_grupo=30, iteraciones=2000, semilla=12345):
    """¿El filtro de aprendizaje separa bien? Compara el resultado (R) de las señales que habría ACEPTADO con
    las que habría RECHAZADO, usando solo señales que el filtro pudo juzgar (con casos parecidos suficientes)
    y ya cerradas. Las del laboratorio no cuentan (el filtro ya las conocía).
    Devuelve el veredicto con un intervalo de confianza (bootstrap) de la diferencia de medias."""
    import random
    aceptadas, rechazadas = [], []
    for r in registros:
        j = r.get("juicio_aprendizaje")
        if r.get("tipo") == "backtest" or r.get("resultado_r") is None or not j or not j.get("juzgada"):
            continue
        (aceptadas if j["abrir"] else rechazadas).append(r["resultado_r"])
    out = {"aceptadas": {"n": len(aceptadas), "r_medio": round(sum(aceptadas) / len(aceptadas), 3) if aceptadas else None},
           "rechazadas": {"n": len(rechazadas), "r_medio": round(sum(rechazadas) / len(rechazadas), 3) if rechazadas else None},
           "minimo_por_grupo": min_por_grupo}
    if len(aceptadas) < min_por_grupo or len(rechazadas) < min_por_grupo:
        out.update(veredicto="sin_datos", texto=f"Faltan datos: hacen falta {min_por_grupo} señales juzgadas y cerradas en "
                                                f"cada grupo (aceptadas {len(aceptadas)}, rechazadas {len(rechazadas)}).")
        return out
    rng = random.Random(semilla)
    difs = []
    for _ in range(iteraciones):
        a = [rng.choice(aceptadas) for _ in aceptadas]
        b = [rng.choice(rechazadas) for _ in rechazadas]
        difs.append(sum(a) / len(a) - sum(b) / len(b))
    difs.sort()
    lo, hi = difs[int(0.05 * iteraciones)], difs[int(0.95 * iteraciones) - 1]
    dif = sum(aceptadas) / len(aceptadas) - sum(rechazadas) / len(rechazadas)
    out.update(diferencia_r=round(dif, 3), ic90=[round(lo, 3), round(hi, 3)])
    if lo > 0:
        out.update(veredicto="aporta", texto="Las señales que acepta salen claramente mejor que las que rechaza: el filtro aporta.")
    elif hi < 0:
        out.update(veredicto="resta", texto="Las que rechaza salen MEJOR que las que acepta: el filtro estorba. "
                                            "Recomendación: desactivarlo (aprendizaje.activo = false).")
    else:
        out.update(veredicto="no_se_distingue", texto="No hay diferencia clara entre aceptadas y rechazadas: hoy el filtro "
                                                      "no demuestra aportar. Recomendación: desactivarlo o seguir midiendo.")
    return out

