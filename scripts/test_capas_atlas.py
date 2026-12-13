"""Cruces independientes entre el catálogo, el MCP y el control del Atlas."""
import json
import unittest
from scripts import mcp_openinfra as m
from scripts.capas_atlas import CAPAS


class CapasMadrid(unittest.TestCase):
    def test_fuentes_y_geometrias(self):
        catalogo = m.catalogo()["capas"]
        ambitos = m.cargar_json("ambitos.json")["capas"]
        for clave, _, nivel, _, _, _, _ in CAPAS:
            cid = "madrid-" + clave
            with self.subTest(capa=cid):
                c = m._capa_por_id(cid)
                ruta = m.DATOS / m._rel(c)
                filas = json.loads(ruta.read_bytes())["features"]
                self.assertEqual(len(filas), catalogo[cid]["features"])
                self.assertTrue(catalogo[cid]["endpoint"].startswith("https://"))
                self.assertEqual(ambitos[cid]["provincias"], ["28"])
                self.assertEqual(len(filas), {"municipio":179, "barrio":131,"distrito":21,"celda":3255}[nivel])
                for f in filas:
                    self.assertIn(f["geometry"]["type"], ("Point",) if nivel=="celda" else ("Polygon", "MultiPolygon"))
                    self.assertTrue(f["properties"]["tramo"])

    def test_desgloses_por_codigo(self):
        atlas = m.cargar_json("atlas_madrid.json")
        for clave, _, nivel, _, campos, _, _ in CAPAS:
            if clave not in ("barrios", "distritos", "vivienda", "dgt"):
                continue
            filas = m.cargar_json("madrid-"+clave+".geojson")["features"]
            for f in filas:
                p = f["properties"]
                original = atlas["datos"][nivel][p["codigo"]]
                for campo, indicador in campos.items():
                    self.assertIn(indicador, atlas["meta"])
                    self.assertEqual(p[campo], original.get(indicador), (clave, p["codigo"], campo))
            if nivel in ("barrio", "distrito"):
                for y in ("2023", "2024"):
                    self.assertEqual(sum(f["properties"]["siniestros_"+y] for f in filas),
                                     atlas["control"][y][2 if nivel=="barrio" else 1])

    def test_unidades(self):
        def suma(cid, campo):
            r = m.t_capa_agregado(dict(id="madrid-"+cid, campo=campo, operacion="suma", zona="provincia de Madrid"))
            d = r["structuredData"]
            self.assertFalse(d["parcial"])
            return d
        ctrl = m.cargar_json("atlas_madrid.json")["control"]["2025"]
        self.assertEqual(suma("distritos", "siniestros")["valor"], ctrl[1])
        for cid in ("barrios", "cuadricula"):
            self.assertEqual(suma(cid, "siniestros")["valor"], ctrl[2])
        dgt = suma("dgt", "siniestros_con_victimas")
        self.assertEqual(dgt["valor"], 11564)
        self.assertEqual(dgt["cobertura"], 174)
        self.assertEqual(suma("vivienda", "compraventas")["valor"], 84035)
