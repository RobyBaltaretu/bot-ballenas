"""P08-T04: campaña de recuperación ante fallos. Cada escenario tiene una prueba que demuestra el ESTADO FINAL SEGURO
(no basta con que lance una excepción). Este archivo registra dónde está cada una (si se borra o renombra, falla) y
añade las que faltaban: estado.json dañado y reloj desfasado."""
import importlib
import json
import os
import shutil
import tempfile
import unittest
from unittest import mock

from tests import test_bot as tb

ESCENARIOS = {
    "parada entre la orden de entrada y el stop": "tests.test_gestor.Reinicio.test_entrada_a_medias_se_reconstruye_desde_la_cuenta",
    "reinicio con posición abierta": "tests.test_gestor.Reinicio.test_reinicio_reconcilia_con_el_registro",
    "orden duplicada (cloid repetido)": "tests.test_ejecucion.Ordenes.test_cloid_duplicado_rechazado",
    "respuesta ambigua sin duplicar la entrada": "tests.test_ordenes_seguras.Ambiguas.test_ioc_ambigua_no_duplica_la_entrada",
    "fill parcial tras cancelar": "tests.test_ordenes_seguras.CarreraCancelacion.test_parcial_o_desconocida_tras_cancelar_no_recibe_ioc",
    "cierre repetido sin duplicar PnL": "tests.test_ordenes_seguras.Idempotencia.test_cierre_repetido_no_duplica_pnl_ni_comisiones",
    "lock abandonado de un proceso muerto": "tests.test_ordenes_seguras.UnaInstancia.test_bloqueo_de_un_proceso_muerto_no_queda_pegado",
    "precio obsoleto": "tests.test_bot.BotShadowYSimulado.test_datos_obsoletos_bloquean_entradas",
    "stop rechazado": "tests.test_gestor.Apertura.test_stop_rechazado_cierra_la_posicion",
    "stop ausente": "tests.test_ordenes_seguras.Ambiguas.test_stop_ausente_se_repone_sin_duplicar",
    "orden huérfana": "tests.test_gestor.Propiedad.test_orden_propia_huerfana_se_cancela_sin_alarma",
    "línea corrupta del ledger": "tests.test_contabilidad_ledger.LedgerPruebas.test_linea_corrupta_no_rompe",
    "registro del laboratorio corrupto": "tests.test_validacion_cartera.RegistrosFallanCerrado.test_holdout_corrupto_no_se_vuelve_fresco",
    "estado.json dañado": "tests.test_recuperacion.EstadoDanado.test_usa_la_copia_buena_y_conserva_el_danado",
    "reloj desfasado": "tests.test_recuperacion.Reloj.test_reloj_desfasado_bloquea_entradas",
}


class Registro(unittest.TestCase):
    def test_cada_escenario_tiene_su_prueba(self):
        faltan = []
        for nombre, ruta in ESCENARIOS.items():
            mod, cls, metodo = ruta.rsplit(".", 2)
            try:
                if not hasattr(getattr(importlib.import_module(mod), cls), metodo):
                    faltan.append(nombre)
            except (ImportError, AttributeError):
                faltan.append(nombre)
        self.assertEqual(faltan, [])


class EstadoDanado(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.ruta = os.path.join(self.dir, "estado.json")

    def _bot(self):
        with mock.patch.dict("sys.modules", tb.modulos_falsos(tb.InfoFalsa)):
            import bot
            return bot

    def test_usa_la_copia_buena_y_conserva_el_danado(self):
        bot = self._bot()
        bot.guardar_estado_json(self.ruta, {"posiciones": {"ETH": {"tam": 1}}, "v": 1})
        bot.guardar_estado_json(self.ruta, {"posiciones": {"ETH": {"tam": 1}}, "v": 2})   # la v1 pasa a .bak
        with open(self.ruta, "w", encoding="utf-8") as fh:
            fh.write('{"posiciones": {"ETH": ')                                         # corte a mitad
        e = bot.cargar_estado_seguro(self.ruta)
        self.assertEqual(e["posiciones"], {"ETH": {"tam": 1}})
        self.assertTrue(any(n.startswith("estado.json.danado-") for n in os.listdir(self.dir)))

    def test_sin_copia_valida_no_arranca_a_ciegas(self):
        bot = self._bot()
        with open(self.ruta, "w", encoding="utf-8") as fh:
            fh.write("{roto")
        with self.assertRaises(bot.EstadoDanado):
            bot.cargar_estado_seguro(self.ruta)

    def test_estado_ausente_es_arranque_limpio(self):
        self.assertEqual(self._bot().cargar_estado_seguro(self.ruta), {})


class Reloj(tb.BotShadowYSimulado):
    def test_reloj_desfasado_bloquea_entradas(self):
        b, ledger = self.nuevo("simulado")
        b.leer_precios()
        b.conciliacion_ok = b.conciliacion_inicial()
        b.reloj_desfase = 45.0
        self.assertTrue(any("reloj desfasado" in m for m in b.bloqueos_entrada(b.equity()[0])))
        b.procesar_candidatas([self.candidata()])
        self.assertEqual(b.estado["posiciones"], {})


def load_tests(loader, estandar, patron):
    suite = unittest.TestSuite()
    for cls in (Registro, EstadoDanado, Reloj):
        for nombre in sorted(cls.__dict__):
            if nombre.startswith("test"):
                suite.addTest(cls(nombre))
    return suite
