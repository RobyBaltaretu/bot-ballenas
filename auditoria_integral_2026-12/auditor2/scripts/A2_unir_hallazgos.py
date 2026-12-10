"""Redactor del auditor 2 (10/12/2026): añade las fuentes oficiales consultadas a los hallazgos de 2A y 2B,
y une ambos en hallazgos_A2.jsonl (sin duplicados; los relacionados se marcan). Solo escribe en auditor2/.
Uso: python A2_unir_hallazgos.py <carpeta auditor2>"""
import json, sys, os

D = sys.argv[1]
HL = "https://hyperliquid.gitbook.io/hyperliquid-docs/"
F = "(consultada el 10/12/2026; "
FUENTES = {
 "A2-E-001": [
  "https://www.freqtrade.io/en/stable/configuration/ " + F + "'unfilledtimeout.exit_timeout_count': al agotar los reintentos de una salida se lanza una salida de emergencia; la salida fallida no se abandona)",
  "https://www.freqtrade.io/en/stable/stoploss/ " + F + "si falla crear el stop en el exchange se inicia una 'emergency exit' a mercado)",
  "https://nautilustrader.io/docs/latest/concepts/execution/policies/ " + F + "un resultado desconocido queda 'in flight' para consultas y conciliación; al agotar reintentos se aplica un evento terminal explícito)"],
 "A2-E-002": [
  "https://nautilustrader.io/docs/latest/concepts/execution/reconciliation/ " + F + "al arrancar, una orden que el exchange reporta y que falta en la caché se crea como orden externa con su client_order_id; el estado local se alinea con el exchange o el arranque 'fails closed')",
  "https://www.freqtrade.io/en/stable/exchanges/ " + F + "en Hyperliquid Freqtrade supone que 'posee' la cuenta y recomienda subcuentas y no operar a mano a la vez)",
  HL + "for-developers/api/info-endpoint " + F + "orderStatus admite oid o cloid y devuelve el estado de la orden)"],
 "A2-E-003": [
  "https://nautilustrader.io/docs/latest/concepts/execution/reconciliation/ " + F + "'aligns to that report within reconciliation tolerances or fails closed'; 'missing reports do not mean flat')"],
 "A2-E-006": [
  "https://nautilustrader.io/docs/latest/concepts/execution/reconciliation/ " + F + "los fills sintéticos o inferidos usan IDs deterministas: repetir lo mismo tras reiniciar produce el mismo id y se deduplica)"],
 "A2-E-009": [
  HL + "for-developers/api/exchange-endpoint " + F + "'expiresAfter': pasada esa hora la acción se rechaza; las acciones canceladas por expiresAfter caducado consumen 5 veces el límite por dirección)"],
 "A2-E-010": [
  HL + "for-developers/api/info-endpoint " + F + "candleSnapshot: 'Only the most recent 5000 candles are available')",
  "https://www.freqtrade.io/en/stable/exchanges/ " + F + "'hyperliquid only offers 5000 historic candles')"],
 "A2-E-011": [
  HL + "for-developers/api/info-endpoint " + F + "'Responses that take a time range will only return 500 elements ... use the last returned timestamp as the next startTime for pagination')",
  HL + "for-developers/api/info-endpoint/perpetuals " + F + "userFunding toma startTime y endTime, es decir, es una respuesta por rango)",
  HL + "for-developers/api/rate-limits-and-user-limits " + F + "userFunding suma peso extra por cada 20 elementos devueltos)"],
 "A2-E-012": [
  HL + "trading/funding " + F + "la prima se muestrea cada 5 s y se promedia en la hora; el pago es tamaño × precio del oráculo × tasa. El bot usa oraclePx, como dice la documentación)"],
 "A2-S-001": [
  "https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html " + F + "verificar el origen con cabeceras estándar, Fetch Metadata (Sec-Fetch-Site) y cuidado al fiarse de Host/X-Forwarded-Host)"],
 "A2-S-002": [
  "https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Strict_Transport_Security_Cheat_Sheet.html " + F + "ejemplo 'Strict-Transport-Security: max-age=63072000; includeSubDomains')",
  "https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html " + "(consultada el 10/12/2026)"],
 "A2-S-003": [
  "https://cheatsheetseries.owasp.org/cheatsheets/Mass_Assignment_Cheat_Sheet.html " + F + "'Explicitly allow-list fields'; no fiarse de una lista de bloqueo; CWE-915)"],
 "A2-S-004": [
  "https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html " + F + "bloqueo de cuenta: 'care must be taken to prevent it from being used to cause a denial of service by locking out other users')"],
 "A2-S-005": [
  "https://cheatsheetseries.owasp.org/cheatsheets/Denial_of_Service_Cheat_Sheet.html " + F + "ataques HTTP lentos; 'Define an absolute connection timeout' y timeouts de lectura)"],
 "A2-S-009": [
  "https://cheatsheetseries.owasp.org/cheatsheets/Vulnerable_Dependency_Management_Cheat_Sheet.html " + F + "análisis automatizado de dependencias desde el principio, incluidas las transitivas)"],
 "A2-S-010": [
  "https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html " + F + "'Data to exclude': tokens de acceso, contraseñas…)",
  "https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html " + "(consultada el 10/12/2026)"],
 "A2-S-020": [
  "https://cheatsheetseries.owasp.org/cheatsheets/Vulnerable_Dependency_Management_Cheat_Sheet.html " + "(consultada el 10/12/2026)"],
}
NOTAS_URL = {  # fuentes previas que siguen sin poder abrirse
 "owasp.org/www-project-web-security-testing-guide": " [10/12/2026: redirige a wstg.owasp.org, que el proxy de la sesión bloquea; no abierta]",
 "owasp.org/Top10": " [10/12/2026: redirige a top10.owasp.org, que el proxy bloquea; no abierta]",
 "hyperliquid-docs/trading/funding (citada por búsqueda": None,  # se sustituye por la consultada
 "core.telegram.org": " [10/12/2026: host no permitido en la sesión; sigue sin abrir]",
}
RELACIONADOS = {
 "A2-E-008": ["A2-S-007"], "A2-S-007": ["A2-E-008"],   # la parada experimental se activa (E-008) y su aviso se pierde sin Telegram (S-007)
 "A2-E-009": ["A2-S-005"], "A2-S-005": ["A2-E-009"],   # dos esperas sin timeout, en lados distintos (cliente firmante / servidor del panel)
 "A2-E-005": ["A2-S-015"], "A2-S-015": ["A2-E-005"],   # crecimiento y rotación de archivos de estado
 "A2-S-016": ["A2-S-001", "A2-S-003", "A2-S-004"],
}
CONFIANZA = {"A2-E-011": "alta", "A2-E-010": "alta"}   # la documentación oficial confirma el tope

def cargar(n):
    return [json.loads(l) for l in open(os.path.join(D, n), encoding="utf-8") if l.strip()]

def actualizar(h):
    cambios = []
    nuevas = []
    for f in h.get("fuentes") or []:
        if "hyperliquid-docs/trading/funding (citada por búsqueda" in f:
            cambios.append("fuente de funding sustituida por la consultada"); continue
        for k, nota in NOTAS_URL.items():
            if k in f and nota and nota not in f:
                f = f + nota; cambios.append("nota de fuente no abierta")
        nuevas.append(f)
    for f in FUENTES.get(h["id"], []):
        if f not in nuevas:
            nuevas.append(f); cambios.append("fuente oficial añadida")
    h["fuentes"] = nuevas
    if h["id"] in CONFIANZA and h.get("confianza") != CONFIANZA[h["id"]]:
        cambios.append(f"confianza {h.get('confianza')} -> {CONFIANZA[h['id']]}")
        h["confianza"] = CONFIANZA[h["id"]]
    return sorted(set(cambios))

def escribir(n, filas):
    with open(os.path.join(D, n), "w", encoding="utf-8", newline="\n") as fh:
        for h in filas:
            fh.write(json.dumps(h, ensure_ascii=False) + "\n")

a, b = cargar("hallazgos_2A.jsonl"), cargar("hallazgos_2B.jsonl")
registro = {}
for h in a + b:
    c = actualizar(h)
    if c:
        registro[h["id"]] = c
escribir("hallazgos_2A.jsonl", a)
escribir("hallazgos_2B.jsonl", b)
ids = [h["id"] for h in a + b]
assert len(ids) == len(set(ids)), "ids repetidos"
union = []
for parte, filas in (("2A", a), ("2B", b)):
    for h in filas:
        u = dict(h)
        u["parte"] = parte
        u["duplicado_de"] = None          # revisados uno a uno: ningún par describe el mismo defecto
        u["relacionados"] = RELACIONADOS.get(h["id"], [])
        union.append(u)
escribir("hallazgos_A2.jsonl", union)
print(json.dumps({"total": len(union), "cambios": registro}, ensure_ascii=False, indent=1))
