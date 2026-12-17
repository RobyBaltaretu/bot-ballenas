"""Estados formales de cada estrategia (P01-T01, plan de la auditoría; ADR-001 aprobada por Roberto el 30/11/2026).

Cada estrategia tiene UN estado. Solo dos estados pueden crear órdenes, y cada uno en un único modo:

  INVESTIGACION        idea sin validar: solo registra (sombra).                          -> nunca opera
  SOMBRA               se mide como si se operase, sin capital (ledger de sombra).        -> nunca opera
  SIMULADO_VALIDACION  validada para la cuenta SIMULADA (dinero ficticio).                -> opera solo en simulado/shadow
  CANDIDATO_TESTNET    apta para la campaña de testnet (P12). Este bot no tiene testnet.  -> nunca opera aquí
  PILOTO_REAL          promovida a real con promocion.py + aprobación humana de Roberto.  -> opera solo en real
  RECHAZADO            archivada (cementerio de hipótesis).                               -> nunca opera

Por defecto TODO está cerrado: una estrategia sin estado declarado es SOMBRA (configuracion.DEFECTOS).
config.json solo puede declarar INVESTIGACION, SOMBRA, SIMULADO_VALIDACION o RECHAZADO. CANDIDATO_TESTNET y
PILOTO_REAL no se pueden escribir en la configuración ni pedir desde el panel: PILOTO_REAL solo se deriva en modo real
de una promoción vigente (promocion.autorizada_real), que exige la aprobación expresa de Roberto.

Las transiciones están cerradas por defecto (TRANSICIONES): no se puede saltar etapas y nada llega a real sin pasar por
testnet con aprobación humana.

P13 (liga de sombras, ADR-006 propuesta; decisión de Roberto del 01/12/2026). Niveles añadidos, todos SIMULADOS:

  REGISTRADA              alta en la liga, sin muestra todavía.                               -> nunca opera
  SIMULADO_EXPERIMENTAL   cuenta simulada INDEPENDIENTE (la agresiva): no toca la principal.   -> nunca opera aquí
  SIMULADO_PROBATORIO     recién promovida por la liga: 0,25 % por operación, 1 posición.     -> solo simulado/shadow
  SIMULADO_CONFIRMATORIO  superó una 2.ª puerta con muestra NUEVA: 0,5 %, 2 posiciones.        -> solo simulado/shadow
  SIMULADO_APROBADO       superó la 3.ª puerta: 1 %, dentro del 3 % agregado. Dinero ficticio. -> solo simulado/shadow
  BLOQUEADA               fallo de integridad, contabilidad o seguridad: no opera hasta que se resuelva.
  CADUCADA                la versión superó su fecha de caducidad: no opera; tras el enfriamiento vuelve a SOMBRA
                          con muestra nueva.

RECHAZADO es la «RECHAZADA» de la liga (no se duplica). «CANDIDATA_TESTNET» NO es un estado: es una etiqueta
informativa que la liga pone a una versión en SIMULADO_APROBADO que cumple su puerta; no inicia testnet ni cambia nada.

La liga solo puede moverse por TRANSICIONES_AUTOMATICAS, que no contienen CANDIDATO_TESTNET ni PILOTO_REAL ni ningún
estado que opere en real: ninguna evidencia, por buena que sea, llega sola a testnet o a dinero real.
"""

INVESTIGACION = "INVESTIGACION"
SOMBRA = "SOMBRA"
SIMULADO_VALIDACION = "SIMULADO_VALIDACION"
CANDIDATO_TESTNET = "CANDIDATO_TESTNET"
PILOTO_REAL = "PILOTO_REAL"
RECHAZADO = "RECHAZADO"

# P13: niveles de la liga (todos simulados)
REGISTRADA = "REGISTRADA"
SIMULADO_EXPERIMENTAL = "SIMULADO_EXPERIMENTAL"
SIMULADO_PROBATORIO = "SIMULADO_PROBATORIO"
SIMULADO_CONFIRMATORIO = "SIMULADO_CONFIRMATORIO"
SIMULADO_APROBADO = "SIMULADO_APROBADO"
BLOQUEADA = "BLOQUEADA"
CADUCADA = "CADUCADA"
ETIQUETA_CANDIDATA_TESTNET = "CANDIDATA_TESTNET"     # etiqueta informativa, NO estado

ESTADOS = (INVESTIGACION, SOMBRA, SIMULADO_VALIDACION, CANDIDATO_TESTNET, PILOTO_REAL, RECHAZADO,
           REGISTRADA, SIMULADO_EXPERIMENTAL, SIMULADO_PROBATORIO, SIMULADO_CONFIRMATORIO, SIMULADO_APROBADO, BLOQUEADA,
           CADUCADA)
# Niveles que la liga puede dar a una estrategia de la cuenta principal y que operan en simulado (con su riesgo).
NIVELES_SIMULADOS = (SIMULADO_PROBATORIO, SIMULADO_CONFIRMATORIO, SIMULADO_APROBADO)
# Lo único que se puede escribir en config.json (estados_estrategia.por_defecto / estados_estrategia.estrategias).
ESTADOS_CONFIGURABLES = (INVESTIGACION, SOMBRA, SIMULADO_VALIDACION, RECHAZADO)
# Estados que exigen aprobación humana externa para entrar en ellos.
CON_APROBACION = (CANDIDATO_TESTNET, PILOTO_REAL)

# Transiciones legales (origen -> destinos). Cualquier otra se rechaza.
TRANSICIONES = {
    INVESTIGACION: (SOMBRA, RECHAZADO),
    SOMBRA: (SIMULADO_VALIDACION, INVESTIGACION, RECHAZADO),
    SIMULADO_VALIDACION: (CANDIDATO_TESTNET, SOMBRA, RECHAZADO),
    CANDIDATO_TESTNET: (PILOTO_REAL, SOMBRA, RECHAZADO),
    PILOTO_REAL: (SOMBRA, RECHAZADO),
    RECHAZADO: (INVESTIGACION,),     # reabrir exige una hipótesis materialmente nueva (cementerio, P11-T02)
    # P13: los niveles de la liga solo se alcanzan por TRANSICIONES_AUTOMATICAS (o se salen de ellos hacia SOMBRA).
    REGISTRADA: (SOMBRA, RECHAZADO),
    SIMULADO_EXPERIMENTAL: (SOMBRA, RECHAZADO),
    SIMULADO_PROBATORIO: (SOMBRA, RECHAZADO),
    SIMULADO_CONFIRMATORIO: (SOMBRA, RECHAZADO),
    SIMULADO_APROBADO: (SOMBRA, RECHAZADO),
    BLOQUEADA: (SOMBRA, RECHAZADO),
    CADUCADA: (SOMBRA, RECHAZADO),
}

# P13: lo ÚNICO que la liga puede hacer sola (promocion_liga / liga.py). Ningún destino es CANDIDATO_TESTNET,
# PILOTO_REAL ni un estado que opere en real (lo comprueba transicion_automatica y una prueba).
TRANSICIONES_AUTOMATICAS = {
    REGISTRADA: (SOMBRA, BLOQUEADA),
    SOMBRA: (SIMULADO_PROBATORIO, BLOQUEADA, CADUCADA, RECHAZADO),
    SIMULADO_PROBATORIO: (SIMULADO_CONFIRMATORIO, SOMBRA, BLOQUEADA, CADUCADA),
    SIMULADO_CONFIRMATORIO: (SIMULADO_APROBADO, SIMULADO_PROBATORIO, SOMBRA, BLOQUEADA, CADUCADA,
                             SIMULADO_EXPERIMENTAL),          # agresiva/carry: la etiqueta vuelve a experimental
    SIMULADO_APROBADO: (SIMULADO_CONFIRMATORIO, SOMBRA, BLOQUEADA, CADUCADA),
    BLOQUEADA: (SOMBRA, SIMULADO_EXPERIMENTAL),
    # La agresiva (cuenta independiente): su «confirmatorio» es una etiqueta de evidencia, sigue en su propia cuenta.
    SIMULADO_EXPERIMENTAL: (SIMULADO_CONFIRMATORIO, BLOQUEADA),
    CADUCADA: (SOMBRA,),             # A-01 (02/12/2026): tras el enfriamiento, renovación con muestra nueva
    RECHAZADO: (),
}
PROHIBIDOS_AUTOMATICOS = frozenset({CANDIDATO_TESTNET, PILOTO_REAL})

# En qué modo puede crear órdenes cada estado. Los demás estados no aparecen: nunca crean órdenes.
OPERA_EN = {SIMULADO_VALIDACION: ("simulado", "shadow"), PILOTO_REAL: ("real",),
            SIMULADO_PROBATORIO: ("simulado", "shadow"), SIMULADO_CONFIRMATORIO: ("simulado", "shadow"),
            SIMULADO_APROBADO: ("simulado", "shadow")}


# P05-T01: estrategias ARCHIVADAS (cementerio, experimentos.importar_cementerio). Ninguna superó el laboratorio:
# retroceso, reversión, funding direccional, fuerza y momentum de 4 h sin validar, y todas las variantes de 1 h. Son
# RECHAZADO pase lo que pase en config.json; reabrir una exige una hipótesis materialmente nueva y editar esta lista.
# ruptura_4h sigue en SOMBRA: su variante con régimen (ruptura_4h_regimen) es la hipótesis prerregistrada activa.
# 02/12/2026, decisión de Roberto: fuerza_4h sale del archivo para operar en SIMULADO (con ruptura_4h). En real nada
# cambia: sin promoción vigente (promocion.py + Roberto) sigue en SOMBRA.
# 17/12/2026, simplificación (decisiones 2 y 3 de Roberto): momentum_4h sale del archivo con una hipótesis nueva
# prerregistrada (preregistro.HIPOTESIS["momentum_4h_v3"], a prueba con 0,5 % de riesgo) y fuerza_4h vuelve a él (FUERA:
# sin ventaja en el laboratorio y un rebalanceo cada 14 días que la hacía frágil).
ARCHIVADAS = frozenset({"retroceso_4h", "reversion_4h", "funding_4h", "fuerza_4h",
                        "ruptura_1h", "retroceso_1h", "reversion_1h", "funding_1h", "fuerza_1h", "liquidaciones_1h"})

# P01-T03: módulos que solo se observan, sea cual sea su estado, hasta que una ablación demuestre que aportan.
MODULOS_SOLO_OBSERVACION = frozenset({"ballenas"})


class TransicionIlegal(ValueError):
    pass


def transicion(origen, destino, aprobacion_humana=False):
    """Devuelve el destino si la transición es legal; si no, lanza TransicionIlegal. Entrar en CANDIDATO_TESTNET o
    PILOTO_REAL exige aprobacion_humana=True (la da Roberto fuera del bot; ningún laboratorio la concede)."""
    if origen not in ESTADOS or destino not in ESTADOS:
        raise TransicionIlegal(f"estado desconocido: {origen!r} -> {destino!r}")
    if destino not in TRANSICIONES[origen]:
        raise TransicionIlegal(f"transición no permitida: {origen} -> {destino}")
    if destino in CON_APROBACION and aprobacion_humana is not True:
        raise TransicionIlegal(f"{destino} exige aprobación humana expresa de Roberto")
    return destino


def transicion_automatica(origen, destino):
    """P13: valida una transición que hace la liga SIN intervención humana. Nunca acepta testnet ni real, aunque alguien
    añadiera ese destino a TRANSICIONES_AUTOMATICAS (doble barrera)."""
    if destino in PROHIBIDOS_AUTOMATICOS or "real" in OPERA_EN.get(destino, ()):
        raise TransicionIlegal(f"la liga no puede llevar nada a {destino}: exige decisión manual de Roberto")
    if origen not in ESTADOS or destino not in ESTADOS:
        raise TransicionIlegal(f"estado desconocido: {origen!r} -> {destino!r}")
    if destino not in TRANSICIONES_AUTOMATICAS.get(origen, ()):
        raise TransicionIlegal(f"transición automática no permitida: {origen} -> {destino}")
    return destino


def estado_configurado(cfg, clave):
    """Estado declarado en la configuración (o el de por defecto). Un valor no configurable cae a SOMBRA."""
    if clave in ARCHIVADAS:
        return RECHAZADO                                   # P05-T01: ninguna configuración la reactiva
    ee = (cfg or {}).get("estados_estrategia") or {}
    est = (ee.get("estrategias") or {}).get(clave, ee.get("por_defecto", SOMBRA))
    return est if est in ESTADOS_CONFIGURABLES else SOMBRA


def estado_efectivo(cfg, clave, modo, autorizada_real=False, liga=None):
    """Estado que se aplica de verdad. En real, solo es PILOTO_REAL lo que tiene promoción vigente (y no está
    rechazado); cualquier otra cosa en real es SOMBRA: la liga NO cuenta en real. En simulado/shadow manda la
    configuración; si la configuración la deja en SOMBRA (lo normal), cuenta el nivel simulado que le dio la liga
    (P13). liga = {clave: estado} (liga.estados_operativos)."""
    est = estado_configurado(cfg, clave)
    if modo == "real":
        if est == RECHAZADO:
            return RECHAZADO
        return PILOTO_REAL if autorizada_real is True else SOMBRA
    if est == SOMBRA and liga:
        nivel = liga.get(clave)
        if nivel in NIVELES_SIMULADOS:
            return nivel
    return est


def puede_operar(estado, modo):
    """¿Este estado puede crear órdenes (o consumir capital) en este modo?"""
    return modo in OPERA_EN.get(estado, ())


def motivo_no_opera(estado, modo):
    return f"estado {estado} en modo {modo}: solo sombra (no opera ni consume capital)"
