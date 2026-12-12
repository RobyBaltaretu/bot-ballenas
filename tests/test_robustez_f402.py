"""F4-02: robustez del panel, del carry, de la liga y del ciclo de entrada (A2-S-005, -010, -012, -013, -014, -015 y
A2-E-013). Sin red: el panel escucha en 127.0.0.1 y todo lo demás usa la cuenta simulada o falsos."""

import os
import socket
import tempfile
import threading
import time
import unittest

import observabilidad
import panel
import supervisor
from carry import ejecucion as ej
from carry.motor import HiloCarry, MotorCarry
from carry.papel_perp import PerpCortoPapel
from carry.papel_spot import PapelSpot
from gestor import Gestor
from ejecucion import Ejecutor
from ledger import Ledger, nuevo_trade_id
from riesgo import riesgo_posicion, riesgo_salto
from tests.comunes import LOG, ConCarpeta, MercadoFalso, config, nuevo_papel
from tests.test_carry import C, PerpFalso, libro_spot


# ------------------------------------------------------------------ A2-S-005 panel
class PanelConexiones(unittest.TestCase):
    def test_conexion_inactiva_se_cierra(self):
        self.assertLessEqual(panel.Manejador.timeout, 30)

        class Rapido(panel.Manejador):
            timeout = 0.5

        srv = panel.ServidorPanel(("127.0.0.1", 0), Rapido)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        s = socket.create_connection(srv.server_address, timeout=5)
        self.addCleanup(s.close)
        s.sendall(b"GET /api/salud HTTP/1.1\r\n")             # petición a medias: nunca termina la cabecera
        t0 = time.time()
        datos = s.recv(1024)                                   # el servidor cierra (b"") al vencer el tiempo
        self.assertEqual(datos, b"")
        self.assertLess(time.time() - t0, 4)

    def test_conexiones_por_encima_del_cupo_se_rechazan(self):
        class Lento(panel.Manejador):
            timeout = 3

        srv = panel.ServidorPanel(("127.0.0.1", 0), Lento, max_conexiones=2)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        socks = []
        for _ in range(4):
            s = socket.create_connection(srv.server_address, timeout=5)
            socks.append(s)
            self.addCleanup(s.close)
        limite = time.time() + 3
        while srv.rechazadas < 2 and time.time() < limite:
            time.sleep(0.05)
        self.assertEqual(srv.rechazadas, 2)


# ------------------------------------------------------------------ A2-S-010 secretos
class Secretos(unittest.TestCase):
    def test_los_7_casos_enmascarados(self):
        token = "123456789:" + "A" * 35                       # inventado
        casos = {
            "telegram": (f"Max retries exceeded with url: /bot{token}/sendMessage", token),
            "0x64": ("clave 0x" + "ab" * 32, "ab" * 32),
            "bearer": ("Authorization: Bearer abcdefghijklmnopqrstuvwxyz0123456789", "abcdefghijklmnopqrstuvwxyz0123456789"),
            "groq": ("error con gsk_" + "Z" * 48, "Z" * 48),
            "panel": ("PANEL_PASSWORD=supersecreta123", "supersecreta123"),
            "url": ("https://usuario:contrasena123@example.com/x", "contrasena123"),
            "hc": ("https://hc-ping.com/12345678-1234-1234-1234-123456789abc", "12345678-1234-1234-1234-123456789abc"),
        }
        for nombre, (texto, secreto) in casos.items():
            with self.subTest(nombre):
                self.assertNotIn(secreto, observabilidad.ocultar_secretos(texto))
        self.assertIn("example.com/x", observabilidad.ocultar_secretos(casos["url"][0]))   # el resto se conserva


# ------------------------------------------------------------------ A2-S-012 apagado del carry
class ApagadoCarry(unittest.TestCase):
    def test_detener_espera_a_la_pasada_en_curso(self):
        with tempfile.TemporaryDirectory() as d:
            hilo = HiloCarry(raiz=d)
            dentro, salir, terminado = threading.Event(), threading.Event(), []

            def correr():
                dentro.set()
                salir.wait(5)
                time.sleep(0.2)                               # «guardando» los dos archivos
                terminado.append(True)
            hilo.hilo = threading.Thread(target=correr, daemon=True)
            hilo.hilo.start()
            dentro.wait(2)
            threading.Timer(0.1, salir.set).start()
            self.assertTrue(hilo.detener(5.0))
            self.assertEqual(terminado, [True])               # no volvió antes de terminar la pasada
            self.assertTrue(hilo.parar.is_set())

    def test_bot_apagar_detiene_el_carry(self):
        import inspect

        import bot
        fuente = inspect.getsource(bot.Bot.apagar)
        self.assertIn("detener(", fuente)


# ------------------------------------------------------------------ A2-S-013 funding y comisiones del carry
class FundingCarry(unittest.TestCase):
    def test_cada_pago_con_el_precio_de_su_hora(self):
        cartera = {"perp": {"BTC": {"sz": 1.0, "abierta_ms": 0, "funding_ms": 0, "funding_usd": 0.0}}, "libre_usd": 0.0}
        perp = PerpCortoPapel(cartera)
        regs = [{"time": 3600_000, "fundingRate": "0.0001"}, {"time": 7200_000, "fundingRate": "0.0001"}]
        total = perp.acreditar_funding("BTC", regs, 200.0, {3600_000: 100.0, 7200_000: 150.0})
        self.assertAlmostEqual(total, 1.0 * 100.0 * 0.0001 + 1.0 * 150.0 * 0.0001)
        # Sin precio de su hora, la marca (como antes).
        cartera["perp"]["BTC"]["funding_ms"] = 0
        self.assertAlmostEqual(perp.acreditar_funding("BTC", regs, 200.0), 2 * 200.0 * 0.0001)

    def test_el_motor_pide_las_velas_de_las_horas_pasadas(self):
        with tempfile.TemporaryDirectory() as d:
            m = MotorCarry.__new__(MotorCarry)
            m.cartera = {"perp": {"BTC": {"sz": 1.0, "abierta_ms": 0, "funding_ms": 0, "funding_usd": 0.0}}}
            m.perp = PerpCortoPapel(m.cartera)
            pedidas = []

            def info(carga):
                pedidas.append(carga)
                return [{"t": 3600_000, "o": "101.5"}, {"t": 7200_000, "o": "99"}]
            m._info = info
            ahora = 10 * 3600
            regs = [{"time": 3600_000 + 7, "fundingRate": "0.0001"}, {"time": 7200_000 + 3, "fundingRate": "0.0001"},
                    {"time": ahora * 1000 - 60_000, "fundingRate": "0.0001"}]       # el de hace 1 min: marca
            precios = m._precios_funding("BTC", regs, ahora)
            self.assertEqual(precios, {3600_007: 101.5, 7200_003: 99.0})
            self.assertEqual(pedidas[0]["type"], "candleSnapshot")
            del d

    def test_la_igualacion_de_patas_entra_en_comisiones(self):
        with tempfile.TemporaryDirectory() as d:
            spot = PapelSpot(os.path.join(d, "papel_spot.json"), usdc=500.0)
            reg = ej.RegistroCarry(os.path.join(d, "registro", "carry.jsonl"))
            perp = PerpFalso(relleno=0.5)                     # el corto solo llena la mitad: hay que vender contado
            r = ej.abrir_par("BTC", 100.0, perp, spot, libro_spot(), 100.0, C, reg, sz_decimales=3, ahora=1000.0)
            self.assertEqual(r["estado"], "abierto")
            pos = r["posicion"]
            com_perp = perp.abierto["BTC"] * perp.px * 0.00045
            fills = spot.d["fills"]
            self.assertEqual([f["lado"] for f in fills], ["compra", "venta"])     # compra y venta de igualación
            self.assertAlmostEqual(pos["comisiones_apertura"], com_perp + sum(f["comision"] for f in fills), places=9)


# ------------------------------------------------------------------ A2-S-014 documentación de hilos
class DocumentacionHilos(unittest.TestCase):
    def test_texto_igual_al_codigo(self):
        texto = str(supervisor.HILOS)
        self.assertNotIn("carry_hilo.lock", texto)
        self.assertIn("carry.lock", texto)
        import inspect

        import carry.motor as cm
        self.assertIn('"carry.lock"', inspect.getsource(cm.HiloCarry.__init__))


# ------------------------------------------------------------------ A2-S-015 liga
class LigaAcotada(unittest.TestCase):
    def test_tamano_acotado_sin_reaplicar(self):
        import liga
        with tempfile.TemporaryDirectory() as d:
            ruta = os.path.join(d, "liga_estado.json")
            eventos = [{"id": f"e{i}", "ts": 1000 + i, "tipo": "etiqueta"} for i in range(liga.MAX_EVENTOS_APLICADOS + 500)]
            # Un evento de transición ANTIGUO, ya aplicado: no debe volver a aplicarse tras la poda.
            eventos[10] = {"id": "e10", "ts": 1010, "tipo": "degradacion", "participante": "p", "version": "v1",
                           "de": "SOMBRA", "a": "BLOQUEADA"}
            est = {"participantes": {"p": {"versiones": {"v1": {"estado": "SOMBRA"}}}},
                   "eventos_aplicados": [e["id"] for e in eventos]}
            liga.Liga._podar_aplicados(est, eventos)
            self.assertEqual(len(est["eventos_aplicados"]), liga.MAX_EVENTOS_APLICADOS)
            self.assertEqual(est["eventos_podados"], 500)
            # Recuperación: carga con esos eventos en disco.
            import json
            os.makedirs(d, exist_ok=True)
            with open(ruta, "w", encoding="utf-8") as fh:
                json.dump(est, fh)
            l = liga.Liga.__new__(liga.Liga)
            l.ruta, l.ruta_eventos = ruta, os.path.join(d, "eventos.jsonl")
            with open(l.ruta_eventos, "w", encoding="utf-8") as fh:
                for e in eventos:
                    fh.write(json.dumps(e) + "\n")
            cargado = l.cargar()
            self.assertEqual(cargado["participantes"]["p"]["versiones"]["v1"]["estado"], "SOMBRA")
            self.assertLessEqual(len(cargado["eventos_aplicados"]), liga.MAX_EVENTOS_APLICADOS)
            # Un evento nuevo, posterior a la marca y sin aplicar, sí se recupera.
            with open(l.ruta_eventos, "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"id": "nuevo", "ts": 10**9, "tipo": "etiqueta"}) + "\n")
            self.assertIn("nuevo", l.cargar()["eventos_aplicados"])


# ------------------------------------------------------------------ A2-E-013 entrada límite sin bloquear
class EntradaSinBloqueo(ConCarpeta):
    def setUp(self):
        super().setUp()
        self.c = config(ordenes__entrada_limite=True, ordenes__espera_limite_seg=20, ordenes__reserva_a_mercado=True)
        self.m = MercadoFalso()
        self.papel, self.info = nuevo_papel(self.dir, self.m)
        self.ledger = Ledger(os.path.join(self.dir, "registro"))
        self.estado = {"posiciones": {}}
        self.esperas = []
        self.abiertas = []
        ej_ = Ejecutor(self.papel, self.info, "simulado", self.ledger, "simulado", LOG, self.c["ordenes"],
                       esperar=lambda s: None)
        meta = {a["name"]: a for a in self.m.meta()["universe"]}
        self.gestor = Gestor(self.c, ej_, self.info, "simulado", self.ledger, self.estado, meta, LOG, "simulado",
                             lambda *a, **k: None, lambda: None, None, esperar=self.esperas.append)
        self.gestor.al_abrir = self.abiertas.append

    def plan(self, moneda, tam):
        return {"trade_id": nuevo_trade_id(), "moneda": moneda, "lado": "L", "tam": tam, "apalancamiento": 2,
                "sl_pct": 2.0, "salida": dict(self.c["salida"], sin_objetivo=True), "duracion_min": 600,
                "estrategia": "prueba_1h", "version": "1", "precio_ref": self.m.precios[moneda], "riesgo_usd": 4.0,
                "motivo": "prueba"}

    def test_el_ciclo_no_espera_aunque_haya_varias_entradas(self):
        ops = [self.gestor.abrir(self.plan(m, t)) for m, t in (("ETH", 0.05), ("BTC", 0.002), ("SOL", 1.0))]
        self.assertEqual(self.esperas, [])                    # antes: 10 esperas de 2 s por entrada
        self.assertEqual([o["estado"] for o in ops], ["entrada_pendiente"] * 3)
        for o in ops:
            # Mientras espera, su riesgo se conoce (el del plan): nunca bloquea como «riesgo desconocido».
            self.assertEqual(riesgo_posicion(o), 4.0)
            self.assertIsNotNone(riesgo_salto(o, self.c))
        inf = self.gestor.conciliar(self.m.precios)
        self.assertEqual(self.esperas, [])
        self.assertEqual(self.gestor.ej.congelados, {})       # su orden en el libro no es «desconocida»
        self.assertEqual(inf["externas"], [])

    def test_al_vencer_la_espera_se_completa_y_protege(self):
        op = self.gestor.abrir(self.plan("ETH", 0.05))
        self.assertEqual(op["estado"], "entrada_pendiente")
        op["entrada_pendiente"]["hasta"] = 0                   # la espera ha vencido
        self.gestor.conciliar(self.m.precios)
        op = self.estado["posiciones"]["ETH"]
        self.assertEqual(op["estado"], "abierta")
        self.assertAlmostEqual(op["tam"], 0.05)
        stops = [o for o in self.papel.d["ordenes"] if o["coin"] == "ETH" and o["tipo"] == "stop"]
        self.assertEqual(len(stops), 1)
        self.assertEqual([o["trade_id"] for o in self.abiertas], [op["trade_id"]])
        self.assertNotIn("entrada_pendiente", op)
        self.assertNotIn("plan_entrada", op)

    def test_modo_con_espera_sigue_disponible(self):
        self.c["ordenes"]["entrada_sin_bloqueo"] = False
        op = self.gestor.abrir(self.plan("ETH", 0.05))
        self.assertEqual(op["estado"], "abierta")
        self.assertEqual(len(self.esperas), 10)


if __name__ == "__main__":
    unittest.main()
