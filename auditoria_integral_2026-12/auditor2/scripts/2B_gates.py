"""Auditoría 2B: comprobación de los gates hacia testnet/real y de la puerta del panel a la configuración.

Uso (SIEMPRE sobre una copia privada del repositorio, nunca sobre la carpeta viva):
    nice python 2B_gates.py <copia_del_repo> <carpeta_temporal>

No usa red, no envía órdenes y no escribe fuera de <carpeta_temporal>. Imprime una línea por comprobación
(OK / FALLO / HALLAZGO) y un resumen JSON al final.
"""
import copy
import importlib
import itertools
import json
import os
import shutil
import sys

REPO, TMP = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, REPO)
os.chdir(REPO)
os.makedirs(TMP, exist_ok=True)

res = []


def anota(nombre, estado, detalle=""):
    res.append({"prueba": nombre, "estado": estado, "detalle": detalle})
    print(f"[{estado}] {nombre}" + (f" :: {detalle}" if detalle else ""))


ee = importlib.import_module("estados_estrategia")
promocion = importlib.import_module("promocion")
conf = importlib.import_module("configuracion")
cp = importlib.import_module("config_panel")
cerrojo = importlib.import_module("cerrojo_real")

# ---------------------------------------------------------------- 1. transiciones automáticas (liga)
aceptadas_prohibidas = []
for o, d in itertools.product(ee.ESTADOS, ee.ESTADOS):
    try:
        ee.transicion_automatica(o, d)
        if d in ee.PROHIBIDOS_AUTOMATICOS or "real" in ee.OPERA_EN.get(d, ()):
            aceptadas_prohibidas.append((o, d))
    except ee.TransicionIlegal:
        pass
anota("transicion_automatica nunca acepta testnet/real (todas las parejas de estados)",
      "OK" if not aceptadas_prohibidas else "FALLO", str(aceptadas_prohibidas or len(ee.ESTADOS) ** 2))

# doble barrera: aunque alguien añada PILOTO_REAL a la tabla, se rechaza
orig = copy.deepcopy(ee.TRANSICIONES_AUTOMATICAS)
try:
    ee.TRANSICIONES_AUTOMATICAS[ee.SOMBRA] = tuple(orig[ee.SOMBRA]) + (ee.PILOTO_REAL, ee.CANDIDATO_TESTNET)
    rechazos = 0
    for d in (ee.PILOTO_REAL, ee.CANDIDATO_TESTNET):
        try:
            ee.transicion_automatica(ee.SOMBRA, d)
        except ee.TransicionIlegal:
            rechazos += 1
    anota("doble barrera: tabla manipulada con SOMBRA->PILOTO_REAL/CANDIDATO_TESTNET", "OK" if rechazos == 2 else "FALLO",
          f"rechazadas {rechazos}/2")
finally:
    ee.TRANSICIONES_AUTOMATICAS.clear()
    ee.TRANSICIONES_AUTOMATICAS.update(orig)

# transición manual a PILOTO_REAL sin aprobación humana
try:
    ee.transicion(ee.CANDIDATO_TESTNET, ee.PILOTO_REAL, aprobacion_humana="True")
    anota("transicion manual exige aprobacion_humana is True (cadena 'True')", "FALLO", "aceptada")
except ee.TransicionIlegal:
    anota("transicion manual exige aprobacion_humana is True (cadena 'True')", "OK")

# ---------------------------------------------------------------- 2. estado_efectivo en real
cfg_base = {"estados_estrategia": {"por_defecto": "SOMBRA", "estrategias": {"x": "SIMULADO_VALIDACION"}}}
liga = {"x": ee.SIMULADO_APROBADO, "y": ee.SIMULADO_APROBADO}
casos = {}
for valor in (True, "True", 1, None, False, {"ok": True}):
    casos[repr(valor)] = [ee.estado_efectivo(cfg_base, k, "real", autorizada_real=valor, liga=liga) for k in ("x", "y")]
solo_true = all(v == [ee.SOMBRA, ee.SOMBRA] for k, v in casos.items() if k != "True") and casos["True"] == [ee.PILOTO_REAL] * 2
anota("estado_efectivo(real): solo autorizada_real is True da PILOTO_REAL; la liga no cuenta", "OK" if solo_true else "FALLO",
      json.dumps(casos))
for est in ("PILOTO_REAL", "CANDIDATO_TESTNET", "SIMULADO_APROBADO", "basura"):
    c = {"estados_estrategia": {"estrategias": {"x": est}}}
    anota(f"config.json con estado {est!r} cae a SOMBRA", "OK" if ee.estado_configurado(c, "x") == ee.SOMBRA else "FALLO",
          ee.estado_configurado(c, "x"))
anota("archivada no se reactiva desde config", "OK" if ee.estado_configurado(
    {"estados_estrategia": {"estrategias": {"momentum_4h": "SIMULADO_VALIDACION"}}}, "momentum_4h") == ee.RECHAZADO else "FALLO")
anota("puede_operar(SIMULADO_APROBADO, real) es False", "OK" if not ee.puede_operar(ee.SIMULADO_APROBADO, "real") else "FALLO")

# ---------------------------------------------------------------- 3. registro de promociones
ruta_reg = os.path.join(TMP, "promociones.json")
if os.path.exists(ruta_reg):
    os.remove(ruta_reg)
reg = promocion.Registro(ruta_reg)
h = "a" * promocion.LARGO_HUELLA if hasattr(promocion, "LARGO_HUELLA") else "a" * 20
for etapa in ("real_habilitado",):
    try:
        reg.aprobar("ruptura_4h", etapa, "auditor", h)
        anota("aprobar real_habilitado sin pasar por apta_revision", "FALLO", "aceptado")
    except ValueError as e:
        anota("aprobar real_habilitado sin pasar por apta_revision", "OK", str(e)[:90])
try:
    reg.aprobar("carry", "laboratorio", "auditor", h)
    anota("aprobar carry", "FALLO", "aceptado")
except ValueError:
    anota("aprobar carry (cualquier etapa) se rechaza", "OK")
try:
    reg.aprobar("ruptura_4h", "laboratorio", "  ", h)
    anota("aprobar sin --por", "FALLO", "aceptado")
except ValueError:
    anota("aprobar sin --por se rechaza", "OK")
anota("autorizada_real('carry') siempre False", "OK" if reg.autorizada_real("carry", h) is False else "FALLO")
for mala in (None, "", "x", "Z" * 20, h + "0"):
    anota(f"autorizada_real con huella mal formada {mala!r}", "OK" if not reg.autorizada_real("ruptura_4h", mala) else "FALLO")
# registro corrupto
with open(ruta_reg, "w", encoding="utf-8") as fh:
    fh.write("{roto")
reg2 = promocion.Registro(ruta_reg)
anota("promociones.json ilegible: nada autorizado (falla cerrado)", "OK" if reg2.corrupto and not reg2.autorizada_real("x", h) else "FALLO",
      str(reg2.corrupto)[:80])
# registro manipulado a mano: etapa real_habilitado con la huella actual escrita a mano
with open(ruta_reg, "w", encoding="utf-8") as fh:
    json.dump({"version": promocion.VERSION_REGISTRO, "estrategias": {"ruptura_4h": {
        "etapa": "real_habilitado", "huella": h, "historial": [], "evidencia": []}}}, fh)
reg3 = promocion.Registro(ruta_reg)
try:
    manip = reg3.autorizada_real("ruptura_4h", h)
except Exception as e:  # noqa: BLE001
    manip = f"excepción {type(e).__name__}"
anota("promociones.json editado a mano con real_habilitado + huella actual", "INFO",
      f"autorizada_real = {manip} (el registro no lleva firma: la barrera real es cerrojo_real + confirmación local)")

# ---------------------------------------------------------------- 4. cerrojo del modo real
try:
    cerrojo.comprobar_arranque("real")
    anota("cerrojo_real bloquea el arranque en real", "FALLO", "no bloquea")
except cerrojo.RealBloqueado:
    anota("cerrojo_real bloquea el arranque en real", "OK", f"INVESTIGACION={cerrojo.INVESTIGACION}")
ok, motivo = cerrojo.confirmacion_valida({"riesgo": {}}, TMP)
anota("confirmación local del piloto ausente => no válida", "OK" if not ok else "FALLO", motivo)
env = {"HL_API_WALLET_KEY": "x", "HL_DIRECCION_CUENTA": "y", "MI_PRIVATE_KEY": "z", "GROQ_API_KEY": "g", "PATH": "/bin"}
limpio = cerrojo.entorno_investigador(env)
anota("entorno_investigador quita HL_* y *PRIVATE*", "OK" if set(limpio) == {"GROQ_API_KEY", "PATH"} else "FALLO",
      f"quedan {sorted(limpio)} (GROQ_API_KEY no es de Hyperliquid y se conserva)")

# ---------------------------------------------------------------- 5. panel -> config.json
cfg_real = json.load(open(os.path.join(REPO, "config.json"), encoding="utf-8"))
cfg_val = conf.validar(copy.deepcopy(conf.migrar(copy.deepcopy(cfg_real))[0]), entorno={})
for ruta, valor in (("modo", "real"), ("real.habilitado", True), ("piloto_real.riesgo_por_operacion_pct", 3),
                    ("estados_estrategia.estrategias.ruptura_4h", "PILOTO_REAL"), ("panel.tunel_sin_clave", True),
                    ("red", "testnet"), ("comisiones.taker_pct", 0)):
    try:
        cp.aplicar_cambios(cfg_val, {ruta: valor})
        anota(f"panel no puede cambiar {ruta}", "FALLO", "aceptado")
    except cp.ErrorCambio as e:
        anota(f"panel no puede cambiar {ruta}", "OK", str(e.args[0])[:70])

# lo que el panel SÍ puede cambiar y sube el riesgo (lista blanca): solo informativo
sube = [c["ruta"] for c in cp.campos() if c.get("riesgo")]
anota("campos de la lista blanca marcados como de riesgo", "INFO", f"{len(sube)}: {sube[:12]}…")

# restaurar: una copia que difiere en claves FUERA de la lista blanca (y no prohibidas) se restaura sin listarlas
carpeta = os.path.join(TMP, "carpeta_cfg")
shutil.rmtree(carpeta, ignore_errors=True)
os.makedirs(os.path.join(carpeta, cp.DIR_COPIAS))
actual = copy.deepcopy(cfg_real)
copia = copy.deepcopy(cfg_real)
blancas = {c["ruta"] for c in cp.campos()}
cambiadas = []


def poner(d, ruta, v):
    partes = ruta.split(".")
    for p in partes[:-1]:
        d = d.setdefault(p, {})
    d[partes[-1]] = v


for ruta, v in (("ordenes.tolerancia_stop_pct", 2.0), ("piramide.activa", not (cfg_real.get("piramide") or {}).get("activa", False)),
                ("simulado.solo_mercados_piloto", not (cfg_real.get("simulado") or {}).get("solo_mercados_piloto", False)),
                ("filtros_entrada.regimen_btc.activo", not ((cfg_real.get("filtros_entrada") or {}).get("regimen_btc") or {}).get("activo", True))):
    if ruta not in blancas:
        poner(copia, ruta, v)
        cambiadas.append(ruta)
with open(os.path.join(carpeta, "config.json"), "w", encoding="utf-8") as fh:
    json.dump(actual, fh)
nombre = "config-20261201T000000Z.json"
with open(os.path.join(carpeta, cp.DIR_COPIAS, nombre), "w", encoding="utf-8") as fh:
    json.dump(copia, fh)
try:
    _, lista = cp.restaurar(carpeta, nombre, "auditoria", entorno={})
    final = json.load(open(os.path.join(carpeta, "config.json"), encoding="utf-8"))

    def leer(d, ruta):
        for p in ruta.split("."):
            d = (d or {}).get(p) if isinstance(d, dict) else None
        return d
    aplicadas = [r for r in cambiadas if leer(final, r) == leer(copia, r) and leer(actual, r) != leer(copia, r)]
    listadas = [x["ruta"] for x in lista]
    estado = "HALLAZGO" if aplicadas and not set(aplicadas) & set(listadas) else "OK"
    anota("restaurar aplica claves fuera de la lista blanca sin enseñarlas", estado,
          f"cambiadas en la copia={cambiadas}; aplicadas={aplicadas}; listadas al usuario={listadas}")
except cp.ErrorCambio as e:
    anota("restaurar aplica claves fuera de la lista blanca sin enseñarlas", "OK", f"rechazado: {e.args[0]}")

# restaurar con una copia inválida: ¿el mensaje de error se lee bien?
copia_mala = copy.deepcopy(cfg_real)
poner(copia_mala, "ordenes.tolerancia_stop_pct", 0.5)
nombre2 = "config-20261201T000001Z.json"
with open(os.path.join(carpeta, "config.json"), "w", encoding="utf-8") as fh:
    json.dump(actual, fh)
with open(os.path.join(carpeta, cp.DIR_COPIAS, nombre2), "w", encoding="utf-8") as fh:
    json.dump(copia_mala, fh)
try:
    cp.restaurar(carpeta, nombre2, "auditoria", entorno={})
    anota("restaurar copia inválida", "FALLO", "aceptada")
except cp.ErrorCambio as e:
    msg = str(e.args[0])
    roto = "; o; n; f; i" in msg or msg.count("; ") > 20
    anota("restaurar copia inválida: mensaje de error legible", "HALLAZGO" if roto else "OK", msg[:160].replace("\n", " "))

# ---------------------------------------------------------------- 6. huella: claves decisivas ocultas
sin_efecto = set(promocion.CONFIG_SIN_EFECTO)


def recorrer(d, pref=""):
    for k, v in (d or {}).items():
        ruta = f"{pref}{k}"
        yield ruta, k, v
        if isinstance(v, dict):
            yield from recorrer(v, ruta + ".")


enmascaradas = []
for fuente, d in (("DEFECTOS", conf.DEFECTOS), ("config.json", cfg_real)):
    for ruta, k, v in recorrer(d):
        top = ruta.split(".")[0]
        if top in sin_efecto or ".".join(ruta.split(".")[:2]) in sin_efecto:
            continue
        if conf.es_sensible(k):
            enmascaradas.append(f"{fuente}:{ruta}")
anota("claves que entran en la huella pero sin_secretos sustituye por *** (su valor no cuenta)",
      "HALLAZGO" if enmascaradas else "OK", str(sorted(set(enmascaradas))))

# la huella cambia si cambia un valor decisivo y no si cambia lo «sin efecto»
try:
    cfg_h = copy.deepcopy(cfg_val)
    d1 = promocion.config_decisiva(cfg_h)
    cfg_h2 = copy.deepcopy(cfg_h)
    cfg_h2["riesgo"]["riesgo_por_operacion_pct"] = cfg_h2["riesgo"].get("riesgo_por_operacion_pct", 1) + 0.5
    d2 = promocion.config_decisiva(cfg_h2)
    cfg_h3 = copy.deepcopy(cfg_h)
    cfg_h3.setdefault("feed", {})["dias_retencion"] = 999
    d3 = promocion.config_decisiva(cfg_h3)
    anota("config_decisiva cambia con riesgo y no con feed", "OK" if d1 != d2 and d1 == d3 else "FALLO")
except Exception as e:  # noqa: BLE001
    anota("config_decisiva cambia con riesgo y no con feed", "ERROR", f"{type(e).__name__}: {e}")

# hash_codigo cambia al tocar un archivo de ARCHIVOS_CODIGO (en una copia temporal de liga.py)
try:
    h0 = promocion.hash_codigo(REPO)
    tmp_repo = os.path.join(TMP, "repo_hash")
    shutil.rmtree(tmp_repo, ignore_errors=True)
    os.makedirs(tmp_repo)
    for f in promocion.ARCHIVOS_CODIGO:
        src = os.path.join(REPO, f)
        if os.path.exists(src):
            os.makedirs(os.path.dirname(os.path.join(tmp_repo, f)) or tmp_repo, exist_ok=True)
            shutil.copy2(src, os.path.join(tmp_repo, f))
    h1 = promocion.hash_codigo(tmp_repo)
    with open(os.path.join(tmp_repo, "liga.py"), "a", encoding="utf-8") as fh:
        fh.write("\n# cambio del auditor\n")
    h2 = promocion.hash_codigo(tmp_repo)
    anota("hash_codigo: igual en copia exacta y distinto al tocar liga.py", "OK" if h0 == h1 and h1 != h2 else "FALLO",
          f"h0==h1 {h0 == h1}, h1!=h2 {h1 != h2}")
    os.remove(os.path.join(tmp_repo, "liga.py"))
    try:
        h3 = promocion.hash_codigo(tmp_repo)
        anota("hash_codigo con un archivo de la huella AUSENTE", "INFO", f"no falla: devuelve {str(h3)[:12]}… (¿distinto? {h3 != h1})")
    except Exception as e:  # noqa: BLE001
        anota("hash_codigo con un archivo de la huella AUSENTE", "OK", f"falla cerrado: {type(e).__name__}")
except Exception as e:  # noqa: BLE001
    anota("hash_codigo", "ERROR", f"{type(e).__name__}: {e}")

# dependencias fuera de la huella
anota("la huella incluye versiones de dependencias (hyperliquid-python-sdk, eth-account…)", "INFO",
      "requirements*.txt en ARCHIVOS_CODIGO: " + str(any("requirements" in f for f in promocion.ARCHIVOS_CODIGO)))

resumen = {k: sum(1 for r in res if r["estado"] == k) for k in ("OK", "FALLO", "HALLAZGO", "INFO", "ERROR")}
print("RESUMEN", json.dumps(resumen))
with open(os.path.join(TMP, "2B_gates.json"), "w", encoding="utf-8") as fh:
    json.dump({"resumen": resumen, "pruebas": res}, fh, ensure_ascii=False, indent=1)
