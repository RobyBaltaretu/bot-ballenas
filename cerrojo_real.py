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

import hashlib
import json
import os
import sys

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


# ================================================================== P08-T06: confirmación local del piloto (diseño)
# Aunque algún día se levante el cerrojo, el modo real exigirá ADEMÁS un archivo de confirmación escrito en ESTE
# equipo por Roberto, atado a la huella exacta del código que decide y de la configuración del piloto. Cualquier
# cambio de código o de esos bloques lo invalida. No existe por defecto; ni el panel, ni Telegram, ni la agenda, ni el
# laboratorio pueden escribirlo: solo `python cerrojo_real.py --confirmar-piloto`, en una consola, tecleando una frase.
ARCHIVO_CONFIRMACION = "confirmacion_piloto.json"
FRASE = "CONFIRMO EL PILOTO REAL CON ESTE CODIGO Y ESTA CONFIGURACION"
BLOQUES_PILOTO = ("piloto_real", "real", "riesgo", "estados_estrategia", "ordenes", "comisiones")


def huella_piloto(cfg, carpeta=None):
    """Huella del código que decide (promocion.hash_codigo) + los bloques de config que mandan en real."""
    import promocion
    codigo = promocion.hash_codigo(carpeta) if carpeta else promocion.hash_codigo()
    bloques = {k: (cfg or {}).get(k) for k in BLOQUES_PILOTO}
    return hashlib.sha256((codigo + json.dumps(bloques, sort_keys=True, default=str)).encode()).hexdigest()[:24]


def confirmacion_valida(cfg, carpeta):
    """(bool, motivo). Falla cerrado: sin archivo, ilegible o con otra huella = no confirmado."""
    ruta = os.path.join(carpeta, ARCHIVO_CONFIRMACION)
    try:
        with open(ruta, encoding="utf-8") as fh:
            d = json.load(fh)
    except FileNotFoundError:
        return False, "no hay confirmación local del piloto (confirmacion_piloto.json)"
    except (OSError, ValueError):
        return False, "la confirmación local del piloto es ilegible"
    if d.get("frase") != FRASE:
        return False, "la confirmación local no contiene la frase exacta"
    actual = huella_piloto(cfg, carpeta)
    if d.get("huella") != actual:
        return False, f"la confirmación es de otra huella ({d.get('huella')} ≠ {actual}): el código o la config cambió"
    return True, "confirmación local válida para esta huella"


def confirmar_en_consola(cfg, carpeta, entrada=input, es_tty=None):
    """Escribe la confirmación SOLO si se ejecuta en una consola interactiva y se teclea la frase exacta."""
    es_tty = sys.stdin.isatty() if es_tty is None else es_tty
    if not es_tty:
        raise RealBloqueado("la confirmación del piloto solo se puede hacer tecleándola en una consola de este equipo")
    if entrada(f"Escribe exactamente: {FRASE}\n> ").strip() != FRASE:
        raise RealBloqueado("frase incorrecta: no se confirma nada")
    d = {"frase": FRASE, "huella": huella_piloto(cfg, carpeta)}
    with open(os.path.join(carpeta, ARCHIVO_CONFIRMACION), "w", encoding="utf-8") as fh:
        json.dump(d, fh, indent=1)
    return d


def main(argv=None):
    """python cerrojo_real.py --confirmar-piloto : escribe la confirmación local (no levanta el cerrojo)."""
    argv = sys.argv[1:] if argv is None else argv
    if argv != ["--confirmar-piloto"]:
        print("Uso: python cerrojo_real.py --confirmar-piloto  (no activa nada: el cerrojo sigue mandando)")
        return 2
    import configuracion as conf
    aqui = os.path.dirname(os.path.abspath(__file__))
    cfg, _ = conf.migrar(conf.cargar(os.path.join(aqui, "config.json")))
    d = confirmar_en_consola(cfg, aqui)
    print(f"Confirmación escrita para la huella {d['huella']}. El cerrojo de investigación sigue: INVESTIGACION = "
          f"{INVESTIGACION}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
