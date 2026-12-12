"""
«Cerebro»: un único modelo que decide qué posibles entradas merecen operarse, con TODOS los datos
(Hyperliquid + Binance + Bybit, ver mercado_unificado.py).

Cómo funciona:
  - Las estrategias ya no compiten entre sí: proponen candidatas. Cada candidata lleva sus rasgos de mercado y
    un indicador de qué estrategia la propuso.
  - Un modelo LINEAL con penalización (ridge), sencillo a propósito para no sobreajustar, estima el resultado
    esperado en R. Se opera solo si la estimación supera un umbral FIJADO DE ANTEMANO (no se optimiza).
  - Se entrena por tiempo (walk-forward): para decidir en un tramo solo usa operaciones que CERRARON antes de
    que empiece ese tramo, menos un embargo. Nunca ve el futuro.
  - Un rasgo sin dato vale 0 tras estandarizar (= «ni a favor ni en contra»). F3-01 (auditoría integral de diciembre,
    A3-I-003): ya NO se añade un indicador de «falta»: el modelo aprendía que faltar datos sumaba +0,07 R por rasgo
    (efecto de periodo: lo antiguo no tiene datos externos).

En el laboratorio se compara: todas las candidatas · cerebro solo con Hyperliquid · cerebro con todo. Así se ve
si los datos de Binance y Bybit aportan algo de verdad. Nada de esto activa nada en real.
"""

import math

from mercado_unificado import RASGOS, RASGOS_HL

UMBRAL_R = 0.05          # se opera si el resultado esperado (en R) supera esto. Fijo: no se ajusta con resultados.
LAMBDA = 10.0            # penalización ridge (fija)
R_TOPE = (-1.5, 4.0)     # el objetivo se recorta para que dos operaciones extremas no manden
MIN_ENTRENO = 60
# Los rasgos tipificados se recortan a ±RECORTE_Z desviaciones (13/11/2026: antes ±5). Con 5, un rasgo en un valor
# nunca visto en el entrenamiento empujaba la predicción muy lejos de lo que el modelo conoce. Vale igual al
# entrenar y al predecir: un modelo entrenado con el recorte antiguo se evalúa con el nuevo hasta el próximo laboratorio.
RECORTE_Z = 3.0


def _resolver(a, b):
    """Resuelve a·x = b por eliminación gaussiana con pivote (a cuadrada, pequeña)."""
    n = len(b)
    m = [list(fila) + [b[k]] for k, fila in enumerate(a)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(m[r][col]))
        if abs(m[piv][col]) < 1e-12:
            continue
        m[col], m[piv] = m[piv], m[col]
        for r in range(n):
            if r != col and m[r][col]:
                f = m[r][col] / m[col][col]
                m[r] = [x - f * y for x, y in zip(m[r], m[col])]
    return [m[k][n] / m[k][k] if abs(m[k][k]) > 1e-12 else 0.0 for k in range(n)]


class Modelo:
    def __init__(self, rasgos=RASGOS, estrategias=()):
        self.rasgos, self.estrategias = list(rasgos), sorted(set(estrategias))
        self.media, self.desv, self.w, self.n = {}, {}, [], 0

    def _vector(self, x, est):
        v = [1.0]
        for k in self.rasgos:
            val = x.get(k)
            v.append(0.0 if val is None else max(-RECORTE_Z, min(RECORTE_Z, (val - self.media[k]) / self.desv[k])))
        v += [1.0 if est == e else 0.0 for e in self.estrategias]
        return v

    def entrenar(self, filas):
        """filas: [(rasgos dict, estrategia, r)]"""
        self.n = len(filas)
        for k in self.rasgos:
            vals = [f[0][k] for f in filas if f[0].get(k) is not None]
            mu = sum(vals) / len(vals) if vals else 0.0
            sd = math.sqrt(sum((v - mu) ** 2 for v in vals) / len(vals)) if len(vals) > 1 else 1.0
            self.media[k], self.desv[k] = mu, sd or 1.0
        xs = [self._vector(f[0], f[1]) for f in filas]
        ys = [max(R_TOPE[0], min(R_TOPE[1], f[2])) for f in filas]
        p = len(xs[0])
        a = [[sum(x[i] * x[j] for x in xs) + (LAMBDA if i == j and i > 0 else 0.0) for j in range(p)] for i in range(p)]
        b = [sum(x[i] * y for x, y in zip(xs, ys)) for i in range(p)]
        self.w = _resolver(a, b)
        return self

    def predecir(self, x, est):
        return sum(w * v for w, v in zip(self.w, self._vector(x, est)))

    def a_dict(self):
        return {"rasgos": self.rasgos, "estrategias": self.estrategias, "media": self.media, "desv": self.desv,
                "w": self.w, "n": self.n, "lambda": LAMBDA, "umbral_r": UMBRAL_R,
                "recorte": RECORTE_Z}

    @classmethod
    def desde_dict(cls, d):
        """Carga un modelo guardado y lo VALIDA: si algo no cuadra, devuelve None (el bot no decide con un modelo roto)."""
        try:
            m = cls(d["rasgos"], d["estrategias"])
            m.media = {k: float(d["media"][k]) for k in m.rasgos}
            m.desv = {k: float(d["desv"][k]) or 1.0 for k in m.rasgos}
            m.w = [float(x) for x in d["w"]]
            m.n = int(d.get("n") or 0)
        except (KeyError, TypeError, ValueError):
            return None
        esperado = 1 + len(m.rasgos) + len(m.estrategias)           # F3-01: sin indicadores de «falta»
        if len(m.w) != esperado or not all(math.isfinite(x) and abs(x) < 100 for x in m.w) or m.n < MIN_ENTRENO:
            return None
        if not all(math.isfinite(v) for v in list(m.media.values()) + list(m.desv.values())):
            return None
        return m

    def pesos(self):
        """Peso de cada rasgo (en R por desviación típica) para el informe."""
        return {k: round(self.w[1 + n], 4) for n, k in enumerate(self.rasgos)} if self.w else {}


def walk_forward(candidatas, pliegues, embargo_seg, rasgos=RASGOS):
    """candidatas: [{t, cierre_ts, r, estrategia, rasgos, ...}] ordenadas. Devuelve (elegidas, info por tramo).
    En cada tramo [ini, fin) se entrena con las candidatas que cerraron antes de ini − embargo."""
    elegidas, tramos = [], []
    ests = {c["estrategia"] for c in candidatas}
    for ini, fin in pliegues:
        entreno = [(c["rasgos"], c["estrategia"], c["r"]) for c in candidatas if c["cierre_ts"] < ini - embargo_seg]
        prueba = [c for c in candidatas if ini <= c["t"] < fin]
        if len(entreno) < MIN_ENTRENO:
            tramos.append({"desde": ini, "entreno": len(entreno), "candidatas": len(prueba), "elegidas": 0,
                           "nota": "sin historia suficiente para entrenar: no decide"})
            continue
        m = Modelo(rasgos, ests).entrenar(entreno)
        sel = [dict(c, prediccion=round(p, 4)) for c in prueba if (p := m.predecir(c["rasgos"], c["estrategia"])) > UMBRAL_R]
        elegidas += sel
        tramos.append({"desde": ini, "entreno": len(entreno), "candidatas": len(prueba), "elegidas": len(sel)})
    return elegidas, tramos


def comparar(candidatas, particion, embargo_seg, estadisticas):
    """Las tres variantes del informe sobre los mismos tramos fuera de muestra y el holdout."""
    pl = list(particion["pliegues"])
    ho = particion["holdout"]
    oos_todas = [c for c in candidatas if pl and pl[0][0] <= c["t"] < pl[-1][1]]
    out = {"todas_las_candidatas": {"fuera_de_muestra": estadisticas(oos_todas),
                                    "holdout": estadisticas([c for c in candidatas if c["t"] >= ho[0]])}}
    for nombre, rs in (("cerebro_solo_hyperliquid", RASGOS_HL), ("cerebro_con_todo", RASGOS)):
        oos, tramos = walk_forward(candidatas, pl, embargo_seg, rs)
        sel_ho, _ = walk_forward(candidatas, [ho], embargo_seg, rs)
        filas = [(c["rasgos"], c["estrategia"], c["r"]) for c in candidatas if c["cierre_ts"] < ho[0] - embargo_seg]
        # Sin historia suficiente antes del holdout (p. ej. «solo Hyperliquid» en 1 h) no se entrena: no hay pesos.
        modelo = Modelo(rs, {c["estrategia"] for c in candidatas}).entrenar(filas) if len(filas) >= MIN_ENTRENO else None
        out[nombre] = {"fuera_de_muestra": estadisticas(oos), "holdout": estadisticas(sel_ho), "tramos": tramos,
                       "pesos": modelo.pesos() if modelo else {}, "_oos": oos, "_holdout": sel_ho}
    return out


# ================================================================== P07-T04: ablaciones por familia de fuentes
# Familias de rasgos. Las que ya no forman parte del cerebro (retiradas en P01) se listan igual para dejarlo dicho.
FAMILIAS = {
    "binance_bybit": ("flujo1", "flujo6", "base_pct"),          # dif_funding8h, fuera en F3-01 (A3-I-014)
    "funding_hl": ("funding8h",),
    "precio_hl": ("tendencia", "impulso6", "volatilidad"),
    "ballenas": (), "macro": (), "liquidaciones": (), "memoria": (), "texto_ia": (),
}


def ablaciones(candidatas, particion, embargo_seg, rasgos=RASGOS, familias=None):
    """Quita una familia cada vez (y luego todas las externas a la vez) y repite el MISMO walk-forward (mismos
    tramos, mismo embargo, modelo determinista). Devuelve, por ablación, la media de R fuera de muestra de lo elegido,
    cuántas elige y la diferencia con el modelo completo (contribución = completo − sin la familia)."""
    familias = FAMILIAS if familias is None else familias
    pl = list(particion["pliegues"])

    def medir(rs):
        if not rs:
            return {"n": 0, "r_medio": None}
        sel, _ = walk_forward(candidatas, pl, embargo_seg, rs)
        return {"n": len(sel), "r_medio": round(sum(c["r"] for c in sel) / len(sel), 4) if sel else None}

    completo = medir(tuple(rasgos))
    out = {"completo": dict(completo, rasgos=list(rasgos)), "familias": {}}
    for nombre, quitar in familias.items():
        presentes = [r for r in rasgos if r in quitar]
        if not presentes:
            out["familias"][nombre] = {"en_el_modelo": False, "nota": "no forma parte del cerebro: contribución 0"}
            continue
        sin = medir(tuple(r for r in rasgos if r not in quitar))
        contrib = (None if completo["r_medio"] is None or sin["r_medio"] is None
                   else round(completo["r_medio"] - sin["r_medio"], 4))
        out["familias"][nombre] = dict(sin, en_el_modelo=True, quitados=presentes, contribucion_r=contrib)
    externos = {r for n, q in familias.items() if n != "precio_hl" and n != "funding_hl" for r in q}
    conjunta = medir(tuple(r for r in rasgos if r not in externos))
    out["conjunta_sin_externos"] = dict(conjunta, contribucion_r=(
        None if completo["r_medio"] is None or conjunta["r_medio"] is None else round(completo["r_medio"] - conjunta["r_medio"], 4)))
    return out


# ================================================================== F3-01: rediseño y juicio (auditoría de diciembre)
MAX_CORRELACION = 0.7          # A3-I-014: ningún par de rasgos debería moverse junto por encima de esto
MIN_DIAS_JUICIO = 30           # días UTC distintos con elegidas para juzgar una estrategia


def correlaciones(candidatas, rasgos=RASGOS):
    """Correlación de Pearson entre cada par de rasgos con dato en las MISMAS candidatas. Devuelve los pares, el mayor
    |r| y los que pasan de MAX_CORRELACION (colinealidad que el ridge reparte de forma arbitraria)."""
    pares = {}
    for i, a in enumerate(rasgos):
        for b in rasgos[i + 1:]:
            xs = [(c["rasgos"].get(a), c["rasgos"].get(b)) for c in candidatas]
            xs = [(x, y) for x, y in xs if x is not None and y is not None]
            if len(xs) < 10:
                continue
            mx, my = sum(x for x, _ in xs) / len(xs), sum(y for _, y in xs) / len(xs)
            sx = math.sqrt(sum((x - mx) ** 2 for x, _ in xs))
            sy = math.sqrt(sum((y - my) ** 2 for _, y in xs))
            if sx and sy:
                pares[f"{a}~{b}"] = round(sum((x - mx) * (y - my) for x, y in xs) / (sx * sy), 4)
    mayor = max((abs(v) for v in pares.values()), default=None)
    return {"pares": pares, "max_abs": mayor, "limite": MAX_CORRELACION,
            "por_encima": sorted(k for k, v in pares.items() if abs(v) >= MAX_CORRELACION)}


def por_estrategia(elegidas, base, dia, ic_por_bloques, min_dias=MIN_DIAS_JUICIO):
    """A1 / A3-I-002: el cerebro juzgado POR ESTRATEGIA (la mezcla de estrategias confundía «aceptadas frente a
    rechazadas»). Para cada estrategia: lo que gana operar solo lo que elige el cerebro frente a operar TODAS sus
    candidatas del mismo periodo fuera de muestra: mejora = R medio elegidas − R medio todas. El IC90 va por bloques de
    días: d_i = (e_i / p − 1) · r_i (e_i = 1 si el cerebro la eligió, p = fracción elegida), cuya media es la mejora.
    Estado: «aporta» (IC inferior > 0 con min_dias días distintos), «no_aporta» (con esos días, IC inferior ≤ 0) o
    «no_evaluable» (menos días o ninguna elegida)."""
    elegidas_ids = {(c["moneda"], c["t"], c["estrategia"]) for c in elegidas}
    out = {}
    for est in sorted({c["estrategia"] for c in base}):
        todas = [c for c in base if c["estrategia"] == est]
        marca = [(c["moneda"], c["t"], c["estrategia"]) in elegidas_ids for c in todas]
        sel = [c for c, e in zip(todas, marca) if e]
        rech = [c for c, e in zip(todas, marca) if not e]
        fila = {"candidatas": len(todas), "elegidas": len(sel),
                "r_medio_todas": round(sum(c["r"] for c in todas) / len(todas), 4) if todas else None,
                "r_medio_elegidas": round(sum(c["r"] for c in sel) / len(sel), 4) if sel else None,
                "r_medio_rechazadas": round(sum(c["r"] for c in rech) / len(rech), 4) if rech else None,
                "dias_elegidas": len({dia(c["t"]) for c in sel})}
        if not sel or not rech:
            fila.update(estado="no_evaluable", motivo="el cerebro no elige ninguna" if not sel else "el cerebro las elige todas")
            out[est] = fila
            continue
        p = len(sel) / len(todas)
        d = [((1.0 if e else 0.0) / p - 1) * c["r"] for c, e in zip(todas, marca)]
        ic = ic_por_bloques(d, [dia(c["t"]) for c in todas], min_dias=min_dias)
        fila["mejora_r"] = round(sum(c["r"] for c in sel) / len(sel) - sum(c["r"] for c in todas) / len(todas), 4)
        fila["ic_mejora"] = ic
        if fila["dias_elegidas"] < min_dias or not ic or ic.get("inferior") is None:
            fila.update(estado="no_evaluable", motivo=f"{fila['dias_elegidas']} días con elegidas (hacen falta {min_dias})")
        elif ic["inferior"] > 0:
            fila.update(estado="aporta", motivo="lo que elige rinde más que todas sus candidatas, con IC por días > 0")
        else:
            fila.update(estado="no_aporta", motivo="no mejora a operar todas sus candidatas (IC por días incluye el 0)")
        out[est] = fila
    return out


def juicio(estado_variante, estrategias):
    """Regla de retirada FIJADA DE ANTEMANO (decisión de Roberto del 12/12/2026: «rediseñarlo y juzgarlo»), aplicada por
    el laboratorio sin intervención manual:
      - vigente: la variante elegida «supera» el laboratorio Y aporta en al menos una estrategia;
      - archivado: con datos suficientes, no supera o no aporta en ninguna estrategia;
      - no_evaluable: ninguna estrategia tiene días suficientes para juzgarla (se sigue midiendo).
    Archivado = el modelo se guarda con «archivado» y su opinión solo se registra en sombra como hasta ahora; en real
    nunca decide (ya exigía «supera» y promoción). Reabrirlo es una decisión de Roberto."""
    estrategias = {k: f for k, f in (estrategias or {}).items() if isinstance(f, dict)}    # un bloque fallido = sin datos
    estados = [f.get("estado") for f in estrategias.values()]
    aportan = sorted(k for k, f in estrategias.items() if f.get("estado") == "aporta")
    if estado_variante == "supera" and aportan:
        return {"estado": "vigente", "aporta_en": aportan, "motivo": "supera el laboratorio y aporta en " + ", ".join(aportan)}
    if not any(e in ("aporta", "no_aporta") for e in estados) and estado_variante != "no_supera":
        return {"estado": "no_evaluable", "aporta_en": aportan,
                "motivo": "ninguna estrategia tiene días suficientes para juzgarlo: se sigue midiendo"}
    motivo = (f"el laboratorio dice «{estado_variante or 'sin veredicto'}»" if estado_variante != "supera"
              else "no aporta en ninguna estrategia")
    return {"estado": "archivado", "aporta_en": aportan, "motivo": motivo + ": se archiva (solo sigue midiendo en sombra)"}
