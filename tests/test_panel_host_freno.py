"""F0-02 y F0-04 (auditoría integral 12/2026, A2-S-004, A3-U-017 y A2-S-001).

- F0-02: los fallos de contraseña se cuentan por ORIGEN. Un ataque de fuerza bruta por el túnel (Cf-Connecting-Ip)
  no bloquea el acceso local con la clave correcta; el remoto queda frenado.
- F0-04: la cabecera Host tiene que ser este equipo con el puerto del panel o un nombre de panel.hosts_permitidos
  (DNS rebinding); la página con el token no se entrega a un fetch de otra web.
Sin contraseña real: «secreta» solo existe en estas pruebas.
"""
import base64
import http.client

import panel
from tests.test_panel_observabilidad import Panel

MAL = "Basic " + base64.b64encode(b"x:otra").decode()
BIEN = "Basic " + base64.b64encode(b"x:secreta").decode()


def load_tests(loader, estandar, patron):
    """Solo las pruebas de este archivo (Panel trae las suyas, que ya corren en test_panel_observabilidad)."""
    import unittest
    return unittest.TestSuite(HostYFreno(n) for n in sorted(vars(HostYFreno)) if n.startswith("test_"))


class HostYFreno(Panel):
    def setUp(self):
        super().setUp()
        self._hosts = panel.Manejador.hosts_permitidos
        panel.Manejador.fallos_auth = {}

    def tearDown(self):
        panel.Manejador.hosts_permitidos = self._hosts
        panel.Manejador.fallos_auth = {}
        panel.Manejador.clave = ""
        super().tearDown()

    def pedir(self, metodo, ruta, host, cab=None, cuerpo=None):
        c = http.client.HTTPConnection("127.0.0.1", self.srv.server_address[1], timeout=10)
        c.putrequest(metodo, ruta, skip_host=True, skip_accept_encoding=True)
        cabeceras = {"Host": host}
        cabeceras.update(cab or {})
        if cuerpo is not None:
            cabeceras["Content-Length"] = str(len(cuerpo))
        for k, v in cabeceras.items():
            c.putheader(k, v)
        c.endheaders(cuerpo.encode() if cuerpo is not None else None)
        r = c.getresponse()
        datos = r.read()
        c.close()
        return r.status, datos

    @property
    def local(self):
        return f"127.0.0.1:{self.srv.server_address[1]}"

    # ---------------------------------------------------------------- F0-04
    def test_host_ajeno_se_rechaza_sin_entregar_el_token(self):
        for ruta in ("/", "/api/datos"):
            st, cuerpo = self.pedir("GET", ruta, "atacante.example:8080")
            self.assertEqual(st, 400, ruta)
            self.assertNotIn(panel.Manejador.token.encode(), cuerpo)
        st, _ = self.pedir("POST", "/api/comando", "atacante.example:8080",
                           {"X-Panel-Token": panel.Manejador.token, "Origin": "http://atacante.example:8080",
                            "Content-Type": "application/json"}, '{"cmd": "/pausa"}')
        self.assertEqual(st, 400)

    def test_hosts_locales_y_permitidos_entran(self):
        puerto = self.srv.server_address[1]
        for host in (f"127.0.0.1:{puerto}", f"localhost:{puerto}", f"[::1]:{puerto}"):
            self.assertEqual(self.pedir("GET", "/api/datos", host)[0], 200, host)
        self.assertEqual(self.pedir("GET", "/api/datos", "bot.example.org")[0], 400)
        panel.Manejador.hosts_permitidos = ("bot.example.org",)
        self.assertEqual(self.pedir("GET", "/api/datos", "bot.example.org")[0], 200)
        self.assertEqual(self.pedir("GET", "/api/datos", "BOT.example.org")[0], 200)

    def test_por_el_tunel_el_host_publico_vale_pero_sigue_siendo_solo_lectura(self):
        panel.Manejador.tunel_sin_clave = True
        try:
            tunel = {"Cf-Ray": "x", "Cf-Connecting-Ip": "203.0.113.7"}
            self.assertEqual(self.pedir("GET", "/api/datos", "cualquiera.example", tunel)[0], 200)
            st, _ = self.pedir("POST", "/api/comando", "cualquiera.example",
                               dict(tunel, **{"X-Panel-Token": panel.Manejador.token, "Content-Type": "application/json"}),
                               '{"cmd": "/pausa"}')
            self.assertEqual(st, 403)
        finally:
            panel.Manejador.tunel_sin_clave = False

    def test_la_pagina_con_token_no_se_entrega_a_un_fetch_de_otra_web(self):
        st, cuerpo = self.pedir("GET", "/", self.local, {"Sec-Fetch-Site": "cross-site", "Sec-Fetch-Mode": "cors"})
        self.assertEqual(st, 403)
        self.assertNotIn(panel.Manejador.token.encode(), cuerpo)
        st, _ = self.pedir("GET", "/", self.local, {"Origin": "http://evil.example"})
        self.assertEqual(st, 403)
        # Una navegación normal (escribir la dirección o pulsar un enlace) sí la recibe.
        for cab in ({}, {"Sec-Fetch-Site": "none", "Sec-Fetch-Mode": "navigate"},
                    {"Sec-Fetch-Site": "cross-site", "Sec-Fetch-Mode": "navigate"},
                    {"Sec-Fetch-Site": "same-origin", "Sec-Fetch-Mode": "cors"}):
            self.assertIn(self.pedir("GET", "/", self.local, cab)[0], (200, 503), cab)

    # ---------------------------------------------------------------- F0-02
    def test_ataque_por_el_tunel_no_bloquea_el_acceso_local(self):
        panel.Manejador.clave = "secreta"
        tunel = {"Cf-Ray": "x", "Cf-Connecting-Ip": "203.0.113.7", "Authorization": MAL}
        codigos = [self.pedir("GET", "/api/datos", "bot.example.org", tunel)[0] for _ in range(11)]
        self.assertEqual(codigos[:10], [401] * 10)
        self.assertEqual(codigos[10], 429)
        # El remoto queda frenado aunque ahora acierte…
        self.assertEqual(self.pedir("GET", "/api/datos", "bot.example.org", dict(tunel, Authorization=BIEN))[0], 429)
        # …pero Roberto, en su PC, entra con la clave correcta.
        self.assertEqual(self.pedir("GET", "/api/datos", self.local, {"Authorization": BIEN})[0], 200)
        # Y otra IP del túnel no hereda el freno.
        otra = {"Cf-Ray": "y", "Cf-Connecting-Ip": "198.51.100.4", "Authorization": BIEN}
        self.assertEqual(self.pedir("GET", "/api/datos", "bot.example.org", otra)[0], 200)

    def test_el_acceso_local_tiene_su_propio_cupo(self):
        panel.Manejador.clave = "secreta"
        codigos = [self.pedir("GET", "/api/datos", self.local, {"Authorization": MAL})[0] for _ in range(11)]
        self.assertEqual(codigos[10], 429)
        self.assertIn("local", panel.Manejador.fallos_auth)

    def test_cabeceras_de_proxy_sin_las_de_cloudflare_no_comparten_cupo_con_el_local(self):
        panel.Manejador.clave = "secreta"
        for _ in range(11):
            self.pedir("GET", "/api/datos", self.local, {"X-Forwarded-For": "8.8.8.8", "Authorization": MAL})
        self.assertEqual(self.pedir("GET", "/api/datos", self.local, {"Authorization": BIEN})[0], 200)


del Panel
