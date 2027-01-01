"""Regresiones: la red eléctrica y las vistas temáticas no desaparecen del catálogo."""
import json
import re
import unittest
from pathlib import Path
from scripts import mcp_openinfra as m

ROOT = Path(__file__).resolve().parents[1]

class Visibilidad(unittest.TestCase):
    def test_inventario_coincide_con_el_visor(self):
        from scripts.catalogo_ia import _parsea_visor
        visor = _parsea_visor()
        doc = json.loads((ROOT / "datos/capas.json").read_text(encoding="utf-8"))
        filas = doc["capas"]
        self.assertEqual(len(filas), len(visor))
        self.assertEqual(doc["_meta"]["capas"], len(filas))
        self.assertEqual({x["id"] for x in filas}, set(visor))
        for x in filas:
            for clave in ("grupo", "subgrupo", "fichero"):
                self.assertEqual(x[clave], visor[x["id"]][clave], (x["id"], clave))

    def test_servicios_de_imagen_mcp(self):
        from scripts.catalogo_ia import _parsea_visor
        visor = _parsea_visor()
        doc = json.loads((ROOT / "datos/capas.json").read_text(encoding="utf-8"))
        filas = {x["id"]: x for x in doc["capas"]}
        respuesta = m.t_capa_lista({"limit": 1000, "campos": False})
        api = {x["id"]: x for x in respuesta["structuredData"]["capas"]}
        for cid, v in visor.items():
            if v["tipo"] != "wms":
                continue
            with self.subTest(capa=cid):
                arc = bool(v["servicioArcgis"])
                self.assertEqual(filas[cid]["es_wms"], not arc)
                for x in (filas[cid], api[cid]):
                    if arc:
                        self.assertEqual(x["protocolo"], "ArcGIS REST")
                        self.assertEqual(x["url_arcgis"], v["servicioArcgis"])
                        self.assertEqual(x["arcgis_capa"], int(v["arcgisCapa"]))
                        self.assertIsNone(x.get("url_wms"))
                    else:
                        self.assertEqual(x["protocolo"], "WMS")
                        self.assertEqual(x["url_wms"], v["url"])
                        self.assertTrue(x["wms_capa"])
                        self.assertEqual(x["wms_capa"], v["wmsCapa"])

    def test_todas_las_capas_tienen_tema_y_subtema(self):
        from scripts.catalogo_ia import _parsea_visor
        for cid, c in _parsea_visor().items():
            with self.subTest(capa=cid):
                self.assertTrue(c.get("grupo"))
                self.assertTrue(c.get("subgrupo"))
                self.assertNotIn(c["grupo"], {"Cantabria", "Madrid", "DGT · Tráfico", "Tiempo real"})

    def test_catalogo_html_conserva_todas_las_fichas_y_subtemas(self):
        from scripts.catalogo_ia import _parsea_visor
        html = (ROOT / "catalogo.html").read_text()
        filas = json.loads(html.split("const CAPAS = ", 1)[1].split(";\nconst TOTAL_OBJ", 1)[0])
        visor = _parsea_visor()
        self.assertEqual({c["id"] for c in filas}, set(visor))
        for c in filas:
            self.assertEqual(c.get("subgrupo"), visor[c["id"]]["subgrupo"])

    def test_catalogo_completo_no_depende_de_licencia(self):
        resultado = m.t_capa_lista({"limit": 1000, "campos": False})
        self.assertFalse(resultado.get("isError"))
        filas = resultado["structuredData"]["capas"]
        self.assertEqual({c["id"] for c in filas}, {c["id"] for c in m._capas_visor()})
        restringidas = [c for c in filas if c["licencia"] == "no"]
        self.assertTrue(restringidas)
        self.assertTrue(all(c["acceso_datos"] == "restringido" and c["aviso"] for c in restringidas))
        filtrado = m.t_capa_lista({"limit": 1000, "campos": False, "incluir_vetadas": False})["structuredData"]
        self.assertFalse(any(c["licencia"] == "no" for c in filtrado["capas"]))
        self.assertEqual(filtrado["noListadasPorLicencia"], len(restringidas))

    def test_arcillas_por_lenguaje_del_usuario(self):
        for consulta in ("suelos arcillosos", "suelo arcilloso", "terreno arcilloso", "arcillas", "expansividad"):
            with self.subTest(consulta=consulta):
                filas = m.t_capa_lista({"filtro": consulta, "limit": 1000, "campos": False})["structuredData"]["capas"]
                self.assertIn("arcillas-expansivas-1m", {c["id"] for c in filas})

    def test_terreno_no_confunde_suelo_roca_y_riesgo(self):
        capas = {c["id"]: c for c in m._capas_visor()}
        esperadas = {"suelos-espana": "Edafología · Tipos de suelo", "geologia-1m": "Litología",
                     "permeabilidad-1m": "Hidrogeología", "karst-1m": "Geomorfología kárstica",
                     "arcillas-expansivas-1m": "Geotecnia · Expansividad",
                     "movimientos-terreno": "Movimientos del terreno",
                     "lugares-interes-geologico": "Patrimonio geológico"}
        for cid, subgrupo in esperadas.items():
            self.assertEqual(capas[cid]["subgrupo"], subgrupo)
            self.assertTrue((ROOT / "datos" / capas[cid]["rel"]).is_file())

    def test_red_electrica_toda_escala(self):
        html = (ROOT / "index.html").read_text()
        inventario = (ROOT / "visor-inventario.js").read_text()
        for cid in ("l400", "l220"):
            bloque = re.search(r'\{ id:"'+cid+r'".*?\}', inventario, re.S).group()
            self.assertIn("zoomMax:18", bloque)
            self.assertNotIn("zoomMin:", bloque)
            self.assertNotIn("ocultaHasta:", bloque)
        self.assertIn('localStorage.getItem("oi-solo-aqui") === "1"', html)
        self.assertIn('!controles.get(id)?.checked', html)

    def test_perfil_tematico(self):
        catalogo = m.catalogo()["capas"]
        capas = [c for c in m._capas_visor() if c["id"].startswith("perfil-")]
        self.assertGreaterEqual(len(capas),18)
        datos = json.loads((ROOT/"datos/perfil_municipal.geojson").read_text())["features"]
        self.assertEqual(len({f["properties"]["cod_ine"] for f in datos}),len(datos))
        html = (ROOT/"visor-inventario.js").read_text()
        vistos = set()
        for c in capas:
            cid = c["id"]
            self.assertEqual(catalogo[cid]["features"],len(datos))
            self.assertEqual(catalogo[cid]["organismo"],"MITECO")
            self.assertEqual(catalogo[cid]["licencia"]["estado"],"si")
            if cid == "perfil-municipal":
                continue
            self.assertEqual(catalogo[cid]["alias_de"],"perfil-municipal")
            bloque = html.split('id:"'+cid+'"',1)[1].split('popupTitulo:',1)[0]
            campo = re.search(r'escala:\{ campo:"([^"]+)"',bloque).group(1)
            self.assertNotIn(campo,vistos)
            vistos.add(campo)
            self.assertTrue(any(isinstance(f["properties"].get(campo),(int,float)) for f in datos))
