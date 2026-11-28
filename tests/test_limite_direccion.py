"""CP-A09 (auditoría 26/11/2026): solo en real, vigilar el límite de peticiones por dirección de Hyperliquid
(userRateLimit). Con respuestas falsas: nada en simulado; aviso e incidente cerca del límite; sin red."""
import time
import unittest


class InfoLimite:
    def __init__(self, usadas, cupo):
        self.r, self.llamadas = {"nRequestsUsed": usadas, "nRequestsCap": cupo, "cumVlm": "1000"}, 0

    def user_rate_limit(self, user):
        self.llamadas += 1
        return self.r


class Sistema:
    def __init__(self):
        self.inc, self.resueltos = [], []

    def incidente(self, comp, clave, sev, msg, *a):
        self.inc.append((comp, clave, sev, msg))

    def resolver(self, comp, clave):
        self.resueltos.append((comp, clave))


def bot_falso(modo, info):
    import bot
    b = bot.Bot.__new__(bot.Bot)
    b.modo, b.info, b.cuenta, b.estado, b.alertas = modo, info, "0xprueba", {}, []
    b.sistema = Sistema()
    b.avisar = lambda texto, sev="info", tid=None: b.alertas.append((sev, texto))
    return b


class LimiteDireccion(unittest.TestCase):
    def test_en_simulado_ni_se_consulta(self):
        info = InfoLimite(9_990, 10_000)
        b = bot_falso("simulado", info)
        b._vigilar_limite_direccion(ahora=time.time())
        self.assertEqual(info.llamadas, 0)

    def test_cerca_del_limite_avisa(self):
        b = bot_falso("real", InfoLimite(9_500, 10_000))
        b._vigilar_limite_direccion(ahora=time.time())
        self.assertEqual(b.limite_direccion["quedan"], 500)
        self.assertEqual(b.sistema.inc[0][:3], ("ejecucion", "limite_direccion", "error"))
        self.assertTrue(any("Límite por dirección" in t for _, t in b.alertas))

    def test_con_margen_no_avisa_y_resuelve(self):
        b = bot_falso("real", InfoLimite(1_000, 10_000))
        b._vigilar_limite_direccion(ahora=time.time())
        self.assertEqual((b.sistema.inc, b.alertas), ([], []))
        self.assertEqual(b.sistema.resueltos, [("ejecucion", "limite_direccion")])

    def test_una_vez_por_hora(self):
        info = InfoLimite(1_000, 10_000)
        b = bot_falso("real", info)
        t = time.time()
        b._vigilar_limite_direccion(ahora=t)
        b._vigilar_limite_direccion(ahora=t + 600)
        self.assertEqual(info.llamadas, 1)


if __name__ == "__main__":
    unittest.main()
