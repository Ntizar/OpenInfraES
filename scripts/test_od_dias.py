import json
import unittest
from scripts.mcp_openinfra import RAIZ, t_movilidad_od

class TestOD(unittest.TestCase):
    def test_fuentes(self):
        old=json.loads((RAIZ/'historico/sureste.json').read_bytes())
        for n in range(18,25):
            data=json.loads((RAIZ/f'historico/od/2025-03-{n}.json').read_bytes())
            if n<=20:
                self.assertIn(data['sha256'],old['sha256'].values())
            self.assertEqual(len(data['viajes']),441)
            self.assertTrue(all(len(r)==24 for r in data['viajes']))

    def test_od(self):
        data=t_movilidad_od(dict(hora=8))['structuredData']
        self.assertEqual([x['viajes'] for x in data['dias'].values()],[622,600,613,434,98,71,548])
        self.assertEqual(data['media_mar_jue'],1835/3)
        self.assertEqual(len(data['medias_aforos_origen_2025']),2)
        for args in [dict(hora=24),dict(hora=-1),dict(origen='28074')]:
            self.assertTrue(t_movilidad_od(args)['isError'])
        self.assertIsNone(t_movilidad_od(dict(origen='7905'))['structuredData']['dias']['2025-03-18']['emt_base_2026_27'])

    def test_sin_dato(self):
        rows=json.loads((RAIZ/'historico/od/2025-03-18.json').read_bytes())['viajes']
        k=next(i for i,row in enumerate(rows) if None in row)
        data=t_movilidad_od(dict(origen=str(7901+k//21),destino=str(7901+k%21)))['structuredData']
        self.assertIsNone(data['media_mar_jue'])
