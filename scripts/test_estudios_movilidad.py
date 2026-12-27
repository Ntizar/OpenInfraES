import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class EstudiosMovilidad(unittest.TestCase):
    def test_madrid(self):
        pack = json.loads((ROOT / "historico/movilidad-madrid.json").read_bytes())
        geo = json.loads((ROOT / "datos/crtm-esm24.geojson").read_bytes())
        zonas = pack["zonas"]
        self.assertEqual(set(zonas), {f["properties"]["zt84"] for f in geo["features"]})
        self.assertEqual(len(zonas), 84)
        self.assertEqual(sum(d["n"] for d in zonas.values()), 221653)
        self.assertEqual(sum("p2018" in d and "padron" not in d for d in zonas.values()), 50)
        self.assertEqual({k for k,d in zonas.items() if "padron" in d}, {str(7900+i) for i in range(1,22)})
        self.assertEqual(pack["anios"], list(range(2018, 2025)))
        estaciones = set()
        for k, d in zonas.items():
            self.assertEqual("p2018" in d, "p2024" in d)
            self.assertTrue(0 < d["viajes"] and 0 <= d["tp"] <= d["viajes"])
            self.assertTrue(set(d["destinos"]) <= set(zonas) - {k})
            self.assertLessEqual(sum(d["destinos"].values()) + d["internos"],
                                 d["viajes"] + len(d["destinos"]) + 1)
            for via, codigo, km, serie in d["estaciones"]:
                ident = (via, codigo, km)
                self.assertNotIn(ident, estaciones)
                estaciones.add(ident)
                self.assertEqual(len(serie), len(pack["anios"]))
                self.assertTrue(all(v > 0 for v in serie))
        self.assertEqual(len(estaciones), 331)
