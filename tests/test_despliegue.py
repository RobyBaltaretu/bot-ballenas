"""CP-M18 (auditoría 26/11/2026, OPS-01): el servidor se instala y actualiza con el entorno bloqueado y comprueba que
pip freeze coincide con requirements-bloqueado.txt."""
import os
import re
import shutil
import subprocess
import tempfile
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = ("instalar_vps.sh", "actualizar_vps.sh")


def leer(nombre):
    with open(os.path.join(RAIZ, "despliegue", nombre), encoding="utf-8") as fh:
        return fh.read()


def funcion(sh):
    m = re.search(r"^entorno_igual_al_bloqueado\(\) \{.*?^\}$", sh, re.S | re.M)
    return m.group(0) if m else None


def bloqueados():
    with open(os.path.join(RAIZ, "requirements-bloqueado.txt"), encoding="utf-8") as fh:
        return [x.strip() for x in fh if x.strip() and not x.startswith("#")]


class EntornoBloqueado(unittest.TestCase):
    def test_los_scripts_instalan_el_archivo_bloqueado(self):
        for nombre in SCRIPTS:
            sh = leer(nombre)
            instala = re.findall(r"pip\" install -q -r \"\$DESTINO/([^\"]+)\"", sh)
            self.assertEqual(instala, ["requirements-bloqueado.txt"], nombre)
            self.assertIn('entorno_igual_al_bloqueado "$DESTINO/requirements-bloqueado.txt"', sh, nombre)

    def test_la_comprobacion_es_la_misma_en_los_dos(self):
        a, b = (funcion(leer(n)) for n in SCRIPTS)
        self.assertIsNotNone(a)
        self.assertEqual(a, b)

    def test_lo_directo_esta_en_el_bloqueado(self):
        with open(os.path.join(RAIZ, "requirements.txt"), encoding="utf-8") as fh:
            directos = [x.strip() for x in fh if x.strip() and not x.startswith("#")]
        self.assertTrue(set(directos) <= set(bloqueados()), "requirements.txt pide algo que no está bloqueado")

    def comparar(self, freeze):
        bash = shutil.which("bash")
        if not bash:
            self.skipTest("sin bash")
        d = tempfile.mkdtemp(prefix="bot-despliegue-")
        try:
            shutil.copy(os.path.join(RAIZ, "requirements-bloqueado.txt"), os.path.join(d, "bloqueado.txt"))
            with open(os.path.join(d, "freeze.txt"), "w", encoding="utf-8", newline="\n") as fh:
                fh.write("\n".join(freeze) + "\n")
            guion = (funcion(leer("instalar_vps.sh")) + "\nfalsopip() { cat freeze.txt; }\n"
                     "if entorno_igual_al_bloqueado bloqueado.txt falsopip; then echo IGUAL; else echo DISTINTO; fi\n")
            try:
                r = subprocess.run([bash, "-c", guion], cwd=d, capture_output=True, text=True, timeout=30)
            except (OSError, subprocess.SubprocessError) as e:
                self.skipTest(f"bash no utilizable: {e}")
            if r.stdout.strip() not in ("IGUAL", "DISTINTO"):
                self.skipTest(f"bash no utilizable: {r.stderr[:200]}")
            return r.stdout.strip()
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_freeze_igual_aunque_cambie_el_nombre(self):
        # pip freeze puede escribir annotated-types o Annotated_Types: es el mismo paquete.
        freeze = [x.replace("_", "-").capitalize() for x in reversed(bloqueados())]
        self.assertEqual(self.comparar(freeze), "IGUAL")

    def test_freeze_con_otra_version_o_de_mas(self):
        b = bloqueados()
        otra = [re.sub(r"==.*", "==0.0.1", b[0])] + b[1:]
        self.assertEqual(self.comparar(otra), "DISTINTO")
        self.assertEqual(self.comparar(b + ["paquete-extra==1.0"]), "DISTINTO")
        self.assertEqual(self.comparar(b[1:]), "DISTINTO")


if __name__ == "__main__":
    unittest.main()


class CopiasDeSeguridad(unittest.TestCase):
    """CP-A12 (auditoría 26/11/2026): copias cifradas que incluyen TODO el estado y restauración que se puede probar."""

    def filtro(self):
        sh = leer("copia_seguridad.sh")
        return [l[2:] for l in sh.split("<<'EOF'\n", 1)[1].split("\nEOF", 1)[0].splitlines() if l.startswith("+ ")]

    def test_el_estado_de_todos_los_procesos_va_en_la_copia(self):
        import fnmatch
        incluye = self.filtro()
        # Estado que el bot, la cuenta agresiva, el carry y el preregistro escriben en la raíz (no cachés ni latidos).
        for f in ("estado.json", "papel.json", "papel_carry.json", "papel_spot.json", "papel_agresiva.json",
                  "carry_estado.json", "agresiva_estado.json", "preregistro_estado.json", "promociones.json",
                  "aprendizaje.json", "laboratorio_holdout.json", "laboratorio_variantes.json", "investigacion.json",
                  "registro/ledger.jsonl", "registro/veredictos.jsonl", "archivo_reinicios/20261028T224456Z/papel.json"):
            self.assertTrue(any(fnmatch.fnmatch(f, p.replace("/**", "/*")) or fnmatch.fnmatch(f, p) for p in incluye), f)
        self.assertIn("- .env", leer("copia_seguridad.sh"))                   # los secretos nunca

    def test_cifrado_y_restauracion_de_prueba(self):
        for nombre in ("copia_seguridad.sh", "restaurar.sh"):
            sh = leer(nombre)
            self.assertIn("RCLONE_CONFIG_CIFRADO_TYPE=crypt", sh, nombre)
            self.assertIn('R2_CIFRADO_CLAVE', sh, nombre)
        self.assertIn("--prueba", leer("restaurar.sh"))
        self.assertIn("rclone obscure", leer("configurar_copias.sh"))
        self.assertIn("rclone", leer("instalar_vps.sh"))

    @unittest.skipUnless(shutil.which("bash"), "sin bash")
    def test_sintaxis(self):
        for nombre in ("copia_seguridad.sh", "restaurar.sh", "configurar_copias.sh"):
            r = subprocess.run(["bash", "-n", os.path.join(RAIZ, "despliegue", nombre)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, nombre + r.stderr)


class DespliegueF401(unittest.TestCase):
    """F4-01 (auditoría integral de diciembre): A2-S-017..A2-S-023."""

    def test_systemd_respeta_las_fichas(self):
        import io
        import contextlib
        import investigacion
        import laboratorio_semanal
        from unittest import mock
        with mock.patch("experimentos.puede_agendarse", return_value=(False, "congelado (prueba)")), \
                mock.patch.object(investigacion, "ronda", side_effect=AssertionError("no debía correr")), \
                mock.patch.object(investigacion, "time") as t, contextlib.redirect_stdout(io.StringIO()) as out:
            t.time.return_value = 0.0
            with mock.patch("os.path.getmtime", side_effect=OSError), mock.patch("builtins.open", mock.mock_open()), \
                    mock.patch("os.remove"):
                self.assertEqual(investigacion.main([]), 0)
        self.assertIn("congelado (prueba)", out.getvalue())
        with mock.patch("experimentos.puede_agendarse", return_value=(False, "sin ficha (prueba)")), \
                mock.patch("os.makedirs", side_effect=AssertionError("no debía empezar")), \
                contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(laboratorio_semanal.main(["--sin-aviso"]), 0)
        self.assertIn("sin ficha (prueba)", out.getvalue())

    def test_cloudflared_desde_repositorio_firmado_y_token_oculto(self):
        sh = leer("cloudflare_linux.sh")
        self.assertNotIn("releases/latest", sh)
        self.assertNotIn("dpkg -i", sh)
        self.assertIn("signed-by=/usr/share/keyrings/cloudflare-main.gpg", sh)
        self.assertIn("CLOUDFLARED_VERSION", sh)
        self.assertIn("-AsSecureString", leer("cloudflare_windows.ps1"))

    def test_unidades_endurecidas(self):
        for u in ("bot-ballenas.service", "bot-ballenas-panel.service", "bot-ballenas-agresiva.service",
                  "bot-ballenas-laboratorio.service", "bot-ballenas-investigacion.service", "bot-ballenas-copia.service"):
            txt = leer(u)
            with self.subTest(unidad=u):
                for d in ("PrivateDevices=true", "ProtectKernelTunables=true", "RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX",
                          "CapabilityBoundingSet=\n", "NoNewPrivileges=true"):
                    self.assertIn(d, txt)
                if u != "bot-ballenas-copia.service":
                    self.assertIn("ProtectSystem=strict", txt)
                    self.assertIn("ReadWritePaths=/opt/bot-ballenas", txt)
                    self.assertIn("ProtectHome=read-only", txt)
        for u in ("bot-ballenas-panel.service", "bot-ballenas-agresiva.service", "bot-ballenas.service"):
            self.assertRegex(leer(u), r"MemoryMax=\d", u)

    def test_windows_instala_el_entorno_bloqueado(self):
        ps = leer("iniciar_windows.ps1")
        self.assertIn("pip install -r requirements-bloqueado.txt", ps)
        self.assertIn('HuellaSHA256 "requirements-bloqueado.txt"', ps)

    def test_scripts_vps_coherentes(self):
        act = leer("actualizar_vps.sh")
        self.assertNotRegex(act, r"enable --now [^\n]*bot-ballenas-recordatorio\.timer[^\n]*copia")
        self.assertIn('bot-ballenas-recordatorio.*) [ "$PROVEEDOR" = "oracle" ] || continue', act)
        self.assertIn("bot-ballenas-carry.service) continue", act)
        self.assertNotIn("bot-ballenas-carry.service bot-ballenas-agresiva", leer("instalar_vps.sh"))
        self.assertNotIn("bot-ballenas-carry", leer("restaurar.sh"))

    def test_copias_semanales_y_ledger_que_no_encoge(self):
        sh = leer("copia_seguridad.sh")
        self.assertIn('"$RAIZ/semanales/$SEMANA"', sh)
        self.assertIn("--semana", leer("restaurar.sh"))
        bash = shutil.which("bash")
        if not bash:
            self.skipTest("sin bash")
        funciones = re.search(r"^ledger_bytes\(\) \{.*?^\}\nledger_encogio\(\) \{.*?^\}$", sh, re.S | re.M).group(0)
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "registro"))
            with open(os.path.join(d, "registro", "ledger.jsonl"), "w") as fh:
                fh.write("x" * 100)
            with open(os.path.join(d, "registro", "ledger-20261201T000000Z.jsonl"), "w") as fh:
                fh.write("y" * 50)

            def correr(guion):
                return subprocess.run([bash, "-c", funciones + "\n" + guion, "_", d], capture_output=True, text=True,
                                      timeout=30).stdout.strip()
            self.assertEqual(correr('ledger_bytes "$1"'), "150")
            self.assertEqual(correr('if ledger_encogio "$1"; then echo SI; else echo NO; fi'), "NO")   # sin copia previa
            with open(os.path.join(d, ".copia_ledger_bytes"), "w") as fh:
                fh.write("150\n")
            self.assertEqual(correr('if ledger_encogio "$1"; then echo SI; else echo NO; fi'), "NO")
            with open(os.path.join(d, "registro", "ledger.jsonl"), "w") as fh:
                fh.write("x" * 10)                                   # truncado
            self.assertEqual(correr('if ledger_encogio "$1"; then echo SI; else echo NO; fi'), "SI")
