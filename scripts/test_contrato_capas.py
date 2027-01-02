"""Contrato de publicación del visor, el índice de IA y el MCP."""
import json
from pathlib import Path
import unittest

import catalogo_ia
import mcp_openinfra as mcp

ROOT = Path(__file__).resolve().parents[1]


def leer(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class ContratoCapas(unittest.TestCase):
    def test_inventario(self):
        visor = catalogo_ia._parsea_visor()
        indice = leer("datos/capas.json")["capas"]
        servidor = mcp._capas_visor()
        ids = set(visor)
        from scripts.contexto_visor import dinamicas
        extras = {c["id"] for c in dinamicas()}
        self.assertTrue(extras.isdisjoint(ids))
        self.assertEqual(len(extras), len(dinamicas()))
        for filas, esperadas in ((indice, ids), (servidor, ids | extras)):
            self.assertEqual(len(filas), len(esperadas))
            self.assertEqual({c["id"] for c in filas}, esperadas)
            for c in filas:
                self.assertTrue(c.get("grupo"))
                self.assertTrue(c.get("subgrupo"))
        catalogo = leer("datos/catalogo.json")["capas"]
        fuentes = leer("datos/fuentes.json")["capas"]
        for c in indice:
            cid = c["id"]
            # Imagen servida por otro: WMS, o teselas xyz sin fichero de estado (sombreado del MDT).
            if c["tipo"] == "raster-local":
                self.assertEqual(c["tipo"], visor[cid]["tipo"])
                self.assertTrue(c["url_producto"].startswith("https://centrodedescargas.cnig.es/"))
                self.assertIsNone(c["fichero"])
                self.assertEqual(c["verbos"], [])
                continue
            if c["tipo"] == "wms" or (c["tipo"] == "xyz" and not c.get("fichero")):
                self.assertIsNone(c.get("features"))
                if visor[cid].get("servicioArcgis"):
                    self.assertEqual(c["url_arcgis"], visor[cid]["servicioArcgis"])
                    self.assertEqual(c["arcgis_capa"], int(visor[cid]["arcgisCapa"]))
                    self.assertFalse(c["es_wms"])
                elif c["tipo"] == "xyz":
                    self.assertTrue(c["procedencia"]["url"])
                else:
                    self.assertTrue(c["url_wms"])
                    self.assertTrue(c["wms_capa"])
                continue
            with self.subTest(capa=cid):
                for k in ("grupo", "tipo", "etiqueta"):
                    self.assertTrue(c[k])
                    self.assertEqual(c[k], visor[cid][k])
                if c["tipo"] != "tm":
                    self.assertIn(cid, fuentes)
                if c["tipo"] != "tm" and cid not in {"cantabria", "masas-agua-sub"}:
                    fuente = catalogo[c.get("capa_base", cid)]
                    self.assertTrue(fuente.get("organismo"))
                    self.assertTrue(c.get("fichero"))

    def test_tecnologias(self):
        plantas = leer("datos/plantas.geojson")["features"]
        m = {x["id"]: x for x in mcp._capas_visor()}
        vistas = [c for c in leer("datos/capas.json")["capas"] if c.get("capa_base") == "plantas"]
        self.assertGreaterEqual(len(vistas), 6)
        for c in vistas:
            vista = m[c["id"]]
            self.assertEqual(vista["igual"], c["filtro"])
            self.assertEqual(vista["organismo"], m["plantas"]["organismo"])
            self.assertEqual(c["licencia"], leer("datos/catalogo.json")["capas"]["plantas"]["licencia"]["estado"])
            tec = c["filtro"]["technology_normalized"]
            seleccion = [i for i, f in enumerate(plantas) if mcp._pasa(f["properties"], vista["igual"])]
            self.assertTrue(seleccion)
            self.assertEqual(seleccion, [i for i, f in enumerate(plantas)
                                        if f["properties"].get("technology_normalized") == tec])

    def test_procedencia_de_vistas_sin_ficha(self):
        respuesta = mcp.t_capa_lista({"limit": 1000, "campos": False})
        filas = {x["id"]: x for x in respuesta["structuredData"]["capas"]}
        for vista in leer("datos/capas.json")["capas"]:
            if vista["en_catalogo"]:
                continue
            with self.subTest(capa=vista["id"]):
                ref = vista["procedencia"]
                self.assertTrue(ref["atribucion"].strip())
                self.assertTrue(ref["url"].startswith("https://"))
                self.assertEqual(ref, filas[vista["id"]]["procedencia"])
