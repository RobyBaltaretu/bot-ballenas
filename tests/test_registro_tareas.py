"""P00-T03: el tablero de tareas del plan de la auditoría es único y respeta WIP = 1."""
import os
import re
import unittest

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUTA = os.path.join(AQUI, "registro_desarrollo", "TAREAS.md")
ESTADOS = {"PENDIENTE", "EN_CURSO", "HECHA", "BLOQUEADA", "NO_SE_HACE"}


def leer_tareas(texto):
    filas = {}
    for linea in texto.splitlines():
        if not re.match(r"^\| (P\d\d-T\d\d|EXC-\S+) \|", linea):
            continue
        celdas = [c.strip() for c in linea.strip().strip("|").split("|")]
        id_, tarea, deps, estado, commit, motivo = celdas[:6]
        filas[id_] = {"tarea": tarea, "deps": [d.strip() for d in deps.split(",") if d.strip() not in ("", "—")],
                      "estado": estado, "commit": commit, "motivo": motivo}
    return filas


def problemas(filas):
    malos = []
    if sum(f["estado"] == "EN_CURSO" for f in filas.values()) > 1:
        malos.append("más de una tarea EN_CURSO (WIP máximo 1)")
    if sum(f["commit"] == "(este commit)" for f in filas.values()) > 1:
        malos.append("más de una tarea con '(este commit)'")
    for id_, f in filas.items():
        if f["estado"] not in ESTADOS:
            malos.append(f"{id_}: estado desconocido {f['estado']!r}")
        for d in f["deps"]:
            if d not in filas:
                malos.append(f"{id_}: depende de {d}, que no existe")
            elif f["estado"] == "HECHA" and filas[d]["estado"] not in ("HECHA", "NO_SE_HACE"):
                malos.append(f"{id_}: HECHA pero su dependencia {d} está {filas[d]['estado']}")
        if f["estado"] == "HECHA" and not (re.fullmatch(r"[0-9a-f]{7,40}", f["commit"])
                                           or f["commit"] == "(este commit)"):
            malos.append(f"{id_}: HECHA sin commit")
        if f["estado"] in ("BLOQUEADA", "NO_SE_HACE") and not f["motivo"]:
            malos.append(f"{id_}: {f['estado']} sin motivo")
    return malos


class RegistroTareas(unittest.TestCase):
    def test_tablero_valido(self):
        with open(RUTA, encoding="utf-8") as fh:
            filas = leer_tareas(fh.read())
        self.assertGreaterEqual(len(filas), 70)
        self.assertEqual(problemas(filas), [])

    def test_detecta_dos_en_curso_y_hecha_sin_commit(self):
        filas = {"P00-T01": {"tarea": "a", "deps": [], "estado": "EN_CURSO", "commit": "", "motivo": ""},
                 "P00-T02": {"tarea": "b", "deps": ["P00-T01"], "estado": "EN_CURSO", "commit": "", "motivo": ""},
                 "P00-T03": {"tarea": "c", "deps": ["P00-T01"], "estado": "HECHA", "commit": "", "motivo": ""},
                 "P00-T04": {"tarea": "d", "deps": [], "estado": "BLOQUEADA", "commit": "", "motivo": ""}}
        malos = problemas(filas)
        self.assertTrue(any("WIP" in m for m in malos))
        self.assertTrue(any("P00-T03: HECHA sin commit" in m for m in malos))
        self.assertTrue(any("P00-T03: HECHA pero su dependencia" in m for m in malos))
        self.assertTrue(any("P00-T04: BLOQUEADA sin motivo" in m for m in malos))


if __name__ == "__main__":
    unittest.main()
