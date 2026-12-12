"""Alertas únicamente accionables (P09-T05). Solo avisa: no decide ni cambia nada del bot.

Una alerta solo existe si Roberto tiene algo que HACER. Cada tipo del catálogo dice su gravedad inicial y la acción.
Lo que no está en el catálogo no se emite (queda en el registro, no en el móvil). Además:
  - deduplicación: la misma alerta (tipo + clave) no se repite dentro de 'dedup_s';
  - escalado: si sigue activa tras 'escalar_tras' repeticiones, sube a «grave» y se vuelve a enviar una vez;
  - recuperación: cuando deja de estar activa, se envía UN aviso de «resuelta».
El sumidero es una función (texto, gravedad) -> None: Telegram, el log o, en las pruebas, una lista.
"""
import time

CATALOGO = {
    "datos_caducados": ("aviso", "Los precios no llegan: mira la conexión del equipo."),
    "descuadre": ("grave", "La cuenta no cuadra con el registro: revisa el ledger antes de nada."),
    "stop_ausente": ("grave", "Hay una posición sin stop verificado: compruébala en el panel."),
    "huerfana": ("aviso", "Hay una orden o posición que el bot no reconoce: revísala a mano."),
    "limite": ("aviso", "Se ha alcanzado un límite de riesgo: el bot no abre nada nuevo."),
    "error_persistente": ("grave", "La ejecución lleva varios errores seguidos: revisa el registro."),
    "divergencia": ("aviso", "El PnL atribuido no coincide con la cuenta: revisa la conciliación."),
    "parada_experimental": ("grave", "Parada experimental: revisa la causa y envía /revisarparada CONFIRMAR-REVISION."),
}
# F1-02 (A2-S-007): «hash» salió del catálogo. Un código o una configuración que no coinciden con lo aprobado se
# comprueban al ARRANCAR en real (cerrojo_real.confirmacion_valida), y el bot no llega a arrancar: no hay un bot en
# marcha que pueda emitir esa alerta. Cada tipo que queda tiene su condición en bot._condiciones_alerta (prueba).
ORDEN = {"aviso": 1, "grave": 2}


class Alertador:
    def __init__(self, sumidero, dedup_s=3600, escalar_tras=3, reloj=time.time):
        self.sumidero, self.dedup_s, self.escalar_tras, self.reloj = sumidero, dedup_s, escalar_tras, reloj
        self.activas = {}            # (tipo, clave) -> {"desde", "ultima", "veces", "gravedad"}
        self.descartadas = 0

    def emitir(self, tipo, clave, texto):
        """Devuelve True si se envió algo."""
        if tipo not in CATALOGO:
            self.descartadas += 1             # no accionable: no molesta
            return False
        gravedad, accion = CATALOGO[tipo]
        ahora = self.reloj()
        k = (tipo, clave)
        a = self.activas.get(k)
        if a is None:
            self.activas[k] = {"desde": ahora, "ultima": ahora, "veces": 1, "gravedad": gravedad}
            self.sumidero(f"[{gravedad.upper()}] {texto} → {accion}", gravedad)
            return True
        a["veces"] += 1
        if a["gravedad"] != "grave" and a["veces"] >= self.escalar_tras:
            a["gravedad"], a["ultima"] = "grave", ahora
            self.sumidero(f"[GRAVE] sigue sin resolverse ({a['veces']} veces): {texto} → {accion}", "grave")
            return True
        if ahora - a["ultima"] >= self.dedup_s:
            a["ultima"] = ahora
            self.sumidero(f"[{a['gravedad'].upper()}] sigue: {texto} → {accion}", a["gravedad"])
            return True
        return False

    def resolver(self, tipo, clave, texto=""):
        a = self.activas.pop((tipo, clave), None)
        if a is None:
            return False
        self.sumidero(f"[RESUELTA] {tipo}{f' ({clave})' if clave else ''}{f': {texto}' if texto else ''}", "info")
        return True
