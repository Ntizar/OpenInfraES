"""Correspondencia entre memoria, geometrías, visor y catálogo de agentes."""
import json
from pathlib import Path
import unittest

D = Path(__file__).resolve().parents[1] / 'datos'


class Encuesta(unittest.TestCase):
    def test_tablas(self):
        fs = json.loads((D/'crtm-esm24.geojson').read_text())['features']
        por_zona = {f['properties']['zt84']: f['properties'] for f in fs}
        self.assertEqual(len(fs), 84)
        self.assertEqual(len(por_zona), 84)
        self.assertTrue(all(f['geometry']['type'] in ('Polygon', 'MultiPolygon') for f in fs))
        self.assertEqual(sum(p['validas'] for p in por_zona.values()), 7143)
        self.assertEqual(sum(p['generados'] for p in por_zona.values()), 14462928)
        self.assertEqual(sum(p['atraidos'] for p in por_zona.values()), 14459786)
        self.assertEqual(por_zona['7901']['saldo'], 360460)
        self.assertEqual(por_zona['7906']['nombre'], 'Tetuán')
        for p in por_zona.values():
            self.assertEqual(p['saldo'], p['atraidos'] - p['generados'])
            self.assertAlmostEqual(p['ratio_ga'], p['generados']/p['atraidos'], delta=.0051)
            self.assertNotIn('+', p['nombre'])

    def test_aemet(self):
        for cid in ('aemet-municipios', 'aemet-playas'):
            fs = json.loads((D/(cid+'.geojson')).read_text())['features']
            self.assertTrue(fs)
            for f in fs:
                self.assertEqual(f['type'], 'Feature')
                self.assertEqual(f['geometry']['type'], 'Point')
                p = f['properties']
                self.assertTrue(p)
                if cid == 'aemet-municipios':
                    self.assertEqual(p['ID'], 'id'+p['cod_ine'])
                    self.assertEqual(p['variables'], sum(v is True for k,v in p.items() if k.startswith('pred_')))

    def test_simbolos(self):
        capas = json.loads((D/'leyendas-hermes.json').read_text())['capas']
        self.assertIn('hermes-titularidad', capas)
        self.assertTrue(all(texto and png.startswith("iVBOR") for filas in capas.values() for texto,png in filas))
