"""Regresión del catálogo provincial y de los cortes ligeros por provincia."""
import json
from unittest import TestCase
import provincias


class Provincias(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalogo, cls.cortes = provincias.build()
        cls.manifiesto = json.loads((provincias.HERE / "provincias.json").read_text(encoding="utf-8"))

    def test_manifiesto(self):
        self.assertEqual(self.manifiesto["provincias"], self.catalogo)
        self.assertEqual(self.manifiesto["total_municipios"], 8128)
        self.assertEqual(len(self.catalogo), 52)
        self.assertEqual(len({p["ccaa"] for p in self.catalogo}), 19)
        self.assertEqual(sum(p["municipios"] for p in self.catalogo), 8128)

    def test_cortes_en_disco(self):
        for code, corte in self.cortes.items():
            disk = json.loads((provincias.HERE / "provincias" / (code + ".json")).read_text(encoding="utf-8"))
            self.assertEqual(disk, corte, code)

    def test_madrid(self):
        corte = self.cortes["28"]
        self.assertEqual(len(corte["filas"]), 179)
        self.assertIn("siniestros_con_victimas", corte["campos"])
        self.assertIn("renta_neta_media", corte["campos"])
        rows = {k: dict(zip(corte["campos"], v)) for k, v in corte["filas"].items()}
        self.assertEqual(sum(r["poblacion_2023"] for r in rows.values()), 6859914)
        self.assertEqual(sum(r["fallecidos"] is None for r in rows.values()), 5)
        self.assertEqual(rows["28079"]["poblacion"], 3506730)
        self.assertEqual(sum(r["poblacion"] for r in rows.values()), 7137031)

    def test_cantabria(self):
        corte = self.cortes["39"]
        self.assertEqual(len(corte["filas"]), 102)
        self.assertNotIn("siniestros_con_victimas", corte["campos"])
        self.assertIn("paro_total", corte["campos"])
        self.assertIn("poblacion", corte["campos"])
        self.assertTrue(all(k.startswith("39") for k in corte["filas"]))

    def test_comunidad_multiprovincial(self):
        vascos = [p for p in self.catalogo if p["ccaa"] == "País Vasco-Euskadi"]
        self.assertEqual([p["codigo"] for p in vascos], ["01", "20", "48"])
        self.assertEqual(sum(p["municipios"] for p in vascos), 251)
        for p in vascos:
            corte = self.cortes[p["codigo"]]
            self.assertEqual(len(corte["filas"]), p["municipios"])
            self.assertTrue(all(k.startswith(p["codigo"]) for k in corte["filas"]))

    def test_ceuta_melilla_sin_islotes(self):
        bbox = {p["codigo"]: p["bbox"] for p in self.catalogo}
        for code in ("51", "52"):
            lon0, lat0, lon1, lat1 = bbox[code]
            self.assertLess(lon1 - lon0, 0.12, code)
            self.assertLess(lat1 - lat0, 0.12, code)
