import http.client
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path

import estaticos_visor as recursos
import servidor_nan


class PruebaRecursos(unittest.TestCase):
    def test_revision(self):
        with tempfile.TemporaryDirectory() as carpeta:
            for nombre in recursos.RECURSOS:
                archivo = Path(carpeta, nombre)
                archivo.parent.mkdir(parents=True, exist_ok=True)
                archivo.write_text("a")
            antes = recursos.revision_visor(carpeta)
            archivo.write_text("actualizado")
            self.assertNotEqual(antes, recursos.revision_visor(carpeta))
            archivo.write_text("")
            with self.assertRaises(ValueError):
                recursos.revision_visor(carpeta)

    def test_http(self):
        servidor = ThreadingHTTPServer(("127.0.0.1", 0), servidor_nan.Handler)
        threading.Thread(target=servidor.serve_forever, daemon=True).start()
        self.addCleanup(servidor.server_close)
        self.addCleanup(servidor.shutdown)
        cliente = http.client.HTTPConnection(*servidor.server_address, timeout=5)
        self.addCleanup(cliente.close)

        def pedir(metodo="GET", **headers):
            cliente.request(metodo, "/visor-inventario.js?v=1", headers=headers)
            r = cliente.getresponse()
            return r.status, r.headers, r.read()

        estado, cab, datos = pedir()
        self.assertEqual(estado, 200)
        self.assertEqual(cab["Cache-Control"], "no-cache")
        self.assertEqual(pedir("HEAD")[2], b"")
        self.assertEqual(pedir(**{"If-None-Match": cab["ETag"]})[0], 304)
        self.assertEqual(pedir(Range="bytes=0-4")[2], datos[:5])
        self.assertEqual(pedir(Range="bytes=-5")[2], datos[-5:])
        self.assertEqual(pedir(Range="bytes=99999999-")[0], 416)
        self.assertEqual(pedir(Range="bytes=0-1,4-5")[0], 200)
