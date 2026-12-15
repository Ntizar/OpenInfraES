from unittest import TestCase
from regional import HERE, read, contains
from compactar import compact


class Regional(TestCase):
    def test_poligono(self):
        outer = [[0,0],[0,4],[4,4],[4,0],[0,0]]
        hole = [[1,1],[1,3],[3,3],[3,1],[1,1]]
        g = {"type":"MultiPolygon","coordinates":[[outer,hole]]}
        self.assertTrue(contains([0.5,2], g))
        self.assertFalse(contains([2,2], g))
        self.assertFalse(contains([5,2], g))

    def test_madrid(self):
        data = compact(read(HERE / "13.json"))
        self.assertEqual(data, read(HERE / "13-corte.json"))
        rows = [dict(zip(data["campos"], r)) for r in data["filas"].values()]
        self.assertEqual(sum(r["poblacion_2023"] for r in rows), 6859914)
        self.assertEqual(sum(r["fallecidos"] is None for r in rows), 5)
        votes = read(HERE / "13-28m.json")
        self.assertEqual(set(votes), set(data["filas"]))
        self.assertEqual(len(set(v["url"] for v in votes.values())), 179)
        for key, total in zip(("emitidos","abstenciones","blancos","nulos"),(3408966,1493830,36049,35352)):
            self.assertEqual(sum(v[key] for v in votes.values()), total)
        ok = 0
        for v in votes.values():
            self.assertTrue(v["partidos"])
            self.assertTrue(all(name and seats >= 0 and n >= 0 for name,seats,n in v["partidos"]))
            ok += sum(p[2] for p in v["partidos"]) == v["emitidos"]-v["blancos"]-v["nulos"]
        self.assertEqual(ok, 159)
        for k in ("emitidos","abstenciones","blancos","nulos"):
            self.assertEqual(votes["28079"][k], sum(x[k] for x in read(HERE / "28m.json").values()))
