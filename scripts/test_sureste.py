import unittest
from scripts.mcp_openinfra import t_movilidad_sureste as ask


class Sureste(unittest.TestCase):
    def test_sureste(self):
        for tema in ("capacidad","giros","telefonia","emt","renfe","metro"):
            self.assertFalse(ask(dict(tema=tema))["isError"])
        self.assertTrue(ask(dict(tema="emt",linea=[]))["isError"])
        data=ask({})["structuredData"]
        self.assertEqual(len(data["secciones"]),10)
        for r in data["secciones"]:
            self.assertEqual(len(r["imd"]),7)
            self.assertEqual(r["indices"],sorted(r["indices"]))
            self.assertTrue(r["rango"][0]<=r["indices"][-1]<=r["rango"][1])
            self.assertLessEqual(max(r["offset"]),30)
        self.assertEqual(data["secciones"][1]["imd"][-1],161776)
