"""Cerrojo del modo real durante la investigación (P08-T05, plan de la auditoría; riesgo real autorizado = cero).

Mientras INVESTIGACION sea True:
  - el bot se niega a arrancar en modo real ANTES de leer ninguna clave ni crear ningún cliente (bot.crear_cliente);
  - los procesos de investigación (laboratorio, investigación) arrancan sin ninguna credencial de Hyperliquid en su
    entorno (entorno_investigador / limpiar_credenciales);
  - ni el panel, ni Telegram, ni la agenda pueden cambiar el modo: el modo solo se lee de config.json y el panel no puede
    escribirlo (config_panel.PROHIBIDOS); el carry solo existe en simulado (carry/motor.py).

Levantar el cerrojo exige EDITAR ESTE ARCHIVO a mano (cambia la huella de promocion.py e invalida cualquier aprobación
anterior) y, además, todo lo de siempre: promocion.py, la aprobación expresa de Roberto y los límites del piloto. Ningún
botón, comando, configuración ni resultado del laboratorio puede hacerlo.
"""

INVESTIGACION = True

# Nombres de variables de entorno que nunca deben llegar a un proceso de investigación (solo nombres, nunca valores).
PREFIJOS_CREDENCIALES = ("HL_",)
FRAGMENTOS_CREDENCIALES = ("WALLET", "PRIVATE", "SECRET", "MNEMONIC", "SEED")


class RealBloqueado(RuntimeError):
    pass


def comprobar_arranque(modo):
    """Lanza RealBloqueado si se intenta arrancar en real con el cerrojo puesto. No lee ninguna clave."""
    if INVESTIGACION and modo == "real":
        raise RealBloqueado("el modo real está bloqueado durante la investigación (cerrojo_real.INVESTIGACION, P08-T05). "
                            "Solo Roberto puede levantarlo editando cerrojo_real.py, y además hace falta promocion.py "
                            "con su aprobación expresa.")


def es_credencial(nombre):
    n = str(nombre).upper()
    return n.startswith(PREFIJOS_CREDENCIALES) or any(f in n for f in FRAGMENTOS_CREDENCIALES)


def entorno_investigador(entorno):
    """Copia del entorno sin credenciales de Hyperliquid ni claves de wallet (para lanzar laboratorio/investigación)."""
    return {k: v for k, v in dict(entorno).items() if not es_credencial(k)}


def limpiar_credenciales(entorno):
    """Quita en sitio (p. ej. de os.environ) las credenciales de Hyperliquid. Devuelve los NOMBRES quitados."""
    quitadas = [k for k in list(entorno) if es_credencial(k)]
    for k in quitadas:
        del entorno[k]
    return quitadas
