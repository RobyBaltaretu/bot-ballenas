"""Arranque seguro, barrera shadow, aislamiento de las ballenas, datos obsoletos y apagado.
Usa módulos FALSOS de hyperliquid/eth_account: ninguna prueba puede llegar a la red ni firmar nada."""

import json
import os
import shutil
import sys
import time
import types
import unittest
from unittest import mock

from tests.comunes import ConCarpeta, MercadoFalso, aislar_bot, config

SUB = "0x" + "ab" * 20
MAESTRA = "0x" + "cd" * 20
AGENTE = "0x" + "ef" * 20


class ExchangeProhibido:
    creados = 0

    def __init__(self, *a, **k):
        ExchangeProhibido.creados += 1
        raise AssertionError("se intentó crear un cliente de órdenes")


def modulos_falsos(info_cls):
    hl = types.ModuleType("hyperliquid")
    info = types.ModuleType("hyperliquid.info")
    info.Info = info_cls
    ex = types.ModuleType("hyperliquid.exchange")
    ex.Exchange = ExchangeProhibido
    utils = types.ModuleType("hyperliquid.utils")
    const = types.ModuleType("hyperliquid.utils.constants")
    const.MAINNET_API_URL, const.TESTNET_API_URL = "https://falso.invalid", "https://falso-test.invalid"
    utils.constants = const
    eth = types.ModuleType("eth_account")
    eth.Account = types.SimpleNamespace(from_key=lambda k: types.SimpleNamespace(address=AGENTE))
    return {"hyperliquid": hl, "hyperliquid.info": info, "hyperliquid.exchange": ex, "hyperliquid.utils": utils,
            "hyperliquid.utils.constants": const, "eth_account": eth}


class InfoFalsa(MercadoFalso):
    roles = {}
    posiciones = []

    def __init__(self, *a, **k):
        super().__init__()

    def post(self, ruta, cuerpo=None):
        return {}

    def user_role(self, direccion):
        r = self.roles.get(direccion.lower())
        if isinstance(r, Exception):
            raise r
        return r

    def user_state(self, direccion):
        return {"assetPositions": self.posiciones, "marginSummary": {"accountValue": "50"}, "withdrawable": "50"}

    def frontend_open_orders(self, direccion):
        return []


def preparar_rutas(bot, carpeta):
    for nombre in ("RUTA_ESTADO", "RUTA_MEMORIA", "RUTA_PANEL", "RUTA_COMANDOS_PANEL", "RUTA_RESULTADOS_COMANDOS",
                   "RUTA_PAPEL", "RUTA_BALLENAS", "RUTA_ELEGIDA", "RUTA_CONFIG"):
        setattr(bot, nombre, os.path.join(carpeta, os.path.basename(getattr(bot, nombre))))
    bot.DIR_MERCADO = os.path.join(carpeta, "datos_mercado")
    bot.DIR_REGISTRO = os.path.join(carpeta, "registro")
    bot.DIR_ARCHIVO = os.path.join(carpeta, "datos_archivo")
    bot.DIR_REINICIOS = os.path.join(carpeta, "archivo_reinicios")
    bot.AQUI = carpeta          # el archivo de estados de otro modo (estado-<modo>-*.json) iba a la carpeta del bot


class CerebroFalso:
    decide = True
    error = None

    def __init__(self, abre):
        self.abre = abre
        self.identidades = {"1h": "a" * 20, "4h": "b" * 20}

    def recargar(self):
        pass

    def decidir(self, cand, motor, ctx_externo=None, ahora=None):
        return {"abrir": self.abre, "prediccion": 0.3 if self.abre else -0.1, "version": "prueba", "rasgos": {},
                "motivo": "cerebro: prueba (" + ("entra" if self.abre else "no entra") + ")"}

    def resumen(self):
        return {"decide": True}


class VerificarSubcuenta(unittest.TestCase):
    def setUp(self):
        import bot
        self.bot = bot
        self.c = config()
        self.c["real"] = {"habilitado": True, "subcuenta": SUB}

    def info(self, roles):
        i = InfoFalsa()
        i.roles = roles
        return i

    def test_correcto(self):
        i = self.info({SUB: {"role": "subAccount", "data": {"master": MAESTRA}}, AGENTE: {"role": "agent", "data": {"user": MAESTRA}}})
        self.assertEqual(self.bot.verificar_subcuenta(i, self.c, SUB, AGENTE), MAESTRA)

    def test_cuenta_principal_bloquea(self):
        i = self.info({SUB: {"role": "user"}, AGENTE: {"role": "agent", "data": {"user": MAESTRA}}})
        with self.assertRaises(self.bot.ErrorArranque):
            self.bot.verificar_subcuenta(i, self.c, SUB, AGENTE)

    def test_clave_principal_en_vez_de_api_wallet_bloquea(self):
        i = self.info({SUB: {"role": "subAccount", "data": {"master": MAESTRA}}, AGENTE: {"role": "user"}})
        with self.assertRaises(self.bot.ErrorArranque):
            self.bot.verificar_subcuenta(i, self.c, SUB, AGENTE)

    def test_agente_de_otra_cuenta_bloquea(self):
        i = self.info({SUB: {"role": "subAccount", "data": {"master": MAESTRA}}, AGENTE: {"role": "agent", "data": {"user": "0x" + "11" * 20}}})
        with self.assertRaises(self.bot.ErrorArranque):
            self.bot.verificar_subcuenta(i, self.c, SUB, AGENTE)

    def test_respuesta_rara_o_error_falla_cerrado(self):
        for rol in (None, "subAccount", {"role": "subAccount"}, ConnectionError("x")):
            i = self.info({SUB: rol, AGENTE: {"role": "agent", "data": {"user": MAESTRA}}})
            with self.assertRaises(self.bot.ErrorArranque):
                self.bot.verificar_subcuenta(i, self.c, SUB, AGENTE)


class CrearCliente(ConCarpeta):
    def setUp(self):
        super().setUp()
        ExchangeProhibido.creados = 0
        self.mods = mock.patch.dict(sys.modules, modulos_falsos(InfoFalsa))
        self.mods.start()
        import bot
        self.bot = bot
        self.rutas = {k: getattr(bot, k) for k in dir(bot) if k.startswith(("RUTA_", "DIR_")) or k == "AQUI"}
        preparar_rutas(bot, self.dir)

    def tearDown(self):
        for k, v in self.rutas.items():
            setattr(self.bot, k, v)
        self.mods.stop()
        super().tearDown()

    def test_shadow_no_crea_cliente_de_ordenes(self):
        c = config()
        c["modo"] = "shadow"
        info, ej, cuenta, url = self.bot.crear_cliente(c, {}, {})
        self.assertFalse(ej.puede_operar)
        self.assertIsNone(cuenta)
        self.assertEqual(ExchangeProhibido.creados, 0)

    # P08-T05: se levanta el cerrojo SOLO en la prueba, para comprobar las barreras que hay detrás.
    @mock.patch("cerrojo_real.INVESTIGACION", False)
    @mock.patch("cerrojo_real.confirmacion_valida", lambda c, carpeta: (True, "prueba"))   # P08-T06
    def test_real_que_falla_comprobaciones_no_crea_cliente(self):
        c = config()
        c["modo"], c["real"] = "real", {"habilitado": True, "subcuenta": SUB}
        InfoFalsa.roles = {SUB: {"role": "user"}}
        with self.assertRaises(self.bot.ErrorArranque):
            self.bot.crear_cliente(c, {"HL_DIRECCION_CUENTA": SUB, "HL_API_WALLET_KEY": "0x" + "00" * 31 + "01"}, {})
        self.assertEqual(ExchangeProhibido.creados, 0)

    # P08-T05: se levanta el cerrojo SOLO en la prueba, para comprobar las barreras que hay detrás.
    @mock.patch("cerrojo_real.INVESTIGACION", False)
    @mock.patch("cerrojo_real.confirmacion_valida", lambda c, carpeta: (True, "prueba"))   # P08-T06
    def test_real_con_posiciones_no_atribuibles_no_crea_cliente(self):
        c = config()
        c["modo"], c["real"] = "real", {"habilitado": True, "subcuenta": SUB}
        InfoFalsa.roles = {SUB: {"role": "subAccount", "data": {"master": MAESTRA}},
                           AGENTE: {"role": "agent", "data": {"user": MAESTRA}}}
        InfoFalsa.posiciones = [{"position": {"coin": "BTC", "szi": "0.01", "entryPx": "100000", "positionValue": "1000"}}]
        try:
            with self.assertRaises(self.bot.ErrorArranque):
                self.bot.crear_cliente(c, {"HL_DIRECCION_CUENTA": SUB, "HL_API_WALLET_KEY": "k"}, {})
        finally:
            InfoFalsa.posiciones = []
        self.assertEqual(ExchangeProhibido.creados, 0)


class BotShadowYSimulado(ConCarpeta):
    def setUp(self):
        super().setUp()
        self.mods = mock.patch.dict(sys.modules, modulos_falsos(InfoFalsa))
        self.mods.start()
        import bot
        from ejecucion import Ejecutor, EjecutorShadow
        from ledger import Ledger
        from notificaciones import Telegram
        from observabilidad import Sistema
        from promocion import Registro
        self.bot = bot
        self.rutas = {k: getattr(bot, k) for k in dir(bot) if k.startswith(("RUTA_", "DIR_")) or k == "AQUI"}
        preparar_rutas(bot, self.dir)
        self.Ejecutor, self.EjecutorShadow, self.Ledger = Ejecutor, EjecutorShadow, Ledger
        self.Telegram, self.Sistema, self.Registro = Telegram, Sistema, Registro

    def tearDown(self):
        for k, v in self.rutas.items():
            setattr(self.bot, k, v)
        self.mods.stop()
        super().tearDown()

    def nuevo(self, modo):
        c = config(tiempo_real__websocket=False)
        c["modo"] = modo
        info = InfoFalsa()
        ledger = self.Ledger(os.path.join(self.dir, "registro"))
        if modo == "shadow":
            ej, cuenta = self.EjecutorShadow(), None
        else:
            from tests.comunes import nuevo_papel
            papel, info = nuevo_papel(self.dir, info)
            ej, cuenta = self.Ejecutor(papel, info, "simulado", ledger, "simulado", self.bot.log_op, c["ordenes"],
                                       esperar=lambda s: None), "simulado"
        b = self.bot.Bot(c, info, ej, cuenta, None, self.Telegram(None, None), ledger, self.Sistema(self.dir),
                         self.Registro(os.path.join(self.dir, "promociones.json")))
        b.cerebro = CerebroFalso(abre=True)          # el cerebro real se prueba en test_cerebro_vivo.py
        aislar_bot(b)                                # CP-M19: sin red
        return b, ledger

    def test_el_cerebro_solo_mide_su_no_no_veta(self):
        """P01-T02 / ADR-001: el cerebro ya no decide. Con una estrategia validada, su «no» queda registrado y la
        operación entra igual; con la estrategia en SOMBRA, su «sí» no abre nada."""
        b, ledger = self.nuevo("simulado")
        b.cerebro = CerebroFalso(abre=False)
        b.leer_precios()
        b.conciliacion_ok = b.conciliacion_inicial()
        b.c["ordenes"]["entrada_limite"] = False
        b.procesar_candidatas([self.candidata()])
        self.assertIn("ETH", b.estado["posiciones"], b.bloqueos)
        dec = [e for e in ledger.leer()[0] if e["tipo"] == "decision"][-1]
        self.assertTrue(dec["aprobada"], dec["motivos"])
        self.assertIn("no entraría", dec["aprendizaje"])

    def test_el_si_del_cerebro_no_abre_una_estrategia_en_sombra(self):
        b, ledger = self.nuevo("simulado")
        b.c["estados_estrategia"] = {"por_defecto": "SOMBRA", "estrategias": {}}
        b.cerebro = CerebroFalso(abre=True)
        b.leer_precios()
        b.conciliacion_ok = b.conciliacion_inicial()
        b.c["ordenes"]["entrada_limite"] = False
        b.procesar_candidatas([self.candidata()])
        self.assertEqual(b.estado["posiciones"], {})
        self.assertNotIn("orden_enviada", [e["tipo"] for e in ledger.leer()[0]])
        dec = [e for e in ledger.leer()[0] if e["tipo"] == "decision"][-1]
        self.assertTrue(dec["cerebro"].get("prediccion") > 0)           # su «sí» queda medido

    def test_modo_defensa_ignora_lo_anterior_a_la_puesta_a_cero(self):
        b, _ = self.nuevo("simulado")
        malos = [{"tipo": "real", "resultado_r": -1.0, "cierre_ts": 1000.0 + i} for i in range(8)]
        b.memoria.cerrados = lambda con_lab=False: malos
        self.assertTrue(any("defensa" in m for m in b.factor_capital(230)[1]))
        os.makedirs(os.path.join(self.bot.DIR_REINICIOS, "20261028T224456Z"))
        del b._inicio_simulada
        self.assertFalse(any("defensa" in m for m in b.factor_capital(230)[1]))

    def test_exploracion_amplia_heredada_no_reactiva_nada(self):
        """P01-T02: aunque config.json conserve exploracion_amplia.activa = true, la exploración no opera."""
        b, ledger = self.nuevo("simulado")
        b.c["estados_estrategia"] = {"por_defecto": "SOMBRA", "estrategias": {}}
        b.c["exploracion_amplia"] = {"activa": True, "riesgo_por_operacion_pct": 0.25, "max_abiertas": 2}
        b.c["cerebro"]["exploracion_simulado"] = ["1h", "4h"]
        b.cerebro = CerebroFalso(abre=False)
        b.leer_precios()
        b.conciliacion_ok = b.conciliacion_inicial()
        b.c["ordenes"]["entrada_limite"] = False
        b.procesar_candidatas([self.candidata()])
        self.assertEqual(b.estado["posiciones"], {})
        self.assertFalse(b._puede_explorar(self.candidata("BTC"), "BTC"))
        dec = [e for e in ledger.leer()[0] if e["tipo"] == "decision"][-1]
        self.assertFalse(dec["aprobada"])
        self.assertFalse(dec["plan"].get("exploracion_amplia"))

    def test_ampliar_ganadoras_solo_en_simulado_y_activada(self):
        b, _ = self.nuevo("simulado")
        b.leer_precios()
        b.conciliacion_ok = b.conciliacion_inicial()
        b.c["ordenes"]["entrada_limite"] = False
        b.procesar_candidatas([self.candidata()])
        op = b.estado["posiciones"]["ETH"]
        op.update(en_breakeven=True, sl=op["entrada"])                # stop ya en la entrada
        llamadas = []
        b.gestor.ampliar = lambda op, tam, motivo: llamadas.append(tam) or 0.0
        b.c["piramide"] = {"activa": False, "fraccion": 0.5, "riesgo_max_frac_original": 1.0}
        b._ampliar_ganadoras()
        self.assertEqual(llamadas, [])
        b.c["piramide"]["activa"] = True
        b.modo = "real"
        b._ampliar_ganadoras()
        self.assertEqual(llamadas, [])                                # en real no existe
        b.modo = "simulado"
        b._ampliar_ganadoras()
        self.assertEqual(len(llamadas), 1)
        self.assertLessEqual(llamadas[0], op["tam_inicial"] * 0.5 + 1e-12)

    def _bot_con_op_en_breakeven(self):
        b, _ = self.nuevo("simulado")
        b.leer_precios()
        b.conciliacion_ok = b.conciliacion_inicial()
        b.c["ordenes"]["entrada_limite"] = False
        b.procesar_candidatas([self.candidata()])
        op = b.estado["posiciones"]["ETH"]
        op.update(en_breakeven=True, sl=op["entrada"])
        llamadas = []
        b.gestor.ampliar = lambda op, tam, motivo: llamadas.append(tam) or 0.0
        b.c["piramide"] = {"activa": True, "fraccion": 0.5, "riesgo_max_frac_original": 1.0}
        return b, op, llamadas

    def test_desviacion_del_laboratorio_avisa_sin_bloquear(self):
        """CP-A07: las últimas 30 operaciones por debajo del IC del laboratorio -> incidente y aviso; nada se bloquea."""
        import json as _json
        b, _ = self.nuevo("simulado")
        with open(self.bot.RUTA_ELEGIDA, "w", encoding="utf-8") as fh:
            _json.dump({"resultados": {"x_4h": {"veredicto": {"ic_bootstrap": {"inferior": 0.2, "superior": 0.9}}}}}, fh)
        b.memoria.datos["registros"] = [{"tipo": "real", "modulo": "x_4h", "resultado_r": -0.5, "cierre_ts": 1000 + k}
                                        for k in range(30)]
        b.estado["factor_estrategia"] = {}
        antes = b.bloqueos_entrada(b.equity()[0] or 1000)
        b._desviacion_laboratorio()
        inc = [i for i in b.sistema.incidentes if i["clave"] == "desviacion_lab:x_4h"]
        self.assertEqual(len(inc), 1)
        self.assertEqual(inc[0]["estado"], "activo")
        self.assertTrue(any("x_4h" in a[2] and "solo aviso" in a[2] for a in b.alertas))
        self.assertEqual(b.estado["factor_estrategia"], {})                  # no reduce el tamaño
        self.assertEqual(b.bloqueos_entrada(b.equity()[0] or 1000), antes)  # ni añade bloqueos de entrada
        n = len(b.alertas)
        b._desviacion_laboratorio()
        self.assertEqual(len(b.alertas), n)                                 # avisa una sola vez
        b.memoria.datos["registros"] = [dict(r, resultado_r=0.5) for r in b.memoria.datos["registros"]]
        b._desviacion_laboratorio()
        self.assertEqual([i["estado"] for i in b.sistema.incidentes if i["clave"] == "desviacion_lab:x_4h"], ["resuelto"])

    def test_curva_de_valor_diaria(self):
        # CP-M17 (auditoría 26/11, T-13): un punto por día UTC en registro/curva_valor.jsonl, sin recortar.
        import curva_valor
        b, _ = self.nuevo("simulado")
        b.leer_precios()
        b.conciliacion_ok = b.conciliacion_inicial()                    # sin cuenta leída no hay valor que guardar
        b.escribir_panel()
        b.escribir_panel()                                              # mismo día: no se repite
        ruta = os.path.join(self.bot.DIR_REGISTRO, curva_valor.ARCHIVO)
        puntos = curva_valor.leer(ruta)
        self.assertEqual(len(puntos), 1)
        self.assertEqual(puntos[0]["fuente"], "equity")
        self.assertEqual(puntos[0]["dia"], curva_valor.dia_utc(time.time()))
        self.assertGreater(puntos[0]["equity"], 0)

    def test_ampliar_tras_cobrar_el_tp1_espera_1r_mas(self):
        # CP-E06 (auditoría 26/11): con el TP1 cobrado no se recompra hasta que el precio pase el TP1 en 1 R.
        b, op, llamadas = self._bot_con_op_en_breakeven()
        b.c["piramide"]["avance_tras_tp1_r"] = 1.0
        px, r = b.mids["ETH"], op["r_dist"]
        s = 1 if op["lado"] == "L" else -1
        op.update(parcial=True, tp1_hecho=True, tp1=px - s * 0.5 * r)       # solo 0,5 R más allá del TP1
        b._ampliar_ganadoras()
        self.assertEqual(llamadas, [])
        op["tp1"] = px - s * 1.2 * r                                        # ya 1,2 R más allá
        b._ampliar_ganadoras()
        self.assertEqual(len(llamadas), 1)

    def test_ampliar_respeta_los_bloqueos_de_entrada(self):
        # Auditoría 19/11 (R-01): antes ampliaba con pausa manual, límites de pérdida o datos viejos.
        b, _, llamadas = self._bot_con_op_en_breakeven()
        b.estado["pausa_manual"] = True
        b._ampliar_ganadoras()
        self.assertEqual(llamadas, [])
        self.assertIn("pausa manual", b.ampliacion_bloqueada)
        b.estado["pausa_manual"] = False
        b._ampliar_ganadoras()
        self.assertEqual(len(llamadas), 1)

    def test_ampliar_respeta_la_exposicion_y_el_desplome(self):
        b, op, llamadas = self._bot_con_op_en_breakeven()
        b.c["riesgo"]["exposicion_max_mercado_pct"] = 0.001             # la moneda ya está «llena»
        b._ampliar_ganadoras()
        self.assertEqual(llamadas, [])
        self.assertIn("exposición", op["ampliacion_esperando"])
        b.c["riesgo"]["exposicion_max_mercado_pct"] = 100
        b.c["riesgo"]["riesgo_salto_max_pct"] = 0.0001                  # cualquier salto supera el tope
        b._ampliar_ganadoras()
        self.assertEqual(llamadas, [])
        self.assertIn("desplome", op["ampliacion_esperando"])

    def test_entrada_bloqueada_por_desplome_conjunto(self):
        b, ledger = self.nuevo("simulado")
        b.leer_precios()
        b.conciliacion_ok = b.conciliacion_inicial()
        b.c["ordenes"]["entrada_limite"] = False
        b.c["riesgo"]["riesgo_salto_max_pct"] = 0.0001
        b.procesar_candidatas([self.candidata()])
        self.assertNotIn("ETH", b.estado["posiciones"])
        dec = [e for e in ledger.leer()[0] if e["tipo"] == "decision"][-1]
        self.assertTrue(any("desplome" in m for m in dec["motivos"]), dec["motivos"])

    def test_la_memoria_ya_no_se_consulta_para_decidir(self):
        """P01-T08: la memoria por vecinos está retirada; la decisión no la consulta y el tamaño es completo."""
        from aprendizaje import Memoria
        self.assertFalse(hasattr(Memoria, "valorar"))
        self.assertFalse(hasattr(Memoria, "vetada"))
        b, ledger = self.nuevo("simulado")
        b.leer_precios()
        b.conciliacion_ok = b.conciliacion_inicial()
        b.c["ordenes"]["entrada_limite"] = False
        b.procesar_candidatas([self.candidata()])
        dec = [e for e in ledger.leer()[0] if e["tipo"] == "decision"][-1]
        self.assertTrue(dec["aprobada"], dec["motivos"])
        self.assertEqual(dec["plan"]["factor"], 1.0)
        self.assertNotIn("memoria", dec["aprendizaje"])

    def test_el_ledger_guarda_el_veredicto_del_cerebro_que_solo_mide(self):
        b, ledger = self.nuevo("simulado")
        b.cerebro = CerebroFalso(abre=False)
        b.leer_precios()
        b.conciliacion_ok = b.conciliacion_inicial()
        b.c["ordenes"]["entrada_limite"] = False
        b.procesar_candidatas([self.candidata()])
        dec = [e for e in ledger.leer()[0] if e["tipo"] == "decision"][-1]
        self.assertTrue(dec["aprobada"], dec["motivos"])
        self.assertFalse(dec["plan"].get("exploracion_amplia"))
        self.assertIn("abstencion", dec["cerebro"])
        self.assertIn("prediccion", dec["cerebro"])

    def test_un_ciclo_colgado_hace_salir_para_reiniciar(self):
        b, _ = self.nuevo("simulado")
        b.ultimo_ciclo_ts = 1000.0
        with mock.patch.object(self.bot, "_salir") as salir:
            self.assertFalse(b.comprobar_cuelgue(1000.0 + self.bot.CICLO_COLGADO_SEG))
            self.assertTrue(b.comprobar_cuelgue(1001.0 + self.bot.CICLO_COLGADO_SEG))
            salir.assert_called_once_with(1)
            b.parar.set()                               # en un apagado ordenado, nunca
            self.assertFalse(b.comprobar_cuelgue(99999.0))

    def test_panel_muerto_se_relanza_como_mucho_cada_10_min(self):
        b, _ = self.nuevo("simulado")
        with mock.patch("subprocess.Popen") as popen, mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("INVOCATION_ID", None)
            self.assertTrue(b.relanzar_panel(1000.0))
            self.assertFalse(b.relanzar_panel(1300.0))
            self.assertTrue(b.relanzar_panel(1700.0))
            self.assertEqual(popen.call_count, 2)
            self.assertTrue(popen.call_args[0][0][-1].endswith("panel.py"))
        with mock.patch("subprocess.Popen") as popen, mock.patch.dict(os.environ, {"INVOCATION_ID": "x"}):
            self.assertFalse(b.relanzar_panel(9000.0))  # en el servidor lo hace systemd
            popen.assert_not_called()

    def test_senales_tras_descarga_lenta_se_deciden_con_datos_de_ahora(self):
        b, _ = self.nuevo("simulado")
        b.leer_precios()
        b.conciliacion_ok = b.conciliacion_inicial()
        vistos = {}

        def senales(*a, **k):                      # la descarga tarda: lo leído al principio del ciclo ya es viejo
            b.mids_ts = 1.0
            b.gestor.ultima_cuenta = dict(b.gestor.ultima_cuenta, ts=1.0)
            return [self.candidata()]
        b.motor.nuevas_senales = senales
        b.procesar_candidatas = lambda c: vistos.update(bloqueos=b.bloqueos_entrada(b.equity()[0]))
        b.ciclo()
        self.assertNotIn("datos de precios obsoletos o no disponibles", vistos["bloqueos"])
        self.assertFalse([x for x in vistos["bloqueos"] if "lectura de la cuenta" in x])
        # Sin señales, el aviso del panel también se actualiza
        b.motor.nuevas_senales = lambda *a, **k: []
        b.bloqueos = ["aviso viejo"]
        b.ciclo()
        self.assertNotIn("aviso viejo", b.bloqueos)

    def test_exploracion_nunca_puede_operar_con_ningun_umbral(self):
        b, _ = self.nuevo("simulado")
        b.c["exploracion_amplia"] = {"activa": True, "riesgo_por_operacion_pct": 0.25, "max_abiertas": 2,
                                     "t_min_laboratorio": None}
        for t in (-3.2, -1.0, 0.0, 5.0, None):
            b.motor.definicion = lambda clave, t=t: {"validacion": {"t": t}}
            self.assertFalse(b._puede_explorar(self.candidata("BTC"), "BTC"), t)

    def test_dos_estrategias_misma_moneda_mismo_ciclo_solo_una_entra(self):
        for modo in ("simulado", "shadow"):
            b, ledger = self.nuevo(modo)
            b.leer_precios()
            if modo == "simulado":
                b.conciliacion_ok = b.conciliacion_inicial()
                b.c["ordenes"]["entrada_limite"] = False
            otra = dict(self.candidata(), estrategia="ruptura_4h", intervalo="4h")
            b.procesar_candidatas([self.candidata(), otra])
            dec = [e for e in ledger.leer()[0] if e["tipo"] == "decision"][-2:]   # las de este ciclo
            self.assertEqual(sum(1 for d in dec if d["aprobada"]), 1, modo)
            self.assertTrue(any("ya hay una posición" in m for d in dec for m in d.get("motivos") or []), modo)

    @staticmethod
    def candidata(moneda="ETH", px=4000.0):
        # P05-T01: ruptura_1h está archivada; la mecánica se prueba con ruptura_4h (no archivada).
        return {"moneda": moneda, "lado": "L", "estrategia": "ruptura_4h", "modulo": "ruptura", "version": "1",
                "motivo": "prueba", "precio_senal": px, "sl_pct": 2.0, "duracion_min": 1800, "fuerza": 1.0,
                "salida": dict(config()["salida"]), "rasgos": {"fuerza": 1.0}, "parametros": {}, "vela_ts": 0,
                "intervalo": "4h"}

    def test_shadow_registra_intencion_sin_ninguna_orden(self):
        b, ledger = self.nuevo("shadow")
        b.leer_precios()
        b.procesar_candidatas([self.candidata()])
        tipos = [e["tipo"] for e in ledger.leer()[0]]
        self.assertIn("shadow_intencion", tipos, b.bloqueos)
        self.assertNotIn("orden_enviada", tipos)
        self.assertEqual(b.ej.intentos, [])
        ev = next(e for e in ledger.leer()[0] if e["tipo"] == "shadow_intencion")
        self.assertTrue(ev["modelado"]["estimado"])          # lo modelado está separado de lo observado
        self.assertIn("mid", ev["observado"])

    def test_shadow_rechaza_cerrar(self):
        b, _ = self.nuevo("shadow")
        ok, msg = b.ejecutar_comando({"cmd": "/cerrarbot", "args": ["CONFIRMAR"]})
        self.assertFalse(ok)
        self.assertIn("SHADOW", msg)

    def test_investigacion_no_opera(self):
        b, ledger = self.nuevo("shadow")
        b.leer_precios()
        cand = dict(self.candidata(), estrategia="ballenas_1h", modulo="ballenas", solo_investigacion=True)
        b.procesar_candidatas([cand])
        dec = [e for e in ledger.leer()[0] if e["tipo"] == "decision"]
        self.assertFalse(dec[-1]["aprobada"])
        self.assertTrue(any("solo investigación" in m for m in dec[-1]["motivos"]), dec[-1]["motivos"])

    def test_ballenas_solo_observan_aunque_su_estado_sea_validacion(self):
        """P01-T03: el módulo de ballenas no opera ni con SIMULADO_VALIDACION hasta superar una ablación."""
        b, ledger = self.nuevo("simulado")
        b.leer_precios()
        b.conciliacion_ok = b.conciliacion_inicial()
        b.c["ordenes"]["entrada_limite"] = False
        b.c["estados_estrategia"] = {"por_defecto": "SIMULADO_VALIDACION", "estrategias": {"ballenas_1h": "SIMULADO_VALIDACION"}}
        b.procesar_candidatas([dict(self.candidata(), estrategia="ballenas_1h", modulo="ballenas")])
        self.assertEqual(b.estado["posiciones"], {})
        dec = [e for e in ledger.leer()[0] if e["tipo"] == "decision"][-1]
        self.assertIn("solo observación", dec["motivos"][0])

    def test_datos_externos_opuestos_dan_la_misma_orden_base(self):
        """P01-T03 (A/B): mismo mercado; en A las ballenas cargan muchísimo en contra (con el veto heredado activado) y
        en B no hay ballenas ni contexto externo. La decisión y el tamaño de la orden deben ser idénticos."""
        resultados = []
        raiz = self.dir
        self.addCleanup(lambda: setattr(self, "dir", raiz) or shutil.rmtree(raiz, ignore_errors=True))
        for con_externos in (True, False):
            self.dir = os.path.join(raiz, "ab_" + str(con_externos))     # carpeta, papel y ledger propios
            os.makedirs(self.dir)
            preparar_rutas(self.bot, self.dir)
            b, ledger = self.nuevo("simulado")
            b.leer_precios()
            b.conciliacion_ok = b.conciliacion_inicial()
            b.c["ordenes"]["entrada_limite"] = False
            b.c["ballenas"]["usar_como_veto"] = True
            if con_externos:
                b.ballenas = ["0x" + "11" * 20]
                b.ballenas_frescas = lambda: True
                b.flujo.flujo = lambda *a, **k: -1e9
            else:
                b.ballenas = []
                b.ballenas_frescas = lambda: False
            b.procesar_candidatas([self.candidata()])
            senal = [e for e in ledger.leer()[0] if e["tipo"] == "senal"][-1]
            dec = [e for e in ledger.leer()[0] if e["tipo"] == "decision"][-1]
            resultados.append((dec["aprobada"], dec["plan"]["tam"], dec["plan"]["riesgo_usd"]))
            self.assertIn("externos", senal["contexto"])                # se registra disponibilidad y antigüedad
            self.assertEqual(senal["contexto"]["externos"]["ballenas_frescas"], con_externos)
            self.assertEqual(dec["observado"]["veto_ballenas_hipotetico"], con_externos)
        self.assertTrue(resultados[0][0])
        self.assertEqual(resultados[0], resultados[1])

    def test_tope_de_riesgo_propio_de_una_estrategia_solo_reduce(self):
        """17/12/2026 (simplificación): estados_estrategia.riesgo_max_pct limita el riesgo por operación de UNA
        estrategia (momentum_4h va a 0,5 %); nunca lo sube por encima del general."""
        resultados = {}
        raiz = self.dir
        self.addCleanup(lambda: setattr(self, "dir", raiz) or shutil.rmtree(raiz, ignore_errors=True))
        for nombre, tope in (("sin_tope", None), ("tope_bajo", 0.25), ("tope_alto", 5.0)):
            self.dir = os.path.join(raiz, nombre)
            os.makedirs(self.dir)
            preparar_rutas(self.bot, self.dir)
            b, ledger = self.nuevo("simulado")
            b.leer_precios()
            b.conciliacion_ok = b.conciliacion_inicial()
            b.c["ordenes"]["entrada_limite"] = False
            b.c["estados_estrategia"]["riesgo_max_pct"] = {"ruptura_4h": tope} if tope else {}
            b.procesar_candidatas([self.candidata()])
            dec = [e for e in ledger.leer()[0] if e["tipo"] == "decision"][-1]
            self.assertTrue(dec["aprobada"], dec["motivos"])
            resultados[nombre] = dec["plan"]
        self.assertIsNone(resultados["sin_tope"]["riesgo_max_estrategia_pct"])
        self.assertEqual(resultados["tope_bajo"]["riesgo_max_estrategia_pct"], 0.25)
        self.assertLess(resultados["tope_bajo"]["riesgo_usd"], resultados["sin_tope"]["riesgo_usd"] * 0.5)
        self.assertAlmostEqual(resultados["tope_alto"]["riesgo_usd"], resultados["sin_tope"]["riesgo_usd"], places=6)

    def test_aspirante_solo_se_observa(self):
        for modo in ("simulado", "shadow"):
            b, ledger = self.nuevo(modo)
            b.leer_precios()
            cand = dict(self.candidata(), estrategia="inv:abc", modulo="aspirante", aspirante="abc", solo_investigacion=True)
            b.procesar_candidatas([cand])
            tipos = [e["tipo"] for e in ledger.leer()[0]]
            self.assertIn("shadow_intencion", tipos, modo)
            self.assertNotIn("orden_enviada", tipos)
            self.assertNotIn("decision", tipos)                 # ni siquiera pasa por el gestor de riesgo
            self.assertEqual(b.estado.get("posiciones", {}), {})
            self.assertEqual(len(b.estado.get("shadow_abiertas", {})), 0)   # no ocupa huecos de shadow
            self.assertEqual(b.ej.intentos if modo == "shadow" else [], [])
            self.assertEqual(b.metricas["senales"], 0)          # no cuenta como señal del bot

    def test_vigilancia_solo_reduce_y_retira_real(self):
        b, _ = self.nuevo("simulado")
        clave = "ruptura_1h"
        d = b.motor.definicion(clave)
        h = b._huella(d)
        from tests.comunes import evidencia_para_apta
        evidencia_para_apta(b.promociones, clave, h)
        for etapa in ("apta_revision", "real_habilitado"):
            b.promociones.aprobar(clave, etapa, "test", h)
        self.assertTrue(b.promociones.autorizada_real(clave, h))
        ahora = time.time()
        b.memoria.datos["registros"] += [{"tipo": "real", "modulo": clave, "resultado_r": -0.6 + (0.2 if i % 2 else -0.2),
                                          "cierre_ts": ahora} for i in range(35)]
        b.vigilar_estrategias(cada_seg=0)
        self.assertEqual(b.vigilancia[clave]["estado"], "degradada")
        self.assertEqual(b.estado["factor_estrategia"][clave], 0.5)
        self.assertFalse(b.promociones.autorizada_real(clave, h))
        # se recupera: NO vuelve de golpe al tamaño normal y la autorización tampoco vuelve
        b.memoria.datos["registros"] = [{"tipo": "real", "modulo": clave, "resultado_r": 0.5 + (0.2 if i % 2 else -0.2),
                                         "cierre_ts": ahora} for i in range(35)]
        b.vigilar_estrategias(cada_seg=0)
        self.assertEqual(b.estado["factor_estrategia"][clave], 0.5)
        self.assertEqual(b.estado["vigilancia_fases"][clave]["fase"], "recuperacion")
        self.assertFalse(b.promociones.autorizada_real(clave, h))
        # tras 7 días sanos -> ×0,75; tras otros 7 -> normal (nunca > 1)
        b.estado["vigilancia_fases"][clave]["desde"] -= 8 * 86400
        b.vigilar_estrategias(cada_seg=0)
        self.assertEqual(b.estado["factor_estrategia"][clave], 0.75)
        b.estado["vigilancia_fases"][clave]["desde"] -= 8 * 86400
        b.vigilar_estrategias(cada_seg=0)
        self.assertNotIn(clave, b.estado["factor_estrategia"])
        self.assertTrue(all(f <= 1 for f in b.estado["factor_estrategia"].values()))

    def test_aplicar_config_valida_reinicia_y_no_cambia_modo(self):
        import configuracion as conf
        b, _ = self.nuevo("simulado")
        ruta = self.bot.RUTA_CONFIG
        nueva = dict(b.c, universo=dict(b.c["universo"], max_monedas=7))
        with open(ruta, "w", encoding="utf-8") as fh:
            json.dump(dict(nueva, modo="shadow"), fh)
        ok, msg = b.ejecutar_comando({"cmd": "/aplicarconfig"})
        self.assertFalse(ok)                       # cambia el modo: no se aplica desde el panel
        self.assertFalse(getattr(b, "reinicio_pedido", False))
        with open(ruta, "w", encoding="utf-8") as fh:
            fh.write("{roto")
        ok, _ = b.ejecutar_comando({"cmd": "/aplicarconfig"})
        self.assertFalse(ok)
        with open(ruta, "w", encoding="utf-8") as fh:
            json.dump(nueva, fh)
        ok, msg = b.ejecutar_comando({"cmd": "/aplicarconfig"})
        self.assertTrue(ok, msg)
        self.assertTrue(b.reinicio_pedido and b.parar.is_set())
        self.assertEqual(conf.VERSION_CONFIG, nueva["version_config"])

    def test_websocket_con_trades_no_se_da_por_muerto(self):
        b, _ = self.nuevo("shadow")
        b.c["tiempo_real"]["websocket"] = True
        b.url = "http://falso"
        b.ws_info = object()
        b.ws_subs = {"0xb": 1}
        b.mercado.subs = {"ETH": 2}
        b.ws_ultimo_msg = time.time() - 1000            # las ballenas llevan rato sin operar...
        b.mercado.al_recibir_trades({"data": [{"px": "100", "sz": "1", "side": "B", "coin": "ETH"}]})   # ...pero hay trades
        antes = b.sistema.contadores["reconexiones_ws"]
        b.vigilar_ws()
        self.assertEqual(b.sistema.contadores["reconexiones_ws"], antes)
        b.mercado.ultimo_mensaje = time.time() - 1000    # silencio real en todo
        b.vigilar_ws()
        self.assertEqual(b.sistema.contadores["reconexiones_ws"], antes + 1)

    def test_datos_obsoletos_bloquean_entradas(self):
        b, _ = self.nuevo("shadow")
        b.leer_precios()
        b.mids_ts = time.time() - 10_000
        self.assertTrue(any("obsoletos" in m for m in b.bloqueos_entrada(58)))

    def test_fallo_de_ballenas_no_tumba_el_bot(self):
        b, _ = self.nuevo("shadow")
        b._seleccionar = mock.Mock(side_effect=ConnectionError("leaderboard caído"))
        b.actualizar_ballenas()
        b._hilo_seleccion.join(5)
        self.assertTrue(any(i["componente"] == "ballenas" for i in b.sistema.incidentes))
        b.leer_precios()
        b.procesar_candidatas([self.candidata()])            # sigue funcionando sin ballenas

    def test_websocket_reconecta_con_espera_creciente(self):
        b, _ = self.nuevo("shadow")
        b.c["tiempo_real"]["websocket"], b.url = True, "https://falso.invalid"
        e1 = b.ws_espera
        b._reconectar_ws("prueba")
        self.assertGreater(b.ws_espera, e1)
        self.assertGreater(b.ws_reintento, time.time())
        self.assertEqual(b.sistema.comp["websocket"]["estado"], "degradado")

    def test_simulado_abre_y_apagado_conserva_stops(self):
        b, ledger = self.nuevo("simulado")
        b.leer_precios()
        b.conciliacion_ok = b.conciliacion_inicial()
        b.c["ordenes"]["entrada_limite"] = False
        b.procesar_candidatas([self.candidata()])
        self.assertIn("ETH", b.estado["posiciones"], b.bloqueos)
        papel = b.ej.ex
        stops = [o for o in papel.d["ordenes"] if o["tipo"] == "stop"]
        self.assertEqual(len(stops), 1)
        b.apagar()
        self.assertEqual([o["oid"] for o in papel.d["ordenes"] if o["tipo"] == "stop"], [s["oid"] for s in stops])
        self.assertIn("ETH", papel.d["posiciones"])

    def test_simulado_sin_margen_entra_redimensionada_con_su_stop(self):
        """RA-10: si el bot pide más de lo que cabe en el margen libre de la cuenta simulada, la entrada se abre
        redimensionada (no se bloquea) y el stop cubre exactamente lo que entró."""
        b, ledger = self.nuevo("simulado")
        papel = b.ej.ex
        papel.update_leverage(1, "SOL")
        papel.order("SOL", True, 4.4, 210.0, {"limit": {"tif": "Ioc"}})       # ≈ 880 $ de margen de los 1000 $
        b.leer_precios()
        b.conciliacion_ok = b.conciliacion_inicial()
        b.c["ordenes"]["entrada_limite"] = False
        b.c["riesgo"]["exposicion_bruta_max_pct"] = 1000
        eq = papel._margen_libre()[0]
        b.equity = lambda: (eq, eq)                    # el bot cree que hay margen libre de sobra
        b.procesar_candidatas([self.candidata()])
        self.assertIn("ETH", b.estado["posiciones"], b.bloqueos)
        op = b.estado["posiciones"]["ETH"]
        tam_real = papel.d["posiciones"]["ETH"]["szi"]
        self.assertEqual(papel.d["margen_excedido_n"], 1)
        self.assertEqual(papel.d["margen_excedido"][-1]["accion"], "redimensionada")
        self.assertLess(tam_real, papel.d["margen_excedido"][-1]["sz_pedido"])
        stops = [o for o in papel.d["ordenes"] if o["tipo"] == "stop" and o["coin"] == "ETH"]
        self.assertEqual(len(stops), 1)
        self.assertAlmostEqual(stops[0]["sz"], tam_real)
        self.assertAlmostEqual(abs(op.get("tam") or 0), tam_real)

    def test_simulado_sin_margen_ni_para_la_minima_rechaza_sin_romper(self):
        """Decisión de Roberto (30/11/2026): si no cabe ni la orden mínima, la cuenta simulada la rechaza como
        Hyperliquid. El bot no abre nada, no deja stops sueltos y sigue funcionando."""
        b, ledger = self.nuevo("simulado")
        papel = b.ej.ex
        papel.update_leverage(1, "SOL")
        papel.order("SOL", True, 4.99, 210.0, {"limit": {"tif": "Ioc"}})      # ≈ 998 $ de margen de los 1000 $
        b.leer_precios()
        b.conciliacion_ok = b.conciliacion_inicial()
        b.c["ordenes"]["entrada_limite"] = False
        b.c["riesgo"]["exposicion_bruta_max_pct"] = 1000
        b.c["riesgo"]["exposicion_beta_btc_max_pct"] = 1000
        eq = papel._margen_libre()[0]
        b.equity = lambda: (eq, eq)                    # el bot cree que hay margen libre de sobra
        b.procesar_candidatas([self.candidata()])
        self.assertNotIn("ETH", b.estado["posiciones"])
        self.assertNotIn("ETH", papel.d["posiciones"])
        self.assertEqual(papel.d["margen_excedido"][-1]["accion"], "rechazada")
        self.assertEqual([o for o in papel.d["ordenes"] if o["coin"] == "ETH"], [])
        b.procesar_candidatas([self.candidata()])      # puede volver a intentarlo sin romperse

    def _bot_listo(self, estados):
        b, ledger = self.nuevo("simulado")
        b.c["estados_estrategia"] = estados
        b.leer_precios()
        b.conciliacion_ok = b.conciliacion_inicial()
        b.c["ordenes"]["entrada_limite"] = False
        sombras = []
        b.memoria.abrir_sombra = lambda *a, **k: sombras.append(a)
        return b, ledger, sombras

    def test_estado_sombra_por_defecto_no_opera_ni_consume_capital(self):
        """P01-T01 / ADR-001: con el valor de producción (todo SOMBRA) la señal solo deja un registro de sombra."""
        import configuracion as conf
        b, ledger, sombras = self._bot_listo(dict(conf.DEFECTOS["estados_estrategia"]))
        papel = b.ej.ex
        caja = json.dumps(papel.d, sort_keys=True, default=str)
        b.procesar_candidatas([self.candidata()])
        self.assertEqual(b.estado["posiciones"], {})
        self.assertEqual(json.dumps(papel.d, sort_keys=True, default=str), caja)     # ni efectivo, ni margen, ni órdenes
        tipos = [e["tipo"] for e in ledger.leer()[0]]
        self.assertNotIn("orden_enviada", tipos)
        dec = [e for e in ledger.leer()[0] if e["tipo"] == "decision"][-1]
        self.assertFalse(dec["aprobada"])
        self.assertIn("estado SOMBRA", dec["motivos"][0])
        self.assertEqual(len(sombras), 1)

    def test_estado_rechazado_no_opera_y_validacion_si(self):
        b, ledger, sombras = self._bot_listo({"por_defecto": "SIMULADO_VALIDACION",
                                              "estrategias": {"ruptura_4h": "RECHAZADO"}})
        b.procesar_candidatas([self.candidata()])
        self.assertNotIn("ETH", b.estado["posiciones"])
        # P05-T01: RECHAZADO = archivada: ni decisión, ni sombra, ni orden (solo se cuenta).
        self.assertEqual([e for e in ledger.leer()[0] if e["tipo"] in ("senal", "decision")], [])
        self.assertEqual(sombras, [])
        self.assertEqual(b.metricas["archivadas"], 1)
        b.c["estados_estrategia"]["estrategias"] = {}
        b.procesar_candidatas([self.candidata()])
        self.assertIn("ETH", b.estado["posiciones"], b.bloqueos)
        dec = [e for e in ledger.leer()[0] if e["tipo"] == "decision"][-1]
        self.assertEqual(dec["plan"]["estado_estrategia"], "SIMULADO_VALIDACION")
        libro = dec["plan"]["libro_publico"]                         # P03-T02: foto pública junto a la decisión
        self.assertLess(libro["bid"], libro["ask"])
        self.assertGreater(libro["profundidad_5_usd"], 0)
        import ejecucion_publica
        self.assertEqual(ejecucion_publica.resumen(ledger.leer()[0])["n"], 1)

    def test_estado_en_real_sin_promocion_no_opera_aunque_config_diga_validacion(self):
        """En real, SIMULADO_VALIDACION no vale: solo PILOTO_REAL derivado de una promoción vigente."""
        b, ledger, sombras = self._bot_listo({"por_defecto": "SIMULADO_VALIDACION", "estrategias": {}})
        b.modo = "real"
        b.procesar_candidatas([self.candidata()])
        self.assertEqual(b.estado["posiciones"], {})
        self.assertIn("estado SOMBRA en modo real",
                      [e for e in ledger.leer()[0] if e["tipo"] == "decision"][-1]["motivos"][0])


class LatidoExterno(BotShadowYSimulado):
    def test_envia_y_respeta_intervalo(self):
        b, _ = self.nuevo("shadow")
        b.latido_url = "https://hc-ping.com/1234abcd-0000"
        with mock.patch.object(self.bot.requests, "get") as get:
            b.latido_externo()
            b.latido_hilo.join(2)
            b.latido_externo()          # antes de 5 minutos: no repite
        self.assertEqual(get.call_count, 1)
        self.assertEqual(b.sistema.comp["latido_externo"]["estado"], "correcto")

    def test_sin_url_queda_desactivado(self):
        b, _ = self.nuevo("shadow")
        b.latido_externo()
        self.assertEqual(b.sistema.comp["latido_externo"]["estado"], "desactivado")

    def test_url_oculta_en_logs(self):
        from observabilidad import ocultar_secretos
        self.assertNotIn("1234abcd", ocultar_secretos("fallo https://hc-ping.com/1234abcd-0000-1111"))


class Agenda(ConCarpeta):
    def test_agenda_lanza_lo_que_toca_y_nunca_dos_a_la_vez(self):
        import time as _t
        import bot as B
        b = B.Bot.__new__(B.Bot)
        b.c, b.estado = {"agenda": {"activa": True}}, {}
        lanzados = []
        b.lanzar_laboratorio = lambda: lanzados.append("lab") or (True, "")
        b.lanzar_investigacion = lambda: lanzados.append("inv") or (True, "")
        b._en_marcha = lambda: None
        aqui = B.AQUI
        B.AQUI = self.dir
        # La mecánica del calendario, con una ficha de investigación completa (la real está congelada: ADR-002).
        ficha = mock.patch.dict(B.experimentos.FICHAS["investigacion_nocturna"],
                                {"congelada": False, "hipotesis_economica": "x", "abandono": "y"})
        ficha.start()
        self.addCleanup(ficha.stop)
        try:
            # domingo 05:00 local, sin laboratorio reciente -> laboratorio
            dom = _t.mktime((2026, 10, 25, 5, 0, 0, 0, 0, -1))
            b.agenda(dom)
            # lunes 03:00 con laboratorio hecho y sin investigación -> investigación
            b.estado["agenda"] = {"laboratorio": dom}
            b._agenda_ts = 0
            b.agenda(_t.mktime((2026, 10, 26, 3, 0, 0, 0, 0, -1)))
            # algo ya en marcha -> nada
            b._agenda_ts, b._en_marcha = 0, (lambda: "un laboratorio")
            b.agenda(_t.mktime((2026, 10, 27, 3, 0, 0, 0, 0, -1)))
        finally:
            B.AQUI = aqui
        self.assertEqual(lanzados, ["lab", "inv"])

    def test_sin_ficha_completa_la_investigacion_no_se_agenda_ni_se_lanza(self):
        """P11-T01 / ADR-002: la ronda nocturna está congelada; ni la agenda ni el comando la lanzan."""
        import time as _t
        import bot as B
        b = B.Bot.__new__(B.Bot)
        b.c, b.estado = {"agenda": {"activa": True}}, {"agenda": {"laboratorio": _t.time()}}
        lanzados = []
        b._lanzar_aparte = lambda args, que: lanzados.append(que) or (True, "")
        b._en_marcha = lambda: None
        aqui = B.AQUI
        B.AQUI = self.dir
        try:
            self.assertIsNone(b.agenda(_t.mktime((2026, 10, 26, 3, 0, 0, 0, 0, -1))))
            ok, motivo = b.lanzar_investigacion()
        finally:
            B.AQUI = aqui
        self.assertFalse(ok)
        self.assertIn("congelado", motivo)
        self.assertEqual(lanzados, [])
        self.assertTrue(b.lanzar_laboratorio()[0])                    # el laboratorio semanal tiene ficha completa
        self.assertEqual(lanzados, ["laboratorio"])
