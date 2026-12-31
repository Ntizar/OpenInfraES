"""Contrato de publicación de las capas municipales, sin red."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import huellas, madrid_abiertos


class MadridAbiertos(unittest.TestCase):
    def test_build_publica_recibo_individual_y_agregado(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp) / 'datos'
            d.mkdir()
            url = 'https://datos.madrid.es/ejemplo.csv'
            source = lambda _: [{'format': 'CSV', 'name': 'ejemplo-1-csv', 'url': url}]
            fixture = {'carga': ('ejemplo', 1, '2026-11-30', 'Carga y descarga')}
            point = (-3.7, 40.4, {'calle': 'Ejemplo', 'plazas': '2'})
            with patch.object(madrid_abiertos, 'D', d), patch.object(madrid_abiertos, 'CSV', fixture), patch.object(madrid_abiertos, 'points', return_value=iter([point])):
                madrid_abiertos.build(lambda _: b'fixture', source)
            geo = d / 'mad-carga.geojson'
            recibo = json.loads((d / 'mad-carga_recibo.json').read_text())
            agregado = json.loads((d / 'madrid-abiertos_recibo.json').read_text())
            self.assertEqual(recibo['sha256'], hashlib.sha256(geo.read_bytes()).hexdigest())
            self.assertEqual(recibo['bytes'], geo.stat().st_size)
            self.assertEqual(recibo['features'], 1)
            self.assertEqual(recibo['url'], url)
            self.assertEqual(agregado['mad-carga']['bytes'], recibo['bytes'])
            self.assertFalse(huellas.revisar(tmp, [str(geo)], dict(huellas.DEFECTOS), {}, True, 45)['errores'])


if __name__ == '__main__':
    unittest.main()
