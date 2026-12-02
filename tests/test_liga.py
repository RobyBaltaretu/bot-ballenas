"""P13: liga de estrategias en sombra con autopromoción SOLO a niveles simulados. Sin red; datos sintéticos.

Numeración de las pruebas = §20 del encargo P13 (las 25 y 26 están también en test_estados_estrategia).
"""
import copy
import json
import os
import tempfile
import types
import unittest

import estados_estrategia as ee
import liga
import liga_metricas as lm
import liga_politica as lp
from tests.comunes import config

DIA = 86400.0
T0 = 1_800_000_000.0
PATRON = [1.0, -0.5, 0.8, -0.3, 0.6, 0.2, -0.4, 0.7, 0.3, -0.2]      # media +0,22 R, sin depender de 5 operaciones


def participante(pid="ruptura_4h", huella="h1", **kw):
    p = {"id": pid, "nombre": pid, "familia": "direccional", "tipo_evaluacion": "runtime", "clave_operativa": pid,
         "filtro": None, "base": None, "huella": huella, "hash_codigo": "c1", "hash_parametros": huella,
         "promocionable": True, "motivo_no_promocionable": None, "n_variantes": 1, "referencia": "no_operar",
         "preregistro_externo": None, "estado_inicial": ee.SOMBRA}
    p.update(kw)
    return p


def sombra(i, r, vid, ts, modulo="ruptura_4h", costes=True, edad=10.0, lado="L", regimen=True, ts_info=None,
           tipo="sombra", trade_id=None):
    return {"id": f"{modulo}-{vid}-{i}", "tipo": tipo, "moneda": f"M{i % 7}", "lado": lado, "modulo": modulo, "ts": ts,
            "rasgos": {"btc_alcista": regimen}, "entrada": 100.0, "sl_pct": 2.0, "resultado_r": r, "cierre": "objetivo",
            "cierre_ts": ts + 3600, "muestreo": "ohlc_1h", "trade_id": trade_id or f"t-{modulo}-{i}",
            "liga": {"version": vid, "experimento": liga.EXPERIMENTO, "ts_info": ts - 60 if ts_info is None else ts_info,
                     "ts_senal": ts - 60, "edad_datos_s": edad, "funding_contra_pct_h": 0.0},
            "liga_costes": {"comisiones_r": 0.05, "deslizamiento_r": 0.02, "funding_r": 0.0 if costes else None,
                            "adicionales_r": 0.0}}


def serie(vid, n=90, desde=T0 + 3600, patron=PATRON, paso=DIA * 0.75, **kw):
    return [sombra(i, patron[i % len(patron)], vid, desde + i * paso, **kw) for i in range(n)]


def leer_bytes(ruta):
    with open(ruta, "rb") as fh:
        return fh.read()


def fuentes(regs, **kw):
    f = {"registros": regs, "ops": {}, "eventos": [], "agresiva": {}, "carry": {}, "discrepancia_global": None}
    f.update(kw)
    return f


class Base(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.d = self.t.name
        self.addCleanup(self.t.cleanup)
        os.makedirs(os.path.join(self.d, "registro"))
        self.cfg = config(liga__activa=True)
        self.reloj = [T0]

    def nueva(self):
        return liga.Liga(self.d, self.cfg, reloj=lambda: self.reloj[0])

    def preparar(self, *parts):
        lg = self.nueva()
        lg.registrar(list(parts) or [participante()], T0)
        lg.guardar()
        return lg

    def estado(self, lg, pid="ruptura_4h"):
        reg = lg.estado["participantes"][pid]
        return reg["versiones"][reg["version_activa"]]

    def eventos(self):
        return liga.leer_jsonl(os.path.join(self.d, "registro", "liga_eventos.jsonl"))


# ------------------------------------------------------------------ 1-4: una sombra no toca capital
class SombraSinCapital(Base):
    def test_1_a_4_sombra_no_toca_efectivo_posiciones_margen_ni_pnl(self):
        import papel
        from aprendizaje import Memoria
        from estrategia import costes
        from ledger import Ledger, sumable_al_principal
        ruta_papel = os.path.join(self.d, "papel.json")
        cuenta = papel.CuentaPapel(None, ruta_papel, 232, 0.00015, 0.00045)
        antes = copy.deepcopy(cuenta.d)
        ledger = Ledger(os.path.join(self.d, "registro"))
        mem = Memoria(os.path.join(self.d, "aprendizaje.json"), self.cfg["aprendizaje"], self.cfg["salida"],
                      costes(self.cfg))
        plan = {"estrategia": "ruptura_4h", "precio": 100.0, "sl_pct": 2.0, "duracion_min": 240,
                "trade_id": "t-1", "liga": {"version": "ruptura_4h:v1", "ts_info": T0 - 60, "ts_senal": T0 - 60,
                                            "edad_datos_s": 5, "funding_contra_pct_h": 0.01}}
        r = mem.abrir_sombra("BTC", "L", {"btc_alcista": True}, [], plan, ["sin hueco"], ts=T0)
        self.assertIsNotNone(r)
        cerradas = mem.actualizar_sombras({"BTC": 110.0}, ahora=T0 + 7200)
        self.assertEqual(len(cerradas), 1)
        self.assertIsNotNone(cerradas[0]["liga_costes"]["funding_r"])          # costes completos
        self.assertEqual(cuenta.d, antes)                                       # 1, 2, 3: efectivo, posiciones, margen
        if os.path.exists(ruta_papel):
            self.assertEqual(json.loads(leer_bytes(ruta_papel)), antes)
        ops, _ = ledger.operaciones()
        self.assertEqual([o for o in ops.values() if sumable_al_principal(o)], [])  # 4: nada en el PnL principal
        eventos, _ = ledger.leer()
        self.assertEqual(eventos, [])

    def test_contaminacion_detectada_bloquea(self):
        lg = self.preparar()
        vid = lg.version_activa("ruptura_4h")
        regs = serie(vid, n=5)
        ops = {regs[0]["trade_id"]: {"estrategia": "ruptura_4h", "estado": "cerrada", "fills_entrada": [{"px": 1}]}}
        self.assertEqual(liga.contaminacion(regs, ops), [regs[0]["trade_id"]])
        lg.evaluar(fuentes(regs, ops=ops), T0 + 10 * DIA)
        self.assertEqual(self.estado(lg)["estado"], ee.BLOQUEADA)


# ------------------------------------------------------------------ 5-11: puertas
class Puertas(Base):
    def evaluar(self, regs, ahora=T0 + 95 * DIA, **kw):
        lg = self.preparar()
        regs = regs(lg.version_activa("ruptura_4h")) if callable(regs) else regs
        lg.evaluar(fuentes(regs, **kw), ahora)
        return lg, self.estado(lg)

    def faltan(self, v):
        return {c["id"] for c in v["ultima_evaluacion"]["condiciones"] if c["obligatoria"] and not c["cumple"]}

    def test_11_supera_todo_pasa_a_probatorio(self):
        lg, v = self.evaluar(lambda vid: serie(vid))
        self.assertEqual(v["estado"], ee.SIMULADO_PROBATORIO, self.faltan(v))
        self.assertEqual(lg.estados_operativos(), {"ruptura_4h": ee.SIMULADO_PROBATORIO})

    def test_5_positiva_con_muestra_insuficiente_no_promociona(self):
        lg, v = self.evaluar(lambda vid: serie(vid, n=20, patron=[0.9]))
        self.assertEqual(v["estado"], ee.SOMBRA)
        self.assertIn("muestra", self.faltan(v))

    def test_6_muchas_operaciones_r_negativo_no_promociona(self):
        lg, v = self.evaluar(lambda vid: serie(vid, n=90, patron=[-0.4, 0.2, -0.3]))
        self.assertNotIn(v["estado"], ee.NIVELES_SIMULADOS)
        self.assertIn("r_neto", self.faltan(v))

    def test_7_depende_de_las_cinco_mejores_no_promociona(self):
        def regs(vid):
            out = serie(vid, n=85, patron=[0.15, -0.05, 0.1, -0.12])
            out += [sombra(100 + i, 9.0, vid, T0 + (70 + i) * DIA) for i in range(5)]
            return out
        lg, v = self.evaluar(regs)
        self.assertEqual(v["estado"], ee.SOMBRA)
        self.assertIn("concentracion", self.faltan(v))

    def test_8_costes_incompletos_no_promociona(self):
        lg, v = self.evaluar(lambda vid: serie(vid, costes=False))
        self.assertEqual(v["estado"], ee.SOMBRA)
        self.assertIn("costes", self.faltan(v))

    def test_9_datos_obsoletos_no_promociona(self):
        lg, v = self.evaluar(lambda vid: serie(vid, edad=5000.0))
        self.assertEqual(v["estado"], ee.SOMBRA)
        self.assertIn("calidad", self.faltan(v))

    def test_10_lookahead_no_promociona_y_bloquea(self):
        def regs(vid):
            out = serie(vid)
            out[3]["liga"]["ts_info"] = out[3]["ts"] + 3600                   # información posterior a la entrada
            return out
        lg, v = self.evaluar(regs)
        self.assertEqual(v["estado"], ee.BLOQUEADA)
        self.assertIn("lookahead", v["motivo"])

    def test_no_promociona_por_ranking_ni_una_archivada(self):
        lg = self.preparar(participante("momentum_4h", promocionable=False,
                                        motivo_no_promocionable="archivada (P05-T01)"))
        vid = lg.version_activa("momentum_4h")
        lg.evaluar(fuentes(serie(vid, modulo="momentum_4h", patron=[1.2, 0.8, 1.0])), T0 + 95 * DIA)
        v = self.estado(lg, "momentum_4h")
        self.assertEqual(v["estado"], ee.SOMBRA)
        self.assertIn("politica", self.faltan(v))

    def test_familia_sin_politica_cerrada_por_defecto(self):
        cfg = copy.deepcopy(self.cfg)
        del cfg["liga"]["politica"]["familias"]["direccional"]
        lg = liga.Liga(self.d, cfg, reloj=lambda: T0)
        lg.registrar([participante()], T0)
        lg.evaluar(fuentes(serie(lg.version_activa("ruptura_4h"))), T0 + 95 * DIA)
        self.assertEqual(self.estado(lg)["estado"], ee.SOMBRA)


# ------------------------------------------------------------------ 12-17, 30, 31: transiciones
class Transiciones(Base):
    def promovida(self):
        lg = self.preparar()
        vid = lg.version_activa("ruptura_4h")
        regs = serie(vid)
        lg.evaluar(fuentes(regs), T0 + 95 * DIA)
        self.assertEqual(self.estado(lg)["estado"], ee.SIMULADO_PROBATORIO)
        return lg, vid, regs

    def test_12_idempotente(self):
        lg, vid, regs = self.promovida()
        n = len(self.eventos())
        lg.evaluar(fuentes(regs), T0 + 95 * DIA)
        lg.evaluar(fuentes(regs), T0 + 95 * DIA + 60)
        self.assertEqual(len(self.eventos()), n)
        self.assertEqual(sum(1 for e in self.eventos() if e["tipo"] == "promocion"), 1)

    def test_13_y_14_cambiar_parametros_crea_version_nueva_y_conserva_la_anterior(self):
        lg, vid, regs = self.promovida()
        nuevas = lg.registrar([participante(huella="h2")], T0 + 96 * DIA)
        self.assertEqual(nuevas, ["ruptura_4h:v2"])
        reg = lg.estado["participantes"]["ruptura_4h"]
        self.assertEqual(reg["version_activa"], "ruptura_4h:v2")
        v1, v2 = reg["versiones"]["ruptura_4h:v1"], reg["versiones"]["ruptura_4h:v2"]
        self.assertEqual(v2["estado"], ee.SOMBRA)
        self.assertIsNotNone(v1["cerrada_ts"])
        self.assertEqual(v1["ultima_evaluacion"]["metricas"]["n_cerradas"], 90)         # 14: la muestra se conserva
        lg.evaluar(fuentes(regs), T0 + 97 * DIA)
        self.assertEqual(self.estado(lg)["ultima_evaluacion"]["metricas"]["n_cerradas"], 0)   # muestra cero
        self.assertEqual(lg.estados_operativos(), {})
        self.assertEqual(lg.registrar([participante(huella="h2")], T0 + 98 * DIA), [])       # idempotente

    def test_15_probatoria_se_degrada_con_confirmaciones(self):
        lg, vid, regs = self.promovida()
        malas = [sombra(500 + i, -0.6, vid, T0 + 96 * DIA + i * 3600) for i in range(30)]
        lg.evaluar(fuentes(regs + malas), T0 + 104 * DIA)              # 1.ª confirmación (pasado el enfriamiento)
        self.assertEqual(self.estado(lg)["estado"], ee.SIMULADO_PROBATORIO)
        self.assertEqual(self.estado(lg)["pendiente_degradacion"]["n"], 1)
        lg.evaluar(fuentes(regs + malas), T0 + 105 * DIA)              # 2.ª, separada ≥ 20 h
        self.assertEqual(self.estado(lg)["estado"], ee.SOMBRA)
        self.assertEqual(lg.estados_operativos(), {})

    def test_16_histeresis_y_enfriamiento_evitan_oscilar(self):
        lg, vid, regs = self.promovida()
        malas = [sombra(500 + i, -0.6, vid, T0 + 96 * DIA + i * 3600) for i in range(30)]
        lg.evaluar(fuentes(regs + malas), T0 + 97 * DIA)               # dentro del enfriamiento: cuenta, no degrada
        lg.evaluar(fuentes(regs + malas), T0 + 97 * DIA + 3600)        # demasiado pronto: no suma confirmación
        v = self.estado(lg)
        self.assertEqual(v["estado"], ee.SIMULADO_PROBATORIO)
        self.assertEqual(v["pendiente_degradacion"]["n"], 1)
        buenas = [sombra(700 + i, 0.5, vid, T0 + 98 * DIA + i * 3600) for i in range(60)]
        lg.evaluar(fuentes(regs + malas + buenas), T0 + 106 * DIA)     # se recupera: la cuenta vuelve a cero
        self.assertIsNone(self.estado(lg)["pendiente_degradacion"])
        self.assertEqual(self.estado(lg)["estado"], ee.SIMULADO_PROBATORIO)

    def test_17_fallo_contable_bloquea_al_momento(self):
        lg, vid, regs = self.promovida()
        lg.evaluar(fuentes(regs, discrepancia_global="el PnL no cuadra"), T0 + 95 * DIA + 120)
        v = self.estado(lg)
        self.assertEqual(v["estado"], ee.BLOQUEADA)                    # sin esperar enfriamiento ni confirmaciones
        self.assertEqual(lg.estados_operativos(), {})
        lg.evaluar(fuentes(regs), T0 + 96 * DIA)                       # resuelto, pero aún en enfriamiento
        self.assertEqual(self.estado(lg)["estado"], ee.BLOQUEADA)
        lg.evaluar(fuentes(regs), T0 + 103 * DIA)
        self.assertEqual(self.estado(lg)["estado"], ee.SOMBRA)         # vuelve a sombra con muestra nueva

    def test_huerfana_de_una_promovida_bloquea(self):
        lg, vid, regs = self.promovida()
        ops = {"x": {"estrategia": "ruptura_4h", "estado": "cerrada", "contabilidad": "incompleta"}}
        lg.evaluar(fuentes(regs, ops=ops), T0 + 95 * DIA + 120)
        self.assertEqual(self.estado(lg)["estado"], ee.BLOQUEADA)

    def test_30_reiniciar_conserva_estados_y_no_duplica(self):
        lg, vid, regs = self.promovida()
        n = len(self.eventos())
        otra = self.nueva()
        self.assertEqual(self.estado(otra)["estado"], ee.SIMULADO_PROBATORIO)
        otra.registrar([participante()], T0 + 95 * DIA)
        otra.evaluar(fuentes(regs), T0 + 95 * DIA + 30)
        self.assertEqual(len(self.eventos()), n)

    def test_30b_recupera_un_evento_que_no_llego_al_estado(self):
        lg = self.preparar()
        vid = lg.version_activa("ruptura_4h")
        ev = {"id": "evt-x", "ts": T0 + DIA, "tipo": "bloqueo", "participante": "ruptura_4h", "version": vid,
              "de": ee.SOMBRA, "a": ee.BLOQUEADA, "motivo": "corte entre escrituras"}
        with open(os.path.join(self.d, "registro", "liga_eventos.jsonl"), "a", encoding="utf-8") as fh:
            fh.write(json.dumps(ev) + "\n")
        otra = self.nueva()
        self.assertEqual(self.estado(otra)["estado"], ee.BLOQUEADA)
        self.assertIn("evt-x", otra.estado["eventos_aplicados"])

    def test_31_reloj_inyectable_y_reloj_hacia_atras(self):
        lg, vid, regs = self.promovida()
        res = lg.evaluar(fuentes(regs), T0 + 10 * DIA)                 # muy anterior a la última evaluación
        self.assertFalse(res["ok"])
        self.assertIn("reloj", res["motivo"])
        futuras = [sombra(900, 5.0, vid, T0 + 400 * DIA)]
        lg.evaluar(fuentes(regs + futuras), T0 + 95 * DIA + 60)
        self.assertEqual(self.estado(lg)["ultima_evaluacion"]["metricas"]["n_cerradas"], 0)   # del «futuro»: fuera

    def test_lock_impide_evaluaciones_simultaneas(self):
        lg = self.preparar()
        with open(lg.ruta_lock, "w") as fh:
            fh.write("otro")
        self.assertFalse(lg.evaluar(fuentes([]), T0 + DIA)["ok"])

    def test_25_26_nunca_mas_alla_de_aprobado_y_la_etiqueta_es_solo_informativa(self):
        lg = self.preparar()
        vid = lg.version_activa("ruptura_4h")
        regs, inicio = [], T0
        for etapa in range(4):                            # cada etapa: muestra NUEVA de 90 en ~67 días
            regs += serie(vid, n=90, desde=inicio + 3600, paso=0.74 * DIA)
            ahora = inicio + 70 * DIA
            lg.evaluar(fuentes(regs), ahora)
            inicio = ahora
        v = self.estado(lg)
        self.assertEqual(v["estado"], ee.SIMULADO_APROBADO)
        self.assertEqual(v["etiqueta"], ee.ETIQUETA_CANDIDATA_TESTNET)
        estados = {e["a"] for e in self.eventos()}
        self.assertFalse(estados & {ee.CANDIDATO_TESTNET, ee.PILOTO_REAL})
        self.assertEqual(lg.estados_operativos(), {"ruptura_4h": ee.SIMULADO_APROBADO})
        self.assertEqual(ee.estado_efectivo(self.cfg | {"estados_estrategia": {"por_defecto": "SOMBRA",
                                                                                 "estrategias": {}}},
                                            "ruptura_4h", "real", liga=lg.estados_operativos()), ee.SOMBRA)


# ------------------------------------------------------------------ 18-21: cuenta agresiva
class Agresiva(Base):
    def escribir(self, n_v4=0, r=0.4):
        evs = [{"ts": "2026-08-01T00:00:00Z", "tipo": "inicio"},
               {"ts": T0 - 30 * DIA, "tipo": "cambio_reglas", "version": 4, "texto": "v4"}]
        for i in range(3):
            evs.append(self.cierre(f"old{i}", T0 - 40 * DIA + i * DIA, -0.5))
        for i in range(n_v4):
            ts = T0 - 29 * DIA + i * (75 * DIA / max(1, n_v4))
            evs.append(self.cierre(f"n{i}", ts, PATRON[i % len(PATRON)] + r - 0.22))
            # A-03: la referencia es la regla base sin filtros. La misma señal (pasa los filtros) y, cada dos, otra
            # que los filtros descartan y que pierde: los filtros aportan.
            evs.append({"tipo": "referencia_cerrada", "id": f"ref-n{i}", "t_senal": ts * 1000, "pasa_filtros": True,
                        "r": PATRON[i % len(PATRON)] + r - 0.22})
            if i % 2 == 0:
                evs.append({"tipo": "referencia_cerrada", "id": f"ref-f{i}", "t_senal": (ts + 600) * 1000,
                            "pasa_filtros": False, "r": -0.6})
        with open(os.path.join(self.d, "registro", "agresiva.jsonl"), "w", encoding="utf-8") as fh:
            for e in evs:
                fh.write(json.dumps(e) + "\n")
        with open(os.path.join(self.d, "agresiva_historia.json"), "w", encoding="utf-8") as fh:
            json.dump({"desde": "2026-08-01", "hasta": "2026-11-29",
                       "total": {"agresiva": {"n": 723, "pnl_usd": -192.5, "r_media": -0.038}}}, fh)
        with open(os.path.join(self.d, "papel_agresiva.json"), "w", encoding="utf-8") as fh:
            json.dump({"saldo": 232}, fh)
        curva = [[T0 - 29 * DIA + i * DIA, 232 + i * 0.5, 232 + i * 0.2] for i in range(80)]
        with open(os.path.join(self.d, "agresiva_estado.json"), "w", encoding="utf-8") as fh:
            json.dump({"curva": curva}, fh)

    @staticmethod
    def cierre(i, ts, r):
        pierna = {"entrada": 1.0, "salida": "objetivo_1", "cerrada_ms": (ts + 3600) * 1000, "pnl_usd": r * 5,
                  "r": r, "comisiones_usd": 0.1, "funding_usd": 0.0}
        return {"tipo": "senal_cerrada", "id": i, "coin": "BTC", "regla": "ruptura_15m", "lado": 1,
                "abierta_ms": ts * 1000, "precio_senal": 1.0, "stop_pct": 2.0, "agresiva": pierna,
                "gemela": dict(pierna, r=r - 0.1, pnl_usd=(r - 0.1) * 2)}

    def liga_agresiva(self):
        cat = [p for p in liga.catalogo(self.cfg, {}, (), carpeta=self.d) if p["id"] == "agresiva"]
        lg = self.nueva()
        lg.registrar(cat, T0)
        return lg

    def test_18_19_21_sigue_aparte_no_suma_a_la_principal_y_su_historia_es_visible(self):
        self.escribir(n_v4=10)
        antes = leer_bytes(os.path.join(self.d, "papel_agresiva.json"))
        lg = self.liga_agresiva()
        lg.evaluar(fuentes([], agresiva=liga.datos_agresiva(self.d)), T0 + 50 * DIA)
        v = self.estado(lg, "agresiva")
        self.assertEqual(v["estado"], ee.SIMULADO_EXPERIMENTAL)          # 18: sigue en su cuenta, no confirmatoria
        self.assertEqual(lg.estados_operativos(), {})                   # 19: no entra en la cuenta principal
        self.assertEqual(leer_bytes(os.path.join(self.d, "papel_agresiva.json")), antes)
        m = v["ultima_evaluacion"]["metricas"]
        self.assertEqual(m["historia"]["total"]["agresiva"]["n"], 723)   # 21: la historia negativa sigue visible
        self.assertEqual(m["n_cerradas"], 10)                           # solo la versión actual cuenta
        self.assertEqual(m["forward_por_version"]["1"]["n"], 3)          # el forward anterior no se borra
        fila = [f for f in lg.tabla()["filas"] if f["id"] == "agresiva"][0]
        self.assertIn("independiente", fila["cuenta"])

    def test_19b_ni_con_una_clave_operativa_por_error_entra_en_la_principal(self):
        lg = self.nueva()
        lg.registrar([participante("agresiva", familia="agresiva", clave_operativa="agresiva_x",
                                   estado_inicial=ee.SIMULADO_EXPERIMENTAL)], T0)
        self.estado(lg, "agresiva")["estado"] = ee.SIMULADO_CONFIRMATORIO
        self.assertEqual(lg.estados_operativos(), {})

    def test_20_no_puede_ir_a_real_aunque_supere_su_puerta(self):
        self.escribir(n_v4=240, r=0.5)
        lg = self.liga_agresiva()
        lg.evaluar(fuentes([], agresiva=liga.datos_agresiva(self.d)), T0 + 50 * DIA)
        v = self.estado(lg, "agresiva")
        self.assertEqual(v["estado"], ee.SIMULADO_CONFIRMATORIO, v["ultima_evaluacion"]["faltan"])
        self.assertEqual(lg.estados_operativos(), {})
        for d in (ee.PILOTO_REAL, ee.CANDIDATO_TESTNET, ee.SIMULADO_APROBADO):
            with self.assertRaises(ee.TransicionIlegal):
                ee.transicion_automatica(ee.SIMULADO_CONFIRMATORIO if d != ee.SIMULADO_APROBADO else
                                         ee.SIMULADO_EXPERIMENTAL, d)


# ------------------------------------------------------------------ 22-24: carry
class Carry(Base):
    def oportunidad(self, **kw):
        from carry import logica, politica
        libro = {"compras": [(99.9, 100.0)], "ventas": [(100.0, 100.0)]}
        d = {"coin": "BTC", "ahora": T0, "notional_usd": 20.0, "capital_libre_usd": 200.0, "margen_perp_usd": 10.0,
             "exposicion_desnuda_usd": 0.0, "spot": {"existe": True, "comprable": True, "libro": libro, "ts": T0 - 5},
             "perp": {"existe": True, "libro": libro, "ts": T0 - 5}, "funding_h_pct": 0.05, "funding_valido": True,
             "base_pct": 0.05, "base_calculada": True}
        d.update(kw)
        return politica.evaluar_oportunidad(d, lp.DEFECTO["carry_oportunidad"], logica.CFG_DEFECTO)

    def test_oportunidad_valida(self):
        self.assertTrue(self.oportunidad()["ok"], self.oportunidad()["motivo"])

    def test_23_una_sola_pata_se_rechaza(self):
        r = self.oportunidad(perp={"existe": False, "libro": {"compras": [], "ventas": []}, "ts": T0})
        self.assertFalse(r["ok"])
        self.assertIn("dos patas", r["motivo"])

    def test_24_neta_negativa_se_rechaza(self):
        r = self.oportunidad(funding_h_pct=0.001)
        self.assertFalse(r["ok"])
        self.assertIn("adverso", r["motivo"])

    def test_datos_viejos_o_desfasados_se_rechazan(self):
        r = self.oportunidad(spot={"existe": True, "comprable": True, "ts": T0 - 3600,
                                   "libro": {"compras": [(99.9, 100.0)], "ventas": [(100.0, 100.0)]}})
        self.assertFalse(r["ok"])
        self.assertIn("antigüedad", r["motivo"])

    def test_22b_carry_con_ciclos_suficientes_solo_gana_la_etiqueta(self):
        cat = [p for p in liga.catalogo(self.cfg, {}, (), carpeta=self.d) if p["id"] == "carry_cubierto"]
        lg = self.nueva()
        lg.registrar(cat, T0)
        h = self.estado(lg, "carry_cubierto")["huella"]
        cer = [{"huella": h, "ts": T0 + 3600 + i * 1.2 * DIA, "pnl_neto_usd": 0.8, "funding_cobrado_usd": 1.0,
                "comisiones_usd": 0.2, "funding_previsto_usd": 1.1, "horas": 24} for i in range(32)]
        lg.evaluar(fuentes([], carry={"cerradas": cer}), T0 + 40 * DIA)
        v = self.estado(lg, "carry_cubierto")
        self.assertEqual(v["estado"], ee.SIMULADO_CONFIRMATORIO, v["ultima_evaluacion"]["faltan"])
        self.assertEqual(lg.estados_operativos(), {})
        otra = [dict(x, huella="otra") for x in cer]                    # cierres de otra versión: no cuentan
        lg2 = liga.Liga(os.path.join(self.d, "x"), self.cfg, reloj=lambda: T0)
        lg2.registrar(cat, T0)
        lg2.evaluar(fuentes([], carry={"cerradas": otra}), T0 + 40 * DIA)
        self.assertEqual(self.estado(lg2, "carry_cubierto")["ultima_evaluacion"]["metricas"]["n_cerradas"], 0)

    def test_22_carry_usa_su_puerta_por_ciclos(self):
        cat = [p for p in liga.catalogo(self.cfg, {}, (), carpeta=self.d) if p["id"] == "carry_cubierto"]
        lg = self.nueva()
        lg.registrar(cat, T0)
        lg.evaluar(fuentes([], carry={"cerradas": []}), T0 + DIA)
        v = self.estado(lg, "carry_cubierto")
        ids = {c["id"] for c in v["ultima_evaluacion"]["condiciones"]}
        self.assertIn("ciclos", ids)
        self.assertNotIn("muestra", ids)                                 # no usa las 60 operaciones direccionales
        self.assertEqual(v["estado"], ee.SIMULADO_EXPERIMENTAL)
        self.assertEqual(lg.estados_operativos(), {})


# ------------------------------------------------------------------ 32-35 y migración
class Informe(Base):
    def test_32_la_tabla_explica_cada_condicion(self):
        lg = self.preparar()
        lg.evaluar(fuentes(serie(lg.version_activa("ruptura_4h"), n=20)), T0 + 30 * DIA)
        fila = lg.tabla()["filas"][0]
        self.assertTrue(fila["condiciones"])
        for c in fila["condiciones"]:
            self.assertTrue({"condicion", "umbral", "observado", "cumple", "obligatoria"} <= set(c))
        self.assertTrue(fila["criterios_pendientes"])
        self.assertIn("ordenar no es promocionar", lg.tabla()["nota"])

    def test_33_34_reconstruccion_offline_y_determinista(self):
        lg = self.preparar()
        regs = serie(lg.version_activa("ruptura_4h"), n=40)
        lg.evaluar(fuentes(regs), T0 + 60 * DIA)
        vivo = self.estado(lg)["ultima_evaluacion"]["metricas"]
        a = liga.informe_offline(self.d, self.cfg, ahora=T0 + 60 * DIA, fuentes=fuentes(regs))
        b = liga.informe_offline(self.d, self.cfg, ahora=T0 + 60 * DIA, fuentes=fuentes(regs))
        fa = [f for f in a["filas"] if f["id"] == "ruptura_4h"][0]["metricas"]
        self.assertEqual(a, b)
        for k in ("n_cerradas", "r_neto_medio", "ic_r_neto", "caida_max_r", "n_efectivo", "costes_r"):
            self.assertEqual(fa[k], vivo[k], k)

    def test_35_dsr_con_el_numero_real_de_variantes(self):
        regs = serie("v", n=90)
        props = [lm.desde_sombra(r) for r in regs]
        uno = lm.metricas(props, T0 + 95 * DIA, n_variantes=1)
        mil = lm.metricas(props, T0 + 95 * DIA, n_variantes=1000)
        self.assertGreater(uno["dsr"], mil["dsr"])
        p = lp.DEFECTO["politica"]["familias"]["direccional"]["puertas"]["SIMULADO_PROBATORIO"]
        c1 = {c["id"]: c for c in lm.condiciones(uno, p)}["dsr"]
        c2 = {c["id"]: c for c in lm.condiciones(mil, p)}["dsr"]
        self.assertFalse(c1["obligatoria"])              # una sola variante: no procede
        self.assertTrue(c2["obligatoria"])               # 1000 variantes: el DSR es obligatorio

    def test_migracion_no_destructiva_y_nada_nace_promovido(self):
        ruta = os.path.join(self.d, "aprendizaje.json")
        viejos = [{k: v for k, v in r.items() if k not in ("liga", "liga_costes")}
                  for r in serie("x", n=200, patron=[1.5, 0.9])]                # historia muy positiva y sin versión
        with open(ruta, "w", encoding="utf-8") as fh:
            json.dump({"registros": viejos}, fh)
        antes = leer_bytes(ruta)
        defs = {"ruptura_4h": {"clave": "ruptura_4h", "modulo": "ruptura", "intervalo": "4h", "version": "1",
                               "params": {"n": 20}, "salida": {}, "barras_max": 10, "duracion_min": 2400}}
        lg = self.nueva()
        lg.registrar(liga.catalogo(self.cfg, defs, {"ruptura_4h"}, carpeta=self.d), T0)
        lg.evaluar(fuentes(viejos), T0 + 200 * DIA)
        for pid, reg in lg.estado["participantes"].items():
            v = reg["versiones"][reg["version_activa"]]
            self.assertNotIn(v["estado"], ee.NIVELES_SIMULADOS + (ee.SIMULADO_CONFIRMATORIO,), pid)
        self.assertEqual(self.estado(lg)["ultima_evaluacion"]["metricas"]["n_cerradas"], 0)
        self.assertEqual(leer_bytes(ruta), antes)               # nada se borra ni se reescribe


# ------------------------------------------------------------------ 27 y riesgo por nivel
class PanelYRiesgo(Base):
    def test_27_ningun_comando_del_panel_aprueba_testnet_ni_real(self):
        import panel
        for cmd in panel.COMANDOS + panel.COMANDOS_TALLER:
            for palabra in ("testnet", "real", "aprobar", "promocion", "promover", "liga", "wallet"):
                self.assertNotIn(palabra, cmd.lower(), cmd)

    def test_27b_la_vista_y_la_api_de_la_liga_solo_leen(self):
        import panel
        raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        js = leer_bytes(os.path.join(raiz, "panel_web", "assets", "js", "vistas", "liga.js")).decode("utf-8")
        self.assertNotIn("enviar(", js)                       # ningún comando desde la vista
        self.assertNotIn("innerHTML", js)
        fuente = leer_bytes(os.path.join(raiz, "panel.py")).decode("utf-8")
        post = fuente[fuente.index("def do_POST"):]
        self.assertNotIn("/api/liga", post)                   # solo GET
        self.assertTrue(callable(panel.datos_liga))

    def test_27c_el_panel_lee_la_politica_con_sus_valores_por_defecto(self):
        import panel
        from unittest import mock
        capturado = {}

        def falsa(raiz, cfg, ahora=None):
            capturado["cfg"] = cfg
            return {"filas": [], "eventos": []}
        with mock.patch.object(liga, "tabla_guardada", falsa):
            panel.datos_liga()
        pol = capturado["cfg"]["liga"]["politica"]
        self.assertEqual((pol["id"], pol["version"]), (lp.ID_POLITICA, lp.VERSION_POLITICA))
        self.assertTrue(capturado["cfg"]["liga"]["autopromocion"])

    def test_informe_determinista_sin_ia(self):
        import veredicto
        lg = self.preparar()
        lg.evaluar(fuentes(serie(lg.version_activa("ruptura_4h"))), T0 + 95 * DIA)
        t = lg.tabla(T0 + 95 * DIA)
        a, b = veredicto.informe_liga(t), veredicto.informe_liga(t)
        self.assertEqual(a, b)
        self.assertEqual([p["participante"] for p in a["promociones"]], ["ruptura_4h"])
        self.assertIn("no es una recomendación", a["nota"])
        fuente = leer_bytes(veredicto.__file__).decode("utf-8")
        inf = fuente[fuente.index("def informe_liga"):]
        self.assertNotIn("analista", inf)
        self.assertNotIn("groq", inf.lower())

    def test_riesgo_por_nivel_nunca_supera_los_topes(self):
        cfg = copy.deepcopy(self.cfg)
        cfg["liga"]["riesgo_niveles"]["SIMULADO_PROBATORIO"]["riesgo_por_operacion_pct"] = 5.0
        self.assertEqual(lp.limites_nivel(cfg, "SIMULADO_PROBATORIO")["riesgo_por_operacion_pct"], 0.25)
        errores = []
        lp.validar(cfg["liga"], errores)
        self.assertTrue(any("supera el tope" in e for e in errores))

    def test_validacion_cruzada(self):
        for mutar, texto in (
                (lambda l: l["riesgo_niveles"]["SIMULADO_CONFIRMATORIO"].update(riesgo_por_operacion_pct=0.1),
                 "no puede ser menor"),
                (lambda l: l["politica"]["familias"]["direccional"]["puertas"]["SIMULADO_PROBATORIO"].update(min_ops=0),
                 "entero positivo"),
                (lambda l: l.update(nivel_confianza=1.2), "nivel_confianza"),
                (lambda l: l["politica"]["familias"]["carry"]["puertas"]["SIMULADO_CONFIRMATORIO"].pop("min_ciclos"),
                 "propia política"),
                (lambda l: l.update(piloto_real={"riesgo_por_operacion_pct": 3}), "no puede tocar"),
                (lambda l: l["politica"]["familias"]["agresiva"]["puertas"].update(SIMULADO_APROBADO={}),
                 "independiente")):
            lgc = copy.deepcopy(lp.DEFECTO)
            mutar(lgc)
            errores = []
            lp.validar(lgc, errores)
            self.assertTrue(any(texto in e for e in errores), (texto, errores))
        errores = []
        lp.validar(copy.deepcopy(lp.DEFECTO), errores)
        self.assertEqual(errores, [])

    def test_limites_del_nivel_en_el_bot(self):
        import bot
        ns = types.SimpleNamespace(c=self.cfg, estado={"posiciones": {}})
        self.assertEqual(bot.Bot._limites_liga(ns, "ruptura_4h", ee.SIMULADO_PROBATORIO, 200.0), [])
        ns.estado["posiciones"]["BTC"] = {"moneda": "BTC", "estrategia": "ruptura_4h", "riesgo_usd": 0.5,
                                          "nivel_liga": ee.SIMULADO_PROBATORIO}
        self.assertIn("ya tiene", bot.Bot._limites_liga(ns, "ruptura_4h", ee.SIMULADO_PROBATORIO, 200.0)[0])
        # Agregado del nivel: 0,5 % de 200 = 1 $; con 0,6 $ abiertos de otra probatoria + 0,5 $ nueva no cabe.
        ns.estado["posiciones"]["BTC"] = {"moneda": "BTC", "estrategia": "otra", "riesgo_usd": 0.6,
                                          "nivel_liga": ee.SIMULADO_PROBATORIO}
        self.assertIn("agregado", bot.Bot._limites_liga(ns, "ruptura_4h", ee.SIMULADO_PROBATORIO, 200.0)[0])

    def test_niveles_simulados_solo_en_simulado(self):
        cfg = {"estados_estrategia": {"por_defecto": "SOMBRA", "estrategias": {}}}
        for nivel in ee.NIVELES_SIMULADOS:
            self.assertTrue(ee.puede_operar(ee.estado_efectivo(cfg, "x_4h", "simulado", liga={"x_4h": nivel}),
                                            "simulado"))
            self.assertFalse(ee.puede_operar(ee.estado_efectivo(cfg, "x_4h", "real", liga={"x_4h": nivel}), "real"))


if __name__ == "__main__":
    unittest.main()
