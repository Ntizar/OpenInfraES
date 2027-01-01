import tempfile
import unittest
from pathlib import Path
from pilot import QgsApplication, QgsVectorLayer, QgsFeature, screen, export
from qgis.core import QgsGeometry


def layer(kind, rows):
    data = QgsVectorLayer(kind + "?crs=EPSG:25830&field=id:string", kind, "memory")
    for name, wkt in rows:
        f = QgsFeature(data.fields())
        f.setAttributes([name])
        f.setGeometry(QgsGeometry.fromWkt(wkt))
        assert data.dataProvider().addFeature(f)
    return data


class Pilot(unittest.TestCase):
    def setUp(self):
        self.plots = layer("Polygon", [("P", "POLYGON((0 0,10 0,10 10,0 10,0 0))")])
        self.stops = layer("Point", [("B", "POINT(15 5)"), ("A", "POINT(5 15)")])

    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "out.gpkg"
            result = screen(self.plots, self.stops, 5)
            export(result, path)
            with self.assertRaises(FileExistsError):
                export(result, path)
            data = QgsVectorLayer(str(path), "out", "ogr")
            self.assertEqual(data.crs().authid(), "EPSG:25830")
            self.assertEqual(next(data.getFeatures()).attributes()[1:],
                             ["P", "A", 5, 100, 5, "revisar"])

    def test_outside(self):
        result = screen(self.plots, self.stops, 4)
        row = next(result.getFeatures())
        self.assertEqual(row["estado"], "fuera_radio")
        self.assertEqual(row["dist_m"], None)

    def test_inside(self):
        stops = layer("Point", [("C", "POINT(2 2)")])
        result = screen(self.plots, stops, 1)
        self.assertEqual(next(result.getFeatures())["dist_m"], 0)

    def test_invalid(self):
        for stops in [layer("Point", []), layer("Point", [(None, "POINT(0 0)")]),
                      layer("Point", [("S", "POINT(1 1)")] * 2)]:
            with self.assertRaises(ValueError):
                screen(self.plots, stops, 1)
        with self.assertRaises(ValueError):
            screen(self.plots, self.stops, float("nan"))
        self.stops.setCrs(self.stops.crs().fromEpsgId(4326))
        with self.assertRaises(ValueError):
            screen(self.plots, self.stops, 1)


if __name__ == "__main__":
    app = QgsApplication([], False)
    app.initQgis()
    success = unittest.main(exit=False).result.wasSuccessful()
    app.exitQgis()
    raise SystemExit(int(not success))
