"""2A (auditor 2): reinicios en cada fase del ciclo de una operación, con la cuenta simulada y sin red.

Uso (SIEMPRE sobre una COPIA privada del repositorio; todo se escribe en carpetas temporales):
    python 2A_reinicios.py <ruta_copia_repo>

Cada escenario abre una operación con Gestor + Ejecutor + CuentaPapel (MercadoFalso de las pruebas) y «mata» el
proceso en un punto concreto lanzando una BaseException (el código del bot solo captura Exception, así que se propaga
como un corte). El «disco» es lo último que el gestor guardó con su callback guardar() (como bot.guardar_estado).
Después se arranca un Gestor NUEVO con ese estado, papel.json y el ledger tal como quedaron, y se concilia 3 veces.
"""
import copy
import json
import os
import shutil
import sys
import tempfile

REPO = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
sys.path.insert(0, REPO)
os.chdir(REPO)

import tests  # noqa: E402,F401  (corta la red)
from ejecucion import Ejecutor  # noqa: E402
from gestor import Gestor  # noqa: E402
from ledger import Ledger, nuevo_trade_id  # noqa: E402
from papel import CuentaPapel, InfoConPapel  # noqa: E402
from tests.comunes import LOG, MercadoFalso, config, mover  # noqa: E402


class Corte(BaseException):
    """Simula que el proceso muere en ese instante."""


class Mundo:
    def __init__(self, carpeta, entrada_limite=False, piramide=False):
        self.carpeta = carpeta
        cambios = {"ordenes__entrada_limite": entrada_limite}
        if piramide:
            cambios["piramide__activa"] = True
        self.c = config(**cambios)
        self.m = MercadoFalso()
        self.disco = None
        self.alertas = []
        self.arrancar(estado={"posiciones": {}})

    def guardar(self):
        self.disco = json.dumps(self.estado)

    def arrancar(self, estado):
        self.papel = CuentaPapel(self.m, os.path.join(self.carpeta, "papel.json"), 1000.0, 0.00015, 0.00045, LOG)
        self.info = InfoConPapel(self.m, self.papel, "simulado")
        self.ledger = Ledger(os.path.join(self.carpeta, "registro"))
        self.estado = estado
        ej = Ejecutor(self.papel, self.info, "simulado", self.ledger, "simulado", LOG, self.c["ordenes"],
                      esperar=lambda s: None)
        meta = {a["name"]: a for a in self.m.meta()["universe"]}
        self.g = Gestor(self.c, ej, self.info, "simulado", self.ledger, self.estado, meta, LOG, "simulado",
                        lambda t, s="info", tid=None: self.alertas.append((s, t)), self.guardar, None,
                        esperar=lambda s: None)

    def reiniciar(self):
        estado = json.loads(self.disco) if self.disco else {"posiciones": {}}
        self.alertas = []
        self.arrancar(estado)

    def cortar_en(self, predicado, cuando):
        """cuando: 'antes' (la orden no llega) o 'despues' (llega, se ejecuta y el proceso muere sin respuesta)."""
        original = self.papel.order

        def orden(name, is_buy, sz, px, tipo, reduce_only=False, cloid=None, builder=None):
            if predicado(name, is_buy, sz, px, tipo, reduce_only):
                if cuando == "antes":
                    raise Corte("corte antes de enviar")
                original(name, is_buy, sz, px, tipo, reduce_only, cloid)
                raise Corte("corte después de enviar, sin respuesta")
            return original(name, is_buy, sz, px, tipo, reduce_only, cloid)
        self.papel.order = orden

    def plan(self, moneda="ETH", tam=0.05):
        return {"trade_id": nuevo_trade_id(), "moneda": moneda, "lado": "L", "tam": tam, "apalancamiento": 2,
                "sl_pct": 2.0, "salida": dict(self.c["salida"]), "duracion_min": 600, "estrategia": "prueba_1h",
                "version": "1", "precio_ref": self.m.precios[moneda], "riesgo_usd": 4.0, "motivo": "auditoria"}

    def foto(self, moneda="ETH"):
        p = self.papel.d["posiciones"].get(moneda)
        ords = [o for o in self.papel.d["ordenes"] if o["coin"] == moneda]
        op = self.estado["posiciones"].get(moneda)
        evs, problemas = self.ledger.leer()
        return {
            "posicion": round(p["sz"], 6) if p and "sz" in p else (p if p is None else {k: p[k] for k in list(p)[:4]}),
            "stops": [round(o["sz"], 6) for o in ords if o["tipo"] == "stop"],
            "ordenes_abiertas": [(o["tipo"], o.get("tif"), round(o["sz"], 6), o.get("reduce_only")) for o in ords],
            "op": None if op is None else {"estado": op.get("estado"), "tam": op.get("tam"), "sl": op.get("sl"),
                                            "stop_cloid": bool(op.get("stop_cloid"))},
            "congelados": dict(self.g.ej.congelados), "sin_stop": dict(self.g.sin_stop),
            "cierres_ledger": sum(1 for e in evs if e.get("tipo") == "cierre"),
            "causas_cierre": [e.get("causa") for e in evs if e.get("tipo") == "cierre"],
            "lineas_ilegibles_ledger": len(problemas),
            "avisos": [t[:140] for _, t in self.alertas][-4:],
        }

    def conciliar(self, n=3):
        for _ in range(n):
            self.papel.procesar()
            self.g.conciliar(self.m.precios)


def correr(nombre, fn):
    carpeta = tempfile.mkdtemp(prefix="aud2a-reinicio-")
    try:
        return dict(escenario=nombre, **fn(carpeta))
    except Exception as e:  # noqa: BLE001
        import traceback
        return {"escenario": nombre, "excepcion": repr(e), "traza": traceback.format_exc()[-1500:]}
    finally:
        shutil.rmtree(carpeta, ignore_errors=True)


def es_entrada(n, b, sz, px, tipo, ro):
    return not ro and "limit" in tipo


def es_stop(n, b, sz, px, tipo, ro):
    return "trigger" in tipo


def es_cierre(n, b, sz, px, tipo, ro):
    return ro and (tipo.get("limit") or {}).get("tif") == "Ioc"


def r1_antes_de_enviar(carpeta):
    w = Mundo(carpeta)
    w.cortar_en(es_entrada, "antes")
    try:
        w.g.abrir(w.plan())
    except Corte:
        pass
    antes = {"disco_op": json.loads(w.disco)["posiciones"].get("ETH", {}).get("estado")}
    w.reiniciar()
    w.conciliar()
    return {"al_cortar": antes, "tras_reinicio": w.foto()}


def r2_enviada_sin_respuesta(carpeta, entrada_limite=False):
    w = Mundo(carpeta, entrada_limite=entrada_limite)
    w.cortar_en(es_entrada, "despues")
    try:
        w.g.abrir(w.plan())
    except Corte:
        pass
    antes = {"disco_op": json.loads(w.disco)["posiciones"].get("ETH", {}).get("estado"), "cuenta": w.foto()["posicion"],
             "ordenes": w.foto()["ordenes_abiertas"]}
    w.reiniciar()
    w.conciliar()
    return {"al_cortar": antes, "tras_reinicio": w.foto()}


def r2b_alo_en_reposo(carpeta):
    return r2_enviada_sin_respuesta(carpeta, entrada_limite=True)


def r3_llena_sin_stop(carpeta):
    w = Mundo(carpeta)
    w.cortar_en(es_stop, "antes")
    try:
        w.g.abrir(w.plan())
    except Corte:
        pass
    antes = {"disco_op": json.loads(w.disco)["posiciones"].get("ETH", {}).get("estado"), "cuenta": w.foto()["posicion"],
             "stops": w.foto()["stops"]}
    w.reiniciar()
    w.conciliar()
    return {"al_cortar": antes, "tras_reinicio": w.foto()}


def r4_stop_puesto_sin_guardar(carpeta):
    w = Mundo(carpeta)
    w.cortar_en(es_stop, "despues")
    try:
        w.g.abrir(w.plan())
    except Corte:
        pass
    d = json.loads(w.disco)["posiciones"].get("ETH", {})
    antes = {"disco_op": d.get("estado"), "disco_stop_cloid": bool(d.get("stop_cloid")), "stops": w.foto()["stops"]}
    w.reiniciar()
    w.conciliar()
    return {"al_cortar": antes, "tras_reinicio": w.foto()}


def r5_ampliacion(carpeta):
    w = Mundo(carpeta, piramide=True)
    op = w.g.abrir(w.plan())
    w.guardar()
    # Se simula el corte justo después de que la IOC de ampliación se ejecute (antes de que el gestor la anote).
    w.papel.order("ETH", True, 0.025, w.m.precios["ETH"] * 1.01, {"limit": {"tif": "Ioc"}}, False,
                  None)
    antes = {"op_tam_disco": json.loads(w.disco)["posiciones"]["ETH"]["tam"], "cuenta": w.foto()["posicion"],
             "stops": w.foto()["stops"]}
    w.reiniciar()
    w.conciliar()
    return {"nota": "la orden de ampliación se ejecuta sin cloid del ledger (como si se hubiera cortado antes de anotar)",
            "al_cortar": antes, "tras_reinicio": w.foto()}


def r5b_ampliacion_real(carpeta):
    """Igual, pero con la ampliación de verdad (Gestor.ampliar) y el corte tras ejecutarse la IOC."""
    w = Mundo(carpeta, piramide=True)
    op = w.g.abrir(w.plan())
    op["en_breakeven"] = True
    w.guardar()
    w.cortar_en(lambda n, b, sz, px, tipo, ro: not ro and (tipo.get("limit") or {}).get("tif") == "Ioc", "despues")
    mover(w.papel, w.m, "ETH", w.m.precios["ETH"] * 1.03)
    out = {}
    try:
        out["ampliable"] = w.g.ampliable(op, w.m.precios["ETH"]) if hasattr(w.g, "ampliable") else None
        if hasattr(w.g, "ampliar"):
            import inspect
            out["firma_ampliar"] = str(inspect.signature(w.g.ampliar))
    except Corte:
        pass
    return out


def r6_cierre(carpeta):
    w = Mundo(carpeta)
    op = w.g.abrir(w.plan())
    w.guardar()
    w.cortar_en(es_cierre, "despues")
    try:
        w.g.cerrar(op, "tiempo máximo (prueba)")
    except Corte:
        pass
    antes = {"disco_op": json.loads(w.disco)["posiciones"].get("ETH", {}).get("estado"), "cuenta": w.foto()["posicion"],
             "ordenes": w.foto()["ordenes_abiertas"]}
    w.reiniciar()
    w.conciliar()
    return {"al_cortar": antes, "tras_reinicio": w.foto()}


def r6b_dentro_de_procesar_cierre(carpeta):
    """Corte justo después de escribir el evento «cierre» en el ledger y antes de quitar la operación del estado."""
    w = Mundo(carpeta)
    op = w.g.abrir(w.plan())
    w.guardar()
    llamadas = {"al_cerrar": 0}
    reg = w.ledger.registrar

    def registrar(tipo, *a, **k):
        r = reg(tipo, *a, **k)
        if tipo == "cierre":
            raise Corte("corte tras escribir el cierre")
        return r
    w.ledger.registrar = registrar
    try:
        w.g.cerrar(op, "tiempo máximo (prueba)")
    except Corte:
        pass
    antes = {"disco_op": json.loads(w.disco)["posiciones"].get("ETH", {}).get("estado"),
             "cierre_en_curso_en_disco": json.loads(w.disco)["posiciones"].get("ETH", {}).get("cierre_en_curso")}
    w.reiniciar()
    w.g.al_cerrar = lambda op, res: llamadas.__setitem__("al_cerrar", llamadas["al_cerrar"] + 1)
    w.conciliar()
    f = w.foto()
    return {"al_cortar": antes, "tras_reinicio": f, "al_cerrar_tras_reinicio": llamadas["al_cerrar"],
            "nota": "al_cerrar (evidencia/memoria/rachas en el bot) se vuelve a llamar aunque el cierre ya estuviera en el ledger"}


def r7_estado_json(carpeta):
    import bot
    out = {}
    ruta = os.path.join(carpeta, "estado.json")
    bueno = {"posiciones": {"ETH": {"trade_id": "t1", "estado": "abierta"}}, "modo": "simulado"}
    # a) cortado con .bak válido
    bot.guardar_estado_json(ruta, bueno)
    bot.guardar_estado_json(ruta, dict(bueno, n=2))            # deja .bak = versión anterior
    with open(ruta, "r+", encoding="utf-8") as fh:
        txt = fh.read()
        fh.seek(0); fh.truncate(); fh.write(txt[:-1])            # quita la llave final (como el estado.json del repo)
    e = bot.cargar_estado_seguro(ruta)
    out["a_cortado_con_bak"] = {"recupera": e.get("posiciones", {}).get("ETH", {}).get("trade_id"),
                                "n": e.get("n"), "nota": ".bak es la versión ANTERIOR (sin n=2)"}
    # b) vacío con .bak
    bot.guardar_estado_json(ruta, dict(bueno, n=3))
    open(ruta, "w").close()
    e = bot.cargar_estado_seguro(ruta)
    out["b_vacio_con_bak"] = {"recupera": e.get("posiciones", {}).get("ETH", {}).get("trade_id"), "n": e.get("n")}
    # c) cortado sin .bak -> EstadoDanado; d) segundo arranque (relanzar a mano)
    for f in os.listdir(carpeta):
        if f.startswith("estado.json"):
            os.remove(os.path.join(carpeta, f))
    with open(ruta, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(bueno, indent=2)[:-1])
    try:
        bot.cargar_estado_seguro(ruta)
        out["c_cortado_sin_bak"] = "arranca (inesperado)"
    except bot.EstadoDanado as ex:
        out["c_cortado_sin_bak"] = "EstadoDanado (no arranca): " + str(ex)[:120]
    try:
        e = bot.cargar_estado_seguro(ruta)
        out["d_segundo_arranque"] = {"arranca": True, "posiciones": e.get("posiciones"),
                                     "archivos": sorted(os.listdir(carpeta))}
    except bot.EstadoDanado as ex:
        out["d_segundo_arranque"] = "EstadoDanado: " + str(ex)[:120]
    # e) el estado.json del repositorio (snapshot 02/12)
    try:
        with open(os.path.join(REPO, "estado.json"), encoding="utf-8") as fh:
            json.load(fh)
        out["e_estado_json_del_repo"] = "válido"
    except ValueError as ex:
        out["e_estado_json_del_repo"] = f"INVÁLIDO: {ex}"
    return out


def r8_papel_json(carpeta):
    out = {}
    ruta = os.path.join(carpeta, "papel.json")
    m = MercadoFalso()
    CuentaPapel(m, ruta, 1000.0, 0.00015, 0.00045, LOG)
    for nombre, contenido in (("cortado", None), ("vacio", "")):
        with open(ruta, encoding="utf-8") as fh:
            txt = fh.read()
        with open(ruta, "w", encoding="utf-8") as fh:
            fh.write(txt[: len(txt) // 2] if contenido is None else contenido)
        try:
            CuentaPapel(m, ruta, 1000.0, 0.00015, 0.00045, LOG)
            out[nombre] = "carga (inesperado)"
        except Exception as ex:  # noqa: BLE001
            out[nombre] = f"{type(ex).__name__}: el bot no arranca (crear_cliente lanza; el lanzador reintenta cada 30 s)"
        CuentaPapel(m, ruta + ".nuevo", 1000.0, 0.00015, 0.00045, LOG)
        shutil.copy(ruta + ".nuevo", ruta)
    return out


def r9_ledger_linea_cortada(carpeta):
    led = Ledger(os.path.join(carpeta, "registro"))
    led.registrar("alerta", None, "simulado", mensaje="uno")
    with open(led.ruta, "a", encoding="utf-8") as fh:
        fh.write('{"v":2,"id":"cortado","ts":"2026-12-01T00:00:00.000Z","tipo":"fill","trade_id":"t')   # corte a mitad
    ev = led.registrar("fill", "t-buena", "simulado", moneda="ETH", rol="entrada", fill_id="f1", sz=1.0, px=10.0)
    evs, problemas = led.leer()
    return {"evento_nuevo_escrito": ev.get("id"), "eventos_legibles": [e.get("id") for e in evs],
            "nuevo_se_lee": any(e.get("id") == ev.get("id") for e in evs), "problemas": problemas}


def r10_ledger_rotacion_permiso(carpeta):
    import ledger as L
    led = Ledger(os.path.join(carpeta, "registro"))
    led.registrar("alerta", None, "simulado", mensaje="uno")
    original = os.replace
    limite = getattr(L, "TAM_MAX_BYTES", None)
    nombres = [n for n in dir(L) if "MAX" in n.upper() or "ROTA" in n.upper()]
    for n in nombres:
        if isinstance(getattr(L, n), (int, float)):
            setattr(L, n, 10)
    for n in dir(led):
        if ("max" in n.lower() or "rota" in n.lower()) and isinstance(getattr(led, n), (int, float)):
            setattr(led, n, 10)

    def replace(a, b):
        raise PermissionError(13, "Acceso denegado (simulado: el panel tiene el ledger abierto)")
    os.replace = replace
    try:
        led.registrar("orden_estado", "t1", "simulado", moneda="ETH", rol="stop", estado="abierta")
        r = "se registró sin excepción"
    except PermissionError as ex:
        r = f"PermissionError dentro de registrar(): {ex}"
    finally:
        os.replace = original
    evs, _ = led.leer()
    return {"constantes_tocadas": nombres, "resultado": r, "orden_estado_en_ledger": any(e.get("tipo") == "orden_estado" for e in evs)}


def r11_instancia(carpeta):
    import instancia
    out = {}
    try:
        a = instancia.BloqueoInstancia(carpeta, "0xabc")
        a.__enter__() if hasattr(a, "__enter__") else None
        try:
            b = instancia.BloqueoInstancia(carpeta, "0xabc")
            b.__enter__() if hasattr(b, "__enter__") else None
            out["segunda_instancia"] = "arranca (MAL)"
        except Exception as ex:  # noqa: BLE001
            out["segunda_instancia"] = f"{type(ex).__name__}: {str(ex)[:100]}"
    except Exception as ex:  # noqa: BLE001
        import inspect
        out["error"] = repr(ex)
        out["firma"] = str(inspect.signature(instancia.BloqueoInstancia))
    return out


if __name__ == "__main__":
    escenarios = [("R1_corte_antes_de_enviar_la_entrada", r1_antes_de_enviar),
                  ("R2_entrada_IOC_ejecutada_sin_respuesta", r2_enviada_sin_respuesta),
                  ("R2b_entrada_ALO_en_reposo_sin_respuesta", r2b_alo_en_reposo),
                  ("R3_llena_y_corte_antes_del_stop", r3_llena_sin_stop),
                  ("R4_stop_puesto_y_corte_antes_de_guardar", r4_stop_puesto_sin_guardar),
                  ("R5_ampliacion_ejecutada_sin_anotar", r5_ampliacion),
                  ("R5b_ampliacion_firma", r5b_ampliacion_real),
                  ("R6_cierre_IOC_ejecutada_sin_respuesta", r6_cierre),
                  ("R6b_corte_tras_escribir_el_cierre", r6b_dentro_de_procesar_cierre),
                  ("R7_estado_json_cortado_o_vacio", r7_estado_json),
                  ("R8_papel_json_cortado_o_vacio", r8_papel_json),
                  ("R9_ledger_con_ultima_linea_cortada", r9_ledger_linea_cortada),
                  ("R10_rotacion_del_ledger_con_PermissionError", r10_ledger_rotacion_permiso),
                  ("R11_dos_instancias", r11_instancia)]
    sel = sys.argv[2:] or [n for n, _ in escenarios]
    res = [correr(n, f) for n, f in escenarios if any(n.startswith(s) for s in sel)]
    print(json.dumps(res, ensure_ascii=False, indent=1, default=str))


def r5c_ampliacion_con_ampliar(carpeta):
    """Ampliación de verdad (Gestor.ampliar): corte justo después de ejecutarse la IOC de ampliación."""
    w = Mundo(carpeta, piramide=True)
    op = w.g.abrir(w.plan())
    w.guardar()
    w.cortar_en(lambda n, b, sz, px, tipo, ro: not ro and (tipo.get("limit") or {}).get("tif") == "Ioc", "despues")
    try:
        w.g.ampliar(op, 0.025, "auditoría")
    except Corte:
        pass
    antes = {"op_tam_disco": json.loads(w.disco)["posiciones"]["ETH"]["tam"], "cuenta": w.foto()["posicion"],
             "stops": w.foto()["stops"]}
    w.reiniciar()
    w.conciliar(n=5)
    f = w.foto()
    op2 = w.estado["posiciones"].get("ETH") or {}
    f["ampliacion_intentada_tras_reinicio"] = op2.get("ampliacion_intentada")
    f["stop_cubre"] = sum(f["stops"])
    return {"al_cortar": antes, "tras_reinicio_5_ciclos": f}


def r4b_congelacion_persistente(carpeta):
    """R4 + 10 ciclos más: ¿se levanta la congelación? ¿se mueve el stop con el precio a favor?"""
    w = Mundo(carpeta)
    w.c["salida"] = dict(w.c["salida"], breakeven_tras_r=1.0)
    w.cortar_en(es_stop, "despues")
    try:
        w.g.abrir(w.plan())
    except Corte:
        pass
    w.reiniciar()
    w.conciliar()
    op = w.estado["posiciones"]["ETH"]
    px0 = w.m.precios["ETH"]
    for i in range(10):
        mover(w.papel, w.m, "ETH", px0 * (1 + 0.005 * (i + 1)))
        w.papel.procesar()
        w.g.conciliar(w.m.precios)
        w.g.gestionar(op, w.m.precios["ETH"])
    f = w.foto()
    f["avance_r"] = round((w.m.precios["ETH"] - op["entrada"]) / op["r_dist"], 2)
    f["en_breakeven"] = op.get("en_breakeven")
    return {"tras_reinicio_y_10_ciclos": f}


if __name__ == "__main__" and len(sys.argv) > 2 and sys.argv[2] == "extra":
    print(json.dumps([correr("R5c_ampliacion_con_ampliar", r5c_ampliacion_con_ampliar),
                      correr("R4b_congelacion_persistente", r4b_congelacion_persistente)], ensure_ascii=False, indent=1, default=str))
