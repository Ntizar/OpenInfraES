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

    def test_ranking(self):
        for perfil,top in [('laborable','Chamartín'),('sabado','Centro')]:
            data=t_movilidad_od(dict(vista='atraccion',perfil=perfil,hora=8))['structuredData']
            self.assertEqual(data['pares_validos'],420)
            self.assertEqual(data['filas'][0]['zona'],top)
            self.assertAlmostEqual(sum(x['saldo'] for x in data['filas']),0)
        data=t_movilidad_od(dict(vista='sin_directo',hora=8))['structuredData']
        self.assertTrue(data['filas'])
        self.assertTrue(all(f['emt']==0 for f in data['filas']))
        self.assertTrue(t_movilidad_od(dict(vista='saldo',hora=25))['isError'])
        self.assertEqual(len(t_movilidad_od(dict(vista='flujos',hora=8,offset=415))['structuredData']['filas']),5)

    def test_consulta(self):
        from scripts.od_analisis import consulta
        self.assertIn('Chamartín',consulta('Qué distritos de Madrid atraen más viajes a las 8')['texto'])
        self.assertIn('98.0',consulta('Viajes de Vicálvaro a Chamartín el sábado a las 8')['texto'])
        self.assertIsNone(consulta('Viajes de Madrid a Bilbao'))
