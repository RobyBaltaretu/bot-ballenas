"""P09-T05: alertas accionables con sumidero falso (sin Telegram). Deduplicación, escalado y recuperación."""
import unittest

import alertas


class Alertas(unittest.TestCase):
    def setUp(self):
        self.enviadas, self.t = [], [1000.0]
        self.a = alertas.Alertador(lambda texto, g: self.enviadas.append((g, texto)), dedup_s=600, escalar_tras=3,
                                   reloj=lambda: self.t[0])

    def test_lo_no_accionable_no_se_envia(self):
        self.assertFalse(self.a.emitir("he_visto_una_ballena", "ETH", "hola"))
        self.assertEqual(self.enviadas, [])
        self.assertEqual(self.a.descartadas, 1)

    def test_cada_tipo_del_catalogo_dice_que_hacer(self):
        for tipo, (gravedad, accion) in alertas.CATALOGO.items():
            self.assertIn(gravedad, alertas.ORDEN, tipo)
            self.assertTrue(accion.strip(), tipo)
        for tipo in ("datos_caducados", "descuadre", "stop_ausente", "huerfana", "limite", "error_persistente", "hash",
                     "divergencia"):
            self.assertIn(tipo, alertas.CATALOGO)

    def test_deduplica_escala_y_recupera(self):
        self.assertTrue(self.a.emitir("huerfana", "ETH", "orden 123"))          # 1.ª: aviso
        self.assertFalse(self.a.emitir("huerfana", "ETH", "orden 123"))         # repetida: nada
        self.assertTrue(self.a.emitir("huerfana", "BTC", "orden 9"))            # otra clave: sí
        self.assertTrue(self.a.emitir("huerfana", "ETH", "orden 123"))          # 3.ª: escala a grave
        self.assertEqual(self.enviadas[-1][0], "grave")
        self.assertFalse(self.a.emitir("huerfana", "ETH", "orden 123"))         # dentro de la ventana: nada
        self.t[0] += 700
        self.assertTrue(self.a.emitir("huerfana", "ETH", "orden 123"))          # fuera de la ventana: recordatorio
        self.assertTrue(self.a.resolver("huerfana", "ETH"))
        self.assertEqual(self.enviadas[-1][0], "info")
        self.assertFalse(self.a.resolver("huerfana", "ETH"))                    # resolver dos veces: nada
        self.assertTrue(self.a.emitir("huerfana", "ETH", "orden 123"))          # vuelve a pasar: se avisa de nuevo
        self.assertEqual(len(self.enviadas), 6)


if __name__ == "__main__":
    unittest.main()
