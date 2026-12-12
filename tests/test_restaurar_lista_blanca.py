"""F1-08 (A2-S-003, A2-S-008): restaurar una copia solo cambia la lista blanca del panel; todo lo demás en que la copia
difiera queda dicho (respuesta y cambios_config.jsonl) y sin aplicar. El error de validación no sale troceado."""
import json
import os

import config_panel as cp
import configuracion as conf
from tests.comunes import ConCarpeta

ENT = {}


def cfg_base():
    c = conf._fusionar(conf.DEFECTOS, {"modo": "simulado", "version_config": conf.VERSION_CONFIG})
    return conf.validar(c, entorno=ENT)


class RestaurarListaBlanca(ConCarpeta):
    def _escribir(self, actual, copia, nombre="config-20260101T000000Z.json"):
        with open(os.path.join(self.dir, "config.json"), "w", encoding="utf-8") as fh:
            json.dump(actual, fh)
        os.makedirs(os.path.join(self.dir, cp.DIR_COPIAS), exist_ok=True)
        with open(os.path.join(self.dir, cp.DIR_COPIAS, nombre), "w", encoding="utf-8") as fh:
            json.dump(copia, fh)
        return nombre

    def _config(self):
        with open(os.path.join(self.dir, "config.json"), encoding="utf-8") as fh:
            return json.load(fh)

    def test_fuera_de_lista_blanca_no_cambia_y_queda_anotado(self):
        c = cfg_base()
        blancas = {x["ruta"] for x in cp.campos()}
        self.assertNotIn("piramide.activa", blancas)
        copia = json.loads(json.dumps(c))
        copia["universo"]["max_monedas"] = c["universo"]["max_monedas"] + 3
        copia["piramide"]["activa"] = not c["piramide"]["activa"]
        nombre = self._escribir(c, copia)
        _, lista, omitidas = cp.restaurar(self.dir, nombre, "prueba", entorno=ENT)
        hoy = self._config()
        self.assertEqual(hoy["universo"]["max_monedas"], c["universo"]["max_monedas"] + 3)
        self.assertEqual(hoy["piramide"]["activa"], c["piramide"]["activa"])          # no se toca
        self.assertEqual([x["ruta"] for x in lista], ["universo.max_monedas"])
        self.assertIn("piramide.activa", omitidas)
        fila = cp.historial(self.dir)[0]
        self.assertIn("piramide.activa", fila.get("no_restauradas", []))

    def test_solo_fuera_de_lista_blanca_se_rechaza_explicando(self):
        c = cfg_base()
        copia = json.loads(json.dumps(c))
        copia["piramide"]["activa"] = not c["piramide"]["activa"]
        nombre = self._escribir(c, copia)
        with self.assertRaises(cp.ErrorCambio) as e:
            cp.restaurar(self.dir, nombre, "prueba", entorno=ENT)
        self.assertIn("piramide.activa", "; ".join(e.exception.errores))
        self.assertEqual(self._config()["piramide"]["activa"], c["piramide"]["activa"])

    def test_mensaje_de_error_entero(self):
        c = cfg_base()
        copia = json.loads(json.dumps(c))
        copia["salida"]["tp1_r"], copia["salida"]["tp_final_r"] = 5, 3          # regla cruzada de validar()
        nombre = self._escribir(c, copia)
        try:
            conf.validar(json.loads(json.dumps(copia)), entorno=ENT)
            self.fail("la copia debería ser inválida")
        except conf.ErrorConfig as e:
            esperado = e.errores
        with self.assertRaises(cp.ErrorCambio) as e:
            cp.restaurar(self.dir, nombre, "prueba", entorno=ENT)
        texto = "; ".join(e.exception.errores)
        for err in esperado:
            self.assertIn(err, texto)
        self.assertNotIn("C; o; n", texto)
        self.assertNotIn("Configuración no válida", texto)

    def test_aplicar_cambios_tampoco_trocea(self):
        with self.assertRaises(cp.ErrorCambio) as e:
            cp.aplicar_cambios(cfg_base(), {"salida.tp1_r": 5, "salida.tp_final_r": 3}, entorno=ENT)
        self.assertNotIn("Configuración no válida", "; ".join(e.exception.errores))

    def test_diferencias(self):
        self.assertEqual(cp.diferencias({"a": {"b": 1, "c": [1]}}, {"a": {"b": 2, "c": [1]}, "d": 0}), ["a.b", "d"])
