"""Rediseño del panel, fase 3 (03/12/2026): /api/agresiva añade «sombra» (referencias A-03 y señales descartadas) leyendo
papel_agresiva.json y registro/agresiva.jsonl. Solo lectura: no escribe nada ni cambia el estado del motor."""

import json
import os

import panel
from tests.test_panel_observabilidad import Panel


def _escribir(ruta, obj):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as fh:
        json.dump(obj, fh)


class SombraAgresiva(Panel):
    def preparar(self, con_referencias=True):
        _escribir(os.path.join(self.dir, "agresiva_estado.json"), {"ts": 1, "estado": "activo", "agresiva": {"equity_usd": 250}})
        papel = {"cerradas": []}
        if con_referencias:
            papel["referencias"] = {"REF-BTC-1": {"id": "REF-BTC-1", "coin": "BTC", "regla": "ruptura_15m", "lado": -1, "t_senal": 1000,
                                                  "stop_pct": 1.1, "pasa_filtros": False, "filtro": "lado excluido",
                                                  "p": {"entrada": 100.0, "stop": 101.1, "objetivos": [99, 98], "toc": 1, "sz": 1}}}
        _escribir(os.path.join(self.dir, "papel_agresiva.json"), papel)
        eventos = [
            {"tipo": "cambio_reglas", "ts": "2026-12-01T00:00:00Z", "version": 5},
            {"tipo": "referencia_cerrada", "id": "a", "coin": "ETH", "lado": 1, "t_senal": 1, "pasa_filtros": True, "filtro": None, "r": 1.0},
            {"tipo": "referencia_cerrada", "id": "b", "coin": "ETH", "lado": 1, "t_senal": 2, "pasa_filtros": True, "filtro": None, "r": -0.5},
            {"tipo": "referencia_cerrada", "id": "c", "coin": "SOL", "lado": -1, "t_senal": 3, "pasa_filtros": False, "filtro": "lado excluido", "r": -1.0},
            {"tipo": "referencia_cerrada", "id": "d", "coin": "SOL", "lado": 1, "t_senal": 4, "pasa_filtros": False, "filtro": "stop corto", "r": None,
             "salida": "sin_datos"},
            {"tipo": "senal_descartada", "coin": "XRP", "regla": "ruptura_15m", "lado": 1, "motivo": "sin hueco (3 abiertas)"},
            {"tipo": "senal_descartada", "coin": "XRP", "regla": "retroceso_15m", "lado": -1, "motivo": "regla archivada (v5): no pasa el filtro"},
            {"tipo": "senal_descartada", "coin": "BTC", "regla": "ruptura_15m", "lado": 1, "motivo": "patrón perdedor: stop 0.80 % < 2 % (moneda)"},
        ]
        os.makedirs(os.path.join(self.dir, "registro"), exist_ok=True)
        with open(os.path.join(self.dir, "registro", "agresiva.jsonl"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(json.dumps(e) for e in eventos) + "\nlinea rota\n")

    def test_sombra_resume_referencias_y_descartes(self):
        self.preparar()
        st, cuerpo, _ = self.get("/api/agresiva")
        self.assertEqual(st, 200)
        d = json.loads(cuerpo)
        self.assertEqual(d["agresiva"]["equity_usd"], 250)                # el estado del motor sigue igual
        s = d["sombra"]
        self.assertTrue(s["motor_mide_referencias"])
        self.assertEqual(s["n_referencias_abiertas"], 1)
        self.assertEqual(s["referencias_abiertas"][0]["filtro"], "lado excluido")
        self.assertEqual(s["n_referencias_cerradas"], 4)
        self.assertEqual(s["sin_resultado"], 1)                          # la de «sin_datos» no cuenta como 0
        self.assertEqual(s["total"]["n"], 3)
        self.assertAlmostEqual(s["grupos"]["pasa"]["r_media"], 0.25)
        self.assertEqual(s["grupos"]["filtradas"]["n"], 1)
        self.assertEqual(s["por_filtro"]["lado excluido"]["r_media"], -1.0)
        self.assertEqual(s["por_lado"]["-1"]["n"], 1)
        self.assertEqual(s["descartes_por_motivo"], {"sin hueco": 1, "regla archivada": 1, "stop corto": 1})
        self.assertEqual(s["referencias_cerradas"][0]["id"], "d")         # la más reciente primero

    def test_motor_viejo_sin_referencias(self):
        self.preparar(con_referencias=False)
        s = json.loads(self.get("/api/agresiva")[1])["sombra"]
        self.assertFalse(s["motor_mide_referencias"])
        self.assertEqual(s["n_referencias_abiertas"], 0)

    def test_sin_archivos_no_falla(self):
        st, cuerpo, _ = self.get("/api/agresiva")
        self.assertEqual(st, 200)
        self.assertEqual(json.loads(cuerpo)["sombra"]["total"], {"n": 0})

    def test_stats_r(self):
        self.assertEqual(panel._stats_r([]), {"n": 0})
        x = panel._stats_r([1, 1, -1, None])
        self.assertEqual((x["n"], x["acierto_pct"]), (3, 66.7))
        self.assertIsNone(panel._stats_r([2])["t"])                      # con un solo caso no hay error típico

    def test_referencia_compara_con_la_regla_base_de_la_version_vigente(self):
        self.preparar()
        t = 1796200000000                                                     # después del cambio de reglas (01/12)
        with open(os.path.join(self.dir, "registro", "agresiva.jsonl"), "a", encoding="utf-8") as fh:
            for i, (pasa, r) in enumerate([(True, 1.0), (False, -1.0), (False, 0.5)]):
                fh.write(json.dumps({"tipo": "referencia_cerrada", "id": f"v{i}", "lado": 1 if pasa else -1, "t_senal": t + i,
                                     "pasa_filtros": pasa, "filtro": None if pasa else "lado excluido", "r": r}) + "\n")
        ref = json.loads(self.get("/api/agresiva")[1])["referencia"]
        self.assertEqual((ref["n"], ref["operadas"]), (3, 1))                 # las de antes del cambio no cuentan
        self.assertAlmostEqual(ref["politica"]["r_media"], 1 / 3, places=3)   # 1, 0, 0
        self.assertAlmostEqual(ref["base"]["r_media"], 1 / 6, places=3)       # 1, −1, 0,5
        self.assertAlmostEqual(ref["uplift"]["r_media"], 1 / 6, places=3)     # 0, +1, −0,5
        self.assertEqual(len(ref["ic90"]), 2)


class EstrategiasOperativas(Panel):
    def test_distingue_lo_que_opera_de_lo_que_va_en_sombra(self):
        with open(os.path.join(self.dir, "config.json"), "w", encoding="utf-8") as fh:
            json.dump({"modo": "simulado", "estados_estrategia": {"por_defecto": "SOMBRA", "estrategias": {"ruptura_4h": "SIMULADO_VALIDACION"}},
                       "simulado": {"limites": "piloto", "solo_mercados_piloto": True}, "piloto_real": {"mercados": ["BTC", "ETH"]}}, fh)
        with open(os.path.join(self.dir, "panel_datos.json"), "w", encoding="utf-8") as fh:
            json.dump({"modo": "simulado", "estrategias": [{"clave": "ruptura_4h", "activa": True}, {"clave": "fuerza_4h", "activa": True},
                                                           {"clave": "momentum_4h", "activa": True}, {"clave": "ballenas_1h", "activa": True},
                                                           {"clave": "ruptura_1h", "activa": False}]}, fh)
        op = json.loads(self.get("/api/laboratorio")[1])["operativas"]
        f = {x["clave"]: x for x in op["filas"]}
        self.assertTrue(f["ruptura_4h"]["opera"])
        self.assertFalse(f["momentum_4h"]["opera"])                          # sin estado configurado: sombra
        self.assertIn("archivada", f["fuerza_4h"]["motivo"])                 # archivada de nuevo el 17/12/2026
        self.assertIn("observación", f["ballenas_1h"]["motivo"])
        self.assertEqual(op["mercados"], ["BTC", "ETH"])
        self.assertTrue(os.path.exists(os.path.join(self.dir, "config.json")))
        self.assertFalse(os.path.exists(os.path.join(self.dir, "liga_estado.json")))   # solo lee: no crea nada


del Panel           # sus pruebas ya se ejecutan en su módulo
