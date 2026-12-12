"""Pruebas locales. No requieren red ni clave del modelo."""
import json
import sys
import urllib.error
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import chat_openinfra as ci
import servidor_nan as servidor
import chat_web as chat
import mcp_openinfra as mcp


class Pruebas(unittest.TestCase):
    def test_fuentes(self):
        actual = dict(mcp.capa("rios-mtn"), fecha_dato="2025-03-10", caducado=False)
        self.assertTrue(mcp.enlace_productor(actual))
        for cambio in (dict(fecha_dato="2024-12-01"), dict(fecha_dato="2099-12-01"),
                       dict(fecha_dato=None), dict(caducado=True), dict(oficial=False),
                       dict(endpoint="https://serviciosgis.ign.es/"),
                       dict(endpoint="https://otro.example/datos"), dict(origen="elaborado")):
            self.assertLess(mcp.prioridad(actual), mcp.prioridad(dict(actual, **cambio)))

    def test_grupos(self):
        capas = mcp._capas_visor()
        self.assertEqual(len(capas), len({c["id"] for c in capas}))
        self.assertTrue(all(c["grupo"] for c in capas))
        for filtro in ["gasolinera", "recarga de coche"]:
            r = mcp.t_capa_lista(dict(grupo="Agua", filtro=filtro, campos=False))
            self.assertFalse(r["structuredData"]["coincidencias"])

    def test_cache(self):
        modelo = Mock(MODELO="simulado")
        modelo.responder.return_value = {"answer": "Respuesta de prueba suficientemente larga"}
        with patch.object(servidor, "cerebro", return_value=modelo), patch.object(servidor, "_CACHE", {}):
            def preguntar(nombre):
                hilo = [{"role": "user", "content": nombre},
                        {"role": "assistant", "content": "igual"}]
                return servidor.pensar("¿Y aquí?", hilo, 40.4001, -3.1)
            with ThreadPoolExecutor(4) as hilos:
                list(hilos.map(preguntar, ["A", "A", "B", "A"]))
            self.assertEqual(modelo.responder.call_count, 2)

    def test_sin_doble_modelo(self):
        with patch.object(ci, "intencion_local", return_value=None), patch.object(ci, "interpreta_llm") as llm:
            ci.resolver("consulta imprecisa", usar_modelo=False)
            llm.assert_not_called()

    def test_qwen4(self):
        respuesta = MagicMock()
        respuesta.__enter__.return_value.read.return_value = b'{"choices":[]}'
        rechazo = urllib.error.HTTPError("https://modelo.example", 400, "opciones", {}, None)
        with patch.object(chat, "URLES_LLM", ["https://modelo.example"]), patch(
                "urllib.request.urlopen", side_effect=[rechazo, respuesta]) as abrir:
            chat.llamar_modelo([{"role": "user", "content": "consulta"}])
            primero, segundo = [json.loads(c.args[0].data) for c in abrir.call_args_list]
            self.assertEqual(primero["model"], chat.MODELO)
            self.assertEqual(primero["max_tokens"], 4096)
            self.assertIn("tools", segundo)
            self.assertNotIn("tool_choice", segundo)

    def test_herramienta_repetida(self):
        llamada = {"name": "es_capa_lista", "arguments": "{}"}
        mensajes = [{"tool_calls": [{"id": i, "function": llamada} for i in ("1", "2")]},
                    {"content": "Resultado obtenido de la herramienta."}]
        res = {"meta": {"frescura": [mcp.frescura("rios-mtn")]},
               "structuredData": {"acciones": [{"tipo": "capa", "id": "rios-mtn"}]}}
        with patch.object(chat, "llamar_modelo", side_effect=[
                {"choices": [{"message": m}]} for m in mensajes]), patch.object(
                chat, "ejecutar_herramienta", return_value=(res, 1, "es.capa.lista")) as herramienta:
            r = chat.responder([{"role": "user", "content": "Muéstrame los ríos"}])
            herramienta.assert_called_once()
            self.assertEqual(len(r["acciones"]), 1)
            self.assertEqual(r["fuentes"][0]["capa"], "rios-mtn")


if __name__ == "__main__":
    unittest.main()
