"""RA-07 (revisión del 29/11/2026; decisión de Roberto del 02/12/2026): manifiesto de los DATOS de los estudios.

Los datos de los estudios (datos_lab_versiones/ de la fase 5, la caché de velas del estudio de la agresiva...) no van a
git por tamaño. Este script guarda en git su HUELLA (sha256 y tamaño de cada archivo) para que cualquiera pueda comprobar
más adelante que repite un estudio con los mismos datos. La copia de los datos va a R2 con la copia de seguridad diaria
(despliegue/copia_seguridad.sh ya incluye datos_lab_versiones/; la caché del estudio de la agresiva se copia a mano).

Solo lee y escribe el manifiesto. Sin red.

Uso (en el PC, desde la raíz del repositorio):
    python audit/manifiesto_estudios.py datos_lab_versiones <carpeta_cache_agresiva>      # crea o actualiza el manifiesto
    python audit/manifiesto_estudios.py --comprobar                                        # ¿siguen iguales?
"""
import hashlib
import json
import os
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(AQUI, "MANIFIESTO_DATOS_ESTUDIOS.json")


def huella_archivo(ruta, bloque=1 << 20):
    h = hashlib.sha256()
    with open(ruta, "rb") as fh:
        for trozo in iter(lambda: fh.read(bloque), b""):
            h.update(trozo)
    return h.hexdigest()


def manifiesto(carpetas):
    """{carpeta: {ruta_relativa: {"sha256", "bytes"}}} de todos los archivos de cada carpeta (orden estable)."""
    out = {}
    for carpeta in carpetas:
        filas = {}
        for base, dirs, archivos in os.walk(carpeta):
            dirs.sort()
            for nombre in sorted(archivos):
                ruta = os.path.join(base, nombre)
                rel = os.path.relpath(ruta, carpeta).replace(os.sep, "/")
                filas[rel] = {"sha256": huella_archivo(ruta), "bytes": os.path.getsize(ruta)}
        out[os.path.basename(os.path.normpath(carpeta))] = filas
    return out


def comprobar(actual, guardado):
    """Lista de diferencias entre dos manifiestos (vacía = mismos datos)."""
    difs = []
    for carpeta, filas in guardado.items():
        ahora = actual.get(carpeta)
        if ahora is None:
            difs.append(f"{carpeta}: no está")
            continue
        for rel, x in filas.items():
            if rel not in ahora:
                difs.append(f"{carpeta}/{rel}: falta")
            elif ahora[rel]["sha256"] != x["sha256"]:
                difs.append(f"{carpeta}/{rel}: contenido distinto")
        difs += [f"{carpeta}/{rel}: nuevo" for rel in sorted(set(ahora) - set(filas))]
    return difs


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "--comprobar":
        with open(SALIDA, encoding="utf-8") as fh:
            guardado = json.load(fh)
        difs = comprobar(manifiesto(guardado["rutas"]), guardado["carpetas"])
        print("Mismos datos que el manifiesto." if not difs else "\n".join(difs))
        return 0 if not difs else 1
    if not argv:
        print(__doc__)
        return 2
    datos = {"creado": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "rutas": argv,
             "carpetas": manifiesto(argv)}
    with open(SALIDA, "w", encoding="utf-8") as fh:
        json.dump(datos, fh, ensure_ascii=False, indent=1)
    total = sum(len(v) for v in datos["carpetas"].values())
    print(f"Manifiesto con {total} archivos en {SALIDA}. Súbelo a git; los datos van a R2.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
