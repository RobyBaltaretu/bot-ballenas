"""Revisión independiente de P13 (analista, 01/12/2026): pruebas de reproducción de los hallazgos NUEVOS de
revision_p13/INFORME_ANALISTA.md. Sin red y sin tocar producción.

Cada prueba afirma el comportamiento CORRECTO. Mientras un hallazgo estaba abierto iba marcada @unittest.expectedFailure;
al corregirlo (rama de desarrollo del 02/12/2026) se quitó la marca.

  A-01  Un reloj adelantado caduca versiones para siempre y congela la liga.
  A-02  La referencia de las direccionales era «no operar»: el uplift era el mismo R medio (H5 ampliado).
  A-03  La «regla base» de la agresiva (gemela) era la misma señal: su uplift era ≈ 0 por construcción.
  A-04  El DSR usa las 1 098 variantes de todo el laboratorio, no el listón por familias que fijó Roberto.
  A-05  Una incidencia sin estrategia no bloquea a nadie (abierto por defecto).
  A-06  Una discrepancia de la cuenta PRINCIPAL bloquea la agresiva y el carry (cuentas independientes).
  A-07  Los participantes sin puerta (selectores) salen con una «siguiente puerta» y «le falta 1 de 5».
  A-08  En la clasificación, un R medio de exactamente 0,0 se ordena como si fuera −99.
  A-09  Un corte entre registrar y guardar duplica el evento «nueva_version» en la auditoría.
  A-10  tests/mutaciones.py puede dejar cargándose el bytecode de una mutación ya restaurada.
  A-11  Lo que aprendizaje archiva (más de 5 000 registros) desaparece de la muestra de la liga.
"""
import json
import os
import types
import unittest

import estados_estrategia as ee
import liga
from tests import test_liga as tl
from tests.test_liga import DIA, T0, fuentes, participante, serie

PIERNA = {"entrada": 1.0, "salida": "objetivo_1", "comisiones_usd": 0.1, "funding_usd": 0.0}


class RelojAdelantado(tl.Base):
    """A-01. evaluar() solo se protege del reloj hacia ATRÁS. Una sola pasada con el reloj adelantado (NTP mal, máquina
    virtual que se reanuda con otra hora, error manual): (1) caduca las versiones, y CADUCADA no tiene salida
    automática (TRANSICIONES_AUTOMATICAS[CADUCADA] = ()); (2) deja ultima_evaluacion_ts en el futuro, y todas las pasadas
    con la hora buena se rechazan («reloj hacia atrás») hasta que el reloj real la alcanza: ni degradaciones ni
    bloqueos durante ese tiempo."""

    def test_una_pasada_con_el_reloj_adelantado_no_caduca_para_siempre(self):
        lg = self.preparar()
        lg.evaluar(fuentes([]), T0 + 400 * DIA)              # reloj un año adelantado en UNA pasada
        self.assertNotEqual(self.estado(lg)["estado"], ee.CADUCADA)

    def test_tras_un_reloj_adelantado_la_liga_sigue_evaluando_con_la_hora_buena(self):
        lg = self.preparar()
        lg.evaluar(fuentes([]), T0 + 30 * DIA)               # pasada con el reloj adelantado 28 días (sin dato de mercado)
        res = lg.evaluar(fuentes([], reloj_mercado=T0 + 2 * DIA - 1800), T0 + 2 * DIA)   # la hora buena, confirmada
        self.assertTrue(res["ok"], res.get("motivo"))

    def test_con_la_hora_del_mercado_un_reloj_adelantado_no_evalua_ni_guarda(self):
        lg = self.preparar()
        res = lg.evaluar(fuentes([], reloj_mercado=T0 + DIA), T0 + 400 * DIA)
        self.assertFalse(res["ok"])
        self.assertIsNone(lg.estado.get("ultima_evaluacion_ts"))
        self.assertEqual(self.estado(lg)["estado"], ee.SOMBRA)

    def test_una_version_caducada_se_renueva_tras_el_enfriamiento(self):
        lg = self.preparar()
        v = self.estado(lg)
        v["caduca_ts"] = T0 + DIA
        lg.evaluar(fuentes([]), T0 + 2 * DIA)                # primera vez que se ve: aún no caduca
        self.assertEqual(self.estado(lg)["estado"], ee.SOMBRA)
        lg.evaluar(fuentes([]), T0 + 3 * DIA)                # confirmada 24 h después
        self.assertEqual(self.estado(lg)["estado"], ee.CADUCADA)
        lg.evaluar(fuentes([]), T0 + 11 * DIA)               # pasado el enfriamiento: muestra nueva
        v = self.estado(lg)
        self.assertEqual(v["estado"], ee.SOMBRA)
        self.assertGreater(v["caduca_ts"], T0 + 11 * DIA)


class MercadoQueSube:
    """Precios falsos: 6 monedas que suben un 1 % cada hora (la «marea» del mercado)."""
    def monedas(self):
        return [f"X{i}" for i in range(6)]

    def precio(self, moneda, ts):
        return 100.0 * 1.01 ** ((ts - T0) / 3600)


class ReferenciaDireccional(tl.Base):
    """A-02 (amplía H5; corregido el 02/12/2026). La referencia de las direccionales es ahora el mercado: operar el
    universo entero en el mismo lado y la misma ventana, en R y con los mismos costes (CP-A01). Antes era «no operar» y
    el uplift era el mismo R medio."""

    def test_el_catalogo_usa_la_referencia_de_mercado(self):
        cat = liga.catalogo(tl.config(liga__activa=True), {"ruptura_4h": {"clave": "ruptura_4h", "modulo": "ruptura",
                                                                          "intervalo": "4h"}}, (), carpeta=self.d)
        self.assertEqual(next(p for p in cat if p["id"] == "ruptura_4h")["referencia"], "mercado")

    def test_el_uplift_no_es_el_mismo_r_medio(self):
        lg = self.nueva()
        lg.registrar([participante(referencia="mercado")], T0)
        vid = lg.version_activa("ruptura_4h")
        lg.evaluar(fuentes(serie(vid), precios=MercadoQueSube()), T0 + 95 * DIA)
        v = self.estado(lg)
        m = v["ultima_evaluacion"]["metricas"]
        self.assertIsNotNone(m["r_neto_medio"])
        self.assertNotEqual(m["uplift_medio"], m["r_neto_medio"])
        # Largos con el mercado subiendo 1 % por hora y stop del 2 %: el mercado solo ya daba +0,43 R (con costes).
        self.assertAlmostEqual(m["uplift_medio"], m["r_neto_medio"] - 0.43, places=2)
        self.assertEqual(v["estado"], ee.SOMBRA)                      # la marea no es ventaja: no promociona

    def test_sin_precios_no_hay_uplift_y_no_promociona(self):
        lg = self.nueva()
        lg.registrar([participante(referencia="mercado")], T0)
        lg.evaluar(fuentes(serie(lg.version_activa("ruptura_4h"))), T0 + 95 * DIA)
        v = self.estado(lg)
        self.assertIsNone(v["ultima_evaluacion"]["metricas"]["uplift_medio"])
        self.assertEqual(v["estado"], ee.SOMBRA)


class AgresivaReferenciaSinFiltros(tl.Base):
    """A-03 (corregido el 02/12/2026). Antes, la «regla base» de la agresiva era la gemela: la misma señal con otro
    tamaño (60 cierres reales: 0,0003 R de diferencia media). Ahora es la regla base SIN los filtros de v4 y v5
    (ruptura_15m en los dos lados y con cualquier stop), señal a señal: los filtros tienen que aportar."""

    def fuentes_agresiva(self, r_filtradas):
        cerradas, refs = [], []
        for i in range(240):
            ts = T0 - 29 * DIA + i * (75 * DIA / 240)
            r = 0.5 + (0.3 if i % 2 else -0.3)
            pierna = dict(PIERNA, cerrada_ms=(ts + 3600) * 1000, r=r, pnl_usd=5.0)
            cerradas.append({"tipo": "senal_cerrada", "id": f"a{i}", "coin": "BTC", "regla": "ruptura_15m", "lado": 1,
                             "abierta_ms": ts * 1000, "precio_senal": 1.0, "stop_pct": 2.0, "_version": 5,
                             "agresiva": pierna, "gemela": dict(pierna)})          # gemela idéntica: ya no importa
            refs.append({"id": f"r{i}", "t": ts, "r": r, "pasa": True, "_version": 5})
            refs.append({"id": f"f{i}", "t": ts + 60, "r": r_filtradas + (0.2 if i % 2 else -0.2), "pasa": False,
                         "_version": 5})
        curva = [[T0 - 29 * DIA + i * DIA, 232 + i, 232] for i in range(80)]
        return {"version": 5, "version_desde": T0 - 30 * DIA, "cerradas": cerradas, "curva": curva, "historia": {},
                "cambios": [(5, T0 - 30 * DIA)], "referencias": refs}

    def uplift_ic(self, r_filtradas):
        lg = self.nueva()
        lg.registrar([participante("agresiva", familia="agresiva", clave_operativa=None, referencia="regla_sin_filtros",
                                   estado_inicial=ee.SIMULADO_EXPERIMENTAL)], T0)
        lg.evaluar(fuentes([], agresiva=self.fuentes_agresiva(r_filtradas)), T0 + 50 * DIA)
        return {c["id"]: c for c in self.estado(lg, "agresiva")["ultima_evaluacion"]["condiciones"]}

    def test_si_los_filtros_quitan_perdedoras_el_uplift_cumple(self):
        conds = self.uplift_ic(-0.6)
        self.assertTrue(conds["r_neto"]["cumple"])
        self.assertTrue(conds["uplift_ic"]["cumple"], conds["uplift_ic"])

    def test_si_los_filtros_quitan_ganadoras_el_uplift_no_cumple(self):
        conds = self.uplift_ic(+0.8)
        self.assertTrue(conds["r_neto"]["cumple"])                     # la agresiva gana, pero los filtros restan
        self.assertFalse(conds["uplift_ic"]["cumple"], conds["uplift_ic"])


class VariantesDelDsr(unittest.TestCase):
    """A-04. bot._registrar_liga pasa a TODAS las direccionales n_variantes = RegistroVariantes.total() (1 098), pero
    desde el 19/11 Roberto fijó el listón por FAMILIAS (efectivas(): 27). Con 60 operaciones y 1 R de desviación, el
    DSR ≥ 0,95 exige un R medio de ≈ 0,69 R con 1 098 y ≈ 0,51 R con 27 (puerta: 0,10 R)."""

    def test_la_liga_usa_el_mismo_recuento_de_variantes_que_el_laboratorio(self):
        import bot
        import validacion as vd
        capturados = []
        falso = types.SimpleNamespace(
            motor=types.SimpleNamespace(todas_las_estrategias=lambda: [
                {"clave": "ruptura_4h", "modulo": "ruptura", "intervalo": "4h", "version": 1, "params": {}}]),
            memoria=types.SimpleNamespace(datos={"registros": []}), c=tl.config(liga__activa=True),
            liga=types.SimpleNamespace(registrar=lambda ps, ahora=None: capturados.extend(ps)),
            cerebro=types.SimpleNamespace(identidades={}))
        bot.Bot._registrar_liga(falso)
        reg = vd.RegistroVariantes(os.path.join(bot.AQUI, "laboratorio_variantes.json"))
        p = next(x for x in capturados if x["id"] == "ruptura_4h")
        self.assertEqual(p["n_variantes"], reg.efectivas())


class IncidenciaSinEstrategia(tl.Base):
    """A-05. incidencias_ledger guarda bajo «?» lo que no se puede atribuir, y «?» no es la clave de ninguna
    participante: una huérfana o un error de stop sin estrategia no bloquea a nadie, aunque contar_incidencias dice
    «cerrado por defecto». Lo prudente: que bloquee todos los niveles simulados hasta revisarlo."""

    def test_una_huerfana_sin_estrategia_bloquea_los_niveles_simulados(self):
        lg = self.preparar()
        vid = lg.version_activa("ruptura_4h")
        regs = serie(vid)
        lg.evaluar(fuentes(regs), T0 + 95 * DIA)
        self.assertEqual(self.estado(lg)["estado"], ee.SIMULADO_PROBATORIO)
        ops = {"op-x": {"estado": "cerrada", "contabilidad": "incompleta", "cerrada_ts": T0 + 95.5 * DIA}}
        lg.evaluar(fuentes(regs, ops=ops), T0 + 96 * DIA)
        self.assertEqual(self.estado(lg)["estado"], ee.BLOQUEADA)


class DiscrepanciaPrincipalYCuentasAparte(tl.Base):
    """A-06. La conciliación de 24 h de la cuenta PRINCIPAL (bot.discrepancia_pnl) llega como discrepancia_global y
    _integridad bloquea con ella a TODAS las participantes, también a la agresiva y al carry, que tienen cuenta propia
    (§13: «no se suma al PnL principal»). Tras resolverse, 7 días de enfriamiento."""

    def test_la_discrepancia_de_la_principal_no_bloquea_la_agresiva(self):
        lg = self.nueva()
        lg.registrar([participante("agresiva", familia="agresiva", clave_operativa=None, referencia="gemela",
                                   estado_inicial=ee.SIMULADO_EXPERIMENTAL)], T0)
        lg.evaluar(fuentes([], discrepancia_global="el PnL de la cuenta principal no cuadra"), T0 + DIA)
        self.assertEqual(self.estado(lg, "agresiva")["estado"], ee.SIMULADO_EXPERIMENTAL)


class SelectoresSinPuerta(tl.Base):
    """A-07. Un selector (política «promocionable: False», sin puertas) sale en la tabla con siguiente =
    SIMULADO_PROBATORIO y «le falta 1 de 5»: parece a un paso de promocionar cuando no tiene puerta. Con los datos del
    repositorio, `python liga.py` muestra así a exploracion_amplia (118 cierres, +0,31 R), cerebro_4h, cerebro_1h y
    memoria."""

    def test_un_selector_no_anuncia_una_siguiente_puerta(self):
        lg = self.nueva()
        lg.registrar([participante("cerebro_4h", familia="selector", clave_operativa=None, filtro="cerebro",
                                   promocionable=False, referencia="aceptar_todo")], T0)
        lg.evaluar(fuentes([]), T0 + DIA)
        fila = next(f for f in lg.tabla()["filas"] if f["id"] == "cerebro_4h")
        self.assertIsNone(fila["siguiente"], (fila["siguiente"], fila["criterios_pendientes"]))


class OrdenConRCero(tl.Base):
    """A-08. liga.tabla ordena con -(r_neto_medio or -99): un R medio de exactamente 0,0 es «falso» y se ordena como
    −99, por debajo de uno de −0,5 en el mismo estado."""

    def test_r_cero_va_por_delante_de_r_negativo(self):
        lg = self.nueva()
        lg.registrar([participante("a_4h"), participante("b_4h")], T0)
        self.estado(lg, "a_4h")["ultima_evaluacion"] = {"metricas": {"r_neto_medio": 0.0}}
        self.estado(lg, "b_4h")["ultima_evaluacion"] = {"metricas": {"r_neto_medio": -0.5}}
        orden = [f["id"] for f in lg.tabla()["filas"]]
        self.assertLess(orden.index("a_4h"), orden.index("b_4h"), orden)


class EventoNuevaVersionDuplicado(tl.Base):
    """A-09. registrar() escribe «nueva_version» en registro/liga_eventos.jsonl antes de guardar el estado. Si el
    proceso se corta entre las dos escrituras, al arrancar cargar() solo recupera promociones, degradaciones, etc.;
    «nueva_version» no entra en eventos_aplicados, registrar() vuelve a crear la versión con el mismo ID de evento y
    la auditoría queda con la línea repetida."""

    def test_un_corte_entre_registrar_y_guardar_no_duplica_la_auditoria(self):
        lg = self.nueva()
        lg.registrar([participante()], T0)                   # escribe el evento; el estado NO se guarda (corte)
        otra = self.nueva()
        otra.registrar([participante()], T0 + 60)
        ids = [e["id"] for e in self.eventos() if e["tipo"] == "nueva_version"]
        self.assertEqual(len(ids), len(set(ids)), ids)


class MutacionesDejanBytecodeMutado(unittest.TestCase):
    """A-10. tests/mutaciones.py escribe el archivo mutado, lanza las pruebas en un subproceso (que guarda el .pyc del
    código MUTADO) y restaura el original. Si la mutación tiene la misma longitud y la restauración cae en el mismo
    segundo, el .pyc sigue «válido» (Python compara segundos y tamaño) y el módulo mutado sigue cargándose después.
    Pasó en esta revisión: tras `python tests/mutaciones.py`, __pycache__/bot.cpython-312.pyc conservaba
    `max(` en bot.py:1046 (riesgo de los niveles de la liga sin recortar) y H3ExtremoAExtremo fallaba (9,95 USD de
    riesgo frente a 2,50). Aquí se reproduce en una carpeta temporal, sin tocar el repositorio. El corte de segundo
    puede caer en medio; por eso se intenta hasta 5 veces (basta una para demostrarlo)."""

    @unittest.expectedFailure
    def test_tras_las_mutaciones_no_queda_bytecode_mutado(self):
        import importlib.util
        import subprocess
        import sys
        import tempfile
        raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        spec = importlib.util.spec_from_file_location("mutaciones_rev", os.path.join(raiz, "tests", "mutaciones.py"))
        mut = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mut)
        mutado = False
        for _ in range(5):
            with tempfile.TemporaryDirectory() as d:
                with open(os.path.join(d, "objetivo.py"), "w", encoding="utf-8") as fh:
                    fh.write("VALOR = min(1, 2)\n")
                with open(os.path.join(d, "test_objetivo.py"), "w", encoding="utf-8") as fh:
                    fh.write("import unittest\nimport objetivo\n\n\nclass T(unittest.TestCase):\n"
                             "    def test(self):\n        self.assertEqual(objetivo.VALOR, 1)\n")
                mut.RAIZ = d
                mut.MUTACIONES = [("min por max", "objetivo.py", "min(", "max(", ["test_objetivo"])]
                filas = mut.ejecutar(sys.executable)
                self.assertEqual(filas[0][1], "detectada")
                r = subprocess.run([sys.executable, "-c", "import objetivo; print(objetivo.VALOR)"], cwd=d,
                                   capture_output=True, text=True, timeout=60)
                if r.stdout.strip() != "1":
                    mutado = True
                    break
        self.assertFalse(mutado, "el módulo restaurado sigue cargando el bytecode de la mutación")


class MuestraRecortadaPorElArchivo(tl.Base):
    """A-11. aprendizaje.Memoria.guardar deja como mucho MAX_REGISTROS (5 000) registros en aprendizaje.json y archiva
    los cerrados más antiguos en aprendizaje_archivo.jsonl. La liga solo lee memoria.datos["registros"] (bot) o
    aprendizaje.json (fuentes_desde_disco): lo archivado desaparece de su muestra y del informe offline. Con una sombra
    por estrategia y las archivadas también en sombra (P13), el tope llega antes. Aquí, con el tope bajado a 50."""

    def test_la_liga_no_pierde_la_muestra_que_aprendizaje_archiva(self):
        import aprendizaje
        lg = self.preparar()
        vid = lg.version_activa("ruptura_4h")
        mem = aprendizaje.Memoria(os.path.join(self.d, "aprendizaje.json"), self.cfg["aprendizaje"], self.cfg["salida"],
                                  (0.00015, 0.00045, 0.00015))
        mem.datos["registros"] = serie(vid, n=90)
        tope = aprendizaje.MAX_REGISTROS
        aprendizaje.MAX_REGISTROS = 50
        try:
            mem.guardar()
        finally:
            aprendizaje.MAX_REGISTROS = tope
        lg.evaluar(fuentes(liga.registros_completos(mem.datos["registros"], mem.ruta)), T0 + 95 * DIA)
        self.assertEqual(self.estado(lg)["ultima_evaluacion"]["metricas"]["n_cerradas"], 90)


def load_tests(loader, estandar, patron):
    """Solo las pruebas de este archivo (las clases heredan de test_liga.Base, que no aporta pruebas)."""
    suite = unittest.TestSuite()
    for cls in (RelojAdelantado, ReferenciaDireccional, AgresivaReferenciaSinFiltros, VariantesDelDsr,
                IncidenciaSinEstrategia, DiscrepanciaPrincipalYCuentasAparte, SelectoresSinPuerta, OrdenConRCero,
                EventoNuevaVersionDuplicado, MutacionesDejanBytecodeMutado, MuestraRecortadaPorElArchivo):
        for nombre in sorted(cls.__dict__):
            if nombre.startswith("test"):
                suite.addTest(cls(nombre))
    return suite


if __name__ == "__main__":
    unittest.main()
