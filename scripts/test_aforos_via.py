import unittest
from scripts.mcp_openinfra import t_aforos_via, t_movilidad_zona


class TestVia(unittest.TestCase):
    def test_urbana(self):
        r=t_aforos_via(dict(via="San Cipriano",anio=2025))["structuredData"]
        self.assertEqual({d["sentido"]:d["media"] for d in r["secciones"]},{"O-E":3778,"E-O":2910})
        for d in r["secciones"]:
            self.assertEqual(d["dias"],365)
            self.assertEqual(len(d["perfil"]),24)
            self.assertLess(abs(sum(d["perfil"])-d["media"]),2)
            self.assertNotIn("imd",d)

    def test_pk_y_pagina(self):
        rows=[]
        for page in [1,2]:
            r=t_aforos_via(dict(via="M45",pagina=page))["structuredData"]
            rows.extend(r["secciones"])
        self.assertEqual(len(rows),r["total"])
        self.assertTrue(any(x.get("pk")==19.77 and x["imd"]==80918 for x in rows))
        self.assertTrue(any("pk_inicio" in x and "pk_fin" in x for x in rows))
        nacional=t_aforos_via(dict(via="A-3"))["structuredData"]["secciones"]
        self.assertTrue(any(x["pk"]==9.03 and x["imd"]==161776 for x in nacional))
        self.assertNotIn("imd_anios",t_movilidad_zona(dict(zona="7919"))["structuredData"])

    def test_errores(self):
        for arg in [dict(via="M-45",pagina=0),dict(via="A-3",anio=2025),dict(via="///"),dict(via="M45",pagina=999)]:
            self.assertTrue(t_aforos_via(arg)["isError"])
