import hashlib
import json
import unittest
from pathlib import Path

D=Path(__file__).resolve().parents[1]/'datos'

class AguaSectorial(unittest.TestCase):
    def test_fuentes_y_huellas(self):
        fuentes=json.loads((D/'agua-sectorial_recibo.json').read_text())
        for id,f in fuentes.items():
            if 'features' not in f:
                self.assertEqual(f['origen'],'api')
                continue
            r=json.loads((D/(id+'_recibo.json')).read_text())
            # El refresco usa sha256 + huella_de si el recibo cubre un solo fichero.
            huellas = r['huellas'] if 'huellas' in r else {r['huella_de']: r['sha256']}
            esperadas = {id + '.geojson'}
            if f.get('historico'):
                esperadas.add(Path(f['historico']).name)
            self.assertEqual(set(huellas), esperadas, id)
            for nombre,sha in huellas.items():
                self.assertEqual(hashlib.sha256((D/nombre).read_bytes()).hexdigest(),sha,nombre)
            fs=json.loads((D/(id+'.geojson')).read_text())['features']
            self.assertEqual(len(fs),f['features'])
            self.assertTrue(all(x['geometry']['coordinates'] for x in fs))

    def test_escalas(self):
        def filas(id):
            return [x['properties'] for x in json.loads((D/(id+'.geojson')).read_text())['features']]
        self.assertEqual(len(filas('ine-agua-53449')),1)
        self.assertEqual(len(filas('ine-agua-02003')),10)
        madrid={f['cod_ine']:f for f in filas('agua-canal-municipios')}
        self.assertEqual(len(madrid),179)
        self.assertEqual(madrid['28079']['volumen'],208779624)
        self.assertEqual(len({f['cod_ccaa'] for f in filas('ree-demanda-enlaces')}),19)
