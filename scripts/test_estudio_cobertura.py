"""Ejecutar con python scripts/test_estudio_cobertura.py."""
import unittest
import mcp_openinfra as m


def consulta(**args):
    params = {"name": "es.estudio.cobertura", "arguments": {
        "origen": "sanidad-ign", "destino": "estaciones-autobus", **args}}
    return m.manejar({"method": "tools/call", "params": params, "id": 1})["result"]


class Cobertura(unittest.TestCase):
    def test_exhaustivo(self):
        r = consulta(radios_km=[5, 1, 0.5, 1])
        d = r["structuredContent"]
        self.assertEqual(d, r["structuredData"])
        self.assertEqual(len(r["meta"]["frescura"]), 2)

        def xy(cid):
            return [f["geometry"]["coordinates"][:2]
                    for f in m._objetos_de(m._rel(m._capa_por_id(cid)))]
        destinos = xy(d["destino"])
        dist = [min(m.haversine(y, x, b, a) for a, b in destinos)
                for x, y in xy(d["origen"])]
        self.assertEqual(d["radios_km"], [0.5, 1, 5])
        self.assertEqual(d["origenes"], len(dist))
        for fila in d["cobertura"]:
            self.assertEqual(fila["cubiertos"], sum(v <= fila["km"] for v in dist))
            self.assertEqual(fila["cubiertos"] + fila["sin_destino"], len(dist))

    def test_filtros(self):
        d = consulta(filtros_origen={"municipio": "Madrid"})["structuredContent"]
        self.assertGreater(d["origenes"], 0)
        self.assertLess(d["origenes"], consulta()["structuredContent"]["origenes"])

    def test_errores(self):
        for args in ({"radios_km": []}, {"radios_km": [-1]}, {"destino": "sanidad-ign"},
                     {"destino": "l400"}, {"filtros_origen": {"municipio": "ZZZZZ"}}):
            self.assertTrue(consulta(**args)["isError"])


if __name__ == "__main__":
    unittest.main()
