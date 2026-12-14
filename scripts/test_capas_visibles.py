"""Regresiones: la red eléctrica y las vistas temáticas no desaparecen del catálogo."""
import json
import re
import unittest
from pathlib import Path
from scripts import mcp_openinfra as m

ROOT = Path(__file__).resolve().parents[1]

class Visibilidad(unittest.TestCase):
    def test_red_electrica_toda_escala(self):
        html = (ROOT / "index.html").read_text()
        for cid in ("l400", "l220"):
            bloque = re.search(r'\{ id:"'+cid+r'".*?\}', html, re.S).group()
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
        html = (ROOT/"index.html").read_text()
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
