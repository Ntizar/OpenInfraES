import unittest
from scripts.escenarios_movilidad import simulate, read
from scripts.mcp_openinfra import manejar


class TestEscenarios(unittest.TestCase):
    def test_base(self):
        d = simulate({"cerros": 0})
        self.assertEqual(d["totales"]["viajes_dia"], 0)
        self.assertTrue(all(r["base"] == r["indice"] for r in d["secciones"]))

    def test_red(self):
        data = read("sureste.json")
        sections = simulate({"berrocales":22000})["secciones"]
        self.assertEqual(len(sections),10)
        for r, ref in zip(sections,data["secciones"]):
            self.assertAlmostEqual(r["extra_h"], ref["porZona"][3],delta=.01)

    def test_modal(self):
        a = simulate({})
        b = simulate({"coche":36,"tp":40,"libres":2000,"aparcamiento":300})
        self.assertEqual(a["totales"]["viajes_dia"],72900)
        self.assertLess(b["totales"]["coches_h"],a["totales"]["coches_h"])
        self.assertEqual(b["totales"]["expediciones_extra_h"],0)
        self.assertEqual(b["totales"]["deficit_pr"],0)

    def test_zona(self):
        for z in read("movilidad-madrid.json")["zonas"]:
            d = simulate({"zona":z})
            self.assertEqual(d["secciones"],[])
            self.assertEqual(d["totales"]["externos_h"] is None,not d["destinos"])

    def test_validation(self):
        for arg in [{"tp":55},{"hogar":False},{"zona":"7906","cerros":1},{"cerros":-1}]:
            with self.assertRaises(ValueError):
                simulate(arg)

    def test_rpc(self):
        res = manejar({"jsonrpc":"2.0","id":1,"method":"tools/call",
                       "params":{"name":"es.movilidad.simular","arguments":{"crecimiento":1}}})
        r = res["result"]["structuredData"]["secciones"][0]
        self.assertEqual(r["imd_fondo"],round(read("sureste.json")["secciones"][0]["imd"][-1]*1.01**6))
