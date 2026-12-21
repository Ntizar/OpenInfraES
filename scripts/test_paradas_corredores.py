import json
from pathlib import Path
import unittest

DATOS = Path(__file__).resolve().parents[1] / "datos"


class ParadasProyecto(unittest.TestCase):
    def test_cobertura_y_ejemplo(self):
        rutas = json.loads((DATOS / "corredores_bus.geojson").read_bytes())["features"]
        paradas = json.loads((DATOS / "paradas_corredores.json").read_bytes())
        claves = {(p["anexo"], p["pagina"]) for p in (r["properties"] for r in rutas)}
        self.assertEqual(len(claves), len(rutas))
        self.assertEqual({f"{a}-{n}" for a, n in claves}, set(paradas))
        for puntos in paradas.values():
            self.assertTrue(puntos)
            for punto in puntos:
                lon, lat = punto["coordinates"]
                self.assertTrue(-10 < lon < 5 and 35 < lat < 45)
        ejemplo = paradas["C04-2"]
        self.assertEqual(len(ejemplo), 24)
        self.assertTrue(all(p["nombre"] for p in ejemplo))
        self.assertEqual(ejemplo[4]["nombre"], "Talavera de la Reina")
        self.assertEqual(ejemplo[-1]["nombre"], "Miajadas")
