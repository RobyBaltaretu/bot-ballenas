"""P09-T04: todo hilo del código está en el mapa del supervisor, ningún módulo archivado arranca hilos, y el bot no
arranca dos veces en la misma carpeta (cierre ordenado y doble instancia ya probados: se registran aquí)."""
import importlib
import os
import re
import unittest

import supervisor

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FUERA = {".venv", "tests", "audit", "copias", "auditoria_externa", "auditoria_independiente", "revision_analista",
         "__pycache__", ".git", "datos_backtest", "datos_mercado", "datos_archivo", "registro"}


def archivos_py():
    for base, dirs, nombres in os.walk(RAIZ):
        dirs[:] = [d for d in dirs if d not in FUERA and not d.startswith(".")]
        for n in nombres:
            if n.endswith(".py"):
                yield os.path.relpath(os.path.join(base, n), RAIZ).replace(os.sep, "/")


class Supervisor(unittest.TestCase):
    def test_todo_hilo_esta_en_el_mapa(self):
        sin_mapa = []
        for rel in archivos_py():
            with open(os.path.join(RAIZ, rel), encoding="utf-8") as fh:
                n = len(re.findall(r"threading\.Thread\(", fh.read()))
            if n and len(supervisor.HILOS.get(rel, [])) < n:
                sin_mapa.append(f"{rel}: {n} hilos, {len(supervisor.HILOS.get(rel, []))} en el mapa")
        self.assertEqual(sin_mapa, [])

    def test_cada_entrada_dice_dueno_frecuencia_candado_parada_y_salud(self):
        for rel, hilos in supervisor.HILOS.items():
            for h in hilos:
                self.assertEqual(len(h), 6, (rel, h))
                self.assertTrue(all(h), (rel, h))

    def test_los_archivados_no_arrancan_hilos(self):
        for rel in supervisor.ARCHIVADOS:
            ruta = os.path.join(RAIZ, rel)
            if os.path.exists(ruta):
                with open(ruta, encoding="utf-8") as fh:
                    texto = fh.read()
                self.assertNotIn("threading.Thread(", texto, rel)
                self.assertNotIn("subprocess.Popen(", texto, rel)

    def test_doble_instancia_y_cierre_ordenado_tienen_prueba(self):
        for ruta in ("tests.test_ordenes_seguras.UnaInstancia.test_segunda_instancia_no_arranca_y_el_bloqueo_se_libera",
                     "tests.test_ordenes_seguras.UnaInstancia.test_bloqueo_de_un_proceso_muerto_no_queda_pegado",
                     "tests.test_bot.BotShadowYSimulado.test_un_ciclo_colgado_hace_salir_para_reiniciar"):
            mod, cls, metodo = ruta.rsplit(".", 2)
            self.assertTrue(hasattr(getattr(importlib.import_module(mod), cls), metodo), ruta)


if __name__ == "__main__":
    unittest.main()
