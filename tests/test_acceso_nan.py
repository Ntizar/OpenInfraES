import http.client
import os
import threading
import unittest
from unittest.mock import patch
from servidor_nan import Handler, ThreadingHTTPServer


class AccesoNan(unittest.TestCase):
    def test_acceso(self):
        srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        threading.Thread(target=srv.serve_forever, daemon=True).start()

        def pedir(ruta, metodo="GET", clave=None):
            cliente = http.client.HTTPConnection(*srv.server_address, timeout=4)
            cliente.request(metodo, ruta, headers={"X-OpenInfra-Proxy": clave} if clave else {})
            r = cliente.getresponse()
            r.read()
            cliente.close()
            return r

        with patch.dict(os.environ, OPENINFRA_PRIVADO="0", OPENINFRA_CLAVE_PROXY=""):
            self.assertEqual(pedir("/").status, 200)
            for ruta in ("/servidor_nan.py", "/.git/config", "/scripts/catalogo.py"):
                self.assertEqual(pedir(ruta).status, 404)
            os.environ["OPENINFRA_PRIVADO"] = "1"
            self.assertEqual(pedir("/").status, 403)
            os.environ["OPENINFRA_CLAVE_PROXY"] = "a"*40
            for metodo, ruta in [("HEAD", "/"), ("GET", "/datos/fuentes.json"),
                                 ("POST", "/mcp"), ("OPTIONS", "/api/chat")]:
                self.assertEqual(pedir(ruta, metodo, "erronea").status, 403)
            r = pedir("/", clave="a"*40)
            self.assertEqual(r.status, 200)
            self.assertIn("no-store", r.getheader("Cache-Control"))
            self.assertIsNone(r.getheader("Access-Control-Allow-Origin"))
