import json
import threading
import unittest
from pathlib import Path
from urllib.request import urlopen, Request
from http.server import ThreadingHTTPServer

import servidor_nan
from scripts import series_lagos as lagos
from scripts import prevalidar


class Consolidacion(unittest.TestCase):
    def test_sin_recibo_nuevo(self):
        recibo = {"sha256": "anterior"}
        with self.assertRaisesRegex(ValueError, "sin recibo"):
            prevalidar.comprobar(Path("capa.geojson"), recibo, recibo.copy(), "nuevo")

    def test_lagos(self):
        for familia in lagos.FAMILIAS:
            d = lagos.indice(familia)
            self.assertGreater(d["objetos"], 0)
            self.assertEqual(d["objetos"], len(d["series"]))
            self.assertEqual(len(set(tuple(r[:3]) for r in d["series"])), len(d["series"]))

    def test_http(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), servidor_nan.Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        base = f"http://127.0.0.1:{server.server_port}/"

        def get(ruta, body=None):
            data = json.dumps(body).encode() if body else None
            with urlopen(Request(base+ruta, data, {"Content-Type":"application/json"}), timeout=15) as r:
                return json.load(r)

        from urllib.error import HTTPError
        url = base + "datos/agregados.json?v=1"
        with urlopen(url) as r:
            etag = r.headers["ETag"]
            self.assertTrue(etag)
            datos = r.read()
        with self.assertRaises(HTTPError) as sin_cambios:
            urlopen(Request(url, headers={"If-None-Match": etag}))
        self.assertEqual(sin_cambios.exception.code, 304)
        sin_cambios.exception.close()
        with urlopen(Request(url, headers={"Range": "bytes=0-9"})) as r:
            self.assertEqual(r.status, 206)
            self.assertEqual(r.read(), datos[:10])
        cat = get("datos/catalogo.json")["capas"]
        api = get("api/mcp")
        fuentes = get("api/fuentes")["capas"]
        self.assertEqual({x["id"] for x in fuentes if x["catalogo"]}, set(cat))
        ficha = get("api/fuentes?capa=aforos")
        rpc = get("api/mcp", {"jsonrpc":"2.0", "id":4, "method":"tools/call",
                  "params":{"name":"es.datos.fuente","arguments":{"capa":"aforos"}}})
        self.assertEqual(ficha, rpc["result"]["structuredContent"])
        self.assertEqual(api["capas"], len(cat))
        for familia in lagos.FAMILIAS:
            d = get(f"indicadores/series-{familia}.json")
            for a in d["anios"]:
                self.assertIn(f"miteco-agua-iasup-{familia}-{a}", cat)
            def consulta(**args):
                return get("api/mcp", {"jsonrpc":"2.0", "id":1, "method":"tools/call",
                           "params":{"name":"es.agua.lagos","arguments":{"familia":familia, **args}}})["result"]
            r = consulta(inicio=1, limite=2)["structuredContent"]
            self.assertEqual(r["series"], d["series"][1:3])
            self.assertEqual(r["total"], len(d["series"]))
            self.assertEqual(r["siguiente"], 3)
            self.assertTrue(consulta(limite=0)["isError"])

    def test_paginas(self):
        mcp = servidor_nan.mcp_mod()
        for consulta in (mcp.t_capa_lista, mcp.t_datos_catalogo):
            def pagina(i, n):
                return consulta({"offset": i, "limit": n, "campos": False})["structuredData"]
            primera = pagina(0, 3)
            segunda = pagina(primera["siguiente"], 3)
            self.assertEqual(primera["capas"]+segunda["capas"], pagina(0, 6)["capas"])
            self.assertTrue(consulta({"offset": -1})["isError"])
            self.assertIsNone(pagina(primera["coincidencias"], 1)["siguiente"])

    def test_particiones(self):
        from collections import Counter
        from scripts import partir, auditar_capas
        valores = ["Ávila", "AVILA", "avila", "avila-2"]
        ids = partir.identificadores(valores)
        self.assertEqual(len(set(ids.values())), len(valores))
        self.assertEqual(ids, partir.identificadores(valores[::-1]))
        rutas = auditar_capas.partes_del_visor()
        def elementos(path):
            return Counter(json.dumps(x, sort_keys=True) for x in json.loads(
                (lagos.RAIZ / path).read_bytes())["features"])
        partes = Counter()
        for ruta, cid in rutas.items():
            if cid == "patrimonio-ign":
                partes.update(elementos(ruta))
        self.assertEqual(partes, elementos("datos/patrimonio_ign.geojson"))

    def test_refresco_kpi_conserva_recibo_csv(self):
        import tempfile
        from scripts.agregados import guardar
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "agregados.json"
            base = {"huellas": {"a.csv": "original"}, "huellas_bytes": 4, "sellado": "previo"}
            ruta.write_text(json.dumps(dict(base, agua=1)))
            guardar(ruta, {"agua": 2})
            nuevo = json.loads(ruta.read_bytes())
            self.assertEqual(nuevo, dict(base, agua=2))
            prevalidar.comprobar(Path("a.csv"), nuevo, base, "original")
            with self.assertRaises(ValueError):
                prevalidar.comprobar(Path("a.csv"), nuevo, base, "alterado")
            ruta.write_text("{")
            with self.assertRaises(ValueError):
                guardar(ruta, {"agua": 3})
            self.assertEqual(ruta.read_text(), "{")

    def test_fuentes(self):
        from scripts.estado_fuente import resumen, web
        self.assertIsNone(web("javascript:alert(1)"))
        self.assertEqual(resumen("x", {}, {}, {})["vigencia"], "sin verificar")
        self.assertEqual(resumen("x", dict(ttl_segundos=10, edad_dias=0, caducado=False), {}, {})["vigencia"], "en plazo")
        m = servidor_nan.mcp_mod()
        self.assertTrue(m.t_datos_fuente({"capa": "../datos"})["isError"])
        self.assertEqual(m.consultar_fuentes("aforos")["integridad"]["estado"], "coincide")

    def test_fuentes_municipales_independientes(self):
        import tempfile
        from unittest.mock import patch
        from urllib.error import HTTPError
        from scripts import consumos_locales as c
        with tempfile.TemporaryDirectory() as carpeta:
            path = Path(carpeta) / "consumos.json"
            luz = [2023, 10, 100, None]
            path.write_text(json.dumps({"consumos":{"28079":{"luz":luz}}}))
            with patch("builtins.print"), patch.object(c, "destino", path), patch.object(c, "descargar", side_effect=[
                    ({"28079":[2025, 11, 120, None]}, "https://datos.comunidad.madrid/"),
                    HTTPError("https://datos.comunidad.madrid/", 404, "", {}, None)]):
                c.generar()
            d = json.loads(path.read_bytes())
            self.assertEqual(d["consumos"]["28079"]["luz"], luz)
            self.assertEqual(d["estado_fuentes"]["luz"]["motivo"], "HTTP 404")
            self.assertEqual(d["estado_fuentes"]["agua"]["estado"], "actualizado")
