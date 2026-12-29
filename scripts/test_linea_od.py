import unittest
from scripts.linea_od import simular
from scripts.mcp_openinfra import t_movilidad_linea

class Linea(unittest.TestCase):
    def test_pares(self):
        r=simular(dict(paradas=['7919','7905']))
        self.assertAlmostEqual(r['pares'][0]['viajes'],1835/3)
        self.assertAlmostEqual(r['viajeros'],r['desde_tp']+r['vehiculos'])
        self.assertEqual(r['pares_ajuste'],367)
        self.assertTrue(all(0<=v<=r['vehiculos'] for _,v in r['vias']))
        self.assertEqual(r['vias'][0][0],'M-23')
        self.assertIn('estimación',r['pares'][0]['base'])

    def test_limites(self):
        p=['7911','7910','7901']
        a=simular(dict(paradas=p,plazas=1,frecuencia=60))
        self.assertEqual(len(a['pares']),3)
        self.assertEqual(a['pares'][0]['base'],'par EDM')
        self.assertLessEqual(max(a['carga']),1+1e-8)
        self.assertEqual(simular(dict(paradas=p,cobertura=0))['viajeros'],0)
        self.assertGreater(simular(dict(paradas=p,bordo=20))['viajeros'],simular(dict(paradas=p,bordo=60))['viajeros'])
        for args in [dict(paradas=['7911','7911']),dict(paradas=p,frecuencia=0),dict(paradas=p,hora=24)]:
            self.assertTrue(t_movilidad_linea(args)['isError'])
