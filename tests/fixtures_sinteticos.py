"""P10-T02: datos sintéticos DETERMINISTAS y pequeños, reutilizables por laboratorio, paper, carry y riesgo. Sin red ni
reloj real: todo parte de T0. Cada generador dice qué resultado se espera (comprobado en test_fixtures_sinteticos.py)."""
import math

T0 = 1_795_000_000            # 18/11/2026 11:06 UTC, fijo
H = 3600


def vela(i, o, h, l, c, paso=H, v=1000.0):
    return {"t": (T0 + i * paso) * 1000, "o": o, "h": h, "l": l, "c": c, "v": v}


def tendencia(n=50, p0=100.0, paso_pct=1.0):
    """Sube un paso_pct % en cada vela, sin mechas en contra: un largo con stop del 2 % nunca salta."""
    out, p = [], p0
    for i in range(n):
        q = p * (1 + paso_pct / 100)
        out.append(vela(i, p, q, p, q))
        p = q
    return out


def rango(n=50, centro=100.0, amplitud=1.0):
    """Oscila ±amplitud alrededor del centro: cierre medio = centro y ninguna vela pasa de centro ± amplitud."""
    return [vela(i, centro, centro + amplitud, centro - amplitud, centro + (amplitud if i % 2 else -amplitud))
            for i in range(n)]


def gap(antes=100.0, despues=90.0):
    """Dos velas: la segunda ABRE en 'despues' (hueco). Un largo con stop en 98 sale a 90, no a 98."""
    return [vela(0, antes, antes, antes, antes), vela(1, despues, despues, despues, despues)]


def funding_constante(tasa_h_pct, horas):
    """Tasas horarias en %: con 0,01 %/h durante 100 h el funding acumulado es exactamente 1 %."""
    return [tasa_h_pct] * horas


def base(spot, perp):
    """Precios de las dos patas en el MISMO instante: base = (spot / perp − 1) × 100."""
    return {"spot": spot, "perp": perp, "base_pct": (spot / perp - 1) * 100}


def fill_parcial(pedido=1.0, fraccion=0.5):
    """Una orden que se llena a medias: tamaño llenado = pedido × fraccion."""
    return {"pedido": pedido, "llenado": pedido * fraccion}


def con_huecos(n=10, faltan=(3, 4)):
    """Serie de velas a la que le faltan las de 'faltan' (datos ausentes)."""
    return [v for i, v in enumerate(tendencia(n)) if i not in faltan]


def liquidacion_largo(entrada=100.0, apalancamiento=5):
    """Camino de precio que cae más de 1/apalancamiento: un largo aislado a 5x se liquida antes de −20 %."""
    caida = 1 / apalancamiento + 0.05
    return [entrada, entrada * (1 - caida / 2), entrada * (1 - caida)]


def correlacionadas(n=60, factor=2.0):
    """Dos series: B se mueve exactamente 'factor' veces lo que A (en log): correlación 1 y beta = factor."""
    a, b, pa, pb = [], [], 100.0, 100.0
    for i in range(n):
        r = 0.01 * math.sin(i)
        pa, pb = pa * math.exp(r), pb * math.exp(factor * r)
        a.append(vela(i, pa, pa, pa, pa))
        b.append(vela(i, pb, pb, pb, pb))
    return a, b
