import http.client
import io
import json
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from indices_transporte import IndicesTransporte
from servidor_nan import Handler


class PruebaIndices(unittest.TestCase):
    def setUp(self):
        espacio = tempfile.TemporaryDirectory()
        self.addCleanup(espacio.cleanup)
        self.raiz = Path(espacio.name)
        self.indices = IndicesTransporte(capacidad=2)

    def leer(self, nombre):
        return self.indices.leer(self.raiz, "https://example.invalid/", nombre)

    def test_descarga_unica_y_reemplazo(self):
        with patch("indices_transporte.urllib.request.urlopen", return_value=io.BytesIO(b'[1]')) as red:
            with ThreadPoolExecutor(8) as pool:
                self.assertEqual(list(pool.map(self.leer, ["a.json"] * 16)), [[1]] * 16)
            red.assert_called_once()
        (self.raiz / "a.json").write_text("[22]")
        self.assertEqual(self.leer("a.json"), [22])

    def test_fallo_limpia_temporal_y_permite_reintentar(self):
        with patch("indices_transporte.urllib.request.urlopen",
                   side_effect=[io.BytesIO(b'{'), io.BytesIO(b'[]')]):
            self.assertIsNone(self.leer("a.json"))
            self.assertFalse(list(self.raiz.iterdir()))
            self.assertEqual(self.leer("a.json"), [])

    def test_menos_reciente(self):
        for nombre in "abc":
            (self.raiz / nombre).write_text("[]")
        for nombre in "abac":
            self.leer(nombre)
        self.assertEqual([p.name for p in self.indices._cache], ["a", "c"])


class PruebaLotes(unittest.TestCase):
    def test_lotes(self):
        class Motor:
            @staticmethod
            def manejar(p):
                if "id" in p:
                    return {"jsonrpc":"2.0", "id":p["id"], "result":None}

        class Local(Handler):
            def motor_mcp(self):
                return Motor

        servidor = ThreadingHTTPServer(("127.0.0.1", 0), Local)
        threading.Thread(target=servidor.serve_forever, daemon=True).start()
        self.addCleanup(servidor.server_close)
        self.addCleanup(servidor.shutdown)
        cliente = http.client.HTTPConnection(*servidor.server_address, timeout=5)
        self.addCleanup(cliente.close)

        def enviar(lote):
            cliente.request("POST", "/mcp", json.dumps(lote), {"Content-Type":"application/json"})
            respuesta = cliente.getresponse()
            return respuesta.status, respuesta.read()

        aviso = {"jsonrpc":"2.0", "method":"notifications/initialized"}
        self.assertEqual(enviar([aviso, aviso]), (202, b""))
        estado, cuerpo = enviar([{"id":2}, aviso, {"id":1}])
        self.assertEqual(estado, 200)
        self.assertEqual([p["id"] for p in json.loads(cuerpo)], [2, 1])
        self.assertEqual(enviar([])[0], 400)
        self.assertEqual(enviar([aviso] * 51)[0], 400)


class ParidadInventario(unittest.TestCase):
    def test_paginas_completas(self):
        from scripts import mcp_openinfra as motor
        from scripts.lectura_capas import leer_inventario
        ruta = Path(__file__).resolve().parents[1] / "visor-inventario.js"
        filas = leer_inventario(ruta.read_text(encoding="utf-8")).filas
        from scripts.contexto_visor import dinamicas
        filas = [*filas, *dinamicas()]
        esperadas = {c["id"]: c.get("grupo") for c in filas}
        recibidas = {}
        for inicio in range(0, len(filas), 100):
            resultado = motor.t_capa_lista(dict(campos=False, offset=inicio, limit=100))
            self.assertFalse(resultado["isError"])
            for c in resultado["structuredData"]["capas"]:
                self.assertNotIn(c["id"], recibidas)
                recibidas[c["id"]] = c["grupo"]
        self.assertEqual(recibidas, esperadas)
