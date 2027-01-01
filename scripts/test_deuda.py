import unittest
from unittest.mock import Mock, patch

import servicio_chat as chat
from scripts.verificar_inventario import verificar


class ContratosDeuda(unittest.TestCase):
    def test_inventario_git(self):
        from pathlib import Path
        if not (Path(__file__).resolve().parents[1] / ".git").exists():
            self.skipTest("La imagen de producción no contiene Git")
        self.assertEqual(verificar()["errores"], [])

    def setUp(self):
        self.motor = Mock(MODELO="simulado")
        self.motor.responder.return_value = dict(answer="Texto de prueba suficientemente largo",
                                                traza=[{"error":False}], acciones=[{"id":"a"}])
        memoria = patch.object(chat, "_CACHE", {})
        memoria.start()
        self.addCleanup(memoria.stop)

    def test_copia_independiente_y_caducidad(self):
        with patch.object(chat.time, "monotonic", return_value=100) as reloj:
            respuesta = chat.pensar(self.motor, "consulta", [])
            respuesta["acciones"].clear()
            self.assertEqual(chat.pensar(self.motor, "consulta", [])["acciones"], [{"id":"a"}])
            self.assertEqual(self.motor.responder.call_count, 1)
            reloj.return_value += chat._CACHE_TTL
            chat.pensar(self.motor, "consulta", [])
            self.assertEqual(self.motor.responder.call_count, 2)

    def test_cambio_de_revision_durante_consulta(self):
        with patch.object(chat.canal_datos, "revision", side_effect=["a", "b"]):
            chat.pensar(self.motor, "consulta", [])
            self.assertFalse(chat._CACHE)

    def test_sin_respuesta_valida(self):
        self.motor.responder.return_value = None
        self.assertIsNone(chat.pensar(self.motor, "consulta", []))
        self.assertFalse(chat._CACHE)
